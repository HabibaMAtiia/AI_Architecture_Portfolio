# Rawaj AI Platform

**You can't smell a perfume through a screen.** So online customers buy the scent they already know, or nothing at all.

This portfolio designs the AI platform that helps with that, for Rawaj, a fictional Saudi perfume and oud brand. One system, taken from governance to a working proof of concept: a customer assistant that answers only from Rawaj's own documents and advises on scents, and recommendations that match each customer's taste.

![C1 system context](diagrams/01-c1-context.png)

**Short on time?** Watch the [demo video](https://drive.google.com/drive/folders/1Z94KlXuJHFIpPquMA0Ugfhc9iCFGl-T-?usp=sharing) (in two parts), or read the [architecture document](capstone/architecture-document.pdf) (8 pages) or the [slides](capstone/walkthrough-slides.pdf).

## The design in five decisions

| Decision | Why | Record |
|---|---|---|
| Models run on in-Kingdom endpoints, behind an LLM gateway | A prompt with personal data sent abroad is a cross-border transfer under PDPL | [ADR-0001](adr/0001-llm-hosting.md) |
| Vectors live in the Postgres we already run | About 2,700 vectors do not justify another database | [ADR-0002](adr/0002-vector-database.md) |
| Homepage picks are computed nightly, then filtered by live stock | Taste changes over weeks; stock changes within hours | [ADR-0003](adr/0003-precomputed-vs-realtime.md) |
| Recommendations start content-based and add co-purchase as evidence grows | A perfume is re-bought every two to three months, so early purchase data is thin | [ADR-0004](adr/0004-recommendation-approach.md) |
| AI never moves money | Refunds and exceptions always go to a person | [Principle P3](docs/01-governance-pack.md) |

The platform is sized for 100,000 customers and about 400 chats a day. Kafka, a GPU cluster and a dedicated vector database are left out on purpose, and each has a number that says when to add it.

## Read it in order

| Step | Document | Diagram |
|---|---|---|
| 1. Governance: goals, principles, review checklist | [docs/01](docs/01-governance-pack.md) | [C1 context](diagrams/01-c1-context.png) |
| 2. Homepage picks: nightly and real-time paths | [docs/02](docs/02-use-case-flows.md) | [UC3 sequence](diagrams/02-uc3-homepage-flow.png) |
| 3. Customer assistant: ingestion and answering | [docs/04](docs/04-rag-pipeline.md) | [RAG paths](diagrams/04-rag-pipeline.png) |
| 4. Deployment, failure modes and chat memory | [docs/05](docs/05-service-deployment.md) | [C2 deployment](diagrams/05-service-deployment.png) |

Component names are defined in the [glossary](docs/glossary.md).

## Try it

The [proof of concept](poc/) runs the assistant on a laptop with a free API key. It opens a local site with a store view for the customer and a team view behind it, which shows what each component did for every reply and lets you switch off a model or the search to watch the fallbacks.

## Folders

| Folder | Contents |
|---|---|
| [docs/](docs/) | One document per assignment, plus the glossary |
| [diagrams/](diagrams/) | Editable draw.io files with PNG and SVG exports |
| [adr/](adr/) | Architecture decision records |
| [poc/](poc/) | Runnable assistant, tests and evaluation cases |
| [capstone/](capstone/) | Architecture document, slides, and the detailed notes behind them |

Rawaj, its customers, products, policies and numbers are fictional.
