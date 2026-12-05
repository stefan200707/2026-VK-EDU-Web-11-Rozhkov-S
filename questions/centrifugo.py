"""Centrifugo: токен подключения для браузера, имя канала вопроса и публикация в канал."""
import time

import cent
import jwt
from django.conf import settings


def question_channel(question_id):
    # всё, что до двоеточия, — namespace; namespace "question" описан в centrifugo/config.json
    return f'question:{question_id}'


def connection_token(user):
    """JWT для подключения к Centrifugo (у анонима sub пустой); без секрета — пустая строка."""
    if not settings.CENTRIFUGO_HMAC_SECRET:
        return ''
    payload = {
        'sub': str(user.id) if user.is_authenticated else '',
        'exp': int(time.time()) + settings.CENTRIFUGO_TOKEN_LIFETIME,
    }
    return jwt.encode(payload, settings.CENTRIFUGO_HMAC_SECRET, algorithm='HS256')


def publish(channel, data, idempotency_key=''):
    """Отправляет data подписчикам channel через HTTP API Centrifugo; idempotency_key защищает от повторов."""
    with cent.Client(settings.CENTRIFUGO_API_URL, api_key=settings.CENTRIFUGO_API_KEY, request_timeout=5) as client:
        client.publish(channel=channel, data=data, idempotency_key=idempotency_key)
