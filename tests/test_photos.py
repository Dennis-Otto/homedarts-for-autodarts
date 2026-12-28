"""Photos of the players: what may be one, who sees it, where it goes with its player, and that
nothing of it is anywhere else."""

import base64
import json
from http import HTTPStatus
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

import pytest
from homeassistant.setup import async_setup_component
from PIL import Image

from custom_components.homedarts import photos as module
from custom_components.homedarts.const import DOMAIN
from custom_components.homedarts.diagnostics import async_get_config_entry_diagnostics
from custom_components.homedarts.export import csv_text, profile_rows
from custom_components.homedarts.photos import (
    LARGEST_PHOTO,
    STORAGE_KEY,
    NoPhotoError,
    TooManyPhotosError,
    drawn_anew,
    photos_of,
)

from .local_helpers import entity_id, setup_local
from .test_backup import add_board, call, media  # noqa: F401 -- a fixture
from .test_manual_board import setup_manual
from .test_sayings import NOW

PLACE = b"52.5200 N, 13.4050 E"


def a_picture(side=(400, 400), kind="JPEG", mode="RGB", **more) -> bytes:
    """A drawn face, on any side and as any file."""
    drawn = Image.new(mode, side, 90 if mode == "L" else None)
    kept = BytesIO()
    drawn.save(kept, kind, **more)
    return kept.getvalue()


def with_place(picture: bytes) -> bytes:
    """The same as a phone would have made it: with the place in its hidden data, a word of
    the maker, and more behind the end."""
    exif = b"Exif\x00\x00" + PLACE
    hidden = b"\xff\xe1" + (len(exif) + 2).to_bytes(2, "big") + exif
    word = b"\xff\xfe" + (len(PLACE) + 2).to_bytes(2, "big") + PLACE
    return picture[:2] + hidden + word + picture[2:] + PLACE


PICTURE = a_picture()


def sent(picture: bytes = PICTURE) -> str:
    return base64.b64encode(picture).decode()


def test_a_photo_is_drawn_anew_without_what_was_hidden_in_it():
    came = with_place(PICTURE)
    assert came.count(PLACE) == 3
    kept = drawn_anew(came)
    assert PLACE not in kept and b"Exif" not in kept
    with Image.open(BytesIO(kept)) as image:
        assert (image.format, image.mode, image.size) == ("JPEG", "RGB", (400, 400))
        assert not image.getexif() and "comment" not in image.info
    # A grey one and one of a printer are pictures as well.
    for mode in ("L", "CMYK"):
        with Image.open(BytesIO(drawn_anew(a_picture(mode=mode)))) as image:
            assert image.mode == "RGB"


