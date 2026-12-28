"""A party among everything else that happens at a board: somebody plays another match in
between, changes a setting, comes late, goes home with the last dart or has the name of
somebody else. What it takes over and what it gives back stays right."""

import json
from typing import Any

import pytest

from custom_components.homedarts.bot_names import BotName

from .local_helpers import S20, T20, board
from .parties import CHECKOUT, NAMES, PartyNight, refused

SHANGHAI = [{"game": "shanghai"}] * 3


def party(*names: str, **options: Any) -> PartyNight:
    """A party after a match of Robin and Uli, over three legs."""
    night = PartyNight()
    night.another("Robin", "Uli", game=501, legs=3)
    night.start(*(names or NAMES[:3]), **options)
    return night


def settings(night: PartyNight) -> tuple[list[str], int]:
    """Who plays the next match on the board, and over how many legs."""
    night.board.new_match(night.now)
    night.did([])
    names = [name for name in night.practice.names if name]
    return names, night.practice.legs_to_win


def bot_of(night: PartyNight) -> str:
    [name] = [one["name"] for one in night.shown["table"] if one.get("bot")]
    return name


# -- another match in between ---------------------------------------------------------


@pytest.mark.parametrize("how", ["stop", "ceremony", "night"])
def test_what_somebody_chose_for_another_match_stays_after_the_party(how):
    night = party()
    night.plays("Alex", "Sam", "Kim")
    night.another("Kim", "Lea", legs=2)
    assert (night.practice.names[:2], night.practice.legs_to_win) == (["Kim", "Lea"], 2)
    if how == "night":
        # Nobody goes on with it, so it ends by itself.
        assert night.wait(7 * 3600)
    else:
        night.stop(ceremony=how == "ceremony")
    assert night.practice.resume is None
    assert settings(night) == (["Kim", "Lea"], 2)


def test_a_setting_that_somebody_changed_stays_after_the_party():
    night = party("Alex", "Sam", "")
    night.plays("Alex", "Sam", "3")
    # A guest says who it is: that is no player of the match after the party.
    guest = night.seated.index("")
    night.board.adjust(lambda: night.practice.rename(guest, "Kim"))
    night.did([])
    night.decide("Alex", "Sam", "Kim")
    night.board.adjust(lambda: night.practice.set_format(5))
    night.board.adjust(lambda: night.practice.set_rule("out_mode", "master"))
    night.did([])
    assert night.wait()
    # The next game goes by the rule that they have now, and in one leg.
    assert (night.practice.legs_to_win, night.practice.out_mode) == (1, "master")
    night.stop()
    assert settings(night) == (["Robin", "Uli"], 5)
    assert night.practice.out_mode == "master"


def test_a_party_that_goes_on_after_another_match_gives_its_settings_back():
    night = party()
    night.another("Kim", "Lea", legs=2)
    night.go()
    assert night.seated == ["Alex", "Sam", "Kim"] and night.practice.legs_to_win == 1
    night.stop()
    assert settings(night) == (["Kim", "Lea"], 2)


def test_the_match_after_a_game_that_was_left_out_has_the_settings_from_before():
    night = party()
    night.go(skip=True)
    # Nothing is on the board in the pause, and nobody named the players.
    night.board.start_game(101)
    night.did([])
    assert night.practice.names[:3] == ["Robin", "Uli", ""]
    assert night.practice.legs_to_win == 3
    assert night.state == "waiting" and night.shown["next_at"] is None
    assert not night.shown["on_board"]


@pytest.mark.parametrize("setup", [{"plan": "nonsense"}, {"player": "{x}"}])
def test_a_plan_that_is_refused_leaves_the_party_alone(setup):
    night = party()
    night.visit(S20)
    start = {"plan": "weak_spot", **setup}
    assert refused(night.board.start_plan, night.now, **start)
    assert night.practice.resume is None and night.state == "playing"
    # A guest or a player gets another name, and the game goes on.
    assert night.practice.rename(1, "Samira")
    night.did([])
    assert night.seated == ["Alex", "Samira", "Kim"] and night.state == "playing"
    night.did(night.board.start_plan(night.now, plan="weak_spot"))
    assert night.state == "waiting" and night.shown["next_at"] is None


