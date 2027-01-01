"""The nicknames of the players: which ones there are, who gets one, how cheeky it may be
and how long it stays."""

import json
import os
import random
import re
import unicodedata
from datetime import timedelta
from pathlib import Path
from string import ascii_uppercase

import pytest

from custom_components.homedarts.bot_names import plain
from custom_components.homedarts.const import DOMAIN, LANGUAGES
from custom_components.homedarts.evening import Seat
from custom_components.homedarts.export import csv_text, profile_rows
from custom_components.homedarts.nicknames import (
    LATE,
    MOST,
    PAST,
    WORDS,
    Nick,
    Nicknames,
    habits,
    words_of,
)
from custom_components.homedarts.practice import PracticeGame
from custom_components.homedarts.profiles import (
    NAME_EXCLUDED,
    NICK_LENGTH,
    Profile,
    Profiles,
    clean_nick,
    valid_nick,
)
from custom_components.homedarts.sayings import CHEEK, CHEEKY, NICE, UNFILTERED

from .local_helpers import NOW, setup_local
from .test_evening import game, visits
from .test_leaving_a_match import games_of
from .test_manual_board import setup_manual

LATER = NOW + timedelta(hours=12)
# What a card and the board say to each other while guests choose a game. The tests of the
# cards play the same (tests/frontend/nicknames.test.mjs). After a change on purpose, write
# the answers anew and look at them: NICKNAMES=write pytest tests/test_nicknames.py
SPOKEN = Path(__file__).parent / "fixtures" / "nicknames.json"
ALEX, GUEST = Seat(0, "Alex"), Seat(1, None)

# What players on television are called, without the article: nobody here is called so.
TELEVISION = set(
    """the power, barney, snakebite, mighty mike, iceman, cool hand, cool hand luke, nuke,
    bully boy, jackpot, flying scotsman, asp, flash, duzza, voltage, machine, maschine,
    maquina, german giant, dancing dimi, gentle, superchin, ferret, hollywood, wolfie,
    bronzed adonis, limestone cowboy, count, crafty cockney, old stoneface, artist,
    silverback, dream maker, stack attack, hurricane, hurrikan, rockstar, king, konig, rey,
    roi, koning, menace, smash, thorn, soldier, rocky, pieman, diamond, diamant, beast,
    bestie, bullet, wizard, zauberer, heat, matador, hammer, martillo, marteau, hamer, riot,
    viking, wikinger, x factor, chizzy, spartan, sherminator, tripod, joker, maximiser,
    maximizer, jaffa, golden boy, bullseye, spider man, highlander, giant, riese, rock,
    cobra, scorpion, ice man, dynamite, black cobra, bomber, terminator""".replace(
        "\n", " "
    ).split(",")
)
# Nothing of looks, origin, religion, gender or health: the beginnings of such words, and
# whole ones before a full stop.
NEVER = {
    "pl": "grub lys brzyd chud karzel babci dziad kobiet mezczyzn dziewczyn gej lesb zyd pochodzen relig chory chorob rak. kalek idiota debil",
    "de": "dick fett glatz blond hassl kahl zwerg oma. opa. frau mann. madchen weib schwul "
    "lesb jud turk pole. poln russ gott heilig teufel christ allah krank krebs. behindert "
    "irre idiot",
    "en": "fat. fatty bald blond ugl skinn dwarf granny grandpa woman man. girl lad. gay "
    "queer jew turk polish god. holy devil christ allah sick cancer cripp mad. idiot moron",
    "es": "gord calv rubi feo. fea. enan abuel mujer hombre chic marica judi moro. gitan "
    "dios sant. santo santa diabl crist enferm cancer cojo. loco. loca. idiot subnorm",
    "fr": "gros. grosse chauv blond moch nain papi. mamie femme homme fille garcon pede "
    "juif arabe gitan dieu saint diabl christ malad cancer boiteu fou. folle idiot debil",
    "nl": "dik. dikke vet. vette kaal blond lelijk dwerg oma. opa. vrouw man. meid homo "
    "jood turk god. heilig duivel christ ziek kanker kreup gek. gekke idioot tering tyfus",
}
ARTICLE = re.compile(r"^(?:the|der|die|das|el|la|los|las|le|les|l|de|het) ")


def lists(language: str) -> list[tuple[str, str]]:
    """Every nickname of a language that is written out, and how far it goes."""
    words = WORDS[language]
    groups = [*words.letters.values(), *words.habits.values(), words.nonsense]
    return [
        (one.replace("{double}", "20"), cheek)
        for group in groups
        for cheek, some in group.items()
        for one in some
    ]


def parts(words: str) -> list[str]:
    return re.findall(r"[a-z\d]+", plain(words))


