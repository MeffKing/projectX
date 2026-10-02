from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram import Bot, Dispatcher, F
from aiogram.fsm.state import State, StatesGroup

from games import game_1, game_2, game_3, game_control
from games.game_control import try_exit
from menu import send_main_menu
from database import init_db, async_session, get_top_users, get_user_by_username, get_user_by_id, get_or_create_user, hide_username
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

# управление играми и модуль выхода
dp.include_router(game_1.router)
dp.include_router(game_2.router)
dp.include_router(game_3.router)
dp.include_router(game_control.router)


def format_profile(u):
    winrate = 100 * u.total_wins / u.total_games if u.total_games else 0.0
    name = u.username or f"id{u.user_id}"
    hide_status = "вкл 🔒" if u.hide_username else "выкл 🔓"
    return (f"👤 Профиль пользователя @{name}\n\n"
            f"🆔 ID: {u.user_id}\n"
            f"Очки: {u.total_elo}\n"
            f"Побед: {u.total_wins}\n"
            f"Игр сыграно: {u.total_games}\n"
            f"Винрейт: {winrate:.1f}%\n"
            f"Скрытие юзернейма в топе: {hide_status}")


async def send_profile(message, user_id, username: str | None):
    async with async_session() as session:
        user = await get_or_create_user(session, user_id, username)

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Показать юзернейм" if user.hide_username else "Скрыть юзернейм", callback_data="toggle_hide_username")]
    ])

    await message.answer(format_profile(user), reply_markup=kb)


@dp.message(Command("start"))
async def cmd_start(message, state):
    if await try_exit(state, message):
        return
    user_msg = message.from_user
    await send_main_menu(message, user_msg.first_name, user_id=user_msg.id, username=user_msg.username)


@dp.message(Command("profile"))
async def cmd_profile(message, state, user_id, username: str | None):
    if await try_exit(state, message):
        return
    await send_profile(message, user_id, username)


class FindStates(StatesGroup):
    waiting_username = State()


@dp.message(Command("find"))
async def cmd_find(message, state):
    if await try_exit(state, message):
        return
    await state.set_state(FindStates.waiting_username)
    await message.answer("🔎 Введи юзернейм игрока (можно без @):")


@dp.message(FindStates.waiting_username)
async def process_find_username(message, state):
    await state.clear()

    raw = (message.text or "").strip().lstrip("@")
    if not raw:
        await message.answer("Некорректный юзернейм. Попробуй ещё раз")
        return

    async with async_session() as session:
        target = None
        id_candidate = raw
        if id_candidate.lower().startswith("id"):
            id_candidate = id_candidate[2:]

        if id_candidate.isdigit():
            target = await get_user_by_id(session, int(id_candidate))

        #если не нашло по ID ищем через юз
        if target is None:
            target = await get_user_by_username(session, raw)

    if target is None:
        await message.answer(
            f"😕 Игрок «{raw}» не найден.\n\n"
            "Возможно, он скрыл юзернейм - попробуй найти по его ID "
            "(например, `id12345` или просто `12345`).", parse_mode="Markdown")
        return

    await message.answer(format_profile(target))


@dp.callback_query(F.data == "games_list")
async def games_list_callback(callback_query, state):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return

    keyboard_games = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="Викторина", callback_data="game_1"),
            InlineKeyboardButton(text="Виселица", callback_data="game_2")
        ],[
            InlineKeyboardButton(text="Игра 3", callback_data="game_3"),
            InlineKeyboardButton(text="Игра 4", callback_data="game_4")
        ],
    ])

    await callback_query.message.answer("Выбирай игру 👇", reply_markup=keyboard_games)


@dp.callback_query(F.data == "game_1")
async def game_1_callback(callback_query, state):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return
    await game_1.start(callback_query.message)


@dp.callback_query(F.data == "game_2")
async def game_2_callback(callback_query, state):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return
    await game_2.start(callback_query.message)


@dp.callback_query(F.data == "game_3")
async def game_3_callback(callback_query, state):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return
    await game_3.start(callback_query.message)


@dp.callback_query(F.data == "game_4")
async def game_4_callback(callback_query, state):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return
    # TODO: запуск игры 4


@dp.callback_query(F.data == "leaderboard")
async def leaderboard_callback(callback_query, state):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return

    async with async_session() as session:
        top = await get_top_users(session, limit=10)

    if not top:
        await callback_query.message.answer("🏆 Пока никто не играл :(")
        return

    lines = []
    for i, u in enumerate(top, start=1):
        if u.hide_username or not u.username:
            name = f"id{u.user_id}"
        else:
            name = "@" + u.username
        lines.append(f"{i}. {name} - {u.total_elo} очков")

    await callback_query.message.answer("🏆 Таблица лидеров:\n\n" + "\n".join(lines))


@dp.callback_query(F.data == "toggle_hide_username")
async def toggle_hide_username_callback(callback_query, state, user_id, username: str | None):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return

    async with async_session() as session:
        await get_or_create_user(session, user_id, username)
        user = await hide_username(session, user_id)

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Показать юзернейм" if user.hide_username else "Скрыть юзернейм", callback_data="toggle_hide_username")]
    ])

    try:
        await callback_query.message.edit_text(format_profile(user), reply_markup=kb)
    except Exception:
        await callback_query.message.answer(format_profile(user), reply_markup=kb)


@dp.callback_query(F.data == "profile")
async def profile_callback(callback_query, state, user_id, username: str | None):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return
    await send_profile(callback_query.message, user_id, username)


@dp.callback_query(F.data == "achievements")
async def achievements_callback(callback_query, state):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return
    await callback_query.message.answer("🎁 Достижения:\n\nСкоро...(наверное)")


@dp.callback_query(F.data == "help")
async def help_callback(callback_query, state):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return
    help_text = '''
❓ Помощь по играм:

🤔 Викторина - отвечайте на вопросы и тренируйте свои навыки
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