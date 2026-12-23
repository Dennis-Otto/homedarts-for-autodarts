"""homedarts.save_highlight: a photo that is on disk, or an error that says why not."""

import asyncio
import io
import re
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch
from urllib.parse import quote

import pytest
import voluptuous as vol
from homeassistant.components.camera import Image
from homeassistant.core import Context
from homeassistant.exceptions import (
    HomeAssistantError,
    ServiceValidationError,
    Unauthorized,
)
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import MockConfigEntry

from custom_components.homedarts.const import DOMAIN
from custom_components.homedarts.highlights import (
    board_of,
    clip_about,
    name_part,
    photo_stem,
)
from custom_components.homedarts.media_source import highlight
from custom_components.homedarts.services import SAVE_HIGHLIGHT_SCHEMA

from .local_helpers import BASE, JPEG, camera_picture, setup_cameras

# The moment of the photos, 21:05:33 in the time zone of the tests.
TAKEN = "2026-09-26 21:05:33-07:00"
STAMP = "2026-09-26_21-05-33"


def folders(hass, config: Path, media: Path) -> Path:
    """The configuration folder and a media folder that Home Assistant allows
    writing to, as it sets them up; returns the folder of the gallery."""
    hass.config.config_dir = str(config)
    hass.config.media_dirs = {"local": str(media)}
    hass.config.allowlist_external_dirs = {str(config / "www"), str(media)}
    return media / "homedarts" / "highlights"


async def save(hass, **data) -> dict:
    return await hass.services.async_call(
        DOMAIN, "save_highlight", data, blocking=True, return_response=True
    )


@pytest.mark.parametrize(
    "media",
    # /media on Home Assistant OS and in a container, the media folder in the
    # configuration folder elsewhere.
    ["media", "config/media"],
    ids=["home_assistant_os", "core"],
)
async def test_a_saved_photo_is_on_disk_and_opens_in_the_media_browser(
    hass, aioclient_mock, tmp_path, hass_client, media
):
    gallery = folders(hass, tmp_path / "config", tmp_path / media)
    camera, *_ = await setup_cameras(hass, aioclient_mock, 0)
    camera_picture(aioclient_mock, 0)
    saved = await save(hass, camera=camera, player="Alex Bee", label="180")
    file = Path(saved["photo"]).name
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}_Alex Bee_180\.jpg", file)
    assert saved == {
        "photo": str((gallery / file).resolve()),
        "photo_url": f"/media/local/homedarts/highlights/{quote(file)}",
    }
    assert await hass.async_add_executor_job(Path(saved["photo"]).read_bytes) == JPEG
    # The gallery reads the player and the score from the name.
    photo = highlight(Path(saved["photo"]))
    assert (photo.player, photo.score, photo.checkout) == ("Alex Bee", 180, False)
    # The address is the one of Home Assistant's media folder, behind its login.
    assert await async_setup_component(hass, "media_source", {})
    response = await (await hass_client()).get(saved["photo_url"])
    assert response.status == 200
    assert await response.read() == JPEG


async def test_a_photo_in_another_allowed_folder_has_no_address(
    hass, aioclient_mock, tmp_path, freezer
):
    freezer.move_to(TAKEN)
    folders(hass, tmp_path / "config", tmp_path / "media")
    share = tmp_path / "share"
    hass.config.allowlist_external_dirs.add(str(share))
    camera, *_ = await setup_cameras(hass, aioclient_mock, 0)
    camera_picture(aioclient_mock, 0)
    saved = await save(hass, camera=camera, folder=f" {share}/darts/ ")
    assert saved == {
        "photo": str((share / "darts" / f"{STAMP}.jpg").resolve()),
        "photo_url": "",
    }
    # In a folder of the media folder, the media browser has it, too.
    darts = tmp_path / "media" / "darts"
    saved = await save(hass, camera=camera, folder=str(darts), label="checkout-121")
    file = f"{STAMP}_checkout-121.jpg"
    assert saved == {
        "photo": str((darts / file).resolve()),
        "photo_url": f"/media/local/darts/{file}",
    }


