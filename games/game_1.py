import json
from pathlib import Path
from random import choice

from aiogram.types import InlineKeyboardMarkup,InlineKeyboardButton, Message, CallbackQuery
from aiogram import F, Router
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext

from menu import send_main_menu
from database import User, async_session

router = Router()

# клавиатуры
keyboard_start = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="◀️ В меню", callback_data="game1_menu"),
        InlineKeyboardButton(text="Начать", callback_data="game1_play")
    ]
])

keyboard_end = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="🎮 Сыграть ещё раз", callback_data="game1_play")
    ],[
        InlineKeyboardButton(text="◀️ В меню", callback_data="game1_menu")]])

WIN_ELO = 10
LOSS_ELO = 5

BASE_DIR = Path(__file__).resolve().parent
VOPROSI_PATH = BASE_DIR / "voprosi_viktorina.json"

with open(VOPROSI_PATH, "r", encoding="utf-8") as f:
    voprosi_otveti = json.load(f)


class QuizStates(StatesGroup):
    waiting_for_answer = State()


async def start(message: Message):
    await message.answer(
        "Это викторина! Я задаю вопрос, а ты на него отвечаешь.\n"
        "Я только учусь, так что пока не умею понимать изменённые слова.\n"
        "Так что пожалуйста, отвечай в именительном падеже единственного числа :)", reply_markup=keyboard_start)


async def game_vict(message, state):
    vopros = choice(list(voprosi_otveti.keys()))
    otvet = voprosi_otveti[vopros]

    await state.update_data(correct_answer=otvet)
    await state.set_state(QuizStates.waiting_for_answer)

    await message.answer(f"{vopros}\n\nВаш ответ:")


@router.callback_query(F.data == "game1_play")
async def play_callback(callback_query, state):
    await callback_query.answer()
    await game_vict(callback_query.message, state)

@router.message(QuizStates.waiting_for_answer)
async def check_answer(message, state, db_user: User):
    data = await state.get_data()
    correct_answer = data.get("correct_answer")
    is_win = message.text.strip().lower() == correct_answer.lower()

    async with async_session() as session:
        user = await session.get(User, db_user.user_id)
        if user is None:
            await message.answer("Упс, мы не смогли найти твой профиль. Попробуй перезагрузится командой /start.")
            await state.clear()
            return
        user.total_games += 1
        if is_win:
            user.total_wins += 1
            user.total_elo += WIN_ELO
        else:
            user.total_elo -= LOSS_ELO
        await session.commit()
        new_elo = user.total_elo

    if is_win:
        await message.answer(
            f"Правильно! Умничка)\n\nТы получил {WIN_ELO} очков\nВсего: {new_elo}", reply_markup=keyboard_end)
    else:
        await message.answer(f"Неправильно!\nОтвет: {correct_answer}\n\nТы потерял {LOSS_ELO} очков\nСейчас у тебя: {new_elo}", reply_markup=keyboard_end)
    await state.clear()

@router.callback_query(F.data == "game1_menu")
async def menu_callback(callback_query, state):
    await state.clear()
    user_msg = callback_query.from_user
    await send_main_menu(callback_query.message, user_msg.first_name, user_id=user_msg.id, username=user_msg.username)