-- Large changes: at least the threshold, between two CONSECUTIVE months only.
WITH x AS (
  SELECT market_id, month, price, obs_ids,
         lag(month)   OVER w AS prev_month,
         lag(price)   OVER w AS prev_price,
         lag(obs_ids) OVER w AS prev_obs_ids
  FROM mp.monthly_price
  WHERE commodity_id = %(commodity)s AND unit = %(unit)s
    AND pricetype = %(pricetype)s AND currency = %(currency)s
    AND priceflag = ANY(%(flags)s)
    AND market_id IN (%(market_a)s, %(market_b)s)
    AND month BETWEEN %(start)s AND %(end)s
  WINDOW w AS (PARTITION BY market_id ORDER BY month)
)
SELECT k.market, x.prev_month, x.prev_price, x.month, x.price,
       x.price - x.prev_price AS change,
       round(100 * (x.price - x.prev_price) / x.prev_price, 1) AS change_pct,
       x.prev_obs_ids || x.obs_ids AS obs_ids
FROM x JOIN mp.market k USING (market_id)
WHERE x.prev_month = x.month - interval '1 month'   -- no gap between months
  AND abs(x.price - x.prev_price) >= x.prev_price * %(threshold)s / 100.0
ORDER BY k.market, x.month;
