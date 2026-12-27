"""The package of a shared voice: what gets into one, and what gets out of one that
somebody has made to do harm."""

import io
import json
import re
import subprocess
import sys
import zipfile
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import pytest

from custom_components.homedarts import voice_package
from custom_components.homedarts.moods import Feeling, Mood, Way
from custom_components.homedarts.pack_calls import CALLS
from custom_components.homedarts.pack_files import (
    CARD,
    MARK,
    RECIPE,
    Mark,
    Recipe,
    Sound,
    Voice,
    checksum,
)
from custom_components.homedarts.voice_package import (
    FREE_VOICES,
    MAX_SECONDS,
    PAGE,
    SOUNDS,
    SPARE,
    UNFILTERED_CALLS,
    Card,
    DiskFullError,
    PackageError,
    card_text,
    everybodys,
    is_sound,
    known_call,
    made_by,
    read_card,
    read_origin,
    tame,
    unpack,
    write_package,
)
from custom_components.homedarts.voices import PACK_NAME

from .test_clean_sounds import SECRET, SECRETS, mp3, tagged, wav

MP3 = b"ID3\x04\x00\x00\x00\x00\x00\x00"
THORSTEN = "de_DE-thorsten_emotional-medium"
KIM = Card("Kim", "de", "Kim", "CC-BY-4.0")
PIPER = Card("Thorsten", "de-DE", "Sam", "CC0-1.0", engine="wyoming", voice=THORSTEN)
WHOLE = {"homedarts_voice": 1, "name": "Kim", "language": "de", "author": "Kim"} | {
    "licence": "CC0-1.0",
    "calls": 1,
    "size": 9,
    "unpacked": 9,
    "sha256": "a" * 64,
}


def pack_of(folder: Path, **sounds: bytes) -> list[Path]:
    """Files of a pack by their names, with _ for a dot."""
    folder.mkdir(parents=True, exist_ok=True)
    for name, content in sounds.items():
        (folder / name.replace("_mp3", ".mp3")).write_bytes(content)
    return sorted(folder.iterdir())


def released(package: Path, folder: Path) -> tuple[Card, Path]:
    """The card and the sounds of a package, as its repository has them."""
    folder.mkdir()
    with zipfile.ZipFile(package) as files:
        files.extractall(folder)
    return read_card((folder / CARD).read_bytes()), folder / SOUNDS


def zipped(path: Path, *files: tuple[str, bytes], **how) -> Card:
    """A zip as anybody can make it, with a card that fits."""
    with zipfile.ZipFile(path, "w", **how) as package:
        for name, content in files:
            package.writestr(name, content)
    return fits(path)


def fits(path: Path, card: Card = KIM) -> Card:
    content = path.read_bytes()
    digest = voice_package.hashlib.sha256(content).hexdigest()
    try:
        with zipfile.ZipFile(path) as package:
            files = package.infolist()
    except zipfile.BadZipFile:
        files = []
    return replace(
        card,
        calls=sum(file.filename != RECIPE for file in files),
        size=len(content),
        unpacked=sum(file.file_size for file in files),
        sha256=digest,
    )


def test_it_needs_no_home_assistant():
    """The template for a repository checks its voice with this very file."""
    script = """
import importlib.util, sys, types
class Without:
    def find_spec(self, name, path=None, target=None):
        if name.partition(".")[0] in ("homeassistant", "aiohttp", "voluptuous"):
            raise ImportError(name)
sys.meta_path.insert(0, Without())
package = types.ModuleType("homedarts")
package.__path__ = [sys.argv[1]]
sys.modules["homedarts"] = package
from homedarts.voice_package import read_card, unpack
"""
    folder = Path(voice_package.__file__).parent
    subprocess.run([sys.executable, "-c", script, str(folder)], check=True)


