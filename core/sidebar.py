"""Данные правой колонки из кеша: обновляют их таски из core/tasks.py, при промахе считаем из БД."""
from django.conf import settings
from django.core.cache import cache

from questions.models import Tag

from .models import Profile

POPULAR_TAGS_KEY = 'sidebar:popular_tags'
BEST_MEMBERS_KEY = 'sidebar:best_members'


def update_popular_tags():
    tags = [{'name': tag.name, 'questions_count': tag.questions_count} for tag in Tag.objects.popular()]
    cache.set(POPULAR_TAGS_KEY, tags, settings.SIDEBAR_CACHE_TIMEOUT)
    return tags


def update_best_members():
    members = [{'id': profile.user_id, 'name': str(profile)} for profile in Profile.objects.best()]
    cache.set(BEST_MEMBERS_KEY, members, settings.SIDEBAR_CACHE_TIMEOUT)
    return members


def get_popular_tags():
    tags = cache.get(POPULAR_TAGS_KEY)
    if tags is None:   # именно None: пустой список [] — тоже ответ из кеша
        tags = update_popular_tags()
    return tags


def get_best_members():
    members = cache.get(BEST_MEMBERS_KEY)
    if members is None:
        members = update_best_members()
    return members
