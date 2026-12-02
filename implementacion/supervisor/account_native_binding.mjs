// N14: validate non-secret native integration and catalog projections in the
// host that owns the Session. Never resolve or export credential material.
const reject=()=>{throw new Error("Native account binding rejected")}
export async function readAccountBinding(nativeFetch,{directory,model,upstream,expected}) {
  const read=async path=>{
    const url=new URL("http://opencode.local"+path)
    url.searchParams.set("location[directory]",directory)
    const response=await nativeFetch(new Request(url))
    if(!response.ok)reject()
    const result=await response.json()
    if(result?.location?.directory!==directory)reject()
    return result.data
  }
  // Model.list awaits plugin activation in the pinned SDK.
  const catalog=await read("/api/model")
  if(!Array.isArray(catalog))reject()
  const matches=catalog.filter(m=>m?.providerID==="openai"&&m.id===model&&
    m.modelID===upstream&&m.enabled===true&&(m.type===undefined||m.type==="chat"))
  if(matches.length!==1)reject()
  const integration=await read("/api/integration/openai")
  if(integration?.id!=="openai"||!Array.isArray(integration.methods)||
      !integration.methods.some(m=>m?.type==="oauth"&&m.id==="chatgpt-token-sharing")||
      !Array.isArray(integration.connections)||integration.connections.length!==1)reject()
  const connection=integration.connections[0]
  if(connection?.type!=="credential"||connection.method!=="oauth"||
      typeof connection.id!=="string"||!connection.id||connection.status!==undefined||
      (expected!==undefined&&connection.id!==expected))reject()
  return connection.id
}
// Pinned ChatGPTPlugin sets both headers from the native Session ID.
export function accountRequestMatches(request,sessionID) {
  return request.headers.get("thread-id")===sessionID&&
    request.headers.get("x-client-request-id")===sessionID
}
