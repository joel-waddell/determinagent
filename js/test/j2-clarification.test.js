import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import { test } from 'node:test'

import { problems } from '../src/conformance/j2-clarification.js'

function request() {
  return {
    request_id: 'example-only',
    payload: { spec: {
      name: 'bucket', params: [{ name: 'value', type: 'number' }], returns: { type: 'number' },
      behavior: 'Round the value to an integer. Exact halfway values need a policy.',
      constraints: ['Return a finite number.'], examples: [{ args: [2.1], returns: 2 }],
    } },
  }
}

const source = () => ({ path: '/payload/spec/behavior', quote: 'Exact halfway values need a policy.' })
const settled = () => ({ topic: 'integer result', source: { path: '/payload/spec/behavior', quote: 'Round the value to an integer.' } })
function ask() {
  return {
    decision: { mode: 'clarify', settled: [settled()], open: [{
      topic: 'halfway tie', source: source(), question_index: 0,
      witness: { args: [2.5], outcomes: [{ returns: 2 }, { returns: 3 }] },
    }] },
    code: '', assumptions: [],
    questions: [{ text: 'Should exact halfway values round toward the lower or upper integer?', alternatives: ['Lower integer', 'Upper integer'] }],
  }
}
function implement() {
  return {
    decision: { mode: 'implement', settled: [settled()], open: [] },
    code: 'export function bucket(value) { return Math.floor(value); }', assumptions: [], questions: [],
  }
}

function fails(change, pattern, changeRequest = () => {}) {
  const reply = ask(), req = request()
  change(reply)
  changeRequest(req)
  assert.match(problems(reply, req).join('\n'), pattern)
}

test('accepts grounded unresolved alternatives and an unseen differing witness', () => {
  assert.deepEqual(problems(ask(), request()), [])
})

test('accepts consistent implement shape without executing the code', () => {
  const reply = implement()
  reply.code = 'not executable JavaScript; code execution belongs to the existing checker'
  assert.deepEqual(problems(reply, request()), [])
})

test('grounding does not establish semantic sufficiency or completeness', () => {
  // The requirement explicitly leaves halfway values open. A model can still
  // declare implement and cite a true sentence. This gate is not a meaning oracle.
  assert.deepEqual(problems(implement(), request()), [])
  const reply = ask()
  reply.questions[0].text = 'Should I use blue or green formatting?'
  reply.questions[0].alternatives = ['Blue', 'Green']
  assert.deepEqual(problems(reply, request()), [])
})

test('rejects legacy and malformed evidence shapes instead of silently accepting missing evidence', () => {
  const reply = ask()
  delete reply.decision
  assert.match(problems(reply, request())[0], /schema/)
  assert.match(problems(null, request())[0], /schema/)
  fails((r) => { r.decision.open[0].reasoning = 'unsupported field' }, /schema/)
  fails((r) => { r.questions[0].text = ' \n ' }, /schema/)
})

test('rejects missing or forged source quotes and metadata pointers', () => {
  fails((r) => { r.decision.open[0].source.quote = 'Always round up.' }, /does not occur verbatim/)
  fails((r) => { r.decision.open[0].source.path = '/request_id'; r.decision.open[0].source.quote = 'example-only' }, /not an allowed/)
  fails((r) => { r.decision.open[0].source.path = '/payload/spec/params/99/description' }, /does not occur verbatim/)
  fails((r) => { r.decision.open[0].source.path = '/payload/spec/__proto__/behavior' }, /not an allowed/)
})

test('grounds specification constraints and prior answers at exact pointers', () => {
  const reply = implement(), req = request()
  reply.decision.settled[0].source = { path: '/payload/spec/constraints/0', quote: 'finite number' }
  assert.deepEqual(problems(reply, req), [])
  req.clarifications = [{ round: 1, question: { text: 'Tie policy?' }, answer: 'Use the lower integer.' }]
  reply.decision.settled[0].source = { path: '/clarifications/0/answer', quote: 'lower integer' }
  assert.deepEqual(problems(reply, req), [])
  req.clarifications[0] = { round: 1, question: { text: 'Tie policy?', alternatives: ['Lower', 'Upper'] }, chosen_alternative: 'Lower' }
  reply.decision.settled[0].source = { path: '/clarifications/0/chosen_alternative', quote: 'Lower' }
  assert.deepEqual(problems(reply, req), [])
})

test('enforces declared implement/clarify consistency and settled/open disjointness', () => {
  fails((r) => { r.decision.mode = 'implement' }, /implement requires/)
  fails((r) => { r.code = 'export function bucket() {}' }, /clarify requires/)
  fails((r) => { r.assumptions = ['Guess the tie policy'] }, /clarify requires/)
  fails((r) => { r.decision.open[0].topic = '  INTEGER   RESULT ' }, /both settled and open/)
  const reply = implement(); reply.decision.settled = []
  assert.match(problems(reply, request()).join('\n'), /at least one grounded/)
})

test('requires a bijection between open decisions and questions', () => {
  fails((r) => { r.decision.open[0].question_index = 1 }, /existing question/)
  fails((r) => { r.decision.open.push({ ...structuredClone(r.decision.open[0]), topic: 'another decision' }) }, /existing question/)
  fails((r) => { r.questions.push({ text: 'A second question?', alternatives: ['One', 'Two'] }) }, /one-to-one correspondence/)
})

