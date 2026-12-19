"""Форматирование профиля пользователя."""

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def KEYBOARD_PROFILE(user):
    toggle_text = "Показать юзернейм" if user.hide_username else "Скрыть юзернейм"
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=toggle_text, callback_data="toggle_hide_username")],
        [InlineKeyboardButton(text="◀️ В меню", callback_data="back_to_menu")],
    ])


def format_profile(user):
    winrate = 100 * user.total_wins / user.total_games if user.total_games else 0.0
    name = user.username or f"id{user.user_id}"
    hide_status = "Вкл 🔒" if user.hide_username else "Выкл 🔓"
    return (f"👤 Профиль пользователя @{name}\n\n"
            f"🆔 ID: {user.user_id}\n"
            f"Очки: {user.total_elo}\n"
            f"Побед: {user.total_wins}\n"
            f"Игр сыграно: {user.total_games}\n"
            f"Винрейт: {winrate:.1f}%\n"
            f"Скрытие юзернейма в топе: {hide_status}")
