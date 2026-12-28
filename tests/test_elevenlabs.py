"""ElevenLabs through Home Assistant's own integration: what is used of it, with which
settings each call is asked for, what the account tells, and a pack that grows within a
limit. No sentence ever reaches ElevenLabs here: its client is a stand-in."""

import ast
import json
import math
import time
from contextlib import asynccontextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import homeassistant.components
import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import MockConfigEntry

from custom_components.homedarts import elevenlabs, voice_recorder
from custom_components.homedarts.elevenlabs import OutOfCreditsError, explained
from custom_components.homedarts.moods import EXPRESSIVE, Mood, ways
from custom_components.homedarts.pack_files import MARK, read_recipe
from custom_components.homedarts.pack_names import TONES
from custom_components.homedarts.sayings import OFF, OFTEN
from custom_components.homedarts.voice_budget import books

from .test_voice_recorder import (
    ask,
    board,  # noqa: F401
    commands,  # noqa: F401
    engine,  # noqa: F401
    names_of,
    played,
    record,
    spoken,
    told,  # noqa: F401
)
from .test_voices import recipe_of, words

ELEVEN = "tts.elevenlabs"
SOURCE = Path(homeassistant.components.__path__[0]) / "elevenlabs"
VOICE = {
    "engine": ELEVEN,
    "language": "de",
    "voice": "b1",
    "name": "Brian",
    "model": "eleven_v4",
}
PACK = "Brian de"
# The names of the two players, in each tone of this voice.
NAMES = 2 * len(TONES)


def allows(limit: int, *, grows: bool = False, names: bool = True) -> dict:
    """What somebody says yes to in the settings."""
    return {"limit": limit, "grows": grows, "names": names}


def in_all(counts: dict[str, int]) -> int:
    """How many characters some sentences have, of which the page gets how many there are of
    each length."""
    return sum(int(length) * many for length, many in counts.items())


class ApiError(Exception):
    """An error of its client, with what the server says."""

    def __init__(
        self, status_code: int, cost: float | None = None, **detail: str
    ) -> None:
        super().__init__(f"headers: ..., status_code: {status_code}")
        self.status_code = status_code
        self.headers = {} if cost is None else {"character-cost": str(cost)}
        self.body = {"detail": detail}


class Client:
    """The client that Home Assistant's integration keeps."""

    def __init__(self) -> None:
        self.asked: list[dict] = []
        self.credits: float | None = None
        self.account = SimpleNamespace(
            character_limit=100_000,
            character_count=1_800,
            next_character_count_reset_unix=1_800_000_000,
            max_credit_limit_extension=0,
        )
        self.told = [
            SimpleNamespace(model_id="eleven_multilingual_v2", name="Multilingual"),
            SimpleNamespace(
                model_id="eleven_v4_turbo",
                name="Eleven v4 Turbo",
                model_rates=SimpleNamespace(character_cost_multiplier=0.4),
            ),
            SimpleNamespace(model_id="eleven_v4", name=None, model_rates=None),
        ]
        self.text_to_speech = SimpleNamespace(
            convert=self.convert,
            with_raw_response=SimpleNamespace(convert=self.convert_raw),
        )
        self.models = SimpleNamespace(list=self.list_models)
        self.user = SimpleNamespace(subscription=SimpleNamespace(get=self.get))

    async def convert(self, voice_id: str, **how):
        self.asked.append({"voice_id": voice_id, **how})
        if self.credits is not None:
            self.credits -= len(how["text"])
            if self.credits < 0:
                raise ApiError(402, code="insufficient_credits", message="No credits")
        for part in (b"ID3 ", how["text"].encode()):
            yield part

    def heads(self, text: str) -> dict[str, str]:
        """The head of an answer, with what the sentence has cost: as much as the account
        says of its model."""
        models = {one.model_id: one for one in self.told or ()}
        model = models.get(self.asked[-1]["model_id"]) if self.asked else None
        rates = getattr(model, "model_rates", None)
        each = getattr(rates, "character_cost_multiplier", 1)
        cost = math.ceil(round(each * len(text), 6))
        return {"content-type": "audio/mpeg", "character-cost": str(cost)}

    @asynccontextmanager
    async def convert_raw(self, voice_id: str, **how):
        """The same with the head of the answer."""
        parts = [part async for part in self.text_to_speech.convert(voice_id, **how)]

        async def data():
            for part in parts:
                yield part

        yield SimpleNamespace(headers=self.heads(how["text"]), data=data())

    async def list_models(self):
        if self.told is None:
            raise ApiError(403, code="insufficient_permissions")
        return self.told

    async def get(self):
        if self.account is None:
            raise ApiError(403, code="insufficient_permissions")
        return self.account

    @property
    def texts(self) -> list[str]:
        return [asked["text"] for asked in self.asked]


