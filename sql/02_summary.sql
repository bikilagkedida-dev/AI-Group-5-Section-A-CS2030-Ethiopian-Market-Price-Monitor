SET search_path = mp;

-- Monthly summary of every series. Refreshed after each import.
CREATE MATERIALIZED VIEW monthly_price AS
SELECT commodity_id, unit, pricetype, currency, priceflag, market_id,
       date_trunc('month', obs_date)::date AS month,
       avg(price)::numeric(14,2)           AS price,
       array_agg(obs_id ORDER BY obs_id)   AS obs_ids
FROM observation
GROUP BY commodity_id, unit, pricetype, currency, priceflag, market_id,
         date_trunc('month', obs_date);

CREATE FUNCTION refresh_monthly() RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = mp, pg_temp AS $$
BEGIN
  REFRESH MATERIALIZED VIEW monthly_price;
END $$;
