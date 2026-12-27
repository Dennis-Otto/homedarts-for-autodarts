"""The names of the players in a voice pack, each in the tones that its voice has."""

import json
from dataclasses import replace
from unittest.mock import ANY, patch

import pytest

from custom_components.homedarts import pack_names, voice_recorder
from custom_components.homedarts.moods import Feeling, Mood, Way
from custom_components.homedarts.pack_calls import Call
from custom_components.homedarts.pack_files import (
    BEFORE,
    MARK,
    RECIPE,
    UNSAID,
    Mark,
    Recipe,
    Sound,
    whose,
)
from custom_components.homedarts.pack_names import (
    PLAIN,
    TONES,
    Names,
    is_of,
    old_tones,
    tones_of,
)
from custom_components.homedarts.voice_budget import books

from .test_elevenlabs import PACK, VOICE, allows, client, seconds  # noqa: F401
from .test_pack_recording import few  # noqa: F401
from .test_voice_names import keep
from .test_voice_recorder import (
    ENGINE,
    MOODY,
    ask,
    board,  # noqa: F401
    commands,  # noqa: F401
    engine,  # noqa: F401
    names_of,
    played,
    record,
    spoken,
)
from .test_voices import MP3, generate, recorded

# The tones of a name in a voice that plays every mood.
SUFFIXES = {
    "",
    "_calm_on",
    "_warm_on",
    "_loud_end",
    "_calm_end",
    "_whisper_on",
    "_loud_on",
}


def way(tag: str = "") -> Way:
    return Way(tag=tag)


def names(recipe: Recipe, *players: str) -> dict[str, str]:
    """What an engine says for these names, by the file of each."""
    calls = Names.of(players, {}, recipe).calls
    return {call.file: call.text for call in calls}


def test_a_voice_says_a_name_once_for_each_tone_that_it_tells_apart():
    assert {tone.suffix for tone in TONES} == SUFFIXES
    # Without moods, it says a name once, as it always did.
    assert names(Recipe(), "Alex") == {"alex": "Alex"}
    acts = Recipe(
        feeling=Feeling.LIVELY, ways={mood: way(f"[{mood}]") for mood in Mood}
    )
    assert names(acts, "Alex") == {
        "alex": "Alex",
        "alex_calm_on": "Alex,",
        "alex_warm_on": "Alex,",
        "alex_loud_end": "Alex!",
        "alex_calm_end": "Alex.",
        "alex_whisper_on": "Alex,",
        "alex_loud_on": "Alex,",
    }
    # One that is only cheerful or not says calm and whispered names in the same way.
    two = Recipe(
        feeling=Feeling.LIVELY, ways={Mood.HAPPY: way("[h]"), Mood.EXCITED: way("[h]")}
    )
    found = {tone.suffix for tone in tones_of(two)}
    assert found == {"", "_calm_on", "_warm_on", "_calm_end"}
    # Every tone but the plain one has a mark, by which old_tones knows it.
    assert all(tone.mark for tone in TONES[1:]) and not PLAIN.mark
    # A mark of the name itself makes room for that of its tone, and nothing but marks stays.
    assert TONES[2].words("Mr. T.") == "Mr. T,"
    assert TONES[1].words("Why?") == "Why!"
    assert TONES[2].words("?!") == "?!,"


def test_the_sounds_of_a_name_are_told_from_other_names():
    acts = Recipe(ways={mood: way(mood) for mood in Mood})
    odd = Names.of(["Alex", "Alex_calm_on", "J. R."], {}, acts)
    # Somebody is called like a tone of Alex, whose plain name comes first.
    assert odd.says["alex_calm_on"].text == "Alex_calm_on"
    assert odd.owners["alex_calm_on"] == "alex_calm_on"
    assert {key for key in odd.says if odd.owners[key] == "alex"} == {
        f"alex{suffix}" for suffix in SUFFIXES - {"_calm_on"}
    }
    # What can't be the name of a file has another one, in each tone.
    file = odd.files["j. r."]
    assert odd.files["j. r._loud_end"] == f"{file}_loud_end"
    assert whose("j. r._loud_end") == "j. r." and whose("alex_calm") == "alex_calm"
    assert is_of("alex_warm_on", {"alex"}) and is_of("alex", {"alex"})
    assert not is_of("alex_warm_on", {"al"})
    assert len(odd.first.says) == 3


