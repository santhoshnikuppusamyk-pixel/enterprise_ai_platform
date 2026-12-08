
from types import SimpleNamespace

import pytest

from fastapi import HTTPException

from app.routes import rag

@pytest.fixture

def user():

    return SimpleNamespace(tenant_id="tenant-123")

@pytest.mark.asyncio

async def test_rag_no_search_results(monkeypatch, user):

    async def fake_to_thread(*args, **kwargs):

        return []

    monkeypatch.setattr(rag.asyncio, "to_thread", fake_to_thread)

    result = await rag.query_documents(

        rag.RAGQuery(question="What is the policy?"),

        user,

    )

    assert result["total_sources"] == 0

    assert result["sources"] == []

    assert "I don't know" in result["answer"]

@pytest.mark.asyncio

async def test_rag_success(monkeypatch, user):

    async def fake_to_thread(*args, **kwargs):

        return [

            SimpleNamespace(

                payload={

                    "document_id": "doc-1",

                    "chunk_index": 0,

                    "text": "Support is available 24/7.",

                },

                score=0.95,

            )

        ]

    async def fake_answer(question, context):

        assert "Support is available 24/7" in context

        return "Support is available 24/7. [SOURCE 1]"

    monkeypatch.setattr(rag.asyncio, "to_thread", fake_to_thread)

    monkeypatch.setattr(rag, "generate_answer", fake_answer)

    result = await rag.query_documents(

        rag.RAGQuery(question="What are support hours?"),

        user,

    )

    assert result["answer"].startswith("Support")

    assert result["total_sources"] == 1

    assert result["sources"][0]["document_id"] == "doc-1"

@pytest.mark.asyncio

async def test_rag_empty_question(user):

    with pytest.raises(HTTPException) as exc:

        await rag.query_documents(

            rag.RAGQuery(question=" "),

            user,

        )

    assert exc.value.status_code == 400

@pytest.mark.asyncio

async def test_rag_llm_runtime_error(monkeypatch, user):

    async def fake_to_thread(*args, **kwargs):

        return [

            SimpleNamespace(

                payload={

                    "document_id": "doc-1",

                    "chunk_index": 0,

                    "text": "Sample document text",

                },

                score=0.9,

            )

        ]

    async def fake_answer(**kwargs):

        raise RuntimeError("LLM unavailable")

    monkeypatch.setattr(rag.asyncio, "to_thread", fake_to_thread)

    monkeypatch.setattr(rag, "generate_answer", fake_answer)

    with pytest.raises(HTTPException) as exc:

        await rag.query_documents(

            rag.RAGQuery(question="Sample question"),

            user,

        )

    assert exc.value.status_code == 503

    assert exc.value.detail == "LLM unavailable"

@pytest.mark.asyncio

async def test_rag_unexpected_error(monkeypatch, user):

    async def fake_to_thread(*args, **kwargs):

        raise ValueError("Unexpected failure")

    monkeypatch.setattr(rag.asyncio, "to_thread", fake_to_thread)

    with pytest.raises(HTTPException) as exc:

        await rag.query_documents(

            rag.RAGQuery(question="Sample question"),

            user,

        )

    assert exc.value.status_code == 500

    assert exc.value.detail == "RAG query failed"

@pytest.mark.asyncio

async def test_rag_skips_empty_chunks(monkeypatch, user):

    async def fake_to_thread(*args, **kwargs):

        return [

            SimpleNamespace(

                payload={"text": "   "},

                score=0.5,

            )

        ]

    monkeypatch.setattr(rag.asyncio, "to_thread", fake_to_thread)

    result = await rag.query_documents(

        rag.RAGQuery(question="Sample question"),

        user,

    )

    assert result["total_sources"] == 0

    assert result["sources"] == []


