-- Market comparison: months where BOTH markets have a price (A minus B).
WITH p AS (
  SELECT market_id, month, price, priceflag, obs_ids FROM mp.monthly_price
  WHERE commodity_id = %(commodity)s AND unit = %(unit)s
    AND pricetype = %(pricetype)s AND currency = %(currency)s
    AND priceflag = ANY(%(flags)s)
    AND month BETWEEN %(start)s AND %(end)s
)
SELECT a.month, a.price AS price_a, b.price AS price_b,
       a.price - b.price AS difference,
       a.obs_ids || b.obs_ids AS obs_ids,
       count(*) OVER () AS matched_months
FROM p a
JOIN p b ON b.month = a.month AND b.market_id = %(market_b)s
WHERE a.market_id = %(market_a)s
ORDER BY a.month;
