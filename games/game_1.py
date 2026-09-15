import json
from pathlib import Path
from random import choice
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, Message, CallbackQuery, FSInputFile
from aiogram import F, Router
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from menu import send_main_menu

router = Router()

# клавиатуры
keyboard_start = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="◀️ В меню", callback_data="game1_menu"),
        InlineKeyboardButton(text="Начать", callback_data="game1_play")
    ]
])

keyboard_end = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="◀️ В меню", callback_data="game1_menu"),
        InlineKeyboardButton(text="🎮 Сыграть ещё раз", callback_data="game1_play")
    ]
])

BASE_DIR = Path(__file__).resolve().parent
VOPROSI_PATH = BASE_DIR / "voprosi_viktorina.json"

with open(VOPROSI_PATH, "r", encoding="utf-8") as f:
    voprosi_otveti = json.load(f)


class QuizStates(StatesGroup):
    waiting_for_answer = State()


async def start(message: Message):
    await message.answer(
        "Это викторина! Я задаю вопрос, а ты на него отвечаешь.\n"
        "Я только учусь, так что пока не умею понимать изменённые слова. "
        "Пожалуйста, пиши в именительном падеже единственного числа :)",
        reply_markup=keyboard_start
    )


async def game_vict(message: Message, state: FSMContext):
    vopros = choice(list(voprosi_otveti.keys()))
    otvet = voprosi_otveti[vopros]

    await state.update_data(correct_answer=otvet)
    await state.set_state(QuizStates.waiting_for_answer)

    await message.answer(f"{vopros}\n\nВаш ответ:")


@router.callback_query(F.data == "game1_play")
async def play_callback(callback_query: CallbackQuery, state: FSMContext):
    await callback_query.answer()
    await game_vict(callback_query.message, state)


@router.message(QuizStates.waiting_for_answer)
async def check_answer(message: Message, state: FSMContext):
    data = await state.get_data()
    correct_answer = data.get("correct_answer")

    if message.text.strip().lower() == correct_answer.lower():
        await message.answer("Правильно! Умничка)", reply_markup=keyboard_end)
    else:
        await message.answer(f"Неправильно!\nОтвет: {correct_answer}", reply_markup=keyboard_end)

    await state.clear()


@router.callback_query(F.data == "game1_menu")
async def menu_callback(callback_query: CallbackQuery, state: FSMContext):
    await send_main_menu(callback_query.message, callback_query.message.from_user.first_name)