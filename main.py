from aiogram.filters import Command
from aiogram.types import Message, FSInputFile, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from aiogram import Bot, Dispatcher, F

from games import game_1
from menu import send_main_menu

from dotenv import load_dotenv
import os
import asyncio

load_dotenv()

BOT_TOKEN = os.environ["BOT_TOKEN"]
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

dp.include_router(game_1.router)


@dp.message(Command("start"))
async def cmd_start(message: Message):
    await send_main_menu(message, message.from_user.first_name)


@dp.callback_query(F.data == "games_list")
async def games_list_callback(callback_query: CallbackQuery):
    await callback_query.answer()

    keyboard_games = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="Игра 1", callback_data="game_1"),
            InlineKeyboardButton(text="Игра 2", callback_data="game_2")
        ],
        [
            InlineKeyboardButton(text="Игра 3", callback_data="game_3"),
            InlineKeyboardButton(text="Игра 4", callback_data="game_4")
        ]
    ])

    await callback_query.message.answer("Выбирай игру 👇", reply_markup=keyboard_games)


@dp.callback_query(F.data == "game_1")
async def game_1_callback(callback_query: CallbackQuery):
    await callback_query.answer()
    await game_1.start(callback_query.message)


@dp.callback_query(F.data == "game_2")
async def game_2_callback(callback_query: CallbackQuery):
    await callback_query.answer()
    # TODO: запуск игры 2


@dp.callback_query(F.data == "game_3")
async def game_3_callback(callback_query: CallbackQuery):
    await callback_query.answer()
    # TODO: запуск игры 3


@dp.callback_query(F.data == "game_4")
async def game_4_callback(callback_query: CallbackQuery):
    await callback_query.answer()
    # TODO: запуск игры 4


@dp.callback_query(F.data == "leaderboard")
async def leaderboard_callback(callback_query: CallbackQuery):
    await callback_query.answer()
    await callback_query.message.answer(
        "🏆 Таблица лидеров:\n\n"
        "1. Пользователь1 - 1000 очков\n"
        "2. Пользователь2 - 800 очков\n"
        "3. Пользователь3 - 600 очков"
    )


@dp.callback_query(F.data == "profile")
async def profile_callback(callback_query: CallbackQuery):
    await callback_query.answer()
    user_name = callback_query.from_user.first_name
    await callback_query.message.answer(
        f"👤 Профиль пользователя {user_name}\n\n"
        f"Очки: 0\nИгр сыграно: 0\nПобед: 0"
    )


@dp.callback_query(F.data == "achievements")
async def achievements_callback(callback_query: CallbackQuery):
    await callback_query.answer()
    await callback_query.message.answer("🎁 Достижения:\n\nПока пусто...")


@dp.callback_query(F.data == "help")
async def help_callback(callback_query: CallbackQuery):
    await callback_query.answer()
    help_text = '''
❓ Помощь по играм:

Викторина - отвечайте на вопросы и поднимайтесь выше в рейтинге
🎰 Слоты - классический игровой автомат
🎲 Кубики - бросайте кубики и угадывайте результат
🎯 Дартс - бросайте дротики и набирайте очки
🪙 Монетка - угадайте орел или решка

🏆 Таблица лидеров - посмотреть рейтинг игроков
👤 Мой профиль - ваша статистика
'''
    await callback_query.message.answer(help_text)


async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())