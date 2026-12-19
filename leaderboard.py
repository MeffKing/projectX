"""Формирование таблицы лидеров."""

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from database import async_session, get_top_users, get_users_count

PAGE_SIZE = 10


def KEYBOARD_LEADERBOARD(page):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="◀️ Назад", callback_data=f"lb:page:{page - 1}"),
            InlineKeyboardButton(text="Вперёд ▶️", callback_data=f"lb:page:{page + 1}"),
        ], [
            InlineKeyboardButton(text="◀️ В меню", callback_data="back_to_menu")
        ]
    ])


async def build_leaderboard(page: int = 0):
    async with async_session() as session:
        top = await get_top_users(session, limit=PAGE_SIZE, offset=page * PAGE_SIZE)
        total = await get_users_count(session)

    last_page = max(0, (total - 1) // PAGE_SIZE) if total else 0

    if not top:
        text = "🏆 Пока никто не играл :("
    else:
        lines = []
        for i, user in enumerate(top, start=page * PAGE_SIZE + 1):
            name = f"id{user.user_id}" if (user.hide_username or not user.username) else f"@{user.username}"
            lines.append(f"{i}. {name} - {user.total_elo} очков")
        text = f"🏆 Таблица лидеров (стр. {page + 1}/{last_page + 1}):\n\n" + "\n".join(lines)

    return text, KEYBOARD_LEADERBOARD(page)
