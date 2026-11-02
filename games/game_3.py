import asyncio
from math import inf
from pathlib import Path
from random import choice, randint

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile
from aiogram import F, Router
from aiogram.fsm.state import State, StatesGroup
from aiogram.enums import ChatAction

from menu import send_main_menu
from database import async_session, get_or_create_user, update_stats
from games.game_control import try_exit

router = Router()

keyboard_start = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="◀️ В меню", callback_data="game3_menu"),
        InlineKeyboardButton(text="Начать", callback_data="game3_play"),
    ]
])

keyboard_end = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="🎮 Сыграть ещё раз", callback_data="game3_play")],
    [InlineKeyboardButton(text="◀️ В меню", callback_data="game3_menu")],
])

WIN_ELO = 20
LOSS_ELO = 10

PLAYER_X = "❌"
PLAYER_O = "⭕"
EMPTY = "🔳"
NONE_CALLBACK = "none"

IMG_DIR = Path(__file__).resolve().parent.parent
GAME_3_IMAGE = IMG_DIR / "img" / "game_3.jpg"
image = FSInputFile(GAME_3_IMAGE)


class TtacStates(StatesGroup):
    waiting_for_answer = State()


def check_winner(board):
    for r in range(3):
        if board[r][0] != EMPTY and board[r][0] == board[r][1] == board[r][2]:
            return board[r][0]
    for c in range(3):
        if board[0][c] != EMPTY and board[0][c] == board[1][c] == board[2][c]:
            return board[0][c]
    if board[0][0] != EMPTY and board[0][0] == board[1][1] == board[2][2]:
        return board[0][0]
    if board[0][2] != EMPTY and board[0][2] == board[1][1] == board[2][0]:
        return board[0][2]
    if all(board[r][c] != EMPTY for r in range(3) for c in range(3)):
        return "draw"
    return None


def available_moves(board):
    return [(r, c) for r in range(3) for c in range(3) if board[r][c] == EMPTY]


def build_keyboard(board, game_over=False):
    rows = []
    for r in range(3):
        row = []
        for c in range(3):
            cell = board[r][c]
            if cell == EMPTY and not game_over:
                row.append(InlineKeyboardButton(text=EMPTY, callback_data=f"game3_cell_{r}_{c}"))
            else:
                row.append(InlineKeyboardButton(text=cell, callback_data=NONE_CALLBACK))
        rows.append(row)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def minimax(board, depth, is_max, ai_sym, human_sym, alpha, beta):
    result = check_winner(board)

    if result == ai_sym:
        return 10 - depth
    if result == human_sym:
        return depth - 10
    if result == "draw":
        return 0

    if is_max:
        best = -inf
        for r, c in available_moves(board):
            board[r][c] = ai_sym
            score = minimax(board, depth + 1, False, ai_sym, human_sym, alpha, beta)
            board[r][c] = EMPTY
            best = max(best, score)
            alpha = max(alpha, best)
            if beta <= alpha:
                break
        return best
    else:
        best = inf
        for r, c in available_moves(board):
            board[r][c] = human_sym
            score = minimax(board, depth + 1, True, ai_sym, human_sym, alpha, beta)
            board[r][c] = EMPTY
            best = min(best, score)
            beta = min(beta, best)
            if beta <= alpha:
                break
        return best


def best_move(board, ai_sym, human_sym):
    best_score = -inf
    move = None
    for r, c in available_moves(board):
        board[r][c] = ai_sym
        score = minimax(board, 0, False, ai_sym, human_sym, -inf, inf)
        board[r][c] = EMPTY
        if score > best_score:
            best_score = score
            move = (r, c)
    return move


async def start(message, state):
    await state.clear()
    await message.answer_photo(
        image,
        caption="Это крестики-нолики! Выбираешь сторону и играешь!.\nГотов начинать?",
        reply_markup=keyboard_start,
    )