# -- the lists ---------------------------------------------------------------------------


@pytest.mark.parametrize("language", LANGUAGES)
def test_every_language_has_enough_that_fit_everywhere(language):
    words, made = WORDS[language], lists(language)
    assert len(made) > 200 and len({one for one, _ in made}) == len(made)
    # Ragebait has none of its own.
    assert {cheek for _, cheek in made} == set(CHEEK[:-1])
    # The nice ones never run out, however many are taken.
    assert len(words.nonsense[NICE]) > PAST + MOST // 2
    assert all(clean_nick(one) == one and one[0].isupper() for one, _ in made)
    assert all(words.letters[letter][NICE] for letter in ascii_uppercase)
    assert all(
        any(part.startswith(letter.lower()) for part in parts(one))
        for letter, some in words.letters.items()
        for ones in some.values()
        for one in ones
    )
    assert {name for name, some in words.habits.items() if NICE in some} == {
        *("breakfast", "double", "misses", "maximum", "finish"),
        *("late", "wins", "cricket", "new", "regular"),
    }


@pytest.mark.parametrize("language", LANGUAGES)
def test_none_is_about_a_person_or_from_television(language):
    never = [word.strip() for word in NEVER[language].split()]
    known = {one.strip() for one in TELEVISION}

    def wrong(one: str) -> bool:
        words = " ".join(parts(one))
        return bool(known & {words, ARTICLE.sub("", words)}) or any(
            f" {word.replace('.', ' ')}" in f" {words} " for word in never
        )

    assert not {one for one, _ in lists(language) if wrong(one)}
    assert not {one for one in WORDS[language].nonsense[NICE] if wrong(one)}
    assert wrong("The Power") and wrong(f"A {never[0].strip('.')}")


@pytest.mark.parametrize(
    ("language", "spoken"),
    [("de", "de"), ("de-CH", "de"), ("fr_CA", "fr"), ("pt-BR", "en"), ("en-GB", "en")],
)
def test_they_are_those_of_the_language(language, spoken):
    assert words_of(language) is WORDS[spoken]


# -- a roll ------------------------------------------------------------------------------


def rolls(level: str, count: int = 60, name: str = "Zoe", **about: int) -> list[Nick]:
    profiles, made = Profiles(), Nicknames(rng=random.Random(3))
    profiles.players[name.casefold()] = Profile(name=name, **about)
    return [made.draw(name, level, profiles) for _ in range(count)]


def test_no_roll_brings_the_same_so_soon():
    rolled = [one.words for one in rolls(UNFILTERED, 200)]
    assert all(len(set(rolled[at : at + PAST])) == PAST for at in range(160))


@pytest.mark.parametrize("level", CHEEK)
def test_none_goes_further_than_it_may(level):
    rolled = {one.cheek for one in rolls(level)}
    assert rolled == set(CHEEK[:-1][: CHEEK.index(level) + 1])
    assert all(one.allowed(level) for one in rolls(level))
    assert not Nick("Later", "worse").allowed(level)


def test_a_roll_tells_of_the_name_of_what_somebody_does_and_of_nothing():
    words = WORDS["en"]
    rolled = {one.words for one in rolls(NICE)}
    assert rolled & set(words.letters["Z"][NICE]) and rolled & set(words.nonsense[NICE])
    assert rolled & set(words.habits["new"][NICE])
    # Accents and other scripts are no hurdle.
    assert {one.words for one in rolls(NICE, name="Émile")} & set(
        words.letters["E"][NICE]
    )
    assert rolls(NICE, name="Юля")


def test_a_nickname_is_never_that_of_somebody_else():
    profiles, made = Profiles(), Nicknames(rng=random.Random(3))
    taken = WORDS["en"].letters["Z"][NICE]
    for number, words in enumerate(taken):
        profiles.players[str(number)] = Profile(name=str(number), nick={"words": words})
    rolled = {made.draw("Zoe", NICE, profiles).words for _ in range(PAST)}
    assert not rolled & set(taken)


def test_the_cheeky_ones_can_run_out():
    made = Nicknames(rng=random.Random(3))
    made.past = [one for one, cheek in lists("en") if cheek == UNFILTERED]
    rolled = [made.draw(None, UNFILTERED, Profiles()).cheek for _ in range(9)]
    assert set(rolled) <= {NICE, CHEEKY}


