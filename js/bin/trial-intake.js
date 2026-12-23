#!/usr/bin/env node
// JSON {request, plan} -> local demo intake assessment; no inference or execution.
import { readFileSync, realpathSync } from 'node:fs'
import { fileURLToPath } from 'node:url'

import { assess, validatePlan } from '../src/intake.js'

export function main({ stdin = () => readFileSync(0, 'utf8'), out = process.stdout, err = process.stderr } = {}) {
  try {
    const input = JSON.parse(stdin())
    if (!input || typeof input !== 'object' || Array.isArray(input) || !Object.hasOwn(input, 'plan')) {
      throw new Error('Expected an object with plan')
    }
    const answer = input.operation === 'validate' ? validatePlan(input.plan) : assess(input.request, input.plan)
    out.write(`${JSON.stringify(answer)}\n`)
    return 0
  } catch {
    err.write('Could not assess the intake JSON\n')
    return 2
  }
}

if (process.argv[1] && realpathSync(process.argv[1]) === fileURLToPath(import.meta.url)) process.exitCode = main()
