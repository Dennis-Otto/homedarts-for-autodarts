"""A voice of one's own at ElevenLabs, from nothing but a description: what is asked, what it
counts, and what the settings say when it doesn't work. No description ever reaches ElevenLabs
here: its client is a stand-in, see test_elevenlabs.py. The browser test does the same with the
client that Home Assistant installs."""

import asyncio
import base64
from types import SimpleNamespace

import pytest
from homeassistant.config_entries import ConfigEntryState

from custom_components.homedarts import elevenlabs, elevenlabs_make
from custom_components.homedarts.calls import phrases
from custom_components.homedarts.const import LANGUAGES
from custom_components.homedarts.elevenlabs import CONF_VOICE, async_rate
from custom_components.homedarts.engines import lacks_voices
from custom_components.homedarts.voice_budget import STORAGE_KEY, books

from .test_elevenlabs import (
    ELEVEN,
    ApiError,
    allows,
    client,  # noqa: F401
    in_all,
    seconds,  # noqa: F401
)
from .test_voice_recorder import (
    ask,
    board,  # noqa: F401
    commands,  # noqa: F401
    engine,  # noqa: F401
    record,
    told,  # noqa: F401
)
from .test_voices import recipe_of

WORDS = "Ein alter Schiedsrichter,\n rau und warm."
SAMPLE = 108
# What the expert says instead, who never gets excited.
EXPERT = 106
ASKED = {"language": "de", "engine": ELEVEN, "spoken": "de-DE", "words": WORDS}


def encoded(text: str) -> str:
    return base64.b64encode(text.encode()).decode()


class Maker:
    """What of the client makes voices: `bills` says what the head of an answer tells."""

    def __init__(self, bills=None) -> None:
        self.bills = bills or self.bills_all
        self.asked: list[dict] = []
        self.kept: list[dict] = []
        self.fails: Exception | None = None
        self.with_raw_response = SimpleNamespace(design=self.design)

    async def bills_all(self, text: str) -> dict[str, str]:
        return {"character-cost": str(len(text))}

    async def design(self, *, voice_description, model_id, text, seed, output_format):
        self.asked.append(
            {
                "description": voice_description,
                "model": model_id,
                "text": text,
                "seed": seed,
                "format": output_format,
            }
        )
        if self.fails:
            raise self.fails
        heads = await self.bills(text)
        count = len(self.asked)
        previews = [
            SimpleNamespace(
                generated_voice_id=f"{count}-{number}",
                audio_base_64=encoded(f"ID3 {count}-{number}"),
            )
            for number in range(3)
        ]
        return SimpleNamespace(headers=heads, data=SimpleNamespace(previews=previews))

    async def create(self, *, voice_name, voice_description, generated_voice_id):
        self.kept.append(
            {
                "name": voice_name,
                "description": voice_description,
                "id": generated_voice_id,
            }
        )
        if self.fails:
            raise self.fails
        return SimpleNamespace(
            voice_id=f"own{len(self.kept)}",
            name=voice_name,
            description=voice_description,
            labels=None,
            category="generated",
        )


@pytest.fixture
def maker(client):  # noqa: F811
    """ElevenLabs, with what makes voices."""
    client.text_to_voice = maker = Maker()
    client.account.voice_slots_used = 1
    client.account.voice_limit = 3
    return maker


async def eleven(socket) -> dict | None:
    """What the settings say of ElevenLabs."""
    answer = await ask(socket, "voice_engines", language="de")
    found = [one for one in answer["result"]["engines"] if one["account"]]
    return found[0] if found else None


async def spent(hass) -> float:
    return (await books(hass).async_of(ELEVEN)).spent


async def refused(socket, kind: str = "invent_voice", **message) -> str:
    """What the settings say in German when it doesn't work."""
    answer = await ask(socket, kind, **(message or ASKED | {"limit": 1_000}))
    assert answer["success"] is False, answer
    return answer["error"]["message"]


# -- three proposals ------------------------------------------------------------------------


