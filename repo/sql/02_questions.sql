-- Q1
SELECT count(*) AS delivered_orders FROM orders;
-- Q2
SELECT city, round(sum(gmv-refund),2) AS net_gmv FROM orders WHERE post GROUP BY 1 ORDER BY 2 DESC;
-- Q3
SELECT round(100*avg(is_night::INT),3) AS night_share_pct FROM orders WHERE post;
-- Q4
SELECT is_night, round(avg(gmv),2) AS aov FROM orders WHERE post GROUP BY 1 ORDER BY 1 DESC;
-- Q5
SELECT is_night, round(100*avg(on_time),3) AS on_time_pct FROM orders WHERE post GROUP BY 1 ORDER BY 1 DESC;
-- Q6 (empty store-nights are added to the night total)
SELECT is_night, count(*) AS n, round((sum(cm) - CASE WHEN is_night THEN
  (SELECT coalesce(sum(cost),0) FROM store_nights WHERE n=0) ELSE 0 END)/count(*),3) AS cm_per_order
FROM fact WHERE post GROUP BY 1 ORDER BY 1 DESC;
-- Q7
WITH a AS (SELECT city, sum(net_rev-rider-packaging) AS v, count(*) AS n FROM orders WHERE post AND is_night GROUP BY 1),
s AS (SELECT city, sum(cost) AS c FROM store_nights GROUP BY 1)
SELECT city, round((v-c)/n,3) AS night_cm_per_order FROM a JOIN s USING(city) ORDER BY 2;
-- Q8
SELECT round(100*avg((n>=2)::INT),3) AS repeat_pct, count(*) AS night_customers FROM
 (SELECT customer_id, count(*) AS n FROM orders WHERE post AND is_night GROUP BY 1);
-- Q9
SELECT is_night, round(100*sum(refund)/sum(gmv),3) AS refund_rate_pct FROM orders WHERE post GROUP BY 1 ORDER BY 1 DESC;
-- Q10
SELECT (SELECT count(*) FROM typed)-(SELECT count(*) FROM dedup) AS duplicate_rows_removed;
-- Q11
SELECT count(*) AS raw_utc_rows FROM raw WHERE source_system='legacy_pos';
-- Q12
WITH a AS (SELECT experiment_group AS grp, count(*) AS users FROM exp GROUP BY 1),
o AS (SELECT grp, count(*) AS night_orders FROM orders WHERE post AND is_night GROUP BY 1),
r AS (SELECT grp, users, night_orders, night_orders/users AS per_user FROM a JOIN o USING(grp))
SELECT *, round(100*(per_user/(SELECT per_user FROM r WHERE grp='control')-1),3) AS lift_pct FROM r ORDER BY grp;
