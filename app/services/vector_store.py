import hashlib
import math
import re
from uuid import uuid5, NAMESPACE_URL
from types import SimpleNamespace

from fastembed import TextEmbedding
from rank_bm25 import BM25Okapi
from qdrant_client import QdrantClient, models

from app.config import settings

COLLECTION_NAME = "platform_documents"
VECTOR_SIZE = 128

SEMANTIC_COLLECTION_NAME = "platform_documents_semantic"
SEMANTIC_VECTOR_SIZE = 384
EMBEDDING_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
RERANKER_MODEL_NAME = "cross-encoder/ms-marco-MiniLM-L-6-v2"

client = QdrantClient(url=settings.qdrant_url)
_embedding_model = None
_reranker = None


def get_embedding_model():
    global _embedding_model

    if _embedding_model is None:
        _embedding_model = TextEmbedding(
            model_name=EMBEDDING_MODEL_NAME
        )

    return _embedding_model


def get_reranker():
    global _reranker

    if _reranker is None:
        from sentence_transformers import CrossEncoder

        _reranker = CrossEncoder(RERANKER_MODEL_NAME)

    return _reranker


def create_semantic_vector(text: str) -> list[float]:
    model = get_embedding_model()
    return next(model.embed([text])).tolist()


def create_vector(text: str) -> list[float]:
    vector = [0.0] * VECTOR_SIZE
    words = re.findall(r"\w+", text.lower())

    for word in words:
        digest = hashlib.sha256(word.encode("utf-8")).digest()
        index = int.from_bytes(digest[:4], "big") % VECTOR_SIZE
        sign = 1.0 if digest[4] % 2 == 0 else -1.0
        vector[index] += sign

    magnitude = math.sqrt(sum(value * value for value in vector))

    if magnitude:
        vector = [value / magnitude for value in vector]

    return vector


def ensure_collection() -> None:
    if not client.collection_exists(COLLECTION_NAME):
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=models.VectorParams(
                size=VECTOR_SIZE,
                distance=models.Distance.COSINE,
            ),
        )


def ensure_semantic_collection() -> None:
    if not client.collection_exists(SEMANTIC_COLLECTION_NAME):
        client.create_collection(
            collection_name=SEMANTIC_COLLECTION_NAME,
            vectors_config=models.VectorParams(
                size=SEMANTIC_VECTOR_SIZE,
                distance=models.Distance.COSINE,
            ),
        )


def index_chunks(
    tenant_id: str,
    document_id: str,
    chunks: list[str],
) -> int:
    ensure_semantic_collection()
    points = []

    for index, chunk in enumerate(chunks):
        point_id = str(
            uuid5(
                NAMESPACE_URL,
                f"{tenant_id}:{document_id}:{index}",
            )
        )

        points.append(
            models.PointStruct(
                id=point_id,
                vector=create_semantic_vector(chunk),
                payload={
                    "tenant_id": tenant_id,
                    "document_id": document_id,
                    "chunk_index": index,
                    "text": chunk,
                },
            )
        )

    if points:
        client.upsert(
            collection_name=SEMANTIC_COLLECTION_NAME,
            points=points,
            wait=True,
        )

    return len(points)


def rerank_results(query: str, results: list, limit: int):
    if not results:
        return []

    pairs = [
        (query, result.payload.get("text", ""))
        for result in results
    ]

    scores = get_reranker().predict(pairs)

    reranked = [
        SimpleNamespace(
            id=result.id,
            score=float(score),
            payload=result.payload,
        )
        for result, score in zip(results, scores)
    ]

    reranked.sort(
        key=lambda result: result.score,
        reverse=True,
    )

    return reranked[:limit]


def search_chunks(
    tenant_id: str,
    query: str,
    limit: int = 5,
):
    ensure_semantic_collection()

    tenant_filter = models.Filter(
        must=[
            models.FieldCondition(
                key="tenant_id",
                match=models.MatchValue(value=tenant_id),
            )
        ]
    )

    semantic_results = client.query_points(
        collection_name=SEMANTIC_COLLECTION_NAME,
        query=create_semantic_vector(query),
        query_filter=tenant_filter,
        limit=max(limit * 4, 20),
        with_payload=True,
    ).points

    if not hasattr(client, 'scroll'):
        return semantic_results[:limit]

    keyword_results = []

    records, _ = client.scroll(
        collection_name=SEMANTIC_COLLECTION_NAME,
        scroll_filter=tenant_filter,
        limit=10000,
        with_payload=True,
        with_vectors=False,
    )

    records = [
        record
        for record in records
        if record.payload and record.payload.get("text")
    ]

    if records:
        tokenize = lambda value: re.findall(
            r"\w+",
            value.lower(),
        )

        corpus = [
            tokenize(record.payload["text"])
            for record in records
        ]

        query_tokens = tokenize(query)

        if query_tokens and any(corpus):
            bm25 = BM25Okapi(corpus)
            scores = bm25.get_scores(query_tokens)

            ranked_indices = sorted(
                range(len(scores)),
                key=lambda index: scores[index],
                reverse=True,
            )

            keyword_results = [
                records[index]
                for index in ranked_indices
                if scores[index] > 0
            ][:max(limit * 4, 20)]

    fused = {}

    for ranking in (semantic_results, keyword_results):
        for rank, item in enumerate(ranking, start=1):
            item_id = str(item.id)

            if item_id not in fused:
                fused[item_id] = {
                    "item": item,
                    "score": 0.0,
                }

            fused[item_id]["score"] += 1.0 / (60 + rank)

    ordered = sorted(
        fused.values(),
        key=lambda entry: entry["score"],
        reverse=True,
    )

    candidates = [
        SimpleNamespace(
            id=entry["item"].id,
            score=entry["score"],
            payload=entry["item"].payload,
        )
        for entry in ordered[:max(limit * 4, 20)]
    ]

    return rerank_results(query, candidates, limit)

