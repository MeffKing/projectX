from pathlib import Path
from typing import Optional, List

from sqlalchemy import BigInteger, Integer, String, select
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# /databasee/bot.db 
DB_PATH = Path(__file__).resolve().parent / "bot.db"
DATABASE_URL = f"sqlite+aiosqlite:///{DB_PATH}"

engine = create_async_engine(DATABASE_URL, echo=False)
async_session = async_sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False)

class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    username: Mapped[Optional[str]] = mapped_column(String(64), default=None)
    total_elo: Mapped[int] = mapped_column(Integer, default=800)
    total_wins: Mapped[int] = mapped_column(Integer, default=0)
    total_games: Mapped[int] = mapped_column(Integer, default=0)


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_or_create_user(
    session: AsyncSession, user_id: int, username: Optional[str] = None):
    user = await session.get(User, user_id)
    if user is None:
        user = User(user_id=user_id, username=username)
        session.add(user)
        await session.commit()
        await session.refresh(user)
    return user


async def update_username(session: AsyncSession, user_id, username):
    user = await session.get(User, user_id)
    if user is None:
        user = User(user_id=user_id, username=username)
        session.add(user)
    elif username and user.username != username:
        user.username = username
    await session.commit()
    await session.refresh(user)
    return user


async def get_user(session: AsyncSession, user_id):
    return await session.get(User, user_id)


async def get_top_users(session: AsyncSession, limit: int = 10):
    result = await session.execute(
        select(User).order_by(User.total_elo.desc()).limit(limit))
    return list(result.scalars().all())