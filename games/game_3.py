import json
from pathlib import Path
from random import choice

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile
from aiogram import F, Router
from aiogram.fsm.state import State, StatesGroup

from menu import send_main_menu
from database import async_session, get_or_create_user, update_stats
from games.game_control import try_exit

router = Router()

#Клавиатуры
keyboard_start = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="◀️ В меню", callback_data="game3_menu"),
        InlineKeyboardButton(text="Начать", callback_data="game3_play")
    ]
])

keyboard_end = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="🎮 Сыграть ещё раз", callback_data="game3_play")
    ], [
        InlineKeyboardButton(text="◀️ В меню", callback_data="game3_menu")
    ]
])

###############
WIN_ELO = 15
LOSS_ELO = 2

PLAYER_X = "❌"
PLAYER_O = "⭕"

IMG_DIR = Path(__file__).resolve().parent.parent
GAME_3_IMAGE = IMG_DIR / "img" / "game_2.jpg" #TODO: GET GAME_3 ICON
image = FSInputFile(GAME_3_IMAGE)

################
class TtacStates(StatesGroup):
    waiting_for_answer = State()

################
async def start(message):
    await message.answer_photo(image, caption="Это крестики-нолики! Выбираешь сторону и играешь!.\nГотов начинать?", reply_markup=keyboard_start)



@router.callback_query(F.data == "game3_play")
async def game_ttac(callback_query, state):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return
    await state.set_state(TtacStates.waiting_for_answer)

    keyboard_team=InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="❌ Крестики", callback_data="game3_team_X"),
        InlineKeyboardButton(text="⭕ Нолики", callback_data="game3_team_O")
    ]
    ])
    await callback_query.message.answer("Выбирай сторону 👇", reply_markup=keyboard_team)


@router.callback_query(TtacStates.waiting_for_answer, F.data == "game3_team_X")
async def pick_X(callback_query, state):
    await callback_query.answer()
    await prepare(callback_query.message, state, player_team=PLAYER_X)

@router.callback_query(TtacStates.waiting_for_answer, F.data == "game3_team_O")
async def pick_O(callback_query, state):
    await callback_query.answer()
    await prepare(callback_query.message, state, player_team=PLAYER_O)


async def prepare(message, state, player_team):
    console_board=[['' for _ in range(3)] for _ in range(3)]
    keyboard_game = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text=" ", callback_data=f"game3_cell_{i}_{j}") for j in range(3)] for i in range(3)])
    
    await state.update_data(board=console_board, player_team=player_team, bot_team=PLAYER_O if player_team == PLAYER_X else PLAYER_X)
    await state.set_state(TtacStates.waiting_for_answer)

    await message.answer(reply_markup=keyboard_game)


@router.callback_query(TtacStates.waiting_for_answer, F.data == f"game3_cell_0_0")
async def tic_tac(message, state):
    await state.set_state(TtacStates.waiting_for_answer)
    await message.answer(f"Ваш ход:")
    #TODO: PLAYER-BOT TURNS, MINIMAX FOR BOT





@router.callback_query(F.data == "game3_menu")
async def go_to_menu(callback_query, state):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return

    await state.clear()
    user_msg = callback_query.from_user
    await send_main_menu(callback_query.message, user_msg.first_name, user_id=user_msg.id, username=user_msg.username)