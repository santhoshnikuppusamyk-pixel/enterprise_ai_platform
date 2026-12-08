
import asyncio

from fastapi import APIRouter, Depends, HTTPException

from pydantic import BaseModel, Field

from app.auth.routes import get_current_user

from app.db.models import User

from app.services.vector_store import search_chunks

from app.services.llm import generate_answer

router = APIRouter(prefix="/rag", tags=["RAG"])

class RAGQuery(BaseModel):

    question: str = Field(min_length=1, max_length=2000)

    limit: int = Field(default=5, ge=1, le=10)

@router.post("/query")

async def query_documents(

    request: RAGQuery,

    current_user: User = Depends(get_current_user),

):

    question = request.question.strip()

    if not question:

        raise HTTPException(

            status_code=400,

            detail="Question cannot be empty",

        )

    try:

        results = await asyncio.to_thread(

            search_chunks,

            str(current_user.tenant_id),

            question,

            request.limit,

        )

        if not results:

            return {

                "question": question,

                "answer": "I don't know based on the provided documents.",

                "total_sources": 0,

                "sources": [],

            }

        context_parts = []

        sources = []

        for index, result in enumerate(results, start=1):

            payload = result.payload or {}

            document_id = payload.get("document_id")

            chunk_index = payload.get("chunk_index")

            chunk_text = payload.get("text", "").lstrip("\ufeffï»¿ ").strip()


            if not chunk_text:

                continue

            source_label = f"SOURCE {index}"

            context_parts.append(

                f"[{source_label}]\n"

                f"Document ID: {document_id}\n"

                f"Chunk Index: {chunk_index}\n"

                f"Content: {chunk_text}"

            )

            sources.append({

                "source": source_label,

                "document_id": document_id,

                "chunk_index": chunk_index,

                "score": result.score,

            })

        if not context_parts:

            return {

                "question": question,

                "answer": "I don't know based on the provided documents.",

                "total_sources": 0,

                "sources": [],

            }

        context = "\n\n".join(context_parts)

        answer = await generate_answer(

            question=question,

            context=context,

        )

        return {

            "question": question,

            "answer": answer,

            "total_sources": len(sources),

            "sources": sources,

        }

    except RuntimeError as exc:

        raise HTTPException(

            status_code=503,

            detail=str(exc),

        ) from exc

    except Exception as exc:

        raise HTTPException(

            status_code=500,

            detail="RAG query failed",

        ) from exc