@pytest.mark.parametrize(
    ("folder", "local"), [("www", "/local/"), ("www/darts", "/local/darts/")]
)
async def test_a_photo_in_www_gets_a_name_that_cannot_be_guessed_and_its_address(
    hass, aioclient_mock, tmp_path, freezer, folder, local
):
    """Home Assistant serves www at /local/ without a login: a photo and a clip
    there get a random part in their names, as an export does, and their
    /local/ addresses."""
    freezer.move_to(TAKEN)
    config = tmp_path / "config"
    folders(hass, config, tmp_path / "media")
    camera, *_ = await setup_cameras(hass, aioclient_mock, 0)
    hass.services.async_register("camera", "record", lambda call: None)
    names = []
    for _ in range(2):
        camera_picture(aioclient_mock, 0)
        saved = await save(
            hass,
            camera=camera,
            folder=folder,
            player="Alex Bee",
            label="180",
            clip_camera="camera.room",
        )
        photo = Path(saved["photo"])
        assert re.fullmatch(rf"{STAMP}_Alex Bee_180-[0-9a-f]{{16}}\.jpg", photo.name)
        assert photo.parent == (config / folder).resolve()
        assert saved == {
            "photo": str(photo),
            "photo_url": local + quote(photo.name),
            "clip": str(photo.with_suffix(".mp4")),
            "clip_url": local + quote(photo.stem) + ".mp4",
        }
        names.append(photo.name)
        await hass.async_block_till_done()
    # Two photos of one moment are told apart by the random part, not by " (2)".
    assert names[0] != names[1]
    assert " (2)" not in names[1]


async def test_only_administrators_and_automations_save_photos(
    hass, aioclient_mock, tmp_path, hass_read_only_user, hass_admin_user
):
    """It writes files, like an export: not for the user of a wall tablet."""
    gallery = folders(hass, tmp_path / "config", tmp_path / "media")
    camera, *_ = await setup_cameras(hass, aioclient_mock, 0)
    camera_picture(aioclient_mock, 0)
    with pytest.raises(Unauthorized):
        await hass.services.async_call(
            DOMAIN,
            "save_highlight",
            {"camera": camera},
            blocking=True,
            context=Context(user_id=hass_read_only_user.id),
        )
    assert not gallery.exists()
    saved = await hass.services.async_call(
        DOMAIN,
        "save_highlight",
        {"camera": camera, "label": "180"},
        blocking=True,
        context=Context(user_id=hass_admin_user.id),
        return_response=True,
    )
    assert Path(saved["photo"]).parent == gallery.resolve()


async def test_photos_of_the_same_moment_keep_each_other(
    hass, aioclient_mock, tmp_path, freezer
):
    """Two cameras, one second, one name: the second photo becomes a copy."""
    freezer.move_to(TAKEN)
    gallery = folders(hass, tmp_path / "config", tmp_path / "media")
    first, second, _ = await setup_cameras(hass, aioclient_mock, 0, 1)
    camera_picture(aioclient_mock, 0)
    camera_picture(aioclient_mock, 1, b"\xff\xd8 the other camera \xff\xd9")
    with patch("custom_components.homedarts.highlights.COPIES", 2):
        saved = [
            Path((await save(hass, camera=camera, player="Lea", label="180"))["photo"])
            for camera in (first, second)
        ]
        assert [path.name for path in saved] == [
            f"{STAMP}_Lea_180.jpg",
            f"{STAMP}_Lea_180 (2).jpg",
        ]
        assert saved[1].read_bytes() == b"\xff\xd8 the other camera \xff\xd9"
        # The gallery shows the copy like the photo.
        copy = highlight(saved[1])
        assert (copy.player, copy.score) == ("Lea", 180)
        # More photos of one moment than that are refused, not written over.
        with pytest.raises(HomeAssistantError) as error:
            await save(hass, camera=first, player="Lea", label="180")
    assert error.value.translation_key == "highlight_failed"
    assert {path.name for path in gallery.iterdir()} == {path.name for path in saved}


