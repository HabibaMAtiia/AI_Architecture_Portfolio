# Use-Case Flow: Homepage Picks for a Returning Customer

Session 2 mini project · Diagram source: [`diagrams/02-uc3-homepage-flow.drawio`](../diagrams/02-uc3-homepage-flow.drawio)

Chosen because it drives G1 and exercises both paths: a nightly batch that computes picks, and a page request with a 150 ms budget.

**Request-path options** ([ADR-0003](../adr/0003-precomputed-vs-realtime.md))

| Option | Latency | Cost | Operational DB load |
|---|---|---|---|
| A. Precomputed top-K | ~5–10 ms | Lowest | One indexed read |
| B. pgvector query per request | ~30–80 ms | Search on every visit | Vector search on the order DB at ~40 RPS |
| **C. Precomputed top-20 + live stock filter** | ~10–20 ms | Low | One read with a stock join, on the replica |

**Decision: C.** A shows perfumes that sold out after the nightly run; B pays latency and order-DB load for nothing, since taste does not change within a day. Batch and request both read the replica, so neither slows checkout. **Airflow** runs the batch because the work is a dependency graph (embeddings before picks, keep yesterday's picks on failure, backfill after a bug).

**Over-engineering check.** Not needed in V1: **CDC, Kafka, Flink** (nightly picks from ~5k sessions a day; add for minute-level freshness in V1.1 or > 1M events a day) · **CDP** (customer data is in one database; add with a second source such as POS) · **feature store** (no online features; add with session re-ranking). Added for this flow: read replica, consent flag, stock table, impression log, embedding service, cached best-seller fallback.

**Latency budget (P95 ≤ 150 ms):** gateway 10 · e-commerce service 25 · recommendation service 10 · replica query 25 · network 20 · headroom 60. Recommendation call over 80 ms → cached best sellers.

![UC3 data flow](../diagrams/02-uc3-homepage-flow.png)
