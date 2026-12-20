"""Обработка досрочного выхода из игр"""

import uuid

from aiogram import F, Router
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.state import State, StatesGroup

from database import async_session, get_or_create_user, update_stats
from utils import normalize_text

router = Router()

GAME_ELO = {
    1: (15, 2),
    2: (10, 5),
    3: (20, 10),
    4: (12, 6),
}

EXIT_PHRASES = {
    "выйти", "выход", "выход из игры", "стоп", "стоп игра",
    "прекрати игру", "хватит", "хватит играть", "надоело",
    "закончить игру", "завершить игру",
}


def is_exit_request(text: str) -> bool:
    """Проверяет, хочет ли пользователь выйти из игры текстом."""
    return normalize_text(text) in EXIT_PHRASES

# user_id: {"state", "data", "win_elo", "loss_elo", "token", "chat_id", "message_id"}
_pending_exits: dict[int, dict] = {}


def make_exit_keyboard(token):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Да, выйти (поражение)",
                              callback_data=f"confirm_exit_yes:{token}")],
        [InlineKeyboardButton(text="❌ Нет, продолжить",
                              callback_data=f"confirm_exit_no:{token}")],
    ])


class ExitConfirm(StatesGroup):
    waiting = State()


async def _delete_message(bot, chat_id, message_id):
    try:
        await bot.delete_message(chat_id=chat_id, message_id=message_id)
    except Exception:
        pass


async def try_exit(state, message):
    """Отлавливает все попытки пользователя выйти из игры"""
    current_state = await state.get_state()

    if current_state == ExitConfirm.waiting.state:
        return True

    if not current_state or not current_state.endswith(":waiting_for_answer"):
        return False

    data = await state.get_data()
    if data.get("recommendation"):
        return False

    game_id = data.get("game_id")
    if game_id is None or game_id not in GAME_ELO:
        return False

    win_elo, loss_elo = GAME_ELO[game_id]

    user_id = state.key.user_id

    old = _pending_exits.pop(user_id, None)
    if old is not None:
        await _delete_message(message.bot, old["chat_id"], old["message_id"])

    token = uuid.uuid4().hex

    sent = await message.answer(
        "⚠️ Вы действительно хотите выйти из игры?\nБудет засчитано поражение.",
        reply_markup=make_exit_keyboard(token),
    )

    _pending_exits[user_id] = {
        "state": current_state,
        "data": dict(data),
        "win_elo": win_elo,
        "loss_elo": loss_elo,
        "token": token,
        "chat_id": sent.chat.id,
        "message_id": sent.message_id,
    }

    await state.set_state(ExitConfirm.waiting)
    return True


@router.callback_query(F.data.startswith("confirm_exit_yes:"))
async def confirm_exit_yes(callback_query, state, user_id, username):
    token = callback_query.data.split(":", 1)[1]
    pending = _pending_exits.get(user_id)

    if pending is None or pending["token"] != token:
        await callback_query.answer("Это сообщение устарело", show_alert=True)
        await _delete_message(
            callback_query.bot,
            callback_query.message.chat.id,
            callback_query.message.message_id,
        )
        return

    _pending_exits.pop(user_id, None)

    async with async_session() as session:
        await get_or_create_user(session, user_id, username)
        await update_stats(session, user_id, pending["win_elo"], pending["loss_elo"], False)
        await session.commit()

    await state.clear()
    await callback_query.answer("Игра отменена. Поражение засчитано.")

    await _delete_message(callback_query.bot, pending["chat_id"], pending["message_id"])
    
    from menu import send_main_menu

    await send_main_menu(callback_query.message, callback_query.from_user.first_name, user_id=user_id, username=username) 
    
@router.callback_query(F.data.startswith("confirm_exit_no:"))
async def confirm_exit_no(callback_query, state, user_id):
    token = callback_query.data.split(":", 1)[1]
    pending = _pending_exits.get(user_id)

    if pending is None or pending["token"] != token:
        await callback_query.answer("Это сообщение устарело", show_alert=True)
        await _delete_message(
            callback_query.bot,
            callback_query.message.chat.id,
            callback_query.message.message_id,
        )
        return

    _pending_exits.pop(user_id, None)

    await state.set_state(pending["state"])
    await state.set_data(pending["data"])
    await callback_query.answer("Продолжай играть :)")

    await _delete_message(callback_query.bot, pending["chat_id"], pending["message_id"])


@router.message(ExitConfirm.waiting)
async def exit_confirm_message(message, state, user_id):
    pending = _pending_exits.get(user_id)
    if pending is None:
        await state.clear()
        await message.answer("Ошибка. Используйте /start.")
        return

    await _delete_message(message.bot, pending["chat_id"], pending["message_id"])

    sent = await message.answer(
        "⚠️ Пожалуйста, подтвердите выход кнопкой ниже или продолжите игру.",
        reply_markup=make_exit_keyboard(pending["token"]),
    )
    pending["chat_id"] = sent.chat.id
    pending["message_id"] = sent.message_id