"""The second voice of a pack: an expert who answers the host in a dialogue. When the host
shares a line with them, which voice says their turns, what that costs and what is heard once
it is gone. No sentence ever reaches ElevenLabs here: its client is a stand-in."""

import json
from dataclasses import replace
from datetime import date, timedelta
from itertools import pairwise
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.dispatcher import async_dispatcher_send

from custom_components.homedarts import (
    experts,
    host,
    pack_files,
    pack_recording,
    voice_recorder,
)
from custom_components.homedarts.const import LANGUAGES
from custom_components.homedarts.engines import Refusal
from custom_components.homedarts.moods import Feeling
from custom_components.homedarts.pack_calls import CALLS, DIALOGUES
from custom_components.homedarts.pack_files import (
    MARK,
    RECIPE,
    Answers,
    Expert,
    Mark,
    Recipe,
    Sound,
    Voice,
    mark_text,
    read_mark,
)
from custom_components.homedarts.pack_recording import PACK_CHANGED
from custom_components.homedarts.sayings import (
    ALWAYS,
    CHEEKY,
    CHILDREN,
    HOST,
    HUSHED,
    IN_ONE_VOICE,
    KNOWN,
    NICE,
    OFF,
    OFTEN,
    SAYINGS,
    SOMETIMES,
    TALKS,
    UNFILTERED,
    Half,
    complete,
    dialogue_recordings,
)
from custom_components.homedarts.voice_budget import books, worth

from .test_elevenlabs import ELEVEN, allows, client, in_all  # noqa: F401
from .test_elevenlabs import PACK as CLOUD_PACK
from .test_elevenlabs import VOICE as CLOUD_VOICE
from .test_host import Party
from .test_pack_recording import few  # noqa: F401
from .test_paid_price import costs, forget_180, listed, paid, refused, spent, tells
from .test_voice_recorder import (
    ENGINE,
    PACK,
    VOICE,
    ask,
    board,  # noqa: F401
    commands,  # noqa: F401
    engine,  # noqa: F401
    played,
    record,
    spoken,
)
from .test_voices import generate, words

# Where the two talk, besides what comes within a leg, see test_answers.py.
PLACES = {host.BREAK, host.MATCH, host.NEXT, host.BYE, host.CEREMONY}


@pytest.fixture(autouse=True)
def no_sayings():
    """Here he has something to say, unlike in all other tests. Nobody walks on, though."""
    with patch.object(host, "walk_ons", lambda *args, **more: []):
        yield


# -- when the host shares a line --------------------------------------------------------


def table(players: int = 2, legs: int = 5, **settings) -> Party:
    """A party in a home with a voice that has every dialogue."""
    party = Party(players, legs, **settings)
    party.game.sayings.talks = TALKS.keys
    return party


def slowly(party: Party, seat: int, minutes: float = 3) -> dict | None:
    """What he says after a leg for a seat that took so long."""
    party.now += timedelta(minutes=minutes)
    party.leg(seat)
    fact = party.facts()[-1] if party.facts() else None
    return fact if fact and fact["visit"] == party.game.visit_id - 1 else None


def shared(fact: dict) -> bool:
    return any(line in TALKS for line in fact["say"].values())


def test_the_two_talk_only_where_nobody_throws():
    talks = [talk for talk in TALKS.values() if len(talk.turns) > 1]
    assert {talk.moment for talk in talks} == PLACES
    assert all("_duo_" in talk.id for talk in talks)
    assert all(moment.startswith(HOST) for moment in PLACES)


@pytest.mark.parametrize(
    ("often", "least", "most"),
    [(SOMETIMES, 0.25, 0.45), (OFTEN, 0.55, 0.75), (ALWAYS, 0.55, 0.75)],
)
def test_now_and_then_the_host_shares_his_line(often, least, most):
    """It takes the place of what he would have said, which stays beside it for a voice that
    lacks the dialogue."""
    party = table()
    party.match(1)
    party.settings.often, party.settings.cheek = often, NICE
    told = [fact for seed in range(400) if (fact := party.open(float(seed)))]
    both = [fact for fact in told if shared(fact)]
    assert least < len(both) / len(told) < most
    for fact in both:
        assert fact["moment"] == host.MATCH and fact["say"].keys() == {*LANGUAGES}
        assert {TALKS[line].cheek for line in fact["say"].values()} == {NICE}
        assert not fact["teases"] and "memory" not in fact
        alone = fact["instead"]
        assert alone["seat"] == fact["seat"] and alone["say"].keys() == {*LANGUAGES}
        assert not {*alone["say"].values()} & TALKS.keys()
    # The same chance brings the same words, whoever asks.
    seed = next(seed for seed in range(400) if (one := party.open(float(seed))))
    assert party.open(float(seed))["say"] == one["say"]


def test_without_a_voice_for_them_nothing_is_another():
    party, other = table(), table()
    other.game.sayings.talks = frozenset
    for one in (party, other):
        one.match(1)
    told = [other.open(float(seed)) for seed in range(60)]
    assert not any(shared(fact) for fact in told if fact)
    for seed, fact in enumerate(told):
        same = party.open(float(seed))
        if same and shared(same):
            assert same["instead"]["say"] == fact["say"]
        else:
            assert (same and same["say"]) == (fact and fact["say"])


def test_only_what_a_voice_has_in_full_is_said():
    party = table()
    party.match(1)
    [one] = [talk for talk in TALKS.values() if talk.id == "de_duo_match_01"]
    party.game.sayings.talks = lambda: {one.id}
    party.settings.cheek = UNFILTERED
    told = [party.open(float(seed)) for seed in range(80)]
    said = [fact["say"] for fact in told if fact and shared(fact)]
    # A screen in another language says the line that is beside it.
    assert said and all(say == {"de": one.id} for say in said)


@pytest.mark.parametrize(("often", "in_a_row"), [(SOMETIMES, False), (ALWAYS, True)])
def test_none_twice_in_an_evening_nor_two_in_a_row_for_who_wants_little(
    often, in_a_row
):
    # Whoever wants little hears fewer of them, so there it takes more legs.
    legs = 60 if in_a_row else 150
    party = table(legs=legs)
    party.settings.often, party.settings.cheek = often, UNFILTERED
    told = [fact for leg in range(legs) if (fact := slowly(party, 1 + leg % 2))]
    both = [shared(fact) for fact in told]
    assert sum(both) > 4
    assert any(one and two for one, two in pairwise(both)) is in_a_row
    said = [fact["say"]["de"] for fact in told if shared(fact) and "de" in fact["say"]]
    assert len(said) == len(set(said))


def test_what_the_evenings_before_had_comes_last():
    """Those that nobody has heard for longest come first."""
    party = table(legs=60)
    party.settings.cheek = UNFILTERED
    known = [talk for talk in TALKS if talk.startswith("de_duo_between")]
    fresh = [talk for talk in known if not TALKS[talk].when][:3]
    lately = [talk for talk in known if talk not in fresh]
    party.game.evening.nights = ({"said": lately},)
    told = [fact for leg in range(16) if (fact := slowly(party, 1 + leg % 2))]
    said = [fact["say"]["de"] for fact in told if shared(fact) and "de" in fact["say"]]
    assert {*said[:3]} == {*fresh} and len(said) > 3


