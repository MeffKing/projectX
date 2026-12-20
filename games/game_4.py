"""Игра «Угадай предмет».

Бот загадывает бытовой предмет из games/predmeti.json. Игрок задаёт вопросы,
на которые бот отвечает «да/нет», берёт общие подсказки и называет предмет.
Подсказки формулируются через общие признаки и не выдают название.
"""

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile
from aiogram import F, Router
from aiogram.fsm.state import State, StatesGroup
from pathlib import Path

from menu import send_main_menu
from utils import normalize_text
from database import async_session, get_or_create_user, update_stats
from games.game_control import try_exit, GAME_ELO, is_exit_request
from games.guess_object import GENERIC_EXAMPLES, TAG_LABELS, answer_question, find_object, random_object
from games.nlu import parse_question, resolve

router = Router()

MAX_QUESTIONS = 12
WIN_ELO, LOSS_ELO = GAME_ELO[4]

IMG_DIR = Path(__file__).resolve().parent.parent
GAME_4_IMAGE = IMG_DIR / "img" / "game_4.jpg"
image = FSInputFile(GAME_4_IMAGE)

keyboard_start = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="◀️ В меню", callback_data="game4_menu"),
        InlineKeyboardButton(text="Начать", callback_data="game4_play"),
    ]
])

keyboard_end = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="🎮 Сыграть ещё раз", callback_data="game4_play")],
    [InlineKeyboardButton(text="◀️ В меню", callback_data="game4_menu")],
])

keyboard_question = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="💡 Подсказка", callback_data="game4_hint"),
        InlineKeyboardButton(text="🎯 Я знаю ответ", callback_data="game4_guess"),
    ],
    [
        InlineKeyboardButton(text="◀️ В меню", callback_data="game4_menu"),
    ],
])

class Game4States(StatesGroup):
    waiting_for_answer = State()


def _status(left: int, revealed: list) -> str:
    shown = "\n".join(f"• {hint}" for hint in revealed) if revealed else "-"
    return f"Осталось вопросов: {left}/{MAX_QUESTIONS}\nОткрытые подсказки:\n{shown}"


async def start(message):
    await message.answer_photo(
        image,
        caption="🎯 Угадай предмет!\n\n"
                "Я загадал обычный предмет. Задавай вопросы, на которые я отвечаю "
                f"«да» или «нет». У тебя {MAX_QUESTIONS} вопросов и кнопки подсказок.\n\n"
                "Примеры: «Это мебель?», «Оно на кухне?», «Оно круглое?»",
        reply_markup=keyboard_start,
    )


async def start_round(message, state):
    """Начинает раунд; вызывается и кнопкой, и распознавателем намерений."""
    obj = random_object()
    if obj is None:
        await message.answer("База предметов пуста :(")
        return

    await state.update_data(
        object=obj,
        left=MAX_QUESTIONS,
        revealed=[],
        awaiting_guess=False,
        game_id=4,
    )
    await state.set_state(Game4States.waiting_for_answer)
    await message.answer(
        "Я загадал предмет 👇\n\n"
        f"{_status(MAX_QUESTIONS, [])}\n\n"
        f"Примеры вопросов:\n" + "\n".join(f"• {item}" for item in GENERIC_EXAMPLES[:3]),
        reply_markup=keyboard_question,
    )


async def _record(user_id, username, won):
    """Вносит изменения в базу данных"""
    async with async_session() as session:
        await get_or_create_user(session, user_id, username)
        await update_stats(session, user_id, WIN_ELO, LOSS_ELO, won)
        await session.commit()


async def _finish(message, state, obj, won, user_id, username):
    """Завершает игру с победой"""
    await _record(user_id, username, won)
    name = obj.get("name", "неизвестный предмет")
    description = obj.get("description", "обычный предмет")
    if won:
        text = f"🎉 Верно! Это {name.lower()} - {description}.\n\nТы получил +{WIN_ELO} очков"
    else:
        text = (f"🏁 Раунд окончен. Я загадал: {name.lower()} - {description}.\n\n"
                f"Начислено -{LOSS_ELO} очков. Попробуй ещё раз!")
    await message.answer(text, reply_markup=keyboard_end)
    await state.clear()


@router.callback_query(F.data == "game4_play")
async def play_callback(callback_query, state):
    await callback_query.answer()
    data = await state.get_data()
    if data.get("game_id") not in (None, 4):
        if await try_exit(state, callback_query.message):
            return
    await start_round(callback_query.message, state)


