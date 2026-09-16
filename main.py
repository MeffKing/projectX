from aiogram.filters import Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from aiogram import Bot, Dispatcher, F

from games import game_1
from menu import send_main_menu
from database import init_db, async_session, get_top_users
from middlewares import UserMiddleware

from dotenv import load_dotenv
import os
import asyncio

load_dotenv()

BOT_TOKEN = os.environ["BOT_TOKEN"]
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

user_middleware = UserMiddleware()
dp.message.middleware(user_middleware)
dp.callback_query.middleware(user_middleware)

dp.include_router(game_1.router)

@dp.message(Command("start"))
async def cmd_start(message: Message):
    await send_main_menu(message, message.from_user.first_name, user_id=message.from_user.id, username=message.from_user.username)

@dp.callback_query(F.data == "games_list")
async def games_list_callback(callback_query: CallbackQuery):
    await callback_query.answer()

    keyboard_games = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="Игра 1", callback_data="game_1"),
            InlineKeyboardButton(text="Игра 2", callback_data="game_2")
        ],[
            InlineKeyboardButton(text="Игра 3", callback_data="game_3"),
            InlineKeyboardButton(text="Игра 4", callback_data="game_4")
        ]])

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

    async with async_session() as session:
        top = await get_top_users(session, limit=10)

    if not top:
        await callback_query.message.answer("🏆 Пока никто не играл.")
        return

    lines = []
    for i, u in enumerate(top, start=1):
        name = u.username or f"id{u.user_id}"
        lines.append(f"{i}. {name} — {u.total_elo} очков")

    await callback_query.message.answer(
        "🏆 Таблица лидеров:\n\n" + "\n".join(lines))


@dp.callback_query(F.data == "profile")
async def profile_callback(callback_query: CallbackQuery, db_user):
    await callback_query.answer()
    name = db_user.username or callback_query.from_user.first_name
    await callback_query.message.answer(
        f"👤 Профиль пользователя {name}\n\n"
        f"Очки: {db_user.total_elo}\n"
        f"Игр сыграно: {db_user.total_games}\n"
        f"Побед: {db_user.total_wins}"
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
    await init_db()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())