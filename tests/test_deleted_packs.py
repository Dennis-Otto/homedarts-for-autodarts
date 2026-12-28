"""A voice pack that somebody deletes: what goes and what stays, the month in which it can
come back, and what uses it."""

import asyncio
import errno
import os
import threading
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

import pytest
from homeassistant.components.lovelace.const import LOVELACE_DATA
from homeassistant.components.lovelace.dashboard import LovelaceStorage
from homeassistant.core import Context
from homeassistant.exceptions import (
    HomeAssistantError,
    ServiceValidationError,
    Unauthorized,
)
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import async_fire_time_changed

from custom_components.homedarts import deleted_packs, voice_recorder
from custom_components.homedarts.const import DOMAIN
from custom_components.homedarts.deleted_packs import Deleted, async_pack_use
from custom_components.homedarts.pack_files import MARK, Voice
from custom_components.homedarts.voices import valid_pack

from .local_helpers import until
from .test_voice_recorder import (  # noqa: F401
    OFFERED,
    PACK,
    VOICE,
    ask,
    board,
    engine,
    names_of,
    played,
    record,
    spoken,
    told,
)
from .test_voices import (  # noqa: F401
    folders,
    generate,
    integration,
    pack_of,
    recorded,
    sound,
)

NOW = "2026-12-27 10:00:00+00:00"
UNTIL = "2027-01-26T10:00:00+00:00"
# russ-bray, deleted now, and another one three days later.
GONE = ".russ-bray.deleted-1798365600"
WALK_ONS = ".walk-ons.deleted-1798624800"


@pytest.fixture
def packs(hass, tmp_path, freezer, integration) -> Path:  # noqa: F811
    """The folder of the voice packs with one that somebody copied there."""
    freezer.move_to(NOW)
    folder = folders(hass, tmp_path)
    recorded(folder / "russ-bray", "180.mp3", "names/alex.mp3", ".before/old.mp3")
    return folder


async def delete(hass, pack: str, context: Context | None = None) -> dict:
    return await hass.services.async_call(
        DOMAIN,
        "delete_voice_pack",
        {"pack": pack},
        blocking=True,
        return_response=True,
        context=context,
    )


async def change(client, **what) -> str | None:
    """Delete a pack in the settings, or change a deleted one; the error, if any."""
    answer = await ask(client, "delete_voice_pack", language="de", **what)
    return None if answer["success"] else answer["error"]["message"]


async def refused(hass, pack: str) -> str:
    """Why the action leaves a pack where it is."""
    with pytest.raises(ServiceValidationError) as no:
        await delete(hass, pack)
    return no.value.translation_key


def here(folder: Path) -> list[str]:
    return sorted(path.name for path in folder.iterdir())


async def test_an_action_deletes_a_pack_for_a_month(hass, packs, hass_ws_client):
    size = sum(
        path.stat().st_size
        for path in (packs / "russ-bray").rglob("*")
        if path.is_file()
    )
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "homedarts/voice_pack_changes"})
    assert (await client.receive_json())["success"] is True
    answer = await delete(hass, "russ-bray")
    assert answer == {"pack": "russ-bray", "size": size, "until": UNTIL}
    assert here(packs) == [GONE]
    # The scoreboards that speak with it hear of it, and nothing plays it any more.
    assert (await client.receive_json())["event"] == {"pack": "russ-bray"}
    assert (await pack_of(client, "russ-bray"))["error"]["code"] == "not_found"
    assert (await sound(hass, "russ-bray", 180))["key"] == ""
    # An automation that doesn't ask for an answer gets none.
    recorded(packs / "again", "180.mp3")
    await hass.services.async_call(
        DOMAIN, "delete_voice_pack", {"pack": "again"}, blocking=True
    )
    assert here(packs) == [".again.deleted-1798365600", GONE]


