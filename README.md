# Multi-Tenant Enterprise AI Operations & Knowledge Platform

A containerized enterprise knowledge platform built with FastAPI, PostgreSQL, MongoDB, Redis, Qdrant, and Ollama.

## Technology Stack

- Python 3.11+
- FastAPI
- PostgreSQL and SQLAlchemy
- PostgreSQL Row-Level Security (RLS)
- MongoDB
- Qdrant vector database
- Redis and Celery
- Ollama LLM
- Pytest and pytest-cov
- Docker Compose

## Implemented Features

- User registration and login
- JWT authentication
- Tenant-aware database access and RLS policies
- Document upload and extraction
- PDF, DOCX, XLSX, CSV, TXT, and HTML support
- Document chunking
- Vector indexing and semantic search
- BM25 keyword search and result fusion
- RAG question answering with source references
- Ollama integration
- Health monitoring endpoint
- Celery worker and ping task
- Dockerized infrastructure

## Services

| Service | Purpose |
|---|---|
| API | FastAPI application |
| PostgreSQL | Relational data and tenant isolation |
| MongoDB | Uploaded document storage |
| Qdrant | Vector search |
| Redis | Broker and backend |
| Celery | Background worker |

## Requirements

- Docker Desktop with Compose
- Python 3.11+
- Git
- Ollama (for local LLM inference)

## Configuration

Create your environment file:

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Set secure local values for all required environment variables. Never commit `.env` or real credentials.

## Run the Platform

```bash
docker compose up --build -d
```

API: http://localhost:8000

Swagger: http://localhost:8000/docs

Health: http://localhost:8000/health

## Database Migrations

Apply migrations using the project's Alembic configuration:

```bash
docker compose exec api alembic upgrade head
```

## Run Tests

Install dependencies and run:

```bash
py -m pip install -r requirements.txt
py -m pip install pytest pytest-asyncio pytest-cov
py -m pytest -q
```

Run coverage:

```bash
py -m pytest -q --cov=app --cov-report=term-missing
```

Latest verified result: 42 tests passed, 80.03% coverage.

## Current Limitations

This repository is an active assessment implementation, not a production-certified platform.

The following assessment areas still require implementation or verification:

- External SaaS connectors
- Complete agent workflows and human approval mechanisms
- Production-grade webhook and security integrations
- RAG evaluation across multiple variants
- Complete AWS deployment and operational runbook
- Production-scale load and security testing

## Security

- Keep `.env` private.
- Use unique, strong JWT and database secrets.
- Do not use development credentials in production.
- Review tenant isolation and access controls before deployment.