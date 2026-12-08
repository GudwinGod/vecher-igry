# 6 Nimmt! — Telegram Mini App

Рабочая партия **6 Nimmt!** (Take 6) внутри Telegram WebApp: лобби, одновременный выбор карт, 4 ряда, штрафы «быками», классический финал на **66+ быков** с накоплением по раздачам; победитель — меньше быков (ничья без ложного победителя).

Тонкий бот только открывает Mini App (`/start`). Вся игра — в веб-UI.

> Не затрагивает Coup, остальные игры шортлиста и три вечерние игры из корня `vecher-igry`.

## Стек

- **Backend:** Python 3.11+, FastAPI, WebSocket, движок правил 6 Nimmt!
- **Bot:** aiogram 3 (кнопка WebApp)
- **Frontend:** HTML/CSS/JS + `telegram-web-app.js`

## Структура

```
six-nimmt-bot/
  README.md
  requirements.txt
  .env.example
  backend/
    main.py          # HTTP + WS + раздача frontend
    bot.py           # /start → Mini App
    auth.py          # проверка initData
    game/nimmt.py    # правила 6 Nimmt!
  frontend/
    index.html
    styles.css
    app.js
  tests/
    test_nimmt.py
```

## Быстрый старт (локально, без Telegram)

```bash
cd six-nimmt-bot
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Без токена включается DEV_MODE: в UI появятся поля имени/user_id
DEV_MODE=1 python -m uvicorn backend.main:app --host 0.0.0.0 --port 8080
```

Открой http://127.0.0.1:8080 в двух вкладках с разными User ID — создай комнату / войди по коду.

Тесты движка:

```bash
pytest -q
```

## Запуск с Telegram Mini App

1. Создай бота у [@BotFather](https://t.me/BotFather) → получи `TELEGRAM_BOT_TOKEN`.
2. Подними сервер на **публичном HTTPS** (Telegram требует HTTPS для WebApp).  
   Примеры: Cloudflare Tunnel, ngrok, свой VPS с TLS.
3. В BotFather:
   - `/newapp` или Bot Settings → **Configure Mini App** / **Menu Button**
   - URL = твой публичный адрес, например `https://abc.ngrok-free.app`
4. Экспорт переменных и старт:

```bash
cd six-nimmt-bot
source .venv/bin/activate
export TELEGRAM_BOT_TOKEN="токен_от_BotFather"
export WEBAPP_URL="https://твой-публичный-url"
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8080
```

5. В Telegram: открой бота → `/start` → кнопка **Открыть 6 Nimmt!**.

Deep-link в комнату: `/start CODE` (бот откроет Mini App с `?room=CODE`).

## Правила в боте (кратко)

| Ситуация | Что происходит |
|----------|----------------|
| Раздача | Каждому 10 карт (1–104); 4 стартовых ряда по 1 карте |
| Ход | Все одновременно выбирают по 1 карте из руки |
| Раскладка | Карты вскрываются по возрастанию и кладутся в «ближайший» ряд снизу |
| 6-я карта | Игрок забирает ряд (быки в штраф) — его карта начинает новый ряд |
| Ниже всех | Игрок сам выбирает, какой ряд забрать |
| Быки | ×5 → 2; ×10 → 3; ×11 → 5; 55 → 7; иначе 1 |
| Конец раздачи | Если никто не набрал **66+** быков — новая раздача, счёт **копится** |
| Победа | Как только у кого-то ≥66: меньше быков побеждает; равный минимум → **ничья** (`winner_id = null`) |

## API (для отладки)

- `GET /api/health`
- `POST /api/room/create|join|ready|start`
- `POST /api/game/choose` — `{ card }`
- `POST /api/game/pick_row` — `{ row_index }`
- `WS /ws/{code}?user_id=`

Авторизация: тело с `init_data` из `Telegram.WebApp.initData`. В DEV — `user_id` + `name`.
