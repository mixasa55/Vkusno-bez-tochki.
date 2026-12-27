import { readFileSync, writeFileSync } from 'node:fs'
import { parse } from 'yaml'
const spec = parse(readFileSync(new URL('../../docs/api/openapi.yaml', import.meta.url), 'utf8'))
const defs = spec.components.schemas
delete defs.RecipeKind.enum
const output =
    '// Generated from docs/api/openapi.yaml by npm run schemas.\nexport default ' +
    JSON.stringify(defs, null, 2).replaceAll('#/components/schemas/', '#/$defs/') +
    '\n'
writeFileSync(new URL('../src/api/schemas.js', import.meta.url), output)
