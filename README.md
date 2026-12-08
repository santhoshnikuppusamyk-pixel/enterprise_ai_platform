Multi-Tenant Enterprise AI Operations & Knowledge Platform
A containerized, multi-tenant enterprise AI platform for secure knowledge management, document processing, semantic search, Retrieval-Augmented Generation (RAG), AI agent orchestration, human approval workflows, and enterprise SaaS integration foundations.

Built with FastAPI, PostgreSQL, MongoDB, Redis, Qdrant, Celery, and Ollama.

1. Technology Stack
Component

Technology

Backend

Python 3.11+, FastAPI

Authentication

JWT

Relational Database

PostgreSQL, SQLAlchemy

Database Migrations

Alembic

Tenant Isolation

PostgreSQL Row-Level Security

Document Storage

MongoDB

Vector Database

Qdrant

Background Processing

Redis, Celery

AI Integration

Ollama

API Documentation

Swagger, ReDoc

Containerization

Docker, Docker Compose

Testing Framework

Pytest, pytest-cov

2. Implemented Features
Authentication and Multi-Tenancy
User registration and login
JWT-based authentication
Tenant-aware database operations
PostgreSQL Row-Level Security (RLS)
Tenant-isolated database records
Protected API endpoints
Document Management
Document upload and storage
PDF, DOCX, XLSX, CSV, TXT, and HTML support
Document text extraction
Configurable text chunking with overlap
Background document processing
Tenant-aware document handling
Enterprise Search and RAG
Qdrant vector indexing
Semantic search
BM25 keyword search
Search result fusion and reranking
Retrieval-Augmented Generation
Source references in responses
Ollama model integration
AI Agent Orchestration
Specialized knowledge and operations agents
General-purpose agent
Agent orchestration workflow
Enterprise operation approval requests
Persistent approval records in PostgreSQL
Approve and reject workflow
Tenant-scoped approval management
Enterprise Integrations
Jira REST API client
Jira connection testing
Jira project retrieval
Jira issue retrieval with pagination
Retry handling for temporary service errors and rate limits
Salesforce OAuth integration foundation
HubSpot OAuth integration foundation
Encrypted connector credential utility
Tenant-scoped connector connection model
Security and Monitoring Foundations
Input validation and security utilities
Audit logging
API rate-limiting utility
Webhook signature verification
Environment-based configuration
PostgreSQL Row-Level Security policies
Evaluation
Golden dataset for RAG evaluation
Optional RAGAS evaluation runner
Pytest-based test suite
3. System Architecture
Component

Responsibility

FastAPI

REST API and application logic

PostgreSQL

Users, tenants, connector records, and agent approvals

MongoDB

Uploaded document storage

Qdrant

Vector storage and semantic search

Redis

Background task broker

Celery

Asynchronous processing

Ollama

Local language model inference

Jira

Enterprise project management integration

Salesforce

CRM integration foundation

HubSpot

CRM integration foundation

4. Project Structure
enterprise_ai_platform/
├── app/
│   ├── agents/
│   ├── auth/
│   ├── connectors/
│   ├── db/
│   ├── routes/
│   ├── services/
│   ├── security/
│   ├── evaluation/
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
Required environment variables and service configuration
6. Installation and Configuration
Clone the repository:

git clone https://github.com/santhoshnikuppusamyk-pixel/enterprise_ai_platform.git
cd enterprise_ai_platform
Create the environment file.

Windows PowerShell:

Copy-Item .env.example .env
Configure the required environment variables in .env, including database connection strings, JWT secret, service URLs, and optional integration credentials.

Use strong, unique secrets. Never commit .env or expose API credentials.

7. Run with Docker Compose
Build and start the services:

docker compose up --build -d
Check running containers:

docker compose ps
Apply database migrations:

docker compose exec api alembic upgrade head
View application logs:

docker compose logs -f api
8. API Documentation
After starting the application, access:

Resource

URL

Application

http://localhost:8000/

Health Check

http://localhost:8000/health

Swagger UI

http://localhost:8000/docs

ReDoc

http://localhost:8000/redoc

Main API Route Groups
Route

Purpose

/auth/register

User registration

/auth/login

User login

/auth/me

Current authenticated user

/documents/

Document management

/documents/upload

Upload documents

/documents/search

Search documents

/rag/query

RAG question answering

/agents/run

Execute an AI agent workflow

/agents/approvals

Retrieve pending approvals

/connectors/jira/

Jira integration operations

/connectors/salesforce/

Salesforce integration foundation

/connectors/hubspot/

HubSpot integration foundation

Refer to Swagger documentation for available methods, request formats, authentication requirements, and additional routes.

Protected endpoints require JWT authentication.

9. Database Migrations
Apply all migrations:

py -m alembic upgrade head
Check the current migration:

py -m alembic current
10. Testing
Install dependencies:

py -m pip install -r requirements.txt
Run the test suite:

py -m pytest -q
Run coverage:

py -m pytest -q --cov=app --cov-report=term-missing
11. Current Limitations and Future Enhancements
This project is an assessment implementation and requires additional validation and hardening before production deployment.

Potential enhancements include:

Complete OAuth authorization and token refresh lifecycle for SaaS connectors
Production-ready Salesforce and HubSpot synchronization
Distributed rate limiting
Advanced agent execution and approval policies
Expanded webhook event processing
Comprehensive RAG evaluation and benchmarking
Cloud deployment and centralized monitoring
Production-scale performance and security testing
Third-party OAuth integrations require valid provider credentials, application configuration, and callback URLs. Their complete live authorization workflows have not been verified as production-ready.

12. Security Considerations
JWT-based authentication
Tenant-level database isolation using PostgreSQL RLS
Encrypted connector token utility
Environment-based configuration
Webhook signature verification
Audit logging and security utilities
No application secrets should be committed to the repository
Additional security reviews, load testing, and deployment hardening are required before production use.

13. Repository
GitHub:
https://github.com/santhoshnikuppusamyk-pixel/enterprise_ai_platform

API Documentation:
http://localhost:8000/docs

Health Check:
http://localhost:8000/health

Project: Multi-Tenant Enterprise AI Operations & Knowledge Platform
Backend: FastAPI
Language: Python
Deployment: Docker Compose

