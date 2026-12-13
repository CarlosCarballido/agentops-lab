"""Run a command alongside a temporary loopback-only Ollama, using installed models."""
import os, subprocess, sys, time
from urllib.request import urlopen
import socket
from pathlib import Path

cache=Path(".local/cuda").resolve()
cache.mkdir(parents=True,exist_ok=True)
os.environ.setdefault("CUDA_CACHE_PATH",str(cache))

with socket.socket() as s:
    s.bind(("127.0.0.1",0))
    address="127.0.0.1:"+str(s.getsockname()[1])
env=dict(os.environ,OLLAMA_HOST=address,OLLAMA_URL="http://"+address,OLLAMA_NO_CLOUD="true",OLLAMA_NOPRUNE="true")
with open(".ollama.log","w") as log:
    p=subprocess.Popen(["ollama","serve"],env=env,stderr=log,stdout=log)
    try:
        for i in range(40):
            if p.poll() is not None:
                raise RuntimeError("See .ollama.log")
            try:
                with urlopen(env["OLLAMA_URL"]+"/api/version",timeout=1) as r:
                    print(r.read(),flush=True)
                break
            except OSError:
                time.sleep(.25)
        else:
            raise RuntimeError("Ollama did not start in time. See .ollama.log")
        sys.exit(subprocess.call([sys.executable,*sys.argv[1:]],env=env))
    finally:
        p.terminate()
        p.wait()
