"""What only talks never stops a game: the tricks, the sayings, the host, the nicknames and
the journal that they come from.

Whoever plays wants the darts to count, whatever is said about them. So everything that
only tells of a game is asked from behind this guard. Where it fails, the log hears of it
once, nobody hears anything, and the visit is booked as always.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from functools import wraps
from typing import Any

_LOGGER = logging.getLogger(__name__)


def nothing() -> None:
    """What is told where nothing is."""


def only_talks[**P, R](
    otherwise: Callable[[], Any],
) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """Marks a method that only talks: where it fails, it gives what `otherwise` makes."""

    def guarded(tell: Callable[P, R]) -> Callable[P, R]:
        @wraps(tell)
        def told(*args: P.args, **kwargs: P.kwargs) -> R:
            try:
                return tell(*args, **kwargs)
            except Exception as fault:
                _report(args[0], tell.__qualname__, fault)
                silent: R = otherwise()
                return silent

        return told

    return guarded


def _report(teller: object, what: str, fault: Exception) -> None:
    """Each fault once as long as Home Assistant runs, however many visits have it."""
    failed: set[str] = vars(teller).setdefault("_failed", set())
    if what in failed:
        _LOGGER.debug("%s failed again", what, exc_info=fault)
        return
    failed.add(what)
    _LOGGER.error(
        "%s failed; the game goes on without what it says", what, exc_info=fault
    )
