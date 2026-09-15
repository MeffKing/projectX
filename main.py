#from aiogram import *
from aiogram.filters import Command
from aiogram.types import Message, FSInputFile, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram import Bot, Dispatcher
from dotenv import load_dotenv
import sqlite3
import os
import asyncio
from games import game_1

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

Что будем делать?
'''
	
	keyboard_menu = InlineKeyboardMarkup(inline_keyboard=[
		[
			InlineKeyboardButton(text="🎮 Играть", callback_data="games_list"),
			InlineKeyboardButton(text="🏆 Рейтинг", callback_data="leaderboard")
		],
		[
			InlineKeyboardButton(text="👤 Профиль", callback_data="profile"),
			InlineKeyboardButton(text="🎁 Достижения", callback_data="achievements")
		],
		[
			InlineKeyboardButton(text="👤 Мой профиль", callback_data="profile"),
			InlineKeyboardButton(text="❓ Помощь", callback_data="help")
		]
	])
	
	await message.answer_photo(image, caption=text_menu, reply_markup=keyboard_menu)

# 
@dp.callback_query()
async def handle_callback(callback_query):
	await callback_query.answer()
	
	if callback_query.data == "games_list":
		keyboard_games = InlineKeyboardMarkup(inline_keyboard=[
		[
			InlineKeyboardButton(text="Игра 1", callback_data="game_1"),
			InlineKeyboardButton(text="Игра 2", callback_data="game_2")
		],
		[
			InlineKeyboardButton(text="Игра 3", callback_data="game_3"),
			InlineKeyboardButton(text="Игра 4", callback_data="game_4")
		]])
		
		
		await callback_query.message.answer("Выбирай игру 👇", reply_markup=keyboard_games)
		
	elif callback_query.data[:5] == "game_":
		match int(callback_query.data[-1]):
			case 1:
				#game1.start()?
				await callback_query.message.answer("Хз")
			case 2:
				pass
			case 3:
				pass
			case 4:
				pass

#	elif callback_query.data == "game_darts":
#		await callback_query.message.answer("🎯 Игра 'Дартс' запущена! Бросайте дротики!")
#	elif callback_query.data == "game_coin":
#		await callback_query.message.answer("🪙 Игра 'Монетка' запущена! Орел или решка?")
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