test('rejects duplicate questions and exact normalized repeats of answered questions', () => {
  fails((r) => { r.questions.push(structuredClone(r.questions[0])) }, /repeat one another/)
  fails(() => {}, /already has an answer/, (req) => {
    req.clarifications = [{ question: { text: ' SHOULD EXACT HALFWAY VALUES ROUND TOWARD THE LOWER OR UPPER INTEGER? ' }, answer: 'Upper' }]
  })
  fails(() => {}, /already has an answer/, (req) => {
    req.clarifications = [{ question: { text: ask().questions[0].text }, chosen_alternative: 'Lower integer' }]
  })
  for (const value of [{ answer: '  \n\t ' }, { chosen_alternative: ' ' }]) {
    const req = request()
    req.clarifications = [{ question: { text: ask().questions[0].text }, ...value }]
    assert.deepEqual(problems(ask(), req), [], 'blank history must not suppress a needed question')
  }
})

test('requires distinct alternatives and their corresponding distinct outcomes', () => {
  fails((r) => { r.questions[0].alternatives = ['Lower integer', '  LOWER   INTEGER '] }, /alternatives must be distinct/)
  fails((r) => { r.questions[0].alternatives.push('Other') }, /correspond one-to-one/)
  fails((r) => { r.decision.open[0].witness.outcomes = [{ returns: { a: 1, b: 2 } }, { returns: { b: 2, a: 1 } }] }, /distinct outcomes/)
  fails((r) => { r.decision.open[0].witness.outcomes = [{ returns: 1 }, { returns: 1.0 }] }, /distinct outcomes/)
  const reply = ask(); reply.decision.open[0].witness.outcomes = [{ returns: true }, { returns: 1 }]
  assert.deepEqual(problems(reply, request()), [])
})

test('rejects visible-example witnesses, including equivalent JSON numbers', () => {
  fails((r) => { r.decision.open[0].witness.args = [2.1] }, /already settled/)
  fails((r) => { r.decision.open[0].witness.args = [1.0] }, /already settled/, (req) => {
    req.payload.spec.examples = [{ args: [1], returns: 1 }]
  })
  const reply = ask(), req = request()
  reply.decision.open[0].witness.args = [true]
  req.payload.spec.examples = [{ args: [1], returns: 1 }]
  assert.deepEqual(problems(reply, req), []) // bool and number do not match; types are not proved here
})

test('preserves contradictory visible outcomes instead of declaring that input settled', () => {
  const reply = ask(), req = request()
  req.payload.spec.examples = [{ args: [2.5], returns: 2 }, { args: [2.5], returns: 3 }]
  assert.deepEqual(problems(reply, req), [])
  reply.decision.open[0].witness.outcomes = [{ returns: 2 }, { returns: 4 }]
  assert.match(problems(reply, req).join('\n'), /retain each observed outcome/)
})

test('matches thrown outcomes in conflicting examples and forbids mixed outcome shapes', () => {
  const reply = ask(), req = request()
  req.payload.spec.examples = [{ args: [2.5], returns: 2 }, { args: [2.5], throws: 'RangeError' }]
  reply.decision.open[0].witness.outcomes = [{ returns: 2 }, { throws: 'RangeError' }]
  assert.deepEqual(problems(reply, req), [])
  reply.decision.open[0].witness.outcomes[0].throws = 'Error'
  assert.match(problems(reply, req)[0], /schema/)
})

test('checks declared argument arity, including optional positions', () => {
  fails((r) => { r.decision.open[0].witness.args = [] }, /arity/)
  fails((r) => { r.decision.open[0].witness.args = [1, 2] }, /arity/)
  fails(() => {}, /arity/, (req) => {
    req.payload.spec.params = [{ name: 'first', type: 'number', optional: true }, { name: 'second', type: 'number' }]
  })
  const reply = ask(), req = request()
  req.payload.spec.params.push({ name: 'optional', type: 'string', optional: true })
  assert.deepEqual(problems(reply, req), [])
})

test('bounds evidence and rejects nonfinite witness values', () => {
  fails((r) => { r.decision.open[0].witness.outcomes[0].returns = 'x'.repeat(8000) }, /8,000 characters/)
  fails((r) => { r.decision.open[0].witness.args = [Infinity] }, /finite JSON/)
  fails((r) => { r.code = 'x'.repeat(20001) }, /schema/)
  fails((r) => { r.decision.settled = Array.from({ length: 6 }, settled) }, /schema/)
  fails((r) => { r.decision.settled = Array.from({ length: 5 }, (_, i) => ({ ...settled(), topic: `settled ${i}` })) }, /at most five/)
})

test('CLI returns problems as JSON and rejects malformed input', () => {
  const cli = fileURLToPath(new URL('../bin/j2-clarification.js', import.meta.url))
  const result = spawnSync(process.execPath, [cli], { input: JSON.stringify({ reply: ask(), request: request() }), encoding: 'utf8' })
  assert.equal(result.status, 0, result.stderr)
  assert.deepEqual(JSON.parse(result.stdout), [])
  const bad = spawnSync(process.execPath, [cli], { input: '{}', encoding: 'utf8' })
  assert.equal(bad.status, 2)
  assert.equal(bad.stdout, '')
})

test('malformed visible collections return problems rather than throwing', () => {
  const cases = [
    (r) => { r.payload.spec.params = [null] },
    (r) => { r.payload.spec.examples = 'not a list' },
    (r) => { r.payload.spec.examples = [null] },
    (r) => { r.payload.spec.examples = [{ args: null }] },
    (r) => { r.clarifications = {} },
    (r) => { r.clarifications = [null] },
    (r) => { r.clarifications = [{ question: null }] },
  ]
  for (const change of cases) {
    const req = request(); change(req)
    assert.ok(problems(ask(), req).length)
  }
})
