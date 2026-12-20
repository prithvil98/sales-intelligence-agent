# Sales Agent — Analysis & Progress Tracker

_Analysis date: 2026-12-13. The user implements all changes themselves (learning goal); Claude reviews and guides._

## 1. What the project is
Sales Intelligence Agent POC: LangGraph agents + Groq `openai/gpt-oss-20b`, SQLite (orders), ChromaDB (RAG over 3 knowledge docs), FastAPI + Streamlit.

- **Router** (`agents/orchestrator.py`): LLM routes a query to the customer agent or prediction agent.
- **Customer agent**: customer info + order history + RAG, then synthesize.
- **Prediction agent**: 12 months of sales data, LLM returns qty / confidence / reason as JSON.
- **Extras**: `pre_visit_brief`, `churn_risk_check`, RAG eval in `ragas_eval.py/`.

## 2. Commit history
| Commit | Change |
|---|---|
| `957d1ec` | Initial POC, all modules, synthetic data, DB, knowledge docs, Gradio UI |
| `d62e1ef` | UI moved Gradio -> Streamlit, calls orchestrator directly |
| `92ec5a4` | `collection.add` -> `upsert`; Streamlit runs ingest on startup (`@st.cache_resource`) |

## 3. Uncommitted changes at analysis time
1. `rag/retriever.py` — fetch 20 candidates, rerank with `cross-encoder/ms-marco-MiniLM-L-6-v2`, keep top 4, print scores.
2. `agents/orchestrator.py` — brief includes days since last order, flags CHURN RISK > 40 days, no invented visit date.
3. `agents/prediction_agent.py` — JSON parse failure returns an error object instead of crashing.
4. `requirements.txt` — adds `rank-bm25` (unused).

## 4. Issues & to-do (user implements)
| # | Issue | Concept to learn | Status |
|---|---|---|---|
| 1 | Reranker / embedder / Chroma client rebuilt on every query | Resource lifecycle, cold vs warm start | TODO |
| 2 | Churn threshold: code 40 days vs docs/eval 45 days | Single source of truth (`config.py`) | TODO |
| 3 | Prediction returns inconsistent shapes (string / list / dict); state typed `dict` | Pydantic validation, consistent contracts | TODO |
| 4 | Stale synthetic data (ends 2026-08-28), nearly all customers look churned | Time as an input (`as_of_date`) | TODO |
| 5 | `rank-bm25` unused | Hybrid search + reciprocal rank fusion, or remove it | TODO |
| 6 | Skipped months absent from history, so averages inflate; `l6m_mean` is 0 if < 3 months | Data quality drives LLM quality | TODO |
| 7 | Router output not validated | Structured output / enum + fallback | TODO |
| 8 | Eval: "answer" is just the chunks; no JSON fallback; folder `ragas_eval.py/`; does not use `ragas` | Real eval, retrieval metrics (hit rate, MRR) | TODO |
| 9 | Misc: `api/main.py` import order, no README/.env.example, unpinned deps, credit-limit divide-by-zero, DB committed, missing `inventory_tools`/`rag_tool`/`whatif_simulate` | Hygiene | TODO |
| 10 | Untracked `Deloitte_GenAI_Technical_Round_Prep_Guide.pdf` in repo folder | Keep out of git / `.gitignore` | TODO |
| 11 | **Orchestration is a manual `match` router, not a LangGraph graph; cannot handle multi-intent queries** (e.g. credit status AND how much to order) | One top-level LangGraph: intent classifier -> parallel branches (`Send`) -> aggregator; sub-agents as nodes/subgraphs | TODO (user-requested) |
| 12 | **Predictions are left to the LLM, nothing backs the numbers** | Deterministic forecasting (moving avg / seasonal / exp. smoothing), confidence from backtest error or variability, rules for credit/min order; LLM only explains | TODO (user-requested) |

