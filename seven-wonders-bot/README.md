# 7 Wonders — Telegram Mini App

Рабочая партия **7 Wonders** внутри Telegram WebApp: лобби 3–7, одновременный драфт трёх возрастов, постройки / чудеса / сброс, военные конфликты, полный подсчёт и победитель.

Тонкий бот только открывает Mini App (`/start`). Вся игра — в веб-UI.

> Не затрагивает Coup, 6 Nimmt!, остальные игры шортлиста и три вечерние игры из корня `vecher-igry`.

## Стек

- **Backend:** Python 3.11+, FastAPI, WebSocket, движок правил 7 Wonders
- **Bot:** aiogram 3 (кнопка WebApp)
- **Frontend:** HTML/CSS/JS + `telegram-web-app.js` (подсказки + анимации)

## Структура

```
seven-wonders-bot/
  README.md
  requirements.txt
  .env.example
  backend/
    main.py              # HTTP + WS + раздача frontend
    bot.py               # /start → Mini App
    auth.py              # проверка initData
    game/
      seven_wonders.py   # лобби, драфт, война, подсчёт
      cards.py           # каталог карт I–III + гильдии
      wonders.py         # 7 чудес (сторона A)
  frontend/
    index.html           # UI + инструкции
    styles.css
    app.js               # coach-подсказки, toast/motion
  tests/
    test_seven_wonders.py
```

## Быстрый старт (локально, без Telegram)

```bash
cd seven-wonders-bot
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Без токена включается DEV_MODE: в UI появятся поля имени/user_id
DEV_MODE=1 python -m uvicorn backend.main:app --host 0.0.0.0 --port 8080
```

Открой http://127.0.0.1:8080 в **трёх** вкладках с разными User ID (101 / 102 / 103) — создай комнату / войди по коду / «Готов» / «Начать».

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
cd seven-wonders-bot
source .venv/bin/activate
export TELEGRAM_BOT_TOKEN="токен_от_BotFather"
export WEBAPP_URL="https://твой-публичный-url"
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8080
```

5. В Telegram: открой бота → `/start` → кнопка **Открыть 7 Wonders**.

Deep-link в комнату: `/start CODE` (бот откроет Mini App с `?room=CODE`).

## Инструкции UI

| Экран | Что делать |
|-------|------------|
| Меню | «Создать комнату» или код + «Войти». В dev — задай имя и User ID. |
| Лобби | «Готов»; хост при 3–7 жмёт «Начать». Код комнаты — в чипе сверху (⧉ копирует). |
| Драфт | Выбери карту в руке → **Построить** / **Чудо** / **Сброс +3**. Можно сменить, пока не все сходили. |
| Олимпия | Если доступна бесплатная постройка возраста — кнопка «Бесплатно (Олимпия)». |
| Галикарнас | После этапа чуда — выбери карту из сброса (бесплатно). |
| Финал | Разбивка очков по категориям; победитель или ничья. |
| Правила | Кнопка **«Правила»** в шапке (меню, лобби, партия) — модал с полными правилами по разделам и ключевыми пунктами. |

Coach-панель сверху подсказывает текущий шаг; toast/flash — вскрытие, передача рук, война, смена монет, победа. Полные правила — отдельной кнопкой «Правила».

## Правила в боте (кратко)

| Ситуация | Что происходит |
|----------|----------------|
| Старт | Случайные чудеса (A), по 3 монеты, возраст I |
| Раунд драфта | Все одновременно: постройка / этап чуда / сброс |
| Передача | I и III — влево; II — вправо; 6 раундов, 7-я карта в сброс |
| Война | Конец возраста: сила с соседями → +1/+3/+5 или −1 |
| Подсчёт | Военные + казна÷3 + чудо + синие + коммерция + гильдии + наука |
| Победа | Больше очков; при равенстве — больше монет; иначе ничья |

## API (для отладки)

- `GET /api/health`
- `POST /api/room/create|join|ready|start`
- `POST /api/game/play` — `{ card_id, action: build\|wonder\|discard, free? }`
- `POST /api/game/hali` — `{ card_id }` (Галикарнас)
- `WS /ws/{code}?user_id=`

Авторизация: тело с `init_data` из `Telegram.WebApp.initData`. В DEV — `user_id` + `name`.
