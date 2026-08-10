from celery import Celery
from app.core.config import get_settings

settings = get_settings()

celery_app = Celery('nfe_worker')
celery_app.conf.update(
    broker_url=settings.CELERY_BROKER_URL,
    result_backend=settings.CELERY_RESULT_BACKEND
)

celery_app.autodiscover_tasks(['app.services'])