@pytest.mark.parametrize(
    ("about", "habit", "double"),
    [
        ({"breakfasts": 20}, "breakfast", None),
        ({"doubles": {"D16": [20, 5], "D20": [9, 4]}}, "double", "16"),
        ({"at_double": 30, "checkouts": 2}, "misses", None),
        ({"highest_visit": 180}, "maximum", None),
        ({"highest_checkout": 121}, "finish", None),
        ({"matches_played": 10, "matches_won": 7}, "wins", None),
        ({"cricket_darts": 100, "x01_darts": 99}, "cricket", None),
        ({"matches_played": 50}, "regular", None),
    ],
)
def test_what_somebody_does_so_often_that_it_makes_a_nickname(about, habit, double):
    does = habits(Profiles(), Profile(name="Alex", legs_played=5, **about))
    assert set(does) == {habit} and double in (None, does[habit])


def test_what_is_nothing_of_the_kind():
    assert habits(Profiles(), None).keys() == {"new"}
    for doubles in ({"D16": [9, 4]}, {"BULL": [20, 9], "D16": [9, 4]}):
        assert not habits(Profiles(), Profile("Alex", legs_played=5, doubles=doubles))


def test_whoever_wins_in_the_last_leg_is_known_for_it():
    profiles, alex = Profiles(), Profile(name="Alex", legs_played=5)

    def match(winner: object, *legs: object, name: str = "alex") -> dict:
        return {
            "winner": winner,
            "players": [{"name": name, "legs": legs[0]}, {"legs": legs[1]}],
        }

    profiles.matches = [
        *(match(None, 3, 2), match(1, 3, 1), match(2, 2, 3), match(1, None, 2)),
        *(match(1, 1, 0), match(9, 3, 2), match(1, 3, 2, name="Kim")),
    ]
    assert not habits(profiles, alex)
    profiles.matches += [match(1, 3, 2)] * LATE
    assert set(habits(profiles, alex)) == {"late"}


# -- who has one -------------------------------------------------------------------------


def called(made: PracticeGame) -> list[str | None]:
    return [made.nickname_of(seat) for seat in made.seats_taken]


def at(made: PracticeGame, now=NOW) -> PracticeGame:
    """The game with a clock, which shows this time."""
    made.clock = lambda: now
    return made


def tonight(*names: str) -> PracticeGame:
    """A game of 501 of these players tonight; "" is a guest without a name."""
    made = at(PracticeGame())
    made.names[: len(names)] = names
    made.play(501, len(names))
    return made


def known(made: PracticeGame, *names: str) -> None:
    for name in names:
        made.profiles.players[name.casefold()] = Profile(name=name, legs_played=9)


def test_a_guest_gets_one_and_a_player_only_by_choice():
    made = PracticeGame()
    known(made, "Alex")
    made.names[:3] = ["Alex", "Kim", ""]
    made.play(501, 3)
    alex, kim, guest = called(made)
    # Kim has never played here, and the third one hasn't said who it is.
    assert alex is None and kim and guest and kim != guest
    scores = made.snapshot()["scores"]
    assert [one.get("nickname") for one in scores] == [None, kim, guest]
    # They keep it for the evening, also when everybody moves up.
    made.rematch()
    assert called(made) == [kim, guest, None]
    made.set_bot(60)
    assert called(made)[3] is None and "nickname" not in made.snapshot()["scores"][3]


@pytest.mark.parametrize("game", [501, "cricket", "killer", "count_up", "golf"])
def test_the_bot_has_none_in_any_game(game):
    made = at(PracticeGame())
    made.names[:2] = ["Kim", ""]
    made.play(game, 2, bot=True)
    made.set_bot(60)
    assert made.bot_seat == 2
    kim, guest, bot = called(made)
    assert kim and guest and bot is None
    scores = made.snapshot()["scores"]
    assert [one.get("nickname") for one in scores] == [kim, guest, None]
    assert "nickname" not in scores[2] and made.bot_name not in {kim, guest}


def test_the_bull_off_has_them_as_well():
    made = at(PracticeGame())
    made.names[:1] = ["Kim"]
    made.bull_off = True
    made.play(501, 1)
    made.set_bot(60)
    (kim, bot) = made.snapshot()["bull_off"]["throws"]
    assert kim["nickname"] == called(made)[0] and "nickname" not in bot


