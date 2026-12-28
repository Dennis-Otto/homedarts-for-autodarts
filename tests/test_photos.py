"""Photos of the players: what may be one, who sees it, where it goes with its player, and that
nothing of it is anywhere else."""

import asyncio
import base64
import json
from dataclasses import replace
from http import HTTPStatus
from io import BytesIO
from logging import WARNING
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
    LARGEST_SENT,
    MOST_SCANS,
    STORAGE_KEY,
    LockedPhotosError,
    NoPhotoError,
    TooManyPhotosError,
    drawn_anew,
    photos_of,
)

from .local_helpers import dart, entity_id, setup_local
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


def test_a_picture_of_a_thousand_scans_keeps_no_processor_busy():
    """Every scan goes over all of the picture, however few bytes it has."""
    real = a_picture(progressive=True)
    assert 1 < real.count(b"\xff\xda") <= MOST_SCANS
    assert drawn_anew(real)
    last = real[real.rindex(b"\xff\xda") : -2]
    many = real[:-2] + last * 1000 + real[-2:]
    assert len(many) < LARGEST_PHOTO
    with patch.object(module, "MOST_SCANS", 5000):
        # Pillow would draw it, scan by scan.
        assert drawn_anew(many)
    with (
        patch.object(module.Image, "open", side_effect=AssertionError),
        pytest.raises(NoPhotoError),
    ):
        drawn_anew(many)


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


@pytest.mark.expected_errors
async def test_a_photo_that_is_too_long_leaves_nothing_in_the_log(
    hass, at_home, caplog
):
    """The refusal of a schema quotes what came in."""
    much = sent(PICTURE) + "A" * LARGEST_SENT
    answer = await at_home.ask(photo=much)
    assert answer["error"]["code"] == "invalid_format"
    logged = [one.getMessage() for one in caplog.records if one.levelno >= WARNING]
    assert much[:40] not in str(logged)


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
    # The name was mistyped, which the menu of the player puts right.
    await board.async_rename_player("Aex", "Mia")
    assert at_home.shown()[0] == {"Mia": token}
    assert "mia" in practice.profiles.players and "aex" not in practice.profiles.players
    # An undo takes back no photo, and nobody without a profile keeps one.
    before = practice.checkpoint()
    leo = await at_home.photo("Leo")
    practice.rewind(before, [], [], NOW)
    assert "leo" in practice.profiles.players
    await photos_of(hass).async_sweep()
    assert at_home.shown()[0] == {"Mia": token, "Leo": leo}


@pytest.mark.parametrize("darts", [0, 1])
@pytest.mark.parametrize("known", [False, True])
@pytest.mark.parametrize("there", [False, True])
async def test_somebody_else_in_the_seat_gets_no_photo(
    hass, at_home, darts, known, there
):
    """Mia has a photo and has thrown at the other board, or nowhere yet, and Kim takes her
    seat."""
    board, practice = at_home.ours, at_home.ours.games.practice
    if there:
        at_home.theirs.games.practice.profiles.visit("Mia", 60, NOW)
    if known:
        practice.profiles.visit("Kim", 60, NOW)
    token = await at_home.photo("Mia")
    practice.profiles.born("Mia", "05-17")
    practice.profiles.call("Mia", {"words": "Doppel-Mia", "cheek": ""})
    await board.async_start_game(501, names=["Mia", "Alex"], legs=1)
    if darts:
        practice.track([dart("T20")], now=NOW)
    assert await board.async_set_player_name(0, "Kim")
    assert practice.names[:2] == ["Kim", "Alex"]
    assert at_home.shown() == [{"Mia": token}] * 2
    # Neither does anything else of hers, and she is still a player here.
    mia, kim = (practice.profiles.players.get(one) for one in ("mia", "kim"))
    assert (mia.birthday, mia.nick["words"]) == ("05-17", "Doppel-Mia")
    assert not kim or (kim.birthday, kim.nick) == ("", {})
    await photos_of(hass).async_sweep()
    assert at_home.shown() == [{"Mia": token}] * 2


async def test_somebody_else_in_the_seat_of_a_player_of_another_board(hass, at_home):
    """Without a photo, it is the other board that knows Mia."""
    board, profiles = at_home.ours, at_home.ours.games.practice.profiles
    at_home.theirs.games.practice.profiles.visit("Mia", 60, NOW)
    profiles.born("Mia", "05-17")
    profiles.call("Mia", {"words": "Doppel-Mia", "cheek": ""})
    profiles.dress("Mia", {"hat": "crown"})
    profiles.choose_caller("Mia", "northern-lad")
    before = replace(profiles.players["mia"])
    await board.async_start_game(501, names=["Mia", "Alex"], legs=1)
    assert await board.async_set_player_name(0, "Kim")
    assert profiles.players["mia"] == before and "kim" not in profiles.players


async def test_a_name_that_only_this_board_knows_may_be_mistyped(hass, at_home):
    """What somebody chose under it goes along, as before."""
    board, profiles = at_home.ours, at_home.ours.games.practice.profiles
    profiles.born("Mai", "05-17")
    profiles.call("Mai", {"words": "Doppel-Mia", "cheek": ""})
    await board.async_start_game(501, names=["Mai", "Alex"], legs=1)
    assert await board.async_set_player_name(0, "Mia")
    mia = profiles.players["mia"]
    assert (mia.birthday, mia.nick["words"]) == ("05-17", "Doppel-Mia")
    assert "mai" not in profiles.players