def test_whoever_plays_has_every_tone_before_the_others_have_a_second_one():
    """And each of the others all of them at once, in the order in which they are told."""
    two = Recipe(feeling=Feeling.LIVELY, ways={Mood.EXCITED: way("[e]")})
    assert [tone.suffix for tone in tones_of(two)] == [
        "",
        "_loud_end",
        "_warm_on",
        "_loud_on",
    ]
    said = Names.of(
        ["Kim", "Sam", "Alex", "Robin", "kim"], {}, two, playing={"sam", "alex"}
    )
    first = ["kim", "sam", "alex", "robin"]
    others = [
        *(
            f"{name}{tone}"
            for tone in ("_loud_end", "_warm_on", "_loud_on")
            for name in ("sam", "alex")
        ),
        *(
            f"{name}{tone}"
            for name in ("kim", "robin")
            for tone in ("_loud_end", "_warm_on", "_loud_on")
        ),
    ]
    assert list(said.says) == [*first, *others]
    assert said.says["kim"].text == "Kim"
    calls = [Call("180", "180"), Call("60", "60")]
    order = [call.file for call in said.around(calls)]
    assert order == [*first, "180", "60", *others]


@pytest.mark.freeze_time("2026-12-12 20:00:00+00:00")
async def test_a_small_limit_reaches_the_scores_before_the_last_tone_of_a_guest(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """However many have played here once: whoever plays now has their tones first, and then
    whoever was there last."""
    page = await hass_ws_client(hass)
    guests = ["Kim", "Robin", "Toni", "Charlie", "Sascha", "Noah"]
    for name in guests:
        played(board.local, name)
    await board.local.async_start_game(501, names=["Robin"])
    profiles = board.local.games.practice.profiles
    profiles.players["toni"].last_played = "2026-12-12T21:00:00+00:00"
    names, stay = voice_recorder.players(hass)
    assert names[:2] == ["Robin", "Toni"] and set(guests) <= set(stay)
    pack = board.folder / PACK
    told, limit = {}, 250
    while told.get("state") != "done":
        told = await record(hass, page, voice=VOICE, budget=allows(limit))
        there = {path.stem for path in pack.glob("*.mp3")}
        tones = {name for name in there if whose(name) != name}
        # No tone while a score is missing, and none of Toni while one of Robin is.
        assert not tones or {"180", "180+2", "60", "gameshot", "draw"} <= there
        assert {whose(name) for name in tones} <= {"robin"} or {
            f"robin{suffix}" for suffix in SUFFIXES
        } <= there
        assert {whose(name) for name in tones} <= {"robin", "toni"} or {
            f"toni{suffix}" for suffix in SUFFIXES
        } <= there
        limit += 40
    assert len(names_of(pack)) == len(TONES) * (len(guests) + 2)
    assert len(client.texts) == len(there)


@pytest.mark.parametrize("own", [None, "alex", "j. r."])
@pytest.mark.freeze_time("2026-12-12 20:00:00+00:00")
async def test_a_voice_that_is_plain_now_has_no_loud_name_any_more(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    own,
):
    """Neither while the names wait for their turn, nor in the folder afterwards. What
    somebody has spoken in such a tone stays, and is heard."""
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(20_000))
    pack = board.folder / PACK

    async def heard() -> set[str]:
        sounds = (await ask(page, "voice_pack", pack=PACK))["result"]["sounds"]
        return {key for key in sounds if key.startswith(("alex", "j. r."))}

    assert len(await heard()) == 2 * len(TONES)
    file = names_of(pack).get(f"{own}_loud_end")
    if own:
        recorded(pack, f"{file}.mp3")
    mine = {f"{own}_loud_end"} if own else set()
    # The limit ends it after the first name.
    limit = len("".join(client.texts)) + 5
    await record(hass, page, voice=VOICE, feeling="sober", budget=allows(limit))
    assert await heard() == {"alex", "j. r.", *mine}
    client.asked.clear()
    await record(hass, page, voice=VOICE, feeling="sober", budget=allows(20_000))
    for _ in range(2):
        assert await heard() == {"alex", "j. r.", *mine}
        # Only the mark knows whose name is in a file that is called otherwise.
        assert names_of(pack).keys() == {"alex", "j. r.", *(mine - {"alex_loud_end"})}
        tones = {path.stem for path in pack.iterdir() if "_loud_" in path.stem}
        assert tones == ({file} if own else set())
        assert "Alex" not in client.texts
        client.asked.clear()
        await record(hass, page, pack=PACK)
        assert client.asked == []
    # Nor does it go once the voice has that tone again.
    await record(hass, page, voice=VOICE, budget=allows(20_000))
    [told] = (await ask(page, "voice_packs"))["result"]["packs"]
    assert (told["missing"], told["own"]) == (0, 1 if own else 0)
    if own:
        assert (pack / f"{file}.mp3").read_bytes() == MP3 + f"{file}.mp3".encode()


