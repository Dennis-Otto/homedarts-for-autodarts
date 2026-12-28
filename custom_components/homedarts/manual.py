"""Darts corrected, entered or thrown in Home Assistant, on top of the board's.

The board reports the darts it sees. The training session and the practice
game follow the visit as Home Assistant knows it: the board's darts with the
corrections made in Home Assistant, darts entered by hand and the darts of the
bot, in the order they came. A visit that ends in Home Assistant hides the
board's darts until they are pulled; while the detection does not run, the
darts entered by hand make the visit on their own.

A dart that somebody deletes belongs to no visit, but may still be stuck in the
board. It is known by its place there, as two darts can be in the same bed. As
long as more can be thrown in its visit, the visit is open: its player has a
dart left, and may have to pull the others to throw it.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Collection, Iterator
from dataclasses import dataclass
from itertools import combinations, takewhile
from typing import Any

from .const import LIFECYCLE_STATUSES
from .local_api import number
from .training import DART_FLAGS, hit_key, is_takeout, segments, stored_darts

# Beds as the actions name them: S1 to T20, 25 for the outer bull, BULL and MISS.
BEDS: dict[str, tuple[int, int]] = {
    **{
        f"{prefix}{number}": (number, multiplier)
        for multiplier, prefix in enumerate("SDT", 1)
        for number in range(1, 21)
    },
    "25": (25, 1),
    "BULL": (25, 2),
    "MISS": (0, 0),
}
# Other names players use for the bulls: the single or outer bull, and the
# double bull or bullseye by its score.
ALIASES = {
    "S25": "25",
    "SB": "25",
    "OB": "25",
    "D25": "BULL",
    "DB": "BULL",
    "50": "BULL",
}


def parse_bed(name: object) -> dict[str, Any] | None:
    """A dart in the named bed, in any upper and lower case; None if unknown."""
    key = name.strip().upper() if isinstance(name, str) else ""
    key = ALIASES.get(key, key)
    if key not in BEDS:
        return None
    number, multiplier = BEDS[key]
    return {"number": number, "multiplier": multiplier, "name": key}


def _key(dart: dict[str, Any]) -> tuple[int, int, str | None]:
    return dart["number"], dart["multiplier"], dart["name"]


def _segment(dart: dict[str, Any]) -> dict[str, Any]:
    return {key: dart[key] for key in ("name", "number", "multiplier")}


def _list(saved: object) -> list[Any]:
    """A list of a store, or an empty one."""
    return saved if isinstance(saved, list) else []


def _order(saved: object) -> int:
    """Which dart of a visit was deleted, as a store keeps it; 0 for none."""
    return saved if type(saved) is int and saved > 0 else 0


def _spot(throw: dict[str, Any]) -> tuple[float, float] | None:
    """Where the board says that a dart is."""
    coords = throw.get("coords")
    if not isinstance(coords, dict):
        return None
    return stored_position([coords.get("x"), coords.get("y")])


def stored_position(saved: object) -> tuple[float, float] | None:
    """A position on the board as a store keeps it, or None."""
    if not isinstance(saved, list | tuple) or len(saved) != 2:
        return None
    x, y = number(saved[0]), number(saved[1])
    return None if x is None or y is None else (float(x), float(y))


@dataclass
class Extra:
    """A dart of Home Assistant's: entered by hand, thrown by the bot or replayed."""

    dart: dict[str, Any]
    position: tuple[float, float] | None
    # The board's darts of the visit that came before it.
    after: int
    # It is one of a visit that was taken back.
    again: bool = False
    # Somebody deleted it, as the first dart of the visit, the second one and so on; 0
    # for a dart that counts.
    deleted: int = 0


@dataclass
class Fix:
    """A board dart put into another bed in Home Assistant."""

    # What the board saw, to tell when the board changes its mind.
    reading: dict[str, Any]
    dart: dict[str, Any]
    # Where the correction says the dart is. The board's position is left
    # behind: where the board misread the bed, it misread the spot as well.
    position: tuple[float, float] | None


