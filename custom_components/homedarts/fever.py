"""The party of an evening: a meter that everybody fills together, and its fever.

Every visit warms the meter, a surprise and a strong visit warm it more, also a surprise
that teases: so a bad evening gets there as well, and a beginner fills it as fast as a
strong player. With four friends, it is full about every twenty minutes, measured with
the bot in tests/test_fever.py. The next dart that somebody throws then begins sixty
seconds of fever, in which every visit has a surprise and all of them are golden. After
it, the meter begins anew.

The meter counts what the facts of the visits say, so an undo or a correction takes
nothing out of step, see evening.py. Whether anybody sees it, each screen decides.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, fields
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any, Self

from .moments import stamp

if TYPE_CHECKING:
    from .tricks import Seen

# What fills the meter, and how long the fever lasts, in milliseconds.
FULL = 100
LASTS = 60_000
# What a visit warms it by: any at all, one far above what its player usually brings, a big
# one or a leg, and a surprise by its rarity.
THROWN, STRONG, GREAT = 1, 1, 3
SURPRISE = {1: 1, 2: 1, 3: 3}
# So many different surprises since the last one make a finale.
BOWING = 3


def heat(seen: Seen, trick: Mapping[str, Any] | None) -> int:
    """How much a visit warms the meter. The bot warms nothing, nor does a visit that is
    passed, nor one in the fever."""
    if seen.bot or seen.fever or not seen.beds:
        return 0
    surprise = SURPRISE[trick["rarity"]] if trick else 0
    return THROWN + STRONG * seen.beat + GREAT * seen.great + surprise


@dataclass
class Party:
    """How warm the evening is."""

    heat: int = 0
    # When the last fever began, in milliseconds, 0 before the first one, and the visit
    # whose dart began it.
    began: int = 0
    first: int = 0
    # The newest visit with a dart in it, which belongs to it to its end.
    hot: int = 0
    # The match that had the last finale, by the number of its fact.
    bowed: int = 0

    @classmethod
    def restored(cls, saved: object) -> Self:
        """As stored; what is no number begins anew."""
        data = saved if isinstance(saved, dict) else {}
        return cls(
            **{
                one.name: value
                for one in fields(cls)
                if type(value := data.get(one.name)) is int
            }
        )

    def ends(self, now: datetime) -> datetime:
        """When the last fever is over: now, where it is already, as is one that began by a
        clock that was far ahead."""
        left = self.began + LASTS - int(now.timestamp() * 1000)
        return now + timedelta(milliseconds=left if 0 < left < 2 * LASTS else 0)

    def warm(self, heat: int) -> None:
        self.heat = min(FULL, self.heat + heat)

    def lands(self, visit: int, darts: int, at: datetime) -> bool:
        """The visit has so many darts of a person now, the newest of which landed then:
        whether the fever begins with it."""
        if not darts:
            if visit == self.first:
                # There was none, such as a hand that the board took for a dart.
                self.heat, self.began, self.first, self.hot = FULL, 0, 0, 0
            return False
        now = int(at.timestamp() * 1000)
        begins = self.heat >= FULL
        if begins:
            self.heat, self.began, self.first = 0, now, visit
        if self.began <= now < self.began + LASTS:
            self.hot = visit
        return begins

    def bows(self, match: int, tricks: Iterable[Mapping[str, Any]]) -> None:
        """Somebody won a match: whether what the evening brought since the last finale is
        enough for another one."""
        fresh = {one["trick"] for one in tricks if one["at"] > self.bowed}
        if len(fresh) >= BOWING:
            self.bowed = match

    def told(self) -> dict[str, Any]:
        """The party for the cards, with its last fever: BoardGames takes one away that is
        over, as a card that comes later can't know it."""
        return {
            "meter": self.heat / FULL,
            "fever": {
                "began": _moment(self.began),
                "until": _moment(self.began + LASTS),
            }
            if self.began
            else None,
            "finale": self.bowed or None,
        }


def _moment(milliseconds: int) -> str:
    return stamp(datetime.fromtimestamp(milliseconds / 1000, UTC))