def test_a_ban_holds_for_a_dialogue_as_well():
    party = table()
    party.match(1)
    party.settings.cheek = NICE
    lines = {talk.id for talk in TALKS.values() if talk.moment == host.MATCH}
    for line in lines:
        party.settings.ban(line, True)
    told = [party.open(float(seed)) for seed in range(60)]
    assert any(told) and not any(shared(fact) for fact in told if fact)


@pytest.mark.parametrize("why", ["children", "calm", "off", "spared"])
def test_the_two_talk_as_the_host_does(why):
    party = table()
    party.match(1)
    settings = party.settings
    settings.cheek = UNFILTERED
    if why == "children":
        settings.mood = CHILDREN
    elif why == "calm":
        settings.mood = HUSHED
    elif why == "off":
        settings.often = OFF
    else:
        settings.spare("Alex", True)
    told = [fact for seed in range(200) if (fact := party.open(float(seed)))]
    levels = {TALKS[fact["say"]["de"]].cheek for fact in told if shared(fact)}
    if why in ("calm", "off"):
        assert told == []
    elif why == "children":
        assert levels == {NICE}
    else:
        # Nobody swears where somebody doesn't want to hear it.
        assert UNFILTERED not in levels and NICE in levels


def test_a_bot_that_throws_next_waits_for_none():
    party = Party(1, legs=9)
    party.game.set_bot(40)
    party.game.sayings.talks = TALKS.keys
    told = {True: [], False: []}
    for start in (0, 1):
        party.game.current = start
        up = party.game.bot_up
        told[up] += [fact for seed in range(60) if (fact := party.open(float(seed)))]
    assert told[True] and not any(shared(fact) for fact in told[True])
    assert any(shared(fact) for fact in told[False])


def test_a_leg_of_less_than_a_minute_needs_no_more_than_a_line():
    for minutes, both in ((0.2, False), (3, True)):
        party = table(legs=40)
        # The first leg is as long as the match, those after it as long as they took.
        told = [slowly(party, 1 + leg % 2, minutes) for leg in range(30)]
        assert any(told) and any(shared(fact) for fact in told if fact) is both
    # After a restart nobody knows when the match began, and it is some time ago.
    party.game.legs.clear()
    party.game.match_started = None
    told = [slowly(party, 1 + leg % 2, 0.2) for leg in range(1)]
    assert party.game.legs


def test_he_says_alone_what_only_he_can():
    """The thread of the evening, and what an earlier one brought."""
    party = table()
    evening, settings = party.game.evening, party.settings
    seats = party.game.seats_taken
    stage = host.Stage(seats, party.now, {}, {})
    sayings = party.game.sayings

    def says(line: str, **more) -> bool:
        """Whether this line is ever one for both of them."""
        told = {"seat": 1, "moment": KNOWN[line].moment, "say": {"de": line}, **more}
        with patch.object(sayings, "luck", lambda visit: Seeds(visit)):
            return any(
                shared(host.with_expert(sayings, told, stage, visit, evening, settings))
                for visit in range(40)
            )

    lines = [one for some in SAYINGS["de"].values() for one in some]
    ours = [one for one in lines if one.moment in PLACES]
    plain = next(one for one in ours if not one.when)
    assert says(plain.id) and not says(plain.id, memory=["met", 2])
    for one in ours:
        if host.ALONE & {*one.when.split()}:
            assert not says(one.id), one


class Seeds:
    """The luck of a visit, which is another one each time."""

    def __init__(self, visit: int) -> None:
        self.visit = visit

    def random(self) -> int:
        return self.visit


def test_a_ceremony_has_one_of_them():
    party = table()
    evening = party.game.evening
    told = {"seat": 1, "moment": host.CEREMONY, "say": {"de": "de_host_ceremony_01"}}
    assert host._shares(told, evening, OFTEN) is True
    evening.said = {"de_duo_ceremony_01": 1, "de_host_ceremony_01": 1}
    assert host._shares(told, evening, OFTEN) is False
    # Elsewhere another line in between is enough, and those who walk on are none.
    told["moment"] = host.BYE
    assert host._shares(told, evening, SOMETIMES) is True
    walk = SAYINGS["de"][host.WALK_ON][0].id
    evening.said = {"de_duo_next_01": 1, walk: 1, "gone_with_an_update": 1}
    assert host._shares(told, evening, SOMETIMES) is False
    assert host._shares(told, evening, OFTEN) is True


def test_before_everybody_walks_on_they_talk_only_about_that():
    new = next(talk for talk in TALKS.values() if "new" in talk.when.split())
    other = next(talk for talk in TALKS.values() if not talk.when)
    alone = {"seat": 1, "teases": False, "say": {"de": "de_host_match_01"}}
    told = {**alone, "moment": host.MATCH, "instead": alone}
    both = {**told, "say": {"de": new.id, "en": other.id}}
    assert host.alone(both) == {**told, "say": {"de": new.id}}
    assert host.alone({**told, "say": {"de": other.id}}) == {
        "moment": host.MATCH,
        **alone,
    }
    plain = {"moment": host.MATCH, **alone}
    assert host.alone(plain) is plain


def test_a_dialogue_lasts_as_long_as_all_its_turns():
    talk = max(TALKS.values(), key=lambda one: len(one.say))
    letters = sum(len(turn.say) for turn in talk.turns)
    assert host.takes([talk.id]) > host.BEGINS + letters / host.LETTERS
    assert talk.say == " – ".join(turn.say for turn in talk.turns)
    told = talk.told()
    assert "say" not in told
    assert told["turns"][0] == talk.turns[0]._asdict()
    assert {"id", "moment", "cheek", "turns"} <= told.keys()


# -- what a pack keeps ------------------------------------------------------------------

WILL = Voice("tts.elevenlabs", "de", "b1")
DRY = Voice("tts.elevenlabs", "de", "new")
ASKED = Recipe("elevenlabs", "Will", model="eleven_v4")
# A dialogue whose second turn is the one of the expert.
HOSTS, ANSWER, TURN = (
    *("say_de_duo_between_12_1", "say_de_duo_between_12_2"),
    "expert_de_duo_between_12_2",
)


def pack_with(expert: Expert | None, by: str | None = None) -> Mark:
    who = ASKED.who(WILL)
    sounds = {
        "180": Sound("180!"),
        HOSTS: Sound("Und?", by=who),
        ANSWER: Sound("Nein.", by=who),
    }
    if by:
        sounds[TURN] = Sound("Nein.", by=by)
    recipe = replace(ASKED, sounds=sounds)
    return Mark(WILL, {}, "home", recipe, expert=expert)


def chosen(says: Answers = Answers.VOICE, voice: Voice | None = DRY) -> Expert:
    return Expert(says, voice, replace(ASKED, name="Trocken", until=date(2026, 12, 31)))


