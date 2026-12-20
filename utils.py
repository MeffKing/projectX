"""Содержит вспомогательные функции"""

from pathlib import Path
from aiogram.types import FSInputFile, InputMediaPhoto
from aiogram.fsm.state import State, StatesGroup
import re

class FindStates(StatesGroup):
    waiting_username = State()

BASE_DIR = Path(__file__).resolve().parent
IMAGE_DIR = BASE_DIR / "img"

async def send_image(message, caption, image_name, reply_markup=None, edit=False):
    """Отправляет (или редактирует) сообщение с нужной картинкой"""
    media = FSInputFile(IMAGE_DIR / f"{image_name}.jpg")
    if edit:
        await message.edit_media(InputMediaPhoto(media=media, caption=caption), reply_markup=reply_markup)
    else:
        await message.answer_photo(media, caption=caption, reply_markup=reply_markup)

def format_profile(user):
    """Форматирование профиля пользователя"""
    winrate = 100 * user.total_wins / user.total_games if user.total_games else 0.0
    if user.hide_username or not user.username:
        name = f"id{user.user_id}"
    else:
        name = f"@{user.username}"
    hide_status = "Вкл 🔒" if user.hide_username else "Выкл 🔓"
    return (f"👤 Профиль пользователя {name}\n\n"
            f"🆔 ID: {user.user_id}\n"
            f"Очки: {user.total_elo}\n"
            f"Побед: {user.total_wins}\n"
            f"Игр сыграно: {user.total_games}\n"
            f"Винрейт: {winrate:.1f}%\n"
            f"Скрытие юзернейма в топе: {hide_status}")


def normalize_text(text: str) -> str:
    """Приводит текст к нижнему регистру и убирает лишние пробелы."""
    return re.sub(r"\s+", " ", str(text).lower().replace("ё", "е")).strip()


def contains_word(text: str, word: str) -> bool:
    """Ищет слово целиком, по границам слов."""
    if not word:
        return False
    return re.search(rf"(?<!\w){re.escape(word)}(?!\w)", text) is not None


def contains_keyword(text: str, keyword: str) -> bool:
    """Ищет ключевое слово, отсекая короткие совпадения внутри других слов.

    Например, «год» не должно совпадать с «погода», но должно находиться в «годы».
    """
    if len(keyword) <= 2:
        return contains_word(text, keyword)
    if len(keyword) <= 4:
        return re.search(rf"(?<!\w){re.escape(keyword)}", text) is not None
    return keyword in text


def normalize_answer(text: str) -> str:
    """Нормализует ответ: убирает знаки пунктуации по краям."""
    return normalize_text(text).strip(" .,!?:;-_()[]«»\"'")


def has_negation(text: str) -> bool:
    """Находит отдельные слова «не», «нет», «без» (не путая с «погодой»)."""
    return re.search(r"(?<!\w)(не|нет|без)(?!\w)", text) is not None