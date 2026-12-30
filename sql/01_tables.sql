-- Market Price Monitor. Run once on an empty database.
CREATE SCHEMA mp;
SET search_path = mp;

-- One row = one market.
CREATE TABLE market (
  market_id   integer PRIMARY KEY,
  market      text NOT NULL,
  countryiso3 char(3) NOT NULL,
  admin1      text,
  admin2      text,
  latitude    numeric CHECK (latitude BETWEEN -90 AND 90),
  longitude   numeric CHECK (longitude BETWEEN -180 AND 180)
);

-- One row = one commodity.
CREATE TABLE commodity (
  commodity_id integer PRIMARY KEY,
  commodity    text NOT NULL,
  category     text NOT NULL
);

-- One row = one source price of one series at one market on one date.
CREATE TABLE observation (
  obs_id       bigserial PRIMARY KEY,
  obs_date     date    NOT NULL,
  market_id    integer NOT NULL REFERENCES market,
  commodity_id integer NOT NULL REFERENCES commodity,
  unit         text    NOT NULL,
  pricetype    text    NOT NULL,
  currency     text    NOT NULL,
  priceflag    text    NOT NULL CHECK (priceflag IN ('actual','aggregate','actual,aggregate')),
  price        numeric NOT NULL CHECK (price > 0),
  usdprice     numeric CHECK (usdprice >= 0),
  UNIQUE (obs_date, market_id, commodity_id, unit, pricetype, currency)
);

-- One row = one run of the import for one file.
CREATE TABLE import_run (
  run_id    serial PRIMARY KEY,
  run_at    timestamptz NOT NULL DEFAULT now(),
  file_name text NOT NULL,
  sha256    char(64) NOT NULL,
  loaded    integer NOT NULL,
  unchanged integer NOT NULL,
  rejected  integer NOT NULL
);

-- One row = one rejected CSV line.
CREATE TABLE import_reject (
  run_id  integer NOT NULL REFERENCES import_run,
  line_no integer NOT NULL,
  reason  text NOT NULL,
  raw_row jsonb NOT NULL,
  PRIMARY KEY (run_id, line_no)
);
