"""Voices that people share: the way from GitHub into the voice packs and from there into a
package, and what stays at home."""

import asyncio
import base64
import errno
import hashlib
import json
import os
import re
import zipfile
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from homeassistant.exceptions import ServiceValidationError
from homeassistant.setup import async_setup_component

from custom_components.homedarts import deleted_packs, shared_voices, voice_recorder
from custom_components.homedarts.const import DOMAIN, LANGUAGES
from custom_components.homedarts.elevenlabs import DEFAULTS_END, LISTS
from custom_components.homedarts.github_release import Release
from custom_components.homedarts.moods import Mood
from custom_components.homedarts.pack_calls import Call
from custom_components.homedarts.pack_files import (
    AWAY,
    BEFORE,
    CARD,
    MARK,
    RECIPE,
    Mark,
    Recipe,
    Sound,
    Voice,
    checksum,
    remember,
)
from custom_components.homedarts.pack_recording import price
from custom_components.homedarts.shared_voices import Checked
from custom_components.homedarts.voice_budget import Refusal, books
from custom_components.homedarts.voice_package import (
    SOUNDS,
    UNFILTERED_CALLS,
    Card,
    card_text,
    read_card,
    write_package,
)
from custom_components.homedarts.voice_takes import Line, takes
from custom_components.homedarts.voices import async_home, async_mark

from .local_helpers import until
from .test_clean_sounds import SECRET, SECRETS, mp3, tagged
from .test_elevenlabs import (
    ELEVEN,
    seconds,  # noqa: F401
)
from .test_elevenlabs import client as eleven  # noqa: F401
from .test_own_sounds import files, own
from .test_own_sounds import said as shouted
from .test_voice_recorder import (  # noqa: F401
    ENGINE,
    PACK,
    VOICE,
    Speaker,
    ask,
    board,
    engine,
    names_of,
    played,
    record,
    speaks_at,
    spoken,
    told,
)
from .test_voices import MP3, OWN, content_of, folders, listed_in, recipe_of, recorded

THORSTEN = "de_DE-thorsten_emotional-medium"
ADDRESS = "kim/voice"
PAGE = "https://github.com/kim/voice"
RELEASE = f"{PAGE}/releases/latest/download"
KIM = Card("Kim", "de-DE", "Kim", "CC-BY-4.0", version="1")
LOADED = "Kim de-DE"


@pytest.fixture(autouse=True)
async def commands(hass):
    assert await async_setup_component(hass, DOMAIN, {})


@pytest.fixture
def packs(hass, tmp_path) -> Path:
    return folders(hass, tmp_path)


def release(
    aioclient_mock, tmp_path: Path, card: Card = KIM, recipe=None, **sounds: str
) -> Card:
    """A voice on GitHub with these calls and what each says, instead of the one before."""
    aioclient_mock._mocks = [
        mock for mock in aioclient_mock._mocks if not str(mock._url).startswith(PAGE)
    ]
    folder = tmp_path / "theirs"
    files = []
    for name, said in sounds.items():
        path = folder / f"{name.removeprefix('_')}.mp3"
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(mp3(said))
        files.append(path)
    known = {file.stem: Sound(f"{file.stem}!") for file in files}
    package = tmp_path / "theirs.zip"
    card = write_package(package, card, recipe or Recipe(sounds=known), files)
    with zipfile.ZipFile(package) as opened:
        for name in opened.namelist():
            aioclient_mock.get(f"{RELEASE}/{name}", content=opened.read(name))
    return card


def another(aioclient_mock, name: str, content: bytes) -> None:
    """Another file by the name of one in the release."""
    aioclient_mock._mocks = [
        mock for mock in aioclient_mock._mocks if str(mock._url) != f"{RELEASE}/{name}"
    ]
    aioclient_mock.get(f"{RELEASE}/{name}", content=content)


def digest_of(card: Card) -> str:
    """The checksum of a card, with which people come back."""
    return hashlib.sha256(card_text(card).encode()).hexdigest()


async def look(client, address: str = ADDRESS, **more) -> dict:
    return await ask(client, "shared_voice", language="en", address=address, **more)


async def install(client, card: Card, address: str = ADDRESS) -> dict:
    what = {"language": "en", "address": address, "digest": digest_of(card)}
    return await ask(client, "install_voice", **what)


async def share(client, pack: str, **more) -> dict:
    what = {"name": "Kim", "author": "Kim", "language": "en"} | more
    return await ask(client, "share_voice", pack=pack, **what)


def files_in(folder: Path) -> set[str]:
    return {file.name for file in folder.iterdir()}


def left_over(packs: Path) -> list[str]:
    packs.mkdir(parents=True, exist_ok=True)
    return [path.name for path in packs.iterdir() if path.name.startswith(".")]


async def origin_of(client, pack: str) -> dict:
    [found] = [
        one
        for one in (await ask(client, "voice_packs"))["result"]["packs"]
        if one["pack"] == pack
    ]
    return found["origin"]


# -- loading one ---------------------------------------------------------------------------


async def test_a_voice_comes_after_a_look_a_sample_and_a_tap(
    hass, hass_ws_client, tmp_path, packs, aioclient_mock
):
    card = release(aioclient_mock, tmp_path, _180="180", _matchshot="match")
    recorded(packs / "walk-ons", "alex.mp3")
    client = await hass_ws_client(hass)
    seen = (await look(client))["result"]
    assert seen["card"] | {"name": "Kim", "calls": 2, "samples": 2} == seen["card"]
    assert (seen["address"], seen["source"]) == (PAGE, "kim/voice")
    assert (seen["checked"], seen["pack"], seen["same"]) == (False, None, False)
    assert (seen["goes_on"], seen["before"]) == (None, None)
    assert seen["digest"] == digest_of(card)
    heard = (await look(client, listen=seen["digest"]))["result"]["sounds"]
    assert heard[0] == {
        "type": "audio/mpeg",
        "audio": base64.b64encode(mp3("match")).decode(),
    }
    # Nothing is there before the tap.
    assert files_in(packs) == {"walk-ons"}
    done = await install(client, card)
    assert done["result"] == {"pack": LOADED, "left": 0}
    assert files_in(packs / LOADED) == {"180.mp3", "matchshot.mp3", CARD, RECIPE}
    assert left_over(packs) == []
    # It speaks in its own language, as one voice, and gets no names.
    voice = (await ask(client, "voice_pack", pack=LOADED))["result"]
    assert (voice["language"], voice["recorded"], voice["names"]) == (
        *("de", True, False),
    )
    # Its engine isn't at home here, so on a speaker nobody says what it lacks.
    assert voice["helps"] is False
    assert voice["sounds"]["180"][0].endswith(checksum(mp3("180")))
    # Files of somebody's own say nothing of the kind.
    assert (await ask(client, "voice_pack", pack="walk-ons"))["result"][
        "recorded"
    ] is False
    origin = await origin_of(client, LOADED)
    assert origin | {"kind": "shared", "page": PAGE, "author": "Kim"} == origin
    assert (origin["licence"], origin["sounds"]) == ("CC-BY-4.0", False)
    seen = (await look(client))["result"]
    assert (seen["pack"], seen["same"]) == (LOADED, True)


async def test_a_newer_release_keeps_what_somebody_has_put_there(
    hass, hass_ws_client, tmp_path, packs, aioclient_mock
):
    old = release(aioclient_mock, tmp_path, _180="180", _170="170", _160="160")
    client = await hass_ws_client(hass)
    await install(client, old)
    pack = packs / LOADED
    recorded(pack, "180.mp3", "alex.mp3", "names/lea.mp3")
    (pack / "gone").symlink_to(tmp_path)
    new = release(aioclient_mock, tmp_path, _180="new", _170="new", _150="new")
    assert (await look(client))["result"]["same"] is False
    assert (await install(client, new))["result"]["pack"] == LOADED
    # Somebody's own 180, their names, and a call that the new one no longer has.
    assert (pack / "180.mp3").read_bytes() == MP3 + b"180.mp3"
    assert (pack / "170.mp3").read_bytes() == mp3("new")
    assert (pack / "160.mp3").read_bytes() == mp3("160")
    assert (pack / "alex.mp3").is_file() and (pack / "names" / "lea.mp3").is_file()
    assert (pack / "gone").is_symlink() and (pack / "gone").readlink() == tmp_path
    sounds = json.loads((pack / RECIPE).read_text("utf-8"))["sounds"]
    assert sounds.keys() == {"170", "160", "150"}
    assert sounds["170"]["audio"] == checksum(mp3("new"))
    assert left_over(packs) == []


