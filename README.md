# TaskFlow API

REST API для задач команды: пользователи, проекты, метки, задачи и комментарии.
FastAPI и SQLAlchemy 2 поверх PostgreSQL 16, схема базы создаётся миграциями Alembic,
всё поднимается одной командой через Docker Compose.

## Запуск

```bash
cp .env.example .env     # не обязательно: без файла возьмутся значения по умолчанию
docker compose up --build
```

Поднимается PostgreSQL, API дожидается его готовности, применяет миграции и слушает
`http://localhost:8000`. Интерактивная документация — `http://localhost:8000/docs`.

```bash
curl http://localhost:8000/health
{"status":"ok"}
```

Данные лежат в именованном томе `pgdata` и переживают `docker compose down`.
Чтобы стереть базу вместе с томом — `docker compose down -v`.

## Примеры запросов

Создать проект:

```bash
curl -X POST http://localhost:8000/v1/projects \
  -H 'Content-Type: application/json' \
  -d '{"name": "Онбординг", "description": "задачи на первую неделю"}'
```

```json
{
  "id": 1,
  "name": "Онбординг",
  "description": "задачи на первую неделю",
  "created_at": "2026-10-16T21:51:34.370025Z"
}
```

Создать задачу в этом проекте (исполнитель и метка не обязательны):

```bash
curl -X POST http://localhost:8000/v1/tasks \
  -H 'Content-Type: application/json' \
  -d '{"project_id": 1, "assignee_id": 1, "label_id": 1, "title": "Поднять окружение", "priority": "high"}'
```

```json
{
  "id": 1,
  "project_id": 1,
  "assignee_id": 1,
  "label_id": 1,
  "title": "Поднять окружение",
  "description": null,
  "status": "open",
  "priority": "high",
  "created_at": "2026-10-16T21:51:34.389412Z",
  "updated_at": "2026-10-16T21:51:34.389412Z"
}
```

Открытые задачи проекта и смена статуса:

```bash
curl 'http://localhost:8000/v1/tasks?project_id=1&status=open'
curl -X PATCH http://localhost:8000/v1/tasks/1 \
  -H 'Content-Type: application/json' \
  -d '{"status": "done"}'
```

## Ресурсы

Пять ресурсов: `users`, `projects`, `labels`, `tasks`, `comments`. У каждого одинаковый набор операций.

| Метод | URL | Ответ |
|---|---|---|
| `GET` | `/v1/{resource}` | `200`, список записей |
| `GET` | `/v1/{resource}/{id}` | `200` или `404` |
| `POST` | `/v1/{resource}` | `201` и созданная запись |
| `PATCH` | `/v1/{resource}/{id}` | `200` или `404` |
| `DELETE` | `/v1/{resource}/{id}` | `204` без тела |

Фильтры: `/v1/tasks?project_id=1&status=open` и `/v1/comments?task_id=1`.

Ошибки: `422` — некорректные данные (недопустимый статус, роль, цвет, лишнее поле в теле),
`409` — дубликат уникального поля или ссылка на несуществующую запись, `404` — записи нет.

## Поведение связей

- удаление проекта удаляет его задачи, а с ними и комментарии;
- удаление исполнителя или метки обнуляет соответствующее поле задачи;
- пользователя, у которого есть комментарии, удалить нельзя — вернётся `409`.

## Миграции

```bash
docker compose exec api alembic upgrade head
docker compose exec api alembic downgrade base
```

Alembic берёт адрес базы из `DATABASE_URL`. Схема меняется только миграциями:
`Base.metadata.create_all()` в приложении не вызывается.

## Переменные окружения

| Переменная | Назначение |
|---|---|
| `DATABASE_URL` | строка подключения SQLAlchemy; внутри compose указывает на хост `db` |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | учётные данные контейнера с базой |
| `LOG_LEVEL` | уровень логов: `DEBUG`, `INFO` (по умолчанию), `WARNING`, `ERROR`, `CRITICAL` |
| `LOG_FORMAT` | `text` (по умолчанию) или `json` — один объект на строку |

Образец — в `.env.example`, реальный `.env` в репозиторий не попадает.

## Логи

Логи идут в stdout, уровень и формат задаются через окружение:

```bash
LOG_LEVEL=DEBUG LOG_FORMAT=json docker compose up
```

| Уровень | Что пишется |
|---|---|
| `DEBUG` | начало каждого запроса, список полей, которые меняет `PATCH` |
| `INFO` | запуск приложения, успешные запросы с кодом и временем |
| `WARNING` | ответы 4xx: не найдено (404), конфликт (409), ошибка данных (422) |
| `ERROR` | необработанное исключение в запросе (ответ 500) с трассировкой |
| `CRITICAL` | база недоступна: `/health` отвечает 503 |

## CI

`.github/workflows/ci.yml` запускается на push и pull request в `main` и `develop`
и состоит из трёх задач:

1. `style` — `ruff format --check`;
2. `analysis` — `ruff check` и статический анализ типов `mypy`;
3. `tests` — запускается после первых двух: миграции Alembic, `pytest` на PostgreSQL 16
   с порогом покрытия 100% и сборка Docker-образа.

При push в `main` образ дополнительно публикуется в GitHub Container Registry
(`ghcr.io/<владелец>/taskflow-api:<sha коммита>`). В pull request образ только собирается.

Те же проверки локально: `ruff format --check . && ruff check . && mypy && pytest`.

## Тесты

```bash
pip install -r requirements-dev.txt
docker compose -f docker-compose.test.yml up -d
pytest
```

Тестам нужен PostgreSQL: адрес берётся из `TEST_DATABASE_URL`, по умолчанию это
`postgresql+psycopg://taskflow:taskflow@localhost:5433/taskflow_test` (его поднимает
`docker-compose.test.yml`). Базу и схему тесты создают сами, схема накатывается миграциями.
`pytest` падает, если покрытие `app/` и `alembic/` ниже 100%.

| Папка | Что проверяет |
|---|---|
| `tests/unit` | схемы, обработчик конфликтов, хелперы, конфиг, без базы |
| `tests/db` | ограничения, каскады и миграции на настоящем PostgreSQL |
| `tests/integration` | все эндпоинты через `TestClient` с реальной базой |
| `tests/e2e` | сценарии по HTTP к запущенному uvicorn |

Отдельный слой: `pytest -m unit`, `-m db`, `-m integration`, `-m e2e`.

## Структура

```text
app/
  config.py      адрес базы и настройки приложения
  database.py    движок и сессия SQLAlchemy
  models.py      пять таблиц
  schemas.py     модели запросов и ответов
  errors.py      конфликты базы отдаются как 409
  routers/       по файлу на ресурс
alembic/         миграции
tests/           unit, db, integration, e2e
Dockerfile
docker-compose.yml
```
