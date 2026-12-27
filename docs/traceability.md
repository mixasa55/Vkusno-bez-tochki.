# Матрица прослеживаемости

Обновляется в том же запросе на слияние, в котором меняется требование. Колонка «Решение» ссылается на ADR или диаграмму, где требование закрыто конструкцией.

## Прямая трассировка: требование → решение → проверка

| ID | Требование | Приоритет | Источник | Решение | Код | Проверка | Состояние |
|---|---|---|---|---|---|---|---|
| `FR-01` | Поиск рецептов по ингредиентам | Must | Персона «Готовлю из того, что есть» | [sequence/search-recipes.mmd](./architecture/sequence/search-recipes.mmd); `POST /api/v1/recipes/search` ([resources.md](./api/resources.md)) | `api/search.py`, `api/recipes.py` |`AC-01.1`–`AC-01.4` · test_search | API и клиент |
| `FR-02` | Отображение КБЖУ на порцию | Must | Персона «Слежу за КБЖУ и бюджетом» | `PortionNutrition` — вычисляемое ([aggregates.md](./domain/aggregates.md), [model.mmd](./architecture/data/model.mmd)); `GET /api/v1/recipes/{id}` | `api/search.py`, `api/recipes.py` |`AC-02.1`–`AC-02.4`; `test_recipe_rules.py` · test_portion_nutrition_is_divided_by_servings | API и клиент |
| `FR-03` | Недостающие продукты и цены | Should | Персона «Готовлю из того, что есть» | [ADR-0005](./adr/0005-price-snapshot-cache.md) — снимок цен; `GET /api/v1/prices` | `api/search.py`, `api/recipes.py` |`AC-03.1`–`AC-03.4` · test_search | API и клиент |
| `FR-04` | Фильтрация по КБЖУ | Should | Персона «Слежу за КБЖУ и бюджетом» | Параметры `max_kcal`/`min_protein_g` того же поиска; расчёт КБЖУ ([model.mmd](./architecture/data/model.mmd)) | `api/search.py`, `api/recipes.py` |`AC-04.1`–`AC-04.4` · test_search | API и клиент |
| `FR-05` | Пошаговая инструкция | Must | Персона «Слежу за КБЖУ и бюджетом» | `COOKING_STEP` (И-5) в агрегате «Рецепт»; `GET /api/v1/recipes/{id}/steps` | `api/search.py`, `api/recipes.py` |`AC-05.1`–`AC-05.4`; `test_recipe_rules.py`, `test_recipes_api.py` · test_search_then_read | API и клиент |
| `FR-06` | Черновик автора | Should | Автор | ADR-0007 | api/auth.py, AuthorView.vue | test_rights, journey.spec.js | API и клиент |
| `NFR-01` | Время ответа поиска ≤ 500 мс (95 %) | Should | Пользователь | [ADR-0005](./adr/0005-price-snapshot-cache.md); тактика в [overview.md](./architecture/overview.md) §4 | tests/load/load.py | 10 rps, 1 000 рецептов, p95 20,60 мс | Проверено локально |
| `NFR-02` | Структурный JSON-журнал | Must | Эксплуатация | Промежуточный обработчик API (`request_id`); [overview.md](./architecture/overview.md) §4 | `api/middleware.py`, `logging.py` (structlog, JSON) (ЛР 3А) | Разбор журнала программой; `test_system_api.py` · test_log | Реализовано |
| `NFR-03` | Сохранность при перезапуске | Must | Эксплуатация | Состояние только в PostgreSQL ([ADR-0003](./adr/0003-architecture-style.md)); `PRICE_SNAPSHOT` в БД | `PostgresRecipeRepository` | `docker compose restart api` · test_created_recipe_can_be_read_back | Реализовано |
| `NFR-04` | Тесты ≤ 60 с, покрытие ≥ 70 % | Must | Разработка | [ADR-0003](./adr/0003-architecture-style.md) — границы модулей; конвейер [.github/workflows/ci.yml](../.github/workflows/ci.yml) | `tests/`, порог `--cov-fail-under=70` в конвейере (ЛР 3А–3Б) | scripts/test.sh и docs/testing/metrics.md | Реализовано |
| `NFR-05` | 4 из 5 находят рецепт с первой попытки | Should | Владелец продукта | Одна форма ввода, подсказки при пустом результате ([sequence/search-recipes.mmd](./architecture/sequence/search-recipes.mmd)) | — | Модерируемый тест на 5 людях | Записано |

