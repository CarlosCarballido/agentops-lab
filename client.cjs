const assert=require('node:assert/strict'),fs=require('node:fs')
let Client,StdioClientTransport
if(process.env.LAB_BUNDLED_SDK){
 ({Client,StdioClientTransport}=require(process.env.LAB_BUNDLED_SDK))
}else{
 ({Client}=require('@modelcontextprotocol/sdk/client/index.js'))
 ;({StdioClientTransport}=require('@modelcontextprotocol/sdk/client/stdio.js'))
}
;(async()=>{
 const client=new Client({name:'lume-test',version:'1.0.0'},{capabilities:{}})
 const transport=new StdioClientTransport({command:process.env.LAB_PYTHON||'python3.12',args:['mcp_read.py']})
 try{
 await client.connect(transport)
 const {tools}=await client.listTools()
 assert.equal(tools.length,3)
 const call=(name,args)=>client.callTool({name,arguments:args},undefined,{timeout:210000})
 const results=JSON.parse((await call('search_documents',{query:'My laptop was stolen'})).content[0].text)
 assert.ok(results.some(x=>x.id==='SEC-01-2a'))
 const p=JSON.parse((await call('get_source_excerpt',{source:'SEC-01-2a'})).content[0].text)
 assert.equal(p.page,2)
 const ticket=process.argv[2]||require('./evidence/browser-local.json').run.ticket
 const status=JSON.parse((await call('get_ticket_status',{ticket})).content[0].text)
 assert.equal(status.ticket,ticket)
 assert.ok((await call('confirm',{ticket})).isError)
 const report={client:process.env.LAB_BUNDLED_SDK?'Playwright bundled MCP client':'MCP SDK',tools:tools.map(t=>t.name),sources:results.map(x=>x.id),excerpt:p.id,status,writeRejected:true}
 fs.writeFileSync(process.env.EXPECT_N8N?'evidence/mcp-stack.json':'evidence/mcp.json',JSON.stringify(report,null,2))
 console.log(report)
 }finally{await client.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
