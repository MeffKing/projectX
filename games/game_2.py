import json
from pathlib import Path
from random import choice

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram import F, Router
from aiogram.fsm.state import State, StatesGroup

from menu import send_main_menu
from database import async_session, get_or_create_user, update_stats



router = Router()

WIN_ELO=10
LOSS_ELO=5
BASE_DIR = Path(__file__).resolve().parent
HANGMAN_PATH = BASE_DIR / "rus_words.txt"

#клавиатуры
keyboard_start = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="◀️ В меню", callback_data="game2_menu"),
        InlineKeyboardButton(text="Начать", callback_data="game2_play")
    ]
])

keyboard_end = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="🎮 Сыграть ещё раз", callback_data="game2_play")
    ],[
        InlineKeyboardButton(text="◀️ В меню", callback_data="game2_menu")
    ]
])

#подгружаю слова
try:
    with open(HANGMAN_PATH, "r", encoding="utf-8") as f:
        rus_words = f
except FileNotFoundError:
    rus_words=[]




class HangmanStates(StatesGroup):
    waiting_for_answer = State()


async def start(message):
    await message.answer(
        "Это виселица! Я загадываю слово, а ты пытаешься угадать его.\n"
        "Ты можешь называть букву, либо, если уверен в себе, сразу говорить ответ.", reply_markup=keyboard_start)

async def game_hang(message, state):
    if not rus_words:
        await message.answer("Слова не найдены :(")
        return

    word=choice(rus_words)

    await state.update_data(correct_answer=otvet)
    await state.set_state(HangmanStates.waiting_for_answer)

    await message.answer(f"Я загадал слово из {len(word)}\n\nТвоя буква/слово?")




