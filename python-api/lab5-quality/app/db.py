"""Подключение к базе. Уже реализовано, менять не нужно."""

import os

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# Значение по умолчанию нужно только для того, чтобы модуль импортировался
# в unit-тестах без реальной базы. Соединение с этим адресом не открывается,
# пока кто-то не вызовет engine.connect() или не выполнит запрос.
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+psycopg2://localhost/placeholder")

engine = create_engine(DATABASE_URL, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
Base = declarative_base()


def get_session():
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