### Design decisions (2026-12-13)
- **Principle:** code computes, LLM explains. Numbers, thresholds and eligibility come from deterministic code; the LLM does language (intent parsing, narration).
- **Target flow:** `START -> classify_intent (structured output: list of intents) -> [customer_node || prediction_node] (fan-out) -> aggregate/compose -> END`. The brief and churn check become graph paths too.
- **Prediction engine:** pure Python module `forecast/` with unit tests, backtested against held-out months; confidence = f(backtest error, coefficient of variation, months of data).

## 5. Production-readiness roadmap
Evaluation (golden set, before/after reranker) -> Observability (structured logs, Langfuse/LangSmith) -> Reliability (retries, timeouts, fallback model) -> Guardrails (validate input/output, compute numbers in code) -> Security -> Testing (pytest) -> Deployment (Docker, split API/UI, Postgres + hosted vector DB) -> Cost/latency (cache, fewer LLM calls, parallel branches) -> Human-in-the-loop.

## 6. Open-source angle
Make the LLM swappable via `get_llm()` + config: Groq `gpt-oss-20b` vs local Ollama (`llama3.1:8b`). Run the eval on both and show quality / latency / cost trade-off.

## 7. Suggested order
1. Items 1-4 -> 2. Rebuild eval and measure reranker -> 3. Logging + tracing -> 4. Pydantic + tests -> 5. Model swap, Docker, BM25 hybrid -> 6. README + architecture diagram + results table.

## 7b. Evaluation design (agreed 2026-12-13)
Goal: evaluation built the way a team would — spec, versioned data, runner, gates. Replaces the old `ragas_eval.py/` folder.

Why the old eval is wrong: "answer" was just the retrieved chunks (faithfulness/relevancy meaningless), same model generates and judges, no JSON fallback, unverified ground truth, `ragas` unused, only generic doc lookups, nothing stored for regression.

Pyramid: (1) unit tests (tools, rules, forecast) -> (2) retrieval hit@k / MRR with and without reranker -> (3) forecast backtest MAE/MAPE vs naive baseline -> (4) intent/router accuracy incl. multi-intent -> (5) end-to-end answers: rubric judge + deterministic fact checks (numbers must match DB), judge calibrated on ~20 hand-labelled answers, judge model != generator -> (6) regression: JSON results per run vs committed baseline; fast suites gate PRs, slow LLM suite nightly/on demand.

Layout:
```
eval/
  SPEC.md            # what good looks like + thresholds
  datasets/v1/       # retrieval.jsonl, intent.jsonl, e2e.jsonl (dev + frozen test split, dataset card)
  metrics/           # retrieval.py, forecast.py, intent.py, judge.py
  run.py             # CLI: python -m eval.run --suite retrieval --dataset v1
  baselines/  results/(gitignored)
tests/
```
Example thresholds (revise after baseline): retrieval hit@4 >= 0.85; intent acc >= 0.95; forecast beats naive on >= 70% of products; 100% quoted numbers match DB; out-of-scope declined >= 90%.

Eval steps (user writes, mentor reviews): E0 write `eval/SPEC.md`; E1 JSONL schema + 15 retrieval items (question, source doc, key phrase); E2 `metrics/retrieval.py` + runner; E3 baseline with and without reranker. **Run the baseline BEFORE changing the retriever** (before caching fix).

## 7c. Phased plan — one commit (or PR) per phase (agreed 2026-12-17)
Rule: finish a phase, run its checks, then commit (stage by name, real message). Update this file + memory after each phase.