@pytest.mark.parametrize(
    ("expert", "by", "half", "silent"),
    [
        # Nobody has chosen: the host answers himself.
        (None, None, Half.BOTH, set()),
        (chosen(Answers.HOST), "elevenlabs eleven_v4 new", Half.BOTH, {TURN}),
        # A voice that has said nothing yet leaves him that.
        (chosen(), None, Half.HOST, set()),
        (chosen(), "elevenlabs eleven_v4 new", Half.HOST, {ANSWER}),
        # What another one has said before is nothing of this one.
        (chosen(), "elevenlabs eleven_v4 old", Half.HOST, {TURN}),
        (chosen(Answers.NOBODY), None, None, {HOSTS, ANSWER}),
        (chosen(Answers.NOBODY), "x", None, {HOSTS, ANSWER, TURN}),
    ],
)
def test_who_answers_decides_what_is_heard(expert, by, half, silent):
    mark = pack_with(expert, by)
    keys = [*(mark.recipe.sounds or {}), "alex"]
    assert (mark.half, mark.silent(keys)) == (half, silent)


def test_a_file_that_no_recording_knows_is_heard():
    """Somebody has put it there for the second voice."""
    mark = pack_with(chosen())
    assert mark.silent([HOSTS, ANSWER, TURN]) == {ANSWER}


def test_nobody_changes_the_voice_in_the_middle_of_a_dialogue():
    """The host answers himself until the second voice has all of its turns, in one dialogue as
    in the next. Where neither of the two has all of them, nobody hears it."""
    talk = "de_duo_between_01"
    asks, ours, theirs = (
        [f"{who}_{talk}_{number}" for number in numbers]
        for who, numbers in (("say", (1, 3)), ("say", (2, 4)), ("expert", (2, 4)))
    )
    mark, another = pack_with(chosen()), [HOSTS, ANSWER, TURN]
    for said, silent in (
        ([*asks, *ours, theirs[0]], {theirs[0]}),
        ([*asks, *ours, *theirs], {*ours}),
        ([*asks, ours[1], theirs[0]], {theirs[0]}),
    ):
        assert mark.silent([*said, *another]) == {*silent, ANSWER}
        whole = {talk} if len(said) > len(asks) + 2 else set()
        assert experts.playable([*said, *another], mark) == {
            "de_duo_between_12",
            *whole,
        }


def test_a_dialogue_is_whole_with_either_voice():
    talk = TALKS["de_duo_between_01"]
    turns = {f"say_{talk.id}_{number}" for number in range(1, len(talk.turns) + 1)}
    assert complete(turns) == {talk.id} and turns & IN_ONE_VOICE
    assert complete(turns - IN_ONE_VOICE) == frozenset()
    theirs = {key.replace("say_", "expert_") for key in turns & IN_ONE_VOICE}
    assert complete(turns - IN_ONE_VOICE | theirs) == {talk.id}
    # What the host says is his alone.
    assert complete({key.replace("say_", "expert_") for key in turns}) == frozenset()
    host, expert, both = (dialogue_recordings("de", half=half) for half in Half)
    assert len(host) + len(expert) == len(both)
    assert {one.key for one in host} < {one.key for one in both}
    assert {one.key for one in expert} < DIALOGUES < CALLS


@pytest.mark.parametrize("expert", [None, chosen(), chosen(Answers.HOST, None)])
def test_a_pack_keeps_who_answers(tmp_path, expert):
    mark = pack_with(expert, "elevenlabs eleven_v4 new")
    pack_files.remember(tmp_path, mark)
    kept = read_mark(tmp_path, "home")
    assert kept == mark
    # Whoever gets the recipe with the sounds learns nothing of the choice.
    assert "Trocken" not in (tmp_path / RECIPE).read_text("utf-8")


@pytest.mark.parametrize("odd", ["voice", {"says": "me"}, {"says": ["voice"]}, {}, 5])
def test_who_answers_may_be_anything_in_a_file(tmp_path, odd):
    kept = json.loads(mark_text(pack_with(None)))
    (tmp_path / MARK).write_text(json.dumps({**kept, "expert": odd}), "utf-8")
    assert read_mark(tmp_path, "home").expert is None
    # A choice whose voice got lost has none.
    lost = {"says": "voice", "engine": 5}
    (tmp_path / MARK).write_text(json.dumps({**kept, "expert": lost}), "utf-8")
    expert = read_mark(tmp_path, "home").expert
    assert expert.speaks is None and expert.who is None


# -- choosing a second voice ------------------------------------------------------------

AT_HOME = {key: VOICE[key] for key in ("engine", "language", "voice")}
EXPERT = {"engine": ENGINE, "language": "en-GB", "name": "Cori", "voice": "cori"}
GERMAN = {"engine": ENGINE, "language": "de", "name": "Thorsten", "voice": "a1"}
CLOUD_EXPERT = {**CLOUD_VOICE, "voice": "new", "name": "Trocken"}


@pytest.fixture(autouse=True)
def both(few):  # noqa: F811
    """Two of the nice dialogues in each language and a cheeky one are enough here."""
    some: set[str] = set()
    for language in LANGUAGES:
        every = [talk for talk in TALKS.values() if talk.id.startswith(language)]
        for cheek, count in ((NICE, 2), (CHEEKY, 1)):
            some |= {talk.id for talk in [t for t in every if t.cheek == cheek][:count]}
    calls = experts.dialogue_calls

    def of_these(*args, **how):
        found = calls(*args, **how)
        return [
            call
            for call in found
            if call.file.partition("_")[2].rpartition("_")[0] in some
        ]

    with (
        patch.object(pack_recording, "dialogue_calls", of_these),
        patch.object(experts, "dialogue_calls", of_these),
    ):
        yield {
            (language, half): len(
                of_these(language, Feeling.LIVELY, cheek=NICE, half=half)
            )
            for language in LANGUAGES
            for half in Half
        }


async def pack_of(socket, pack: str = PACK) -> dict:
    listed = (await ask(socket, "voice_packs"))["result"]["packs"]
    return next(one for one in listed if one["pack"] == pack)


async def choose(hass, socket, says: str, pack: str = PACK, **what) -> dict:
    """Choose who answers, without anything that comes by itself after it."""
    with patch.object(voice_recorder, "keep_up"):
        return await ask(
            socket, "second_voice", language="de", pack=pack, says=says, **what
        )


async def button(socket, pack: str = PACK) -> dict[str, int]:
    """What the button for the dialogues says of each of the two voices."""
    listed = await pack_of(socket, pack)
    halves = {"second": listed["second"], "expert": listed["expert"].get("missing")}
    return {key: (half or {}).get("characters") or 0 for key, half in halves.items()}


async def tap(hass, socket, pack: str = PACK, **more) -> dict:
    """On that button."""
    seen = await button(socket, pack)
    return await record(hass, socket, pack=pack, **seen, **more)


async def heard(socket, pack: str = PACK) -> set[str]:
    """The sounds of the dialogues that a screen gets."""
    sounds = (await ask(socket, "voice_pack", pack=pack))["result"]["sounds"]
    return sounds.keys() & DIALOGUES


def of_expert(keys: set[str]) -> set[str]:
    return {key for key in keys if key.startswith("expert_")}


