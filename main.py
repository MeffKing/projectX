from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile, InputMediaPhoto
from aiogram import Bot, Dispatcher, F
from aiogram.fsm.state import State, StatesGroup

from games import game_1, game_2, game_3, game_control
from games.game_control import try_exit
from menu import send_main_menu
from database import init_db, async_session, get_top_users, get_user_by_username, get_user_by_id, get_or_create_user, hide_username, get_users_count
from middlewares import UserMiddleware

from dotenv import load_dotenv
from pathlib import Path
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
dp.include_router(game_2.router)
dp.include_router(game_3.router)
dp.include_router(game_control.router)


BASE_DIR = Path(__file__).resolve().parent
PLACEHOLDER_PATH = BASE_DIR / "img" / "placeholder.png"

PAGE_SIZE = 10

HELP_TEXT = (
    "❓ Помощь по играм:\n\n"
    "🤔 Викторина — отвечай на вопросы и получай очки\n"
    "🔤 Виселица — угадывай слово по буквам\n"
    "❌⭕ Крестики-Нолики — сыграй против бота\n"
    "🎮 Игра 4 — скоро...\n\n"
    "🏆 Таблица лидеров — посмотреть рейтинг игроков\n"
    "👤 Мой профиль — ваша статистика"
)

async def send_placeholder(message, caption, reply_markup, edit=False):
    if edit:
        await message.edit_media(InputMediaPhoto(media=FSInputFile(PLACEHOLDER_PATH), caption=caption), reply_markup=reply_markup)
    else:
        await message.answer_photo(FSInputFile(PLACEHOLDER_PATH), caption=caption, reply_markup=reply_markup)
    

def KEYBOARD_PROFILE(user):
    toggle_text = "Показать юзернейм" if user.hide_username else "Скрыть юзернейм"
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=toggle_text, callback_data="toggle_hide_username")],
        [InlineKeyboardButton(text="◀️ В меню", callback_data="back_to_menu")]
    ])


def KEYBOARD_LEADERBOARD(page):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="◀️ Назад", callback_data=f"lb:page:{page - 1}"),
            InlineKeyboardButton(text="Вперёд ▶️", callback_data=f"lb:page:{page + 1}")
        ], [
            InlineKeyboardButton(text="◀️ В меню", callback_data="back_to_menu")
        ]
    ])


KEYBOARD_HELP = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="◀️ В меню", callback_data="back_to_menu")]
])

KEYBOARD_GAMES = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="Викторина", callback_data="game_1"),
        InlineKeyboardButton(text="Виселица", callback_data="game_2"),
    ], [
        InlineKeyboardButton(text="Крестики-Нолики", callback_data="game_3"),
        InlineKeyboardButton(text="Игра 4", callback_data="game_4"),
    ], [
        InlineKeyboardButton(text="◀️ В меню", callback_data="back_to_menu")
    ]
])