async def test_a_camera_without_a_picture_saves_nothing(
    hass, aioclient_mock, tmp_path, freezer
):
    """Disabled, unknown, unavailable or failing: an error, and no file."""
    gallery = folders(hass, tmp_path / "config", tmp_path / "media")
    failing, unplugged, disabled = await setup_cameras(hass, aioclient_mock, 0, 1)
    aioclient_mock.get(f"{BASE}/api/img/cams/0", status=500, text="error")
    # The board has one camera less: the camera stays, unavailable.
    coordinator = hass.config_entries.async_entries(DOMAIN)[0].runtime_data.local
    with patch.object(
        coordinator.client, "get_config", return_value={"camera_count": 1}
    ):
        # The settings of Board Manager 1 are read again after 30 seconds.
        freezer.tick(timedelta(seconds=30))
        await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(unplugged).state == "unavailable"
    for camera, kind, key in (
        (disabled, ServiceValidationError, "highlight_camera_missing"),
        ("camera.kitchen", ServiceValidationError, "highlight_camera_missing"),
        (unplugged, HomeAssistantError, "highlight_camera_unavailable"),
        (failing, HomeAssistantError, "highlight_no_picture"),
    ):
        with pytest.raises(kind) as error:
            await save(hass, camera=camera, player="Alex", label="180")
        assert error.value.translation_domain == DOMAIN
        assert error.value.translation_key == key, camera
        assert error.value.translation_placeholders == {"camera": camera}
    assert not gallery.exists()


@pytest.mark.parametrize(
    ("folder", "shown"),
    [
        (".storage", ".storage"),
        ("/etc", "/etc"),
        ("custom_components/homedarts", "custom_components/homedarts"),
        ("media/a\x00b", "media/a?b"),
    ],
)
async def test_photos_go_only_where_home_assistant_allows_it(
    hass, aioclient_mock, tmp_path, folder, shown
):
    folders(hass, tmp_path / "config", tmp_path / "config" / "media")
    camera, *_ = await setup_cameras(hass, aioclient_mock, 0)
    camera_picture(aioclient_mock, 0)
    with pytest.raises(ServiceValidationError) as error:
        await save(hass, camera=camera, folder=folder)
    assert error.value.translation_key == "highlight_folder"
    assert error.value.translation_placeholders == {"folder": shown}
    assert not (tmp_path / "config" / "custom_components").exists()


async def test_without_a_media_folder_the_gallery_is_nowhere(
    hass, aioclient_mock, tmp_path
):
    folders(hass, tmp_path / "config", tmp_path / "media")
    hass.config.media_dirs = {}
    camera, *_ = await setup_cameras(hass, aioclient_mock, 0)
    camera_picture(aioclient_mock, 0)
    with pytest.raises(ServiceValidationError) as error:
        await save(hass, camera=camera)
    assert error.value.translation_placeholders == {"folder": "homedarts/highlights"}


async def test_a_photo_written_halfway_is_removed(hass, aioclient_mock, tmp_path):
    gallery = folders(hass, tmp_path / "config", tmp_path / "media")
    camera, *_ = await setup_cameras(hass, aioclient_mock, 0)
    camera_picture(aioclient_mock, 0)
    opened = Path.open

    class Full(io.BytesIO):
        def write(self, data) -> int:
            raise OSError(28, "No space left on device")

    def full_disk(path: Path, mode: str = "r", *args, **kwargs):
        if mode != "xb":
            return opened(path, mode, *args, **kwargs)
        # The file exists before the disk turns out to be full.
        opened(path, mode).close()
        return Full()

    with (
        patch.object(Path, "open", full_disk),
        pytest.raises(HomeAssistantError) as error,
    ):
        await save(hass, camera=camera, player="Sam")
    assert error.value.translation_key == "highlight_failed"
    assert "No space left on device" in error.value.translation_placeholders["error"]
    assert list(gallery.iterdir()) == []


async def test_the_suffix_follows_the_kind_of_picture(
    hass, aioclient_mock, tmp_path, freezer
):
    freezer.move_to(TAKEN)
    folders(hass, tmp_path / "config", tmp_path / "media")
    camera, *_ = await setup_cameras(hass, aioclient_mock, 0)
    for kind, suffix in (
        ("image/png", ".png"),
        ("image/webp; quality=90", ".webp"),
        ("image/gif", ".jpg"),
    ):
        with patch(
            "custom_components.homedarts.highlights.async_get_image",
            return_value=Image(kind, b"picture"),
        ):
            saved = await save(hass, camera=camera, label=kind[6:10])
        assert Path(saved["photo"]).suffix == suffix, kind