async def test_a_voice_at_home_answers_by_itself(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
    both,
):
    """The host answers himself until somebody has chosen a voice. That one says its own turns
    and nothing else, while nobody plays, and from the first of them on he is heard no more in
    its place."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=VOICE)
    listed = await pack_of(socket)
    whole = both["en", Half.BOTH]
    assert listed["second"] == {"sounds": whole, "characters": None}
    assert listed["expert"] == {
        "says": None,
        "language": "en",
        "host": AT_HOME,
        "talks": 0,
        "all": 2,
        "voice": None,
    }
    voice_recorder.keep_up(hass)
    await spoken(hass)
    assert len(await heard(socket)) == whole
    assert (await pack_of(socket))["expert"]["talks"] == 2
    engine.rendered.clear()
    answer = await choose(hass, socket, "voice", voice=EXPERT)
    assert answer["success"] is True and engine.rendered == []
    listed = await pack_of(socket)
    turns = both["en", Half.EXPERT]
    assert listed["second"] is None
    assert listed["expert"] == {
        "says": "voice",
        "language": "en",
        "host": AT_HOME,
        # Those in the voice of the host are heard until this one begins.
        "talks": 2,
        "all": 2,
        "voice": {k: v for k, v in EXPERT.items() if k != "model"},
        "missing": {"sounds": turns, "characters": None},
        "sure": True,
        "budget": None,
        "refused": None,
        "until": None,
    }
    voice_recorder.keep_up(hass)
    await spoken(hass)
    assert len(engine.rendered) == turns
    assert {asked["options"].get("voice") for asked in engine.asked[-turns:]} == {
        "cori"
    }
    now = await heard(socket)
    assert len(of_expert(now)) == turns and not now & IN_ONE_VOICE
    listed = await pack_of(socket)
    assert (listed["own"], listed["missing"]) == (0, 0)
    assert (listed["expert"]["missing"], listed["expert"]["talks"]) == (None, 2)
    # Whoever goes back to one voice, or to nobody, has everything again on the way back.
    engine.rendered.clear()
    await choose(hass, socket, "host")
    assert len(await heard(socket)) == whole and not of_expert(await heard(socket))
    await choose(hass, socket, "nobody")
    assert await heard(socket) == set()
    assert (await pack_of(socket))["second"] is None
    assert (await pack_of(socket))["expert"]["talks"] == 0
    await choose(hass, socket, "voice")
    assert await heard(socket) == now
    voice_recorder.keep_up(hass)
    await spoken(hass)
    assert engine.rendered == []


async def test_who_begins_a_game_waits_for_no_dialogue(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
    both,
):
    """What comes by itself stops after a sound, and goes on later."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=VOICE)
    await choose(hass, socket, "voice", voice=EXPERT)
    folder = board.folder / PACK
    with patch.object(voice_recorder, "_goes_on", side_effect=[*[True] * 99, False]):
        await experts.async_say(hass, PACK, why=voice_recorder.Why.GROWS)
    assert len(of_expert({*words(folder)})) == both["en", Half.EXPERT]
    for path in folder.glob("expert_*"):
        path.unlink()
    done = await experts.async_say(
        hass, PACK, why=voice_recorder.Why.GROWS, go_on=lambda: False
    )
    assert done == 1 == len(of_expert({*words(folder)}))
    # Somebody plays: nothing of it at all.
    with patch.object(voice_recorder, "_goes_on", return_value=False):
        expert = read_mark(folder, await voice_recorder.async_home(hass)).expert
        await voice_recorder._keep_expert(hass, PACK, expert)
    assert len(of_expert({*words(folder)})) == 1
    voice_recorder.keep_up(hass)
    await spoken(hass)
    assert len(of_expert({*words(folder)})) == both["en", Half.EXPERT]
    # And where there is nothing to say, nothing is asked for.
    assert await experts.async_say(hass, PACK) == 0
    await choose(hass, socket, "host")
    assert await experts.async_say(hass, PACK) == 0
    assert await experts.async_say(hass, "nowhere") == 0


