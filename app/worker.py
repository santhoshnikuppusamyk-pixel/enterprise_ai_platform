from celery import Celery
from app.config import settings

celery_app = Celery("enterprise_ai_platform", broker=settings.redis_url, backend=settings.redis_url)
celery_app.conf.update(task_serializer="json", accept_content=["json"], result_serializer="json")


@celery_app.task(name="app.worker.ping")
def ping() -> str:
    return "worker-ready"
