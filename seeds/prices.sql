WITH batch AS (
 INSERT INTO price_snapshot(collected_at,valid_until,source_status)
 VALUES(now(),now()+interval '1 hour','ok') RETURNING id
)
INSERT INTO price(snapshot_id,store_product_id,value)
 SELECT batch.id,p.id,v.rub+CASE WHEN s.name='У парка' THEN 5 ELSE 0 END
 FROM batch CROSS JOIN store_product p JOIN store s ON s.id=p.store_id
 JOIN (VALUES ('ing-chicken',329),('ing-rice',89),('ing-oil',139),
 ('ing-tomato',119),('ing-egg',99),('ing-cheese',209)) v(id,rub) ON v.id=p.ingredient_id
 WHERE s.name IN ('У дома','У парка');
