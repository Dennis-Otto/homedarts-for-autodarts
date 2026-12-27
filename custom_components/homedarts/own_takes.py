"""The files of what somebody has spoken themselves in a voice, see own_sounds.py. All of it
runs in the executor.

Whatever needs room on the disk comes first, into hidden files, and nothing of the pack
changes when that fails: a call of the engine only goes once the one that takes its place is
sure to be there, and the pack knows whose it is.

The name of a player who is gone goes into a hidden folder of the pack, with every take of
it, and comes back once there is a player of this name again: whoever takes away the only
board, or deletes a player by mistake, has not deleted what somebody has said.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass, replace
from pathlib import Path

from .pack_calls import CALLS
from .pack_files import (
    AWAY,
    BEFORE,
    Mark,
    files_of,
    name_files,
    own_files,
    put_aside,
    remember,
    takes_of,
    write,
)

# Where a take is until it has its place: a hidden file, which nobody plays.
WRITTEN = ".own"


@dataclass(frozen=True)
class Own:
    """What somebody has said for a call or a name: the file of it, each take as its type and
    what is in it, and whether it is the name of a player."""

    file: str
    takes: list[tuple[str, bytes]]
    name: bool = False


def _take(file: str, number: int) -> str:
    """The file of one take of a sound."""
    return file if number == 1 else f"{file}+{number}"


def _in_order(folder: Path, file: str) -> list[Path]:
    """Every take of a sound that is there, the first one first: a disk lists its files in
    any order."""
    return sorted(takes_of(folder, file), key=lambda path: (len(path.stem), path.stem))


def _read(folder: Path, file: str, name: bool) -> Own:
    """Every take of a sound that is there, the first one first."""
    paths = _in_order(folder, file)
    return Own(file, [(path.suffix, path.read_bytes()) for path in paths], name)


def _without(mark: Mark, key: str) -> Mark:
    """What a pack keeps once every take of a call or a name is gone from it."""
    named = mark.names or {}
    sounds = {
        file: sound
        for file, sound in (mark.recipe.sounds or {}).items()
        if file.split("+", 1)[0] != key
    }
    spoken = {
        file: sound for file, sound in mark.spoken.items() if file != named.get(key)
    }
    return replace(
        mark,
        recipe=replace(mark.recipe, sounds=sounds),
        names=mark.names and {one: file for one, file in named.items() if one != key},
        spoken=spoken,
        mine={one: file for one, file in mark.mine.items() if one != key},
        people=mark.people - {key},
    )


def _put_others_aside(folder: Path, mark: Mark, paths: Iterable[Path]) -> None:
    """Keep a copy of the takes that somebody has put there by hand."""
    known = {**(mark.recipe.sounds or {}), **mark.spoken}
    ours = known.keys() - own_files(folder, known, known)
    for path in paths:
        if path.stem not in ours:
            put_aside(folder, path)


def keep_own(
    folder: Path, mark: Mark, own: Mapping[str, Own], more: bool = False
) -> Mark:
    """Keep what somebody has said in a pack, by the key of each sound: in the place of
    every take that it has, or `more` beside those that somebody has said already."""
    after = mark
    written: list[tuple[Path, Path]] = []
    gone: set[Path] = set()
    try:
        for key, one in own.items():
            beside = more and key in mark.mine
            if not beside:
                paths = takes_of(folder, one.file)
                if key not in mark.mine:
                    _put_others_aside(folder, mark, paths)
                gone.update(paths)
                after = _without(after, key)
            number = 1
            for suffix, audio in one.takes:
                while beside and files_of(folder, _take(one.file, number)):
                    number += 1
                name = f"{WRITTEN}-{len(written)}{suffix}"
                write(folder, name, audio, lasting=True)
                place = folder / f"{_take(one.file, number)}{suffix}"
                written.append((folder / name, place))
                number += 1
            after = replace(
                after,
                mine={**after.mine, key: one.file},
                people=after.people | ({key} if one.name else set()),
            )
        remember(folder, after)
    except OSError:
        for path, _ in written:
            path.unlink(missing_ok=True)
        raise
    for path, place in written:
        path.replace(place)
    for path in gone - {place for _, place in written}:
        path.unlink()
    return after


def drop_own(folder: Path, mark: Mark, key: str) -> Mark:
    """Remove every take of what somebody has said, so that the engine says it again."""
    paths = takes_of(folder, mark.mine[key])
    after = _without(mark, key)
    remember(folder, after)
    for path in paths:
        path.unlink()
    return after


def _away(folder: Path) -> Path:
    return folder / BEFORE / AWAY


def has_away(folder: Path) -> bool:
    """Whether a pack may have names of players who are gone."""
    return _away(folder).is_dir()


def put_away(folder: Path, mark: Mark, keys: Collection[str]) -> Mark:
    """Put the names of players who are gone into the hidden folder of a pack. What the pack
    keeps of them is up to whoever asks for it."""
    away = _away(folder)
    for key in keys:
        file = mark.mine[key]
        for path in _in_order(folder, file):
            away.mkdir(parents=True, exist_ok=True)
            number = 1
            while files_of(away, _take(file, number)):
                number += 1
            path.replace(away / f"{_take(file, number)}{path.suffix}")
    left = {key: file for key, file in mark.mine.items() if key not in keys}
    return replace(mark, mine=left, people=mark.people - set(keys))


def names_away(folder: Path, players: Iterable[str]) -> set[str]:
    """Which of these players have said their name before they were gone, so that it comes
    back with them; the keys of their sounds."""
    if not has_away(folder):
        return set()
    away, names = _away(folder), name_files(players, CALLS)
    return {key for key, file in names.items() if takes_of(away, file)}


def bring_back_names(folder: Path, mark: Mark, players: Iterable[str]) -> Mark:
    """Bring back what somebody has said of players who are there again."""
    if not has_away(folder):
        return mark
    away = _away(folder)
    names = name_files(players, CALLS)
    own = {
        key: found
        for key, file in names.items()
        if not (key in mark.mine and takes_of(folder, file))
        and (found := _read(away, file, True)).takes
    }
    if not own:
        return mark
    mark = keep_own(folder, mark, own)
    for one in own.values():
        for path in takes_of(away, one.file):
            path.unlink()
    return mark


def rename_own(folder: Path, mark: Mark, old: str, new: str, stays: bool) -> Mark:
    """Let what somebody has said of a player go along when they are renamed, a copy of it
    where a player of the old name `stays`. It may have been put away by then."""
    before, key = old.strip().lower(), new.strip().lower()
    file = name_files([new], CALLS).get(key)
    if file is None or key == before or key in mark.mine:
        return mark
    here = before in mark.people
    [was] = name_files([old], ()).values()
    source = folder if here else _away(folder)
    own = _read(source, mark.mine[before] if here else was, True)
    if not own.takes:
        return mark
    mark = keep_own(folder, mark, {key: replace(own, file=file)})
    if here and not stays:
        return drop_own(folder, mark, before)
    if not here:
        for path in takes_of(source, was):
            path.unlink()
    return mark


def copy_own(folder: Path, mark: Mark, source: Path, theirs: Mark) -> Mark:
    """Copy what somebody has said into another voice, other than what they have said there
    already."""
    own = {
        key: found
        for key, file in theirs.mine.items()
        if key not in mark.mine
        and (found := _read(source, file, key in theirs.people)).takes
    }
    return keep_own(folder, mark, own) if own else mark
