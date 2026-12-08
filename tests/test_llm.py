

import httpx

import pytest

from types import SimpleNamespace

from unittest.mock import AsyncMock

from app.services import llm

@pytest.mark.asyncio

async def test_generate_answer_success(monkeypatch):

    mock_response = SimpleNamespace(

        raise_for_status=lambda: None,

        json=lambda: {

            "message": {

                "content": "The document says support is available 24/7."

            }

        },

    )

    mock_post = AsyncMock(return_value=mock_response)

    class FakeClient:

        def __init__(self, timeout):

            pass

        async def __aenter__(self):

            return self

        async def __aexit__(self, *args):

            pass

        post = mock_post

    monkeypatch.setattr(llm.httpx, "AsyncClient", FakeClient)

    result = await llm.generate_answer(

        "What are the support hours?",

        "[SOURCE 1] Support is available 24/7.",

    )

    assert result == "The document says support is available 24/7."

    mock_post.assert_awaited_once()

@pytest.mark.asyncio

async def test_generate_answer_empty_response(monkeypatch):

    mock_response = SimpleNamespace(

        raise_for_status=lambda: None,

        json=lambda: {"message": {"content": "   "}},

    )

    class FakeClient:

        def __init__(self, timeout):

            pass

        async def __aenter__(self):

            return self

        async def __aexit__(self, *args):

            pass

        async def post(self, *args, **kwargs):

            return mock_response

    monkeypatch.setattr(llm.httpx, "AsyncClient", FakeClient)

    with pytest.raises(RuntimeError, match="empty response"):

        await llm.generate_answer("Question", "Context")

@pytest.mark.asyncio

async def test_generate_answer_http_error(monkeypatch):

    class FakeClient:

        def __init__(self, timeout):

            pass

        async def __aenter__(self):

            return self

        async def __aexit__(self, *args):

            pass

        async def post(self, *args, **kwargs):

            raise httpx.ConnectError("Connection failed")

    monkeypatch.setattr(llm.httpx, "AsyncClient", FakeClient)

    with pytest.raises(RuntimeError, match="LLM service unavailable"):

        await llm.generate_answer("Question", "Context")


