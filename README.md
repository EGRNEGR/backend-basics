# Бронирование переговорок

Сотрудник ищет комнату по оборудованию, смотрит свободные интервалы и создаёт бронь. На подтверждение есть 15 минут. Администратор добавляет переговорки и меняет их оснащение.

[Задание](https://github.com/StripedMiha/final-project) | [Контракт](openapi.yaml) | [Принятые решения](DECISIONS.md)

## Запуск

Нужны Docker Compose v2 и свободные порты 8000 и 9000. В PowerShell из корня проекта выполните команды ниже. Первая создаёт локальный пароль только при отсутствии `.env`.

```powershell
if (!(Test-Path .env)) { "POSTGRES_PASSWORD=$([guid]::NewGuid().ToString('N'))" | Set-Content .env -Encoding ascii }
docker compose up --build -d --wait
curl.exe http://localhost:8000/api/v1/health
```

В Linux вместо первой команды выполните `test -f .env || echo "POSTGRES_PASSWORD=$(openssl rand -hex 24)" > .env`. Для ручной настройки используйте [.env.example](.env.example). При повторном запуске сохраните прежний пароль тома PostgreSQL.

API применяет миграции Alembic и создаёт учебные аккаунты. Повторный запуск сохраняет данные. Остановка — `docker compose down`.

## Пример

Откройте [Swagger UI](http://localhost:8000/docs). Вызовите `POST /auth/token` с полями `username` и `password`. Для учебных аккаунтов пароль совпадает с логином с суффиксом `-secret`. В Authorize вставьте значение `access_token`.

1. Под `admin` создайте комнату через `POST /resources` с телом `{"name":"Нева","capacity":6}`. Сохраните её `id`.
2. В `POST /resources/{resource_id}/equipment` укажите этот номер и `{"kind":"projector"}`. Доступны также `board` и `video`.
3. Под `alice` запросите `GET /resources?equipment=projector`. Для выбранной комнаты проверьте `GET /resources/{resource_id}/availability?date=YYYY-MM-DD`.
4. Создайте бронь через `POST /bookings`. Укажите `resource_id`, `starts_at` и `ends_at` с часовым поясом. Выберите будущий будний день, например с 10:00 до 11:00 по Москве. Для заголовка `Idempotency-Key` сгенерируйте UUID командой `[guid]::NewGuid()`.
5. Подтвердите бронь через `POST /bookings/{booking_id}/confirm`. Попытка убрать проектор под `admin` вернёт `409 EQUIPMENT_IN_USE`. После отмены через `POST /bookings/{booking_id}/cancel` от имени Alice оборудование можно снять.

## Проверки

Для тестов оставьте календарь Compose по умолчанию. В обычном режиме заглушка считает рабочими понедельник–пятницу. В двух тестах она имитирует сбой и задержку. Запускайте набор последовательно на учебной базе.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\ruff.exe format --check .
```

Проверить ограничение PostgreSQL и фоновую отмену отдельно можно на запущенном стенде. Первый сценарий откатывает транзакцию. Второй создаёт временную комнату и удаляет её после проверки.

```powershell
Get-Content -Raw -Encoding UTF8 tests/overlap.sql | docker compose exec -T db psql -U booking -d booking -v ON_ERROR_STOP=1
Get-Content -Raw -Encoding UTF8 tests/check_expiry.py | docker compose exec -T api python -
```

Пути API начинаются с `/api/v1`. Для другого стенда тесты принимают `BASE_URL` и `CALENDAR_STUB_URL`. Адрес календаря для самого приложения задаёт `CALENDAR_BASE_URL`. Учебные аккаунты и управление заглушкой предназначены только для локального запуска.
