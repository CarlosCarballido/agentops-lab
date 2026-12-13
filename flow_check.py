"""Exercise the API over HTTP and verify the consented snapshots in SQLite."""
import json
import uuid
from pathlib import Path
import lab
import rag


def check(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def validate(base, workflow, index):
    def call(path, body=None):
        return rag.http(base + "/api/" + path, body, timeout=420)

    info = call("info")
    check(info["workflow"] == workflow and info["index"] == index, "Unexpected backend")
    check(info["model"] == rag.MODEL and info["corpus"] == rag.DIGEST, "Different corpus or model")

    def ask(q, lang="es"):
        rid = uuid.uuid4().hex
        result = call("ask", dict(q=q, id=rid, lang=lang, mode="hybrid"))
        check(result["id"] == rid and result["state"] == "answer", "Unexpected initial state")
        check(result["citations"] and rag.verify(result["citations"], result["retrieved"]) == result["citations"],
              "Missing or invalid evidence")
        return result

    def change(run, op, **extra):
        return call("runs/" + run["id"], dict(op=op, version=run["version"], **extra))

    theft = ask("Me han robado el portátil de trabajo. ¿Qué tengo que hacer?")
    check("SEC-01-2a" in theft["citations"], "Missing theft citation")
    missing = change(theft, "open")
    check(set(missing["decision"]["missing"]) == {"asset", "place"}, "Unexpected missing fields")
    draft = change(missing, "edit", fields=dict(asset="LM-204", place="Santiago"))
    edited = change(draft, "edit", fields=dict(place="Estación de Santiago"))
    check(edited["version"] == 3 and edited["decision"] == dict(
        missing=[], priority="P2", team="security", rule="SEC-02"), "Incorrect security triage")
    from urllib.error import HTTPError
    try:
        change(draft, "confirm")
    except HTTPError as exc:
        check(exc.code == 409, "Unexpected rejection of stale version")
    else:
        raise RuntimeError("Stale consent accepted")
    with lab.tx() as db:
        check(not db.execute("SELECT id FROM tickets WHERE run=?", (theft["id"],)).fetchone(),
              "Premature write")
    first = change(edited, "confirm")
    check(first["state"] == "registered" and first["workflow"] == workflow, "Registration incomplete")
    check(any(e["event"] == "ack" for e in first["events"]), "No valid acknowledgement")
    execution = next(e["execution"] for e in first["events"] if e["event"] == "registered")
    if workflow == "n8n":
        check(execution.isdecimal(), "Missing n8n execution ID")
    check(change(edited, "confirm")["ticket"] == first["ticket"], "Ticket changed on retry")
    check(call("tickets/" + first["ticket"])["id"] == theft["id"], "Lookup mismatch")

    vpn = change(ask("Falla la VPN."), "open")
    check(vpn["state"] == "missing" and {"scope","effect"} <= set(vpn["decision"]["missing"]),
          "VPN scope or impact inferred without evidence")
    revised = change(vpn, "edit", fields=dict(summary="VPN de Ventas", scope="group", effect="blocked"))
    check(revised["decision"]["priority"] == "P2" and revised["decision"]["team"] == "network",
          "Incorrect VPN triage after clarification")
    cancelled = change(revised, "cancel")
    check(cancelled["state"] == "cancelled", "Cancellation failed")

    with lab.tx() as db:
        rows = db.execute("SELECT id,snapshot FROM tickets WHERE run=?", (theft["id"],)).fetchall()
        check(len(rows) == 1 and rows[0][0] == first["ticket"], "Ticket missing or duplicated")
        snapshot = json.loads(rows[0][1])
        check(snapshot["version"] == 3 and snapshot["fields"] == edited["fields"]
              and snapshot["decision"] == edited["decision"] and snapshot["state"] == "confirmed",
              "Wrong consent snapshot")
        check(not db.execute("SELECT id FROM tickets WHERE run=?", (vpn["id"],)).fetchone(),
              "Cancelled proposal wrote a ticket")
    return dict(info=info, run=first, cancelled=cancelled, staleRejected=True,
                replayTicket=first["ticket"], verifiedSnapshot=True, writes=1, cancelledWrites=0)


def save_report(report, name):
    out = Path("evidence") / name
    out.parent.mkdir(exist_ok=True)
    temp = out.with_suffix(".tmp")
    temp.write_text(json.dumps(report, ensure_ascii=False, indent=2), "utf8")
    temp.replace(out)
    print(out, report["run"]["ticket"], report["info"]["workflow"], "OK")


if __name__ == "__main__":
    import tempfile
    import threading
    import server
    if lab.HOOK or rag.QDRANT:
        raise SystemExit("Local check requires no WORKFLOW_URL or QDRANT_URL")
    with tempfile.TemporaryDirectory() as root:
        lab.DB = Path(root) / "flow.sqlite"
        with server.preview(port=0) as api:
            thread = threading.Thread(target=api.serve_forever, daemon=True)
            thread.start()
            try:
                report = validate(f"http://127.0.0.1:{api.server_port}", "local", "Qwen · cosine")
                save_report(report, "flow-local.json")
            finally:
                api.shutdown()
                thread.join()
