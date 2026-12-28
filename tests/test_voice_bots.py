"""The first names of the bot in the voices that HomeDarts records: whoever plays is recorded
as the game begins, all of them come by themselves only where nobody pays, and no name is
paid twice. No sentence ever reaches ElevenLabs here: its client is a stand-in."""

import asyncio
import re
from unittest.mock import patch

import pytest

from custom_components.homedarts import voice_budget, voice_recorder
from custom_components.homedarts.bot_names import names_of as pool
from custom_components.homedarts.calls import phrases
from custom_components.homedarts.moods import Feeling, Mood, Way
from custom_components.homedarts.pack_calls import THE_BOT, Call, pack_calls
from custom_components.homedarts.pack_files import Recipe, whose
from custom_components.homedarts.pack_names import TONES, Names
from custom_components.homedarts.voice_budget import Why, books

from .test_elevenlabs import ELEVEN, NAMES, allows, client, in_all  # noqa: F401
from .test_elevenlabs import PACK as CLOUD_PACK
from .test_elevenlabs import VOICE as CLOUD_VOICE
from .test_pack_recording import SOUNDS, few  # noqa: F401
from .test_voice_names import keep
from .test_voice_recorder import (
    PACK,
    VOICE,
    ask,
    board,  # noqa: F401
    commands,  # noqa: F401
    engine,  # noqa: F401
    names_of,
    played,
    record,
    spoken,
)

# Three of them, one like the player Alex.
BOTS = ("Frida", "Alex", "Emil")


@pytest.fixture
def bots(board):  # noqa: F811
    with patch.object(voice_recorder, "names_of", return_value=BOTS) as asked:
        yield asked


async def pack_of(socket) -> dict:
    [listed] = (await ask(socket, "voice_packs"))["result"]["packs"]
    return listed


async def spent(hass) -> int:
    return (await books(hass).async_of(ELEVEN)).spent


async def begins(hass, board, bot: str | None = None) -> str:  # noqa: F811
    """A match of Alex against the bot, and its name."""
    await board.local.async_start_game(501, names=["Alex"], bot_level=60, bot_name=bot)
    await spoken(hass)
    return board.local.games.practice.bot_name


# -- at home --------------------------------------------------------------------------------


async def test_a_voice_at_home_says_every_name(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
    bots,
):
    """In the language of this home, which chooses them, after what a game needs. A name that
    a player has as well is said once, as theirs."""
    hass.config.language = "de-CH"
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=VOICE)
    assert engine.rendered[:2] == ["Alex", "J. R."]
    assert engine.rendered[-2:] == ["Frida", "Emil"]
    assert len(engine.rendered) == SOUNDS + 4
    bots.assert_called_with("de-CH")
    assert {"alex", "frida", "emil"} < names_of(board.folder / PACK).keys()
    listed = await pack_of(socket)
    assert (listed["missing"], listed["bots"]) == (0, None)


