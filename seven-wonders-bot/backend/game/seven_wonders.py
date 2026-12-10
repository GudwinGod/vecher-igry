"""
7 Wonders rules engine: lobby, 3 ages of simultaneous draft, scoring, winner.
"""

from __future__ import annotations

import random
import secrets
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional

from .cards import (
    ALL_RES,
    CARD_BY_ID,
    GUILDS,
    MANUF,
    RAW,
    SCI_COMPASS,
    SCI_GEAR,
    SCI_TABLET,
    deck_for_age,
    public_card,
)
from .wonders import WONDERS, WONDER_BY_ID, public_wonder


class GamePhase(str, Enum):
    LOBBY = "lobby"
    DRAFTING = "drafting"
    HALI_DISCARD = "hali_discard"  # Halicarnassus pick from discard
    AGE_RESOLVE = "age_resolve"  # brief military interstitial (auto)
    GAME_OVER = "game_over"


MIN_PLAYERS = 3
MAX_PLAYERS = 7
HAND_SIZE = 7
DRAFT_ROUNDS = 6  # last card discarded
MILITARY_BY_AGE = {1: 1, 2: 3, 3: 5}


def make_room_code() -> str:
    return secrets.token_hex(3).upper()


@dataclass
class PendingChoice:
    card_id: str
    action: str  # build | wonder | discard
    free: bool = False  # Olympia free build


@dataclass
class Player:
    user_id: int
    name: str
    wonder_id: str = ""
    stages_built: int = 0
    coins: int = 3
    hand: list[str] = field(default_factory=list)
    built: list[str] = field(default_factory=list)  # card ids
    military_tokens: list[int] = field(default_factory=list)  # +1/+3/+5 or -1
    ready: bool = False
    choice: Optional[PendingChoice] = None
    free_build_available: bool = False  # Olympia unused this age
    science_wilds: int = 0  # Babylon / Scientists guild
    seat: int = 0


@dataclass
class Room:
    code: str
    host_id: int
    players: dict[int, Player] = field(default_factory=dict)
    seat_order: list[int] = field(default_factory=list)  # clockwise user_ids
    phase: GamePhase = GamePhase.LOBBY
    age: int = 0
    draft_round: int = 0  # 1..6 within age
    discard: list[str] = field(default_factory=list)
    last_event: Optional[dict[str, Any]] = None
    winner_id: Optional[int] = None
    is_tie: bool = False
    tied_ids: list[int] = field(default_factory=list)
    scores: dict[int, dict[str, int]] = field(default_factory=dict)
    log: list[str] = field(default_factory=list)
    # After resolve, Halicarnassus may need to pick
    hali_queue: list[int] = field(default_factory=list)
    pending_pass: bool = False  # hands ready to pass after all choices
    min_players: int = MIN_PLAYERS
    max_players: int = MAX_PLAYERS


