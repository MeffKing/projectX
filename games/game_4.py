"""Игра «Угадай по подсказкам» — простой вывод по базе знаний.

Бот задумывает объект из games/knowledge_base.json. Игрок задаёт вопросы,
на которые бот отвечает «да/нет», иногда берёт подсказку и в итоге называет объект.
"""

from random import choice

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile
from aiogram import F, Router
from aiogram.fsm.state import State, StatesGroup
from pathlib import Path

from menu import send_main_menu
from database import async_session, get_or_create_user, update_stats
from games.game_control import try_exit, GAME_ELO
from games.knowledge import entities, find_property, find_entity, normalize_text

router = Router()

MAX_QUESTIONS = 12
WIN_ELO, LOSS_ELO = GAME_ELO[4]

IMG_DIR = Path(__file__).resolve().parent.parent
GAME_4_IMAGE = IMG_DIR / "img" / "placeholder.png"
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
    shown = "\n".join(f"• {hint}" for hint in revealed) if revealed else "—"
    return f"Осталось вопросов: {left}/{MAX_QUESTIONS}\nОткрытые подсказки:\n{shown}"


async def start(message):
    await message.answer_photo(
        image,
        caption="🎯 Угадай по подсказкам!\n\n"
                "Я задумал объект из базы знаний. Задавай вопросы, на которые я отвечаю "
                f"«да» или «нет». У тебя {MAX_QUESTIONS} вопросов и кнопки подсказок.\n\n"
                "Примеры: «Это металл?», «В его составе есть кислород?», «Есть кольца?»",
        reply_markup=keyboard_start,
    )


async def start_round(message, state):
    """Начинает раунд; вызывается и кнопкой, и распознавателем намерений."""
    if not entities:
        await message.answer("База знаний пуста :(")
        return

    entity = choice(entities)
    await state.update_data(
        entity=entity,
        left=MAX_QUESTIONS,
        revealed=[],
        awaiting_guess=False,
        game_id=4,
    )
    await state.set_state(Game4States.waiting_for_answer)
    await message.answer(
        f"Я задумал объект из темы «{entity.get('topic', 'Разное')}». "
        f"Начинай расспрашивать! 👇\n\n{_status(MAX_QUESTIONS, [])}",
        reply_markup=keyboard_question,
    )


async def _record(user_id, username, won):
    async with async_session() as session:
        await get_or_create_user(session, user_id, username)
        await update_stats(session, user_id, WIN_ELO, LOSS_ELO, won)
        await session.commit()


async def _finish(message, state, entity, won, user_id, username):
    await _record(user_id, username, won)
    name = entity.get("name", "неизвестный объект")
    if won:
        text = (f"🎉 Верно! Это **{name}** — {entity.get('description', 'объект из базы знаний')}.\n\n"
                f"Ты получил +{WIN_ELO} очков")
    else:
        text = (f"🏁 Раунд окончен. Я задумал **{name}** — "
                f"{entity.get('description', 'объект из базы знаний')}.\n\n"
                f"Начислено −{LOSS_ELO} очков. Попробуй ещё раз!")
    await message.answer(text, reply_markup=keyboard_end, parse_mode="Markdown")
    await state.clear()


@router.callback_query(F.data == "game4_play")
async def play_callback(callback_query, state):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return
    await start_round(callback_query.message, state)


@router.callback_query(F.data == "game4_hint")
async def hint_callback(callback_query, state, user_id, username):
    await callback_query.answer()

    data = await state.get_data()
    entity = data.get("entity")
    if entity is None:
        return

    left = data.get("left", MAX_QUESTIONS) - 1
    revealed = list(data.get("revealed", []))
    unseen = [p for p in entity.get("properties", []) if p.get("hint") not in revealed]

    if not unseen or left < 0:
        await _finish(callback_query.message, state, entity, False, user_id, username)
        return

    revealed.append(unseen[0]["hint"])
    await state.update_data(left=left, revealed=revealed)
    await callback_query.message.answer(
        f"💡 Подсказка: {unseen[0]['hint']}\n\n{_status(left, revealed)}",
        reply_markup=keyboard_question,
    )


@router.callback_query(F.data == "game4_guess")
async def guess_callback(callback_query, state):
    await callback_query.answer()

    await state.update_data(awaiting_guess=True)
    await callback_query.message.answer(
        "Напиши название объекта, который ты задумал(а). "
        "Можно просто «это Юпитер» или «сдаюсь»."
    )


@router.message(Game4States.waiting_for_answer, F.text)
async def process_answer(message, state, user_id, username):
    text = message.text
    if text.startswith("/"):
        return

    data = await state.get_data()
    entity = data.get("entity")
    if entity is None:
        return

    normalized = normalize_text(text)
    guess_prefixes = ("это ", "этот ", "эта ", "я думаю ", "ответ ")
    candidate = normalized
    for prefix in guess_prefixes:
        if candidate.startswith(prefix):
            candidate = candidate[len(prefix):]
            break

    exact_guess = find_entity(candidate) or find_entity(normalized)
    want_guess = bool(data.get("awaiting_guess")) or candidate != normalized or exact_guess is not None

    # Если после кнопки «я знаю ответ» игрок всё же задал вопрос — вернёмся к расспросам
    if want_guess and data.get("awaiting_guess") and "?" in text and exact_guess is None:
        want_guess = False
        await state.update_data(awaiting_guess=False)

    if want_guess:
        if normalized in ("сдаюсь", "не знаю", "сдаю"):
            await _finish(message, state, entity, False, user_id, username)
            return

        guess = find_entity(candidate) or find_entity(normalized)
        if guess is not None and guess.get("name") == entity.get("name"):
            await _finish(message, state, entity, True, user_id, username)
            return

        left = data.get("left", MAX_QUESTIONS) - 1
        if left < 0:
            await _finish(message, state, entity, False, user_id, username)
            return
        await state.update_data(left=left, awaiting_guess=False)
        await message.answer(
            f"Не угадал ❌ Попробуй ещё.\n\n{_status(left, data.get('revealed', []))}",
            reply_markup=keyboard_question,
        )
        return

    prop = find_property(entity, text)
    if prop is None:
        examples = entity.get("examples", [])[:4]
        sample = "\n".join(f"• {item}" for item in examples)
        if not sample:
            sample = "• Это планета?\n• Это самая большая?\n• Есть кольца?"
        await message.answer(
            "Не понял признак 🤔 Спроси по-другому. Примеры вопросов про текущий объект:\n"
            f"{sample}\n\nМожно спрашивать и про состав: «В его составе есть кислород?»"
        )
        return

    left = data.get("left", MAX_QUESTIONS) - 1
    if left < 0:
        await _finish(message, state, entity, False, user_id, username)
        return

    await state.update_data(left=left)
    answer = "Да ✅" if prop.get("answer") else "Нет ❌"
    await message.answer(f"{answer}\n\n{_status(left, data.get('revealed', []))}")


@router.callback_query(F.data == "game4_menu")
async def go_to_menu(callback_query, state):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return

    await state.clear()
    user_msg = callback_query.from_user
    await send_main_menu(callback_query.message, user_msg.first_name,
                         user_id=user_msg.id, username=user_msg.username)
