"""The pace of the darts at a board: who throws faster than usual, who takes long, and who
isn't there although it is their turn.

Each player is measured against their own throws of the evening, never against others.
Only darts that the board reports as they land have a time: those of the keypad, of the
bot and of a board that is asked now and then come when somebody or something is ready.
A turn begins once the darts of the one before are pulled and the board waits for the
next; while the detection stands or a hand is at the board, nobody is late.

Nothing of the visit is stored: after a restart, whoever is up has all the time again.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta

from .evening import Share
from .scoring import VISIT_DARTS

# Visits until a player's own pace is known, and the visits that it remembers.
KNOWN, REMEMBERED = 3, 10
# Between two darts: this part of the own pace is fast, at most so many seconds, and so
# many times the own pace is slow, at least so many seconds.
FAST, FAST_AT_MOST = 0.55, 2.0
SLOW, SLOW_AT_LEAST = 4, 12.0
# Until the first dart: so many times what the player usually takes, within these seconds;
# as long as that isn't known, the seconds of a stranger. Then once more.
LATE, LATE_WITHIN, STRANGER, ONCE_MORE = 3, (30.0, 90.0), 50.0, 35.0
# The calls into the silence of one turn: then he is quiet.
PATIENCE = 2
# Who hasn't thrown for so long plays no more, and nobody calls them.
GONE = timedelta(minutes=10)


@dataclass
class Clock:
    """The visit at the board by the clock."""

    visit: int = -1
    # When the turn began, None while nobody can throw, and when each dart landed; one
    # that came in another way than from the board has no time, and then none has.
    began: datetime | None = None
    landed: list[datetime] = field(default_factory=list)
    timed: bool = True
    darts: int = 0
    # The board waits for a dart, and tells of each as it lands.
    ready: bool = False
    live: bool = False
    # How often the player was called in this turn, and about a dart in the hand.
    called: int = 0
    nudged: bool = False

    def of(self, visit: int) -> Clock:
        """The clock of a visit: this one, or a new one."""
        if visit == self.visit:
            return self
        return Clock(visit, ready=self.ready, live=self.live)

    def follow(self, darts: int, now: datetime) -> None:
        """So many darts of the visit are on the board."""
        if not self.ready and not darts:
            self.began = None
        elif self.began is None:
            self.began = now
        if darts > self.darts:
            self.timed = self.timed and self.live and darts == self.darts + 1
            self.landed.append(now)
        elif darts < self.darts:
            # Somebody corrects something.
            self.timed = False
        self.darts = darts

    def gap(self) -> float | None:
        """The seconds between two darts of the visit, in the middle."""
        if not self.timed or len(self.landed) != VISIT_DARTS:
            return None
        return (self.landed[-1] - self.landed[0]).total_seconds() / (VISIT_DARTS - 1)

    def fast(self, visit: int, share: Share) -> bool:
        """Whether a visit went much faster than the player usually throws."""
        gap = self.gap() if visit == self.visit else None
        usual = share.pace.get("gap", 0)
        if gap is None or share.pace.get("gaps", 0) < KNOWN:
            return False
        return gap < min(FAST_AT_MOST, FAST * usual)

    def due(self, share: Share) -> datetime | None:
        """When the player at the board has taken too long; None where nothing more is to
        be said."""
        if not self.ready or self.began is None:
            return None
        if not self.darts:
            if self.called >= PATIENCE:
                return None
            wait = self._late(share) + self.called * ONCE_MORE
            return self.began + timedelta(seconds=wait)
        slow = share.pace.get("gaps", 0) >= KNOWN and not self.nudged
        if not slow or not self.timed or self.darts >= VISIT_DARTS:
            return None
        wait = max(SLOW_AT_LEAST, SLOW * share.pace["gap"])
        return self.landed[-1] + timedelta(seconds=wait)

    @staticmethod
    def _late(share: Share) -> float:
        """The seconds after which somebody is missed."""
        if share.pace.get("starts", 0) < KNOWN:
            return STRANGER
        least, most = LATE_WITHIN
        return min(most, max(least, LATE * share.pace["start"]))

    def book(self, visit: int, share: Share) -> None:
        """The visit is over: what it tells of the pace of its player."""
        gap = self.gap() if visit == self.visit else None
        if gap is None or self.began is None:
            return
        _learn(share, "gap", gap)
        # Whoever had to be called shows nothing of what they usually take.
        if not self.called:
            start = (self.landed[0] - self.began).total_seconds()
            _learn(share, "start", start)


def _learn(share: Share, what: str, seconds: float) -> None:
    """The middle of the last visits, in which each new one counts a little."""
    seen = min(share.pace.get(f"{what}s", 0) + 1, REMEMBERED)
    usual = share.pace.get(what, 0.0)
    share.pace[f"{what}s"] = seen
    share.pace[what] = round(usual + (seconds - usual) / seen, 2)
