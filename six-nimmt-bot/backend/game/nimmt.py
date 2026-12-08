"""
6 Nimmt! (Take 6) rules engine.
Simultaneous card play, four rows, bull-head penalties, lowest score wins.
"""

from __future__ import annotations

import random
import secrets
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional


class GamePhase(str, Enum):
    LOBBY = "lobby"
    CHOOSING = "choosing"
    PICK_ROW = "pick_row"
    GAME_OVER = "game_over"


MIN_PLAYERS = 2
MAX_PLAYERS = 10
HAND_SIZE = 10
ROW_COUNT = 4
ROW_LIMIT = 5  # 6th card takes the row
SCORE_LIMIT = 66  # classic: play deals until someone reaches this


def bull_heads(n: int) -> int:
    """Penalty points printed on card n (1–104)."""
    if n == 55:
        return 7
    if n % 11 == 0:
        return 5
    if n % 10 == 0:
        return 3
    if n % 5 == 0:
        return 2
    return 1


def row_bulls(cards: list[int]) -> int:
    return sum(bull_heads(c) for c in cards)


def make_room_code() -> str:
    return secrets.token_hex(3).upper()


@dataclass
class Player:
    user_id: int
    name: str
    hand: list[int] = field(default_factory=list)
    penalty: list[int] = field(default_factory=list)  # cards taken this deal
    score: int = 0  # accumulated bulls across deals
    ready: bool = False
    chosen: Optional[int] = None  # card selected this round (hidden until reveal)


@dataclass
class Room:
    code: str
    host_id: int
    players: dict[int, Player] = field(default_factory=dict)
    phase: GamePhase = GamePhase.LOBBY
    rows: list[list[int]] = field(default_factory=list)
    round_index: int = 0  # 0..9 during a deal
    deal_index: int = 0  # 1-based deal number while playing
    # During resolve: ascending list of (card, user_id) still to place
    resolve_queue: list[tuple[int, int]] = field(default_factory=list)
    # Player who must pick a row (card lower than all ends)
    picker_id: Optional[int] = None
    picker_card: Optional[int] = None
    last_event: Optional[dict[str, Any]] = None  # for UI animations
    winner_id: Optional[int] = None  # None on tie or before game over
    is_tie: bool = False
    tied_ids: list[int] = field(default_factory=list)
    log: list[str] = field(default_factory=list)
    min_players: int = MIN_PLAYERS
    max_players: int = MAX_PLAYERS
    score_limit: int = SCORE_LIMIT


