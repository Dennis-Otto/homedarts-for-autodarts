"""The sounds of a speaker: read once, from where a page may name them and nowhere else."""

import asyncio
import hashlib
from array import array
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import unquote

import pytest
from homeassistant.exceptions import HomeAssistantError
from homeassistant.setup import async_setup_component

from custom_components.homedarts import engines, speaker_sounds
from custom_components.homedarts.const import DOMAIN
from custom_components.homedarts.ffmpeg import SoundError
from custom_components.homedarts.mixing import RATE, milliseconds
from custom_components.homedarts.pack_files import Voice
from custom_components.homedarts.speaker_sounds import (
    UnknownSound,
    sounds_of,
)
from custom_components.homedarts.voice_budget import (
    PausedError,
    Refusal,
    VoiceRefusedError,
    books,
)

from .speaker_helpers import stand_in_ffmpeg, tone_file
from .test_voices import Engine

PACK = "/media/local/homedarts/voices/show"


@pytest.fixture
async def media(hass, tmp_path) -> Path:
    hass.config.media_dirs = {"local": str(tmp_path / "media")}
    stand_in_ffmpeg(hass, tmp_path)
    assert await async_setup_component(hass, DOMAIN, {})
    folder = tmp_path / "media" / "homedarts"
    pack = folder / "voices" / "show"
    pack.mkdir(parents=True)
    (pack / "180.wav").write_bytes(tone_file(400, 0.05))
    (pack / "ä 1.wav").write_bytes(tone_file(200))
    (pack / "recipe.txt").write_bytes(tone_file(100))
    (folder.parent / "private.wav").write_bytes(tone_file(100))
    return folder


async def test_a_sound_is_read_once(hass, media):
    sounds = sounds_of(hass)
    real = asyncio.create_subprocess_exec
    with patch.object(asyncio, "create_subprocess_exec", side_effect=real) as started:
        first, second = await asyncio.gather(
            sounds.async_file(f"{PACK}/180.wav", even=True),
            sounds.async_file(f"{PACK}/180.wav", even=True),
        )
        assert first is second
        assert await sounds.async_file(f"{PACK}/180.wav", even=True) is first
        assert started.call_count == 1
        # As its maker wanted it, for a pack that nobody recorded here.
        quiet = await sounds.async_file(f"{PACK}/180.wav", even=False)
        assert max(quiet) < max(first)
        assert started.call_count == 2
    assert milliseconds(len(first)) == pytest.approx(400, abs=2)
    # Only the formats that a sound may have, and nothing from the network.
    order = started.call_args.args
    assert order[order.index("-protocol_whitelist") + 1] == "file,pipe,cache"
    assert "hls" not in order[order.index("-format_whitelist") + 1]


async def test_an_address_of_the_page_has_its_letters_written_out(hass, media):
    address = "/media/local/homedarts/voices/show/%C3%A4%201.wav?v=2"
    samples = await sounds_of(hass).async_file(address)
    assert milliseconds(len(samples)) == 200


@pytest.mark.parametrize(
    "address",
    [
        "/media/local/homedarts/voices/show/gone.wav",
        "/media/local/homedarts/voices/show/recipe.txt",
        "/media/local/homedarts/voices/show",
        "/media/local/homedarts/../private.wav",
        "/media/local/homedarts/%2E%2E/private.wav",
        "/media/local/private.wav",
        "/media/other/homedarts/voices/show/180.wav",
        "/media/local/homedarts/%00.wav",
        "//[x/",
        "file:///etc/passwd",
        "https://example.org/180.wav",
    ],
)
async def test_nothing_else_of_the_computer_is_a_sound(hass, media, address):
    with pytest.raises(SoundError, match="No sound of the media folder"):
        await sounds_of(hass).async_file(address)


async def test_a_link_leads_nowhere_else_either(hass, media):
    link = media / "voices" / "show" / "link.wav"
    link.symlink_to(media.parent / "private.wav")
    with pytest.raises(SoundError):
        await sounds_of(hass).async_file(f"{PACK}/link.wav")


