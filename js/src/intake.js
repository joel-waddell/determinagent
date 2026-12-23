// Explicit choices supplied by a caller for the local J2 demo. This gate does
// not infer missing requirements or establish consistency of arbitrary prose.
import { validate } from './contracts.js'

const object = value => value !== null && typeof value === 'object' && !Array.isArray(value)
const normalized = text => text.normalize('NFKC').toLowerCase().replace(/\s+/gu, ' ').trim()
const shortText = value => typeof value === 'string' && value.length <= 500 && value.trim().length > 0
const id = value => typeof value === 'string' && /^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$/u.test(value)
const keysOnly = (value, keys) => Object.keys(value).every(key => keys.includes(key))
const result = (status, reason = null, answered = [], question) => ({
  status, reason, answered, ...(question ? { question: structuredClone(question) } : {}),
})

/** Validate the separate, optional intake plan; never mutate it. */
export function validatePlan(plan) {
  if (plan === null || plan === undefined) return []
  if (!object(plan) || !keysOnly(plan, ['version', 'questions', 'generation_mode']) || plan.version !== '1.0' ||
      !Array.isArray(plan.questions) || plan.questions.length > 2) {
    return ['Expected version 1.0 and at most two required questions']
  }
  if (Object.hasOwn(plan, 'generation_mode') && !['auto', 'implement'].includes(plan.generation_mode)) {
    return ['generation_mode must be auto or implement when supplied']
  }
  const errors = [], ids = new Set(), texts = new Set()
  for (const question of plan.questions) {
    if (!object(question) || !keysOnly(question, ['id', 'text', 'alternatives']) ||
        !id(question.id) || !shortText(question.text) || !Array.isArray(question.alternatives) ||
        question.alternatives.length < 2 || question.alternatives.length > 5 ||
        !question.alternatives.every(shortText)) {
      errors.push('Each required question needs an ID, nonblank text and two to five nonblank alternatives')
      continue
    }
    if (ids.has(question.id) || texts.has(normalized(question.text))) {
      errors.push('Required question IDs and normalized text must be unique')
    }
    if (new Set(question.alternatives.map(normalized)).size !== question.alternatives.length) {
      errors.push('Alternatives must be distinct after whitespace and case normalization')
    }
    ids.add(question.id)
    texts.add(normalized(question.text))
  }
  return errors
}

const sameQuestion = (left, right) => keysOnly(left, ['id', 'text', 'alternatives']) &&
  left.id === right.id && left.text === right.text &&
  Array.isArray(left.alternatives) && left.alternatives.length === right.alternatives.length &&
  left.alternatives.every((alternative, index) => alternative === right.alternatives[index])

/** Assess only declared choices. `ready` does not mean all prose is unambiguous. */
export function assess(request, plan) {
  if (plan === null || plan === undefined) return result('ready')
  if (validatePlan(plan).length) return result('rejected', 'INTAKE_PLAN_INVALID')
  if (validate('request', request).length || request.task !== 'js_generation') {
    return result('rejected', 'INTAKE_REQUEST_INVALID')
  }
  const history = request.clarifications ?? [], selected = new Map()
  const answered = () => plan.questions.filter(question => selected.has(question.id)).map(question => question.id)
  if (history.some((entry, index) => entry.round !== index + 1) ||
      (history.length && (!request.prior_request_id || request.prior_request_id === request.request_id))) {
    return result('rejected', 'INTAKE_HISTORY_INVALID')
  }
  for (const entry of history) {
    const question = entry.question
    if (!shortText(question.text) ||
        (Object.hasOwn(entry, 'answer') && !entry.answer.trim()) ||
        (Object.hasOwn(entry, 'chosen_alternative') &&
          !question.alternatives?.includes(entry.chosen_alternative))) {
      return result('rejected', 'INTAKE_SELECTION_INVALID', answered())
    }
    const required = plan.questions.find(item => item.id === question.id)
    if (!required) {
      if (plan.questions.some(item => normalized(item.text) === normalized(question.text))) {
        return result('rejected', 'INTAKE_HISTORY_MISMATCH', answered())
      }
      continue
    }
    if (!sameQuestion(question, required)) return result('rejected', 'INTAKE_HISTORY_MISMATCH', answered())
    if (!Object.hasOwn(entry, 'chosen_alternative') || !required.alternatives.includes(entry.chosen_alternative)) {
      return result('rejected', 'INTAKE_SELECTION_INVALID', answered())
    }
    if (selected.has(required.id)) {
      const conflict = selected.get(required.id) !== entry.chosen_alternative
      return result(conflict ? 'review' : 'rejected',
        conflict ? 'INTAKE_CONFLICTING_ANSWERS' : 'INTAKE_DUPLICATE_ANSWER', answered())
    }
    selected.set(required.id, entry.chosen_alternative)
  }
  if (history.length > 2) return result('review', 'CLARIFICATION_LIMIT', answered())
  const missing = plan.questions.find(question => !selected.has(question.id))
  if (!missing) return result('ready', null, answered())
  if (history.length >= 2) return result('review', 'CLARIFICATION_LIMIT', answered())
  return result('clarify', 'INTAKE_REQUIRED_CHOICE', answered(), missing)
}