@router.callback_query(F.data == "game4_hint")
async def hint_callback(callback_query, state, user_id, username):
    await callback_query.answer()

    data = await state.get_data()
    obj = data.get("object")
    if obj is None:
        return

    revealed = list(data.get("revealed", []))
    unseen = [
        TAG_LABELS[tag] for tag in obj.get("tags", [])
        if tag in TAG_LABELS and TAG_LABELS[tag] not in revealed
    ]

    if not unseen:
        await callback_query.message.answer(
            "💡 Больше подсказок нет — попробуй угадать предмет или задай вопрос."
        )
        return

    left = data.get("left", MAX_QUESTIONS) - 1
    if left < 0:
        await _finish(callback_query.message, state, obj, False, user_id, username)
        return

    revealed.append(unseen[0])
    await state.update_data(left=left, revealed=revealed)
    await callback_query.message.answer(
        f"💡 Подсказка: {unseen[0]}.\n\n{_status(left, revealed)}",
        reply_markup=keyboard_question,
    )
    if left <= 0:
        await _finish(callback_query.message, state, obj, False, user_id, username)


@router.callback_query(F.data == "game4_guess")
async def guess_callback(callback_query, state):
    await callback_query.answer()
    data = await state.get_data()
    if data.get("object") is None:
        return

    await state.update_data(awaiting_guess=True)
    await callback_query.message.answer(
        "Напиши название предмета, который ты задумал(а). "
        "Можно просто «это стул» или «сдаюсь»."
    )


@router.message(Game4States.waiting_for_answer, F.text)
async def process_answer(message, state, user_id, username):
    """Обработка признака или попытки сдаться"""
    text = message.text
    if text.startswith("/"):
        return

    if is_exit_request(text):
        if await try_exit(state, message):
            return
        await state.clear()
        await message.answer("Выходим из игры...")
        return

    data = await state.get_data()
    obj = data.get("object")
    if obj is None:
        return

    normalized = normalize_text(text)
    parsed = await parse_question(text)
    intent = parsed.get("intent") if parsed else None

    if normalized in ("сдаюсь", "не знаю", "сдаю") or intent == "give_up":
        await _finish(message, state, obj, False, user_id, username)
        return

    guess_text = None
    if intent == "guess":
        guess_text = parsed.get("guess") or ""
    elif intent != "ask":
        guess_prefixes = (
            "это ", "этот ", "эта ", "я думаю ", "ответ ",
            "кажется, это ", "наверное, это ", "по-моему, это ",
        )
        candidate = normalized
        for prefix in guess_prefixes:
            if candidate.startswith(prefix):
                candidate = candidate[len(prefix):]
                break

        exact = find_object(candidate) or find_object(normalized)
        want_guess = bool(data.get("awaiting_guess")) or candidate != normalized or exact is not None

        # Если после кнопки «я знаю ответ» игрок всё же задал вопрос - это вопрос
        if want_guess and "?" in text and exact is None:
            want_guess = False
            await state.update_data(awaiting_guess=False)
        if want_guess:
            guess_text = candidate

    if guess_text:
        guess = find_object(guess_text)
        if guess is not None and guess.get("name") == obj.get("name"):
            await _finish(message, state, obj, True, user_id, username)
            return

        left = data.get("left", MAX_QUESTIONS) - 1
        if left <= 0:
            await _finish(message, state, obj, False, user_id, username)
            return
        await state.update_data(left=left, awaiting_guess=False)
        await message.answer(
            f"Не угадал ❌ Попробуй ещё.\n\n{_status(left, data.get('revealed', []))}",
            reply_markup=keyboard_question,
        )
        return

    if data.get("awaiting_guess"):
        await state.update_data(awaiting_guess=False)

    verdict = resolve(obj, parsed) if parsed else None
    if verdict is None:
        fallback = answer_question(obj, text)
        if fallback is not None:
            verdict = "yes" if fallback["answer"] else "no"

    if verdict is None:
        sample = "\n".join(f"• {item}" for item in GENERIC_EXAMPLES)
        await message.answer(
            "Не понял признак 🤔 Спроси по-другому. Вот общие примеры:\n"
            f"{sample}\n\nНапример: «Оно деревянное?», «На нём можно сидеть?»"
        )
        return

    left = data.get("left", MAX_QUESTIONS) - 1
    if left < 0:
        await _finish(message, state, obj, False, user_id, username)
        return

    await state.update_data(left=left)
    yes = "Да ✅" if verdict == "yes" else "Нет ❌"
    await message.answer(f"{yes}\n\n{_status(left, data.get('revealed', []))}")
    if left <= 0:
        await _finish(message, state, obj, False, user_id, username)


@router.callback_query(F.data == "game4_menu")
async def go_to_menu(callback_query, state):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return

    await state.clear()
    user_msg = callback_query.from_user
    await send_main_menu(callback_query.message, user_msg.first_name, user_id=user_msg.id, username=user_msg.username)