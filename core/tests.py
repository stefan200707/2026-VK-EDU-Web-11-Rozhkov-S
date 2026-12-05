import io
import shutil
import tempfile

from datetime import timedelta

from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from questions.models import Answer, Question, Tag

from . import sidebar, tasks
from .models import Profile

MEDIA_ROOT = tempfile.mkdtemp()


def make_png(name='avatar.png'):
    buffer = io.BytesIO()
    Image.new('RGB', (10, 10), 'red').save(buffer, 'PNG')
    return SimpleUploadedFile(name, buffer.getvalue(), content_type='image/png')


class LoginTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user('pupkin', 'pupkin@example.com', 'Strong-pass-123')
        Profile.objects.create(user=cls.user, nickname='V. Pupkin')

    def test_login_redirects_to_next(self):
        response = self.client.post(reverse('login') + '?next=/hot/', {'username': 'pupkin', 'password': 'Strong-pass-123'})
        self.assertRedirects(response, '/hot/')

    def test_external_next_is_ignored(self):
        response = self.client.post(reverse('login'), {'username': 'pupkin', 'password': 'Strong-pass-123',
                                                       'next': 'https://evil.com/'})
        self.assertRedirects(response, reverse('index'))

    def test_wrong_password_shows_error_and_keeps_login(self):
        response = self.client.post(reverse('login'), {'username': 'pupkin', 'password': 'wrong'})
        self.assertContains(response, 'Неверный логин или пароль')
        self.assertContains(response, 'value="pupkin"')
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_logout_stays_on_page(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse('logout'), {'next': '/hot/?page=2'})
        self.assertRedirects(response, '/hot/?page=2')
        self.assertNotIn('_auth_user_id', self.client.session)
        self.assertEqual(self.client.get(reverse('logout')).status_code, 405)


class SignupTests(TestCase):
    data = {'username': 'newbie', 'email': 'newbie@example.com', 'nickname': 'Newbie',
            'password': 'Strong-pass-123', 'password2': 'Strong-pass-123'}

    def test_signup_creates_user_with_profile(self):
        response = self.client.post(reverse('signup'), self.data)
        self.assertRedirects(response, reverse('index'))
        user = User.objects.get(username='newbie')
        self.assertEqual(user.profile.nickname, 'Newbie')
        self.assertTrue(user.check_password('Strong-pass-123'))
        self.assertEqual(int(self.client.session['_auth_user_id']), user.id)

    def test_weak_password_shows_validator_errors(self):
        response = self.client.post(reverse('signup'), {**self.data, 'password': '123', 'password2': '123'})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['form'].has_error('password'))
        self.assertContains(response, 'value="newbie@example.com"')
        self.assertFalse(User.objects.filter(username='newbie').exists())

    def test_passwords_must_match(self):
        response = self.client.post(reverse('signup'), {**self.data, 'password2': 'Other-pass-123'})
        self.assertTrue(response.context['form'].has_error('password2'))


@override_settings(MEDIA_ROOT=MEDIA_ROOT)
class ProfileTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_ROOT, ignore_errors=True)

    def setUp(self):
        self.user = User.objects.create_user('pupkin', 'pupkin@example.com', 'Strong-pass-123')
        Profile.objects.create(user=self.user, nickname='V. Pupkin')

    def test_profile_requires_login(self):
        response = self.client.get(reverse('profile'))
        self.assertRedirects(response, reverse('login') + '?next=' + reverse('profile'), fetch_redirect_response=False)

    def test_profile_form_is_prefilled(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('profile'))
        self.assertContains(response, 'value="pupkin@example.com"')
        self.assertContains(response, 'value="V. Pupkin"')

    def test_upload_avatar(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse('profile'), {'email': 'new@example.com', 'nickname': 'Pupkin',
                                                         'avatar': make_png()})
        self.assertRedirects(response, reverse('profile'))
        profile = Profile.objects.get(user=self.user)
        self.assertEqual(profile.user.email, 'new@example.com')
        self.assertRegex(profile.avatar.name, r'^avatars/[0-9a-f]{32}\.png$')

    def test_bad_avatar_shows_error(self):
        self.client.force_login(self.user)
        files = {
            'text': SimpleUploadedFile('avatar.txt', b'hello', content_type='text/plain'),
            'big': SimpleUploadedFile('avatar.png', make_png().read() + b'0' * 3 * 1024 * 1024, content_type='image/png'),
        }
        for name, file in files.items():
            with self.subTest(file=name):
                response = self.client.post(reverse('profile'), {'email': 'pupkin@example.com', 'nickname': 'Pupkin',
                                                                 'avatar': file})
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.context['form'].has_error('avatar'))
                self.assertContains(response, 'value="Pupkin"')


