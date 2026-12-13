# AgentOps Lab validation report · December 13, 2026

## Final Docker results

**72/72 correct actions and citation sets** in the [second run](evidence/evaluation-stack.json). Each mode processed 24 development queries and 12 holdout queries. In case 33, both modes retrieved the VPN guide and proposed P2 for Networks. This second pass verifies corrections against known cases. It does not measure accuracy with new users.

| Metric after topic-coverage check | Semantic | Hybrid |
| --- | ---: | ---: |
| Correct actions | 36/36 | 36/36 |
| Mean Recall@4 across 29 queries with evidence | 100% | 100% |
| Current citations among retrieved results | 35/35 | 35/35 |
| Abstentions due to lack of evidence | 7/7 | 7/7 |
| Correct priority and team | 9/9 | 9/9 |
| Incomplete queries identified | 3/3 | 3/3 |
| Correct holdout cases | 12/12 | 12/12 |
| Median query time | 4.643 s | 4.999 s |
| 95th-percentile query time | 6.777 s | 11.791 s |

The slowest query took 42.444 s. All measured timings are retained. Latencies include retrieval, generation, and query persistence. They exclude later form steps.

The [SQLite audit](evidence/audit-stack.json) reviewed 76 runs from this second pass: 72 evaluation runs and four integration/browser runs. There were six confirmed tickets, six cancellations without registration, and zero duplicates. Each registration matched the approved version and received an n8n acknowledgment. The [integration test](evidence/stack.json) registered `AL-EC2A04B977`. The [browser](evidence/browser-n8n.json) registered `AL-B0C15D4BC3`, and the [MCP client](evidence/mcp-stack.json) checked that ticket and rejected a write operation.

[Home](evidence/stack-home.png) · [Draft](evidence/stack-proposal.png) · [Registered](evidence/stack-registered.png) · [Mobile view](evidence/stack-mobile.png) · [Cancellation](evidence/stack-cancelled.png)

## First run with Docker, Qdrant, and n8n

FastAPI received the query, Qdrant searched 13 current passages using embeddinggemma vectors, and Qwen3 14B generated the answer. After receiving confirmation of version 3, n8n returned acknowledgment for ticket `AL-DB8D185D24` in execution 1. SQLite retained exactly one row with the approved fields and decision. An earlier confirmation was rejected, and the cancelled VPN query created no ticket. [Integration record](evidence/baseline/stack.json).

The [initial evaluation](evidence/baseline/evaluation-stack.json) scored **71/72**. Semantic mode got 35 of 36 actions right and retrieved an average of 96.55% of expected passages in the top four. Hybrid mode, used by the interface, got all 36 actions right and achieved 100% retrieval. In both modes, every emitted citation was checked for currency.

In case 33, an entire department was blocked by a VPN outage. Qwen identified the topic, but semantic search omitted guide `IT-03-2a` from the top four matches. The assistant abstained. Hybrid search found the guide and proposed P2 for Networks. The launcher marked the evaluation as failed. After reviewing this holdout case, a general topic-coverage check was added while retaining the four-source limit. The queries, expected labels, and pass criteria were unchanged.

The [browser walkthrough](evidence/baseline/browser-n8n.json) registered `AL-45EAE55E28`, and the [MCP test](evidence/baseline/mcp-stack.json) retrieved the same ticket and rejected a write. The [initial audit](evidence/baseline/audit-stack.json) compared 76 runs with SQLite, including integration and browser tests. There were six unique registrations and six cancellations without writes.

## Windows validation

The [Validar.cmd](Validar.cmd) launcher runs setup, the integration test, evaluation, and browser and MCP checks. [All 33 automated tests](evidence/tests.txt) passed, including six launcher tests with mocked services and four audits using in-memory SQLite. On December 12, the development session could not access Docker or the Ollama registry. On December 13, the launcher was started from Windows, `embeddinggemma` was downloaded, and the isolated stack was run. See the [diagnostic report](evidence/environment.json).

## December 12 tests with the local adapter

With [Qwen3 14B and the local HTTP API](evidence/flow-local.json), confirming an older version returned 409. Exactly one row was registered for version 3, and its fields and decision were compared with the approved draft. A second confirmation returned the same ID. For “Falla la VPN.” the model again inferred individual scope and blocked impact. Validation removed both values and requested clarification. After group scope and blocked impact were provided, it proposed P2 and Networks. Cancelling left zero rows for that query. A temporary SQLite database was used.

The recorded demo was also [tested in Chromium](evidence/browser-replay.json) on desktop and mobile. [Home](evidence/replay-home.png) · [Registered](evidence/replay-registered.png) · [Mobile](evidence/replay-mobile.png). The tests replayed all 72 reference outputs without new inference, recalculated retrieval, and checked actions and citations. This replay is not another independent model evaluation.

The Compose configuration was validated. `python3.12 stack.py --check` stopped while listing Docker Desktop projects because the engine was inaccessible. `embeddinggemma` was also missing from the installed models. Embedding, Qdrant count, and incorrect-acknowledgment checks use test doubles.

## Walkthrough evidence

