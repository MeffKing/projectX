from dotenv import load_dotenv
load_dotenv()

import os
import asyncio

from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.filters import Command
from aiogram import Bot, Dispatcher, F

from games import game_1, game_2, game_3, game_4, game_control
from games.game_control import try_exit
from menu import send_main_menu
from database import (
    init_db, async_session, get_user_by_username,
    get_user_by_id, get_or_create_user, hide_username, get_users_count,
)
from middlewares import UserMiddleware
from utils import send_image, format_profile, FindStates
from keyboars import KEYBOARD_GAMES, KEYBOARD_PROFILE
from leaderboard import build_leaderboard, PAGE_SIZE
from texts import HELP_TEXT
from recommendations import recommend_for_user, format_recommendation
from assistant import router as assistant_router, KEYBOARD_RECOMMEND, KEYBOARD_HELP

BOT_TOKEN = os.environ["BOT_TOKEN"]
TELEGRAM_PROXY = os.environ["TELEGRAM_PROXY"] if os.environ["TELEGRAM_PROXY"] else None
session = AiohttpSession(proxy=TELEGRAM_PROXY)
bot = Bot(token=BOT_TOKEN, session=session)
dp = Dispatcher()

user_middleware = UserMiddleware()
dp.message.middleware(user_middleware)
dp.callback_query.middleware(user_middleware)

dp.include_router(game_1.router)
dp.include_router(game_2.router)
dp.include_router(game_3.router)
dp.include_router(game_4.router)
dp.include_router(game_control.router)
# Забирает все, что не приняли роутеры выше
dp.include_router(assistant_router)


@dp.message(Command("start"))
async def cmd_start(message, state):
    if await try_exit(state, message):
        return
    await state.clear()
    user = message.from_user
    await send_main_menu(message, user.first_name, user_id=user.id, username=user.username)


@dp.message(Command("games"))
async def cmd_games(message, state):
    if await try_exit(state, message):
        return
    await state.clear()
    await send_image(message, "Выбирай игру 👇", "games_list", reply_markup=KEYBOARD_GAMES)


@dp.message(Command("leaderboard"))
async def cmd_leaderboard(message, state):
    if await try_exit(state, message):
        return
    await state.clear()
    text, keyboard = await build_leaderboard(page=0)
    await send_image(message, text, "leaderboard", reply_markup=keyboard)


@dp.message(Command("help"))
async def cmd_help(message, state):
    if await try_exit(state, message):
        return
    await state.clear()
    await send_image(message, HELP_TEXT, "help", reply_markup=KEYBOARD_HELP)


@dp.message(Command("profile"))
async def cmd_profile(message, state, user_id, username: str | None):
    if await try_exit(state, message):
        return
    await state.clear()
    async with async_session() as session:
        user = await get_or_create_user(session, user_id, username)
    await send_image(message, format_profile(user), "profile", reply_markup=KEYBOARD_PROFILE(user))


@dp.message(Command("recommend"))
async def cmd_recommend(message, state, user_id):
    if await try_exit(state, message):
        return
    await state.clear()
    recommendation = await recommend_for_user(user_id)
    if recommendation.get("question") is not None:
        await game_1.prepare_recommendation(state, recommendation["question"])
    await send_image(message, format_recommendation(recommendation), "recommend", reply_markup=KEYBOARD_RECOMMEND)


@dp.message(Command("find"))
async def cmd_find(message, state):
    if await try_exit(state, message):
        return
    await state.clear()
    await state.set_state(FindStates.waiting_username)
    await message.answer("🔎 Введи юзернейм игрока (можно без @):")


@dp.message(FindStates.waiting_username)
async def process_find_username(message, state):
    raw = (message.text or "").strip().lstrip("@")
    if not raw:
        await message.answer("Некорректный юзернейм. Попробуй ещё раз")
        return
    await state.clear()

    async with async_session() as session:
        target = None
        id_candidate = raw
        if id_candidate.lower().startswith("id"):
            id_candidate = id_candidate[2:]
        if id_candidate.isdigit():
            target = await get_user_by_id(session, int(id_candidate))
        if target is None:
            target = await get_user_by_username(session, raw)

    if target is None:
        await message.answer(
            f"😕 Игрок «{raw}» не найден.\n\n"
            "Возможно, он скрыл юзернейм - попробуй найти по его ID "
            "(например, id12345 или просто 12345).")
        return

    await send_image(message, format_profile(target), "profile")


