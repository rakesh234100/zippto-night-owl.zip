# Answer table

## Q1
```
 delivered_orders
           316981
```
```sql
-- Q1
SELECT count(*) AS delivered_orders FROM orders;
```

## Q2
```
     city     net_gmv
Bengaluru 32123771.74
   Mumbai 29164027.49
 Gurugram 17017372.66
Hyderabad 16815852.52
```
```sql
-- Q2
SELECT city, round(sum(gmv-refund),2) AS net_gmv FROM orders WHERE post GROUP BY 1 ORDER BY 2 DESC;
```

## Q3
```
 night_share_pct
           16.89
```
```sql
-- Q3
SELECT round(100*avg(is_night::INT),3) AS night_share_pct FROM orders WHERE post;
```

## Q4
```
 is_night    aov
     True 475.08
    False 575.30
```
```sql
-- Q4
SELECT is_night, round(avg(gmv),2) AS aov FROM orders WHERE post GROUP BY 1 ORDER BY 1 DESC;
```

## Q5
```
 is_night  on_time_pct
     True       80.312
    False       66.584
```
```sql
-- Q5
SELECT is_night, round(100*avg(on_time),3) AS on_time_pct FROM orders WHERE post GROUP BY 1 ORDER BY 1 DESC;
```

## Q6
```
 is_night      n  cm_per_order
     True  29343       -21.522
    False 144383        97.174
```
```sql
-- Q6 (empty store-nights are added to the night total)
SELECT is_night, count(*) AS n, round((sum(cm) - CASE WHEN is_night THEN
  (SELECT coalesce(sum(cost),0) FROM store_nights WHERE n=0) ELSE 0 END)/count(*),3) AS cm_per_order
FROM fact WHERE post GROUP BY 1 ORDER BY 1 DESC;
```

## Q7
```
     city  night_cm_per_order
Hyderabad             -52.143
 Gurugram             -50.655
   Mumbai              -9.408
Bengaluru              -1.769
```
```sql
-- Q7
WITH a AS (SELECT city, sum(net_rev-rider-packaging) AS v, count(*) AS n FROM orders WHERE post AND is_night GROUP BY 1),
s AS (SELECT city, sum(cost) AS c FROM store_nights GROUP BY 1)
SELECT city, round((v-c)/n,3) AS night_cm_per_order FROM a JOIN s USING(city) ORDER BY 2;
```

## Q8
```
 repeat_pct  night_customers
     85.716             8968
```
```sql
-- Q8
SELECT round(100*avg((n>=2)::INT),3) AS repeat_pct, count(*) AS night_customers FROM
 (SELECT customer_id, count(*) AS n FROM orders WHERE post AND is_night GROUP BY 1);
```

## Q9
```
 is_night  refund_rate_pct
     True            2.719
    False            1.810
```
```sql
-- Q9
SELECT is_night, round(100*sum(refund)/sum(gmv),3) AS refund_rate_pct FROM orders WHERE post GROUP BY 1 ORDER BY 1 DESC;
```

## Q10
```
 duplicate_rows_removed
                   3702
```
```sql
-- Q10
SELECT (SELECT count(*) FROM typed)-(SELECT count(*) FROM dedup) AS duplicate_rows_removed;
```

## Q11
```
 raw_utc_rows
       102224
```
```sql
-- Q11
SELECT count(*) AS raw_utc_rows FROM raw WHERE source_system='legacy_pos';
```

## Q12
```
          grp  users  night_orders  per_user  lift_pct
      control  20902         13589  0.650129     0.000
free_delivery  21098         15754  0.746706    14.855
```
```sql
-- Q12
WITH a AS (SELECT experiment_group AS grp, count(*) AS users FROM exp GROUP BY 1),
o AS (SELECT grp, count(*) AS night_orders FROM orders WHERE post AND is_night GROUP BY 1),
r AS (SELECT grp, users, night_orders, night_orders/users AS per_user FROM a JOIN o USING(grp))
SELECT *, round(100*(per_user/(SELECT per_user FROM r WHERE grp='control')-1),3) AS lift_pct FROM r ORDER BY grp;
```
