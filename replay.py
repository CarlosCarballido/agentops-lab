"""Reproduce the recorded queries, keeping all new ticket operations local."""
import json
from pathlib import Path
import webbrowser
import lab
import rag
import server


class Recordings:
    def __init__(self, path):
        report = json.loads(path.read_text("utf8"))
        if report["corpus"] != rag.DIGEST or report["model"] != rag.MODEL:
            raise ValueError("The installed policies or model differ from the recording")
        self.rows = {}
        for row in report["rows"]:
            key = row["lang"], row["mode"], row["q"]
            if key in self.rows or "error" in row:
                raise ValueError("Duplicate or incomplete recording")
            self.rows[key] = row

    def questions(self):
        return [dict(lang=lang, q=q) for lang, mode, q in self.rows if mode == "hybrid"]

    def answer(self, q, lang, mode):
        row = self.rows.get((lang, mode, q))
        lab.require(row, 422, "recording")
        ids = rag.search(q, row["facts"]["topics"], mode)
        if ids != row["retrieved"]:
            raise ValueError("Retrieval differs from the recording")
        cites = rag.verify(row["citations"], ids)
        sources = [rag.ACTIVE[i] for i in cites]
        return dict(answer=row["answer"], facts=row["facts"].copy(), retrieved=ids,
                    citations=cites, sources=sources, abstain=not cites, mode=mode,
                    conflict=sum(p.get("conflict") == "loan-limit" for p in sources) == 2,
                    recorded=True)


if __name__ == "__main__":
    import os
    import sys
    os.chdir(rag.ROOT)
    if lab.HOOK or rag.QDRANT:
        raise SystemExit("Replay requires WORKFLOW_URL and QDRANT_URL to be unset")
    lab.DB = Path(".local/replay.sqlite")
    lab.REPLAY = Recordings(Path("evidence/evaluation-local.json"))
    with server.preview() as api:
        url = "http://127.0.0.1:18765"
        print("Demo grabada de AgentOps Lab", url, flush=True)
        if "--open" in sys.argv:
            webbrowser.open(url)
        try:
            api.serve_forever()
        except KeyboardInterrupt:
            pass