async def test_whoever_stops_a_voice_at_home_gets_the_rest_later(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
    both,
):
    """Without another tap, as nobody pays for it."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=VOICE)
    await choose(hass, socket, "voice", voice=EXPERT)
    what = {"language": "de", "pack": PACK, "second": 0, "expert": 0}
    with patch.object(voice_recorder, "keep_up"):
        assert (await ask(socket, "record_voice", **what))["success"] is True
        voice_recorder.async_stop_recording(hass)
        await spoken(hass)
    end = voice_recorder.recording_state(hass)
    assert end["state"] == "paused" and "von selbst" in end["error"]
    assert end["done"] < end["total"]
    voice_recorder.keep_up(hass)
    await spoken(hass)
    assert len(await heard(socket)) == both["en", Half.HOST] + both["en", Half.EXPERT]


async def test_what_somebody_says_themselves_stays_and_a_failure_costs_nothing(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
    both,
):
    """A file in the place of a turn is theirs. An engine that fails keeps what it has said, and
    goes on where it was."""
    socket, folder = await hass_ws_client(hass), board.folder / PACK
    await record(hass, socket, voice=VOICE)
    await choose(hass, socket, "voice", voice=EXPERT)
    turns = both["en", Half.EXPERT]
    engine.fail_at = len(engine.rendered)
    end = await tap(hass, socket)
    assert (end["state"], end["done"]) == ("failed", 0)
    assert "Piper is not running" in end["error"]
    # The host has said one of his turns, and the second voice the answer to it.
    engine.fail_at = len(engine.rendered) + 3
    assert (await tap(hass, socket))["state"] == "failed"
    engine.fail_at = None
    there = {key for key in words(folder) if key in DIALOGUES}
    assert len(there) == 3 and of_expert(there)
    known = read_mark(folder, await voice_recorder.async_home(hass)).recipe.sounds
    assert there <= known.keys()
    assert (await tap(hass, socket))["state"] == "done"
    assert len(of_expert({*words(folder)})) == turns
    mine = next(iter(sorted(folder.glob("expert_*"))))
    mine.write_bytes(b"ID3 what somebody says themselves")
    engine.rendered.clear()
    assert (await pack_of(socket))["expert"]["missing"] is None
    voice_recorder.keep_up(hass)
    await spoken(hass)
    assert engine.rendered == [] and mine.stem in await heard(socket)
    assert mine.read_bytes() == b"ID3 what somebody says themselves"


async def test_who_pays_sees_what_each_of_the_two_costs(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    both,
):
    """Choosing costs nothing, and the button says what both halves do."""
    socket, folder = await hass_ws_client(hass), board.folder / CLOUD_PACK
    await record(hass, socket, voice=CLOUD_VOICE, budget=allows(50_000, grows=True))
    alone = (await pack_of(socket, CLOUD_PACK))["second"]
    client.asked.clear()
    engines = (await ask(socket, "voice_engines", language="de"))["result"]["engines"]
    [eleven] = [one for one in engines if one["engine"] == ELEVEN]
    await choose(hass, socket, "voice", CLOUD_PACK, voice=CLOUD_EXPERT)
    voice_recorder.keep_up(hass)
    await spoken(hass)
    assert client.asked == []
    listed = await pack_of(socket, CLOUD_PACK)
    ours, theirs = listed["second"], listed["expert"]["missing"]
    assert theirs["sounds"] == both["de", Half.EXPERT]
    assert ours["sounds"] == both["de", Half.HOST]
    # Whoever looks for a voice sees what its turns are worth before they choose it.
    assert in_all(eleven["expert"]) == theirs["characters"]
    assert ours["characters"] + theirs["characters"] == alone["characters"]
    # Nobody pays more than that for either of them.
    what = {"language": "de", "pack": CLOUD_PACK}
    for less in ({"second": ours["characters"] - 1}, {"expert": 0}):
        shown = {"second": ours["characters"], "expert": theirs["characters"], **less}
        answer = await ask(socket, "record_voice", **what, **shown)
        assert "Zeichen statt" in answer["error"]["message"] and not client.asked
    before = await spent(hass)
    end = await tap(hass, socket, CLOUD_PACK)
    assert (end["state"], end["done"], end["total"]) == (
        *("done", ours["sounds"] + theirs["sounds"]),
        ours["sounds"] + theirs["sounds"],
    )
    assert await spent(hass) - before == ours["characters"] + theirs["characters"]
    # One dialogue after the other, so whatever is there can be heard.
    said = [asked["voice_id"] for asked in client.asked]
    turns = [turn.who for talk in list(TALKS.values())[:1] for turn in talk.turns]
    assert said[: len(turns)] == sorted(
        ["b1" if who == "host" else "new" for who in turns]
    )
    listed = await pack_of(socket, CLOUD_PACK)
    assert (listed["second"], listed["expert"]["missing"]) == (None, None)
    assert not IN_ONE_VOICE & {*words(folder)}
    assert "expert" in json.loads((folder / MARK).read_text("utf-8"))
    # A page for somebody who may not pay hears nothing of it.
    [told] = await voice_recorder.async_voice_packs(hass, admin=False)
    assert (told["second"], told["expert"]) == (None, None)
    # Whoever deletes the voice hears what all of it would cost again.
    with_both = await voice_recorder.async_price_again(hass, CLOUD_PACK)
    await choose(hass, socket, "nobody", CLOUD_PACK)
    without = await voice_recorder.async_price_again(hass, CLOUD_PACK)
    assert with_both - without == ours["characters"] + theirs["characters"]


async def test_what_is_left_waits_for_another_tap(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    both,
):
    """Also in the middle of a dialogue, and whatever is there is known."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=CLOUD_VOICE, budget=allows(50_000, grows=True))
    await choose(hass, socket, "voice", CLOUD_PACK, voice=CLOUD_EXPERT)
    client.asked.clear()
    heads = client.heads

    def stops(text: str) -> dict[str, str]:
        if client.asked[-1]["voice_id"] == "new":
            voice_recorder.async_stop_recording(hass)
        return heads(text)

    client.heads = stops
    end = await tap(hass, socket, CLOUD_PACK)
    assert end["state"] == "paused" and "von selbst" not in end["error"]
    client.heads = heads
    assert (await pack_of(socket, CLOUD_PACK))["expert"]["missing"]["sounds"] == (
        both["de", Half.EXPERT] - 1
    )
    # Neither half goes on where the limit is reached, and what has been paid for stays.
    await books(hass).async_allow(ELEVEN, limit=await spent(hass))
    assert (await tap(hass, socket, CLOUD_PACK))["state"] == "paused"
    await books(hass).async_allow(ELEVEN, limit=50_000)
    assert (await tap(hass, socket, CLOUD_PACK))["state"] == "done"
    texts = [(asked["voice_id"], asked["text"]) for asked in client.asked]
    assert len(texts) == len(set(texts))


async def test_a_host_at_home_with_an_expert_that_costs(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    engine,  # noqa: F811
    both,
):
    """Each of the two has an engine of its own, and only one of them a bill, for which
    somebody says yes with the same tap."""
    engine.voices["en"] = ["b1", "new"]
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=VOICE)
    other = {**CLOUD_EXPERT, "language": "en"}
    await choose(hass, socket, "voice", voice=other)
    listed = await pack_of(socket)
    assert listed["second"] == {"sounds": both["en", Half.HOST], "characters": None}
    theirs = listed["expert"]
    assert theirs["missing"]["characters"] > 0 and theirs["budget"]["limit"] is None
    what = {"language": "de", "pack": PACK, "second": 0}
    seen = theirs["missing"]["characters"]
    refused = await ask(socket, "record_voice", **what, expert=seen)
    assert refused["success"] is False and client.asked == []
    limit = {"language": "de", "pack": PACK, "expert": True}
    for characters, state in ((1, "paused"), (5_000, "done")):
        asked = {**limit, "budget": allows(characters)}
        assert (await ask(socket, "voice_budget", **asked))["success"] is True
        end = await tap(hass, socket)
        assert end["state"] == state and bool(client.asked) is (state == "done")
    assert len(client.asked) == both["en", Half.EXPERT]
    assert await spent(hass) == seen
    assert (await books(hass).async_of(ELEVEN)).limit == 5_000
    # Another screen has recorded them meanwhile: there is nothing more to pay.
    end = await record(hass, socket, pack=PACK, second=0, expert=seen)
    assert (end["state"], end["done"]) == ("done", 0)
    # Whoever deletes this voice loses what somebody has paid for the other one.
    assert await voice_recorder.async_price_again(hass, PACK) == seen


@pytest.mark.parametrize("each", [0.4, 1, 1.5])
async def test_the_button_says_what_is_paid_for_both_voices(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    both,
    each,
):
    """Each sentence counts for itself, in whole credits: at 0.4 for a character, the button
    has once said 84 where 87 were counted."""
    socket = await hass_ws_client(hass)
    tells(client, each)
    costs(client, each, whole=True)
    engines = (await ask(socket, "voice_engines", language="de"))["result"]["engines"]
    [turns] = [one["expert"] for one in engines if one["engine"] == ELEVEN]
    await record(hass, socket, voice=CLOUD_VOICE, budget=allows(90_000))
    await choose(hass, socket, "voice", CLOUD_PACK, voice=CLOUD_EXPERT)
    seen = await button(socket, CLOUD_PACK)
    whole = sum(worth(int(length), each) * many for length, many in turns.items())
    assert seen["expert"] == whole and seen["second"] > 0
    cost, end = await paid(hass, socket, pack=CLOUD_PACK, **seen)
    assert (cost, end["state"]) == (sum(seen.values()), "done")
    # And what all of it would cost once more.
    again = await voice_recorder.async_price_again(hass, CLOUD_PACK)
    await choose(hass, socket, "nobody", CLOUD_PACK)
    alone = await voice_recorder.async_price_again(hass, CLOUD_PACK)
    assert again - alone == sum(seen.values())


