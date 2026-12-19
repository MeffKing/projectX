"""Работа со структурированной базой знаний проекта.

База хранится в JSON: вопросы викторины (с темами, сложностью и синонимами)
и сущности для игры «Угадай по подсказкам» (с признаками «да/нет»).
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
    data.setdefault("entities", [])
    return data


DATA = _load_data()
quiz_questions: list[dict] = DATA["quiz"]
entities: list[dict] = DATA["entities"]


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


# Ключевые слова для вопросов о составе («В его составе есть кислород?»).
ELEMENTS = {
    "кислород": "кислород", "o2": "кислород",
    "водород": "водород", "h2": "водород",
    "углерод": "углерод", "азот": "азот", "n2": "азот",
    "гелий": "гелий", "he": "гелий", "железо": "железо", "fe": "железо",
    "натрий": "натрий", "na": "натрий", "хлор": "хлор", "cl": "хлор",
    "серебро": "серебро", "ag": "серебро", "золото": "золото", "au": "золото",
    "сера": "сера", "вода": "вода", "h2o": "вода",
}
COMPOSITION_MARKERS = ("состав", "содерж", "из чего", "входит", "есть ли в")


def has_negation(text: str) -> bool:
    """Находит отдельные слова «не», «нет», «без» (не путая с «погодой»)."""
    return re.search(r"(?<!\w)(не|нет|без)(?!\w)", text) is not None


def find_composition_property(entity: dict, normalized_question: str):
    """Отвечает на вопросы о химическом составе через поле elements базы знаний."""
    if not any(marker in normalized_question for marker in COMPOSITION_MARKERS):
        return None

    mentioned = None
    for keyword in sorted(ELEMENTS, key=len, reverse=True):
        if contains_keyword(normalized_question, normalize_text(keyword)):
            mentioned = ELEMENTS[keyword]
            break
    if mentioned is None:
        return None

    parts = {normalize_text(item) for item in entity.get("elements", [])}
    has = mentioned in parts
    return {
        "keywords": [mentioned],
        "answer": has,
        "hint": f"В этом объекте {'есть' if has else 'нет'} {mentioned}.",
    }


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
    """Возвращает случайный вопрос, при необходимости — из заданной темы."""
    pool = [q for q in quiz_questions if q.get("topic") == topic] if topic else quiz_questions
    return choice(pool) if pool else None


def topics() -> list[str]:
    return sorted({q.get("topic", "Разное") for q in quiz_questions})


def find_property(entity: dict, question_text: str) -> Optional[dict]:
    """Находит признак сущности по ключевым словам вопроса.

    Побеждает самое длинное совпадение — оно обычно конкретнее.
    """
    normalized = normalize_text(question_text)
    best = None
    best_length = 0
    for prop in entity.get("properties", []):
        for keyword in prop.get("keywords", []):
            keyword = normalize_text(keyword)
            if keyword and contains_keyword(normalized, keyword) and len(keyword) > best_length:
                best = prop
                best_length = len(keyword)

    if best is None:
        best = find_composition_property(entity, normalized)

    if best is None:
        return None

    # «У него нет колец?» — это утверждение с отрицанием, ответ инвертируется.
    if has_negation(normalized):
        return {**best, "answer": not best.get("answer", False)}
    return best


def find_entity(name: str) -> Optional[dict]:
    normalized = normalize_answer(name)
    for entity in entities:
        candidates = [entity.get("name", ""), *entity.get("aliases", [])]
        if any(normalize_answer(c) == normalized for c in candidates):
            return entity
    return None
