"""Celery application of the RabbitMQ-backed workers."""

from cdm.config import get_config
from cdm.workers.app_factory import CeleryAppFactory

celery_app = CeleryAppFactory(get_config().queue, get_config().scheduler).build(
    load_tasks=True
)