@pytest.mark.parametrize("dearer", ["both", "host", "expert", "expert alone"])
async def test_a_price_that_rises_before_the_tap_asks_again_for_both_voices(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    both,
    dearer,
):
    """At twice the price, 414 have once been counted where the button said 207. The answer
    is about the sum on the button, also where only one of the two is dearer: it has once
    said 4,152 instead of 2,076 below a button of 4,758."""
    socket = await hass_ws_client(hass)
    turbo = {"model": "eleven_v4_turbo"}
    ours = turbo if dearer == "expert" else {}
    theirs = turbo if dearer == "host" else {}
    await record(hass, socket, voice={**CLOUD_VOICE, **ours}, budget=allows(90_000))
    if dearer == "expert alone":
        # The host has said his part already, so the button is about the other one.
        await tap(hass, socket, CLOUD_PACK)
    await choose(hass, socket, "voice", CLOUD_PACK, voice={**CLOUD_EXPERT, **theirs})
    before = await button(socket, CLOUD_PACK)
    tells(client, 2)
    says = await refused(socket, client, pack=CLOUD_PACK, **before)
    after = await button(socket, CLOUD_PACK)
    rises, starts = {
        "both": (["second", "expert"], "By now"),
        "host": (["second"], "The host's part costs more by now. Together"),
        "expert": (["expert"], "The second voice's part costs more by now. Together"),
        "expert alone": (["expert"], "By now"),
    }[dearer]
    assert [key for key in before if after[key] > before[key]] == rises
    assert all(after[key] == 2 * before[key] for key in rises)
    assert (before["second"] == 0) is (dearer == "expert alone")
    then, now = sum(before.values()), sum(after.values())
    assert says.startswith(f"{starts} it would be {now} characters instead of {then}. ")
    cost, end = await paid(hass, socket, pack=CLOUD_PACK, **after)
    assert (cost, end["state"]) == (sum(after.values()), "done")


@pytest.mark.parametrize("waits", [False, True])
async def test_a_second_voice_that_turns_out_dearer_ends_at_its_price(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    both,
    waits,
):
    """What the host lacks waits as well, as both have the same bill, until somebody has paid
    the price of now to the end."""
    socket = await hass_ws_client(hass)
    allowed = allows(90_000, grows=True)
    await record(hass, socket, voice=CLOUD_VOICE, budget=allowed)
    await choose(hass, socket, "voice", CLOUD_PACK, voice=CLOUD_EXPERT)
    seen = await button(socket, CLOUD_PACK)
    # A page that is still open from before an update knows nothing of a second voice, so it
    # gets what it has shown.
    cost, end = await paid(hass, socket, pack=CLOUD_PACK, second=seen["second"])
    assert (cost, end["state"]) == (seen["second"], "done")
    assert await button(socket, CLOUD_PACK) == {**seen, "second": 0}
    cost, end = await paid(hass, socket, pack=CLOUD_PACK, second=5078)
    assert (cost, end["state"], end["done"]) == (0, "done", 0)
    costs(client, 2)
    seen = await button(socket, CLOUD_PACK)
    cost, end = await paid(hass, socket, pack=CLOUD_PACK, **seen)
    assert end["state"] == "paused" and "mehr kosten" in end["error"]
    assert cost < 2 * seen["expert"]
    assert (await pack_of(socket, CLOUD_PACK))["budget"]["dearer"] is True
    if waits:
        forget_180(hass)
    seen = await button(socket, CLOUD_PACK)
    cost, end = await paid(hass, socket, pack=CLOUD_PACK, **seen)
    assert (cost, end["state"]) == (sum(seen.values()), "done")
    # What the host has lacked since then has a button of its own.
    assert (await pack_of(socket, CLOUD_PACK))["budget"]["dearer"] is waits
    if not waits:
        forget_180(hass)
    said = len(client.asked)
    voice_recorder.keep_up(hass)
    await spoken(hass)
    assert len(client.asked) == said + (0 if waits else 1)


async def test_a_second_voice_that_nobody_lists_is_asked_for_its_price(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    engine,  # noqa: F811
    both,
):
    """One of the library may cost three times as much, and the page says so before the tap."""
    engine.voices["de"] = ["b1", "x9"]
    listed(client, "x9", 3)
    costs(client, 3)
    socket = await hass_ws_client(hass)
    await books(hass).async_allow(ELEVEN, limit=90_000)
    pack = (await record(hass, socket, voice={**GERMAN, "voice": "b1"}))["pack"]
    await choose(hass, socket, "voice", pack, voice={**CLOUD_EXPERT, "voice": "x9"})
    expert = (await pack_of(socket, pack))["expert"]
    assert expert["sure"] is True
    seen = await button(socket, pack)
    cost, end = await paid(hass, socket, pack=pack, **seen)
    assert (cost, end["state"]) == (seen["expert"], "done") and seen["second"] == 0


async def test_a_dearer_second_voice_holds_back_no_host_at_home(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    engine,  # noqa: F811
    both,
):
    """That one has no bill at all."""
    engine.voices["en"] = ["b1", "new"]
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=VOICE)
    await choose(hass, socket, "voice", voice={**CLOUD_EXPERT, "language": "en"})
    await books(hass).async_allow(ELEVEN, limit=90_000)
    seen = await button(socket)
    costs(client, 2)
    assert (await record(hass, socket, pack=PACK, **seen))["state"] == "paused"
    folder = board.folder / PACK
    assert read_mark(folder, await voice_recorder.async_home(hass)).dearer is False
    (sound,) = folder.glob("180.*")
    sound.unlink()
    voice_recorder.keep_up(hass)
    await spoken(hass)
    assert (await pack_of(socket))["missing"] == 0


@pytest.mark.parametrize(
    "why", ["grows", "never grows", "limit", "refused", "dearer", "no names"]
)
async def test_a_second_voice_at_home_waits_for_no_host(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    engine,  # noqa: F811
    both,
    why,
):
    """Nobody pays for it, so it comes by itself, whatever its host may say right now."""
    socket, pack = await hass_ws_client(hass), CLOUD_PACK
    if why == "no names":
        pack = "mine"
        await generate(hass, pack=pack, tts_entity=ENGINE, language="de", voice="b1")
    else:
        budget = allows(50_000, grows=why != "never grows")
        await record(hass, socket, voice=CLOUD_VOICE, budget=budget)
    await tap(hass, socket, pack)
    folder, home = board.folder / pack, await voice_recorder.async_home(hass)
    if why == "limit":
        await books(hass).async_allow(ELEVEN, limit=int(await spent(hass)))
    elif why == "refused":
        await books(hass).async_note(WILL, ASKED.model, Refusal.OVER)
    elif why == "dearer":
        pack_files.remember(folder, replace(read_mark(folder, home), dearer=True))
    await choose(hass, socket, "voice", pack, voice=GERMAN)
    engine.rendered.clear()
    client.asked.clear()
    voice_recorder.keep_up(hass)
    await spoken(hass)
    assert (len(engine.rendered), client.asked) == (both["de", Half.EXPERT], [])
    expert = (await pack_of(socket, pack))["expert"]
    assert (expert["missing"], expert["talks"], expert["all"]) == (None, 2, 2)
    assert not await heard(socket, pack) & IN_ONE_VOICE


