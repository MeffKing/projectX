"""Слой распознавания намерений.

Позволяет общаться с ботом свободным текстом («сыграй в виселицу», «покажи топ»),
а не только кнопками и командами. Алгоритм - взвешенный поиск ключевых слов
с нечётким сравнением через difflib"""

import re
from difflib import SequenceMatcher

from aiogram import F, Router

from database import async_session, get_or_create_user
from games import game_1, game_2, game_3, game_4
from games.game_control import try_exit
from leaderboard import build_leaderboard
from keyboars import KEYBOARD_PROFILE
from recommendations import recommend_for_user, format_recommendation
from texts import HELP_TEXT
from utils import send_image, format_profile, normalize_text, contains_keyword, contains_word, FindStates
from keyboars import KEYBOARD_RECOMMEND, KEYBOARD_HELP

router = Router()

KEYWORDS = {
    "play_quiz": ("викторин", "квиз", "опрос", "вопрос", "поиграть викторину", "игра 1", "игру 1"),
    "play_hangman": ("виселиц", "угадай букв", "угадай слово", "слово по буквам", "игра 2", "игру 2"),
    "play_tictactoe": ("крестик", "нолик", "крестики нолики", "кн", "игра 3", "игру 3"),
    "play_game4": ("угадай предмет", "угадай вещь", "20 вопросов", "двадцать вопросов", "игра 4", "игру 4", "четвёрт"),
    "leaderboard": ("рейтинг", "топ", "лидерборд", "таблица лидеров", "лучшие игроки"),
    "profile": ("профиль", "моя статистика", "мои очки", "сколько очков"),
    "recommend": ("посоветуй", "рекоменд", "что поиграть", "слабая тема", "тренируй"),
    "help": ("помощь", "как играть", "команды", "правила", "что умеешь"),
    "greeting": ("привет", "здравств", "хай", "ку", "добрый день", "как дела", "добрый вечер"),
    "find": ("найди игрока", "найти игрока", "поиск игрока", "найди юзернейм"),
    "exit": ("выйти", "выход", "стоп игра", "прекрати игру", "стоп"),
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


EXACT_KEYWORDS = {"топ", "стоп", "ку", "хай", "кн", "выход", "выйти"}


def _same_digits(text: str, phrase: str) -> bool:
    """Не даёт «игра 2» нечётко совпасть с «игра 4» или просто «игра»."""
    return re.findall(r"\d+", text) == re.findall(r"\d+", phrase)


def _keyword_score(normalized: str, keyword: str) -> float:
    """Учитывает опечатки вроде «висилица»"""
    if not keyword:
        return 0.0
    if keyword in EXACT_KEYWORDS:
        if contains_word(normalized, keyword):
            return float(len(keyword))
        return 0.0
    if contains_keyword(normalized, keyword):
        return float(len(keyword))

    if not _same_digits(normalized, keyword):
        return 0.0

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
            normalized_phrase = normalize_text(phrase)
            if not _same_digits(normalized, normalized_phrase):
                continue
            ratio = SequenceMatcher(None, normalized, normalized_phrase).ratio()
            if ratio >= 0.62:
                score += ratio * 8
        if score > best_score:
            best_score = score
            best_intent = intent

    return (best_intent, best_score) if best_score >= 3 else ("unknown", best_score)

@router.message(F.text)
async def handle_text(message, state, user_id, username):
    if await try_exit(state, message):
        return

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
        if recommendation.get("question") is not None:
            await game_1.prepare_recommendation(state, recommendation["question"])
        await send_image(message, format_recommendation(recommendation), "recommend", reply_markup=KEYBOARD_RECOMMEND)
    elif intent == "help":
        await send_image(message, HELP_TEXT, "help", reply_markup=KEYBOARD_HELP)
    elif intent == "greeting":
        await message.answer("Привет! 👋 Я GameBot. Могу запустить игру, показать рейтинг или твой профиль. Напиши «что умеешь», если нужно подробнее.")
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
async def try_recommendation(callback_query, state, user_id):
    """Выбирает самую слабую тему для пользователя"""
    await callback_query.answer()

    current_state = await state.get_state()
    data = await state.get_data()
    if current_state == game_1.QuizStates.waiting_for_answer.state and data.get("recommendation"):
        question_text = data.get("question_text")
        if question_text:
            await callback_query.message.answer(f"{question_text}\n\nВаш ответ:")
            return

    if await try_exit(state, callback_query.message):
        return

    recommendation = await recommend_for_user(user_id)
    if recommendation.get("question") is None:
        await callback_query.message.answer("База знаний пока пуста :(")
        return
    await game_1.ask_question(callback_query.message, state, recommendation["question"])


@router.message(F.voice | F.audio)
async def handle_voice(message):
    await message.answer("🎙 Я пока не умею понимать голосовые сообщения. Напиши ту же просьбу текстом - и я сделаю то что ты просишь.")