"""Содержит все используемые клавиутуры"""

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

KEYBOARD_HELP = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="◀️ В меню", callback_data="back_to_menu")]
])

KEYBOARD_GAMES = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="Викторина", callback_data="game_1"),
        InlineKeyboardButton(text="Виселица", callback_data="game_2"),
    ],[
        InlineKeyboardButton(text="Крестики-Нолики", callback_data="game_3"),
        InlineKeyboardButton(text="Угадай предмет", callback_data="game_4"),
    ],[
        InlineKeyboardButton(text="💡 Чего я не знаю?", callback_data="recommend"),
    ],[
        InlineKeyboardButton(text="◀️ В меню", callback_data="back_to_menu")
    ],
])

KEYBOARD_RECOMMEND = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="✅ Ответить на вопрос", callback_data="try_recommendation")],
    [InlineKeyboardButton(text="◀️ В меню", callback_data="back_to_menu")],
])

KEYBOARD_MENU = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="🎮 Играть", callback_data="games_list"),
        InlineKeyboardButton(text="🏆 Рейтинг", callback_data="leaderboard")
    ],[
        InlineKeyboardButton(text="👤 Мой профиль", callback_data="profile"),
        InlineKeyboardButton(text="❓ Помощь", callback_data="help")
    ]
])


def KEYBOARD_PROFILE(user):
    toggle_text = "Показать юзернейм" if user.hide_username else "Скрыть юзернейм"
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=toggle_text, callback_data="toggle_hide_username")],
        [InlineKeyboardButton(text="◀️ В меню", callback_data="back_to_menu")],
    ])

def KEYBOARD_LEADERBOARD(page):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="◀️ Назад", callback_data=f"lb:page:{page - 1}"),
            InlineKeyboardButton(text="Вперёд ▶️", callback_data=f"lb:page:{page + 1}"),
        ],[
            InlineKeyboardButton(text="◀️ В меню", callback_data="back_to_menu")
        ]
    ])