async def test_a_failure_of_one_of_the_two_is_none_of_the_other(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    engine,  # noqa: F811
    both,
):
    """A second voice at home that was off has once kept ElevenLabs from the names of new
    guests for half a day."""
    socket = await hass_ws_client(hass)
    budget = allows(50_000, grows=True)
    await record(hass, socket, voice=CLOUD_VOICE, budget=budget)
    await choose(hass, socket, "voice", CLOUD_PACK, voice=GERMAN)
    engine.rendered.clear()
    engine.fail_at = 0
    voice_recorder.keep_up(hass)
    await spoken(hass)
    assert engine.rendered == [] and not hass.data[voice_recorder.FAILED]
    played(board.local, "Mia")
    voice_recorder.keep_up(hass)
    await spoken(hass)
    assert any("Mia" in asked["text"] for asked in client.asked)
    # And the other way round.
    engine.fail_at = None
    broken = patch.object(
        voice_recorder,
        "async_complete_voice_pack",
        side_effect=HomeAssistantError("ElevenLabs is away"),
    )
    with broken:
        voice_recorder.keep_up(hass)
        await spoken(hass)
    assert hass.data[voice_recorder.FAILED].keys() == {ELEVEN}
    assert len(engine.rendered) == both["de", Half.EXPERT]


async def test_whoever_chooses_a_second_voice_hears_no_dialogue_less(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    both,
):
    """Its limit ends it in the middle of a dialogue: the host answers himself in that one as
    before, and the second voice in the one that it has said in full. All of 64 have once been
    there, and 16 after such a tap."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=CLOUD_VOICE, budget=allows(50_000))
    await tap(hass, socket, CLOUD_PACK)
    await choose(hass, socket, "voice", CLOUD_PACK, voice=CLOUD_EXPERT)
    seen = await button(socket, CLOUD_PACK)
    limit = int(await spent(hass)) + seen["expert"] - 1
    await books(hass).async_allow(ELEVEN, limit=limit)
    assert (await tap(hass, socket, CLOUD_PACK))["state"] == "paused"
    expert = (await pack_of(socket, CLOUD_PACK))["expert"]
    assert expert["missing"]["sounds"] == 1
    assert expert["talks"] == expert["all"] == 2
    answers = {key: key.partition("_")[2] for key in await heard(socket, CLOUD_PACK)}
    ours, theirs = (
        {turn.rpartition("_")[0] for key, turn in answers.items() if key in which}
        for which in (IN_ONE_VOICE, of_expert({*answers}))
    )
    assert len(ours) == len(theirs) == 1 and ours != theirs


async def test_bolder_dialogues_from_before_are_heard_again(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
    both,
):
    """The host has said the cheeky ones as well, and the board wants nice ones while the
    second voice speaks. Whoever wants the others again has them at once."""
    socket, settings = await hass_ws_client(hass), board.local.games.sayings
    settings.cheek = CHEEKY
    await record(hass, socket, voice=VOICE)
    await tap(hass, socket)
    settings.cheek = NICE
    await choose(hass, socket, "voice", voice=EXPERT)
    voice_recorder.keep_up(hass)
    await spoken(hass)
    expert = (await pack_of(socket))["expert"]
    assert (expert["talks"], expert["all"], expert["missing"]) == (2, 2, None)
    settings.cheek = CHEEKY
    expert = (await pack_of(socket))["expert"]
    assert (expert["talks"], expert["all"]) == (3, 3) and expert["missing"]["sounds"]
    assert await heard(socket) & IN_ONE_VOICE


async def test_a_referee_needs_no_second_voice(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
    both,
):
    """Somebody has chosen one for the pack, and records it as a referee then."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=VOICE)
    await choose(hass, socket, "voice", voice=EXPERT)
    await record(hass, socket, voice=VOICE, feeling="sober")
    voice_recorder.keep_up(hass)
    await spoken(hass)
    assert not of_expert({*words(board.folder / PACK)})


async def test_nobody_pays_twice_for_the_same_expert(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    both,
):
    """Somebody has another host later: the expert comes along, from the pack where they are
    the second voice, or from one where they are the host."""
    socket = await hass_ws_client(hass)
    await books(hass).async_allow(ELEVEN, limit=90_000)
    await record(hass, socket, voice=CLOUD_VOICE)
    await choose(hass, socket, "voice", CLOUD_PACK, voice=CLOUD_EXPERT)
    await tap(hass, socket, CLOUD_PACK)
    engine_voices = client.entry.runtime_data.voices
    client.entry.runtime_data.voices = [
        *engine_voices,
        SimpleNamespace(voice_id="own", name="Own", description="", labels=None),
    ]
    own = {**CLOUD_VOICE, "voice": "own", "name": "Own"}
    await record(hass, socket, voice=own)
    paid = await spent(hass)
    await choose(hass, socket, "voice", "Own de", voice=CLOUD_EXPERT)
    listed = await pack_of(socket, "Own de")
    assert listed["expert"]["missing"] is None and await spent(hass) == paid
    first, second = board.folder / CLOUD_PACK, board.folder / "Own de"
    turns = sorted(path.name for path in first.glob("expert_*"))
    assert len(turns) == both["de", Half.EXPERT]
    for name in turns:
        assert (second / name).read_bytes() == (first / name).read_bytes()
    # The host of one pack answers in the other: what he says there for both of them is
    # enough, but not a file that somebody has put in its place.
    await tap(hass, socket, "Own de")
    await choose(hass, socket, "host", "Own de")
    await tap(hass, socket, "Own de")
    paid = await spent(hass)
    spoilt = next(iter(sorted(second.glob("say_*_duo_*_2.mp3"))))
    spoilt.write_bytes(b"ID3 somebody's own words, which are longer")
    await choose(hass, socket, "voice", CLOUD_PACK, voice=own)
    listed = await pack_of(socket, CLOUD_PACK)
    assert listed["expert"]["missing"]["sounds"] == 1 and await spent(hass) == paid


async def test_what_cannot_answer_is_refused(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=VOICE)
    folder = board.folder / PACK

    async def refused(says: str, pack: str = PACK, **what) -> str:
        answer = await choose(hass, socket, says, pack, **what)
        assert answer["success"] is False
        return answer["error"]["translation_key"]

    assert await refused("voice") == "voice_second_none"
    limit = {"language": "de", "pack": PACK, "expert": True, "budget": allows(5_000)}
    for says in ("host", "nobody"):
        answer = await ask(socket, "voice_budget", **limit)
        assert answer["error"]["message"].startswith("Für diese Stimme hat")
        await choose(hass, socket, says)
    german = {**CLOUD_EXPERT, "language": "de"}
    assert await refused("voice", voice=german) == "voice_second_language"
    away = {**EXPERT, "engine": "tts.away"}
    assert await refused("voice", voice=away) == "voice_pack_engine_missing"
    assert await refused("host", "nowhere") == "voice_pack_recorded"
    mine = board.folder / "mine"
    mine.mkdir()
    (mine / "180.mp3").write_bytes(b"ID3 180")
    assert await refused("host", "mine") == "voice_pack_recorded"
    assert (await pack_of(socket, "mine"))["expert"] is None
    # The host is no other voice: he answers himself, a bit deeper.
    assert (await choose(hass, socket, "voice", voice=VOICE))["success"] is True
    expert = read_mark(folder, await voice_recorder.async_home(hass)).expert
    assert (expert.says, expert.voice) == (Answers.HOST, None)
    # A referee talks with nobody.
    await record(hass, socket, voice=VOICE, feeling="sober")
    assert (await pack_of(socket))["expert"] is None