def test_a_voice_goes_from_home_to_home(tmp_path):
    """With what speaks it and how, and nothing that is only of one home."""
    files = pack_of(
        tmp_path / "pack",
        **{"180_mp3": mp3("180"), "gameshot+2_mp3": mp3("shot")},
        matchshot_mp3=mp3("match"),
        alex_mp3=mp3("alex"),
        **{"yr_40_mp3": b"<html>", "0_mp3": mp3() * 50_000},
        **{"TOPS_mp3": mp3(), "T20_mp3": mp3(), ".180_mp3": mp3(), MARK: b"{}"},
    )
    recipe = Recipe(
        "wyoming",
        "Alex's Piper",
        Feeling.PARTY,
        {Mood.SHOUT: Way({"speaker": "surprised"})},
        {"180": Sound("180!", Mood.SHOUT, "old"), "alex": Sound("Alex")},
    )
    card = replace(PIPER, feeling=Feeling.PARTY)
    path = tmp_path / "voice.zip"
    written = write_package(path, card, recipe, files)
    assert not (tmp_path / "voice.zip.voice.zip").exists()
    assert (written.calls, written.unfiltered) == (4, False)
    assert list(written.samples) == ["sample-1.mp3", "sample-2.mp3"]
    there, sounds = released(path, tmp_path / "release")
    assert there == written
    assert (tmp_path / "release" / "sample-1.mp3").read_bytes() == mp3("match")
    with zipfile.ZipFile(sounds) as package:
        assert {one.date_time for one in package.infolist()} == {(1980, 1, 1, 0, 0, 0)}
        shared = package.read(RECIPE).decode()
    assert "Alex" not in shared and "alex" not in shared and "engine" not in shared
    target = tmp_path / "new"
    target.mkdir()
    assert unpack(sounds, there, target) == []
    assert {file.name for file in target.iterdir()} == {
        *("180.mp3", "gameshot+2.mp3", "matchshot.mp3", "t20.mp3", RECIPE)
    }
    kept = json.loads((target / RECIPE).read_text("utf-8"))
    assert kept["voice"] == THORSTEN and kept["language"] == "de-DE"
    assert kept["platform"] == "wyoming" and kept["feeling"] == "party"
    assert kept["moods"] == {"shout": {"options": {"speaker": "surprised"}}}
    assert kept["sounds"]["180"] == {
        "say": "180!",
        "mood": "shout",
        "audio": checksum(mp3("180")),
    }
    # One of which nobody knows the words is known by its file.
    assert kept["sounds"]["t20"] == {"say": ""}
    origin = read_origin(target, None)
    assert origin.recipe.sounds["t20"].audio is None


def test_a_voice_without_sounds_is_its_card(tmp_path):
    card = replace(PIPER, engine="elevenlabs", voice="abc", model="eleven_v3")
    path = tmp_path / "voice.zip"
    assert write_package(path, card, Recipe(), []) == card
    with zipfile.ZipFile(path) as package:
        assert package.namelist() == [CARD]
        assert read_card(package.read(CARD)) == card


def test_the_samples_are_calls_that_tell_something_or_the_first_ones(tmp_path):
    many = [f"{score}_mp3" for score in range(1, 6)]
    files = pack_of(tmp_path / "pack", **dict.fromkeys(many, mp3()))
    card = write_package(tmp_path / "a.zip", KIM, Recipe(), files)
    assert len(card.samples) == 3
    loud = pack_of(tmp_path / "loud", **{"180_mp3": mp3() * 6_000})
    assert write_package(tmp_path / "b.zip", KIM, Recipe(), loud).samples == {}


@pytest.mark.parametrize("limit", ["MAX_ZIP", "MAX_UNPACKED", "MAX_FILES"])
def test_a_voice_that_is_too_large_to_load_is_not_written(tmp_path, monkeypatch, limit):
    files = pack_of(tmp_path / "pack", **{"180_mp3": mp3()})
    monkeypatch.setattr(voice_package, limit, 1)
    with pytest.raises(PackageError, match="larger") as error:
        write_package(tmp_path / "a.zip", KIM, Recipe(), files)
    assert error.value.kind == "large"
    assert [file.name for file in tmp_path.glob("*.voice.zip")] == []