@pytest.mark.parametrize("room", [0, 5, 60])
@pytest.mark.freeze_time("2026-12-12 20:00:00+00:00")
async def test_a_voice_is_plain_also_after_another_feeling_that_broke_off(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    room,
):
    """What was to be said anew keeps the mark of its tone, so nobody takes a loud name
    for a plain one."""
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(20_000))
    limit = len("".join(client.texts)) + room
    await record(hass, page, voice=VOICE, feeling="party", budget=allows(limit))
    await record(hass, page, voice=VOICE, feeling="sober", budget=allows(20_000))
    sounds = (await ask(page, "voice_pack", pack=PACK))["result"]["sounds"]
    assert {key for key in sounds if key.startswith("alex")} == {"alex"}
    pack = board.folder / PACK
    assert [path.name for path in pack.glob("alex*")] == ["alex.mp3"]
    assert (pack / "alex.mp3").read_bytes().endswith(b"Alex")
    assert names_of(pack).keys() == {"alex", "j. r."}


@pytest.mark.freeze_time("2026-12-12 20:00:00+00:00")
async def test_a_sound_that_nobody_is_sure_of_is_put_aside(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """Somebody has put their own there between two recordings, the first of which has broken
    off: it looks like one of those in the old mood."""
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(20_000))
    limit = len("".join(client.texts)) + 5
    await record(hass, page, voice=VOICE, feeling="party", budget=allows(limit))
    pack = board.folder / PACK
    recorded(pack, "alex_loud_end.mp3")
    await record(hass, page, voice=VOICE, feeling="sober", budget=allows(20_000))
    assert [path.name for path in pack.glob("alex*")] == ["alex.mp3"]
    mine = (pack / BEFORE / "alex_loud_end.mp3").read_bytes()
    assert mine == MP3 + b"alex_loud_end.mp3"


@pytest.mark.freeze_time("2026-12-12 20:00:00+00:00")
async def test_what_somebody_adds_after_a_recording_broke_off_stays(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """What the limit had no room for, somebody has brought themselves: a call, and the name of
    a player in a file that is called otherwise, both in the format of the engine."""
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(5))
    assert client.texts == ["Alex"]
    pack = board.folder / PACK
    [before] = (await ask(page, "voice_packs"))["result"]["packs"]
    mine = [pack / f"{file}.mp3" for file in ("180", names_of(pack)["j. r."])]
    for path in mine:
        recorded(pack, path.name)
    kept = [path.read_bytes() for path in mine]
    [told] = (await ask(page, "voice_packs"))["result"]["packs"]
    # Whose name somebody has said gets no tone of the engine beside it.
    assert (told["own"], before["missing"] - told["missing"]) == (2, 1 + len(TONES))
    client.asked.clear()
    for how in ({"voice": VOICE}, {"pack": PACK}, {"voice": VOICE, "feeling": "party"}):
        await record(hass, page, **how, budget=allows(20_000))
        assert [path.read_bytes() for path in mine] == kept
    assert not (pack / BEFORE).exists()
    assert not [text for text in client.texts if "J. R" in text]
    [told] = (await ask(page, "voice_packs"))["result"]["packs"]
    assert (told["own"], told["missing"]) == (2, 0)
    sounds = (await ask(page, "voice_pack", pack=PACK))["result"]["sounds"]
    assert {key for key in sounds if key.startswith("j. r.")} == {"j. r."}


