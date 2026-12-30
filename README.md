# StockFlow — система обліку товарів на складах

Курсовий проєкт з дисципліни «Технології проєктування програмних систем».
Тема 5: Warehouse and Inventory Management System.
Виконала: Деркач Олена, група МКІ-261.

## Що вміє система

| Роль | Можливості |
|---|---|
| Адміністратор | склади, користувачі та закріплення комірників за складами, журнал дій, усі операції |
| Менеджер | каталог товарів, резерви під замовлення, звіти з вивантаженням у CSV |
| Комірник | надходження, списання, переміщення і відвантаження резервів лише на своїх складах |

Основні правила обліку:

- залишок не може стати від'ємним, а зарезервований товар не можна списати чи перемістити;
- документ з кількома рядками проводиться повністю або не проводиться зовсім;
- паралельні операції з одним товаром не «з'їдають» залишок одна одної (блокування рядків `SELECT … FOR UPDATE`);
- повторне надсилання форми з тим самим заголовком `Idempotency-Key` не створює дубль;
- кожна зміна залишку записується в незмінний журнал рухів `stock_movements`.

## Архітектура

Модульний моноліт: один застосунок FastAPI, поділений на модулі з чіткими межами.

```
backend/app/
  core/            конфігурація, база даних, безпека, формат помилок, health
  modules/
    auth/          користувачі, ролі, JWT, закріплення складів
    catalog/       склади, категорії, товари
    inventory/     залишки, операції, журнал рухів, резерви
    reports/       звіти і CSV (лише читання через інтерфейси)
    audit/         журнал змінювальних запитів
frontend/          React + TypeScript + Vite
deploy/            Docker Compose і Nginx
load/              навантажувальні тести Locust
```

Модулі звертаються один до одного лише через `interfaces.py`. Це перевіряє `import-linter` (файл `backend/.importlinter`).
Новий модуль підключається автоматично: достатньо створити пакет з `router.py`.

Стек: Python 3.12, FastAPI, SQLAlchemy 2, Alembic, PostgreSQL 16, React 18, TypeScript, Nginx, Docker Compose, GitHub Actions, pytest, Playwright, Locust.

## Запуск

Потрібен Docker Desktop.

```bash
docker compose -f deploy/docker-compose.yml up --build
```

- сайт: http://localhost
- документація API: http://localhost/api/docs

Демо-користувачі (пароль `password123`):

| Пошта | Роль |
|---|---|
| admin@test.ua | Адміністратор |
| manager@test.ua | Менеджер (Ірина Савчук) |
| keeper@test.ua | Комірник, Центральний склад (Петро Олійник) |
| keeper2@test.ua | Комірник, Склад Львів (Марія Гнатюк) |

Зупинити: `Ctrl+C`, потім `docker compose -f deploy/docker-compose.yml down`.
Скинути базу до демо-даних: `docker compose -f deploy/docker-compose.yml down -v`.

## Тести

```bash
cd backend
pip install -e ".[dev]"
pytest                      # SQLite, без паралельних тестів
ruff check . && lint-imports
```

З PostgreSQL (так само, як у CI, разом з тестами паралельних списань):

```bash
DATABASE_URL=postgresql+psycopg://stockflow:stockflow@localhost:5432/stockflow pytest
```

Наскрізні тести сценаріїв С-1 – С-6 (система має бути запущена):

```bash
cd frontend
npm ci
npx playwright install chromium
npx playwright test
```

Навантажувальний тест:

```bash
pip install locust
locust -f load/locustfile.py --host http://localhost --users 100 --spawn-rate 10 --run-time 5m --headless
```

## CI

`.github/workflows/ci.yml` на кожен push:

1. `lint` — ruff, import-linter, перевірка типів фронтенду;
2. `backend-tests` — міграції на чисту PostgreSQL, тести з покриттям не менше 70 %;
3. `e2e` — система в Docker Compose і сценарії С-1 – С-6 у браузері.
