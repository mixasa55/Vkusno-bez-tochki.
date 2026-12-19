# Vkusno bez tochki.

Сервис подбора рецепта по 2–3 имеющимся ингредиентам: рецепты, КБЖУ, цены на недостающие продукты в магазинах поблизости.

- **Команда**: Михаил (@mixasa55), Артем (@Flispyyy)
- **Курс**: Технологии разработки программных систем, ОмГТУ, 09.03.01
- **Предметная область**: рецепты, ингредиенты, магазины и цены, КБЖУ, рекомендации

## О проекте

Пользователь вводит 2–3 продукта, которые у него есть. Сервис показывает рецепты, где они — основные ингредиенты, с КБЖУ на порцию, списком недостающих продуктов и ценой в ближайших магазинах. Персоны и сценарии — в [docs/requirements.md](docs/requirements.md).

## Документы

Продукт:

- [Требования](docs/requirements.md)
- [Карта пути клиента](docs/customer-journey-map.md)
- [Карта историй](docs/user-story-map.md)
- [Дорожная карта](docs/roadmap.md)
- [План семестра](docs/gantt.md)
- [Процесс команды](docs/process.md)
- [Журнал изменений](docs/CHANGELOG.md)

Предметная область:

- [Единый язык](docs/domain/ubiquitous-language.md)
- [Моделирование событий](docs/domain/event-storming.md)
- [Агрегаты](docs/domain/aggregates.md)
- [Карта контекстов](docs/domain/context-map.mmd)

Архитектура:

- [Как читать архитектурные документы](docs/architecture/README.md)
- [Обзор архитектуры](docs/architecture/overview.md)
- [Записи об архитектурных решениях](docs/adr/README.md)
- [Ресурсы API](docs/api/resources.md)
- [Матрица прослеживаемости](docs/traceability.md)

## Как получить локально

```bash
git clone git@github.com:mixasa55/Vkusno-bez-tochki..git
cd Vkusno-bez-tochki.
```

## Как запустить

### Требования

- Python 3.14 — ставится командой `uv python install` по файлу `.python-version`
- [uv](https://docs.astral.sh/uv/) — менеджер зависимостей
- Docker с Compose — для базы данных

### Локально

```bash
uv sync                      # поставить зависимости по uv.lock
cp .env.example .env         # создать локальную конфигурацию
docker compose up -d db      # поднять только базу данных
uv run python -m recipes     # запустить сервис
```

Сервис доступен на `http://localhost:8080`, описание API — на `http://localhost:8080/docs`.

Проверка:

```bash
curl -s http://localhost:8080/health
curl -s http://localhost:8080/version
```

### Полностью в контейнерах

```bash
docker compose up -d --build
curl -s http://localhost:8080/health
```

### Тесты

```bash
uv run pytest                                              # весь набор
uv run pytest --cov=src/recipes --cov-report=term-missing  # с покрытием
```

### Проверки качества

```bash
uv run ruff format --check .
uv run ruff check .
uv run mypy src/
```

## Конфигурация

| Переменная | Обязательна | По умолчанию | Назначение |
|---|---|---|---|
| `DATABASE_URL` | да | — | Адрес PostgreSQL |
| `PORT` | нет | `8080` | Порт сервиса |
| `LOG_LEVEL` | нет | `info` | `debug` / `info` / `warning` / `error` |
| `ENVIRONMENT` | нет | `development` | `development` / `test` / `production` |
| `APP_VERSION` | нет | `0.0.0-dev` | Подставляется при сборке образа |

Сервис **не стартует**, если `DATABASE_URL` не задана или в `.env` встретилось неизвестное имя переменной. Опечатка в имени переменной окружения (`compose.yaml`, оболочка) **не** обнаруживается — сверяйте имена с этой таблицей.

## Сценарий создания рецепта

`POST /api/v1/recipes` наполняет справочник рецептов: проверяет инварианты агрегата «Рецепт» и правила вида рецепта, сохраняет рецепт и пишет событие `recipe_created` в журнал. Устройство кода и отчёт о рефакторинге — в [docs/refactoring-notes.md](docs/refactoring-notes.md).

## Как внести изменение

1. Создать ветку от `main`: `git switch -c feat/short-name`
2. Внести изменения, закоммитить по формату из [CONTRIBUTING.md](CONTRIBUTING.md)
3. Отправить ветку и открыть Pull Request
4. Дождаться ревью второго участника и зелёного конвейера
5. Слить squash-merge, ветку удалить

Подробности — в [CONTRIBUTING.md](CONTRIBUTING.md).

## Настройка окружения разработчика

Для запуска локальных проверок перед коммитом:

```bash
pip install pre-commit
pre-commit install
```

## Лицензия

MIT — см. [LICENSE](LICENSE).
