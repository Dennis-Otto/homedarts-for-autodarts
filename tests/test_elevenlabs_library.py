"""A voice from the library of ElevenLabs: which ones the settings list, what one hears of them,
and how one of them moves into the account. Nobody asks ElevenLabs for anything here: its client
is a stand-in, see test_elevenlabs.py. The browser test does the same with the client that Home
Assistant installs."""

import asyncio
import base64
from datetime import date
from types import SimpleNamespace

import aiohttp
import pytest

from custom_components.homedarts import elevenlabs, elevenlabs_library
from custom_components.homedarts.engines import lacks_voices
from custom_components.homedarts.pack_files import Voice

from .test_elevenlabs import ELEVEN, VOICE, ApiError, allows, client, seconds  # noqa: F401
from .test_voice_gone import comes
from .test_voice_recorder import (
    ask,
    board,  # noqa: F401
    commands,  # noqa: F401
    engine,  # noqa: F401
    record,
    told,  # noqa: F401
)

STORAGE = "https://storage.googleapis.com/eleven-public-prod/own/voices"
ASKED = {"language": "de", "engine": ELEVEN, "spoken": "de-DE"}
# Two of the default voices, and who follows them.
WILL, WARREN = "bIHbv24MWmeRgasZH58o", "7QN34D2r3hCNwbOYIeK0"
BRIAN, SAWYER = "nPczCjzI2devNBz1zQrb", "8dEUmyPMdDdK91vboYih"


def shared(voice: str, name: str, **more) -> SimpleNamespace:
    """A voice of the library, as the reference of ElevenLabs shows it."""
    return SimpleNamespace(
        **{
            "voice_id": voice,
            "public_owner_id": f"owner of {voice}",
            "name": name,
            "description": "A calm voice.",
            "use_case": "narrative_story",
            "descriptive": "calm",
            "gender": "Male",
            "category": "professional",
            "language": "de",
            "rate": 1,
            "fiat_rate": None,
            "live_moderation_enabled": False,
            "notice_period": 90,
            "preview_url": f"{STORAGE}/{voice}.mp3",
            "verified_languages": [],
        }
        | more
    )


class Library:
    """What of the client knows the library, and the voices of the account."""

    def __init__(self, voices: list) -> None:
        self.voices = voices
        self.asked: list[dict] = []
        self.taken: list[tuple[str, str, str]] = []
        self.looked: list[str] = []
        self.fails: Exception | None = None
        self.pages = 1
        # The first page that doesn't come.
        self.ends: int | None = None
        # What the account says of a voice, by its identifier.
        self.account: dict[str, SimpleNamespace] = {}

    async def get_shared(self, **how):
        self.asked.append(how)
        if self.fails:
            raise self.fails
        if how["page"] == self.ends:
            raise ApiError(429, code="rate_limit_exceeded")
        words = how.get("search", "").lower()
        found = [
            voice
            for voice in self.voices
            if voice is None or words in f"{voice.voice_id} {voice.name}".lower()
        ]
        return SimpleNamespace(voices=found, has_more=how["page"] < self.pages - 1)

    async def share(self, *, public_user_id: str, voice_id: str, new_name: str):
        self.taken.append((public_user_id, voice_id, new_name))
        if self.fails:
            raise self.fails
        own = f"own-{voice_id}"
        sharing = SimpleNamespace(
            status="copied", enabled_in_library=True, original_voice_id=voice_id
        )
        self.account[own] = SimpleNamespace(
            voice_id=own,
            name=new_name,
            description="Deep",
            labels=None,
            category="professional",
            sharing=sharing,
        )
        return SimpleNamespace(voice_id=own)

    async def get(self, voice_id: str):
        self.looked.append(voice_id)
        if voice_id not in self.account:
            raise ApiError(404, code="voice_not_found")
        return self.account[voice_id]


@pytest.fixture
def library(client):  # noqa: F811
    client.voices = Library(
        [
            shared("calm", "Kai - Ruhig", gender=None),
            shared("show", "Jo - Showmaster", notice_period=730),
        ]
    )
    return client.voices


async def eleven(socket) -> dict | None:
    """What the settings say of ElevenLabs."""
    answer = await ask(socket, "voice_engines", language="de")
    found = [one for one in answer["result"]["engines"] if one["account"]]
    return found[0] if found else None


async def listed(socket, **more) -> list[dict]:
    return (await ask(socket, "library_voices", **ASKED, **more))["result"]["voices"]


