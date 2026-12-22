#!/usr/bin/env node
// One JSON {reply, request} on stdin -> JSON array of decision problems.
import { readFileSync, realpathSync } from 'node:fs'
import { fileURLToPath } from 'node:url'

import { problems } from '../src/conformance/j2-clarification.js'

export function main({ stdin = () => readFileSync(0, 'utf8'), out = process.stdout, err = process.stderr } = {}) {
  try {
    const input = JSON.parse(stdin())
    if (!input || typeof input !== 'object' || Array.isArray(input) || !Object.hasOwn(input, 'reply') || !Object.hasOwn(input, 'request')) {
      throw new Error('expected one object with reply and request')
    }
    out.write(`${JSON.stringify(problems(input.reply, input.request))}\n`)
    return 0
  } catch (error) {
    err.write(`${error.message}\n`)
    return 2
  }
}

if (process.argv[1] && realpathSync(process.argv[1]) === fileURLToPath(import.meta.url)) process.exitCode = main()
