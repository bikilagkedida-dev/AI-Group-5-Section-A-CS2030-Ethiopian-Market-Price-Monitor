# Ethiopian Market Price Monitor

CS2030 Database Systems · Fall 2026 · Section A, Group 5

AI and IT Department

## 1. Overview

Food security analysts need a reliable way to identify significant commodity price changes, detect missing market data, and track observations that require manual review. The Ethiopian Market Price Monitor is a PostgreSQL 16 database system paired with a Python command-line application built to support this end-to-end workflow:

1. Import unmodified market and price datasets with checksum tracking and row-level validation.

2. Analyze price trends, market comparisons, coverage gaps, and anomalies through parameterized SQL reports.

3. Trace analytical findings back to their underlying source observations.

4. Review flagged observations through a prioritized case queue with immutable audit logging.

### Target Series and Group Rule

* Target Series: Lentils (`100 KG`), retail price in ETB, `priceflag = actual`, January to December 2025, comparing Ajeber (`market_id = 489`, Amhara) and Deder (`market_id = 464`, Oromia).

* Group Rule: Report each calendar month in which the absolute price gap between Ajeber and Deder is strictly larger than the gap in each of the two preceding calendar months. Both markets must have valid prices in all three months.

## 2. System Architecture and Database Design

The relational schema is normalized to Boyce-Codd Normal Form (BCNF) from the source flat dataset, ensuring lossless joins and dependency preservation while keeping source directory attributes intact.

### Core Tables

| Table | Purpose and Key Constraints | 
| ----- | ----- | 
| `market` | Market directory (`PK market_id`); enforces valid latitude and longitude ranges. | 
| `commodity` | Commodity directory (`PK commodity_id`). | 
| `observation` | Individual price observations (`PK obs_id`); enforces a unique series key, `price > 0`, and valid `priceflag` values. | 
| `review_case` | Analyst review cases (`PK case_id`, `FK obs_id`); allows at most one open case per observation and requires full resolution metadata when closed. | 
| `audit_log` | Immutable resolution history (`PK audit_id`, unique `FK case_id`). | 
| `import_run` | Tracks each file import, including SHA-256 checksum and loaded/unchanged/rejected counts. | 
| `import_reject` | Logs malformed or invalid input lines with rejection reasons and raw payloads stored as `JSONB`. | 

### Views

* `monthly_price` (Materialized View): Pre-aggregates monthly price summaries for `priceflag = actual` and refreshes automatically after each import.

* `case_status` (Standard View): Joins `review_case` with its corresponding `observation` details for queue inspection.

## 3. Data Ingestion and Validation

The system ingests two unmodified CSV files from the World Food Programme (WFP) Price Database:

| File | First Run Loaded | Subsequent Runs | Rejected | 
| ----- | ----- | ----- | ----- | 
| `wfp_markets_eth.csv` | 327 | 327 unchanged | 0 | 
| `wfp_food_prices_eth.csv` | 66,125 | 66,125 unchanged | 0 | 

* Idempotent and Transactional: Each import runs inside a single database transaction, stores blank optional fields as `NULL`, and preserves existing observations and open review cases on re-import.

* Rejection Handling: Verified against synthetic invalid datasets (duplicate rows, negative prices, unknown market IDs). Invalid rows are isolated in `import_reject` without aborting valid data.

## 4. Analytical Reports

All SQL queries filter exclusively for `priceflag = actual` and pass user inputs as bound parameters via `psycopg` to prevent SQL injection.

| Report | Method | 2025 Result Summary | 
| ----- | ----- | ----- | 
| Price History | Recursive CTE generating all calendar months with a `LEFT JOIN`. | 12 of 12 months present for both Ajeber and Deder. | 
| Market Comparison | Inner join of both markets with `EXCEPT` for excluded months. | 12 months matched, 0 excluded. | 
| Changes to Review | `LAG` over consecutive months flagging shifts $\ge 15\%$. | 3 flagged: Ajeber Feb (+19.6%), Deder Apr (+16.4%) and Jul (+56.3%). | 
| Regional Coverage | `LEFT JOIN` across all Amhara and Oromia markets with flag counts. | 9 of 109 markets have 12 months; 100 have none. | 
| Group Rule | Monthly gap $\vert \text{Ajeber} - \text{Deder} \vert$ compared against prior two months via `LAG`. | 5 months flagged: `2025-03`, `2025-04`, `2025-05`, `2025-06`, and `2025-11`. | 

## 5. Review Workflow, Concurrency, and Integrity

* Immutable Source Data: Review actions never alter original price observations.

* Triggers:

  * A `BEFORE` trigger automatically stamps the reviewer and resolution timestamp while blocking any modification to already-resolved cases.

  * An `AFTER` trigger writes the corresponding entry to `audit_log` within the same transaction, even for direct `psql` updates.

* Concurrency Control: Operates under `READ COMMITTED` isolation using row-level locks (`UPDATE ... WHERE status = 'open'`). Competing sessions wait for the first commit, re-evaluate the condition, and prevent duplicate resolutions.

* Rollback Safety: Forced transaction errors immediately after case updates confirm that both the case status and audit log roll back atomically.

## 6. Security, Performance, and Recovery

