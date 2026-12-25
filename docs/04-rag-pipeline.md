# RAG Architecture: Customer Assistant

Session 4 mini project · Diagram source: [`diagrams/04-rag-pipeline.drawio`](../diagrams/04-rag-pipeline.drawio)

**Use case.** Customers ask, in Arabic dialects or English, about returns, shipping and gifting, about their own orders, and for scent advice ("something woody, lighter than oud"). Rawaj writes the ~50 policy and scent-guide documents itself and revises them every few weeks. The costliest failure is a confident answer from a cancelled policy.

![RAG architecture](../diagrams/04-rag-pipeline.png)

## Trade-off decisions

**1. Parsing, chunking and sync**
- **Chunk by heading and clause (300–500 tokens)**, not fixed windows or semantic splitting. A fixed window can cut "opened perfumes are not returnable" away from its exception; semantic splitting adds model calls to find boundaries the headings already give.
- **Sync changed files in one batch every 15 minutes**, not one run per file event or a nightly full re-index. Nobody waits for ingestion, so a batch is simpler to retry, and a withdrawn policy still leaves within minutes. Each chunk carries `doc_id`, `section_id`, `version` and a content hash. A new version replaces the old chunks in one transaction, and a deleted document removes its chunks.
- **Reject scans at upload**, not OCR. We own the source files, so requiring DOCX or HTML costs nothing and avoids Arabic OCR errors in policy text.

**2. Embedding compute and retrieval**
- **One CPU worker**, not parallel workers or a GPU. The full corpus is ~2,700 short texts and changes are a handful a week; live queries peak at about one per second.
- **Self-hosted BGE-M3**, not a provider endpoint. It covers Arabic and English, and open weights let us pin the version. If a provider updated its model silently, queries and index would no longer be comparable and results would degrade with no error. The version is stored with every vector and checked before each search.
- **Hybrid search top 20, reranked to 5**, not vector-only top 5. Keywords catch product and city names that vectors blur; the two lists are merged by reciprocal rank fusion (RRF) and duplicates dropped; the reranker drops chunks that are similar but answer a different question. Reranking on CPU is the main latency risk: cap it at 500 ms in the load test, and rerank 10 candidates if it misses. No knowledge graph: answers sit in one or two clauses, not in chains of related entities.

**3. Cost control and guardrails**
- **Two-step short circuit**, not one LLM for everything. Rules answer greetings with no model call; gpt-oss-20b then routes the rest. Order questions go straight to a read-only tool. Scent advice reuses the same search, over in-stock products instead of policies, so it needs no new service.
- **Checks on input and output**, not prompt rules alone, because an injected instruction can override a prompt but not code outside the model. Input: mask identifiers, detect injection. Output: a source is named (logged for review, removed from the customer's message), no PII, no refund promise, every recommended product exists and is in stock; otherwise the chat goes to an agent.
- **`customer_id` comes from the session, never from the model**, so "show me customer 12345's orders" has nothing to change.

## Feasibility check

- **MVP: a modular monolith** with ingestion, query and embedding modules, since one team and about one query per second at peak do not justify separate deployments. **Extract embedding first:** ingestion, chat and nightly recommendations all call it, and separate copies could drift to different versions.
- **Pushback:** "Let the bot approve refunds under 200 SAR." This moves money without a person (P3) and invites splitting claims into small ones. **Alternative:** the bot checks eligibility, prepares the request, and an agent approves in one click.

## Admin guardrail config

1. **Tone:** reply in the customer's language, clear and polite.
2. **Grounding:** no source, no answer. Say "I don't know" and offer an agent.
3. **Forbidden:** medical or allergy advice, competitor comparisons, price negotiation.
4. **Promises:** never confirm a refund, discount or exception.
5. **Tools:** `get_order_status` and `check_return_eligibility` only, read-only, for the logged-in customer.
