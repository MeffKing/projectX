from aiogram import F, Router
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.state import State, StatesGroup

from database import async_session, get_or_create_user, update_stats

router = Router()

GAME_ELO = {
    1: (15, 2),
    2: (10, 5),
    3: (20, 10),
}

_pending_exits: dict[int, dict] = {}

keyboard_exit = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="✅ Да, выйти (поражение)", callback_data="confirm_exit_yes")
    ],[
        InlineKeyboardButton(text="❌ Нет, продолжить", callback_data="confirm_exit_no")
    ]
])

class ExitConfirm(StatesGroup):
    waiting = State()


async def try_exit(state, message):
    current_state = await state.get_state()

    if current_state == ExitConfirm.waiting.state:
        await message.answer("⚠️ Пожалуйста, подтвердите выход кнопкой ниже или продолжите игру.", reply_markup=keyboard_exit)
        return True

    if not current_state or not current_state.endswith(":waiting_for_answer"):
        return False

    data = await state.get_data()
    game_id = data.get("game_id")

    win_elo, loss_elo = GAME_ELO[game_id]

    user_id = state.key.user_id

    _pending_exits[user_id] = {
        "state": current_state,
        "data": dict(data),
        "win_elo": win_elo,
        "loss_elo": loss_elo,
    }

    await state.set_state(ExitConfirm.waiting)
    await message.answer("⚠️ Вы действительно хотите выйти из игры?\nБудет засчитано поражение.", reply_markup=keyboard_exit)
    return True


@router.callback_query(F.data == "confirm_exit_yes")
async def confirm_exit_yes(callback_query, state, user_id, username):
    pending = _pending_exits.pop(user_id, None)

    if pending is None:
        await callback_query.answer("Вы не в игре", show_alert=True)
        await state.clear()
        return

    async with async_session() as session:
        await get_or_create_user(session, user_id, username)
        await update_stats(session, user_id, pending["win_elo"], pending["loss_elo"], False)
        await session.commit()

    await state.clear()
    await callback_query.answer("Игра отменена. Поражение засчитано.")

@router.callback_query(F.data == "confirm_exit_no")
async def confirm_exit_no(callback_query, state, user_id):
    pending = _pending_exits.pop(user_id, None)

    if pending is not None:
        await state.set_state(pending["state"])
        await state.set_data(pending["data"])
        await callback_query.answer("Продолжай играть :)")
        return

    current_state = await state.get_state()

    if current_state and current_state.endswith(":waiting_for_answer"):
        await callback_query.answer("Продолжай играть :)")
        return

    if current_state == ExitConfirm.waiting.state:
        await state.clear()
        await callback_query.answer("Игра уже завершена", show_alert=True)
        return

    await callback_query.answer()


@router.message(ExitConfirm.waiting)
async def exit_confirm_message(message, state):
    await message.answer("⚠️ Пожалуйста, подтвердите выход кнопкой ниже или продолжите игру.", reply_markup=keyboard_exit)