async def take(socket, voice: str) -> dict:
    return await ask(socket, "take_voice", language="de", engine=ELEVEN, voice=voice)


async def refused(socket, kind: str, **more) -> dict:
    answer = await ask(socket, kind, **{"language": "de", "engine": ELEVEN} | more)
    assert answer["success"] is False, answer
    return answer["error"]


# -- the list --------------------------------------------------------------------------------


async def test_the_voices_of_a_language(hass, hass_ws_client, client, library):  # noqa: F811
    socket = await hass_ws_client(hass)
    assert (await eleven(socket))["library"] is True
    # Nothing is asked before somebody opens the list.
    assert library.asked == []
    answer = await ask(socket, "library_voices", **ASKED)
    calm = {
        "voice": "calm",
        "name": "Kai - Ruhig",
        "about": "A calm voice.",
        "gender": None,
        "notice": 90,
        "show": False,
        "own": None,
    }
    show = {
        "voice": "show",
        "name": "Jo - Showmaster",
        "about": "A calm voice.",
        "gender": "male",
        "notice": 730,
        "show": True,
        "own": None,
    }
    assert answer["result"] == {"voices": [calm, show], "more": False}
    how = {
        "page_size": 100,
        "page": 0,
        "sort": "usage_character_count_1y",
        "include_custom_rates": False,
        "include_live_moderated": False,
        "language": "de",
    }
    assert library.asked == [how]
    # Whoever looks for something finds it in the whole library.
    assert [one["voice"] for one in await listed(socket, search=" Jo ")] == ["show"]
    assert library.asked[1] == how | {"search": "Jo"}
    # A long list ends somewhere, and says so.
    library.asked.clear()
    library.pages = 9
    answer = await ask(socket, "library_voices", **ASKED)
    assert (answer["result"]["more"], len(answer["result"]["voices"])) == (True, 2)
    assert [asked["page"] for asked in library.asked] == [0, 1, 2]
    # And none of it has counted anything.
    assert client.asked == []


async def test_a_page_that_fails_leaves_the_others(hass, hass_ws_client, library):
    """Nobody loses what is there already, and the list says that there are others besides."""
    library.pages, library.ends = 9, 1
    socket = await hass_ws_client(hass)
    answer = await ask(socket, "library_voices", **ASKED)
    assert [one["voice"] for one in answer["result"]["voices"]] == ["calm", "show"]
    assert answer["result"]["more"] is True
    assert [asked["page"] for asked in library.asked] == [0, 1]
    assert (await take(socket, "show"))["success"] is True
    # Without the first one there is nothing to show, only why.
    library.ends = 0
    assert "429" in (await refused(socket, "library_voices", spoken="de"))["message"]


def test_whatever_a_page_shows_is_there_to_take():
    """Also what was on an earlier list and has come back after many others."""
    lists = [
        {
            f"{name}{n}": elevenlabs_library._read(shared(f"{name}{n}", name))
            for n in range(300)
        }
        for name in "abcd"
    ]
    shelf = elevenlabs_library.Shelf()
    for found in (*lists, lists[0]):
        shelf.put(found)
        assert found.keys() <= shelf.voices.keys()
    # And no more than a thousand.
    assert len(shelf.voices) == 1_000


async def test_a_list_that_is_gone_can_be_opened_again(hass, hass_ws_client, library):
    """Home Assistant has restarted with the page open: the voice is still in the library, so
    nobody says otherwise."""
    socket = await hass_ws_client(hass)
    await listed(socket)
    hass.data.pop(elevenlabs_library.SHELVES)
    for kind, more in (("library_sample", {"spoken": "de"}), ("take_voice", {})):
        error = await refused(socket, kind, voice="show", **more)
        assert error["message"].startswith("HomeDarts hat diese Liste nicht mehr")
        assert error["translation_key"] == "voice_library_again"
    await listed(socket)
    assert (await take(socket, "show"))["success"] is True