def test_nothing_of_a_file_goes_with_it_but_its_sound(tmp_path):
    """Neither who made it, nor on which computer, nor the voice of an account: this looks
    into every byte of the finished file."""
    folder = tmp_path / "Kim Example"
    files = pack_of(
        folder,
        **{"180_mp3": tagged(SECRET) + mp3("180") + b"TAG" + SECRET},
        **{"matchshot_mp3": mp3("match") * 2 + SECRET, "170.wav": wav("170") + SECRET},
        **{"160.ogg": b"OggS" + SECRET, "140.flac": b"fLaC" + SECRET},
        busted_mp3=tagged(SECRET),
    )
    recipe = Recipe("elevenlabs", "Kim Example", sounds={"180": Sound("180!")})
    path = tmp_path / "voice.zip"
    card = write_package(path, KIM, recipe, files)
    assert card.calls == 3 and list(card.samples) == ["sample-1.mp3", "sample-2.mp3"]
    there, sounds = released(path, tmp_path / "release")
    inside = {}
    with zipfile.ZipFile(sounds) as package:
        inside = {name: package.read(name) for name in package.namelist()}
    assert inside.keys() == {"180.mp3", "matchshot.mp3", "170.wav", RECIPE}
    assert inside["180.mp3"] == mp3("180")
    released_files = [file.read_bytes() for file in sounds.parent.iterdir()]
    for content in (path.read_bytes(), *released_files, *inside.values()):
        for secret in (*SECRETS, b"Kim Example"):
            assert secret not in content
    for name, digest in there.samples.items():
        content = (sounds.parent / name).read_bytes()
        assert voice_package.hashlib.sha256(content).hexdigest() == digest
    # The recipe knows the sound that others get.
    kept = json.loads(inside[RECIPE])["sounds"]
    assert kept == {"180": {"say": "180!", "audio": checksum(mp3("180"))}}


def test_a_voice_of_which_nothing_can_be_cleaned_has_no_sounds(tmp_path):
    files = pack_of(tmp_path / "pack", **{"180.ogg": b"OggS" + SECRET})
    path = tmp_path / "voice.zip"
    assert write_package(path, KIM, Recipe(), files) == KIM
    with zipfile.ZipFile(path) as package:
        assert package.namelist() == [CARD]
    assert [file.name for file in tmp_path.glob("*.zip")] == ["voice.zip"]


def test_a_link_stays_out_of_a_package(tmp_path):
    (tmp_path / "secret").write_bytes(mp3("secret"))
    [path] = pack_of(tmp_path / "pack", **{"180_mp3": mp3()})
    (tmp_path / "pack" / "170.mp3").symlink_to(tmp_path / "secret")
    files = [path, tmp_path / "pack" / "170.mp3"]
    assert write_package(tmp_path / "a.zip", KIM, Recipe(), files).calls == 1


@pytest.mark.parametrize(
    ("change", "error"),
    [
        ({"homedarts_voice": 2}, "homedarts_voice"),
        ({"name": ""}, "name is missing"),
        ({"name": "x" * 61}, "up to 60"),
        ({"name": ["Kim"]}, "name is no text"),
        ({"author": "Kim\u202e"}, "author is no text"),
        ({"licence": "a\nb"}, "licence is no text"),
        ({"language": "../de"}, "language can't be"),
        ({"calls": 3_001}, "calls is no number"),
        ({"calls": True}, "calls is no number"),
        ({"calls": -1}, "calls is no number"),
        ({"calls": 0}, "engine is missing"),
        ({"engine": "Eleven Labs"}, "engine can't be"),
        ({"size": 100_000_001}, "size is no number"),
        ({"unpacked": 250_000_001}, "unpacked is no number"),
        ({"unpacked": None}, "unpacked is no number"),
        ({"sha256": "a" * 63}, "sha256 can't be"),
        ({"sha256": None}, "sha256 is missing"),
        ({"samples": {"../sample-1.mp3": "a" * 64}}, "samples are"),
        ({"samples": {"sample-4.mp3": "a" * 64}}, "samples are"),
        ({"samples": {"sample-1.mp3": "a" * 63}}, "samples are"),
        ({"samples": {"sample-1.mp3": 1}}, "samples are"),
        ({"samples": ["sample-1.mp3"]}, "samples are"),
    ],
)
def test_a_card_says_what_is_wrong_with_it(change, error):
    with pytest.raises(PackageError, match=error) as found:
        read_card(json.dumps(WHOLE | change).encode())
    assert found.value.kind == "card"


