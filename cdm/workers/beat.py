"""Celery application of the Beat scheduler, which never loads task code."""

from cdm.config import get_config
from cdm.workers.app_factory import CeleryAppFactory

beat_app = CeleryAppFactory(get_config().queue, get_config().scheduler).build(
    load_tasks=False
)
