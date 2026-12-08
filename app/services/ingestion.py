
from app.services.document_processor import extract_text

from app.services.chunker import split_text

from app.services.vector_store import index_chunks

def process_document(

    tenant_id: str,

    document_id: str,

    filename: str,

    content: bytes,

) -> dict:

    extracted_text = extract_text(filename, content)

    if not extracted_text.strip():

        raise ValueError("No readable text found in document")

    chunks = split_text(extracted_text)

    indexed_count = index_chunks(

        tenant_id=tenant_id,

        document_id=document_id,

        chunks=chunks,

    )

    return {

        "document_id": document_id,

        "filename": filename,

        "extracted_characters": len(extracted_text),

        "total_chunks": len(chunks),

        "indexed_chunks": indexed_count,

        "status": "processed",

    }