async def test_a_folder_of_somebody_else_by_that_name_stays(
    hass, hass_ws_client, tmp_path, packs, aioclient_mock
):
    """Also a voice of the same name from another repository, and a link."""
    recorded(packs / LOADED, "180.mp3")
    card = release(aioclient_mock, tmp_path, _170="170")
    client = await hass_ws_client(hass)
    assert (await install(client, card))["result"]["pack"] == f"{LOADED} 2"
    assert files_in(packs / LOADED) == {"180.mp3"}
    (packs / f"{LOADED} 2").rename(tmp_path / "elsewhere")
    (packs / f"{LOADED} 2").symlink_to(tmp_path / "elsewhere")
    assert (await install(client, card))["result"]["pack"] == f"{LOADED} 3"
    text = (packs / f"{LOADED} 3" / CARD).read_text("utf-8")
    (packs / f"{LOADED} 3" / CARD).write_text(text.replace("kim/", "sam/"), "utf-8")
    assert (await install(client, card))["result"]["pack"] == f"{LOADED} 4"


async def test_another_voice_by_the_same_name_is_a_new_pack(
    hass, hass_ws_client, tmp_path, packs, aioclient_mock
):
    """Whoever has the repository can't put a computer in the place of a person, nor one
    voice in that of another."""
    free = replace(KIM, engine="wyoming", voice=THORSTEN)
    cards = [KIM, free, replace(free, voice="en_GB-cori-high")]
    cards.append(replace(free, language="de"))
    client = await hass_ws_client(hass)
    names = [LOADED, f"{LOADED} 2", f"{LOADED} 3", "Kim de"]
    for number, (card, name) in enumerate(zip(cards, names, strict=True)):
        card = release(aioclient_mock, tmp_path, card, _180=f"by {number}")
        seen = (await look(client))["result"]
        assert (seen["pack"], seen["before"]) == (None, None)
        assert (await install(client, card))["result"]["pack"] == name
        assert (await look(client))["result"]["pack"] == name
    for number, name in enumerate(names):
        assert (packs / name / "180.mp3").read_bytes() == mp3(f"by {number}")
    # Somebody has given their pack a name of its own: it is still the same voice.
    (packs / f"{LOADED} 2").rename(packs / "The boss")
    card = release(aioclient_mock, tmp_path, free, _180="new")
    assert (await look(client))["result"]["pack"] == "The boss"
    assert (await install(client, card))["result"]["pack"] == "The boss"


async def test_whoever_shares_it_now_and_its_licence_are_told_before_the_tap(
    hass, hass_ws_client, tmp_path, packs, aioclient_mock
):
    client = await hass_ws_client(hass)
    await install(client, release(aioclient_mock, tmp_path, _180="180"))
    for card, before in (
        (replace(KIM, version="2"), None),
        (replace(KIM, author="Sam"), ("Kim", "CC-BY-4.0")),
        (replace(KIM, licence="CC-BY-NC-4.0"), ("Kim", "CC-BY-4.0")),
    ):
        release(aioclient_mock, tmp_path, card, _180="180")
        seen = (await look(client))["result"]
        # The sounds are the same, and the card isn't.
        assert (seen["pack"], seen["same"]) == (LOADED, False)
        was = seen["before"] and (seen["before"]["author"], seen["before"]["licence"])
        assert was == before


async def test_nobody_gets_another_voice_than_they_have_seen(
    hass, hass_ws_client, tmp_path, packs, aioclient_mock
):
    """Whatever of the card has changed since: its sounds, its licence, who speaks it, or
    that it swears. It is shown again, and nothing of it is heard or loaded."""
    client = await hass_ws_client(hass)
    first = replace(KIM, engine="wyoming", voice=THORSTEN)
    seen = release(aioclient_mock, tmp_path, first, _180="180")
    old = seen
    for change in (
        {},
        {"licence": "CC-BY-NC-4.0"},
        {"author": "Sam"},
        {"engine": None, "voice": None},
        {"unfiltered": True},
    ):
        sounds = {} if change else {"_180": "other"}
        now = release(
            aioclient_mock,
            tmp_path,
            replace(first, **change),
            **{"_180": "180"} | sounds,
        )
        if "unfiltered" in change:
            now = replace(now, unfiltered=True)
            another(aioclient_mock, CARD, card_text(now).encode())
        assert digest_of(now) != digest_of(old)
        for answer in (
            await install(client, seen),
            await look(client, listen=digest_of(old)),
        ):
            again = answer["result"]["changed"]
            assert again["digest"] == digest_of(now)
            assert again["card"]["licence"] == now.licence
            assert again["card"]["unfiltered"] is now.unfiltered
        assert not (packs / LOADED).exists() and left_over(packs) == []
        # With the new card, it is there to load.
        assert "sounds" in (await look(client, listen=digest_of(now)))["result"]
    # The card stays, and its sounds are not those that it says.
    another(aioclient_mock, SOUNDS, b"other")
    answer = await install(client, now)
    assert "Something in this voice is wrong" in answer["error"]["message"]
    another(aioclient_mock, SOUNDS, bytes(now.size + 1))
    answer = await install(client, now)
    assert "larger than a voice can be" in answer["error"]["message"]
    assert left_over(packs) == [] and not (packs / LOADED).exists()


async def test_a_voice_of_the_list_is_the_one_that_was_checked(
    hass, hass_ws_client, tmp_path, packs, aioclient_mock
):
    card = release(aioclient_mock, tmp_path, _180="180")
    client = await hass_ws_client(hass)
    # The settings offer the voices of the list, whatever it holds.
    offered = (await ask(client, "voice_packs"))["result"]["checked"]
    assert [Checked(**one) for one in offered] == list(shared_voices.CHECKED)
    ours = Checked("Kim", "de-DE", ADDRESS, digest_of(card))
    with patch.object(shared_voices, "CHECKED", (ours,)):
        assert (await look(client))["result"]["checked"] is True
        await install(client, card)
        # Its sounds are the same, and what people read of it isn't.
        release(aioclient_mock, tmp_path, replace(KIM, licence="CC0-1.0"), _180="180")
        for answer in (
            await look(client),
            await look(client, listen=ours.digest),
            await install(client, card),
        ):
            assert "since HomeDarts checked it" in answer["error"]["message"]
    release(aioclient_mock, tmp_path, _180="180")
    # GitHub takes an address in any case, which is no way round the list.
    with patch.object(shared_voices, "CHECKED", (replace(ours, address="KIM/Voice"),)):
        assert (await look(client))["result"]["checked"] is True
        release(aioclient_mock, tmp_path, replace(KIM, licence="CC0-1.0"), _180="180")
        changed = await look(client)
        assert "since HomeDarts checked it" in changed["error"]["message"]
    release(aioclient_mock, tmp_path, _180="180")
    with patch.object(shared_voices, "CHECKED", (replace(ours, address="a/b"),)):
        assert (await look(client))["result"]["checked"] is False