@pytest.mark.parametrize("setting", ["legs", "players", "double_in", "new match"])
def test_another_setting_in_the_pause_does_not_stop_the_party(setting):
    night = party()
    night.decide("Alex", "Sam", "Kim")
    practice, due = night.practice, night.shown["next_at"]
    if setting == "legs":
        practice.set_format(5)
    elif setting == "players":
        practice.set_players(4)
    elif setting == "double_in":
        night.board.set_practice_option("double_in", True)
    else:
        night.board.new_match(night.now)
    night.did([])
    assert not practice.over and practice.hold and night.shown["on_board"]
    assert (night.state, night.shown["next_at"]) == ("waiting", due)
    # Whoever goes home leaves the party, and not that match.
    assert night.board.at_party
    night.join("Lea")
    night.leave("Lea")
    night.restart()
    assert night.practice.hold and night.shown["next_at"] == due
    assert night.wait()
    assert night.seated == ["Sam", "Kim", "Alex"] and night.practice.legs_to_win == 1


def test_a_match_that_another_setting_began_is_played_once_somebody_throws():
    night = party()
    night.decide("Alex", "Sam", "Kim")
    night.practice.set_format(2)
    night.did([])
    night.visit(S20)
    assert night.practice.players[0].remaining == 81
    assert night.state == "waiting" and not night.practice.hold
    assert night.shown["next_at"] is None and not night.wait(600)
    assert not night.shown["on_board"]
    # The pause has no clock as long as they play it.
    night.change(pause=60)
    assert night.shown["next_at"] is None and night.series.pause == 60
    night.go()
    assert night.state == "playing" and night.seated == ["Sam", "Kim", "Alex"]
    # In the middle of a game, a setting ends that game, which begins anew later. What it
    # began has the settings of the party, and the next match has those from before again.
    night.practice.set_format(2)
    night.did([])
    assert night.state == "waiting" and night.shown["games"][1]["state"] == "next"
    night.another()
    assert night.practice.names[:3] == ["Robin", "Uli", ""]


# -- the bot --------------------------------------------------------------------------


@pytest.mark.parametrize("between", ["left out", "another match", "a plan", "restart"])
@pytest.mark.parametrize("chosen", ["Robo", None])
def test_the_bot_keeps_its_name_all_party_long(between, chosen):
    night = party("Alex", "Sam", bot_level=40, bot_name=chosen, games=SHANGHAI)
    name = bot_of(night)
    assert name == (chosen or name) and night.practice.bot_name == name
    night.visit(S20)
    if between == "left out":
        night.go(skip=True)
    elif between == "restart":
        night.restart()
    else:
        if between == "another match":
            night.another("Robin", "Uli", game="golf", bot_level=60)
            assert night.practice.bot_name != name
        else:
            night.did(night.board.start_plan(night.now, plan="weak_spot"))
        assert bot_of(night) == name
        night.go()
    assert (night.state, bot_of(night)) == ("playing", name)
    assert night.practice.bot_name == name


@pytest.mark.parametrize("pause", [False, True])
def test_the_bot_makes_room_for_whoever_comes_by_its_name(pause):
    night = party("Alex", "Sam", bot_level=40, bot_name="Lou", games=SHANGHAI)
    if pause:
        while night.state == "playing":
            if night.practice.bot_up:
                night.bot()
            else:
                night.visit(S20)
    night.join("Lou")
    [came] = night.called("party_player_joined")
    assert came["name"] == "Lou"
    fresh = bot_of(night)
    assert fresh not in ("Lou", "Alex", "Sam")
    # The table says who that is, until the next game begins, also after a restart.
    was = lambda: [one.get("was") for one in night.shown["table"]]  # noqa: E731
    assert sorted(filter(None, was())) == ["Lou"]
    night.restart()
    assert sorted(filter(None, was())) == ["Lou"]
    night.go(skip=not pause)
    assert (set(was()), bot_of(night)) == ({None}, fresh)
    assert set(night.seated) == {"Alex", "Sam", "Lou", "Bot"}
    night.leave("Lou")
    assert [one["gone"] for one in night.shown["table"]].count(True) == 1


def test_the_bot_of_a_party_has_one_name_from_the_first_game_on():
    name = BotName()
    name.back("Robo")
    name.back("Robo")
    assert (name.name, name.past, name.chosen) == ("Robo", [], True)
    name.leaves()
    name.back("Robo")
    assert name.name == "Robo"


# -- who comes and who goes --------------------------------------------------------------


def test_nobody_joins_once_the_last_game_has_begun():
    night = party(*NAMES[:2], double_last=False, games=[{"game": 101}] * 4)
    night.plays("Alex", "Sam")
    night.plays("Sam", "Alex")
    night.plays("Alex", "Sam")
    # The last game is on the board.
    assert refused(night.join, "Kim") == "party_last_game"
    night.decide("Sam", "Alex")
    assert night.shown["shootout"] and night.state == "waiting"
    assert refused(night.join, "Kim") == "party_last_game"
    night.wait()
    assert refused(night.join, "Kim") == "party_last_game"
    assert refused(night.join, "Sam") == "in_party"
    assert len(night.shown["table"]) == 2