async def test_what_the_list_leaves_out(hass, hass_ws_client, library):
    """A dearer voice and one whose every text is checked, also where ElevenLabs lists them,
    and whatever nobody could take or hear by its name."""
    library.voices = [
        shared("dear", "Dear", rate=2.5),
        shared("checked", "Checked", live_moderation_enabled=True),
        shared("", "Nobody"),
        shared("nameless", " \n "),
        shared("ownerless", "Ownerless", public_owner_id=None),
        None,
        shared("odd", "Odd", rate="much", notice_period="long", gender=3),
        shared("wild", "W\u202eild\n" * 40, description="ab " * 200, notice_period=0),
    ]
    socket = await hass_ws_client(hass)
    odd, wild = await listed(socket)
    assert (odd["voice"], odd["notice"], odd["gender"]) == ("odd", None, None)
    # What strangers write is one line, and not too long.
    assert wild["name"].startswith("W?ild W?ild") and len(wild["name"]) == 60
    assert wild["about"].endswith("ab a …") and len(wild["about"]) <= 162
    assert wild["notice"] is None


@pytest.mark.parametrize(
    ("name", "suits"),
    [
        ("Olivia - Upbeat podcast host", True),
        ("Uwe - Moderator mit Wumms", True),
        ("Ingo - für Shows und Gewinnspiele", True),
        ("Marta - Presentadora de estadio", True),
        ("Luc - Animateur de soirée", True),
        ("Daan - Omroeper", True),
        ("Kai - Shower of rain", False),
        ("Maya - Calm, moderate pace", False),
    ],
)
def test_who_suits_a_show(name, suits):
    assert elevenlabs.suits_a_show(name) is suits


async def test_the_list_says_why_there_is_none(hass, hass_ws_client, client, library):  # noqa: F811
    socket = await hass_ws_client(hass)
    for err, says, key in (
        (ApiError(403, code="insufficient_permissions"), "Voices", "right"),
        (ApiError(402, code="paid_plan_required"), "bezahltes Abo", "paid"),
        (TimeoutError(), "nicht rechtzeitig", "slow"),
    ):
        library.fails = err
        error = await refused(socket, "library_voices", spoken="de")
        assert says in error["message"]
        # The page shows the way to the key by this, in every language.
        assert error["translation_key"] == f"voice_library_{key}"
    library.fails = ApiError(503, message="Busy")
    error = await refused(socket, "library_voices", spoken="de")
    assert "Busy" in error["message"]
    library.fails = None

    async def odd(**how):
        return SimpleNamespace(voices="many")

    library.get_shared = odd
    error = await refused(socket, "library_voices", spoken="de")
    assert "versteht die Antwort" in error["message"]
    # A client that looks different is asked for nothing.
    calls: list = []
    library.get_shared = lambda words: calls.append(words)
    error = await refused(socket, "library_voices", spoken="de")
    assert error["message"].startswith("Mit dieser Version von Home Assistant")
    client.voices = SimpleNamespace(get_shared=odd)
    assert (await eleven(socket))["library"] is False
    for kind, more in (
        ("library_voices", {"spoken": "de"}),
        ("library_sample", {"spoken": "de", "voice": "show"}),
        ("take_voice", {"voice": "show"}),
    ):
        error = await refused(socket, kind, **more)
        assert error["message"].startswith("Mit dieser Version von Home Assistant")
    assert calls == []


@pytest.mark.parametrize(
    ("tier", "paid"), [("free", False), ("creator", True), (None, None), (7, None)]
)
async def test_the_settings_know_whether_the_plan_has_the_library(
    hass,
    hass_ws_client,
    client,  # noqa: F811
    library,
    tier,
    paid,
):
    socket = await hass_ws_client(hass)
    client.account.tier = tier
    assert (await eleven(socket))["account"]["paid"] is paid


# -- a sample ----------------------------------------------------------------------------------


async def test_a_sample_comes_from_the_storage_of_elevenlabs(
    hass,
    hass_ws_client,
    aioclient_mock,
    client,  # noqa: F811
    library,
):
    """In the language of the caller where there is one, and through Home Assistant: the page
    names the voice alone."""
    german = SimpleNamespace(language="de", preview_url=f"{STORAGE}/show-de.mp3")
    english = SimpleNamespace(language="EN", preview_url=f"{STORAGE}/show-en.mp3")
    none = SimpleNamespace(language="nl", preview_url=None)
    library.voices[1].verified_languages = [german, english, none]
    for name in ("show", "show-de", "show-en"):
        aioclient_mock.get(f"{STORAGE}/{name}.mp3", content=f"ID3 {name}".encode())
    socket = await hass_ws_client(hass)
    await listed(socket)
    for spoken, name in (("de-DE", "show-de"), ("en-GB", "show-en"), ("nl", "show")):
        asked = ASKED | {"spoken": spoken, "voice": "show"}
        [sound] = (await ask(socket, "library_sample", **asked))["result"]["sounds"]
        assert base64.b64decode(sound["audio"]).decode() == f"ID3 {name}"
        assert sound["type"] == "audio/mpeg"
    # Nothing of the account goes along, and nothing counts.
    for _, _, _, headers in aioclient_mock.mock_calls:
        assert not {name.lower() for name in headers or {}} & {"xi-api-key", "cookie"}
    assert client.asked == []


