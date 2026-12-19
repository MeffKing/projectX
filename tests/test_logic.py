import unittest
from types import SimpleNamespace

from assistant import detect_intent
from games.guess_object import (
    GENERIC_EXAMPLES,
    OBJECTS,
    answer_question,
    detect_tag,
    find_object,
)
from games.knowledge import answers_match, normalize_text, quiz_questions
from games.nlu import resolve
from games.game_3 import EMPTY, PLAYER_O, PLAYER_X, best_move, check_winner
from recommendations import weakest_topic
from ui import KEYBOARD_GAMES


class KnowledgeBaseTests(unittest.TestCase):
    def test_normalize_text(self):
        self.assertEqual(normalize_text("  Привет   ЁЖ  "), "привет еж")

    def test_answer_with_punctuation_and_latin_alias(self):
        question = {"answer": "Н2О", "aliases": ["H2O"]}
        self.assertTrue(answers_match("H2O.", question))
        self.assertTrue(answers_match("н2о", question))
        self.assertFalse(answers_match("CO2", question))

    def test_quiz_is_structured(self):
        self.assertTrue(all(
            {"question", "answer", "aliases", "topic", "difficulty"} <= set(q)
            for q in quiz_questions
        ))


class GuessObjectTests(unittest.TestCase):
    def test_find_object(self):
        self.assertEqual(find_object("Стул")["name"], "Стул")
        self.assertEqual(find_object("карандаш")["name"], "Карандаш")
        self.assertIsNone(find_object("квантовый телепорт"))

    def test_detect_tag(self):
        self.assertEqual(detect_tag("Это мебель?"), "furniture")
        self.assertEqual(detect_tag("Им можно писать?"), "write")
        self.assertEqual(detect_tag("Оно на кухне?"), "kitchen")
        self.assertIsNone(detect_tag("Как погода в Москве?"))

    def test_answer_about_object(self):
        chair = find_object("Стул")
        self.assertTrue(answer_question(chair, "Это мебель?")["answer"])
        self.assertTrue(answer_question(chair, "Оно деревянное?")["answer"])
        self.assertFalse(answer_question(chair, "Оно на кухне?")["answer"])

    def test_negation_inverts_answer(self):
        chair = find_object("Стул")
        self.assertFalse(answer_question(chair, "Это не мебель?")["answer"])
        self.assertTrue(answer_question(chair, "Оно не на кухне?")["answer"])

    def test_examples_do_not_reveal_objects(self):
        names = {obj["name"].lower() for obj in OBJECTS}
        for example in GENERIC_EXAMPLES:
            self.assertFalse(any(name in example.lower() for name in names))

    def test_every_object_is_structured(self):
        self.assertTrue(all(obj.get("name") and obj.get("tags") and obj.get("description")
                            for obj in OBJECTS))

    def test_shoes_are_not_clothing(self):
        shoes = find_object("Кроссовки")
        self.assertIn("shoes", shoes["tags"])
        self.assertNotIn("clothing", shoes["tags"])
        self.assertEqual(shoes["description"], "спортивная обувь")
        self.assertTrue(answer_question(shoes, "Это обувь?")["answer"])
        self.assertFalse(answer_question(shoes, "Это одежда?")["answer"])

    def test_cutlery_is_not_food(self):
        spoon = find_object("Ложка")
        self.assertTrue(answer_question(spoon, "Это посуда?")["answer"])
        self.assertFalse(answer_question(spoon, "Это съедобное?")["answer"])

    def test_ceramic_dishes_are_not_glass(self):
        cup = find_object("Чашка")
        self.assertTrue(answer_question(cup, "Оно керамическое?")["answer"])
        self.assertFalse(answer_question(cup, "Оно стеклянное?")["answer"])


class IntentTests(unittest.TestCase):
    def test_game_intents(self):
        cases = {
            "сыграй в виселицу": "play_hangman",
            "висилица": "play_hangman",
            "кажется, это висилица": "play_hangman",
            "давай квиз": "play_quiz",
            "покажи топ": "leaderboard",
            "посоветуй вопрос": "recommend",
            "угадай предмет": "play_game4",
            "как играть": "help",
            "привет": "greeting",
        }
        for phrase, expected in cases.items():
            with self.subTest(phrase=phrase):
                self.assertEqual(detect_intent(phrase)[0], expected)

    def test_unknown_intent(self):
        self.assertEqual(detect_intent("координаты бассейна")[0], "unknown")


class NluTests(unittest.TestCase):
    def test_resolve_yes_no_and_negation(self):
        chair = find_object("Стул")
        parsed = {
            "intent": "ask",
            "logic": "and",
            "checks": [{"tag": "furniture", "negated": False}],
        }
        self.assertEqual(resolve(chair, parsed), "yes")
        parsed["checks"][0]["negated"] = True
        self.assertEqual(resolve(chair, parsed), "no")

    def test_resolve_and_or(self):
        chair = find_object("Стул")
        both = {
            "intent": "ask",
            "logic": "and",
            "checks": [
                {"tag": "furniture", "negated": False},
                {"tag": "kitchen", "negated": False},
            ],
        }
        self.assertEqual(resolve(chair, both), "no")
        both["logic"] = "or"
        self.assertEqual(resolve(chair, both), "yes")

    def test_resolve_ignores_unknown_tags(self):
        chair = find_object("Стул")
        parsed = {
            "intent": "ask",
            "logic": "and",
            "checks": [{"tag": "неизвестный", "negated": False}],
        }
        self.assertIsNone(resolve(chair, parsed))


class InterfaceTests(unittest.TestCase):
    def test_recommend_button_in_games_menu(self):
        buttons = [btn for row in KEYBOARD_GAMES.inline_keyboard for btn in row]
        self.assertTrue(any(btn.callback_data == "recommend" for btn in buttons))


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
