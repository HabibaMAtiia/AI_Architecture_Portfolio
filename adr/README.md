# Architecture Decision Records

| ADR | Decision | Revisit when |
|---|---|---|
| [0001](0001-llm-hosting.md) | In-Kingdom model APIs behind an LLM gateway: ALLaM answers, gpt-oss-20b gates, gpt-oss-120b is the fallback | No model reaches 90% faithfulness on dialects, first token stays above 2 s, or token spend passes the cost of two GPUs |
| [0002](0002-vector-database.md) | pgvector in the existing Postgres | Over 1M vectors, P95 search over 50 ms, or outages below the availability target |
| [0003](0003-precomputed-vs-realtime.md) | Nightly picks with a live stock filter | Same-day behaviour lifts take-rate by more than 2 points, or cart nudges launch |
| [0004](0004-recommendation-approach.md) | Rules, content-based and hybrid methods, one per use case | Over 5M interactions a month, or take-rate flat for two months |
