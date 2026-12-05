# загружаем Celery вместе с Django, чтобы @shared_task в приложениях привязывались к нашему app
from .celery import app as celery_app

__all__ = ['celery_app']
