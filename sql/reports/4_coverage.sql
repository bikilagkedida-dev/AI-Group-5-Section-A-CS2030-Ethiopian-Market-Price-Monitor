-- Coverage: months with a price for every market in the area (zero included).
SELECT k.market_id, k.market, k.admin1,
       count(DISTINCT p.month) AS months,
       (SELECT count(*) FROM generate_series(%(start)s::date, %(end)s::date,
               interval '1 month')) AS months_in_range,
       count(DISTINCT p.month) FILTER (WHERE p.priceflag = 'actual')           AS actual,
       count(DISTINCT p.month) FILTER (WHERE p.priceflag = 'aggregate')        AS aggregate,
       count(DISTINCT p.month) FILTER (WHERE p.priceflag = 'actual,aggregate') AS actual_aggregate
FROM mp.market k
LEFT JOIN mp.monthly_price p
  ON p.market_id = k.market_id
 AND p.commodity_id = %(commodity)s AND p.unit = %(unit)s
 AND p.pricetype = %(pricetype)s AND p.currency = %(currency)s
 AND p.priceflag = ANY(%(flags)s)
 AND p.month BETWEEN %(start)s AND %(end)s
WHERE k.admin1 = ANY(%(areas)s)
GROUP BY k.market_id, k.market, k.admin1
ORDER BY months DESC, k.market;
