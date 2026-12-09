import os

from celery import Celery

BROKER = os.getenv("CELERY_BROKER", "amqp://guest:guest@rabbitmq:5672//")
BACKEND = os.getenv("CELERY_BACKEND", "redis://redis:6379/0")

celery_app = Celery(
    "documind",
    broker=BROKER,
    backend=BACKEND,
    include=["app.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)