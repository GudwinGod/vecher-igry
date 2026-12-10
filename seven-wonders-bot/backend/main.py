"""
7 Wonders Mini App server: static frontend + REST/WS game API + optional Telegram bot.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Optional

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from .auth import validate_init_data
from .game.seven_wonders import SevenWondersGame

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("seven_wonders")

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
WEBAPP_URL = os.getenv("WEBAPP_URL", "").strip()
DEV_MODE = os.getenv("DEV_MODE", "0").strip() in ("1", "true", "yes") or not BOT_TOKEN

game = SevenWondersGame()

connections: dict[str, set[WebSocket]] = {}
ws_meta: dict[WebSocket, tuple[str, int]] = {}


class CreateBody(BaseModel):
    init_data: str = ""
    name: str = "Игрок"
    user_id: Optional[int] = None


class JoinBody(BaseModel):
    init_data: str = ""
    code: str
    name: str = "Игрок"
    user_id: Optional[int] = None


class ReadyBody(BaseModel):
    init_data: str = ""
    code: str
    ready: bool = True
    user_id: Optional[int] = None


class StartBody(BaseModel):
    init_data: str = ""
    code: str
    user_id: Optional[int] = None


class PlayBody(BaseModel):
    init_data: str = ""
    code: str
    card_id: str
    action: str  # build | wonder | discard
    free: bool = False
    user_id: Optional[int] = None


class HaliBody(BaseModel):
    init_data: str = ""
    code: str
    card_id: str
    user_id: Optional[int] = None


def resolve_user(init_data: str, user_id: Optional[int], name: str) -> tuple[int, str]:
    if BOT_TOKEN and init_data:
        try:
            data = validate_init_data(init_data, BOT_TOKEN)
            u = data["user"]
            display = u.get("first_name") or u.get("username") or name
            if u.get("last_name"):
                display = f"{display} {u['last_name']}"
            return int(u["id"]), display
        except ValueError as e:
            if not DEV_MODE:
                raise HTTPException(401, str(e)) from e
            log.warning("initData invalid, DEV_MODE fallback: %s", e)
    if DEV_MODE:
        uid = user_id if user_id is not None else abs(hash(name)) % 10_000_000
        return uid, name or f"Player{uid}"
    raise HTTPException(401, "Нужен Telegram initData или DEV_MODE=1")


async def broadcast(code: str) -> None:
    code = code.upper()
    sockets = list(connections.get(code, set()))
    for ws in sockets:
        meta = ws_meta.get(ws)
        if not meta:
            continue
        _, uid = meta
        try:
            state = game.private_state(code, uid)
            await ws.send_json({"type": "state", "state": state})
        except Exception:
            log.exception("broadcast failed")


@asynccontextmanager
async def lifespan(app: FastAPI):
    bot_task = None
    if BOT_TOKEN and WEBAPP_URL:
        from .bot import run_bot

        bot_task = asyncio.create_task(run_bot(BOT_TOKEN, WEBAPP_URL))
        log.info("Telegram bot started, WebApp URL=%s", WEBAPP_URL)
    elif BOT_TOKEN and not WEBAPP_URL:
        log.warning("TELEGRAM_BOT_TOKEN set but WEBAPP_URL missing — bot not started")
    else:
        log.info("DEV_MODE=%s — open frontend without Telegram", DEV_MODE)
    yield
    if bot_task:
        bot_task.cancel()
        try:
            await bot_task
        except asyncio.CancelledError:
            pass


app = FastAPI(title="7 Wonders Mini App", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {"ok": True, "dev_mode": DEV_MODE, "rooms": len(game.rooms)}


@app.get("/favicon.ico")
def favicon():
    from fastapi.responses import Response

    return Response(status_code=204)


@app.post("/api/room/create")
async def create_room(body: CreateBody) -> dict[str, Any]:
    uid, name = resolve_user(body.init_data, body.user_id, body.name)
    room = game.create_room(uid, name)
    await broadcast(room.code)
    return game.private_state(room.code, uid)


@app.post("/api/room/join")
async def join_room(body: JoinBody) -> dict[str, Any]:
    uid, name = resolve_user(body.init_data, body.user_id, body.name)
    try:
        room = game.join_room(body.code.upper(), uid, name)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    await broadcast(room.code)
    return game.private_state(room.code, uid)


@app.post("/api/room/ready")
async def ready(body: ReadyBody) -> dict[str, Any]:
    uid, _ = resolve_user(body.init_data, body.user_id, "x")
    try:
        room = game.set_ready(body.code.upper(), uid, body.ready)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    await broadcast(room.code)
    return game.private_state(room.code, uid)


@app.post("/api/room/start")
async def start(body: StartBody) -> dict[str, Any]:
    uid, _ = resolve_user(body.init_data, body.user_id, "x")
    try:
        room = game.start_game(body.code.upper(), uid)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    await broadcast(room.code)
    return game.private_state(room.code, uid)


@app.post("/api/game/play")
async def play(body: PlayBody) -> dict[str, Any]:
    uid, _ = resolve_user(body.init_data, body.user_id, "x")
    try:
        room = game.play_card(
            body.code.upper(),
            uid,
            body.card_id,
            body.action,
            free=body.free,
        )
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    await broadcast(room.code)
    return game.private_state(room.code, uid)


@app.post("/api/game/hali")
async def hali(body: HaliBody) -> dict[str, Any]:
    uid, _ = resolve_user(body.init_data, body.user_id, "x")
    try:
        room = game.hali_pick(body.code.upper(), uid, body.card_id)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    await broadcast(room.code)
    return game.private_state(room.code, uid)


@app.get("/api/room/{code}")
def get_room(code: str, user_id: int = Query(...)) -> dict[str, Any]:
    try:
        return game.private_state(code.upper(), user_id)
    except ValueError as e:
        raise HTTPException(404, str(e)) from e


@app.websocket("/ws/{code}")
async def ws_room(websocket: WebSocket, code: str, user_id: int = Query(...)):
    code = code.upper()
    await websocket.accept()
    connections.setdefault(code, set()).add(websocket)
    ws_meta[websocket] = (code, user_id)
    try:
        if code in game.rooms and user_id in game.rooms[code].players:
            await websocket.send_json(
                {"type": "state", "state": game.private_state(code, user_id)}
            )
        else:
            await websocket.send_json({"type": "hello", "code": code})
        while True:
            raw = await websocket.receive_text()
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                continue
            if msg.get("type") == "ping":
                await websocket.send_json({"type": "pong"})
            elif msg.get("type") == "sync":
                if code in game.rooms and user_id in game.rooms[code].players:
                    await websocket.send_json(
                        {"type": "state", "state": game.private_state(code, user_id)}
                    )
    except WebSocketDisconnect:
        pass
    finally:
        connections.get(code, set()).discard(websocket)
        ws_meta.pop(websocket, None)


if FRONTEND_DIR.is_dir():

    @app.get("/")
    def index() -> FileResponse:
        return FileResponse(FRONTEND_DIR / "index.html")

    @app.get("/styles.css")
    def styles() -> FileResponse:
        return FileResponse(FRONTEND_DIR / "styles.css", media_type="text/css")

    @app.get("/app.js")
    def app_js() -> FileResponse:
        return FileResponse(
            FRONTEND_DIR / "app.js", media_type="application/javascript"
        )


def run() -> None:
    import uvicorn

    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8080"))
    uvicorn.run(
        "backend.main:app",
        host=host,
        port=port,
        reload=os.getenv("RELOAD", "0") == "1",
    )


if __name__ == "__main__":
    run()
