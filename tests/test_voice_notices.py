"""The notices in the repairs of Home Assistant about a voice of ElevenLabs that is gone, or
soon will be: one for each pack that speaks somewhere, never two, and none that nobody
needs."""

import json
import shutil
from datetime import UTC, datetime, timedelta
from functools import partial
from pathlib import Path
from unittest.mock import patch

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.setup import async_setup_component
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed

from custom_components.homedarts import pack_use, voice_notices
from custom_components.homedarts.const import DOMAIN
from custom_components.homedarts.elevenlabs import DEFAULTS_END, DEFAULTS_PAGE
from custom_components.homedarts.pack_files import Voice
from custom_components.homedarts.speakers import speakers_of
from custom_components.homedarts.voice_budget import Refusal, books
from custom_components.homedarts.voice_recorder import async_voice_engines

from .test_elevenlabs import ELEVEN, PACK, VOICE, client  # noqa: F401
from .test_elevenlabs_library import Library, withdrawn
from .test_pack_use import CARD, SAYS, put_dashboard, view
from .test_voice_gone import (
    AFTER,
    ALLOWS,
    BEFORE,
    DENIED,
    GONE,
    KNOWN,
    MODEL,
    OTHER,
    ROGER,
    comes,
    earlier,  # noqa: F401
    few,  # noqa: F401
    refuse,
    restart,
    voices_of,
)
from .test_voice_recorder import (
    board,  # noqa: F401
    commands,  # noqa: F401
    engine,  # noqa: F401
    record,
    spoken,
    told,  # noqa: F401
)
from .test_voices import recipe_of

INTEGRATION = Path(voice_notices.__file__).parent


def speaks_with(pack: str, **more) -> dict:
    return view(CARD | {"caller_voice": pack} | more)


@pytest.fixture
async def socket(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    told,  # noqa: F811
    freezer,
):
    """Two voices are recorded, and the scoreboard speaks with one of them."""
    assert await async_setup_component(hass, "lovelace", {})
    socket = await hass_ws_client(hass)
    freezer.move_to("2026-12-28 12:00:00")
    await record(hass, socket, voice=VOICE, budget=ALLOWS)
    await record(hass, socket, voice=OTHER, budget=ALLOWS)
    await put_dashboard(hass, "darts", speaks_with(PACK), "Darts")
    return socket


async def notices(hass) -> dict[tuple[str, str], ir.IssueEntry]:
    """What the repairs show of the voices, by the text and the pack."""
    await spoken(hass)
    return {
        (one.translation_key, one.translation_placeholders["voice"]): one
        for (domain, name), one in ir.async_get(hass).issues.items()
        if domain == DOMAIN and name.startswith("voice_") and one.active
    }


async def later(hass, freezer, **by: float) -> None:
    freezer.tick(timedelta(**by))
    async_fire_time_changed(hass)


async def starts_anew(hass) -> None:
    """Home Assistant starts anew: of a notice, it knows only whether somebody ignored it."""
    issues = ir.async_get(hass)
    await issues._store.async_save(issues._data_to_save())
    await ir.async_load(hass)
    assert await notices(hass) == {}
    restart(hass)
    voice_notices.async_watch_voices(hass)


@pytest.mark.parametrize(
    ("answer", "text"), [(GONE, "voice_gone"), (DENIED, "voice_denied")]
)
async def test_a_lost_voice_tells_and_goes_once_it_speaks_again(
    hass,
    board,  # noqa: F811
    client,  # noqa: F811
    socket,
    answer,
    text,
):
    assert await notices(hass) == {}
    back = refuse(client, {"b1"}, answer)
    await comes(hass, board, "Kim", 300)
    shown = await notices(hass)
    assert shown.keys() == {(text, PACK)}
    one = shown[text, PACK]
    assert one.translation_placeholders == {"voice": PACK, "places": "- Darts"}
    assert (one.is_fixable, one.severity) == (False, ir.IssueSeverity.WARNING)
    assert one.learn_more_url == (
        "https://dennis-otto.github.io/homedarts-for-autodarts/"
        "scoreboard.html#elevenlabs"
    )
    # It is there after a restart as well.
    await starts_anew(hass)
    assert (await notices(hass)).keys() == {(text, PACK)}
    back()
    assert (await record(hass, socket, pack=PACK))["state"] == "done"
    assert await notices(hass) == {}


