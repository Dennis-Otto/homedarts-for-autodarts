"""The files of a voice pack: its sounds, and what a recorded pack keeps beside them.

A pack that HomeDarts recorded has two files besides its sounds. `recipe.json` says how it
was made: the engine, the voice with its model and settings, how each mood was asked for,
and the words and the mood of every sound. Whoever has the same voice can go on with it
from there in exactly the same way, so it may be shared with the pack: it never holds a key
or the name of a player. The hidden file holds what stays at home: the home that recorded
the pack, and the files of the names. Both were one file up to 2.20.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path, PurePath
from typing import Any
from zlib import crc32

from .moods import Feeling, Mood, Way, Ways, read_numbers, read_ways
from .pack_calls import CALLS, Call

# The sounds a browser and a media player play; darts-caller reads mp3 and wav.
AUDIO_TYPES = {
    ".mp3": "audio/mpeg",
    ".wav": "audio/wav",
    ".ogg": "audio/ogg",
    ".flac": "audio/flac",
}
# The files of a pack that are looked at, so a wrong folder cannot keep Home
# Assistant busy; a pack of darts-caller with player names has a few thousand.
MAX_SOUNDS = 10_000
# A generated pack has this file, so the generator replaces only its own packs.
MARK = ".homedarts-voice-pack"
RECIPE = "recipe.json"
# A name of a player that is the name of its file, as in darts-caller's packs.
NAME_FILE = re.compile(r"\w[\w ,.'&-]{0,99}")
# Names that Windows keeps for its devices, on a share with the media folder as well.
DEVICE_FILE = re.compile(r"(?:con|nul|aux|prn|com\d|lpt\d)(?:\..*)?")


@dataclass(frozen=True)
class Voice:
    """The engine that speaks a pack, its language and, where it has several, its
    voice."""

    engine: str
    language: str
    voice: str | None = None


@dataclass(frozen=True)
class Sound:
    """What a sound says and in which mood it was asked for, None in a pack from before
    the moods."""

    say: str
    mood: Mood | None = None


@dataclass(frozen=True)
class Recipe:
    """How the sounds of a pack were made: the integration of the engine, what people call
    the voice, how much feeling it has, how each mood was asked for, each sound by the
    name of its file, and of an engine that has them, its model and the settings that hold
    for every mood. No sounds at all in a pack from before 2.20, which was given the words
    of the screen."""

    platform: str | None = None
    name: str | None = None
    feeling: Feeling | None = None
    ways: Ways = field(default_factory=dict)
    sounds: Mapping[str, Sound] | None = None
    model: str | None = None
    settings: Mapping[str, float] = field(default_factory=dict)

    def way(self, mood: Mood | None) -> Way:
        """How the engine is asked for a mood; for one that the voice lacks as for a calm
        call."""
        if mood is None:
            return Way()
        return self.ways.get(mood) or self.ways.get(Mood.CALM) or Way()

    def asks_like(self, other: Recipe) -> bool:
        """Whether another recipe asks the engine in the same way for the same mood."""
        return (self.model, self.settings, self.ways, self.feeling) == (
            other.model,
            other.settings,
            other.ways,
            other.feeling,
        )

    def lacks(
        self, calls: Iterable[Call], files: Iterable[str], new: Recipe | None = None
    ) -> list[Call]:
        """The calls of which the pack has no file, or one with other words or another
        mood than asked for now, or by a `new` recipe. A file that the recipe doesn't know
        stays as it is."""
        there = set(files)
        sounds = self.sounds or {}
        way = (new or self).way
        return [
            call
            for call in calls
            if call.file not in there
            or (
                (known := sounds.get(call.file)) is not None
                and (
                    known.say != call.text
                    or self.way(known.mood) != way(call.mood)
                    or (new is not None and new.model != self.model)
                )
            )
        ]

    def version(self, file: str) -> str:
        """What tells one recording of a sound from the next in its address: browsers keep
        the sound of an address for days."""
        sound = (self.sounds or {}).get(file)
        if sound is None:
            return ""
        way = json.dumps(self.way(sound.mood).kept(), sort_keys=True)
        return f"?{crc32(f'{sound.say} {way}'.encode()):x}"


@dataclass(frozen=True)
class Budget:
    """How many characters an engine that costs may say for a pack in a month, and what of
    them it has said in which month, such as 2026-12. A character may cost less than a
    whole one, by the model."""

    limit: int
    price: float = 1.0
    month: str = ""
    spent: float = 0.0

    def in_month(self, month: str) -> Budget:
        """The budget of a month, whole again with each new one."""
        return self if self.month == month else replace(self, month=month, spent=0.0)

    def pays(self, text: str) -> Budget | None:
        """What is left of it after a sentence, None where it doesn't reach."""
        spent = self.spent + len(text) * self.price
        return None if spent > self.limit else replace(self, spent=spent)