async def test_the_settings_delete_a_pack_and_bring_it_back(
    hass, packs, hass_ws_client
):
    client = await hass_ws_client(hass)
    before = (await ask(client, "voice_packs"))["result"]
    [pack] = before["packs"]
    assert (pack["pack"], pack["sounds"], pack["recorded"]) == ("russ-bray", 2, False)
    assert before["deleted"] == []
    assert await change(client, pack="russ-bray") is None
    after = (await ask(client, "voice_packs"))["result"]
    [gone] = after["deleted"]
    assert after["packs"] == []
    assert gone == {
        "folder": GONE,
        "pack": "russ-bray",
        "size": pack["size"],
        "until": UNTIL,
    }
    assert await change(client, deleted=GONE, back=True) is None
    assert (await ask(client, "voice_packs"))["result"] == before
    assert here(packs / "russ-bray") == [".before", "180.mp3", "names"]
    # What has come back is there no second time.
    for back in (True, False):
        assert "zurückgeholt oder endgültig entfernt" in await change(
            client, deleted=GONE, back=back
        )


async def test_a_new_pack_of_that_name_keeps_the_deleted_one_waiting(
    hass, packs, hass_ws_client, freezer
):
    client = await hass_ws_client(hass)
    await delete(hass, "russ-bray")
    recorded(packs / "russ-bray", "new.mp3")
    taken = await change(client, deleted=GONE, back=True)
    assert taken.startswith("Inzwischen gibt es ein neues Voice-Pack russ-bray")
    assert here(packs / "russ-bray") == ["new.mp3"]
    # Both are deleted then, the last one first, and either can come back.
    freezer.tick(60)
    await delete(hass, "russ-bray")
    deleted = (await ask(client, "voice_packs"))["result"]["deleted"]
    assert [one["folder"] for one in deleted] == [
        ".russ-bray.deleted-1798365660",
        GONE,
    ]
    assert await change(client, deleted=GONE, back=True) is None
    assert here(packs / "russ-bray") == [".before", "180.mp3", "names"]


async def test_a_deleted_pack_goes_for_good_with_a_tap(
    hass, packs, hass_ws_client, tmp_path
):
    """With nothing of what it links to, nor of a pack that has the same files."""
    outside = recorded(tmp_path / "songs", "alex.mp3", "more/sam.mp3")
    (packs / "russ-bray" / "sam.mp3").symlink_to(outside / "alex.mp3")
    (packs / "russ-bray" / "more").symlink_to(outside / "more")
    twin = packs / "twin"
    twin.mkdir()
    os.link(packs / "russ-bray" / "180.mp3", twin / "180.mp3")
    client = await hass_ws_client(hass)
    assert await change(client, pack="russ-bray") is None
    assert await change(client, deleted=GONE) is None
    assert here(packs) == ["twin"]
    assert (twin / "180.mp3").read_bytes().endswith(b"180.mp3")
    assert here(outside) == ["alex.mp3", "more"]
    assert here(outside / "more") == ["sam.mp3"]


async def test_nothing_but_a_pack_is_ever_deleted(
    hass, packs, hass_ws_client, tmp_path
):
    outside = recorded(tmp_path / "elsewhere", "180.mp3")
    (packs / "linked").symlink_to(outside)
    (packs / GONE).symlink_to(outside)
    recorded(packs / "no sounds", "readme.txt")
    recorded(packs, "180.mp3")
    everything = here(packs)
    assert await refused(hass, "linked") == "voice_pack_link"
    for pack in ("no sounds", "180.mp3", "nobody", "RUSS-BRAY"):
        assert await refused(hass, pack) == "voice_pack_gone", pack
    for pack in ("..", "../voices", "russ-bray/names", ".before", GONE, "/etc"):
        assert await refused(hass, pack) == "voice_pack_name", pack
    client = await hass_ws_client(hass)
    # Neither a pack that is there nor a way out of the folder is a deleted one.
    for folder in ("russ-bray", ".russ-bray.deleted-x", f"{GONE}/..", f"../{GONE}"):
        for back in (True, False):
            assert "keinen gültigen Ordnernamen" in await change(
                client, deleted=folder, back=back
            )
    for back in (True, False):
        assert "nicht mehr bereit" in await change(client, deleted=GONE, back=back)
    assert "keinen gültigen Ordnernamen" in await change(client)
    # The settings show the link without a size, as nobody deletes it there.
    listed = (await ask(client, "voice_packs"))["result"]
    assert {one["pack"]: one["size"] is None for one in listed["packs"]} == {
        "linked": True,
        "russ-bray": False,
    }
    assert listed["deleted"] == []
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(days=40))
    await hass.async_block_till_done(wait_background_tasks=True)
    assert here(packs) == everything
    assert here(outside) == ["180.mp3"]


