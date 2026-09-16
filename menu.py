from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile
from pathlib import Path

from database import async_session, update_username


keyboard_menu = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="🎮 Играть", callback_data="games_list"),
        InlineKeyboardButton(text="🏆 Рейтинг", callback_data="leaderboard")
    ],
    [
        InlineKeyboardButton(text="👤 Профиль", callback_data="profile"),
        InlineKeyboardButton(text="🎁 Достижения", callback_data="achievements")
    ],
    [
        InlineKeyboardButton(text="👤 Мой профиль", callback_data="profile"),
        InlineKeyboardButton(text="❓ Помощь", callback_data="help")
    ]
])


def get_main_menu_text(first_name):
    return f'''
👋 Привет, {first_name}!

Я — GameBot, твой карманный игровой автомат.
Меня почти невозможно обыграть, но вдруг у тебя получится :)

Выигрывай, зарабатывай очки и поднимайся в таблице лидеров!

Что будем делать?
'''


async def send_main_menu(message_or_callback_message, first_name, user_id, username: str | None = None):
    if user_id is not None: #исправить
        async with async_session() as session:
            await update_username(session, user_id, username)

    BASE_DIR = Path(__file__).resolve().parent
    MENU_IMAGE = BASE_DIR / "img" / "menu.jpg"
    image = FSInputFile(MENU_IMAGE)
    await message_or_callback_message.answer_photo(
        image,
        caption=get_main_menu_text(first_name),
        reply_markup=keyboard_menu,
    )