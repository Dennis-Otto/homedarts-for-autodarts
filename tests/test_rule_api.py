"""The house rules as the page "Sound & show" writes them, and what they sound like: who may
write them, what nobody pays for, and what stays of them."""

import asyncio
import base64
import math
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from custom_components.homedarts import (
    elevenlabs,
    rule_voice,
    voice_recorder,
    voice_takes,
)
from custom_components.homedarts.const import DOMAIN
from custom_components.homedarts.house_rules import LONGEST, MOST_RULES, READY, Rule
from custom_components.homedarts.sayings import CHILDREN
from custom_components.homedarts.speakers import speakers_of
from custom_components.homedarts.voice_budget import Allowance, Refusal, Why, books
from custom_components.homedarts.voice_takes import FOLDER, takes

from .local_helpers import NOW, S20
from .local_helpers import board as board_state
from .test_elevenlabs import (
    ELEVEN,
    PACK,
    VOICE,
    ApiError,
    client,  # noqa: F401
    seconds,  # noqa: F401
)
from .test_facts import S1, S5
from .test_own_sounds import said
from .test_pack_recording import few  # noqa: F401
from .test_voice_budget import spent
from .test_voice_recorder import (
    ALLOWS,
    ENGINE,
    ask,
    board,  # noqa: F401
    engine,  # noqa: F401
    record,
    spoken,
    until,
)

PIPER = {"engine": ENGINE, "language": "en-GB", "voice": "alan", "name": "Alan"}
AT_HOME = "Alan en-GB"
WORDS = "Breakfast! {name} gets the next round."
GERMAN = "Frühstück! {name} holt die nächste Runde."


def _says_a_rule(task: asyncio.Task) -> bool:
    return task.get_name() == f"{DOMAIN} house rule"


class Page:
    """A page of Home Assistant with one board, whose caller has a voice."""

    def __init__(self, hass, socket, device: str, pack: str | None, language: str):
        self.hass, self.socket, self.device = hass, socket, device
        self.asks = {"language": language} | ({"pack": pack} if pack else {})

    @property
    def board(self):
        (entry,) = self.hass.config_entries.async_loaded_entries(DOMAIN)
        return entry.runtime_data.local

    async def ask(self, kind: str, **data) -> dict:
        asks = self.asks
        if kind == "house_rule_voice":
            asks = {key: asks[key] for key in ("pack",) if key in asks}
        answer = await ask(self.socket, kind, device_id=self.device, **asks, **data)
        # A voice says a rule while the page has its answer already.
        await until(lambda: not any(map(_says_a_rule, asyncio.all_tasks())))
        return answer

    async def at_once(self, kind: str, *questions: dict) -> list[dict]:
        """The answers to questions that nobody waits between."""
        about = {"type": f"{DOMAIN}/{kind}", "device_id": self.device, **self.asks}
        if kind == "house_rule_voice":
            del about["language"]
        for data in questions:
            await self.socket.send_json_auto_id({**about, **data})
        answers: list[dict] = []
        while len(answers) < len(questions):
            answer = await self.socket.receive_json()
            answers += [answer["result"]] if answer["type"] == "result" else []
        await until(lambda: not any(map(_says_a_rule, asyncio.all_tasks())))
        return answers

    async def result(self, kind: str, **data) -> dict:
        answer = await self.ask(kind, **data)
        assert answer["success"], answer
        return answer["result"]

    async def error(self, kind: str, **data) -> str:
        return (await self.ask(kind, **data))["error"]["code"]

    async def sounds(self, **which) -> list | None:
        told = await self.result("house_rule_voice", **which)
        # Without a sound, somebody else says it.
        assert told["words"] is False or told["sounds"] is None
        return told["sounds"]


@pytest.fixture
def device(board, device_registry) -> str:  # noqa: F811
    return device_registry.async_get_device_by_identifier(
        (DOMAIN, board.local.board_id), board.entry.entry_id
    ).id


@pytest.fixture
async def page(hass, hass_ws_client, device) -> Page:
    """One whose caller speaks with the voice of the browser."""
    return Page(hass, await hass_ws_client(hass), device, None, "en")


