"""Files of a release on GitHub: which addresses people may type, and that nothing of it
leads anywhere else."""

import io
from itertools import pairwise
from unittest.mock import patch

import aiohttp
import pytest
from homeassistant.exceptions import HomeAssistantError
from yarl import URL

from custom_components.homedarts import github_release
from custom_components.homedarts.github_release import Release, async_load

LATEST = "https://github.com/kim/voice/releases/latest/download/voice.json"
TAGGED = "https://github.com/kim/voice/releases/download/v1/voice.json"
SERVER = "https://release-assets.githubusercontent.com/a/b?sig=c"
VOICE = Release("kim", "voice")


@pytest.mark.parametrize(
    ("address", "release"),
    [
        ("kim/voice", VOICE),
        ("  https://github.com/kim/voice/ ", VOICE),
        ("https://github.com/kim/voice.git", VOICE),
        ("http://www.github.com/kim/voice", VOICE),
        ("github.com/kim/voice/releases", VOICE),
        ("https://github.com/kim/voice/releases/latest", VOICE),
        (
            "https://github.com/kim/voice.de/releases/tag/v1.0",
            Release("kim", "voice.de", "v1.0"),
        ),
    ],
)
def test_an_address_as_people_copy_it(address, release):
    assert Release.of(address) == release
    assert Release.of(release.page) == release
    # Where the next version would be: a page with a tag stays what it is for ever.
    assert release.newest.page == f"https://github.com/{release.source}"
    assert release.newest.is_of(release) and release.is_of(release.newest)
    assert Release("KIM", release.repo.upper()).is_of(release)
    assert not Release("sam", release.repo).is_of(release)


@pytest.mark.parametrize(
    "address",
    [
        *("", "kim", "kim/", "kim/voice/tree/main", "kim/..", "../kim", "-kim/voice"),
        *(
            "https://evil.example/kim/voice",
            "https://github.com.evil.example/kim/voice",
        ),
        *("https://kim@github.com/kim/voice", "https://github.com:8443/kim/voice"),
        *("kim/voice?x", "kim/voice#x", "kim/voice/releases/tag/../..", "k im/voice"),
        *("file:///etc/passwd", "kim/voice/releases/tag/a%2Fb", "kím/voice"),
    ],
)
def test_an_address_that_leads_elsewhere(address):
    with pytest.raises(HomeAssistantError) as error:
        Release.of(address)
    assert error.value.translation_key == "voice_shared_address"


async def load(hass, release: Release = VOICE, most: int = 100) -> bytes:
    file = io.BytesIO()
    await async_load(hass, release, "voice.json", most, file)
    return file.getvalue()


def moved(aioclient_mock, *way: str, status: int = 302) -> None:
    for url, to in pairwise(way):
        aioclient_mock.get(url, status=status, headers={"Location": to})


async def test_the_latest_release_leads_to_a_server_of_github(hass, aioclient_mock):
    moved(aioclient_mock, LATEST, TAGGED, SERVER)
    aioclient_mock.get(SERVER, content=b"voice")
    assert await load(hass) == b"voice"
    # A renamed repository, with a way of its own.
    aioclient_mock.clear_requests()
    moved(aioclient_mock, TAGGED, "/kim/new/voice.json", status=301)
    aioclient_mock.get("https://github.com/kim/new/voice.json", content=b"new")
    assert await load(hass, Release("kim", "voice", "v1")) == b"new"
    for _, _, _, headers in aioclient_mock.mock_calls:
        assert headers == {"Accept-Encoding": "identity"}


@pytest.mark.parametrize(
    ("to", "host"),
    [
        ("http://github.com/kim/voice", "github.com"),
        ("https://homeassistant.local:8123/api", "homeassistant.local"),
        ("https://192.168.1.1/", "192.168.1.1"),
        ("https://githubusercontent.com.evil.example/a", "githubusercontent.com.evil"),
        ("https://evilgithubusercontent.com/a", "evilgithubusercontent.com"),
        ("https://kim@github.com/a", "github.com"),
        ("https://github.com:8443/a", "github.com"),
        ("file:///etc/passwd", "?"),
    ],
)
async def test_it_follows_no_redirect_out_of_github(hass, aioclient_mock, to, host):
    moved(aioclient_mock, LATEST, to)
    with pytest.raises(HomeAssistantError) as error:
        await load(hass)
    assert error.value.translation_key == "voice_shared_elsewhere"
    assert error.value.translation_placeholders["host"].startswith(host)
    assert aioclient_mock.call_count == 1


async def test_it_does_not_run_in_circles(hass, aioclient_mock):
    moved(aioclient_mock, LATEST, TAGGED, LATEST)
    with pytest.raises(HomeAssistantError) as error:
        await load(hass)
    assert error.value.translation_key == "voice_shared_elsewhere"
    assert aioclient_mock.call_count == 6


@pytest.mark.parametrize(
    ("answer", "key", "says"),
    [
        ({"status": 404}, "voice_shared_missing", "kim/voice"),
        ({"status": 429}, "voice_shared_wait", ""),
        ({"status": 503}, "voice_shared_status", "503"),
        ({"exc": TimeoutError()}, "voice_shared_unreachable", "no answer in time"),
        (
            {"exc": aiohttp.ClientConnectionError("No route")},
            *("voice_shared_unreachable", "No route"),
        ),
        ({"content": b"x" * 101}, "voice_shared_large", "voice.json"),
    ],
)
async def test_what_goes_wrong_has_words(
    hass, aioclient_mock, caplog, answer, key, says
):
    """In the language of the user, so what is only there in English is in the log."""
    aioclient_mock.get(LATEST, **answer)
    with pytest.raises(HomeAssistantError) as error:
        await load(hass)
    assert error.value.translation_key == key
    told = " ".join((error.value.translation_placeholders or {}).values())
    unreachable = key == "voice_shared_unreachable"
    assert says in (caplog.text if unreachable else told)
    assert not (unreachable and told)


async def test_the_size_counts_as_it_comes(hass, aioclient_mock):
    aioclient_mock.get(LATEST, content=b"x" * 100)
    with patch.object(github_release, "_CHUNK", 7):
        assert await load(hass) == b"x" * 100


async def test_nobody_waits_long_and_nothing_is_told_of_this_home(hass, caplog):
    """A home without a way to the internet, with the very session of Home Assistant."""
    assert github_release.PATIENCE.sock_connect == 10
    made = {}

    class Session:
        def get(self, url, **asked):
            made.update(asked, url=url)
            raise aiohttp.ClientConnectionError("No route to host")

        def detach(self):
            made["detached"] = True

    def create(_, **how):
        made.update(how)
        return Session()

    with (
        patch.object(github_release, "async_create_clientsession", create),
        pytest.raises(HomeAssistantError) as error,
    ):
        await load(hass)
    assert error.value.translation_key == "voice_shared_unreachable"
    assert "can't reach GitHub: No route to host" in caplog.text
    assert made["url"] == URL(LATEST)
    assert made["allow_redirects"] is False and made["auto_decompress"] is False
    assert isinstance(made["cookie_jar"], aiohttp.DummyCookieJar)
    assert made["detached"] is True