async def test_a_sound_that_comes_with_the_cards_has_a_name(
    hass, media, monkeypatch, tmp_path
):
    shipped = tmp_path / "frontend"
    shipped.mkdir()
    (shipped / "boom.wav").write_bytes(tone_file(500))
    (shipped / "card.js").write_bytes(tone_file(500))
    monkeypatch.setattr(speaker_sounds, "FRONTEND", shipped)
    samples = await sounds_of(hass).async_file("boom.wav")
    assert milliseconds(len(samples)) == 500
    for name in ("card.js", "gone.wav", "..", ""):
        with pytest.raises(SoundError):
            await sounds_of(hass).async_file(name)


@pytest.mark.parametrize("crowd", ["laugh", "groan", "applause", "hush"])
def test_the_crowd_of_a_saying_is_heard_there_too(crowd):
    """The page names it so, see reactionFile in caller-voice.js."""
    assert speaker_sounds._inside("", None, f"crowd-{crowd}.mp3").is_file()


async def test_without_a_media_folder_there_is_no_file(hass, media):
    hass.config.media_dirs = {}
    with pytest.raises(SoundError):
        await sounds_of(hass).async_file(f"{PACK}/180.wav")


async def test_a_file_that_somebody_replaces_gets_its_new_sound(hass, media):
    """Such as another film under the same name."""
    sounds = sounds_of(hass)
    first = await sounds.async_file(f"{PACK}/180.wav")
    (media / "voices" / "show" / "180.wav").write_bytes(tone_file(700))
    second = await sounds.async_file(f"{PACK}/180.wav")
    assert [milliseconds(len(one)) for one in (first, second)] == [400, 700]
    (media / "voices" / "show" / "180.wav").unlink()
    with pytest.raises(SoundError):
        await sounds.async_file(f"{PACK}/180.wav")


async def test_what_a_page_brings_is_known_by_what_it_is(hass, media):
    sounds = sounds_of(hass)
    data = tone_file(300)
    name = await sounds.async_bring(data)
    assert name == hashlib.sha256(data).hexdigest()
    assert milliseconds(len(await sounds.async_brought(name))) == 300
    with pytest.raises(UnknownSound):
        await sounds.async_brought("0" * 64)
    with pytest.raises(SoundError, match="Invalid data"):
        await sounds.async_bring(b"no sound")


