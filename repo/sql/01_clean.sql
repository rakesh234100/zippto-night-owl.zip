-- All timestamps end up in IST. legacy_pos stamps UTC (trailing Z); app stamps IST.
CREATE OR REPLACE TABLE raw AS SELECT * FROM read_csv('data/raw/orders.csv', header=true,
  types={'created_at':'VARCHAR'});
CREATE OR REPLACE TABLE typed AS SELECT * EXCLUDE(city, created_at),
  CASE lower(trim(city)) WHEN 'bombay' THEN 'Mumbai' WHEN 'mumbai' THEN 'Mumbai'
    WHEN 'bengaluru' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru'
    WHEN 'gurugram' THEN 'Gurugram' WHEN 'gurgaon' THEN 'Gurugram'
    WHEN 'hyderabad' THEN 'Hyderabad' WHEN 'hyd' THEN 'Hyderabad' END AS city,
  replace(replace(created_at,'T',' '),'Z','')::TIMESTAMP
    + CASE WHEN source_system='legacy_pos' THEN INTERVAL 330 MINUTE ELSE INTERVAL 0 MINUTE END AS ist
FROM raw;
-- one row per (order_id, status); copies are identical apart from city spelling / clock
CREATE OR REPLACE TABLE dedup AS SELECT * FROM typed
  QUALIFY row_number() OVER (PARTITION BY order_id, status ORDER BY source_system)=1;
CREATE OR REPLACE TABLE clean AS SELECT * FROM dedup WHERE NOT is_test;
CREATE OR REPLACE TABLE refunds AS SELECT regexp_replace(order_id,'-R$','') AS order_id,
  -sum(gmv) AS refund FROM clean WHERE status='REFUNDED' GROUP BY 1;
CREATE OR REPLACE TABLE stores AS SELECT * FROM 'data/raw/stores.csv';
CREATE OR REPLACE TABLE rider_cost AS SELECT * FROM 'data/raw/cost_rider_by_hour.csv';
CREATE OR REPLACE TABLE exp AS SELECT * FROM 'data/raw/experiment_assignment.csv';
-- refunds are attributed to the PARENT order's time (refund rows are stamped +6h)
CREATE OR REPLACE TABLE orders AS
SELECT c.order_id, c.customer_id, c.store_id, c.city, c.ist, hour(c.ist) AS hr,
  hour(c.ist)<4 AS is_night, c.ist>=TIMESTAMP '2026-09-28' AS post,
  c.gmv, c.discount, c.delivery_fee, coalesce(r.refund,0) AS refund,
  (c.delivered_minutes<=c.promised_minutes)::INT AS on_time, c.delivered_minutes,
  e.experiment_group AS grp,
  (0.22*(c.gmv-c.discount)+c.delivery_fee)::DOUBLE AS net_rev, k.rider_cost_per_order AS rider, 7.0::DOUBLE AS packaging
FROM clean c LEFT JOIN refunds r USING(order_id)
JOIN rider_cost k ON k.hour=hour(c.ist) LEFT JOIN exp e USING(customer_id)
WHERE c.status='DELIVERED';
-- every night-enabled store x every night since launch, including empty ones
CREATE OR REPLACE TABLE store_nights AS
SELECT s.store_id, s.city, d::DATE AS night, 2300.0::DOUBLE AS cost, count(o.order_id) AS n
FROM stores s CROSS JOIN range(DATE '2026-09-28', DATE '2026-11-23', INTERVAL 1 DAY) t(d)
LEFT JOIN orders o ON o.store_id=s.store_id AND o.is_night AND o.ist::DATE=d::DATE
WHERE s.night_enabled GROUP BY ALL;
-- store cost spread over that store-night's orders
CREATE OR REPLACE TABLE fact AS
SELECT o.*, coalesce(sn.cost/sn.n,0) AS store_cost,
  net_rev-rider-packaging-coalesce(sn.cost/sn.n,0) AS cm
FROM orders o LEFT JOIN store_nights sn
  ON o.is_night AND sn.store_id=o.store_id AND sn.night=o.ist::DATE;
