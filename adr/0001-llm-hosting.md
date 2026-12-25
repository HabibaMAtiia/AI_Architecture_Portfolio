# ADR-0001: Where the LLM runs, and which models

- **Status:** Accepted
- **Date:** 2026-12-21
- **Decision drivers:** privacy and PDPL (quality #1), Arabic answer quality (quality #2), availability (quality #4)

## Context

- About 5,000 LLM calls a day (~2,900 chat turns, up to two calls each), and under two calls per second at the seasonal peak.
- Customers write in Saudi and Egyptian dialects and in English, in free text, and often type personal details themselves.
- Under Saudi PDPL, a prompt containing personal data sent to a server abroad is a cross-border transfer. Residency covers the model endpoint, not only stored data.
- Privacy (#1) ranks above groundedness (#2), and groundedness above cost (#5).
- Public evaluations rate gpt-oss as strong at reasoning and tool use but weak on multilingual tasks. Every model loses accuracy on dialects compared with MSA and English.

## Options considered

| Option | Pros | Cons |
|---|---|---|
| A. International LLM API with PII masking | Widest choice, lowest price | One masking miss is a cross-border transfer |
| **B. Managed LLM APIs hosted inside Saudi Arabia** | No cross-border transfer; pay per token; no GPUs | Fewer models; dialect quality must be proven |
| C. Open-weight model on our own GPUs in Saudi Arabia | Full control | Two GPUs for HA cost ~5,400–10,800 SAR/month, more than the whole run budget, for under two calls per second |

Within B, three model line-ups were compared:

| Line-up | Answers | Intent gate, safety scan, tools | Fallback |
|---|---|---|---|
| **1. Each model where it is strongest** | **ALLaM** (Arabic-first) | **gpt-oss-20b** | **gpt-oss-120b** |
| 2. gpt-oss first | gpt-oss-120b | gpt-oss-20b | ALLaM |
| 3. gpt-oss only | gpt-oss-120b | gpt-oss-20b | another gpt-oss endpoint |

## Decision

**Option B with line-up 1, behind an internal LLM gateway.**

- **ALLaM writes the answers.** RAG needs the model to understand a dialect question and write clear Arabic from retrieved text, which is what an Arabic-first model is built for. It never calls tools.
- **gpt-oss-20b runs the intent gate** (small talk, RAG or tool), the safety scan, and tool-parameter extraction. These are structured tasks it handles well, quickly and cheaply.
- **gpt-oss-120b is the fallback**, on a second provider. It stands in for ALLaM and, during an outage, for the gate as well, so losing one provider does not stop the assistant. At night it also checks 5% of the day's chats, because live chats cannot go to a judge abroad.
- **The gateway** holds one adapter per provider. Services call the gateway and never name a provider. With two providers on Day 1, the gateway is needed from the start rather than deferred.
- **Failover stays in-country:** health check → alert → switch adapter. If every endpoint is down, the assistant answers from a rule-based FAQ and offers a human agent. It never fails over to an endpoint abroad.
- **Validation gate:** before launch, each model must reach ≥ 90% faithfulness on the golden set, including Saudi and Egyptian dialect questions.
- **Data minimization:** identifiers the assistant never needs (national ID, card and phone numbers) are masked in prompts and logs. The order tool returns status and delivery estimate only.

## Consequences

**Positive**
- No cross-border transfer of personal data.
- Each model does the job it is best at; the fallback is a genuinely different model.

**Negative**
- Two model calls per answered question (gate, then answer). First-token latency must be confirmed in the pre-launch spike (target P95 ≤ 2 s).
- ALLaM is available through a managed API with closed weights, so we cannot self-host it later. The gateway and an open-weight fallback limit that lock-in.
- If ALLaM and gpt-oss are bought from the same provider, one provider outage takes both down.

## Open points to confirm before launch

- A second in-country provider for the gpt-oss-120b fallback (for example a hyperscaler's Riyadh region), so the fallback does not share the primary provider.
- Published per-token prices for both models, to confirm the alarm levels of 0.15 SAR per service chat and 0.30 per scent-advice chat.

## Review trigger

- No in-country model reaches 90% faithfulness on the dialect golden set.
- First-token P95 stays above 2 s after tuning.
- Monthly token spend exceeds the cost of two dedicated in-country GPUs (from ~5,400 SAR), when self-hosting an open-weight model may become cheaper. Two, because with one GPU a single failure stops the assistant.
