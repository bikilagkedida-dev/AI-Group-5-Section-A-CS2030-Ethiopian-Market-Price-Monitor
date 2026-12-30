-- Plan comparison for the market comparison report (same data, same parameters).
\set q 'SELECT a.month, a.price - b.price AS diff FROM mp.monthly_price a JOIN mp.monthly_price b ON b.month = a.month AND b.market_id = 464 AND b.commodity_id = 108 AND b.unit = ''100 KG'' AND b.pricetype = ''Retail'' AND b.currency = ''ETB'' AND b.priceflag = ''actual'' WHERE a.market_id = 489 AND a.commodity_id = 108 AND a.unit = ''100 KG'' AND a.pricetype = ''Retail'' AND a.currency = ''ETB'' AND a.priceflag = ''actual'' AND a.month BETWEEN ''2025-01-01'' AND ''2025-12-01'' ORDER BY a.month'
DROP INDEX IF EXISTS mp.monthly_price_series;
ANALYZE mp.monthly_price;
\echo '===== BEFORE index'
EXPLAIN ANALYZE :q;
\echo '===== result before'
:q;
CREATE INDEX monthly_price_series ON mp.monthly_price (commodity_id, market_id, month);
ANALYZE mp.monthly_price;
\echo '===== AFTER index'
EXPLAIN ANALYZE :q;
\echo '===== result after'
:q;
