"""Стани скінченного автомата (FSM) для користувацьких діалогів."""
from __future__ import annotations

from aiogram.fsm.state import State, StatesGroup


class UserStates(StatesGroup):
    """Базові стани користувача."""
    main_menu = State()
    discipline_selection = State()
    topic_selection = State()
    in_quiz = State()
    quiz_finished = State()
    profile_view = State()
    leaderboard_view = State()


class AdminStates(StatesGroup):
    """Стани адмін-панелі."""
    admin_menu = State()
    adding_question_text = State()
    adding_question_type = State()
    adding_question_options = State()
    adding_question_difficulty = State()
    adding_question_explanation = State()
