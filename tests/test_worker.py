 
from app.worker import celery_app, ping

def test_ping_returns_worker_ready():

    assert ping() == "worker-ready"

def test_ping_task_registration():

    task = celery_app.tasks["app.worker.ping"]

    assert task.name == "app.worker.ping"

def test_celery_json_configuration():

    assert celery_app.conf.task_serializer == "json"

    assert "json" in celery_app.conf.accept_content

    assert celery_app.conf.result_serializer == "json"



