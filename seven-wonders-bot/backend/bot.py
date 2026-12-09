"""Thin Telegram bot: /start opens 7 Wonders Mini App."""

from __future__ import annotations

import logging

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import (
    Message,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    WebAppInfo,
)

log = logging.getLogger("seven_wonders.bot")


def webapp_keyboard(webapp_url: str, start_param: str | None = None) -> InlineKeyboardMarkup:
    url = webapp_url if not start_param else f"{webapp_url}?room={start_param}"
    buttons = [
        [
            InlineKeyboardButton(
                text="🏛️ Открыть 7 Wonders",
                web_app=WebAppInfo(url=url),
            )
        ]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


async def run_bot(token: str, webapp_url: str) -> None:
    bot = Bot(token=token)
    dp = Dispatcher()

    @dp.message(CommandStart())
    async def on_start(message: Message, command: CommandObject) -> None:
        payload = (command.args or "").strip().upper()
        text = (
            "7 Wonders — одновременный драфт через три возраста.\n\n"
            "Открой Mini App, создай комнату или войди по коду. "
            "Рука видна только тебе; чудеса и постройки соседей — всем."
        )
        if payload:
            text = f"Приглашение в комнату {payload}.\n\n" + text
        await message.answer(
            text,
            reply_markup=webapp_keyboard(webapp_url, payload or None),
        )

    @dp.message(Command("help"))
    async def on_help(message: Message) -> None:
        await message.answer(
            "Команды:\n"
            "/start — открыть Mini App\n"
            "/start CODE — открыть с кодом комнаты\n\n"
            "В WebApp: 3–7 игроков, 3 возраста, одновременный драфт. "
            "Каждый ход: постройка, этап чуда или сброс за 3 монеты. "
            "После возрастов — военные и финальный подсчёт."
        )

    @dp.message(F.text)
    async def fallback(message: Message) -> None:
        await message.answer(
            "Жми кнопку Mini App ниже или /start",
            reply_markup=webapp_keyboard(webapp_url),
        )

    log.info("Polling Telegram bot…")
    await dp.start_polling(bot)
