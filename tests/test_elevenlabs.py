"""ElevenLabs through Home Assistant's own integration: what is used of it, with which
settings each call is asked for, what the account tells, and a pack that grows within a
budget. No sentence ever reaches ElevenLabs here: its client is a stand-in."""

import ast
import asyncio
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import homeassistant.components
import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import MockConfigEntry

from custom_components.homedarts import elevenlabs, pack_recording, voice_recorder
from custom_components.homedarts.elevenlabs import OutOfCreditsError, explained
from custom_components.homedarts.moods import EXPRESSIVE, Mood, ways
from custom_components.homedarts.pack_files import MARK, Budget, read_mark, read_recipe

from .local_helpers import until
from .test_voice_recorder import (
    ask,
    board,  # noqa: F401
    commands,  # noqa: F401
    engine,  # noqa: F401
    names_of,
    played,
    record,
    spoken,
)
from .test_voices import SOUNDS, recipe_of, words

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


class ApiError(Exception):
    """An error of its client, with what the server says."""

    def __init__(self, status_code: int, **detail: str) -> None:
        super().__init__(f"status_code: {status_code}")
        self.status_code = status_code
        self.body = {"detail": detail}


class Client:
    """The client that Home Assistant's integration keeps."""

    def __init__(self) -> None:
        self.asked: list[dict] = []
        self.credits: float | None = None
        self.account = SimpleNamespace(
            character_limit=10_000,
            character_count=1_800,
            next_character_count_reset_unix=1_800_000_000,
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
        self.text_to_speech = SimpleNamespace(convert=self.convert)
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
    assert "await client.models.list()" in setup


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
        "left": 8_200,
        "limit": 10_000,
        "resets": 1_800_000_000,
    }
    # The one for announcers first, by its labels, and every mood in each.
    assert [(one["voice"], one["announcer"]) for one in eleven["voices"]] == [
        ("b1", True),
        ("a1", False),
    ]
    assert eleven["voices"][0]["moods"] == list(Mood)
    costs = eleven["characters"]
    assert 4_000 < costs["sober"] < costs["lively"] < costs["party"] < 9_000
    # Nobody asked it to say anything.
    assert client.asked == []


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


async def test_each_call_has_settings_of_its_own(hass, hass_ws_client, board, client):  # noqa: F811
    socket = await hass_ws_client(hass)
    end = await record(hass, socket, voice=VOICE, budget={"limit": 20_000})
    pack = board.folder / PACK
    assert (end["pack"], end["state"]) == (PACK, "done")
    assert len(words(pack)) == SOUNDS + 2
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
    saved = json.loads((pack / MARK).read_text("utf-8"))["budget"]
    assert saved["spent"] == sum(map(len, client.texts))
    assert "budget" not in recipe and "spent" not in recipe


async def test_without_the_client_the_engine_gets_the_model_and_the_tags(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,
    engine,  # noqa: F811
):
    """As when Home Assistant changes what it keeps: nothing breaks."""
    client.entry.runtime_data = SimpleNamespace(client=object())
    socket = await hass_ws_client(hass)
    say = [{"text": "180", "mood": "shout"}]
    voice = {key: VOICE[key] for key in ("engine", "language", "voice", "model")}
    answer = await ask(socket, "voice_sample", language="de", voice=voice, say=say)
    assert answer["success"] is True
    assert engine.rendered == ["[shouts] 180!"]
    assert engine.asked[-1]["options"] == {"voice": "b1", "model": "eleven_v4"}
    # A model that doesn't act would read the tag aloud.
    assert ways("elevenlabs", "b1", [], [], "eleven_multilingual_v2") == {}


# -- a pack that grows ---------------------------------------------------------------


