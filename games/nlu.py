"""Локальный NLU-слой для игры «Угадай предмет».

Модель только разбирает формулировку пользователя в структуру (признак,
отрицание, догадка), а финальный ответ «да/нет» считается кодом по obj["tags"].
Так модель не может нафантазировать ответ, не зная загаданный предмет.
"""

import json
import os
from typing import Optional

import aiohttp

from games.guess_object import TAG_LABELS

MODEL = os.getenv("OLLAMA_MODEL", "qwen3.5:4b")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434/api/chat")
TIMEOUT = float(os.getenv("OLLAMA_TIMEOUT", "15"))
NLU_ENABLED = os.getenv("GAME4_NLU", "1") != "0"

SCHEMA = {
    "type": "object",
    "properties": {
        "intent": {
            "type": "string",
            "enum": ["ask", "guess", "give_up", "unclear"],
        },
        "logic": {"type": "string", "enum": ["and", "or"]},
        "checks": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "tag": {"type": "string", "enum": list(TAG_LABELS)},
                    "negated": {"type": "boolean"},
                },
                "required": ["tag", "negated"],
            },
        },
        "guess": {"type": ["string", "null"]},
    },
    "required": ["intent", "logic", "checks"],
}

SYSTEM = (
    "Ты парсер вопросов для игры «Угадай предмет». "
    "Не отвечай на вопрос по существу и не угадывай предмет за игрока. "
    "Только разбери фразу игрока и верни JSON строго по схеме. "
    "Допустимые признаки (tag): " + ", ".join(TAG_LABELS) + ". "
    "Если есть «не», «нет», «без» или «не является», ставь negated=true. "
    "Несколько признаков связывай через logic: and для «и», or для «или». "
    "Если игрок называет предмет, intent=guess и заполни guess коротким названием. "
    "Если игрок сдаётся («сдаюсь», «не знаю»), intent=give_up. "
    "Если смысл неясен, intent=unclear."
)


async def parse_question(text: str) -> Optional[dict]:
    """Отправляет вопрос в локальную модель и возвращает разобранный JSON.

    При любой ошибке (Ollama не запущена, таймаут, битый JSON) возвращает None,
    чтобы вызывающий код мог откатиться к обычному парсеру ключевых слов.
    """
    if not NLU_ENABLED:
        return None

    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": text},
        ],
        "format": SCHEMA,
        "stream": False,
        "keep_alive": "10m",
        "options": {"temperature": 0, "num_predict": 128},
    }

    try:
        timeout = aiohttp.ClientTimeout(total=TIMEOUT)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(OLLAMA_URL, json=payload) as response:
                response.raise_for_status()
                data = await response.json()
        parsed = json.loads(data["message"]["content"])
    except Exception:
        return None

    if not isinstance(parsed, dict):
        return None
    return parsed


def resolve(obj: dict, parsed: dict) -> Optional[str]:
    """Считает «yes»/«no» по разобранному вопросу и признакам предмета."""
    if parsed.get("intent") != "ask":
        return None

    checks = []
    for check in parsed.get("checks") or []:
        if not isinstance(check, dict):
            continue
        tag = check.get("tag")
        if tag not in TAG_LABELS:
            continue
        checks.append({
            "tag": tag,
            "negated": bool(check.get("negated", False)),
        })

    if not checks:
        return None

    results = [
        check["negated"] != (check["tag"] in obj.get("tags", []))
        for check in checks
    ]
    logic = parsed.get("logic", "and")
    ok = any(results) if logic == "or" else all(results)
    return "yes" if ok else "no"