def test_a_nickname_for_good():
    made = tonight("Alex", "")
    known(made, "Alex")
    seats = made.seats_taken
    made.call_player(ALEX, seats, words="  The   {Great}\nOne ")
    assert called(made)[0] == "The Great One"
    assert made.profiles.players["alex"].nick == {
        "words": "The Great One",
        "cheek": NICE,
    }
    # The next evening, too.
    at(made, LATER).play(501, 2)
    assert called(made)[0] == "The Great One"
    # The die brings another one that stays as well, and an empty one takes it away.
    made.call_player(ALEX, seats, roll=True)
    rolled = called(made)[0]
    assert rolled and made.profiles.players["alex"].nick["cheek"] == NICE
    # Somebody who types one of the lists goes as far as it does.
    swears = next(one for one, cheek in lists("en") if cheek == UNFILTERED)
    for words, cheek in ((rolled, NICE), (swears, UNFILTERED)):
        made.call_player(ALEX, seats, words=words)
        assert made.profiles.players["alex"].nick["cheek"] == cheek
    made.call_player(ALEX, seats, words="")
    assert called(made)[0] is None and made.profiles.players["alex"].nick == {}
    # A guest who wants none has none for this evening.
    made.call_player(GUEST, seats, words=" ")
    made.new_match()
    assert called(made) == [None, None]


def test_a_new_one_every_evening():
    made = tonight("Alex", "")
    known(made, "Alex")
    seats = made.seats_taken
    made.call_player(ALEX, seats, words="Mine")
    made.call_player(ALEX, seats, fresh=True)
    # The one that is there stays for tonight.
    assert made.nicks(seats)[0] == {"nickname": "Mine", "fresh": True}
    made.new_match()
    assert called(made)[0] == "Mine"
    guest = called(made)[1]
    at(made, LATER).new_match()
    tomorrow = called(made)
    assert tomorrow[0] not in (None, "Mine") and tomorrow[1] not in (None, guest)
    made.call_player(ALEX, seats, roll=True)
    rolled = called(made)[0]
    assert rolled != tomorrow[0] and made.nicks(seats)[0]["fresh"]
    # Whoever likes it keeps it.
    made.call_player(ALEX, seats, fresh=False)
    at(made, LATER + timedelta(hours=12)).new_match()
    assert called(made)[0] == rolled and not made.nicks(seats)[0]["fresh"]
    # What somebody types is meant to stay, unless they say otherwise.
    made.call_player(ALEX, seats, fresh=True)
    made.call_player(ALEX, seats, words="Mine")
    assert made.nicks(seats)[0] == {"nickname": "Mine", "fresh": False}


def test_somebody_who_never_threw_keeps_the_choice_for_the_profile():
    made = tonight("Kim", "Lea")
    kim, lea = seats = made.seats_taken
    made.call_player(kim, seats, words="Mine")
    made.call_player(lea, seats, fresh=True)
    assert not made.profiles.players and made.nicks(seats)[1]["fresh"]
    before = called(made)
    known(made, "Kim", "Lea")
    made.new_match()
    assert called(made) == before and before[0] == "Mine"
    assert made.profiles.players["kim"].nick == {"words": "Mine", "cheek": NICE}
    assert made.profiles.players["lea"].nick == {"fresh": True}
    # Without a dart that evening, nobody has a profile, and nothing stays.
    other = tonight("Tom")
    other.call_player(Seat(0, "Tom"), other.seats_taken, words="Mine")
    at(other, LATER).new_match()
    assert called(other) != ["Mine"]


def test_a_new_evening_by_hand_brings_new_ones():
    made = tonight("Alex", "Kim", "")
    known(made, "Alex")
    seats = made.seats_taken
    made.call_player(ALEX, seats, fresh=True)
    made.call_player(Seat(1, "Kim"), seats, words="Mine")
    before = called(made)
    made.new_evening()
    alex, kim, guest = called(made)
    assert alex and guest and alex != before[0] and guest != before[2]
    assert kim == "Mine"


def test_children_and_whoever_is_spared_hear_only_nice_ones():
    made = tonight("Alex", "Kim", "")
    known(made, "Alex")
    settings, seats = made.sayings.settings, made.seats_taken
    settings.cheek = UNFILTERED
    nick = Nick("Bad", UNFILTERED)
    made.profiles.players["alex"].nick = nick._asdict()
    assert called(made)[0] == "Bad"
    # While Kim is spared, nobody swears at the others either.
    settings.spare("Kim", True)
    assert called(made)[0] is None and "nickname" not in made.snapshot()["scores"][0]
    # A change of the choice brings one that may be heard.
    made.call_player(ALEX, seats, fresh=False)
    assert called(made)[0] and made.profiles.players["alex"].nick["cheek"] != UNFILTERED
    settings.spare("Kim", False)
    settings.children = True
    for _ in range(20):
        made.call_player(ALEX, seats, roll=True)
        assert made.profiles.players["alex"].nick["cheek"] == NICE
    # Nobody asked the guests, so nobody swears at them, whatever the level is.
    settings.children = False
    made.nicknames.tonight.clear()
    for _ in range(30):
        made.nicknames.new_evening(made.profiles, NOW)
        made.meet_players()
        found = made.nicknames.tonight.values()
        assert UNFILTERED not in {one.nick.cheek for one in found}