@pytest.mark.parametrize(
    "address",
    [
        "",
        "not an address",
        "http://storage.googleapis.com/eleven-public-prod/a.mp3",
        "https://storage.googleapis.com/someone-else/a.mp3",
        "https://storage.googleapis.com:8443/eleven-public-prod/a.mp3",
        "https://me@storage.googleapis.com/eleven-public-prod/a.mp3",
        "https://storage.googleapis.com.example/eleven-public-prod/a.mp3",
        "https://elevenlabs.io.example/a.mp3",
        "https://homeassistant.local/a.mp3",
        "https://192.168.1.2/a.mp3",
    ],
)
async def test_no_other_address_is_asked(
    hass, hass_ws_client, aioclient_mock, library, address
):
    library.voices[0].preview_url = address
    socket = await hass_ws_client(hass)
    await listed(socket)
    error = await refused(socket, "library_sample", spoken="de", voice="calm")
    assert error["message"].startswith("Von dieser Stimme gibt es gerade keine Probe")
    assert aioclient_mock.mock_calls == []


@pytest.mark.parametrize(
    "answer",
    [
        {"status": 404},
        {"status": 302, "headers": {"Location": "http://192.168.1.2/"}},
        {"content": b""},
        {"content": b"x" * 5_000_001},
        {"exc": aiohttp.ClientError()},
        {"exc": TimeoutError()},
    ],
)
async def test_a_sample_that_nobody_can_hear(
    hass, hass_ws_client, aioclient_mock, library, answer
):
    aioclient_mock.get(f"{STORAGE}/calm.mp3", **answer)
    socket = await hass_ws_client(hass)
    await listed(socket)
    error = await refused(socket, "library_sample", spoken="de", voice="calm")
    assert error["message"].startswith("Von dieser Stimme gibt es gerade keine Probe")
    assert len(aioclient_mock.mock_calls) == 1


async def test_a_sample_of_elevenlabs_itself(
    hass, hass_ws_client, aioclient_mock, library
):
    address = "https://api.eu.elevenlabs.io/samples/a.mp3"
    library.voices[0].preview_url = address
    aioclient_mock.get(address, content=b"ID3")
    socket = await hass_ws_client(hass)
    await listed(socket)
    asked = ASKED | {"voice": "calm"}
    assert (await ask(socket, "library_sample", **asked))["success"] is True


# -- taking one ----------------------------------------------------------------------------------


@pytest.mark.usefixtures("told")
async def test_a_voice_of_the_library_speaks_at_once(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    engine,  # noqa: F811
    library,
):
    socket, other = await hass_ws_client(hass), await hass_ws_client(hass)
    # Nobody takes what nobody has seen.
    error = await refused(socket, "take_voice", voice="show")
    assert error["message"].startswith("HomeDarts hat diese Liste nicht mehr")
    assert library.asked == []
    await listed(socket)
    # Two taps at once, on two pages, take it once.
    both = await asyncio.gather(*(take(one, "show") for one in (socket, other)))
    assert [answer["result"] for answer in both] == [{"voice": "own-show"}] * 2
    assert library.taken == [("owner of show", "show", "Jo - Showmaster")]
    # What the account says of it is asked for with each tap, and counts nothing.
    assert (library.looked, client.asked) == (["own-show"] * 2, [])
    now = await eleven(socket)
    [jo] = [one for one in now["voices"] if one["voice"] == "own-show"]
    assert (jo["name"], jo["announcer"], jo["until"]) == ("Jo - Showmaster", True, None)
    # The list knows it by now.
    owns = {one["voice"]: one["own"] for one in await listed(socket)}
    assert owns == {"calm": None, "show": "own-show"}
    voice = {"engine": ELEVEN, "language": "de", "voice": "own-show", "name": "Jo"}
    voice["model"] = "eleven_v4"
    end = await record(hass, socket, voice=voice, budget=allows(50_000))
    assert (end["pack"], end["state"]) == ("Jo de", "done")
    assert {asked["voice_id"] for asked in client.asked} == {"own-show"}
    # Everybody can have it, so its recipe can be shared.
    assert elevenlabs.in_library(hass, ELEVEN, "own-show") is True


