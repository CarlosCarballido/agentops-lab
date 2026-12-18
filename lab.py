import hashlib, hmac, json, os, re, secrets, sqlite3, uuid
from contextlib import contextmanager, closing
from datetime import datetime, timezone
from pathlib import Path
import rag

DB=Path(os.getenv("LAB_DB", ".local/lab.sqlite"))
HOOK=os.getenv("WORKFLOW_URL","")
REPLAY=None
KEY=secrets.token_bytes(32)
MATRIX={"organization":["P1","P2","P3"],"group":["P2","P3","P4"],"individual":["P3","P3","P4"]}
CHOICES={"scope":rag.SCOPES,"effect":rag.EFFECTS,"category":rag.CATEGORIES}
SECRET=re.compile(r"(password|contrase[ñn]a|api[_ -]?key|token|clave)\s*(?:es\b|is\b|[=:])\s*\S+|Bearer\s+\S+|gh[pousr]_\w{12,}|sk-\w{15,}",re.I)

class Error(Exception):
    def __init__(self,status,reason):
        self.status=status
        self.reason=reason
        super().__init__(reason)

def require(condition,status=422,msg="invalid"):
    if not condition:
        raise Error(status,msg)

def clean(s,limit):
    require(type(s)==str and len(s)<=limit)
    require(not SECRET.search(s),422,"secret")
    return " ".join(s.split())

def supported_fields(q,facts):
    """Conservative evidence gate for the two impact axes. Missing facts go to the form."""
    scope=facts["scope"]
    effect=facts["effect"]
    hints={"individual":r"\b(yo|me|mi|mí|puedo|tengo|i|my|mine|myself)\b",
           "group":r"\b(nos|varios|grupo|departamento|equipo|ventas|department|team|we|us|group)\b",
           "organization":r"\b(empresa|organización|compañía|company|everyone|organization|organisation)\b"}
    if scope and not re.search(hints[scope],q,re.I):
        scope=""
    impacts={"blocked":r"bloque|no (?:pued|podemos|conect|funcion)|caíd|impide|sin acceso|nadie|cannot|can't|unable|locked|blocked|outage|down",
             "minor":r"menor|estétic|cosmétic|normalidad|minor|cosmetic|visual|normally",
             "degraded":r"lento|parcial|dificultad|intermit|degrad|slow|partial|alternative|alternativa"}
    if effect and not re.search(impacts[effect],q,re.I):
        effect=""
    return scope,effect

def triage(fields):
    theft=fields["theft"]
    missing=[k for k in (["asset","place"] if theft else ["summary","scope","effect"]) if not fields[k]]
    if missing:
        return {"missing":missing}
    if theft:
        return dict(missing=[],priority="P2",team="security",rule="SEC-02")
    priority=MATRIX[fields["scope"]][rag.EFFECTS.index(fields["effect"])]
    rule="IT-01"
    if fields["category"]=="security" and priority>"P2":
        rule="SEC-01"
        priority="P2"
    return dict(missing=[],priority=priority,team=fields["category"],rule=rule)

@contextmanager
def tx():
    DB.parent.mkdir(exist_ok=True,parents=True)
    with closing(sqlite3.connect(DB,timeout=15,isolation_level=None)) as c:
        c.execute("BEGIN IMMEDIATE")
        try:
            yield c
            c.commit()
        except BaseException:
            c.rollback()
            raise

def init():
    with tx() as c:
        c.execute("CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY, body TEXT NOT NULL)")
        c.execute("CREATE TABLE IF NOT EXISTS tickets(id TEXT PRIMARY KEY, run TEXT UNIQUE NOT NULL, snapshot TEXT NOT NULL)")

def get(c,rid):
    row=c.execute("SELECT body FROM runs WHERE id=?",(rid,)).fetchone()
    require(row,404,"unknown")
    return json.loads(row[0])

def save(c,r,event,**detail):
    r["events"].append(dict(event=event,time=datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
                            version=r["version"],**detail))
    c.execute("INSERT OR REPLACE INTO runs VALUES (?,?)",(r["id"],json.dumps(r)))

def ask(d):
    rid=d["id"]
    require(type(rid)==str and re.fullmatch("[a-f0-9]{32}",rid))
    q=clean(d["q"],700)
    lang=d["lang"]
    mode=d.get("mode","semantic")
    require(q and lang in ("es","en") and mode in ("semantic","hybrid"))
    with tx() as c:
        existing=c.execute("SELECT body FROM runs WHERE id=?",(rid,)).fetchone()
        if existing:
            r=json.loads(existing[0])
            require((r["q"],r["lang"],r["mode"])==(q,lang,mode),409,"key")
            return r
    try:
        result=(REPLAY or rag).answer(q,lang,mode)
    except (OSError,ValueError,KeyError,TypeError):
        raise Error(503,"inference") from None
    facts=result["facts"]
    theft="theft" in facts["topics"] and "SEC-01-2a" in result["citations"]
    category=facts["category"]
    if len(set(facts["topics"]))==1:
        category={"vpn":"network","phishing":"security","screen":"hardware","software":"software",
                  "email":"email","identity":"identity"}.get(facts["topics"][0],category)
    scope,effect=supported_fields(q,facts)
    fields=dict(theft=theft,asset="",place="",category="security" if theft else category,
                scope=scope,effect=effect,summary=clean(facts["summary"],130))
    if theft:
        fields.update(summary="Robo o pérdida de portátil" if lang=="es" else "Stolen or lost laptop",scope="",effect="")
        tag=re.search(r"\b[A-Za-z]{2,6}-\d{2,8}\b",q)
        if tag:
            fields["asset"]=tag.group().upper()
    r=dict(id=rid,q=q,lang=lang,version=0,state="answer",events=[],fields=fields,
           corpus=rag.DIGEST,model=rag.MODEL,**result)
    with tx() as c:
        if c.execute("SELECT 1 FROM runs WHERE id=?",(rid,)).fetchone():
            prev=get(c,rid)
            require((prev["q"],prev["lang"],prev["mode"])==(q,lang,mode),409,"key")
            return prev
        save(c,r,"retrieval",retrieved=r["retrieved"],citations=r["citations"])
    return r

