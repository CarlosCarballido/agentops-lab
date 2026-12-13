"""Open a local demo with the installed Qwen weights, without changing an existing Ollama instance."""
import os, sys, subprocess
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
env=dict(os.environ)
for k in ["QDRANT_URL","WORKFLOW_URL","LAB_DB","OLLAMA_URL","ASOF","MODEL"]:
    env.pop(k,None)
cache=Path(".local/cuda").resolve()
cache.mkdir(parents=True,exist_ok=True)
env["CUDA_CACHE_PATH"]=str(cache)
try:
    sys.exit(subprocess.call([sys.executable,"local_model.py","server.py"],env=env))
except KeyboardInterrupt:
    pass
