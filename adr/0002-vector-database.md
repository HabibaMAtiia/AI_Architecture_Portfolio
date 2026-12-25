# ADR-0002: Vector store for product and policy embeddings

- **Status:** Accepted
- **Date:** 2026-12-21
- **Decision drivers:** data size, keeping out-of-stock items out of results, exact-name search, PDPL in-country hosting, operational ownership

## Context

Rawaj needs vector search for two things:

1. **Similar scents:** product-to-product and user-to-product recommendations, based on embeddings of each product's scent notes and description.
2. **Customer assistant (RAG):** retrieving the relevant chunks of policy documents.

The data is small:

| Item | Count |
|---|---|
| Products | ~1,200 |
| Policy chunks | ~1,500 |
| Total vectors | ~2,700 |
| Size at 1,024 dimensions × 4 bytes | ~11 MB |

Two needs are specific to a perfume catalog:

- **Stock-aware results.** Limited editions sell out quickly. Recommendations must never show an item that is out of stock.
- **Exact names and notes.** Customers type exact product names ("Cambodian oud oil") or single notes ("saffron"). Pure vector search is weak on exact terms, so keyword search is also needed.

All customer and catalog data must stay in Saudi Arabia (PDPL).

Rawaj already runs Postgres, with an operations owner, backups and monitoring in place. It does not run any vector database today. A component the company already operates comes with that support. A new one comes with us.

## Options considered

| Option | Pros | Cons |
|---|---|---|
| **A. pgvector in the existing Postgres** | No new service. Vector results can be joined with the stock table in one query. Postgres full-text search sits next to it, which gives hybrid (keyword + vector) search. One backup and one security setup. | Shares resources with the operational database. Harder to tune at large scale. |
| B. Qdrant, single self-hosted node | Strong metadata filtering. Aliases allow switching embedding model versions without downtime. Lightweight. | One more service to deploy, monitor and back up, with no measurable gain at ~2,700 vectors. |
| C. In-memory index (FAISS or LanceDB) inside the service | Simplest at runtime. Sub-millisecond search. No database that can go down. | Filtering and stock checks must be written in code. Every replica holds its own copy. Updates need a reload. |
| D. Managed vector service (e.g. Pinecone) | No operations work | **Rejected:** data would be stored outside Saudi Arabia, which conflicts with PDPL. |
| E. OpenSearch or Elasticsearch | Strong hybrid search | **Rejected:** a JVM cluster is far too heavy for ~11 MB of vectors. |

## Decision

**Option A: pgvector inside the existing Postgres**, with an HNSW index.

- Product and policy embeddings are stored in separate tables, so each can be re-embedded independently.
- Recommendation queries join the vector results with the stock table and filter out items that are not in stock.
- Policy retrieval combines pgvector similarity with Postgres full-text search (hybrid retrieval).
- Each row stores the embedding model name and version, so a model change can be detected and re-indexed.

## Known concern and the evidence that answers it

Postgres with pgvector has been seen as less mature than dedicated vector databases at large scale, and a specialised store is a common default. We take that concern seriously and answer it with evidence rather than preference:

- Our scale is ~2,700 vectors, several orders of magnitude below the sizes where that concern applies.
- **Before launch, a spike** loads 10× today's vectors (~27,000) and measures filtered vector search at the expected peak load. The decision stands only if P95 stays under 50 ms.
- The review trigger below moves us to Qdrant as soon as the data or the latency says so.

## Consequences

**Positive**
- No new infrastructure on Day 1, and everything is hosted in-country.
- Stock filtering and keyword matching come from the same database, without extra glue code.

**Negative**
- Vector queries share CPU and memory with order traffic. The 15-minute sync touches only changed chunks; a full re-index, needed when the embedding model changes, must run off-peak.
- Postgres full-text search has limited Arabic stemming, so Arabic keyword matching needs a normalization step (remove diacritics, unify alef and taa marbuta forms) before indexing.

## Review trigger

Move vector search to a dedicated Qdrant service when **any** of these is met:

- the total number of vectors goes above **1,000,000**,
- the **P95 latency of vector search goes above 50 ms**, or
- a Postgres outage takes the assistant below its **99.5% monthly availability** target. A separate store keeps policy and scent answers working when the order database is down.

Until then, a dedicated vector database adds operational cost with no measurable benefit.
