"""Состояния, общие для команд и языкового слоя."""

from aiogram.fsm.state import State, StatesGroup


class FindStates(StatesGroup):
    waiting_username = State()
