import { test, expect } from 'vitest'
import { readFileSync } from 'node:fs'
import { parse } from 'yaml'
import { validate, ContractError } from '../../src/api/validate'
const paths = parse(readFileSync('../docs/api/openapi.yaml', 'utf8')).paths
const recipe = paths['/api/v1/recipes']['post'].responses[201].content['application/json'].example
for (const [path, methods] of Object.entries(paths)) {
    for (const [code, resp] of Object.entries(Object.values(methods)[0].responses)) {
        if (code.startsWith('2') && resp.content) {
            const { schema, example } = resp.content['application/json']
            test('пример ' + path, () => {
                expect(validate(schema.$ref.split('/').pop(), example)).toEqual(example)
            })
        }
    }
}
test('вид рецепта расширяем', () => {
    expect(validate('RecipeResponse', { ...recipe, kind: 'future' }).kind).toBe('future')
})
test.each(['title', 'ingredient_names', 'nutrition_per_portion'])(
    'переименование %s обнаруживается',
    (key) => {
        const broken = { ...recipe, renamed: recipe[key] }
        delete broken[key]
        expect(() => validate('RecipeResponse', broken)).toThrow(ContractError)
    },
)