def test_the_party_is_full_with_eight():
    night = party(*NAMES[:5], games=SHANGHAI)
    for name in (*NAMES[5:7], ""):
        night.join(name)
    assert refused(night.join, NAMES[7]) == "party_full"


def test_whoever_comes_back_during_a_game_plays_from_the_next_one_on():
    night = party()
    night.leave("Kim")
    night.join("Kim")
    [back] = night.called("party_player_joined")
    assert (back["from"], back["players"]) == (2, 3)
    assert night.seated == ["Alex", "Sam"]
    night.plays("Alex", "Sam")
    assert "Kim" in night.seated


@pytest.mark.parametrize("throw", [False, True])
def test_whoever_goes_home_with_the_last_dart_of_the_party_has_won_it(throw):
    night = party(*NAMES[:2], double_last=False, games=[{"game": 101}] * (3 + throw))
    night.plays("Alex", "Sam")
    night.plays("Sam", "Alex")
    if throw:
        night.plays("Alex", "Sam")
        night.plays("Sam", "Alex")
        # Alex and Sam are level: three darts each, and the second one decides it.
        night.visit(S20)
    who = night.up
    darts = [T20, T20, T20] if throw else CHECKOUT
    night.show(*(board(*darts[:count]) for count in range(1, 4)))
    night.leave(who)
    assert night.state == "finished"
    [end] = night.called("party_finished")
    [left] = night.called("party_player_left")
    assert end["winner"] == left["name"] == who and left["players"] == 1
    assert {one["name"]: one["gone"] for one in night.shown["table"]}[who]
    assert len(night.shown["podium"]) == 2
    assert night.practice.evening.honoured == night.shown["podium"]
    # That visit would bring them back.
    assert refused(night.undo) == "undo_unavailable"
    # Once the party is over, nobody can leave it any more.
    assert refused(night.board.leave_party, who, night.now) == "no_party"


def test_the_evening_knows_that_a_guest_has_gone_with_whom_the_game_ends():
    night = party("Alex", "")
    night.visit(S20)
    night.visit(S20)
    [guest] = [share for share in night.practice.evening.shares.values() if share.guest]
    assert guest.here and not guest.gone
    night.leave("2")
    assert guest.gone
    # No game of the party was over, so nobody has won it.
    assert night.state == "idle" and not night.called("party_finished")


def test_a_guest_does_not_get_the_name_of_whoever_waits_or_has_gone():
    night = party("Alex", "Sam", "", "Lea", games=[{"game": "shanghai"}] * 4)
    night.join("Kim")
    night.leave("Lea")
    for name in ("Kim", "lea"):
        assert not night.practice.rename(2, name)
        night.did([])
    assert night.seated == ["Alex", "Sam", ""]
    assert night.practice.rename(2, "Toni")
    night.did([])
    assert list(night.points) == ["Alex", "Sam", "Toni", "Lea", "Kim"]
    night.join("Lea")
    night.go(skip=True)
    assert set(night.seated) == {"Alex", "Sam", "Toni", "Lea", "Kim"}
    # In another match in between, everybody may play.
    night.another("", "Sam")
    assert night.practice.rename(0, "Kim")
    night.did([])
    assert night.points["Kim"] == 0 and night.state == "waiting"


# -- an undo and a restart -------------------------------------------------------------


def test_an_undo_keeps_whoever_came_since_and_the_games_that_were_chosen():
    night = party()
    night.decide("Alex", "Sam", "Kim")
    night.join("Lea")
    night.change(games=[{"game": "golf"}, {"game": "killer"}], pause=60)
    night.undo()
    assert night.state == "playing" and night.seated == ["Alex", "Sam", "Kim"]
    assert night.points == dict.fromkeys(["Alex", "Sam", "Kim", "Lea"], 0)
    assert [game["game"] for game in night.shown["games"]] == [101, "golf", "killer"]
    assert night.series.pause == 60


def test_an_undo_is_over_once_somebody_has_gone_home():
    night = party()
    night.decide("Alex", "Sam", "Kim")
    night.leave("Kim")
    assert refused(night.undo) == "undo_unavailable"


@pytest.mark.parametrize("broken", [False, True])
def test_settings_come_back_also_when_nobody_can_go_on_with_the_party(broken):
    night = party()
    stored = json.loads(json.dumps(night.board.stored()))
    if broken:
        # As after a step back from a version that knows another game.
        stored["series"]["games"][1]["kind"] = "a game of tomorrow"
    night.board.restore(stored, night.now)
    assert night.state == ("idle" if broken else "playing")
    if not broken:
        night.stop()
    assert settings(night) == (["Robin", "Uli"], 3)