@pytest.fixture(autouse=True)
async def seconds(hass):
    """The date may jump in a test, and what counts seconds goes on: else every connection
    and every timeout would be over at once."""

    def now() -> float:
        return time.clock_gettime(time.CLOCK_MONOTONIC)

    with patch.object(hass.loop, "time", now):
        yield


@pytest.fixture
def client(hass, engine):  # noqa: F811
    """ElevenLabs as Home Assistant has it once somebody connected it."""
    client = Client()
    entry = MockConfigEntry(domain="elevenlabs", state=ConfigEntryState.LOADED)
    entry.add_to_hass(hass)
    entry.runtime_data = SimpleNamespace(
        client=client,
        voices=[
            SimpleNamespace(
                voice_id="b1",
                name="Brian",
                description=None,
                labels={"use_case": "sports commentary"},
            ),
            SimpleNamespace(voice_id="new", name="New", description="", labels=None),
        ],
    )
    er.async_get(hass).async_get_or_create(
        "tts", "elevenlabs", "1", suggested_object_id="elevenlabs", config_entry=entry
    )
    hass.states.async_set(ELEVEN, "unknown", {"friendly_name": "ElevenLabs TTS"})
    engine.supported_languages = ["de", "en"]
    engine.voices["de"] = ["a1", "b1"]
    engine.options = ["voice", "model"]
    client.entry = entry
    yield client
    # Nothing of the integration itself was ever loaded.
    entry.mock_state(hass, ConfigEntryState.NOT_LOADED)


# -- what Home Assistant has ---------------------------------------------------------


def classes(file: str) -> dict[str, ast.ClassDef]:
    tree = ast.parse((SOURCE / file).read_text("utf-8"))
    return {node.name: node for node in tree.body if isinstance(node, ast.ClassDef)}


def test_home_assistant_keeps_the_client_where_it_is_looked_for():
    """Nobody promised it: this fails with the Home Assistant that changes it, long
    before a user has it. Until it is mended, every call goes through the engine."""
    fields = {
        node.target.id: ast.unparse(node.annotation)
        for node in classes("__init__.py")["ElevenLabsData"].body
        if isinstance(node, ast.AnnAssign)
    }
    assert fields["client"] == "AsyncElevenLabs"
    assert fields["voices"] == "list[Voice]"
    setup = (SOURCE / "__init__.py").read_text("utf-8")
    assert "entry.runtime_data = ElevenLabsData(" in setup
    # What the integration asks of the client, and so do we.
    speech = (SOURCE / "tts.py").read_text("utf-8")
    calls = [
        node
        for node in ast.walk(ast.parse(speech))
        if isinstance(node, ast.Call)
        and ast.unparse(node.func) == "self._client.text_to_speech.convert"
    ]
    assert {word.arg for word in calls[0].keywords} == {
        *("text", "voice_id", "voice_settings", "model_id"),
    }
    # Without a voice, it speaks with the one of its options.
    assert "default_voice_id = config_entry.options[CONF_VOICE]" in speech
    assert (
        f'CONF_VOICE = "{elevenlabs.CONF_VOICE}"' in (SOURCE / "const.py").read_text()
    )
    assert "await client.models.list()" in setup
    assert "await client.voices.get_all()" in setup