class NimmtGame:
    """In-memory 6 Nimmt! room manager."""

    def __init__(self) -> None:
        self.rooms: dict[str, Room] = {}

    # --- lobby ---

    def create_room(self, user_id: int, name: str) -> Room:
        code = make_room_code()
        while code in self.rooms:
            code = make_room_code()
        room = Room(code=code, host_id=user_id)
        room.players[user_id] = Player(user_id=user_id, name=name)
        self.rooms[code] = room
        room.log.append(f"{name} создал(а) комнату {code}")
        return room

    def join_room(self, code: str, user_id: int, name: str) -> Room:
        room = self._room(code)
        if room.phase != GamePhase.LOBBY:
            raise ValueError("Игра уже началась")
        if user_id in room.players:
            room.players[user_id].name = name
            return room
        if len(room.players) >= room.max_players:
            raise ValueError("Комната заполнена")
        room.players[user_id] = Player(user_id=user_id, name=name)
        room.log.append(f"{name} присоединился(ась)")
        return room

    def set_ready(self, code: str, user_id: int, ready: bool) -> Room:
        room = self._room(code)
        if room.phase != GamePhase.LOBBY:
            raise ValueError("Не лобби")
        if user_id not in room.players:
            raise ValueError("Вы не в комнате")
        room.players[user_id].ready = ready
        return room

    def start_game(self, code: str, user_id: int) -> Room:
        room = self._room(code)
        if user_id != room.host_id:
            raise ValueError("Только хост может начать")
        if room.phase != GamePhase.LOBBY:
            raise ValueError("Игра уже идёт")
        if len(room.players) < room.min_players:
            raise ValueError(f"Нужно минимум {room.min_players} игрока")

        for p in room.players.values():
            p.score = 0
            p.ready = False

        room.winner_id = None
        room.is_tie = False
        room.tied_ids = []
        room.deal_index = 0
        room.log.append(
            f"Игра началась! Играем до {room.score_limit}+ быков у кого-то; "
            "меньше быков — победа. Ничья, если минимум общий."
        )
        return self._deal_hands(room, reset_scores=False)

    # --- play ---

    def choose_card(self, code: str, user_id: int, card: int) -> Room:
        room = self._room(code)
        self._require_phase(room, GamePhase.CHOOSING)
        player = room.players.get(user_id)
        if not player:
            raise ValueError("Вы не в комнате")
        if card not in player.hand:
            raise ValueError("Этой карты нет в руке")
        player.chosen = card
        room.log.append(f"{player.name} выбрал(а) карту")
        if self._all_chosen(room):
            return self._begin_resolve(room)
        return room

    def pick_row(self, code: str, user_id: int, row_index: int) -> Room:
        room = self._room(code)
        self._require_phase(room, GamePhase.PICK_ROW)
        if room.picker_id != user_id:
            raise ValueError("Сейчас выбирает другой игрок")
        if row_index < 0 or row_index >= len(room.rows):
            raise ValueError("Неверный ряд")
        card = room.picker_card
        assert card is not None
        player = room.players[user_id]
        taken = list(room.rows[row_index])
        bulls = self._take_penalty(player, taken)
        room.rows[row_index] = [card]
        room.last_event = {
            "type": "take_row",
            "player_id": user_id,
            "card": card,
            "row_index": row_index,
            "taken": taken,
            "bulls": bulls,
            "reason": "too_low",
        }
        room.log.append(
            f"{player.name} берёт ряд {row_index + 1} ({bulls} бык.) и кладёт {card}"
        )
        room.picker_id = None
        room.picker_card = None
        return self._continue_resolve(room)

    # --- views ---

    def public_state(self, code: str) -> dict[str, Any]:
        room = self._room(code)
        chosen_count = sum(1 for p in room.players.values() if p.chosen is not None)
        revealed: Optional[list[dict[str, Any]]] = None
        if room.phase in (GamePhase.PICK_ROW,) or room.resolve_queue:
            # While resolving, show the queue + already revealed choices
            revealed = [
                {"user_id": uid, "card": card, "bulls": bull_heads(card)}
                for card, uid in sorted(
                    [(p.chosen, p.user_id) for p in room.players.values() if p.chosen is not None],
                    key=lambda x: x[0] if x[0] is not None else 0,
                )
            ]
        elif room.phase == GamePhase.CHOOSING and chosen_count == len(room.players):
            revealed = None

        return {
            "code": room.code,
            "phase": room.phase.value,
            "host_id": room.host_id,
            "round": room.round_index + 1 if room.phase not in (GamePhase.LOBBY, GamePhase.GAME_OVER) else 0,
            "rounds_total": HAND_SIZE,
            "deal": room.deal_index,
            "score_limit": room.score_limit,
            "rows": [
                {"cards": list(r), "bulls": row_bulls(r), "ends_with": r[-1] if r else None}
                for r in room.rows
            ],
            "chosen_count": chosen_count,
            "player_count": len(room.players),
            "picker_id": room.picker_id,
            "picker_card": room.picker_card,
            "resolve_remaining": len(room.resolve_queue),
            "revealed_plays": revealed,
            "last_event": room.last_event,
            "winner_id": room.winner_id,
            "is_tie": room.is_tie,
            "tied_ids": list(room.tied_ids),
            "log": room.log[-40:],
            "players": [
                {
                    "user_id": p.user_id,
                    "name": p.name,
                    "ready": p.ready,
                    "score": p.score,
                    "hand_count": len(p.hand),
                    "has_chosen": p.chosen is not None,
                    "is_host": p.user_id == room.host_id,
                }
                for p in room.players.values()
            ],
        }

    def private_state(self, code: str, user_id: int) -> dict[str, Any]:
        room = self._room(code)
        base = self.public_state(code)
        player = room.players.get(user_id)
        if not player:
            base["you"] = None
            base["actions"] = self._empty_actions()
            return base
        base["you"] = {
            "user_id": player.user_id,
            "name": player.name,
            "ready": player.ready,
            "hand": list(player.hand),
            "hand_bulls": [bull_heads(c) for c in player.hand],
            "chosen": player.chosen,
            "score": player.score,
            "penalty_cards": list(player.penalty),
            "is_host": player.user_id == room.host_id,
        }
        base["actions"] = self._available_actions(room, user_id)
        base["bull_table_hint"] = (
            "Быки: обычная 1 · ×5 → 2 · ×10 → 3 · ×11 → 5 · 55 → 7. "
            f"Раздачи копятся до {room.score_limit}+ у кого-то; меньше быков — победа. "
            "Ничья — без единого победителя."
        )
        return base

    # --- internals ---

    def _room(self, code: str) -> Room:
        room = self.rooms.get(code.upper())
        if not room:
            raise ValueError("Комната не найдена")
        return room

    def _require_phase(self, room: Room, phase: GamePhase) -> None:
        if room.phase != phase:
            raise ValueError(f"Сейчас фаза {room.phase.value}, ожидалась {phase.value}")

    def _all_chosen(self, room: Room) -> bool:
        return all(p.chosen is not None for p in room.players.values())

    def _empty_actions(self) -> dict[str, Any]:
        return {
            "can_choose": False,
            "must_pick_row": False,
            "pickable_rows": [],
        }

    def _available_actions(self, room: Room, user_id: int) -> dict[str, Any]:
        out = self._empty_actions()
        player = room.players.get(user_id)
        if not player:
            return out
        if room.phase == GamePhase.CHOOSING and not self._all_chosen(room):
            out["can_choose"] = True
        if room.phase == GamePhase.PICK_ROW and room.picker_id == user_id:
            out["must_pick_row"] = True
            out["pickable_rows"] = list(range(len(room.rows)))
        return out

    def _begin_resolve(self, room: Room) -> Room:
        # Remove chosen cards from hands, queue ascending
        plays: list[tuple[int, int]] = []
        for p in room.players.values():
            assert p.chosen is not None
            card = p.chosen
            p.hand.remove(card)
            plays.append((card, p.user_id))
        plays.sort(key=lambda x: x[0])
        room.resolve_queue = plays
        names = ", ".join(
            f"{room.players[uid].name}:{card}" for card, uid in plays
        )
        room.log.append(f"Вскрытие: {names}")
        room.last_event = {
            "type": "reveal",
            "plays": [{"card": c, "user_id": u, "bulls": bull_heads(c)} for c, u in plays],
        }
        return self._continue_resolve(room)

    def _continue_resolve(self, room: Room) -> Room:
        while room.resolve_queue:
            card, uid = room.resolve_queue[0]
            ends = [r[-1] for r in room.rows]
            lower_rows = [i for i, e in enumerate(ends) if e < card]
            if not lower_rows:
                # Must pick a row
                room.phase = GamePhase.PICK_ROW
                room.picker_id = uid
                room.picker_card = card
                room.resolve_queue.pop(0)
                room.log.append(
                    f"{room.players[uid].name}: {card} ниже всех рядов — выберите ряд"
                )
                room.last_event = {
                    "type": "need_pick",
                    "player_id": uid,
                    "card": card,
                }
                return room

            # Closest: max among ends that are still < card
            best_i = max(lower_rows, key=lambda i: ends[i])
            room.resolve_queue.pop(0)
            row = room.rows[best_i]
            if len(row) >= ROW_LIMIT:
                # 6th card → take the row
                taken = list(row)
                bulls = self._take_penalty(room.players[uid], taken)
                room.rows[best_i] = [card]
                room.last_event = {
                    "type": "take_row",
                    "player_id": uid,
                    "card": card,
                    "row_index": best_i,
                    "taken": taken,
                    "bulls": bulls,
                    "reason": "sixth",
                }
                room.log.append(
                    f"{room.players[uid].name} кладёт {card} → 6-я в ряду {best_i + 1}, "
                    f"забирает {bulls} бык."
                )
            else:
                row.append(card)
                room.last_event = {
                    "type": "place",
                    "player_id": uid,
                    "card": card,
                    "row_index": best_i,
                    "bulls": bull_heads(card),
                }
                room.log.append(
                    f"{room.players[uid].name} кладёт {card} в ряд {best_i + 1}"
                )

        # All cards placed this round
        room.picker_id = None
        room.picker_card = None
        for p in room.players.values():
            p.chosen = None

        if all(len(p.hand) == 0 for p in room.players.values()):
            return self._end_deal(room)

        room.round_index += 1
        room.phase = GamePhase.CHOOSING
        room.log.append(
            f"Раздача {room.deal_index}, раунд {room.round_index + 1}/{HAND_SIZE}: выберите карту"
        )
        return room

    def _take_penalty(self, player: Player, cards: list[int]) -> int:
        bulls = row_bulls(cards)
        player.penalty.extend(cards)
        player.score += bulls
        return bulls

    def _deal_hands(self, room: Room, *, reset_scores: bool) -> Room:
        deck = list(range(1, 105))
        random.shuffle(deck)
        for p in room.players.values():
            p.hand = sorted(deck.pop() for _ in range(HAND_SIZE))
            p.penalty = []
            p.chosen = None
            if reset_scores:
                p.score = 0
        room.rows = [[deck.pop()] for _ in range(ROW_COUNT)]
        room.round_index = 0
        room.deal_index += 1
        room.resolve_queue = []
        room.picker_id = None
        room.picker_card = None
        room.phase = GamePhase.CHOOSING
        room.last_event = {
            "type": "deal",
            "deal": room.deal_index,
            "rows": [list(r) for r in room.rows],
            "scores": {str(p.user_id): p.score for p in room.players.values()},
        }
        scores = ", ".join(f"{p.name}:{p.score}" for p in room.players.values())
        room.log.append(
            f"Раздача {room.deal_index}: по 10 карт, 4 ряда. Счёт: {scores}. "
            f"Порог конца — {room.score_limit} бык."
        )
        return room

    def _end_deal(self, room: Room) -> Room:
        scores = ", ".join(f"{p.name}:{p.score}" for p in room.players.values())
        room.log.append(f"Конец раздачи {room.deal_index}. Счёт: {scores}")
        if any(p.score >= room.score_limit for p in room.players.values()):
            return self._finish_game(room)
        room.log.append(
            f"Порог {room.score_limit} ещё не достигнут — новая раздача, быки копятся."
        )
        return self._deal_hands(room, reset_scores=False)

    def _finish_game(self, room: Room) -> Room:
        room.phase = GamePhase.GAME_OVER
        ranked = sorted(room.players.values(), key=lambda p: (p.score, p.user_id))
        best = ranked[0].score
        winners = [p for p in ranked if p.score == best]
        if len(winners) == 1:
            room.winner_id = winners[0].user_id
            room.is_tie = False
            room.tied_ids = []
            room.log.append(
                f"🏆 Победитель: {winners[0].name} ({winners[0].score} бык., "
                f"порог {room.score_limit})"
            )
        else:
            # Honest tie: no single winner_id
            room.winner_id = None
            room.is_tie = True
            room.tied_ids = [p.user_id for p in winners]
            names = ", ".join(f"{p.name} ({p.score})" for p in winners)
            room.log.append(f"🤝 Ничья по минимуму быков: {names}")
        room.last_event = {
            "type": "game_over",
            "winner_id": room.winner_id,
            "is_tie": room.is_tie,
            "tied_ids": list(room.tied_ids),
            "scores": {str(p.user_id): p.score for p in room.players.values()},
            "score_limit": room.score_limit,
        }
        return room