async def test_the_photo_and_the_voice_of_a_player_stay_together(hass, at_home):
    """Each has a place of its own, and both go wherever their player goes."""
    board, practice = at_home.ours, at_home.ours.games.practice
    await board.async_start_game(501, names=["Alex", "Sam"], legs=1)
    before = practice.checkpoint()

    def voice(name: str) -> str | None:
        row = practice.snapshot()["scores"][practice.names.index(name)]
        return row.get("own_caller")

    # Whoever takes a dart back takes neither back, also for somebody who is new here.
    practice.track([dart("T20")], now=NOW)
    token = await at_home.photo("Sam")
    await board.async_choose_caller("Sam", "will")
    practice.rewind(before, [], [], NOW)
    assert (at_home.shown(), voice("Sam")) == ([{"Sam": token}] * 2, "will")
    # Without the photo there is still the voice, and the other way round.
    await at_home.ask("Sam")
    assert (at_home.shown(), voice("Sam")) == ([{}, {}], "will")
    token = await at_home.photo("Sam")
    await board.async_choose_caller("Sam", "")
    practice.rewind(before, [], [], NOW)
    assert (at_home.shown(), voice("Sam")) == ([{"Sam": token}] * 2, None)
    # A new name takes both along, and nothing stays of somebody who is deleted.
    await board.async_choose_caller("Sam", "will")
    await board.async_rename_player("Sam", "Robin")
    assert (at_home.shown(), voice("Robin")) == ([{"Robin": token}] * 2, "will")
    assert await board.async_delete_player("Robin")
    assert at_home.shown() == [{}, {}] and practice.caller_of("Robin") == ""


async def test_her_own_name_in_other_letters_is_still_hers(hass, at_home):
    token = await at_home.photo("Mia")
    await at_home.ours.async_start_game(501, names=["Mia", "Alex"], legs=1)
    assert await at_home.ours.async_set_player_name(0, "MIA")
    assert at_home.ours.games.practice.names[0] == "MIA"
    assert at_home.shown() == [{"Mia": token}] * 2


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
    photos = photos_of(hass)
    with pytest.raises(LockedPhotosError):
        await photos.async_set("Alex", PICTURE)
    with pytest.raises(LockedPhotosError):
        await photos.async_remove("Alex")
    # Nothing else touches the file either, such as a backup, a new name or a deleted player.
    await photos.async_bring({"Alex": sent()})
    await photos.async_rename("Alex", "Robin")
    await photos.async_forget("Robin")
    await photos.async_sweep()
    assert photos.tokens() == {} and hass_storage[STORAGE_KEY] == newer
    assert caplog.text.count("The photos of the players can't be read") == 1


async def test_a_page_hears_why_no_photo_can_come_or_go(hass, at_home, hass_storage):
    token = await at_home.photo()
    before = dict(hass_storage[STORAGE_KEY])
    with patch.object(photos_of(hass), "_locked", True):
        for photo in (sent(), None):
            answer = await at_home.ask(photo=photo)
            assert answer["error"]["code"] == "photos_locked"
    assert at_home.shown() == [{"Alex": token}] * 2
    assert hass_storage[STORAGE_KEY] == before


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
    # One that was removed since comes back with the backup too, as the pages say.
    await board.async_photo("Alex", None)
    await call(
        hass, "restore", config_entry_id=entry.entry_id, file=file, mode="replace"
    )
    await hass.async_block_till_done()
    assert sorted(photos_of(hass).tokens()) == ["Alex", "Sam"]
    # The last board goes, and the photos with it.
    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert photos_of(hass).tokens() == {} and STORAGE_KEY not in hass_storage
    assert (await add_board(hass, aioclient_mock)).entry_id


async def test_a_backup_is_trusted_no_more_than_a_page(hass, at_home):
    for photo in (None, ["Alex"], {"%": sent()}, {"Sam": 5}, {"Sam": sent(b"<svg/>")}):
        await photos_of(hass).async_bring(photo)
    assert photos_of(hass).tokens() == {}
    # What is none counts as well, or a file could keep the board busy for ever.
    with patch.object(module, "MOST_PHOTOS", 2):
        await photos_of(hass).async_bring({"A": "", "B": "", "Sam": sent()})
    assert photos_of(hass).tokens() == {}
    with patch.object(module, "MOST_PHOTOS", 1):
        await photos_of(hass).async_bring(
            {"Alex": sent(with_place(PICTURE)), "Sam": sent()}
        )
        assert list(photos_of(hass).tokens()) == ["Alex"]
        # Counted before it is drawn, and a backup with more than a house can have is no more work.
        with patch.object(module, "drawn_anew", side_effect=AssertionError):
            with pytest.raises(TooManyPhotosError):
                await photos_of(hass).async_set("Sam", PICTURE)
            await photos_of(hass).async_bring({"alex": sent(), "Sam": sent()})
    (token,) = photos_of(hass).tokens().values()
    assert PLACE not in photos_of(hass).picture(token)


async def test_two_photos_at_once_never_share_the_last_place(hass, at_home):
    with patch.object(module, "MOST_PHOTOS", 1):
        told = await asyncio.gather(
            *(photos_of(hass).async_set(name, PICTURE) for name in ("Alex", "Sam")),
            return_exceptions=True,
        )
    assert [type(one) for one in told].count(TooManyPhotosError) == 1
    assert len(photos_of(hass).tokens()) == 1