def versions(aioclient_mock, tmp_path: Path, latest: str, cards: dict) -> list[Card]:
    """Releases of one repository, by their tags, each with its voice, or with whatever else
    GitHub says for its card. The latest one leads to its own address, and there are no
    others. The cards come back as they are on GitHub."""
    aioclient_mock.clear_requests()
    written = []
    for tag, card in cards.items():
        address = f"{PAGE}/releases/download/{tag}"
        files = {CARD: {"content": card} if isinstance(card, bytes) else card}
        if isinstance(card, Card):
            sound = tmp_path / tag / "180.mp3"
            sound.parent.mkdir(exist_ok=True, parents=True)
            sound.write_bytes(mp3(tag))
            package = sound.with_name("voice.zip")
            recipe = Recipe(sounds={"180": Sound("180!")})
            written.append(write_package(package, card, recipe, [sound]))
            with zipfile.ZipFile(package) as opened:
                files = {
                    name: {"content": opened.read(name)} for name in opened.namelist()
                }
        for name, answer in files.items():
            aioclient_mock.get(f"{address}/{name}", **answer)
            if tag == latest:
                to = {"Location": f"{address}/{name}"}
                aioclient_mock.get(f"{RELEASE}/{name}", status=302, headers=to)
    aioclient_mock.get(re.compile("^" + re.escape(PAGE)), status=404)
    return written


async def newer(client, pack: str = LOADED) -> dict:
    return await ask(client, "newer_voice", language="en", pack=pack)


async def newest(client) -> str | None:
    """The tag of the version to which "Look for a newer version" leads."""
    seen = (await newer(client))["result"]["seen"]
    return seen and seen["address"].removeprefix(f"{PAGE}/releases/tag/")


def kim(version: object, **more) -> Card:
    return replace(KIM, version=str(version), **more)


SAM = replace(KIM, name="Sam")


async def test_the_next_version_of_a_voice_is_its_next_release(
    hass, hass_ws_client, tmp_path, packs, aioclient_mock
):
    """A voice from the page of a repository is of the release that was the latest then."""
    [card] = versions(aioclient_mock, tmp_path, "v1", {"v1": KIM})
    client = await hass_ws_client(hass)
    seen = (await look(client))["result"]
    assert seen["address"] == f"{PAGE}/releases/tag/v1"
    await install(client, card)
    assert (await origin_of(client, LOADED))["page"] == seen["address"]
    assert await newest(client) is None
    _, new = versions(aioclient_mock, tmp_path, "v2", {"v1": KIM, "v2": kim(2)})
    assert await newest(client) == "v2"
    await install(client, new, f"{PAGE}/releases/tag/v2")
    assert (packs / LOADED / "180.mp3").read_bytes() == mp3("v2")
    assert await newest(client) is None


async def test_a_tag_with_a_slash_is_one_as_well(
    hass, hass_ws_client, tmp_path, packs, aioclient_mock
):
    cards = {"kim/1": KIM, "sam/1": SAM, "kim/2": kim(2)}
    card, *_ = versions(aioclient_mock, tmp_path, "kim/1", cards)
    client = await hass_ws_client(hass)
    assert (await install(client, card))["result"]["pack"] == LOADED
    assert (await origin_of(client, LOADED))["page"] == f"{PAGE}/releases/tag/kim/1"
    versions(aioclient_mock, tmp_path, "sam/1", cards)
    assert await newest(client) == "kim/2"


async def test_the_next_version_of_a_voice_is_never_another_voice(
    hass, hass_ws_client, tmp_path, packs, aioclient_mock
):
    """A repository may hold several voices, and the latest release is that of any of them."""
    first = {"kim-1": KIM, "sam-1": SAM}
    card, _ = versions(aioclient_mock, tmp_path, "sam-1", first)
    client = await hass_ws_client(hass)
    await install(client, card, f"{PAGE}/releases/tag/kim-1")
    assert await newest(client) is None
    # The same name may be that of a computer in place of a person, or of another language,
    # whatever the tag says.
    piper = kim(2, engine="wyoming", voice=THORSTEN)
    for other in (piper, kim(2, language="nl-NL")):
        for latest in ("sam-1", "kim-2"):
            cards = {**first, "kim-2": other}
            versions(aioclient_mock, tmp_path, latest, cards)
            assert await newest(client) is None
            versions(aioclient_mock, tmp_path, latest, {**cards, "kim-3": kim(3)})
            assert await newest(client) == "kim-3"
    # Somebody else may go on with it, or under another licence: people hear so first.
    for more in ({"author": "Lea"}, {"licence": "CC-BY-NC-4.0"}):
        versions(aioclient_mock, tmp_path, "sam-1", {**first, "kim-2": kim(2, **more)})
        seen = (await newer(client))["result"]["seen"]
        before = seen["before"]
        assert (seen["pack"], before["author"], before["licence"]) == (
            *(LOADED, "Kim", "CC-BY-4.0"),
        )


async def test_an_earlier_version_is_never_a_newer_one(
    hass, hass_ws_client, tmp_path, packs, aioclient_mock
):
    cards = {f"kim-{number}": kim(number) for number in (2, 3)}
    second, third = versions(aioclient_mock, tmp_path, "kim-2", cards)
    client = await hass_ws_client(hass)
    await install(client, third, f"{PAGE}/releases/tag/kim-3")
    assert await newest(client) is None
    ours = Checked("Kim", "de-DE", f"{PAGE}/releases/tag/kim-2", digest_of(second))
    with patch.object(shared_voices, "CHECKED", (ours,)):
        assert await newest(client) is None
        # Whoever is further than the list goes on from there.
        cards["kim-4"] = kim(4)
        versions(aioclient_mock, tmp_path, "kim-2", cards)
        assert await newest(client) == "kim-4"
    # Whoever looks at it by its address hears which of the two is the later one.
    for tag, earlier in (("kim-2", True), ("kim-3", False), ("kim-4", False)):
        seen = (await look(client, f"{PAGE}/releases/tag/{tag}"))["result"]
        assert (seen["earlier"], seen["same"]) == (earlier, tag == "kim-3")
    # Where the tags tell nothing, the versions on the cards do.
    names = {"old": kim("1.9", name="Lea"), "now": kim("1.10", name="Lea")}
    _, now = versions(aioclient_mock, tmp_path, "old", names)
    pack = (await install(client, now, f"{PAGE}/releases/tag/now"))["result"]["pack"]
    assert (await newer(client, pack))["result"] == {"seen": None}
    versions(aioclient_mock, tmp_path, "next", {"next": kim("1.11", name="Lea")})
    assert (await newer(client, pack))["result"]["seen"]["card"]["version"] == "1.11"


async def test_one_bad_release_hides_no_good_one(
    hass, hass_ws_client, tmp_path, packs, aioclient_mock
):
    card, *_ = versions(aioclient_mock, tmp_path, "kim-1", {"kim-1": KIM})
    client = await hass_ws_client(hass)
    await install(client, card, f"{PAGE}/releases/tag/kim-1")
    # With sounds that nobody may pass on, and larger than any card.
    paid = json.loads(card_text(card)) | {"engine": "elevenlabs", "voice": "abc"}
    large = b"x" * (shared_voices.MAX_CARD + 1)
    good = {"kim-3": kim(3)}
    for bad in (b"no card", json.dumps(paid).encode(), large, {"status": 404}):
        for latest in ("kim-1", "kim-2", ""):
            cards = {"kim-1": SAM, "kim-2": bad, **good}
            versions(aioclient_mock, tmp_path, latest, cards)
            assert await newest(client) == "kim-3"
    # What was found counts, also when GitHub then says no more.
    for wrong in ({"status": 403}, {"status": 500}, {"exc": TimeoutError()}):
        versions(aioclient_mock, tmp_path, "", {**good, "kim-4": wrong})
        assert await newest(client) == "kim-3"
        versions(aioclient_mock, tmp_path, "", {"kim-2": wrong, **good})
        assert "error" in await newer(client)
    versions(aioclient_mock, tmp_path, "", {"kim-2": {"status": 403}})
    message = (await newer(client))["error"]["message"]
    assert message == "GitHub is slowing things down right now. Try it again later."


