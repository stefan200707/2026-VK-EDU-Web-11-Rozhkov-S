"""Настройки проекта AskPupkin."""
import os
import sys
from pathlib import Path

from celery.schedules import crontab
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

# Секреты, режим и доступ к БД берём из окружения: локально из файла .env.local (шаблон — .env.example),
# в docker-compose из .env.docker. Переменные, уже заданные в окружении (контейнер), не перезаписываются.
load_dotenv(BASE_DIR / '.env.local')

SECRET_KEY = os.environ.get('SECRET_KEY', 'django-insecure-dev-key-change-me')
DEBUG = os.environ.get('DEBUG', 'True').lower() in ('1', 'true', 'yes')
ALLOWED_HOSTS = os.environ.get('ALLOWED_HOSTS', '127.0.0.1,localhost,0.0.0.0').split(',')

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.postgres',   # полнотекстовый поиск PostgreSQL (SearchVector, SearchQuery)
    'core',
    'questions',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'application.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                # данные правой колонки (теги, лучшие пользователи) нужны на каждой странице
                'core.context_processors.sidebar',
            ],
        },
    },
]

WSGI_APPLICATION = 'application.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.environ.get('DB_NAME', 'askpupkin'),
        'USER': os.environ.get('DB_USER', 'askpupkin'),
        'PASSWORD': os.environ.get('DB_PASSWORD', ''),
        'HOST': os.environ.get('DB_HOST', 'localhost'),
        'PORT': os.environ.get('DB_PORT', '5433'),
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'ru'
TIME_ZONE = 'Europe/Moscow'
USE_I18N = True
USE_TZ = True

STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'static'   # сюда collectstatic собирает файлы

MEDIA_URL = '/uploads/'             # URL загрузок: nginx отдаёт /uploads/ из каталога media/
MEDIA_ROOT = BASE_DIR / 'media'     # загруженные пользователями файлы

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# куда login_required отправляет неавторизованного пользователя
LOGIN_URL = 'login'

# адрес сайта для ссылок в письмах (в письме нет request, из которого его можно взять)
SITE_URL = os.environ.get('SITE_URL', 'http://127.0.0.1:8000')

# Redis: кеш, брокер Celery и расписание Beat в разных базах, чтобы ключи не смешивались
REDIS_HOST = os.environ.get('REDIS_HOST', 'localhost')
REDIS_PORT = os.environ.get('REDIS_PORT', '6379')
REDIS_CACHE_DB = os.environ.get('REDIS_CACHE_DB', '0')
REDIS_BROKER_DB = os.environ.get('REDIS_BROKER_DB', '1')
REDIS_BEAT_DB = os.environ.get('REDIS_BEAT_DB', '2')

CACHES = {
    'default': {
        'BACKEND': 'django_redis.cache.RedisCache',
        'LOCATION': f'redis://{REDIS_HOST}:{REDIS_PORT}/{REDIS_CACHE_DB}',
        'OPTIONS': {
            'CLIENT_CLASS': 'django_redis.client.DefaultClient',
            # если Redis недоступен, cache.get() вернёт None и данные посчитаются из БД, сайт не упадёт
            'IGNORE_EXCEPTIONS': True,
        },
        'TIMEOUT': 60 * 10,
    }
}

CELERY_BROKER_URL = f'redis://{REDIS_HOST}:{REDIS_PORT}/{REDIS_BROKER_DB}'
CELERY_RESULT_BACKEND = f'redis://{REDIS_HOST}:{REDIS_PORT}/{REDIS_BEAT_DB}'
CELERY_TIMEZONE = TIME_ZONE

# redbeat хранит расписание в Redis, а не в файле celerybeat-schedule
CELERY_BEAT_SCHEDULER = 'redbeat.RedBeatScheduler'
CELERY_REDBEAT_REDIS_URL = f'redis://{REDIS_HOST}:{REDIS_PORT}/{REDIS_BEAT_DB}'

# пересчёт правой колонки раз в 5 минут; expires — чтобы после простоя воркера не копились одинаковые таски
CELERY_BEAT_SCHEDULE = {
    'refresh-popular-tags': {
        'task': 'core.tasks.refresh_popular_tags',
        'schedule': crontab(minute='*/5'),
        'options': {'expires': 60 * 4},
    },
    'refresh-best-members': {
        'task': 'core.tasks.refresh_best_members',
        'schedule': crontab(minute='*/5'),
        'options': {'expires': 60 * 4},
    },
}
SIDEBAR_CACHE_TIMEOUT = 60 * 15
# замок redbeat живёт 5 интервалов, поэтому после аварийной остановки новый beat ждёт 2,5 минуты, а не 25
CELERY_BEAT_MAX_LOOP_INTERVAL = 30

# Centrifugo: имена переменных те же, что читает сам Centrifugo, секреты задаются один раз в .env.docker
CENTRIFUGO_HMAC_SECRET = os.environ.get('CENTRIFUGO_CLIENT_TOKEN_HMAC_SECRET_KEY', '')
CENTRIFUGO_API_KEY = os.environ.get('CENTRIFUGO_HTTP_API_KEY', '')
# HTTP API для бэкенда; адреса без префикса CENTRIFUGO_, иначе Centrifugo ругается на незнакомые переменные
CENTRIFUGO_API_URL = os.environ.get('CENT_API_URL', 'http://localhost:8005/api')
# WebSocket для браузера, через проброшенный порт
CENTRIFUGO_WS_URL = os.environ.get('CENT_WS_URL', 'ws://127.0.0.1:8005/connection/websocket')
CENTRIFUGO_TOKEN_LIFETIME = 60 * 60   # connection-токен живёт час

# почта
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = os.environ.get('EMAIL_HOST', 'localhost')
EMAIL_PORT = int(os.environ.get('EMAIL_PORT', '1025'))
EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD', '')
EMAIL_USE_TLS = os.environ.get('EMAIL_USE_TLS', 'False').lower() in ('1', 'true', 'yes')
EMAIL_TIMEOUT = 10
DEFAULT_FROM_EMAIL = os.environ.get('DEFAULT_FROM_EMAIL', 'AskPupkin <noreply@askpupkin.local>')

# django-debug-toolbar только в режиме разработки (и не во время тестов)
TESTING = 'test' in sys.argv
if DEBUG and not TESTING:
    INSTALLED_APPS += ['debug_toolbar']
    MIDDLEWARE.insert(0, 'debug_toolbar.middleware.DebugToolbarMiddleware')
    INTERNAL_IPS = ['127.0.0.1']

# в тестах без Redis: кеш-заглушка, таски выполняются сразу в том же процессе
if TESTING:
    CACHES = {'default': {'BACKEND': 'django.core.cache.backends.dummy.DummyCache'}}
    CELERY_TASK_ALWAYS_EAGER = True
    CELERY_BROKER_URL = 'memory://'   # брокер в памяти: Redis для тестов не нужен