def test_home_assistant_takes_the_voice_and_the_model_with_each_sentence():
    """What is left where the client is not to be had."""
    [options] = [
        ast.unparse(node.value)
        for node in classes("tts.py")["ElevenLabsTTSEntity"].body
        if isinstance(node, ast.Assign)
        and ast.unparse(node.targets[0]) == "_attr_supported_options"
    ]
    assert "VOICE" in options and "MODEL" in options
    manifest = json.loads((SOURCE / "manifest.json").read_text("utf-8"))
    assert manifest["domain"] == "elevenlabs" and manifest["config_flow"] is True


# -- the choice ----------------------------------------------------------------------


async def test_the_settings_show_what_the_account_has(hass, hass_ws_client, client):
    socket = await hass_ws_client(hass)
    answer = await ask(socket, "voice_engines", language="de")
    [eleven] = [
        one for one in answer["result"]["engines"] if one["platform"] == "elevenlabs"
    ]
    assert (eleven["name"], eleven["at_home"]) == ("ElevenLabs", False)
    assert eleven["account"] == {
        "models": [
            {"id": "eleven_v4", "name": "Eleven v4", "price": 1.0},
            {"id": "eleven_v4_turbo", "name": "Eleven v4 Turbo", "price": 0.4},
        ],
        "left": 98_200,
        "limit": 100_000,
        "resets": 1_800_000_000,
        "extends": False,
        "voices": None,
        "places": None,
        # The key doesn't have to tell the plan.
        "paid": None,
    }
    assert (eleven["costs"], eleven["budget"]["limit"]) == (True, None)
    # The one for announcers first, by its labels, and every mood in each.
    assert [(one["voice"], one["announcer"]) for one in eleven["voices"]] == [
        ("b1", True),
        ("a1", False),
    ]
    assert eleven["voices"][0]["moods"] == list(Mood)
    costs = {one: in_all(counts) for one, counts in eleven["characters"].items()}
    assert 4_000 < costs["sober"] < costs["lively"] < costs["party"] < 16_000
    # Nobody asked it to say anything.
    assert client.asked == []
    # An account that goes on after its credits, for money, says so.
    for extension in (5_000, "unlimited"):
        client.account.max_credit_limit_extension = extension
        assert (await elevenlabs.async_account(hass, ELEVEN)).extends is True


async def test_a_key_that_may_ask_for_nothing_is_no_obstacle(
    hass, hass_ws_client, client
):
    client.account = client.told = None
    account = await elevenlabs.async_account(hass, ELEVEN)
    assert [model.id for model in account.models] == list(EXPRESSIVE)
    assert (account.left, account.limit, account.resets) == (None, None, None)
    # Nor is an answer without a date, or without numbers.
    client.account = SimpleNamespace(character_limit=5, character_count=9)
    account = await elevenlabs.async_account(hass, ELEVEN)
    assert (account.left, account.limit, account.resets) == (0, 5, None)
    client.account = SimpleNamespace(character_limit=None)
    assert (await elevenlabs.async_account(hass, ELEVEN)).left is None
    # Without the client, the names of the voices still tell what suits.
    client.entry.mock_state(hass, ConfigEntryState.SETUP_RETRY)
    assert (await elevenlabs.async_account(hass, ELEVEN)).left is None
    names = {"a": "Bill - Wise", "b": "Gig - Stadium Announcer"}
    assert elevenlabs.announcers(hass, ELEVEN, names) == {"b"}
    assert elevenlabs.client_of(hass, "tts.nobodys") is None