- **P0 Housekeeping** — commit ANALYSIS.md; write the git answers. Commit: "Log kickoff decisions and phased plan".
- **P1 Foundation** — `config.py` (AS_OF_DATE, DB path, model names, thresholds = single source of truth); replace every `datetime.today()` with the as-of date; regenerate data (see 7d). Commit: "Add config and as-of date; regenerate seeded synthetic data".
- **P2 Eval foundation + baseline** — E0 `eval/SPEC.md`; E1 retrieval JSONL (15 items); E2 `metrics/retrieval.py` + runner; E3 baseline WITH and WITHOUT reranker (old retriever via `git show main:rag/retriever.py`). Run BEFORE touching the retriever. Commit per E-step or one commit for P2. **Gate: if reranker helps -> PR to main.**
- **P3 Retrieval hardening** — load embedding model / Chroma / cross-encoder once (cached resources); optional BM25 + RRF hybrid; re-run eval, compare to baseline. Commit.
- **P4 Rules + forecast engine** — `rules/` (credit block >95%, min order, cap by available credit) + unit tests; `forecast/` (WMA, exp smoothing, seasonal naive), fill skipped months with 0, backtest, best method per product, High/Med/Low confidence; backtest vs naive AND vs the old LLM predictor (comparison row). Commits: rules; forecast; confidence+backtest.
- **P5 LangGraph orchestrator** — `classify_intent` -> intent list (Pydantic structured output + 1 retry + safe fallback); CONDITIONAL retrieval (only for policy/product intents); parallel customer/prediction branches; compose node; pre_visit_brief and churn_risk_check as graph paths; LLM only explains computed numbers. Commit.
- **P6 Guardrails, memory, HITL, result caching** — input/output guardrails (off-topic, injection, no invented numbers, PII); short-term memory per session; HITL interrupt before risky actions (large orders, credit-blocked); LLM/forecast result cache. Design discussion first for each. One commit each.
- **P7 Remaining eval** — intent accuracy (incl. multi-intent, plus "retrieval did NOT run" check), e2e rubric judge + DB fact checks, judge calibration on ~20 hand labels, regression baseline. Commit.
- **P8 Observability + tests** — logging/tracing, retries, pytest suite, API/UI updated for new graph. Commit.
- **P9 Ship** — get_llm() Groq <-> Ollama, Dockerfile, README + architecture diagram + results table, demo script. Commit + final PR.

### 7c-ii. REVISED ORDER (user decision 2026-12-19: graph first, evaluation at the end)
P0 and P1 are done (7649508, b7f8ca6). Remaining order: (1) LangGraph orchestrator using existing customer/prediction agents as nodes (intent list, parallel branches, compose, conditional retrieval, Pydantic structured output + 1 retry + fallback); (2) rules/ + forecast engine, replace the LLM prediction node; (3) guardrails, memory, HITL, result caching; (4) ALL evaluation together (old P2 + P7: SPEC, datasets, retrieval baseline with/without reranker, forecast backtest incl. old-LLM row, intent accuracy, e2e judge, regression); (5) retrieval hardening (old P3: cache models, BM25, retriever.py to config) ONLY AFTER the reranker baseline is recorded; (6) observability + tests; (7) ship (Ollama swap, Docker, README, demo). Hard rule: do NOT edit rag/retriever.py until the E3 baseline is done (graph work only calls search_query). Merge to main moves to after the baseline. Safety net until evals exist: after each graph step run a short manual smoke check on planted customers (e.g. CT...02 must be churn risk at 60 days).

### 7c-iii. Graph design decisions (2026-12-19)
(1) Constrained routing: `classify_intent` (LLM, structured output) returns a LIST of intents from a fixed menu; code validates it. Free-form ReAct tool loop rejected for now (less predictable, harder to eval/guardrail, weaker on gpt-oss-20b); maybe an "anything else" tool-loop node later. (2) ONE top-level StateGraph with shared typed State, conditional edges, parallel fan-out + reducer, compose node; customer_agent and prediction_agent nodes are FLATTENED into it (no graphs inside graphs). (3) Intent menu: customer_info, order_history, recommendation, policy (only one using retrieval), forecast, churn_check. (4) pre_visit_brief is NOT a special path: it is a multi-intent question (router returns several intents, compose writes the brief) [user said "Okay" to the recommended option A]. (5) Churn thresholds in graph use config (31/45), not the old hard-coded 40. Planned layout: graph/state.py, graph/nodes.py, graph/build.py.

