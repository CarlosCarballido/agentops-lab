"""Loopback desktop runtime. Reuses the existing replay and Compose backends."""
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import threading
import time

import lab
import rag
from replay import Recordings
import server

PREFERRED_DEMO_PORT = 18766
FULL_PORT = 18765


def demo_server(state, port=PREFERRED_DEMO_PORT):
    lab.DB = state / "demo.sqlite"
    lab.HOOK = ""
    rag.QDRANT = ""
    lab.REPLAY = Recordings(rag.ROOT / "evidence/evaluation-local.json")
    lab.init()
    try:
        return server.desktop_preview(port)
    except OSError as error:
        if getattr(error, "winerror", error.errno) not in (98, 10013, 10048):
            raise
        return server.desktop_preview(0)


def command(*args, timeout=30):
    return subprocess.run(
        args, check=True, capture_output=True, timeout=timeout,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        encoding="utf-8", errors="replace",
    ).stdout.strip()


def missing_models(model):
    models = rag.http("http://127.0.0.1:11434/api/tags", timeout=5)["models"]
    names = {row["name"].removesuffix(":latest") for row in models}
    return [name for name in dict.fromkeys((model, "embeddinggemma"))
            if name.removesuffix(":latest") not in names]


class FullStack:
    def __init__(self, state, files, model):
        project_id = hashlib.sha256(os.fsencode(state)).hexdigest()[:12]
        override = state / "compose-desktop.json"
        stack_state = state / "full"
        stack_state.mkdir(exist_ok=True)
        evidence = stack_state / "evidence"
        evidence.mkdir(exist_ok=True)
        override.write_text(json.dumps({"services": {"api": {
            "environment": {"MODEL": model, "EMBED": "embeddinggemma"},
            "volumes": [
                {"type": "bind", "source": str(stack_state), "target": "/state"},
                {"type": "bind", "source": str(evidence), "target": "/app/evidence"},
            ],
        }}}), encoding="utf-8")
        self.args = ("docker", "compose", "-p", "agentops-desktop-" + project_id,
                     "-f", str(files / "compose.yaml"), "-f", str(override))
        self.owned = False

    def start(self):
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", FULL_PORT))
        if command(*self.args, "ps", "-q"):
            raise RuntimeError("The desktop Compose project already has running containers.")
        self.owned = True
        command(*self.args, "up", "--detach", "--build", timeout=900)
        url = f"http://127.0.0.1:{FULL_PORT}"
        for _ in range(90):
            try:
                info = rag.http(url + "/api/info", timeout=2)
                if info["index"] == "Qdrant" and info["workflow"] == "n8n":
                    command(*self.args, "exec", "-T", "n8n", "node", "-e",
                            "fetch('http://127.0.0.1:5678/healthz/readiness')"
                            ".then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))",
                            timeout=5)
                    return url
            except (OSError, KeyError, subprocess.SubprocessError):
                time.sleep(2)
        raise TimeoutError("FastAPI, Qdrant or n8n did not become ready.")

    def close(self):
        if self.owned:
            command(*self.args, "stop", timeout=60)


def start_demo(state):
    api = demo_server(state)
    worker = threading.Thread(target=api.serve_forever, daemon=True)
    worker.start()

    def close():
        api.shutdown()
        api.server_close()
        worker.join()

    return f"http://127.0.0.1:{api.server_port}", close
