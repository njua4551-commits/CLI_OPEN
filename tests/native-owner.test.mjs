import { test } from "node:test"
import assert from "node:assert/strict"
import { execFileSync } from "node:child_process"
import { mkdtemp, rm } from "node:fs/promises"
import { tmpdir } from "node:os"
import { join } from "node:path"
import { fileURLToPath } from "node:url"
import { openNativeOwner } from "../implementacion/native-integration/n09/owner.mjs"

test("native owner client exercises real durable admission and uncertainty", { skip: process.platform === "win32" }, async () => {
  const directory = await mkdtemp(join(tmpdir(), "cli-open-n09-"))
  const python = execFileSync("python3", ["-I", "-c", "import sys; print(sys.executable)"], { encoding: "utf8" }).trim()
  const script = fileURLToPath(new URL("../implementacion/gateway/native_owner.py", import.meta.url))
  const state = join(directory, "family.db")
  const scope = { ancestry: ["ses_root"], locationDigest: "a".repeat(64) }
  const target = ["fixture", "chat", "b".repeat(64)]
  const profile = {
    root: "ses_root", location_digest: scope.locationDigest, targets: [target],
    requests: 2, input_bytes: 100, output_tokens: 20, effects: 2, seconds: 60, create: true,
  }
  let owner
  try {
    owner = await openNativeOwner({ python, script, state, profile })
    const request = { target, kind: "primary", attemptKey: "c".repeat(64), size: 30, tokens: 10 }
    const receipt = await owner.reserveRequest(scope, request)
    await assert.rejects(owner.reserveEffect(scope, "d".repeat(64)), /operation_pending/)
    await owner.settleRequest(receipt, [2, 3])
    await assert.rejects(owner.reserveRequest(scope, request), /admission_denied/)
    const effect = await owner.reserveEffect(scope, "d".repeat(64))
    assert.equal(await owner.settleEffect(effect, false), false)
    await assert.rejects(owner.reserveRequest(scope, { ...request, attemptKey: "e".repeat(64) }), /admission_denied/)
    await owner.close()
  } finally {
    owner?.abort()
    await rm(directory, { recursive: true, force: true })
  }
})

test("uncertain settlement keeps the owner alive for a concurrent reservation", { skip: process.platform === "win32" }, async () => {
  const directory = await mkdtemp(join(tmpdir(), "cli-open-n09-"))
  const python = execFileSync("python3", ["-I", "-c", "import sys; print(sys.executable)"], { encoding: "utf8" }).trim()
  const script = fileURLToPath(new URL("../implementacion/gateway/native_owner.py", import.meta.url))
  const state = join(directory, "family.db")
  const scope = { ancestry: ["ses_root"], locationDigest: "a".repeat(64) }
  const target = ["fixture", "chat", "b".repeat(64)]
  const profile = {
    root: "ses_root", location_digest: scope.locationDigest, targets: [target],
    requests: 2, input_bytes: 100, output_tokens: 20, effects: 1, seconds: 60, create: true, max_inflight: 2,
  }
  let owner
  try {
    owner = await openNativeOwner({ python, script, state, profile })
    const first = await owner.reserveRequest(scope, { target, kind: "primary", attemptKey: "c".repeat(64), size: 30, tokens: 10 })
    const second = await owner.reserveRequest(scope, { target, kind: "primary", attemptKey: "d".repeat(64), size: 30, tokens: 10 })
    assert.equal(await owner.settleRequest(first, null), false)
    assert.equal(await owner.settleRequest(second, [2, 3]), true)
    await owner.close()
  } finally {
    owner?.abort()
    await rm(directory, { recursive: true, force: true })
  }
})
