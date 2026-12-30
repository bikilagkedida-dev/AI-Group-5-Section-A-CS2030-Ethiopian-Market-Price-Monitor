SET search_path = mp;

-- One row = one review case on one observation.
CREATE TABLE review_case (
  case_id  serial PRIMARY KEY,
  obs_id   bigint NOT NULL REFERENCES observation,
  reason   text NOT NULL CHECK (btrim(reason) <> ''),
  priority text NOT NULL CHECK (priority IN ('normal','high')),
  status   text NOT NULL DEFAULT 'open' CHECK (status IN ('open','resolved')),
  is_test  boolean NOT NULL DEFAULT false,
  filed_by text NOT NULL DEFAULT session_user,
  filed_at timestamptz NOT NULL DEFAULT now(),
  decision text CHECK (decision IN ('Keep','Follow up','Insufficient evidence')),
  resolution_reason text CHECK (btrim(resolution_reason) <> ''),
  resolved_by text,
  resolved_at timestamptz,
  -- an open case has no resolution; a resolved case has all of it
  CHECK ((status = 'open' AND num_nonnulls(decision, resolution_reason, resolved_by, resolved_at) = 0)
      OR (status = 'resolved' AND num_nonnulls(decision, resolution_reason, resolved_by, resolved_at) = 4))
);
-- Only ONE open case for each observation.
CREATE UNIQUE INDEX one_open_case ON review_case (obs_id) WHERE status = 'open';

-- One row = one resolution of one case.
CREATE TABLE audit_log (
  audit_id    serial PRIMARY KEY,
  case_id     integer NOT NULL UNIQUE REFERENCES review_case,
  decision    text NOT NULL,
  reason      text NOT NULL,
  reviewer    text NOT NULL,
  resolved_at timestamptz NOT NULL
);

-- Before a change: a resolved case is final; record who resolved and when.
CREATE FUNCTION stamp_resolution() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF OLD.status = 'resolved' THEN
    RAISE EXCEPTION 'case % is already resolved', OLD.case_id;
  END IF;
  IF NEW.status = 'resolved' THEN
    NEW.resolved_by := session_user;
    NEW.resolved_at := now();
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER trg_stamp BEFORE UPDATE ON review_case
  FOR EACH ROW EXECUTE FUNCTION stamp_resolution();

-- After a resolution: write the audit record (works from app, psql, any tool).
CREATE FUNCTION write_audit() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path = mp, pg_temp AS $$
BEGIN
  INSERT INTO audit_log (case_id, decision, reason, reviewer, resolved_at)
  VALUES (NEW.case_id, NEW.decision, NEW.resolution_reason, NEW.resolved_by, NEW.resolved_at);
  RETURN NEW;
END $$;
CREATE TRIGGER trg_audit AFTER UPDATE ON review_case
  FOR EACH ROW WHEN (OLD.status = 'open' AND NEW.status = 'resolved')
  EXECUTE FUNCTION write_audit();

-- Case status with the observation behind it.
CREATE VIEW case_status AS
SELECT c.case_id, c.status, c.priority, c.decision, c.obs_id, m.market,
       k.commodity, o.obs_date, o.price, c.reason, c.resolution_reason,
       c.filed_by, c.filed_at, c.resolved_by, c.resolved_at, c.is_test
FROM review_case c
JOIN observation o USING (obs_id)
JOIN market m USING (market_id)
JOIN commodity k USING (commodity_id);
