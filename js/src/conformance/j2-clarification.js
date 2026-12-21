// J2's observable decision evidence. Grounding and consistency are checked;
// the checker cannot establish the semantic truth or completeness of a claim.
import { readFileSync } from 'node:fs'

import Ajv2020 from 'ajv/dist/2020.js'

const schema = JSON.parse(readFileSync(new URL('../../../src/determinagent/spec/j2-clarification-reply.schema.json', import.meta.url), 'utf8'))
const validate = new Ajv2020({ allErrors: true, strict: false }).compile(schema)
const sourcePath = /^\/(?:payload\/spec\/(?:behavior|constraints\/(?:0|[1-9]\d*)|params\/(?:0|[1-9]\d*)\/(?:type|description)|returns\/(?:type|description))|clarifications\/(?:0|[1-9]\d*)\/(?:answer|chosen_alternative))$/u

const normalized = (text) => text.normalize('NFKC').replaceAll('\u2019', "'").toLowerCase().replace(/\s+/gu, ' ').trim()
const object = (value) => value !== null && typeof value === 'object' && !Array.isArray(value)

// JSON numbers share JavaScript numeric equality: 1 and 1.0 are equal, but
// booleans are distinct. Object key order never changes an outcome.
function same(a, b) {
  if (a === b) return true
  if (a === null || b === null || typeof a !== typeof b) return false
  if (Array.isArray(a) || Array.isArray(b)) {
    return Array.isArray(a) && Array.isArray(b) && a.length === b.length && a.every((v, i) => same(v, b[i]))
  }
  if (typeof a !== 'object') return false
  const keys = Object.keys(a)
  return keys.length === Object.keys(b).length && keys.every((k) => Object.hasOwn(b, k) && same(a[k], b[k]))
}

function jsonValue(value, depth = 0) {
  if (depth > 32) return false
  if (value === null || ['string', 'boolean'].includes(typeof value)) return true
  if (typeof value === 'number') return Number.isFinite(value)
  if (Array.isArray(value)) return value.every((item) => jsonValue(item, depth + 1))
  return object(value) && [Object.prototype, null].includes(Object.getPrototypeOf(value)) &&
    Object.values(value).every((item) => jsonValue(item, depth + 1))
}

function atPath(request, path) {
  let value = request
  for (const part of path.slice(1).split('/')) {
    if (value === null || typeof value !== 'object' || !Object.hasOwn(value, part)) return undefined
    value = value[part]
  }
  return value
}

function outcome(example) {
  if (Object.hasOwn(example, 'returns') && !Object.hasOwn(example, 'throws')) return { returns: example.returns }
  if (typeof example.throws === 'string' && !Object.hasOwn(example, 'returns')) return { throws: example.throws }
  return null
}

/** Problems in a bounded reply; no witness or generated module is executed. */
export function problems(reply, request) {
  if (!validate(reply)) return validate.errors.map((e) => `reply does not match J2 decision schema: ${e.instancePath || '/'} ${e.message}`)
  const spec = request?.payload?.spec
  if (!object(spec) || !Array.isArray(spec.params) || spec.params.some((param) => !object(param))) {
    return ['J2 decision check requires a visible function specification with parameter objects']
  }
  if (spec.examples !== undefined && (!Array.isArray(spec.examples) ||
    spec.examples.some((example) => !object(example) || !Array.isArray(example.args)))) {
    return ['J2 visible examples must be an array of example objects with argument arrays']
  }
  if (request.clarifications !== undefined && (!Array.isArray(request.clarifications) ||
    request.clarifications.some((item) => !object(item) || !object(item.question)))) {
    return ['J2 clarification history must be an array of objects with questions']
  }
  const result = []
  if (!jsonValue(reply)) return ['J2 decision evidence must contain only finite JSON values within 32 nesting levels']
  if (JSON.stringify(reply.decision).length > 8000) result.push('J2 decision evidence exceeds 8,000 characters')
  const { decision, code, assumptions, questions } = reply
  if (decision.settled.length + decision.open.length > 5) result.push('J2 decision evidence may contain at most five settled and open decisions combined')
  if (decision.mode === 'implement') {
    if (!code.trim() || questions.length || decision.open.length) result.push('implement requires a module and no open decisions or questions')
    if (!decision.settled.length) result.push('implement needs at least one grounded settled decision')
  } else {
    if (code.trim() || assumptions.length || !decision.open.length || !questions.length) result.push('clarify requires open decisions and questions, with empty code and assumptions')
  }

  const topics = new Set()
  for (const item of [...decision.settled, ...decision.open]) {
    const topic = normalized(item.topic)
    if (topics.has(topic)) result.push(`decision topic is repeated or both settled and open: ${item.topic}`)
    topics.add(topic)
    const { path, quote } = item.source
    if (!sourcePath.test(path)) result.push(`decision source is not an allowed visible text field: ${path}`)
    else {
      const source = atPath(request, path)
      if (typeof source !== 'string' || !source.includes(quote)) result.push(`decision quote does not occur verbatim at ${path}`)
    }
  }

  const answered = new Set((request.clarifications ?? [])
    .filter((item) => (typeof item.answer === 'string' && item.answer.trim()) ||
      (typeof item.chosen_alternative === 'string' && item.chosen_alternative.trim()))
    .map((item) => item.question?.text).filter((text) => typeof text === 'string').map(normalized))
  const questionTexts = new Set()
  for (const question of questions) {
    const text = normalized(question.text)
    if (questionTexts.has(text)) result.push('clarification questions must not repeat one another')
    if (answered.has(text)) result.push('clarification repeats a question that already has an answer')
    questionTexts.add(text)
    if (new Set(question.alternatives.map(normalized)).size !== question.alternatives.length) result.push('clarification alternatives must be distinct')
  }

  const mapped = new Set()
  for (const item of decision.open) {
    const index = item.question_index
    if (index >= questions.length || mapped.has(index)) result.push('each open decision must map to one distinct existing question')
    mapped.add(index)
    const alternatives = questions[index]?.alternatives
    const { args, outcomes } = item.witness
    if (alternatives && alternatives.length !== outcomes.length) result.push('witness outcomes must correspond one-to-one with question alternatives')
    if (outcomes.some((value, i) => outcomes.slice(0, i).some((other) => same(value, other)))) result.push('witness alternatives must produce distinct outcomes')
    const requiredArity = spec.params.reduce((n, param, i) => param.optional === true ? n : i + 1, 0)
    if (args.length < requiredArity || args.length > spec.params.length) result.push('witness arguments do not match the declared parameter arity')
    const matches = (spec.examples ?? []).filter((example) => same(example.args, args)).map(outcome).filter((value) => value !== null)
    const distinct = matches.filter((value, i) => !matches.slice(0, i).some((other) => same(value, other)))
    if (distinct.length === 1) result.push('witness input is already settled by a visible example; choose a genuinely unresolved input')
    else if (distinct.length > 1 && !distinct.every((value) => outcomes.some((other) => same(value, other)))) {
      result.push('a conflicting visible-example witness must retain each observed outcome')
    }
  }
  if (mapped.size !== questions.length || decision.open.length !== questions.length) result.push('open decisions and questions must have a one-to-one correspondence')
  return result
}
