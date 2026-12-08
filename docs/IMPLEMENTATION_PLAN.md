# Implementation plan

## Milestone 1 — Foundation
- [x] Repository structure
- [x] FastAPI application entrypoint
- [x] Docker Compose infrastructure definition
- [x] PostgreSQL pgvector extension initialization
- [x] MongoDB, Redis, Qdrant and Celery service definitions
- [ ] Verify local Docker startup

## Milestone 2 — Identity and tenant isolation
- Tenant, user and membership models
- JWT authentication and API-key support
- PostgreSQL Row Level Security policies
- Tenant-scoped request context and tests

## Milestone 3 — Ingestion and integrations
- Upload API and async Celery processing
- PDF/OCR, DOCX, XLSX, HTML and CSV parsers
- Content hashing, metadata, ACLs and document versions
- Webhook HMAC validation and connector framework

## Milestone 4 — Hybrid RAG
- Chunking and embeddings
- Vector + BM25 retrieval
- Cross-encoder reranking
- Permission filtering
- Golden dataset and three RAGAS variants

## Milestone 5 — Guardrailed agents
- Tool registry and workflow engine
- Approval queue for WRITE/SEND actions
- PII and prompt-injection defenses
- Rate limits and audit events

## Milestone 6 — Handoff
- React UI and five demo scenarios
- >=80% pytest coverage
- AWS deployment runbook and cost alarm
- Architecture, risk register and stakeholder deck
