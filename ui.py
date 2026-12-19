"""Общие элементы интерфейса: клавиатуры и отправка заглушки-картинки."""

from pathlib import Path

from aiogram.types import (
    FSInputFile,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InputMediaPhoto,
)

BASE_DIR = Path(__file__).resolve().parent
PLACEHOLDER_PATH = BASE_DIR / "img" / "placeholder.png"

KEYBOARD_HELP = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="◀️ В меню", callback_data="back_to_menu")]
])

KEYBOARD_GAMES = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="Викторина", callback_data="game_1"),
        InlineKeyboardButton(text="Виселица", callback_data="game_2"),
    ],
    [
        InlineKeyboardButton(text="Крестики-Нолики", callback_data="game_3"),
        InlineKeyboardButton(text="Угадай по подсказкам", callback_data="game_4"),
    ],
    [
        InlineKeyboardButton(text="◀️ В меню", callback_data="back_to_menu")
    ],
])


async def send_placeholder(message, caption, reply_markup=None, edit=False):
    """Отправляет (или редактирует) сообщение с картинкой-заглушкой."""
    if edit:
        await message.edit_media(
            InputMediaPhoto(media=FSInputFile(PLACEHOLDER_PATH), caption=caption),
            reply_markup=reply_markup,
        )
    else:
        await message.answer_photo(
            FSInputFile(PLACEHOLDER_PATH), caption=caption, reply_markup=reply_markup
        )
