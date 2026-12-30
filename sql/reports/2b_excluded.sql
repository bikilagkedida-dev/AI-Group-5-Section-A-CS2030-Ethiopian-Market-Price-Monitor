-- Excluded months = all months EXCEPT months where both markets have a price.
WITH RECURSIVE months(month) AS (
  SELECT %(start)s::date
  UNION ALL
  SELECT (month + interval '1 month')::date FROM months
  WHERE month < %(end)s::date
)
SELECT month FROM months
EXCEPT
SELECT month FROM mp.monthly_price
WHERE commodity_id = %(commodity)s AND unit = %(unit)s
  AND pricetype = %(pricetype)s AND currency = %(currency)s
  AND priceflag = ANY(%(flags)s)
  AND market_id IN (%(market_a)s, %(market_b)s)
GROUP BY month
HAVING count(DISTINCT market_id) = 2
ORDER BY month;
