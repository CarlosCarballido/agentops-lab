# Architecture and design decisions

## Project boundaries

The portfolio's parent folder did not have a Git repository. A local repository was created in `agentops-lab`, with no remote and no changes to the website code. The user's existing models, volumes, and workflows were not modified.

The files `motor.mjs`, `evaluar.mjs`, and `evaluacion.json` were found in a local Copilot Studio IT-triage folder. The matrix, teams, minimum security priority, distinction between extraction and decision, and potential-secret filter were ported to Python. Cases 16 through 24 adapt the nine earlier entries and their expected results. Qwen's deterministic inference settings were retained, with a generation limit of 360 tokens. Persistence and the consent flow were rewritten. The original workflow was not imported, and its results were not counted as new tests.

The Enterprise Knowledge Assistant was not found among the accessible projects. Retrieval was built from scratch. HRSupport and Contoso are not connected to this lab.

## Components

| Component | Responsibility |
| --- | --- |
| `web/` | Client with no CDN or build step. Chat, form, page viewer, and ES/EN tracking |
| `server.py` and `main.py` | Shared adapter and FastAPI application. Synchronous handlers run outside the event loop so the workflow callback can call back into the API |
| `rag.py` | Schemas, Ollama requests, index, retrieval, and citation validation |
| `lab.py` | State transitions, rules, consent, signatures, and SQLite transactions |
| `n8n/agentops-lab.json` | One webhook and an HTTP request to a fixed operation |
| `mcp_read.py` | JSON-RPC read interface over stdio on the same local API |
| `evaluate_lab.py` | Measurements by case, search method, and partition |

## Documents and retrieval

The [corpus](corpus/policies.json) contains three current documents with 13 passages and one archived document with two. The bilingual pages are original to this lab. The viewer uses the page numbers declared in the JSON. No PDF text extraction or OCR is used.

The time window includes the start and excludes the end. The reproducible cutoff is December 12, 2026, configurable through `ASOF`. Each run preserves a SHA-256 fingerprint, the text of cited sources, and the retrieval order. If the corpus is edited, saved passages retain their text, but the full-document viewer reads the installed revision. Keep the corpus with the evaluations.

- **Quick mode.** Qwen identifies concepts from a controlled vocabulary. Cosine similarity is calculated between the query's binary concept set and the editorial tags on each page. Four candidates are retained, including possible ties with a score of zero. This baseline is domain-specific.
- **Compose mode.** Ollama generates dense vectors with `embeddinggemma`, and Qdrant performs cosine search. The collection name includes a fingerprint of the content and configuration. Point UUIDv5 IDs are stable. Waiting for the upsert prevents duplicates. A changed corpus creates a new collection, and the old one is retained until its volume is removed.

In Compose, after results are sorted in each mode, the system checks whether the top four cover the topics detected by Qwen. If a topic is missing, it adds the first current passage for that topic returned by Qdrant and removes the last candidate not needed to preserve coverage. The two conflicting loan policies are preserved. The rule uses the policies' editorial tags and does not consult evaluation answers. A misclassified topic can displace a useful passage. This adjustment followed review of case 33, so rerunning that case serves as a regression test.
- **Hybrid mode.** Lexical matching is added to the semantic score, weighted by inverse document frequency with a factor of 0.18 and normalized by the square root of the query size. This is the interface's mode. Weights were not trained on the holdout cases.
- **Conflicts.** Both loan limits are tagged with the same conflict group. If the intent is detected, both sources become candidates. When one is cited for a loan query, both are displayed and the disagreement is flagged. This editorial rule is limited to this known conflict.

The generator receives only the four passages selected for the query and must return JSON containing an answer and identifiers. Types, lengths, enumerations, and citation membership in the retrieved current set are checked. Without a citation or text, the system abstains. For invalid identifiers, an incorrect schema, or an unavailable service, the server returns a controlled error and does not create a draft. A structurally valid citation may still support only part of the text. Fidelity requires human review.

## Triage

For theft or loss, the corresponding concept and citation `SEC-01-2a` are required. Rule **SEC-02** requests the asset tag and location. It proposes P2 and Security. The summary can be edited. For other cases, the system requests a summary, scope, and impact. The backend checks both impact dimensions against explicit evidence in the text and requests uncertain data through the form. Extraction can fail on paraphrases or negations. All proposals require human review.

**IT-01** combines scope and impact.

| Scope | Blocked | Partial service | Minor |
| --- | --- | --- | --- |
| Organization | P1 | P2 | P3 |
| Group | P2 | P3 | P4 |
| Individual | P3 | P3 | P4 |

**SEC-01** raises security P3 and P4 to P2. An existing P1 is retained. The team depends on the category. Networks handles VPN, Identity handles accounts, Device Support handles hardware, Applications handles software, Messaging handles email, and Security handles phishing. Everything else goes to IT Support. The model does not choose priority, ID, or authorization.

## API and persistence

| Operation | Contract |
| --- | --- |
| POST `/api/ask` | Hyphenless UUID, question `q`, `lang`, `mode`. Reusing an ID with a different payload returns 409 |
| GET `/api/runs/{id}` | Data, events, version, and status |
| POST `/api/runs/{id}` | `op` is one of open, edit, confirm, or cancel; integer `version`; and `fields` for edits |
| GET `/api/tickets/{id}` | Look up a record by incident ID |
| POST `/internal/register` | ID, confirmed version, HMAC signature, and workflow execution |
| POST `/api/search` | Document search without creating a persistent run |
| GET `/api/excerpt/{id}` | Current passage by ID |
| GET `/api/docs/{id}` | Document pages for the viewer |

SQLite is sufficient for a single-user lab. `runs` stores the state projection and its events. `tickets` stores the consented snapshot with a unique index per run. `BEGIN IMMEDIATE` transactions are used. The API first saves consent and releases the transaction before calling the webhook, allowing n8n to call back into the backend. The write and transition to registered occur in one transaction.

Each edit increments the version. An old, cancelled, or incomplete version cannot create an incident. Repeating confirmation returns the original ID. A signed callback retry returns it as well. If the webhook fails, confirmation remains pending. The idempotency key is the run, not text similarity. Selecting New Query deliberately creates a separate run.

The process generates an ephemeral HMAC key. The signature authorizes only registration of that run and version. It is not stored in traces or exports. Notifications and summaries are retained in SQLite, so only fictional data should be used. The secret filter is heuristic. This design does not cover untrusted clients or concurrent users with different permissions.

## Portfolio summary

**ES** · Desarrollé AgentOps Lab, un asistente bilingüe de TI con Qwen, FastAPI y Qdrant. Comparé dos estrategias de búsqueda con 36 consultas y probé en el navegador cómo n8n registra la versión aprobada de cada incidencia. Verifiqué en SQLite que repetir la confirmación no genera duplicados y que las tres herramientas MCP solo permiten consultas.

**EN** · I built AgentOps Lab, a bilingual IT assistant using Qwen, FastAPI, and Qdrant. I compared two retrieval strategies across 36 queries and ran browser tests to check that n8n registered the approved ticket version. I verified in SQLite that repeated confirmations created no duplicates and tested three read-only MCP tools.
