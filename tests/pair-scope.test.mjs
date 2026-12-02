import {test} from "node:test"
import assert from "node:assert/strict"
import {createPairScope} from "../implementacion/supervisor/pair_scope.mjs"
import {pairRequest} from "../implementacion/tui/pair_actions.mjs"
const code="a".repeat(22),origin="http://127.0.0.1:1234"
function fixture(scope="status-only",overrides={}){
 let now=1000,used=0,issued=0
 const pair=createPairScope({scope,seconds:180,clock:()=>now,active:async()=>false,
  issue:async()=>{issued++;return {code,expires_in:300}},
  consume:async()=>++used<=issued,...overrides})
 const call=(path,method="GET",owner=false,channel="observer",token)=>{const url=new URL(path,origin)
  return pair.route(new Request(url,{method,headers:token?{authorization:"Bearer "+token}:{}}),url,owner,channel)}
 return {pair,call,advance:n=>{now+=n},counts:()=>[issued,used]}
}
test("native single-use code stays bound to approved scope and revocation",async()=>{
 const f=fixture()
 assert.equal((await f.call("/api/pair","POST")).status,403)
 const issue=await (await f.call("/api/pair","POST",true)).json()
 assert.equal(issue.expires_in,60)
 assert.equal((await f.call("/auth/connect/"+code,"GET",false,"mobile")).status,403)
 assert.deepEqual(f.counts(),[1,0])
 const redeemed=await (await f.call("/auth/connect/"+code)).json()
 assert.equal(redeemed.scope,"status-only")
 assert.equal((await f.call("/auth/connect/"+code)).status,401)
 assert.equal(f.pair.authorize(redeemed.token,"observer"),true)
 assert.equal(f.pair.authorize(redeemed.token,"mobile"),false)
 const status=await (await f.call("/api/cli-open/pair/status","GET",false,"observer",redeemed.token)).json()
 assert.equal(status.state,"paired")
 assert.equal(JSON.stringify(status).includes(redeemed.token),false)
 assert.equal((await f.call("/api/cli-open/pair/revoke","POST")).status,403)
 assert.equal((await f.call("/api/cli-open/pair/revoke","POST",true)).status,200)
 assert.equal(f.pair.authorize(redeemed.token,"observer"),false)
 assert.equal((await f.call("/api/cli-open/pair/status","GET",false,"observer",redeemed.token)).status,401)
})
test("mobile consent is not redeemable through the observer route; deadlines persist",async()=>{
 const f=fixture("text-session")
 await f.call("/api/pair","POST",true)
 assert.equal((await f.call("/auth/connect/"+code)).status,403)
 const token=(await (await f.call("/auth/connect/"+code,"GET",false,"mobile")).json()).token
 f.advance(180000)
 assert.equal(f.pair.authorize(token,"mobile"),false)
 assert.equal((await f.call("/api/pair","POST",true)).status,403)
 assert.equal((await (await f.call("/api/cli-open/pair/status","GET",true)).json()).state,"expired")
 assert.equal((await f.call("/api/cli-open/pair/revoke","POST",true)).status,200)
})
test("revocation during native consume or issue cannot publish access",async()=>{
 let settle
 const f=fixture("status-only",{consume:()=>new Promise(resolve=>{settle=resolve})})
 await f.call("/api/pair","POST",true)
 const pending=f.call("/auth/connect/"+code)
 await f.call("/api/cli-open/pair/revoke","POST",true)
 settle(true)
 assert.equal((await pending).status,401)
 let issueDone
 const g=fixture("status-only",{issue:()=>new Promise(resolve=>{issueDone=resolve})})
 const issuing=g.call("/api/pair","POST",true)
 await g.call("/api/cli-open/pair/revoke","POST",true)
 issueDone({code,expires_in:300})
 assert.equal((await issuing).status,503)
})
test("UI owner actions only use fixed loopback routes, no redirect or secret in output",async()=>{
 const f=fixture(),password="b".repeat(43)
 const cfg={scope:"status-only",port:1234}
 const fetcher=async(url,options)=>{
  assert.equal(options.redirect,"error")
  assert.equal(options.headers.authorization,"Basic "+Buffer.from("opencode:"+password).toString("base64"))
  return f.call(new URL(url).pathname,options.method,true)
 }
 assert.equal((await pairRequest(cfg,"status",fetcher,password)).state,"idle")
 assert.deepEqual(await pairRequest(cfg,"revoke",fetcher,password),{revoked:true})
 await assert.rejects(()=>pairRequest({...cfg,port:0},"status",fetcher,password))
 await assert.rejects(()=>pairRequest(cfg,"arbitrary",fetcher,password))
})

test("mobile lease observation is channel-bound and expires without extension",async()=>{
 const f=fixture("text-session")
 await f.call("/api/pair","POST",true)
 const v=await (await f.call("/auth/connect/"+code,"GET",false,"mobile")).json()
 assert.equal(f.pair.lease(v.token,"observer"),null)
 assert.equal(f.pair.lease(v.token,"mobile"),180)
 f.advance(1000);assert.equal(f.pair.lease(v.token,"mobile"),179)
 f.pair.revoke();assert.equal(f.pair.lease(v.token,"mobile"),null)
})
