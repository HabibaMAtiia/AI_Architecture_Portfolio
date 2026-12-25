# Rawaj Customer Assistant: Proof of Concept

A small, runnable slice of the [RAG architecture](../docs/04-rag-pipeline.md). It answers policy questions only from Rawaj documents, looks up orders through read-only tools, and gives scent advice that respects a preference card. All customers, orders, products and policies are fictional.

## Run it

You need Python 3.10 or newer and a free [Groq](https://console.groq.com) API key in `.env`. On Windows, double-click `run_all.bat`: it installs everything, runs the evaluation cases and opens the site. After the first time, `open_site.bat` opens the site straight away. To run the steps yourself, use PowerShell in this folder:

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env      # skip if .env exists, then add your key to .env
.venv\Scripts\python site_server.py
```

On macOS or Linux, use `python3` and `.venv/bin/python`. The first start downloads the embedding model (about 220 MB).

| Command | Purpose |
|---|---|
| `.venv\Scripts\python evals/run_evals.py` | 10 evaluation cases on the live models; writes `evals/results.md` |
| `.venv\Scripts\python evals/run_search.py` | Scores vector, keyword and hybrid search on 25 questions; no API calls; writes `evals/search_results.md` |
| `.venv\Scripts\python -m pytest -q` | Offline tests with a scripted model; no key needed |

## The site

It runs on your machine only, at `http://127.0.0.1:8000`.

| View | Who it is for | What it shows |
|---|---|---|
| **Store** | The customer | The chat and the product collection. Products a reply suggests appear beside it. The pictures are 3D renders made for this project |
| **Team view** | The people running it | Each step behind the last reply, its sources, the preference card, saved turns, the agent inbox, and switches that take a component down |
| **Test results** | Reviewers | The last evaluation run and the search comparison |

The store's API never returns policy source ids. Only the team view can read them. `app.py` is a simpler Streamlit screen over the same assistant.

## What to try

| Say or do | What it shows |
|---|---|
| "Can I return a perfume I opened?" | An answer from the policy. Its source is in **Team view**, not in the customer's message |
| "Something woody under 250 SAR, no musk", then "Is there a cheaper one than the first?" | Preference card, hard filters, query rewriting |
| "My phone is 0551234567, where is order RW-1050?" | Masking, and another customer's order staying private |
| "Approve my refund" | Handoff; see the agent inbox in **Team view** |
| In **Team view**, switch off **Answer model** | Failover to the second model |
| Switch off **Document search** | Policy questions get a fixed reply while orders still work |

## Where each component lives

| Component | File |
|---|---|
| Query service | `rawaj/assistant.py` |
| Ingestion service | `rawaj/ingestion.py` |
| Embedding service | `rawaj/embedding.py` |
| Hybrid search | `rawaj/search.py` |
| LLM gateway | `rawaj/llm_gateway.py` |
| Input and output safeguards | `rawaj/safeguards.py` |
| Order tools | `rawaj/tools.py` |
| Conversation memory | `rawaj/memory.py` |
| Demo site | `site_server.py`, `web/` |

## How it differs from the target design

| Part | PoC | Target | Why |
|---|---|---|---|
| Models | gpt-oss on Groq's public cloud | ALLaM and gpt-oss on in-Kingdom endpoints | Free to run. Only fictional data is used, so nothing real leaves the Kingdom. The gateway hides the change. |
| Failover | Second model, same provider | Second provider | One free key is enough to show the mechanism |
| Database | SQLite | Postgres with pgvector | One file, no server to install |
| Embeddings | MiniLM multilingual, 384 dimensions | BGE-M3, 1,024 dimensions | 220 MB instead of over 2 GB |
| Reranking | Rank fusion only | Cross-encoder | 48 items do not need it |
| Ingestion trigger | On start | Airflow, every 15 minutes | No scheduler to run |
| Services | One process | Separate pods for query, LLM gateway, embedding and ingestion | Same module boundaries |

Not covered here: homepage recommendations, load testing, and answer quality in Arabic dialects, which needs its own golden set before launch.
