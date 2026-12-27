"""What an engine that may cost may say in a month, and what it has said: the one place that
decides about each sentence that somebody may get a bill for.

An engine has one limit for whatever HomeDarts asks of it: every voice recorded with it, the
names of new players and the samples. A sentence counts before the engine hears it, in the
month of that moment, and the count is on the disk by then: nobody knows whether the provider
also bills what fails, or what a power failure ends. It is mended only by what the provider
itself says that a sentence has cost. Whatever goes wrong, less is said rather than more
(docs/decisions/1102-elevenlabs-through-home-assistants-client.md).

It belongs to the engine and not to a pack: a pack can be copied, deleted and recorded anew,
and the bill stays the same. For the same reason, it outlives the last board, as the packs do.
"""

from __future__ import annotations

import asyncio
import math
from collections.abc import Awaitable, Callable, Iterable, Mapping
from dataclasses import asdict, dataclass, replace
from datetime import timedelta
from enum import Enum
from pathlib import Path
from typing import Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from homeassistant.util.hass_dict import HassKey

from .const import DOMAIN
from .pack_files import Mark, read_mark
from .voices import async_home, voice_folder

BOOKS: HassKey[Books] = HassKey(f"{DOMAIN}_voice_budget")
STORAGE_KEY = f"{DOMAIN}.voice_budget"
# The repair for an automation that records without a limit.
UNLIMITED = "voice_unlimited"
# How many characters an engine may say in a month where nobody has set a limit: samples, and
# the names of new players where somebody said yes to them.
STANDARD = 500
# The highest limit that somebody can set.
MOST = 100_000_000
# The seconds after which the account is asked again, which is free.
_LOOK_AGAIN = 60
_DAY = 86_400
# The seconds of the shortest month, with a day for a clock that is a little off, and of the
# longest.
_SHORT, _LONG = 27 * _DAY, 31 * _DAY
# A clock that was once more than a year ahead closes no month for good. No provider answers
# to one that is as far behind: its certificate isn't valid yet.
_FAR = 400 * _DAY


class Why(Enum):
    """Why an engine is asked for something."""

    # Somebody asked for a recording in the settings, or for a sample.
    TAP = "tap"
    SAMPLE = "sample"
    # An automation that names its engine.
    ACTION = "action"
    # By themselves: the name of a new player, and what a pack lacks.
    NAME = "name"
    GROWS = "grows"


# What may be said without a limit. A recording in the settings always needs one, and so does
# whatever a pack gets by itself.
_WITHOUT = {Why.SAMPLE: STANDARD, Why.NAME: STANDARD, Why.ACTION: math.inf}


# Why a recording pauses, and the same where it goes on without a tap.
_LATER = {
    "voice_pack_limit": "voice_pack_limit_later",
    "voice_pack_no_credits": "voice_pack_no_credits_later",
    "voice_pack_stopped": "voice_pack_stopped_later",
}


class PausedError(HomeAssistantError):
    """A recording that is over for now, as its engine has said what it may: what is there
    stays, and the rest comes later, with a tap."""

    def __init__(self, key: str, **values: str) -> None:
        super().__init__(
            translation_domain=DOMAIN,
            translation_key=key,
            translation_placeholders=values,
        )
        self._told = key, values

    def by_itself(self) -> PausedError:
        """The same where the rest comes without a tap."""
        key, values = self._told
        return PausedError(_LATER[key], **values)


class NoRoomError(PausedError):
    """The limit of an engine has no room for the next sentence, so nobody has asked the
    engine for it."""

    def __init__(self, why: Why, limit: float) -> None:
        key = "voice_sample_limit" if why is Why.SAMPLE else "voice_pack_limit"
        super().__init__(key, limit=str(round(limit)))


@dataclass(frozen=True)
class Allowance:
    """What somebody allows an engine in a month, and what it has said. A `limit` of 0
    allows nothing, and None is that of nobody. `names` are those of new players and `grows`
    is what a pack lacks, each without a tap. `spent` counts until the month turns, `until`,
    in seconds, which is 0 before the first sentence; `told` is whether the account said so.
    `before` was said in the month before by a clock that nobody could confirm: it counts
    again in a month of the account that ends before `upto`. `month` counts the months."""

    limit: int | None = None
    names: bool = False
    grows: bool = False
    spent: float = 0
    until: float = 0
    told: bool = False
    before: float = 0
    upto: float = 0
    month: int = 0

    def bound(self, why: Why, cap: float = math.inf) -> float:
        """How many characters the engine may say in the month for something."""
        if (why is Why.NAME and not self.names) or (
            why is Why.GROWS and not self.grows
        ):
            return 0
        limit = _WITHOUT.get(why, 0) if self.limit is None else self.limit
        return min(limit, cap)

    def room(self, why: Why, cap: float = math.inf) -> float:
        """How many of them are left."""
        return self.bound(why, cap) - self.spent


