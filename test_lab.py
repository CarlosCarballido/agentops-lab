import json, tempfile, uuid, unittest, threading, sqlite3, os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import lab,rag,server

class TestLab(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for obj,key,value in [(lab,"DB",Path(tmp.name)/"test.sqlite"),(lab,"HOOK",""),(rag,"QDRANT","")]:
            p=patch.object(obj,key,value)
            p.start()
            self.addCleanup(p.stop)
        lab.init()
        self.id=uuid.uuid4().hex
        self.data=dict(q="Me han robado el portátil",id=self.id,lang="es")
        self.fixture=json.loads(Path("evidence/browser-local.json").read_text("utf8"))["run"]
        self.data["mode"]=self.fixture["mode"]
    def ask(self):
        keys="answer citations retrieved facts sources abstain mode".split()
        with patch.object(rag,"answer",return_value={k:self.fixture[k] for k in keys}):
            return lab.ask(self.data)
    def act(self,op,v,**d):
        return lab.act(self.id,dict(op=op,version=v,**d))
    def ready(self):
        self.ask()
        self.act("open",0)
        return self.act("edit",1,fields=dict(asset="LM-204",place="Santiago"))
    def callback(self,v):
        return dict(id=self.id,version=v,execution="101",proof=lab.signature(self.id,v))
    def count(self):
        with lab.tx() as c:
            return c.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]
    def test_read_only_and_repeated_key(self):
        self.assertEqual(self.ask()["state"],"answer")
        self.assertEqual(lab.ask(self.data)["version"],0)
        with self.assertRaises(lab.Error):
            lab.ask(dict(self.data,q="different"))
        self.assertEqual(self.count(),0)
    def test_missing_fields_and_cancel(self):
        self.ask()
        self.act("open",0)
        r=self.act("edit",1,fields={"asset":"LM-123"})
        self.assertEqual(r["decision"]["missing"],["place"])
        with self.assertRaises(lab.Error):
            self.act("confirm",2)
        self.act("cancel",2)
        with self.assertRaises(lab.Error):
            self.act("confirm",2)
        with self.assertRaises(lab.Error):
            lab.register(self.callback(2))
        self.assertEqual(self.count(),0)
    def test_exact_consent(self):
        self.ready()
        self.act("edit",2,fields={"place":"Ourense"})
        with self.assertRaisesRegex(lab.Error,"stale"):
            self.act("confirm",2)
        with self.assertRaises(lab.Error):
            lab.register(self.callback(3))
        self.assertEqual(self.count(),0)
        r=self.act("confirm",3)
        self.assertEqual(r["state"],"registered")
        with self.assertRaises(lab.Error):
            self.act("edit",3,fields={"place":"Vigo"})
        with lab.tx() as c:
            snapshot=json.loads(c.execute("SELECT snapshot FROM tickets").fetchone()[0])
        self.assertEqual(snapshot["fields"]["place"],"Ourense")
        self.assertEqual(snapshot["version"],3)
    def test_concurrent_confirmation_and_callback(self):
        self.ready()
        with ThreadPoolExecutor(6) as pool:
            result=list(pool.map(lambda i:self.act("confirm",2) if i<6 else lab.register(self.callback(2)),range(14)))
        self.assertEqual(len({r["ticket"] for r in result}),1)
        self.assertEqual(self.count(),1)
        self.assertEqual(self.act("open",0)["ticket"],result[0]["ticket"])
        self.assertNotIn("proof",json.dumps(result))
    def test_http_workflow_double(self):
        self.ready()
        received=[]
        class Workflow(BaseHTTPRequestHandler):
            def log_message(self,*args): pass
            def do_POST(self):
                data=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                for i in ("501","502"):
                    received.append(rag.http(callback_url,dict(data,execution=i)))
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps(received[-1]).encode())
        with ThreadingHTTPServer(("127.0.0.1",0),server.Preview) as api,ThreadingHTTPServer(("127.0.0.1",0),Workflow) as flow:
            callback_url=f"http://127.0.0.1:{api.server_port}/internal/register"
            lab.HOOK=f"http://127.0.0.1:{flow.server_port}/webhook/agentops-lab-v1"
            for s in [api,flow]:
                threading.Thread(target=s.serve_forever,daemon=True).start()
            try:
                r=self.act("confirm",2)
            finally:
                api.shutdown()
                flow.shutdown()
        self.assertEqual(received[0],received[1])
        self.assertEqual(r["ticket"],received[0]["ticket"])
        self.assertEqual(self.count(),1)
        self.assertEqual(r["events"][-1]["event"],"ack")
    def test_timeout_and_retry(self):
        self.ready()
        with patch.object(lab,"dispatch",side_effect=TimeoutError()):
            self.assertEqual(self.act("confirm",2)["state"],"confirmed")
        self.assertEqual(self.count(),0)
        with self.assertRaises(lab.Error):
            lab.register(dict(self.callback(2),proof="bad"))
        self.act("confirm",2)
        self.assertEqual(self.count(),1)
    def test_bad_ack_does_not_override_persisted_consent(self):
        self.ready()
        def incorrect_ack(rid,v):
            return dict(lab.register(self.callback(v)),version=v+1)
        with patch.object(lab,"dispatch",side_effect=incorrect_ack):
            r=self.act("confirm",2)
        self.assertEqual(r["events"][-1]["event"],"unacknowledged")
        self.assertEqual(self.act("confirm",2)["ticket"],r["ticket"])
        self.assertEqual(self.count(),1)
    def test_topic_coverage_keeps_rank_and_multiple_subjects(self):
        ranked = ["EQ-02-4a", "IT-03-4a", "SEC-01-2a", "SEC-01-3a", "IT-03-2a", "SEC-01-4a"]
        self.assertEqual(rag.cover_topics(ranked, ["vpn"]), ranked[:3] + ["IT-03-2a"])
        self.assertEqual(rag.cover_topics(ranked, ["identity", "vpn", "usb"]),
                         [ranked[0], ranked[3], ranked[4], ranked[5]])
        for topics in ([], ["other"], ["screen", "email"], ["unknown"]):
            self.assertEqual(rag.cover_topics(ranked, topics), ranked[:4])

    def test_invalid_embedding_batches(self):
        for vectors in [None, [], [[1]], [[0],[1]], [[1],[1,2]], [[True],[1]], [[1],[float("nan")]]]:
            with patch.object(rag,"http",return_value={"embeddings":vectors}),self.assertRaises(ValueError):
                rag.embed(["one","two"])
    def test_incomplete_index(self):
        def fake(url,*args):
            if url.endswith("/collections"):
                return {"result":{"collections":[{"name":rag.COL}]}}
            if url.endswith("/count"):
                return {"result":{"count":0}}
            return {"result":{"status":"completed"}}
        with patch.object(rag,"QDRANT","http://fake"),patch.object(rag,"embed",lambda texts:[[1]]*len(texts)),patch.object(rag,"http",fake):
            with self.assertRaises(RuntimeError):
                rag.ingest()
    def test_policy_index_only_lists_current_documents_once(self):
        policies = lab.api("/api/info")["policies"]
        active = {p["doc"]: p for p in rag.ACTIVE.values()}
        self.assertCountEqual([p["doc"] for p in policies], active.keys())
        for policy in policies:
            page = active[policy["doc"]]
            self.assertEqual(policy, {key: page[key] for key in ("doc", "version", "title")})

    def test_all_recordings_without_inference(self):
        from replay import Recordings
        records=Recordings(Path("evidence/evaluation-local.json"))
        with patch.object(lab,"REPLAY",records),patch.object(rag,"http",side_effect=AssertionError("network")):
            self.assertEqual(len(lab.api("/api/info")["recordings"]),36)
            for item in records.questions():
                for mode in ("semantic","hybrid"):
                    r=lab.ask(dict(**item,id=uuid.uuid4().hex,mode=mode))
                    self.assertTrue(r["recorded"])
                    self.assertEqual(r["state"],"answer")
                    self.assertEqual(r["citations"],[p["id"] for p in r["sources"]])
            with self.assertRaisesRegex(lab.Error,"recording"):
                lab.ask(dict(self.data,q="Consulta fuera del catálogo"))
            self.assertEqual(self.count(),0)
    def test_replay_roundtrip(self):
        from replay import Recordings
        from flow_check import validate
        records=Recordings(Path("evidence/evaluation-local.json"))
        with patch.object(lab,"REPLAY",records),server.preview(port=0) as api:
            thread=threading.Thread(target=api.serve_forever,daemon=True)
            thread.start()
            try:
                report=validate(f"http://127.0.0.1:{api.server_port}","local","Qwen · cosine")
                self.assertEqual(report["writes"],1)
                self.assertTrue(report["run"]["recorded"])
            finally:
                api.shutdown()
                thread.join()
    def test_scoring_on_recorded_outputs(self):
        from replay import Recordings
        import evaluate_lab
        records=Recordings(Path("evidence/evaluation-local.json"))
        with patch.object(lab,"REPLAY",records),patch.object(evaluate_lab,"stack",False):
            for mode in ("semantic","hybrid"):
                rows=[dict(**case,**evaluate_lab.measure(case,mode)) for case in evaluate_lab.cases]
                report=evaluate_lab.summary(rows)
                self.assertEqual(report["n"],36)
                self.assertEqual(report["action_accuracy"],1)
                self.assertEqual(report["exact_sources"],1)
                self.assertEqual(report["duplicates"],0)
                self.assertEqual(report["retries"],2)
        self.assertEqual(self.count(),4)
    def test_ollama_down(self):
        with patch.object(rag,"OLLAMA","http://127.0.0.1:1"):
            status,_,body=server.route("POST","/api/ask",json.dumps(self.data).encode(),{"content-type":"application/json"})
        self.assertEqual(status,503)
        self.assertEqual(json.loads(body),{"error":"inference"})
        self.assertEqual(self.count(),0)
    def test_invalid_citations(self):
        for i in ("OLD-01-1a","SEC-01-3a","fake"):
            with self.assertRaises(ValueError):
                rag.verify([i],["SEC-01-2a"])
        with patch.object(rag,"infer",side_effect=[{"topics":["theft"]},{"citations":["fake"],"answer":"invented"}]):
            with self.assertRaisesRegex(lab.Error,"inference"):
                lab.ask(self.data)
    def test_archived_and_reingestion(self):
        self.assertEqual(rag.ingest(),rag.ingest())
        self.assertFalse(any(i.startswith("OLD") for i in rag.search("old",["password"])))
        with self.assertRaises(lab.Error):
            lab.api("/api/excerpt/OLD-01-1a")
    def test_matrix(self):
        for scope,levels in zip(["individual","group","organization"],["334","234","123"]):
            for effect,level in zip(["blocked","degraded","minor"],levels):
                f=dict(theft=False,summary="VPN",scope=scope,effect=effect,category="network")
                self.assertEqual(lab.triage(f)["priority"],"P"+level)
                self.assertEqual(lab.triage(dict(f,category="security"))["priority"],"P"+min(level,"2"))
    def test_impact_requires_evidence(self):
        for q in ["Falla la VPN.","Outlook error","Se ha roto Excel"]:
            self.assertEqual(lab.supported_fields(q,dict(scope="individual",effect="blocked")),("",""))
    def test_group_blocked_in_spanish(self):
        self.assertEqual(lab.supported_fields("El departamento está sin VPN. No podemos trabajar.",
                         dict(scope="group",effect="blocked")),("group","blocked"))
    def test_secret_and_rule_override(self):
        with self.assertRaisesRegex(lab.Error,"secret"):
            lab.ask(dict(self.data,q="password=test"))
        self.ready()
        with self.assertRaises(lab.Error):
            self.act("edit",2,fields={"priority":"P1"})
    def test_workflow_export(self):
        w=json.loads(Path("n8n/agentops-lab.json").read_text("utf8"))
        self.assertEqual(len(w["nodes"]),2)
        self.assertEqual(w["nodes"][1]["parameters"]["url"],"http://api:8000/internal/register")
        self.assertNotIn("credentials",json.dumps(w))
        self.assertEqual(w["settings"]["saveDataSuccessExecution"],"none")
    def test_wrong_schema(self):
        with patch.object(rag,"http",return_value={"message":{"content":'{"scope":"admin"}'}}):
            with self.assertRaises(ValueError):
                rag.extract("VPN")
    def test_fake_qdrant_rest(self):
        calls=[]
        def fake(url,data=None,method=None,**kwargs):
            calls.append((url,data,method))
            if url.endswith("/collections"):
                return {"result":{"collections":[]}}
            if url.endswith("/count"):
                return {"result":{"count":len(rag.ACTIVE)}}
            if url.endswith("?wait=true"):
                return {"result":{"status":"completed"}}
            return {}
        with patch.object(rag,"QDRANT","http://fake"),patch.object(rag,"http",fake),patch.object(rag,"embed",lambda texts:[[1.,0.]]*len(texts)):
            rag.ingest()
            ids=[p["id"] for p in calls[-2][1]["points"]]
            rag.ingest()
            self.assertEqual(ids,[p["id"] for p in calls[-2][1]["points"]])
            self.assertEqual(len(set(ids)),len(rag.ACTIVE))