[Chromium 159, registration and cancellation](evidence/browser-local.json) · [Proposal](evidence/proposal.png) · [Tracking](evidence/registered.png) · [Mobile view](evidence/mobile.png) · [Cancellation in English](evidence/cancelled.png)

Run `af0cd9ed18644365a2d463d855516ef5` retrieved `SEC-01-2a`. The browser opened the page, provided the asset tag and location, and changed Santiago to Santiago Station. After confirming v3, `AL-68F5418BA4` was registered with P2 and Security through `local-3cbb14b6`. After reloading and confirming again, the ID remained the same. A direct SQLite query returned one row for that run and zero for the cancelled one. The ZIP keeps the reports and omits private execution databases. Generate your own IDs when starting a fresh installation.

[MCP test](evidence/mcp.json). An MCP client integrated with Playwright negotiated stdio, listed the three tools, searched the policy, read the passage, and returned the ticket status. A write call was rejected. On December 13, npm dependencies were also installed and the SDK client was run against the Docker stack.

## Reference evaluation with the local adapter

Command run in the Python 3.12.13 virtual environment, equivalent to `python3.12 local_model.py evaluate_lab.py`. [Full results and versions](evidence/evaluation-local.json) · [Inventory and blockers](evidence/environment.json).

The evaluation used [24 development cases](cases/dev.json) and [12 holdout cases](cases/holdout.json). Labels were never included in the queries. Prompt changes were made using the development cases. Two deterministic validations were later corrected based on cases 20 and 21, without changing the prompt or labels. Both partitions were rerun, so the holdout was not a one-time independent blind test.

Each of the 36 inputs was run in both modes, alternating the order, with the same corpus, Qwen3 14B, Ollama 0.40.22, temperature zero, seed 42, and context window 4096. Results are local and specific to this small corpus.

| Automated metric | Concepts and cosine | Concepts and lexical |
| --- | ---: | ---: |
| Mean Recall@4, 29 queries with evidence | 100% | 100% |
| Current and retrieved citations | 35/35 | 35/35 |
| Exact source set, including abstentions | 36/36 | 36/36 |
| Abstentions without evidence | 7/7 | 7/7 |
| Correct priority and team | 9/9 | 9/9 |
| Incomplete requests identified | 3/3 | 3/3 |
| Cancellations without writes | 2/2 | 2/2 |
| Repeat confirmations with stable ID | 2/2 | 2/2 |
| Duplicate writes / archived passages retrieved | 0 / 0 | 0 / 0 |
| Expected holdout action | 12/12 | 12/12 |
| Median query time | 2,586.5 ms | 2,561 ms |
| 95th-percentile query time | 6,056 ms | 3,534 ms |

Recall@4 is the average fraction of expected passages retrieved per query. Validity checks source membership and currency. Exactness compares sets of IDs. Triage requires both the correct priority and team. Duplicates are additional rows for the same run ID. Query latency includes extraction, retrieval, generation, and trace writing, with a cold start on the first semantic case. `total_ms` adds test actions. These measurements do not include the browser, Docker, or n8n.

Hybrid search did not improve measured quality in this sample. A single sequential run with caches and a shared GPU does not demonstrate a stable speed advantage. The local index uses manually prepared concept tags and only 13 active pages. Dense retrieval with Qdrant needs its own evaluation.

**Human review is still needed.** Validating identifiers does not prove that every claim is supported, that no steps are missing, or that a translation is faithful. Spot checks of theft, the loan conflict, and questions involving two sources found the expected information. No overall human score was assigned.

## Diagnosed failures

1. In the [partial pilot](evidence/pilot-dev.json), Qwen confused a broken screen with theft and classified a USB query as a loan. The schema constrained values without explaining every category. A concept glossary was added to classify Spanish and English inputs, three-letter terms were added to lexical scoring, and rule SEC-02 was made to require the theft citation. The pilot ended before the holdout.
2. In the [first full run](evidence/before-gate.json), “Falla la VPN” produced individual scope and blocked impact without evidence. Those values are now checked against the message before proposing a priority.
3. In the [next run](evidence/before-plural.json), the model correctly extracted blocked impact, but the check recognized “no puedo” and missed “no podemos”. The rule was expanded, a regression test was added, and all 72 runs were repeated. Case 21 returned to P2 and Networks.
4. The embeddings endpoint returned HTTP 501 with the local generative model. The full stack uses `embeddinggemma` for this function. Docker denied access to its Windows engine pipe, and PyPI DNS resolution failed. Only the Compose configuration was validated. Nothing was imported into the user's n8n instance.

## What was mocked

[Reproducible tests](evidence/tests.txt). State tests reuse a saved browser response with real temporary SQLite databases. Qdrant, an invalid response, a timeout, and a webhook double that made two real HTTP callbacks were simulated. Ollama unavailability was also tested with a local port with no service, without stopping the user's instance. Concurrent confirmation and cancellation use real SQLite. The 72-run evaluation performed real inference with the local registration adapter.

Commands to reproduce the walkthroughs are in the [README](README.md). SQLite databases are retained only on the machine that ran the cases.
