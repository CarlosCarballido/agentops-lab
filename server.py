"""Shared HTTP adapter for FastAPI and the dependency-free local preview."""
import json, mimetypes, os
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit
import lab,rag

def route(method,path,raw,headers,origins=("http://127.0.0.1:18765","http://localhost:18765")):
    try:
        if method=="GET" and path in ("/","/app.js","/style.css"):
            name=path[1:] or "index.html"
            return 200,{"index.html":"text/html","app.js":"text/javascript","style.css":"text/css"}[name],(rag.ROOT/"web"/name).read_bytes()
        data=None
        if method=="POST":
            lab.require(len(raw)<10000 and headers.get("content-type","").split(";")[0]=="application/json")
            origin=headers.get("origin")
            lab.require(not origin or origin in origins,403,"origin")
            data=json.loads(raw)
            lab.require(isinstance(data,dict))
        if path.startswith("/api/docs/") and method=="GET":
            pages=[p for p in rag.PAGES.values() if p["doc"]==path.split("/")[-1]]
            lab.require(pages,404,"unknown")
            result=pages
        else:
            result=lab.api(path,data)
        status=200
    except lab.Error as e:
        status,result=e.status,{"error":e.reason}
    except (TypeError,KeyError,ValueError):
        status,result=422,{"error":"invalid"}
    return status,"application/json",json.dumps(result).encode()

class Preview(BaseHTTPRequestHandler):
    origins = ("http://127.0.0.1:18765", "http://localhost:18765")
    expected_host = None

    def do_GET(self):
        if self.expected_host and self.headers.get("Host") != self.expected_host:
            self.send_error(403)
            return
        n=int(self.headers.get("content-length",0))
        status,mime,body=route(self.command,urlsplit(self.path).path,self.rfile.read(min(n,10000)) if n>0 else b"",self.headers,self.origins)
        self.send_response(status)
        self.send_header("Content-Type",mime+"; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.end_headers()
        self.wfile.write(body)
    do_POST=do_GET
    def log_message(self,*args): pass

def preview(port=18765):
    lab.init()
    return ThreadingHTTPServer(("127.0.0.1",port),Preview)

def desktop_preview(port):
    class DesktopPreview(Preview):
        pass

    api = ThreadingHTTPServer(("127.0.0.1", port), DesktopPreview)
    DesktopPreview.expected_host = f"127.0.0.1:{api.server_port}"
    DesktopPreview.origins = ("http://" + DesktopPreview.expected_host,)
    return api


if __name__=="__main__":
    print("AgentOps Lab http://127.0.0.1:18765",flush=True)
    preview().serve_forever()
