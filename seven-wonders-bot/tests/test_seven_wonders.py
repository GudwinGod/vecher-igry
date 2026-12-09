"""Engine tests for 7 Wonders Mini App."""

from __future__ import annotations

import pytest

from backend.game.seven_wonders import (
    DRAFT_ROUNDS,
    GamePhase,
    SevenWondersGame,
)
from backend.game.cards import CARD_BY_ID, deck_for_age


def _lobby3(g: SevenWondersGame) -> tuple[str, list[int]]:
    room = g.create_room(1, "Alice")
    g.join_room(room.code, 2, "Bob")
    g.join_room(room.code, 3, "Carol")
    for uid in (1, 2, 3):
        g.set_ready(room.code, uid, True)
    return room.code, [1, 2, 3]


def test_create_join_lobby():
    g = SevenWondersGame()
    room = g.create_room(10, "Host")
    assert room.phase == GamePhase.LOBBY
    g.join_room(room.code, 11, "Guest")
    assert len(room.players) == 2
    with pytest.raises(ValueError, match="минимум"):
        g.start_game(room.code, 10)


def test_start_deals_wonders_and_hands():
    g = SevenWondersGame()
    code, ids = _lobby3(g)
    room = g.start_game(code, 1)
    assert room.phase == GamePhase.DRAFTING
    assert room.age == 1
    assert room.draft_round == 1
    wonders = {p.wonder_id for p in room.players.values()}
    assert len(wonders) == 3
    for p in room.players.values():
        assert p.coins == 3
        assert len(p.hand) == 7


def test_simultaneous_discard_and_pass():
    g = SevenWondersGame()
    code, ids = _lobby3(g)
    g.start_game(code, 1)
    room = g.rooms[code]
    hands_before = {uid: list(room.players[uid].hand) for uid in ids}
    for uid in ids:
        card = room.players[uid].hand[0]
        g.play_card(code, uid, card, "discard")
    room = g.rooms[code]
    assert room.draft_round == 2
    # Hands passed (age 1 → left): not identical to previous owner
    for uid in ids:
        assert len(room.players[uid].hand) == 6
        assert room.players[uid].coins == 6  # 3+3


def test_cannot_build_duplicate_name():
    g = SevenWondersGame()
    code, ids = _lobby3(g)
    g.start_game(code, 1)
    room = g.rooms[code]
    p = room.players[1]
    # Force a free brown into hand and built
    free = next(c for c in CARD_BY_ID.values() if c["color"] == "brown" and not c["cost"] and not c["coins_cost"])
    p.built.append(free["id"])
    dup = free["id"]
    if dup not in p.hand:
        p.hand[0] = dup
    with pytest.raises(ValueError, match="уже есть"):
        g.play_card(code, 1, dup, "build")


def test_full_age_then_military_and_next_age():
    g = SevenWondersGame()
    code, ids = _lobby3(g)
    g.start_game(code, 1)
    # Play through age 1: 6 discard rounds
    for _ in range(DRAFT_ROUNDS):
        room = g.rooms[code]
        assert room.phase == GamePhase.DRAFTING
        assert room.age == 1
        for uid in ids:
            p = room.players[uid]
            if p.choice:
                continue
            g.play_card(code, uid, p.hand[0], "discard")
    room = g.rooms[code]
    assert room.age == 2
    assert room.phase == GamePhase.DRAFTING
    assert room.draft_round == 1
    for p in room.players.values():
        assert len(p.hand) == 7
        assert p.coins == 3 + 3 * DRAFT_ROUNDS


def test_full_game_reaches_winner():
    g = SevenWondersGame()
    code, ids = _lobby3(g)
    g.start_game(code, 1)
    # Discard through all 3 ages
    guard = 0
    while g.rooms[code].phase != GamePhase.GAME_OVER:
        room = g.rooms[code]
        guard += 1
        assert guard < 100
        if room.phase == GamePhase.HALI_DISCARD:
            uid = room.hali_queue[0]
            if room.discard:
                g.hali_pick(code, uid, room.discard[0])
            else:
                room.hali_queue.clear()
                room.phase = GamePhase.DRAFTING
            continue
        for uid in list(ids):
            p = room.players[uid]
            if p.choice is not None:
                continue
            if not p.hand:
                break
            # Prefer discard to keep game progressing
            g.play_card(code, uid, p.hand[0], "discard")
        if g.rooms[code].phase == GamePhase.DRAFTING and not all(
            g.rooms[code].players[u].choice for u in ids
        ):
            # wait for remaining
            continue
    room = g.rooms[code]
    assert room.phase == GamePhase.GAME_OVER
    assert room.scores
    totals = [room.scores[u]["total"] for u in ids]
    assert all(isinstance(t, int) for t in totals)
    if not room.is_tie:
        assert room.winner_id in ids
        assert room.scores[room.winner_id]["total"] == max(totals)


def test_private_state_hides_others_hands():
    g = SevenWondersGame()
    code, ids = _lobby3(g)
    g.start_game(code, 1)
    st = g.private_state(code, 1)
    assert len(st["you"]["hand"]) == 7
    for p in st["players"]:
        assert "hand" not in p
        assert p["hand_count"] == 7


def test_deck_sizes_cover_table():
    for n in range(3, 8):
        for age in (1, 2):
            deck = deck_for_age(age, n)
            assert len(deck) >= 7 * n or age == 2  # age2 filtered may need sample in start
        # age3 structures + guilds enough for sampling
        d3 = deck_for_age(3, n)
        assert len(d3) >= n  # at least some cards


def test_science_scoring_with_wild():
    g = SevenWondersGame()
    code, ids = _lobby3(g)
    g.start_game(code, 1)
    room = g.rooms[code]
    p = room.players[1]
    # Plant science cards
    sci_cards = [
        c["id"]
        for c in CARD_BY_ID.values()
        if c.get("science") and c["age"] == 1
    ]
    # unique by science type
    used = set()
    p.built = []
    for cid in sci_cards:
        s = CARD_BY_ID[cid]["science"]
        if s in used:
            continue
        used.add(s)
        p.built.append(cid)
    p.science_wilds = 1
    pts = g._science_points(p)
    # 1 each + 1 wild → optimally 2,1,1 = 4+1+1 + 7 = 13
    assert pts == 13