async def test_a_pack_goes_only_where_home_assistant_may_write(
    hass,
    tmp_path,
    integration,  # noqa: F811
):
    # Without a media folder, there is nothing to delete, and nothing to clean.
    hass.config.media_dirs = {}
    assert await refused(hass, "russ-bray") == "voice_pack_no_media"
    assert await deleted_packs.async_deleted_packs(hass) == []
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(days=2))
    await hass.async_block_till_done(wait_background_tasks=True)
    # Nor before the folder of the packs is there.
    packs = folders(hass, tmp_path)
    assert await refused(hass, "russ-bray") == "voice_pack_gone"
    assert await deleted_packs.async_deleted_packs(hass) == []
    outside = recorded(tmp_path / "elsewhere" / "russ-bray", "180.mp3").parent
    packs.parent.mkdir(parents=True)
    packs.symlink_to(outside)
    assert await refused(hass, "russ-bray") == "voice_pack_folder"
    assert here(outside) == ["russ-bray"]


async def test_a_full_disk_holds_nothing_up(hass, packs, hass_ws_client):
    client = await hass_ws_client(hass)
    full = OSError(errno.ENOSPC, "No space left on device")
    with (
        patch.object(Path, "mkdir", side_effect=full),
        patch.object(Path, "open", side_effect=full),
    ):
        assert await change(client, pack="russ-bray") is None
        assert await change(client, deleted=GONE, back=True) is None
        assert await change(client, pack="russ-bray") is None
        assert await change(client, deleted=GONE) is None
    assert here(packs) == []


async def test_a_folder_that_cant_be_moved_stays(hass, packs, hass_ws_client):
    client = await hass_ws_client(hass)
    locked = OSError(errno.EROFS, "Read-only file system")
    with patch.object(Path, "rename", side_effect=locked):
        with pytest.raises(HomeAssistantError, match="Read-only file system"):
            await delete(hass, "russ-bray")
        assert "Read-only file system" in await change(client, pack="russ-bray")
    assert here(packs) == ["russ-bray"]


@pytest.mark.expected_errors
async def test_only_administrators_delete(
    hass, packs, hass_ws_client, hass_read_only_user, hass_read_only_access_token
):
    with pytest.raises(Unauthorized):
        await delete(hass, "russ-bray", Context(user_id=hass_read_only_user.id))
    client = await hass_ws_client(hass, hass_read_only_access_token)
    for kind, what in (
        ("delete_voice_pack", {"language": "de", "pack": "russ-bray"}),
        ("voice_pack_use", {"pack": "russ-bray"}),
    ):
        assert (await ask(client, kind, **what))["error"]["code"] == "unauthorized"
    await delete(hass, "russ-bray")
    # Nor do others hear what somebody has deleted.
    assert (await ask(client, "voice_packs"))["result"]["deleted"] == []


async def test_after_a_month_a_deleted_pack_goes_by_itself(
    hass, packs, freezer, caplog
):
    async def day() -> list[str]:
        freezer.tick(timedelta(days=1))
        async_fire_time_changed(hass)
        await hass.async_block_till_done(wait_background_tasks=True)
        return here(packs)

    await delete(hass, "russ-bray")
    recorded(packs / "walk-ons", "alex.mp3")
    for _ in range(3):
        assert await day() == [GONE, "walk-ons"]
    await delete(hass, "walk-ons")
    # The whole of the last day as well.
    for _ in range(27):
        assert await day() == [GONE, WALK_ONS]
    locked = OSError("Read-only file system")
    with patch.object(Path, "rename", side_effect=locked):
        assert await day() == [GONE, WALK_ONS]
    assert "voice pack russ-bray stays: Read-only file system" in caplog.text
    with patch.object(deleted_packs.shutil, "rmtree", side_effect=locked):
        [left, other] = await day()
    # What is left of it is nothing that somebody could bring back.
    assert (Deleted.of(left), other) == (None, WALK_ONS)
    assert f"The folder {left} of a voice pack stays" in caplog.text
    # Only the one whose month is over.
    assert await day() == [WALK_ONS]
    # Somebody brings it back at the very moment at which it would go.
    listed = deleted_packs._folders
    with patch.object(
        deleted_packs, "_folders", side_effect=[listed(packs), set(), set()]
    ):
        assert await day() == [WALK_ONS]
    assert await day() == []