async def test_an_account_that_looks_different_hides_no_engine(
    hass, hass_ws_client, client
):
    """Whatever the client answers, the page shows the engines."""

    async def odd():
        return SimpleNamespace(items=[1])

    client.models = SimpleNamespace(list=odd)
    client.account = "unlimited"
    socket = await hass_ws_client(hass)
    answer = await ask(socket, "voice_engines", language="de")
    [eleven] = [one for one in answer["result"]["engines"] if one["account"]]
    assert [model["id"] for model in eleven["account"]["models"]] == list(EXPRESSIVE)
    assert eleven["account"]["left"] is None
    # Nor does a list with something else in it.
    client.models = SimpleNamespace(list=client.list_models)
    client.told = [None, SimpleNamespace(model_id="eleven_v4", model_rates="free")]
    [model] = (await elevenlabs.async_account(hass, ELEVEN)).models
    assert (model.id, model.name, model.price) == ("eleven_v4", "Eleven v4", 1)


async def test_elevenlabs_without_an_answer_is_off(hass, hass_ws_client, client):
    """Such as with a key that is no longer valid: connecting it once more would be the
    wrong advice."""
    socket = await hass_ws_client(hass)
    ask_for = {"language": "de"}
    answer = await ask(socket, "voice_engines", **ask_for)
    assert answer["result"]["elevenlabs_off"] is False
    client.entry.mock_state(hass, ConfigEntryState.SETUP_ERROR)
    answer = await ask(socket, "voice_engines", **ask_for)
    assert answer["result"]["elevenlabs_off"] is True


async def test_each_call_has_settings_of_its_own(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,
    told,  # noqa: F811
):
    socket = await hass_ws_client(hass)
    end = await record(hass, socket, voice=VOICE, budget=allows(20_000))
    pack = board.folder / PACK
    assert (end["pack"], end["state"]) == (PACK, "done")
    assert len(words(pack)) == len(told) + NAMES
    asked = {one["text"]: one for one in client.asked}
    great = asked["[shouts] Einhunderrrt... aaachtzig!"]
    assert great == {
        "voice_id": "b1",
        "text": "[shouts] Einhunderrrt... aaachtzig!",
        "model_id": "eleven_v4",
        "language_code": "de",
        "voice_settings": {"similarity_boost": 0.75, "stability": 0.0},
        "output_format": "mp3_44100_128",
    }
    assert asked["45"]["voice_settings"]["stability"] == 0.5
    recipe = recipe_of(pack)
    assert (recipe["model"], recipe["settings"]) == (
        "eleven_v4",
        {"similarity_boost": 0.75},
    )
    assert recipe["moods"]["whisper"] == {
        "options": {},
        "tag": "[whispers]",
        "settings": {"stability": 0.0},
    }
    # What it has cost, and what it may cost, is nobody else's business.
    assert (await books(hass).async_of(ELEVEN)).spent == sum(map(len, client.texts))
    kept = (pack / MARK).read_text("utf-8")
    assert "20000" not in kept and "20_000" not in kept
    assert "budget" not in recipe and "spent" not in recipe


async def test_without_the_client_the_engine_gets_the_model_and_the_tags(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,
    engine,  # noqa: F811
):
    """As when Home Assistant changes what it keeps: nothing breaks."""
    voices = client.entry.runtime_data.voices
    client.entry.runtime_data = SimpleNamespace(client=object())
    socket = await hass_ws_client(hass)
    say = [{"text": "180", "mood": "shout"}]
    voice = {key: VOICE[key] for key in ("engine", "language", "voice", "model")}
    answer = await ask(socket, "voice_sample", language="de", voice=voice, say=say)
    assert answer["success"] is True
    assert engine.rendered == ["[shouts] 180!"]
    assert engine.asked[-1]["options"] == {"voice": "b1", "model": "eleven_v4"}

    # One that has the right name and gives something else is none either.
    async def whole(voice_id, **how) -> bytes:
        return b"ID3"

    odds = (client.get, lambda voice_id: None, lambda voice_id, **how: None, whole)
    for number, odd in enumerate(odds):
        client.text_to_speech = SimpleNamespace(convert=odd)
        client.entry.runtime_data = SimpleNamespace(client=client, voices=voices)
        say = [{"text": str(number), "mood": "shout"}]
        answer = await ask(socket, "voice_sample", language="de", voice=voice, say=say)
        assert answer["success"] is True, answer
    assert len(engine.rendered) == 1 + len(odds)
    # A model that doesn't act would read the tag aloud.
    assert ways("elevenlabs", "b1", [], [], "eleven_multilingual_v2") == {}