@pytest.fixture
async def at_home(hass, hass_ws_client, device, engine) -> Page:  # noqa: F811
    """One with a voice of an engine at home, which costs nothing."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=PIPER)
    engine.rendered.clear()
    return Page(hass, socket, device, AT_HOME, "en-GB")


@pytest.fixture
async def paid(hass, hass_ws_client, device, client) -> Page:  # noqa: F811
    """One with a voice of ElevenLabs, for which somebody has set a limit."""
    socket = await hass_ws_client(hass)
    await record(hass, socket, voice=VOICE, budget=ALLOWS)
    client.asked.clear()
    page = Page(hass, socket, device, PACK, "de")
    await page.board.async_set_household(options={"caller_voice": PACK})
    return page


@pytest.fixture
def anybody(hass, hass_admin_user):
    """Makes the user somebody who is no administrator, as a tablet on the wall is."""

    async def change() -> None:
        group = await hass.auth.async_get_group("system-users")
        hass_admin_user.groups = [group]

    return change


def rules(page: Page) -> dict[int, Rule]:
    return page.board.games.house_rules.rules


# -- writing -------------------------------------------------------------------------------


async def test_a_ready_rule_holds_with_one_tap(page, board, hass_storage):  # noqa: F811
    told = await page.result("house_rules")
    assert told["rules"] == [] and told["more"] == 0 and told["number"] is None
    assert (told["language"], told["nice"], told["voice"]) == ("en", False, None)
    assert (told["most"], told["longest"]) == (MOST_RULES, LONGEST)
    assert [one["id"] for one in told["ready"]] == list(READY["en"])
    assert told["first"][0] == "twenty_six_1"
    told = await page.result("keep_house_rule", ready="twenty_six_1")
    ready = READY["en"]["twenty_six_1"]
    assert told["number"] == 1
    assert told["rules"] == [
        {
            "number": 1,
            "event": "twenty_six",
            "text": ready.say,
            "language": "en",
            "points": None,
            "kids": ready.kids,
            "ready": "twenty_six_1",
            "on": True,
            "own": False,
            "lacks": 0,
        }
    ]
    # A second tap makes no second one, and one that is off is on again.
    assert (
        len((await page.result("keep_house_rule", ready="twenty_six_1"))["rules"]) == 1
    )
    told = await page.result("keep_house_rule", number=1, on=False)
    assert told["rules"][0]["on"] is False
    told = await page.result("keep_house_rule", ready="twenty_six_1")
    assert (told["number"], told["rules"][0]["on"]) == (1, True)
    # It is on the disk, and the cards know of it.
    (entry,) = page.hass.config_entries.async_loaded_entries(DOMAIN)
    stored = entry.runtime_data.local.games.stored()["house_rules"]
    assert [one["number"] for one in stored["rules"]] == [1]
    snapshot = entry.runtime_data.local.data["practice"]["house_rules"]
    assert snapshot == {"hold": 1, "changes": 3}
    told = await page.result("remove_house_rule", number=1)
    assert told["rules"] == []
    # Once more is no error: nobody wants it.
    assert (await page.result("remove_house_rule", number=1))["rules"] == []


async def test_a_rule_of_ones_own(page):
    told = await page.result(
        "keep_house_rule", event="exactly", points=57, text=" [loud] Yes,\n{name}! "
    )
    (rule,) = told["rules"]
    assert (rule["text"], rule["points"], rule["ready"]) == (
        "loud Yes, {name}!",
        57,
        None,
    )
    assert rule["kids"] is None
    # For children as well, and only its switch.
    (rule,) = (await page.result("keep_house_rule", number=1, children=True))["rules"]
    assert rule["kids"] == rule["text"]
    # The same words for something else.
    changed = {"event": "bust", "text": "loud Yes, {name}!"}
    (rule,) = (await page.result("keep_house_rule", number=1, **changed))["rules"]
    assert (rule["event"], rule["points"], rule["kids"]) == ("bust", None, rule["text"])
    # Other words are for children only once somebody says so again.
    (rule,) = (await page.result("keep_house_rule", number=1, text="No!"))["rules"]
    assert (rule["text"], rule["kids"]) == ("No!", None)
    (rule,) = (await page.result("keep_house_rule", number=1, children=False))["rules"]
    assert rule["kids"] is None
    # A ready one in its place, and a ready one with other words is one's own.
    (rule,) = (
        await page.result("keep_house_rule", number=1, ready="exactly_1", points=9)
    )["rules"]
    assert (rule["event"], rule["points"], rule["ready"]) == ("exactly", 9, "exactly_1")
    (rule,) = (await page.result("keep_house_rule", number=1, text="Mine."))["rules"]
    assert (rule["ready"], rule["kids"], rule["points"]) == (None, None, 9)


@pytest.mark.parametrize(
    "wrong",
    [
        {},
        {"ready": "robbery_1"},
        # One that asks for a number needs it.
        {"ready": "exactly_1"},
        {"event": "at_least", "text": "x"},
        {"event": "exactly", "text": "x", "points": 181},
        {"event": "robbery", "text": "x"},
        {"text": "x"},
        {"event": "bust"},
        {"event": "bust", "text": " \n "},
        {"event": "bust", "text": "{name}"},
        {"event": "bust", "text": "x" * (LONGEST + 1)},
        {"event": "bust", "text": "{name}, {name}, {name}!"},
        {"event": "bust", "text": "x", "ready": "bust_1"},
        {"event": "bust", "text": 5},
    ],
)
@pytest.mark.expected_errors
async def test_what_is_no_rule_is_refused(page, wrong):
    assert await page.error("keep_house_rule", **wrong) == "invalid_format"
    assert rules(page) == {}


async def test_the_longest_rule_is_kept_and_no_more_of_them_than_the_board_has(page):
    await page.result("keep_house_rule", event="bust", text="🍪" * LONGEST)
    for number in range(1, MOST_RULES):
        await page.result("keep_house_rule", event="bust", text=f"Rule {number}")
    assert await page.error("keep_house_rule", ready="bust_1") == "too_many_rules"
    # Another one in the place of one that is there is none more.
    told = await page.result("keep_house_rule", number=3, ready="bust_1")
    assert len(told["rules"]) == MOST_RULES
    assert await page.error("keep_house_rule", number=99, on=True) == "no_rule"


async def test_a_board_that_is_not_there_has_no_rules(page, board):  # noqa: F811
    await page.hass.config_entries.async_unload(board.entry.entry_id)
    asks = {
        "house_rules": {},
        "keep_house_rule": {"ready": "bust_1"},
        "remove_house_rule": {"number": 1},
        "house_rule_sound": {"number": 1, "audio": None},
        "house_rule_voice": {"number": 1},
    }
    for kind, data in asks.items():
        assert await page.error(kind, **data) == "not_found"
    page.device = "none"
    for kind, data in asks.items():
        assert await page.error(kind, **data) == "not_found"


WRITES = {
    "keep_house_rule": {"ready": "bust_1"},
    "remove_house_rule": {"number": 1},
    "house_rule_sound": {"number": 1, "audio": None},
}


@pytest.mark.expected_errors
async def test_everybody_who_plays_writes_them_until_an_administrator_says_no(
    page,
    board,  # noqa: F811
    anybody,
):
    await page.result("keep_house_rule", ready="twenty_six_1")
    household = board.local.games.household
    household.everybody = False
    await page.result("keep_house_rule", ready="one_eighty_1")
    await anybody()
    for kind, data in WRITES.items():
        assert await page.error(kind, **data) == "unauthorized"
    assert len((await page.result("house_rules"))["rules"]) == 2
    household.everybody = True
    await page.result("house_rule_sound", number=1, audio=None)
    await page.result("remove_house_rule", number=2)
    await page.result("keep_house_rule", ready="bust_1")
    assert [rule.event for rule in rules(page).values()] == ["twenty_six", "bust"]


@pytest.mark.expected_errors
async def test_whoever_only_looks_on_reads_and_hears_them(
    hass, page, hass_ws_client, hass_read_only_access_token
):
    await page.result("keep_house_rule", ready="twenty_six_1")
    page.socket = await hass_ws_client(hass, hass_read_only_access_token)
    for kind, data in WRITES.items():
        assert await page.error(kind, **data) == "unauthorized"
    assert len((await page.result("house_rules"))["rules"]) == 1
    assert await page.sounds(number=1) is None


async def test_children_read_only_what_is_for_them(page, board, anybody):  # noqa: F811
    await page.result("keep_house_rule", ready="twenty_six_1")
    await page.result("keep_house_rule", event="bust", text="Not for children.")
    await page.result("keep_house_rule", event="bust", text="For all.", children=True)
    board.local.games.sayings.mood = CHILDREN
    told = await page.result("house_rules")
    assert (len(told["rules"]), told["more"], told["nice"]) == (3, 0, True)
    await anybody()
    told = await page.result("house_rules")
    assert [rule["number"] for rule in told["rules"]] == [1, 3]
    assert (told["more"], told["nice"]) == (1, True)
    for kind, data in WRITES.items():
        answer = await page.ask(kind, **{**data, "number": 2})
        if kind == "remove_house_rule":
            assert answer["success"]
        else:
            assert answer["error"]["code"] == "no_rule"
    assert rules(page)[2].text == "Not for children."
    assert await page.error("house_rule_voice", number=2) == "no_rule"
    # What they write is for them only once an administrator says so, and so is another
    # text in the place of one that was.
    told = await page.result(
        "keep_house_rule", event="bust", text="Mine.", children=True
    )
    assert rules(page)[told["number"]].kids is None and told["more"] == 2
    await page.result("keep_house_rule", number=3, text="Another one.", children=True)
    assert rules(page)[3].kids is None
    # The ready ones have words for them.
    told = await page.result("keep_house_rule", ready="match_lost_1")
    assert told["rules"][-1]["kids"] == READY["en"]["match_lost_1"].kids


# -- in the voice of the caller ----------------------------------------------------------------


def folder(board) -> Path:  # noqa: F811
    return board.folder.parents[1] / FOLDER


def there(board) -> set[str]:  # noqa: F811
    """The addresses of the sounds that are there."""
    return {
        f"/media/local/homedarts/takes/{path.name}" for path in folder(board).iterdir()
    }


async def test_an_engine_at_home_says_a_rule_once_for_all_names(
    at_home,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    told = await at_home.result("keep_house_rule", event="twenty_six", text=WORDS)
    assert told["voice"] == {"room": None, "why": None, "more": 0, "each": 1}
    assert (told["room"], told["why"]) == (None, None)
    assert engine.rendered == ["Breakfast!", "gets the next round."]
    sounds = await at_home.sounds(number=1)
    assert len(sounds) == 3 and sounds[1] is None
    assert {sounds[0], sounds[2]} == there(board)
    # One of the same parts and one that is off cost nothing more, and one with only a
    # picture has nothing to say.
    await at_home.result("keep_house_rule", event="bust", text="Breakfast! {name}")
    await at_home.result("keep_house_rule", event="bust", text="Another.", on=False)
    await at_home.result("keep_house_rule", event="bust", text="🍪")
    assert len(engine.rendered) == 2
    assert await at_home.sounds(number=4) is None
    # A rule in another language is nothing for this voice.
    at_home.asks["language"] = "de"
    told = await at_home.result("keep_house_rule", event="bust", text="Hallo.")
    assert told["voice"] is None and len(engine.rendered) == 2
    assert await at_home.sounds(number=5) is None


async def test_a_rule_that_comes_true_is_asked_for_by_its_fact(
    at_home,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    local = board.local
    await local.async_start_game(501, names=["Alex", "J. R."])
    # Written on another page, whose caller has another voice.
    del at_home.asks["pack"]
    await at_home.result("keep_house_rule", ready="twenty_six_1")
    assert engine.rendered == []
    at_home.asks["pack"] = AT_HOME
    for darts in ([], [S20], [S20, S5], [S20, S5, S1]):
        local.games.follow_visit({}, board_state(*darts), "websocket", NOW)
    fact = local.games.practice.facts.told[-1]
    assert fact["type"] == "house_rule"
    sounds = await at_home.sounds(fact=fact["id"])
    assert sounds[1] is None and {sounds[0], sounds[2]} == there(board)
    assert engine.rendered == ["Breakfast!", "gets the next round."]
    # Any other fact is none, and so is one that nobody told.
    other = local.games.practice.facts.told[0]["id"]
    for which in ({"fact": other}, {"fact": 5}, {"number": 99}, {}):
        assert await at_home.error("house_rule_voice", **which) == "no_rule"


async def test_an_engine_that_fails_leaves_the_rule_to_the_browser(
    at_home,
    engine,  # noqa: F811
):
    engine.fails = "all"
    with patch.object(voice_takes.Takes, "async_say_ahead", return_value=False) as say:
        await at_home.result("keep_house_rule", event="twenty_six", text=WORDS)
        assert await at_home.sounds(number=1) is None
    # After the first part that is missing, nobody asks for the next one.
    assert say.call_count == 2


async def test_a_paid_voice_says_a_rule_only_for_a_tap(
    hass,
    paid,
    board,  # noqa: F811
    client,  # noqa: F811
    hass_ws_client,
    hass_read_only_access_token,
):
    told = await paid.result("house_rules")
    before = (await books(hass).async_of(ELEVEN)).spent
    room = {"room": rule_voice.A_DAY, "why": "day"}
    assert told["voice"] == room | {"more": 0, "each": 1}
    assert {key: told[key] for key in room} == room
    told = await paid.result("keep_house_rule", ready="twenty_six_1")
    assert client.texts == [
        "Frühstück!",
        "holt die nächste Runde.",
        "holt Saft für alle.",
    ]
    cost = sum(map(len, client.texts))
    assert (await books(hass).async_of(ELEVEN)).spent == before + cost
    told = await paid.result("house_rules")
    assert told["voice"]["room"] == rule_voice.A_DAY - cost
    assert len(await paid.sounds(number=1)) == 3
    # What is missing comes only with the tap of somebody who may control the board: never as
    # the rule comes true, and not for anybody who only looks on.
    for path in folder(board).iterdir():
        path.unlink()
    client.asked.clear()
    rule = rules(paid)[1]
    fact = {"id": 7, "visit": 0, "seat": 1, "type": "house_rule", "rule": 1}
    facts = board.local.games.practice.facts
    facts.told = (*facts.told, {**fact, "text": rule.text})
    assert await paid.sounds(fact=7) is None
    mine = paid.socket
    paid.socket = await hass_ws_client(hass, hass_read_only_access_token)
    assert await paid.sounds(number=1) is None
    assert client.asked == []
    paid.socket = mine
    assert len(await paid.sounds(number=1)) == 3
    assert client.texts == ["Frühstück!", "holt die nächste Runde."]
    assert len(await paid.sounds(fact=7)) == 3


async def test_a_page_on_the_wall_is_no_money_machine(
    hass,
    paid,
    client,  # noqa: F811
    freezer,
):
    with patch.object(rule_voice, "A_DAY", 40):
        for number in range(9):
            text = f"Regel Nummer {'x' * number}."
            await paid.result("keep_house_rule", event="bust", text=text)
        assert 1 <= len(client.asked) <= 2
        assert sum(map(len, client.texts)) <= 40
        assert (await paid.result("house_rules"))["voice"]["room"] < 14
        assert await paid.sounds(number=9) is None
        # The next day has room again.
        freezer.tick(timedelta(days=1))
        assert (await paid.result("house_rules"))["voice"]["room"] == 40
        assert await paid.sounds(number=9) is not None
    # So has the month its limit, and without one there is nothing at all.
    now = await books(hass).async_of(ELEVEN)
    await books(hass).async_allow(ELEVEN, limit=int(now.spent) + 5)
    voice = (await paid.result("house_rules"))["voice"]
    assert (voice["room"], voice["why"]) == (5, "month")
    client.asked.clear()
    await books(hass).async_allow(ELEVEN, limit=None)
    voice = (await paid.result("house_rules"))["voice"]
    assert (voice["room"], voice["why"]) == (0, "no_limit")
    await paid.result("keep_house_rule", event="bust", text="Noch eine.")
    assert client.asked == []
    assert Allowance().bound(Why.RULE) == 0


@pytest.fixture
def slow(client):  # noqa: F811
    """ElevenLabs, which takes its time for a sentence, and may never end one."""
    client.ends = asyncio.Event()
    client.ends.set()
    says = client.text_to_speech.convert

    async def convert(voice_id: str, **how):
        client.begun = how["text"]
        await asyncio.sleep(0.005)
        await client.ends.wait()
        async for part in says(voice_id, **how):
            yield part

    client.text_to_speech.convert = convert
    return client


async def test_rules_that_come_at_the_same_moment_get_no_more_of_the_day(
    hass, paid, slow
):
    """Each of them alone has room, and all of them together don't."""
    before = (await books(hass).async_of(ELEVEN)).spent
    with patch.object(rule_voice, "A_DAY", 500):
        await paid.at_once(
            "keep_house_rule",
            *({"event": "bust", "text": f"{one:02} {'x' * 100}."} for one in range(30)),
        )
        assert len(rules(paid)) == 30
        cost = sum(map(len, slow.texts))
        assert 380 < cost <= 500
        room = (await paid.result("house_rules"))["voice"]["room"]
        assert room == 500 - cost
        # The same with a tap on each of them.
        await paid.at_once(
            "house_rule_voice", *({"number": one} for one in range(1, 31))
        )
        assert sum(map(len, slow.texts)) == cost
    assert (await books(hass).async_of(ELEVEN)).spent == before + cost


