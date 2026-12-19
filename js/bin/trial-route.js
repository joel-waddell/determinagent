// Batch interface for the local trial. No model, candidate output or scoring input.
import { readFileSync } from 'node:fs'
import { contracts, rulespeak } from '../src/index.js'

const policy = JSON.parse(readFileSync(new URL('../../config/trial.json', import.meta.url), 'utf8'))

function route(request) {
  const errors = contracts.validate('request', request)
  if (errors.length) return { rule: 'invalid', errors }
  const { task, payload, clarifications = [] } = request
  if (!policy.tasks.includes(task)) return { rule: 'out-of-scope' }
  if (clarifications.some((c, i) => c.round !== i + 1) ||
      (clarifications.length && (!request.prior_request_id || request.prior_request_id === request.request_id))) {
    return { rule: 'invalid', errors: ['Invalid clarification history'] }
  }
  if (clarifications.length > policy.clarification_rounds) return { rule: 'review-limit' }
  if (task === 'rulespeak_validation') {
    if (payload.statements.length !== 1 || payload.statements[0].intent) return { rule: 'out-of-scope' }
    const { text } = payload.statements[0]
    if (!text.trim()) return { rule: 'invalid' }
    const evidence = rulespeak.check(text, payload.vocabulary ?? null).toDict()
    return { rule: 'review-statement', task, evidence }
  }
  if (task !== 'js_generation') return { rule: 'out-of-scope' }
  const { behavior, params } = payload.spec
  if (!behavior.trim() || new Set(params.map(p => p.name)).size !== params.length) return { rule: 'invalid' }
  return { rule: 'generate-function', task }
}

const requests = JSON.parse(readFileSync(0, 'utf8'))
process.stdout.write(JSON.stringify(requests.map(route)))
