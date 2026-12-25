# ADR-0004: How recommendations are generated

- **Status:** Accepted
- **Date:** 2026-12-21
- **Decision drivers:** sparse purchase data, explainability, no GPU training, time to value

## Context

Rawaj has three personalization use cases, and each has different data available:

| Use case | Data we have about the customer |
|---|---|
| UC4 Cold start (new visitor) | None, except answers to a three-question scent quiz |
| UC2 Similar scents (product page) | Only the product being viewed |
| UC3 Homepage for a returning customer | Their past purchases and views |

The purchase data is **sparse**. Perfume is bought every two to three months, and Rawaj has about 4,500 orders a month across 1,200 products. Most customer–product pairs have no interaction at all.

Every recommendation system has two layers, and this ADR covers both:

1. **Candidate generation:** a model or rule proposes products.
2. **Business rules (re-ranking):** filters and orders the candidates.

## Options for UC3 (returning customer)

UC4 and UC2 have only one sensible option each (see the Decision). The real choice is UC3.

| Option | How it works | Pros | Cons |
|---|---|---|---|
| A. Content-based | Build a taste profile: the average embedding of the customer's purchased products, with recent purchases weighted higher. Return the nearest products. | Works with very little data. Easy to explain ("because you bought X"). No training job. | Only suggests more of the same. Never discovers a new taste. |
| B. Item-to-item collaborative filtering | "Customers who bought X also bought Y", from order history. | Finds links that content cannot see, such as oud oil with bakhoor. | Needs many shared purchases. Our data is sparse, so early pairs are noisy. |
| C. Two-tower neural model | Learned user and item embeddings, trained on interactions. | Strongest at large scale. | Needs millions of interactions and GPU training. Over-engineering at our size. |
| **D. Hybrid (A + B)** | A is the base score. B adds a second signal, but only for product pairs with enough evidence. | Gets B's discovery where data exists and falls back to A where it does not. | Slightly more logic than A alone. |

## Decision

**Candidate generation, per use case**

| Use case | Method |
|---|---|
| UC4 Cold start | **Rules, no ML.** Quiz answers map to a scent family (oud, floral, musky, fresh). Return the best sellers in that family over the last 30 days. |
| UC2 Similar scents | **Content-based.** Embed each product's description and its top, heart and base notes. Return the 20 nearest products using pgvector (ADR-0002). |
| UC3 Returning customer | **Option D, hybrid.** Score = content similarity (A) blended with co-purchase strength (B). |

**How the hybrid grows with data**

- A product pair contributes a co-purchase signal only after it has appeared together in at least **20 orders**. Below that, the pair's score comes from content similarity alone.
- The co-purchase weight rises from 0 towards a cap of 0.4 as the pair's support grows, so B gains influence only as evidence builds.
- On Day 1 the system therefore behaves like Option A. It moves towards a true hybrid automatically, with no redesign.

**Business rules, applied to every use case**

1. Only in-stock products.
2. Do not recommend a perfume the customer bought in the last 90 days. Bakhoor is the exception, because it is consumed and re-bought.
3. Marketing can pin or exclude products (quality attribute #7).
4. Diversity: at most 4 of the top 10 picks from the same scent family.

**When it runs:** in the nightly batch job. Results are written to a recommendations table that the page reads (principle P4).

## Consequences

**Positive**
- No training infrastructure or GPUs. The nightly job runs on CPU in minutes.
- Every pick has a reason that can be shown and logged ("because you bought X", "often bought with X"), which supports principle P5.

**Negative**
- Early recommendations lean towards similar scents (a filter-bubble risk). The diversity rule limits this.
- The co-purchase threshold and weight cap are starting values, to be tuned against G1 (take-rate).

## Review trigger

Evaluate a two-tower model (Option C) when **either** condition is met:

- interactions exceed **5 million per month**, or
- take-rate (G1) stays flat for **two consecutive months** after the hybrid weights have been tuned.