@pytest.mark.freeze_time("2026-12-12 20:00:00+00:00")
async def test_what_somebody_adds_during_a_recording_is_put_aside(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """Its turn comes a moment later, and nobody looks for it then."""
    page, pack = await hass_ws_client(hass), board.folder / PACK
    say = client.convert

    async def meanwhile(voice_id, **how):
        if not client.asked:
            recorded(pack, "180.mp3")
        async for part in say(voice_id, **how):
            yield part

    client.text_to_speech.convert = meanwhile
    await record(hass, page, voice=VOICE, budget=allows(20_000))
    [mine] = (pack / BEFORE).iterdir()
    assert (mine.name, mine.read_bytes()) == ("180.mp3", MP3 + b"180.mp3")
    assert (pack / "180.mp3").read_bytes() != mine.read_bytes()


@pytest.mark.parametrize("ends", ["another guest", "limit", "names off"])
@pytest.mark.freeze_time("2026-12-12 20:00:00+00:00")
async def test_the_tones_of_a_new_guest_go_on_without_a_tap(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    ends,
):
    """Whatever has stopped them after the plain name: they are part of a new name, which
    somebody has said yes to, and a voice that doesn't grow would never get them."""
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(20_000))
    spent, heads = len("".join(client.texts)), client.heads
    client.asked.clear()

    async def allow(**what) -> None:
        await books(hass).async_allow(VOICE["engine"], **what)
        voice_recorder.keep_up(hass)

    def comes(text: str) -> dict[str, str]:
        if len(client.asked) == 3 and ends == "another guest":
            played(board.local, "Lee")
            voice_recorder.keep_up(hass)
        return heads(text)

    client.heads = comes
    if ends != "another guest":
        await allow(limit=spent + 45)
    played(board.local, "Kim")
    await board.local.async_set_daily_goal(300)
    await spoken(hass)
    if ends != "another guest":
        assert 1 < len(client.asked) < len(TONES)
        begun = json.loads((board.folder / PACK / MARK).read_text("utf-8"))["begun"]
        assert len(begun) == len(TONES) - len(client.asked)
        await allow(limit=20_000, names=ends == "limit", grows=False)
        await spoken(hass)
    if ends == "names off":
        # Only a voice that may grow says them then.
        assert len(client.asked) < len(TONES)
        await allow(grows=True)
        await spoken(hass)
    guests = ["Kim", "Lee"] if ends == "another guest" else ["Kim"]
    for guest in guests:
        assert sum(guest in text for text in client.texts) == len(TONES)
    assert len(client.asked) == len(guests) * len(TONES)
    assert "begun" not in (board.folder / PACK / MARK).read_text("utf-8")


@pytest.mark.freeze_time("2026-12-12 20:00:00+00:00")
async def test_tones_that_a_tap_was_to_bring_wait_for_the_next_one(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """As the settings say then. Those that have begun by themselves are part of it."""
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(20_000))
    path, pay = board.folder / PACK / MARK, books(hass).async_allow
    spent = len("".join(client.texts))
    await pay(VOICE["engine"], limit=spent + 45)
    played(board.local, "Kim")
    await board.local.async_set_daily_goal(300)
    await spoken(hass)
    assert "begun" in path.read_text("utf-8")
    asked = len(client.asked)
    assert (await record(hass, page, pack=PACK))["state"] == "paused"
    await pay(VOICE["engine"], limit=20_000)
    await voice_recorder.async_keep_packs(hass)
    assert len(client.asked) == asked and "begun" not in path.read_text("utf-8")
    await record(hass, page, pack=PACK)
    assert sum("Kim" in text for text in client.texts) == len(TONES)


@pytest.mark.parametrize("voice", ["the same", "another"])
@pytest.mark.freeze_time("2026-12-12 20:00:00+00:00")
async def test_an_action_forgets_no_tones_that_have_begun(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    engine,  # noqa: F811
    voice,
):
    """It records the calls of a pack and no names. Those that are half there go on by
    themselves, unless it gives the pack another voice."""
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(20_000))
    path, pay = board.folder / PACK / MARK, books(hass).async_allow
    spent = len("".join(client.texts))
    await pay(VOICE["engine"], limit=spent + 45)
    played(board.local, "Kim")
    await board.local.async_set_daily_goal(300)
    await spoken(hass)
    begun = json.loads(path.read_text("utf-8"))["begun"]
    await pay(VOICE["engine"], limit=50_000)
    how = {"tts_entity": VOICE["engine"], "language": VOICE["language"]}
    if voice == "another":
        await generate(hass, pack=PACK, tts_entity=ENGINE, language="de", voice="alan")
        assert "begun" not in path.read_text("utf-8")
        return
    await generate(hass, pack=PACK, voice=VOICE["voice"], **how)
    assert json.loads(path.read_text("utf-8"))["begun"] == begun
    await voice_recorder.async_keep_packs(hass)
    assert sum("Kim" in text for text in client.texts) == len(TONES)
    assert "begun" not in path.read_text("utf-8")


