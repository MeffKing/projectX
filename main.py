#from aiogram import *
from aiogram.filters import Command
from aiogram.types import Message, FSInputFile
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
    await message.answer_photo(image, caption=text_menu)

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())