def signature(rid,v):
    return hmac.new(KEY,f"register|{rid}|{v}".encode(),hashlib.sha256).hexdigest()

def register(d):
    rid,v=d["id"],d["version"]
    require(type(v)==int and type(rid)==str and type(d.get("proof"))==str and
            hmac.compare_digest(d["proof"].encode(),signature(rid,v).encode()),403,"proof")
    execution=d["execution"]
    require(type(execution)==str and re.fullmatch(r"(?:[0-9]{1,24}|local-[a-f0-9]{8})",execution))
    with tx() as c:
        r=get(c,rid)
        require(r["version"]==v and r["state"] in ("confirmed","registered"),409,"unconfirmed")
        if r["state"]=="confirmed":
            ticket="AL-"+uuid.uuid4().hex[:10].upper()
            c.execute("INSERT INTO tickets VALUES (?,?,?)",(ticket,rid,json.dumps(r)))
            r.update(state="registered",ticket=ticket,workflow="n8n" if HOOK else "local")
            save(c,r,"registered",execution=execution,ticket=ticket)
        else:
            save(c,r,"retry",execution=execution,ticket=r["ticket"])
        return dict(ticket=r["ticket"],id=rid,version=v)

def dispatch(rid,v):
    data=dict(id=rid,version=v,proof=signature(rid,v))
    if not HOOK:
        return register(dict(**data,execution="local-"+secrets.token_hex(4)))
    return rag.http(HOOK,data,timeout=25)

def act(rid,d):
    op,v=d["op"],d["version"]
    require(type(v)==int)
    with tx() as c:
        r=get(c,rid)
        if op=="open" and r["state"]!="answer":
            return r
        require(r["version"]==v,409,"stale")
        if op in ("open","edit"):
            require(r["state"] in ("answer","missing","draft") and not r["abstain"],409,"closed")
            f=r["fields"]
            if op=="edit":
                require(r["state"]!="answer",409,"closed")
                changes=d["fields"]
                allowed={"asset","place","summary"} if f["theft"] else {"summary","category","scope","effect"}
                require(isinstance(changes,dict) and set(changes)<=allowed)
                for k,s in changes.items():
                    val=clean(s,130)
                    if k in CHOICES:
                        require(val in CHOICES[k])
                    if k=="asset" and val:
                        require(re.fullmatch("[A-Za-z]{2,6}-[0-9]{2,8}",val))
                        val=val.upper()
                    f[k]=val
                require(not f["theft"] or f["summary"])
            decision=triage(f)
            r.update(version=v+1,state="missing" if decision["missing"] else "draft",decision=decision)
            save(c,r,"triage",**decision)
            return r
        if op=="cancel":
            require(r["state"] in ("draft","missing","cancelled"),409,"closed")
            if r["state"]!="cancelled":
                r.update(state="cancelled")
                save(c,r,"cancelled")
            return r
        require(op=="confirm" and r["state"] in ("draft","confirmed","registered"),409,"unconfirmed")
        if r["state"]=="registered":
            return r
        if r["state"]=="draft":
            r.update(state="confirmed")
            save(c,r,"confirmed",rule=r["decision"]["rule"])
    # Save consent before dispatch. No SQLite lock is held during the webhook.
    try:
        result=dispatch(rid,v)
    except (OSError,ValueError,KeyError):
        result=None
    with tx() as c:
        r=get(c,rid)
        if r["state"]=="confirmed":
            save(c,r,"pending")
        elif (isinstance(result,dict) and result.get("ticket")==r["ticket"]
              and result.get("id")==rid and type(result.get("version"))==int and result["version"]==v):
            save(c,r,"ack",ticket=r["ticket"])
        else:
            save(c,r,"unacknowledged",ticket=r["ticket"])
        return r

def api(path,data=None):
    if path=="/api/search" and data is not None:
        q=clean(data["query"],700)
        require(q)
        if REPLAY:
            raise Error(409,"recording")
        try:
            ids=rag.search(q,rag.extract(q)["topics"])
        except (OSError,ValueError,TypeError,KeyError):
            raise Error(503,"inference") from None
        return [rag.ACTIVE[i] for i in ids]
    if path.startswith("/api/excerpt/") and data is None:
        source=rag.ACTIVE.get(path.split("/")[-1])
        require(source,404,"unknown")
        return source
    if path=="/api/info" and data is None:
        policies = {p["doc"]: dict(doc=p["doc"], title=p["title"], version=p["version"])
                    for p in rag.ACTIVE.values()}
        return dict(model=rag.MODEL,index="Qdrant" if rag.QDRANT else "Qwen · cosine",
                    workflow="n8n" if HOOK else "local",corpus=rag.DIGEST,
                    policies=list(policies.values()),
                    recordings=REPLAY.questions() if REPLAY else None)
    if path=="/api/ask" and data is not None:
        return ask(data)
    if path=="/internal/register" and data is not None:
        return register(data)
    if path.startswith("/api/runs/"):
        rid=path.split("/")[-1]
        if data is not None:
            return act(rid,data)
        with tx() as c:
            return get(c,rid)
    if path.startswith("/api/tickets/") and data is None:
        with tx() as c:
            row=c.execute("SELECT run FROM tickets WHERE id=?",(path.split("/")[-1],)).fetchone()
            require(row,404,"unknown")
            return get(c,row[0])
    raise Error(404,"unknown")