async def test_three_proposals_for_a_description(
    hass, hass_ws_client, hass_storage, maker
):
    socket = await hass_ws_client(hass)
    before = await eleven(socket)
    assert before["makes"] == {
        "characters": SAMPLE,
        "ideas": {"expert": EXPERT},
        "longest": 800,
        "there": False,
    }
    assert (before["account"]["voices"], before["account"]["places"]) == (1, 3)
    # Nobody spends anything before somebody has said how much.
    assert "Setz zuerst ein Limit" in await refused(socket, **ASKED)
    assert maker.asked == []

    async def bills(text: str) -> dict[str, str]:
        # It is on the disk before ElevenLabs hears a word.
        [kept] = hass_storage[STORAGE_KEY]["data"].values()
        assert kept["spent"] == SAMPLE
        return {"Character-Cost": "120"}

    maker.bills = bills
    answer = await ask(socket, "invent_voice", **ASKED, limit=5_000)
    words = "Ein alter Schiedsrichter, rau und warm."
    sounds = [
        {"id": f"1-{number}", "type": "audio/mpeg", "audio": encoded(f"ID3 1-{number}")}
        for number in range(3)
    ]
    assert answer["result"] == {"words": words, "sounds": sounds}
    [asked] = maker.asked
    seed = asked.pop("seed")
    assert 0 <= seed < 2**31
    assert asked == {
        "description": f"Native German, standard German. Studio quality. {words}",
        "model": "eleven_ttv_v4",
        "text": (await phrases(hass, "de"))["voice_make_sample"],
        "format": "mp3_44100_128",
    }
    # What ElevenLabs says that it has cost holds.
    assert await spent(hass) == 120
    after = await eleven(socket)
    assert after["makes"]["there"] is True
    # The number is an answer to nothing else: the first recording still asks the rest.
    assert after["budget"] == {
        "engine": ELEVEN,
        "limit": 5_000,
        "spent": 120,
        "grows": None,
        "names": False,
        "show": 0,
    }
    # Three new ones are other ones, and need no limit once there is one.
    maker.bills = maker.bills_all
    assert (await ask(socket, "invent_voice", **ASKED))["success"] is True
    assert maker.asked[1]["seed"] != seed
    assert (await spent(hass), len(maker.asked)) == (120 + SAMPLE, 2)


async def test_an_expert_who_never_gets_excited_says_lines_of_his_own(
    hass, hass_ws_client, maker
):
    """A shout would make another voice of him, and what he says is what counts."""

    async def bills(text: str) -> dict[str, str]:
        return {}

    maker.bills = bills
    socket = await hass_ws_client(hass)
    asked = ASKED | {"idea": "expert"}
    assert (await ask(socket, "invent_voice", **asked, limit=EXPERT))["success"] is True
    assert maker.asked[0]["text"] == (
        "Ich habe alle Darts gezählt. Irgendwann waren es Schafe. "
        "Der Dart muss in die Scheibe. Neun Jahre Studium."
    )
    assert await spent(hass) == EXPERT


async def test_proposals_cost_the_same_whatever_voice_is_chosen(
    hass,
    hass_ws_client,
    client,  # noqa: F811
    maker,
):
    """Home Assistant speaks with a dear one of the library: no voice says the proposals."""
    dear = SimpleNamespace(rate=3, status="copied", enabled_in_library=True)
    client.entry.runtime_data.voices[0].sharing = dear
    hass.config_entries.async_update_entry(client.entry, options={CONF_VOICE: "b1"})
    assert await async_rate(hass, ELEVEN, None) == 3
    socket = await hass_ws_client(hass)
    [brian] = [one for one in (await eleven(socket))["voices"] if one["voice"] == "b1"]
    assert brian["rate"] == 3

    async def bills(text: str) -> dict[str, str]:
        return {}

    # Without a word of what it has cost, what was counted before holds.
    maker.bills = bills
    assert (await ask(socket, "invent_voice", **ASKED, limit=1_000))["success"] is True
    assert await spent(hass) == SAMPLE


async def test_a_double_tap_pays_once_and_whoever_comes_back_finds_them(
    hass, hass_ws_client, maker
):
    first, second = await hass_ws_client(hass), await hass_ws_client(hass)
    nothing = {"language": "de", "engine": ELEVEN}
    assert (await ask(first, "invented_voices", **nothing))["result"] is None
    goes_on, hears = asyncio.Event(), asyncio.Event()

    async def bills(text: str) -> dict[str, str]:
        hears.set()
        await goes_on.wait()
        return {}

    maker.bills = bills
    message = {"type": "homedarts/invent_voice", **ASKED, "limit": 1_000}
    await first.send_json_auto_id(message)
    await hears.wait()
    assert "arbeitet gerade schon" in await refused(second)
    keep = {**nothing, "proposal": "1-0", "name": "Ada"}
    assert "arbeitet gerade schon" in await refused(second, "keep_voice", **keep)
    assert (await eleven(second))["makes"]["there"] is True
    # The page is closed before they are there, and somebody opens the settings again.
    await first.close()
    await second.send_json_auto_id({"type": "homedarts/invented_voices", **nothing})
    goes_on.set()
    there = (await second.receive_json())["result"]
    assert [one["id"] for one in there["sounds"]] == ["1-0", "1-1", "1-2"]
    assert there["words"].startswith("Ein alter Schiedsrichter")
    # Without a word about the cost, what was counted before holds.
    assert (len(maker.asked), await spent(hass)) == (1, SAMPLE)