async def test_a_voice_that_is_gone_has_no_newest_version(
    hass, hass_ws_client, tmp_path, packs, aioclient_mock
):
    [card] = versions(aioclient_mock, tmp_path, "only", {"only": KIM})
    client = await hass_ws_client(hass)
    await install(client, card)
    # The latest release is of something else than a voice, and a tag without a number has no
    # next one.
    versions(aioclient_mock, tmp_path, "", {"only": KIM})
    assert await newest(client) is None
    versions(aioclient_mock, tmp_path, "", {})
    assert "There is no voice in kim/voice" in (await newer(client))["error"]["message"]
    # What somebody has put there, or recorded, has none, nor has a pack that isn't there.
    recorded(packs / "walk-ons", "alex.mp3")
    for pack in ("walk-ons", "nobody"):
        assert (await newer(client, pack))["result"] == {"seen": None}
    assert "error" in await newer(client, "..")


async def test_nobody_keeps_home_assistant_asking(
    hass, hass_ws_client, tmp_path, packs, aioclient_mock
):
    cards = {f"kim-{number}": kim(number) for number in range(1, 30)}
    card, *_ = versions(aioclient_mock, tmp_path, "sam-1", {**cards, "sam-1": SAM})
    client = await hass_ws_client(hass)
    await install(client, card, f"{PAGE}/releases/tag/kim-1")
    aioclient_mock.mock_calls.clear()
    assert await newest(client) == "kim-9"
    latest = [url for _, url, *_ in aioclient_mock.mock_calls if "latest" in str(url)]
    asked = aioclient_mock.call_count - len(latest)
    assert (asked, shared_voices.MOST_QUESTIONS) == (9, 10)
    # Not even the one for a repository that is gone comes on top.
    others = {f"kim-{number}": {"status": 404} for number in range(1, 30)}
    versions(aioclient_mock, tmp_path, "", others)
    assert "error" in await newer(client)
    assert aioclient_mock.call_count == 4

    # Nor does a server that takes its time.
    async def slow(method, url, data):
        await asyncio.sleep(60)

    answers = {"kim-2": kim(2), "kim-3": {"side_effect": slow}}
    versions(aioclient_mock, tmp_path, "", answers)
    with patch.object(shared_voices, "MOST_SECONDS", 0.2):
        assert await newest(client) == "kim-2"
        del answers["kim-2"]
        versions(aioclient_mock, tmp_path, "", answers)
        assert "can't reach GitHub" in (await newer(client))["error"]["message"]


async def test_a_voice_of_the_list_has_its_next_version_where_the_list_says(
    hass, hass_ws_client, tmp_path, packs, aioclient_mock
):
    cards = {f"kim-{number}": kim(number) for number in (1, 2, 3)}
    first, second, _ = versions(aioclient_mock, tmp_path, "kim-3", cards)
    client = await hass_ws_client(hass)
    await install(client, first, f"{PAGE}/releases/tag/kim-1")
    ours = Checked("Kim", "de-DE", f"{PAGE}/releases/tag/kim-2", digest_of(second))
    with patch.object(shared_voices, "CHECKED", (ours,)):
        seen = (await newer(client))["result"]["seen"]
        assert (seen["card"]["version"], seen["checked"]) == ("2", True)
        await install(client, second, ours.address)
        # A later one isn't checked: HomeDarts names it once it is.
        assert await newest(client) is None
    # What isn't what was checked leads to nothing else.
    changed = replace(ours, digest="0" * 64)
    with patch.object(shared_voices, "CHECKED", (changed,)):
        message = (await newer(client))["error"]["message"]
        assert "has changed since HomeDarts checked it" in message
    # Another voice of the list says nothing about this one, nor does one that is gone.
    others = (
        *(replace(ours, name="Sam"), replace(ours, address="sam/voice")),
        replace(ours, address=f"{PAGE}/releases/tag/kim-0"),
    )
    with patch.object(shared_voices, "CHECKED", others):
        seen = (await newer(client))["result"]["seen"]
    assert (seen["card"]["version"], seen["checked"]) == ("3", False)


def test_each_voice_of_the_list_names_its_release():
    """Without a tag, the list would lead to whatever its repository brings next."""
    for one in shared_voices.CHECKED:
        assert Release.of(one.address).tag, one.address
        assert re.fullmatch(r"[0-9a-f]{64}", one.digest), one.address
    voices = [(one.name, one.language) for one in shared_voices.CHECKED]
    assert len(voices) == len(set(voices))
    # The page about a free voice promises one for everybody whose language the caller speaks.
    assert {language[:2] for _name, language in voices} == set(LANGUAGES)


@pytest.mark.parametrize(
    "name",
    [
        *("HomeDarts", "Home Darts", "The HOMEDARTS team", "Home-Darts team"),
        # With letters of other alphabets, with a digit, and with marks.
        *("H\u043emeDarts", "\u041dome\u0501arts", "H0meD4rts", "H\u00f6m\u00e9Darts"),
    ],
)
async def test_nobody_shares_a_voice_in_the_name_of_homedarts(
    hass, hass_ws_client, tmp_path, packs, aioclient_mock, name
):
    claims = replace(KIM, author=name)
    client = await hass_ws_client(hass)
    card = release(aioclient_mock, tmp_path, claims, _180="180")
    assert (await look(client))["result"]["card"]["author"] == "kim"
    await install(client, card)
    origin = await origin_of(client, LOADED)
    assert (origin["owner"], origin["author"]) == ("kim", "kim")
    # A voice that is called so stands there with the name of whoever shares it.
    official = replace(KIM, name=f"{name} Official")
    card = release(aioclient_mock, tmp_path, official, _180="180")
    assert (await look(client))["result"]["card"]["name"] == f"{name} Official (kim)"
    [loaded] = [(await install(client, card))["result"]["pack"]]
    assert loaded.endswith(" Official kim de-DE")
    assert (await origin_of(client, loaded))["name"] == f"{name} Official (kim)"
    # Our own repository, in any case.
    text = (packs / LOADED / CARD).read_text("utf-8")
    ours = text.replace(PAGE, "https://github.com/dennis-Otto/voices")
    (packs / LOADED / CARD).write_text(ours, "utf-8")
    origin = await origin_of(client, LOADED)
    assert (origin["owner"], origin["author"]) == ("HomeDarts", "HomeDarts")


async def test_a_sample_that_is_not_the_one_of_the_card_is_not_played(
    hass, hass_ws_client, tmp_path, packs, aioclient_mock, caplog
):
    card = release(aioclient_mock, tmp_path, _180="180")
    client = await hass_ws_client(hass)
    another(aioclient_mock, "sample-1.mp3", mp3("something else"))
    answer = await look(client, listen=digest_of(card))
    assert "Something in this voice is wrong" in answer["error"]["message"]
    assert "sample-1.mp3 isn't the sound that voice.json says" in caplog.text
    # One of the card that is no sound at all.
    page = b"<html>"
    card = replace(card, samples={"sample-1.mp3": hashlib.sha256(page).hexdigest()})
    another(aioclient_mock, CARD, card_text(card).encode())
    another(aioclient_mock, "sample-1.mp3", page)
    answer = await look(client, listen=digest_of(card))
    assert "Something in this voice is wrong" in answer["error"]["message"]


async def test_what_is_no_voice_says_so_in_the_language_of_the_user(
    hass, hass_ws_client, packs, aioclient_mock, caplog
):
    """What it is exactly, in English, is for whoever has made it, and in the log."""
    client = await hass_ws_client(hass)

    async def says(address: str = ADDRESS, **answer) -> str:
        aioclient_mock.clear_requests()
        aioclient_mock.get(f"{RELEASE}/{CARD}", **answer)
        found = await ask(client, "shared_voice", language="de", address=address)
        return found["error"]["message"]

    assert "stimmt etwas nicht" in await says(text="<html>")
    assert "The voice of kim/voice isn't loaded: voice.json is no JSON" in caplog.text
    assert "keine Adresse einer Stimme" in await says("https://evil.example/kim/voice")
    message = await says(exc=TimeoutError())
    assert "erreicht GitHub nicht" in message and "answer" not in message
    assert "no answer in time" in caplog.text
    assert "GitHub bremst gerade" in await says(status=429)
    assert "HTTP 503" in await says(status=503)
    paid = {"homedarts_voice": 1} | vars(KIM) | {"calls": 1, "sha256": "a" * 64}
    text = json.dumps(paid | {"engine": "elevenlabs", "voice": "abc"})
    assert "niemandem erlauben, sie weiterzugeben" in await says(text=text)


