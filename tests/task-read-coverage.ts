import assert from "node:assert/strict"
import { createHash } from "node:crypto"
import { verifiedReadFiles, coveredFiles } from "../implementacion/supervisor/task_read_coverage"

const digest = (text:string) => createHash("sha256").update(text).digest("hex")
const text = "marker=gate-fixture\nsecond line"
const manifest = {"input.txt":{lines:2,sha256:digest(text)}}
const pair = (id:string, content:string) => [
  {role:"assistant",tool_calls:[{id,function:{name:"read"}}]},
  {role:"tool",tool_call_id:id,content}
]
const first = pair("one","Read file input.txt, lines 1-1\n1: marker=gate-fixture\n[Output truncated. Continue reading with offset: 2]")
const second = pair("two","Read file input.txt, lines 2-2\n2: second line")
const path = (value:string) => value
assert.equal(verifiedReadFiles({messages:first},manifest,path).size,0)
assert.equal(verifiedReadFiles({messages:second},manifest,path).size,0)
assert.equal(verifiedReadFiles({messages:[...second,...first]},manifest,path).get("input.txt"),text)
assert.deepEqual(coveredFiles({messages:[...first,...second]},manifest,path),["input.txt"])
assert.equal(verifiedReadFiles({messages:[...first,...pair("three","Read file input.txt, lines 2-2\n2: modified")]},manifest,path).size,0)
assert.equal(verifiedReadFiles({messages:[...first,{role:"tool",tool_call_id:"unmatched",content:second[1].content}]},manifest,path).size,0)
assert.equal(verifiedReadFiles({messages:[...first,...pair("three","Read file other.txt, lines 2-2\n2: second line")]},manifest,path).size,0)
console.log("PASS read coverage: out-of-order pages, missing pages, digest mismatch, unmatched call and wrong file")