@dataclass(frozen=True)
class Receipt:
    """What a sentence was counted with, and in which month."""

    key: str
    characters: float
    month: int


@dataclass(frozen=True)
class Terms:
    """What a character costs, and when the month of the account turns, None where nobody
    knows."""

    price: float = 1
    turns: float | None = None


class Purse:
    """Pays for what one task has an engine say. `look` asks the account for its terms,
    `cap` is how far the month may go for this task, also where the limit is higher, and
    `said` what its sentences have been counted with so far."""

    def __init__(
        self,
        hass: HomeAssistant,
        engine: str,
        look: Callable[[], Awaitable[Terms]] | None = None,
        cap: float = math.inf,
    ) -> None:
        self._books = books(hass)
        self._engine = engine
        self._look = look
        self._cap = cap
        self._terms = Terms()
        # When the account was asked for its terms.
        self._looked = math.inf
        self.said: float = 0

    async def _known(self) -> Terms:
        """The terms of now: a long recording goes on into the next month of the account,
        whose clock may be another than ours."""
        clock = dt_util.utcnow().timestamp()
        looked = self._looked <= clock < self._looked + _LOOK_AGAIN
        if self._look is not None and not looked:
            self._terms = await self._look()
            self._looked = clock
        return self._terms

    async def async_allowance(self) -> Allowance:
        """What the engine may say right now."""
        return await self._books.async_of(self._engine)

    async def async_reach(self, sentences: Iterable[tuple[str, Why]]) -> int:
        """How many of some sentences the engine may say, as far as anybody knows before
        the first one."""
        terms, reached, cost = await self._known(), 0, 0.0
        allowed = await self.async_allowance()
        for words, why in sentences:
            cost += len(words) * terms.price
            if cost > allowed.room(why, self._cap):
                break
            reached += 1
        return reached

    async def async_pay(self, words: str, why: Why) -> Receipt:
        """Count a sentence that the engine is about to hear, or refuse it."""
        terms = await self._known()
        receipt = await self._books.async_pay(
            self._engine,
            len(words) * terms.price,
            why,
            cap=self._cap,
            turns=terms.turns,
        )
        self.said += receipt.characters
        return receipt

    async def async_settle(self, receipt: Receipt, cost: float | None) -> None:
        """Count a sentence with what its provider says that it has cost, if it does."""
        if cost is not None:
            self.said += cost - receipt.characters
            await self._books.async_settle(receipt, cost)


@callback
def books(hass: HomeAssistant) -> Books:
    """The one book about all engines."""
    return hass.data.setdefault(BOOKS, Books(hass))