async def test_neither_the_limit_nor_the_account_is_overdrawn(
    hass,
    hass_ws_client,
    client,  # noqa: F811
    maker,
):
    socket = await hass_ws_client(hass)
    says = await refused(socket, **ASKED, limit=SAMPLE - 1)
    assert says.startswith("Dein Limit reicht in diesem Monat nicht mehr")
    client.account.character_count = 100_000 - SAMPLE + 1
    says = await refused(socket, **ASKED, limit=SAMPLE)
    assert says.startswith("In deinem Konto bei ElevenLabs ist nicht mehr genug")
    assert (maker.asked, await spent(hass)) == ([], 0)


NOTHING = "Es wurde nichts gezählt."


@pytest.mark.parametrize(
    ("err", "says", "counts"),
    [
        (ApiError(403, code="insufficient_permissions"), "die Rechte dafür", 0),
        (ApiError(401, status="missing_permissions"), "Voice Generation", 0),
        (ApiError(402, code="paid_plan_required"), "lässt dein Konto", 0),
        (ApiError(403, code="subscription_required"), "lässt dein Konto", 0),
        (ApiError(403, code="feature_not_available"), "lässt dein Konto", 0),
        (ApiError(400, code="voice_limit_reached"), "Plätze für eigene Stimmen", 0),
        (ApiError(402, code="quota_exceeded"), "nicht mehr genug", 0),
        (ApiError(401, code="invalid_api_key"), "nimmt den Schlüssel nicht", 0),
        # Whatever else happens may have cost something, unless ElevenLabs says what.
        (ApiError(400, message="Not this one"), "Not this one", SAMPLE),
        (ApiError(500, cost=7), "ElevenLabs answers with 500", 7),
        (TimeoutError(), "nicht rechtzeitig", SAMPLE),
        (OSError("No way there"), "No way there", SAMPLE),
    ],
)
async def test_what_goes_wrong_is_said_in_words(
    hass, hass_ws_client, maker, err, says, counts
):
    socket = await hass_ws_client(hass)
    maker.fails = err
    said = await refused(socket)
    assert says in said
    assert (await spent(hass), len(maker.asked)) == (counts, 1)
    if NOTHING in said:
        assert counts == 0
    # There are none to choose from, and the next tap may ask again.
    assert (await eleven(socket))["makes"]["there"] is False
    maker.fails = None
    assert (await ask(socket, "invent_voice", **ASKED))["success"] is True


@pytest.mark.parametrize(
    "answer",
    [
        None,
        SimpleNamespace(headers=None, data=None),
        SimpleNamespace(headers={}, data=SimpleNamespace(previews=[])),
        SimpleNamespace(headers={}, data=SimpleNamespace(previews="three")),
        SimpleNamespace(
            headers={},
            data=SimpleNamespace(
                previews=[
                    None,
                    SimpleNamespace(generated_voice_id="1", audio_base_64="no sound"),
                    SimpleNamespace(generated_voice_id="2", audio_base_64=""),
                    SimpleNamespace(generated_voice_id="3", audio_base_64=None),
                    SimpleNamespace(generated_voice_id="", audio_base_64="SUQz"),
                    SimpleNamespace(generated_voice_id=4, audio_base_64="SUQz"),
                ]
            ),
        ),
    ],
)
async def test_an_answer_without_a_voice_is_none(hass, hass_ws_client, maker, answer):
    async def design(**how):
        return answer

    maker.with_raw_response.design = design
    socket = await hass_ws_client(hass)
    assert "versteht die Antwort von ElevenLabs nicht" in await refused(socket)
    # It has done something, and nobody knows what that has cost.
    assert await spent(hass) == SAMPLE