async def test_the_reason_may_change_and_the_page_follows_the_language(
    hass,
    client,  # noqa: F811
    socket,
):
    """Such as with another plan. It stays one notice."""
    hass.config.language = "de-CH"
    await books(hass).async_note(KNOWN, MODEL, Refusal.DENIED)
    assert (await notices(hass)).keys() == {("voice_denied", PACK)}
    refuse(client, {"b1"})
    assert (await record(hass, socket, pack=PACK))["state"] == "failed"
    [(which, one)] = (await notices(hass)).items()
    assert which == ("voice_gone", PACK)
    assert one.learn_more_url.endswith("/de/scoreboard.html#elevenlabs")


@pytest.mark.usefixtures("socket")
async def test_another_voice_ends_it(hass):
    await books(hass).async_note(KNOWN, MODEL, Refusal.GONE)
    assert (await notices(hass)).keys() == {("voice_gone", PACK)}
    await put_dashboard(hass, "darts", speaks_with("Zoe de"))
    assert await notices(hass) == {}
    # Neither a silent caller nor an automation that only records it speaks with it.
    await put_dashboard(hass, "darts", speaks_with(PACK, caller=False))
    records = {"action": "homedarts.generate_voice_pack", "data": {"pack": PACK}}
    recorder = {"alias": "Recorder", "triggers": [], "actions": [records]}
    assert await async_setup_component(hass, "automation", {"automation": [recorder]})
    hass.bus.async_fire("automation_reloaded")
    assert await notices(hass) == {}
    says = SAYS | {"data": {"pack": PACK, "sounds": ["180"]}}
    # One that says something with it as well does.
    both = {"alias": "Announcer", "sequence": [records, says]}
    assert await async_setup_component(hass, "script", {"script": {"hall": both}})
    hass.bus.async_fire("automation_reloaded")
    [one] = (await notices(hass)).values()
    assert one.translation_placeholders["places"] == "- Announcer"


@pytest.mark.usefixtures("socket")
async def test_a_board_may_have_the_voice_for_all_its_screens(
    hass,
    board,  # noqa: F811
):
    """Chosen on the page "Sound & show", which is stronger than every dashboard."""
    local = board.entry.runtime_data.local
    await books(hass).async_note(KNOWN, MODEL, Refusal.GONE)
    await put_dashboard(hass, "darts", speaks_with("Zoe de"))
    assert await notices(hass) == {}
    await local.async_set_household(options={"caller_voice": PACK})
    [one] = (await notices(hass)).values()
    place = f"- {local.board_name()}: Sound & show"
    assert one.translation_placeholders["places"] == place
    # What isn't the voice changes nothing here.
    await local.async_set_household(mood="party")
    assert (await notices(hass)).keys() == {("voice_gone", PACK)}
    # Another one speaks there now, whatever the dashboard says.
    await put_dashboard(hass, "darts", speaks_with(PACK))
    await local.async_set_household(options={"caller_voice": "Zoe de"})
    assert await notices(hass) == {}
    await local.async_set_household(options={"caller_voice": None})
    [one] = (await notices(hass)).values()
    assert one.translation_placeholders["places"] == "- Darts"


@pytest.mark.parametrize("language", ["de", "en", "es", "fr", "nl"])
def test_the_page_has_the_name_of_its_button(language):
    path = INTEGRATION / "frontend" / "text" / f"{language}.js"
    text = path.read_text(encoding="utf-8")
    assert f'"sound_open": "{voice_notices.CHOICES[language]}",' in text


async def test_what_somebody_ignored_stays_ignored(
    hass,
    client,  # noqa: F811
    socket,
    freezer,
):
    back = refuse(client, {"b1"})
    await books(hass).async_note(KNOWN, MODEL, Refusal.GONE)
    [name] = [one.issue_id for one in (await notices(hass)).values()]
    ir.async_get(hass).async_ignore(DOMAIN, name, ignore=True)

    async def ignored() -> bool:
        await spoken(hass)
        one = ir.async_get(hass).async_get_issue(DOMAIN, name)
        return one is not None and one.dismissed_version is not None

    await later(hass, freezer, hours=2)
    assert await ignored()
    await starts_anew(hass)
    assert await ignored()
    # Somebody tries another voice for an evening.
    await put_dashboard(hass, "darts", speaks_with("Zoe de"))
    assert await ignored()
    await put_dashboard(hass, "darts", speaks_with(PACK))
    assert await ignored()
    assert (await record(hass, socket, pack=PACK))["state"] == "failed"
    assert await ignored()
    # What happens after it has spoken again is something else.
    back()
    assert (await record(hass, socket, pack=PACK))["state"] == "done"
    assert await notices(hass) == {}
    await books(hass).async_note(KNOWN, MODEL, Refusal.GONE)
    assert (await notices(hass)).keys() == {("voice_gone", PACK)}
    assert not await ignored()


