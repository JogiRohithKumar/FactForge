from celery import Celery
from app.core.config import get_settings

celery_app = Celery("factforge", broker=get_settings().redis_url)
celery_app.conf.update(task_serializer="json", accept_content=["json"],
                       task_ignore_result=True, broker_connection_retry_on_startup=True)
