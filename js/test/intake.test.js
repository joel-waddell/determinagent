import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import { test } from 'node:test'

import { assess, validatePlan } from '../src/intake.js'

function plan() {
  return { version: '1.0', questions: [
    { id: 'tie', text: 'Which entry wins an equal-value tie?', alternatives: ['First entry', 'Last entry'] },
    { id: 'empty', text: 'What happens for an empty list?', alternatives: ['Return null', 'Throw RangeError'] },
  ] }
}

function request() {
  return {
    schema_version: '1.0', request_id: 'engineering-next', task: 'js_generation',
    submitted_at: '2026-01-01T00:00:00Z',
    payload: { spec: {
      name: 'select', params: [{ name: 'entries', type: 'Array<object>' }], returns: { type: 'object' },
      behavior: 'Choose an entry with the lowest value.',
      examples: [{ args: [[{ value: 1 }, { value: 2 }]], returns: { value: 1 } }],
    } },
  }
}

function answered(questions, selections) {
  return {
    ...request(), prior_request_id: 'engineering-prior',
    clarifications: questions.map((question, i) => ({ round: i + 1, question: structuredClone(question), chosen_alternative: selections[i] })),
  }
}

test('asks declared questions in order, then permits generation after exact selections', () => {
  const declaration = plan(), original = structuredClone(declaration)
  const first = assess(request(), declaration)
  assert.deepEqual(first, { status: 'clarify', reason: 'INTAKE_REQUIRED_CHOICE', answered: [], question: declaration.questions[0] })
  const second = assess(answered([first.question], ['Last entry']), declaration)
  assert.deepEqual(second.answered, ['tie'])
  assert.equal(second.question.id, 'empty')
  const complete = answered([first.question, second.question], ['Last entry', 'Throw RangeError'])
  const before = structuredClone(complete)
  assert.deepEqual(assess(complete, declaration), { status: 'ready', reason: null, answered: ['tie', 'empty'] })
  assert.deepEqual(complete, before)
  first.question.text = 'Changing a returned question cannot change the plan'
  assert.deepEqual(declaration, original)
})

test('no plan preserves legacy behavior and declares no ambiguity-detection guarantee', () => {
  assert.deepEqual(assess(request(), null), { status: 'ready', reason: null, answered: [] })
  assert.deepEqual(assess(request(), undefined), { status: 'ready', reason: null, answered: [] })
  assert.equal(assess(request(), { version: '1.0', questions: [] }).status, 'ready')
  // The open tie in free text is not inferred. Only caller declarations are gated.
  assert.equal(assess(request(), null).status, 'ready')
})

test('generation mode is explicit and never bypasses a required choice', () => {
  for (const mode of ['auto', 'implement']) {
    const declaration = { ...plan(), generation_mode: mode }
    assert.deepEqual(validatePlan(declaration), [])
    assert.equal(assess(request(), declaration).status, 'clarify')
    assert.equal(assess(answered(declaration.questions, ['First entry', 'Return null']), declaration).status, 'ready')
    assert.equal(assess(request(), { version: '1.0', questions: [], generation_mode: mode }).status, 'ready')
  }
  for (const mode of [null, true, 1, '', 'IMPLEMENT', 'guess', [], {}]) {
    const declaration = { ...plan(), generation_mode: mode }
    assert.ok(validatePlan(declaration).length)
    assert.equal(assess(request(), declaration).reason, 'INTAKE_PLAN_INVALID')
  }
  assert.equal(assess({ ...request(), task: 'rulespeak_validation' }, { version: '1.0', questions: [], generation_mode: 'implement' }).reason, 'INTAKE_REQUEST_INVALID')
})

test('malformed declarations and public requests fail closed', () => {
  for (const declaration of [false, [], 'text', {}, { version: '2.0', questions: [] },
    { ...plan(), extra: true }, { ...plan(), questions: [...plan().questions, plan().questions[0]] },
    { version: '1.0', questions: [null] }, { version: '1.0', questions: [{ id: 'x', text: 'x', alternatives: [] }] }]) {
    assert.ok(validatePlan(declaration).length)
    assert.deepEqual(assess(request(), declaration), { status: 'rejected', reason: 'INTAKE_PLAN_INVALID', answered: [] })
  }
  for (const req of [null, [], {}, { ...request(), clarifications: {} }, { ...request(), task: 'rulespeak_validation' }]) {
    assert.equal(assess(req, plan()).reason, 'INTAKE_REQUEST_INVALID')
  }
})

test('IDs, normalized question text and normalized alternatives must be unique and bounded', () => {
  for (const mutate of [
    p => { p.questions[1].id = p.questions[0].id },
    p => { p.questions[1].text = `  ${p.questions[0].text.toUpperCase()}  ` },
    p => { p.questions[0].alternatives = ['First entry', ' FIRST\nENTRY '] },
    p => { p.questions[0].id = 'space id' },
    p => { p.questions[0].text = '   ' },
    p => { p.questions[0].alternatives[0] = '\n' },
    p => { p.questions[0].alternatives = ['a', 'b', 'c', 'd', 'e', 'f'] },
    p => { p.questions[0].text = 'a'.repeat(501) },
  ]) {
    const declaration = plan()
    mutate(declaration)
    assert.equal(assess(request(), declaration).reason, 'INTAKE_PLAN_INVALID')
  }
})