async def test_the_action_saves_without_being_asked_for_its_response(
    hass, aioclient_mock, tmp_path
):
    gallery = folders(hass, tmp_path / "config", tmp_path / "media")
    camera, *_ = await setup_cameras(hass, aioclient_mock, 0)
    camera_picture(aioclient_mock, 0)
    assert (
        await hass.services.async_call(
            DOMAIN, "save_highlight", {"camera": camera}, blocking=True
        )
        is None
    )
    assert [path.read_bytes() for path in gallery.iterdir()] == [JPEG]


async def test_a_scoreboard_hears_of_a_clip_once_it_is_recorded(
    hass, hass_ws_client, hass_client_no_auth, aioclient_mock, tmp_path
):
    """The replay of the scoreboard: told only with the file, with an address that
    needs no login, and not after the scoreboard is gone."""
    gallery = folders(hass, tmp_path / "config", tmp_path / "media")
    camera, *_ = await setup_cameras(hass, aioclient_mock, 0)
    camera_picture(aioclient_mock, 0)
    assert await async_setup_component(hass, "media_source", {})
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "homedarts/clips"})
    answer = await client.receive_json()
    assert answer["success"]

    async def record(call) -> None:
        # A stream that broke off leaves no file.
        if call.data["duration"] > 1:
            await hass.async_add_executor_job(
                Path(call.data["filename"]).write_bytes, b"a clip"
            )

    hass.services.async_register("camera", "record", record)
    about = {"camera": camera, "player": "Alex & Sam", "clip_camera": "camera.room"}
    await save(hass, **about, label="140", clip_duration=1)
    before = dt_util.utcnow().timestamp() * 1000
    await save(hass, **about, label="180")
    await hass.async_block_till_done()
    told = await client.receive_json()
    clip = told["event"]
    address, _, query = clip.pop("url").partition("?")
    [file] = gallery.glob("*.mp4")
    assert (told["id"], told["type"]) == (answer["id"], "event")
    # A number that grows, as those of the events of a game.
    assert int(before) <= clip.pop("id")
    board = er.async_get(hass).async_get(camera).device_id
    assert clip == {
        "device_id": board,
        "player": "Alex & Sam",
        "points": 180,
        "checkout": None,
        "label": None,
    }
    assert address == quote(f"/media/local/homedarts/highlights/{file.name}")
    assert query.startswith("authSig=")
    # Without a login, as an element of a page asks for it.
    http = await hass_client_no_auth()
    answered = await http.get(f"{address}?{query}")
    assert (answered.status, await answered.read()) == (200, b"a clip")
    assert (await http.get(address)).status == 401

    # A folder without an address has none for the scoreboard, and www has one already.
    share = tmp_path / "share"
    hass.config.allowlist_external_dirs.add(str(share))
    await save(hass, **about, folder=str(share))
    www = Path(hass.config.config_dir, "www", "darts")
    await save(hass, **about, folder=str(www))
    await hass.async_block_till_done()
    url = (await client.receive_json())["event"]["url"]
    assert url.startswith("/local/darts/")
    assert "authSig" not in url

    await client.send_json_auto_id(
        {"type": "unsubscribe_events", "subscription": answer["id"]}
    )
    assert (await client.receive_json())["success"]
    await save(hass, **about, label="100")
    await hass.async_block_till_done()
    await client.send_json_auto_id({"type": "ping"})
    assert (await client.receive_json())["type"] == "pong"


def test_a_clip_says_what_it_shows_in_fields_and_not_in_a_text():
    shown = {
        "140": (140, None, None),
        "checkout-121": (None, 121, None),
        "": (None, None, None),
        # What an automation of the user says stays as it is.
        "Rematch": (None, None, "Rematch"),
    }
    for label, said in shown.items():
        clip = clip_about(None, "Alex", label, "/local/x.mp4", dt_util.utcnow())
        assert (clip["points"], clip["checkout"], clip["label"]) == said, label


