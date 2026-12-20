from pathlib import Path
from random import choice

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile
from aiogram import F, Router
from aiogram.fsm.state import State, StatesGroup

from menu import send_main_menu
from database import async_session, get_or_create_user, update_stats
from games.game_control import try_exit, GAME_ELO, is_exit_request
from utils import normalize_text

router = Router()

keyboard_start = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="◀️ В меню", callback_data="game2_menu"),
        InlineKeyboardButton(text="Начать", callback_data="game2_play"),
    ]
])

keyboard_menu = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="🎮 Сыграть ещё раз", callback_data="game2_play")],
    [InlineKeyboardButton(text="◀️ В меню", callback_data="game2_menu")],
])

WIN_ELO, LOSS_ELO = GAME_ELO[2]
WORD_BONUS = int(WIN_ELO * 1.5)  # за угадывание целого слова
MAX_WRONG = 9

BASE_DIR = Path(__file__).resolve().parent
HANGMAN_PATH = BASE_DIR / "rus_words.txt"

IMG_DIR = Path(__file__).resolve().parent.parent
GAME_2_IMAGE = IMG_DIR / "img" / "game_2.jpg"
image = FSInputFile(GAME_2_IMAGE)

try:
    with open(HANGMAN_PATH, "r", encoding="utf-8") as f:
        rus_words = [w.strip().lower() for w in f.read().splitlines() if w.strip()]
except FileNotFoundError:
    rus_words = []


class HangmanStates(StatesGroup):
    waiting_for_answer = State()


def _view(secret, wrong):
    return f"`{' '.join(secret)}`\n\nОшибок: {wrong}/{MAX_WRONG}"


async def start(message):
    await message.answer_photo(
        image,
        caption="Это виселица! Я загадываю слово, а ты пытаешься угадать его.\n"
                f"Назови букву или сразу всё слово. Даётся {MAX_WRONG} ошибок.",
        reply_markup=keyboard_start,
    )


async def start_round(message, state):
    """Начинает новый раунд"""
    if not rus_words:
        await message.answer("Слова не найдены :(")
        return

    word = choice(rus_words)
    util_word = word
    secret = list("_" * len(word))

    await state.update_data(
        word=word,
        util_word=util_word,
        secret=secret,
        used_letters=[],
        wrong=0,
        game_id=2,
    )
    await state.set_state(HangmanStates.waiting_for_answer)
    await message.answer(
        f"Я загадал слово из {len(word)} букв:\n{_view(secret, 0)}\n\nВведи букву:",
        parse_mode="Markdown",
    )


async def _record_win(message, user_id, username, amount):
    async with async_session() as session:
        await get_or_create_user(session, user_id, username)
        await update_stats(session, user_id, amount, LOSS_ELO, True)
        await session.commit()


async def _record_loss(message, user_id, username):
    async with async_session() as session:
        await get_or_create_user(session, user_id, username)
        await update_stats(session, user_id, WIN_ELO, LOSS_ELO, False)
        await session.commit()


async def _lose(message, state, word, user_id, username):
    await _record_loss(message, user_id, username)
    await message.answer(
        f"💀 Ты исчерпал все {MAX_WRONG} ошибок. Я загадывал слово: **{word.capitalize()}**\n\n"
        f"Начислено -{LOSS_ELO} очков",
        reply_markup=keyboard_menu,
        parse_mode="Markdown",
    )
    await state.clear()


@router.callback_query(F.data == "game2_play")
async def game_hang(callback_query, state):
    await callback_query.answer()
    data = await state.get_data()
    if data.get("game_id") not in (None, 2):
        if await try_exit(state, callback_query.message):
            return
    await start_round(callback_query.message, state)


@router.message(HangmanStates.waiting_for_answer, F.text)
async def process_letter(message, state):
    if message.text.startswith("/"):
        return

    if is_exit_request(message.text):
        if await try_exit(state, message):
            return
        await state.clear()
        await message.answer("Выходим из виселицы...")
        return

    user_id = message.from_user.id
    username = message.from_user.username

    data = await state.get_data()
    word = data["word"]
    util_word = data["util_word"]
    secret = data["secret"]
    used_letters = data.get("used_letters", [])
    wrong = data.get("wrong", 0)

    us_in = normalize_text(message.text)
    if not us_in:
        await message.answer("Пожалуйста, введи букву или слово")
        return

    # попытка угадать всё слово
    if len(us_in) > 1:
        if us_in == word:
            await _record_win(message, user_id, username, WORD_BONUS)
            await message.answer(
                f"🎉 Ты угадал всё слово! Я загадывал слово: **{word.capitalize()}**\n\n"
                f"Тебе начислено +{WORD_BONUS} очков (1.5x за целое слово)",
                reply_markup=keyboard_menu,
                parse_mode="Markdown",
            )
            await state.clear()
            return

        wrong += 1
        if wrong >= MAX_WRONG:
            await _lose(message, state, word, user_id, username)
            return
        await state.update_data(wrong=wrong)
        await message.answer(
            f"Неверно ❌ Это не загаданное слово.\n\n"
            f"Слово выглядит так:\n{_view(secret, wrong)}\n\nПопробуй ещё:",
            parse_mode="Markdown",
        )
        return

    us_in = us_in[0]

    if us_in in used_letters:
        await message.answer("Ты уже использовал эту букву! Попробуй другую.")
        return

    used_letters.append(us_in)

    if us_in in word:
        for _ in range(word.count(us_in)):
            secret[util_word.index(us_in)] = us_in
            util_word = util_word.replace(us_in, "0", 1)

        if "".join(secret) == word:
            await _record_win(message, user_id, username, WIN_ELO)
            await message.answer(
                f"🎉 Ты угадал всё слово! Это было слово: **{word.capitalize()}**\n\n"
                f"Тебе начислено +{WIN_ELO} очков",
                reply_markup=keyboard_menu,
                parse_mode="Markdown",
            )
            await state.clear()
        else:
            await state.update_data(
                util_word=util_word, secret=secret,
                used_letters=used_letters, wrong=wrong,
            )
            await message.answer(
                f"Ты угадал букву!\n\nТеперь слово выглядит так:\n{_view(secret, wrong)}\n\n"
                f"Введи следующую букву или слово целиком:",
                parse_mode="Markdown",
            )
    else:
        wrong += 1
        if wrong >= MAX_WRONG:
            await _lose(message, state, word, user_id, username)
            return
        await state.update_data(used_letters=used_letters, wrong=wrong)
        await message.answer(
            f"Не угадал ❌\n\nСлово выглядит так:\n{_view(secret, wrong)}\n\n"
            f"Попробуй другую букву или слово целиком:",
            parse_mode="Markdown",
        )


@router.callback_query(F.data == "game2_menu")
async def go_to_menu(callback_query, state):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return

    await state.clear()
    user_msg = callback_query.from_user
    await send_main_menu(callback_query.message, user_msg.first_name, user_id=user_msg.id, username=user_msg.username)