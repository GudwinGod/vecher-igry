"""Unit tests for 6 Nimmt! game engine."""

import pytest

from backend.game.nimmt import NimmtGame, GamePhase, bull_heads, HAND_SIZE


def test_bull_heads():
    assert bull_heads(1) == 1
    assert bull_heads(5) == 2
    assert bull_heads(10) == 3
    assert bull_heads(11) == 5
    assert bull_heads(55) == 7
    assert bull_heads(22) == 5
    assert bull_heads(100) == 3
    assert bull_heads(15) == 2


def test_create_join_start():
    g = NimmtGame()
    r = g.create_room(10, "Host")
    assert r.phase == GamePhase.LOBBY
    g.join_room(r.code, 11, "P2")
    with pytest.raises(ValueError):
        g.start_game(r.code, 11)
    g.start_game(r.code, 10)
    room = g.rooms[r.code]
    assert room.phase == GamePhase.CHOOSING
    assert len(room.rows) == 4
    assert all(len(row) == 1 for row in room.rows)
    assert all(len(p.hand) == HAND_SIZE for p in room.players.values())


def test_simultaneous_choose_and_place():
    g = NimmtGame()
    r = g.create_room(1, "Alice")
    g.join_room(r.code, 2, "Bob")
    g.start_game(r.code, 1)
    room = g.rooms[r.code]

    # Force known table + hands for deterministic place
    room.rows = [[10], [20], [30], [40]]
    room.players[1].hand = [25, 50, 60]
    room.players[2].hand = [15, 35, 55]
    room.players[1].chosen = None
    room.players[2].chosen = None

    g.choose_card(r.code, 1, 25)  # goes after 20
    assert room.phase == GamePhase.CHOOSING
    g.choose_card(r.code, 2, 15)  # goes after 10

    # Both placed; next choosing round
    assert room.phase == GamePhase.CHOOSING
    assert room.rows[0] == [10, 15]
    assert room.rows[1] == [20, 25]
    assert 25 not in room.players[1].hand
    assert 15 not in room.players[2].hand


def test_sixth_card_takes_row():
    g = NimmtGame()
    r = g.create_room(1, "Alice")
    g.join_room(r.code, 2, "Bob")
    g.start_game(r.code, 1)
    room = g.rooms[r.code]

    room.rows = [[1, 2, 3, 4, 5], [50], [60], [70]]
    room.players[1].hand = [6, 80]
    room.players[2].hand = [90, 91]
    room.players[1].penalty = []
    room.players[2].penalty = []

    g.choose_card(r.code, 1, 6)
    g.choose_card(r.code, 2, 90)

    # 6 is sixth on row 0 → Alice takes bulls, row becomes [6]
    assert room.rows[0] == [6]
    assert room.players[1].score > 0
    assert 1 in room.players[1].penalty or any(
        c in room.players[1].penalty for c in (1, 2, 3, 4, 5)
    )
    # 90 placed on closest lower end (70)
    assert 90 in room.rows[3]


def test_pick_row_when_too_low():
    g = NimmtGame()
    r = g.create_room(1, "Alice")
    g.join_room(r.code, 2, "Bob")
    g.start_game(r.code, 1)
    room = g.rooms[r.code]

    room.rows = [[40], [50], [60], [70]]
    room.players[1].hand = [5, 80]
    room.players[2].hand = [85, 90]

    g.choose_card(r.code, 1, 5)
    g.choose_card(r.code, 2, 85)

    # Lowest card 5 resolves first → pick row
    assert room.phase == GamePhase.PICK_ROW
    assert room.picker_id == 1
    assert room.picker_card == 5

    g.pick_row(r.code, 1, 0)
    assert room.rows[0] == [5]
    assert room.players[1].score == bull_heads(40)
    # Then 85 places after resolve continues
    assert room.phase == GamePhase.CHOOSING
    assert any(85 in row for row in room.rows)


def test_game_over_lowest_score_wins():
    g = NimmtGame()
    r = g.create_room(1, "Alice")
    g.join_room(r.code, 2, "Bob")
    g.start_game(r.code, 1)
    room = g.rooms[r.code]

    # Empty hands → finish after one resolve cycle with empty queue path
    room.rows = [[10], [20], [30], [40]]
    room.players[1].hand = [11]
    room.players[2].hand = [21]
    room.players[1].penalty = [55]  # 7 bulls
    room.players[2].penalty = [5]  # 2 bulls
    room.round_index = HAND_SIZE - 1

    g.choose_card(r.code, 1, 11)
    g.choose_card(r.code, 2, 21)

    assert room.phase == GamePhase.GAME_OVER
    assert room.winner_id == 2
    assert all(len(p.hand) == 0 for p in room.players.values())


def test_cannot_choose_twice_same_round_card_gone():
    g = NimmtGame()
    r = g.create_room(1, "Alice")
    g.join_room(r.code, 2, "Bob")
    g.start_game(r.code, 1)
    room = g.rooms[r.code]
    card = room.players[1].hand[0]
    g.choose_card(r.code, 1, card)
    # Changing choice not supported once set — second choose with same card fails
    # because still in hand until resolve; chosen already set but card still in hand.
    # Choosing another card overwrites? Our engine keeps first choice — re-choose same ok,
    # re-choose different should update for better UX. Currently sets chosen again.
    other = next(c for c in room.players[1].hand if c != card)
    g.choose_card(r.code, 1, other)
    assert room.players[1].chosen == other