async def test_only_the_last_words_of_a_rule_are_paid_for(paid, slow):
    """Whoever changes a rule a hundred times while the voice says it wants to hear the last
    one, and a rule that is gone has nothing to say."""
    await paid.result("keep_house_rule", event="bust", text="Hallo.")
    texts = [f"Nummer {one}. {'x' * 100}" for one in range(100)]
    await paid.at_once(
        "keep_house_rule", *({"number": 1, "text": one} for one in texts)
    )
    assert slow.texts[-1].startswith("Nummer 99.")
    assert len(slow.texts) <= 4
    slow.asked.clear()
    slow.ends.clear()
    keep = {"event": "bust", "text": "Noch eine."}
    asks = [("keep_house_rule", keep), ("keep_house_rule", {**keep, "text": "Fort."})]
    for kind, data in [*asks, ("remove_house_rule", {"number": 3})]:
        about = {"type": f"{DOMAIN}/{kind}", "device_id": paid.device, **paid.asks}
        await paid.socket.send_json_auto_id({**about, **data})
    for _ in range(3):
        assert (await paid.socket.receive_json())["success"]
    slow.ends.set()
    assert set(rules(paid)) == {1, 2}
    await paid.result("house_rules")
    assert slow.texts == ["Noch eine."]


async def test_the_same_rule_at_the_same_moment_is_said_once(
    paid,
    slow,
    board,  # noqa: F811
):
    keep = {"event": "bust", "text": "{name}, bitte singen."}
    await paid.at_once("keep_house_rule", *[keep] * 5)
    assert slow.texts == ["bitte singen."] and set(rules(paid)) == {1}
    for sound in folder(board).iterdir():
        sound.unlink()
    answers = await paid.at_once("house_rule_voice", *[{"number": 1}] * 5)
    assert slow.texts == ["bitte singen."] * 2
    assert all(answer == answers[0] and answer["sounds"][1] for answer in answers)