@pytest.mark.freeze_time("2026-12-27 12:00:00+00:00")
async def test_a_pack_grows_within_the_budget_of_each_month(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,
    freezer,
):
    """The most useful calls first, and the rest next month by itself."""
    socket = await hass_ws_client(hass)
    end = await record(hass, socket, voice=VOICE, budget={"limit": 700, "grows": True})
    assert end["state"] == "paused"
    assert end["error"].startswith("Das Limit von 700 Zeichen für diesen Monat")
    pack = board.folder / PACK
    said = words(pack)
    assert {"alex", "180", "gameshot", "60"} <= said.keys() and "t20" not in said
    assert sum(map(len, client.texts)) <= 700
    [listed] = (await ask(socket, "voice_packs"))["result"]["packs"]
    assert listed["budget"]["limit"] == 700 and 650 < listed["budget"]["spent"] <= 700
    assert listed["missing"] == SOUNDS + 2 - len(said)
    # Nothing more this month, not even with a tap.
    before = len(client.asked)
    await voice_recorder.async_keep_packs(hass)
    assert (await record(hass, socket, pack=PACK))["state"] == "paused"
    assert len(client.asked) == before
    freezer.move_to("2027-01-02 12:00:00+00:00")
    await voice_recorder.async_keep_packs(hass)
    more = words(pack)
    assert len(more) > len(said) and sum(map(len, client.texts[before:])) <= 700
    # More is allowed, and it goes on from there: nothing is said twice.
    end = await record(hass, socket, voice=VOICE, budget={"limit": 50_000})
    assert end["state"] == "done" and len(client.texts) == SOUNDS + 2
    [listed] = (await ask(socket, "voice_packs"))["result"]["packs"]
    assert (listed["missing"], listed["budget"]["limit"]) == (0, 50_000)
    # A new player costs what the name costs.
    played(board.local, "Kim")
    await board.local.async_set_daily_goal(300)
    await spoken(hass)
    assert client.texts[-1] == "Kim" and names_of(pack)["kim"] == "kim"


async def test_a_cheaper_model_reaches_further(hass, hass_ws_client, board, client):  # noqa: F811
    socket = await hass_ws_client(hass)
    voice = VOICE | {"model": "eleven_v4_turbo"}
    await record(hass, socket, voice=voice, budget={"limit": 700, "price": 0.5})
    assert 1_300 < sum(map(len, client.texts)) <= 1_400
    assert client.asked[0]["model_id"] == "eleven_v4_turbo"
    # The better model says everything anew.
    client.asked.clear()
    await record(hass, socket, voice=VOICE, budget={"limit": 90_000})
    assert len(client.texts) == SOUNDS + 2
    assert recipe_of(board.folder / PACK)["model"] == "eleven_v4"


async def test_without_credits_what_is_there_stays(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,
    freezer,
):
    """And nobody asks again and again: at the earliest half a day later, or with a tap."""
    client.credits = 500
    socket = await hass_ws_client(hass)
    end = await record(
        hass, socket, voice=VOICE, budget={"limit": 9_000, "grows": True}
    )
    assert end["state"] == "paused"
    assert end["error"].startswith("Bei ElevenLabs reicht das Guthaben nicht")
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
    assert len(words(pack)) == SOUNDS + 2


async def test_without_credits_from_the_start_there_is_no_pack(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,
):
    client.credits = 0
    socket = await hass_ws_client(hass)
    end = await record(hass, socket, voice=VOICE, budget={"limit": 9_000})
    assert (end["state"], end["done"]) == ("paused", 0)
    assert not (board.folder / PACK).exists()


def test_the_errors_of_elevenlabs_in_its_words():
    for error in (
        ApiError(402, code="insufficient_credits", message="No credits"),
        ApiError(401, status="quota_exceeded"),
        # As Home Assistant passes it on.
        HomeAssistantError(ApiError(402, code="insufficient_credits")),
    ):
        assert isinstance(explained(error), OutOfCreditsError)
    paid = ApiError(403, code="voice_access_denied", message="Not for free users")
    assert str(explained(paid)) == "Not for free users"
    assert str(explained(HomeAssistantError("off"))) == "off"
    assert str(explained(ApiError(500))) == "status_code: 500"
    assert str(explained(KeyError())) == "KeyError"
    odd = ApiError(500)
    odd.body = "<html>"
    assert str(explained(odd)) == "status_code: 500"


def test_a_model_that_doesnt_act_is_none_of_a_recipe():
    assert read_recipe({"model": "eleven_v3"}).model == "eleven_v3"
    assert read_recipe({"model": "eleven_multilingual_v2"}).model is None