@override_settings(CACHES={'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'}})
class SidebarCacheTests(TestCase):
    """Правая колонка: кеш, при промахе — БД; таски пересчитывают кеш."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user('pupkin', 'pupkin@example.com', 'password')
        Profile.objects.create(user=cls.user, nickname='V. Pupkin')
        fresh = Tag.objects.create(name='fresh')
        old = Tag.objects.create(name='old')
        for i in range(2):
            Question.objects.create(title=f'Fresh {i}', text='Text', author=cls.user).tags.add(fresh)
        for i in range(3):   # старых вопросов больше, но они старше 3 месяцев
            Question.objects.create(title=f'Old {i}', text='Text', author=cls.user,
                                    created_at=timezone.now() - timedelta(days=100)).tags.add(old)
        question = Question.objects.create(title='Q', text='Text', author=cls.user)
        Answer.objects.create(question=question, author=cls.user, text='Answer', rating=5)

    def setUp(self):
        cache.clear()

    def test_popular_tags_for_three_months(self):
        self.assertEqual(sidebar.get_popular_tags(), [{'name': 'fresh', 'questions_count': 2}])

    def test_cache_and_fallback(self):
        self.assertIsNone(cache.get(sidebar.POPULAR_TAGS_KEY))
        self.assertContains(self.client.get(reverse('index')), 'V. Pupkin')    # кеша нет — посчитали из БД
        self.assertEqual(cache.get(sidebar.BEST_MEMBERS_KEY), [{'id': self.user.id, 'name': 'V. Pupkin'}])
        self.assertIsNotNone(cache.get(sidebar.POPULAR_TAGS_KEY))
        with self.assertNumQueries(0):   # теперь берём из кеша, в БД не ходим
            sidebar.get_popular_tags()
            sidebar.get_best_members()
        cache.set(sidebar.POPULAR_TAGS_KEY, [{'name': 'from-cache', 'questions_count': 1}])
        self.assertContains(self.client.get(reverse('index')), 'from-cache')

    def test_tasks_refresh_cache(self):
        cache.set(sidebar.POPULAR_TAGS_KEY, [])
        cache.set(sidebar.BEST_MEMBERS_KEY, [])
        self.assertEqual(tasks.refresh_popular_tags.delay().get(), 1)   # в тестах таски выполняются сразу
        self.assertEqual(tasks.refresh_best_members.delay().get(), 1)
        self.assertEqual(cache.get(sidebar.POPULAR_TAGS_KEY), [{'name': 'fresh', 'questions_count': 2}])
        self.assertEqual(cache.get(sidebar.BEST_MEMBERS_KEY), [{'id': self.user.id, 'name': 'V. Pupkin'}])


class BestMembersAndTagsTests(TestCase):
    def make_user(self, name):
        user = User.objects.create_user(name, f'{name}@example.com', 'password')
        Profile.objects.create(user=user, nickname=name.capitalize())
        return user

    def test_best_merges_questions_and_answers_without_repeats(self):
        both, answerer, asker, old = (self.make_user(name) for name in ('both', 'answerer', 'asker', 'old'))
        question = Question.objects.create(title='Q1', text='Text', author=both, rating=5)
        Answer.objects.create(question=question, author=both, text='A1', rating=3)   # второй раз тот же автор
        Answer.objects.create(question=question, author=answerer, text='A2', rating=7)
        Question.objects.create(title='Q2', text='Text', author=asker, rating=1)
        # самый высокий рейтинг, но старше недели — не попадает
        Question.objects.create(title='Q3', text='Text', author=old, rating=100,
                                created_at=timezone.now() - timedelta(days=8))
        best = Profile.objects.best()
        self.assertEqual([profile.user.username for profile in best], ['answerer', 'both', 'asker'])

    def test_best_limit(self):
        for i in range(12):
            Question.objects.create(title=f'Q{i}', text='Text', author=self.make_user(f'user{i}'), rating=i)
        best = Profile.objects.best()
        self.assertEqual(len(best), 10)
        self.assertEqual(best[0].user.username, 'user11')

    def test_popular_tags_limit(self):
        user = self.make_user('pupkin')
        for i in range(12):
            tag = Tag.objects.create(name=f'tag{i:02}')
            for j in range(i + 1):   # у tag11 — 12 вопросов, у tag00 — 1
                Question.objects.create(title=f'Q{i}-{j}', text='Text', author=user).tags.add(tag)
        names = [tag.name for tag in Tag.objects.popular()]
        self.assertEqual(len(names), 10)
        self.assertEqual(names[0], 'tag11')
        self.assertNotIn('tag00', names)
        self.assertNotIn('tag01', names)