@dataclass(frozen=True)
class Mark:
    """What a recorded pack keeps: its voice, None in a file
    that lost it, the file of each name of a player by the key of its sound, None in
    a pack without names, such as one that the action recorded, the home that
    recorded it, None in a pack of an earlier release, its recipe, and what it may cost,
    None where nobody was asked."""

    voice: Voice | None
    names: dict[str, str] | None
    home: str | None
    recipe: Recipe = field(default_factory=Recipe)
    budget: Budget | None = None

    @property
    def speaks_names(self) -> bool:
        """Whether the pack gets the names of the players: somebody chose its engine
        for them."""
        return self.voice is not None and self.names is not None


def sound_key(name: str) -> str | None:
    """The key of a sound as darts-caller reads it from the file name: 180 of
    180.mp3, gameshot of Gameshot+2.wav; None for a file that is no sound, is
    hidden, or that Home Assistant does not serve."""
    path = PurePath(name)
    if (
        name.startswith(".")
        or path.suffix.lower() not in AUDIO_TYPES
        or "~" in name
        or ".." in name
    ):
        return None
    return path.stem.split("+", 1)[0].strip().lower() or None


def pack_sounds(folder: Path, home: str) -> dict[str, list[str]] | None:
    """Every sound of a pack by its key, as paths in the pack in the order of
    their names, also in folders of the pack; None when there is no such pack.
    Runs in the executor."""
    if not folder.is_dir():
        return None
    root = folder.resolve()
    mark = read_mark(root, home)
    # The names whose files are called otherwise, such as J. R. or AC/DC.
    named = {file: key for key, file in ((mark and mark.names) or {}).items()}
    sounds: dict[str, list[str]] = {}
    seen = 0
    for top, folders, files in os.walk(root):
        # Hidden folders stay out, and links to folders are not followed.
        folders[:] = sorted(name for name in folders if sound_folder(name))
        inside = (
            "" if top == str(root) else f"{Path(top).relative_to(root).as_posix()}/"
        )
        for name in sorted(files):
            key = sound_key(name)
            if key is None or _leads_out(os.path.join(top, name), root):
                continue
            sounds.setdefault(named.get(key, key), []).append(f"{inside}{name}")
            seen += 1
            if seen >= MAX_SOUNDS:
                return sounds
    return sounds


def recorded_files(sounds: Mapping[str, list[str]]) -> set[str]:
    """The names of the sounds in the pack itself, without their type: a recording puts
    none into a folder."""
    return {
        PurePath(file).stem
        for files in sounds.values()
        for file in files
        if "/" not in file
    }


def sound_folder(name: str) -> bool:
    """A folder of a pack whose files Home Assistant serves."""
    return not name.startswith(".") and "~" not in name


def _leads_out(path: str, root: Path) -> bool:
    """Whether a file of a pack is a link out of it, which does not count. Only a
    link is followed: the callers look for a sound with every call, and following
    each file of a pack with thousands of names takes longer than the call."""
    return os.path.islink(path) and not Path(path).resolve().is_relative_to(root)


# -- what a recorded pack keeps -----------------------------------------------------


def _saved(path: Path) -> dict[str, Any] | None:
    """A file with a JSON object, an empty one for anything else, None without the file."""
    try:
        saved = json.loads(path.read_text(encoding="utf-8"))
    except OSError:
        return None
    except ValueError:
        saved = None
    return saved if isinstance(saved, dict) else {}


def read_mark(pack: Path, home: str) -> Mark | None:
    """What a recorded pack keeps of its voice and its names, None for a pack that
    somebody copied there, also when HomeDarts recorded it in another home; runs in
    the executor."""
    saved = _saved(pack / MARK)
    if saved is None:
        return None
    names, made = saved.get("names"), saved.get("home")
    if made is not None and made != home:
        return None
    recipe = _saved(pack / RECIPE)
    return Mark(
        _read_voice(saved),
        # The files of names are removed with their players, so a name is never a file
        # elsewhere or a call.
        {
            key: file
            for key, file in names.items()
            if is_name_file(file) and file not in CALLS
        }
        if made is not None and isinstance(names, dict)
        else None,
        made,
        # Up to 2.20, the hidden file had the words of the sounds.
        Recipe(sounds=_read_sounds(saved.get("said")))
        if recipe is None
        else read_recipe(recipe),
        _read_budget(saved.get("budget")),
    )


def _read_budget(saved: object) -> Budget | None:
    if not isinstance(saved, dict) or not isinstance(limit := saved.get("limit"), int):
        return None
    price, spent, month = (saved.get(key) for key in ("price", "spent", "month"))
    return Budget(
        limit,
        price if isinstance(price, (int, float)) else 1.0,
        month if isinstance(month, str) else "",
        spent if isinstance(spent, (int, float)) else 0.0,
    )


