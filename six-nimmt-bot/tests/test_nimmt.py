"""Unit tests for 6 Nimmt! game engine."""

import pytest

from backend.game.nimmt import (
    NimmtGame,
    GamePhase,
    bull_heads,
    HAND_SIZE,
    SCORE_LIMIT,
)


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
    assert room.deal_index == 1
    assert len(room.rows) == 4
    assert all(len(row) == 1 for row in room.rows)
    assert all(len(p.hand) == HAND_SIZE for p in room.players.values())
    assert all(p.score == 0 for p in room.players.values())


def test_simultaneous_choose_and_place():
    g = NimmtGame()
    r = g.create_room(1, "Alice")
    g.join_room(r.code, 2, "Bob")
    g.start_game(r.code, 1)
    room = g.rooms[r.code]

    room.rows = [[10], [20], [30], [40]]
    room.players[1].hand = [25, 50, 60]
    room.players[2].hand = [15, 35, 55]
    room.players[1].chosen = None
    room.players[2].chosen = None

    g.choose_card(r.code, 1, 25)
    assert room.phase == GamePhase.CHOOSING
    g.choose_card(r.code, 2, 15)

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
    room.players[1].score = 0
    room.players[2].score = 0

    g.choose_card(r.code, 1, 6)
    g.choose_card(r.code, 2, 90)

    assert room.rows[0] == [6]
    assert room.players[1].score > 0
    assert any(c in room.players[1].penalty for c in (1, 2, 3, 4, 5))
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
    room.players[1].score = 0

    g.choose_card(r.code, 1, 5)
    g.choose_card(r.code, 2, 85)

    assert room.phase == GamePhase.PICK_ROW
    assert room.picker_id == 1
    assert room.picker_card == 5

    g.pick_row(r.code, 1, 0)
    assert room.rows[0] == [5]
    assert room.players[1].score == bull_heads(40)
    assert room.phase == GamePhase.CHOOSING
    assert any(85 in row for row in room.rows)


def test_redeal_when_under_score_limit():
    g = NimmtGame()
    r = g.create_room(1, "Alice")
    g.join_room(r.code, 2, "Bob")
    g.start_game(r.code, 1)
    room = g.rooms[r.code]

    room.rows = [[10], [20], [30], [40]]
    room.players[1].hand = [11]
    room.players[2].hand = [21]
    room.players[1].score = 20
    room.players[2].score = 7
    room.players[1].penalty = []
    room.players[2].penalty = []
    room.round_index = HAND_SIZE - 1
    room.deal_index = 1

    g.choose_card(r.code, 1, 11)
    g.choose_card(r.code, 2, 21)

    assert room.phase == GamePhase.CHOOSING
    assert room.deal_index == 2
    assert room.players[1].score == 20
    assert room.players[2].score == 7
    assert all(len(p.hand) == HAND_SIZE for p in room.players.values())
    assert all(len(row) == 1 for row in room.rows)


def test_game_over_at_score_limit_lowest_wins():
    g = NimmtGame()
    r = g.create_room(1, "Alice")
    g.join_room(r.code, 2, "Bob")
    g.start_game(r.code, 1)
    room = g.rooms[r.code]

    room.rows = [[10], [20], [30], [40]]
    room.players[1].hand = [11]
    room.players[2].hand = [21]
    room.players[1].score = SCORE_LIMIT  # already at threshold
    room.players[2].score = 12
    room.round_index = HAND_SIZE - 1
    room.deal_index = 2

    g.choose_card(r.code, 1, 11)
    g.choose_card(r.code, 2, 21)

    assert room.phase == GamePhase.GAME_OVER
    assert room.winner_id == 2
    assert room.is_tie is False
    assert room.tied_ids == []


def test_tie_has_no_winner_id():
    g = NimmtGame()
    r = g.create_room(1, "Alice")
    g.join_room(r.code, 2, "Bob")
    g.start_game(r.code, 1)
    room = g.rooms[r.code]

    room.rows = [[10], [20], [30], [40]]
    room.players[1].hand = [11]
    room.players[2].hand = [21]
    room.players[1].score = SCORE_LIMIT
    room.players[2].score = SCORE_LIMIT
    room.round_index = HAND_SIZE - 1

    g.choose_card(r.code, 1, 11)
    g.choose_card(r.code, 2, 21)

    assert room.phase == GamePhase.GAME_OVER
    assert room.winner_id is None
    assert room.is_tie is True
    assert set(room.tied_ids) == {1, 2}


def test_cannot_choose_twice_same_round_card_gone():
    g = NimmtGame()
    r = g.create_room(1, "Alice")
    g.join_room(r.code, 2, "Bob")
    g.start_game(r.code, 1)
    room = g.rooms[r.code]
    card = room.players[1].hand[0]
    g.choose_card(r.code, 1, card)
    other = next(c for c in room.players[1].hand if c != card)
    g.choose_card(r.code, 1, other)
    assert room.players[1].chosen == other