@pytest.mark.freeze_time("2026-12-12 20:00:00+00:00")
async def test_a_guest_who_leaves_takes_the_tones_that_have_begun_along(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(20_000))
    path, spent = board.folder / PACK / MARK, len("".join(client.texts))
    await books(hass).async_allow(VOICE["engine"], limit=spent + 45)
    played(board.local, "Kim")
    await board.local.async_set_daily_goal(300)
    await spoken(hass)
    assert "kim_" in path.read_text("utf-8")
    await board.local.async_delete_player("Kim")
    await spoken(hass)
    assert "kim" not in path.read_text("utf-8").lower()


@pytest.mark.parametrize("then", ["party", "sober"])
@pytest.mark.freeze_time("2026-12-12 20:00:00+00:00")
async def test_a_tone_is_nobodys_own_after_a_power_failure(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    then,
):
    """Its file is new already, and the mark hasn't heard of it."""
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(20_000))
    pack, say, cut = board.folder / PACK, client.convert, {}

    async def power(voice_id, **how):
        cut.update({path: path.read_bytes() for path in (pack / RECIPE, pack / MARK)})
        async for part in say(voice_id, **how):
            yield part

    client.text_to_speech.convert = power
    await record(hass, page, voice=VOICE, feeling="party", budget=allows(20_000))
    client.text_to_speech.convert = say
    assert client.texts[-1] in ("[shouts] Alex,", "[shouts] J. R,")
    for path, content in cut.items():
        path.write_bytes(content)
    [told] = (await ask(page, "voice_packs"))["result"]["packs"]
    assert (told["own"], told["missing"]) == (0, 1)
    await record(hass, page, voice=VOICE, feeling=then, budget=allows(20_000))
    [told] = (await ask(page, "voice_packs"))["result"]["packs"]
    assert (told["own"], told["missing"]) == (0, 0)
    sounds = (await ask(page, "voice_pack", pack=PACK))["result"]["sounds"]
    tones = {key for key in sounds if key.startswith(("alex_", "j. r._"))}
    assert len(tones) == (0 if then == "sober" else 2 * (len(TONES) - 1))


def test_the_mark_of_a_tone_is_all_that_stays_of_words_that_nobody_knows():
    assert {tone.mark for tone in TONES} == UNSAID


@pytest.mark.parametrize("grows", [False, True])
@pytest.mark.freeze_time("2026-12-12 20:00:00+00:00")
async def test_after_a_stop_only_a_new_player_is_said_without_a_tap(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    grows,
):
    """The names of the others in the new mood are what somebody has stopped: they are no
    new names, and wait for a tap, or for a yes to whatever a pack lacks."""
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(20_000))
    yes, real = allows(20_000, grows=grows), voice_recorder.async_record_pack

    async def stops(*args, **how):
        return await real(*args, **{**how, "go_on": lambda: False})

    with (
        patch.object(voice_recorder, "async_record_pack", stops),
        patch.object(voice_recorder, "keep_up"),
    ):
        await record(hass, page, voice=VOICE, feeling="party", budget=yes)
    client.asked.clear()
    played(board.local, "Kim")
    await board.local.async_set_daily_goal(300)
    await spoken(hass)
    names = [
        text
        for text in client.texts
        if any(who in text for who in ("Kim", "Alex", "J. R"))
    ]
    kim = [text for text in names if "Kim" in text]
    assert len(kim) == len(TONES) and "[shouts] Kim!" in kim
    assert (len(names) > len(kim)) is grows
    # Whose name is in the new mood already may get another way to say it.
    client.asked.clear()
    await keep(hass, page, {"name": "Alex", "spoken": "Alexx", "ahead": False})
    assert client.texts == ["[excited] Alexx", *[ANY] * (len(TONES) - 1)]
    # A tap says the rest, once.
    await record(hass, page, pack=PACK)
    [told] = (await ask(page, "voice_packs"))["result"]["packs"]
    assert told["missing"] == 0
    client.asked.clear()
    await record(hass, page, pack=PACK)
    assert client.asked == []


