// Trusted POSIX host client. Never expose this object as a model tool.
import { spawn } from "node:child_process"
import { isAbsolute } from "node:path"

const MAX_FRAME = 16384
const MAX_QUEUE = 32

export async function openNativeOwner({ python, script, state, profile, timeout = 5000 }) {
  if (![python, script, state].every((value) => typeof value === "string" && isAbsolute(value)))
    throw new Error("N09 requires absolute trusted paths")
  if (!Number.isInteger(timeout) || timeout < 100 || timeout > 30000)
    throw new Error("N09 invalid owner timeout")
  const child = spawn(python, ["-I", "-B", script, "--state", state], {
    stdio: ["pipe", "pipe", "pipe"],
    env: { PYTHONIOENCODING: "utf-8" },
    shell: false,
  })
  let sequence = 0
  let active
  let dead = false
  let buffer = Buffer.alloc(0)
  let tail = Promise.resolve()
  let queued = 0
  let closing = false

  const abort = () => {
    if (dead) return
    dead = true
    if (active) {
      clearTimeout(active.timer)
      active.reject(new Error("N09 owner unavailable; operation may be uncertain"))
      active = undefined
    }
    child.stdin.destroy()
    child.kill()
  }
  child.on("error", abort)
  const closed = new Promise((resolve) => child.once("close", resolve))
  child.on("close", abort)
  child.stdin.on("error", abort)
  child.stdout.on("error", abort)
  child.stderr.on("error", abort)
  child.stderr.resume()
  child.stdout.on("data", (chunk) => {
    if (dead) return
    if (buffer.length + chunk.length > MAX_FRAME) return abort()
    buffer = Buffer.concat([buffer, chunk])
    const end = buffer.indexOf(10)
    if (end < 0) return
    // One outstanding message; unsolicited or multiple responses are invalid.
    if (!active || end !== buffer.length - 1) return abort()
    let response
    try {
      response = JSON.parse(buffer.subarray(0, end).toString("utf8"))
    } catch {
      return abort()
    }
    buffer = Buffer.alloc(0)
    const pending = active
    const keys = response && typeof response === "object" && !Array.isArray(response)
      ? Object.keys(response).sort().join(",") : ""
    if (!response || response.seq !== pending.seq ||
        (response.ok === true
          ? pending.reserve
            ? keys !== "ok,receipt,seq" || response.receipt !== pending.seq
            : keys !== "ok,seq"
          : response.ok !== false || keys !== "error,ok,seq" ||
            !["operation_pending", "admission_denied", "uncertain"].includes(response.error)))
      return abort()
    active = undefined
    clearTimeout(pending.timer)
    // "uncertain" is the owner's successful settlement of an unverifiable
    // usage; the durable cap is already held. Resolve false instead of
    // rejecting so callers do not mistake it for a dead owner and abort
    // unrelated in-flight admissions.
    if (pending.settle && response.ok === false && response.error === "uncertain") pending.resolve(false)
    else if (response.ok) pending.resolve(pending.settle ? true : response.receipt)
    else pending.reject(new Error("N09 " + response.error))
  })

  const send = (op, fields) => new Promise((resolve, reject) => {
    if (dead || active) return reject(new Error("N09 owner unavailable"))
    const seq = sequence
    let line
    try {
      line = Buffer.from(JSON.stringify({ ...fields, op, seq }) + "\n")
    } catch {
      return reject(new Error("N09 invalid owner message"))
    }
    if (line.length > MAX_FRAME) return reject(new Error("N09 owner frame exceeds limit"))
    sequence++
    const timer = setTimeout(abort, timeout)
    active = { seq, resolve, reject, timer, reserve: op.startsWith("reserve_"),
      settle: op === "settle_request" || op === "settle_effect" }
    child.stdin.write(line, (error) => { if (error) abort() })
  })
  const call = (op, fields = {}) => {
    if (dead || (closing && op !== "close") || queued >= MAX_QUEUE)
      return Promise.reject(new Error("N09 owner unavailable or queue full"))
    queued++
    const result = tail.then(() => send(op, fields))
    tail = result.then(() => undefined, () => undefined)
    return result.finally(() => { queued-- })
  }
  try {
    await call("open", { profile })
  } catch (error) {
    abort()
    throw error
  }
  return Object.freeze({
    // The owner has validated the exact private profile before exposing this capability.
    ...(profile.max_children > 0 ? { automaticDelegationRoot: profile.root } : {}),
    admitChild: (scope, admissionKey, childID, taskDigest, scopeChain) => call("admit_child", {
      ancestry: [...scope.ancestry], location_digest: scope.locationDigest,
      admission_key: admissionKey, child_id: childID, task_digest: taskDigest, scope_chain: [...scopeChain],
    }),
    cancelFamily: (scope) => call("cancel_family", {
      ancestry: [...scope.ancestry], location_digest: scope.locationDigest,
    }).catch(error => { abort(); throw error }),
    checkScope: (scope) => call("check_scope", {
      ancestry: [...scope.ancestry], location_digest: scope.locationDigest,
    }),
    checkTarget: (scope, target) => call("check_target", {
      ancestry: [...scope.ancestry], location_digest: scope.locationDigest, target: [...target],
    }),
    reserveEffect: (scope, effectKey) => call("reserve_effect", {
      ancestry: [...scope.ancestry], location_digest: scope.locationDigest, effect_key: effectKey,
    }),
    settleEffect: (receipt, completed) => call("settle_effect", { receipt, completed }),
    reserveRequest: (scope, { target, kind, attemptKey, size, tokens }) => call("reserve_request", {
      ancestry: [...scope.ancestry], location_digest: scope.locationDigest,
      target: [...target], kind, attempt_key: attemptKey, size, tokens,
    }),
    settleRequest: (receipt, usage) => call("settle_request", { receipt, usage: usage && [...usage] }),
    close: async () => {
      if (closing) throw new Error("N09 owner already closing")
      closing = true
      try {
        await call("close")
        child.stdin.end()
        let timer
        try {
          const code = await Promise.race([closed, new Promise((_, reject) => {
            timer = setTimeout(() => reject(new Error("N09 owner close timed out")), timeout)
          })])
          if (code !== 0) throw new Error("N09 owner close failed")
        } finally {
          clearTimeout(timer)
        }
      } catch (error) {
        abort()
        throw error
      }
    },
    abort,
  })
}
