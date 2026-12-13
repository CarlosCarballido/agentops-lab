"""Reconcile integration evidence with the private SQLite database in read-only mode."""
import json
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

from flow_check import check
import rag

ROOT = Path(__file__).resolve().parent


def read(name):
    return json.loads((ROOT / "evidence" / (name + ".json")).read_text("utf8"))


def inspect_run(db, rid, ticket=None):
    row = db.execute("SELECT body FROM runs WHERE id=?", (rid,)).fetchone()
    check(row is not None, f"Missing run {rid}")
    run = json.loads(row[0])
    check(run["id"] == rid and run["corpus"] == rag.DIGEST and not run.get("recorded"),
          f"Unexpected identity, corpus or demo mode {rid}")
    check(run["citations"] == rag.verify(run["citations"], run["retrieved"]), f"Invalid citations {rid}")
    check(run["sources"] == [rag.ACTIVE[k] for k in run["citations"]], f"Source mismatch {rid}")
    tickets = db.execute("SELECT id,snapshot FROM tickets WHERE run=?", (rid,)).fetchall()
    check(len(tickets) == int(bool(ticket)), f"Unexpected ticket count {rid}")
    if ticket:
        snapshot = json.loads(tickets[0][1])
        check(run["state"] == "registered" and run["workflow"] == "n8n", f"Wrong workflow {rid}")
        check(run["ticket"] == tickets[0][0] == ticket, f"Ticket mismatch {rid}")
        check(snapshot["state"] == "confirmed" and all(snapshot[k] == run[k] for k in
              ("id","version","fields","decision","citations")), f"Approval mismatch {rid}")
        events = run["events"]
        registrations = [e for e in events if e["event"] == "registered"]
        check(len(registrations) == 1 and registrations[0]["execution"].isdecimal(), f"Execution mismatch {rid}")
        approval = [e for e in events if e["event"] in ("confirmed", "registered", "ack")]
        check([e["event"] for e in approval] == ["confirmed", "registered", "ack"]
              and all(e["version"] == run["version"] for e in approval)
              and all(e["ticket"] == ticket for e in approval[1:]), f"Invalid confirmation sequence {rid}")
    return run


def audit(db, stack, evaluation, browser, mcp):
    check(stack["indexed"] == len(rag.ACTIVE) and stack["collection"] == rag.COL, "Index mismatch")
    check(stack["staleRejected"] and stack["verifiedSnapshot"], "Consent checks missing")
    start = datetime.fromisoformat(evaluation["start"])
    browser_start = datetime.fromisoformat(browser["run"]["events"][0]["time"])
    check(datetime.fromisoformat(stack["cancelled"]["events"][-1]["time"]) <= start < browser_start,
          "Reports out of order. Run the complete validation before auditing.")
    check(evaluation["workflow"] == "n8n" and evaluation["retrieval"] == "Qdrant + " + rag.EMBED,
          "Unexpected evaluation backend")
    cases = {item["case"]: item for split in ("dev", "holdout")
             for item in json.loads((ROOT / "cases" / (split + ".json")).read_text("utf8"))}
    pairs = {(case, mode) for case in cases for mode in ("semantic", "hybrid")}
    rows = evaluation["rows"]
    check(len(rows) == len(pairs) and {(r["case"], r["mode"]) for r in rows} == pairs,
          "Incomplete evaluation or duplicate case")
    ids = [row["run"] for row in rows]
    for data in (stack, browser):
        run = data["run"]
        ids.extend([run["id"], data["cancelled"]["id"]])
        current = inspect_run(db, run["id"], run["ticket"])
        check(current["version"] == 3 and current["fields"] == run["fields"], "Wrong revision")
        check(data.get("repeated", data.get("replayTicket")) == run["ticket"], "Reconfirmation failed")
        check(inspect_run(db, data["cancelled"]["id"])["state"] == "cancelled", "Cancellation failed")
    check(len(set(ids)) == len(ids), "Reused run ID")
    check(not browser["errors"] and mcp["writeRejected"], "Browser or MCP check failed")
    check(mcp["status"]["ticket"] == browser["run"]["ticket"] and mcp["status"]["state"] == "registered"
          and all(mcp["status"][k] == browser["run"]["decision"][k] for k in ("team", "priority")),
          "MCP did not read the browser ticket")
    failed = []
    tickets = 2
    cancelled = 2
    states = {"answer": "answer", "conflict": "answer", "abstain": "answer",
              "cancel": "cancelled", "triage": "draft", "incomplete": "missing", "retry": "registered"}
    for row in rows:
        case = cases[row["case"]]
        ticket = None
        if case["action"] == "retry":
            check(row.get("ids") and row["ids"][0] and row["ids"][0] == row["ids"][1], "Unstable ticket")
            ticket = row["ids"][0]
        run = inspect_run(db, row["run"], ticket)
        check(start <= datetime.fromisoformat(run["events"][0]["time"]) <= browser_start, "Stale evaluation")
        check(run["q"] == case["q"] and run["mode"] == row["mode"], "Question mismatch")
        check(row["action"] == case["action"] and row["writes"] == int(bool(ticket)), "Action mismatch")
        tickets += int(bool(ticket))
        cancelled += int(run["state"] == "cancelled")
        check(all(run[k] == row[k] for k in ("citations", "retrieved", "answer", "abstain", "facts", "lang")),
              "Trace mismatch")
        decision = run.get("decision") or {}
        if (not row["ok"] or run["state"] != states[case["action"]]
                or (case["action"] == "triage" and case["expect"] !=
                    f"{decision.get('priority')} {decision.get('team')}")
                or (case["action"] == "abstain" and not run["abstain"])
                or (case["action"] == "conflict" and not run["conflict"])
                or set(run["citations"]) != set(case["expected"]) or set(run["retrieved"]) - rag.ACTIVE.keys()):
            failed.append([row["case"], row["mode"]])
    return dict(runs=len(ids), questions=len(rows), tickets=tickets,
                cancelled=cancelled, failures=failed,
                browser=browser["browser"], mcp_ticket=mcp["status"]["ticket"])


if __name__ == "__main__":
    database = (ROOT / ".local/stack/lab.sqlite").as_uri() + "?mode=ro"
    with closing(sqlite3.connect(database, uri=True)) as db:
        report = audit(db, read("stack"), read("evaluation-stack"), read("browser-n8n"), read("mcp-stack"))
    print(json.dumps(report, indent=2))
    result = ROOT / "evidence/audit-stack.json"
    result.write_text(json.dumps(report, indent=2)+"\n", encoding="utf8")
    if report["failures"]:
        raise SystemExit("Some answers need review")
