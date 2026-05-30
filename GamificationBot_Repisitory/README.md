# Telegram-бот для гейміфікації вивчення освітніх дисциплін

Кваліфікаційна робота бакалавра. Спеціальність 121 «Інженерія програмного
забезпечення».

## Стек

- Python 3.12, **aiogram 3.x** (Telegram Bot API)
- **PostgreSQL 16** + SQLAlchemy 2.0 (async) + Alembic
- **Redis** (FSM-storage + кеш лідерборду)
- **Docker** + Docker Compose (4 контейнери: bot, worker, postgres, redis)
- APScheduler (щоденні квести, нагадування)
- pytest + GitHub Actions CI

## Структура проєкту

```
Code/
├── bot/
│   ├── core/            # config, db, redis, logging
│   ├── models/          # 12 SQLAlchemy моделей
│   ├── repositories/    # шар доступу до даних
│   ├── services/        # бізнес-логіка (gamification, quiz, leaderboard, quest, user)
│   ├── handlers/        # 7 роутерів aiogram (start, quiz, profile, leaderboard, quests, settings, admin)
│   ├── middlewares/     # logging, throttling, dependency injection
│   ├── states/          # FSM-стани
│   ├── keyboards/       # клавіатури
│   ├── locales/         # uk.ftl, en.ftl
│   ├── utils/           # форматери, i18n
│   ├── main.py          # точка входу бота
│   └── worker.py        # планувальник
├── alembic/             # міграції
├── seeds/               # початкові дані (3 дисципліни, 24 бейджі)
├── tests/               # unit + integration тести
├── .github/workflows/   # CI
├── docker-compose.yml
├── Dockerfile
├── alembic.ini
├── pyproject.toml
├── requirements.txt
└── .env.example
```

## Швидкий старт (Docker, рекомендовано)

1. Скопіюйте `.env.example` → `.env` і заповніть `BOT_TOKEN`,
   паролі та `APP_ADMIN_IDS`:

   ```cmd
   copy .env.example .env
   notepad .env
   ```

2. Підніміть інфраструктуру:

   ```cmd
   docker compose up -d postgres redis
   ```

3. Застосуйте міграції і заповніть seed-дані (одноразово):

   ```cmd
   docker compose run --rm bot alembic upgrade head
   docker compose run --rm bot python -m seeds.seed_data
   ```

4. Запустіть бот і воркер:

   ```cmd
   docker compose up -d bot worker
   docker compose logs -f bot
   ```

## Локальний запуск без Docker

1. Створіть і активуйте virtualenv:

   ```cmd
   py -3.12 -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. Підніміть PostgreSQL і Redis локально (наприклад, через Docker, але без `bot`/`worker`):

   ```cmd
   docker compose up -d postgres redis
   ```

3. У `.env` змініть `POSTGRES_HOST=localhost` і `REDIS_HOST=localhost`.

4. Міграції і seed:

   ```cmd
   alembic upgrade head
   python -m seeds.seed_data
   ```

5. Запуск:

   ```cmd
   python -m bot.main
   ```

   В окремому вікні термінала:

   ```cmd
   python -m bot.worker
   ```

## Як отримати токен бота

1. Знайти в Telegram користувача `@BotFather`.
2. Команда `/newbot`, дотримуватися інструкцій.
3. Отриманий токен записати у `.env` як `BOT_TOKEN=...`.
4. Свій Telegram-ID можна дізнатися через бота `@userinfobot`; додати у
   `APP_ADMIN_IDS` через кому, щоб мати доступ до `/admin`.

## Тести

```cmd
pip install aiosqlite
pytest                           :: усі тести
pytest tests/unit -v             :: лише unit
pytest tests/integration -v      :: лише integration
coverage run -m pytest && coverage report
```

Unit-тести використовують моки і `_FakeUser/_FakeProgress`; integration-тести
працюють на in-memory SQLite (через `aiosqlite`). Реальний прогон проти
PostgreSQL у CI робиться через `testcontainers` (див. `.github/workflows/ci.yml`).

## Архітектура (короткий огляд)

Шарова (layered) архітектура:

```
Telegram ──▶ aiogram routers (Presentation)
              │
              │ через middleware (DI, logging, throttling)
              ▼
            Services (бізнес-логіка)
              │
              ▼
            Repositories (доступ до даних)
              │
              ▼
            PostgreSQL + Redis
```

Усі залежності однонаправлені згори донизу. Сервіси не знають про Telegram;
репозиторії не знають про сервіси. Це спрощує тестування і заміну компонентів.

## Реалізація вимог

| Вимога | Файл / місце |
|---|---|
| FR1 — реєстрація на /start | `bot/handlers/start.py` + `UserService.get_or_create` |
| FR2 — каталог дисциплін і тем | `bot/handlers/quiz.py:open_disciplines`, `select_discipline` |
| FR3 — Q&A з 3 типами | `models/question.py:QuestionType`, `services/quiz.py:check_answer` |
| FR4 — адаптивний підбір 60/30/10 | `repositories/question.py:get_for_session` |
| FR5–FR7 — XP, рівні, бейджі | `services/gamification.py` (`calculate_xp`, `level_threshold`, `check_criterion`) |
| FR8 — лідерборд тиждень/місяць/всього | `services/leaderboard.py:get_top` (з кешем у Redis) |
| FR9 — щоденні квести 06:00 | `bot/worker.py` + `services/quest.py:generate_for_date` |
| FR10 — стріки + бронежилети | `services/gamification.py:update_streak` |
| FR11 — адмін-панель | `bot/handlers/admin.py`, `models/admin_log.py` |
| FR12 — локалізація uk/en | `bot/locales/*.ftl`, `bot/services/user.py:set_language` |

## Що варто доопрацювати після першого запуску

- Замінити логування у `worker.streak_reminder` на реальне надсилання `bot.send_message(...)` — для цього `worker.py` має створювати власний `Bot`-об'єкт. Тут залишено заглушкою (`log.info("would_send_reminder")`), щоб не плутатись з кросс-процесною комунікацією.
- Розширити seed-дані — поточні три дисципліни мають по 1–2 теми і по 1–2 питання у кожній. Для повноцінного demo потрібно ~15–20 питань на тему.
- За потреби — додати міні-вебзастосунок Telegram Web App для розширених інтерфейсів (графіки прогресу, інтерактивні лідерборди); сценарій згаданий у роботі як напрямок розвитку.
- Підняти моніторинг (Prometheus + Grafana). У `bot/middlewares/logging.py` уже є хук для метрик — потрібно лише додати клієнт `prometheus_client`.

## Корисні команди

```cmd
:: Створити нову міграцію
alembic revision --autogenerate -m "Add X"

:: Застосувати/відкатити
alembic upgrade head
alembic downgrade -1

:: Відкрити psql у контейнері
docker compose exec postgres psql -U botuser -d gamebot

:: Подивитися ключі Redis
docker compose exec redis redis-cli KEYS "fsm:*"
```

## Ліцензія і авторство

Робота виконана у межах кваліфікаційної роботи бакалавра.
Автор: ____ . Керівник: ____ .
