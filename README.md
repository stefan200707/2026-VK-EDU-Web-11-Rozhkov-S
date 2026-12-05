# AskPupkin

Учебный проект по курсу «Веб-технологии» (VK Education): сайт вопросов и ответов, клон Stack Overflow.

- **Автор:** Стефан Рожков, группа WEB-11
- **Преподаватель:** Салохиддин Рахмонкулов ([@Infinity10K](https://github.com/Infinity10K))
- **Ментор:** Егор Яковлев ([@klef99](https://github.com/klef99))
- **ДЗ 1:** статическая вёрстка на HTML, CSS и Bootstrap 5.3 (папка `public/`)
- **ДЗ 2:** Django-проект с данными-заглушками, шаблонами, маршрутами и пагинацией
- **ДЗ 3:** модели и PostgreSQL, админка, наполнение базы командой `fill_db`, страницы на данных из БД
- **ДЗ 4:** вход, регистрация, профиль с аватаркой, формы вопроса и ответа, лайки и правильный ответ через AJAX
- **ДЗ 5:** Redis (кеш), Celery и Celery Beat, кеширование правой колонки, новые ответы в реальном времени через Centrifugo, письма через MailDev, полнотекстовый поиск PostgreSQL с подсказками
- **ДЗ 6:** gunicorn с конфигом, простое WSGI-приложение без Django, nginx (статика, `/uploads/`, gzip, upstream, `proxy_cache`), замеры `ab` (папка `benchmarks/`)

## ДЗ 1: как открыть вёрстку

Сервер не нужен. Откройте в браузере `public/index.html` двойным кликом. Bootstrap, стили и картинки лежат локально в `public/static/`.

| Файл | Страница |
|---|---|
| `public/base.html` | общий каркас: шапка, колонка контента, правая колонка, подвал |
| `public/index.html` | главная: новые вопросы, пагинатор |
| `public/hot.html` | лучшие вопросы |
| `public/tag.html` | вопросы по тегу |
| `public/question.html` | вопрос, ответы, форма ответа |
| `public/ask.html` | создание вопроса |
| `public/login.html` | вход |
| `public/signup.html` | регистрация |
| `public/profile.html` | настройки профиля |

## ДЗ 2: запуск Django

### Локально (venv + requirements)

```bash
python3 -m venv .venv             # или: uv venv --python 3.12 .venv
source .venv/bin/activate         # Windows: .venv\Scripts\activate
pip install -r requirements.txt   # или: uv pip install -r requirements.txt
cp .env.example .env              # необязательно: без .env тоже работает (режим разработки)
python manage.py migrate          # создаёт db.sqlite3 (нужен встроенным admin и auth)
python manage.py runserver
```

Сайт откроется на http://127.0.0.1:8000/. Данные страниц в ДЗ 2 берутся из заглушек, своих моделей пока нет.

Ошибки в формах показаны намеренно: это «рыба», формы пока ничего не проверяют.

### Через Docker Compose

```bash
docker compose up --build
```

Сайт: http://localhost/ (через nginx, ДЗ 6). Код проекта и папка `media/` подключены как volume.

### Тесты

```bash
python manage.py test
```

## ДЗ 3: база данных PostgreSQL

Схема базы: `schema.png`.

Настройки берутся из переменных окружения: локально из `.env.local`, в Docker Compose из `.env.docker`. Оба файла не попадают в git, шаблон со всеми переменными — `.env.example`.

### Локально (база в Docker, Django в venv)

```bash
cp .env.example .env.local          # DB_HOST=localhost, DB_PORT=5433, свой пароль
cp .env.example .env.docker         # DB_HOST=db, DB_PORT=5432, тот же пароль в DB_PASSWORD и POSTGRES_PASSWORD
docker compose up -d db             # PostgreSQL 16 на порту 5433, данные в volume pgdata
pip install -r requirements.txt
python manage.py migrate
python manage.py fill_db 10000      # пользователи 10 000, вопросы 100 000, ответы 1 000 000, теги 10 000, оценки 2 000 000
python manage.py createsuperuser    # вход в админку /admin/
python manage.py runserver
```

`fill_db [ratio]` добавляет ratio пользователей и тегов, ratio * 10 вопросов, ratio * 100 ответов и ratio * 200 оценок. При ratio = 10000 команда работает несколько минут.

При `DEBUG=True` подключается django-debug-toolbar (панель справа на странице).

### Всё в Docker Compose

```bash
docker compose up --build
docker compose exec web python manage.py migrate
docker compose exec web python manage.py fill_db 100
```

## ДЗ 4: авторизация, формы и AJAX

Запуск тот же, что в ДЗ 3, плюс `python manage.py migrate` (новая миграция для имён файлов аватарок).

- `/login/` — вход, поддерживает `?next=` (только адреса нашего сайта), ошибки и введённый логин сохраняются.
- `/signup/` — регистрация: логин, email, ник, пароль с проверкой по `AUTH_PASSWORD_VALIDATORS`, аватарка; создаётся `Profile`, после — вход и главная.
- `/logout/` — выход POST-запросом из шапки, пользователь остаётся на текущей странице.
- `/profile/` — email, ник и аватарка, только для вошедших (`login_required`, `LOGIN_URL = 'login'`).
- `/ask/` и форма ответа на `/question/<id>/` — `ModelForm`, не больше 3 тегов; после ответа переход на его страницу с якорем `#answer-<id>`.
- Аватарки сохраняются в `media/avatars/` под случайным именем (uuid), допустимы jpg, jpeg, png, gif и webp до 2 МБ; без аватарки показывается картинка по умолчанию.
- AJAX (`questions/static/questions/js/votes.js`, `fetch` с заголовком `X-CSRFToken`): лайк/дизлайк вопроса и ответа, отметка правильного ответа (только автор вопроса, правильный ответ один). Повторная та же оценка — ошибка, уже поставленная кнопка отключена. Ответы в JSON, ошибки: 400, 401, 403, 404, 405.
- Неавторизованному лайки, «ASK!» и форма ответа недоступны, подсказка в `title`.

## ДЗ 5: Redis, Celery, Centrifugo, почта, поиск

### Запуск

```bash
cp .env.example .env.docker   # если ещё нет
docker compose up --build
docker compose exec web python manage.py migrate     # миграция поиска: колонка search_vector и GIN-индекс
```

Значения в `.env.docker` для docker:

- `REDIS_HOST=redis`
- `CENT_API_URL=http://centrifugo:8000/api`
- `EMAIL_HOST=maildev`
- свои секреты `CENTRIFUGO_*`, сгенерировать: `python -c "import secrets; print(secrets.token_urlsafe(32))"`

Для Django в venv (`.env.local`) адреса другие: `REDIS_HOST=localhost`, `CENT_API_URL=http://localhost:8005/api`, `EMAIL_HOST=localhost`; секреты `CENTRIFUGO_*` те же, что в `.env.docker`. Воркер локально: `celery -A application worker -l INFO`, beat: `celery -A application beat -l INFO`.

### Сервисы docker-compose

| Сервис | Образ / команда | Порт на хосте | Зачем |
|---|---|---|---|
| `db` | `postgres:16` | 5433 | база |
| `redis` | `redis:7.4` | 6379 | DB 0 — кеш Django, DB 1 — брокер Celery, DB 2 — расписание redbeat и результаты тасок |
| `web` | `gunicorn -c gunicorn.conf.py` (перед ним `collectstatic`) | 8000 | Django под gunicorn, напрямую, мимо nginx |
| `nginx` | `nginx:1.27`, конфиг `nginx/askpupkin.conf` | 80 | **сайт: http://localhost/**, статика, `/uploads/`, кеш страниц |
| `wsgi-demo` | `gunicorn simple_wsgi --bind 0.0.0.0:8081` | 8081 | простое WSGI-приложение без Django (ДЗ 6) |
| `celery` | `celery -A application worker -l INFO` | — | выполняет таски |
| `celerybeat` | `celery -A application beat -l INFO` (`redbeat.RedBeatScheduler`) | — | по расписанию ставит таски в очередь |
| `centrifugo` | `centrifugo/centrifugo:v6.10.4`, конфиг `centrifugo/config.json` | 8005 | WebSocket для браузера, HTTP API для бэкенда, админка http://127.0.0.1:8005/ |
| `maildev` | `maildev/maildev:3.0.0` | 1025 (SMTP), 1080 (веб) | письма для разработки: http://127.0.0.1:1080/ |

Все порты опубликованы только на `127.0.0.1`, из локальной сети сервисы недоступны. Адреса и секреты берутся из переменных окружения (шаблон — `.env.example`); `centrifugo` читает те же `CENTRIFUGO_*`, поэтому в `config.json` секретов нет.

### Что сделано и где

- **Celery:** `application/celery.py`, настройки `CELERY_*` в `settings.py`. Таски в `core/tasks.py` и `questions/tasks.py`.
- **Кеш правой колонки:** `core/sidebar.py`: 10 популярных тегов за 90 дней и лучшие пользователи за 7 дней. Таски `refresh_popular_tags` и `refresh_best_members` каждые 5 минут (`expires` 4 минуты) кладут данные в кеш на 15 минут. Если ключа нет, данные считаются из БД; если Redis недоступен, сайт работает на БД (`IGNORE_EXCEPTIONS`).
- **Centrifugo:** namespace `question`, канал `question:<id>`, subscription-токен не нужен. Connection-токен (JWT, HS256) Django отдаёт в странице вопроса и по `/centrifugo/token/`. После коммита ответа таска `publish_new_answer` публикует `{id, question_id, author, card_url}` через `cent`, на странице его ловит `questions/static/questions/js/realtime.js` (centrifuge-js 5.8 с unpkg):
  - ответов не было — убирает надпись «Пока нет ни одного ответа» и показывает ответ;
  - открыта первая страница — вставляет карточку ответа сверху без перезагрузки (HTML карточки отдаёт `/answer/<id>/card/` тем же шаблоном);
  - открыта не первая страница — показывает alert «Новый ответ от …» со ссылкой, в список не вставляет.
  Ответы теперь идут от новых к старым. Без `CENTRIFUGO_CLIENT_TOKEN_HMAC_SECRET_KEY` страница работает без real-time, `/centrifugo/token/` отвечает 503.
- **Почта:** таска `send_new_answer_email` шлёт автору вопроса письмо со ссылкой (на свой вопрос не шлёт). SMTP — `EMAIL_*` в `settings.py`.
- **Поиск:** колонка `search_vector` (заголовок с весом A, текст с весом B, конфигурация `russian`) и GIN-индекс `question_search_idx`. Берутся слова от 2 букв, последнее ищется префиксом (`learn pyth` → `learn & pyth:*`). `/search/?q=` — первые 20 по `ts_rank`; подсказки `/search/suggest/?q=` из `search.js` — по новизне, от 3 символов, через 300 мс после ввода.

### Как проверить

```bash
# 1. Redis: три базы
docker compose exec redis redis-cli -n 0 --scan    # кеш: :1:sidebar:popular_tags, :1:sidebar:best_members
docker compose exec redis redis-cli -n 1 --scan    # брокер: _kombu.*
docker compose exec redis redis-cli -n 2 --scan    # redbeat: redbeat:refresh-popular-tags, redbeat::lock ...

# 2. Кеш и fallback: удалить ключ — страница всё равно с тегами, ключ появился снова
docker compose exec redis redis-cli -n 0 del :1:sidebar:popular_tags
curl -s http://127.0.0.1:8000/ > /dev/null
docker compose exec redis redis-cli -n 0 ttl :1:sidebar:popular_tags

# 3. Beat и worker: каждые 5 минут
docker compose logs -f celerybeat    # Scheduler: Sending due task refresh-popular-tags ...
docker compose logs -f celery        # Task core.tasks.refresh_popular_tags[...] succeeded in ...: 10
docker compose exec celery celery -A application call core.tasks.refresh_popular_tags   # запустить сразу
```

4. Real-time: открыть один вопрос в двух окнах (одно можно без входа), в одном ответить — во втором ответ появится без перезагрузки; на `?page=2` вместо вставки появится alert. В логе воркера — `questions.tasks.publish_new_answer ... succeeded`, в админке Centrifugo (http://127.0.0.1:8005/, пароль `CENTRIFUGO_ADMIN_PASSWORD`) видны подключения.
5. Почта: ответить на чужой вопрос (у автора должен быть email) — письмо появится на http://127.0.0.1:1080/ (или `curl http://127.0.0.1:1080/api/email`).
6. Поиск: начать печатать в строке поиска в шапке. План запроса:

```bash
docker compose exec web python manage.py shell -c "from questions.models import Question; print(Question.objects.search('history mill').explain(analyze=True))"
# Bitmap Index Scan on question_search_idx
```

## ДЗ 6: gunicorn и nginx

### Запуск

```bash
docker compose up -d --build     # web сам делает collectstatic, потом запускает gunicorn
```

Сайт открывается через nginx: **http://localhost/** (порт 80). Значения в `.env.docker`:

- `DEBUG=False` (статику и `/uploads/` отдаёт nginx)
- `ALLOWED_HOSTS=localhost,127.0.0.1`
- `SITE_URL=http://localhost` (ссылки в письмах ведут через nginx)

Порт 8000 — gunicorn напрямую, без статики (для замеров). Если сразу после запуска nginx отвечает 502, подождать несколько секунд или `docker compose restart nginx`.

Для разработки — `python manage.py runserver` в venv с `DEBUG=True` (`.env.local`), остальные сервисы: `docker compose up -d db redis centrifugo maildev`. WebSocket Centrifugo браузер открывает напрямую на порт 8005; в `allowed_origins` в `centrifugo/config.json` добавлены `http://localhost` и `http://127.0.0.1`.

### Что чему соответствует

| В задании | В проекте |
|---|---|
| `askme_pupkin.wsgi` | `application.wsgi` |
| `ask_pupkin/static` | `static/` (`STATIC_ROOT`, туда `collectstatic` собирает файлы; в контейнере `/app/static`) |
| `ask_pupkin/uploads` | `media/` (`MEDIA_ROOT`, в контейнере `/app/media`); адрес в `MEDIA_URL = '/uploads/'`, поэтому `/uploads/avatars/x.png` nginx берёт из `media/avatars/x.png` |
| gunicorn, 2 воркера | `gunicorn.conf.py` (`wsgi_app = 'application.wsgi'`, `workers = 2`); запуск `gunicorn -c gunicorn.conf.py` |
| WSGI-скрипт на `localhost:8081` | `simple_wsgi.py`, сервис `wsgi-demo` |
| конфиг nginx (до 50 строк) | `nginx/askpupkin.conf` (37 строк) |
| замеры `ab` | `benchmarks/` |

`sample.html` лежит в `core/static/`, `collectstatic` копирует его в `static/`, nginx отдаёт как `http://localhost/sample.html`.

### nginx: кеш и заголовки

- `/static/` и файлы с расширением отдаются с `Cache-Control: public, max-age=86400` (сутки), `/uploads/` — на 30 дней.
- `proxy_cache` хранит успешные ответы 1 минуту, статус виден в заголовке `X-Cache-Status`.
- При cookie `sessionid` (вошедший пользователь) кеш обходится: `proxy_cache_bypass` и `proxy_no_cache`.
- `proxy_set_header Host $http_host` передаёт Django исходный хост, поэтому CSRF работает без `CSRF_TRUSTED_ORIGINS`.
- URL с точкой без завершающего слэша (например `/tag/node.js`) попадает в location для файлов и даёт 404; адреса сайта заканчиваются на `/`.

### Как проверить

```bash
# 1. gunicorn и два воркера
docker compose logs web | grep -E "Booting worker|Listening"

# 2. WSGI-скрипт без Django: GET и POST параметры
curl 'localhost:8081/?a=1&b=2' -d 'c=3'
curl 'localhost:8081/?a=' -d '{"j": 1}' -H 'Content-Type: application/json'   # не форма: тело показано как есть

# 3. nginx: статика, заголовки кеширования браузера и gzip
curl -sI -H 'Accept-Encoding: gzip' localhost/sample.html        # Cache-Control, Content-Encoding: gzip
curl -sI localhost/static/core/css/style.css
curl -sI localhost/uploads/avatars/<файл из media/avatars>        # 200; /uploads/ приоритетнее статики

# 4. проксирование на gunicorn и proxy_cache: первый MISS, потом HIT
curl -s -o /dev/null -D - localhost/ | grep -i x-cache
curl -s -o /dev/null -D - localhost/ | grep -i x-cache
curl -s -o /dev/null -D - -b sessionid=x localhost/ | grep -i x-cache      # BYPASS: так выглядит запрос вошедшего
docker compose logs web --tail 3                                   # на HIT запрос до gunicorn не дошёл
```

### Замеры производительности

`benchmarks/README.md`: таблица, ответы на вопросы задания, команды. Сырой вывод всех прогонов `ab` лежит рядом в `*.txt`. `core/static/bench.html` — сохранённая главная страница, нужна только для замеров.

## Страницы и маршруты

| URL | Имя маршрута | Страница |
|---|---|---|
| `/` | `index` | новые вопросы |
| `/hot/` | `hot` | лучшие вопросы |
| `/tag/<тег>/` | `tag` | вопросы по тегу |
| `/question/<id>/` | `question` | вопрос и ответы |
| `/ask/` | `ask` | создание вопроса |
| `/login/` | `login` | вход |
| `/signup/` | `signup` | регистрация |
| `/logout/` | `logout` | выход (POST) |
| `/profile/` | `profile` | редактирование профиля |
| `/search/?q=` | `search` | результаты поиска |
| `/search/suggest/?q=` | `search_suggest` | подсказки поиска (JSON) |
| `/answer/<id>/card/` | `answer_card` | HTML карточки ответа (для вставки без перезагрузки) |
| `/centrifugo/token/` | `centrifugo_token` | новый connection-токен Centrifugo (JSON) |

Пагинация: `?page=N`, по 10 вопросов на странице, по 5 ответов (ответы от новых к старым). Неверный номер (`abc`, `0`, `-1`, `99999`) заменяется первой страницей. Несуществующий вопрос или тег даёт 404.

## Структура

```
application/   настройки, корневой urls.py, celery.py
centrifugo/    config.json для сервиса centrifugo (без секретов)
core/          вход, регистрация, профиль; base.html и общие include; кеш правой колонки (sidebar.py, tasks.py)
questions/     списки вопросов, вопрос, ask, поиск; Centrifugo (centrifugo.py) и таски (tasks.py); static/questions
public/        статическая вёрстка (ДЗ 1)
static/        сюда collectstatic собирает статику (отдаёт nginx)
media/         загруженные пользователями файлы (отдаются как /uploads/)
nginx/         конфиг nginx
benchmarks/    замеры ab и скрипт static_wsgi.py
gunicorn.conf.py  конфиг gunicorn
simple_wsgi.py    простое WSGI-приложение без Django
```