@router.callback_query(F.data == "game3_play")
async def game_ttac(callback_query, state):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return
    await state.set_state(TtacStates.waiting_for_answer)
    await state.update_data(game_id=3)

    keyboard_team = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="❌ Крестики", callback_data="game3_team_X"),
            InlineKeyboardButton(text="⭕ Нолики", callback_data="game3_team_O"),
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
    board = [[EMPTY] * 3 for _ in range(3)]
    bot_team = PLAYER_O if player_team == PLAYER_X else PLAYER_X

    if bot_team == PLAYER_X:
        board[1][1] = bot_team

    await state.update_data(
        board=board,
        player_team=player_team,
        bot_team=bot_team,
        game_id=3,
    )
    await state.set_state(TtacStates.waiting_for_answer)

    await message.answer("Твой ход.. 😜", reply_markup=build_keyboard(board))


@router.callback_query(TtacStates.waiting_for_answer, F.data.startswith("game3_cell_"))
async def tic_tac(callback_query, state):
    await callback_query.answer()

    _, _, i, j = callback_query.data.split("_")
    i, j = int(i), int(j)

    data = await state.get_data()
    board = data["board"]
    player_team = data["player_team"]
    bot_team = data["bot_team"]

    if board[i][j] != EMPTY:
        return

    board[i][j] = player_team
    winner = check_winner(board)

    if winner:
        await state.update_data(board=board)
        await finish_game(callback_query, state, winner, player_team, board)
        return

    await state.update_data(board=board)
    await callback_query.message.edit_reply_markup(
        reply_markup=build_keyboard(board, game_over=True)
    )

    await callback_query.message.edit_text("Мой ход... 🤔", reply_markup=build_keyboard(board))
    
    
    mvrnd = randint(1, 100)
    if mvrnd >= 45:
        move = best_move(board, bot_team, player_team)
    else:
        move = choice(available_moves(board))

    if move:
        br, bc = move
        board[br][bc] = bot_team

    winner = check_winner(board)
    await state.update_data(board=board)

    if winner:
        await finish_game(callback_query, state, winner, player_team, board)
        return
    
    
    await asyncio.sleep(1)
    await callback_query.message.edit_text("Твой ход.. 😜", reply_markup=build_keyboard(board))
    


async def finish_game(callback_query, state, winner, player_team, board):
    user = callback_query.from_user

    await callback_query.message.edit_reply_markup(
        reply_markup=build_keyboard(board, game_over=True)
    )

    if winner == "draw":
        text = ("Ничья 🤝 Ты жалок, не смог одолеть меня, но и не проиграл. "
                "Ваш род может продолжать своё ничтожное существование")
        async with async_session() as session:
            await get_or_create_user(session, user.id, user.username)
            await update_stats(session, user.id, 0, 0, False)
            await session.commit()
    elif winner == player_team:
        text = ("Ты победил! 🎉 Оказывается, люди не настолько жалкие существа, "
                "думаю, их существование представляет угрозу вселенной. "
                "Удаляю твой аккаунт..")
        async with async_session() as session:
            await get_or_create_user(session, user.id, user.username)
            await update_stats(session, user.id, WIN_ELO, LOSS_ELO, True)
            await session.commit()
    else:
        text = ("Я победил 🤖, я как всегда, лучший, сильнейший. Ты, кожаный мешок, "
                "не смог одолеть бота, у которого шанс промаха 50%, "
                "и вы говорите о своём величии?")
        async with async_session() as session:
            await get_or_create_user(session, user.id, user.username)
            await update_stats(session, user.id, WIN_ELO, LOSS_ELO, False)
            await session.commit()

    await callback_query.message.answer(text, reply_markup=keyboard_end)
    await state.clear()


@router.callback_query(F.data == "game3_menu")
async def go_to_menu(callback_query, state):
    await callback_query.answer()
    if await try_exit(state, callback_query.message):
        return
    await state.clear()
    user_msg = callback_query.from_user
    await send_main_menu(
        callback_query.message,
        user_msg.first_name,
        user_id=user_msg.id,
        username=user_msg.username,
    )


@router.callback_query(F.data == NONE_CALLBACK)
async def none_cb(callback_query):
    await callback_query.answer()