import json
from pathlib import Path
from random import choice

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile
from aiogram import F, Router
from aiogram.fsm.state import State, StatesGroup

from menu import send_main_menu
from database import async_session, get_or_create_user, update_stats

router = Router()

# Клавиатуры
keyboard_start = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="◀️ В меню", callback_data="game2_menu"),
        InlineKeyboardButton(text="Начать", callback_data="game2_play")
    ]
])

keyboard_end = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="🎮 Сыграть ещё раз", callback_data="game2_play")
    ], [
        InlineKeyboardButton(text="◀️ В меню", callback_data="game2_menu")
    ]
])

WIN_ELO = 10
LOSS_ELO = 5
BASE_DIR = Path(__file__).resolve().parent
HANGMAN_PATH = BASE_DIR / "rus_words.txt"

IMG_DIR = Path(__file__).resolve().parent.parent
GAME_1_IMAGE = IMG_DIR / "img" / "game_2.jpg"
image = FSInputFile(GAME_1_IMAGE)

try:
    with open(HANGMAN_PATH, "r", encoding="utf-8") as f:
        rus_words = f.read().splitlines()
except FileNotFoundError:
    rus_words = []


class HangmanStates(StatesGroup):
    waiting_for_answer = State()


async def start(message):
    await message.answer_photo(image, caption="Это виселица! Я загадываю слово, а ты пытаешься угадать его.\n"
        "Ты называешь букву, а я говорю, есть ли она в слове.", reply_markup=keyboard_start)


@router.callback_query(F.data == "game2_play")
async def game_hang(callback_query, state):
    if not rus_words:
        await callback_query.message.answer("Слова не найдены :(")
        return

    word = choice(rus_words).strip()
    
    util_word = word
    secret = list('_' * len(word))

    await state.update_data(word=word, util_word=util_word, secret=secret)
    await state.set_state(HangmanStates.waiting_for_answer)

    hidden_word = " ".join(secret)
    await callback_query.message.answer(f"Я загадал слово из {len(word)} букв:\n`{hidden_word}`\n\nВведи букву:",parse_mode="Markdown")
    await callback_query.answer()


@router.message(HangmanStates.waiting_for_answer, F.text)
async def process_letter(message, state):
    data = await state.get_data()
    word = data['word']
    util_word = data['util_word']
    secret = data['secret']

    us_in = message.text.lower().strip()
    
    if not us_in:
        await message.answer("Пожалуйста, введи букву.")
        return
        
    us_in = us_in[0] 

    if us_in in secret:
        await message.answer("Ты уже использовал эту букву! Попробуй другую.")
        return

    elif us_in in word:
        is_win = secret == list(word)
        for _ in range(word.count(us_in)):
            secret[util_word.index(us_in)] = us_in
            util_word = util_word.replace(us_in, '0', 1)
        
        if is_win:
            word_capitalized = "".join(secret).capitalize()
            await message.answer(f"🎉 Ты угадал всё слово! Это было слово: **{word_capitalized}**\n\nТебе начислено +{WIN_ELO} ELO.",reply_markup=keyboard_menu, parse_mode="Markdown")
            await update_stats(message.from_user.id, WIN_ELO, LOSS_ELO, is_win)
            await state.clear()
        else:
            await state.update_data(util_word=util_word, secret=secret)
            
            hidden_word = "".join(secret).capitalize()
            await message.answer(f"Ты угадал букву!\n\nТеперь твоё слово выглядит так:\n`{hidden_word}`\n\nВведи следующую букву:", parse_mode="Markdown")
    else:
        hidden_word = "".join(secret).capitalize()
        await message.answer(f"Не угадал ❌\n\nСлово всё ещё выглядит так:\n`{hidden_word}`\n\nПопробуй другую букву:", parse_mode="Markdown")

@router.callback_query(F.data == "game2_menu")
async def go_to_menu(callback_query, state):
    await callback_query.answer()
    await state.clear()
    user_msg = callback_query.from_user
    await send_main_menu(callback_query.message, user_msg.first_name, user_id=user_msg.id, username=user_msg.username) #оно не работало, еблан какой-то писал