async def test_a_voice_that_is_deleted_at_elevenlabs_can_be_taken_again(
    hass,
    hass_ws_client,
    client,  # noqa: F811
    library,
):
    """Its integration asks for the voices only when it starts, so nobody has told here."""
    socket = await hass_ws_client(hass)
    await listed(socket)
    assert (await take(socket, "show"))["result"] == {"voice": "own-show"}
    # As after a restart: Home Assistant itself knows it.
    client.entry.runtime_data.voices = [library.account["own-show"]]
    hass.data.pop(elevenlabs.ADDED)

    async def odd(voice_id: str):
        return SimpleNamespace(voice="somebody")

    # While ElevenLabs doesn't say that it is gone, it counts as there.
    looks = library.get
    for library.get in (None, odd):
        assert (await take(socket, "show"))["result"] == {"voice": "own-show"}
    library.get = looks
    assert len(library.taken) == 1
    library.account.clear()
    library.fails = ApiError(400, message="You have too many")
    error = await refused(socket, "take_voice", voice="show")
    assert "You have too many" in error["message"]
    library.fails = None
    # From then on, nobody claims that it is there.
    assert [one["own"] for one in await listed(socket)] == [None, None]
    voices = [one["voice"] for one in (await eleven(socket))["voices"]]
    assert "own-show" not in voices
    assert (await take(socket, "show"))["result"] == {"voice": "own-show"}
    assert [one["own"] for one in await listed(socket)] == [None, "own-show"]


async def test_a_taken_voice_without_a_word_of_the_account(
    hass, hass_ws_client, library
):
    """It is there all the same, by what the library has said of it."""
    library.get = None
    socket = await hass_ws_client(hass)
    await listed(socket)
    take = {"language": "de", "engine": ELEVEN, "voice": "show"}
    assert (await ask(socket, "take_voice", **take))["result"] == {"voice": "own-show"}
    assert elevenlabs.in_library(hass, ELEVEN, "own-show") is True
    assert lacks_voices(hass) is False


@pytest.mark.parametrize(
    ("err", "says"),
    [
        (ApiError(403, code="insufficient_permissions"), "Voices auch zum Schreiben"),
        (ApiError(403, code="voice_access_denied"), "bezahltes Abo"),
        (ApiError(404, code="voice_not_found"), "in der Bibliothek nicht mehr"),
        (TimeoutError(), "nicht rechtzeitig"),
        (ApiError(400, message="You have too many"), "You have too many"),
    ],
)
async def test_a_voice_that_nobody_can_take_says_why(
    hass, hass_ws_client, library, err, says
):
    socket = await hass_ws_client(hass)
    await listed(socket)
    library.fails = err
    error = await refused(socket, "take_voice", voice="show")
    assert says in error["message"]
    # The next tap asks again.
    library.fails = None
    take = {"language": "de", "engine": ELEVEN, "voice": "show"}
    assert (await ask(socket, "take_voice", **take))["success"] is True


async def test_an_answer_without_a_voice_takes_none(hass, hass_ws_client, library):
    async def share(**how):
        return SimpleNamespace(voice_id=None)

    library.share = share
    socket = await hass_ws_client(hass)
    await listed(socket)
    error = await refused(socket, "take_voice", voice="show")
    assert "versteht die Antwort" in error["message"]


@pytest.mark.expected_errors
async def test_only_whoever_may_record_takes_a_voice(
    hass, hass_ws_client, hass_read_only_access_token, library
):
    guest = await hass_ws_client(hass, hass_read_only_access_token)
    commands_ = {  # What a page sends.
        "library_voices": ASKED,
        "library_sample": ASKED | {"voice": "show"},
        "take_voice": {"language": "de", "engine": ELEVEN, "voice": "show"},
    }
    for kind, message in commands_.items():
        answer = await ask(guest, kind, **message)
        assert answer["error"]["code"] == "unauthorized"
    socket = await hass_ws_client(hass)
    for kind, wrong in (
        ("library_voices", {"search": "a" * 101}),
        ("library_voices", {"engine": "light.lamp"}),
        ("library_sample", {"voice": ""}),
        ("take_voice", {"voice": "a" * 256}),
    ):
        answer = await ask(socket, kind, **commands_[kind] | wrong)
        assert answer["error"]["code"] == "invalid_format", kind
    assert (library.asked, library.taken) == ([], [])