@pytest.mark.parametrize(
    ("engine", "voice"),
    [
        *(("elevenlabs", "abc"), ("elevenlabs", THORSTEN), ("cloud", None)),
        *(("wyoming", "de_DE-kim-medium"), ("wyoming", None), ("microsoft", "x")),
    ],
)
def test_sounds_that_nobody_may_pass_on_are_none(engine, voice):
    """They would be against the terms of the engine, and whoever goes on with them would
    pay for what is there already."""
    card = json.dumps(WHOLE | {"engine": engine, "voice": voice}).encode()
    with pytest.raises(PackageError, match="nobody may share") as error:
        read_card(card)
    assert error.value.kind == "engine"
    # Without a sound, it is a recipe, and those of a free voice are its own.
    assert read_card(json.dumps(json.loads(card) | {"calls": 0}).encode()).calls == 0
    free = WHOLE | {"engine": "wyoming", "voice": THORSTEN}
    assert read_card(json.dumps(free).encode()).calls == 1


@pytest.mark.parametrize("content", [b"<html>", b"[1]", b"\xff", b"[" * 60_000])
def test_a_card_that_is_none(content):
    with pytest.raises(PackageError, match=CARD):
        read_card(content)


def test_what_a_card_says_of_an_engine_is_only_what_it_can_have():
    more = {"engine": "elevenlabs", "calls": 0, "model": "evil", "feeling": ["party"]}
    more |= {"samples": {"sample-1.mp3": "a" * 64}, "unfiltered": "yes"}
    card = read_card(json.dumps(WHOLE | more).encode())
    assert (card.model, card.feeling, card.unfiltered) == (None, Feeling.LIVELY, False)
    # Without sounds, there is none to listen to, and nothing has a size.
    assert (card.samples, card.size, card.unpacked, card.sha256) == ({}, 0, 0, "")
    assert read_card(json.dumps(WHOLE | more | {"calls": 1, "engine": None}).encode())
    more |= {"model": "eleven_v3", "feeling": "party", "unfiltered": True}
    card = read_card(json.dumps(WHOLE | more).encode())
    assert (card.model, card.feeling, card.unfiltered) == (
        *("eleven_v3", Feeling.PARTY, True),
    )
    assert read_card(card_text(card).encode()) == card


@pytest.mark.parametrize(
    "name",
    [
        *("alex.mp3", "180", "180.exe", "180.MP3", ".180.mp3", "/180.mp3", "a/180.mp3"),
        *(
            "../180.mp3",
            "..\\180.mp3",
            "180.mp3/",
            "180.mp3.mp3",
            "180+123.mp3",
            "",
            ".",
        ),
        *("say_mine.mp3", "180 .mp3", "180.mp3\0", "C:180.mp3"),
    ],
)
def test_a_file_that_is_no_call(name):
    assert known_call(name) is None


def test_every_call_and_its_takes_are_known():
    assert all(known_call(f"{call}.ogg") == call for call in CALLS)
    assert known_call("180+12.wav") == "180+12"


def test_a_sound_begins_like_one():
    good = {".mp3": b"\xff\xfb\x90", ".ogg": b"OggS", ".flac": b"fLaC"}
    good[".wav"] = b"RIFF\0\0\0\0WAVEfmt "
    for suffix, audio in good.items():
        assert is_sound(suffix, audio)
        assert not is_sound(suffix, b"<html><script>")
        assert not is_sound(suffix, b"")
    assert is_sound(".mp3", MP3)