def test_a_budget_is_read_with_care(tmp_path):
    for saved, budget in (
        ({"limit": 5, "price": "x", "month": 7, "spent": []}, Budget(limit=5)),
        ({"limit": "5", "names": "all"}, Budget()),
        ("5", Budget()),
        (
            {"limit": 5, "price": 0.5, "spent": 1.5, "month": "2026-12", "grows": True},
            Budget(500, "2026-12", 1.5, 5, 0.5, True),
        ),
    ):
        mark = {"engine": "tts.a", "language": "en", "home": "here", "budget": saved}
        (tmp_path / MARK).write_text(json.dumps(mark), "utf-8")
        assert read_mark(tmp_path, "here").budget == budget


async def test_a_pack_that_shall_not_grow_waits_for_a_tap(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,
):
    """Also within its limit, as long as nobody has said that it may; only new names
    come, if somebody wanted them to."""
    socket = await hass_ws_client(hass)
    budget = {"limit": 20_000}
    await record(hass, socket, voice=VOICE, budget=budget)
    pack = board.folder / PACK
    (pack / "draw.mp3").unlink()
    client.asked.clear()
    played(board.local, "Kim")
    await board.local.async_set_daily_goal(300)
    await spoken(hass)
    assert client.texts == ["Kim"]
    await record(hass, socket, pack=PACK)
    assert len(client.asked) == 2
    await record(hass, socket, voice=VOICE, budget=budget, new_names=False)
    played(board.local, "Lee")
    await board.local.async_set_daily_goal(400)
    await spoken(hass)
    assert len(client.asked) == 2


async def test_a_limit_can_be_changed_later(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,
    freezer,
):
    """What the month has cost counts on, and a yes is heard at once."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=VOICE, budget={"limit": 700})
    [listed] = (await ask(socket, "voice_packs"))["result"]["packs"]
    spent = listed["budget"]["spent"]
    assert listed["budget"] == {
        "limit": 700,
        "spent": spent,
        "grows": False,
        "names": True,
    }
    asked = len(client.asked)
    change = {"language": "de", "pack": PACK, "new_names": False}
    answer = await ask(socket, "voice_budget", limit=1_000, grows=True, **change)
    assert answer["success"] is True
    await spoken(hass)
    assert spent < sum(map(len, client.texts)) <= 1_000 and len(client.asked) > asked
    [listed] = (await ask(socket, "voice_packs"))["result"]["packs"]
    assert (listed["budget"]["limit"], listed["budget"]["names"]) == (1_000, False)
    # Not while somebody records, nor for what is no recording of ours.
    with patch.object(voice_recorder, "_tapped", return_value=True):
        answer = await ask(socket, "voice_budget", limit=5, grows=True, **change)
    assert "Gerade wird ein Voice-Pack erzeugt" in answer["error"]["message"]
    for pack in ("../media", "russ-bray"):
        change["pack"] = pack
        answer = await ask(socket, "voice_budget", limit=5, grows=True, **change)
        assert "wurde nicht erzeugt" in answer["error"]["message"]
    change["pack"] = PACK
    full = OSError("full")
    with patch.object(pack_recording, "remember", side_effect=full):
        answer = await ask(socket, "voice_budget", limit=5, grows=True, **change)
    assert answer["error"]["message"].endswith("full")


async def test_a_limit_doesnt_wait_for_what_a_pack_gets_by_itself(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,
):
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=VOICE, budget={"limit": 700, "grows": True})
    convert, gate = client.convert, asyncio.Event()

    async def slow(voice_id, **how):
        await gate.wait()
        async for part in convert(voice_id, **how):
            yield part

    client.text_to_speech.convert = slow
    change = {"language": "de", "pack": PACK, "new_names": True, "grows": True}
    await ask(socket, "voice_budget", limit=5_000, **change)
    await until(lambda: hass.data[voice_recorder.KEEPING].speaks)
    asked = len(client.asked)
    task = hass.async_create_task(
        voice_recorder.async_set_budget(hass, PACK, 710, True, True)
    )
    await until(lambda: hass.data[voice_recorder.KEEPING].waits)
    gate.set()
    await task
    await spoken(hass)
    # The sound that was on its way, and nothing beyond the new limit.
    assert len(client.asked) == asked + 1