async def test_a_voice_at_home_learns_them_while_nobody_plays(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    """In a pack of an earlier release; what a game needs comes at once."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=VOICE)
    engine.rendered.clear()
    with patch.object(voice_recorder, "names_of", return_value=BOTS):
        with patch.object(voice_recorder, "_quiet", return_value=False):
            await keep(hass, socket, "Robin")
        assert engine.rendered == ["Robin"]
        await keep(hass, socket, "Robin", "Kim")
        assert engine.rendered == ["Robin", "Kim", "Frida", "Emil"]
        assert (await pack_of(socket))["missing"] == 0


async def test_a_new_name_comes_before_the_rest_of_them(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    """With a voice at home, all of them take minutes: whoever types in a name meanwhile
    doesn't wait for the last one, and none is said twice."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=VOICE)
    engine.rendered.clear()

    def joins():
        played(board.local, "Robin")
        voice_recorder.keep_up(hass)

    # While the voice says the first name.
    engine.meanwhile = joins
    with patch.object(voice_recorder, "names_of", return_value=BOTS):
        await keep(hass, socket, "Kim")
    assert engine.rendered == ["Kim", "Robin", "Frida", "Emil"]


def test_the_names_that_wait_come_before_the_sayings():
    """A voice that stops at its limit has said what every visit needs by then. Their other
    tones come behind those of people."""
    loud = Recipe(ways={Mood.EXCITED: Way(tag="[excited]")})
    names = Names.of(["Alex", "Kim"], {}, loud, playing={"kim"}, bots=["Emil", "alex"])
    calls = [Call("180", "180"), Call("say_de_bust_01", "Oh."), Call("c_120", "120")]
    order = [call.file for call in names.around(calls)]
    assert order[:6] == ["alex", "kim", "180", "emil", "say_de_bust_01", "c_120"]
    assert [whose(file) for file in order[6:]] == [
        *["kim"] * 3,
        *["alex"] * 3,
        *["emil"] * 3,
    ]
    order = [call.file for call in names.around(calls[:1])]
    assert order[:4] == ["alex", "kim", "180", "emil"]


# -- where somebody pays --------------------------------------------------------------------


async def test_the_bot_that_plays_is_recorded_as_a_new_player_is(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    bots,
):
    """As the match begins, in every tone and once for ever: nobody pays a second time when
    the name comes round again, nor for one that somebody gave the bot."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=CLOUD_VOICE, budget=allows(9_000))
    assert not {"frida", "emil"} & names_of(board.folder / CLOUD_PACK).keys()
    client.asked.clear()
    assert await begins(hass, board, "Frida") == "Frida"
    # What the first calls need comes first.
    assert client.texts[:4] == ["Frida", "[excited] Frida!", "Frida,", "Frida,"]
    assert len(client.texts) == len(TONES)
    await begins(hass, board, "Robo")
    assert "Robo" in client.texts and len(client.texts) == NAMES
    # A player is called Alex, so the bot isn't.
    other = await begins(hass, board, "Alex")
    assert other != "Alex" and len(client.texts) == NAMES + len(TONES)
    for name in ("Frida", "Robo", other, "Frida"):
        assert await begins(hass, board, name) == name
    assert len(client.texts) == NAMES + len(TONES)
    assert (await pack_of(socket))["missing"] == 0


async def test_without_a_yes_to_new_names_the_bot_has_none(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    bots,
):
    """The screens hear it, so that no call waits for a sound that never comes."""
    socket = await hass_ws_client(hass)

    async def learns() -> bool:
        return (await ask(socket, "voice_pack", pack=CLOUD_PACK))["result"]["learns"]

    yes = allows(9_000, grows=True)
    await record(hass, socket, voice=CLOUD_VOICE, budget=yes)
    assert await learns() is True
    no = allows(9_000, grows=True, names=False)
    await ask(socket, "voice_budget", language="de", pack=CLOUD_PACK, budget=no)
    client.asked.clear()
    await begins(hass, board, "Frida")
    assert client.texts == [] and await learns() is False


async def test_a_tap_says_all_names_and_nothing_else(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    bots,
):
    """With the number that the settings have told, also while a call and a player are
    missing."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=CLOUD_VOICE, budget=allows(9_000, names=False))
    (board.folder / CLOUD_PACK / "draw.mp3").unlink()
    played(board.local, "Kim")
    listed = await pack_of(socket)
    assert listed["bots"]["names"] == 2 and listed["missing"] == len(TONES) + 1
    before = await spent(hass)
    end = await record(hass, socket, pack=CLOUD_PACK, bots=True)
    assert (end["state"], end["done"]) == ("done", NAMES)
    assert await spent(hass) - before == listed["bots"]["characters"]
    listed = await pack_of(socket)
    assert listed["bots"] == {"names": 0, "characters": 0}
    assert listed["missing"] == len(TONES) + 1
    # Once more says nothing twice.
    await record(hass, socket, pack=CLOUD_PACK, bots=True)
    assert await spent(hass) - before == sum(map(len, client.texts[-NAMES:]))
    # What a name of its lacks is counted, and said, as well.
    (board.folder / CLOUD_PACK / "emil_loud_end.mp3").unlink()
    listed, before = await pack_of(socket), await spent(hass)
    assert listed["bots"]["names"] == 1 and listed["bots"]["characters"] > 0
    end = await record(hass, socket, pack=CLOUD_PACK, bots=True)
    assert (end["state"], end["done"]) == ("done", 1)
    assert await spent(hass) - before == listed["bots"]["characters"]
    assert (await pack_of(socket))["bots"] == {"names": 0, "characters": 0}


async def allow(hass, **what) -> None:
    """Somebody changes what the voice may say, which it hears at once."""
    await books(hass).async_allow(ELEVEN, **what)
    voice_recorder.keep_up(hass)
    await spoken(hass)


@pytest.mark.parametrize("grows", [False, True])
@pytest.mark.parametrize("ends", ["stop", "limit"])
async def test_what_breaks_off_waits_for_another_tap(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    bots,
    grows,
    ends,
):
    """As the settings say, whether somebody stops it or the limit does: names of the bot
    that may play one day are no new players. Only a voice that may grow goes on by itself."""
    socket = await hass_ws_client(hass)
    yes = allows(9_000, grows=grows)
    await record(hass, socket, voice=CLOUD_VOICE, budget=yes)
    client.asked.clear()
    heads = client.heads

    def first(text: str) -> dict[str, str]:
        if len(client.texts) == 1:
            voice_recorder.async_stop_recording(hass)
        return heads(text)

    if ends == "stop":
        client.heads = first
    else:
        await allow(hass, limit=await spent(hass) + len("Frida"))
    end = await record(hass, socket, pack=CLOUD_PACK, bots=True)
    assert (end["state"], client.texts) == ("paused", ["Frida"])
    # The settings tell what waits, and what they tell is what the next tap costs.
    listed, before = await pack_of(socket), await spent(hass)
    assert (listed["missing"], listed["bots"]["names"]) == (NAMES - 1, 2)
    await allow(hass, limit=9_000)
    await begins(hass, board, "Frida")
    with patch.object(voice_recorder, "_quiet", return_value=True):
        await allow(hass, limit=9_000)
    assert len(client.texts) == (NAMES if grows else 1)
    if not grows:
        assert await spent(hass) == before
        # Once it plays, it is somebody new.
        await begins(hass, board, "Emil")
        assert "Emil" in client.texts and len(client.texts) == 1 + len(TONES)
        await record(hass, socket, pack=CLOUD_PACK, bots=True)
    assert await spent(hass) - before == listed["bots"]["characters"]
    assert len(client.texts) == NAMES


async def test_a_new_voice_that_breaks_off_leaves_them_for_a_tap(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    bots,
):
    """Also where the limit came before any of them."""
    socket = await hass_ws_client(hass)
    end = await record(hass, socket, voice=CLOUD_VOICE, budget=allows(20), bots=True)
    assert end["state"] == "paused"
    before = await spent(hass)
    await allow(hass, limit=9_000)
    assert not {"Frida", "Emil"} & set(client.texts) and await spent(hass) == before


@pytest.mark.parametrize("left", ["deleted", "renamed"])
@pytest.mark.parametrize("tapped", [False, True])
async def test_nobody_pays_for_the_name_of_somebody_who_has_left(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    tapped,
    left,
):
    """Somebody deletes a player while the voice learns the name: it ends with the tone that
    is on its way, and nothing of it stays. A recording that somebody has tapped says what
    the settings have counted, and the name goes after it."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=CLOUD_VOICE, budget=allows(9_000))
    client.asked.clear()
    heads = client.heads
    leaves: list[asyncio.Task] = []

    def second(text: str) -> dict[str, str]:
        if len(client.texts) == 2:
            local = board.local
            leaves.append(
                hass.async_create_task(
                    local.async_delete_player("Toni")
                    if left == "deleted"
                    else local.async_rename_player("Toni", "Robin")
                )
            )
        return heads(text)

    client.heads = second
    played(board.local, "Toni")
    await (record(hass, socket, pack=CLOUD_PACK) if tapped else allow(hass))
    await asyncio.gather(*leaves)
    await spoken(hass)
    said = [text for text in client.texts if "Toni" in text]
    assert len(said) == (len(TONES) if tapped else 2)
    names = names_of(board.folder / CLOUD_PACK)
    assert "toni" not in names and ("robin" in names) == (left == "renamed")
    assert not list((board.folder / CLOUD_PACK).glob("toni*"))


async def test_guests_come_before_the_bot(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    bots,
):
    """The end of a limit is theirs, and no match begins with a wait for a name that doesn't
    come. A bot that has none is called without one."""
    socket = await hass_ws_client(hass)

    async def learns() -> bool:
        return (await ask(socket, "voice_pack", pack=CLOUD_PACK))["result"]["learns"]

    await record(hass, socket, voice=CLOUD_VOICE, budget=allows(9_000))
    client.asked.clear()
    await allow(hass, limit=await spent(hass) + 2 * voice_recorder.ONE_NAME - 1)
    await begins(hass, board, "Frida")
    assert client.texts == [] and await learns() is False
    played(board.local, "Maximilian")
    await allow(hass)
    assert client.texts[0] == "Maximilian" and len(client.texts) == len(TONES)
    assert sum(map(len, client.texts)) < voice_recorder.ONE_NAME
    await allow(hass, limit=await spent(hass) + 2 * voice_recorder.ONE_NAME)
    assert len(client.texts) == 2 * len(TONES) and "Frida" in client.texts


async def test_without_a_limit_the_bot_has_one_tone(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    bots,
):
    """What a voice may say without one is little, and all names in one tone leave most of it
    to guests. The other tones come with a limit, for whoever wants them."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=CLOUD_VOICE, budget=allows(9_000))
    client.asked.clear()
    # As in a month that has just begun.
    free = {Why.NAME: await spent(hass) + voice_budget.STANDARD}
    with patch.dict(voice_budget._WITHOUT, free):
        await allow(hass, limit=None)
        await begins(hass, board, "Frida")
        await begins(hass, board, "Emil")
        await begins(hass, board, "Frida")
        assert client.texts == ["Frida", "Emil"]
        played(board.local, "Kim")
        await allow(hass)
    assert len(client.texts) == 2 + len(TONES) and client.texts[2] == "Kim"
    await board.local.async_start_game(501, names=["Alex"], bot_level=0)
    # Nobody has asked for more of them, so nothing is missing.
    listed = await pack_of(socket)
    assert listed["missing"] == 0 and listed["bots"]["names"] == 2


async def test_a_new_voice_says_them_where_somebody_wants_them(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    bots,
):
    """For a number of its own, which is told before."""
    socket = await hass_ws_client(hass)

    async def shown(recorded: bool = False) -> tuple[int, int]:
        answer = await ask(socket, "voice_engines", language="de")
        [one] = [one for one in answer["result"]["engines"] if one["engine"] == ELEVEN]
        [voice] = [each for each in one["voices"] if each["voice"] == "b1"]
        # Recorded under the name that the settings show.
        brian["name"] = voice["name"]
        if recorded:
            one = voice["recorded"]
        return in_all(one["characters"]["lively"]), in_all(one["bots"]["lively"])

    brian = dict(CLOUD_VOICE)
    whole, more = await shown()
    assert more > 2 * len("FridaEmil")
    await record(hass, socket, voice=brian, budget=allows(9_000))
    assert await spent(hass) == whole and await shown(recorded=True) == (0, more)
    await record(hass, socket, voice=brian, budget=allows(9_000), bots=True)
    assert await spent(hass) == whole + more
    assert await shown(recorded=True) == (0, 0)
    # Recorded once more, it would say them again.
    [pack] = [path.name for path in board.folder.iterdir()]
    use = (await ask(socket, "voice_pack_use", pack=pack))["result"]
    assert use["again"] == whole + more


async def test_a_name_that_is_there_gets_what_it_lacks(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    bots,
):
    """Such as after a power failure, or with the tones of a later release; and it counts
    among the calls that are missing, as somebody has paid for that name."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=CLOUD_VOICE, budget=allows(9_000), bots=True)
    pack = board.folder / CLOUD_PACK
    (pack / "frida_calm_on.mp3").unlink()
    (pack / "emil.mp3").unlink()
    client.asked.clear()
    assert (await pack_of(socket))["missing"] == 2
    await record(hass, socket, pack=CLOUD_PACK)
    assert client.texts == ["Emil", "Frida,"]


async def test_the_names_stay_whoever_goes(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    bots,
):
    """Also one that a player had, whose profile is gone."""
    socket = await hass_ws_client(hass)
    played(board.local, "Frida", "Robin")
    await record(hass, socket, voice=VOICE)
    for name in ("Alex", "Frida", "Robin"):
        await board.local.async_delete_player(name)
    await spoken(hass)
    assert names_of(board.folder / PACK).keys() == {"alex", "frida", "emil", "j. r."}


@pytest.mark.parametrize("language", ["de", "en", "es", "fr", "nl"])
def test_all_names_are_small_beside_a_whole_voice(language):
    """What the settings ask for them is a tenth of it."""
    recipe = Recipe()
    said = Names.of([], {}, recipe, bots=pool(language)).calls
    assert sum(len(call.text) for call in said) <= 220


@pytest.mark.parametrize("language", ["de", "en", "es", "fr", "nl"])
async def test_a_pack_without_its_name_says_the_bot(hass, language):
    """And no pack only Bot, while the screen has a name: as a word of its own when it walks
    on, and in the middle of a sentence, which goes on after it."""
    say = await phrases(hass, language)
    calls = pack_calls(say, language, Feeling.LIVELY)
    said = {call.file: call for call in calls if "bot" in call.file.split("_")}
    alone, goes_on = said.pop(THE_BOT), said.pop(f"{THE_BOT}_calm_on")
    assert not {file for file in said if not file.startswith("say_")}
    # As each language wants it spelled.
    assert re.fullmatch(r"(Der|The|El|Le|De) [Bb]ot(t|te)?!", alone.text)
    assert goes_on.text == f"{alone.text[:-1]}," and goes_on.mood is Mood.CALM