@pytest.mark.usefixtures("socket")
async def test_a_default_voice_tells_before_its_last_day(
    hass,
    client,  # noqa: F811
    freezer,
):
    client.entry.runtime_data.voices = voices_of(client)
    await later(hass, freezer, hours=1)
    # Only of the pack that speaks somewhere, and that was recorded with such a voice.
    await put_dashboard(hass, "hall", speaks_with("Zoe de"), "Hall")
    leaving, gone = {("voice_leaving", PACK)}, {("voice_gone", PACK)}
    over = {("voice_over", PACK)}
    assert (await notices(hass)).keys() == leaving
    await starts_anew(hass)
    assert (await notices(hass)).keys() == leaving
    # While ElevenLabs doesn't answer, it stays.
    client.entry.mock_state(hass, ConfigEntryState.SETUP_RETRY)
    await later(hass, freezer, hours=1)
    assert (await notices(hass)).keys() == leaving
    client.entry.mock_state(hass, ConfigEntryState.LOADED)
    # Never both: what is so already counts.
    await books(hass).async_note(KNOWN, MODEL, Refusal.GONE)
    assert (await notices(hass)).keys() == gone
    await books(hass).async_note(KNOWN, MODEL, None)
    assert (await notices(hass)).keys() == leaving
    await put_dashboard(hass, "darts", speaks_with("Zoe de"))
    assert await notices(hass) == {}
    await put_dashboard(hass, "darts", speaks_with(PACK))
    assert (await notices(hass)).keys() == leaving
    # The last hour of the day in the time zone of Home Assistant, and the first one after.
    await hass.config.async_set_time_zone("Europe/Berlin")
    freezer.move_to("2026-12-31 22:30:00")
    async_fire_time_changed(hass)
    assert (await notices(hass)).keys() == leaving
    await later(hass, freezer, hours=1)
    assert (await notices(hass)).keys() == over
    # Then nobody tells any more what the voice was.
    client.entry.runtime_data.voices = []
    await starts_anew(hass)
    assert (await notices(hass)).keys() == over
    await books(hass).async_note(KNOWN, MODEL, Refusal.GONE)
    assert (await notices(hass)).keys() == gone
    await put_dashboard(hass, "darts", speaks_with("Zoe de"))
    assert await notices(hass) == {}


@pytest.mark.usefixtures("socket")
async def test_who_ignores_that_it_leaves_hears_nothing_once_it_has(
    hass,
    client,  # noqa: F811
    freezer,
):
    client.entry.runtime_data.voices = voices_of(client)
    await later(hass, freezer, hours=1)
    [one] = (await notices(hass)).values()
    ir.async_get(hass).async_ignore(DOMAIN, one.issue_id, ignore=True)
    freezer.move_to("2027-01-01 12:00:00")
    async_fire_time_changed(hass)
    [after] = (await notices(hass)).values()
    assert (after.translation_key, after.issue_id) == ("voice_over", one.issue_id)
    assert after.dismissed_version is not None


@pytest.mark.usefixtures("client", "socket")
async def test_what_somebody_ignored_stays_so_while_the_folder_is_away(
    hass,
    board,  # noqa: F811
    freezer,
):
    """As on a share of the network that comes later than Home Assistant, or breaks off."""
    await books(hass).async_note(KNOWN, MODEL, Refusal.GONE)
    [one] = (await notices(hass)).values()
    away, media = board.folder.with_name("away"), hass.config.media_dirs

    async def back() -> bool:
        await later(hass, freezer, hours=1)
        await spoken(hass)
        away.rename(board.folder)
        hass.config.media_dirs = media
        await later(hass, freezer, hours=1)
        [now] = (await notices(hass)).values()
        assert now.issue_id == one.issue_id
        return now.dismissed_version is not None

    # One that nobody has ignored stays in sight.
    board.folder.rename(away)
    await later(hass, freezer, hours=1)
    assert (await notices(hass)).keys() == {("voice_gone", PACK)}
    assert not await back()
    ir.async_get(hass).async_ignore(DOMAIN, one.issue_id, ignore=True)
    board.folder.rename(away)
    assert await back()
    board.folder.rename(away)
    hass.config.media_dirs = {}
    await starts_anew(hass)
    assert await back()