async def test_a_client_that_looks_different_is_asked_for_nothing(
    hass,
    hass_ws_client,
    client,  # noqa: F811
    maker,
):
    socket = await hass_ws_client(hass)
    calls = []
    unable = "Mit dieser Version von Home Assistant kann HomeDarts keine Stimme"
    # One that wants something else, and one that gives something else.
    maker.with_raw_response.design = lambda text: calls.append(text)
    assert (await refused(socket)).startswith(unable)
    maker.with_raw_response.design = lambda **how: SimpleNamespace(headers={})
    assert (await refused(socket)).startswith(unable)
    assert (calls, await spent(hass)) == ([], 0)
    odd = [
        SimpleNamespace(),
        SimpleNamespace(with_raw_response=None, create=maker.create),
        SimpleNamespace(with_raw_response=maker.with_raw_response),
    ]
    for client.text_to_voice in odd:
        assert (await eleven(socket))["makes"] is None
        assert (await refused(socket)).startswith(unable)
    # Nor is one that has gone since the page was opened.
    client.text_to_voice = maker
    client.entry.mock_state(hass, ConfigEntryState.SETUP_RETRY)
    assert (await refused(socket)).startswith(unable)


@pytest.mark.expected_errors
async def test_only_whoever_may_record_invents_a_voice(
    hass, hass_ws_client, hass_read_only_access_token, maker
):
    guest = await hass_ws_client(hass, hass_read_only_access_token)
    which = {"language": "de", "engine": ELEVEN}
    keep = {**which, "proposal": "1-0", "name": "Ada"}
    for kind, message in (
        ("invent_voice", ASKED),
        ("invented_voices", which),
        ("keep_voice", keep),
    ):
        answer = await ask(guest, kind, **message)
        assert answer["error"]["code"] == "unauthorized"
    socket = await hass_ws_client(hass)
    for kind, message in (
        ("invent_voice", ASKED | {"words": " \n "}),
        # Signs that nobody sees describe nobody, and would cost as much as a voice.
        ("invent_voice", ASKED | {"words": "\u200b\u2060 !?"}),
        ("invent_voice", ASKED | {"words": "a" * 801}),
        ("invent_voice", ASKED | {"engine": "light.lamp"}),
        ("invent_voice", ASKED | {"limit": -1}),
        ("keep_voice", keep | {"name": "  "}),
        ("keep_voice", keep | {"name": "a" * 61}),
        # The page names one of the ideas with lines of their own, and never what a voice says.
        ("invent_voice", ASKED | {"idea": "host"}),
        ("invent_voice", ASKED | {"idea": "Wirf doch!"}),
    ):
        answer = await ask(socket, kind, **message)
        assert answer["error"]["code"] == "invalid_format", message
    assert (maker.asked, maker.kept) == ([], [])


async def test_each_language_has_a_sentence_and_a_beginning(hass):
    """ElevenLabs takes 100 to 1,000 characters for a sample, and 1,000 for a description."""
    for language in LANGUAGES:
        said = await phrases(hass, language)
        sample, dry = said["voice_make_sample"], said["voice_make_sample_expert"]
        assert 100 <= len(sample) <= 200, language
        assert 100 <= len(dry) <= 200, language
        assert not set("[!") & set(dry), language
        assert sample.index("! [shouts] ") < sample.index("! [whispers] "), language
        assert "Alex" in sample
        words = f"{elevenlabs_make._NATIVE[language]} {elevenlabs_make._QUALITY} "
        assert len(words) + elevenlabs_make.DESCRIBED <= 1_000


# -- one of them stays ----------------------------------------------------------------------


