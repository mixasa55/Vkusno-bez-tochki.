# Vkusno bez tochki.

[Памятка к защите, запуск и ответы на вопросы](DEFENSE.md) · [Разбор кода и 24 вопроса](docs/defense-code.md) · [Ручная проверка с клавиатуры](docs/testing/keyboard.md)

Сервис подбора рецепта по 1–3 имеющимся ингредиентам: рецепты, КБЖУ, цены на недостающие продукты в магазинах поблизости.

- **Команда**: Михаил (@mixasa55), Артем (@Flispyyy)
- **Курс**: Технологии разработки программных систем, ОмГТУ, 09.03.01
- **Предметная область**: рецепты, ингредиенты, магазины и цены, КБЖУ, рекомендации

## О проекте

Пользователь вводит от одного до трёх продуктов, которые у него есть. Сервис показывает рецепты, где есть все выбранные продукты, с КБЖУ на порцию, списком недостающих продуктов и ценой в ближайших магазинах. Персоны и сценарии — в [docs/requirements.md](docs/requirements.md).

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
uv run alembic upgrade head
uv run python scripts/seed.py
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

## Схема

`uv run alembic history` и `uv run alembic current` показывают историю и ревизию. На тестовой копии откатите одну версию через `uv run alembic downgrade -1`, затем выполните `uv run alembic upgrade head`. См. [порядок перехода](docs/architecture/data-notes.md). Для интеграции создайте отдельную БД recipes_test, укажите её в DATABASE_URL и TEST_DATABASE_URL, примените миграции и демоданные. Без TEST_DATABASE_URL интеграция пропускается.

## Доступ

Поиск открыт. Для создания личного черновика нужен автор и ключ идемпотентности. См. [вход и контракт](docs/api/README.md). Обновить демонстрационные цены вручную можно командой `uv run python scripts/seed.py --prices`.

## Качество

См. [стратегию](docs/testing/strategy.md) и [замеры](docs/testing/metrics.md). Быстрый запуск — `uv run pytest -m unit`. Для полного прогона на recipes_test выполните `uv run pytest --cov=src/recipes --cov-branch --cov-report=term-missing --cov-fail-under=70`. Проверки подмен выполняются только на копии.

## События

`docker compose up -d --build` запускает БД, API, Redis, RabbitMQ, worker и суточный импорт. Для запуска API вне Compose без кеша удалите CACHE_URL из локального .env. Для отдельного worker нужны CACHE_URL и BROKER_URL. Проверки полного потока читают TEST_CACHE_URL и TEST_BROKER_URL только из окружения выделенного стенда. См. [разбор отказов](docs/runbooks/async.md).

## Доставка

[Подготовка стенда и возврат версии](docs/runbooks/deploy.md). Локально `docker build -t recipes:check .`, затем `sh scripts/image-check.sh recipes:check`. Сканер получает только экспорт образа.

## Интерфейс и полный прогон

На Windows запустите Docker Desktop в режиме Linux-контейнеров. Распакуйте ZIP, откройте папку Vkusno и дважды нажмите [start.cmd](start.cmd). В PowerShell команда `.\start.cmd` делает то же самое. Сайт откроется после сборки и обновления демонстрационных цен. Первый запуск требует интернета. [stop.cmd](stop.cmd) останавливает сервисы и сохраняет том базы. Для входа автора выполните в папке проекта `docker compose -p recipes-demo exec api python scripts/account.py demo` один раз. Для проверки интерфейса доступно «Попробовать без входа».

Для демонстрации из чистой копии достаточно Docker Compose. Не запускайте одновременно два проекта на одних портах.

```bash
export COMPOSE_PROJECT_NAME=recipes-demo
docker compose build api frontend
docker compose up -d --no-build --wait --wait-timeout 120
docker compose exec api python scripts/account.py demo
```

Откройте http://localhost:3001. На главной показаны девять рецептов из демонстрационного каталога. На телефоне ленту продуктов можно прокручивать пальцем. Для перехода по кнопкам с клавиатуры используйте Tab. Введите «курица, рис» и нажмите «Найти рецепты». Если результаты помещаются на одной странице, их можно отсортировать по времени приготовления или калорийности. Откройте «КБЖУ» рядом с сортировкой. Задайте 300–500 ккал и 30–50 г белка на порцию. На каждой шкале есть нижняя и верхняя границы. Бегунки притягиваются к отметкам. Для точных значений используйте поля или клавиши со стрелками. Пустая граница отключена. Нажмите «Применить». Убрать отдельное ограничение можно крестиком над результатами. Без введённых продуктов фильтры действуют на девять стартовых блюд. В открытом рецепте на несколько порций переключайте КБЖУ между порцией и всем блюдом. Отмечайте выполненные шаги нажатием на текст или пробелом с клавиатуры. Отметки действуют до закрытия карточки. По умолчанию используется светлая тема. Переключатель в шапке меняет тему всей страницы за один переход. Рядом с ним кнопка с изображением пейзажа скрывает фотографии в списке и внутри рецепта. Обе настройки сохраняются в браузере. Если фото отключены, после обновления страницы файлы блюд не загружаются. В API нет поля с фотографией. Сопоставление ID с локальными картинками описано в [menu.js](frontend/src/menu.js). При ожидании ответа дольше 160 мс приложение показывает контуры загружаемых карточек, шагов и цен. Знак и персонаж нарисованы вручную в SVG. Их исходники — [логотип](frontend/public/mark.svg) и [маскот](frontend/public/chef.svg). Изображения девяти блюд созданы с помощью ImageGen и служат иллюстрациями.

Для проверки формы без аккаунта выберите «Мой рецепт» → «Попробовать без входа». Пример омлета можно менять. Кнопка «Сохранить в этой вкладке» пишет один черновик в sessionStorage до закрытия вкладки. Его можно открыть снова в том же режиме. Запрос создания рецепта на сервер не отправляется.

Кнопка «Магазины рядом» использует геолокацию браузера на localhost или HTTPS. Даже при выданном разрешении устройство может не вернуть координаты. Отдельно показаны отказ, отсутствие координат, таймаут и пустой результат в радиусе 2 км. Для сравнения с полным каталогом нажмите «Все магазины».

Для личной записи откройте «Мой рецепт». Вход и черновик открываются поверх текущей страницы. Нажмите Escape или крестик для возврата к ней. Несохранённые поля черновика при закрытии очищаются. Пароль задаётся один раз при создании автора. Для обновления демонстрационных цен выполните `docker compose exec api python scripts/seed.py --prices`. Остановить без потери данных — `docker compose down`.

```bash
sh scripts/test.sh
cd frontend
npm ci
npm run schemas
npm run lint
npm test
npm run test:contract
npx playwright install chromium --only-shell
read -rs DEMO_PASSWORD
export DEMO_PASSWORD
npx playwright test
unset DEMO_PASSWORD
```

Для Playwright используйте пароль созданного demo. Для разработки — Node 24+, `npm run dev` из frontend, путь /api перенаправляется на локальный порт 8080. [Ожидания клиента](docs/api/consumer-expectations.md).