def test_what_somebody_typed_goes_as_far_as_was_allowed_then():
    """Nobody here judges the words, so a lock that comes later hides them."""
    made = tonight("Alex", "Kim")
    known(made, "Alex", "Kim")
    settings, seats = made.sayings.settings, made.seats_taken
    made.call_player(Seat(1, "Kim"), seats, words="Typed among children")
    settings.cheek = CHEEKY
    made.call_player(ALEX, seats, words="Typed Late at Night")
    assert called(made) == ["Typed Late at Night", "Typed among children"]
    settings.children = True
    assert called(made) == [None, "Typed among children"]
    # Nor does whoever is spared have it, but the others do.
    settings.children = False
    settings.spare("Alex", True)
    assert called(made)[0] is None
    settings.spare("Alex", False)
    settings.spare("Kim", True)
    assert called(made)[0] == "Typed Late at Night"


@pytest.mark.parametrize("language", LANGUAGES)
def test_somebody_types_one_of_the_lists_in_other_words(language):
    """However it is written, and in whichever language the board speaks."""
    nicknames, profiles = Nicknames(), Profiles()

    def goes(words: str) -> str:
        nicknames.choose(ALEX, NICE, profiles, NOW, words=words)
        return nicknames.tonight["alex"].nick.cheek

    for words, cheek in lists(language):
        bare = ARTICLE.sub("", words.casefold().replace("'", " "))
        ways = [words, words.upper(), f"{bare}!!", bare.replace(" ", "-")]
        ways.append(unicodedata.normalize("NFKD", words))
        # Another language may have the same words, and go further with them.
        assert all(CHEEK.index(goes(way)) >= CHEEK.index(cheek) for way in ways), words
        if cheek == UNFILTERED:
            assert nicknames.of(ALEX, NICE, profiles) is None
    double = next(one for one in WORDS[language].habits["double"][CHEEKY])
    assert goes(double.replace("{double}", "7").lower()) == CHEEKY
    assert goes("Nobody has this one") == goes("The") == goes("?!") == NICE


def test_another_name_keeps_the_nickname():
    made = tonight("Alex", "", "")
    known(made, "Alex", "Lea")
    alex, one, _ = called(made)
    # The guest says who it is, and corrects the name after a visit.
    assert made.rename(1, "Kym") and called(made)[1] == one
    visits(made, "S1", "S1")
    assert made.rename(1, "Kim") and called(made)[1] == one
    assert set(made.nicknames.tonight) == {"alex", "kim", "#2"}
    # Somebody whom the board knows has none without a choice, also after a typing error.
    assert made.rename(2, "Lae") and called(made)[2]
    assert made.rename(2, "Lea") and called(made) == [alex, one, None]
    made.call_player(ALEX, made.seats_taken, words="Mine")
    assert made.rename_player("Alex", "Sascha")
    made.profiles.rename("Alex", "Sascha")
    assert called(made)[0] == "Mine"


def test_a_mistyped_name_hands_over_what_was_chosen_under_it():
    made = tonight("Alxe")
    made.profiles.dress("Alxe", {"hat": "crown"})
    made.call_player(Seat(0, "Alxe"), made.seats_taken, words="Mine")
    assert made.rename(0, "Alex") and set(made.profiles.players) == {"alex"}
    assert called(made) == ["Mine"]
    # One that has a nickname keeps it.
    made.profiles.hand_nick("Alex", {"words": "Yours", "cheek": ""})
    assert called(made) == ["Mine"]


def test_a_player_who_leaves_takes_it_along():
    made = tonight("", "", "")
    first, second, third = called(made)
    made.leave(0)
    assert called(made) == [second, third]
    made.seat_first("Kim")
    assert first not in called(made)


def test_a_merge_keeps_one_of_the_nicknames():
    profiles = Profiles()
    for name, nick in (("Alex", {}), ("Sascha", {"words": "Mine", "cheek": ""})):
        profiles.players[name.casefold()] = Profile(name=name, nick=nick, breakfasts=2)
    assert profiles.rename("Sascha", "Alex")
    assert profiles.players["alex"].nick["words"] == "Mine"
    assert profiles.players["alex"].breakfasts == 4


