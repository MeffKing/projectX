from pathlib import Path
from typing import Optional

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile
from aiogram import F, Router
from aiogram.fsm.state import State, StatesGroup

from menu import send_main_menu
from database import async_session, get_or_create_user, update_stats, update_topic_stat
from games.game_control import try_exit, GAME_ELO, is_exit_request
from games.knowledge import random_question, answers_match

router = Router()

keyboard_start = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="◀️ В меню", callback_data="game1_menu"),
        InlineKeyboardButton(text="Начать", callback_data="game1_play"),
    ]
])

keyboard_end = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="🎮 Сыграть ещё раз", callback_data="game1_play")],
    [InlineKeyboardButton(text="◀️ В меню", callback_data="game1_menu")],
])

WIN_ELO, LOSS_ELO = GAME_ELO[1]

IMG_DIR = Path(__file__).resolve().parent.parent
GAME_1_IMAGE = IMG_DIR / "img" / "game_1.jpg"
image = FSInputFile(GAME_1_IMAGE)


class QuizStates(StatesGroup):
    waiting_for_answer = State()


async def start(message):
    await message.answer_photo(
        image,
        caption="Это викторина! Я задаю вопрос, а ты на него отвечаешь.\nГотов начинать? 🙂",
        reply_markup=keyboard_start,
    )


async def prepare_question(state, question: dict, recommendation: bool = False):
    """Запоминает вопрос в FSM без отправки сообщения."""
    await state.update_data(
        correct_answer=question.get("answer", ""),
        aliases=question.get("aliases", []),
        topic=question.get("topic", "Разное"),
        explanation=question.get("explanation", ""),
        question_text=question.get("question", ""),
        game_id=1,
        recommendation=recommendation,
    )
    await state.set_state(QuizStates.waiting_for_answer)


async def prepare_recommendation(state, question: dict) -> bool:
    """Делает вопрос из рекомендации активным, чтобы на него можно было ответить сразу."""
    if question is None:
        return False
    await prepare_question(state, question, recommendation=True)
    return True


async def ask_question(message, state, question: Optional[dict] = None):
    """Задаёт вопрос и переводит пользователя в состояние ответа."""
    if question is None:
        question = random_question()
    if question is None:
        await message.answer("Вопросы не найдены :(")
        return

    await prepare_question(state, question)
    await message.answer(f"{question['question']}\n\nВаш ответ:")


async def game_vict(message, state):
    await ask_question(message, state)


@router.callback_query(F.data == "game1_play")
async def play_callback(callback_query, state):
    await callback_query.answer()
    data = await state.get_data()
    if data.get("game_id") not in (None, 1):
        if await try_exit(state, callback_query.message):
            return
    await ask_question(callback_query.message, state)


@router.message(QuizStates.waiting_for_answer)
async def check_answer(message, state, user_id, username: str | None):
    if message.text and message.text.startswith("/"):
        return

    if message.text is None:
        await message.answer("Пока я умею понимать только текст. Напиши ещё раз :)")
        return

    if is_exit_request(message.text):
        if await try_exit(state, message):
            return
        await state.clear()
        await message.answer("Выходим из викторины...")
        return

    data = await state.get_data()
    question = {
        "answer": data.get("correct_answer", ""),
        "aliases": data.get("aliases", []),
    }
    correct_answer = question["answer"]
    is_win = answers_match(message.text, question)

    async with async_session() as session:
        await get_or_create_user(session, user_id, username)
        user = await update_stats(session, user_id, WIN_ELO, LOSS_ELO, is_win)
        if user is None:
            await message.answer("Что-то пошло не так, перезапустите бота /start")
            await state.clear()
            return
        await update_topic_stat(session, user_id, data.get("topic", "Разное"), is_win)
        new_elo = user.total_elo
        await session.commit()

    explanation = data.get("explanation") or ""
    if is_win:
        text = f"Правильно! Умничка)\n\nТы получил {WIN_ELO} очков\nВсего: {new_elo}"
    else:
        text = (
            f"Неправильно!\nОтвет: {correct_answer}\n\n"
            f"Ты потерял {LOSS_ELO} очков\nСейчас у тебя: {new_elo}"
        )
    if explanation:
        text += f"\n\nℹ️ {explanation}"

    await message.answer(text, reply_markup=keyboard_end)
    await state.clear()


@router.callback_query(F.data == "game1_menu")
async def go_to_menu(callback_query, state):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return

    await state.clear()
    user_msg = callback_query.from_user
    await send_main_menu(callback_query.message, user_msg.first_name, user_id=user_msg.id, username=user_msg.username)