async def test_a_disk_without_room_and_a_folder_that_is_not_allowed(
    hass, hass_ws_client, tmp_path, packs, aioclient_mock
):
    card = release(aioclient_mock, tmp_path, _180="180")
    client = await hass_ws_client(hass)
    room = shared_voices.require_room.__globals__["shutil"]
    # Before anything is loaded, and once more when the package is there.
    for free in ([10_000_000], [10**12, 10_000_000]):
        found = [SimpleNamespace(free=size) for size in free]
        with patch.object(room, "disk_usage", side_effect=found):
            answer = await install(client, card)
        assert "it needs 200 MB, and 10 MB are free" in answer["error"]["message"]
        assert left_over(packs) == []
    for err, says in (
        (OSError(errno.ENOSPC, "No space left on device"), "disk of Home Assistant is"),
        (OSError(errno.EIO, "Input/output error"), "Its log says why"),
    ):
        with patch.object(shared_voices, "take_place", side_effect=err):
            answer = await install(client, card)
        assert says in answer["error"]["message"]
    assert left_over(packs) == [] and not (packs / LOADED).exists()
    hass.config.allowlist_external_dirs = set()
    answer = await install(client, card)
    assert answer["success"] is False and str(packs) in answer["error"]["message"]


async def test_one_voice_at_a_time_and_what_a_power_failure_left_goes(
    hass, hass_ws_client, tmp_path, packs, aioclient_mock
):
    card = release(aioclient_mock, tmp_path, _180="180")
    client = await hass_ws_client(hass)
    recorded(packs / ".voice-abc.loading", SOUNDS)
    folder = recorded(packs / "nobody", "180.mp3") and packs / "nobody"
    (folder / CARD).write_text(card_text(card, page=PAGE), "utf-8")
    async with shared_voices._loading(hass):
        answer = await install(client, card)
        looked = await newer(client, "nobody")
    for one in (answer, looked):
        assert "HomeDarts is busy with another voice" in one["error"]["message"]
    assert left_over(packs) == [".voice-abc.loading"]
    deleted_packs._clean(packs, ())
    assert left_over(packs) == [".voice-abc.loading"]
    now = (packs / ".voice-abc.loading").stat().st_mtime
    os.utime(packs / ".voice-abc.loading", (now, now - 2 * deleted_packs.DAY))
    deleted_packs._clean(packs, ())
    assert left_over(packs) == []
    # One that has gone by itself meanwhile is none any more.
    assert deleted_packs._old(packs / ".voice-abc.loading") is False
    recorded(packs / ".voice-abc.loading", SOUNDS)
    (await install(client, card))["result"]
    assert left_over(packs) == []


async def test_the_files_that_no_call_has_are_counted(
    hass, hass_ws_client, tmp_path, packs, aioclient_mock, caplog
):
    card = release(aioclient_mock, tmp_path, _180="180")
    package = tmp_path / "evil.zip"
    with zipfile.ZipFile(package, "w") as opened:
        opened.writestr("180.mp3", MP3)
        opened.writestr("alex.mp3", MP3)
    content = package.read_bytes()
    digest = hashlib.sha256(content).hexdigest()
    card = replace(card, calls=2, size=len(content), sha256=digest)
    card = replace(card, unpacked=2 * len(MP3))
    aioclient_mock.clear_requests()
    text = card_text(card)
    aioclient_mock.get(f"{RELEASE}/{CARD}", text=text)
    aioclient_mock.get(f"{RELEASE}/{SOUNDS}", content=content)
    client = await hass_ws_client(hass)
    assert (await install(client, card))["result"]["left"] == 1
    assert "alex.mp3" in caplog.text


@pytest.mark.expected_errors
async def test_only_administrators_load_and_share(
    hass, hass_ws_client, hass_read_only_access_token, packs
):
    recorded(packs / "russ-bray", "180.mp3")
    client = await hass_ws_client(hass, hass_read_only_access_token)
    card = replace(KIM, calls=1, sha256="a" * 64)
    # Where a pack comes from, everybody may see, and nothing of its voice.
    assert await origin_of(client, "russ-bray") == {
        "kind": "own",
        "engine": None,
        "owner": "",
    }
    answers = [
        await look(client),
        await install(client, card),
        await share(client, "russ-bray"),
        await ask(client, "go_on_with_voice", language="en", pack="russ-bray"),
    ]
    assert {answer["error"]["code"] for answer in answers} == {"unauthorized"}


# -- going on with one ---------------------------------------------------------------------


@pytest.fixture
def thorsten(hass, engine):  # noqa: F811
    """Piper with the voice of a pack that somebody shares."""
    speaker = Speaker(["de-DE"], {"de-DE": [(THORSTEN, "Thorsten")]}, ["voice"])
    engine.module.get_engine_instance = lambda hass, engine: speaker
    return speaker


def sounds_of(pack: Path) -> dict[str, bytes]:
    return {file.name: file.read_bytes() for file in pack.glob("*.mp3")}


async def test_whoever_deletes_a_loaded_voice_hears_of_the_files_they_added(
    hass, hass_ws_client, tmp_path, packs, aioclient_mock
):
    """Also before anybody has gone on with it, and of one in the place of a call."""
    client = await hass_ws_client(hass)
    card = release(aioclient_mock, tmp_path, _180="180", _170="170")
    await install(client, card)
    pack = packs / LOADED

    async def own(name: str) -> int:
        listed = (await ask(client, "voice_packs"))["result"]["packs"]
        return next(one["own"] for one in listed if one["pack"] == name)

    assert await own(LOADED) == 0
    recorded(pack, "180.mp3", "alex.mp3", "songs/kim.mp3", "names/lea.mp3")
    assert await own(LOADED) == 4
    # They stay with the next version, and are somebody's own then as well.
    new = release(
        aioclient_mock, tmp_path, replace(card, version="2"), _180="x", _170="y"
    )
    await install(client, new)
    assert await own(LOADED) == 4
    # Of a pack that somebody has copied here, nobody knows what is whose.
    recorded(packs / "copied", "180.mp3", "alex.mp3")
    assert await own("copied") == 0


@pytest.mark.parametrize("order", [sorted, lambda paths: sorted(paths, reverse=True)])
async def test_a_newer_release_keeps_every_file_of_ones_own(
    hass, hass_ws_client, tmp_path, packs, aioclient_mock, order
):
    """Whatever a person may put into a voice, byte for byte, in any order of the folder."""
    client = await hass_ws_client(hass)
    calls = {f"_{call}": "old" for call in ("180", "170", "160", "140", "100", "60")}
    card = release(aioclient_mock, tmp_path, **calls)
    await install(client, card)
    pack = packs / LOADED
    recorded(pack, *OWN)
    before = content_of(pack, OWN)
    calls = {**dict.fromkeys(calls, "new"), "_45": "new"}
    del calls["_60"]
    newer = release(aioclient_mock, tmp_path, replace(card, version="2"), **calls)
    with listed_in(order):
        await install(client, newer)
    assert content_of(pack, OWN) == before
    # Beside them stands the newer release, but where they have taken a place in it, with
    # the call that it no longer has.
    sounds = json.loads((pack / RECIPE).read_text("utf-8"))["sounds"]
    assert {call: (pack / f"{call}.mp3").read_bytes() for call in sounds} == {
        **dict.fromkeys(("180", "100", "45"), mp3("new")),
        "60": mp3("old"),
    }
    assert not (pack / "170.mp3").exists() and not (pack / "140.mp3").exists()