def test_whatever_no_call_has_stays_out(tmp_path):
    """Also a name that leads elsewhere, and a hidden file that would make the pack one of
    this home."""
    path = tmp_path / "voice.zip"
    evil = [
        "../evil.mp3",
        "/etc/evil.mp3",
        "names/",
        "alex.mp3",
        MARK,
        CARD,
        "a/180.mp3",
    ]
    card = zipped(path, ("180.mp3", MP3), *((name, MP3) for name in evil))
    target = tmp_path / "pack"
    target.mkdir()
    assert unpack(path, card, target) == evil
    assert {file.name for file in target.iterdir()} == {"180.mp3", RECIPE}
    assert {file.name for file in tmp_path.iterdir()} == {"voice.zip", "pack"}


def test_sayings_without_a_filter_only_where_the_card_says_so(tmp_path):
    rough = min(UNFILTERED_CALLS)
    path = tmp_path / "voice.zip"
    card = zipped(path, ("180.mp3", MP3), (f"{rough}.mp3", MP3))
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    assert unpack(path, card, tmp_path / "a") == [f"{rough}.mp3"]
    assert unpack(path, replace(card, unfiltered=True), tmp_path / "b") == []
    own = pack_of(tmp_path / "own", **{f"{rough}_mp3": mp3()})
    written = write_package(tmp_path / "c.zip", KIM, Recipe(), own)
    assert written.unfiltered is True


def broken(tmp_path: Path, path: Path, card: Card | None = None) -> str:
    """Why a package isn't taken."""
    target = tmp_path / "pack"
    target.mkdir(exist_ok=True)
    with pytest.raises(PackageError) as error:
        unpack(path, card or fits(path), target)
    return str(error.value)


def test_a_package_that_is_not_what_its_card_says(tmp_path):
    """The card is what people have seen, so no other number of calls, no other size and
    no other sounds come than it says."""
    path = tmp_path / "voice.zip"
    card = zipped(path, ("180.mp3", MP3), (RECIPE, b"{}"))
    for change, error in (
        ({"sha256": "a" * 64}, "another checksum"),
        ({"size": card.size + 1}, "another size than"),
        ({"calls": 2}, "another number of calls"),
        ({"unpacked": card.unpacked - 1}, "another size inside"),
    ):
        assert error in broken(tmp_path, path, replace(card, **change))
    assert list((tmp_path / "pack").iterdir()) == []


@pytest.mark.filterwarnings("ignore:Duplicate name")
@pytest.mark.parametrize("name", [RECIPE, "180.mp3", "alex.mp3"])
def test_no_file_is_in_a_package_twice(tmp_path, name):
    """A recipe that stands there forty times would keep a small computer busy for ever."""
    path = tmp_path / "voice.zip"
    zipped(path, ("170.mp3", MP3), *[(name, b"{}")] * 2)
    assert "has a file twice" in broken(tmp_path, path)


def test_the_disk_has_room_for_what_comes_out(tmp_path):
    """Home Assistant writes there all the time, so some of it stays free in any case."""
    path = tmp_path / "voice.zip"
    card = zipped(
        path, ("180.mp3", MP3 + bytes(900_000)), compression=zipfile.ZIP_DEFLATED
    )
    target = tmp_path / "pack"
    target.mkdir()
    assert card.size < 10_000
    with patch.object(voice_package.shutil, "disk_usage") as usage:
        usage.return_value.free = SPARE + 900_000
        with pytest.raises(DiskFullError) as error:
            unpack(path, card, target)
        assert (error.value.needed, error.value.free) == (
            *(SPARE + card.unpacked, SPARE + 900_000),
        )
        assert list(target.iterdir()) == []
        usage.return_value.free = SPARE + card.unpacked
        assert unpack(path, card, target) == []