@pytest.mark.usefixtures("told")
async def test_the_one_that_stays_speaks_at_once(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    engine,  # noqa: F811
    maker,
):
    socket = await hass_ws_client(hass)
    await ask(socket, "invent_voice", **ASKED, limit=50_000)
    keep = {"language": "de", "engine": ELEVEN, "proposal": "1-1", "name": " Ada "}
    # Only what somebody has just heard can stay.
    says = await refused(socket, "keep_voice", **keep | {"proposal": "b1"})
    assert says.startswith("Diese drei gibt es bei ElevenLabs nicht mehr")
    assert (await ask(socket, "keep_voice", **keep))["result"] == {"voice": "own1"}
    described = maker.asked[0]["description"]
    assert maker.kept == [{"name": "Ada", "description": described, "id": "1-1"}]
    # Keeping one counts nothing.
    assert await spent(hass) == SAMPLE
    now = await eleven(socket)
    assert now["makes"]["there"] is False
    [ada] = [one for one in now["voices"] if one["voice"] == "own1"]
    assert (ada["name"], ada["until"], ada.get("recorded")) == ("Ada", None, None)
    assert "whisper" in ada["moods"]
    # Home Assistant doesn't know it before it starts anew, and it speaks all the same.
    voice = {"engine": ELEVEN, "language": "de", "voice": "own1", "name": "Ada"}
    voice["model"] = "eleven_v4"
    end = await record(hass, socket, voice=voice, budget=allows(50_000))
    assert (end["pack"], end["state"]) == ("Ada de", "done")
    assert {asked["voice_id"] for asked in client.asked} == {"own1"}
    assert recipe_of(board.folder / "Ada de")["voice"] == "own1"
    # It belongs to this account alone.
    assert elevenlabs.in_library(hass, ELEVEN, "own1") is False
    # A second one stands beside it.
    await ask(socket, "invent_voice", **ASKED)
    second = keep | {"proposal": "2-0", "name": "Bo"}
    assert (await ask(socket, "keep_voice", **second))["result"] == {"voice": "own2"}
    names = {one["voice"]: one["name"] for one in (await eleven(socket))["voices"]}
    assert (names["own1"], names["own2"]) == ("Ada", "Bo")
    # Once its integration has started anew, Home Assistant tells them itself.
    client.entry.runtime_data = SimpleNamespace(client=client, voices=[])
    engine.voices["de"] = ["a1", "own1"]
    names = {one["voice"]: one["name"] for one in (await eleven(socket))["voices"]}
    assert names == {"a1": "a1", "own1": "own1"}


async def test_an_account_without_a_voice_gets_its_first_one(
    hass,
    hass_ws_client,
    client,  # noqa: F811
    engine,  # noqa: F811
    maker,
):
    """As a free one once ElevenLabs has switched its default voices off."""
    socket = await hass_ws_client(hass)
    engine.voices["de"] = []
    client.entry.runtime_data.voices = []
    empty = await eleven(socket)
    assert (empty["voices"], lacks_voices(hass)) == ([], True)
    assert empty["makes"]["characters"] == SAMPLE
    # What a whole voice counts is there as well, for the limit to begin with.
    assert in_all(empty["characters"]["lively"]) > 4_000
    await ask(socket, "invent_voice", **ASKED, limit=5_000)
    keep = {"language": "de", "engine": ELEVEN, "proposal": "1-2", "name": "Ada"}
    await ask(socket, "keep_voice", **keep)
    now = await eleven(socket)
    assert [one["voice"] for one in now["voices"]] == ["own1"]
    assert lacks_voices(hass) is False


@pytest.mark.parametrize(
    ("err", "says", "stay"),
    [
        (ApiError(403, code="insufficient_permissions"), "die Rechte dafür", True),
        (ApiError(400, code="voice_limit_reached"), "Lösch dort zuerst eine", True),
        (ApiError(503, message="Busy"), "Busy", True),
        (ApiError(404, message="Nothing"), "Lass dir drei neue machen", False),
        (ApiError(400, code="voice_not_found"), "Lass dir drei neue machen", False),
    ],
)
async def test_one_that_can_not_stay_says_why(
    hass, hass_ws_client, maker, err, says, stay
):
    socket = await hass_ws_client(hass)
    await ask(socket, "invent_voice", **ASKED, limit=5_000)
    maker.fails = err
    keep = {"language": "de", "engine": ELEVEN, "proposal": "1-1", "name": "Ada"}
    assert says in await refused(socket, "keep_voice", **keep)
    # What is paid for is still there, as long as ElevenLabs has it.
    assert (await eleven(socket))["makes"]["there"] is stay
    assert await spent(hass) == SAMPLE


@pytest.mark.parametrize(
    "kept", [None, SimpleNamespace(), SimpleNamespace(voice_id="")]
)
async def test_a_voice_without_an_identifier_is_none(hass, hass_ws_client, maker, kept):
    async def create(**how):
        return kept

    maker.create = create
    socket = await hass_ws_client(hass)
    await ask(socket, "invent_voice", **ASKED, limit=5_000)
    keep = {"language": "de", "engine": ELEVEN, "proposal": "1-1", "name": "Ada"}
    says = await refused(socket, "keep_voice", **keep)
    assert says.startswith("HomeDarts versteht die Antwort von ElevenLabs nicht")
    assert len((await eleven(socket))["voices"]) == 2


async def test_a_voice_without_a_name_goes_by_its_identifier(hass, client):  # noqa: F811
    elevenlabs.add_voice(hass, ELEVEN, SimpleNamespace(voice_id="own1"))
    assert elevenlabs.added(hass, ELEVEN) == {"own1": "own1"}
