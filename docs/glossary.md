# Component Glossary

One name per component, used the same way in every document, diagram and in the code.

| Component | What it does | Runs as | Appears in |
|---|---|---|---|
| **Customer assistant** | The chat product: policy answers, order lookups, scent advice | Logic inside the query service | C1, RAG, PoC |
| **Query service** | Takes a message through the gate, search, answer and checks | 2 pods | C2, PoC `assistant.py` |
| **Ingestion service** | Splits policy files into chunks and updates the index | Job, every 15 minutes when files changed | C2, RAG path A, PoC `ingestion.py` |
| **Embedding service** | Turns text into vectors and reranks results; one pinned model version | 2 pods | C1, C2, UC3, RAG, PoC `embedding.py` |
| **Recommendation service** | Computes picks nightly and serves them to the store | 2 pods plus a nightly job | C1, C2, UC3 |
| **LLM gateway** | The only component that knows the model providers; health checks and failover | 2 pods | C1, C2, PoC `llm_gateway.py` |
| **Intent gate** | Decides what a message needs, updates the preference card, rewrites the query | gpt-oss-20b call | RAG step 2, PoC `assistant.py` |
| **Input / output safeguard** | Checks in code on both sides of the model | Inside the query service | RAG steps 2 and 7, PoC `safeguards.py` |
| **Order tools** | Read-only order status and return eligibility | Inside the query service | RAG, C2, PoC `tools.py` |
| **Preference card** | What the customer likes, dislikes, can spend and has been shown | Row in the chatbot DB | C2, PoC `memory.py` |
| **Chatbot DB** | Conversations, turns with their sources, summaries and preference cards | Postgres | C2 |
| **Postgres primary / read replica** | Orders, stock, picks and vectors (pgvector); batch and search read the replica | Managed database | C2, UC3 |
| **Object storage** | Original policy and scent-guide files, versioned | Managed storage | C2, RAG path A |
| **Airflow** | Starts the nightly picks, the file check every 15 minutes and the nightly chat check | 1 pod | C2, UC3 |
| **Observability** | Langfuse for chat traces and token cost, Grafana for latency and errors; receives masked text only | Self-hosted in-Kingdom | C2 |
| **E-commerce service** | Existing store backend; owns the session and the order API | Existing | C2, UC3, RAG |
| **API gateway** | TLS, authentication and rate limits for every channel | Existing | C2, UC3 |
| **Helpdesk / agent inbox** | Where people handle refunds, complaints and exceptions | Existing | C1, C2, RAG |

## Terms

| Term | Meaning here |
|---|---|
| **Pick** | A product recommended to one customer, logged with a `recommendation_id` |
| **Turn** | One customer message and its reply |
| **Service chat / scent-advice chat** | About 4 turns on policies or orders / about 12 turns choosing a scent |
| **Golden set** | 120 reviewed questions with expected answers and sources, run before every release. Holds no customer data |
| **Judge** | The outside model (Gemini Pro) that grades golden-set answers. It never sees a live chat |
| **Nightly chat check** | gpt-oss-120b, in-Kingdom, flags weak replies in 5% of the day's chats for people to review |
| **In-Kingdom** | Hosted inside Saudi Arabia, for data and for model endpoints |
