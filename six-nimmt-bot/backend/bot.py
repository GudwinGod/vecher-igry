"""Thin Telegram bot: /start opens 6 Nimmt! Mini App."""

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

log = logging.getLogger("nimmt.bot")


def webapp_keyboard(webapp_url: str, start_param: str | None = None) -> InlineKeyboardMarkup:
    url = webapp_url if not start_param else f"{webapp_url}?room={start_param}"
    buttons = [
        [
            InlineKeyboardButton(
                text="🐂 Открыть 6 Nimmt!",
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
            "6 Nimmt! — одновременный выбор карт и штрафы «быками».\n\n"
            "Открой Mini App, создай комнату или войди по коду. "
            "Рука видна только тебе; ряды — всем."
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
            "В WebApp: раздача по 10 карт, 4 ряда, одновременный ход, "
            "6-я карта забирает ряд. Играем до 66+ быков у кого-то "
            "(счёт копится по раздачам); меньше быков — победа, равный минимум — ничья."
        )

    @dp.message(F.text)
    async def fallback(message: Message) -> None:
        await message.answer(
            "Жми кнопку Mini App ниже или /start",
            reply_markup=webapp_keyboard(webapp_url),
        )

    log.info("Polling Telegram bot…")
    await dp.start_polling(bot)