async def test_the_board_of_a_clip_is_that_of_its_camera_or_the_only_one(
    hass, aioclient_mock
):
    camera, *_ = await setup_cameras(hass, aioclient_mock, 0)
    board = er.async_get(hass).async_get(camera).device_id
    # A camera of the room belongs to no board, and there is only this one.
    assert board_of(hass, "camera.room") == board
    entry = MockConfigEntry(domain=DOMAIN, title="Another board")
    entry.add_to_hass(hass)
    dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={(DOMAIN, "another")}
    )
    assert board_of(hass, "camera.room") is None
    assert board_of(hass, "camera.room", camera) == board


async def test_a_clip_records_beside_the_photo_without_holding_up_the_answer(
    hass, aioclient_mock, tmp_path, freezer, caplog
):
    """camera.record returns only when the recording has ended: the clip records
    in the background, and the answer names its file and address at once."""
    freezer.move_to(TAKEN)
    gallery = folders(hass, tmp_path / "config", tmp_path / "media")
    share = tmp_path / "share"
    hass.config.allowlist_external_dirs.add(str(share))
    camera, *_ = await setup_cameras(hass, aioclient_mock, 0)
    camera_picture(aioclient_mock, 0)
    started, done = asyncio.Event(), asyncio.Event()
    records = []

    async def record(call) -> None:
        records.append(dict(call.data))
        started.set()
        await done.wait()

    hass.services.async_register("camera", "record", record)
    saved = await save(hass, camera=camera, label="180", clip_camera="camera.room")
    clip = (gallery / f"{STAMP}_180.mp4").resolve()
    assert saved == {
        "photo": str(clip.with_suffix(".jpg")),
        "photo_url": f"/media/local/homedarts/highlights/{STAMP}_180.jpg",
        "clip": str(clip),
        "clip_url": f"/media/local/homedarts/highlights/{STAMP}_180.mp4",
    }
    await asyncio.wait_for(started.wait(), 1)
    assert records == [
        {
            "entity_id": "camera.room",
            "filename": str(clip),
            "lookback": 5,
            "duration": 8,
        }
    ]
    done.set()
    await hass.async_block_till_done()

    # A camera that cannot record, or records already, leaves only the photo,
    # and the log says why; a photo without an address has a clip without one.
    async def busy(call) -> None:
        raise HomeAssistantError("Stream already recording")

    hass.services.async_register("camera", "record", busy)
    saved = await save(
        hass,
        camera=camera,
        folder=str(share),
        clip_camera="camera.room",
        clip_lookback=2,
        clip_duration=20,
    )
    assert saved["clip"] == str((share / f"{STAMP}.mp4").resolve())
    assert saved["clip_url"] == ""
    await hass.async_block_till_done()
    assert f"No clip {STAMP}.mp4 from camera.room: Stream already recording" in (
        caplog.text
    )
    # An empty clip camera, as the blueprint passes its default, is no clip.
    saved = await save(hass, camera=camera, clip_camera="")
    assert "clip" not in saved


# What the gallery has before the photo of 2026-09-26 21:05:33: highlights of
# HomeDarts, a clip with its photo, a copy, one dated later by a clock that was
# wrong, and files that are not its own.
OLDER = [
    "2026-09-24_20-00-00_Alex_180.jpg",
    "2026-09-24_20-00-00_Alex_180.mp4",
    "2026-09-25_20-00-00_Sam_140.png",
    "2026-09-25_20-00-00_Sam_140 (2).jpg",
    "2026-09-26_21-05-30_Kim.webp",
    "2026-09-26_21-05-31.jpg",
    "2027-01-01_00-00-00_Lea_checkout-121.jpg",
]
FOREIGN = [
    "holiday.jpg",
    # Named as the gallery reads, but not as HomeDarts writes.
    "2026-09-20_Alex_180.jpg",
    "2026-09-20_10-00_Alex_180.jpg",
    "2026-09-21_10-00-00_Alex_180.mov",
    "2026-09-22_10-00-00_Alex_180-0123456789abcdef_x_y.jpg",
    "notes.txt",
]


