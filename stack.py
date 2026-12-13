"""Launch and verify the isolated Compose project without changing personal n8n workflows."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import shutil
from datetime import datetime, timezone
import rag

ROOT = Path(__file__).resolve().parent
PROJECT = "agentops-lab"
COMPOSE = ["docker", "compose", "-p", PROJECT, "-f", str(ROOT / "compose.yaml")]


LOCAL = ROOT / ".local"
HOST = "127.0.0.1:11434"
OLLAMA_ENV = dict(os.environ, OLLAMA_HOST=HOST, OLLAMA_NO_CLOUD="true", OLLAMA_NOPRUNE="true")
CURRENT_STEP = "Revisando la configuración de Compose"


def progress(step, status="running", **details):
    global CURRENT_STEP
    CURRENT_STEP = step
    LOCAL.mkdir(exist_ok=True)
    record = dict(time=datetime.now(timezone.utc).isoformat(), step=step, status=status, **details)
    temp = LOCAL / "validacion.tmp"
    temp.write_text(json.dumps(record, ensure_ascii=False, indent=2), "utf8")
    temp.replace(LOCAL / "validacion.json")
    print(step, flush=True)


def command(args, capture=False, **options):
    return subprocess.run(args, cwd=ROOT, check=True, text=True, **options,
                          stdout=subprocess.PIPE if capture else None).stdout


def model_names():
    return {m["name"] for m in rag.http("http://" + HOST + "/api/tags", timeout=5)["models"]}


def prepare_models():
    try:
        names = model_names()
    except OSError:
        progress("Iniciando Ollama en este equipo")
        with (LOCAL / "ollama-stack.log").open("ab") as log:
            process = subprocess.Popen(["ollama", "serve"], env=OLLAMA_ENV, stdout=log, stderr=log,
                                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        for _ in range(60):
            time.sleep(.5)
            try:
                names = model_names()
                break
            except OSError:
                if process.poll() is not None:
                    raise RuntimeError("Ollama no arrancó. Consulta .local/ollama-stack.log")
        else:
            raise RuntimeError("Ollama no responde en " + HOST)
    for model in ("embeddinggemma:latest", "qwen3:14b"):
        if model not in names:
            progress("Descargando " + model)
            command(["ollama", "pull", model], env=OLLAMA_ENV)
    progress("Comprobando los vectores de embeddinggemma")
    result = rag.http("http://" + HOST + "/api/embed", {"model":"embeddinggemma", "input":["VPN"]})
    if not result.get("embeddings") or not result["embeddings"][0]:
        raise RuntimeError("Ollama no generó el vector de prueba")


def browser_check():
    progress("Comprobando el navegador y las herramientas MCP")
    env = dict(os.environ, EXPECT_N8N="1", LAB_PYTHON=sys.executable, LAB_URL="http://127.0.0.1:18765")
    for key in ("EXPECT_REPLAY", "LAB_BUNDLED_SDK"):
        env.pop(key, None)
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    if not npm:
        raise RuntimeError("Se necesita Node.js con npm para probar el navegador")
    if not all((ROOT / "node_modules" / p / "package.json").is_file()
               for p in ("playwright", "@modelcontextprotocol/sdk")):
        command([npm, "install", "--include=dev", "--ignore-scripts", "--no-audit", "--no-fund"])
    edge = Path(os.getenv("ProgramFiles(x86)", "")) / "Microsoft/Edge/Application/msedge.exe"
    if edge.is_file():
        env.setdefault("LAB_CHROME", str(edge))
    if not env.get("LAB_CHROME"):
        command(["node","node_modules/playwright/cli.js","install","chromium"])
    command(["node","demo.cjs"], env=env)
    ticket = json.loads((ROOT / "evidence/browser-n8n.json").read_text("utf8"))["run"]["ticket"]
    command(["node","client.cjs", ticket], env=env)


def preflight(prepare=False):
    command(COMPOSE + ["config", "--quiet"])
    if prepare:
        progress("Comprobando Docker Desktop")
        endpoint = command(["docker","context","inspect","--format","{{.Endpoints.docker.Host}}"], True).strip()
        if os.name == "nt" and (not endpoint.startswith("npipe://") or
                                os.getenv("DOCKER_HOST",endpoint) != endpoint):
            raise RuntimeError("Selecciona el motor local de Docker Desktop antes de continuar")
        result = subprocess.run(["docker","info","--format","{{.OSType}}"],capture_output=True,text=True,timeout=30)
        if result.returncode:
            if "denied" in result.stderr.lower() or "denegado" in result.stderr.lower():
                raise RuntimeError(result.stderr.strip())
            command(["docker","desktop","start","--timeout","120"])
        if command(["docker","info","--format","{{.OSType}}"],True).strip() != "linux":
            raise RuntimeError("Se requieren contenedores Linux")
    projects = json.loads(command(["docker","compose","ls","--all","--format","json"], True)) or []
    for item in projects:
        if item["Name"] == PROJECT:
            paths = [Path(p.strip()).resolve() for p in item["ConfigFiles"].split(",")]
            if paths != [ROOT / "compose.yaml"]:
                raise RuntimeError("Another Compose project uses the name agentops-lab")
    if prepare:
        prepare_models()
    names = model_names()
    missing = [m for m in ("qwen3:14b","embeddinggemma:latest") if m not in names]
    if missing:
        raise RuntimeError("Modelos pendientes. Ejecuta " + " y ".join("ollama pull " + m for m in missing))
    print("Compose y modelos locales disponibles.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="solo revisar los requisitos")
    parser.add_argument("--prepare", action="store_true", help="iniciar Docker y Ollama y descargar los modelos que faltan")
    parser.add_argument("--browser", action="store_true", help="probar el navegador y MCP")
    parser.add_argument("--evaluate", action="store_true", help="ejecutar también las 72 consultas")
    args = parser.parse_args()
    if args.check and (args.evaluate or args.prepare or args.browser):
        parser.error("--check se ejecuta por separado")
    os.chdir(ROOT)
    preflight(args.prepare)
    if args.check:
        return
    (ROOT / "evidence").mkdir(exist_ok=True)
    (LOCAL / "stack").mkdir(parents=True, exist_ok=True)
    progress("Iniciando los contenedores de AgentOps Lab")
    command(COMPOSE + ["up", "-d", "--build"])
    progress("Verificando FastAPI, Qdrant, SQLite y n8n")
    command(COMPOSE + ["exec","-T","api","python","stack_check.py"])
    print("Demo disponible en http://127.0.0.1:18765", flush=True)
    failures = []
    if args.evaluate:
        progress("Evaluando las 72 consultas")
        try:
            command(COMPOSE + ["exec","-T","api","python","evaluate_lab.py"])
        except subprocess.CalledProcessError as exc:
            failures.append(f"evaluación (código {exc.returncode})")
    if args.browser:
        try:
            browser_check()
        except (OSError, RuntimeError, subprocess.CalledProcessError, ValueError, KeyError) as exc:
            print(exc)
            failures.append(f"navegador o MCP ({exc})")
    if failures:
        raise RuntimeError("Revisar " + ", ".join(failures))
    progress("Validación completada", "passed", evaluation=args.evaluate, browser=args.browser)


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, subprocess.SubprocessError, ValueError, KeyError) as exc:
        if "--check" not in sys.argv:
            progress(CURRENT_STEP, "failed", error=str(exc))
        sys.exit(f"No se completó el montaje. {exc}")
