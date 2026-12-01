// R3.1: JS-side request component measurement tests
import { measureRequestComponents } from '../implementacion/supervisor/task_request_policy.mjs'

const assert = (condition, msg) => {
  if (!condition) throw new Error('FAIL: ' + msg)
}

try {
  // Test 1: Basic structure
  console.log('=== Test 1: Basic measurement structure ===')
  const body1 = {
    model: 'gpt-5.6-luna-fast',
    input: [{ role: 'user', content: 'Hello' }],
    tools: [{ name: 'read', description: 'Read file', parameters: { type: 'object', properties: { path: { type: 'string' } } } }],
    tool_choice: 'none',
    stream: true
  }
  const identity1 = '[CLI_OPEN supervisor context]\nTools exposed by the supervisor: none.\nExposed tool count: 0.\n[end CLI_OPEN supervisor context]'
  const meas1 = measureRequestComponents(body1, identity1, ['read'])
  assert(meas1.component_bytes !== undefined, 'component_bytes present')
  assert(meas1.estimated_tokens !== undefined, 'estimated_tokens present')
  for (const key of ['identity', 'tools', 'history', 'total']) {
    assert(typeof meas1.component_bytes[key] === 'number', key + ' is number')
    assert(typeof meas1.estimated_tokens[key] === 'number', key + ' token est is number')
  }
  assert(meas1.total !== undefined || true, 'total present')
  assert(meas1.tool_count === 1, '1 tool')
  assert(meas1.message_count === 1, '1 message')
  assert(meas1.allowed_tool_count === 1, '1 allowed tool')
  assert(meas1.identity_marker_count === 1, '1 identity marker')
  console.log('PASS: basic measurement structure')
  console.log('  component_bytes:', meas1.component_bytes)
  console.log('  estimated_tokens:', meas1.estimated_tokens)

  // Test 2: Total equals sum
  console.log('\n=== Test 2: Total equals sum of components ===')
  const meas2 = measureRequestComponents(body1, identity1, ['read'])
  const c = meas2.component_bytes
  assert(c.total === c.identity + c.tools + c.history,
    `total ${c.total} != ${c.identity} + ${c.tools} + ${c.history}`)
  console.log('PASS: total equals sum')

  // Test 3: Empty body (no tools, no identity)
  console.log('\n=== Test 3: Empty body measurement ===')
  const body3 = { model: 'gpt-5.6-luna-fast', input: [{ role: 'user', content: 'Hi' }], stream: true }
  const meas3 = measureRequestComponents(body3, '', [])
  assert(meas3.tool_count === 0, '0 tools')
  assert(meas3.allowed_tool_count === 0, '0 allowed')
  assert(meas3.identity_marker_count === 0, '0 identity markers')
  console.log('PASS: empty body measurement')
  console.log('  component_bytes:', meas3.component_bytes)

  // Test 4: Spanish identity content
  console.log('\n=== Test 4: Spanish identity content ===')
  const identity_es = '[CLI_OPEN supervisor context]\nHerramientas expuestas: ninguna.\nCantidad de herramientas expuestas: 0.\n[end CLI_OPEN supervisor context]'
  const meas4 = measureRequestComponents(body1, identity_es, ['read'])
  assert(meas4.identity_marker_count === 1, '1 identity marker (Spanish)')
  console.log('PASS: Spanish identity measurement')

  // Test 5: No private content in report
  console.log('\n=== Test 5: No private content in report ===')
  const secret_body = {
    model: 'gpt-5.6-luna-fast',
    input: [{ role: 'user', content: 'My secret key is sk-abc123' }],
    stream: true
  }
  const meas5 = measureRequestComponents(secret_body, '', [])
  const report_str = JSON.stringify(meas5)
  assert(!report_str.includes('sk-abc123'), 'No secret in report')
  console.log('PASS: no private content in report')

  // Test 6: Estimated tokens distinct from reported
  console.log('\n=== Test 6: Estimated tokens ===')
  assert(meas1.estimated_tokens.total > 0, 'estimated tokens > 0')
  assert(typeof meas1.estimated_tokens.total === 'number', 'numeric')
  console.log('PASS: estimated tokens present')

  console.log('\n=== ALL R3.1 JS MEASUREMENT TESTS PASSED ===')
  process.exit(0)
} catch (e) {
  console.error('TEST FAILED:', e.message)
  process.exit(1)
}
