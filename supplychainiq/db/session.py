import os
from functools import lru_cache
from sqlalchemy import create_engine
from sqlalchemy.orm import Session


class DatabaseNotConfigured(RuntimeError):
    pass


@lru_cache
def engine():
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise DatabaseNotConfigured("DATABASE_URL is required")
    return create_engine(url, pool_pre_ping=True)


def get_session():
    with Session(engine()) as session:
        yield session
