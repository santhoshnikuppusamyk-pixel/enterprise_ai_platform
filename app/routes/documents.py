


import asyncio


import hashlib


from datetime import datetime, timezone


from pathlib import Path



from bson.binary import Binary


from fastapi import APIRouter, Depends, File, HTTPException, UploadFile


from sqlalchemy import select


from sqlalchemy.ext.asyncio import AsyncSession



from app.auth.routes import get_current_user


from app.db.models import TenantRecord, User


from app.db.mongo import database


from app.db.postgres import get_db, set_tenant_context


from app.services.ingestion import process_document



router = APIRouter(prefix="/documents", tags=["documents"])



MAX_FILE_SIZE = 10 * 1024 * 1024



ALLOWED_EXTENSIONS = {


    ".pdf", ".docx", ".xlsx", ".csv", ".txt", ".html"


}




@router.post("/upload")


async def upload_document(


    file: UploadFile = File(...),


    current_user: User = Depends(get_current_user),


    db: AsyncSession = Depends(get_db),


):


    filename = Path(file.filename or "document").name


    extension = Path(filename).suffix.lower()



    if extension not in ALLOWED_EXTENSIONS:


        raise HTTPException(status_code=400, detail="Unsupported file type")



    content = await file.read(MAX_FILE_SIZE + 1)



    if not content:


        raise HTTPException(status_code=400, detail="Empty file")



    if len(content) > MAX_FILE_SIZE:


        raise HTTPException(status_code=413, detail="Maximum file size is 10 MB")



    file_hash = hashlib.sha256(content).hexdigest()


    tenant_id = str(current_user.tenant_id)



    existing = await db.execute(


        select(TenantRecord).where(


            TenantRecord.tenant_id == current_user.tenant_id,


            TenantRecord.record_type == "document",


            TenantRecord.data["sha256"].as_string() == file_hash,


        )


    )



    existing_record = existing.scalar_one_or_none()



    if existing_record:


        return {


            "message": "Document already uploaded",


            "document_id": str(existing_record.id),


            "sha256": file_hash,


            "duplicate": True,


        }



    collection = database["uploaded_documents"]



    mongo_result = await asyncio.to_thread(


        collection.insert_one,


        {


            "tenant_id": tenant_id,


            "filename": filename,


            "sha256": file_hash,


            "content_type": file.content_type,


            "content": Binary(content),


            "created_at": datetime.now(timezone.utc),


        },


    )



    record = TenantRecord(


        tenant_id=current_user.tenant_id,


        record_type="document",


        data={


            "filename": filename,


            "sha256": file_hash,


            "content_type": file.content_type,


            "size": len(content),


            "mongo_id": str(mongo_result.inserted_id),


            "status": "uploaded",


        },


    )



    db.add(record)


    await db.commit()



    document_id = str(record.id)



    try:


        processing_result = await asyncio.to_thread(


            process_document,


            tenant_id,


            document_id,


            filename,


            content,


        )



        # Restore tenant context after the previous commit.


        await set_tenant_context(db, tenant_id)



        record.data = {


            **record.data,


            "status": "processed",


            "total_chunks": processing_result["total_chunks"],


            "indexed_chunks": processing_result["indexed_chunks"],


            "extracted_characters": processing_result["extracted_characters"],


        }



        await db.commit()



        return {


            "message": "Document uploaded and processed successfully",


            "document_id": document_id,


            "filename": filename,


            "sha256": file_hash,


            "size": len(content),


            **processing_result,


            "duplicate": False,


        }



    except Exception:


        await db.rollback()



        # Restore tenant context before updating the failed status.


        await set_tenant_context(db, tenant_id)


        await db.refresh(record)



        record.data = {


            **record.data,


            "status": "processing_failed",


            "processing_error": "Document extraction or indexing failed",


        }



        await db.commit()



        return {


            "message": "Document uploaded, but processing failed",


            "document_id": document_id,


            "filename": filename,


            "status": "processing_failed",


            "duplicate": False,


        }




@router.get("/")


async def list_documents(


    current_user: User = Depends(get_current_user),


    db: AsyncSession = Depends(get_db),


):


    result = await db.execute(


        select(TenantRecord).where(


            TenantRecord.tenant_id == current_user.tenant_id,


            TenantRecord.record_type == "document",


        )


    )



    records = result.scalars().all()



    return {


        "total": len(records),


        "documents": [


            {


                "document_id": str(record.id),


                **record.data,


                "created_at": record.created_at.isoformat(),


            }


            for record in records


        ],


    }




@router.get("/search")


async def search_documents(


    q: str,


    limit: int = 5,


    current_user: User = Depends(get_current_user),


):


    from app.services.vector_store import search_chunks



    if not q.strip():


        raise HTTPException(


            status_code=400,


            detail="Search query cannot be empty",


        )



    if limit < 1 or limit > 20:


        raise HTTPException(


            status_code=400,


            detail="Limit must be between 1 and 20",


        )



    results = await asyncio.to_thread(


        search_chunks,


        str(current_user.tenant_id),


        q,


        limit,


    )



    return {


        "query": q,


        "total": len(results),


        "results": [


            {


                "document_id": point.payload.get("document_id"),


                "chunk_index": point.payload.get("chunk_index"),


                "text": point.payload.get("text"),


                "score": point.score,


            }


            for point in results


        ],


    }



