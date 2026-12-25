# Governance Pack: Rawaj AI Platform

Session 1 mini project · Diagram source: [`diagrams/01-c1-context.drawio`](../diagrams/01-c1-context.drawio)

**Context.** Rawaj is a fictional Saudi perfume and oud brand selling online in Saudi Arabia: 100k customers, ~150 orders and ~400 support chats a day, ×6–8 in Ramadan and Eid. Every visitor sees the same homepage, and four agents answer WhatsApp and email from policy files in about 4 hours. Customers cannot smell a perfume through a screen, so they rarely try anything new. V1 adds a customer assistant (policy answers with RAG, read-only order lookup, scent advice), similar scents, a personalized homepage and a scent quiz. WhatsApp cart nudges and replenishment reminders wait for V1.1, since they need a marketing-consent flow and more purchase history; agentic campaigns come in a later release, once the read-only tools have proven safe.

**Goals.** G1 recommendation take-rate 15% in 6 months · G2 deflection 60% (no repeat contact in 48 h) · G3 chat CSAT 80% (from 65%). Non-goals: fewer returns, replacing agents in complaints, AI-set prices. G2 and G3 are tracked together so deflection cannot be gamed by refusing handoffs. Quality priority: privacy (PDPL) > groundedness > latency > availability > cost. A data breach or a wrong refund promise costs more than a slow page; fallbacks cover outages; and our volumes keep cost low.

## 1. Principles

| # | Principle (linked goal) | Implication |
|---|---|---|
| P1 | No personal data leaves the Kingdom; no personalization without consent (PDPL) | In-country model endpoints; consent check in the recommendation service |
| P2 | Grounded or nothing: answer from a Rawaj document or say "I don't know" and offer a human (G3) | Every answer is logged with its source; must-refuse cases in the golden set |
| P3 | Humans own money and exceptions (G3) | Tools are read-only; refunds go to an agent with a summary |
| P4 | Precompute, and keep LLMs off the page (latency, cost) | Nightly recommendations; no LLM call on page render |
| P5 | Every recommendation is traceable (G1) | `recommendation_id` on impression, click and order |

## 2. Decisions

| ADR | Options | Decision and trade-off | Revisit when |
|---|---|---|---|
| [0001 LLM hosting](../adr/0001-llm-hosting.md) | International API + masking · in-country managed API · self-hosted GPUs | In-country APIs behind a gateway: ALLaM answers, gpt-oss-20b gates and calls tools, gpt-oss-120b is the fallback. Avoids cross-border transfer and idle GPUs; dialect quality must pass a launch gate. | No model reaches 90% faithfulness on dialects, or token spend > two GPUs (~5,400 SAR/month) |
| [0002 Vector store](../adr/0002-vector-database.md) | pgvector · Qdrant · in-memory FAISS · managed (rejected: data abroad) | pgvector in the existing Postgres: ~2,700 vectors, joins with stock, no new service to run. Spike at 10× volume before launch. | > 1M vectors, P95 search > 50 ms, or a Postgres outage takes chat below 99.5% in a month |
| [0004 Recommendations](../adr/0004-recommendation-approach.md) | Content-based · co-purchase · two-tower · hybrid | Rules for cold start, embeddings for similar scents, hybrid for returning customers (co-purchase counts after 20 shared orders). Sparse data rules out two-tower. | > 5M interactions/month, or take-rate flat for 2 months |

## 3. ARB checklist (yes / no / N/A + evidence link)

| Area | Checks |
|---|---|
| Security | Prompt injection covered for chat and policy documents · tools read-only, scoped to the logged-in customer · secrets in a vault, TLS on every hop, encryption at rest |
| Privacy (PDPL) | Data, backups and model endpoints in Saudi Arabia · identifiers masked in prompts and logs · consent enforced, opt-out within 24 h · chats and traces deleted after 90 days |
| Evals | ≥ 90% faithfulness on a 120-question golden set (Saudi, Egyptian, English), zero wrong refund promises · recommendations beat best sellers offline · regression before every prompt or model change |
| Cost | Under 6,000 SAR/month and 0.15 SAR per service chat, 0.30 per scent-advice chat · alerts at 90% of the monthly cap and 80% of the per-chat caps · token cost logged per request |
| Human oversight | Refunds and exceptions reach an agent with a summary · kill switch per recommendation slot · owner per model and prompt · audit log of handoffs |

## 4. Automated guardrail

A CI review agent checks each design change against P1–P5 and returns PASS, FAIL or UNCLEAR with quoted evidence (e.g. "P4 FAIL: homepage calls the LLM synchronously"). Any FAIL blocks the merge.

## 5. C1 system context

![C1 system context with governance marks](../diagrams/01-c1-context.png)
