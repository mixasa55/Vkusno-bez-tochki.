import Ajv from 'ajv/dist/2020.js'
import formats from 'ajv-formats'
import defs from './schemas'
const ajv = new Ajv({ strict: false })
formats(ajv)
const checks = new Map()
export class ContractError extends Error {
    constructor() {
        super('Формат ответа изменился. Обновите страницу или сообщите об ошибке.')
    }
}
export function validate(name, data) {
    if (!checks.has(name)) checks.set(name, ajv.compile({ $defs: defs, $ref: '#/$defs/' + name }))
    if (!checks.get(name)(data)) throw new ContractError()
    return data
}
