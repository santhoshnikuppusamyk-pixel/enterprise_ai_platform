 



from uuid import uuid4


from unittest.mock import AsyncMock, MagicMock, patch



import pytest


from bson import ObjectId



from app.worker import (


    celery_app,


    ping,


    update_document_data,


    process_uploaded_document_async,


    process_uploaded_document,


)




def make_session(record):


    session = AsyncMock()


    session.__aenter__.return_value = session


    session.__aexit__.return_value = False



    result = MagicMock()


    result.scalar_one_or_none.return_value = record



    session.execute = AsyncMock(return_value=result)


    session.commit = AsyncMock()



    return session




def test_ping_returns_worker_ready():


    assert ping() == "worker-ready"




def test_ping_task_registration():


    task = celery_app.tasks["app.worker.ping"]


    assert task.name == "app.worker.ping"




def test_celery_json_configuration():


    assert celery_app.conf.task_serializer == "json"


    assert "json" in celery_app.conf.accept_content


    assert celery_app.conf.result_serializer == "json"




@pytest.mark.asyncio


async def test_update_document_data_success():


    tenant_id = uuid4()


    document_id = uuid4()



    record = MagicMock()


    record.data = {"filename": "test.txt", "status": "queued"}



    session = make_session(record)



    with (


        patch("app.worker.AsyncSessionLocal", return_value=session),


        patch("app.worker.set_tenant_context", new_callable=AsyncMock),


    ):


        await update_document_data(


            tenant_id,


            document_id,


            {"status": "processed"},


        )



    assert record.data["status"] == "processed"


    assert record.data["filename"] == "test.txt"


    session.commit.assert_awaited_once()




@pytest.mark.asyncio


async def test_update_document_data_missing_record():


    tenant_id = uuid4()


    document_id = uuid4()



    session = make_session(None)



    with (


        patch("app.worker.AsyncSessionLocal", return_value=session),


        patch("app.worker.set_tenant_context", new_callable=AsyncMock),


    ):


        with pytest.raises(ValueError, match="Document record not found"):


            await update_document_data(


                tenant_id,


                document_id,


                {"status": "processed"},


            )




@pytest.mark.asyncio


async def test_process_document_success():


    tenant_id = uuid4()


    document_id = uuid4()


    mongo_id = str(ObjectId())



    record = MagicMock()


    record.data = {


        "filename": "test.txt",


        "mongo_id": mongo_id,


    }



    session = make_session(record)



    mongo_document = {


        "_id": ObjectId(mongo_id),


        "tenant_id": str(tenant_id),


        "content": b"Sample document content",


    }



    processing_result = {


        "document_id": str(document_id),


        "filename": "test.txt",


        "extracted_characters": 23,


        "total_chunks": 1,


        "indexed_chunks": 1,


        "status": "processed",


    }



    with (


        patch("app.worker.AsyncSessionLocal", return_value=session),


        patch("app.worker.set_tenant_context", new_callable=AsyncMock),


        patch(


            "app.worker.asyncio.to_thread",


            new_callable=AsyncMock,


            side_effect=[mongo_document, processing_result],


        ),


        patch(


            "app.worker.update_document_data",


            new_callable=AsyncMock,


        ) as update,


    ):


        result = await process_uploaded_document_async(


            str(tenant_id),


            str(document_id),


        )



    assert result["status"] == "processed"


    update.assert_awaited_once()


    assert update.await_args.args[2]["status"] == "processed"




@pytest.mark.asyncio


async def test_process_document_invalid_mongo_id():


    tenant_id = uuid4()


    document_id = uuid4()



    record = MagicMock()


    record.data = {


        "filename": "test.txt",


        "mongo_id": "invalid-id",


    }



    session = make_session(record)



    with (


        patch("app.worker.AsyncSessionLocal", return_value=session),


        patch("app.worker.set_tenant_context", new_callable=AsyncMock),


        patch(


            "app.worker.update_document_data",


            new_callable=AsyncMock,


        ) as update,


    ):


        with pytest.raises(


            ValueError,


            match="Invalid MongoDB document reference",


        ):


            await process_uploaded_document_async(


                str(tenant_id),


                str(document_id),


            )



    update.assert_awaited_once()


    assert update.await_args.args[2]["status"] == "processing_failed"




def test_process_uploaded_document_task():


    tenant_id = str(uuid4())


    document_id = str(uuid4())



    async def fake_processing(tenant, document):


        return {"status": "processed"}



    with patch(


        "app.worker.process_uploaded_document_async",


        side_effect=fake_processing,


    ):


        result = process_uploaded_document(


            tenant_id,


            document_id,


        )



    assert result == {"status": "processed"}


