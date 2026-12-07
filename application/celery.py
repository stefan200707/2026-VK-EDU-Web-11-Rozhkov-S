"""Экземпляр Celery для проекта. Запуск: celery -A application worker -l INFO и celery -A application beat -l INFO."""
import os

from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'application.settings')

app = Celery('application')
# все настройки Celery берём из settings.py: переменные с префиксом CELERY_ (CELERY_BROKER_URL -> broker_url)
app.config_from_object('django.conf:settings', namespace='CELERY')
# ищем задачи в файлах tasks.py всех приложений из INSTALLED_APPS
app.autodiscover_tasks()
