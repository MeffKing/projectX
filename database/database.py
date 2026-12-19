from pathlib import Path
from typing import Optional

from sqlalchemy import BigInteger, Boolean, Integer, String, func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# /database/bot.db 
DB_PATH = Path(__file__).resolve().parent / "bot.db"
DATABASE_URL = f"sqlite+aiosqlite:///{DB_PATH}"

engine = create_async_engine(DATABASE_URL, echo=False)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

class Base(DeclarativeBase):  # общий родитель, классы видят друг друга
    pass


class User(Base):
    __tablename__ = "users"

    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    username: Mapped[Optional[str]] = mapped_column(String(64), default=None)
    total_elo: Mapped[int] = mapped_column(Integer, default=800, index=True)
    total_wins: Mapped[int] = mapped_column(Integer, default=0)
    total_games: Mapped[int] = mapped_column(Integer, default=0)
    hide_username: Mapped[bool] = mapped_column(Boolean, default=False)


class UserTopicStat(Base):
    """Статистика по темам - основа для рекомендаций."""

    __tablename__ = "user_topic_stats"

    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    topic: Mapped[str] = mapped_column(String(64), primary_key=True)
    correct: Mapped[int] = mapped_column(Integer, default=0)
    total: Mapped[int] = mapped_column(Integer, default=0)


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_or_create_user(session, user_id, username):
    user = await session.get(User, user_id)
    if user is None:
        user = User(user_id=user_id, username=username)
        session.add(user)
    elif username and user.username != username:
        user.username = username
    await session.commit()
    return user


async def update_stats(session, user_id, win_elo, loss_elo, win):
    user = await session.get(User, user_id)
    if user is None:
        return None
    user.total_games += 1
    if win:
        user.total_wins += 1
        user.total_elo += win_elo
    else:
        user.total_elo = max(0, user.total_elo - loss_elo)
    await session.flush()
    return user

async def hide_username(session, user_id):
    user = await session.get(User, user_id)
    if user is None:
        return None
    user.hide_username = not user.hide_username
    await session.commit()
    return user

async def get_user_by_id(session, user_id):
    return await session.get(User, user_id)

async def get_user_by_username(session, username):
    result = await session.execute(
        select(User).where(func.lower(User.username) == username.lower(), User.hide_username == False))
    return result.scalar_one_or_none()

async def get_top_users(session, limit: int = 10, offset: int = 0):
    result = await session.execute(select(User).order_by(User.total_elo.desc(), User.user_id.asc()).limit(limit).offset(offset))
    return list(result.scalars().all())

async def get_users_count(session):
    result = await session.execute(select(func.count(User.user_id)))
    return result.scalar_one()


async def update_topic_stat(session, user_id: int, topic: str, correct: bool):
    """Учитывает ответ викторины в статистике по теме."""
    stat = await session.get(UserTopicStat, (user_id, topic))
    if stat is None:
        stat = UserTopicStat(user_id=user_id, topic=topic)
        session.add(stat)
    stat.total += 1
    if correct:
        stat.correct += 1
    await session.flush()
    return stat


async def get_topic_stats(session, user_id: int):
    result = await session.execute(
        select(UserTopicStat).where(UserTopicStat.user_id == user_id)
    )
    return list(result.scalars().all())