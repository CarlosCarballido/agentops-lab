from pathlib import Path

installer = Path(SPECPATH)
root = installer.parent
icon = str(installer / "assets" / "agentops.ico")
web = ["web/index.html", "web/app.js", "web/style.css", "corpus/policies.json"]
stack = [
    *web, "Dockerfile", ".dockerignore", "compose.yaml", "requirements.txt",
    "main.py", "server.py", "lab.py", "rag.py", "mcp_read.py", "n8n/agentops-lab.json",
    "cases/dev.json", "cases/holdout.json",
]
desktop_data = [(str(root / name), str(Path(name).parent)) for name in
                [*web, "evidence/evaluation-local.json"]]
desktop_data += [(str(root / name), str(Path("stack") / Path(name).parent)) for name in stack]

desktop = Analysis([str(installer / "launcher.py")],
                   pathex=[str(root), str(installer)], datas=desktop_data)
desktop_exe = EXE(PYZ(desktop.pure), desktop.scripts, [], exclude_binaries=True,
                  name="AgentOps-Lab", console=False, icon=icon, upx=False)
mcp = Analysis([str(root / "mcp_read.py")], pathex=[str(root)])
mcp_exe = EXE(PYZ(mcp.pure), mcp.scripts, [], exclude_binaries=True,
              name="AgentOps-Lab-MCP", console=True, icon=icon, upx=False)
bundle = COLLECT(desktop_exe, mcp_exe, desktop.binaries, mcp.binaries,
                 desktop.datas, mcp.datas, name="AgentOps-Lab", upx=False)