test('a declared choice cannot be bypassed with arbitrary text or an unlisted selection', () => {
  const declaration = plan(), req = answered([declaration.questions[0]], ['First entry'])
  req.clarifications[0].chosen_alternative = 'Whichever looks right'
  assert.equal(assess(req, declaration).reason, 'INTAKE_SELECTION_INVALID')
  delete req.clarifications[0].chosen_alternative
  req.clarifications[0].answer = 'First entry'
  assert.equal(assess(req, declaration).reason, 'INTAKE_SELECTION_INVALID')
  req.clarifications[0].chosen_alternative = 'First entry'
  assert.equal(assess(req, declaration).reason, 'INTAKE_REQUEST_INVALID')
})

test('stale declarations cannot reuse an answer through an ID collision', () => {
  const declaration = plan()
  for (const mutate of [
    q => { q.text = 'Different meaning?' },
    q => { q.alternatives.reverse() },
    q => { q.alternatives[0] = 'Different option' },
    q => { q.id = 'different-id' },
    q => { delete q.id },
  ]) {
    const req = answered([declaration.questions[0]], ['Last entry'])
    mutate(req.clarifications[0].question)
    assert.equal(assess(req, declaration).reason, 'INTAKE_HISTORY_MISMATCH')
  }
})

test('conflicting selections require review; duplicate same selections are rejected', () => {
  const declaration = plan(), question = declaration.questions[0]
  const conflict = assess(answered([question, question], ['First entry', 'Last entry']), declaration)
  assert.equal(conflict.status, 'review')
  assert.equal(conflict.reason, 'INTAKE_CONFLICTING_ANSWERS')
  const duplicate = assess(answered([question, question], ['First entry', 'First entry']), declaration)
  assert.equal(duplicate.status, 'rejected')
  assert.equal(duplicate.reason, 'INTAKE_DUPLICATE_ANSWER')
})

test('prior unrelated questions count toward the existing two-round limit', () => {
  const declaration = plan()
  const req = answered([{ id: 'other', text: 'Which version?', alternatives: ['One', 'Two'] }, declaration.questions[0]], ['One', 'Last entry'])
  assert.deepEqual(assess(req, declaration), { status: 'review', reason: 'CLARIFICATION_LIMIT', answered: ['tie'] })
  req.clarifications.push({ round: 3, question: declaration.questions[1], chosen_alternative: 'Return null' })
  assert.equal(assess(req, declaration).reason, 'CLARIFICATION_LIMIT')
})

test('history numbering and predecessor identity cannot be forged', () => {
  for (const mutate of [
    req => { req.clarifications[0].round = 2 },
    req => { delete req.prior_request_id },
    req => { req.prior_request_id = req.request_id },
  ]) {
    const declaration = plan(), req = answered([declaration.questions[0]], ['First entry'])
    mutate(req)
    assert.equal(assess(req, declaration).reason, 'INTAKE_HISTORY_INVALID')
  }
})

test('unrelated legacy free-text answers survive without satisfying a declared choice', () => {
  const req = request()
  req.prior_request_id = 'old-request'
  req.clarifications = [{ round: 1, question: { text: 'Which input format?' }, answer: 'JSON objects.' }]
  assert.equal(assess(req, plan()).question.id, 'tie')
  req.clarifications[0].answer = '  '
  assert.equal(assess(req, plan()).reason, 'INTAKE_SELECTION_INVALID')
})

test('unsupported semantic contradictions remain explicit limitations', () => {
  const declaration = plan(), req = answered(declaration.questions, ['Last entry', 'Return null'])
  req.payload.spec.behavior = 'Choose the first entry on ties. Throw RangeError for an empty list.'
  // Mechanical ID/choice consistency is not entailment between free-text requirements.
  assert.equal(assess(req, declaration).status, 'ready')
})

test('CLI handles valid and malformed JSON without exposing raw input on failure', () => {
  const cli = fileURLToPath(new URL('../bin/trial-intake.js', import.meta.url))
  const valid = spawnSync(process.execPath, [cli], { input: JSON.stringify({ request: request(), plan: plan() }), encoding: 'utf8' })
  assert.equal(valid.status, 0)
  assert.equal(JSON.parse(valid.stdout).status, 'clarify')
  const invalid = spawnSync(process.execPath, [cli], { input: 'private malformed input', encoding: 'utf8' })
  assert.equal(invalid.status, 2)
  assert.equal(invalid.stdout, '')
  assert.doesNotMatch(invalid.stderr, /private malformed input/)
})