def _read_voice(saved: dict[str, Any]) -> Voice | None:
    engine, language, voice = (
        saved.get(key) for key in ("engine", "language", "voice")
    )
    if not isinstance(engine, str) or not isinstance(language, str):
        return None
    return Voice(engine, language, voice if isinstance(voice, str) else None)


def _word(saved: object) -> str | None:
    return saved if isinstance(saved, str) else None


def read_recipe(saved: dict[str, Any]) -> Recipe:
    """A recipe from its file, without whatever of it can't be."""
    feeling = saved.get("feeling")
    return Recipe(
        _word(saved.get("platform")),
        _word(saved.get("name")),
        Feeling(str(feeling)) if feeling in Feeling else None,
        read_ways(saved.get("moods")),
        _read_sounds(saved.get("sounds")),
        _word(saved.get("model")),
        read_numbers(saved.get("settings")),
    )


def _read_sounds(saved: object) -> dict[str, Sound] | None:
    """The sounds of a recipe: their words, up to 2.20, or their words and their mood."""
    if not isinstance(saved, dict):
        return None
    found = {}
    for file, sound in saved.items():
        said = sound if isinstance(sound, dict) else {"say": sound}
        say, mood = said.get("say"), said.get("mood")
        if isinstance(say, str):
            found[file] = Sound(say, Mood(str(mood)) if mood in Mood else None)
    return found


def mark_text(mark: Mark) -> str:
    """The hidden file of a pack."""
    kept: dict[str, Any] = {**(asdict(mark.voice) if mark.voice else {})}
    kept["home"] = mark.home
    if mark.names is not None:
        kept["names"] = mark.names
    if mark.budget is not None:
        kept["budget"] = asdict(mark.budget)
    return json.dumps(kept, ensure_ascii=False)


def recipe_text(mark: Mark) -> str:
    """The recipe of a pack, for people to read as well."""
    recipe = mark.recipe
    sounds = recipe.sounds or {}
    kept = {
        "version": 1,
        "platform": recipe.platform,
        **(asdict(mark.voice) if mark.voice else {}),
        "name": recipe.name,
        "model": recipe.model,
        "settings": dict(recipe.settings),
        "feeling": recipe.feeling,
        "moods": {mood: way.kept() for mood, way in recipe.ways.items()},
        "sounds": {file: asdict(sound) for file, sound in sounds.items()},
    }
    return json.dumps(kept, ensure_ascii=False, indent=1)


# -- the names of the players -------------------------------------------------------


def is_name_file(name: object) -> bool:
    """Whether a sound of that name is a file of its own in a pack."""
    return (
        isinstance(name, str)
        and NAME_FILE.fullmatch(name) is not None
        and DEVICE_FILE.fullmatch(name) is None
        and sound_key(f"{name}.mp3") == name
    )


def name_files(players: Iterable[str], calls: Iterable[str]) -> dict[str, str]:
    """The file of each player's name by the key of its sound, which is the name in
    lower case. A name that can't be a file name gets one made from it, and one that
    is a call already, such as 20, needs none."""
    taken = set(calls)
    files = {}
    for name in players:
        key = name.strip().lower()
        if key not in taken:
            made = hashlib.sha256(key.encode()).hexdigest()[:12]
            files[key] = key if is_name_file(key) else f"player-{made}"
    return files


# -- writing ------------------------------------------------------------------------


def write(folder: Path, name: str, content: bytes) -> None:
    """A file of a pack that may be played meanwhile; runs in the executor."""
    unfinished = folder / f".{name}"
    unfinished.write_bytes(content)
    unfinished.replace(folder / name)


def keep_sound(folder: Path, file: str, suffix: str, audio: bytes) -> None:
    """A recorded sound in a pack, in place of an earlier one, which an engine may have
    spoken in another format; runs in the executor."""
    write(folder, f"{file}{suffix}", audio)
    for other in AUDIO_TYPES.keys() - {suffix}:
        (folder / f"{file}{other}").unlink(missing_ok=True)


def remember(folder: Path, mark: Mark, gone: Iterable[str] = ()) -> None:
    """Keep what a pack is made of, and remove the files of the names that are gone; runs
    in the executor."""
    for file in gone:
        for suffix in AUDIO_TYPES:
            (folder / f"{file}{suffix}").unlink(missing_ok=True)
    write(folder, MARK, mark_text(mark).encode())
    write(folder, RECIPE, recipe_text(mark).encode())


def plain_sounds(pack: Path) -> Iterator[Path]:
    """The files of a pack besides those that say how it was recorded."""
    return (path for path in pack.iterdir() if path.name not in (MARK, RECIPE))