def test_an_undo_leaves_the_choice():
    made = tonight("Alex", "", "")
    known(made, "Alex")
    checkpoint, guests = made.checkpoint(), called(made)[1:]
    made.call_player(ALEX, made.seats_taken, words="Mine")
    made.call_player(GUEST, made.seats_taken, words="Yours")
    visits(made, "S1")
    made.rewind(checkpoint, [], [], NOW)
    assert called(made) == ["Mine", "Yours", guests[1]]
    # Back in the seats from before a rematch, with somebody who came later.
    checkpoint = made.checkpoint()
    made.rematch()
    made.play(501, 4)
    made.rewind(checkpoint, [], [], NOW)
    assert called(made) == ["Mine", "Yours", guests[1]]
    assert len(set(made.nicknames.guests.values())) == len(made.nicknames.guests)
    # And what somebody took back is gone.
    made.call_player(ALEX, made.seats_taken, words="")
    made.rewind(checkpoint, [], [], NOW)
    assert called(made)[0] is None


def test_whoever_is_deleted_leaves_no_nickname():
    games = games_of(501, ["Alex", "Kim"])
    made = games.practice
    visits(made, "S1", "S1")
    made.call_player(Seat(1, "Kim"), made.seats_taken, words="Mine")
    assert games.delete_player("Kim")
    assert "Mine" not in json.dumps(made.stored())


def test_the_breakfasts_count():
    made = game("501", "Alex")
    for beds in ("S5 S20 S1", "T20 S1 S1"):
        visits(made, beds)
    assert made.profiles.players["alex"].breakfasts == 1


# -- the store ---------------------------------------------------------------------------


def test_a_restart_of_home_assistant_keeps_them():
    made = tonight("Alex", "Kim", "")
    known(made, "Alex")
    made.call_player(ALEX, made.seats_taken, words="Mine")
    made.call_player(Seat(1, "Kim"), made.seats_taken, fresh=True)
    kept = json.loads(json.dumps(made.stored()))
    restored = PracticeGame()
    restored.restore(kept)
    assert called(restored) == called(made) and restored.stored() == made.stored()
    # Whoever has another evening behind them is nobody any more, before and after it.
    made.nicknames.new_evening(made.profiles, NOW)
    assert made.nicknames.guests and not made.nicknames.stored()["guests"]
    # A store of an earlier release has none, and what is broken is none.
    entry = {"words": "Yours", "cheek": NICE, "at": NOW.isoformat(), "chosen": None}
    for broken in (
        *(None, "Mine", {"tonight": [], "guests": 7, "count": -1, "past": "x"}),
        {"tonight": {"kim": 7, "#1": {**entry, "at": "2026-12-27T20:00:00"}}},
        # At the edge of the calendar, it is a year in UTC that no calendar has.
        *(
            {"tonight": {"kim": {**entry, "at": at}}}
            for at in ("0001-01-01T00:00:00+14:00", "9999-12-31T23:59:00-12:00")
        ),
        {"guests": {"0": [], "1": {}, "9" * 5000: "#1"}},
    ):
        restored.restore({**kept, "nicknames": broken})
        assert restored.nicknames.stored() == Nicknames().stored()
    guests = {"tonight": {"#4": entry}, "guests": {"2": "#4", "x": "#4", "1": "#9"}}
    restored.restore({**kept, "nicknames": {**guests, "past": ["a", 7]}})
    assert restored.nicknames.guests == {2: "#4"} and restored.nicknames.past == ["a"]
    assert called(restored)[2] == "Yours"


@pytest.mark.parametrize(
    ("saved", "kept"),
    [
        (None, {}),
        ({"words": 7}, {}),
        ({"words": "%{}"}, {}),
        ({"words": "Mine"}, {"words": "Mine", "cheek": ""}),
        ({"words": "Mine", "cheek": "later"}, {"words": "Mine", "cheek": "later"}),
        ({"words": "Mine", "fresh": True}, {"fresh": True}),
        ({"words": "x" * 99}, {"words": "x" * NICK_LENGTH, "cheek": ""}),
    ],
)
def test_what_a_profile_keeps(saved, kept):
    assert valid_nick(saved) == kept
    assert not NAME_EXCLUDED.search(kept.get("words", ""))
    profile = Profile.restored({"name": "Alex", "nick": saved, "breakfasts": -1})
    assert profile and profile.nick == kept and profile.breakfasts == 0


def test_a_board_keeps_the_newest_ones_only():
    made = tonight("Alex")
    for number in range(MOST + 5):
        made.meet_players([Seat(0, f"Guest {number}")])
    assert len(made.nicknames.tonight) == MOST
    assert "guest 0" not in made.nicknames.tonight


# -- the cards ---------------------------------------------------------------------------


