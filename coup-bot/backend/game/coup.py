"""
Coup rules engine: influences, coins, actions, challenge/block, elimination.
Designed for multiplayer over WebSocket; state is serializable per-player view.
"""

from __future__ import annotations

import random
import secrets
from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Any, Optional


class Role(str, Enum):
    DUKE = "duke"
    ASSASSIN = "assassin"
    CAPTAIN = "captain"
    AMBASSADOR = "ambassador"
    CONTESSA = "contessa"


class ActionType(str, Enum):
    INCOME = "income"
    FOREIGN_AID = "foreign_aid"
    COUP = "coup"
    TAX = "tax"
    ASSASSINATE = "assassinate"
    STEAL = "steal"
    EXCHANGE = "exchange"


class GamePhase(str, Enum):
    LOBBY = "lobby"
    TURN = "turn"
    CHALLENGE_WINDOW = "challenge_window"
    BLOCK_WINDOW = "block_window"
    BLOCK_CHALLENGE_WINDOW = "block_challenge_window"
    LOSE_INFLUENCE = "lose_influence"
    EXCHANGE_PICK = "exchange_pick"
    GAME_OVER = "game_over"


# Action metadata
ROLE_ACTIONS = {
    ActionType.TAX: Role.DUKE,
    ActionType.ASSASSINATE: Role.ASSASSIN,
    ActionType.STEAL: Role.CAPTAIN,
    ActionType.EXCHANGE: Role.AMBASSADOR,
}

BLOCKERS: dict[ActionType, list[Role]] = {
    ActionType.FOREIGN_AID: [Role.DUKE],
    ActionType.ASSASSINATE: [Role.CONTESSA],
    ActionType.STEAL: [Role.CAPTAIN, Role.AMBASSADOR],
}

ACTION_COST = {
    ActionType.INCOME: 0,
    ActionType.FOREIGN_AID: 0,
    ActionType.COUP: 7,
    ActionType.TAX: 0,
    ActionType.ASSASSINATE: 3,
    ActionType.STEAL: 0,
    ActionType.EXCHANGE: 0,
}

NEEDS_TARGET = {ActionType.COUP, ActionType.ASSASSINATE, ActionType.STEAL}

ROLE_LABELS_RU = {
    Role.DUKE: "Герцог",
    Role.ASSASSIN: "Убийца",
    Role.CAPTAIN: "Капитан",
    Role.AMBASSADOR: "Посол",
    Role.CONTESSA: "Графиня",
}

ACTION_LABELS_RU = {
    ActionType.INCOME: "Доход (+1)",
    ActionType.FOREIGN_AID: "Иностранная помощь (+2)",
    ActionType.COUP: "Переворот (7)",
    ActionType.TAX: "Налог — Герцог (+3)",
    ActionType.ASSASSINATE: "Убийство — Убийца (3)",
    ActionType.STEAL: "Кража — Капитан (2 у цели)",
    ActionType.EXCHANGE: "Обмен — Посол",
}


@dataclass
class Player:
    user_id: int
    name: str
    coins: int = 2
    influences: list[Role] = field(default_factory=list)
    alive: bool = True
    ready: bool = False

    def revealed_count(self) -> int:
        return 0  # influences list only holds living cards

    def influence_count(self) -> int:
        return len(self.influences)


@dataclass
class PendingAction:
    actor_id: int
    action: ActionType
    target_id: Optional[int] = None
    claimed_role: Optional[Role] = None
    blocker_id: Optional[int] = None
    block_role: Optional[Role] = None
    challenger_id: Optional[int] = None
    is_block_challenge: bool = False
    passed_challenge: set[int] = field(default_factory=set)
    passed_block: set[int] = field(default_factory=set)
    passed_block_challenge: set[int] = field(default_factory=set)


