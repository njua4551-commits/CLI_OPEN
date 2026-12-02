import assert from "node:assert/strict"
import { test } from "node:test"
import { optimizeSystemParts } from "../implementacion/native-integration/context-policy/policy.mjs"

const part = text => ({type:"text",text})

test("native context optimizer is opt-in and preserves input", () => {
  const system = [part("á"), part("á")]
  const off = optimizeSystemParts(system)
  assert.deepEqual(off.system, system)
  assert.equal(off.metrics.saved_bytes, 0)
  const on = optimizeSystemParts(system, true)
  assert.equal(on.system.length, 1)
  assert.equal(on.system[0], system[0])
  assert.equal(system.length, 2)
  assert.equal(on.metrics.saved_bytes, 2)
  assert.equal(on.metrics.provider_tokens_verified, false)
  assert.deepEqual(optimizeSystemParts(on.system, true).system, on.system)
})

test("cache, metadata, non-adjacent repeats and unknown fields are preserved", () => {
  const system = [
    part("one"), part("two"), part("one"),
    {...part("one"), cache:{type:"ephemeral"}},
    {...part("one"), cache:{type:"ephemeral"}},
    {...part("one"), metadata:{experimental:{instructions:[]}}},
    {...part("one"), metadata:{experimental:{instructions:[]}}},
    {...part("one"), future:true}, {...part("one"), future:true},
    part(""), part(""),
  ]
  const out = optimizeSystemParts(system, true)
  assert.deepEqual(out.system, system)
  assert.equal(out.metrics.removed_parts, 0)
})
