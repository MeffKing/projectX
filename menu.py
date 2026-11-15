from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile, InputMediaPhoto
from pathlib import Path
from database import async_session, get_or_create_user

BASE_DIR = Path(__file__).resolve().parent
MENU_IMAGE_PATH = BASE_DIR / "img" / "menu.jpg"

keyboard_menu = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="🎮 Играть", callback_data="games_list"),
        InlineKeyboardButton(text="🏆 Рейтинг", callback_data="leaderboard")
    ], [
        InlineKeyboardButton(text="👤 Мой профиль", callback_data="profile"),
        InlineKeyboardButton(text="❓ Помощь", callback_data="help")
    ]
])


async def send_main_menu(message_or_callback, first_name, user_id, username=None, edit=False):
    if user_id is not None:
        async with async_session() as session:
            await get_or_create_user(session, user_id, username)

    caption = f'''
👋 Привет, {first_name}!

Я - GameBot, твой карманный игровой автомат.
Меня почти невозможно обыграть, но вдруг у тебя получится :)

Выигрывай, зарабатывай очки и поднимайся в таблице лидеров!

Что будем делать?
'''

    if edit:
        await message_or_callback.edit_media(InputMediaPhoto(media=FSInputFile(MENU_IMAGE_PATH), caption=caption), reply_markup=keyboard_menu)
    else:
        await message_or_callback.answer_photo(FSInputFile(MENU_IMAGE_PATH), caption=caption, reply_markup=keyboard_menu)