### Role-Based Access Control

| Role | Permissions | 
| ----- | ----- | 
| `mp_analyst` | Read-only access to reports and `case_status`; cannot create or modify reviews. | 
| `mp_reviewer` | Read access plus permission to open and resolve review cases; cannot alter observations or `audit_log`. | 
| `mp_importer` | Read and insert source data, and refresh `monthly_price`; cannot update existing prices. | 

Passwords are supplied exclusively via environment variables and are never committed to the repository.

### Query Performance

Adding a composite index on `monthly_price(commodity_id, market_id, month)` significantly improved market comparison execution speed (verified via `EXPLAIN ANALYZE`):

* Before Index: Sequential scans of 66,125 rows (nested loop join) — 47.0 ms

* After Index: Index scans on both sides (nested loop join) — 0.08 ms

### Backup and Recovery

Full logical backup and restore (`pg_dump` / `pg_restore`) into a fresh database verified identical row counts and review histories. Crash durability is backed by PostgreSQL's Write-Ahead Log (WAL).

## 7. Data Ethics and Limitations

* Coverage Scope: Only 129 of 327 listed markets have price records, 85 have records in 2025, and 21 contain the target lentil series in 2025. Analytical results apply strictly to Ajeber and Deder and should not be generalized to their regions or Ethiopia as a whole.

* Data Quality: Repeated flat prices (such as Deder's unchanged price from January to March 2025) may mask actual market movement despite being flagged as `actual`.

* Test Isolation: Automated tests execute against a separate test database, and demonstration cases are explicitly flagged with `is_test = true`.

## 8. Setup and Usage

### Prerequisites

* PostgreSQL 16 (run setup as a PostgreSQL superuser)

* Python 3.10+

* Git Bash (required on Windows to execute `.sh` scripts)

### Installation and Execution

```
# 1. Install Python dependencies
pip install -r requirements.txt

# 2. Configure role passwords (never commit these values)
export ANALYST_PW=choose_password
export REVIEWER_PW=choose_password
export IMPORTER_PW=choose_password

# 3. Initialize schema, roles, and import course datasets
bash scripts/setup.sh

# 4. Add performance index and compare EXPLAIN ANALYZE plans
psql -d market_monitor -f sql/05_explain.sql

# 5. Launch the interactive CLI (use PGUSER=analyst for read-only mode)
PGUSER=reviewer python app/app.py

# 6. Run the automated test suite (20 tests against an isolated test DB)
pytest -v tests

# 7. Run backup and verified restore
bash scripts/backup_restore.sh

```

Note: If `psql` or `pytest` cannot connect to your local PostgreSQL instance, set `PGHOST` and `PGUSER` in your environment before running the commands above.

## 9. Repository Structure

| Path | Description | 
| ----- | ----- | 
| `sql/` | Schema definitions, materialized views, triggers, roles, query plans, and report queries | 
| `app/` | Data ingestion pipeline (`import_data.py`), core logic (`core.py`), and CLI menu (`app.py`) | 
| `scripts/` | Automated setup (`setup.sh`) and backup/restore verification (`backup_restore.sh`) | 
| `tests/` | 20 automated `pytest` tests organized by subsystem (one file per group member) | 
| `evidence/` | Saved execution outputs and verification logs | 
| `data/` | Unmodified WFP course CSV files and `Data_Source.txt` | 
| `docs/` | ER diagram (`er.png`) and project documentation | 

## 10. Team Contributions

All 20 automated tests pass. Saved run outputs are available in the `evidence/` directory.

| Member | Name | Database Contribution | Primary Files | Test File | 
| ----- | ----- | ----- | ----- | ----- | 
| 1 | Abdurahman Hussein | Tables, keys, constraints, ER diagram, normalization | `sql/01_tables.sql`, `docs/er.png` | `tests/test_1_schema.py` | 
| 2 | Bethelhem Gebretnsae | Repeatable import, rejected rows (`JSONB`) | `app/import_data.py`, `scripts/setup.sh` | `tests/test_2_import.py` | 
| 3 | Bikila Garedow | Materialized view, four reports, relational algebra | `sql/02_summary.sql`, `sql/reports/1`–`4` | `tests/test_3_reports.py` | 
| 4 | Lami Ararso | Group rule query and CLI menu | `sql/reports/5_group_rule.sql`, `app/app.py` | `tests/test_4_group_rule.py` | 
| 5 | Sara Eyob | Review cases, triggers, audit log, concurrency | `sql/03_review.sql`, `app/core.py` | `tests/test_5_review.py` | 
| 6 | Yared Cheru | Roles, index and query plan, backup and restore | `sql/04_roles.sql`, `sql/05_explain.sql`, `scripts/backup_restore.sh` | `tests/test_6_access.py` | 

## 11. Data Attribution and License

* Source: World Food Programme (WFP) Price Database via Humanitarian Data Exchange (HDX)

  https://data.humdata.org/dataset/wfp-food-prices-for-ethiopia

* License: Creative Commons Attribution 3.0 IGO (CC BY 3.0 IGO)

  https://creativecommons.org/licenses/by/3.0/igo/

* The source CSV files are used unmodified. See `data/Data_Source.txt` for full details.