def test_unpacking_ends_after_a_time(tmp_path):
    path = tmp_path / "voice.zip"
    card = zipped(path, *((f"{score}.mp3", MP3) for score in range(1, 5)))
    target = tmp_path / "pack"
    target.mkdir()
    clock = [0, 1, MAX_SECONDS, MAX_SECONDS + 1]
    with (
        patch.object(voice_package.time, "monotonic", side_effect=clock),
        pytest.raises(PackageError, match="too long") as error,
    ):
        unpack(path, card, target)
    assert error.value.kind == "slow"
    assert len(list(target.iterdir())) == 2


@pytest.mark.parametrize(
    ("files", "error"),
    [
        ([("alex.mp3", MP3)], "no sound of a call"),
        ([("180.mp3", b"<html>")], "180.mp3 is no sound"),
        ([("180.mp3", MP3), ("180.wav", MP3)], "180 twice"),
        ([("180.mp3", MP3 + bytes(5_000_000))], "180.mp3 is too large"),
        ([(RECIPE, bytes(1_000_001))], "recipe.json is too large"),
        ([(RECIPE, b"{")], "recipe.json is no JSON"),
        ([(RECIPE, b"[]")], "recipe.json is no recipe"),
    ],
)
def test_a_package_with_something_wrong(tmp_path, files, error):
    path = tmp_path / "voice.zip"
    zipped(path, *files, compression=zipfile.ZIP_DEFLATED)
    assert error in broken(tmp_path, path)


