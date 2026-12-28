"""The dialogues of the host with an expert: their words, and how the voice of the host
records its part of them. Where somebody pays, they come only with a tap of their own. Who
answers the host is in test_experts.py. No sentence ever reaches ElevenLabs here: its client is
a stand-in."""

import json
import re
from dataclasses import replace
from itertools import pairwise
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from custom_components.homedarts import pack_recording, voice_recorder
from custom_components.homedarts.const import LANGUAGES
from custom_components.homedarts.moods import Feeling, Mood
from custom_components.homedarts.pack_calls import (
    CALLS,
    DIALOGUES,
    Call,
    dialogue_calls,
)
from custom_components.homedarts.pack_files import (
    RECIPE,
    Mark,
    Recipe,
    Sound,
    Voice,
    checksum,
    read_recipe,
    recipe_text,
)
from custom_components.homedarts.pack_names import Names
from custom_components.homedarts.pack_recording import Part, async_calls
from custom_components.homedarts.sayings import (
    ALWAYS,
    CHEEK,
    CHEEKY,
    EVERY,
    FOLDER,
    IDS,
    NICE,
    OFF,
    OFTEN,
    RAGEBAIT,
    UNFILTERED,
    dialogue_recordings,
)
from custom_components.homedarts.sayings import DIALOGUES as TALKS
from custom_components.homedarts.voice_budget import books
from custom_components.homedarts.voice_package import UNFILTERED_CALLS
from custom_components.homedarts.voice_recorder import async_price_again

