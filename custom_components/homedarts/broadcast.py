"""The reports of the last evenings, see sports.py: each is written once, and stays as it was.

A report is there as soon as somebody opens it. The next one in the same language takes other
lines, and another match, a correction or somebody who wants nothing said about them makes
another one of the same evening. The last few stay for a month, for whoever wants to hear one
in the morning. They go with the profile of anybody in them, and when the host forgets the
evenings, and what somebody has had made of them (broadcast_sound.py) goes with them.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
from collections.abc import Callable, Collection, Iterable, Mapping
from dataclasses import asdict, dataclass, replace
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from homeassistant.util.hass_dict import HassKey

from .const import DOMAIN, LANGUAGES, PLAYER_DELETED, PLAYER_RENAMED
from .evening import key_of
from .export import ExportFolderError, export_folder
from .games_coordinator import AutodartsGamesCoordinator
from .highlights import media_folder
from .moments import parse_moment, stamp
from .moods import Mood
from .sayings import CHEEK
from .sports import Section, named, seed_of, written

BROADCASTS: HassKey[Broadcasts] = HassKey(f"{DOMAIN}_broadcasts")
STORAGE_KEY = f"{DOMAIN}.broadcasts"
# So many evenings of each board stay, and for so long.
LAST, KEPT = 5, timedelta(days=30)
# The lines of so many are not said again right away.
LATELY = 2
# Where their sounds are in the media folder, which only somebody with a login reads.
FOLDER = Path("homedarts", "broadcasts")
_SOUND = re.compile(r"[0-9a-f]{32}\.mp3(?:\.new)?")
_LOGGER = logging.getLogger(__name__)


# What somebody may do with the sound of a report: send it to anybody, send it as long as
# nobody earns money with it, or only save it, as the provider of the voice says the rest.
SHARE, PRIVATE, SAVE = "share", "private", "save"


@dataclass(frozen=True)
class Sound:
    """What somebody has had made of a report: its file, how many seconds it is, what it
    calls itself, and what the voices allowed on the day it was made."""

    file: str
    seconds: float
    title: str
    allows: str


@dataclass(frozen=True)
class Report:
    """The report of an evening: of which board, when that evening began, what it was made
    of, in which language and how cheeky, when it was written, whose names are in it,
    whether children were there, and what it sounds like once somebody wanted to hear it."""

    id: str
    board: str
    began: datetime
    of: str
    language: str
    level: str
    at: datetime
    names: tuple[str, ...]
    sections: tuple[Section, ...]
    children: bool = False
    sound: Sound | None = None

    def told(self) -> dict[str, Any]:
        """For a page."""
        return {
            "id": self.id,
            "began": stamp(self.began),
            "language": self.language,
            "names": [*self.names],
            "sections": [
                {"part": one.part, "mood": one.mood, "text": one.text}
                for one in self.sections
            ],
        }

    def stored(self) -> dict[str, Any]:
        return {
            **self.told(),
            "board": self.board,
            "of": self.of,
            "level": self.level,
            "at": stamp(self.at),
            "sections": [one.told() for one in self.sections],
            "children": self.children,
            "sound": self.sound and asdict(self.sound),
        }

    def is_one(self, other: Report) -> bool:
        """Whether it is the same one, whatever is known of it by now."""
        return (self.board, self.id) == (other.board, other.id)

    def names_one(self, name: str) -> bool:
        return key_of(name) in map(key_of, self.names)


def _restored(saved: object) -> Report | None:
    """A report as stored, None for one that can't be."""
    data = saved if isinstance(saved, Mapping) else {}
    began, at = parse_moment(data.get("began")), parse_moment(data.get("at"))
    try:
        sections = tuple(
            Section(
                *(str(one["part"]), Mood(one["mood"]), str(one["text"])),
                tuple(map(str, one["lines"])),
            )
            for one in data["sections"]
        )
        texts = {key: str(data[key]) for key in ("id", "board", "of")}
        names = tuple(map(str, data["names"]))
        heard = data.get("sound")
        sound = heard and Sound(
            *(str(heard["file"]), float(heard["seconds"])),
            *(str(heard["title"]), str(heard["allows"])),
        )
    except (KeyError, TypeError, ValueError):
        return None
    language, level = data.get("language"), data.get("level")
    if not (began and at) or language not in LANGUAGES or level not in CHEEK:
        return None
    return Report(
        **texts,
        began=began,
        at=at,
        language=language,
        level=level,
        names=names,
        sections=sections,
        # Where nobody knows, they were.
        children=data.get("children") is not False,
        sound=sound if sound and _SOUND.fullmatch(sound.file) else None,
    )