# -- a pack that grows ---------------------------------------------------------------


@pytest.mark.freeze_time("2026-12-27 12:00:00+00:00")
async def test_a_pack_grows_within_the_limit_of_each_month(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,
    freezer,
    told,  # noqa: F811
):
    """The most useful calls first, and the rest next month by itself."""
    client.account.next_character_count_reset_unix = 1_798_840_800  # 2027-01-01 22:00
    socket = await hass_ws_client(hass)
    end = await record(hass, socket, voice=VOICE, budget=allows(700, grows=True))
    assert end["state"] == "paused"
    assert end["error"].startswith("Das Limit von 700 Zeichen für diesen Monat")
    assert end["error"].endswith("nächsten Monat von selbst.")
    pack = board.folder / PACK
    said = words(pack)
    assert {"alex", "180", "gameshot", "60"} <= said.keys() and "t20" not in said
    assert sum(map(len, client.texts)) <= 700
    [listed] = (await ask(socket, "voice_packs"))["result"]["packs"]
    assert listed["budget"]["limit"] == 700 and 650 < listed["budget"]["spent"] <= 700
    assert listed["missing"] == len(told) + NAMES - len(said)
    # Nothing more this month, not even with a tap.
    before = len(client.asked)
    await voice_recorder.async_keep_packs(hass)
    assert (await record(hass, socket, pack=PACK))["state"] == "paused"
    assert len(client.asked) == before
    # The month is that of the account: it turns in the evening of the first.
    freezer.move_to("2027-01-01 12:00:00+00:00")
    await voice_recorder.async_keep_packs(hass)
    assert len(client.asked) == before
    freezer.move_to("2027-01-02 12:00:00+00:00")
    client.account.next_character_count_reset_unix += 31 * 86_400
    await voice_recorder.async_keep_packs(hass)
    more = words(pack)
    assert len(more) > len(said) and sum(map(len, client.texts[before:])) <= 700
    # More is allowed, and it goes on from there: nothing is said twice.
    end = await record(hass, socket, voice=VOICE, budget=allows(50_000))
    assert end["state"] == "done" and len(client.texts) == len(told) + NAMES
    [listed] = (await ask(socket, "voice_packs"))["result"]["packs"]
    assert (listed["missing"], listed["budget"]["limit"]) == (0, 50_000)
    # A new player costs what the name costs.
    played(board.local, "Kim")
    await board.local.async_set_daily_goal(300)
    await spoken(hass)
    assert client.texts[-len(TONES)] == "Kim" and names_of(pack)["kim"] == "kim"


async def test_a_cheaper_model_reaches_further(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,
    told,  # noqa: F811
):
    """What a character costs is what the account says, whatever a page thinks."""
    client.heads = lambda text: {}
    socket = await hass_ws_client(hass)
    voice = VOICE | {"model": "eleven_v4_turbo"}
    await record(hass, socket, voice=voice, budget=allows(700))
    assert 1_650 < sum(map(len, client.texts)) <= 1_750
    assert client.asked[0]["model_id"] == "eleven_v4_turbo"
    # The better model says everything anew.
    client.asked.clear()
    await record(hass, socket, voice=VOICE, budget=allows(90_000))
    assert len(client.texts) == len(told) + NAMES
    assert recipe_of(board.folder / PACK)["model"] == "eleven_v4"


