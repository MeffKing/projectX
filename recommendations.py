"""Ищет тему с наихудшей точностью ответов"""

from random import choice
from typing import Optional

from database import async_session, get_topic_stats
from games.knowledge import topics, random_question


def weakest_topic(stats) -> Optional[tuple[str, float]]:
    """Возвращает (тема, доля верных ответов) для самой слабой темы"""
    if not stats:
        return None
    scored = [(stat.topic, stat.correct / stat.total) for stat in stats if stat.total > 0]
    if not scored:
        return None
    return min(scored, key=lambda item: item[1])


async def recommend_for_user(user_id: int) -> dict:
    """Подбирает пользователю рекомендацию (тема, вопрос, пояснение)"""
    async with async_session() as session:
        stats = await get_topic_stats(session, user_id)

    all_topics = topics()
    valid_topics = set(all_topics)
    if valid_topics:
        stats = [stat for stat in stats if stat.topic in valid_topics]
    found = weakest_topic(stats)

    if found is not None:
        topic, accuracy = found
        source = "статистика"
    else:
        topic = choice(all_topics) if all_topics else None
        accuracy = None
        source = "база"

    question = random_question(topic) or random_question()
    if question is not None and question.get("topic") != topic:
        topic = question.get("topic", topic)
        accuracy = None
        source = "база"

    return {
        "topic": topic,
        "accuracy": accuracy,
        "question": question,
        "source": source,
    }


def format_recommendation(recommendation: dict) -> str:
    """Превращает словарь из recommend_for_user в готовый текст для пользователя"""
    question = recommendation.get("question")
    if question is None:
        return "💡 Пока не могу ничего посоветовать - база знаний пуста."

    topic = recommendation.get("topic") or "Разное"
    accuracy = recommendation.get("accuracy")

    if accuracy is None:
        head = f"💡 Начнём с темы «{topic}» - вы ещё её не пробовали."
    else:
        head = (
            f"💡 Ваша точность в теме «{topic}» - {accuracy * 100:.0f}%. "
            "Стоит потренироваться именно здесь."
        )

    detail = ""
    if question.get("explanation") and accuracy is not None and accuracy < 0.5:
        detail = "\nПодсказка появится после ответа."

    return (
        f"{head}\n\n"
        f"Вот вопрос: {question['question']}\n"
        f"Сложность: {question.get('difficulty', 1)}/3{detail}"
    )