def gallery_files(gallery: Path) -> set[str]:
    return {path.name for path in gallery.iterdir() if path.is_file()}


async def test_the_gallery_keeps_the_newest_highlights_each_with_its_clip(
    hass, aioclient_mock, tmp_path, freezer
):
    """A bound like that of the exports and backups: the newest stay, a clip goes
    with its photo, and files that HomeDarts did not write stay."""
    freezer.move_to(TAKEN)
    gallery = folders(hass, tmp_path / "config", tmp_path / "media")
    gallery.mkdir(parents=True)
    for name in OLDER + FOREIGN:
        (gallery / name).write_bytes(JPEG)
    # A folder named like a photo is no photo.
    (gallery / "2026-09-01_10-00-00_Alex_180.jpg").mkdir()
    camera, *_ = await setup_cameras(hass, aioclient_mock, 0)
    camera_picture(aioclient_mock, 0)

    # 0 keeps every one.
    saved = await save(hass, camera=camera, player="Alex", label="180", keep=0)
    new = Path(saved["photo"]).name
    assert new == f"{STAMP}_Alex_180.jpg"
    assert gallery_files(gallery) == {*OLDER, *FOREIGN, new}

    # A folder of the user's own is never pruned, the gallery's own folder neither
    # when the action names it.
    saved = await save(hass, camera=camera, folder=str(gallery), label="60", keep=1)
    copy = Path(saved["photo"]).name
    assert gallery_files(gallery) == {*OLDER, *FOREIGN, new, copy}

    # The photo just saved counts among the newest and stays, even when a wrong
    # clock dated another one later; then the newest by their names.
    saved = await save(hass, camera=camera, player="Alex", label="180", keep=4)
    third = Path(saved["photo"]).name
    assert third == f"{STAMP}_Alex_180 (2).jpg"
    assert gallery_files(gallery) == {
        third,
        "2027-01-01_00-00-00_Lea_checkout-121.jpg",
        copy,
        new,
        *FOREIGN,
    }
    assert (gallery / "2026-09-01_10-00-00_Alex_180.jpg").is_dir()


async def test_the_gallery_keeps_a_thousand_highlights_by_default(
    hass, aioclient_mock, tmp_path, freezer
):
    freezer.move_to(TAKEN)
    gallery = folders(hass, tmp_path / "config", tmp_path / "media")
    gallery.mkdir(parents=True)
    for name in OLDER:
        (gallery / name).write_bytes(JPEG)
    camera, *_ = await setup_cameras(hass, aioclient_mock, 0)
    camera_picture(aioclient_mock, 0)
    assert SAVE_HIGHLIGHT_SCHEMA({"camera": camera, "keep": "1000"})["keep"] == 1000
    for keep in (-1, 100_001):
        with pytest.raises(vol.Invalid):
            SAVE_HIGHLIGHT_SCHEMA({"camera": camera, "keep": keep})
    await save(hass, camera=camera)
    assert len(gallery_files(gallery)) == len(OLDER) + 1
    with patch("custom_components.homedarts.services.KEPT_HIGHLIGHTS", 2):
        saved = await save(hass, camera=camera)
    assert gallery_files(gallery) == {
        Path(saved["photo"]).name,
        "2027-01-01_00-00-00_Lea_checkout-121.jpg",
    }


async def test_a_photo_is_saved_when_older_ones_cannot_be_deleted(
    hass, aioclient_mock, tmp_path, caplog
):
    gallery = folders(hass, tmp_path / "config", tmp_path / "media")
    camera, *_ = await setup_cameras(hass, aioclient_mock, 0)
    camera_picture(aioclient_mock, 0)
    with patch.object(Path, "unlink", side_effect=PermissionError("read-only")):
        gallery.mkdir(parents=True)
        (gallery / OLDER[0]).write_bytes(JPEG)
        saved = await save(hass, camera=camera, keep=1)
    assert gallery_files(gallery) == {Path(saved["photo"]).name, OLDER[0]}
    assert "Older highlights not deleted: read-only" in caplog.text


