#from aiogram import *
from aiogram.filters import Command
from aiogram.types import Message, FSInputFile, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram import Bot, Dispatcher
from dotenv import load_dotenv
import sqlite3
import os
import asyncio

load_dotenv()

BOT_TOKEN=os.environ["BOT_TOKEN"]
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

@dp.message(Command("start"))
async def cmd_start(message: Message):
    image = FSInputFile(r"img/menu.jpg")
    text_menu = f'''
👋 Привет, {message.from_user.first_name}!

Я — GameBot, твой карманный игровой автомат.
Меня почти невозможно обыграть, но вдруг у тебя получится :)

Выигрывай, зарабатывай очки и поднимайся в таблице лидеров!

👇 Выбирай игру:
'''
    
    # Создаем inline клавиатуру
    keyboard_menu = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🎰 Слоты", callback_data="game_slots"),
            InlineKeyboardButton(text="🎲 Кубики", callback_data="game_dice")
        ],
        [
            InlineKeyboardButton(text="🎯 Дартс", callback_data="game_darts"),
            InlineKeyboardButton(text="🪙 Монетка", callback_data="game_coin")
        ],
        [
            InlineKeyboardButton(text="🏆 Таблица лидеров", callback_data="leaderboard")
        ],
        [
            InlineKeyboardButton(text="👤 Мой профиль", callback_data="profile"),
            InlineKeyboardButton(text="❓ Помощь", callback_data="help")
        ]
    ])
    
    await message.answer_photo(image, caption=text_menu, reply_markup=keyboard_menu)

# Обработчики callback запросов для кнопок
@dp.callback_query()
async def handle_callback(callback_query):
    await callback_query.answer()
    
    if callback_query.data == "game_slots":
        await callback_query.message.answer("🎰 Игра 'Слоты' запущена! Крутите барабаны!")
    elif callback_query.data == "game_dice":
        await callback_query.message.answer("🎲 Игра 'Кубики' запущена! Бросайте кубики!")
    elif callback_query.data == "game_darts":
        await callback_query.message.answer("🎯 Игра 'Дартс' запущена! Бросайте дротики!")
    elif callback_query.data == "game_coin":
        await callback_query.message.answer("🪙 Игра 'Монетка' запущена! Орел или решка?")
    elif callback_query.data == "leaderboard":
        await callback_query.message.answer("🏆 Таблица лидеров:\n\n1. Пользователь1 - 1000 очков\n2. Пользователь2 - 800 очков\n3. Пользователь3 - 600 очков")
    elif callback_query.data == "profile":
        user_name = callback_query.from_user.first_name
        await callback_query.message.answer(f"👤 Профиль пользователя {user_name}\n\nОчки: 0\nИгр сыграно: 0\nПобед: 0")
    elif callback_query.data == "help":
        help_text = '''
❓ Помощь по играм:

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