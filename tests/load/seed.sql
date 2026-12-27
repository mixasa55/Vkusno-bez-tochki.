WITH added AS (
 INSERT INTO recipe(title,kind,servings,cooking_time_min)
 SELECT 'load-'||n,'everyday',2,35 FROM generate_series(1,%s) n RETURNING id
)
INSERT INTO recipe_ingredient
 SELECT added.id,ingredient_id,position,amount_g FROM added CROSS JOIN recipe_ingredient
 WHERE recipe_id='00000000-0000-4000-8000-000000000001'
