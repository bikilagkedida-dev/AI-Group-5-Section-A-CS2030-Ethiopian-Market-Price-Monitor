-- Price history: every month of the range, also months with no price.
WITH RECURSIVE months(month) AS (
  SELECT %(start)s::date
  UNION ALL
  SELECT (month + interval '1 month')::date FROM months
  WHERE month < %(end)s::date
)
SELECT m.month, p.price, p.priceflag, p.obs_ids,
       CASE WHEN p.price IS NULL THEN 'MISSING' ELSE '' END AS note
FROM months m
LEFT JOIN mp.monthly_price p
  ON p.month = m.month AND p.market_id = %(market_a)s
 AND p.commodity_id = %(commodity)s AND p.unit = %(unit)s
 AND p.pricetype = %(pricetype)s AND p.currency = %(currency)s
 AND p.priceflag = ANY(%(flags)s)
ORDER BY m.month;
