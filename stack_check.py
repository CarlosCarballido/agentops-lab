"""Run in the API container, using the same database as the live API."""
import time
import rag
from flow_check import validate, save_report, check


def main():
    base = "http://127.0.0.1:8000"
    deadline = time.monotonic() + 300
    while True:
        try:
            rag.http(base + "/api/info", timeout=3)
            rag.http("http://n8n:5678/healthz/readiness", timeout=3)
            break
        except (OSError, ValueError) as exc:
            if time.monotonic() >= deadline:
                raise SystemExit(f"Startup failed: {exc}. Check docker compose logs api n8n qdrant")
            time.sleep(2)
    url = rag.QDRANT + "/collections/" + rag.COL + "/points/count"
    count = rag.http(url, {"exact": True})["result"]["count"]
    check(count == len(rag.ACTIVE), "Wrong Qdrant collection size")
    report = validate(base, "n8n", "Qdrant")
    report.update(collection=rag.COL, indexed=count, embedding=rag.EMBED)
    save_report(report, "stack.json")


if __name__ == "__main__":
    main()
