"""Thin Telegram bot: /start, create/join room deep-links into Mini App."""

from __future__ import annotations

import logging
from urllib.parse import urlencode

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import (
    Message,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    WebAppInfo,
)

log = logging.getLogger("coup.bot")


def webapp_keyboard(webapp_url: str, start_param: str | None = None) -> InlineKeyboardMarkup:
    url = webapp_url
    if start_param:
        sep = "&" if "?" in webapp_url else "?"
        url = f"{webapp_url}{sep}{urlencode({'tgWebAppStartParam': start_param})}"
        # Telegram opens Mini App with start_param via Button; also pass as fragment-friendly query
        url = webapp_url
        # Official way: web_app button + startapp deep link uses start_param separately
    buttons = [
        [
            InlineKeyboardButton(
                text="🃏 Открыть Coup",
                web_app=WebAppInfo(url=webapp_url if not start_param else f"{webapp_url}?room={start_param}"),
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
            "Coup — блеф и влияния.\n\n"
            "Открой Mini App, создай комнату или войди по коду. "
            "Карты влияния видны только тебе."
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
            "В WebApp: создать/войти в комнату, ждать хостa, играть по правилам Coup "
            "(доход, помощь, переворот, налог, убийство, кража, обмен; блок и challenge)."
        )

    @dp.message(F.text)
    async def fallback(message: Message) -> None:
        await message.answer(
            "Жми кнопку Mini App ниже или /start",
            reply_markup=webapp_keyboard(webapp_url),
        )

    log.info("Polling Telegram bot…")
    await dp.start_polling(bot)