async def test_what_nobody_waits_for_any_more_counts_as_well(hass, paid, slow):
    """The engine may say it in spite of that."""
    room = (await paid.result("house_rules"))["voice"]["room"]
    slow.ends.clear()
    slow.begun = None
    rule = Rule(1, "bust", "Hallo zusammen.", "de")
    task = hass.async_create_task(
        rule_voice.async_record(
            hass, PACK, rule, [rule.text], rule_voice.Yes(), lambda: rule
        )
    )
    await until(lambda: slow.begun)
    task.cancel()
    await asyncio.gather(task, return_exceptions=True)
    left = (await paid.result("house_rules"))["voice"]["room"]
    assert left == room - len(rule.text)
    slow.ends.set()


async def test_only_whoever_writes_the_rules_has_a_paid_voice_say_one(
    paid,
    board,  # noqa: F811
    client,  # noqa: F811
    anybody,
):
    """And only the voice that this board has: another one may be a dearer one."""
    await paid.result("keep_house_rule", ready="bust_1", on=False)
    await anybody()
    await paid.board.async_set_household(everybody=False)
    assert await paid.sounds(number=1) is None
    await paid.board.async_set_household(
        everybody=True, options={"caller_voice": "Zoe"}
    )
    assert await paid.sounds(number=1) is None
    # Without one for all screens, the dashboards say which one it is.
    await paid.board.async_set_household(options={"caller_voice": None})
    assert await paid.sounds(number=1) is None
    assert client.asked == []
    with patch(
        "custom_components.homedarts.pack_use.async_dashboards", return_value=["Darts"]
    ):
        assert await paid.sounds(number=1) is not None
    assert len(client.asked) == 2
    client.asked.clear()
    await paid.result("keep_house_rule", event="bust", text="Noch eine.")
    assert client.asked == []


