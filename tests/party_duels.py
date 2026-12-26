"""Players and the bot in the party games, hundreds of legs in seconds.

As tests/duels.py does for X01: only the darts, the rules of the game, the form of the
players and the bot are played, in the order in which the practice game does it;
tests/test_party_bot.py holds both side by side.
"""

import random
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field

from custom_components.homedarts.bot import BOT_DARTS, Bot, steps
from custom_components.homedarts.form import KNOWN, POINTS, Form, does
from custom_components.homedarts.party import PartyGame, inner_single, make_party
from custom_components.homedarts.party_bot import (
    at_a_double,
    effort,
    ending,
    goal,
    skill_of,
)
from custom_components.homedarts.rival import CLOSEST, EVEN, WAITS, Rival


@dataclass
class Party:
    """What the legs of a party brought; the bot has the last seat."""

    seats: int
    # The seats that won the legs, and the visits of the whole table for each.
    won: list[int] = field(default_factory=list)
    visits: list[int] = field(default_factory=list)
    # The level of the bot in each of its visits.
    levels: list[float] = field(default_factory=list)
    # Legs that ended level and began anew.
    tied: int = 0
    # The seats that the bot went for, and those whose lives or points it cost.
    chosen: Counter[int] = field(default_factory=Counter)
    cost: Counter[int] = field(default_factory=Counter)

    @property
    def share(self) -> float:
        """The legs that the bot won, in percent."""
        return 100 * self.won.count(self.seats - 1) / len(self.won)

    @property
    def fair(self) -> float:
        """Its fair part of them."""
        return 100 / self.seats

    def rounds(self, part: float) -> float:
        """The visits of a player in all but the longest legs, by their part."""
        return sorted(self.visits)[int(part * (len(self.visits) - 1))] / self.seats


def visit(
    bot: Bot,
    party: PartyGame,
    seat: int,
    level: float,
    throws: dict[str, float],
    closer: float,
    seed: str,
    chosen: Counter[int] | None = None,
) -> list[dict]:
    """The darts of a visit, aimed by the level and thrown with that of each skill."""
    darts: list[dict] = []
    while len(darts) < BOT_DARTS and (
        aimed := goal(party, seat, darts, level, closer, seed)
    ):
        if chosen is not None and aimed.after is not None:
            chosen[aimed.after] += 1
        double = at_a_double(party, seat, darts)
        skill = "doubles" if double else skill_of(party)
        dart, place = bot.throw(
            aimed.bed,
            throws[skill],
            three_in_a_bed=aimed.easy,
            closer=closer,
        )
        darts.append({**dart, "inner": inner_single(place)})
    return darts


def play(
    kind: str,
    players: Sequence[float],
    legs: int,
    seed: int,
    mood: str = EVEN,
    level: int | None = None,
    known: bool = True,
    match: int = 3,
    longest: int = 4000,
    joins: bool = False,
    **options: object,
) -> Party:
    """So many legs of players with these averages and the bot, which has a level of its
    own or adapts to them. After each match, the evening begins anew; strangers have no
    statistics. Whoever begins changes with every leg. The players stay at the line where
    the bot steps closer, but for those who `joins` it."""
    rng = random.Random(seed)
    bot, rival = Bot(rng), Rival()
    rival.rng, rival.mood = rng, mood
    seats, adapts = len(players) + 1, level is None
    party = make_party(kind, seats, options.pop("rounds", None), **options)
    skill, found = skill_of(party), Party(seats)
    forms = [Form() for _ in players]

    def levels() -> list:
        doubles = skill == "doubles"
        return [one.levels() for one in forms if one.known or (doubles and one.tries)]

    number = turn = 0
    while len(found.won) < legs:
        if number % match == 0:
            forms = [Form() for _ in players]
            for one, average in zip(forms, players, strict=True):
                if known:
                    one.points.know(does(average, POINTS), KNOWN)
            rival.meet(levels(), skill)
        rival.leg()
        up = number % seats
        party.new_leg(seats, up)
        tries, moved, thrown = 0, False, 0
        while True:
            shown = level if level is not None else rival.level(skill)
            closer: float = steps(shown, tries, more=WAITS[mood] if adapts else 0)
            closer = min(closer, CLOSEST[mood]) if adapts else closer
            turn, thrown = turn + 1, thrown + 1
            if thrown > longest:
                raise AssertionError(f"{kind} goes on for ever: {party.stored()}")
            if up == seats - 1:
                found.levels.append(level or rival.throws(skill))
                doubles = level or rival.throws("doubles")
                own = {skill: level or rival.throws(skill), "doubles": doubles}
                darts = visit(
                    bot, party, up, shown, own, closer, str(turn), found.chosen
                )
            else:
                own = dict.fromkeys(("points", "doubles"), players[up])
                # Where nobody gets anywhere, who `joins` the bot steps closer with it.
                stands = closer if joins else 0
                darts = visit(bot, party, up, players[up], own, stands, str(turn))
            said, near = effort(party, up, darts), ending(party)
            if up == seats - 1:
                for fact in party.effects(up, darts):
                    if fact.kind in ("life_lost", "sent_back"):
                        found.cost[fact.details["seat"] - 1] += 1
            result = party.book(up, darts)
            if said and up == seats - 1:
                if said.nowhere and not (adapts and moved):
                    tries += 1
                elif not said.nowhere:
                    tries = 0
                moved = False
                rival.threw()
            elif said:
                moved = moved or not said.nowhere
                forms[up].follow(said)
                rival.follow(levels(), skill, near)
            if result.won is not None:
                break
            up = party.next(up)
        number += 1
        if result.won < 0:
            found.tied += 1
            continue
        found.won.append(result.won)
        found.visits.append(thrown)
    return found
