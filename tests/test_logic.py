import unittest
from types import SimpleNamespace

from assistant import detect_intent
from games.knowledge import (
    answers_match,
    entities,
    find_entity,
    find_property,
    normalize_answer,
    normalize_text,
)
from games.game_3 import EMPTY, PLAYER_O, PLAYER_X, best_move, check_winner
from recommendations import weakest_topic


class KnowledgeBaseTests(unittest.TestCase):
    def test_normalize_text(self):
        self.assertEqual(normalize_text("  Привет   ЁЖ  "), "привет еж")

    def test_answer_with_punctuation_and_latin_alias(self):
        question = {"answer": "Н2О", "aliases": ["H2O"]}
        self.assertTrue(answers_match("H2O.", question))
        self.assertTrue(answers_match("н2о", question))
        self.assertFalse(answers_match("CO2", question))

    def test_topic_and_explanation_present(self):
        self.assertTrue(quiz_are_structured())

    def test_find_property_longest_keyword_wins(self):
        entity = next(e for e in entities if e["name"] == "Юпитер")
        self.assertTrue(find_property(entity, "Это самая большая планета?")["answer"])
        self.assertFalse(find_property(entity, "Есть кольца?")["answer"])
        self.assertIsNone(find_property(entity, "Как погода в Москве?"))

    def test_composition_questions(self):
        silver = find_entity("Серебро")
        water = find_entity("Вода")
        jupiter = find_entity("Юпитер")

        self.assertFalse(find_property(silver, "В его составе есть кислород?")["answer"])
        self.assertTrue(find_property(water, "В его составе есть кислород?")["answer"])
        self.assertTrue(find_property(water, "В его составе есть водород?")["answer"])
        self.assertTrue(find_property(jupiter, "В его составе есть водород?")["answer"])

    def test_negation_inverts_answer(self):
        jupiter = find_entity("Юпитер")
        self.assertFalse(find_property(jupiter, "У него есть кольца?")["answer"])
        self.assertTrue(find_property(jupiter, "У него нет колец?")["answer"])

    def test_every_entity_has_examples(self):
        self.assertTrue(all(e.get("examples") for e in entities))


def quiz_are_structured():
    from games.knowledge import quiz_questions
    return all(
        {"question", "answer", "aliases", "topic", "difficulty"} <= set(q)
        for q in quiz_questions
    )


class IntentTests(unittest.TestCase):
    def test_game_intents(self):
        cases = {
            "сыграй в виселицу": "play_hangman",
            "давай квиз": "play_quiz",
            "покажи топ": "leaderboard",
            "посоветуй вопрос": "recommend",
            "игра 4": "play_game4",
            "как играть": "help",
            "привет": "greeting",
        }
        for phrase, expected in cases.items():
            with self.subTest(phrase=phrase):
                self.assertEqual(detect_intent(phrase)[0], expected)

    def test_unknown_intent(self):
        self.assertEqual(detect_intent("координаты бассейна")[0], "unknown")


class RecommendationTests(unittest.TestCase):
    def test_weakest_topic(self):
        stats = [
            SimpleNamespace(topic="Математика", correct=1, total=4),
            SimpleNamespace(topic="Космос", correct=5, total=5),
        ]
        self.assertEqual(weakest_topic(stats), ("Математика", 0.25))

    def test_empty_stats(self):
        self.assertIsNone(weakest_topic([]))


class TicTacToeTests(unittest.TestCase):
    def test_check_winner(self):
        board = [[PLAYER_X, PLAYER_X, PLAYER_X],
                 [EMPTY, PLAYER_O, EMPTY],
                 [PLAYER_O, EMPTY, EMPTY]]
        self.assertEqual(check_winner(board), PLAYER_X)

    def test_best_move_blocks_loss(self):
        board = [[PLAYER_X, PLAYER_X, EMPTY],
                 [EMPTY, PLAYER_O, EMPTY],
                 [EMPTY, EMPTY, EMPTY]]
        self.assertEqual(best_move(board, PLAYER_O, PLAYER_X), (0, 2))


if __name__ == "__main__":
    unittest.main()
