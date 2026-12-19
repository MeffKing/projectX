"""База бытовых предметов и разбор вопросов для игры «Угадай предмет».

Все предметы описываются одними и теми же признаками (мебель, кухня,
круглый, деревянный и т.д.), поэтому вопросы и подсказки не выдают ответ.
"""

import json
from pathlib import Path
from random import choice
from typing import Optional

from games.knowledge import contains_keyword, has_negation, normalize_answer, normalize_text

BASE_DIR = Path(__file__).resolve().parent
OBJECTS_PATH = BASE_DIR / "predmeti.json"

try:
    OBJECTS = json.loads(OBJECTS_PATH.read_text(encoding="utf-8"))
except (FileNotFoundError, json.JSONDecodeError):
    OBJECTS = []

TAG_LABELS = {
    "food": "Это съедобное",
    "furniture": "Это мебель",
    "electronics": "Это электронное устройство",
    "tool": "Это инструмент",
    "clothing": "Это одежда",
    "shoes": "Это обувь",
    "dish": "Это посуда",
    "toy": "Это игрушка",
    "round": "Оно круглое",
    "square": "Оно прямоугольное",
    "long": "Оно длинное",
    "big": "Оно большое",
    "small": "Оно маленькое",
    "pocket": "Оно помещается в кармане",
    "wood": "Оно деревянное",
    "metal": "Оно металлическое",
    "glass": "Оно стеклянное",
    "ceramic": "Оно керамическое",
    "plastic": "Оно пластиковое",
    "paper": "Оно бумажное",
    "fabric": "Оно тканевое",
    "kitchen": "Оно на кухне",
    "bedroom": "Оно в спальне",
    "bathroom": "Оно в ванной",
    "street": "Оно на улице",
    "school": "Оно в школе",
    "write": "Им можно писать",
    "cut": "Им можно резать",
    "sit": "На нём можно сидеть",
    "drink": "Из него можно пить",
    "hold_water": "Оно держит жидкость",
    "light": "Оно светится",
    "read": "Его можно читать",
    "head": "Его надевают на голову",
    "feet": "Его надевают на ноги",
    "carry": "В него можно положить вещи",
    "rain": "Оно защищает от дождя",
    "reflect": "Оно отражает",
    "dry": "Им вытираются",
    "play": "С ним играют",
}

TAG_KEYWORDS = {
    "food": ["съедобн", "еда", "поесть", "съест"],
    "furniture": ["мебель", "мебельн"],
    "electronics": ["электрон", "электричеств", "прибор", "включ"],
    "tool": ["инструмент"],
    "clothing": ["одежд"],
    "shoes": ["обув"],
    "dish": ["посуд"],
    "toy": ["игрушк"],
    "round": ["кругл"],
    "square": ["квадратн", "прямоугольн"],
    "long": ["длинн", "вытянут"],
    "big": ["больш", "крупн"],
    "small": ["маленьк", "небольш"],
    "pocket": ["карман"],
    "wood": ["дерев"],
    "metal": ["металл", "желез"],
    "glass": ["стекл"],
    "ceramic": ["керамик", "керамич", "фарфор"],
    "plastic": ["пластик"],
    "paper": ["бумаж"],
    "fabric": ["ткань", "тканев"],
    "kitchen": ["кухн"],
    "bedroom": ["спальн"],
    "bathroom": ["ванн"],
    "street": ["улиц"],
    "school": ["школ"],
    "write": ["писать", "пишет", "писал"],
    "cut": ["резать", "режет", "реж"],
    "sit": ["сидеть", "сид"],
    "drink": ["пить", "пьют"],
    "hold_water": ["держит воду", "жидкост", "налить", "наливается"],
    "light": ["светится", "свет"],
    "read": ["читать", "чита"],
    "head": ["на голове", "голов"],
    "feet": ["на ногах", "ног"],
    "carry": ["носить вещи", "положить вещи", "вмещает"],
    "rain": ["дождь"],
    "reflect": ["отража"],
    "dry": ["вытира"],
    "play": ["играть", "игр"],
}

GENERIC_EXAMPLES = (
    "Это мебель?",
    "Это обувь?",
    "Оно на кухне?",
    "Оно круглое?",
    "Им можно писать?",
    "Оно работает от электричества?",
)


def detect_tag(question_text: str) -> Optional[str]:
    """Определяет признак по вопросу; побеждает самое длинное совпадение."""
    normalized = normalize_text(question_text)
    best_tag = None
    best_length = 0
    for tag, keywords in TAG_KEYWORDS.items():
        for keyword in keywords:
            keyword = normalize_text(keyword)
            if keyword and contains_keyword(normalized, keyword) and len(keyword) > best_length:
                best_tag = tag
                best_length = len(keyword)
    return best_tag


def answer_question(obj: dict, question_text: str) -> Optional[dict]:
    """Возвращает ответ «да/нет» на вопрос о предмете."""
    tag = detect_tag(question_text)
    if tag is None:
        return None

    answer = tag in obj.get("tags", [])
    if has_negation(normalize_text(question_text)):
        answer = not answer

    return {"tag": tag, "answer": answer, "hint": TAG_LABELS.get(tag, tag)}


def find_object(name: str) -> Optional[dict]:
    normalized = normalize_answer(name)
    for obj in OBJECTS:
        candidates = [obj.get("name", ""), *obj.get("aliases", [])]
        if any(normalize_answer(candidate) == normalized for candidate in candidates):
            return obj
    return None


def random_object() -> Optional[dict]:
    return choice(OBJECTS) if OBJECTS else None