@pytest.mark.usefixtures("told")
async def test_a_voice_goes_on_with_the_names_of_the_players(
    hass,
    hass_ws_client,
    tmp_path,
    board,  # noqa: F811
    engine,  # noqa: F811
    thorsten,
    aioclient_mock,
):
    """And with nothing else: each sound that came with it stays, whatever HomeDarts would
    say today, and also a saying that nobody here has asked for."""
    card = replace(KIM, engine="wyoming", voice=THORSTEN, licence="CC0-1.0")
    rough = min(UNFILTERED_CALLS)
    known = {"180": Sound("Something else"), rough: Sound("Rough")}
    came = {"_180": "180", f"_{rough}": "rough", "_gameshot": "shot"}
    card = release(aioclient_mock, tmp_path, card, Recipe(sounds=known), **came)
    client = await hass_ws_client(hass)
    assert (await look(client))["result"]["goes_on"] == ENGINE
    await install(client, card)
    pack = board.folder / LOADED
    origin = await origin_of(client, LOADED)
    assert origin["goes_on"] == ENGINE
    assert origin["adds"] == {
        "names": 2,
        "characters": None,
        "sure": True,
        "at_home": True,
    }
    # Nothing is said before somebody wants it.
    await spoken(hass)
    before = sounds_of(pack)
    assert len(before) == 3 and engine.rendered == []
    answer = await ask(client, "go_on_with_voice", language="en", pack=LOADED)
    assert answer["success"] is True
    await spoken(hass)
    assert voice_recorder.recording_state(hass)["state"] == "done"
    assert engine.rendered == ["Alex", "J. R."]
    names = names_of(pack)
    assert sounds_of(pack).keys() - before.keys() == {
        f"{file}.mp3" for file in names.values()
    }
    told = await origin_of(client, LOADED)  # noqa: F811
    assert (told["kind"], told["goes_on"], told["adds"]) == ("shared", None, None)
    # A second time, there is nothing to go on with.
    answer = await ask(client, "go_on_with_voice", language="en", pack=LOADED)
    assert THORSTEN in answer["error"]["message"]
    # Whatever HomeDarts has no sound of comes by itself, as nobody pays for it here.
    voice_recorder.keep_up(hass)
    await until(lambda: (pack / "60.mp3").is_file())
    await spoken(hass)
    for file, audio in before.items():
        assert (pack / file).read_bytes() == audio
    [one] = (await ask(client, "voice_packs"))["result"]["packs"]
    assert (one["missing"], one["own"], one["aside"]) == (0, 0, 0)
    # Nor does a tap record any of them anew.
    said = len(engine.rendered)
    await record(hass, client, pack=LOADED)
    assert len(engine.rendered) == said and before.items() <= sounds_of(pack).items()
    # Its next release keeps the names, and the calls that it doesn't have itself.
    new = release(aioclient_mock, tmp_path, replace(card, version="2"), _180="new")
    await install(client, new)
    assert (pack / "180.mp3").read_bytes() == mp3("new")
    assert (pack / "alex.mp3").is_file() and (pack / "60.mp3").is_file()
    assert names_of(pack) == names
    await spoken(hass)
    # Whoever records that voice gets a pack of their own beside it.
    before = sounds_of(pack)
    voice = {"engine": ENGINE, "language": "de-DE", "name": "Kim", "voice": THORSTEN}
    await record(hass, client, voice=voice)
    assert voice_recorder.recording_state(hass)["pack"] == f"{LOADED} 2"
    assert sounds_of(pack) == before
    generate = {"tts_entity": ENGINE, "language": "de-DE", "pack": LOADED}
    with pytest.raises(ServiceValidationError) as error:
        await hass.services.async_call(
            DOMAIN, "generate_voice_pack", generate, blocking=True, return_response=True
        )
    assert error.value.translation_key == "voice_pack_recorded"


@pytest.mark.usefixtures("told")
async def test_nobody_pays_for_what_a_voice_from_elsewhere_has_already(
    hass,
    hass_ws_client,
    board,  # noqa: F811
    eleven,  # noqa: F811
    engine,  # noqa: F811
):
    """A pack of ElevenLabs from another home, which nobody can load from GitHub, and to
    which somebody adds the names of their players: they see what that costs, and nothing
    else is ever said without another tap, whatever they have allowed that engine."""
    voice = {"platform": "elevenlabs", "language": "de", "voice": "b1"}
    sounds = {
        "180": {"say": "Another word", "audio": checksum(MP3 + b"180.mp3")},
        "extra": {"say": "x"},
    }
    recipe = voice | {"model": "eleven_v3", "sounds": sounds, "feeling": "lively"}
    pack = board.folder / "Brian"
    recorded(pack, "180.mp3", "170.mp3", "gameshot.mp3")
    (pack / RECIPE).write_text(json.dumps(recipe), "utf-8")
    before = sounds_of(pack)
    client = await hass_ws_client(hass)
    # The bot that plays counts as well.
    await board.local.async_start_game(
        501, names=["Alex"], bot_level=60, bot_name="Ida"
    )
    origin = await origin_of(client, "Brian")
    says = [Call("", name, None) for name in ("Alex", "J. R.", "Ida")]
    names = price(Recipe(), says)
    assert origin["goes_on"] == ELEVEN
    assert origin["adds"]["names"] == 3 and origin["adds"]["at_home"] is False
    assert names <= origin["adds"]["characters"] < 100
    # Without a limit, it says nothing at all.
    answer = await ask(client, "go_on_with_voice", language="en", pack="Brian")
    assert "Set a limit for the month first" in answer["error"]["message"]
    assert not (pack / MARK).exists() and eleven.asked == []
    allows = {"limit": 100_000, "grows": True, "names": True, "show": 1_000}
    await books(hass).async_allow(ELEVEN, **allows)
    answer = await ask(client, "go_on_with_voice", language="en", pack="Brian")
    assert answer["success"] is True
    await spoken(hass)
    assert [asked["text"] for asked in eleven.asked] == ["Alex", "J. R.", "Ida"]
    spent = (await books(hass).async_of(ELEVEN)).spent
    assert spent <= origin["adds"]["characters"]
    # A new player, a new version of HomeDarts and a night without a game: nothing more.
    played(board.local, "Sam")
    voice_recorder.keep_up(hass)
    await until(lambda: not hass.data[voice_recorder.KEEPING].running)
    assert not await voice_recorder.async_learns(hass)
    line = Line("Alex takes it!", Mood.EXCITED, ("alex",))
    assert await takes(hass).async_take(await async_mark(hass, "Brian"), line) is None
    assert len(eleven.asked) == 3 and engine.rendered == []
    assert before.items() <= sounds_of(pack).items()
    # Another tap says the new name, and only what has no sound yet.
    await record(hass, client, pack="Brian")
    said = [asked["text"] for asked in eleven.asked]
    assert (said.count("Alex"), said.count("Sam")) == (1, 1) and len(said) > 3
    assert before.items() <= sounds_of(pack).items()


async def test_a_voice_goes_on_only_with_the_same_voice(
    hass,
    hass_ws_client,
    packs,
    engine,  # noqa: F811
    thorsten,
):
    client = await hass_ws_client(hass)
    speaks_at(hass, "tts.other", "elevenlabs", "unknown")
    speaks_at(hass, "tts.off", "wyoming", "unavailable")
    recipe = {"platform": "wyoming", "language": "de-DE", "voice": "de_DE-other-low"}
    for pack, voice in (
        ("other", "de_DE-other-low"),
        ("same", THORSTEN),
        ("any", None),
    ):
        recorded(packs / pack, "180.mp3")
        (packs / pack / RECIPE).write_text(json.dumps(recipe | {"voice": voice}))
    assert (await origin_of(client, "other"))["goes_on"] is None
    assert (await origin_of(client, "same"))["goes_on"] == ENGINE
    assert (await origin_of(client, "any"))["goes_on"] == ENGINE
    for pack in ("other", "../other", "missing"):
        answer = await ask(client, "go_on_with_voice", language="en", pack=pack)
        assert answer["success"] is False
    full = OSError(errno.ENOSPC, "No space left on device")
    with patch.object(shared_voices, "remember", side_effect=full):
        answer = await ask(client, "go_on_with_voice", language="en", pack="same")
    assert "The disk of Home Assistant is full" in answer["error"]["message"]
    (packs / "link").symlink_to(packs / "same")
    answer = await ask(client, "go_on_with_voice", language="en", pack="link")
    assert "link is a link to a folder elsewhere" in answer["error"]["message"]
    hass.config.allowlist_external_dirs = set()
    answer = await ask(client, "go_on_with_voice", language="en", pack="same")
    assert str(packs) in answer["error"]["message"]
    assert not (packs / "same" / MARK).exists()


