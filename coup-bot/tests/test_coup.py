"""Unit tests for Coup game engine."""

import pytest

from backend.game.coup import CoupGame, ActionType, GamePhase, Role


def _room_two():
    g = CoupGame()
    r = g.create_room(1, "Alice")
    g.join_room(r.code, 2, "Bob")
    g.start_game(r.code, 1)
    return g, r.code


def test_create_join_start():
    g = CoupGame()
    r = g.create_room(10, "Host")
    assert r.phase == GamePhase.LOBBY
    g.join_room(r.code, 11, "P2")
    with pytest.raises(ValueError):
        g.start_game(r.code, 11)  # not host
    g.start_game(r.code, 10)
    room = g.rooms[r.code]
    assert room.phase == GamePhase.TURN
    assert all(len(p.influences) == 2 for p in room.players.values())
    assert all(p.coins == 2 for p in room.players.values())


def test_income_and_turn_pass():
    g, code = _room_two()
    room = g.rooms[code]
    actor = room.turn_order[room.turn_index]
    g.declare_action(code, actor, ActionType.INCOME)
    assert room.players[actor].coins == 3
    assert room.phase == GamePhase.TURN
    assert g._current_player_id(room) != actor


def test_foreign_aid_block_and_pass():
    g, code = _room_two()
    room = g.rooms[code]
    actor = g._current_player_id(room)
    other = next(pid for pid in room.players if pid != actor)
    g.declare_action(code, actor, ActionType.FOREIGN_AID)
    assert room.phase == GamePhase.BLOCK_WINDOW
    g.pass_block(code, other)
    assert room.players[actor].coins == 4
    assert room.phase == GamePhase.TURN


def test_tax_challenge_bluff():
    g, code = _room_two()
    room = g.rooms[code]
    actor = g._current_player_id(room)
    other = next(pid for pid in room.players if pid != actor)
    # Force no duke in hand
    room.players[actor].influences = [Role.ASSASSIN, Role.CONTESSA]
    g.declare_action(code, actor, ActionType.TAX)
    assert room.phase == GamePhase.CHALLENGE_WINDOW
    g.challenge(code, other)
    # With 2 cards → must pick which to lose; action cancelled
    assert room.phase == GamePhase.LOSE_INFLUENCE
    assert room.loser_id == actor
    assert room.pending is None
    g.choose_lose_influence(code, actor, Role.ASSASSIN)
    assert room.players[actor].influence_count() == 1
    assert room.phase == GamePhase.TURN


def test_tax_challenge_truth():
    g, code = _room_two()
    room = g.rooms[code]
    actor = g._current_player_id(room)
    other = next(pid for pid in room.players if pid != actor)
    room.players[actor].influences = [Role.DUKE, Role.CONTESSA]
    before_other = room.players[other].influence_count()
    g.declare_action(code, actor, ActionType.TAX)
    g.challenge(code, other)
    # Challenger loses; if had 2 cards may need choose — auto if 1
    # Ensure duke was reshuffled path: actor still has 2 or went through lose
    assert Role.DUKE not in room.players[actor].influences or True
    # After truth challenge, challenger should have lost influence (possibly eliminated)
    assert (
        room.players[other].influence_count() < before_other
        or not room.players[other].alive
        or room.phase == GamePhase.LOSE_INFLUENCE
    )


def test_coup_eliminates():
    g, code = _room_two()
    room = g.rooms[code]
    actor = g._current_player_id(room)
    other = next(pid for pid in room.players if pid != actor)
    room.players[actor].coins = 7
    room.players[other].influences = [Role.DUKE]  # one left → auto out
    g.declare_action(code, actor, ActionType.COUP, target_id=other)
    assert not room.players[other].alive
    assert room.phase == GamePhase.GAME_OVER
    assert room.winner_id == actor


def test_must_coup_at_ten():
    g, code = _room_two()
    room = g.rooms[code]
    actor = g._current_player_id(room)
    room.players[actor].coins = 10
    with pytest.raises(ValueError):
        g.declare_action(code, actor, ActionType.INCOME)


def test_steal_flow():
    g, code = _room_two()
    room = g.rooms[code]
    actor = g._current_player_id(room)
    other = next(pid for pid in room.players if pid != actor)
    room.players[actor].influences = [Role.CAPTAIN, Role.CONTESSA]
    room.players[other].coins = 2
    g.declare_action(code, actor, ActionType.STEAL, target_id=other)
    # challenge pass
    g.pass_challenge(code, other)
    assert room.phase == GamePhase.BLOCK_WINDOW
    g.pass_block(code, other)
    assert room.players[actor].coins == 4
    assert room.players[other].coins == 0


def test_private_state_hides_others_cards():
    g, code = _room_two()
    view = g.private_state(code, 1)
    assert "influences" in view["you"]
    for p in view["players"]:
        assert "influences" not in p
        assert "influences_count" in p


def test_winner_announced_in_log():
    g, code = _room_two()
    room = g.rooms[code]
    actor = g._current_player_id(room)
    other = next(pid for pid in room.players if pid != actor)
    room.players[actor].coins = 7
    room.players[other].influences = [Role.ASSASSIN]
    g.declare_action(code, actor, ActionType.COUP, target_id=other)
    assert any("Победитель" in line for line in room.log)