async def test_whoever_updates_after_new_year_hears_it_at_once(
    hass,
    earlier,  # noqa: F811
):
    assert await async_setup_component(hass, "lovelace", {})
    await put_dashboard(hass, "darts", speaks_with(PACK), "Darts")
    assert (await notices(hass)).keys() == {("voice_over", PACK)}


@pytest.mark.usefixtures("client", "socket")
async def test_without_the_pack_or_a_board_nobody_needs_it(
    hass,
    board,  # noqa: F811
    freezer,
):
    await books(hass).async_note(KNOWN, MODEL, Refusal.GONE)
    await books(hass).async_note(Voice(ELEVEN, "de", "a1"), MODEL, Refusal.GONE)
    await put_dashboard(hass, "hall", speaks_with("Zoe de"), "Hall")
    both = {("voice_gone", PACK), ("voice_gone", "Zoe de")}
    assert (await notices(hass)).keys() == both
    # Folders that are no pack of ours.
    (board.folder / ".hidden").mkdir()
    (board.folder / "russ-bray").mkdir()
    await hass.async_add_executor_job(shutil.rmtree, board.folder / "Zoe de")
    await later(hass, freezer, hours=1)
    assert (await notices(hass)).keys() == {("voice_gone", PACK)}
    await hass.config_entries.async_remove(board.entry.entry_id)
    assert await notices(hass) == {}
    await later(hass, freezer, hours=1)
    assert await notices(hass) == {}


@pytest.mark.usefixtures("board")
async def test_nothing_is_said_without_any_pack(hass, freezer):
    await later(hass, freezer, hours=1)
    assert await notices(hass) == {}
    hass.config.media_dirs = {}
    await later(hass, freezer, hours=1)
    assert await notices(hass) == {}


# -- the voice of the speakers -------------------------------------------------------------

HALL = "media_player.hall"


async def of_speakers(hass) -> ir.IssueEntry | None:
    """What the repairs show of the voice in the options of ElevenLabs."""
    await spoken(hass)
    shown = [
        one
        for (domain, name), one in ir.async_get(hass).issues.items()
        if domain == DOMAIN and name.startswith(voice_notices.SPEAKERS) and one.active
    ]
    assert len(shown) <= 1
    return shown[0] if shown else None


@pytest.fixture
async def speaks(
    hass,
    board,  # noqa: F811
    client,  # noqa: F811
    told,  # noqa: F811
    freezer,
):
    """A board whose speakers say names without a recording with ElevenLabs, which has one
    of its default voices in its options, as Home Assistant has chosen it there."""
    freezer.move_to(BEFORE)
    await later(hass, freezer, hours=1)
    speaks = partial(speakers_of(hass).board(board.entry).set, engine=ELEVEN)
    chooses(hass, client, ROGER)
    assert await of_speakers(hass) is None
    speaks(speakers=(HALL,))
    return speaks


def chooses(hass, client, voice: str) -> None:  # noqa: F811
    """Somebody chooses another voice in the options of ElevenLabs."""
    hass.config_entries.async_update_entry(client.entry, options={"voice": voice})