# -- sharing one ---------------------------------------------------------------------------


async def packed(hass_client, answer: dict) -> tuple[Card, dict[str, bytes]]:
    """The package that a browser downloads: its card and what is in its sounds."""
    client = await hass_client()
    response = await client.get(answer["result"]["download"])
    assert response.status == 200
    path = shared_voices.io.BytesIO(await response.read())
    with zipfile.ZipFile(path) as package:
        card = read_card(package.read(CARD))
        if SOUNDS not in package.namelist():
            return card, {}
        with zipfile.ZipFile(shared_voices.io.BytesIO(package.read(SOUNDS))) as sounds:
            return card, {name: sounds.read(name) for name in sounds.namelist()}


async def test_a_voice_of_ones_own_needs_a_licence(
    hass, hass_ws_client, hass_client, packs
):
    recorded(packs / "russ-bray", "alex.mp3", "more/170.mp3", "gameshot.mp3")
    (packs / "russ-bray" / "180.mp3").write_bytes(tagged(SECRET) + mp3("180"))
    (packs / "russ-bray" / "busted.mp3").write_bytes(mp3("busted") * 2 + SECRET)
    client = await hass_ws_client(hass)
    origin = await origin_of(client, "russ-bray")
    assert (origin["kind"], origin["sounds"], origin["engine"]) == ("own", True, None)
    answer = await share(client, "russ-bray")
    assert "need a licence" in answer["error"]["message"]
    answer = await share(client, "russ-bray", licence="CC-BY-4.0", spoken="de")
    # Neither a name, nor a file in a folder, nor one that is no sound goes with it.
    assert (answer["result"]["calls"], answer["result"]["left"]) == (2, 3)
    card, sounds = await packed(hass_client, answer)
    assert (card.language, card.licence, card.engine) == ("de", "CC-BY-4.0", None)
    assert sounds.keys() == {"180.mp3", "busted.mp3", RECIPE}
    assert (sounds["180.mp3"], sounds["busted.mp3"]) == (mp3("180"), mp3("busted"))
    whole = (packs.parent / "exports" / "homedarts-voice-kim.zip").read_bytes()
    assert not any(secret in whole for secret in SECRETS)
    # Whatever has no call in it is no voice.
    recorded(packs / "names", "alex.mp3")
    answer = await share(client, "names", licence="CC-BY-4.0")
    assert "Nothing here can be shared" in answer["error"]["message"]
    exports = packs.parent / "exports"
    assert files_in(exports) == {"homedarts-voice-kim.zip"}


async def test_a_free_voice_of_piper_goes_with_its_sounds(
    hass,
    hass_ws_client,
    hass_client,
    packs,
    engine,  # noqa: F811
):
    """Without the names of the players, without a file of somebody's own, and with its
    licence, whatever somebody says."""
    folder = packs / "Thorsten"
    recorded(folder, "alex.mp3")
    files = ("180", "170", "160", "150")
    for file in files:
        (folder / f"{file}.mp3").write_bytes(mp3(file))
    # A pack of an early version didn't keep what it had recorded.
    known = {
        file: Sound(f"{file}!", audio=checksum(mp3(file)) if file != "150" else None)
        for file in files
    }
    # Two dialogues, the second one as another voice has said it.
    for turn, whose in ((1, THORSTEN), (2, "de_DE-eva_k-x_low")):
        file = f"say_de_duo_between_01_{turn}"
        (folder / f"{file}.mp3").write_bytes(mp3(file))
        said = Sound("Aha.", audio=checksum(mp3(file)), by=f"wyoming {whose}")
        known[file] = said
    recipe = Recipe("wyoming", "Thorsten", sounds=known)
    voice = Voice(ENGINE, "de-DE", THORSTEN)
    remember(folder, Mark(voice, {"alex": "alex"}, await async_home(hass), recipe))
    # Files of somebody's own in the place of two of them, one as large as it was.
    (folder / "170.mp3").write_bytes(mp3("somebody's own") * 2)
    (folder / "160.mp3").write_bytes(mp3("own"))
    client = await hass_ws_client(hass)
    origin = await origin_of(client, "Thorsten")
    assert (origin["sounds"], origin["private"]) == (True, False)
    answer = await share(client, "Thorsten", licence="CC-BY-4.0")
    assert (answer["result"]["calls"], answer["result"]["left"]) == (2, 5)
    card, sounds = await packed(hass_client, answer)
    assert (card.licence, card.credit) == ("CC0-1.0", "Thorsten Müller, Thorsten-Voice")
    assert (card.voice, card.engine, card.author) == (THORSTEN, "wyoming", "Kim")
    assert sounds.keys() == {"180.mp3", "say_de_duo_between_01_1.mp3", RECIPE}
    assert (
        "alex" not in sounds[RECIPE].decode() and ENGINE not in sounds[RECIPE].decode()
    )


async def test_what_somebody_has_spoken_themselves_stays_at_home(
    hass,
    hass_ws_client,
    hass_client,
    board,  # noqa: F811
    thorsten,
):
    """A call, a name, and the name of somebody who is gone: no voice of a person goes along
    with that of an engine."""
    client = await hass_ws_client(hass)
    voice = {"engine": ENGINE, "language": "de-DE", "name": "Kim", "voice": THORSTEN}
    await record(hass, client, voice=voice)
    pack = board.folder / LOADED
    for what in ({"call": "180"}, {"name": "Alex"}, {"name": "J. R."}):
        kept = await own(hass, client, shouted(), pack=LOADED, **what)
        assert kept["success"] is True
    await board.local.async_delete_player("Alex")
    await spoken(hass)
    assert files(pack / BEFORE / AWAY) == ["alex.wav"]
    # The stand-in of the engine makes no real MP3.
    takes_of_it = files(pack, "busted")
    assert len(takes_of_it) == 3
    known = {}
    for file in takes_of_it:
        (pack / file).write_bytes(mp3(file))
        known[file.removesuffix(".mp3")] = Sound("Busted!", audio=checksum(mp3(file)))
    mark = await async_mark(hass, LOADED)
    remember(pack, replace(mark, recipe=Recipe("wyoming", "Kim", sounds=known)))
    answer = await share(client, LOADED)
    _, sounds = await packed(hass_client, answer)
    assert sounds.keys() == {*takes_of_it, RECIPE}
    assert not any(shouted()[44:] in audio for audio in sounds.values())
    [listed] = (await ask(client, "voice_packs"))["result"]["packs"]
    assert listed["mine"] == ["180", "j. r."]


async def test_a_newer_release_leaves_what_somebody_has_said(
    hass,
    hass_ws_client,
    tmp_path,
    board,  # noqa: F811
    engine,  # noqa: F811
    thorsten,
    aioclient_mock,
):
    """No take of the newer one speaks beside it."""
    card = replace(KIM, engine="wyoming", voice=THORSTEN, licence="CC0-1.0")
    card = release(aioclient_mock, tmp_path, card, _180="180")
    client = await hass_ws_client(hass)
    await install(client, card)
    await ask(client, "go_on_with_voice", language="en", pack=LOADED)
    await spoken(hass)
    await own(hass, client, shouted(), pack=LOADED, call="180")
    calls = {"_180": "new", "_180+2": "new", "_170": "new"}
    new = release(aioclient_mock, tmp_path, replace(card, version="2"), **calls)
    assert (await install(client, new))["success"] is True
    await spoken(hass)
    pack = board.folder / LOADED
    assert files(pack, "180") == ["180.wav"]
    assert (pack / "170.mp3").read_bytes() == mp3("new")
    assert not {"180", "180+2"} & recipe_of(pack)["sounds"].keys()
    assert (await async_mark(hass, LOADED)).mine == {"180": "180"}


