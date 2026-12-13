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

## 8. Progress log
_Add a dated line each time something is done._
- 2026-12-13 — Analysis completed, tracker created.
- 2026-12-13 — Added items 11 (LangGraph multi-intent orchestrator) and 12 (rule/math forecasting) from user concerns.
- 2026-12-13 — Working agreement set (mentor + teammate, design together, user codes). Project goal upgraded: prototype -> real, production-style agent to showcase in interviews.
- 2026-12-13 — Evaluation design agreed (section 7b). **NEXT STEP: Step 1.1 git baseline (branch + commit + .gitignore PDF), then E0 write eval/SPEC.md.** Pending kickoff decisions (orchestrator shape, forecast method, confidence bands vs %, rules module, build order) — mentor recommendations: single LangGraph w/ intent list + parallel branches; simple methods backtested; High/Med/Low bands; plain-Python `rules/`; foundation -> forecast engine -> orchestrator.