async def test_the_sounds_that_nobody_needed_for_long_make_room(hass, media):
    sounds = sounds_of(hass)
    with patch.object(speaker_sounds, "_MOST", RATE // 2):
        old = await sounds.async_bring(tone_file(300))
        await sounds.async_file(f"{PACK}/180.wav")
        with pytest.raises(UnknownSound):
            await sounds.async_brought(old)
        # The last one stays, whatever its size.
        large = await sounds.async_bring(tone_file(900))
        assert len(await sounds.async_brought(large)) > RATE // 2


async def test_a_computer_without_ffmpeg_says_so(hass, media):
    hass.data["ffmpeg"] = SimpleNamespace(binary="/nowhere/ffmpeg")
    with pytest.raises(SoundError, match="FFmpeg doesn't start"):
        await sounds_of(hass).async_file(f"{PACK}/180.wav")


async def test_a_sound_that_takes_too_long_is_none(hass, media, tmp_path):
    program = tmp_path / "slow"
    program.write_text("#!/bin/sh\nexec sleep 60\n")
    program.chmod(0o755)
    hass.data["ffmpeg"] = SimpleNamespace(binary=str(program))
    with (
        patch.object(speaker_sounds, "_PATIENCE", 0.05),
        pytest.raises(SoundError, match="took too long"),
    ):
        await sounds_of(hass).async_file(f"{PACK}/180.wav")


async def test_half_a_sound_is_none(hass, media, tmp_path):
    """What FFmpeg has written before it broke off isn't played as if it were all of it."""
    program = tmp_path / "broken"
    program.write_text("#!/bin/sh\nprintf half; echo Broken pipe >&2; exit 1\n")
    program.chmod(0o755)
    hass.data["ffmpeg"] = SimpleNamespace(binary=str(program))
    with pytest.raises(SoundError, match="No sound: Broken pipe"):
        await sounds_of(hass).async_file(f"{PACK}/180.wav")


async def test_a_program_that_ends_by_itself_is_no_fault(hass, media):
    """It may be over just before it is stopped."""

    class Over:
        returncode = None

        async def communicate(self, data):
            raise TimeoutError

        def kill(self):
            raise ProcessLookupError

    async def start(*args, **kwargs):
        return Over()

    with (
        patch.object(asyncio, "create_subprocess_exec", start),
        pytest.raises(SoundError, match="took too long"),
    ):
        await sounds_of(hass).async_file(f"{PACK}/180.wav")


# -- words --------------------------------------------------------------------------


async def spent(hass) -> float:
    return (await books(hass).async_of("tts.cloud")).spent


@pytest.fixture
def engine(hass):
    """An engine of Home Assistant, which speaks German and English."""
    with Engine("wav") as engine:
        engine.supported_languages = ["de-DE", "en-GB"]

        async def audio(hass, source):
            engine.rendered.append(source)
            return "wav", tone_file(250)

        engine.module.async_get_media_source_audio = audio
        hass.states.async_set("tts.piper", "unknown")
        hass.states.async_set("tts.cloud", "unknown")
        yield engine


async def test_words_are_said_once_by_the_engine_that_somebody_chose(
    hass, media, engine
):
    sounds = sounds_of(hass)
    for _ in range(2):
        samples = await sounds.async_words("Du brauchst 40", "de", "tts.piper", None)
        assert isinstance(samples, array)
        assert milliseconds(len(samples)) == pytest.approx(250, abs=2)
    asked = [(one["engine"], one["language"]) for one in engine.asked]
    assert asked == [("tts.piper", "de-DE")]


async def test_the_limit_of_the_month_holds_for_words(hass, media, engine, caplog):
    """Whoever controls the board decides what is said, but not what it costs."""
    sounds = sounds_of(hass)
    await books(hass).async_allow("tts.cloud", limit=25)

    async def say(words: str) -> None:
        await sounds.async_words(words, "de", "tts.cloud", None)

    for words in ("Zehn Tiere", "Zehn Tiere", "Zehn Pfeil"):
        await say(words)
    for words in ("Noch zehn!", "Und zehn!!"):
        with pytest.raises(PausedError):
            await say(words)
    assert (len(engine.rendered), await spent(hass)) == (2, 20)
    assert caplog.text.count("The caller says no more words") == 1
    # What it has said before is there all the same, and five more fit.
    await say("Zehn Tiere")
    await say("Fünf!")
    assert (len(engine.rendered), await spent(hass)) == (3, 25)
    # Once there is room again, the log hears of the next end, too.
    await books(hass).async_allow("tts.cloud", limit=30)
    await say("Sechs")
    with pytest.raises(PausedError):
        await say("Sieben")
    assert caplog.text.count("The caller says no more words") == 2


async def test_without_a_limit_a_few_words_are_all(hass, media, engine):
    sounds = sounds_of(hass)
    await sounds.async_words("a" * 300, "de", "tts.cloud", None)
    with pytest.raises(PausedError):
        await sounds.async_words("b" * 300, "de", "tts.cloud", None)
    # And an engine at home has none.
    with patch.object(engines, "async_at_home", return_value=True):
        await sounds.async_words("b" * 300, "de", "tts.piper", None)
    assert await spent(hass) == 300


class Clock:
    """The clock of the loop, which a test sets ahead."""

    def __init__(self, hass, monkeypatch) -> None:
        self.ahead, real = 0, hass.loop.time
        monkeypatch.setattr(hass.loop, "time", lambda: real() + self.ahead)


def out_of_reach() -> HomeAssistantError:
    """What an engine says without the internet."""
    err = HomeAssistantError("Nobody answers")
    err.__cause__ = ConnectionError("no route")
    return err


async def test_an_engine_that_hangs_holds_up_one_call_and_is_back_by_itself(
    hass, media, engine, monkeypatch
):
    """An answer that never comes holds up whoever asks first, and nobody after that,
    however many names there are, until the engine speaks again."""
    sounds, clock, answers = sounds_of(hass), Clock(hass, monkeypatch), asyncio.Event()

    async def audio(hass, source):
        engine.rendered.append(unquote(source).split("message=")[1])
        await answers.wait()
        return "wav", tone_file(250)

    engine.module.async_get_media_source_audio = audio

    async def says(name: str) -> bool | None:
        """Whether somebody hears a name, None for one that takes too long."""
        try:
            async with asyncio.timeout(0.2):
                return bool(await sounds.async_words(name, "de", "tts.cloud", None))
        except TimeoutError:
            return None
        except SoundError:
            return False

    assert await says("Alex") is None
    # Nobody waits for the same name, nor for another one, or asks for it meanwhile.
    assert [await says(name) for name in ("Alex", "Robin", "Alex")] == [False] * 3
    assert engine.rendered == ["Alex"]
    # The engine gives up. One question follows the other, and nobody waits for it.
    monkeypatch.setattr(engines, "PATIENCE", 0.01)
    clock.ahead += 61
    await hass.async_block_till_done(wait_background_tasks=True)
    assert await says("Robin") is False
    assert engine.rendered == ["Alex"]
    clock.ahead += 11
    assert await says("Robin") is False
    await asyncio.sleep(0.05)
    assert engine.rendered == ["Alex", "Robin"]
    assert await spent(hass) == 9
    # It speaks again: what it was asked for is there for the next call, and a new name is
    # waited for as before.
    answers.set()
    clock.ahead += 21
    assert await says("Alex") is False
    await hass.async_block_till_done(wait_background_tasks=True)
    assert [await says(name) for name in ("Alex", "Robin", "Kim")] == [True] * 3
    assert engine.rendered == ["Alex", "Robin", "Alex", "Robin", "Kim"]


async def test_an_engine_that_is_out_of_reach_is_asked_ever_less_often(
    hass, media, engine, monkeypatch
):
    """Every question counts in the month: an evening without internet leaves enough for
    the next one."""
    sounds, clock = sounds_of(hass), Clock(hass, monkeypatch)
    speaks = engine.module.async_get_media_source_audio

    async def fails(hass, source):
        engine.rendered.append(source)
        raise out_of_reach()

    async def evening(chosen: str) -> int:
        """How often four names are asked for in three hours, one every 20 seconds."""
        engine.rendered.clear()
        for turn in range(540):
            clock.ahead += 20
            name = ("Alex", "Robin", "Kim", "Toni")[turn % 4]
            with pytest.raises(HomeAssistantError):
                await sounds.async_words(name, "de", chosen, None)
        return len(engine.rendered)

    engine.module.async_get_media_source_audio = fails
    assert await evening("tts.cloud") < 45
    assert await spent(hass) < 200
    # Five minutes after it is back at the latest, so are the names, and the next fault
    # begins with a short rest.
    engine.module.async_get_media_source_audio = speaks
    clock.ahead += 301
    assert await sounds.async_words("Alex", "de", "tts.cloud", None)
    engine.module.async_get_media_source_audio = fails
    with pytest.raises(HomeAssistantError, match="Nobody answers"):
        await sounds.async_words("Robin", "de", "tts.cloud", None)
    engine.module.async_get_media_source_audio = speaks
    clock.ahead += 11
    assert await sounds.async_words("Robin", "de", "tts.cloud", None)
    # One at home costs nothing, so nobody waits long for it to come back.
    engine.module.async_get_media_source_audio = fails
    with patch.object(engines, "async_at_home", return_value=True):
        assert await evening("tts.piper") == 540


async def test_words_that_an_engine_refuses_leave_it_the_others(hass, media, engine):
    sounds = sounds_of(hass)
    speaks = engine.module.async_get_media_source_audio

    async def picky(hass, source):
        if "Rude" in source:
            engine.rendered.append(source)
            raise HomeAssistantError("I don't say that")
        return await speaks(hass, source)

    engine.module.async_get_media_source_audio = picky
    for _ in range(5):
        with pytest.raises(HomeAssistantError):
            await sounds.async_words("Rude", "de", "tts.cloud", None)
        assert await sounds.async_words("Robin", "de", "tts.cloud", None)
    # Each of the two was asked for once, and counted once.
    assert (len(engine.rendered), await spent(hass)) == (2, 9)


async def test_a_voice_that_its_provider_has_again_speaks_at_once(hass, media, engine):
    """Its rest is another one, which ends with the first sound that somebody hears."""
    sounds = sounds_of(hass)
    speaks = engine.module.async_get_media_source_audio

    async def refuses(hass, source):
        raise VoiceRefusedError(Refusal.GONE)

    engine.module.async_get_media_source_audio = refuses
    with pytest.raises(VoiceRefusedError):
        await sounds.async_words("Robin", "de", "tts.cloud", None)
    engine.module.async_get_media_source_audio = speaks
    await books(hass).async_note(Voice("tts.cloud", "de-DE"), None, None)
    assert await sounds.async_words("Robin", "de", "tts.cloud", None)


async def test_what_somebody_paid_for_is_kept_longest(hass, media, engine):
    sounds = sounds_of(hass)
    with patch.object(speaker_sounds, "_MOST", RATE):
        await sounds.async_words("Zehn", "de", "tts.cloud", None)
        for ms in (300, 400, 500):
            await sounds.async_bring(tone_file(ms))
        await sounds.async_words("Zehn", "de", "tts.cloud", None)
        assert len(engine.rendered) == 1
        # Nothing else is left to go.
        await sounds.async_bring(tone_file(950))
        await sounds.async_words("Zehn", "de", "tts.cloud", None)
        assert len(engine.rendered) == 2


@pytest.mark.parametrize(
    ("language", "chosen"), [("fr", "tts.piper"), ("de", "tts.gone"), ("de", None)]
)
async def test_without_an_engine_for_the_language_there_are_no_words(
    hass, media, engine, language, chosen
):
    with pytest.raises(SoundError, match="Nobody chose a voice"):
        await sounds_of(hass).async_words("Salut", language, chosen, "show")


@pytest.mark.parametrize(
    ("at_home", "speaks"), [(True, "tts.own"), (False, "tts.piper")]
)
async def test_a_pack_that_was_recorded_at_home_says_words_in_its_own_voice(
    hass, media, engine, at_home, speaks
):
    """One of a service that costs says none by itself: somebody has to choose it."""
    hass.states.async_set("tts.own", "unknown")
    # A voice of its own spelling, whatever it is asked for.
    ours = "en_US-ljspeech-high"
    mark = SimpleNamespace(voice=Voice("tts.own", "en-GB", ours))

    async def marked(hass, pack):
        return mark if pack == "show" else None

    async def home(hass, engine):
        return at_home

    with (
        patch.object(speaker_sounds, "async_mark", marked),
        patch.object(speaker_sounds, "async_at_home", home),
    ):
        await sounds_of(hass).async_words("40", "en", "tts.piper", "show")
    [asked] = engine.asked
    assert asked["engine"] == speaks
    [said] = engine.rendered
    assert unquote(said).endswith("message=40!" if at_home else "message=40")
    if at_home:
        assert asked["options"] == {"voice": ours}