async def test_the_voice_of_the_speakers_tells_before_its_last_day(
    hass,
    board,  # noqa: F811
    client,  # noqa: F811
    speaks,
    freezer,
):
    one = await of_speakers(hass)
    assert (one.translation_key, one.is_fixable) == ("speaker_voice_leaving", False)
    assert one.translation_placeholders == {
        "voice": "Roger",
        "successor": "Darian - Warm Grounded Storyteller",
        "places": f"- {board.local.board_name()}",
        "options": "/config/integrations/integration/elevenlabs",
        "page": DEFAULTS_PAGE,
    }
    # HomeDarts chooses none, and it goes as soon as somebody does.
    assert client.entry.options == {"voice": ROGER}
    chooses(hass, client, "new")
    assert await of_speakers(hass) is None
    chooses(hass, client, ROGER)
    assert await of_speakers(hass)
    # What becomes of another integration is no reason to look.
    other = MockConfigEntry(domain="other")
    other.add_to_hass(hass)
    with patch.object(voice_notices, "_look") as look:
        hass.config_entries.async_update_entry(other, title="Else")
        assert not look.called
    # Neither a board without speakers nor one with another engine needs it.
    for change in ({"speakers": ()}, {"speakers": (HALL,), "engine": "tts.piper"}):
        speaks(**change)
        assert await of_speakers(hass) is None
    speaks()
    # While ElevenLabs doesn't answer, it stays, and without a folder for voices as well.
    client.entry.mock_state(hass, ConfigEntryState.SETUP_RETRY)
    hass.config.media_dirs = {}
    await later(hass, freezer, hours=1)
    assert await of_speakers(hass)
    client.entry.mock_state(hass, ConfigEntryState.LOADED)
    # Of a voice that only the account calls a default one, nobody knows a successor.
    client.entry.runtime_data.voices = voices_of(client)
    chooses(hass, client, "b1")
    words = (await of_speakers(hass)).translation_placeholders
    assert (words["voice"], words["successor"]) == (
        "Brian",
        f"[elevenlabs.io]({DEFAULTS_PAGE})",
    )
    voice_notices.async_forget_notices(hass)
    assert ir.async_get(hass).async_get_issue(DOMAIN, one.issue_id) is None


@pytest.mark.usefixtures("speaks")
async def test_after_the_last_day_only_a_refusal_tells_of_the_speakers(
    hass,
    client,  # noqa: F811
    freezer,
):
    """Nobody knows whether ElevenLabs still speaks with it, so nobody is told so."""
    assert await of_speakers(hass)
    freezer.move_to(AFTER)
    await later(hass, freezer, hours=1)
    assert await of_speakers(hass) is None
    voice = Voice(ELEVEN, "de", ROGER)
    await books(hass).async_note(voice, None, Refusal.GONE)
    one = await of_speakers(hass)
    assert one.translation_key == "speaker_voice_refused"
    await books(hass).async_note(voice, None, None)
    assert await of_speakers(hass) is None
    await books(hass).async_note(voice, None, Refusal.DENIED)
    assert (await of_speakers(hass)).translation_key == "speaker_voice_refused"
    chooses(hass, client, "new")
    assert await of_speakers(hass) is None


async def test_an_ignored_notice_of_the_speakers_stays_so(hass, speaks):
    one = await of_speakers(hass)
    ir.async_get(hass).async_ignore(DOMAIN, one.issue_id, ignore=True)
    speaks(engine="tts.piper")
    await spoken(hass)
    speaks()
    assert (await of_speakers(hass)).dismissed_version is not None


@pytest.mark.parametrize(
    ("language", "day"), [("de", "01.03.2027"), ("nl", "2027-03-01")]
)
async def test_a_voice_of_the_library_leaves_the_speakers(
    hass,
    client,  # noqa: F811
    speaks,
    freezer,
    language,
    day,
):
    """Its owner takes it back, or the plan ends that has it. Nothing would say its words then,
    and nobody asks for them, so the daily look has to find it."""
    hass.config.language = language
    client.voices = library = Library([])
    client.account.tier = "creator"
    voice = withdrawn("b1", None)
    # Its owner has written the name.
    voice.name = "**Brian** [free](https://www.example.com) <img>"
    library.account["b1"], client.entry.runtime_data.voices = voice, [voice]
    chooses(hass, client, "b1")
    assert await of_speakers(hass) is None
    until = datetime(2027, 3, 1, 12, tzinfo=UTC)
    voice.sharing.disable_at_unix = int(until.timestamp())
    await later(hass, freezer, days=1)
    one = await of_speakers(hass)
    assert one.translation_key == "speaker_voice_withdrawn"
    assert one.translation_placeholders["date"] == day
    named = one.translation_placeholders["voice"]
    assert named == "Brian free (https example.com) img"
    voice.sharing.disable_at_unix = None
    client.account.tier = "free"
    await later(hass, freezer, days=1)
    assert (await of_speakers(hass)).translation_key == "speaker_voice_refused"
    client.account.tier = "creator"
    await later(hass, freezer, days=1)
    assert await of_speakers(hass) is None
    # A board without speakers asks for nothing.
    speaks(speakers=())
    looked = len(library.looked)
    await later(hass, freezer, days=1)
    assert len(library.looked) == looked


