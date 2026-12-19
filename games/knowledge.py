"""Работа с базой знаний викторины.

База хранится в JSON: вопросы с темами, сложностью, синонимами и объяснениями.
Признаки бытовых предметов для 4-й игры описаны в guess_object.py.
"""

import json
import re
from pathlib import Path
from random import choice
from typing import Optional

BASE_DIR = Path(__file__).resolve().parent
KB_PATH = BASE_DIR / "knowledge_base.json"
LEGACY_PATH = BASE_DIR / "voprosi_viktorina.json"


def _load_data() -> dict:
    try:
        data = json.loads(KB_PATH.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        data = {}

    if not data.get("quiz") and LEGACY_PATH.exists():
        try:
            legacy = json.loads(LEGACY_PATH.read_text(encoding="utf-8"))
            data["quiz"] = [
                {
                    "question": question,
                    "answer": answer,
                    "aliases": [],
                    "topic": "Разное",
                    "difficulty": 1,
                    "explanation": "",
                }
                for question, answer in legacy.items()
            ]
        except (json.JSONDecodeError, OSError):
            pass

    data.setdefault("quiz", [])
    return data


DATA = _load_data()
quiz_questions: list[dict] = DATA["quiz"]


def normalize_text(text: str) -> str:
    """Приводит текст к нижнему регистру и убирает лишние пробелы."""
    return re.sub(r"\s+", " ", str(text).lower().replace("ё", "е")).strip()


def contains_keyword(text: str, keyword: str) -> bool:
    """Ищет ключевое слово, отсекая короткие совпадения внутри других слов.

    Например, «год» не должно совпадать с «погода», но должно находиться в «годы».
    """
    if len(keyword) <= 4:
        return re.search(rf"(?<!\w){re.escape(keyword)}", text) is not None
    return keyword in text


def normalize_answer(text: str) -> str:
    """Нормализует ответ: убирает знаки пунктуации по краям."""
    return normalize_text(text).strip(" .,!?:;-_()[]«»\"'")


def has_negation(text: str) -> bool:
    """Находит отдельные слова «не», «нет», «без» (не путая с «погодой»)."""
    return re.search(r"(?<!\w)(не|нет|без)(?!\w)", text) is not None


def answers_match(user_answer: str, question: dict) -> bool:
    """Сравнивает ответ игрока с эталоном и его синонимами."""
    candidate = normalize_answer(user_answer)
    if not candidate:
        return False
    accepted = {normalize_answer(question.get("answer", ""))}
    accepted.update(normalize_answer(alias) for alias in question.get("aliases", []))
    accepted.discard("")
    return candidate in accepted


def random_question(topic: Optional[str] = None) -> Optional[dict]:
    """Возвращает случайный вопрос, при необходимости - из заданной темы."""
    pool = [q for q in quiz_questions if q.get("topic") == topic] if topic else quiz_questions
    return choice(pool) if pool else None


def topics() -> list[str]:
    return sorted({q.get("topic", "Разное") for q in quiz_questions})
