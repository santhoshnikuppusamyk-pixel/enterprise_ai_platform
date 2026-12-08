 
Multi-Tenant Enterprise AI Operations & Knowledge Platform
A containerized, multi-tenant enterprise knowledge platform for secure document management, semantic search, retrieval-augmented generation (RAG), and SaaS integration foundations.

Built using FastAPI, PostgreSQL, MongoDB, Redis, Qdrant, Celery, and Ollama.

1. Technology Stack
Backend: Python 3.11+, FastAPI
Authentication: JWT authentication
Relational Database: PostgreSQL, SQLAlchemy, Alembic
Tenant Isolation: PostgreSQL Row-Level Security (RLS)
Document Storage: MongoDB
Vector Database: Qdrant
Background Processing: Redis and Celery
AI Integration: Ollama
Testing: Pytest and pytest-cov
Deployment: Docker Compose
2. Implemented Features
Authentication and Multi-Tenancy
User registration and login
JWT-based authentication
Tenant-aware database access
PostgreSQL Row-Level Security policies
Tenant-isolated records
Document Management
Document upload and storage
PDF, DOCX, XLSX, CSV, TXT, and HTML support
Document text extraction
Configurable text chunking with overlap
Background document processing
Enterprise Search and RAG
Qdrant vector indexing
Semantic search
BM25 keyword search
Search result fusion and reranking
RAG question answering
Source references in responses
Ollama model integration
SaaS Connector Foundations
Jira REST API client
Jira connection testing
Jira project retrieval
Jira issue retrieval with pagination
Retry handling for rate limits and temporary service errors
Fernet-based token encryption utility
Tenant-scoped connector connection database model
3. System Architecture
Component

Responsibility

FastAPI

REST API and application logic

PostgreSQL

Users, tenants, and relational records

MongoDB

Uploaded document storage

Qdrant

Vector embeddings and semantic search

Redis

Background task broker

Celery

Asynchronous document processing

Ollama

Local language model inference

Jira Connector

Jira REST API integration foundation

4. Project Structure
enterprise_ai_platform/
├── app/
│   ├── auth/
│   ├── connectors/
│   ├── db/
│   ├── routes/
│   ├── services/
│   ├── worker.py
│   ├── config.py
│   └── main.py
├── alembic/
│   └── versions/
├── tests/
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
├── .env.example
└── README.md
5. Prerequisites
Docker Desktop with Docker Compose
Python 3.11+
Git
Ollama for local LLM inference
6. Installation and Configuration
Clone the repository:

git clone https://github.com/santhoshnikuppusamyk-pixel/enterprise_ai_platform.git
cd enterprise_ai_platform
Create the environment file:

Windows PowerShell

Copy-Item .env.example .env
Configure the required environment variables in .env.

Use strong, unique secrets for local configuration. Never commit .env or expose API credentials.

7. Run with Docker Compose
Build and start the services:

docker compose up --build -d
Check running containers:

docker compose ps
Apply database migrations:

docker compose exec api alembic upgrade head
8. API Endpoints
Once the application is running:

Endpoint

Purpose

/

Application information

/health

Service health check

/docs

Interactive Swagger documentation

/redoc

ReDoc API documentation

/auth/register

User registration

/auth/login

User login

/auth/me

Current authenticated user

/documents/upload

Upload documents

/documents/search

Search documents

/connectors/jira/test

Test Jira connectivity

/connectors/jira/projects

Retrieve Jira projects

/connectors/jira/issues

Retrieve Jira issues

Protected endpoints require JWT authentication.

9. Testing
Install dependencies:

py -m pip install -r requirements.txt
Run the test suite:

py -m pytest -q
Run coverage:

py -m pytest -q --cov=app --cov-report=term-missing
10. Current Limitations and Future Enhancements
The repository represents an assessment implementation and requires further work before production deployment.

Planned enhancements include:

Complete Jira OAuth authorization and refresh-token lifecycle
HubSpot and Salesforce integrations
Persistent connector credential management and synchronization workflows
Agent orchestration and human approval workflows
Webhook integrations
RAG evaluation and benchmarking
AWS deployment and monitoring
Production-scale load and security testing
The current Jira integration provides bearer-token-based REST API operations; it does not yet implement the complete OAuth lifecycle.

11. Security Considerations
JWT-based authentication
Tenant-level database isolation using PostgreSQL RLS
Encrypted token utility using Fernet
Environment-based configuration
No committed application secrets
Review permissions, credentials, tenant isolation, and deployment settings before production use.

12. Repository
GitHub: https://github.com/santhoshnikuppusamyk-pixel/enterprise_ai_platform

API Documentation: http://localhost:8000/docs

Health Check: http://localhost:8000/health