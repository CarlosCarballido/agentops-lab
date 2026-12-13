import os,subprocess,threading,sys
import server
if "--replay" in sys.argv:
    import tempfile, lab, rag
    from pathlib import Path
    from replay import Recordings
    if lab.HOOK or rag.QDRANT or "--mcp" in sys.argv:
        raise SystemExit("Replay requires local mode without MCP")
    temp=tempfile.TemporaryDirectory()
    lab.DB=Path(temp.name)/"replay.sqlite"
    lab.REPLAY=Recordings(Path("evidence/evaluation-local.json"))
    os.environ["EXPECT_REPLAY"]="1"
s=server.preview()
threading.Thread(target=s.serve_forever,daemon=True).start()
try:
    os.environ["LAB_PYTHON"]=sys.executable
    subprocess.run(["node","demo.cjs"],check=True)
    if "--mcp" in sys.argv:
        subprocess.run(["node","client.cjs"],check=True)
finally:
    s.shutdown()
    s.server_close()
    if "--replay" in sys.argv:
        temp.cleanup()