@pytest.mark.parametrize("off", [timedelta(days=400), timedelta(days=-9000)])
async def test_a_clock_that_is_wrong_takes_no_pack_away(
    hass, tmp_path, freezer, hass_storage, off
):
    """A computer without a battery starts in another year, until it is on the network."""
    packs = folders(hass, tmp_path)
    recorded(packs / GONE, "180.mp3")
    recorded(packs / "walk-ons", "alex.mp3")
    freezer.move_to(NOW)
    freezer.tick(off)
    assert await async_setup_component(hass, DOMAIN, {})
    await hass.async_start()
    await hass.async_block_till_done(wait_background_tasks=True)
    assert here(packs) == [GONE, "walk-ons"]
    # Somebody is quick, and deletes before the clock is right.
    await delete(hass, "walk-ons")
    [early] = [name for name in here(packs) if name != GONE]
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(hours=1))
    await hass.async_block_till_done(wait_background_tasks=True)
    assert here(packs) == sorted([GONE, early])
    freezer.move_to(NOW)
    listed = await deleted_packs.async_deleted_packs(hass)
    # A day for each time that the clock jumps is all that it takes.
    assert {one["folder"]: one["until"][:10] for one in listed} == {
        GONE: "2027-01-24",
        early: "2027-01-25",
    }
    assert hass_storage["homedarts.deleted_packs"]["data"] == {
        GONE: [2, "2026-12-27"],
        early: [1, "2026-12-27"],
    }
    # The days are on the disk: a restart in between changes nothing.
    hass.data.pop(deleted_packs.DAYS)
    freezer.tick(timedelta(days=1))
    listed = await deleted_packs.async_deleted_packs(hass)
    assert {one["until"][:10] for one in listed} == {"2027-01-24", "2027-01-25"}
    # Bringing back works with either clock.
    await deleted_packs.async_deleted_pack(hass, early, back=True)
    assert here(packs) == [GONE, "walk-ons"]


async def test_nobody_brings_back_what_is_being_removed(
    hass, packs, hass_ws_client, caplog
):
    """Removing hundreds of files takes a while, and half a pack is none."""
    recorded(packs / "russ-bray", *(f"{number}.mp3" for number in range(50)))
    client = await hass_ws_client(hass)
    await delete(hass, "russ-bray")
    begun, go, unlink = threading.Event(), threading.Event(), os.unlink

    def slow(*args, **how):
        unlink(*args, **how)
        begun.set()
        go.wait(10)

    with patch.object(os, "unlink", slow):
        goes = hass.async_create_task(
            deleted_packs.async_deleted_pack(hass, GONE, back=False)
        )
        await until(begun.is_set)
        assert "endgültig entfernt" in await change(client, deleted=GONE, back=True)
        assert (await ask(client, "voice_packs"))["result"]["deleted"] == []
        go.set()
        await goes
    assert here(packs) == []