@pytest.mark.parametrize("stopped", [False, True])
async def test_a_voice_at_home_loses_the_tones_that_it_has_no_more(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
    stopped,
):
    engine.voices["en-GB"] = [MOODY]
    engine.options = ["voice", "speaker"]
    page = await hass_ws_client(hass)
    piper = {"engine": ENGINE, "language": "en-GB", "name": "Semaine", "voice": MOODY}
    await record(hass, page, voice=piper)
    [pack] = [path for path in board.folder.iterdir() if path.is_dir()]
    assert "alex_calm_on" in names_of(pack)
    if stopped:
        real = voice_recorder.async_record_pack

        async def stops(*args, **how):
            return await real(*args, **{**how, "go_on": lambda: False})

        with (
            patch.object(voice_recorder, "async_record_pack", stops),
            patch.object(voice_recorder, "keep_up"),
        ):
            await record(hass, page, voice=piper, feeling="party")
    await record(hass, page, voice=piper, feeling="sober")
    sounds = (await ask(page, "voice_pack", pack=pack.name))["result"]["sounds"]
    assert [key for key in sounds if key.startswith("alex")] == ["alex"]
    assert [path.name for path in pack.glob("alex*")] == ["alex.mp3"]


def test_whoever_is_called_like_a_tone_is_no_tone_of_a_plain_voice():
    names = {key: key for key in ("al", "al_calm_on", "al_loud_end", "x_warm_end")}
    spoken = {"al_calm_on": Sound("Al_calm_on"), "al_loud_end": Sound("Al!")}
    mark = Mark(None, names, "", Recipe(), spoken=spoken)
    assert old_tones(mark) == {"al_loud_end": "al_loud_end"}
    # Also while both of them are about to be said anew.
    says = Names.of(["Al_calm_on", "X"], {}, Recipe(ways={Mood.EXCITED: way("[e]")}))
    assert says.tone_mark("al_calm_on") == "" and says.tone_mark("x_loud_end") == "!"
    assert old_tones(replace(mark, names=None)) == {}


@pytest.mark.freeze_time("2026-12-12 20:00:00+00:00")
async def test_another_feeling_that_breaks_off_among_the_names_goes_on_later(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """The settings say what is still in the old mood, and it is said once."""
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(20_000))

    async def address() -> str:
        sounds = (await ask(page, "voice_pack", pack=PACK))["result"]["sounds"]
        return sounds["alex_loud_end"][0]

    before = await address()
    limit = len("".join(client.texts)) + 60
    client.asked.clear()
    await record(hass, page, voice=VOICE, feeling="party", budget=allows(limit))
    said = list(client.texts)
    assert said and not any("[shouts] Alex" in text for text in said)
    [told] = (await ask(page, "voice_packs"))["result"]["packs"]
    assert told["missing"] > 2 * (len(TONES) - 1)
    client.asked.clear()
    no_limit = allows(20_000)
    await ask(page, "voice_budget", language="de", pack=PACK, budget=no_limit)
    await record(hass, page, pack=PACK)
    assert len(client.texts) == told["missing"]
    assert sum(map(len, client.texts)) == told["budget"]["missing"]
    assert {"[shouts] Alex!", "[shouts] Alex,"} <= {*client.texts}
    # A browser that has the old one asks for the new one.
    assert await address() != before
    [told] = (await ask(page, "voice_packs"))["result"]["packs"]
    assert (told["missing"], told["own"]) == (0, 0)


