# HelpDesk Lite

Запуск после установки зависимостей из `requirements.txt` — `python -m uvicorn starter:app`. Документация доступна на http://127.0.0.1:8000/docs. Данные хранятся в одном процессе до его перезапуска.

`POST /tickets` принимает непустой `title` и необязательные `description`, `assignee`, `priority`. Приоритеты по возрастанию — `low`, `normal` (по умолчанию), `high`, `urgent`. Сервер назначает `id`, `created_at` в UTC и статус `open`, возвращает тикет с кодом 201.

`GET /tickets` возвращает `items`, `total`, `page` и `page_size`. Сначала сортируется весь список по `created_at` или `priority` в порядке `asc` или `desc`. По умолчанию первыми идут новые тикеты. Нумерация с 1, на странице по умолчанию 5 тикетов, максимум 20.

`GET /tickets/{ticket_id}` возвращает тикет, `DELETE` по тому же адресу удаляет его и возвращает 204 без тела.

`PATCH /tickets/{ticket_id}` меняет только переданные поля. У `description` и `assignee` значение `null` очищает поле. Для `priority` и `status` оно запрещено. Повтор текущего статуса ничего не меняет.

| Статус | Куда можно перейти |
| --- | --- |
| open | in_progress |
| in_progress | open, resolved |
| resolved | in_progress, closed |
| closed | Переходов нет |

Отсутствующий тикет даёт 404, запрещённый переход — 409 без изменения остальных полей. Причина указана в `detail`. Ошибки валидации дают 422.

Для запуска тестов выполните `python -m pip install -r requirements-dev.txt` и `python -m pytest -q`.
