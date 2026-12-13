from contextlib import asynccontextmanager
import asyncio
from fastapi import FastAPI, Request, Response
from starlette.concurrency import run_in_threadpool
from server import route
import lab,rag

@asynccontextmanager
async def startup(app):
    lab.init()
    for attempt in range(20):
        try:
            await run_in_threadpool(rag.ingest)
            break
        except OSError:
            if attempt==19:
                raise
            await asyncio.sleep(3)
    yield

app=FastAPI(title="AgentOps Lab",lifespan=startup,docs_url=None,redoc_url=None)

@app.api_route("/{path:path}",methods=["GET","POST"])
async def handle(request:Request,path:str):
    status,mime,body=await run_in_threadpool(route,request.method,"/"+path,await request.body(),request.headers)
    return Response(body,status,media_type=mime,headers={"Cache-Control":"no-store"})