async def test_highlight_photos_are_limited_per_hour(hass, aioclient_mock, tmp_path):
    """A looping automation cannot fill the disk, as with the exports."""
    gallery = folders(hass, tmp_path / "config", tmp_path / "media")
    camera, *_ = await setup_cameras(hass, aioclient_mock, 0)
    camera_picture(aioclient_mock, 0)
    with (
        patch("custom_components.homedarts.highlights.HIGHLIGHT_LIMIT", 2),
        patch("custom_components.homedarts.highlights.monotonic", return_value=1000.0),
    ):
        await save(hass, camera=camera, label="1")
        # A photo that was not saved does not count.
        with pytest.raises(ServiceValidationError):
            await save(hass, camera="camera.kitchen")
        await save(hass, camera=camera, label="2")
        with pytest.raises(ServiceValidationError) as error:
            await save(hass, camera=camera, label="3")
    assert error.value.translation_domain == DOMAIN
    assert error.value.translation_key == "highlight_limit"
    assert error.value.translation_placeholders == {"count": "2"}
    assert len(gallery_files(gallery)) == 2
    # An hour later, the next photo is saved.
    with (
        patch("custom_components.homedarts.highlights.HIGHLIGHT_LIMIT", 2),
        patch("custom_components.homedarts.highlights.monotonic", return_value=4600.0),
    ):
        await save(hass, camera=camera, label="4")
    assert len(gallery_files(gallery)) == 3


def test_names_and_labels_become_safe_parts_of_a_file_name():
    taken = datetime(2026, 9, 26, 21, 5, 33, tzinfo=UTC)
    assert photo_stem(taken, "", "") == STAMP
    assert photo_stem(taken, "Alex", "") == f"{STAMP}_Alex"
    assert photo_stem(taken, "", "checkout-121") == f"{STAMP}_checkout-121"
    # What a file name, an address or the media folder cannot have, and the
    # separator, leave a name; so do control characters and repeated spaces.
    for name, part in (
        ("Alex/Bee_2", "Alex Bee 2"),
        ('a\\b:c*d?e"f<g>h|i', "a b c d e f g h i"),
        ("{{ 6*7 }}", "6 7"),
        ("50% #1", "50 1"),
        ("J.R. ~ ..hidden", "J.R. hidden"),
        ("tab\there\x00and line", "tab here and line"),
        ("  Kim   Lee  ", "Kim Lee"),
        ("Zoë Ångström", "Zoë Ångström"),
        ("_/~", ""),
        # A dot at the end would make .. before the suffix or the next part.
        ("Alex.", "Alex"),
        ("J.R. .", "J.R"),
        (".", ""),
    ):
        assert name_part(name, 20) == part, name
    assert photo_stem(taken, "Alex.", "") == f"{STAMP}_Alex"
    assert photo_stem(taken, "", "180.") == f"{STAMP}_180"
    # Also when the name is cut right after a dot.
    assert name_part("Anna. Lena", 5) == "Anna"
    # A name is at most as long as a player name, a label a little longer.
    assert photo_stem(taken, "x" * 30, "y" * 30) == f"{STAMP}_{'x' * 20}_{'y' * 24}"
    assert name_part("Anna Lena Maria", 10) == "Anna Lena"


def test_the_player_and_the_label_are_text_whatever_a_template_made_of_them():
    """A template renders a name such as None, 180 or [1] as another type."""
    data = SAVE_HIGHLIGHT_SCHEMA(
        {"camera": "camera.dartroom", "player": None, "label": 180}
    )
    assert data == {"camera": "camera.dartroom", "player": "", "label": "180"}
    assert SAVE_HIGHLIGHT_SCHEMA({"camera": "camera.x", "player": [1]})["player"] == (
        "[1]"
    )
    for wrong in (
        {},
        {"camera": "light.dartroom"},
        {"camera": "camera.x", "folder": "x" * 256},
        {"camera": "camera.x", "clip_camera": "light.dartroom"},
        {"camera": "camera.x", "clip_lookback": 11},
        {"camera": "camera.x", "clip_duration": 0},
    ):
        with pytest.raises(vol.Invalid):
            SAVE_HIGHLIGHT_SCHEMA(wrong)
