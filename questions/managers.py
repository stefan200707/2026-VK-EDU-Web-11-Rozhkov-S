import re
from datetime import timedelta

from django.contrib.postgres.search import SearchQuery, SearchRank
from django.db import models
from django.utils import timezone

SEARCH_MIN_WORD_LENGTH = 2


def mark_votes(items, likes, field, user):
    """Проставляет item.user_vote (1, -1 или 0) — оценку текущего пользователя, одним запросом на страницу."""
    votes = {}
    if user.is_authenticated and items:
        votes = dict(likes.filter(user=user, **{f'{field}__in': items}).values_list(f'{field}_id', 'value'))
    for item in items:
        item.user_vote = votes.get(item.id, 0)
    return items


def best_author_ids(manager, since, limit):
    """(id автора, рейтинг его лучшего вопроса/ответа) за период, по убыванию рейтинга.
    GROUP BY с Max, чтобы PostgreSQL не шёл по индексу rating через всю таблицу."""
    return (manager.filter(created_at__gte=since).values('author_id')
            .annotate(best_rating=models.Max('rating')).order_by('-best_rating')
            .values_list('author_id', 'best_rating')[:limit])


def search_query(text):
    """tsquery из введённых слов или None; последнее слово ищется префиксом: «learn pyth» -> learn & pyth:*"""
    words = [word for word in re.findall(r'\w+', text) if len(word) >= SEARCH_MIN_WORD_LENGTH][:10]
    if not words:
        return None
    words[-1] += ':*'
    return SearchQuery(' & '.join(words), search_type='raw', config='russian')


class QuestionManager(models.Manager):
    def get_queryset(self):
        # колонка search_vector нужна только в WHERE при поиске; читать её в каждом SELECT незачем
        return super().get_queryset().defer('search_vector')

    def mark_votes(self, questions, user):
        from .models import QuestionLike
        return mark_votes(questions, QuestionLike.objects, 'question', user)

    def with_relations(self):
        # автор с профилем — одним JOIN, теги — одним отдельным запросом на всю страницу
        return self.select_related('author__profile').prefetch_related('tags')

    def new(self):
        return self.with_relations().order_by('-created_at', '-id')

    def best(self):
        return self.with_relations().order_by('-rating', '-id')

    def by_tag(self, tag):
        return self.new().filter(tags=tag)

    def best_author_ids(self, since, limit):
        return best_author_ids(self, since, limit)

    def search(self, text):
        """Полнотекстовый поиск для страницы результатов: по релевантности (ts_rank, заголовок весит больше текста)."""
        query = search_query(text)
        if query is None:
            return self.none()
        return (self.filter(search_vector=query)
                .annotate(rank=SearchRank(models.F('search_vector'), query))
                .order_by('-rank', '-id'))

    def suggest(self, text):
        """Подсказки по мере ввода: самые новые подходящие вопросы, без подсчёта ранга."""
        query = search_query(text)
        if query is None:
            return self.none()
        return self.filter(search_vector=query).order_by('-id')


class AnswerManager(models.Manager):
    def mark_votes(self, answers, user):
        from .models import AnswerLike
        return mark_votes(answers, AnswerLike.objects, 'answer', user)

    def for_question(self, question):
        # новые ответы сверху: новый ответ всегда попадает на первую страницу,
        # туда же его вставляет без перезагрузки realtime.js
        return self.filter(question=question).select_related('author__profile').order_by('-created_at', '-id')

    def best_author_ids(self, since, limit):
        return best_author_ids(self, since, limit)


class TagManager(models.Manager):
    def popular(self, limit=10, days=90):
        """Теги с наибольшим числом вопросов за последние days дней (3 месяца)."""
        since = timezone.now() - timedelta(days=days)
        return (self.filter(questions__created_at__gte=since)
                .annotate(questions_count=models.Count('questions'))
                .order_by('-questions_count', 'name')[:limit])