async def test_elevenlabs_goes_as_its_recipe_alone(
    hass,
    hass_ws_client,
    hass_client,
    packs,
    eleven,  # noqa: F811
):
    """Also a pack of it that came from another home. And only with a voice that everybody
    can have: the name and the number of any other are those of a person."""
    recorded(packs / "Bill", "180.mp3")
    sounds = {"180": Sound("180!", audio=checksum(MP3 + b"180.mp3"))}
    recipe = Recipe("elevenlabs", "Bill", sounds=sounds, model="eleven_v3")
    voice = Voice("tts.eleven", "de", "b1")
    remember(packs / "Bill", Mark(voice, {}, "another home", recipe))
    client = await hass_ws_client(hass)
    brian = eleven.entry.runtime_data.voices[0]
    library, copied, alone, withdrawn, gone = (
        SimpleNamespace(enabled_in_library=there, status=status)
        for there, status in (
            *((True, "enabled"), (True, "copied"), (False, "enabled")),
            *((True, "disabled"), (True, "copied_disabled")),
        )
    )
    for category, sharing in (
        ("cloned", None),
        ("professional", None),
        ("professional", alone),
        # Its owner has withdrawn it, whatever else is said of it.
        ("professional", withdrawn),
        ("professional", gone),
        ("professional", SimpleNamespace(enabled_in_library=True)),
        ("generated", SimpleNamespace()),
        (None, None),
    ):
        brian.category, brian.sharing = category, sharing
        assert (await origin_of(client, "Bill"))["private"] is True
        answer = await share(client, "Bill")
        assert "isn't one that everybody has" in answer["error"]["message"]
    # One of those that every account once had: ElevenLabs switches them off.
    brian.category, brian.sharing = "premade", None
    origin = await origin_of(client, "Bill")
    assert (origin["private"], origin["until"]) == (True, "2026-12-31")
    answer = await share(client, "Bill")
    assert "switches it off on December 31, 2026" in answer["error"]["message"]
    # Its last day stays known once ElevenLabs no longer tells of it, or isn't there.
    known = replace(recipe, until=DEFAULTS_END)
    remember(packs / "Bill", Mark(voice, {}, "another home", known))
    brian.voice_id = "x1"
    assert (await origin_of(client, "Bill"))["until"] == "2026-12-31"
    answer = await share(client, "Bill")
    assert "switches it off on December 31, 2026" in answer["error"]["message"]
    brian.voice_id = "b1"
    remember(packs / "Bill", Mark(voice, {}, "another home", recipe))
    assert not (packs.parent / "exports").exists()
    for category, sharing in (("professional", copied), ("professional", library)):
        brian.category, brian.sharing = category, sharing
        origin = await origin_of(client, "Bill")
        assert (origin["sounds"], origin["private"]) == (False, False)
        assert origin["until"] is None
        answer = await share(client, "Bill")
        assert (answer["result"]["calls"], answer["result"]["left"]) == (0, 0)
        card, sounds = await packed(hass_client, answer)
        assert (card.engine, card.voice) == ("elevenlabs", "b1")
        assert (card.model, card.calls) == ("eleven_v3", 0)
        assert (card.samples, sounds) == ({}, {})
    # One that ElevenLabs has no more, whatever Home Assistant still lists.
    voice = Voice(ELEVEN, "de", "b1")
    await books(hass).async_note(voice, None, Refusal.GONE)
    assert (await origin_of(client, "Bill"))["private"] is True
    assert (await share(client, "Bill"))["success"] is False
    await books(hass).async_note(voice, None, None)
    assert (await origin_of(client, "Bill"))["private"] is False
    # Home Assistant keeps the voices since 2026.11: before, HomeDarts has asked for them.
    runtime = eleven.entry.runtime_data
    hass.data[LISTS] = {ELEVEN: (runtime, runtime.voices)}
    del runtime.voices
    assert (await origin_of(client, "Bill"))["private"] is False
    # One that isn't in the account here, and one that any engine speaks as it likes.
    text = (packs / "Bill" / RECIPE).read_text("utf-8")
    kept = json.loads(text) | {"voice": "unknown", "language": "de"}
    (packs / "Bill" / MARK).unlink()
    (packs / "Bill" / RECIPE).write_text(json.dumps(kept), "utf-8")
    assert (await origin_of(client, "Bill"))["private"] is True
    (packs / "Bill" / RECIPE).write_text(json.dumps(kept | {"voice": None}), "utf-8")
    assert (await origin_of(client, "Bill"))["private"] is False


async def test_a_recipe_says_when_elevenlabs_no_longer_has_its_voice(
    hass,
    hass_ws_client,
    tmp_path,
    packs,
    aioclient_mock,
    eleven,  # noqa: F811
):
    """As far as that is known here: nobody asks ElevenLabs because somebody looks at a
    recipe."""
    client = await hass_ws_client(hass)
    recipe = replace(KIM, language="de", engine="elevenlabs", voice="b1")

    async def seen(card: Card = recipe) -> tuple:
        release(aioclient_mock, tmp_path, card)
        what = (await look(client))["result"]
        return what["goes_on"], what["gone"], what["until"]

    brian = eleven.entry.runtime_data.voices[0]
    brian.category = "professional"
    assert await seen() == (ELEVEN, False, None)
    brian.category = "premade"
    assert await seen() == (ELEVEN, False, "2026-12-31")
    # One that isn't in the account here may be there all the same, for whoever has it.
    other = replace(recipe, voice="z9")
    assert await seen(other) == (None, False, None)
    await books(hass).async_note(Voice(ELEVEN, "de", "z9"), None, Refusal.DENIED)
    assert await seen(other) == (None, False, None)
    await books(hass).async_note(Voice(ELEVEN, "de", "z9"), None, Refusal.GONE)
    assert await seen(other) == (None, True, None)
    # And another engine has nothing to do with it.
    assert await seen(replace(KIM, engine="google_translate", voice=None)) == (
        *(None, False, None),
    )
    assert eleven.asked == []


async def test_what_can_not_be_shared_says_why(
    hass, hass_ws_client, tmp_path, packs, aioclient_mock
):
    client = await hass_ws_client(hass)
    await install(client, release(aioclient_mock, tmp_path, _180="180"))
    answer = await share(client, LOADED)
    assert PAGE in answer["error"]["message"]
    recorded(packs / "old", "180.mp3")
    (packs / "old" / MARK).write_text("{}")
    assert "what has spoken old" in (await share(client, "old"))["error"]["message"]
    trained = {"platform": "wyoming", "language": "de-DE", "voice": "de_DE-kim-medium"}
    (packs / "old" / MARK).unlink()
    (packs / "old" / RECIPE).write_text(json.dumps(trained))
    answer = await share(client, "old")
    assert "isn't one that everybody has" in answer["error"]["message"]
    assert (await share(client, "../old"))["success"] is False
    (packs / "own").mkdir()
    (packs / "own" / "180.mp3").write_bytes(mp3("180"))
    answer = await share(client, "own", author="\u202eKim", licence="CC0-1.0")
    assert "characters that nobody can see" in answer["error"]["message"]
    with patch.dict(shared_voices.write_package.__globals__, {"MAX_ZIP": 10}):
        answer = await share(client, "own", licence="CC0-1.0")
    assert "at most 100 MB" in answer["error"]["message"]
    full = OSError(errno.ENOSPC, "No space left on device")
    with patch.object(shared_voices, "write_package", side_effect=full):
        answer = await share(client, "own", licence="CC0-1.0")
    assert "The disk of Home Assistant is full" in answer["error"]["message"]
    hass.config.allowlist_external_dirs = set()
    answer = await share(client, "own", licence="CC0-1.0")
    assert answer["success"] is False


async def test_without_a_media_folder_there_is_nothing_to_load(hass, hass_ws_client):
    hass.config.media_dirs = {}
    client = await hass_ws_client(hass)
    assert (await ask(client, "voice_pack", pack="kim"))["error"]["code"] == "not_found"
    assert (await ask(client, "voice_pack", pack="../"))["error"]["code"] == "not_found"
    assert voice_recorder.recording_state(hass) is None
