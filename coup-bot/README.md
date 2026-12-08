# Coup — Telegram Mini App

Рабочая партия **Coup** внутри Telegram WebApp: лобби/комнаты, влияния (скрыты у игрока), монеты, действия, challenge/block, выбывание и победитель.

Тонкий бот только открывает Mini App (`/start`). Вся игра — в веб-UI.

> Не затрагивает три вечерние игры из корня `vecher-igry` и остальные игры шортлиста.

## Стек

- **Backend:** Python 3.11+, FastAPI, WebSocket, движок правил Coup
- **Bot:** aiogram 3 (кнопка WebApp)
- **Frontend:** HTML/CSS/JS + `telegram-web-app.js`

## Структура

```
coup-bot/
  README.md
  requirements.txt
  .env.example
  backend/
    main.py          # HTTP + WS + раздача frontend
    bot.py           # /start → Mini App
    auth.py          # проверка initData
    game/coup.py     # правила Coup
  frontend/
    index.html
    styles.css
    app.js
  tests/
    test_coup.py
```

## Быстрый старт (локально, без Telegram)

```bash
cd coup-bot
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
cd coup-bot
source .venv/bin/activate
export TELEGRAM_BOT_TOKEN="токен_от_BotFather"
export WEBAPP_URL="https://твой-публичный-url"
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8080
```

5. В Telegram: открой бота → `/start` → кнопка **Открыть Coup**.

Deep-link в комнату: `/start CODE` (бот откроет Mini App с `?room=CODE`).

## Правила (кратко)

Те же тексты есть в UI: на главной «Кратко про роли и действия» и в партии «Справка по действиям».

| Действие | Эффект | Challenge / Block |
|----------|--------|-------------------|
| Доход | +1 | — |
| Иностр. помощь | +2 | блок Герцогом |
| Переворот | −7 при заявке, цель теряет влияние | обязательно при 10+ монетах |
| Налог (Герцог) | +3 | challenge |
| Убийство (Убийца) | **−3 сразу при заявке** (без возврата), цель теряет влияние | challenge; блок Графиней |
| Кража (Капитан) | 2 у цели | challenge; блок Капитан/Посол |
| Обмен (Посол) | 2 карты двора | challenge |

При challenge: правда → оспаривающий теряет влияние (карта заявителя меняется из колоды); блеф → актёр теряет влияние, действие отменяется.  
**Убийство:** 3 монеты списываются в момент заявки; при разоблачённом блефе Убийцы или успешном блоке Графиней монеты **не** возвращаются.

## API (для отладки)

- `GET /api/health`
- `POST /api/room/create|join|ready|start`
- `POST /api/game/action|challenge|pass_challenge|block|…`
- `WS /ws/{code}?user_id=`

Авторизация: тело с `init_data` из `Telegram.WebApp.initData`. В DEV — `user_id` + `name`.