@pytest.mark.parametrize(
    "picture",
    [
        b"",
        b"<svg xmlns='http://www.w3.org/2000/svg' onload='alert(1)'/>",
        # The name and the first bytes say one thing, the rest another.
        PICTURE[:4] + b"<script>alert(1)</script>",
        # Cut off in the middle, so that nobody can read it to its end.
        PICTURE[: len(PICTURE) // 2],
        a_picture(kind="PNG"),
        a_picture(kind="GIF"),
        a_picture((400, 300)),
        a_picture((63, 63)),
        a_picture((513, 513)),
        PICTURE + b"\x00" * LARGEST_PHOTO,
    ],
)
def test_anything_but_a_small_square_jpeg_is_no_photo(picture):
    with pytest.raises(NoPhotoError):
        drawn_anew(picture)


def test_a_bomb_is_never_unpacked():
    """A small file that says it is huge."""
    at = PICTURE.index(b"\xff\xc0") + 5
    huge = PICTURE[:at] + b"\xff\xdc\xff\xdc" + PICTURE[at + 4 :]
    with pytest.raises(NoPhotoError):
        drawn_anew(huge)


@pytest.fixture
async def at_home(hass, aioclient_mock, hass_ws_client, device_registry):
    """A house with two boards at which Alex plays, and a page that asks the first one."""
    assert await async_setup_component(hass, "http", {})
    entry = await setup_local(hass, aioclient_mock)
    other = await setup_manual(hass)
    here, there = (one.runtime_data.local for one in (entry, other))
    for board in (here, there):
        board.games.practice.profiles.visit("Alex", 60, NOW)
    device = device_registry.async_get_device_by_identifier(
        (DOMAIN, here.board_id), entry.entry_id
    )
    client = await hass_ws_client(hass)

    class Home:
        first, second = entry, other
        ours, theirs = here, there

        async def ask(self, name="Alex", photo=None, by=client, **more) -> dict:
            await by.send_json_auto_id(
                {
                    "type": "homedarts/photo",
                    "device_id": device.id,
                    "name": name,
                    "photo": photo,
                    **more,
                }
            )
            return await by.receive_json()

        async def photo(self, name="Alex", picture=PICTURE) -> str:
            token = (await self.ask(name, sent(picture)))["result"]["photo"]
            assert len(token) == 22
            return token

        def shown(self) -> list[dict[str, str]]:
            """What the pages of both boards read."""
            return [
                hass.states.get(
                    entity_id(hass, "sensor", "player_profiles", board.board_id)
                ).attributes["photos"]
                for board in (here, there)
            ]

    return Home()


# -- setting it, and who sees it ----------------------------------------------------------


@pytest.mark.expected_errors
async def test_a_photo_shows_at_every_board_and_only_behind_the_login(
    hass,
    at_home,
    hass_client,
    hass_client_no_auth,
    hass_ws_client,
    hass_read_only_access_token,
    hass_storage,
):
    assert at_home.shown() == [{}, {}]
    token = await at_home.photo("alex", with_place(PICTURE))
    assert at_home.shown() == [{"alex": token}] * 2
    page = await hass_client()
    answer = await page.get(f"/api/homedarts/photo/{token}")
    assert answer.status == HTTPStatus.OK
    assert answer.headers["Content-Type"] == "image/jpeg"
    assert answer.headers["Cache-Control"] == "private, no-store"
    assert answer.headers["X-Content-Type-Options"] == "nosniff"
    assert "default-src 'none'" in answer.headers["Content-Security-Policy"]
    body = await answer.read()
    assert body.startswith(b"\xff\xd8") and PLACE not in body
    stranger = await hass_client_no_auth()
    answer = await stranger.get(f"/api/homedarts/photo/{token}")
    assert answer.status == HTTPStatus.UNAUTHORIZED
    for wrong in ("x", token[:-1], "..", "alex"):
        answer = await page.get(f"/api/homedarts/photo/{wrong}")
        assert answer.status == HTTPStatus.NOT_FOUND
    # Home Assistant lets no path that leads out get this far.
    answer = await page.get("/api/homedarts/photo/..%2F..%2Fsecrets.yaml")
    assert answer.status == HTTPStatus.BAD_REQUEST
    # Another photo has another token, and the one before is gone.
    second = await at_home.photo("Alex")
    assert second != token and at_home.shown() == [{"Alex": second}] * 2
    gone = await page.get(f"/api/homedarts/photo/{token}")
    assert gone.status == HTTPStatus.NOT_FOUND
    # Whoever takes it away leaves nothing of it.
    assert (await at_home.ask())["result"] == {"photo": None}
    assert at_home.shown() == [{}, {}] and STORAGE_KEY not in hass_storage
    assert (await at_home.ask())["result"] == {"photo": None}

    for wrong in (sent(b"x"), "", "*", sent(a_picture((400, 300)))):
        assert (await at_home.ask(photo=wrong))["error"]["code"] == "invalid_format"
    assert (await at_home.ask("%#", sent()))["error"]["code"] == "invalid_format"
    wrong = await at_home.ask(photo=sent(), device_id="nobody")
    assert wrong["error"]["code"] == "not_found"
    guest = await hass_ws_client(hass, hass_read_only_access_token)
    answer = await at_home.ask(photo=sent(), by=guest)
    assert answer["error"]["code"] == "unauthorized"
    with patch.object(module, "MOST_PHOTOS", 1):
        await at_home.photo()
        await at_home.photo()
        assert (await at_home.ask("Sam", sent()))["error"]["code"] == "photos_full"
    assert list(at_home.shown()[0]) == ["Alex"]


async def test_nothing_of_a_photo_is_anywhere_else(hass, at_home, caplog):
    token = await at_home.photo()
    kept = sent(photos_of(hass).picture(token))
    told = json.dumps(
        [
            await async_get_config_entry_diagnostics(hass, at_home.first),
            at_home.ours.data,
            csv_text("profiles", profile_rows(at_home.ours)),
        ],
        default=str,
    )
    # Of Home Assistant itself, a log for whoever looks for a fault has every message.
    logged = [
        one.getMessage() for one in caplog.records if one.name.startswith("custom_")
    ]
    for secret in (token, kept, sent()):
        assert secret not in told and secret not in str(logged)
    # The database of Home Assistant keeps no token.
    state = hass.states.get(entity_id(hass, "sensor", "player_profiles"))
    assert "photos" in state.state_info["unrecorded_attributes"]


# -- with its player ------------------------------------------------------------------------


async def test_a_photo_goes_along_with_its_player(hass, at_home, hass_storage):
    token = await at_home.photo()
    await at_home.ours.async_rename_player("Alex", "ALEX")
    assert at_home.shown() == [{"ALEX": token}] * 2
    await at_home.ours.async_rename_player("ALEX", "Robin")
    assert at_home.shown() == [{"Robin": token}] * 2
    # Two that become one: a photo that is there stays, else it takes the other one.
    kim = await at_home.photo("Kim")
    await at_home.ours.async_rename_player("Robin", "Kim")
    assert at_home.shown() == [{"Kim": kim}] * 2
    at_home.ours.games.practice.profiles.visit("Sam", 60, NOW)
    await at_home.ours.async_rename_player("Kim", "Sam")
    assert at_home.shown() == [{"Sam": kim}] * 2
    assert list(hass_storage[STORAGE_KEY]["data"]["photos"]) == ["Sam"]
    # Gone at one board, gone in the house.
    assert await at_home.ours.async_delete_player("sam")
    assert at_home.shown() == [{}, {}] and STORAGE_KEY not in hass_storage


async def test_whoever_plays_for_the_first_time_has_a_photo_too(hass, at_home):
    board, practice = at_home.ours, at_home.ours.games.practice
    token = await at_home.photo("Aex")
    assert "aex" in practice.profiles.players
    await board.async_start_game(501, names=["Aex", "Sam"], legs=1)
    # The name was mistyped.
    assert await board.async_set_player_name(0, "Mia")
    assert at_home.shown()[0] == {"Mia": token}
    assert "mia" in practice.profiles.players and "aex" not in practice.profiles.players
    # One without a photo is as before.
    practice.profiles.meet("San")
    assert await board.async_set_player_name(1, "San")
    assert await board.async_set_player_name(1, "Sana")
    assert "sana" not in practice.profiles.players
    # An undo takes back no photo, and nobody without a profile keeps one.
    before = practice.checkpoint()
    leo = await at_home.photo("Leo")
    practice.rewind(before, [], [], NOW)
    assert "leo" in practice.profiles.players
    await photos_of(hass).async_sweep()
    assert at_home.shown()[0] == {"Mia": token, "Leo": leo}


# -- the store ------------------------------------------------------------------------------


async def test_the_photos_are_there_after_a_restart(
    hass, aioclient_mock, hass_storage, caplog
):
    good = {"token": "a" * 22, "picture": sent()}
    hass_storage[STORAGE_KEY] = {
        "version": 1,
        "minor_version": 1,
        "key": STORAGE_KEY,
        "data": {
            "photos": {
                "Alex": good,
                # Nobody at any board has this name any more.
                "Gone": {**good, "token": "b" * 22},
                "No token": {**good, "token": "../x"},
                "No picture": {**good, "picture": "*"},
                "Nothing": None,
                "Less": {"token": "c" * 22, "picture": 5},
            }
        },
    }
    with patch.object(module.Photos, "async_sweep"):
        entry = await setup_local(hass, aioclient_mock)
    assert set(photos_of(hass).tokens()) == {"Alex", "Gone"}
    entry.runtime_data.local.games.practice.profiles.visit("Alex", 60, NOW)
    other = await setup_manual(hass)
    # A board that isn't loaded may still know them.
    assert await hass.config_entries.async_unload(other.entry_id)
    await photos_of(hass).async_sweep()
    assert set(photos_of(hass).tokens()) == {"Alex", "Gone"}
    assert await hass.config_entries.async_setup(other.entry_id)
    await photos_of(hass).async_sweep()
    assert photos_of(hass).tokens() == {"Alex": "a" * 22}
    assert "can't be read" not in caplog.text


async def test_photos_of_a_newer_release_stay_as_they_are(hass, hass_storage, caplog):
    newer = {"version": 9, "minor_version": 1, "key": STORAGE_KEY, "data": {}}
    hass_storage[STORAGE_KEY] = dict(newer)
    assert await async_setup_component(hass, DOMAIN, {})
    assert photos_of(hass).tokens() == {}
    assert "The photos of the players can't be read" in caplog.text
    await photos_of(hass).async_set("Alex", PICTURE)
    assert hass_storage[STORAGE_KEY] == newer


# -- backups --------------------------------------------------------------------------------


async def read(hass, file: str) -> dict:
    return json.loads(await hass.async_add_executor_job(Path(file).read_text, "utf-8"))


async def test_a_board_that_comes_back_brings_the_photos_along(
    hass,
    aioclient_mock,
    hass_storage,
    media,  # noqa: F811 -- the fixture
):
    entry = await setup_local(hass, aioclient_mock)
    board = entry.runtime_data.local
    await board.async_photo("Alex", PICTURE)
    await board.async_photo("Sam", PICTURE)
    file = (await call(hass, "backup", config_entry_id=entry.entry_id))["path"]
    held = (await read(hass, file))["photos"]
    assert sorted(held) == ["Alex", "Sam"]
    # Alex has another photo by now, which stays, and Kim came later.
    another = await board.async_photo("Alex", PICTURE)
    await board.async_delete_player("Sam")
    await board.async_photo("Kim", PICTURE)
    await call(
        hass, "restore", config_entry_id=entry.entry_id, file=file, mode="replace"
    )
    await hass.async_block_till_done()
    tokens = photos_of(hass).tokens()
    assert sorted(tokens) == ["Alex", "Sam"] and tokens["Alex"] == another
    # The last board goes, and the photos with it.
    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert photos_of(hass).tokens() == {} and STORAGE_KEY not in hass_storage
    assert (await add_board(hass, aioclient_mock)).entry_id


async def test_a_backup_is_trusted_no_more_than_a_page(hass, at_home):
    for photo in (None, ["Alex"], {"%": sent()}, {"Sam": 5}, {"Sam": sent(b"<svg/>")}):
        await photos_of(hass).async_bring(photo)
    assert photos_of(hass).tokens() == {}
    with patch.object(module, "MOST_PHOTOS", 1):
        await photos_of(hass).async_bring(
            {"Alex": sent(with_place(PICTURE)), "Sam": sent()}
        )
        assert list(photos_of(hass).tokens()) == ["Alex"]
        with pytest.raises(TooManyPhotosError):
            await photos_of(hass).async_set("Sam", PICTURE)
    (token,) = photos_of(hass).tokens().values()
    assert PLACE not in photos_of(hass).picture(token)
