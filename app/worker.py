import asyncio

from uuid import UUID

from bson import ObjectId

from celery import Celery

from sqlalchemy import select

from app.config import settings

from app.db.models import TenantRecord

from app.db.mongo import database

from app.db.postgres import AsyncSessionLocal, set_tenant_context

from app.services.ingestion import process_document

celery_app = Celery(

    "enterprise_ai_platform",

    broker=settings.redis_url,

    backend=settings.redis_url,

)

celery_app.conf.update(

    task_serializer="json",

    accept_content=["json"],

    result_serializer="json",

)

@celery_app.task(name="app.worker.ping")

def ping() -> str:

    return "worker-ready"

async def update_document_data(

    tenant_id: UUID,

    document_id: UUID,

    updates: dict,

) -> None:

    async with AsyncSessionLocal() as db:

        await set_tenant_context(db, tenant_id)

        result = await db.execute(

            select(TenantRecord).where(

                TenantRecord.id == document_id,

                TenantRecord.tenant_id == tenant_id,

                TenantRecord.record_type == "document",

            )

        )

        record = result.scalar_one_or_none()

        if record is None:

            raise ValueError("Document record not found")

        record.data = {

            **(record.data or {}),

            **updates,

        }

        await db.commit()

async def process_uploaded_document_async(

    tenant_id: str,

    document_id: str,

) -> dict:

    tenant_uuid = UUID(tenant_id)

    document_uuid = UUID(document_id)

    try:

        # Retrieve the tenant-owned PostgreSQL document record.

        async with AsyncSessionLocal() as db:

            await set_tenant_context(db, tenant_uuid)

            result = await db.execute(

                select(TenantRecord).where(

                    TenantRecord.id == document_uuid,

                    TenantRecord.tenant_id == tenant_uuid,

                    TenantRecord.record_type == "document",

                )

            )

            record = result.scalar_one_or_none()

            if record is None:

                raise ValueError("Document record not found")

            document_data = dict(record.data or {})

        # Validate the MongoDB document reference.

        mongo_id = document_data.get("mongo_id")

        if not mongo_id or not ObjectId.is_valid(mongo_id):

            raise ValueError("Invalid MongoDB document reference")

        # Retrieve the original uploaded file from MongoDB.

        mongo_document = await asyncio.to_thread(

            database["uploaded_documents"].find_one,

            {

                "_id": ObjectId(mongo_id),

                "tenant_id": str(tenant_uuid),

            },

        )

        if mongo_document is None:

            raise ValueError("Uploaded document not found in MongoDB")

        content = bytes(mongo_document["content"])

        filename = document_data["filename"]

        # Extract, chunk, embed, and index in Qdrant.

        processing_result = await asyncio.to_thread(

            process_document,

            str(tenant_uuid),

            str(document_uuid),

            filename,

            content,

        )

        # Save successful processing details.

        await update_document_data(

            tenant_uuid,

            document_uuid,

            {

                "status": "processed",

                "total_chunks": processing_result["total_chunks"],

                "indexed_chunks": processing_result["indexed_chunks"],

                "extracted_characters": processing_result[

                    "extracted_characters"

                ],

            },

        )

        return processing_result

    except Exception:

        # Record failure without exposing internal error details.

        try:

            await update_document_data(

                tenant_uuid,

                document_uuid,

                {

                    "status": "processing_failed",

                    "processing_error": (

                        "Document extraction or indexing failed"

                    ),

                },

            )

        except Exception:

            pass

        raise

@celery_app.task(name="app.worker.process_uploaded_document")

def process_uploaded_document(

    tenant_id: str,

    document_id: str,

) -> dict:

    return asyncio.run(

        process_uploaded_document_async(

            tenant_id,

            document_id,

        )

    )

