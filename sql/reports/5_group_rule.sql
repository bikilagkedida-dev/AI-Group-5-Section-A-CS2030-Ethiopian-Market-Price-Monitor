-- GROUP 5 RULE: report a month when its price gap is larger than the gap in
-- EACH of the two preceding calendar months. All three months need both prices.
WITH RECURSIVE months(month) AS (
  SELECT %(start)s::date
  UNION ALL
  SELECT (month + interval '1 month')::date FROM months
  WHERE month < %(end)s::date
),
p AS (
  SELECT market_id, month, price, obs_ids FROM mp.monthly_price
  WHERE commodity_id = %(commodity)s AND unit = %(unit)s
    AND pricetype = %(pricetype)s AND currency = %(currency)s
    AND priceflag = ANY(%(flags)s)
),
gaps AS (   -- one row per calendar month; gap is NULL if a price is missing
  SELECT m.month, a.price AS price_a, b.price AS price_b,
         abs(a.price - b.price) AS gap, a.obs_ids || b.obs_ids AS obs_ids
  FROM months m
  LEFT JOIN p a ON a.month = m.month AND a.market_id = %(market_a)s
  LEFT JOIN p b ON b.month = m.month AND b.market_id = %(market_b)s
),
x AS (
  SELECT *, lag(gap, 1) OVER (ORDER BY month) AS gap_1_before,
            lag(gap, 2) OVER (ORDER BY month) AS gap_2_before
  FROM gaps
)
SELECT month, price_a, price_b, gap, gap_1_before, gap_2_before, obs_ids
FROM x
WHERE gap > gap_1_before AND gap > gap_2_before   -- NULL is never "larger"
ORDER BY month;
