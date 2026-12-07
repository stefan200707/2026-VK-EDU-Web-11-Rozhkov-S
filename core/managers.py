from datetime import timedelta

from django.db import models
from django.utils import timezone


class ProfileManager(models.Manager):
    def best(self, limit=10, days=7):
        """Авторы самых популярных вопросов и ответов за последние days дней."""
        from questions.models import Answer, Question

        since = timezone.now() - timedelta(days=days)
        # пары (id автора, рейтинг его лучшего поста): до limit из вопросов и до limit из ответов
        rows = list(Question.objects.best_author_ids(since, limit)) + list(Answer.objects.best_author_ids(since, limit))
        rows.sort(key=lambda row: row[1], reverse=True)

        # один и тот же человек может быть в обоих списках — берём его один раз, с лучшим рейтингом
        author_ids = []
        seen = set()
        for author_id, rating in rows:
            if author_id not in seen:
                seen.add(author_id)
                author_ids.append(author_id)
        author_ids = author_ids[:limit]

        # профили одним запросом, затем выстраиваем в порядке рейтинга
        profiles = {profile.user_id: profile
                    for profile in self.select_related('user').filter(user_id__in=author_ids)}
        return [profiles[author_id] for author_id in author_ids if author_id in profiles]
