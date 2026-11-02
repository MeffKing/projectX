from pathlib import Path
from random import choice

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile
from aiogram import F, Router
from aiogram.fsm.state import State, StatesGroup

from menu import send_main_menu
from database import async_session, get_or_create_user, update_stats
from games.game_control import try_exit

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

WIN_ELO = 10
LOSS_ELO = 5
WORD_BONUS = int(WIN_ELO * 1.5)  #за угадывание целого слова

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


async def start(message):
    await message.answer_photo(image,
        caption="Это виселица! Я загадываю слово, а ты пытаешься угадать его.\n"
                "Ты называешь букву, а я говорю, есть ли она в слове.", reply_markup=keyboard_start)


@router.callback_query(F.data == "game2_play")
async def game_hang(callback_query, state):
    await callback_query.answer()

    if await try_exit(state, callback_query.message):
        return

    if not rus_words:
        await callback_query.message.answer("Слова не найдены :(")
        return

    word = choice(rus_words)
    util_word = word
    secret = list('_' * len(word))

    await state.update_data(
        word=word,
        util_word=util_word,
        secret=secret,
        used_letters=[],
        game_id=2,
    )
    await state.set_state(HangmanStates.waiting_for_answer)

    hidden_word = " ".join(secret)
    await callback_query.message.answer(f"Я загадал слово из {len(word)} букв:\n`{hidden_word}`\n\nВведи букву:",parse_mode="Markdown")


@router.message(HangmanStates.waiting_for_answer, F.text)
async def process_letter(message, state):
    # игнорируем команды
    if message.text.startswith("/"):
        return

    data = await state.get_data()
    word = data['word']
    util_word = data['util_word']
    secret = data['secret']
    used_letters = data.get('used_letters', [])

    us_in = message.text.lower().strip()

    if not us_in:
        await message.answer("Пожалуйста, введи букву или слово")
        return

    # попытка угадать всё слово
    if len(us_in) > 1:
        if us_in == word:
            word_capitalized = word.capitalize()
            await message.answer(
                f"🎉 Ты угадал всё слово! Я загадывал слово: **{word_capitalized}**\n\n"
                f"Тебе начислено +{WORD_BONUS} ELO\n"
                f"Ты получаешь 1.5x эло за ввод целого слова",
                reply_markup=keyboard_menu, parse_mode="Markdown",
            )

            async with async_session() as session:
                await get_or_create_user(session, message.from_user.id, message.from_user.username)
                await update_stats(session, message.from_user.id, WORD_BONUS, LOSS_ELO, True)
                await session.commit()

            await state.clear()
            return
        else:
            hidden_word = "".join(secret).capitalize()
            await message.answer(
                f"Неверно ❌ Это не загаданное слово.\n\n"
                f"Слово всё ещё выглядит так:\n`{hidden_word}`\n\n"
                f"Попробуй букву или другое слово:",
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
            util_word = util_word.replace(us_in, '0', 1)

        is_win = "".join(secret) == word

        if is_win:
            word_capitalized = "".join(secret).capitalize()
            await message.answer(
                f"🎉 Ты угадал всё слово! Это было слово: **{word_capitalized}**\n\n"
                f"Тебе начислено +{WIN_ELO} ELO",
                reply_markup=keyboard_menu, parse_mode="Markdown",
            )

            async with async_session() as session:
                await get_or_create_user(session, message.from_user.id, message.from_user.username)
                await update_stats(session, message.from_user.id, WIN_ELO, LOSS_ELO, is_win)
                await session.commit()

            await state.clear()
        else:
            await state.update_data(util_word=util_word, secret=secret, used_letters=used_letters)
            hidden_word = "".join(secret).capitalize()
            await message.answer(
                f"Ты угадал букву!\n\nТеперь твоё слово выглядит так:\n`{hidden_word}`\n\n"
                f"Введи следующую букву или слово целиком:",
                parse_mode="Markdown",
            )
    else:
        await state.update_data(used_letters=used_letters)
        hidden_word = "".join(secret).capitalize()
        await message.answer(
            f"Не угадал ❌\n\nСлово всё ещё выглядит так:\n`{hidden_word}`\n\n"
            f"Попробуй другую букву или слово целиком:", parse_mode="Markdown",
        )


@router.callback_query(F.data == "game2_menu")
async def go_to_menu(callback_query, state):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return

    await state.clear()
    user_msg = callback_query.from_user
    await send_main_menu(callback_query.message, user_msg.first_name, user_id=user_msg.id, username=user_msg.username)