async def test_while_the_sayings_are_off_there_are_none_to_hear(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
    both,
):
    """Whoever switches them on again later finds the second voice as before."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=VOICE)
    await choose(hass, socket, "voice", voice=EXPERT)
    [entry] = hass.config_entries.async_loaded_entries("homedarts")
    settings = entry.runtime_data.local.games.sayings
    with patch.object(settings, "often", OFF):
        expert = (await pack_of(socket))["expert"]
        assert (expert["all"], expert["talks"], expert["missing"]) == (0, 0, None)
        assert (expert["says"], expert["voice"]["voice"]) == ("voice", EXPERT["voice"])
    assert (await pack_of(socket))["expert"]["all"] == 2


@pytest.mark.expected_errors
async def test_only_an_administrator_chooses(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    hass_read_only_access_token,
):
    socket = await hass_ws_client(hass, hass_read_only_access_token)
    answer = await choose(hass, socket, "host")
    assert answer["error"]["code"] == "unauthorized"


async def test_a_voice_that_goes_is_heard_on(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    both,
    freezer,
):
    """ElevenLabs switches it off at the end of the year. What it has said stays, the page says
    until when more can be recorded, and nothing is asked of it afterwards."""
    socket = await hass_ws_client(hass)
    freezer.move_to("2026-12-28 12:00:00")
    await record(hass, socket, voice=CLOUD_VOICE, budget=allows(50_000))
    await choose(hass, socket, "voice", CLOUD_PACK, voice=CLOUD_EXPERT)
    assert (await pack_of(socket, CLOUD_PACK))["expert"]["until"] is None
    brian, new = client.entry.runtime_data.voices
    new = SimpleNamespace(**vars(new), category="premade")
    client.entry.runtime_data.voices = [brian, new]
    voice_recorder.keep_up(hass)
    await spoken(hass)
    folder = board.folder / CLOUD_PACK
    home = await voice_recorder.async_home(hass)
    assert read_mark(folder, home).expert.recipe.until == date(2026, 12, 31)
    listed = await pack_of(socket, CLOUD_PACK)
    assert listed["expert"]["until"] == "2026-12-31"
    await tap(hass, socket, CLOUD_PACK)
    there = await heard(socket, CLOUD_PACK)
    assert len(of_expert(there)) == both["de", Half.EXPERT]
    client.entry.runtime_data.voices = [brian]
    client.asked.clear()
    freezer.move_to("2027-01-02 12:00:00")
    hass.states.async_set(ELEVEN, "unknown", {"friendly_name": "ElevenLabs TTS"})
    voice_recorder.keep_up(hass)
    await spoken(hass)
    [listed] = await voice_recorder.async_voice_packs(hass)
    listed = listed["expert"]
    assert listed["refused"] == "over" and listed["talks"] == 2
    assert client.asked == []


def device(hass, board) -> str:  # noqa: F811
    """The device of the board."""
    [found] = dr.async_entries_for_config_entry(
        dr.async_get(hass), board.entry.entry_id
    )
    return found.id


async def test_a_tap_asks_a_refused_voice_once_more(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    both,
):
    """ElevenLabs gives a voice back with another plan, and only a tap finds that out."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=CLOUD_VOICE, budget=allows(50_000))
    await choose(hass, socket, "voice", CLOUD_PACK, voice=CLOUD_EXPERT)
    await books(hass).async_note(DRY, ASKED.model, Refusal.DENIED)
    assert (await pack_of(socket, CLOUD_PACK))["expert"]["refused"] == "denied"
    client.asked.clear()
    assert (await tap(hass, socket, CLOUD_PACK))["state"] == "done"
    assert [client.asked[0][key] for key in ("text", "voice_id")] == ["1", "new"]
    assert (await pack_of(socket, CLOUD_PACK))["expert"]["refused"] is None


async def test_the_last_day_of_a_voice_that_was_exchanged_meanwhile_is_none_of_the_new_one(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    socket, folder = await hass_ws_client(hass), board.folder / CLOUD_PACK
    await record(hass, socket, voice=CLOUD_VOICE, budget=allows(50_000))
    await choose(hass, socket, "voice", CLOUD_PACK, voice=CLOUD_EXPERT)
    home = await voice_recorder.async_home(hass)
    before = read_mark(folder, home)
    old = replace(before.expert, voice=replace(DRY, voice="old"))
    with patch.object(experts, "last_day", return_value=date(2026, 12, 31)):
        await experts.async_remember_expert(hass, CLOUD_PACK, old)
        assert read_mark(folder, home) == before
        # One without a voice has no day.
        await experts.async_remember_expert(hass, CLOUD_PACK, Expert(Answers.HOST))
        await experts.async_remember_expert(hass, CLOUD_PACK, None)
        assert read_mark(folder, home) == before
        await experts.async_remember_expert(hass, CLOUD_PACK, before.expert)
    assert read_mark(folder, home).expert.recipe.until == date(2026, 12, 31)


async def test_other_packs_and_a_deleted_one_change_what_the_host_shares(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
    both,
):
    """The host shares a line only where a voice of the home can say its half: from the start
    on, and once a pack comes or goes."""
    talks = board.local.games.practice.sayings.talks
    assert talks() == frozenset()
    socket = await hass_ws_client(hass)
    page = {"device_id": device(hass, board), "language": "en"}
    told = (await ask(socket, "sayings", **page))["result"]
    assert told["talks"] is False
    every = [talk for talk in TALKS.values() if talk.id.startswith("en_")]
    assert [talk["id"] for talk in told["dialogues"]] == [talk.id for talk in every]
    board.local.games.sayings.mood = CHILDREN
    told = (await ask(socket, "sayings", **page))["result"]
    assert {talk["cheek"] for talk in told["dialogues"]} == {NICE}
    board.local.games.sayings.mood = None
    await record(hass, socket, voice=VOICE)
    voice_recorder.keep_up(hass)
    await spoken(hass)
    assert len(talks()) == 2
    assert (await ask(socket, "sayings", **page))["result"]["talks"] is True
    # Somebody moves the folder away by hand, and opens the settings.
    (board.folder / PACK).rename(board.folder.parent / "elsewhere")
    await ask(socket, "voice_packs")
    assert talks() == frozenset()
    (board.folder.parent / "elsewhere").rename(board.folder / PACK)
    async_dispatcher_send(hass, PACK_CHANGED, PACK)
    async_dispatcher_send(hass, PACK_CHANGED, PACK)
    await spoken(hass)
    assert len(talks()) == 2
    # In its voice, somebody hears the host: the board knows what it has. A pack that nobody
    # knows and the browser say everything.
    [entry] = hass.config_entries.async_loaded_entries("homedarts")
    sayings = board.local.games.practice.sayings
    assert list(sayings.voices()) == []
    with patch.object(
        experts, "packs_heard", return_value={PACK, "", "gone"}
    ) as packs_heard:
        told = sayings.voices()
        packs_heard.assert_called_once_with(hass, entry.entry_id)
    assert told[:1] == [None] and told.count(None) == 2
    [voice] = filter(None, told)
    assert voice.languages == {"en"} and "say_en_duo_between_01_1" in voice.sounds
    with patch.object(experts, "voice_folder", return_value=None):
        await experts.async_look(hass)
    assert talks() == frozenset()