@dp.callback_query(F.data == "games_list")
async def games_list_callback(callback_query, state):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return
    await state.clear()
    await send_image(callback_query.message, "Выбирай игру 👇", "games_list", reply_markup=KEYBOARD_GAMES, edit=True,)


@dp.callback_query(F.data == "recommend")
async def recommend_callback(callback_query, state, user_id):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return
    await state.clear()
    recommendation = await recommend_for_user(user_id)
    if recommendation.get("question") is not None:
        await game_1.prepare_recommendation(state, recommendation["question"])
    await send_image(callback_query.message, format_recommendation(recommendation), "recommend", reply_markup=KEYBOARD_RECOMMEND, edit=True)


@dp.callback_query(F.data == "game_1")
async def game_1_callback(callback_query, state):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return
    await state.clear()
    await game_1.start(callback_query.message)


@dp.callback_query(F.data == "game_2")
async def game_2_callback(callback_query, state):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return
    await state.clear()
    await game_2.start(callback_query.message)


@dp.callback_query(F.data == "game_3")
async def game_3_callback(callback_query, state):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return
    await game_3.start(callback_query.message, state)


@dp.callback_query(F.data == "game_4")
async def game_4_callback(callback_query, state):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return
    await state.clear()
    await game_4.start(callback_query.message)


@dp.callback_query(F.data == "leaderboard")
async def leaderboard_callback(callback_query, state):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return
    await state.clear()
    text, keyboard = await build_leaderboard(page=0)
    await send_image(callback_query.message, text, "leaderboard", reply_markup=keyboard, edit=True)


@dp.callback_query(F.data.startswith("lb:page:"))
async def lb_page(callback_query, state):
    page = int(callback_query.data.split(":")[2])
    if await try_exit(state, callback_query.message):
        await callback_query.answer()
        return
    await state.clear()

    async with async_session() as session:
        total = await get_users_count(session)
    last_page = max(0, (total - 1) // PAGE_SIZE) if total else 0

    if page < 0:
        await callback_query.answer("⛔ Это первая страница", show_alert=True)
        return
    if page > last_page:
        await callback_query.answer("⛔ Это последняя страница", show_alert=True)
        return

    await callback_query.answer()
    text, keyboard = await build_leaderboard(page)
    await send_image(callback_query.message, text, "leaderboard", reply_markup=keyboard, edit=True)


@dp.callback_query(F.data == "profile")
async def profile_callback(callback_query, state, user_id, username=None):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return
    await state.clear()

    async with async_session() as session:
        user = await get_or_create_user(session, user_id, username)
    await send_image(callback_query.message, format_profile(user), "profile", reply_markup=KEYBOARD_PROFILE(user), edit=True)


@dp.callback_query(F.data == "toggle_hide_username")
async def toggle_hide_username_callback(callback_query, state, user_id, username=None):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return
    await state.clear()

    async with async_session() as session:
        await get_or_create_user(session, user_id, username)
        user = await hide_username(session, user_id)
    await send_image(callback_query.message, format_profile(user), "profile", reply_markup=KEYBOARD_PROFILE(user), edit=True)


@dp.callback_query(F.data == "help")
async def help_callback(callback_query, state):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return
    await state.clear()
    await send_image(callback_query.message, HELP_TEXT, "help", reply_markup=KEYBOARD_HELP, edit=True)


@dp.callback_query(F.data == "back_to_menu")
async def back_to_menu_callback(callback_query, state):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return
    await state.clear()

    user = callback_query.from_user
    message = callback_query.message

    try:
        await send_main_menu(message, user.first_name, user_id=user.id, username=user.username, edit=True)
    except Exception:
        await message.delete()
        await send_main_menu(message, user.first_name, user_id=user.id, username=user.username, edit=False)


async def main():
    await init_db()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())