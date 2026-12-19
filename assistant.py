"""Слой распознавания намерений.

Позволяет общаться с ботом свободным текстом («сыграй в виселицу», «покажи топ»),
а не только кнопками и командами. Алгоритм - взвешенный поиск ключевых слов
с нечётким сравнением через difflib (без внешних ML-зависимостей).
"""

import re
from difflib import SequenceMatcher

from aiogram import F, Router
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from database import async_session, get_or_create_user
from games import game_1, game_2, game_3, game_4
from games.game_control import try_exit
from games.knowledge import normalize_text, contains_keyword
from leaderboard import build_leaderboard
from profiles import format_profile, KEYBOARD_PROFILE
from recommendations import recommend_for_user, format_recommendation
from states import FindStates
from texts import HELP_TEXT
from ui import send_image

router = Router()

KEYWORDS = {
    "play_quiz": ("викторин", "квиз", "опрос", "вопрос", "поиграть викторину"),
    "play_hangman": ("виселиц", "угадай букв", "угадай слово", "слово по буквам"),
    "play_tictactoe": ("крестик", "нолик", "крестики нолики", "кн"),
    "play_game4": ("угадай предмет", "угадай вещь", "20 вопросов", "двадцать вопросов",
                   "игра 4", "четвёрт"),
    "leaderboard": ("рейтинг", "топ", "лидерборд", "таблица лидеров", "лучшие игроки"),
    "profile": ("профиль", "моя статистика", "мои очки", "сколько очков"),
    "recommend": ("посоветуй", "рекоменд", "что поиграть", "слабая тема", "тренируй"),
    "help": ("помощь", "как играть", "команды", "правила", "что умеешь"),
    "greeting": ("привет", "здравств", "хай", "ку", "добрый день", "как дела", "добрый вечер"),
    "find": ("найди игрока", "найти игрока", "поиск игрока", "найди юзернейм"),
    "exit": ("выйти", "выход", "стоп игра", "прекрати игру"),
}

CANONICAL = {
    "play_quiz": ("сыграй в викторину", "хочу викторину", "давай квиз"),
    "play_hangman": ("сыграй в виселицу", "хочу виселицу", "давай виселицу"),
    "play_tictactoe": ("сыграй в крестики нолики", "давай крестики нолики"),
    "play_game4": ("сыграй в угадай предмет", "давай угадай предмет", "двадцать вопросов", "игра 4"),
    "leaderboard": ("покажи рейтинг", "покажи таблицу лидеров", "кто в топе"),
    "profile": ("покажи мой профиль", "моя статистика"),
    "recommend": ("посоветуй вопрос", "посоветуй игру", "что мне потренировать"),
    "help": ("помощь", "как играть", "список команд"),
    "greeting": ("привет", "как дела", "добрый день"),
}


def _keyword_score(normalized: str, keyword: str) -> float:
    """Учитывает точное вхождение и опечатки вроде «висилица» -> «виселица»."""
    if not keyword:
        return 0.0
    if contains_keyword(normalized, keyword):
        return float(len(keyword))

    best = SequenceMatcher(None, normalized, keyword).ratio()
    for word in re.findall(r"[а-яa-z0-9]+", normalized):
        if len(word) >= 3:
            best = max(best, SequenceMatcher(None, word, keyword).ratio())
    if best >= 0.78:
        return len(keyword) * best
    return 0.0


def detect_intent(text: str) -> tuple[str, float]:
    """Возвращает (намерение, оценка уверенности)."""
    normalized = normalize_text(text)
    if not normalized:
        return "unknown", 0.0

    best_intent = "unknown"
    best_score = 0.0

    for intent, keywords in KEYWORDS.items():
        score = 0.0
        for keyword in keywords:
            score += _keyword_score(normalized, normalize_text(keyword))
        for phrase in CANONICAL.get(intent, ()):
            ratio = SequenceMatcher(None, normalized, normalize_text(phrase)).ratio()
            if ratio >= 0.62:
                score += ratio * 8
        if score > best_score:
            best_score = score
            best_intent = intent

    return (best_intent, best_score) if best_score >= 3 else ("unknown", best_score)


KEYBOARD_HELP = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="◀️ В меню", callback_data="back_to_menu")]
])

KEYBOARD_RECOMMEND = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="✅ Ответить на вопрос", callback_data="try_recommendation")],
    [InlineKeyboardButton(text="◀️ В меню", callback_data="back_to_menu")],
])


@router.message(F.text)
async def handle_text(message, state, user_id, username):
    intent, _ = detect_intent(message.text)

    if intent == "play_quiz":
        await game_1.ask_question(message, state)
    elif intent == "play_hangman":
        await game_2.start_round(message, state)
    elif intent == "play_tictactoe":
        await game_3.start(message, state)
    elif intent == "play_game4":
        await game_4.start_round(message, state)
    elif intent == "leaderboard":
        text, keyboard = await build_leaderboard(page=0)
        await send_image(message, text, "leaderboard", reply_markup=keyboard)
    elif intent == "profile":
        async with async_session() as session:
            user = await get_or_create_user(session, user_id, username)
        await send_image(message, format_profile(user), "profile", reply_markup=KEYBOARD_PROFILE(user))
    elif intent == "recommend":
        recommendation = await recommend_for_user(user_id)
        await send_image(
            message, format_recommendation(recommendation), "recommend",
            reply_markup=KEYBOARD_RECOMMEND,
        )
    elif intent == "help":
        await send_image(message, HELP_TEXT, "help", reply_markup=KEYBOARD_HELP)
    elif intent == "greeting":
        await message.answer(
            "Привет! 👋 Я GameBot. Могу запустить игру по фразе, показать рейтинг "
            "или посоветовать тему. Напиши «что умеешь», если нужно подробнее."
        )
    elif intent == "find":
        await state.set_state(FindStates.waiting_username)
        await message.answer("🔎 Введи юзернейм игрока (можно без @):")
    elif intent == "exit":
        await message.answer("Сейчас ты не в игре, выходить не из чего 🙂")
    else:
        await message.answer(
            "Не совсем понял 🤔 Попробуй «сыграй в виселицу», «топ», "
            "«посоветуй вопрос» или нажми /help."
        )


@router.callback_query(F.data == "try_recommendation")
async def try_recommendation(callback_query, state, user_id, username):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return

    recommendation = await recommend_for_user(user_id)
    if recommendation.get("question") is None:
        await callback_query.message.answer("База знаний пока пуста :(")
        return
    await game_1.ask_question(callback_query.message, state, recommendation["question"])


@router.message(F.voice)
async def handle_voice(message):
    await message.answer(
        "🎙 Голосовой запрос получен, но пока распознавание не подключено. "
        "Напиши ту же просьбу текстом - я пойму её через слой намерений."
    )


@router.message(F.audio)
async def handle_audio(message):
    await handle_voice(message)
