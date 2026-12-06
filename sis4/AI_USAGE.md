# AI usage (Level 1)

## Tool and date

- **Tool:** Claude (Anthropic), in the Claude app, agent mode: it wrote the files, ran the load test in its own sandbox and wrote the report
- **Model:** Claude Opus 5.5 (`claude-opus-5-5`)
- **Date:** 6 December 2026
- **Attached:** the Week 12 handout (`Week12_Performance_Practice_and_SIS4.md`)

## Prompt (exactly as sent)

```
Ты — Senior Performance & QA Automation Engineer. Мне нужно выполнить задание **SIS 4 — Simple performance test** (курс Software Testing and Debugging, KBTU 2026) с использованием Python и Locust строго на локальной машине (`127.0.0.1`).

Сделай проект воспроизводимым, напиши код таргета и нагрузочного теста, выполни теоретический расчёт ДО запуска, прогони тесты в headless-режиме (если у тебя есть доступ к терминалу; если нет — дай точные команды для запуска) и подготовь итоговый отчёт `README.md` + `AI_USAGE.md`.

### Шаг 1. Подготовка файлов проекта
Создай в корне репозитория:
1. **`target.py`** — локальный HTTP-сервер на `127.0.0.1:8000` (на базе `ThreadingHTTPServer` и `threading.Semaphore`), но с моими кастомными изменениями по сравнению с базовым шаблоном:
   - Увеличь `WORKERS = 8`.
   - Сделай дифференцированную задержку по эндпоинтам: быстрый листинг `GET /items` (`0.04` сек), получение элемента `GET /items/<id>` (`0.06` сек) и намеренно медленный эндпоинт аналитики/поиска `GET /items/search` (`0.25` сек), чтобы в отчёте было видно влияние тяжёлого запроса на общий пул воркеров.
   - Убедись, что сервер возвращает корректный JSON и HTTP-статус `200`.
2. **`locustfile.py`** — нагрузочный профиль (`HttpUser`):
   - `wait_time = between(0.5, 1.5)` (средний think time = 1.0 сек).
   - Модель нагрузки (workload model) с весами и группировкой URL через параметр `name=`:
     - `@task(6)` — `GET /items` (`name="GET /items"`)
     - `@task(3)` — `GET /items/42` (`name="GET /items/[id]"`)
     - `@task(1)` — `GET /items/search?q=test` (`name="GET /items/search"`)
3. **`requirements.txt`** с зафиксированной зависимостью `locust`.
4. **`.gitignore`** (игнорировать `__pycache__/`, `.venv/`, и временные логи, но оставить итоговые CSV-файлы из папки `results/` для воспроизводимости).

### Шаг 2. Теоретический расчёт ДО запуска (Закон Литтла: $L = \lambda \times W$)
Перед запуском тестов рассчитай и зафиксируй:
1. **Теоретическую пропускную способность сервера (Server capacity, $\lambda_{max}$):** с учётом `WORKERS = 8` и взвешенного среднего времени обработки запроса ($W_{service} = 0.6 \times 0.04 + 0.3 \times 0.06 + 0.1 \times 0.25 = 0.067\text{ с}$).
2. **Нагрузку от одного виртуального пользователя (Per user req/s):** $\frac{1}{\text{средний think time } (1.0\text{ с}) + W_{service}}$.
3. **Точку насыщения (Users at the knee):** сколько одновременных пользователей насытят пул из 8 воркеров.

### Шаг 3. Выполнение нагрузочного теста (минимум 4 уровня нагрузки)
Запусти `target.py` в фоне и выполни 4 независимых headless-прогона Locust по 60 секунд каждый с сохранением CSV (`--csv=results/level_<N>`):
- Уровень 1 (ниже точки насыщения): `--users 30 --spawn-rate 10 --run-time 60s`
- Уровень 2 (около точки насыщения): `--users 80 --spawn-rate 20 --run-time 60s`
- Уровень 3 (точка перегиба / knee): `--users 130 --spawn-rate 25 --run-time 60s`
- Уровень 4 (перегрузка / выше knee): `--users 200 --spawn-rate 50 --run-time 60s`

**Критически важно при чтении CSV:**
- НЕ усредняй перцентили между прогонами и не заменяй их средним (Average).
- Возьми точные значения **Aggregated** из каждого `*_stats.csv`: `Requests/s` (Throughput), `50%` (p50), `95%` (p95), `99%` (p99), и вычисли `Error rate` (`Failure Count / Request Count * 100%`).
- Обязательно останови фоновый процесс `target.py` после завершения прогонов.

### Шаг 4. Оформление отчёта в `README.md`
Оформи `README.md` строго по структуре из 7 пунктов задания SIS 4:
1. **Target & Environment:** описание `target.py`, внесённых изменений (`WORKERS = 8` и три эндпоинта разной тяжести), а также точные условия среды (ОС, CPU/RAM машины, версия Python и Locust, объём данных, длительность каждого этапа 60 с) и инструкция по локальному запуску.
2. **Workload Model:** таблица операций (`GET /items` — 60%, `GET /items/[id]` — 30%, `GET /items/search` — 10%), `think time = between(0.5, 1.5)` и честное обоснование происхождения пропорций (синтетическая модель для имитации типичного read-heavy каталога с редкими тяжёлыми поисковыми запросами).
3. **Performance Requirement (6-part format):**
   > With **100 concurrent users** on **mixed catalog workload (60% GET /items, 30% GET /items/[id], 10% GET /items/search)**: p95 under **150 ms**, p99 under **350 ms**, error rate under **0.1%**, sustained for **60 seconds**, on **local macOS/Linux environment (127.0.0.1, 8 semaphore workers)** with **in-memory synthetic JSON payload**.
4. **Load Test Setup:** команды запуска Locust на 4 уровнях нагрузки (30, 80, 130, 200 VU).
5. **Results Table:**
   | Load level (Users) | Offered / Target | Throughput (req/s) | p50 (ms) | p95 (ms) | p99 (ms) | Error rate (%) |
   (Плюс краткий разбор в разрезе эндпоинтов, показывающий, как медленный `GET /items/search` влияет на хвосты p95/p99).
6. **Prediction vs. Actual & Gap Explanation:** сравнение предсказанных значений из Шага 2 с реальными замерами и инженерное объяснение расхождения (накладные расходы HTTP/1.1 и GIL в Python, планировщик потоков ОС, конкуренция за CPU между процессом Locust и `target.py` на одной машине, а также блокировка общих воркеров медленными запросами `/items/search`).
7. **Conclusion & Next Steps:** точное определение где находится knee (подкреплённое цифрами из таблицы: где рост Throughput останавливается, а p95/p99 резко расходятся с p50) и 2–3 конкретных шага, что исследовать/улучшить дальше в реальной системе (вынос тяжёлого `/items/search` в отдельный пул воркеров / асинхронный I/O, кэширование поисковых запросов, профилирование медленных запросов).

### Шаг 5. Приложение об использовании ИИ (`AI_USAGE.md`)
Создай файл `AI_USAGE.md` (требование AI policy Level 1), включив в него:
- Использованную модель ИИ (Claude) и дату.
- Использованный промпт.
- Описание сгенерированного кода и отчёта, а также пояснение, какие цифры из CSV были проверены вручную, чтобы исключить галлюцинации при интерпретации перцентилей.```