async def build_leaderboard(page = 0):
    async with async_session() as session:
        top = await get_top_users(session, limit=PAGE_SIZE, offset=page * PAGE_SIZE)
        total = await get_users_count(session)

    last_page = max(0, (total - 1) // PAGE_SIZE) if total else 0

    if not top:
        text = "🏆 Пока никто не играл :("
    else:
        lines = []
        for i, u in enumerate(top, start=page * PAGE_SIZE + 1):
            name = f"id{u.user_id}" if (u.hide_username or not u.username) else f"@{u.username}"
            lines.append(f"{i}. {name} — {u.total_elo} очков")
        text = f"🏆 Таблица лидеров (стр. {page + 1}/{last_page + 1}):\n\n" + "\n".join(lines)
        
    return text, KEYBOARD_LEADERBOARD(page)


def format_profile(u):
    winrate = 100 * u.total_wins / u.total_games if u.total_games else 0.0
    name = u.username or f"id{u.user_id}"
    hide_status = "Вкл 🔒" if u.hide_username else "Выкл 🔓"
    return (f"👤 Профиль пользователя @{name}\n\n"
            f"🆔 ID: {u.user_id}\n"
            f"Очки: {u.total_elo}\n"
            f"Побед: {u.total_wins}\n"
            f"Игр сыграно: {u.total_games}\n"
            f"Винрейт: {winrate:.1f}%\n"
            f"Скрытие юзернейма в топе: {hide_status}")


@dp.message(Command("start"))
async def cmd_start(message, state):
    if await try_exit(state, message):
        return
    u = message.from_user
    await send_main_menu(message, u.first_name, user_id=u.id, username=u.username)


@dp.message(Command("games"))
async def cmd_games(message, state):
    if await try_exit(state, message):
        return
    await send_placeholder(message, "Выбирай игру 👇", KEYBOARD_GAMES())


@dp.message(Command("leaderboard"))
async def cmd_board(message, state):
    if await try_exit(state, message):
        return
    text, kb = await build_leaderboard(page=0)
    await send_placeholder(message, text, kb)

@dp.message(Command("help"))
async def cmd_board(message, state):
    if await try_exit(state, message):
        return
    await send_placeholder(message, HELP_TEXT, KEYBOARD_HELP, edit=False)


@dp.message(Command("profile"))
async def cmd_profile(message, state, user_id, username: str | None):
    if await try_exit(state, message):
        return
    async with async_session() as session:
        user = await get_or_create_user(session, user_id, username)
    await send_placeholder(message, format_profile(user), KEYBOARD_PROFILE(user))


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
        if target is None:
            target = await get_user_by_username(session, raw)

    if target is None:
        await message.answer(
            f"😕 Игрок «{raw}» не найден.\n\n"
            "Возможно, он скрыл юзернейм — попробуй найти по его ID "
            "(например, id12345 или просто 12345).")
        return

    await send_placeholder(message, format_profile(target))

    

@dp.callback_query(F.data == "games_list")
async def games_list_callback(callback_query, state):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return
    await send_placeholder(callback_query.message, "Выбирай игру 👇", KEYBOARD_GAMES, edit=True)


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
    await game_3.start(callback_query.message, state)


@dp.callback_query(F.data == "game_4")
async def game_4_callback(callback_query, state):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return
    #await game_4.start(callback_query.message, state)

@dp.callback_query(F.data == "leaderboard")
async def leaderboard_callback(callback_query, state):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return
    text, kb = await build_leaderboard(page=0)
    await send_placeholder(callback_query.message, text, kb, edit=True)


@dp.callback_query(F.data.startswith("lb:page:"))
async def lb_page(callback_query, state):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return
    page = int(callback_query.data.split(":")[2])

    async with async_session() as session:
        total = await get_users_count(session)
    last_page = max(0, (total - 1) // PAGE_SIZE) if total else 0

    if page < 0:
        await callback_query.answer("⛔ Это первая страница", show_alert=True)
        return
    if page > last_page:
        await callback_query.answer("⛔ Это последняя страница", show_alert=True)
        return

    text, kb = await build_leaderboard(page)

    await send_placeholder(callback_query.message, text, kb, edit=True)


@dp.callback_query(F.data == "profile")
async def profile_callback(callback_query, state, user_id, username = None):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return

    async with async_session() as session:
        user = await get_or_create_user(session, user_id, username)

    await send_placeholder(callback_query.message, format_profile(user), KEYBOARD_PROFILE(user), edit=True)


@dp.callback_query(F.data == "toggle_hide_username")
async def toggle_hide_username_callback(callback_query, state, user_id, username = None):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return

    async with async_session() as session:
        await get_or_create_user(session, user_id, username)
        user = await hide_username(session, user_id)

    await send_placeholder(callback_query.message, format_profile(user), KEYBOARD_PROFILE(user), edit=True)


@dp.callback_query(F.data == "help")
async def help_callback(callback_query, state):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return
    await send_placeholder(callback_query.message, HELP_TEXT, KEYBOARD_HELP, edit=True)


@dp.callback_query(F.data == "back_to_menu")
async def back_to_menu_callback(callback_query, state):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return

    u = callback_query.from_user
    msg = callback_query.message

    try:
        await send_main_menu(msg, u.first_name, user_id=u.id, username=u.username, edit=True)
    except:
        await msg.delete()
        await send_main_menu(msg, u.first_name, user_id=u.id, username=u.username, edit=False)


async def main():
    await init_db()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())