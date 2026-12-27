BEGIN;
CREATE TEMP TABLE sample (LIKE price_snapshot INCLUDING DEFAULTS);
INSERT INTO sample(collected_at,valid_until,source_status)
 SELECT t,t+interval '1 hour','ok'
 FROM generate_series(now()-interval '9999 hours', now(),interval '1 hour') t;
ANALYZE sample;
EXPLAIN ANALYZE SELECT id FROM sample WHERE source_status<>'failed' AND collected_at<=now()
 AND valid_until>now() ORDER BY collected_at DESC LIMIT 1;
CREATE INDEX latest ON sample(valid_until) WHERE source_status<>'failed';
EXPLAIN ANALYZE SELECT id FROM sample WHERE source_status<>'failed' AND collected_at<=now()
 AND valid_until>now() ORDER BY collected_at DESC LIMIT 1;
CREATE TEMP TABLE composition (LIKE recipe_ingredient);
INSERT INTO composition SELECT gen_random_uuid(),'ing-'||(i%1000),1,100
 FROM generate_series(1,10000) i;
ANALYZE composition;
EXPLAIN ANALYZE SELECT recipe_id FROM composition WHERE ingredient_id='ing-5';
CREATE INDEX product ON composition(ingredient_id,recipe_id);
EXPLAIN ANALYZE SELECT recipe_id FROM composition WHERE ingredient_id='ing-5';
ROLLBACK;