@callback
def broadcasts(hass: HomeAssistant) -> Broadcasts:
    """The reports of this home."""
    return hass.data.setdefault(BROADCASTS, Broadcasts(hass))


@callback
def async_setup_broadcasts(hass: HomeAssistant) -> None:
    """Whoever is deleted, or goes by another name, is in no report any more."""

    @callback
    def gone(name: str, _new_name: str = "") -> None:
        hass.async_create_task(broadcasts(hass).async_forget(name))

    for signal in (PLAYER_DELETED, PLAYER_RENAMED):
        async_dispatcher_connect(hass, signal, gone)


class Broadcasts:
    """The reports of the last evenings, the newest one first."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass
        self._store: Store[dict[str, Any]] = Store(
            hass, 1, STORAGE_KEY, private=True, atomic_writes=True
        )
        self._reports: tuple[Report, ...] | None = None

    async def async_of(
        self, board: AutodartsGamesCoordinator, language: str
    ) -> Report | None:
        """The report of the evening of a board in a language, None where there is none, as
        after no match. It is written now, unless it is there already."""
        reports = await self._known()
        found = board.games.night()
        if found is None:
            return None
        evening, night = found
        assert evening.began is not None
        seed = seed_of(evening)
        told = [
            *(seed, language, night.level, sorted(night.true), night.names),
            sorted((place, repr(what)) for place, what in night.places.items()),
        ]
        of = hashlib.sha256(json.dumps(told).encode()).hexdigest()[:32]
        ours = board.board_id, evening.began, language
        others = [
            one for one in reports if (one.board, one.began, one.language) != ours
        ]
        # Children who were there once were there, also when somebody opens it later.
        children = board.games.sayings.nice or evening.children
        children = children or evening.cup.get("children", False)
        for one in reports:
            if one.of == of and one not in others:
                if one.children or not children:
                    return one
                there = replace(one, children=True)
                await self._save(_with(reports, there))
                return there
        same = [one for one in others if one.language == language][:LATELY]
        lately = {
            line for one in same for section in one.sections for line in section.lines
        }
        sections = written(night, language, seed, lately)
        report = Report(
            *(of, board.board_id, evening.began, of, language, night.level),
            *(dt_util.utcnow(), tuple(named(night, sections)), tuple(sections)),
            children=children,
        )
        await self._save((report, *others))
        return report

    async def async_all(self, board: AutodartsGamesCoordinator) -> list[Report]:
        """Those of a board, the newest first. While children play along, only those that are
        nice."""
        allowed = CHEEK[:1] if board.games.sayings.nice else CHEEK
        return [
            one
            for one in await self._known()
            if one.board == board.board_id and one.level in allowed
        ]

    async def async_earlier(
        self,
        board: AutodartsGamesCoordinator,
        language: str,
        but: Report | None = None,
    ) -> list[Report]:
        """One of each evening at a board other than that of this one, the newest first, and in
        this language where there is one."""
        found: dict[datetime, Report] = {}
        for one in await self.async_all(board):
            there = found.setdefault(one.began, one)
            if there.language != language == one.language:
                found[one.began] = one
        return [one for one in found.values() if but is None or one.began != but.began]

    async def async_one(
        self, board: AutodartsGamesCoordinator, number: str
    ) -> Report | None:
        """The report of a board with an identifier, as a page has it."""
        there = await self.async_all(board)
        return next((one for one in there if one.id == number), None)

    async def async_now(self, report: Report) -> Report | None:
        """A report as it is by now, None once it is gone."""
        return next(filter(report.is_one, await self._known()), None)

    @property
    def folder(self) -> tuple[str, Path] | None:
        """The media directory to serve the sounds from, and their folder."""
        return media_folder(self._hass, FOLDER)

    async def async_keep_sound(
        self, report: Report, sound: Sound, data: bytes
    ) -> Report | None:
        """Keep what a report sounds like, and return it with that: None where it is gone by
        now, or where the folder takes no file."""
        there = await self.async_now(report)
        if there is None or self.folder is None:
            return None
        # From now on, nobody takes its file for one that is left over.
        there = replace(there, sound=sound)
        self._reports = _with(await self._known(), there)
        folder, run = self.folder[1], self._hass.async_add_executor_job
        try:
            await run(_write, self._hass, folder, sound.file, data)
        except (ExportFolderError, OSError) as err:
            _LOGGER.warning("The report can't be kept in %s: %s", folder, err)
            self._reports = tuple(
                replace(one, sound=None) if one.is_one(report) else one
                for one in await self._known()
            )
            return None
        await self._save(self._reports)
        return await self.async_now(report)

    async def async_tidy(self) -> None:
        """Remove what has been there for too long, also where nobody opens a report."""
        await self._keep(lambda _: True)

    async def async_forget(self, *names: str) -> None:
        """Remove those in which one of these is named, or every one."""

        def stays(report: Report) -> bool:
            return bool(names) and not any(map(report.names_one, names))

        await self._keep(stays)

    async def async_remove(self, board: str) -> None:
        """A board is gone, and its reports with it."""
        await self._keep(lambda report: report.board != board)
        if not self._reports:
            await self._store.async_remove()

    async def _keep(self, stays: Callable[[Report], bool]) -> None:
        left = tuple(filter(stays, await self._known()))
        # Also without what has been there for too long.
        if left != self._reports:
            await self._save(left)

    async def _known(self) -> tuple[Report, ...]:
        """Those that are kept, without what is too old."""
        if self._reports is None:
            saved = await self._store.async_load()
            kept = saved.get("reports") if isinstance(saved, Mapping) else None
            found = map(_restored, kept if isinstance(kept, list) else ())
            # Somebody else may have read them meanwhile, and written one already.
            if self._reports is None:
                self._reports = tuple(one for one in found if one)
        now = dt_util.utcnow()
        return tuple(one for one in self._reports if now - one.at < KEPT)

    async def _save(self, reports: tuple[Report, ...]) -> None:
        kept: list[Report] = []
        for report in reports:
            evenings = {one.began for one in kept if one.board == report.board}
            # In whatever languages somebody has read it.
            if report.began in evenings or len(evenings) < LAST:
                kept.append(report)
        self._reports = tuple(kept)
        await self._store.async_save(
            {"reports": [one.stored() for one in self._reports]}
        )
        if self.folder:
            named = {one.sound.file for one in self._reports if one.sound}
            await self._hass.async_add_executor_job(_clear, self.folder[1], named)


def _with(reports: Iterable[Report], there: Report) -> tuple[Report, ...]:
    """The reports with this one as it is now."""
    return tuple(there if one.is_one(there) else one for one in reports)


def _write(hass: HomeAssistant, folder: Path, file: str, data: bytes) -> None:
    """Write a sound; runs in the executor. Nobody gets one that is half there."""
    export_folder(hass.config, str(folder)).mkdir(parents=True, exist_ok=True)
    new = folder / f"{file}.new"
    new.write_bytes(data)
    new.replace(folder / file)


def _clear(folder: Path, named: Collection[str]) -> None:
    """Remove the sounds of the reports that are gone, and the folder with the last of them;
    runs in the executor."""
    try:
        files = [*folder.iterdir()] if folder.is_dir() else []
        for file in files:
            ours = _SOUND.fullmatch(file.name) is not None
            if ours and file.name.removesuffix(".new") not in named:
                file.unlink(missing_ok=True)
        if files and not any(folder.iterdir()):
            folder.rmdir()
    except OSError as err:
        _LOGGER.debug("The sounds of the reports stay: %s", err)