class Books:
    """What every engine may say and has said. Nobody else reads or writes it, and one
    question comes after the other, so two browsers, an automation and a new player together
    get no more than one of them."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass
        self._lock = asyncio.Lock()
        self._store: Store[dict[str, Any]] = Store(
            hass, 1, STORAGE_KEY, private=True, atomic_writes=True
        )
        self._engines: dict[str, Allowance] | None = None

    async def async_of(self, engine: str) -> Allowance:
        """What an engine may say, and what it has said this month."""
        async with self._lock:
            return _turned((await self._known()).get(self._key(engine), Allowance()))

    async def async_allow(self, engine: str, **changes: Any) -> None:
        """Change what an engine may say, from its next sentence on. What it has said this
        month counts on; only a sentence begins a new one, which asks the account for it."""
        async with self._lock:
            known = (await self._known()).get(self._key(engine), Allowance())
            await self._keep(self._key(engine), replace(known, **changes))
        if changes.get("limit") is not None:
            ir.async_delete_issue(self._hass, DOMAIN, f"{UNLIMITED}_{engine}")

    @callback
    def suggest(self, engine: str) -> None:
        """Suggest a limit, as an automation records without one."""
        ir.async_create_issue(
            self._hass,
            DOMAIN,
            f"{UNLIMITED}_{engine}",
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key=UNLIMITED,
            translation_placeholders={"engine": engine},
        )

    async def async_pay(
        self,
        engine: str,
        characters: float,
        why: Why,
        *,
        cap: float = math.inf,
        turns: float | None = None,
    ) -> Receipt:
        """Count a sentence that an engine is about to hear, or refuse it. `turns` is when
        the month of the account ends, where it tells."""
        async with self._lock:
            key = self._key(engine)
            now = _turned((await self._known()).get(key, Allowance()), turns)
            if characters > now.room(why, cap):
                raise NoRoomError(why, now.bound(why, cap))
            await self._keep(key, replace(now, spent=now.spent + characters))
            return Receipt(key, characters, now.month)

    async def async_settle(self, receipt: Receipt, cost: float) -> None:
        """Count a sentence with what its provider says that it has cost."""
        async with self._lock:
            now = (await self._known())[receipt.key]
            more = cost - receipt.characters
            # A sentence of the last month gives nothing back in this one.
            if more > 0 or (more and now.month == receipt.month):
                spent = max(0, now.spent + more)
                await self._keep(receipt.key, replace(now, spent=spent))

    def _key(self, engine: str) -> str:
        """An engine as Home Assistant knows it for good: somebody may rename it."""
        entity = er.async_get(self._hass).async_get(engine)
        return entity.id if entity else engine

    async def _keep(self, key: str, now: Allowance) -> None:
        """In mind first: whatever ends the writing, nothing is said twice for one count."""
        engines = await self._known()
        engines[key] = now
        await self._store.async_save(
            {one: asdict(allowance) for one, allowance in engines.items()}
        )

    async def _known(self) -> dict[str, Allowance]:
        if self._engines is None:
            kept = await self._store.async_load()
            self._engines = (
                await self._earlier()
                if kept is None
                else {key: _read(one) for key, one in kept.items()}
            )
        return self._engines

    async def _earlier(self) -> dict[str, Allowance]:
        """What the packs of 2.21 allow, which kept it themselves: the names of new
        players, unless somebody said no to them for one of the voices."""
        found = voice_folder(self._hass)
        if found is None:
            return {}
        home = await async_home(self._hass)
        engines: dict[str, Allowance] = {}
        month = dt_util.now().strftime("%Y-%m")
        for mark in await self._hass.async_add_executor_job(_marks, found[1], home):
            if mark.voice is None or mark.names is None:
                continue
            key, old = self._key(mark.voice.engine), mark.budget
            now = engines.get(key, Allowance(names=True, until=_month_end()))
            engines[key] = replace(
                now,
                names=now.names and old.names > 0,
                spent=now.spent + (old.spent if old.month >= month else 0),
            )
        return engines


def _marks(voices: Path, home: str) -> list[Mark]:
    """What every recorded pack keeps; runs in the executor."""
    folders = sorted(voices.iterdir()) if voices.is_dir() else []
    return [mark for folder in folders if (mark := read_mark(folder, home))]


def _read(kept: Any) -> Allowance:
    """An allowance of the storage. What nobody can count with allows nothing."""
    kept = {"before": 0, "upto": 0} | dict(kept if isinstance(kept, Mapping) else {})
    limit = kept.get("limit")
    numbers = [counted(kept.get(key)) for key in ("spent", "until", "before", "upto")]
    if None in numbers:
        return Allowance(limit=0)
    spent, until, before, upto = (number or 0 for number in numbers)
    return Allowance(
        limit if isinstance(limit, int) and limit >= 0 else None,
        kept.get("names") is True,
        kept.get("grows") is True,
        spent,
        until,
        kept.get("told") is True,
        before,
        upto,
    )


def counted(value: Any) -> float | None:
    """A number that something can be counted with, None for anything else."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return value if math.isfinite(value) and value >= 0 else None


def _month_end() -> float:
    """When the next month of the calendar begins."""
    later = dt_util.start_of_local_day().replace(day=1) + timedelta(days=32)
    return dt_util.start_of_local_day(later.replace(day=1)).timestamp()


def _turned(now: Allowance, turns: float | None = None) -> Allowance:
    """An allowance as of this moment. A new month begins with nothing said, once the clock
    has passed the turn of the last one: a clock that goes back opens none a second time.
    Where the account tells when it turns, `turns`, it has to have turned as well."""
    clock = dt_util.utcnow().timestamp()
    if now.until > clock + _FAR:
        now = replace(now, until=clock + _LONG, told=False)
    if turns is None or abs(turns - clock) > _FAR:
        return _by_clock(now, clock)
    if now.told:
        # Another turn a little later is that of the same month, as after a change of plan.
        if clock < now.until or turns < now.until + _SHORT:
            return replace(now, until=turns)
        return replace(now, spent=0, until=turns, month=now.month + 1)
    now = _by_clock(now, clock)
    again = now.before if turns < now.upto else 0
    return replace(
        now, spent=now.spent + again, until=turns, told=True, before=0, upto=0
    )


def _by_clock(now: Allowance, clock: float) -> Allowance:
    """The same where the account says nothing. The month is then that of the calendar, or
    goes on from the last turn that the account has told."""
    if not now.until:
        return replace(now, until=_month_end())
    if clock < now.until:
        return now
    until = max(_month_end(), now.until + _LONG) if now.told else _month_end()
    return replace(
        now,
        spent=0,
        until=until,
        told=False,
        before=now.spent,
        upto=now.until + (_SHORT if now.told else _LONG),
        month=now.month + 1,
    )