async def test_a_removal_that_breaks_off_is_no_pack_any_more(
    hass, packs, hass_ws_client, freezer
):
    recorded(packs / "russ-bray", *(f"{number}.mp3" for number in range(50)))
    client = await hass_ws_client(hass)
    await delete(hass, "russ-bray")
    unlink, gone = os.unlink, []

    def fails(*args, **how):
        if len(gone) == 25:
            raise OSError(errno.EIO, "Input/output error")
        unlink(*args, **how)
        gone.append(args)

    with patch.object(os, "unlink", fails):
        assert "Input/output error" in await change(client, deleted=GONE)
    [left] = here(packs)
    assert list((packs / left).rglob("*.mp3"))
    listed = (await ask(client, "voice_packs"))["result"]
    assert listed == {"packs": [], "deleted": [], "checked": OFFERED}
    for folder in (GONE, left):
        assert await change(client, deleted=folder, back=True)
    assert here(packs) == [left]
    # The rest goes with the next look.
    freezer.tick(timedelta(days=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert here(packs) == []


async def test_two_people_at_once(hass, packs):
    """The second one hears why nothing is left to do."""

    async def both(job) -> str:
        done = await asyncio.gather(job(), job(), return_exceptions=True)
        [no] = [one for one in done if isinstance(one, Exception)]
        return no.translation_key

    # Both have seen the folder before the first one renames it.
    seen = threading.Barrier(2, timeout=10)
    rename = Path.rename

    def together(folder, target):
        seen.wait()
        return rename(folder, target)

    assert await both(lambda: delete(hass, "russ-bray")) == "voice_pack_gone"
    for back in (True, False):
        with patch.object(Path, "rename", together):
            key = await both(
                lambda back=back: deleted_packs.async_deleted_pack(hass, GONE, back)
            )
        assert key == "voice_pack_over"
        if back:
            await delete(hass, "russ-bray")
    assert here(packs) == []


async def test_a_long_name_leaves_room_for_the_name_of_a_deleted_one(hass, packs):
    """Linux counts the bytes of a name, and a letter may have four."""
    longest = "𝒂" * 50
    recorded(packs / longest, "180.mp3")
    recorded(packs / f"{longest}a", "180.mp3")
    await delete(hass, longest)
    [gone] = [name for name in here(packs) if name.startswith(f".{longest}")]
    await deleted_packs.async_deleted_pack(hass, gone, back=False)
    assert await refused(hass, f"{longest}a") == "voice_pack_name"
    # Nor does a new pack get a longer one, whatever its voice is called.
    voice = Voice("tts.piper", "de-DE", "a")
    for name in ("𝒂" * 60, "a" * 80):
        pack = voice_recorder._pack_for(packs, name, voice, "home")
        recorded(packs / pack, "180.mp3")
        assert valid_pack(pack)
        again = voice_recorder._pack_for(packs, name, voice, "home")
        assert again == f"{pack} 2" and valid_pack(again)


def test_the_folder_of_a_deleted_pack():
    for pack in ("russ-bray", "a.deleted-1798365600", "Zoë 2"):
        assert Deleted.of(Deleted(pack, 1798365600).folder) == Deleted(pack, 1798365600)
    for folder in ("russ-bray", ".russ-bray.new", ".a..b.deleted-1798365600"):
        assert Deleted.of(folder) is None


# -- a pack that is being recorded ------------------------------------------------------


@pytest.mark.usefixtures("told")
async def test_a_pack_that_is_being_recorded_stays(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    recorded(board.folder / "russ-bray", "180.mp3")
    client = await hass_ws_client(hass)
    engine.wait = asyncio.Event()
    # From the tap on, also before the first sound.
    assert (await ask(client, "record_voice", language="de", voice=VOICE))["success"]
    assert "wird gerade aufgenommen" in await change(client, pack=PACK)
    await until(lambda: (board.folder / PACK).is_dir())
    assert await refused(hass, PACK) == "voice_pack_speaks"
    # Another one goes, and nobody waits for the recording.
    assert await change(client, pack="russ-bray") is None
    engine.wait.set()
    await spoken(hass)
    assert await change(client, pack=PACK) is None


@pytest.mark.usefixtures("told")
async def test_a_pack_that_an_action_records_stays(
    hass,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    engine.wait = asyncio.Event()
    action = hass.async_create_task(generate(hass))
    await until(lambda: engine.asked)
    assert await refused(hass, "piper-en") == "voice_pack_speaks"
    engine.wait.set()
    await action
    await delete(hass, "piper-en")
    assert [name.split("-")[0] for name in here(board.folder)] == [".piper"]


@pytest.mark.usefixtures("told")
async def test_a_pack_that_an_action_records_stays_while_a_name_waits(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    """Somebody joins meanwhile, whose name would come by itself: deleting waits for that,
    but never for the action, which would record a pack that then goes at once."""
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    engine.wait = asyncio.Event()
    engine.rendered.clear()
    action = hass.async_create_task(generate(hass))
    await until(lambda: voice_recorder.recorded_pack(hass) == "piper-en")
    played(board.local, "Kim")
    await board.local.async_set_daily_goal(7)
    await until(lambda: hass.data[voice_recorder.KEEPING].running)
    await asyncio.sleep(0)
    assert await refused(hass, "piper-en") == "voice_pack_speaks"
    # Nor does a tap wait in silence for the whole of it.
    busy = await ask(client, "record_voice", language="en", voice=VOICE)
    assert busy["success"] is False
    engine.wait.set()
    await action
    await spoken(hass)
    assert (board.folder / "piper-en" / "180.mp3").is_file()


@pytest.mark.usefixtures("told")
async def test_what_a_pack_gets_by_itself_steps_aside(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    engine,  # noqa: F811
):
    """Nobody sees that it records, so nobody has to wait for more than a sound."""
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)
    for file in ("180.mp3", "60.mp3", "45.mp3"):
        (board.folder / PACK / file).unlink()
    engine.rendered.clear()
    engine.wait = asyncio.Event()
    voice_recorder.keep_up(hass)
    await until(lambda: voice_recorder.over_soon(hass))
    goes = hass.async_create_task(change(client, pack=PACK))
    await until(lambda: hass.data[voice_recorder.KEEPING].leaves == PACK)
    engine.wait.set()
    assert await goes is None
    await spoken(hass)
    assert len(engine.rendered) == 1
    [gone] = here(board.folder)
    assert Deleted.of(gone).pack == PACK
    assert hass.data[voice_recorder.KEEPING].leaves is None
    # Back again, it gets the rest, and the names of whoever plays by now.
    board.local.games.practice.profiles.players.clear()
    played(board.local, "Kim")
    assert await change(client, deleted=gone, back=True) is None
    await spoken(hass)
    assert names_of(board.folder / PACK) == {"kim": "kim"}
    assert (board.folder / PACK / "45.mp3").is_file()
    assert not (board.folder / PACK / "alex.mp3").exists()


# -- what goes with a pack, and where it is used ------------------------------------------


@pytest.mark.usefixtures("told")
async def test_whatever_isnt_of_homedarts_counts_as_somebodys_own(
    hass,
    hass_ws_client,
    board,  # noqa: F811
):
    client = await hass_ws_client(hass)
    await record(hass, client, voice=VOICE)

    async def counts() -> tuple[int, int]:
        [pack] = (await ask(client, "voice_packs"))["result"]["packs"]
        return pack["own"], pack["aside"]

    assert await counts() == (0, 0)
    # To record it anew costs nothing at home.
    assert (await async_pack_use(hass, PACK))["again"] is None
    pack = board.folder / PACK
    recorded(pack, "songs/kim.mp3", "mine/more/180.mp3", ".hidden/x.mp3")
    recorded(pack, "notes.txt", "180.txt", "180+9.mp3", "alex.mp3", ".DS_Store")
    assert await counts() == (7, 0)
    # What a recording of before 2.21 has replaced may be anybody's.
    recorded(pack, ".before/45.mp3", ".before/60.mp3")
    assert await counts() == (7, 2)
    # One that lost its voice still knows its sounds.
    mark = pack / MARK
    mark.write_text(mark.read_text().replace('"engine"', '"motor"'))
    assert await counts() == (6, 2)


class MadeUp:
    """A dashboard that Home Assistant generates."""

    config = None

    async def async_load(self, force: bool) -> dict:
        raise HomeAssistantError("No config found.")


async def test_whoever_deletes_a_pack_hears_where_it_is_used(hass, hass_ws_client):
    assert await async_pack_use(hass, "russ-bray") == {
        "dashboards": [],
        "boards": [],
        "players": [],
        "automations": [],
        "records": [],
        "again": None,
    }
    assert await async_setup_component(hass, "lovelace", {})
    assert await async_setup_component(hass, DOMAIN, {})
    dashboards = hass.data[LOVELACE_DATA].dashboards
    card = {
        "type": "custom:homedarts-scoreboard-card",
        "caller": True,
        "caller_voice": "russ-bray ",
    }
    automatic = {
        "type": "custom:homedarts",
        "caller": True,
        "caller_voice": "russ-bray",
    }
    for path, title, config in (
        ("darts", "Darts", {"views": [{"sections": [{"cards": [card]}]}]}),
        ("lovelace", None, {"strategy": automatic}),
        (
            "other",
            "Other",
            {"title": "russ-bray", "views": [card | {"caller_voice": 3}]},
        ),
    ):
        item = {"id": path, "url_path": path, "mode": "storage"}
        dashboard = LovelaceStorage(hass, item | ({"title": title} if title else {}))
        dashboards[path] = dashboard
        await dashboard.async_save(config)
    dashboards["made-up"] = MadeUp()
    event = {"trigger": "event", "event_type": "dart"}
    said = {"action": "homedarts.voice_sound", "response_variable": "sound"}
    automations = [
        {
            "alias": "Caller",
            "triggers": [event],
            "variables": {"voice_pack": "russ-bray"},
            "actions": [{"action": "homedarts.new_evening"}],
        },
        {
            "alias": "Another",
            "triggers": [event],
            "actions": [said | {"data": {"pack": "another", "keys": ["180"]}}],
        },
    ]
    script = {"sequence": [said | {"data": {"pack": "russ-bray", "keys": ["180"]}}]}
    assert await async_setup_component(hass, "automation", {"automation": automations})
    assert await async_setup_component(hass, "script", {"script": {"shout": script}})
    await hass.async_block_till_done()
    client = await hass_ws_client(hass)
    used = await ask(client, "voice_pack_use", pack="russ-bray")
    assert used["result"] == {
        "dashboards": ["/lovelace", "Darts"],
        "boards": [],
        "players": [],
        "automations": ["Caller", "shout"],
        "records": [],
        "again": None,
    }
    # A script that has no state any more goes by its name.
    hass.states.async_remove("script.shout")
    assert (await async_pack_use(hass, "russ-bray"))["automations"] == [
        "Caller",
        "script.shout",
    ]


async def test_a_board_may_have_a_pack_for_all_its_screens(hass, two_boards):
    """Somebody chose it on the page "Sound & show", so no dashboard names it."""
    first, second = (entry.runtime_data.local for entry in two_boards)
    await first.async_set_household(options={"caller_voice": "russ-bray"})
    await second.async_set_household(options={"tricks": "rare"})
    used = await async_pack_use(hass, "russ-bray")
    assert used["boards"] == [first.board_name()]
    await second.async_set_household(options={"caller_voice": "russ-bray"})
    used = await async_pack_use(hass, "russ-bray")
    assert used["boards"] == sorted([first.board_name(), second.board_name()])
    assert used["dashboards"] == []
    # One that isn't loaded shows nothing on its screens either.
    assert await hass.config_entries.async_unload(two_boards[0].entry_id)
    used = await async_pack_use(hass, "russ-bray")
    assert used["boards"] == [second.board_name()]


async def test_an_automation_that_records_may_name_its_pack_in_a_template(hass):
    """It pays for the voice once more, so it isn't one of those that go on without it."""
    event = {"trigger": "event", "event_type": "night"}

    def records(pack: str) -> dict:
        return {"action": "homedarts.generate_voice_pack", "data": {"pack": pack}}

    chosen = "{{ 'russ-bray' if now().hour < 5 else 'another' }}"
    each = {"for_each": ["russ-bray", "x"], "sequence": records("{{ repeat.item }}")}
    plays = {"action": "homedarts.voice_sound", "data": {"pack": "{{ voice_pack }}"}}
    named = {"variables": {"voice_pack": "russ-bray"}}
    automations = {
        "By a variable": named | {"actions": records("{{ voice_pack }}")},
        "In the template": {"actions": records(chosen)},
        "In a list": {"actions": {"repeat": each}},
        "Plays it": named | {"actions": plays},
        "Records another": named | {"actions": [records("another")]},
        "russ-bray": {"actions": records("another")},
        "Has nothing to do with it": {"actions": records("{{ trigger.event.data.x }}")},
    }
    config = [
        {"alias": alias, "triggers": [event], **what}
        for alias, what in automations.items()
    ]
    assert await async_setup_component(hass, "automation", {"automation": config})
    await hass.async_block_till_done()
    used = await async_pack_use(hass, "russ-bray")
    assert used["records"] == ["By a variable", "In a list", "In the template"]
    assert used["automations"] == ["Plays it", "Records another"]
