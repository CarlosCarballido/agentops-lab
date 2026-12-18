"""Windows entry point for the desktop application."""
import ctypes
import json
import locale
import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import tkinter as tk
from tkinter import messagebox, ttk
from urllib.request import urlopen
import webbrowser

for key in ("ASOF", "EMBED", "MODEL", "QDRANT_URL", "WORKFLOW_URL", "OLLAMA_URL", "LAB_DB"):
    os.environ.pop(key, None)

from desktop_runtime import FullStack, command, missing_models, start_demo
import rag


def choose(state, files):
    root = tk.Tk()
    root.title("AgentOps Lab")
    root.resizable(False, False)
    body = ttk.Frame(root, padding=24)
    body.grid(sticky="nsew")
    spanish = tk.BooleanVar(value="--es" in sys.argv or (
        "--en" not in sys.argv and (locale.getlocale()[0] or "").lower().startswith(("es", "spanish"))))
    model = tk.StringVar(value="qwen3:14b")
    download = tk.BooleanVar()
    result = []
    events = queue.Queue()
    working = False

    def t(es, en):
        return es if spanish.get() else en

    def start(full):
        nonlocal working
        selected = model.get().strip()
        allow_pull = download.get()
        if full and not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._:/-]{0,127}", selected):
            messagebox.showerror("AgentOps Lab", t("Modelo no válido.", "Invalid model name."))
            return
        if full and not messagebox.askokcancel("AgentOps Lab", t(
            "Docker puede descargar imágenes para iniciar el modo completo.",
            "Docker may download images to start Full mode.")):
            return
        working = True
        status.config(text=t("Iniciando servicios…", "Starting services…"))
        progress.start()
        for button in buttons:
            button.config(state="disabled")

        def worker():
            stack = None
            try:
                if not full:
                    events.put(start_demo(state))
                    return
                command("docker", "compose", "version")
                command("docker", "info", "--format", "{{.ServerVersion}}")
                missing = missing_models(selected)
                if missing and not allow_pull:
                    events.put("models")
                    return
                for name in missing:
                    response = rag.http("http://127.0.0.1:11434/api/pull",
                                        {"model": name, "stream": False}, timeout=1800)
                    if response.get("status") != "success":
                        raise RuntimeError("Ollama model download failed")
                stack = FullStack(state, files, selected)
                events.put((stack.start(), stack.close))
            except Exception as error:
                logging.error("Startup failed: %s (%s)", type(error).__name__,
                              getattr(error, "errno", None))
                if stack:
                    try:
                        stack.close()
                    except Exception as cleanup:
                        logging.error("Docker stop failed: %s", type(cleanup).__name__)
                events.put("port" if getattr(error, "winerror", getattr(error, "errno", None)) in (98, 10013, 10048) else "startup")

        def poll():
            nonlocal working
            try:
                value = events.get_nowait()
            except queue.Empty:
                root.after(100, poll)
                return
            working = False
            progress.stop()
            if isinstance(value, tuple):
                url, close = value
                result.extend((url + ("#es" if spanish.get() else "#en"), close))
                root.destroy()
                return
            render()
            messages = {
                "models": t("Faltan modelos de Ollama. Autoriza su descarga o elige otro modelo.",
                            "Ollama models are missing. Allow downloads or choose another model."),
                "port": t("El puerto 18765 está ocupado.", "Port 18765 is already in use."),
                "startup": t("Comprueba Docker, Ollama y el registro local. Puedes probar la demo.",
                             "Check Docker, Ollama and the local log. You can try Demo mode."),
            }
            messagebox.showerror("AgentOps Lab", messages[value])

        threading.Thread(target=worker, daemon=False).start()
        root.after(100, poll)

    ttk.Label(body, text="AgentOps Lab", font=("Segoe UI", 22, "bold")).pack(anchor="w")
    ttk.Checkbutton(body, text="Español / English", variable=spanish, command=lambda: None if working else render()).pack(anchor="w")
    demo = ttk.Button(body, command=lambda: start(False))
    demo.pack(fill="x", pady=(16, 8))
    full = ttk.Button(body, command=lambda: start(True))
    full.pack(fill="x", pady=(0, 8))
    model_row = ttk.Frame(body)
    model_row.pack(fill="x")
    model_label = ttk.Label(model_row)
    model_label.pack(side="left")
    ttk.Entry(model_row, textvariable=model, width=28).pack(side="right")
    consent = ttk.Checkbutton(body, variable=download)
    consent.pack(anchor="w", pady=6)
    links = ttk.Frame(body)
    links.pack(fill="x")
    for title, url in (
        ("Docker", "https://docs.docker.com/desktop/setup/install/windows-install/"),
        ("Ollama", "https://ollama.com/download/windows"),
        ("WebView2", "https://developer.microsoft.com/microsoft-edge/webview2/"),
    ):
        ttk.Button(links, text=title, command=lambda target=url: webbrowser.open(target)).pack(side="left")
    status = ttk.Label(body, wraplength=420)
    status.pack(anchor="w", pady=(12, 4))
    progress = ttk.Progressbar(body, mode="indeterminate")
    progress.pack(fill="x")
    buttons = (demo, full)
    gib = shutil.disk_usage(state).free / 2**30
    try:
        gpu = command("nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader", timeout=3)
    except (OSError, subprocess.SubprocessError):
        gpu = ""
    ram = ctypes.c_ulonglong()
    ram_text = ""
    if ctypes.windll.kernel32.GetPhysicallyInstalledSystemMemory(ctypes.byref(ram)):
        ram_text = f" · RAM {ram.value / 2**20:.0f} GiB"

    def render():
        demo.config(text=t("Demostración sin conexión", "Offline Demo"), state="normal")
        full.config(text=t("Modo completo", "Full Mode"),
                    state="normal" if (files / "compose.yaml").is_file() else "disabled")
        model_label.config(text=t("Modelo Ollama", "Ollama model"))
        consent.config(text=t("Autorizar descarga de los modelos que falten",
                              "Allow download of missing models"))
        status.config(text=t("Espacio disponible", "Free space") + f" {gib:.0f} GiB" + ram_text +
                      "\nGPU " + (gpu or t("NVIDIA no detectada", "NVIDIA not detected")))

    root.protocol("WM_DELETE_WINDOW", lambda: None if working else root.destroy())
    render()
    root.mainloop()
    return result


