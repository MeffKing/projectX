"""Общие элементы интерфейса: клавиатуры и отправка изображений."""

from pathlib import Path

from aiogram.types import (
    FSInputFile,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InputMediaPhoto,
)

BASE_DIR = Path(__file__).resolve().parent
IMAGE_DIR = BASE_DIR / "img"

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
        InlineKeyboardButton(text="Угадай предмет", callback_data="game_4"),
    ],
    [
        InlineKeyboardButton(text="💡 Посоветуй", callback_data="recommend"),
    ],
    [
        InlineKeyboardButton(text="◀️ В меню", callback_data="back_to_menu")
    ],
])


def image_path(image_name: str) -> Path:
    """Путь к картинке с понятным именем: img/<image_name>.jpg."""
    return IMAGE_DIR / f"{image_name}.jpg"


async def send_image(message, caption, image_name, reply_markup=None, edit=False):
    """Отправляет (или редактирует) сообщение с нужной картинкой."""
    media = FSInputFile(image_path(image_name))
    if edit:
        await message.edit_media(
            InputMediaPhoto(media=media, caption=caption),
            reply_markup=reply_markup,
        )
    else:
        await message.answer_photo(media, caption=caption, reply_markup=reply_markup)