# -- who follows a default voice ---------------------------------------------------------------


def test_each_default_voice_has_a_successor_of_its_own():
    """The identifiers of ElevenLabs have twenty letters and digits: a slip would lead to
    nobody."""
    known = elevenlabs_library._SUCCESSORS
    assert known.keys() == elevenlabs.DEFAULTS.keys()
    new = [voice for voice, _ in known.values()]
    assert (len(known), len(set(new))) == (19, 19)
    for voice in (*known, *new):
        assert len(voice) == 20 and voice.isalnum()
    assert not known.keys() & set(new)
    assert known[WILL] == (WARREN, "Warren - Effortless and Cool")


@pytest.mark.usefixtures("told")
async def test_a_voice_that_goes_says_who_follows(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    engine,  # noqa: F811
    freezer,
    library,
):
    socket = await hass_ws_client(hass)
    freezer.move_to("2026-12-27 12:00:00+00:00")
    engine.voices["de"] = [WILL, "c1"]
    of = {"description": None, "labels": None, "sharing": None}
    client.entry.runtime_data.voices = [
        SimpleNamespace(voice_id=WILL, name="Will", **of, category="premade"),
        SimpleNamespace(voice_id="c1", name="Own", **of, category="generated"),
        # A client that looks different may have anything here.
        SimpleNamespace(name="Nobody", sharing=None),
    ]
    own, will = (await eleven(socket))["voices"]
    warren = {"voice": WARREN, "name": "Warren - Effortless and Cool", "own": None}
    assert (own["successor"], will["successor"]) == (None, warren)
    voice = VOICE | {"voice": WILL, "name": "Will"}
    await record(hass, socket, voice=voice, budget=allows(50_000))
    [pack] = (await ask(socket, "voice_packs"))["result"]["packs"]
    assert (pack["until"], pack["successor"]) == ("2026-12-31", warren)
    # Nobody has asked for the library so far. The first tap does, by its identifier.
    assert library.asked == []
    library.voices.append(shared(WARREN, "Warren - Effortless and Cool"))
    take = {"language": "de", "engine": ELEVEN, "voice": WARREN}
    taken = (await ask(socket, "take_voice", **take))["result"]
    assert taken == {"voice": f"own-{WARREN}"}
    [asked] = library.asked
    assert (asked["search"], "language" in asked) == (WARREN, False)
    [pack] = (await ask(socket, "voice_packs"))["result"]["packs"]
    assert pack["successor"] == warren | {"own": taken["voice"]}
    # Whoever has recorded that one as well needs no word about it.
    voice = VOICE | {"voice": taken["voice"], "name": "Warren"}
    await record(hass, socket, voice=voice, budget=allows(50_000))
    packs = (await ask(socket, "voice_packs"))["result"]["packs"]
    assert [one["successor"] for one in packs] == [None, None]
    # One that is no default voice has none, also when it goes.
    assert elevenlabs_library.successor(hass, ELEVEN, "c1") is None
    assert elevenlabs_library.successor(hass, ELEVEN, None) is None


async def test_a_successor_is_found_by_its_name_as_well(
    hass, hass_ws_client, aioclient_mock, library
):
    aioclient_mock.get(f"{STORAGE}/{SAWYER}.mp3", content=b"ID3")
    socket = await hass_ws_client(hass)
    asked = ASKED | {"voice": SAWYER}
    # While the library doesn't have it, nobody claims that it does.
    error = await refused(socket, "library_sample", spoken="de", voice=SAWYER)
    assert error["message"].startswith("Diese Stimme gibt es in der Bibliothek nicht")
    name = "Sawyer - Midnight Storyteller"
    assert [asked["search"] for asked in library.asked] == [SAWYER, name]
    found = shared(SAWYER, name)

    async def by_name(**how):
        voices = [found] if how["search"] == name else []
        return SimpleNamespace(voices=voices, has_more=False)

    library.get_shared = by_name
    assert (await ask(socket, "library_sample", **asked))["success"] is True


# -- a voice that its owner takes back ------------------------------------------------------------


def withdrawn(voice: str, until) -> SimpleNamespace:
    sharing = SimpleNamespace(
        status="copied", enabled_in_library=True, disable_at_unix=until
    )
    return SimpleNamespace(
        voice_id=voice,
        name="Brian",
        description=None,
        labels=None,
        category="professional",
        sharing=sharing,
    )


