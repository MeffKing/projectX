from aiogram.types import FSInputFile, InputMediaPhoto
from pathlib import Path
from database import async_session, get_or_create_user
from keyboars import KEYBOARD_MENU
from texts import MENU_TEXT

BASE_DIR = Path(__file__).resolve().parent
MENU_IMAGE_PATH = BASE_DIR / "img" / "menu.jpg"

async def send_main_menu(message_or_callback, first_name, user_id, username=None, edit=False):
    if user_id is not None:
        async with async_session() as session:
            await get_or_create_user(session, user_id, username)

    if edit:
        await message_or_callback.edit_media(InputMediaPhoto(media=FSInputFile(MENU_IMAGE_PATH), caption=MENU_TEXT(first_name)), reply_markup=KEYBOARD_MENU)
    else:
        await message_or_callback.answer_photo(FSInputFile(MENU_IMAGE_PATH), caption=MENU_TEXT(first_name), reply_markup=KEYBOARD_MENU)