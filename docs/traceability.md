# Матрица прослеживаемости

Обновляется в том же запросе на слияние, в котором меняется требование. Колонка «Решение» ссылается на ADR или диаграмму, где требование закрыто конструкцией.

## Прямая трассировка: требование → решение → проверка

| ID | Требование | Приоритет | Источник | Решение | Код | Проверка | Состояние |
|---|---|---|---|---|---|---|---|
| `FR-01` | Поиск рецептов по ингредиентам | Must | Персона «Готовлю из того, что есть» | [sequence/search-recipes.mmd](./architecture/sequence/search-recipes.mmd); `POST /api/v1/recipes/search` ([resources.md](./api/resources.md)) | — | `AC-01.1`–`AC-01.4` | Записано |
| `FR-02` | Отображение КБЖУ на порцию | Must | Персона «Слежу за КБЖУ и бюджетом» | `PortionNutrition` — вычисляемое ([aggregates.md](./domain/aggregates.md), [model.mmd](./architecture/data/model.mmd)); `GET /api/v1/recipes/{id}` | `PortionNutrition`, `Recipe.portion_nutrition` в `domain/models.py` (ЛР 3Б); в ответе API КБЖУ ещё нет — добавляется в ЛР 4Б | `AC-02.1`–`AC-02.4`; `test_recipe_rules.py` | Частично |
| `FR-03` | Недостающие продукты и цены | Should | Персона «Готовлю из того, что есть» | [ADR-0005](./adr/0005-price-snapshot-cache.md) — снимок цен; `GET /api/v1/prices` | — | `AC-03.1`–`AC-03.4` | Записано |
| `FR-04` | Фильтрация по КБЖУ | Should | Персона «Слежу за КБЖУ и бюджетом» | Параметры `max_kcal`/`min_protein_g` того же поиска; денормализация `calories_per_portion` ([model.mmd](./architecture/data/model.mmd)) | — | `AC-04.1`–`AC-04.4` | Записано |
| `FR-05` | Пошаговая инструкция | Must | Персона «Слежу за КБЖУ и бюджетом» | `COOKING_STEP` (И-5) в агрегате «Рецепт»; `GET /api/v1/recipes/{id}/steps` | `CookingStep` с инвариантом позиций в `domain/models.py`; шаги возвращаются в `GET /api/v1/recipes/{id}` (ЛР 3Б) | `AC-05.1`–`AC-05.4`; `test_recipe_rules.py`, `test_recipes_api.py` | Частично |
| `NFR-01` | Время ответа поиска ≤ 500 мс (95 %) | Should | Пользователь | [ADR-0005](./adr/0005-price-snapshot-cache.md); тактика в [overview.md](./architecture/overview.md) §4 | — | Нагрузочный прогон 10 rps | Записано |
| `NFR-02` | Структурный JSON-журнал | Must | Эксплуатация | Промежуточный обработчик API (`request_id`); [overview.md](./architecture/overview.md) §4 | `api/middleware.py`, `logging.py` (structlog, JSON) (ЛР 3А) | Разбор журнала программой; `test_system_api.py` | Реализовано |
| `NFR-03` | Сохранность при перезапуске | Must | Эксплуатация | Состояние только в PostgreSQL ([ADR-0003](./adr/0003-architecture-style.md)); `PRICE_SNAPSHOT` в БД | — (`PostgresRecipeRepository` — заготовка под М09) | `docker compose restart api` | Записано |
| `NFR-04` | Тесты ≤ 60 с, покрытие ≥ 70 % | Must | Разработка | [ADR-0003](./adr/0003-architecture-style.md) — границы модулей; конвейер [.github/workflows/ci.yml](../.github/workflows/ci.yml) | `tests/` (74 теста), порог `--cov-fail-under=70` в конвейере (ЛР 3А–3Б) | Замер в конвейере: 1,0 с, 94 % | Реализовано |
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