@pytest.mark.freeze_time("2026-12-12 20:00:00+00:00")
async def test_a_pack_of_today_gets_only_the_tones_that_it_lacks(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """What somebody has paid for stays, and the settings say what the rest counts."""
    page = await hass_ws_client(hass)
    with patch.object(pack_names, "TONES", (PLAIN,)):
        await record(hass, page, voice=VOICE, budget=allows(20_000))
    pack = board.folder / PACK
    assert names_of(pack).keys() == {"alex", "j. r."}
    before = {path.name: path.stat().st_mtime_ns for path in pack.glob("*.mp3")}
    client.asked.clear()
    [told] = (await ask(page, "voice_packs"))["result"]["packs"]
    assert told["missing"] == 2 * (len(TONES) - 1)
    # Nothing of it comes without a yes: the players are no new ones.
    await voice_recorder.async_keep_packs(hass)
    assert client.asked == []
    await record(hass, page, pack=PACK)
    assert len(client.asked) == told["missing"]
    assert sum(map(len, client.texts)) == told["budget"]["missing"] < 130
    after = {path.name: path.stat().st_mtime_ns for path in pack.glob("*.mp3")}
    assert before.items() <= after.items()
    sounds = (await ask(page, "voice_pack", pack=PACK))["result"]["sounds"]
    assert {f"alex{suffix}" for suffix in SUFFIXES} <= sounds.keys()
    assert {f"j. r.{suffix}" for suffix in SUFFIXES} <= sounds.keys()
    # The recipe is for everybody and tells of nobody.
    assert "alex" not in (pack / RECIPE).read_text("utf-8").lower()


@pytest.mark.freeze_time("2026-12-12 20:00:00+00:00")
async def test_a_pack_that_may_grow_gets_the_tones_by_itself(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    page = await hass_ws_client(hass)
    with patch.object(pack_names, "TONES", (PLAIN,)):
        budget = allows(20_000, grows=True, names=False)
        await record(hass, page, voice=VOICE, budget=budget)
    await voice_recorder.async_keep_packs(hass)
    assert len(names_of(board.folder / PACK)) == 2 * len(TONES)
    # A new name is another question.
    played(board.local, "Kim")
    await voice_recorder.async_keep_packs(hass)
    assert "kim" not in names_of(board.folder / PACK)


@pytest.mark.freeze_time("2026-12-12 20:00:00+00:00")
async def test_a_new_player_comes_and_goes_in_every_tone(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    page = await hass_ws_client(hass)
    await record(hass, page, voice=VOICE, budget=allows(20_000))
    pack = board.folder / PACK
    client.asked.clear()
    played(board.local, "Kim")
    await board.local.async_set_daily_goal(200)
    await spoken(hass)
    assert len(client.asked) == len(TONES)
    assert {f"kim{suffix}.mp3" for suffix in SUFFIXES} <= {
        path.name for path in pack.iterdir()
    }
    # A new spelling is one for every tone.
    client.asked.clear()
    await keep(hass, page, {"name": "Kim", "spoken": "Kimm", "ahead": False})
    assert len(client.asked) == len(TONES)
    assert all("Kimm" in text for text in client.texts)
    # A tone that somebody has put there stays, as it is nothing of ours.
    names = names_of(pack)
    del names["kim_warm_on"]
    mark = pack / MARK
    mark.write_text(
        mark.read_text("utf-8").replace('"kim_warm_on": "kim_warm_on"', '"x": "x"')
    )
    await board.local.async_delete_player("Kim")
    await spoken(hass)
    assert [path.name for path in pack.glob("kim*")] == ["kim_warm_on.mp3"]


@pytest.mark.freeze_time("2026-12-12 20:00:00+00:00")
async def test_a_name_in_the_voice_of_somebody_is_alone(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """No engine says it beside that, neither what was recorded nor anything new."""
    page = await hass_ws_client(hass)
    with patch.object(pack_names, "TONES", TONES[:3]):
        await record(hass, page, voice=VOICE, budget=allows(20_000))
    pack = board.folder / PACK
    recorded(pack, "alex.mp3")
    client.asked.clear()
    await record(hass, page, pack=PACK)
    assert len(client.asked) == len(TONES) - 3
    assert not any("Alex" in text for text in client.texts)
    sounds = (await ask(page, "voice_pack", pack=PACK))["result"]["sounds"]
    assert [key for key in sounds if key.startswith("alex")] == ["alex"]
    # What was recorded stays in the folder.
    assert (pack / "alex_loud_end.mp3").is_file()
    assert {f"j. r.{suffix}" for suffix in SUFFIXES} <= sounds.keys()


async def test_a_pack_made_by_hand_may_have_tones_as_well(
    hass,
    hass_ws_client,
    board,  # noqa: F811
):
    page = await hass_ws_client(hass)
    recorded(board.folder / "by-hand", "180.mp3", "alex.mp3", "alex_calm_on.mp3")
    sounds = (await ask(page, "voice_pack", pack="by-hand"))["result"]["sounds"]
    assert sounds.keys() == {"180", "alex", "alex_calm_on"}