async def test_without_credits_what_is_there_stays(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,
    freezer,
    told,  # noqa: F811
):
    """And nobody asks again and again: at the earliest half a day later, or with a tap."""
    client.credits = 500
    socket = await hass_ws_client(hass)
    end = await record(hass, socket, voice=VOICE, budget=allows(20_000, grows=True))
    assert end["state"] == "paused"
    assert end["error"].startswith("Bei ElevenLabs reicht das Guthaben nicht")
    assert "von selbst" in end["error"]
    pack = board.folder / PACK
    said = words(pack)
    assert "180" in said and end["done"] == len(said)
    asked = len(client.asked)
    await voice_recorder.async_keep_packs(hass)
    await voice_recorder.async_keep_packs(hass)
    assert len(client.asked) == asked + 1
    client.credits = None
    await voice_recorder.async_keep_packs(hass)
    assert len(client.asked) == asked + 1
    freezer.tick(13 * 3600)
    await voice_recorder.async_keep_packs(hass)
    assert len(words(pack)) == len(told) + NAMES


@pytest.mark.usefixtures("told")
async def test_nobody_pays_twice_for_what_the_caller_was_told_to_leave_out(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,
):
    """The sayings go on and off, and whoever records has paid for them."""
    socket = await hass_ws_client(hass)
    local = board.local
    await local.async_set_sayings(often=OFTEN)
    end = await record(hass, socket, voice=VOICE, budget=allows(200_000, grows=True))
    assert end["state"] == "done"
    asked, there = len(client.asked), words(board.folder / PACK)
    assert any(file.startswith("say_") for file in there)
    for often in (OFF, OFTEN):
        await local.async_set_sayings(often=often)
        await spoken(hass)
        assert (len(client.asked), words(board.folder / PACK)) == (asked, there)


async def test_without_credits_from_the_start_there_is_no_pack(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,
):
    client.credits = 0
    socket = await hass_ws_client(hass)
    end = await record(hass, socket, voice=VOICE, budget=allows(20_000))
    assert (end["state"], end["done"]) == ("paused", 0)
    # Whoever said no to more by itself reads that it waits for them.
    assert end["error"].endswith("bis du wieder aufnimmst.")
    assert not (board.folder / PACK).exists()


async def test_a_key_that_is_no_longer_valid_says_so_once(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,
):
    """And not once for every mood of a call."""

    async def refused(voice_id, **how):
        client.asked.append(how)
        raise ApiError(401, code="invalid_api_key", message="Invalid API key")
        yield b""

    client.text_to_speech.convert = refused
    socket = await hass_ws_client(hass)
    end = await record(hass, socket, voice=VOICE, budget=allows(20_000))
    assert end["state"] == "failed" and len(client.asked) == 1
    assert "nimmt den Schlüssel nicht mehr an" in end["error"]


async def test_a_client_that_doesnt_tell_the_cost_still_acts(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,
    told,  # noqa: F811
):
    """The way that Home Assistant itself uses the client in."""
    client.text_to_speech = SimpleNamespace(convert=client.text_to_speech.convert)
    socket = await hass_ws_client(hass)
    end = await record(hass, socket, voice=VOICE, budget=allows(20_000))
    assert end["state"] == "done" and len(client.asked) == len(told) + NAMES


async def test_a_client_that_goes_away_midway_costs_nothing_twice(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,
    engine,  # noqa: F811
    told,  # noqa: F811
):
    """Such as when somebody enters a new key meanwhile: the rest comes through the
    engine."""
    convert = client.convert

    async def gone(voice_id, **how):
        if len(client.asked) == 10:
            client.entry.runtime_data = None
        async for part in convert(voice_id, **how):
            yield part

    client.text_to_speech.convert = gone
    socket = await hass_ws_client(hass)
    end = await record(hass, socket, voice=VOICE, budget=allows(50_000))
    assert end["state"] == "done" and len(client.asked) == 11
    assert len(engine.rendered) == len(told) + NAMES - 11