@dataclass
class Room:
    code: str
    host_id: int
    players: dict[int, Player] = field(default_factory=dict)
    phase: GamePhase = GamePhase.LOBBY
    deck: list[Role] = field(default_factory=list)
    turn_order: list[int] = field(default_factory=list)
    turn_index: int = 0
    pending: Optional[PendingAction] = None
    loser_id: Optional[int] = None  # must pick influence to lose
    exchange_cards: list[Role] = field(default_factory=list)  # for ambassador
    winner_id: Optional[int] = None
    log: list[str] = field(default_factory=list)
    min_players: int = 2
    max_players: int = 6


def _build_deck() -> list[Role]:
    deck = []
    for role in Role:
        deck.extend([role] * 3)
    random.shuffle(deck)
    return deck


def make_room_code() -> str:
    return secrets.token_hex(3).upper()


class CoupGame:
    """In-memory Coup room manager."""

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

    def leave_room(self, code: str, user_id: int) -> Optional[Room]:
        room = self.rooms.get(code)
        if not room:
            return None
        player = room.players.pop(user_id, None)
        if not player:
            return room
        room.log.append(f"{player.name} вышел(а)")
        if not room.players:
            del self.rooms[code]
            return None
        if room.host_id == user_id:
            room.host_id = next(iter(room.players))
        if room.phase != GamePhase.LOBBY and room.phase != GamePhase.GAME_OVER:
            # treat leave as losing all influence
            if user_id in room.turn_order:
                self._eliminate(room, user_id, silent=True)
                self._check_winner(room)
        return room

    def set_ready(self, code: str, user_id: int, ready: bool) -> Room:
        room = self._room(code)
        if room.phase != GamePhase.LOBBY:
            raise ValueError("Не лобби")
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
        room.deck = _build_deck()
        room.turn_order = list(room.players.keys())
        random.shuffle(room.turn_order)
        room.turn_index = 0
        room.winner_id = None
        room.pending = None
        room.loser_id = None
        room.exchange_cards = []
        for pid in room.turn_order:
            p = room.players[pid]
            p.coins = 2
            p.influences = [room.deck.pop(), room.deck.pop()]
            p.alive = True
            p.ready = False
        room.phase = GamePhase.TURN
        room.log.append("Игра началась!")
        self._announce_turn(room)
        return room

    # --- actions ---

    def declare_action(
        self,
        code: str,
        user_id: int,
        action: ActionType,
        target_id: Optional[int] = None,
    ) -> Room:
        room = self._room(code)
        self._require_phase(room, GamePhase.TURN)
        self._require_turn(room, user_id)
        player = room.players[user_id]

        if player.coins >= 10 and action != ActionType.COUP:
            raise ValueError("При 10+ монетах обязателен переворот")

        cost = ACTION_COST[action]
        if player.coins < cost:
            raise ValueError("Недостаточно монет")

        if action in NEEDS_TARGET:
            if target_id is None or target_id not in room.players:
                raise ValueError("Нужна цель")
            target = room.players[target_id]
            if not target.alive or target_id == user_id:
                raise ValueError("Недопустимая цель")
            if action == ActionType.STEAL and target.coins < 1:
                raise ValueError("У цели нет монет")

        claimed = ROLE_ACTIONS.get(action)
        room.pending = PendingAction(
            actor_id=user_id,
            action=action,
            target_id=target_id,
            claimed_role=claimed,
        )

        label = ACTION_LABELS_RU[action]
        msg = f"{player.name}: {label}"
        if target_id is not None:
            msg += f" → {room.players[target_id].name}"
        room.log.append(msg)

        # Immediate actions without challenge/block
        if action == ActionType.INCOME:
            return self._resolve_action(room)
        if action == ActionType.COUP:
            player.coins -= 7
            return self._force_lose(room, target_id, reason="переворот")

        # Character actions → challenge window first
        if claimed is not None:
            room.phase = GamePhase.CHALLENGE_WINDOW
            room.pending.passed_challenge = {user_id}
            return room

        # Foreign aid → block window (no challenge on claim — no claim)
        if action == ActionType.FOREIGN_AID:
            room.phase = GamePhase.BLOCK_WINDOW
            room.pending.passed_block = {user_id}
            return room

        raise ValueError("Неизвестное действие")

    def pass_challenge(self, code: str, user_id: int) -> Room:
        room = self._room(code)
        self._require_phase(room, GamePhase.CHALLENGE_WINDOW)
        pend = room.pending
        assert pend is not None
        if not room.players[user_id].alive:
            raise ValueError("Вы выбыли")
        if user_id == pend.actor_id:
            raise ValueError("Актёр не пасует challenge")
        pend.passed_challenge.add(user_id)
        if self._all_alive_responded(room, pend.passed_challenge | {pend.actor_id}):
            # no challenge → maybe block window
            return self._after_challenge_survived(room)
        return room

    def challenge(self, code: str, challenger_id: int) -> Room:
        room = self._room(code)
        self._require_phase(room, GamePhase.CHALLENGE_WINDOW)
        pend = room.pending
        assert pend is not None
        if not room.players[challenger_id].alive:
            raise ValueError("Вы выбыли")
        if challenger_id == pend.actor_id:
            raise ValueError("Нельзя оспорить свой ход")
        actor = room.players[pend.actor_id]
        claimed = pend.claimed_role
        assert claimed is not None
        room.log.append(
            f"{room.players[challenger_id].name} оспаривает "
            f"{actor.name} ({ROLE_LABELS_RU[claimed]})"
        )
        pend.challenger_id = challenger_id
        pend.is_block_challenge = False

        if claimed in actor.influences:
            # Truth: challenger loses; reveal & replace claimed card
            room.log.append(f"{actor.name} показал(а) {ROLE_LABELS_RU[claimed]} — правда")
            actor.influences.remove(claimed)
            room.deck.append(claimed)
            random.shuffle(room.deck)
            actor.influences.append(room.deck.pop())
            return self._force_lose(room, challenger_id, reason="проигрыш challenge", after="action")
        # Bluff: actor loses; action cancelled
        room.log.append(f"{actor.name} блефовал(а) — карта не найдена")
        room.pending = None
        return self._force_lose(room, pend.actor_id, reason="разоблачённый блеф", after="next")

    def pass_block(self, code: str, user_id: int) -> Room:
        room = self._room(code)
        self._require_phase(room, GamePhase.BLOCK_WINDOW)
        pend = room.pending
        assert pend is not None
        if not room.players[user_id].alive:
            raise ValueError("Вы выбыли")
        # Only eligible blockers / everyone for foreign aid
        if user_id == pend.actor_id:
            raise ValueError("Актёр не блокирует себя")
        pend.passed_block.add(user_id)
        eligible = self._block_eligible_ids(room, pend)
        if eligible.issubset(pend.passed_block):
            return self._resolve_action(room)
        return room

    def block(self, code: str, blocker_id: int, role: Role) -> Room:
        room = self._room(code)
        self._require_phase(room, GamePhase.BLOCK_WINDOW)
        pend = room.pending
        assert pend is not None
        if not room.players[blocker_id].alive:
            raise ValueError("Вы выбыли")
        if blocker_id == pend.actor_id:
            raise ValueError("Нельзя блокировать себя")
        allowed = BLOCKERS.get(pend.action, [])
        if role not in allowed:
            raise ValueError("Эта роль не блокирует действие")
        # Steal can be blocked by target only; foreign aid by anyone; assassinate by target
        if pend.action in (ActionType.ASSASSINATE, ActionType.STEAL):
            if blocker_id != pend.target_id:
                raise ValueError("Блокировать может только цель")
        pend.blocker_id = blocker_id
        pend.block_role = role
        room.log.append(
            f"{room.players[blocker_id].name} блокирует "
            f"({ROLE_LABELS_RU[role]})"
        )
        room.phase = GamePhase.BLOCK_CHALLENGE_WINDOW
        pend.passed_block_challenge = {blocker_id}
        return room

    def pass_block_challenge(self, code: str, user_id: int) -> Room:
        room = self._room(code)
        self._require_phase(room, GamePhase.BLOCK_CHALLENGE_WINDOW)
        pend = room.pending
        assert pend is not None
        if not room.players[user_id].alive:
            raise ValueError("Вы выбыли")
        if user_id == pend.blocker_id:
            raise ValueError("Блокирующий не пасует")
        pend.passed_block_challenge.add(user_id)
        needed = {p.user_id for p in room.players.values() if p.alive}
        if needed.issubset(pend.passed_block_challenge):
            # Block stands → action cancelled (refund assassination cost if paid later)
            room.log.append("Блок принят — действие отменено")
            room.pending = None
            return self._advance_turn(room)
        return room

    def challenge_block(self, code: str, challenger_id: int) -> Room:
        room = self._room(code)
        self._require_phase(room, GamePhase.BLOCK_CHALLENGE_WINDOW)
        pend = room.pending
        assert pend is not None
        if not room.players[challenger_id].alive:
            raise ValueError("Вы выбыли")
        if challenger_id == pend.blocker_id:
            raise ValueError("Нельзя оспорить свой блок")
        blocker = room.players[pend.blocker_id]  # type: ignore[index]
        block_role = pend.block_role
        assert block_role is not None
        room.log.append(
            f"{room.players[challenger_id].name} оспаривает блок "
            f"{blocker.name} ({ROLE_LABELS_RU[block_role]})"
        )
        pend.challenger_id = challenger_id
        pend.is_block_challenge = True

        if block_role in blocker.influences:
            room.log.append(
                f"{blocker.name} показал(а) {ROLE_LABELS_RU[block_role]} — блок верен"
            )
            blocker.influences.remove(block_role)
            room.deck.append(block_role)
            random.shuffle(room.deck)
            blocker.influences.append(room.deck.pop())
            # Challenger loses; action cancelled
            room.pending = None
            return self._force_lose(
                room, challenger_id, reason="проигрыш challenge блока", after="next"
            )
        room.log.append(f"{blocker.name} блефовал(а) на блоке")
        # Block fails → blocker loses, then action proceeds
        return self._force_lose(
            room, pend.blocker_id, reason="блеф на блоке", after="action_after_failed_block"
        )

    def choose_lose_influence(self, code: str, user_id: int, role: Role) -> Room:
        room = self._room(code)
        self._require_phase(room, GamePhase.LOSE_INFLUENCE)
        if room.loser_id != user_id:
            raise ValueError("Сейчас выбирает другой игрок")
        player = room.players[user_id]
        if role not in player.influences:
            raise ValueError("У вас нет этой карты")
        player.influences.remove(role)
        room.log.append(f"{player.name} теряет влияние: {ROLE_LABELS_RU[role]}")
        after = getattr(room, "_lose_after", "next")
        room.loser_id = None
        if player.influence_count() == 0:
            player.alive = False
            room.log.append(f"{player.name} выбывает!")
            if user_id in room.turn_order:
                # keep turn_order but skip dead
                pass

        if self._check_winner(room):
            return room

        # Continue flow
        if after == "action":
            return self._after_challenge_survived(room)
        if after == "action_after_failed_block":
            room.pending.blocker_id = None  # type: ignore[union-attr]
            room.pending.block_role = None  # type: ignore[union-attr]
            return self._resolve_action(room)
        if after == "next":
            room.pending = None
            return self._advance_turn(room)
        return self._advance_turn(room)

    def choose_exchange(
        self, code: str, user_id: int, keep: list[Role]
    ) -> Room:
        room = self._room(code)
        self._require_phase(room, GamePhase.EXCHANGE_PICK)
        pend = room.pending
        assert pend is not None
        if user_id != pend.actor_id:
            raise ValueError("Не ваш обмен")
        player = room.players[user_id]
        pool = list(player.influences) + list(room.exchange_cards)
        # keep must be subset of pool with correct length
        if len(keep) != player.influence_count():
            raise ValueError(f"Нужно оставить {player.influence_count()} карт(ы)")
        pool_copy = list(pool)
        for r in keep:
            if r not in pool_copy:
                raise ValueError("Неверный набор карт")
            pool_copy.remove(r)
        # remainder back to deck
        for r in pool_copy:
            room.deck.append(r)
        random.shuffle(room.deck)
        player.influences = list(keep)
        room.exchange_cards = []
        room.pending = None
        room.log.append(f"{player.name} завершил(а) обмен")
        return self._advance_turn(room)

    # --- views ---

    def public_state(self, code: str) -> dict[str, Any]:
        room = self._room(code)
        return {
            "code": room.code,
            "phase": room.phase.value,
            "host_id": room.host_id,
            "turn_player_id": self._current_player_id(room)
            if room.phase != GamePhase.LOBBY and room.phase != GamePhase.GAME_OVER
            else None,
            "winner_id": room.winner_id,
            "loser_id": room.loser_id,
            "pending": self._pending_dict(room),
            "log": room.log[-30:],
            "players": [
                {
                    "user_id": p.user_id,
                    "name": p.name,
                    "coins": p.coins,
                    "alive": p.alive,
                    "ready": p.ready,
                    "influences_count": p.influence_count(),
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
            return base
        base["you"] = {
            "user_id": player.user_id,
            "name": player.name,
            "coins": player.coins,
            "alive": player.alive,
            "ready": player.ready,
            "influences": [r.value for r in player.influences],
            "is_host": player.user_id == room.host_id,
            "is_your_turn": self._current_player_id(room) == user_id
            and room.phase == GamePhase.TURN,
        }
        base["actions"] = self._available_actions(room, user_id)
        base["exchange_pool"] = (
            [r.value for r in player.influences] + [r.value for r in room.exchange_cards]
            if room.phase == GamePhase.EXCHANGE_PICK and room.pending and room.pending.actor_id == user_id
            else None
        )
        base["labels"] = {
            "roles": {r.value: ROLE_LABELS_RU[r] for r in Role},
            "actions": {a.value: ACTION_LABELS_RU[a] for a in ActionType},
        }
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

    def _require_turn(self, room: Room, user_id: int) -> None:
        if self._current_player_id(room) != user_id:
            raise ValueError("Сейчас не ваш ход")

    def _current_player_id(self, room: Room) -> Optional[int]:
        if not room.turn_order:
            return None
        n = len(room.turn_order)
        for _ in range(n):
            pid = room.turn_order[room.turn_index % n]
            if room.players[pid].alive:
                return pid
            room.turn_index = (room.turn_index + 1) % n
        return None

    def _announce_turn(self, room: Room) -> None:
        pid = self._current_player_id(room)
        if pid is None:
            return
        room.log.append(f"Ход: {room.players[pid].name}")

    def _all_alive_responded(self, room: Room, responded: set[int]) -> bool:
        alive = {p.user_id for p in room.players.values() if p.alive}
        return alive.issubset(responded)

    def _block_eligible_ids(self, room: Room, pend: PendingAction) -> set[int]:
        alive = {p.user_id for p in room.players.values() if p.alive and p.user_id != pend.actor_id}
        if pend.action in (ActionType.ASSASSINATE, ActionType.STEAL):
            if pend.target_id and room.players[pend.target_id].alive:
                return {pend.target_id}
            return set()
        return alive  # foreign aid

    def _after_challenge_survived(self, room: Room) -> Room:
        pend = room.pending
        assert pend is not None
        if pend.action in BLOCKERS:
            # Assassination cost paid when resolving if not blocked; pay now before block?
            # Standard: pay when declaring. Pay here before block window.
            if pend.action == ActionType.ASSASSINATE:
                actor = room.players[pend.actor_id]
                if actor.coins < 3:
                    raise ValueError("Недостаточно монет")
                # Pay only once
                if not getattr(pend, "_paid", False):
                    actor.coins -= 3
                    setattr(pend, "_paid", True)
            room.phase = GamePhase.BLOCK_WINDOW
            pend.passed_block = {pend.actor_id}
            # Auto-pass if no eligible blockers alive
            if not self._block_eligible_ids(room, pend):
                return self._resolve_action(room)
            return room
        return self._resolve_action(room)

    def _resolve_action(self, room: Room) -> Room:
        pend = room.pending
        assert pend is not None
        actor = room.players[pend.actor_id]
        action = pend.action

        if action == ActionType.INCOME:
            actor.coins += 1
            room.log.append(f"{actor.name} получает 1 монету")
        elif action == ActionType.FOREIGN_AID:
            actor.coins += 2
            room.log.append(f"{actor.name} получает 2 монеты")
        elif action == ActionType.TAX:
            actor.coins += 3
            room.log.append(f"{actor.name} получает 3 монеты (налог)")
        elif action == ActionType.STEAL:
            target = room.players[pend.target_id]  # type: ignore[index]
            stolen = min(2, target.coins)
            target.coins -= stolen
            actor.coins += stolen
            room.log.append(f"{actor.name} крадёт {stolen} у {target.name}")
        elif action == ActionType.ASSASSINATE:
            if not getattr(pend, "_paid", False):
                actor.coins -= 3
            room.pending = None
            return self._force_lose(room, pend.target_id, reason="убийство", after="next")
        elif action == ActionType.EXCHANGE:
            room.exchange_cards = [room.deck.pop(), room.deck.pop()]
            room.phase = GamePhase.EXCHANGE_PICK
            room.log.append(f"{actor.name} смотрит карты двора")
            return room
        elif action == ActionType.COUP:
            pass  # handled earlier

        room.pending = None
        return self._advance_turn(room)

    def _force_lose(
        self,
        room: Room,
        user_id: Optional[int],
        reason: str,
        after: str = "next",
    ) -> Room:
        assert user_id is not None
        player = room.players[user_id]
        room.log.append(f"{player.name} должен(на) сбросить влияние ({reason})")
        if player.influence_count() == 0:
            player.alive = False
            setattr(room, "_lose_after", after)
            if self._check_winner(room):
                return room
            if after == "action":
                return self._after_challenge_survived(room)
            if after == "action_after_failed_block":
                return self._resolve_action(room)
            room.pending = None if after == "next" else room.pending
            return self._advance_turn(room) if after == "next" else room

        if player.influence_count() == 1:
            # Auto-lose the only card
            role = player.influences[0]
            player.influences.clear()
            player.alive = False
            room.log.append(f"{player.name} теряет {ROLE_LABELS_RU[role]} и выбывает!")
            setattr(room, "_lose_after", after)
            if self._check_winner(room):
                return room
            if after == "action":
                return self._after_challenge_survived(room)
            if after == "action_after_failed_block":
                if room.pending:
                    room.pending.blocker_id = None
                    room.pending.block_role = None
                return self._resolve_action(room)
            room.pending = None
            return self._advance_turn(room)

        room.phase = GamePhase.LOSE_INFLUENCE
        room.loser_id = user_id
        setattr(room, "_lose_after", after)
        return room

    def _eliminate(self, room: Room, user_id: int, silent: bool = False) -> None:
        p = room.players.get(user_id)
        if not p:
            return
        p.influences.clear()
        p.alive = False
        if not silent:
            room.log.append(f"{p.name} выбывает")

    def _check_winner(self, room: Room) -> bool:
        alive = [p for p in room.players.values() if p.alive]
        if len(alive) == 1:
            room.phase = GamePhase.GAME_OVER
            room.winner_id = alive[0].user_id
            room.pending = None
            room.loser_id = None
            room.log.append(f"🏆 Победитель: {alive[0].name}!")
            return True
        if len(alive) == 0:
            room.phase = GamePhase.GAME_OVER
            room.log.append("Ничья — все выбыли")
            return True
        return False

    def _advance_turn(self, room: Room) -> Room:
        if room.phase == GamePhase.GAME_OVER:
            return room
        if self._check_winner(room):
            return room
        n = len(room.turn_order)
        room.turn_index = (room.turn_index + 1) % n
        # skip dead
        for _ in range(n):
            pid = room.turn_order[room.turn_index]
            if room.players[pid].alive:
                break
            room.turn_index = (room.turn_index + 1) % n
        room.phase = GamePhase.TURN
        room.pending = None
        room.loser_id = None
        self._announce_turn(room)
        return room

    def _pending_dict(self, room: Room) -> Optional[dict[str, Any]]:
        pend = room.pending
        if not pend:
            return None
        return {
            "actor_id": pend.actor_id,
            "action": pend.action.value,
            "target_id": pend.target_id,
            "claimed_role": pend.claimed_role.value if pend.claimed_role else None,
            "blocker_id": pend.blocker_id,
            "block_role": pend.block_role.value if pend.block_role else None,
            "challenger_id": pend.challenger_id,
        }

    def _available_actions(self, room: Room, user_id: int) -> dict[str, Any]:
        out: dict[str, Any] = {
            "can_act": False,
            "moves": [],
            "can_challenge": False,
            "can_pass_challenge": False,
            "can_block": False,
            "block_roles": [],
            "can_pass_block": False,
            "can_challenge_block": False,
            "can_pass_block_challenge": False,
            "must_lose": False,
            "lose_options": [],
            "must_exchange": False,
        }
        player = room.players.get(user_id)
        if not player or not player.alive:
            return out

        if room.phase == GamePhase.TURN and self._current_player_id(room) == user_id:
            out["can_act"] = True
            must_coup = player.coins >= 10
            for action in ActionType:
                if must_coup and action != ActionType.COUP:
                    continue
                cost = ACTION_COST[action]
                if player.coins < cost:
                    continue
                targets = []
                if action in NEEDS_TARGET:
                    for op in room.players.values():
                        if op.alive and op.user_id != user_id:
                            if action == ActionType.STEAL and op.coins < 1:
                                continue
                            targets.append(op.user_id)
                    if not targets:
                        continue
                out["moves"].append(
                    {
                        "action": action.value,
                        "label": ACTION_LABELS_RU[action],
                        "cost": cost,
                        "needs_target": action in NEEDS_TARGET,
                        "targets": targets,
                    }
                )

        pend = room.pending
        if room.phase == GamePhase.CHALLENGE_WINDOW and pend and user_id != pend.actor_id:
            if user_id not in pend.passed_challenge:
                out["can_challenge"] = True
                out["can_pass_challenge"] = True

        if room.phase == GamePhase.BLOCK_WINDOW and pend:
            eligible = self._block_eligible_ids(room, pend)
            if user_id in eligible and user_id not in pend.passed_block:
                out["can_block"] = True
                out["block_roles"] = [r.value for r in BLOCKERS.get(pend.action, [])]
                out["can_pass_block"] = True

        if room.phase == GamePhase.BLOCK_CHALLENGE_WINDOW and pend and user_id != pend.blocker_id:
            if user_id not in pend.passed_block_challenge:
                out["can_challenge_block"] = True
                out["can_pass_block_challenge"] = True

        if room.phase == GamePhase.LOSE_INFLUENCE and room.loser_id == user_id:
            out["must_lose"] = True
            out["lose_options"] = [r.value for r in player.influences]

        if room.phase == GamePhase.EXCHANGE_PICK and pend and pend.actor_id == user_id:
            out["must_exchange"] = True

        return out