async def test_only_a_voice_that_the_speakers_have_is_told_of(
    hass,
    board,  # noqa: F811
    speaks,
):
    """Neither one of an entity that somebody has switched off, nor where the voice for all
    screens comes from an engine at home, which says such names as well."""
    assert await of_speakers(hass)
    entities = er.async_get(hass)
    entities.async_update_entity(ELEVEN, disabled_by=er.RegistryEntryDisabler.USER)
    voice_notices._look(hass)
    assert await of_speakers(hass) is None
    entities.async_update_entity(ELEVEN, disabled_by=None)
    voice_notices._look(hass)
    assert await of_speakers(hass)
    household = board.local.games.household
    with patch.object(pack_use, "async_own_voice", lambda hass, pack: own(pack)):
        household.options["caller_voice"] = " At home "
        voice_notices._look(hass)
        assert await of_speakers(hass) is None
        household.options["caller_voice"] = PACK
        voice_notices._look(hass)
        assert await of_speakers(hass)


async def own(pack: str) -> Voice | None:
    return Voice("tts.piper", "de") if pack == "At home" else None


@pytest.mark.parametrize("key", ["voice_leaving", "speaker_voice_leaving"])
@pytest.mark.parametrize("language", ["de", "en", "es", "fr", "nl"])
def test_every_language_names_the_day(language, key):
    """The day stands in the words, as a notice gets no date in the language of its reader."""
    path = INTEGRATION / "translations" / f"{language}.json"
    texts = json.loads(path.read_text(encoding="utf-8"))["issues"][key]
    for text in texts.values():
        assert str(DEFAULTS_END.day) in text and str(DEFAULTS_END.year) in text


@pytest.mark.usefixtures("board", "socket")
async def test_a_plan_that_ends_tells_before_the_first_name_is_missing(
    hass,
    client,  # noqa: F811
    freezer,
):
    """The account is asked for its plan with the daily look at such a voice, which is free."""
    client.voices = library = Library([])
    client.entry.runtime_data.voices = [withdrawn("b1", None)]
    library.account["b1"] = withdrawn("b1", None)
    client.account.tier = "creator"
    await later(hass, freezer, hours=1)
    assert await notices(hass) == {}
    client.account.tier = "free"
    await later(hass, freezer, days=1)
    assert (await notices(hass)).keys() == {("voice_denied", PACK)}
    client.account.tier = "creator"
    await later(hass, freezer, days=1)
    assert await notices(hass) == {}


@pytest.mark.parametrize("german", [True, False])
@pytest.mark.usefixtures("socket")
async def test_a_voice_that_its_owner_takes_back_says_until_when(
    hass,
    board,  # noqa: F811
    client,  # noqa: F811
    freezer,
    german,
):
    """HomeDarts asks for a voice of the library once a day, which is free, and says its last
    day like that of a default voice. After it, the voice is gone."""
    hass.config.language = "de" if german else "fr"
    client.voices = library = Library([])
    freezer.move_to("2027-02-01 12:00:00")
    client.entry.runtime_data.voices = [withdrawn("b1", None)]
    library.account["b1"] = withdrawn("b1", None)
    await later(hass, freezer, hours=1)
    assert await notices(hass) == {}
    # Once a day is enough.
    await later(hass, freezer, hours=1)
    assert (await notices(hass), library.looked) == ({}, ["b1"])
    until = datetime(2027, 3, 1, 12, tzinfo=UTC)
    library.account["b1"] = withdrawn("b1", int(until.timestamp()))
    await later(hass, freezer, days=1)
    [(which, one)] = (await notices(hass)).items()
    assert (which, library.looked) == (("voice_withdrawn", PACK), ["b1", "b1"])
    day = "01.03.2027" if german else "2027-03-01"
    assert one.translation_placeholders["date"] == day
    # The settings show it in the list and beside the pack, and nobody follows it.
    engines = await async_voice_engines(hass, "de")
    voices = next(one["voices"] for one in engines if one["account"])
    [brian] = [voice for voice in voices if voice["voice"] == "b1"]
    assert (brian["until"], brian["successor"]) == ("2027-03-01", None)
    assert recipe_of(board.folder / PACK)["until"] == "2027-03-01"
    # Nobody asks for it any more then without a tap.
    freezer.move_to("2027-03-02 12:00:00")
    await later(hass, freezer, hours=1)
    assert (await notices(hass)).keys() == {("voice_gone", PACK)}
    client.asked.clear()
    await comes(hass, board, "Kim", 300)
    assert {asked["voice_id"] for asked in client.asked} == {"a1"}