async def test_after_a_change_of_the_voice_one_tap_records_every_rule(
    paid,
    slow,
    board,  # noqa: F811
):
    keep = [
        {"ready": "twenty_six_1"},
        {"event": "bust", "text": "Holt Saft für alle, {name}."},
        {"event": "bust", "text": "Eine, die ruht."},
        {"event": "bust", "text": "{name} singt."},
        {"event": "bust", "text": "🍪"},
    ]
    for one in keep:
        told = await paid.result("keep_house_rule", **one)
    assert told["lacks"] == 0 and {rule["lacks"] for rule in told["rules"]} == {0}
    await paid.result("keep_house_rule", number=3, on=False)
    # Of the first one, somebody says the words themselves, and not those for children.
    await paid.result("house_rule_sound", number=1, audio=wav())
    for path in folder(board).glob("*.mp3"):
        path.unlink()
    slow.asked.clear()
    told = await paid.result("house_rules")
    each = [rule["lacks"] for rule in told["rules"]]
    assert each[2] > 0 and each[4] == 0
    assert told["lacks"] == each[0] + each[1] + each[3]
    # Nobody pays more than they have seen.
    less = told["lacks"] - 1
    assert await paid.error("record_house_rules", characters=less) == "dearer"
    assert slow.asked == []
    # Two taps at once pay once, and no page offers what is on its way.
    slow.ends.clear()
    about = {"device_id": paid.device, **paid.asks}
    much = {"characters": told["lacks"]}
    kind = f"{DOMAIN}/record_house_rules"
    slow.begun = None
    await paid.socket.send_json_auto_id({"type": kind, **about, **much})
    await until(lambda: slow.begun)
    await paid.socket.send_json_auto_id({"type": f"{DOMAIN}/house_rules", **about})
    meanwhile = (await paid.socket.receive_json())["result"]
    assert [rule["lacks"] for rule in meanwhile["rules"]] == [0, *each[1:]]
    slow.ends.set()
    done = (await paid.socket.receive_json())["result"]
    assert done["lacks"] == 0 and done["rules"][2]["lacks"] == each[2]
    assert sum(map(len, slow.texts)) == told["lacks"]
    await paid.result("record_house_rules", characters=0)
    assert len(slow.texts) == 4