async def test_a_board_that_gets_to_know_somebody_later_has_the_choice(
    hass, aioclient_mock
):
    entry = await setup_local(hass, aioclient_mock)
    other = await setup_manual(hass)
    here, there = (one.runtime_data.local for one in (entry, other))
    told, practice = there.games.practice, here.games.practice
    known(told, "Alex", "Kim", "Lea")
    seats = [Seat(0, "Alex"), Seat(1, "Kim"), Seat(2, "Lea")]
    # Whoever has none there gets none here unasked, but may want one.
    none = {"nickname": None, "fresh": False}
    assert here.offer_nicknames(seats) == [none] * 3
    (lea,) = here.offer_nicknames([Seat(0, "Somebody")])
    assert lea["nickname"] and not lea["fresh"]
    told.call_player(seats[0], seats, words="The Great One")
    told.call_player(seats[2], seats, fresh=True)
    (_, _, lea) = here.offer_nicknames(seats)
    assert lea["nickname"] and lea["fresh"]
    great = {"nickname": "The Great One", "fresh": False}
    assert here.offer_nicknames(seats) == [great, none, lea]
    # It stays once this board knows them, also when the other one is gone.
    await hass.config_entries.async_unload(other.entry_id)
    known(practice, "Alex", "Lea")
    here.offer_nicknames(seats)
    assert practice.profiles.players["alex"].nick["words"] == "The Great One"
    assert practice.profiles.players["lea"].nick == {"fresh": True}
    # Whoever chooses here goes by that, whatever another board says.
    practice.call_player(seats[1], seats, words="Mine")
    assert here.offer_nicknames(seats)[1]["nickname"] == "Mine"


async def test_a_choice_goes_before_none_when_two_boards_know_somebody(
    hass, aioclient_mock, monkeypatch
):
    here = (await setup_local(hass, aioclient_mock)).runtime_data.local
    boards = [PracticeGame(), PracticeGame()]
    for board in boards:
        known(board, "Alex")
    boards[1].call_player(ALEX, [ALEX], words="Mine")
    monkeypatch.setattr(here, "_practices_elsewhere", lambda: boards)
    assert here.offer_nicknames([ALEX]) == [{"nickname": "Mine", "fresh": False}]


async def test_somebody_new_who_wants_another_one_every_evening_has_it_everywhere(
    hass, aioclient_mock
):
    entry = await setup_local(hass, aioclient_mock)
    other = await setup_manual(hass)
    here, there = (one.runtime_data.local for one in (entry, other))
    known(there.games.practice, "Alex")
    there.games.practice.call_player(ALEX, [ALEX], fresh=True)
    (alex,) = here.offer_nicknames([ALEX])
    assert alex["nickname"] and alex["fresh"]


async def test_the_new_game_screen_asks_for_them(
    hass, aioclient_mock, hass_ws_client, hass_read_only_access_token, device_registry
):
    hass.config.language = "de"
    entry = await setup_local(hass, aioclient_mock)
    other = await setup_manual(hass)
    here, there = (one.runtime_data.local for one in (entry, other))
    known(here.games.practice, "Alex")
    known(there.games.practice, "Alex")
    device = device_registry.async_get_device_by_identifier(
        (DOMAIN, here.board_id), entry.entry_id
    )
    client = await hass_ws_client(hass)

    async def ask(by=client, players=("Alex", ""), **data) -> dict:
        await by.send_json_auto_id(
            {
                "type": "homedarts/nicknames",
                "device_id": device.id,
                "players": list(players),
                **data,
            }
        )
        return await by.receive_json()

    async def look(**data) -> list[dict]:
        return (await ask(**data))["result"]["players"]

    alex, guest = await look()
    assert alex == {"nickname": None, "fresh": False}
    assert guest["nickname"] and guest["guest"] == "#1"
    assert await look() == [alex, guest]
    german = {one for one, _ in lists("de")} | set(WORDS["de"].nonsense[NICE])
    alex, _ = await look(seat=1, roll=True)
    assert {alex["nickname"], guest["nickname"]} <= german
    # The other board knows Alex and takes the choice over, but no guest.
    told = there.games.practice
    assert told.nicks([ALEX]) == [alex]
    alex, _ = await look(seat=1, fresh=True)
    assert alex["fresh"] and told.nicks([ALEX]) == [alex]
    alex, _ = await look(seat=1, words="Meins")
    assert alex == {"nickname": "Meins", "fresh": False} == told.nicks([ALEX])[0]
    await look(seat=2, words="Deins")
    await look(players=("Kim",), seat=1, words="Nur hier")
    assert set(told.nicknames.tonight) == set()
    # The game that begins now goes by them.
    practice = here.games.practice
    here.games.start_game(501, names=["Alex", ""])
    assert called(practice) == ["Meins", "Deins"]
    # The export has it, as somebody's own.
    (row,) = profile_rows(here)
    assert row["nickname"] == "Meins" and row["nickname_every_evening"] is False
    assert "Meins" in csv_text("profiles", [row])
    for wrong in ({"seat": 3}, {"device_id": "nobody"}):
        assert (await ask(**wrong))["error"]["code"] == "not_found"
    guest = await hass_ws_client(hass, hass_read_only_access_token)
    assert (await ask(guest))["error"]["code"] == "unauthorized"