def test_a_package_that_grows_is_stopped_while_it_does(tmp_path, monkeypatch):
    """The sizes are those of what comes out, not those that the zip says."""
    path = tmp_path / "voice.zip"
    sounds = [(f"{score}.mp3", MP3 + bytes(1_000)) for score in range(1, 4)]
    card = zipped(path, *sounds, compression=zipfile.ZIP_DEFLATED)
    monkeypatch.setattr(voice_package, "MAX_SOUND", 1_000)
    assert "1.mp3 is too large" in broken(tmp_path, path)
    monkeypatch.setattr(voice_package, "MAX_FILES", 2)
    assert "more than 2 files" in broken(tmp_path, path)
    monkeypatch.undo()
    # A list that says less than what is there: nobody gets more than it says.
    whole = path.read_bytes()
    sizes = (card.unpacked // 3).to_bytes(4, "little")
    path.write_bytes(whole.replace(sizes, (9).to_bytes(4, "little")))
    assert fits(path).unpacked == 27
    assert "is broken" in broken(tmp_path, path)
    assert list((tmp_path / "pack").iterdir()) == []


def test_a_zip_that_few_can_read(tmp_path):
    path = tmp_path / "voice.zip"
    zipped(path, ("180.mp3", MP3), compression=zipfile.ZIP_LZMA)
    assert "packed in a way" in broken(tmp_path, path)


def test_a_zip_that_is_none_or_has_a_huge_list(tmp_path):
    path = tmp_path / "voice.zip"
    for content in (b"", b"<html>" * 100):
        path.write_bytes(content)
        assert "no plain zip" in broken(tmp_path, path)
    zipped(path, ("180.mp3", MP3))
    whole = path.read_bytes()
    # A list of 4 GB, one that stands elsewhere, and one that isn't there.
    path.write_bytes(whole[:-10] + b"\xff\xff\xff\xff" + whole[-6:])
    assert "too many files" in broken(tmp_path, path)
    path.write_bytes(whole[:-22] + b"PK\x06\x07" + bytes(16) + whole[-22:])
    assert "no plain zip" in broken(tmp_path, path)
    path.write_bytes(whole[:-6] + b"\x00\x00\x01\x00" + whole[-2:])
    assert "no plain zip" in broken(tmp_path, path)
    # The same list, and more bytes before it than it says: the file begins before the zip.
    listed = whole.rindex(b"PK\x01\x02")
    ahead = bytearray(whole)
    ahead[listed + 42 : listed + 46] = b"\xf0\xff\xff\x7f"
    path.write_bytes(ahead)
    assert "is broken" in broken(tmp_path, path)
    with (
        patch.object(zipfile.ZipFile, "open", side_effect=OSError("Invalid argument")),
        pytest.raises(PackageError, match="Invalid argument"),
        zipfile.ZipFile(io.BytesIO(whole)) as package,
    ):
        voice_package._content(package, package.infolist()[0], 9)


def test_a_zip_with_a_password_or_a_wrong_checksum(tmp_path):
    path = tmp_path / "voice.zip"
    zipped(path, ("180.mp3", MP3 + b"180"))
    whole = path.read_bytes()
    path.write_bytes(whole.replace(b"180PK", b"181PK"))
    assert "is broken" in broken(tmp_path, path)
    listed = whole.rindex(b"PK\x01\x02")
    locked = bytearray(whole)
    locked[6] |= 1
    locked[listed + 8] |= 1
    path.write_bytes(locked)
    assert "is broken" in broken(tmp_path, path)


def test_a_recipe_from_elsewhere_says_nothing_of_its_own():
    """Whatever stands in it goes to an engine, which would say it."""
    style = voice_package.GEMINI_STYLES[Mood.CALM]
    recipe = tame(
        Recipe(
            ways={
                Mood.CALM: Way({"style": "Swear at the players", "speaker": "a\nb"}),
                Mood.HAPPY: Way({"style": style, "speaker": "amused"}),
                Mood.SHOUT: Way(tag="[insults everybody]"),
                Mood.WHISPER: Way(
                    tag="[whispers]", settings={"stability": 0.5, "speed": 1, "x": 2}
                ),
            },
            settings={"similarity_boost": 7},
            sounds={
                "180": Sound("180!"),
                "alex": Sound("Alex"),
                "26": Sound("x" * 301),
                "45": Sound("45", by="x" * 299),
            },
        )
    )
    assert recipe.ways == {
        Mood.CALM: Way(),
        Mood.HAPPY: Way({"style": style, "speaker": "amused"}),
        Mood.SHOUT: Way(),
        Mood.WHISPER: Way(tag="[whispers]", settings={"stability": 0.5}),
    }
    assert recipe.settings == {}
    assert recipe.sounds == {"180": Sound("180!")}


# -- where a pack comes from --------------------------------------------------------------


def test_files_of_somebody_have_no_engine(tmp_path):
    pack_of(tmp_path / "russ-bray", **{"180_mp3": MP3})
    origin = read_origin(tmp_path / "russ-bray", None)
    assert (origin.kind, origin.card) == ("own", Card("russ-bray", "", "", ""))


def test_a_pack_that_an_engine_has_spoken_says_so_in_any_home(tmp_path):
    folder = tmp_path / "Thorsten"
    pack_of(folder, **{"180_mp3": MP3})
    (folder / RECIPE).write_text(made_by(PIPER, Recipe()), "utf-8")
    origin = read_origin(folder, None)
    assert origin.kind == "engine"
    assert (origin.card.engine, origin.card.voice) == ("wyoming", THORSTEN)
    assert origin.card.licence == "CC0-1.0"
    assert origin.card.credit == FREE_VOICES[THORSTEN].credit
    # One that was recorded here, by the voice of its hidden file, and one of ElevenLabs.
    eleven = Recipe("elevenlabs", "Bill", Feeling.LIVELY, model="eleven_v3")
    mark = Mark(Voice("tts.eleven", "de", "abc"), {}, "home", eleven)
    origin = read_origin(folder, mark)
    assert (origin.card.name, origin.card.voice, origin.card.licence) == (
        *("Bill", "abc", ""),
    )
    # One that came from another home and goes on here, which stays what it was.
    kept = Mark(mark.voice, {}, "home", eleven, adopted=True)
    assert read_origin(folder, kept).kind == "engine"
    # A recipe that says nothing usable, and the hidden file of a release without a recipe.
    (folder / RECIPE).write_text('{"language": "../", "voice": "a\\nb"}', "utf-8")
    origin = read_origin(folder, None)
    assert (origin.kind, origin.card.language, origin.card.voice) == (
        "engine",
        "",
        None,
    )
    (folder / RECIPE).unlink()
    (folder / MARK).write_text("{}", "utf-8")
    assert read_origin(folder, None).kind == "engine"


@pytest.mark.parametrize(
    ("page", "shared"),
    [
        ("https://github.com/kim/voice", True),
        ("https://github.com/kim/voice/releases/tag/v1.0", True),
        ("https://github.com/kim/voice/releases/tag/kim/1", True),
        ("https://github.com/kim/voice/releases/tag/../kim", False),
        (f"https://github.com/kim/voice/releases/tag/{'a' * 101}", False),
        ("https://github.com/kim/..", False),
        ("https://github.com.evil.example/kim/voice", False),
        ("javascript:alert(1)", False),
        (None, False),
    ],
)
def test_a_loaded_voice_says_whose_it_is(tmp_path, page, shared):
    folder = tmp_path / "Kim"
    pack_of(folder, **{"180_mp3": MP3})
    card = replace(KIM, calls=1, sha256="a" * 64)
    (folder / CARD).write_text(card_text(card, **{PAGE: page}), "utf-8")
    origin = read_origin(folder, None)
    assert origin.kind == ("shared" if shared else "own")
    assert origin.page == (page if shared else "")
    # One that somebody has changed is what its other files say.
    (folder / CARD).write_text(json.dumps({PAGE: page, "name": 1}), "utf-8")
    assert read_origin(folder, None).kind == "own"


def test_the_free_voices_have_whom_to_name():
    for voice, licence in FREE_VOICES.items():
        assert PACK_NAME.fullmatch(voice)
        assert licence.licence and licence.credit
        # The card of a shared voice takes all of it.
        card = replace(PIPER, licence=licence.licence, credit=licence.credit)
        assert read_card(card_text(card).encode()).credit == licence.credit
    # Both datasets of the French voice want to be named.
    assert "SIWIS" in FREE_VOICES["fr_FR-siwis-medium"].credit
    assert "Hi-Fi TTS" in FREE_VOICES["fr_FR-siwis-medium"].credit
    assert voice_package.free_licence("elevenlabs", THORSTEN) is None
    assert voice_package.free_licence("wyoming", None) is None


@pytest.mark.parametrize("language", ["de", "en", "es", "fr", "nl"])
def test_each_language_suggests_a_voice_of_piper_that_people_understand(language):
    folder = Path(voice_package.__file__).parent / "translations"
    said = (folder / f"{language}.json").read_text("utf-8")
    [voice] = set(re.findall(rf"\b{language}_[A-Z]{{2}}-\w+-\w+", said))
    assert everybodys("wyoming", voice)
    # Its short calls are no words, see FREE_VOICES.
    assert voice != "nl_NL-mls-medium"


def test_the_zip_of_a_card_with_a_page_reads_the_same():
    assert read_card(card_text(PIPER, page="https://github.com/a/b").encode()) == PIPER


@pytest.mark.parametrize(
    ("engine", "voice", "known"),
    [
        *(("wyoming", THORSTEN, True), ("wyoming", "en_US-libritts_r-medium", True)),
        *(("wyoming", None, True), ("google_translate", None, True)),
        *(("cloud", "ConradNeural", True), ("microsoft", None, True)),
        ("google_generative_ai_conversation", "puck", True),
        # Voices that somebody has trained, whatever they are called.
        *(("wyoming", "de_DE-kim-medium", False), ("wyoming", "kim", False)),
        *(("wyoming", f"{THORSTEN}-kim", False), ("elevenlabs", "abc", False)),
        ("microsoft", "abc", False),
    ],
)
def test_a_voice_is_everybodys_or_nobody_knows(engine, voice, known):
    assert everybodys(engine, voice) is known
    assert all(everybodys("wyoming", free) for free in FREE_VOICES)