def test_the_errors_of_elevenlabs_in_its_words():
    for error in (
        ApiError(402, code="insufficient_credits", message="No credits"),
        ApiError(401, status="quota_exceeded"),
        # As Home Assistant passes it on.
        HomeAssistantError(ApiError(402, code="insufficient_credits")),
    ):
        assert isinstance(explained(error), OutOfCreditsError)
    paid = ApiError(403, code="model_access_denied", message="Not for free users")
    assert str(explained(paid)) == "Not for free users"
    assert str(explained(HomeAssistantError("off"))) == "off"
    empty = OutOfCreditsError()
    assert explained(empty) is empty
    assert str(explained(KeyError())) == "KeyError"
    # Never with the head of the answer, which its own words begin with.
    odd = ApiError(422)
    for body in ("<html>", {"detail": [{"msg": "x"}]}, {}, {"detail": {"message": 5}}):
        odd.body = body
        assert str(explained(odd)) == "ElevenLabs answers with 422"


def test_what_a_sentence_has_cost_by_the_head_of_its_answer():
    assert elevenlabs.cost_in({"Character-Cost": "12"}) == 12
    assert elevenlabs.cost_in({"character-cost": "0"}) == 0
    for odd in (None, {}, {"character-cost": "many"}, {"character-cost": "-5"}):
        assert elevenlabs.cost_in(odd) is None
    assert elevenlabs.cost_in({"character-cost": "nan"}) is None
    # Also of one that failed, and that Home Assistant passes on.
    error = HomeAssistantError("Failed")
    error.__cause__ = ApiError(500, cost=0)
    assert elevenlabs.cost_of(error) == 0
    assert elevenlabs.cost_of(ApiError(500)) is None


def test_a_model_that_doesnt_act_is_none_of_a_recipe():
    assert read_recipe({"model": "eleven_v3"}).model == "eleven_v3"
    assert read_recipe({"model": "eleven_multilingual_v2"}).model is None


@pytest.mark.usefixtures("told")
async def test_a_pack_that_shall_not_grow_waits_for_a_tap(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,
):
    """Also within its limit, as long as nobody has said that it may; only new names
    come, if somebody wanted them to."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=VOICE, budget=allows(20_000))
    pack = board.folder / PACK
    (pack / "draw.mp3").unlink()
    client.asked.clear()
    played(board.local, "Kim")
    await board.local.async_set_daily_goal(300)
    await spoken(hass)
    assert len(client.texts) == len(TONES) and "Kim" in client.texts
    await record(hass, socket, pack=PACK)
    assert len(client.asked) == len(TONES) + 1
    await record(hass, socket, voice=VOICE, budget=allows(20_000, names=False))
    played(board.local, "Lee")
    await board.local.async_set_daily_goal(400)
    await spoken(hass)
    assert len(client.asked) == len(TONES) + 1


@pytest.mark.usefixtures("told")
async def test_a_limit_can_be_changed_later(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,
):
    """What the month has cost counts on, and a yes is heard at once."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=VOICE, budget=allows(700))
    [listed] = (await ask(socket, "voice_packs"))["result"]["packs"]
    known = {name: listed["budget"][name] for name in ("spent", "missing")}
    assert known["spent"] <= 700 < known["missing"]
    shown = {"engine": ELEVEN, "show": 0, "sure": True, "each": 1, "dearer": False}
    assert listed["budget"] == allows(700) | shown | known
    asked = len(client.asked)
    change = {"language": "de", "pack": PACK}
    more = allows(1_000, grows=True, names=False)
    answer = await ask(socket, "voice_budget", budget=more, **change)
    assert answer["success"] is True
    await spoken(hass)
    assert (
        known["spent"] < sum(map(len, client.texts)) <= 1_000
        and len(client.asked) > asked
    )
    [listed] = (await ask(socket, "voice_packs"))["result"]["packs"]
    assert (listed["budget"]["limit"], listed["budget"]["names"]) == (1_000, False)
    # Not for what is no recording of ours.
    for pack in ("../media", "russ-bray"):
        change["pack"] = pack
        answer = await ask(socket, "voice_budget", budget=more, **change)
        assert "wurde nicht erzeugt" in answer["error"]["message"]
