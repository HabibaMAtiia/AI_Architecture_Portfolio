# Service Deployment and Multi-Turn Context: Customer Assistant

Session 5 mini project · Diagram source: [`diagrams/05-service-deployment.drawio`](../diagrams/05-service-deployment.drawio)

![C2 service deployment](../diagrams/05-service-deployment.png)

## Four-perspective review

**Security**
- Policy files are written by Rawaj, approved by a second person and scanned for personal data at upload, so none enters the index. Customer data reaches the platform through a database view that already replaces `customer_id` with a keyed hash and omits names and phones. Removing PII at the source beats masking alone, because masking free text can miss.
- Chat text is the exception: identifiers are masked before a turn is stored or sent to a model.
- TLS covers every hop; databases, files and backups are encrypted at rest, with keys kept in the Kingdom.
- WhatsApp runs on servers outside our control, so the assistant answers general questions there and sends a login link for anything about an order.

**Performance**
- ~2,900 turns a day, about one per second at peak, would fit one service, and a pilot can run that way. For launch we split by resource profile: ingestion is a short burst a few times a week, so it runs as a job and costs nothing between runs; embedding and reranking are the only CPU-heavy steps, and three callers need the same pinned model.
- First token, P95 ≤ 2 s: network 100 ms · gate 350 · embedding 100 · search 50 · rerank 500 · ALLaM first sentence 700 · headroom 200. These are targets for the load test. Output is checked sentence by sentence, so an unchecked sentence is never shown.
- GPU memory is the provider's concern today. For the self-hosting trigger in ADR-0001: gpt-oss-120b needs ~63 GB for weights plus ~72 KB of KV cache per token. Ten 4,000-token prompts at once take ~3 GB. With 10–20% runtime overhead the total is 72–79 GB, so one 80 GB GPU is only just enough, and a second is needed to survive a failure. One uncapped 128k context would add ~9 GB and exceed the card, which is why history is capped.

**Availability**
- LLM: three failed health checks raise an alert and the gateway moves to the second in-Kingdom provider.
- Vector search: reads retry on the primary, then policy and scent questions get a fixed reply with a link and an agent offer, using no tokens. Orders and greetings continue. If Postgres is lost entirely, orders fail too; that is the accepted cost of keeping vectors in the order database (ADR-0002).
- Airflow shares the cluster instead of having its own, because it runs one nightly job set and one light file check. If it stops, an alert is raised, chat continues, yesterday's picks stay active and policy updates wait.

**Evolution**
- Any new AI feature calls the embedding service over the same API. Changing LLM provider means a new adapter in the gateway; the query service does not change.

## Multi-turn context

**History: hybrid, built around a preference card.** Service chats run ~4 turns, scent-advice chats ~12, and "I don't like musk" from turn 2 must still hold at turn 12. A sliding window would drop it and a summary could lose it.

| Layer | Content | Rule |
|---|---|---|
| Preference card | Likes, dislikes, budget, occasion, recipient, products shown and the reaction to each | Structured fields, never summarized |
| Recent turns | Last 6, verbatim | Always sent |
| Summary | Older turns | Starts after turn 10, so short chats never pay for it |

**Query rewriting.** The gate call returns the intent, card updates and a standalone query. "Is there a cheaper one like the second?" becomes "woody, no musk, under 300 SAR, similar to [product 2]". A compound question is split into at most three queries, each searched separately and reranked against its own query.

**Conflicts.** The latest statement wins and updates the card. If two wishes cannot both hold ("strong oud, but very light"), the assistant asks one clarifying question instead of guessing.

## Day 1 versus scale-up

| Deferred | Add when |
|---|---|
| Dedicated vector database (Qdrant) | > 1M vectors, P95 search > 50 ms, or a Postgres outage takes chat below 99.5% in a month |
| Autoscaling | Traffic passes 2× the plan outside known seasons. Until then a third node is added before Ramadan, Eid and National Day |
