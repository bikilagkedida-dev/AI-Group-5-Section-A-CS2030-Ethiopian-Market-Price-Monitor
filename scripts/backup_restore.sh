#!/usr/bin/env bash
# Back up, restore into a second database, and compare. Run as superuser.
set -euo pipefail
SRC=${1:-market_monitor}
DST=${SRC}_restore
pg_dump -Fc -d "$SRC" -f /tmp/$SRC.dump
dropdb --if-exists "$DST"
createdb "$DST"
pg_restore --exit-on-error -d "$DST" /tmp/$SRC.dump

COUNTS="SELECT 'market' t, count(*) FROM mp.market
 UNION ALL SELECT 'commodity', count(*) FROM mp.commodity
 UNION ALL SELECT 'observation', count(*) FROM mp.observation
 UNION ALL SELECT 'review_case', count(*) FROM mp.review_case
 UNION ALL SELECT 'audit_log', count(*) FROM mp.audit_log
 UNION ALL SELECT 'monthly_price', count(*) FROM mp.monthly_price ORDER BY 1"
HISTORY="SELECT c.case_id, c.obs_id, a.decision, a.reviewer, a.resolved_at
 FROM mp.review_case c LEFT JOIN mp.audit_log a USING (case_id) ORDER BY 1"
for db in "$SRC" "$DST"; do
  psql -d "$db" -c "$COUNTS" -c "$HISTORY" > /tmp/$db.txt
done
echo "--- $SRC"; cat /tmp/$SRC.txt
echo "--- $DST"; cat /tmp/$DST.txt
diff /tmp/$SRC.txt /tmp/$DST.txt && echo "RESTORE VERIFIED: outputs are identical"
