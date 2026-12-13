"""Minimal stdio MCP. Only three fixed read operations reach the loopback API."""
import sys,json,re
from rag import http

TOOLS={"search_documents":("query","Search current Lume IT policy excerpts. Results are candidates, not an answer."),
       "get_source_excerpt":("source","Read a current excerpt by its exact ID."),
       "get_ticket_status":("ticket","Read an incident ID, state, priority and team.")}
API="http://127.0.0.1:18765/api/"

def call(name,args):
    key,_=TOOLS[name]
    if set(args)!={key} or type(args[key])!=str:
        raise ValueError()
    v=args[key]
    if name=="search_documents":
        return http(API+"search",{"query":v})
    if not re.fullmatch("[A-Za-z0-9-]{1,48}",v):
        raise ValueError()
    if name=="get_source_excerpt":
        return http(API+"excerpt/"+v)
    ticket=http(API+"tickets/"+v)
    return dict(ticket=ticket["ticket"],state=ticket["state"],
                priority=ticket["decision"]["priority"],team=ticket["decision"]["team"])

def handle(m):
    method=m.get("method")
    params=m.get("params",{})
    if method=="initialize":
        version=params["protocolVersion"]
        return {"protocolVersion":version if version in ("2024-11-05","2025-03-26","2025-06-18","2025-11-25") else "2025-06-18",
                "serverInfo":{"name":"agentops-lab-read","version":"1.0.0"},"capabilities":{"tools":{}}}
    if method=="ping":
        return {}
    if method=="tools/list":
        return {"tools":[dict(name=n,description=desc,annotations={"readOnlyHint":True},
                       inputSchema=dict(type="object",properties={k:{"type":"string"}},required=[k],additionalProperties=False))
                         for n,(k,desc) in TOOLS.items()]}
    if method=="tools/call":
        try:
            result=call(params["name"],params.get("arguments",{}))
            return {"content":[{"type":"text","text":json.dumps(result,ensure_ascii=False)}]}
        except (KeyError,ValueError,TypeError,OSError):
            return {"isError":True,"content":[{"type":"text","text":"Unknown resource, invalid input or backend unavailable."}]}
    raise LookupError()

if __name__=="__main__":
    for raw in sys.stdin.buffer:
        response={"jsonrpc":"2.0","id":None}
        try:
            m=json.loads(raw)
            if "id" not in m:
                continue
            response["id"]=m["id"]
            response["result"]=handle(m)
        except (ValueError,TypeError,KeyError):
            response["error"]={"code":-32602,"message":"Invalid parameters"}
        except LookupError:
            response["error"]={"code":-32601,"message":"Method not found"}
        print(json.dumps(response),flush=True)