class ManualDarts:
    """The visit as Home Assistant knows it, from the board's darts."""

    def __init__(self) -> None:
        self.extras: list[Extra] = []
        # Place among the board's darts of the visit -> the correction, while
        # the board keeps its reading.
        self.fixes: dict[int, Fix] = {}
        # Darts on the board that belong to an ended visit, until they are
        # pulled: the board's readings, told apart from new darts by content.
        self.hidden: list[dict[str, Any]] = []
        # Place among the board's darts of the visit -> the same for one that somebody
        # deleted: until it is pulled, it is in the board and in no visit.
        self.deleted: dict[int, int] = {}
        # Which of the deleted darts counted for nothing before, by their order, as they
        # landed outside a game while only games count.
        self.outside: set[int] = set()
        # Those up to this one were deleted before the game, the leg or the player at the
        # board changed: they stay so.
        self.lapsed = 0
        # Whether more can be thrown in the visit from which a dart was deleted, so that no
        # takeout ends it; BoardGames says so before each state of the board.
        self.open = False
        # Whether the darts of an open visit are out of the board already, and it goes on.
        self.waits = False
        # The darts of the next player in the open visit, which begin theirs.
        self._handed: list[dict[str, Any]] = []
        # Where each dart of the last visit came from: ("board", place),
        # ("extra", index) or ("hidden", place).
        self.sources: list[tuple[str, int]] = []
        # A dart entered by hand for the next player of a bull-off, which follow_visit
        # puts on the board once the visit before has ended.
        self.beside: Extra | None = None
        self._board: list[dict[str, Any]] = []
        self._readings: list[dict[str, Any]] = []
        # Where the board saw them.
        self._spots: list[tuple[float, float] | None] = []
        self._running = False

    # -- storage -------------------------------------------------------------------

    def stored(self) -> dict[str, Any]:
        """The visit as Home Assistant knows it, on top of the board's darts,
        for a restart in the middle of it."""
        return {
            "extras": [
                {
                    "dart": dict(extra.dart),
                    "position": extra.position,
                    "after": extra.after,
                    "again": extra.again,
                    "deleted": extra.deleted,
                }
                for extra in self.extras
            ],
            "fixes": [
                {
                    "place": place,
                    "reading": dict(fix.reading),
                    "dart": dict(fix.dart),
                    "position": fix.position,
                }
                for place, fix in self.fixes.items()
            ],
            "hidden": [dict(dart) for dart in self.hidden],
            "readings": [dict(dart) for dart in self._readings],
            "spots": list(self._spots),
            "deleted": [[place, order] for place, order in self.deleted.items()],
            "outside": sorted(self.outside),
            "lapsed": self.lapsed,
            "waits": self.waits,
        }

    def restore(self, saved: object) -> None:
        """The visit as stored; what is missing or broken in it is left out, and
        then the visit ends with the first state of the board."""
        data = saved if isinstance(saved, dict) else {}
        self.hidden = stored_darts(data.get("hidden")) or []
        self._readings = stored_darts(data.get("readings")) or []
        # Up to version 2.33, nobody could delete a dart.
        spots = [stored_position(spot) for spot in _list(data.get("spots"))]
        self._spots = [
            spots[place] if place < len(spots) else None
            for place in range(len(self._readings))
        ]
        for pair in _list(data.get("deleted")):
            place, order = pair if isinstance(pair, list) and len(pair) == 2 else (0, 0)
            known = type(place) is int and 0 <= place < len(self._readings)
            if known and _order(order):
                self.deleted[place] = order
        self.outside = set(filter(None, map(_order, _list(data.get("outside")))))
        self.lapsed, self.waits = _order(data.get("lapsed")), data.get("waits") is True
        for extra in _list(data.get("extras")):
            darts = (
                stored_darts([extra.get("dart")]) if isinstance(extra, dict) else None
            )
            if darts and type(extra.get("after")) is int:
                position = stored_position(extra.get("position"))
                # Up to version 2.27, nobody kept whether the visit was taken back.
                again, deleted = (
                    extra.get("again") is True,
                    _order(extra.get("deleted")),
                )
                self.extras.append(
                    Extra(darts[0], position, extra["after"], again, deleted)
                )
        for fix in _list(data.get("fixes")):
            darts = (
                stored_darts([fix.get("reading"), fix.get("dart")])
                if isinstance(fix, dict)
                else None
            )
            if darts and type(fix.get("place")) is int:
                position = stored_position(fix.get("position"))
                self.fixes[fix["place"]] = Fix(darts[0], darts[1], position)

    @property
    def own(self) -> list[Extra]:
        """The darts of Home Assistant's in the visit, without those deleted."""
        return [extra for extra in self.extras if not extra.deleted]

    @property
    def pending(self) -> bool:
        """Whether the visit has darts or corrections of Home Assistant's."""
        return bool(self.own or self.fixes)

    @property
    def removed(self) -> bool:
        """Whether somebody deleted a dart of the visit that the game at the board had."""
        orders = (*self.deleted.values(), *(extra.deleted for extra in self.extras))
        return max(orders, default=0) > self.lapsed

    @property
    def pulled(self) -> bool:
        """Whether every dart of an open visit was pulled. One that was taken back waits to
        be put right."""
        again = any(extra.again for extra in self.own)
        return self.waits and not again and len(self._readings) == len(self.deleted)

    @property
    def last_removed(self) -> dict[str, Any] | None:
        """The dart that bring_back brings back."""
        return self._dart(self._last_removed()) if self.removed else None

    @property
    def last_outside(self) -> bool:
        """Whether that dart counted for nothing before, and does so again."""
        return self._removal(self._last_removed()) in self.outside

    def bot_darts(self) -> int:
        return sum(bool(extra.dart.get("bot")) for extra in self.extras)

    @staticmethod
    def _running_state(state: dict[str, Any]) -> bool:
        status = str(state.get("status", "")).lower()
        return state.get("running") is True and status not in LIFECYCLE_STATUSES

    def _places(self, board: list[dict[str, Any]]) -> list[int]:
        """Where the board's darts of the visit are, besides the hidden ones;
        a hidden reading stands for its first dart on the board."""
        budget = Counter(map(_key, self.hidden))
        places = []
        for place, dart in enumerate(board):
            if budget[_key(dart)]:
                budget[_key(dart)] -= 1
            else:
                places.append(place)
        return places

    def _shown(self, state: dict[str, Any]) -> list[int]:
        """Where the darts are that the board shows beyond those of an ended visit."""
        board = segments(state)
        if board is None or not self._running_state(state):
            return []
        return self._places(board)

    def board_darts(self, state: dict[str, Any]) -> int:
        """How many darts that count the board shows beyond those of an ended visit."""
        places = range(len(self._shown(state)))
        return sum(place not in self.deleted for place in places)

    def reread(self, state: dict[str, Any]) -> None:
        """A dart of an ended visit that the board reads as another bed now, such as one
        put right in Autodarts, stays hidden. By its new bed, it would be a new dart, and
        a dart of the visit in its old bed would be taken for it. More than one other bed
        at once are other darts, and so is one that is alone on the board."""
        board, before = segments(state) or [], self._board
        if len(before) < 2 or len(board) < len(before):
            return
        changed = [
            place
            for place, dart in enumerate(before)
            if _key(dart) != _key(board[place])
        ]
        if len(changed) != 1 or changed[0] in self._places(before):
            return
        (place,) = changed
        beds = [_key(dart) for dart in self.hidden]
        self.hidden[beds.index(_key(before[place]))] = board[place]
        # The same state comes here again: it reads no other dart anew then.
        before[place] = board[place]

    def pulled_beside(self, state: dict[str, Any]) -> bool:
        """Whether the darts of the players before are pulled, beside a visit that has
        only darts entered by hand. One that was taken back waits to be put right."""
        board = segments(state)
        counts = len(self._readings) > len(self.deleted)
        if not self.hidden or counts or not self.own or board is None:
            return False
        if any(extra.again for extra in self.own):
            return False
        return is_takeout(state) or not board

    def lands(self, state: dict[str, Any]) -> bool:
        """Whether the board shows a dart more in the visit than in its last state."""
        return len(self._shown(state)) > len(self._readings)

    def next_dart(self, state: dict[str, Any]) -> dict[str, Any]:
        """The board with the first of its new darts alone."""
        return self.held(state, len(self._readings) + 1)

    def held(self, state: dict[str, Any], keep: int = 0) -> dict[str, Any]:
        """The board as it was before its new darts: only the hidden ones, and as
        many of the visit's as `keep` says."""
        places = set(self._places(segments(state) or [])[keep:])
        throws = [
            throw
            for place, throw in enumerate(state.get("throws", []))
            if place not in places
        ]
        return {**state, "numThrows": len(throws), "throws": throws}

    def apply(self, state: dict[str, Any]) -> dict[str, Any]:
        """The board's state with the visit as Home Assistant knows it."""
        board = segments(state)
        if board is None:
            return state
        running = self._running_state(state)
        if self._running and not running:
            # A stopped detection ends the visit, as it does on the board.
            self.end_visit()
        self._running = running
        if not running:
            # The darts in the board belong to no visit: they stay as they are,
            # and the darts entered by hand follow them.
            self.hidden, self.fixes, self.deleted = list(board), {}, {}
            self._board, self._readings, self._spots = board, [], []
            if not self.own:
                self.sources = [("hidden", place) for place in range(len(board))]
                return state
            playing = {**state, "running": True, "status": "Throw", "event": "Throw"}
            return self._effective(playing, [], state.get("throws", []))
        # Hidden darts that were pulled are gone for good.
        present = Counter(map(_key, board))
        hidden = []
        for dart in self.hidden:
            if present[_key(dart)]:
                present[_key(dart)] -= 1
                hidden.append(dart)
        self.hidden = hidden
        self._follow(state, board)
        places = self._places(board)
        visible = [board[place] for place in places]
        anew = [
            place
            for place, (dart, reading) in enumerate(
                zip(visible, self._readings, strict=False)
            )
            if dart != reading
        ]
        if len(anew) > 1:
            # One dart can be read as another bed. More than one at once are other darts,
            # as the board missed that these were pulled.
            for place in anew:
                self.deleted.pop(place, None)
        throws = state.get("throws", [])
        self._board, self._readings = board, visible
        self._spots = [_spot(throws[place]) for place in places]
        self.fixes = {
            place: fix
            for place, fix in self.fixes.items()
            if place < len(visible) and visible[place] == fix.reading
        }
        return self._effective(state, [throws[place] for place in places])

    def _follow(self, state: dict[str, Any], board: list[dict[str, Any]]) -> None:
        """Pulled or replaced darts end the visit, as they do for the training, but not
        an open one, and not where only deleted ones are gone."""
        places = self._places(board)
        visible = [board[place] for place in places]
        if len(visible) >= len(self._readings):
            return
        none = Counter(_key(self._readings[place]) for place in self.deleted)
        # Where a deleted dart is alone on the board, the others are gone like the last one.
        pulled = is_takeout(state) or not Counter(map(_key, visible)) - none
        stay = self._without_deleted(visible)
        if stay is not None:
            self._keep(stay)
            # The darts entered by hand are the only ones left: none of them gets pulled.
            self.waits = self.waits or bool(self.own and not stay)
        elif self.open and (pulled or self._others(visible)):
            new = [] if pulled else places[self._known(visible) :]
            self._keep(())
            # The darts still on the board are pulled next, and no other visit has them.
            self.hidden = [dart for place, dart in enumerate(board) if place not in new]
            self.waits = bool(self.own)
        elif pulled:
            self.end_visit()
            self.hidden = list(board)
        elif self._others(visible):
            self.hide_deleted(state)
            hidden = self.hidden
            self.end_visit()
            self.hidden = hidden
        else:
            self._fall_out(visible)

    def missed_takeout(self, state: dict[str, Any]) -> bool:
        """Whether the board shows the darts of the next visit without an empty board
        in between: fewer darts, and not only those of the visit before."""
        board = segments(state)
        if board is None or is_takeout(state) or self.open:
            return False
        visible = [board[place] for place in self._places(board)]
        return len(visible) < len(self._readings) and self._others(visible)

    def _others(self, visible: list[dict[str, Any]]) -> bool:
        """Whether these are not only darts that the visit had already."""
        known = Counter(map(_key, self._readings))
        return bool(Counter(map(_key, visible)) - known)

    def _known(self, visible: list[dict[str, Any]]) -> int:
        """How many of them the visit had already, where the board missed a takeout: all
        up to the last one that it knows, also one that it reads anew by now."""
        beds, behind, known = [_key(dart) for dart in self._readings], 0, 0
        for count, bed in enumerate(map(_key, visible), 1):
            if bed in beds[behind:]:
                behind, known = beds.index(bed, behind) + 1, count
        return known

    def _without_deleted(self, visible: list[dict[str, Any]]) -> list[int] | None:
        """Where the darts of the visit on the board were before, if only deleted ones are
        gone; None otherwise."""
        beds = [_key(dart) for dart in self._readings]
        for gone in combinations(self.deleted, len(beds) - len(visible)):
            stay = [place for place in range(len(beds)) if place not in gone]
            if [beds[place] for place in stay] == [_key(dart) for dart in visible]:
                return stay
        return None

    def hide_deleted(self, state: dict[str, Any]) -> None:
        """The visit ends with a takeout that the board missed: a deleted dart that is
        still stuck is no dart of the next one either."""
        board = segments(state) or []
        shown = Counter(_key(board[place]) for place in self._places(board))
        for place in self.deleted:
            dart = self._readings[place]
            if shown[_key(dart)]:
                shown[_key(dart)] -= 1
                self.hidden.append(dart)

    def _fall_out(self, visible: list[dict[str, Any]]) -> None:
        """The darts behind one that fell out of the board move up, and keep their
        corrections and the darts entered by hand between them."""
        keys = list(map(_key, self._readings))
        stay: list[int] = []
        for key in map(_key, visible):
            behind = stay[-1] + 1 if stay else 0
            if key not in keys[behind:]:
                # The board has put them into another order.
                return
            stay.append(keys.index(key, behind))
        self._keep(stay, falls=True)

    def _keep(self, stay: Collection[int], falls: bool = False) -> None:
        """Only the board's darts of the visit at these places are still in the board, and
        keep their corrections and the darts entered by hand between them. The others are
        darts of Home Assistant's from now on; where they fell out, only those deleted,
        which can still come back."""
        extras: list[Extra] = []
        fixes: dict[int, Fix] = {}
        deleted: dict[int, int] = {}
        after = 0
        for kind, index in self._in_order(len(self._readings)):
            if kind == "extra":
                self.extras[index].after = after
                extras.append(self.extras[index])
            elif index in stay:
                if index in self.fixes:
                    fixes[after] = self.fixes[index]
                if index in self.deleted:
                    deleted[after] = self.deleted[index]
                after += 1
            elif index in self.deleted or not falls:
                fix, order = self.fixes.get(index), self.deleted.get(index, 0)
                position = fix.position if fix else self._spots[index]
                dart = self._dart(("board", index))
                extras.append(Extra(dart, position, after, deleted=order))
        self.extras, self.fixes, self.deleted = extras, fixes, deleted
        self._readings = [self._readings[place] for place in stay]
        self._spots = [self._spots[place] for place in stay]

    # -- the darts of the visit, in order ----------------------------------------------

    def _in_order(self, count: int) -> Iterator[tuple[str, int]]:
        """The darts of the visit as they came, so many of the board's by their place and
        the extras between them by their index, also those deleted."""
        for place in range(count + 1):
            last = place == count
            for index, extra in enumerate(self.extras):
                if extra.after == place or (last and extra.after > place):
                    yield "extra", index
            if not last:
                yield "board", place

    def _removal(self, source: tuple[str, int]) -> int:
        """When it was deleted, as in Extra; 0 for a dart that counts."""
        kind, index = source
        if kind == "extra":
            return self.extras[index].deleted
        return self.deleted.get(index, 0)

    def _last_removed(self) -> tuple[str, int]:
        return max(self._in_order(len(self._readings)), key=self._removal)

    def _dart(self, source: tuple[str, int]) -> dict[str, Any]:
        """A dart of the visit as the training knows it."""
        kind, index = source
        if kind == "extra":
            dart = self.extras[index].dart
            flags = {flag: True for flag in DART_FLAGS if dart.get(flag)}
            return {**_segment(dart), **flags}
        if fix := self.fixes.get(index):
            return {**_segment(fix.dart), "corrected": True}
        return dict(self._readings[index])

    def _effective(
        self,
        state: dict[str, Any],
        raw: list[dict[str, Any]],
        hidden: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """The board's darts of the visit with the extras between them, after
        the hidden darts where they stay in the list."""
        throws: list[dict[str, Any]] = list(hidden or [])
        sources = [("hidden", place) for place in range(len(throws))]
        for source in self._in_order(len(raw)):
            if self._removal(source):
                continue
            kind, index = source
            if kind == "extra":
                extra = self.extras[index]
                throws.append(self._throw(extra.dart, extra.position))
            else:
                fix = self.fixes.get(index)
                throws.append(self._fixed(raw[index], fix) if fix else raw[index])
            sources.append(source)
        self.sources = sources
        return {**state, "numThrows": len(throws), "throws": throws}

    @staticmethod
    def _throw(
        dart: dict[str, Any], position: tuple[float, float] | None
    ) -> dict[str, Any]:
        """A dart of Home Assistant's, shaped like the board's darts."""
        throw: dict[str, Any] = {
            "segment": _segment(dart),
            **{flag: True for flag in DART_FLAGS if dart.get(flag)},
        }
        if position is not None:
            throw["coords"] = {"x": position[0], "y": position[1]}
        return throw

    @staticmethod
    def _fixed(raw: dict[str, Any], fix: Fix) -> dict[str, Any]:
        """A board dart in the bed it was corrected to, at the position the
        correction gives, if any."""
        throw = {key: value for key, value in raw.items() if key != "coords"}
        if fix.position is not None:
            throw["coords"] = {"x": fix.position[0], "y": fix.position[1]}
        return {**throw, "segment": _segment(fix.dart), "corrected": True}

    # -- changes -------------------------------------------------------------------

    def add(
        self, dart: dict[str, Any], position: tuple[float, float] | None, flag: str
    ) -> None:
        """A dart entered by hand (manual) or thrown by the bot (bot)."""
        self.extras.append(Extra({**dart, flag: True}, position, len(self._readings)))

    def correct(
        self,
        place: int,
        dart: dict[str, Any],
        position: tuple[float, float] | None = None,
    ) -> None:
        """Put the dart at this place of the last visit into another bed, at
        the position given, or without one. The board has its own names for some
        beds, such as Bull or M14."""
        kind, index = self.sources[place]
        if kind == "extra":
            extra = self.extras[index]
            if hit_key(extra.dart) != hit_key(dart):
                manual = {"manual": True} if extra.dart.get("manual") else {}
                extra.dart = {**dart, **manual, "corrected": True}
                extra.position = position
            elif position is not None:
                # The same bed, now with the spot where the dart is.
                extra.position = position
            return
        reading = self._readings[index]
        if hit_key(reading) == hit_key(dart):
            # Back to what the board saw, where the board saw it.
            self.fixes.pop(index, None)
        else:
            self.fixes[index] = Fix(reading, dict(dart), position)

    def delete(self, place: int, outside: bool = False) -> None:
        """The dart at this place of the last visit belongs to no visit any more; `outside`
        says that it counted for nothing before."""
        kind, index = self.sources[place]
        order = 1 + max(map(self._removal, self._in_order(len(self._readings))))
        if kind == "extra":
            self.extras[index].deleted = order
        else:
            self.deleted[index] = order
        self.outside.discard(order)
        if outside:
            self.outside.add(order)
        # The darts of a visit that was taken back are out of the board already.
        self.waits = self.waits or any(extra.again for extra in self.own)

    def bring_back(self) -> tuple[int, dict[str, Any], bool]:
        """The dart deleted last counts again: its place in the last visit, the dart, and
        whether it is one of a visit that was taken back."""
        kind, index = last = self._last_removed()
        dart = self._dart(last)
        before = sum(source[0] == "hidden" for source in self.sources)
        darts = self._in_order(len(self._readings))
        earlier = takewhile(lambda source: source != last, darts)
        before += sum(not self._removal(source) for source in earlier)
        if kind == "extra":
            self.extras[index].deleted = 0
            return before, dart, self.extras[index].again
        del self.deleted[index]
        return before, dart, False

    def lapse(self) -> None:
        """Another game, leg or player is at the board: what was deleted stays so."""
        order = map(self._removal, self._in_order(len(self._readings)))
        self.lapsed, self.waits = max(order, default=0), False

    def end_visit(self) -> None:
        """The visit ends in Home Assistant; its darts on the board stay hidden."""
        # After a restart, they are known before the board has said anything.
        self.hidden = [*self.hidden, *self._readings]
        self._readings, self._spots = [], []
        self.extras, self.fixes, self.deleted, self.outside = [], {}, {}, set()
        self.lapsed, self.open, self.waits = 0, False, False

    def hand_over(self) -> None:
        """The visit ends as in end_visit. Where it was open and its darts were pulled, the
        next player may have thrown into it: the last darts on the board, once somebody
        deleted them, are theirs, see handed."""
        places = range(len(self._readings) if self.waits else 0)
        last = max((place for place in places if place not in self.deleted), default=-1)
        handed = self._readings[last + 1 :] if self.waits else []
        self.end_visit()
        self._handed = handed

    def handed(self) -> bool:
        """Whether there are darts on the board that the next player has thrown before the
        visit ended: from now on, they are new ones."""
        handed, self._handed = self._handed, []
        if not handed or self.hidden[-len(handed) :] != handed:
            return False
        del self.hidden[-len(handed) :]
        return True

    def replay(
        self, darts: list[dict[str, Any]], positions: list[tuple[float, float] | None]
    ) -> None:
        """The darts of an undone visit come back as the current visit. A dart of the visit
        before that is still in the board was deleted, and stays hidden."""
        self.end_visit()
        self.extras = [
            Extra(dict(dart), position, 0, again=True)
            for dart, position in zip(darts, positions, strict=True)
        ]