# -- back to a plan that costs nothing ------------------------------------------------------------


@pytest.mark.usefixtures("told")
async def test_nobody_asks_in_vain_after_going_back_to_the_free_plan(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    client,  # noqa: F811
    library,
):
    """Whoever has paid for a month keeps all that is recorded, and hears before the first new
    name that this voice waits for a paid plan. It ends by itself with one."""
    socket = await hass_ws_client(hass)
    client.account.tier = "creator"
    library.account["b1"] = withdrawn("b1", None)
    client.entry.runtime_data.voices = [library.account["b1"]]
    await record(hass, socket, voice=VOICE, budget=allows(50_000))

    async def pack() -> tuple:
        [one] = (await ask(socket, "voice_packs"))["result"]["packs"]
        return one["voice_refused"], one["borrowed"]

    async def waits() -> list[tuple[str, bool]]:
        voices = (await eleven(socket))["voices"]
        return [(one["voice"], one["needs_plan"]) for one in voices]

    assert set(await waits()) == {("a1", False), ("b1", False)}
    assert await pack() == (None, True)
    client.account.tier = "free"
    # Such a voice stands last, and one of one's own speaks on.
    assert await waits() == [("a1", False), ("b1", True)]
    assert await pack() == ("denied", True)
    # Whoever names no voice, such as for words on a speaker, hears the chosen one.
    assert elevenlabs.needs_plan(hass, ELEVEN, None) is False
    chosen = {elevenlabs.CONF_VOICE: "b1"}
    hass.config_entries.async_update_entry(client.entry, options=chosen)
    assert elevenlabs.needs_plan(hass, ELEVEN, None) is True
    client.asked.clear()
    await comes(hass, board, "Kim", 300)
    assert client.asked == []
    # A tap may ask all the same. Should ElevenLabs say it, nobody claims otherwise any more.
    assert (await record(hass, socket, pack="Brian de"))["state"] == "done"
    assert {asked["voice_id"] for asked in client.asked} == {"b1"}
    assert ("b1", False) in await waits()
    assert await pack() == (None, True)
    assert elevenlabs.needs_plan(hass, ELEVEN, None) is False
    # As after a restart.
    hass.data.pop(elevenlabs.SPOKE)
    assert await pack() == ("denied", True)
    # The same once the chosen one has spoken without a name.
    elevenlabs.has_spoken(hass, ELEVEN, None)
    assert await pack() == (None, True)
    hass.data.pop(elevenlabs.SPOKE)
    client.account.tier = "starter"
    assert ("b1", False) in await waits()
    assert await pack() == (None, True)


async def test_a_new_key_may_not_tell_its_plan(hass, hass_ws_client, client, library):  # noqa: F811
    """What another key has told of its plan is nothing about this one."""
    socket = await hass_ws_client(hass)
    client.account.tier = "free"
    client.entry.runtime_data.voices = [withdrawn("b1", None)]

    async def waits() -> tuple[bool | None, bool]:
        now = await eleven(socket)
        [one] = [one for one in now["voices"] if one["voice"] == "b1"]
        return now["account"]["paid"], one["needs_plan"]

    assert await waits() == (False, True)
    answers = client.user.subscription.get

    async def refuses():
        raise ApiError(401, code="missing_permissions")

    # An answer that fails for once changes nothing.
    client.user.subscription.get = refuses
    assert await waits() == (None, True)
    # Whoever enters another key loads the integration anew.
    before = client.entry.runtime_data
    client.entry.runtime_data = SimpleNamespace(client=client, voices=before.voices)
    assert await waits() == (None, False)
    client.user.subscription.get = answers
    assert await waits() == (False, True)
    # A plan counts also where nobody tells how much of it is left.
    client.account.character_limit = None
    client.account.tier = "creator"
    assert await waits() == (True, False)
    client.account.tier = None
    assert await waits() == (None, False)


@pytest.mark.parametrize("odd", [0, -1, "soon", True, 10**20, float("nan")])
async def test_a_day_that_nobody_can_read_is_none(hass, client, odd):  # noqa: F811
    client.entry.runtime_data.voices = [withdrawn("b1", odd)]
    voice = Voice(ELEVEN, "de", "b1")
    assert elevenlabs.last_day(hass, voice, date(2027, 1, 1)) is None
