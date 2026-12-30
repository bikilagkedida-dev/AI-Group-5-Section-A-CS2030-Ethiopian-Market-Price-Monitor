# Presentation and demo guide (Group 5)

## Before class
Run `scripts/setup.sh`, then `sql/05_explain.sql`. This gives a fresh database with no cases.

## Demo, in order
1. **Problem** (1 sentence): which price differences between Ajeber and Deder need a review?
2. **Group rule**: log in as `reviewer`, press 5. Result: 2025-03, 04, 05, 06, 11.
3. **Explain March**: gap 5256 > 3289 (Feb) and > 459 (Jan).
4. **Trace**: March obs_ids are Ajeber and Deder rows. Press 1, market 464: Deder is 14000 for Jan-Mar.
5. **Open case**: press 6, the Deder March obs_id, a reason, priority high, and `y` for demo case.
   File it again: the app shows the existing case.
6. **Queue and resolve**: press 7, then 8, decision `Follow up`, with a reason.
7. **Status**: exit, start again, press 9.
8. **Proof**: `pytest -v tests` (edge cases, concurrency, access), `evidence/plan_comparison.txt`,
   `bash scripts/backup_restore.sh`.

## Short answers to likely questions
- **Why is January/February never reported?** They do not have two earlier months in the range.
- **Why is October not reported?** Gap 578 is smaller than September (989).
- **Why is November reported when Deder is dearer?** The gap is an absolute difference.
- **What if two gaps are equal?** Not reported; the rule says "larger".
- **What if a price is missing?** The gap is NULL, and NULL is never larger. That month and
  the next two cannot be judged against it.
- **How do you stop two reviewers?** The first UPDATE locks the row. The second waits, then
  finds status is no longer 'open' and changes 0 rows (READ COMMITTED).
- **Why a trigger?** Resolutions made in psql are audited too.
- **What does WAL do?** The commit is on disk in the log before "success" is returned, so
  PostgreSQL can replay it after a crash.
- **Why did the index help?** Without it PostgreSQL reads all 66,125 rows; with it only the 12
  months it needs for each market.
