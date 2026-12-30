-- Group roles (no password, no login). Login users are made by scripts/setup.sh.
DO $$
DECLARE r text;
BEGIN
  FOREACH r IN ARRAY ARRAY['mp_analyst','mp_reviewer','mp_importer'] LOOP
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r) THEN
      EXECUTE format('CREATE ROLE %I NOLOGIN', r);
    END IF;
  END LOOP;
END $$;

SET search_path = mp;
REVOKE EXECUTE ON FUNCTION refresh_monthly() FROM PUBLIC;
GRANT USAGE ON SCHEMA mp TO mp_analyst, mp_reviewer, mp_importer;

-- Analyst: read reports and case status. No writing.
GRANT SELECT ON market, commodity, observation, monthly_price, case_status
  TO mp_analyst, mp_reviewer;

-- Reviewer: see the queue, file cases, resolve cases.
GRANT SELECT ON review_case, audit_log TO mp_reviewer;
GRANT INSERT (obs_id, reason, priority, is_test) ON review_case TO mp_reviewer;
GRANT UPDATE (status, decision, resolution_reason) ON review_case TO mp_reviewer;
GRANT USAGE ON SEQUENCE review_case_case_id_seq TO mp_reviewer;

-- Importer: add source data only.
GRANT SELECT, INSERT ON market, commodity, observation, import_run, import_reject TO mp_importer;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA mp TO mp_importer;
GRANT EXECUTE ON FUNCTION refresh_monthly() TO mp_importer;
