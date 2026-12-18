#!/bin/sh
# TODO: set -e, чтобы контейнер падал с ошибкой, если миграции не применились

# TODO: python -m alembic upgrade head
#  (именно через "python -m", иначе консольный скрипт alembic не увидит
#  пакет app в рабочей директории и упадёт с ModuleNotFoundError)

# TODO: exec uvicorn app.api:app --host 0.0.0.0 --port 8000