## 7d. Data refresh plan (confirmed 2026-12-17)
Problems found in `data/generate_synthetic.py`: (a) `datetime.today()` in `months_back` and route plan -> data drifts and every customer looks churned; (b) Faker not seeded -> names differ per run (`Faker.seed(...)` needed); (c) only 12 months, but seasonal naive needs 24; (d) every product shares one Nov/Dec x1.3 seasonality, no trend, no per-product pattern; (e) one random visit day per month, so "churned 60+ days" cannot be planted exactly; (f) credit scenario is 85-98%, nothing guaranteed above 95%; (g) scenarios mixed with a random 10% skip, so they are not clean; (h) no new-customer or erratic cases.
Target: seeded, AS_OF_DATE from config (recommend 2026-12-15), 24 months (2025-01 to as-of), planted scenarios with FIXED customer IDs so tests can assert on them: steady active; churned 60+ days; 31-45 day warning band; credit >95%; seasonal product; skipped-month product; brand-new customer (<3 months); erratic product (should get Low confidence). Also add a short `data/DATA_CARD.md` listing the scenario -> customer ID map.

### 7d-i. Approved scenario table (2026-12-17) — 300 customers: IDs 1-15 planted, 16-300 random but seeded
As-of 2026-12-15. 01 steady active | 02 churn risk (last order 60d) | 03 warning (38d) | 04 churn edge (exactly 45d) | 05 warning edge (44d) | 06 credit block (97%) | 07 collect edge (exactly 85%) | 08 block edge (exactly 95%, NOT blocked) | 09 brand new (first order 2 months ago) | 10 growing | 11 shrinking | 12 seasonal product (Nov/Dec spike both years) | 13 skipped months (product every other month) | 14 erratic (Low confidence) | 15 double trouble (churn risk AND credit >95%; multi-intent + HITL demo). IDs are CT00000000NN. Boundary rows test config.py rules. To be written into data/DATA_CARD.md when the generator is done.

