"""Films for the big moments: the user's own files of the media folder, by their names."""

import json
import os
import re
from pathlib import Path
from unittest.mock import patch

import pytest
from homeassistant.setup import async_setup_component

from custom_components.homedarts import films
from custom_components.homedarts.const import DOMAIN
from custom_components.homedarts.films import MOMENTS, film_moment, player_key
from custom_components.homedarts.tricks import TRICKS

ROOT = Path(__file__).parents[1]
CASES = json.loads((ROOT / "tests/fixtures/film_names.json").read_text("utf-8"))
FILM = b"a film of a few seconds"


@pytest.fixture
def media(hass, tmp_path) -> Path:
    """The media folder of Home Assistant."""
    hass.config.media_dirs = {"local": str(tmp_path / "media")}
    return tmp_path / "media"


@pytest.fixture
def place(media) -> Path:
    """The folder of the films."""
    folder = media / "homedarts" / "films"
    folder.mkdir(parents=True)
    return folder


@pytest.fixture
async def client(hass, media, hass_ws_client):
    assert await async_setup_component(hass, DOMAIN, {})
    # The views of the media are there before the first client freezes the routes.
    assert await async_setup_component(hass, "media_source", {})
    return await hass_ws_client(hass)


async def films_of(client) -> dict:
    await client.send_json_auto_id({"type": "homedarts/films"})
    answer = await client.receive_json()
    assert answer["success"] is True
    return answer["result"]


def test_the_name_of_a_film_says_its_moment_and_its_player():
    for name, (moment, player) in CASES["names"].items():
        assert film_moment(name) == (moment, player), name
    for name in CASES["none"]:
        assert film_moment(name) is None, name
    for same in CASES["players"]:
        assert len({player_key(name) for name in same}) == 1, same


def test_every_moment_that_the_games_tell_can_have_a_film():
    """The table of the documentation names them all, and the states of the tests have
    no other. What the bot tells of itself is no moment to show a film for."""
    page = (ROOT / "docs/entities.md").read_text("utf-8")
    table = page.split("| `type` | What happened | Besides |")[1].split("\n\n")[0]
    told = {
        kind
        for row in table.splitlines()[2:]
        for kind in re.findall(r"`(\w+)`", row.split("|")[1])
    }
    small = {"dart", "visit", "bot_pace", "bot_closer"}
    assert told == {*MOMENTS.values(), *small} - set(TRICKS)


async def test_the_films_of_the_media_folder_play_without_a_login(
    place, client, hass_client_no_auth
):
    """A film element of a browser can't log in, so each address is signed."""
    for name in ("180.mp4", "match_won-alex.webm", "100+ #1.mp4", "bust.gif"):
        (place / name).write_bytes(FILM)
    result = await films_of(client)
    assert result["folder"] == "media-source://media_source/local/homedarts/films"
    assert result["problems"] == []
    found = {film["file"]: film for film in result["films"]}
    assert [
        (film["file"], film["moment"], film["player"], film["picture"])
        for film in result["films"]
    ] == [
        ("100+ #1.mp4", "100+", "1", False),
        ("180.mp4", "180", None, False),
        ("bust.gif", "bust", None, True),
        ("match_won-alex.webm", "match_won", "alex", False),
    ]
    assert {film["size"] for film in result["films"]} == {len(FILM)}
    assert found["180.mp4"]["changed"] == int((place / "180.mp4").stat().st_mtime)
    browser = await hass_client_no_auth()
    for film in result["films"]:
        response = await browser.get(film["url"])
        assert response.status == 200, film["url"]
        assert await response.read() == FILM
    # Without its signature the address needs a login like any other.
    address = found["180.mp4"]["url"].partition("?")[0]
    assert address == "/media/local/homedarts/films/180.mp4"
    assert (await browser.get(address)).status == 401


async def test_a_file_that_cannot_be_a_film_says_why(tmp_path, place, client):
    for name in ("180.mp4", "winner.mp4", "bust.mp4", "notes.txt", ".180.mp4"):
        (place / name).write_bytes(FILM)
    (place / "bust.mp4").write_bytes(FILM * 2)
    # Home Assistant serves none of these, and a link must not lead out of the folder.
    for name in ("140~.mp4", "140..mp4"):
        (place / name).write_bytes(FILM)
    (tmp_path / "private.mp4").write_bytes(FILM)
    (place / "120.mp4").symlink_to(tmp_path / "private.mp4")
    (place / "121.mp4").symlink_to(place / "180.mp4")
    # A link to a file that is gone, as one that is deleted meanwhile.
    (place / "122.mp4").symlink_to(place / "gone.mp4")
    with patch.object(films, "MAX_SIZE", len(FILM)):
        result = await films_of(client)
    assert [film["file"] for film in result["films"]] == ["121.mp4", "180.mp4"]
    assert result["problems"] == [
        {"file": "bust.mp4", "problem": "size"},
        {"file": "winner.mp4", "problem": "name"},
    ]
    # Of a wrong folder, only so many files are looked at.
    with patch.object(films, "MAX_FILMS", 3):
        assert [film["file"] for film in (await films_of(client))["films"]] == [
            "121.mp4"
        ]


async def test_a_file_that_no_browser_shows_is_named_and_one_without_a_name_too(
    place, client
):
    """What somebody put there for a moment never vanishes without a word."""
    for name in ("180.mp4", "leg_won.heic", "140.MKV", "notes.txt", "180 (1).mp4"):
        (place / name).write_bytes(FILM)
    # From a USB stick of an old computer, whose names have another encoding.
    (place / os.fsdecode(b"match_won-J\xf6rg.mp4")).write_bytes(FILM)
    result = await films_of(client)
    assert [(film["file"], film["player"]) for film in result["films"]] == [
        ("180.mp4", None),
        ("180 (1).mp4", None),
    ]
    assert sorted((one["file"], one["problem"]) for one in result["problems"]) == [
        ("140.MKV", "type"),
        ("leg_won.heic", "type"),
        ("match_won-J?rg.mp4", "name"),
    ]


async def test_without_a_folder_there_are_no_films(hass, client):
    assert await films_of(client) == {
        "folder": "media-source://media_source/local/homedarts/films",
        "films": [],
        "problems": [],
    }
    hass.config.media_dirs = {}
    assert await films_of(client) == {"folder": None, "films": [], "problems": []}