async def test_a_card_and_the_board_speak_of_the_same_guests(
    hass, aioclient_mock, hass_ws_client, device_registry
):
    """What somebody typed goes no further than was allowed then, whoever joins or leaves
    and wherever they sit, and is there again once it may be."""
    entry = await setup_local(hass, aioclient_mock)
    here = entry.runtime_data.local
    practice, settings = here.games.practice, here.games.practice.sayings.settings
    practice.nicknames.rng = random.Random(1)
    device = device_registry.async_get_device_by_identifier(
        (DOMAIN, here.board_id), entry.entry_id
    )
    client = await hass_ws_client(hass)
    steps = json.loads(SPOKEN.read_text("utf-8"))
    for step in steps:
        settings.cheek = step["board"].get("cheek", settings.cheek)
        settings.children = step["board"].get("children", settings.children)
        for name in step["board"].get("spared", ()):
            settings.spare(name, True)
        about = {"type": "homedarts/nicknames", "device_id": device.id}
        await client.send_json_auto_id({**about, **step["asks"]})
        answer = (await client.receive_json())["result"]["players"]
        if os.environ.get("NICKNAMES") == "write":
            step["answer"] = answer
        assert answer == step["answer"], step["does"]
        nicks = [nick["nickname"] for nick in answer]
        for nick, shown in zip(nicks, step["shown"], strict=True):
            assert nick if shown is True else nick == shown, step["does"]
    if os.environ.get("NICKNAMES") == "write":
        lines = [json.dumps(step, ensure_ascii=False) for step in steps]
        SPOKEN.write_text("[\n" + ",\n".join(lines) + "\n]\n", "utf-8", newline="\n")
    here.games.start_game(501, names=["", ""])
    assert called(practice) == nicks and nicks[0] == "The Rude One"


# -- the guests of the next game -----------------------------------------------------------


def lined_up(made: PracticeGame, *names: str, guests: tuple[str, ...] = ()) -> list:
    """The nicknames of a game that is being set up, and who its guests are."""
    seats = [Seat(place, name or None) for place, name in enumerate(names)]
    with made.nicknames.setting_up([seat.name for seat in seats], guests):
        made.meet_players(seats)
        return [(one["nickname"], one.get("guest")) for one in made.nicks(seats)]


def test_a_game_that_is_set_up_leaves_the_one_that_is_played_alone():
    games = games_of(501, ["", "", ""])
    made = games.practice
    first, second, third = playing = called(made)
    one, two, three = lined_up(made, "", "", "")
    assert [nick for nick, _ in (one, two, three)] == playing
    # The first one leaves, and somebody new comes, who is nobody of before.
    now = lined_up(made, "", "", "", guests=(two[1], three[1], ""))
    assert now[:2] == [two, three] and now[2][0] not in playing
    assert called(made) == playing
    # Nobody has two seats, and what no guest is called is nobody.
    twice = lined_up(made, "", "", "", guests=(two[1], two[1], "#99"))
    assert twice[0] == two and len({who for _, who in twice}) == 3
    made.call_player(Seat(1, "Kim"), [Seat(0, None), Seat(1, "Kim")], words="Mine")
    assert ("Mine", "kim") not in lined_up(made, "", guests=("kim",))
    # Another game begins, and nothing of it is left.
    games.start_game(501, names=["Alex", ""])
    assert called(made)[1] == second
    # This one begins as it was set up, and whoever sat behind them is still there.
    games.start_game(501, names=["", "", ""])
    a, b, c = called(made)
    assert third == c
    here = made.nicknames.guests
    swapped = lined_up(made, "", "", guests=(here[1], here[0]))
    assert [nick for nick, _ in swapped] == [b, a]
    lined_up(made, "Kim")
    games.start_game(501, names=["", ""])
    assert called(made) == [b, a]
    games.start_game(501, names=["", "", ""])
    assert called(made) == [b, a, c] and first
    # Whoever sat behind them comes to the front, and has no seat there any more.
    here = made.nicknames.guests
    lined_up(made, "", guests=(here[2],))
    games.start_game(501, names=[""])
    games.start_game(501, names=["", "", ""])
    now = called(made)
    assert now[:2] == [c, a] and len({*now, b}) == 4


def test_whoever_closes_the_new_game_screen_finds_the_guests_again():
    made = PracticeGame()
    made.nicknames.rng = random.Random(1)
    assert lined_up(made, "", "Alex") == lined_up(made, "", "Alex")