from .test_elevenlabs import ELEVEN, NAMES, allows, client  # noqa: F401
from .test_elevenlabs import PACK as CLOUD_PACK
from .test_elevenlabs import VOICE as CLOUD_VOICE
from .test_host import Party
from .test_pack_recording import SOUNDS, few  # noqa: F401
from .test_sayings import MOODS, NEVER, SWEARING
from .test_voice_recorder import (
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

SAID = {
    language: [talk for some in TALKS[language].values() for talk in some]
    for language in LANGUAGES
}
# Those with more than one answer of the expert, which test_answers.py has.
BOTH = {
    language: [talk for talk in talks if len(talk.turns) > 1]
    for language, talks in SAID.items()
}
# Where he talks with the expert, and how many letters one of the two may need there: between
# two legs nobody waits, and afterwards everybody has the time.
PLACES = {
    "host_between": 120,
    "host_match": 120,
    "host_next": 170,
    "host_bye": 170,
    "host_ceremony": 170,
}


@pytest.fixture(autouse=True)
def no_sayings():
    """Here he may say whatever he has, unlike in all other tests."""


# -- the words ------------------------------------------------------------------------------


@pytest.mark.parametrize("language", LANGUAGES)
def test_a_dialogue_is_short_and_goes_back_and_forth(language):
    entries = [
        entry
        for folder in (FOLDER, FOLDER / RAGEBAIT, FOLDER / "answers")
        for entry in json.loads((folder / f"{language}.json").read_text("utf-8"))
    ]
    assert sum("turns" in entry for entry in entries) == len(SAID[language])
    ids = [talk.id for talk in SAID[language]]
    assert len(set(ids)) == len(ids) and set(ids) < IDS and not set(ids) & {*EVERY}
    whole = [tuple(turn.say for turn in talk.turns) for talk in SAID[language]]
    assert len(set(whole)) == len(whole)
    for talk in BOTH[language]:
        place = talk.moment.removeprefix("host_")
        mean = "rage_" if talk.cheek == RAGEBAIT else ""
        assert re.fullmatch(rf"{language}_duo_{mean}{place}_\d\d", talk.id), talk
        assert talk.cheek in CHEEK and 2 <= len(talk.turns) <= 4, talk
        who = [turn.who for turn in talk.turns]
        assert set(who) == {"host", "expert"}, talk
        assert all(one != other for one, other in pairwise(who)), talk
        length = sum(len(turn.say) for turn in talk.turns)
        # Ragebait is an argument, and nobody is in a hurry to go on.
        assert length <= PLACES[talk.moment] + 20 * bool(mean), talk
        for turn in talk.turns:
            assert turn.mood in MOODS and turn.say.strip() == turn.say != "", talk
            # Recorded once, so nobody is called by a name, and no room or number.
            assert not re.search(r"[{}\d&%/()]|  ", turn.say), talk
            if language == "fr":
                assert not re.search(r"\S[;?!]| [:;?!»]|« |\w:", turn.say), talk
            if language == "es":
                assert turn.say.count("¿") == turn.say.count("?"), talk
                assert turn.say.count("¡") == turn.say.count("!"), talk


@pytest.mark.parametrize(
    ("language", "least"),
    [("de", 100), ("en", 100), ("es", 60), ("fr", 60), ("nl", 60)],
)
def test_nobody_hears_the_same_dialogues_all_the_time(language, least):
    """Most of them come where the two talk most, and the nice ones alone are plenty. The
    expert has nearly always the last word."""
    talks = BOTH[language]
    assert len(talks) >= least
    assert sum(talk.cheek == NICE for talk in talks) >= least / 2
    often = [talk for talk in talks if talk.moment in ("host_between", "host_match")]
    assert len(often) > 0.6 * len(talks)
    assert {talk.moment for talk in talks} == PLACES.keys()
    assert sum(talk.turns[-1].who == "expert" for talk in talks) > 0.9 * len(talks)


@pytest.mark.parametrize("language", LANGUAGES)
def test_a_dialogue_has_the_manners_of_the_sayings(language):
    for talk in SAID[language]:
        said = " ".join(turn.say for turn in talk.turns)
        assert not NEVER.search(said), talk
        # The two swear at each other, and only for whoever wants it.
        assert not SWEARING.search(said) or talk.cheek in (UNFILTERED, RAGEBAIT), talk


def test_nobody_says_a_dialogue_that_no_voice_has():
    """Not even a host who has nothing else to say, wherever he could."""
    party = Party(legs=2)
    party.game.evening.clear()
    settings = party.settings
    settings.often, settings.cheek = ALWAYS, UNFILTERED

    def said() -> list[str]:
        """The lines of what he says to this moment, also of those who walk on."""
        told = json.dumps([party.open(float(seed)) for seed in range(20)])
        return re.findall(r"[a-z]{2}_\w+_\d\d\b", told)

    assert said() and not [line for line in said() if "_duo_" in line]
    settings.banned |= IDS
    for _ in range(6):
        assert said() == []
        party.leg(1)
        if party.game.over:
            party.game.new_match()
    assert "_duo_" not in json.dumps(party.game.facts.told)


# -- what a voice records -------------------------------------------------------------------


@pytest.mark.parametrize("language", LANGUAGES)
def test_every_turn_is_a_sound_of_its_own(language):
    nice, bold, rough, every = (dialogue_recordings(language, cheek) for cheek in CHEEK)
    assert len(every) == sum(len(talk.turns) for talk in SAID[language])
    assert {*nice} < {*bold} < {*rough} <= {*every}
    assert {one.key for one in every} <= DIALOGUES
    assert DIALOGUES < CALLS
    # The answers come first, and then both halves of a dialogue, one after the other.
    short = ["_answer_" in one.key for one in every]
    assert short == sorted(short, reverse=True) and any(short)
    both = [one for one in nice if "_duo_" in one.key]
    assert [one.key[-2:] for one in both[:3]] == ["_1", "_2", "_3"]
    # The voice of somebody who shares it says so when they swear.
    swears = {one.key for one in every} - {one.key for one in bold}
    assert swears == {one.key for one in every} & UNFILTERED_CALLS


def test_a_referee_and_who_wants_no_sayings_have_none():
    assert dialogue_calls("de", Feeling.SOBER, cheek=NICE) == []
    assert dialogue_calls("de", Feeling.LIVELY, cheek=None) == []
    [first, *_] = dialogue_calls("de", Feeling.LIVELY, cheek=NICE)
    assert first == Call(
        "say_de_answer_weak_01_1", "Es waren immerhin drei Darts.", Mood.CALM
    )


def test_they_come_behind_everything_that_is_heard():
    names = Names.of(["Alex"], {}, Recipe(), playing=(), bots=["Emil"])
    talks = dialogue_calls("de", Feeling.LIVELY, cheek=NICE)[:4]
    calls = [Call("180", "180"), Call("say_de_bust_01", "Oh."), Call("c_120", "120")]
    order = names.around([*calls, *talks])
    assert order[-4:] == talks and [call.file for call in order[:3]] == [
        *("alex", "180", "emil"),
    ]
    assert len(order) == len(calls) + len(talks) + len(names.calls)


def ids_of(language: str, cheek: str, count: int) -> tuple[str, ...]:
    talks = [talk.id for talk in SAID[language] if talk.cheek == cheek]
    return tuple(f"say_{talk}_" for talk in talks[:count])


@pytest.fixture
def talks():
    """Two of the nice dialogues in each language and a cheeky one are enough here."""
    some = [
        key
        for language in LANGUAGES
        for key in (*ids_of(language, NICE, 2), *ids_of(language, CHEEKY, 1))
    ]

    def of_these(*args, **how):
        says = dialogue_calls(*args, **how)
        return [call for call in says if call.file.startswith(tuple(some))]

    with patch.object(pack_recording, "dialogue_calls", of_these):
        yield {
            language: [
                call.text for call in of_these(language, Feeling.LIVELY, cheek=NICE)
            ]
            for language in LANGUAGES
        }


async def pack_of(socket) -> dict:
    [listed] = (await ask(socket, "voice_packs"))["result"]["packs"]
    return listed


async def spent(hass) -> int:
    return (await books(hass).async_of(ELEVEN)).spent


async def tap(hass, socket) -> dict:
    """On the button for the dialogues, which says what they cost."""
    shown = (await pack_of(socket))["second"]["characters"]
    return await record(hass, socket, pack=CLOUD_PACK, second=shown)


def talks_in(pack) -> set[str]:
    return words(pack).keys() & DIALOGUES


async def test_a_voice_at_home_says_them_by_itself(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
    talks,
):
    """While nobody plays, so whoever taps doesn't wait for them, nor does anybody whose name
    is still to come."""
    socket, few = await hass_ws_client(hass), talks["en"]  # noqa: F811
    await record(hass, socket, voice=VOICE)
    assert talks_in(board.folder / PACK) == set()
    listed = await pack_of(socket)
    # Whoever doesn't want to wait may tap, for nothing.
    waits = {"sounds": len(few), "characters": None}
    assert (listed["missing"], listed["second"]) == (0, waits)
    engine.rendered.clear()
    audio = engine.audio

    async def then_a_game(hass, media_id):
        """Somebody new begins one with the second sound."""
        sound = await audio(hass, media_id)
        if len(engine.rendered) == 2:
            engine.module.async_get_media_source_audio = audio
            await a_game_with(board, "Kim")
        return sound

    engine.module.async_get_media_source_audio = then_a_game
    voice_recorder.keep_up(hass)
    await spoken(hass)
    assert engine.rendered[:2] == few[:2] and "Kim" in engine.rendered[2]
    assert not {*few} & {*engine.rendered[2:]}
    await board.local.async_play(0)
    await spoken(hass)
    assert engine.rendered[-len(few) + 2 :] == few[2:]
    assert len(talks_in(board.folder / PACK)) == len(few)
    # Another tap says everything else anew, and they follow in the new mood.
    engine.rendered.clear()
    await record(hass, socket, voice=VOICE, feeling="party")
    assert engine.rendered and not {*few} & {*engine.rendered}
    engine.rendered.clear()
    voice_recorder.keep_up(hass)
    await spoken(hass)
    assert [plain(text) for text in engine.rendered] == [plain(text) for text in few]
    # The action leaves them out as well: it says all it has before anything else comes.
    assert (await generate(hass))["sounds"] == SOUNDS


def plain(text: str) -> str:
    """The words of a sound without the mark of its mood."""
    return text.rstrip("!")


async def a_game_with(board, name: str) -> None:  # noqa: F811
    played(board.local, name)
    await board.local.async_play(501)


async def test_who_pays_for_them_says_yes_to_them(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    talks,
):
    """Apart from everything that is heard today, with their own number: neither a new voice
    nor what comes by itself has them."""
    socket = await hass_ws_client(hass)
    pack, few = board.folder / CLOUD_PACK, talks["de"]  # noqa: F811
    yes = allows(9_000, grows=True)
    await record(hass, socket, voice=CLOUD_VOICE, budget=yes)
    voice_recorder.keep_up(hass)
    await spoken(hass)
    assert len(client.texts) == SOUNDS + NAMES and talks_in(pack) == set()
    (pack / "draw.mp3").unlink()
    listed, before = await pack_of(socket), await spent(hass)
    assert (listed["missing"], listed["second"]["sounds"]) == (1, len(few))
    again = await async_price_again(hass, CLOUD_PACK)
    assert listed["budget"]["missing"] < 100 < listed["second"]["characters"]
    client.asked.clear()
    end = await tap(hass, socket)
    assert (end["state"], end["done"], end["total"]) == ("done", len(few), len(few))
    # With the tags of their moods, each once and nothing else.
    assert [re.sub(r"^\[\w+\] ", "", text) for text in client.texts] == few
    assert await spent(hass) - before == listed["second"]["characters"]
    # Whoever deletes the voice hears what all of it would cost again.
    more = await async_price_again(hass, CLOUD_PACK) - again
    assert more == listed["second"]["characters"]
    listed = await pack_of(socket)
    assert (listed["missing"], listed["second"]) == (1, None)
    # What else is missing comes without them, and leaves them there.
    await record(hass, socket, pack=CLOUD_PACK)
    assert len(client.texts) == len(few) + 1 and len(talks_in(pack)) == len(few)
    # Whoever wants a cheekier host is asked once more, about those alone.
    await board.local.async_set_sayings(often=OFTEN, cheek=CHEEKY)
    await spoken(hass)
    listed = await pack_of(socket)
    assert listed["missing"] == 0 and 2 <= listed["second"]["sounds"] <= 4
    # Whoever may not pay hears nothing of it, and nobody who wants no sayings.
    [told] = await voice_recorder.async_voice_packs(hass, admin=False)
    assert told["second"] is None
    await board.local.async_set_sayings(often=OFF)
    assert (await pack_of(socket))["second"] is None
    assert len(talks_in(pack)) == len(few)


@pytest.mark.parametrize("ends", ["stop", "limit"])
async def test_the_rest_of_them_waits_for_a_tap(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    talks,
    ends,
):
    """And says so, also where everything else comes by itself."""
    socket = await hass_ws_client(hass)
    yes = allows(9_000, grows=True)
    await record(hass, socket, voice=CLOUD_VOICE, budget=yes)
    client.asked.clear()
    heads = client.heads

    def first(text: str) -> dict[str, str]:
        voice_recorder.async_stop_recording(hass)
        return heads(text)

    if ends == "stop":
        client.heads = first
    else:
        opening = dialogue_recordings("de")[0]
        limit = await spent(hass) + len(f"[{opening.mood}] {opening.text}")
        await books(hass).async_allow(ELEVEN, limit=limit)
    end = await tap(hass, socket)
    assert (end["state"], len(client.texts)) == ("paused", 1)
    assert "von selbst" not in end["error"]
    client.heads = heads
    await books(hass).async_allow(ELEVEN, limit=9_000)
    voice_recorder.keep_up(hass)
    await spoken(hass)
    assert len(client.texts) == 1
    assert (await pack_of(socket))["second"]["sounds"] == len(talks["de"]) - 1
    await tap(hass, socket)
    assert len(client.texts) == len(talks["de"])
    assert (await pack_of(socket))["second"] is None


def dialogue_files(pack) -> dict[str, bytes]:
    """What is in the files of the dialogues of a pack."""
    return {path.name: path.read_bytes() for path in pack.glob("say_*_duo_*")}


async def lacks(socket) -> int:
    """How many sounds of the dialogues wait for a tap, with nothing else missing."""
    packs = (await ask(socket, "voice_packs"))["result"]["packs"]
    [listed] = [one for one in packs if one["pack"] == CLOUD_PACK]
    assert listed["missing"] == 0
    return (listed["second"] or {"sounds": 0})["sounds"]


async def test_whoever_goes_back_to_a_model_pays_nothing_again(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    talks,
):
    """A dialogue is as good in another mood, and what one model has said stays its own until
    somebody has another one say it."""
    socket, pack = await hass_ws_client(hass), board.folder / CLOUD_PACK
    turbo = {**CLOUD_VOICE, "model": "eleven_v4_turbo"}
    await record(hass, socket, voice=CLOUD_VOICE, budget=allows(50_000))
    await tap(hass, socket)
    paid = dialogue_files(pack)
    assert len(paid) == len(talks["de"]) and await lacks(socket) == 0
    # In another mood they count as said, and in no mood at all nobody asks for them.
    for feeling in ("party", "sober", "lively"):
        await record(hass, socket, voice=CLOUD_VOICE, feeling=feeling)
        assert await lacks(socket) == 0
    await record(hass, socket, voice=turbo)
    assert await lacks(socket) == len(talks["de"])
    await record(hass, socket, voice=CLOUD_VOICE)
    assert await lacks(socket) == 0
    assert dialogue_files(pack) == paid
    # Whoever has the other model say them has them in that one.
    await record(hass, socket, voice=turbo)
    client.asked.clear()
    end = await tap(hass, socket)
    assert (end["state"], len(client.texts)) == ("done", len(talks["de"]))
    assert await lacks(socket) == 0
    await record(hass, socket, voice=CLOUD_VOICE)
    assert await lacks(socket) == len(talks["de"])


async def test_whoever_goes_back_to_a_voice_pays_nothing_again(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    engine,  # noqa: F811
    talks,
):
    """An action puts another voice into the same pack, and later the one of before."""
    socket, pack = await hass_ws_client(hass), board.folder / CLOUD_PACK
    await books(hass).async_allow(ELEVEN, limit=50_000)

    async def says(voice: str) -> int:
        """How many of the dialogues are left to say once this voice speaks."""
        engine.rendered.clear()
        what = {"tts_entity": ELEVEN, "language": "de", "voice": voice}
        await generate(hass, pack=CLOUD_PACK, **what)
        assert len(engine.rendered) == SOUNDS
        return await lacks(socket)

    assert await says("b1") == len(talks["de"])
    await tap(hass, socket)
    paid = dialogue_files(pack)
    assert await lacks(socket) == 0
    assert await says("a1") == len(talks["de"])
    assert await says("b1") == 0
    assert dialogue_files(pack) == paid and len(paid) == len(talks["de"])


async def test_what_was_recorded_only_in_part_belongs_to_two_of_them(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    talks,
):
    """Somebody stops the other model after its first sound: the rest is still of the one
    before."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=CLOUD_VOICE, budget=allows(50_000))
    await tap(hass, socket)
    await record(hass, socket, voice={**CLOUD_VOICE, "model": "eleven_v4_turbo"})
    heads = client.heads

    def first(text: str) -> dict[str, str]:
        voice_recorder.async_stop_recording(hass)
        return heads(text)

    client.heads = first
    assert (await tap(hass, socket))["done"] == 1
    client.heads = heads
    assert await lacks(socket) == len(talks["de"]) - 1
    await record(hass, socket, voice=CLOUD_VOICE)
    assert await lacks(socket) == 1


async def test_a_voice_at_home_in_the_same_pack_takes_nothing_away(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    engine,  # noqa: F811
    talks,
):
    """An action records the whole pack anew with it. What somebody has paid for lies there
    all the same, for the day on which they come back to their voice, and a file of
    somebody's own stays theirs."""
    socket, pack = await hass_ws_client(hass), board.folder / CLOUD_PACK
    await record(hass, socket, voice=CLOUD_VOICE, budget=allows(50_000))
    await tap(hass, socket)
    [mine, *_] = sorted(pack.glob("say_*_duo_*"))
    mine.write_bytes(b"ID3 somebody's own")
    paid = dialogue_files(pack)
    assert (await pack_of(socket))["own"] == 1
    await generate(hass, pack=CLOUD_PACK)
    assert dialogue_files(pack) == paid
    listed = await pack_of(socket)
    waits = {"sounds": len(talks["en"]), "characters": None}
    assert (listed["missing"], listed["second"], listed["own"]) == (0, waits, 1)
    await generate(hass, pack=CLOUD_PACK, tts_entity=ELEVEN, language="de", voice="b1")
    # The action names no model, so for ElevenLabs it is another voice than before.
    assert dialogue_files(pack) == paid


async def test_nobody_pays_more_than_the_button_says(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    talks,
):
    """Another screen, or another board, may want to hear bolder ones since the page was
    drawn."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=CLOUD_VOICE, budget=allows(50_000))
    shown = (await pack_of(socket))["second"]["characters"]
    await board.local.async_set_sayings(often=OFTEN, cheek=CHEEKY)
    await spoken(hass)
    client.asked.clear()
    now = (await pack_of(socket))["second"]["characters"]
    assert now > shown
    what = {"language": "de", "pack": CLOUD_PACK}
    answer = await ask(socket, "record_voice", **what, second=shown)
    assert answer["success"] is False and not client.asked
    assert f"{now} Zeichen statt {shown}" in answer["error"]["message"]
    before = await spent(hass)
    assert (await record(hass, socket, pack=CLOUD_PACK, second=now))["state"] == "done"
    assert await spent(hass) - before == now
    # There is nothing more to pay for, whatever somebody has seen.
    assert (await record(hass, socket, pack=CLOUD_PACK, second=now))["done"] == 0


async def test_what_comes_after_the_tap_is_not_in_its_price(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    talks,
):
    """Somebody wants bolder ones while these are being recorded."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=CLOUD_VOICE, budget=allows(50_000))
    heads = client.heads

    def bolder(text: str) -> dict[str, str]:
        board.local.games.sayings.cheek = CHEEKY
        return heads(text)

    client.heads = bolder
    client.asked.clear()
    assert (await tap(hass, socket))["done"] == len(client.texts) == len(talks["de"])
    assert (await pack_of(socket))["second"]["sounds"] > 0


async def test_a_guest_goes_before_the_next_dialogue(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    talks,
):
    """Nobody hears one of them yet, and everybody hears a name."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=CLOUD_VOICE, budget=allows(50_000))
    heads = client.heads

    def comes(text: str) -> dict[str, str]:
        played(board.local, "Kim")
        board.local.async_update_listeners()
        client.heads = heads
        return heads(text)

    client.heads = comes
    client.asked.clear()
    end = await tap(hass, socket)
    assert (end["state"], end["done"]) == ("done", len(talks["de"]))
    names = [place for place, text in enumerate(client.texts) if "Kim" in text]
    whole = len(SAID["de"][0].turns)
    assert names == [*range(whole, whole + len(names))] and len(names) == NAMES // 2


@pytest.mark.parametrize("ends", [True, False])
async def test_who_reaches_the_limit_hears_until_when_a_higher_one_helps(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    talks,
    freezer,
    ends,
):
    """The next month is too late for a voice that ElevenLabs has no more by then."""
    socket = await hass_ws_client(hass)
    freezer.move_to("2026-12-20 12:00:00")
    [brian, *others] = client.entry.runtime_data.voices
    if ends:
        brian = SimpleNamespace(**vars(brian), category="premade")
        client.entry.runtime_data.voices = [brian, *others]
    yes = allows(9_000, grows=True)
    await record(hass, socket, voice=CLOUD_VOICE, budget=yes)
    await books(hass).async_allow(ELEVEN, limit=await spent(hass))
    end = await tap(hass, socket)
    assert end["state"] == "paused"
    assert ("Nächsten Monat gibt es sie nicht mehr" in end["error"]) is ends
    assert ("nächsten Monat oder mit" in end["error"]) is not ends
    # What else is missing follows by itself, but not once the voice is gone.
    (board.folder / CLOUD_PACK / "draw.mp3").unlink()
    end = await record(hass, socket, pack=CLOUD_PACK)
    assert ("Nächsten Monat gibt es sie nicht mehr" in end["error"]) is ends
    assert ("kommt nächsten Monat von selbst" in end["error"]) is not ends


async def test_an_earlier_release_leaves_them_where_they_are(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    talks,
):
    """It removes whatever it finds among the sounds of the recipe and doesn't say itself, and
    writes the recipe without what it doesn't know. Nobody pays for them again after that."""
    socket, pack = await hass_ws_client(hass), board.folder / CLOUD_PACK
    await record(hass, socket, voice=CLOUD_VOICE, budget=allows(50_000))
    await tap(hass, socket)
    kept = json.loads((pack / RECIPE).read_text("utf-8"))
    assert not kept["sounds"].keys() & DIALOGUES
    assert kept["dialogues"].keys() == talks_in(pack)
    one = kept["dialogues"]["say_de_duo_between_01_1"]
    assert one == {
        "say": "Und was sagt die Fachwelt?",
        "mood": "happy",
        "audio": one["audio"],
        "by": "elevenlabs eleven_v4 b1",
    }
    del kept["dialogues"]
    (pack / RECIPE).write_text(json.dumps(kept), "utf-8")
    (pack / "draw.mp3").unlink()
    await record(hass, socket, pack=CLOUD_PACK)
    listed = await pack_of(socket)
    # Nobody knows any more who has said them, so they count as somebody's own.
    assert (listed["second"], listed["own"]) == (None, len(talks["de"]))
    assert len(talks_in(pack)) == len(talks["de"])


def test_a_later_release_has_more_of_them():
    """Whoever goes back from it keeps those as well, with what the recipe says of them."""
    talk = Sound("Aha.", Mood.CALM, checksum(b"aha"), "elevenlabs eleven_v4 b1")
    of_later = {"180": Sound("180!"), "say_de_duo_stage_01_1": talk}
    recipe = Recipe("elevenlabs", sounds=of_later)
    kept = json.loads(recipe_text(Mark(None, None, None, recipe)))
    assert kept["sounds"].keys() == {"180"}
    assert read_recipe(kept).sounds == of_later
    # One of which nobody knows who has said it is no dialogue, nor is anything without sounds.
    del kept["dialogues"]["say_de_duo_stage_01_1"]["by"]
    assert read_recipe(kept).sounds.keys() == {"180"}
    assert read_recipe({"dialogues": {}}).sounds is None


def test_other_words_are_said_anew():
    """With the voice of now: a mark behind them alone is none."""
    recipe = Recipe("elevenlabs", model="eleven_v4")
    who = recipe.who(Voice(ELEVEN, "de", "b1"))
    known = replace(recipe, sounds={"a": Sound("So\u00a0!", Mood.SHOUT, by=who)})
    for text, by, lacking in [
        *(("So", who, False), ("so.", who, False), ("So was", who, True)),
        ("So", recipe.who(Voice(ELEVEN, "de", "a1")), True),
    ]:
        call = Call("a", text, Mood.CALM, by=by)
        assert bool(known.lacks([call], ["a"])) is lacking, text
    # A voice without a name is the one of its language.
    assert Recipe("piper").who(Voice("tts.piper", "nl")) == "piper nl"


async def test_what_somebody_may_want_one_day_is_no_dialogue(
    hass,
    board,  # noqa: F811
    client,  # noqa: F811
    talks,
):
    """They stay in any case, and an engine that somebody pays says none by itself."""
    voice = Voice(ELEVEN, "de", "b1")
    recipe = pack_recording.new_recipe(hass, voice)
    every, today, grows, second = [
        await async_calls(hass, voice, recipe, part)
        for part in (Part.EVERY, Part.TODAY, Part.GROWS, Part.SECOND)
    ]
    assert [call.text for call in second] == talks["de"]
    assert {call.by for call in second} == {"elevenlabs b1"}
    assert today == grows and {call.by for call in every} == {None}