async def lost(paid, board, client, *texts: str) -> dict:  # noqa: F811
    """Some rules whose sounds are gone, as after a change of the voice, and what the page
    then has of them."""
    for text in texts:
        await paid.result("keep_house_rule", event="bust", text=text, on=True)
    for path in folder(board).glob("*.mp3"):
        path.unlink()
    client.asked.clear()
    return await paid.result("house_rules")


def costs(client, each: float) -> None:  # noqa: F811
    """What a character of version 4 costs by the account and by its answers."""
    client.told[2].model_rates = SimpleNamespace(character_cost_multiplier=each)


async def test_the_rules_cost_what_the_page_says(
    hass,
    paid,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """In a voice that costs more than its characters: one rule by one tap, and all that it
    lacks with the button."""
    costs(client, 1.5)
    del hass.data[elevenlabs.PRICES]
    start = await spent(hass)
    told = await lost(paid, board, client, "{name} tanzt.", "Hallo zusammen.")
    each = [math.ceil(1.5 * len(text)) for text in ("tanzt.", "Hallo zusammen.")]
    assert told["voice"]["each"] == 1.5
    assert [rule["lacks"] for rule in told["rules"]] == each
    assert (told["lacks"], told["fits"]) == (sum(each), [1, 2])
    before = await spent(hass)
    told = await paid.result("record_house_rules", characters=told["lacks"])
    assert told["lacks"] == 0 and await spent(hass) == before + sum(each)
    # What the day has left is counted in the same way.
    assert told["room"] == rule_voice.A_DAY - (await spent(hass) - start)


@pytest.mark.parametrize("tap", ["record_house_rules", "keep_house_rule", "try"])
async def test_a_rule_that_costs_more_than_its_page_said_is_not_said(
    hass,
    paid,
    board,  # noqa: F811
    client,  # noqa: F811
    tap,
):
    told = await lost(paid, board, client, "Hallo zusammen.")
    before, shown = await spent(hass), told["lacks"]
    costs(client, 2)
    # The purse looks anew at its account.
    if tap == "record_house_rules":
        assert await paid.error(tap, characters=shown) == "dearer"
    elif tap == "keep_house_rule":
        await paid.result(tap, number=1, on=True, price=told["voice"]["each"])
    else:
        assert await paid.sounds(number=1) is None
    assert client.asked == [] and await spent(hass) == before
    # Then the page has the new number, and another tap pays it.
    told = await paid.result("house_rules")
    assert (told["lacks"], told["voice"]["each"]) == (2 * shown, 2)
    if tap == "record_house_rules":
        await paid.result(tap, characters=told["lacks"])
    elif tap == "keep_house_rule":
        await paid.result(tap, number=1, on=True, price=2)
    else:
        assert await paid.sounds(number=1)
    assert await spent(hass) == before + 2 * shown


async def test_what_the_answers_cost_ends_the_recording_of_all_rules(
    hass,
    paid,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """The account says less than its answers: nobody pays more than the button has said, but
    for the sentence that has told it."""
    client.heads = lambda text: {"character-cost": str(3 * len(text))}
    texts = [f"Hallo Nummer {number}." for number in range(1, 7)]
    client.account.character_limit = 10_000_000
    told = await lost(paid, board, client, *texts)
    # What the first ones have cost is known by now, and the page says it.
    assert told["lacks"] == 3 * sum(map(len, texts))
    hass.data[elevenlabs.TOOK].clear()
    shown, before = sum(map(len, texts)), await spent(hass)
    assert (await paid.result("house_rules"))["lacks"] == shown
    told = await paid.result("record_house_rules", characters=shown)
    assert len(client.asked) == 2 and await spent(hass) == before + shown
    assert told["lacks"] == 3 * sum(map(len, texts[2:]))


async def test_more_rules_than_a_day_has_room_for_come_day_by_day(
    hass,
    paid,
    board,  # noqa: F811
    client,  # noqa: F811
    freezer,
):
    """As many as there is room for with one tap, and the rest with the one of tomorrow."""
    long = "Wer das hier trifft, singt für alle ein Lied, und zwar ganz und gar"
    texts = [f"{long} {number}." for number in range(10, 16)]
    with patch.object(rule_voice, "A_DAY", 10_000):
        told = await lost(paid, board, client, *texts)
    one = len(texts[0])
    hass.data[rule_voice._TODAY].said = 0
    with patch.object(rule_voice, "A_DAY", 4 * one + 5):
        told = await paid.result("house_rules")
        assert (told["fits"], told["lacks"]) == ([1, 2, 3, 4], 4 * one)
        told = await paid.result("record_house_rules", characters=told["lacks"])
        assert [rule["lacks"] for rule in told["rules"]] == [0] * 4 + [one] * 2
        assert (told["fits"], told["lacks"], told["why"]) == ([], 0, "day")
        freezer.tick(timedelta(days=1))
        told = await paid.result("house_rules")
        assert (told["fits"], told["lacks"]) == ([5, 6], 2 * one)
        told = await paid.result("record_house_rules", characters=told["lacks"])
        assert (told["fits"], told["lacks"]) == ([], 0)
    assert len(client.asked) == 6


async def test_a_page_in_another_language_says_what_its_voice_costs_as_well(
    paid,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """The voice says no rule that is written there, but those that are there already."""
    told = await lost(paid, board, client, "Hallo zusammen.")
    paid.asks["language"] = "en"
    other = await paid.result("house_rules")
    assert other["voice"] is None
    for key in ("room", "why", "lacks", "fits"):
        assert other[key] == told[key]
    assert other["lacks"] > 0


async def test_a_rule_that_fails_counts_with_what_it_has_cost(
    hass,
    paid,
    board,  # noqa: F811
    client,  # noqa: F811
):
    """In the month and in the day."""
    await lost(paid, board, client, "Hallo zusammen.")
    before = await spent(hass)
    room = (await paid.result("house_rules"))["room"]

    async def fails(voice_id: str, **how):
        raise ApiError(422, cost=2, code="invalid", message="No")
        yield b""

    client.text_to_speech.convert = fails
    assert await paid.sounds(number=1) is None
    assert await spent(hass) == before + 2
    assert (await paid.result("house_rules"))["room"] == room - 2


async def test_what_fails_ends_the_recording_of_all_rules(
    paid,
    client,  # noqa: F811
    board,  # noqa: F811
    anybody,
):
    for number in range(3):
        await paid.result(
            "keep_house_rule", event="bust", text=f"{'Ja ' * number}Nein."
        )
    for path in folder(board).glob("*.mp3"):
        path.unlink()
    client.asked.clear()
    client.credits = 0
    told = await paid.result("record_house_rules", characters=99)
    assert told["lacks"] > 0 and len(client.asked) == 1
    await anybody()
    await paid.board.async_set_household(everybody=False)
    assert await paid.error("record_house_rules", characters=99) == "unauthorized"


async def test_the_same_words_again_are_the_same_rule(page, anybody):
    keep = {"event": "bust", "text": "{name} sings."}
    await page.result("keep_house_rule", **keep)
    await page.result("keep_house_rule", **keep, children=True)
    assert rules(page)[1].kids == keep["text"]
    # Nobody takes that back who doesn't say so.
    await page.result("keep_house_rule", **keep)
    assert rules(page)[1].kids == keep["text"]
    ready = READY["en"]["bust_1"]
    await page.result("keep_house_rule", event="bust", text=ready.say)
    told = await page.result("keep_house_rule", ready="bust_1")
    assert told["number"] == 2 and rules(page)[2].ready == "bust_1"
    # One that children don't see and that is off stays off, unless somebody says so.
    await page.result("keep_house_rule", number=1, children=False, on=False)
    page.board.games.sayings.mood = CHILDREN
    await anybody()
    await page.result("keep_house_rule", **keep)
    assert rules(page)[1].on is False and len(rules(page)) == 2
    await page.result("keep_house_rule", **keep, on=True)
    assert rules(page)[1].on is True


async def test_a_voice_that_its_provider_refuses_is_not_asked(
    paid,
    client,  # noqa: F811
):
    with patch.object(rule_voice, "async_refusal", return_value=Refusal.GONE):
        told = await paid.result("keep_house_rule", ready="bust_1")
    assert (told["voice"]["room"], told["voice"]["why"]) == (0, "refused")
    assert client.asked == []


async def test_an_account_without_credits_is_no_error(
    paid,
    client,  # noqa: F811
):
    client.credits = 3
    await paid.result("keep_house_rule", ready="bust_1")
    assert len(client.asked) == 1
    assert await paid.sounds(number=1) is None


# -- in one's own voice --------------------------------------------------------------------------


def wav(seconds: float = 1) -> str:  # noqa: F811
    return base64.b64encode(said(seconds)).decode()


async def test_somebody_says_a_rule_themselves(
    hass,
    at_home,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    await at_home.result("keep_house_rule", event="twenty_six", text=WORDS)
    told = await at_home.result("house_rule_sound", number=1, audio=wav())
    assert told["rules"][0]["own"] is True and told["number"] == 1
    # The name comes before it, as whoever speaks for everybody can't know it.
    first, own = await at_home.sounds(number=1)
    assert first is None and own.endswith(".wav") and own in there(board)
    await at_home.result("keep_house_rule", event="bust", text="Oh dear.")
    await at_home.result("house_rule_sound", number=2, audio=wav())
    assert len(await at_home.sounds(number=2)) == 1
    # It outlives what is tidied up, and other words are not what somebody has said.
    voice_recorder.keep_up(hass)
    await spoken(hass)
    assert own in there(board)
    await at_home.result("keep_house_rule", number=1, text="Breakfast for {name}.")
    assert rules(at_home)[1].own is None
    assert own not in await at_home.sounds(number=1)
    await spoken(hass)
    assert own not in there(board)
    # Where somebody has removed the file, the voice of the caller says it.
    (folder(board) / f"{rules(at_home)[2].own}.wav").unlink()
    assert (await at_home.sounds(number=2))[0].endswith(".mp3")
    await at_home.result("house_rule_sound", number=2, audio=None)
    assert not (await at_home.sounds(number=2))[0].endswith(".wav")


async def test_a_voice_at_home_has_no_price(hass, at_home, board, engine):  # noqa: F811
    """One tap records the rules that it has never said, and nobody asks what that costs."""
    await at_home.result("keep_house_rule", event="bust", text="Hallo.", on=True)
    for path in folder(board).glob("*.mp3"):
        path.unlink()
    engine.rendered.clear()
    lacks = (await at_home.result("house_rules"))["lacks"]
    await at_home.result("record_house_rules", characters=lacks)
    assert engine.rendered == ["Hallo."] and len(there(board)) == 1
    # Without a voice there is nothing to ask for either.
    await rule_voice.async_ask_price(hass, None)


async def test_what_can_not_be_kept_is_refused(at_home, monkeypatch):
    await at_home.result("keep_house_rule", ready="bust_1")
    long = wav(20)
    for audio in ("no base64", base64.b64encode(b"RIFF").decode(), long):
        error = (await at_home.ask("house_rule_sound", number=1, audio=audio))["error"]
        assert error["code"] == "home_assistant_error" and "WAV" in error["message"]

    def full(*_) -> None:
        raise OSError("No space left on device")

    monkeypatch.setattr(voice_takes, "_keep", full)
    assert await at_home.error("house_rule_sound", number=1, audio=wav()) == (
        "home_assistant_error"
    )
    with patch.object(at_home.hass.config, "media_dirs", {}):
        assert await at_home.error("house_rule_sound", number=1, audio=wav()) == (
            "home_assistant_error"
        )
    assert rules(at_home)[1].own is None


async def test_a_rule_that_goes_while_somebody_says_it_keeps_nothing(at_home):
    await at_home.result("keep_house_rule", ready="bust_1")

    async def gone(*_) -> str:
        rules(at_home).clear()
        return "ab"

    with patch("custom_components.homedarts.rule_api.async_own", gone):
        told = await at_home.result("house_rule_sound", number=1, audio=wav())
    assert told["rules"] == []


# -- what stays ------------------------------------------------------------------------------


async def test_the_sounds_stay_as_long_as_their_rule(
    hass,
    at_home,
    board,  # noqa: F811
    engine,  # noqa: F811
    freezer,
):
    await at_home.result("keep_house_rule", event="twenty_six", text=WORDS)
    await at_home.result("keep_house_rule", event="bust", text="Breakfast! {name}.")
    await at_home.result("house_rule_sound", number=1, audio=wav())
    sounds = there(board)
    assert len(sounds) == 3

    async def tidied() -> set[str]:
        await spoken(hass)
        return there(board)

    freezer.tick(timedelta(days=50))
    voice_recorder.keep_up(hass)
    assert await tidied() == sounds
    # What another rule says as well stays.
    await at_home.result("remove_house_rule", number=1)
    left = await tidied()
    assert len(left) == 1 and left < sounds
    await at_home.result("remove_house_rule", number=2)
    assert await tidied() == set()
    assert not (await takes(hass)._known())


# -- on the speakers of the board -----------------------------------------------------------------


async def test_no_sound_of_a_rule_goes_while_a_board_is_away(
    hass,
    at_home,
    board,  # noqa: F811
    freezer,
):
    """Nobody knows its rules then."""
    await at_home.result("keep_house_rule", event="twenty_six", text=WORDS)
    sounds = there(board)
    assert await hass.config_entries.async_unload(board.entry.entry_id)
    freezer.tick(timedelta(days=50))
    voice_recorder.keep_up(hass)
    await spoken(hass)
    assert there(board) == sounds
    assert await hass.config_entries.async_setup(board.entry.entry_id)
    voice_recorder.keep_up(hass)
    await spoken(hass)
    assert there(board) == sounds
    assert len(await at_home.sounds(number=1)) == 3


async def test_a_speaker_says_the_words_only_for_nothing(
    page,
    board,  # noqa: F811
    engine,  # noqa: F811
    client,  # noqa: F811
):
    """Where no recording has them: an engine that may cost would say a stranger's words each
    time that a rule comes true."""
    await page.result("keep_house_rule", event="twenty_six", text=WORDS)
    speaker = speakers_of(page.hass).board(board.entry)
    asked = {"sounds": None, "words": False}
    assert await page.result("house_rule_voice", number=1) == asked
    engine.supported_languages = ["de", "en", "en-GB"]
    speaker.set(engine=ELEVEN)
    assert await page.result("house_rule_voice", number=1) == asked
    speaker.set(engine=ENGINE)
    assert await page.result("house_rule_voice", number=1) == {**asked, "words": True}