class SevenWondersGame:
    """In-memory 7 Wonders room manager."""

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
        n = len(room.players)
        if n < room.min_players:
            raise ValueError(f"Нужно минимум {room.min_players} игрока")
        if n > room.max_players:
            raise ValueError(f"Максимум {room.max_players} игроков")

        order = list(room.players.keys())
        random.shuffle(order)
        room.seat_order = order
        wonders = random.sample(WONDERS, n)
        for i, uid in enumerate(order):
            p = room.players[uid]
            p.seat = i
            p.wonder_id = wonders[i]["id"]
            p.stages_built = 0
            p.coins = 3
            p.hand = []
            p.built = []
            p.military_tokens = []
            p.ready = False
            p.choice = None
            p.free_build_available = False
            p.science_wilds = 0

        room.discard = []
        room.winner_id = None
        room.is_tie = False
        room.tied_ids = []
        room.scores = {}
        room.hali_queue = []
        room.last_event = {"type": "game_start", "players": n}
        room.log.append(
            f"Игра началась! {n} игроков. Чудеса розданы. Возраст I."
        )
        return self._start_age(room, 1)

    # --- play ---

    def play_card(
        self,
        code: str,
        user_id: int,
        card_id: str,
        action: str,
        *,
        free: bool = False,
    ) -> Room:
        room = self._room(code)
        self._require_phase(room, GamePhase.DRAFTING)
        player = room.players.get(user_id)
        if not player:
            raise ValueError("Вы не в комнате")
        if card_id not in player.hand:
            raise ValueError("Этой карты нет в руке")
        if action not in ("build", "wonder", "discard"):
            raise ValueError("Действие: build, wonder или discard")

        if action == "build":
            self._validate_build(room, player, card_id, free=free)
        elif action == "wonder":
            self._validate_wonder(room, player, card_id)
        # discard always ok

        player.choice = PendingChoice(card_id=card_id, action=action, free=free)
        room.log.append(f"{player.name} выбрал(а) действие")
        if self._all_chosen(room):
            return self._resolve_draft_round(room)
        return room

    def hali_pick(self, code: str, user_id: int, card_id: str) -> Room:
        room = self._room(code)
        self._require_phase(room, GamePhase.HALI_DISCARD)
        if not room.hali_queue or room.hali_queue[0] != user_id:
            raise ValueError("Сейчас выбирает другой игрок")
        player = room.players[user_id]
        if card_id not in room.discard:
            raise ValueError("Карты нет в сбросе")
        # Build free from discard (pay nothing)
        card = CARD_BY_ID[card_id]
        if any(self._base_id(b) == self._base_id(card_id) for b in player.built):
            raise ValueError("Такая постройка уже есть")
        room.discard.remove(card_id)
        player.built.append(card_id)
        self._apply_build_immediate(room, player, card)
        room.log.append(f"{player.name} строит из сброса: {card['name']}")
        room.last_event = {
            "type": "hali_build",
            "player_id": user_id,
            "card_id": card_id,
        }
        room.hali_queue.pop(0)
        if room.hali_queue:
            return room
        return self._after_hali(room)

    # --- views ---

    def private_state(self, code: str, user_id: int) -> dict[str, Any]:
        room = self._room(code)
        if user_id not in room.players:
            raise ValueError("Вы не в комнате")
        you = room.players[user_id]
        wonder = WONDER_BY_ID[you.wonder_id] if you.wonder_id else None

        neighbors = self._neighbors(room, user_id)
        left_id, right_id = neighbors

        players_pub = []
        for uid in room.seat_order or list(room.players.keys()):
            p = room.players[uid]
            w = WONDER_BY_ID.get(p.wonder_id)
            players_pub.append(
                {
                    "user_id": uid,
                    "name": p.name,
                    "seat": p.seat,
                    "ready": p.ready,
                    "is_host": uid == room.host_id,
                    "coins": p.coins if room.phase != GamePhase.LOBBY else None,
                    "military": self._military_strength(p) if room.phase != GamePhase.LOBBY else 0,
                    "military_points": sum(p.military_tokens),
                    "stages_built": p.stages_built,
                    "wonder": public_wonder(w, p.stages_built) if w else None,
                    "buildings": [public_card(CARD_BY_ID[c]) for c in p.built],
                    "building_count": len(p.built),
                    "hand_count": len(p.hand),
                    "chosen": p.choice is not None,
                    "is_you": uid == user_id,
                    "is_left": uid == left_id,
                    "is_right": uid == right_id,
                }
            )

        you_view = {
            "user_id": you.user_id,
            "name": you.name,
            "is_host": you.user_id == room.host_id,
            "ready": you.ready,
            "coins": you.coins,
            "hand": [public_card(CARD_BY_ID[c]) for c in you.hand],
            "built": [public_card(CARD_BY_ID[c]) for c in you.built],
            "wonder": public_wonder(wonder, you.stages_built) if wonder else None,
            "military_tokens": list(you.military_tokens),
            "military": self._military_strength(you),
            "free_build_available": you.free_build_available,
            "science_wilds": you.science_wilds,
            "choice": None
            if not you.choice
            else {
                "card_id": you.choice.card_id,
                "action": you.choice.action,
                "free": you.choice.free,
            },
            "affordable": self._affordable_map(room, you),
        }

        actions = {
            "can_play": room.phase == GamePhase.DRAFTING and you.choice is None,
            "can_change": room.phase == GamePhase.DRAFTING and you.choice is not None,
            "must_hali": (
                room.phase == GamePhase.HALI_DISCARD
                and room.hali_queue
                and room.hali_queue[0] == user_id
            ),
            "waiting_hali": room.phase == GamePhase.HALI_DISCARD
            and (not room.hali_queue or room.hali_queue[0] != user_id),
        }

        chosen_count = sum(1 for p in room.players.values() if p.choice is not None)

        return {
            "code": room.code,
            "phase": room.phase.value,
            "age": room.age,
            "draft_round": room.draft_round,
            "draft_rounds": DRAFT_ROUNDS,
            "player_count": len(room.players),
            "chosen_count": chosen_count,
            "min_players": room.min_players,
            "max_players": room.max_players,
            "pass_direction": "left" if room.age in (1, 3) else "right",
            "players": players_pub,
            "you": you_view,
            "actions": actions,
            "discard_count": len(room.discard),
            "discard": [public_card(CARD_BY_ID[c]) for c in room.discard]
            if actions["must_hali"]
            else None,
            "hali_player_id": room.hali_queue[0] if room.hali_queue else None,
            "last_event": room.last_event,
            "winner_id": room.winner_id,
            "is_tie": room.is_tie,
            "tied_ids": list(room.tied_ids),
            "scores": room.scores,
            "log": room.log[-12:],
            "dev_mode_hint": True,
        }

    # --- internals ---

    def _room(self, code: str) -> Room:
        room = self.rooms.get(code.upper())
        if not room:
            raise ValueError("Комната не найдена")
        return room

    def _require_phase(self, room: Room, phase: GamePhase) -> None:
        if room.phase != phase:
            raise ValueError(f"Сейчас фаза {room.phase.value}")

    def _all_chosen(self, room: Room) -> bool:
        return all(p.choice is not None for p in room.players.values())

    def _neighbors(self, room: Room, user_id: int) -> tuple[Optional[int], Optional[int]]:
        order = room.seat_order
        if not order or user_id not in order:
            return None, None
        i = order.index(user_id)
        n = len(order)
        left = order[(i - 1) % n]  # clockwise previous = left neighbor
        right = order[(i + 1) % n]
        return left, right

    def _base_id(self, card_id: str) -> str:
        """Normalize duplicate card ids (suffix _4/_5/…) for uniqueness rule."""
        # Prefer chain_to/from key: use name from catalog
        card = CARD_BY_ID.get(card_id)
        if not card:
            return card_id
        # Same structure name cannot be built twice
        return card["name"]

    def _military_strength(self, player: Player) -> int:
        total = 0
        for cid in player.built:
            total += CARD_BY_ID[cid].get("military", 0) or 0
        wonder = WONDER_BY_ID.get(player.wonder_id)
        if wonder:
            for i in range(player.stages_built):
                total += wonder["stages"][i].get("military", 0) or 0
        return total

    def _start_age(self, room: Room, age: int) -> Room:
        room.age = age
        room.draft_round = 1
        room.phase = GamePhase.DRAFTING
        n = len(room.players)
        deck = deck_for_age(age, n)
        if age == 3:
            # structures already filtered; guilds: deal n+2 random into deck
            structures = [c for c in deck if c["color"] != "purple"]
            guilds = random.sample([dict(g) for g in GUILDS], n + 2)
            deck = structures + guilds
            # Trim to exactly 7 * n cards
            need = HAND_SIZE * n
            if len(deck) > need:
                deck = random.sample(deck, need)
            elif len(deck) < need:
                # should not happen for 3–7; pad by resampling non-guild if needed
                while len(deck) < need:
                    deck.append(random.choice(structures))
        else:
            need = HAND_SIZE * n
            if len(deck) > need:
                deck = random.sample(deck, need)
            elif len(deck) < need:
                while len(deck) < need:
                    deck.append(random.choice(deck_for_age(age, n)))

        random.shuffle(deck)
        ids = [c["id"] for c in deck]
        for i, uid in enumerate(room.seat_order):
            p = room.players[uid]
            p.hand = ids[i * HAND_SIZE : (i + 1) * HAND_SIZE]
            p.choice = None
            # Olympia free build refreshes each age if stage built
            p.free_build_available = self._has_wonder_effect(p, "free_build_age")

        room.last_event = {"type": "age_start", "age": age}
        room.log.append(f"Возраст {['', 'I', 'II', 'III'][age]}: карты розданы.")
        return room

    def _has_wonder_effect(self, player: Player, effect: str) -> bool:
        wonder = WONDER_BY_ID.get(player.wonder_id)
        if not wonder:
            return False
        for i in range(player.stages_built):
            if wonder["stages"][i].get("effect") == effect:
                return True
        return False

    def _player_effects(self, player: Player) -> set[str]:
        effects = set()
        for cid in player.built:
            eff = CARD_BY_ID[cid].get("effect")
            if eff:
                effects.add(eff)
        wonder = WONDER_BY_ID.get(player.wonder_id)
        if wonder:
            for i in range(player.stages_built):
                eff = wonder["stages"][i].get("effect")
                if eff:
                    effects.add(eff)
        return effects

    def _fixed_resources(self, player: Player) -> dict[str, int]:
        res = {r: 0 for r in ALL_RES}
        wonder = WONDER_BY_ID.get(player.wonder_id)
        if wonder:
            res[wonder["resource"]] += 1
            for i in range(player.stages_built):
                # stages don't give fixed resources in A-side except via produces_or
                pass
        for cid in player.built:
            card = CARD_BY_ID[cid]
            for r, n in (card.get("produces") or {}).items():
                res[r] = res.get(r, 0) + n
        return res

    def _or_groups(self, player: Player) -> list[list[str]]:
        groups: list[list[str]] = []
        wonder = WONDER_BY_ID.get(player.wonder_id)
        if wonder:
            for i in range(player.stages_built):
                por = wonder["stages"][i].get("produces_or") or []
                if por:
                    groups.append(list(por))
        for cid in player.built:
            card = CARD_BY_ID[cid]
            por = card.get("produces_or") or []
            if por:
                groups.append(list(por))
        return groups

    def _trade_cost(self, room: Room, buyer: Player, resource: str, from_left: bool) -> int:
        effects = self._player_effects(buyer)
        if resource in RAW:
            if from_left and "trade_left_raw" in effects:
                return 1
            if (not from_left) and "trade_right_raw" in effects:
                return 1
            return 2
        # manufactured
        if "trade_manuf" in effects:
            return 1
        return 2

    def _can_pay(
        self,
        room: Room,
        player: Player,
        cost: dict[str, int],
        coins_cost: int,
        *,
        free: bool = False,
    ) -> tuple[bool, int]:
        """Return (ok, coins_to_spend including coins_cost and trade)."""
        if free:
            return True, 0
        if not cost and coins_cost <= player.coins:
            return True, coins_cost

        left_id, right_id = self._neighbors(room, player.user_id)
        left = room.players[left_id] if left_id else None
        right = room.players[right_id] if right_id else None

        own_fixed = self._fixed_resources(player)
        own_ors = self._or_groups(player)
        left_fixed = self._fixed_resources(left) if left else {r: 0 for r in ALL_RES}
        right_fixed = self._fixed_resources(right) if right else {r: 0 for r in ALL_RES}
        # Neighbors' OR resources: for trading, treat each OR as available for any one of options
        # Simplified: expand OR into +1 soft availability for trading (classic: can buy chosen type)
        left_ors = self._or_groups(left) if left else []
        right_ors = self._or_groups(right) if right else []

        need = {r: cost.get(r, 0) for r in ALL_RES if cost.get(r, 0) > 0}
        # Assign own OR groups first via backtracking, then buy rest
        best = self._min_trade_coins(
            need,
            own_fixed,
            own_ors,
            left_fixed,
            right_fixed,
            left_ors,
            right_ors,
            player,
            room,
        )
        if best is None:
            return False, 0
        total = best + coins_cost
        if total > player.coins:
            return False, total
        return True, total

    def _min_trade_coins(
        self,
        need: dict[str, int],
        own_fixed: dict[str, int],
        own_ors: list[list[str]],
        left_fixed: dict[str, int],
        right_fixed: dict[str, int],
        left_ors: list[list[str]],
        right_ors: list[list[str]],
        buyer: Player,
        room: Room,
    ) -> Optional[int]:
        resources = [r for r, n in need.items() if n > 0]
        if not resources and not any(need.values()):
            # still need to assign? empty cost
            remaining = {r: max(0, need.get(r, 0) - own_fixed.get(r, 0)) for r in ALL_RES}
            # apply own ors
            return self._search_ors(
                remaining, own_ors, 0, left_fixed, right_fixed, left_ors, right_ors, buyer, room
            )

        remaining0 = {r: max(0, need.get(r, 0) - own_fixed.get(r, 0)) for r in ALL_RES}
        return self._search_ors(
            remaining0, own_ors, 0, left_fixed, right_fixed, left_ors, right_ors, buyer, room
        )

    def _search_ors(
        self,
        remaining: dict[str, int],
        own_ors: list[list[str]],
        idx: int,
        left_fixed: dict[str, int],
        right_fixed: dict[str, int],
        left_ors: list[list[str]],
        right_ors: list[list[str]],
        buyer: Player,
        room: Room,
    ) -> Optional[int]:
        if idx >= len(own_ors):
            return self._trade_remaining(
                remaining, left_fixed, right_fixed, left_ors, right_ors, buyer, room
            )
        group = own_ors[idx]
        # Option: don't use this OR for cost (save for nothing — still try each assignment)
        best: Optional[int] = None
        options = [None] + list(group)
        for choice in options:
            rem = dict(remaining)
            if choice is not None and rem.get(choice, 0) > 0:
                rem[choice] -= 1
            cost = self._search_ors(
                rem, own_ors, idx + 1, left_fixed, right_fixed, left_ors, right_ors, buyer, room
            )
            if cost is not None and (best is None or cost < best):
                best = cost
        return best

    def _trade_remaining(
        self,
        remaining: dict[str, int],
        left_fixed: dict[str, int],
        right_fixed: dict[str, int],
        left_ors: list[list[str]],
        right_ors: list[list[str]],
        buyer: Player,
        room: Room,
    ) -> Optional[int]:
        # Available to buy from each neighbor
        left_avail = dict(left_fixed)
        for g in left_ors:
            for r in g:
                left_avail[r] = left_avail.get(r, 0) + 1
        right_avail = dict(right_fixed)
        for g in right_ors:
            for r in g:
                right_avail[r] = right_avail.get(r, 0) + 1

        coins = 0
        for r, n in remaining.items():
            for _ in range(n):
                # Prefer cheaper side
                left_c = self._trade_cost(room, buyer, r, from_left=True) if left_avail.get(r, 0) > 0 else None
                right_c = self._trade_cost(room, buyer, r, from_left=False) if right_avail.get(r, 0) > 0 else None
                if left_c is None and right_c is None:
                    return None
                if right_c is None or (left_c is not None and left_c <= right_c):
                    coins += left_c  # type: ignore
                    left_avail[r] -= 1
                else:
                    coins += right_c
                    right_avail[r] -= 1
        return coins

    def _pay(
        self,
        room: Room,
        player: Player,
        cost: dict[str, int],
        coins_cost: int,
        *,
        free: bool = False,
    ) -> int:
        ok, total = self._can_pay(room, player, cost, coins_cost, free=free)
        if not ok:
            raise ValueError("Недостаточно ресурсов или монет")
        player.coins -= total
        # Pay trade coins to neighbors proportionally (simplified: split by who sold)
        # Recompute purchases to credit neighbors
        if free or total == 0:
            return 0
        trade_part = total - coins_cost
        if trade_part <= 0:
            return coins_cost
        left_id, right_id = self._neighbors(room, player.user_id)
        # Credit half/half approx: give all trade coins to left then right by actual buy
        # Re-run purchase assignment and credit
        self._credit_trade(room, player, cost, coins_cost)
        return total

    def _credit_trade(
        self, room: Room, player: Player, cost: dict[str, int], coins_cost: int
    ) -> None:
        """Credit neighbors for resources bought (best-effort matching payment)."""
        left_id, right_id = self._neighbors(room, player.user_id)
        left = room.players[left_id] if left_id else None
        right = room.players[right_id] if right_id else None
        own_fixed = self._fixed_resources(player)
        remaining = {r: max(0, cost.get(r, 0) - own_fixed.get(r, 0)) for r in ALL_RES}
        # Consume own ORs greedily
        for group in self._or_groups(player):
            for r in group:
                if remaining.get(r, 0) > 0:
                    remaining[r] -= 1
                    break
        left_avail = self._fixed_resources(left) if left else {r: 0 for r in ALL_RES}
        right_avail = self._fixed_resources(right) if right else {r: 0 for r in ALL_RES}
        if left:
            for g in self._or_groups(left):
                for r in g:
                    left_avail[r] = left_avail.get(r, 0) + 1
        if right:
            for g in self._or_groups(right):
                for r in g:
                    right_avail[r] = right_avail.get(r, 0) + 1
        for r, n in remaining.items():
            for _ in range(n):
                left_c = self._trade_cost(room, player, r, True) if left and left_avail.get(r, 0) > 0 else None
                right_c = self._trade_cost(room, player, r, False) if right and right_avail.get(r, 0) > 0 else None
                if left_c is not None and (right_c is None or left_c <= right_c):
                    left.coins += left_c  # type: ignore
                    left_avail[r] -= 1
                elif right_c is not None:
                    right.coins += right_c  # type: ignore
                    right_avail[r] -= 1

    def _has_chain(self, player: Player, card: dict[str, Any]) -> bool:
        chain_from = card.get("chain_from")
        if not chain_from:
            return False
        # Forum chains from either trading post
        alts = {chain_from}
        if chain_from == "east_trading_post":
            alts.add("west_trading_post")
        if chain_from in ("east_trading_post", "west_trading_post"):
            alts.update({"east_trading_post", "west_trading_post"})
        for cid in player.built:
            c = CARD_BY_ID[cid]
            key = self._chain_key(cid)
            if c.get("chain_to") and c["chain_to"] == card.get("id"):
                return True
            # Prior card's chain_to symbol equals this card's chain_from key
            if c.get("chain_to") in alts or key in alts:
                return True
            if any(cid == a or cid.startswith(a + "_") for a in alts):
                return True
        # Special: forum free from either post via chain_to="forum"
        if self._chain_key(card["id"]) == "forum":
            for cid in player.built:
                if CARD_BY_ID[cid].get("chain_to") == "forum":
                    return True
        return False

    def _chain_key(self, card_id: str) -> str:
        # strip player-count suffix
        parts = card_id.rsplit("_", 1)
        if len(parts) == 2 and parts[1].isdigit():
            return parts[0]
        return card_id

    def _validate_build(self, room: Room, player: Player, card_id: str, *, free: bool) -> None:
        card = CARD_BY_ID[card_id]
        if any(self._base_id(b) == self._base_id(card_id) for b in player.built):
            raise ValueError("Такая постройка уже есть")
        if free:
            if not player.free_build_available:
                raise ValueError("Бесплатная постройка Олимпии недоступна")
            return
        if self._has_chain(player, card):
            return
        ok, _ = self._can_pay(room, player, card.get("cost") or {}, card.get("coins_cost") or 0)
        if not ok:
            raise ValueError("Нельзя построить: не хватает ресурсов/монет")

    def _validate_wonder(self, room: Room, player: Player, card_id: str) -> None:
        wonder = WONDER_BY_ID.get(player.wonder_id)
        if not wonder:
            raise ValueError("Нет чуда")
        if player.stages_built >= len(wonder["stages"]):
            raise ValueError("Все этапы чуда уже построены")
        stage = wonder["stages"][player.stages_built]
        ok, _ = self._can_pay(room, player, stage.get("cost") or {}, 0)
        if not ok:
            raise ValueError("Нельзя построить этап чуда: не хватает ресурсов")

    def _affordable_map(self, room: Room, player: Player) -> dict[str, dict[str, bool]]:
        out: dict[str, dict[str, bool]] = {}
        for cid in player.hand:
            build_ok = False
            free_ok = False
            wonder_ok = False
            try:
                self._validate_build(room, player, cid, free=False)
                build_ok = True
            except ValueError:
                pass
            try:
                self._validate_build(room, player, cid, free=True)
                free_ok = True
            except ValueError:
                pass
            try:
                self._validate_wonder(room, player, cid)
                wonder_ok = True
            except ValueError:
                pass
            out[cid] = {
                "build": build_ok,
                "wonder": wonder_ok,
                "discard": True,
                "free": free_ok,
            }
        return out

    def _apply_build_immediate(self, room: Room, player: Player, card: dict[str, Any]) -> None:
        player.coins += card.get("coins") or 0
        effect = card.get("effect")
        val = card.get("effect_value") or 0
        left_id, right_id = self._neighbors(room, player.user_id)
        if effect == "coins_brown_neighbors":
            total = self._count_color(player, "brown")
            if left_id:
                total += self._count_color(room.players[left_id], "brown")
            if right_id:
                total += self._count_color(room.players[right_id], "brown")
            player.coins += total * (val or 1)
        elif effect == "coins_grey_neighbors":
            total = self._count_color(player, "grey")
            if left_id:
                total += self._count_color(room.players[left_id], "grey")
            if right_id:
                total += self._count_color(room.players[right_id], "grey")
            player.coins += total * (val or 2)
        elif effect == "vp_coins_brown":
            n = self._count_color(player, "brown")
            player.coins += n * (val or 1)
        elif effect == "vp_coins_yellow":
            n = self._count_color(player, "yellow")
            player.coins += n * (val or 1)
        elif effect == "vp_coins_grey":
            n = self._count_color(player, "grey")
            player.coins += n * (val or 2)
        elif effect == "vp_coins_wonder":
            player.coins += player.stages_built * (val or 1)
        elif effect == "guild_science_wild":
            player.science_wilds += 1

    def _count_color(self, player: Player, color: str) -> int:
        return sum(1 for c in player.built if CARD_BY_ID[c]["color"] == color)

    def _resolve_draft_round(self, room: Room) -> Room:
        events = []
        # Apply all choices
        for uid in room.seat_order:
            player = room.players[uid]
            choice = player.choice
            assert choice is not None
            card_id = choice.card_id
            if card_id not in player.hand:
                continue
            player.hand.remove(card_id)
            card = CARD_BY_ID[card_id]

            if choice.action == "discard":
                player.coins += 3
                room.discard.append(card_id)
                events.append({"player_id": uid, "action": "discard", "card_id": card_id, "coins": 3})
                room.log.append(f"{player.name} сбрасывает карту (+3💰)")
            elif choice.action == "wonder":
                wonder = WONDER_BY_ID[player.wonder_id]
                stage = wonder["stages"][player.stages_built]
                self._pay(room, player, stage.get("cost") or {}, 0)
                room.discard.append(card_id)  # card used as wonder under — treat as gone
                player.stages_built += 1
                player.coins += stage.get("coins") or 0
                if stage.get("effect") == "science_wild":
                    player.science_wilds += 1
                if stage.get("effect") == "free_build_age":
                    player.free_build_available = True
                if stage.get("effect") == "build_from_discard":
                    room.hali_queue.append(uid)
                events.append(
                    {
                        "player_id": uid,
                        "action": "wonder",
                        "card_id": card_id,
                        "stage": player.stages_built,
                    }
                )
                room.log.append(
                    f"{player.name} строит этап {player.stages_built} чуда «{wonder['name']}»"
                )
            else:  # build
                if choice.free:
                    player.free_build_available = False
                elif self._has_chain(player, card):
                    pass
                else:
                    self._pay(
                        room,
                        player,
                        card.get("cost") or {},
                        card.get("coins_cost") or 0,
                        free=False,
                    )
                player.built.append(card_id)
                self._apply_build_immediate(room, player, card)
                events.append({"player_id": uid, "action": "build", "card_id": card_id})
                room.log.append(f"{player.name} строит «{card['name']}»")

            player.choice = None

        room.last_event = {"type": "reveal", "plays": events, "age": room.age, "round": room.draft_round}

        if room.hali_queue:
            # Only those with non-empty discard can pick
            room.hali_queue = [u for u in room.hali_queue if room.discard]
            if room.hali_queue:
                room.phase = GamePhase.HALI_DISCARD
                room.last_event = {
                    "type": "hali_prompt",
                    "player_id": room.hali_queue[0],
                }
                return room

        return self._after_hali(room)

    def _after_hali(self, room: Room) -> Room:
        room.phase = GamePhase.DRAFTING
        if room.draft_round >= DRAFT_ROUNDS:
            # Discard last cards
            for uid in room.seat_order:
                p = room.players[uid]
                for leftover in list(p.hand):
                    room.discard.append(leftover)
                p.hand = []
            return self._end_age(room)

        # Pass hands
        hands = {uid: list(room.players[uid].hand) for uid in room.seat_order}
        n = len(room.seat_order)
        # Age I & III: pass left (to lower seat index / previous in clockwise = left)
        # seat_order is clockwise; pass left = give hand to left neighbor = previous index
        for i, uid in enumerate(room.seat_order):
            if room.age in (1, 3):
                dest = room.seat_order[(i - 1) % n]
            else:
                dest = room.seat_order[(i + 1) % n]
            room.players[dest].hand = hands[uid]
        for p in room.players.values():
            p.choice = None
        room.draft_round += 1
        room.last_event = {
            "type": "pass",
            "direction": "left" if room.age in (1, 3) else "right",
            "round": room.draft_round,
            "age": room.age,
        }
        room.log.append(
            f"Руки переданы ({'← влево' if room.age in (1, 3) else '→ вправо'}). "
            f"Раунд драфта {room.draft_round}/{DRAFT_ROUNDS}."
        )
        return room

    def _end_age(self, room: Room) -> Room:
        # Military conflicts with neighbors
        results = []
        n = len(room.seat_order)
        strength = {uid: self._military_strength(room.players[uid]) for uid in room.seat_order}
        victory = MILITARY_BY_AGE[room.age]
        for i, uid in enumerate(room.seat_order):
            # Fight right neighbor only once each pair: compare with next
            other = room.seat_order[(i + 1) % n]
            s1, s2 = strength[uid], strength[other]
            if s1 > s2:
                room.players[uid].military_tokens.append(victory)
                room.players[other].military_tokens.append(-1)
                results.append({"winner": uid, "loser": other, "points": victory})
            elif s2 > s1:
                room.players[other].military_tokens.append(victory)
                room.players[uid].military_tokens.append(-1)
                results.append({"winner": other, "loser": uid, "points": victory})
            # tie: nothing

        room.last_event = {
            "type": "military",
            "age": room.age,
            "results": results,
            "victory_points": victory,
        }
        room.log.append(f"Военные конфликты возраста {room.age} разрешены.")

        if room.age >= 3:
            return self._final_score(room)
        return self._start_age(room, room.age + 1)

    def _science_points(self, player: Player) -> int:
        counts = {SCI_COMPASS: 0, SCI_TABLET: 0, SCI_GEAR: 0}
        for cid in player.built:
            sci = CARD_BY_ID[cid].get("science")
            if sci:
                counts[sci] = counts.get(sci, 0) + 1
        wilds = player.science_wilds
        # Also Scientists guild adds wild already counted in science_wilds
        # Optimal assignment of wilds
        best = 0

        def score(c: dict[str, int]) -> int:
            return c[SCI_COMPASS] ** 2 + c[SCI_TABLET] ** 2 + c[SCI_GEAR] ** 2 + 7 * min(
                c[SCI_COMPASS], c[SCI_TABLET], c[SCI_GEAR]
            )

        def rec(w: int, c: dict[str, int]) -> None:
            nonlocal best
            if w == 0:
                best = max(best, score(c))
                return
            for k in (SCI_COMPASS, SCI_TABLET, SCI_GEAR):
                c[k] += 1
                rec(w - 1, c)
                c[k] -= 1

        rec(wilds, dict(counts))
        return best

    def _guild_points(self, room: Room, player: Player) -> int:
        left_id, right_id = self._neighbors(room, player.user_id)
        left = room.players[left_id] if left_id else None
        right = room.players[right_id] if right_id else None
        pts = 0
        for cid in player.built:
            card = CARD_BY_ID[cid]
            if card["color"] != "purple":
                continue
            eff = card.get("effect")
            if eff == "guild_brown_neighbors":
                pts += (self._count_color(left, "brown") if left else 0) + (
                    self._count_color(right, "brown") if right else 0
                )
            elif eff == "guild_grey_neighbors":
                pts += 2 * (
                    (self._count_color(left, "grey") if left else 0)
                    + (self._count_color(right, "grey") if right else 0)
                )
            elif eff == "guild_yellow_neighbors":
                pts += (self._count_color(left, "yellow") if left else 0) + (
                    self._count_color(right, "yellow") if right else 0
                )
            elif eff == "guild_green_neighbors":
                pts += (self._count_color(left, "green") if left else 0) + (
                    self._count_color(right, "green") if right else 0
                )
            elif eff == "guild_red_neighbors":
                pts += (self._count_color(left, "red") if left else 0) + (
                    self._count_color(right, "red") if right else 0
                )
            elif eff == "guild_blue_neighbors":
                pts += (self._count_color(left, "blue") if left else 0) + (
                    self._count_color(right, "blue") if right else 0
                )
            elif eff == "guild_defeat_neighbors":
                def defeats(p: Player) -> int:
                    return sum(1 for t in p.military_tokens if t < 0)

                pts += (defeats(left) if left else 0) + (defeats(right) if right else 0)
            elif eff == "guild_brown_grey_purple_self":
                pts += (
                    self._count_color(player, "brown")
                    + self._count_color(player, "grey")
                    + self._count_color(player, "purple")
                )
            elif eff == "guild_wonder_neighbors":
                pts += player.stages_built
                if left:
                    pts += left.stages_built
                if right:
                    pts += right.stages_built
            elif eff == "guild_science_wild":
                pass  # already in science_wilds
        return pts

    def _commercial_vp(self, room: Room, player: Player) -> int:
        pts = 0
        for cid in player.built:
            card = CARD_BY_ID[cid]
            if card["color"] != "yellow":
                continue
            eff = card.get("effect")
            val = card.get("effect_value") or 1
            if eff == "vp_coins_brown":
                n = self._count_color(player, "brown")
                pts += n * val
                player.coins += n * val  # also coins at end? Haven gives 1 coin+1VP per brown when built... 
                # Actually Haven: immediately? No — scoring at end for VP; coins when built in some editions.
                # Classic: 1 coin and 1 VP per brown you have (at build time for coins, VP at end same count).
                # We already may have missed immediate coins — apply VP only here; coins at build was skipped.
            elif eff == "vp_coins_yellow":
                n = self._count_color(player, "yellow")
                pts += n * val
            elif eff == "vp_coins_grey":
                n = self._count_color(player, "grey")
                pts += n * val
            elif eff == "vp_coins_wonder":
                n = player.stages_built
                pts += n * val
        return pts

    def _wonder_vp(self, player: Player) -> int:
        wonder = WONDER_BY_ID.get(player.wonder_id)
        if not wonder:
            return 0
        return sum(wonder["stages"][i].get("vp", 0) or 0 for i in range(player.stages_built))

    def _blue_vp(self, player: Player) -> int:
        return sum(CARD_BY_ID[c].get("vp", 0) or 0 for c in player.built if CARD_BY_ID[c]["color"] == "blue")

    def _final_score(self, room: Room) -> Room:
        scores: dict[int, dict[str, int]] = {}
        totals: dict[int, int] = {}
        for uid in room.seat_order:
            p = room.players[uid]
            breakdown = {
                "military": sum(p.military_tokens),
                "treasury": p.coins // 3,
                "wonder": self._wonder_vp(p),
                "civilian": self._blue_vp(p),
                "commercial": self._commercial_vp(room, p),
                "guilds": self._guild_points(room, p),
                "science": self._science_points(p),
            }
            breakdown["total"] = sum(breakdown.values())
            scores[uid] = breakdown
            totals[uid] = breakdown["total"]

        room.scores = scores
        max_score = max(totals.values())
        winners = [uid for uid, t in totals.items() if t == max_score]
        if len(winners) == 1:
            room.winner_id = winners[0]
            room.is_tie = False
            room.tied_ids = []
            room.log.append(
                f"Победитель: {room.players[winners[0]].name} — {max_score} очков!"
            )
        else:
            # Tie-break: most treasury coins (classic)
            winners.sort(key=lambda u: room.players[u].coins, reverse=True)
            top_coins = room.players[winners[0]].coins
            winners = [u for u in winners if room.players[u].coins == top_coins]
            if len(winners) == 1:
                room.winner_id = winners[0]
                room.is_tie = False
                room.tied_ids = []
                room.log.append(
                    f"Победитель (тай-брейк по монетам): {room.players[winners[0]].name}"
                )
            else:
                room.winner_id = None
                room.is_tie = True
                room.tied_ids = winners
                room.log.append("Ничья по очкам и монетам!")

        room.phase = GamePhase.GAME_OVER
        room.last_event = {
            "type": "game_over",
            "winner_id": room.winner_id,
            "is_tie": room.is_tie,
            "tied_ids": list(room.tied_ids),
            "scores": scores,
        }
        return room