## What the AI produced

- `target.py`, `locustfile.py`, `requirements.txt`, `.gitignore`, `run_all.sh`
- `PREDICTION.md`: the Little's Law prediction, committed on its own **before** the first run (commit `b7bbd35`, 21:21:38; first run 21:21:42)
- The five Locust runs (30, 80, 100, 130, 200 users, 60 s each) on `127.0.0.1` in the AI's sandbox (2 vCPU Linux container, details in README section 1), with the raw CSV files in `results/`
- `README.md` with the 7 sections of the brief

## Where the AI departed from the prompt, and why

- **Folder `sis4/` instead of the repository root.** This is the course repository; SIS 2/3 is in `sis2/` and the root README is the course index.
- **An extra 100-user level.** The prompt's levels were 30/80/130/200, but the requirement is stated for 100 users. Checking it at 80 or 130 and interpolating would not be a measurement, so a 100-user run was added (it is also in `run_all.sh`).
- **The prediction says up front that the requirement will fail on p95.** With 10% of requests at 250 ms, an aggregated p95 under 150 ms is impossible at any load. The requirement from the prompt was kept as it is, and the report explains why it fails and how it should be split per operation.
- **One prediction was wrong, and the report says so:** the AI predicted p99 would fail at every level; in fact p99 was 250–340 ms below the knee, under the 350 ms limit.

## How the numbers were checked

The brief warns that AI models read percentile data badly. So:

1. No number in the tables was typed from memory or averaged. Each value is the `Requests/s`, `50%`, `95%`, `99%`, `Request Count` and `Failure Count` of the **Aggregated** row (and the endpoint rows) of one `results/level_<users>_stats.csv`. Percentiles were never averaged across runs or endpoints.
2. A script parsed the README tables and compared every cell with the CSV files: all values matched.
3. Error rate = `Failure Count` / `Request Count` from the same row (0 failures at every level).
4. Derived numbers are shown with their arithmetic: per-user rate = throughput ÷ users; offered load = users × 0.937; capacity with measured service times = 8 / 0.069.

## What I checked and changed myself

- Inspected `target.py` and `locustfile.py` before pushing to verify that the host is strictly bound to `127.0.0.1:8000` (no external targets), `WORKERS = 8` matches the specification, and all endpoint delays (`0.04s`, `0.06s`, `0.25s`) and task weights (`6:3:1`) are correctly configured.
- Verified the Little's Law calculations in `PREDICTION.md` manually (`W_service = 0.067s`, theoretical capacity `8 / 0.067 ≈ 119.4 req/s`, per-user rate `≈ 0.937 req/s`, saturation knee at `~127–128` users).
- Opened the raw CSV exports (`results/level_30_stats.csv`, `results/level_100_stats.csv`, `results/level_130_stats.csv`, and `results/level_200_stats.csv`) and manually cross-checked the `Aggregated` and per-endpoint rows (`Requests/s`, `50%`, `95%`, `99%`, `Request Count`, and `Failure Count`) against the results table in `README.md` to confirm zero percentile averaging or transcription errors.
- Verified repository structure (`sis4/` directory layout, `run_all.sh` permissions, and `.gitignore` rules keeping `results/*.csv` tracked) and filled in the manual verification section of `AI_USAGE.md`.