def self_test():
    with tempfile.TemporaryDirectory() as temporary:
        url, close = start_demo(Path(temporary))
        try:
            with urlopen(url + "/api/info", timeout=5) as response:
                info = json.load(response)
            if info["workflow"] != "local" or {row["lang"] for row in info["recordings"]} != {"es", "en"}:
                raise RuntimeError("The package does not contain both sets of recordings")
            if not info.get("policies"):
                raise RuntimeError("Missing policy index in the packaged demo")
            for path, marker in (("/", b'id="send"'), ("/app.js", b"info.policies"),
                                 ("/style.css", b".reference")):
                with urlopen(url + path, timeout=5) as response:
                    if marker not in response.read():
                        raise RuntimeError(f"Missing desktop UI in {path}")
            import webview
            from webview.platforms import edgechromium
        finally:
            close()


def main():
    state = Path(os.environ["LOCALAPPDATA"]) / "AgentOpsLab"
    state.mkdir(exist_ok=True)
    logging.basicConfig(handlers=[RotatingFileHandler(
        state / "desktop.log", maxBytes=256_000, backupCount=2, encoding="utf-8")],
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateMutexW.restype = ctypes.c_void_p
    mutex = kernel.CreateMutexW(None, False, "Local\\AgentOpsLabDesktop")
    if not mutex or ctypes.get_last_error() == 183:
        return
    close = None
    try:
        bundled = getattr(sys, "frozen", False)
        files = rag.ROOT / "stack" if bundled else rag.ROOT
        selection = choose(state, files)
        if selection:
            url, close = selection
            import webview
            webview.create_window("AgentOps Lab", url, min_size=(760, 550), width=1250, height=800)
            webview.start(gui="edgechromium", private_mode=False, storage_path=str(state / "webview"))
    except Exception as error:
        logging.error("Desktop window failed: %s", type(error).__name__)
        ctypes.windll.user32.MessageBoxW(None,
            "Check Microsoft Edge WebView2 and the local log.\n"
            "Comprueba Microsoft Edge WebView2 y el registro local.",
            "AgentOps Lab", 16)
    finally:
        try:
            if close:
                close()
        except Exception as error:
            logging.error("Shutdown failed: %s", type(error).__name__)
        finally:
            kernel.CloseHandle(ctypes.c_void_p(mutex))


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
    else:
        main()