## 8. Progress log
_Add a dated line each time something is done._
- 2026-12-13 — Analysis completed, tracker created.
- 2026-12-13 — Added items 11 (LangGraph multi-intent orchestrator) and 12 (rule/math forecasting) from user concerns.
- 2026-12-13 — Working agreement set (mentor + teammate, design together, user codes). Project goal upgraded: prototype -> real, production-style agent to showcase in interviews.
- 2026-12-13 — Step 1.1 DONE: branch `feature/reranker-and-hardening`, commit 0f2ae78 (6 files; PDF ignored; ANALYSIS.md committed). Commit message first drafted as an unfilled template, fixed with `git commit --amend` (safe: not pushed). Lesson: read a template before running it. User still owes written answers: why a branch vs main; why stage by name vs `git add .`. **NEXT STEP: E0 write eval/SPEC.md + pick the 5 kickoff decisions.**
- 2026-12-13 — KICKOFF DECISIONS (user): (1) one LangGraph, intent list, parallel branches, compose node; (2) forecasts are simple math (weighted MA / exp smoothing / seasonal naive, backtested), NOT the LLM, so every suggestion is justifiable; (3) confidence as High/Med/Low computed from backtest error + variability + history length; (4) business rules in plain-Python `rules/` with unit tests; (5) build order foundation -> forecast engine -> orchestrator. Scale question (synthetic only?) still open.
- 2026-12-13 — END OF DAY. Pending for next session: user drafts eval/SPEC.md (E0); confirm data plan (regenerate synthetic data: seeded, fixed as-of date from config, 24 months, planted test scenarios, built on data/generate_synthetic.py); user's "stage by name" git answer and "why as-of date" explanation; scale answer. Then Phase 1 (config + as-of, data regen, cached retrieval).
- 2026-12-13 — NEW REQUIREMENTS from user, items 13-16: guardrails (input/output, e.g. off-topic and prompt-injection refusal, no invented numbers, PII), caching (retriever resources, LLM/forecast result cache), memory (short-term conversation state per session in the graph; maybe long-term preferences), human-in-the-loop (LangGraph interrupt/approval before risky actions, e.g. large suggested orders or credit-blocked customers). Each needs design discussion before building; placed in phases below. Branch policy: work stays on feature/reranker-and-hardening; merge to main via PR after E3 shows reranker helps.
- 2026-12-17 — P0 DONE (commit 7649508). P1.1 DONE: `config.py` (AS_OF_DATE 2026-12-15, today(), DB_PATH, model names, churn 31/45, credit 0.70/0.85/0.95/0.50 with boundary rules). P1.2 DONE (uncommitted): tools/customer_tools.py and prediction_tools.py use config.today() and config.DB_PATH; verified days-since=133 for CT0000000050. Bug caught: `.date()` after strftime (wrong direction). **Cleanup owed (user chose later):** delete dead `DB_PATH=` line and `import os` in both tool files. Not yet switched to config: agents (6 LLM model strings), rag/ingest.py, rag/retriever.py. Noted for P4: get_sales_data averages only months that exist (skipped months ignored) -> fill with 0. NEXT: P1.3 data regeneration.
- 2026-12-17 — P1.3a DONE (uncommitted): generator is repeatable and anchored to config date (Faker.seed, config.today() in months_back and route plan, sys.path before import config). Verified: history 2025-12-01..2026-11-28, route plan starts 2026-12-16, same names across two runs. Incident: mentor ran the generator (it deletes the DB) and it crashed on output redirect; DB restored from backup, git diff clean. Lesson: user runs destructive scripts. NEXT: P1.3b 300 customers + 24 months via config constants, then planted scenarios, DATA_CARD.md, then commit P1.
- 2026-12-17 — P1.3 DONE: generator rewritten (mentor wrote the planted-scenario logic at user's request) — 300 customers, 24 months, planted customers 1-15, seasonal products only, exact last-order days and utilizations. Verified on temp DB then user regenerated; tools returned [7,60,38,45,44,7,60] for customers 1,2,3,4,5,9,15. data/DATA_CARD.md written. P1 ready to commit. Still owed (next small commit): dead `DB_PATH`/`import os` in both tool files; switch agents (6 LLM model strings), rag/ingest.py, rag/retriever.py to config.
- 2026-12-19 — **P1 DONE, commit b7f8ca6** (11 files). Cleanup done (dead DB_PATH/imports removed; agents and rag/ingest.py read model names from config). rag/retriever.py deliberately NOT switched to config until the E3 baseline is recorded (P3). Old `ragas_eval.py/` still has a hard-coded model; replaced in P2. NEXT: P2 eval foundation (E0 SPEC.md, E1 dataset, E2 metrics+runner, E3 baseline).
- 2026-12-19 — Order changed by user: graph first, eval last (7c-ii). Graph design agreed (7c-iii): constrained routing, one flattened StateGraph, six intents, pre_visit_brief = multi-intent. **G1-G3 DONE (uncommitted):** `graph/__init__.py`, `graph/state.py` with `Intent` (str Enum, 6 values; rejects invalid), `RouterOutput(intents: list[Intent])` (validated bad value 'dance' fails), `GraphState` TypedDict (query, cust_cd, intents, results = Annotated[list[dict], operator.add] append reducer, answer). Decision: each node returns {"intent": ..., "data": {raw facts}}; only `compose` writes prose ("code computes, LLM explains", makes fact-check possible). **NEXT G4:** user writes `graph/nodes.py::classify_intent` (ChatGroq(config.LLM_MODEL).with_structured_output(RouterOutput), prompt with intent menu, multi-intent allowed, empty list for out-of-scope); test with 3 questions (churn+forecast, policy, weather->[]). Then retry + fallback, then the other nodes, build.py, smoke checks, commit "graph" phase.
- 2026-12-19 — **G4 DONE (uncommitted):** `graph/nodes.py::classify_intent` (ROUTER_PROMPT constant with intent menu; `ChatGroq(...).with_structured_output(RouterOutput, method="json_schema")`; 2 attempts then safe fallback `{"intents": []}`). Lesson: default tool-calling structured output failed on gpt-oss-20b (`tool_use_failed`, bare list returned); `method="json_schema"` fixed it. Verified: churn+forecast, policy, weather->[]; fallback verified with a bad model name (returns [], no crash). NEXT G5: first data node (customer_info) returning {"results": [{"intent", "data"}]}.
- 2026-12-20 — **G5-G10 DONE (uncommitted):** all six data nodes in `graph/nodes.py`, each returns `{"results": [{"intent", "data"}]}`, no LLM: `customer_info_node`, `order_history_node`, `churn_check_node` (config 31/45; verified customers 1/3/5/4/2 -> active/warning/warning/churn_risk/churn_risk at 7/38/44/45/60 days), `policy_node` (lazy-imports `search_query` inside the function — top-level import loaded torch/scipy and hung; project+venv are in OneDrive, Files On-Demand makes heavy imports slow/fail with Errno 22; fix = "Always keep on this device" on venv, or move project out of OneDrive; policy_node itself NOT yet tested), `forecast_node` (PLACEHOLDER: raw `get_sales_data` history + l3m/l6m/l12m means, no prediction; swap one line for the real engine in P4; verified customer 10 growing l3m 34.0 > l12m 25.5), `recommendation_node` (code-computed: top 3 products by l3m_mean; verified sorted). NEXT G11: `compose` node (only place that writes prose), then `graph/build.py` (conditional edges + parallel fan-out), smoke checks, commit graph phase.
- 2026-12-20 — **G11-G15 DONE (uncommitted):** `compose_node` (facts-only prompt; rules added: plain sentences, short + one practical suggestion, suggestions limited to simple actions, never invent discounts/prices/offers — first run invented "limited-time discount", fixed by prompt rule; prompt rules reduce but don't guarantee -> eval fact-check must flag claims not in any node's data). `route_to_nodes` + `INTENT_TO_NODE` + `out_of_scope_node` (empty intents -> fixed reply, skips compose). `graph/build.py` wired: START->classify_intent->conditional(route_to_nodes)->6 data nodes (parallel)->compose->END; out_of_scope->END. Verified end to end: weather -> out_of_scope; churn+credit question on CT…02 ran churn_check+customer_info in parallel, numbers matched facts (28.1%, 50,000, 35,963.2). `/ask` in api/main.py now calls the graph (imported as `graph_app`); verified via Invoke-RestMethod. Known gaps: no credit-band rules node yet (CT…15 credit block not flagged) -> rules phase; answers sometimes drop the key number (e.g. 60 days) -> tune compose prompt later/eval. `/pre-visit-brief` and `/churn-risk` still use old orchestrator. NEXT G16: switch those two endpoints to the graph, UI check, then commit graph phase.
- 2026-12-17 — Coverage check of 5 review points (load models once; e2e scoring + prediction/routing cases; structured output + retry; deterministic baseline + backtest vs actuals; conditional retrieval). Added 3 decisions: (A) router and explanation step use Pydantic schema + 1 retry + safe fallback (P5); (B) retrieval runs only for policy/product intents, eval checks it was skipped otherwise (P5/P7); (C) old LLM predictor kept as a comparison row in the forecast backtest (P4). User decided: commit per phase (section 7c); data refresh confirmed (7d).
- 2026-12-13 — Evaluation design agreed (section 7b). (Earlier next-step was Step 1.1; now done above.) Pending kickoff decisions (orchestrator shape, forecast method, confidence bands vs %, rules module, build order) — mentor recommendations: single LangGraph w/ intent list + parallel branches; simple methods backtested; High/Med/Low bands; plain-Python `rules/`; foundation -> forecast engine -> orchestrator.