## Ограничения и предположения

| ID | Что сужает | Где учтено |
|---|---|---|
| `C-01` | Python + FastAPI | [ADR-0002](./adr/0002-backend-language.md); [container.mmd](./architecture/c4/container.mmd) |
| `C-02` | PostgreSQL | [model.mmd](./architecture/data/model.mmd) |
| `C-03` | Только открытые данные | [ADR-0005](./adr/0005-price-snapshot-cache.md); [context.mmd](./architecture/c4/context.mmd) |
| `C-04` | Команда 2 человека | [ADR-0003](./adr/0003-architecture-style.md), [ADR-0004](./adr/0004-authentication-strategy.md) |
| `C-05` | Только русский язык | Единый язык ввода и ответов API |
| `BR-01` | Время до выбора рецепта ≤ 2 мин | Декомпозируется в `NFR-01`, `NFR-05` |
| `BR-02` | Доля рецептов с большой докупкой | Открытый вопрос В-1 ([event-storming.md](./domain/event-storming.md)) |

## Обратная проверка: шаг пути пользователя → требование

| Шаг пути (из требований, раздел 5) | Из какого требования следует |
|---|---|
| «Что приготовить?» | Вне системы — намерение персоны |
| Ввёл ингредиенты | `FR-01` |
| Увидел список рецептов | `FR-01`, `FR-04` |
| Открыл рецепт | `FR-02` |
| Посмотрел КБЖУ | `FR-02` |
| Увидел, чего не хватает и почём | `FR-03` |
| Перешёл к приготовлению | `FR-05` |

Все семь шагов пути покрыты требованием; «что приготовить» — намерение, а не поведение системы.

## Обратная проверка: решение без требования

| Элемент архитектуры | Какое требование закрывает |
|---|---|
| `PRICE_SNAPSHOT`, фоновый парсер | `FR-03` + `NFR-01` (конфликт К-1, [ADR-0005](./adr/0005-price-snapshot-cache.md)) |
| Отсутствие `users` и токенов | Решение не делать ([ADR-0004](./adr/0004-authentication-strategy.md)); требует `C-04` |
| `COOKING_STEP` отдельной сущностью | `FR-05` (И-5) |
| Денормализация `calories_per_portion` | `FR-04` + `NFR-01` |
| `GET /health`, `GET /version` (ЛР 3А) | Эксплуатация: проба готовности в `compose.yaml` и конвейере; версия в журнале — часть `NFR-02` |

Золотых украшений (конструкций без требования) в модели данных и контейнерах нет.

## 0.9.0 · Проверка

И-1–И-10, NFR-03 → migrations, tests/integration/test_postgres.py, scripts/plans.sql.

## 0.9.1 · Проверка

И-2 → tests/integration/test_migrations.py, двусторонняя запись на 0004.

## 0.9.2 · Проверка

NFR-03 → tests/integration/test_migrations.py, три цикла и проверка данных.

## 0.10.0 · Проверка

FR-01–05 → api/search.py, api/recipes.py, test_search. FR-06 → api/auth.py, test_rights, test_limit, test_session.

## 0.11.0 · Проверка

NFR-01, NFR-04 → docs/testing/metrics.md. AC-01.3, AC-04.2 → test_decisions. NFR-02 → test_log.

## 0.12.0 · Проверка

FR-03, NFR-03 → test_events, test_cache и docs/runbooks/async.md.

## 0.13.0 · Проверка

NFR-03 → docs/architecture/deployment-notes.md, scripts/deploy.sh.

## 0.15.0 · Проверка

FR-01–06 → frontend/tests/e2e, тесты контракта и компонентов. NFR-05 требует наблюдений пяти участников.
