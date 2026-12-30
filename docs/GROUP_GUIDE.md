# Group guide: PostgreSQL, GitHub and 6 members

## A. Run on PostgreSQL (each member, own computer)
1. Install PostgreSQL 16, Python 3.10+ and Git. On Windows, use the **Git Bash** terminal and add
   `C:\Program Files\PostgreSQL\16\bin` to PATH.
2. Unzip the project, open a terminal in the folder, then:

       pip install -r requirements.txt
       export PGHOST=localhost PGUSER=postgres PGPASSWORD=your_postgres_password
       export ANALYST_PW=a_pass REVIEWER_PW=r_pass IMPORTER_PW=i_pass
       export PYTHON=python        # Windows; on Linux/macOS skip this line
       bash scripts/setup.sh
       psql -d market_monitor -f sql/05_explain.sql
       pytest -v tests             # expect 20 passed
       bash scripts/backup_restore.sh
       PGUSER=reviewer PGPASSWORD=r_pass python app/app.py

To start again: `dropdb market_monitor`, then run setup.sh.

## B. GitHub
Member 1, once: create an empty repository on github.com (no README), add the other five
members and the teacher (Settings > Collaborators). Then, in a NEW empty folder:

    git init -b main
    git remote add origin https://github.com/YOUR_NAME/market-monitor.git

Copy your files from the unzipped project into the same paths, then:

    git add README.md requirements.txt .gitignore data sql/01_tables.sql docs/er.png tests/conftest.py tests/test_1_schema.py
    git commit -m "Add tables, constraints and data"
    git push -u origin main

Members 2 to 6, one after another, each from their own account:

    git clone https://github.com/YOUR_NAME/market-monitor.git
    cd market-monitor
    # copy your files into the same paths
    git add <your files>
    git commit -m "Say what you added"
    git pull --rebase
    git push

| Member | Files to commit |
|---|---|
| 2 | app/import_data.py, scripts/setup.sh, tests/test_2_import.py |
| 3 | sql/02_summary.sql, sql/reports/1_* 2_* 2b_* 3_* 4_*, tests/test_3_reports.py |
| 4 | sql/reports/5_group_rule.sql, app/app.py, tests/test_4_group_rule.py, DEMO_GUIDE.md |
| 5 | sql/03_review.sql, app/core.py, tests/test_5_review.py |
| 6 | sql/04_roles.sql, sql/05_explain.sql, scripts/backup_restore.sh, tests/test_6_access.py, evidence, docs/Group5_SectionA_Report.docx, GROUP_GUIDE.md |

Run the tests only after all six have pushed, because the parts depend on each other.
Never commit passwords.

## C. What each member explains
| Member | Be ready to explain | Run your test |
|---|---|---|
| 1 | Why three source tables; candidate key; BCNF | pytest -v tests/test_1_schema.py |
| 2 | Why a second import adds nothing; rejected rows | pytest -v tests/test_2_import.py |
| 3 | Recursive query, EXCEPT, LAG, coverage, materialized view | pytest -v tests/test_3_reports.py |
| 4 | Group rule, ties, missing months | pytest -v tests/test_4_group_rule.py |
| 5 | One open case, trigger, row lock, rollback | pytest -v tests/test_5_review.py |
| 6 | Three roles, index plan, restore, WAL | pytest -v tests/test_6_access.py |
