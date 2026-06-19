from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import text

from app.config import get_settings


class Base(DeclarativeBase):
    pass


settings = get_settings()
engine = create_async_engine(settings.database_url, echo=False)
SessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def get_db_session() -> AsyncSession:
    async with SessionLocal() as session:
        yield session


async def ensure_sqlite_columns() -> None:
    if not settings.database_url.startswith('sqlite'):
        return

    required_columns = {
        'reply_draft': 'TEXT DEFAULT ""',
        'safety_flags': 'TEXT DEFAULT ""',
        'review_status': 'VARCHAR(32) DEFAULT "queued"',
    }

    async with engine.begin() as conn:
        rows = await conn.execute(text('PRAGMA table_info(monitored_items)'))
        existing = {row[1] for row in rows}
        for column, ddl in required_columns.items():
            if column not in existing:
                await conn.execute(text(f'ALTER TABLE monitored_items ADD COLUMN {column} {ddl}'))
