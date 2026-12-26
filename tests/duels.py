"""Players against the bot that adapts, thousands of legs in seconds.

The real practice game needs a tenth of a second for a leg. Here only the darts, the
rules of X01, the form of the player and the bot are played, in the order in which the
practice game does it; tests/test_adapting_bot.py holds both side by side.
"""

import random
from collections.abc import Callable
from dataclasses import dataclass, field
from statistics import median

from custom_components.homedarts.bot import NEAR, Bot, steps, x01_aim
from custom_components.homedarts.doubles import aimed_at
from custom_components.homedarts.form import KNOWN, POINTS, Effort, Form, does
from custom_components.homedarts.rival import EVEN, WAITS, Rival
from custom_components.homedarts.scoring import DOUBLE, STRAIGHT, evaluate_visit

# The level of a player at a visit, from the visits so far and what is left of the leg.
type Skill = Callable[[int, int], float]


@dataclass
class Player:
    """A player as the bot meets them: how they throw, and the average that their
    statistics know, none for a stranger."""

    skill: Skill
    known: float | None = None
    visits: int = 0


@dataclass
class Score:
    """What the legs of a player brought."""

    won: list[bool] = field(default_factory=list)
    # What the loser had left, and the visits of the player.
    left: list[int] = field(default_factory=list)
    visits: list[int] = field(default_factory=list)

    @property
    def share(self) -> float:
        """The legs that the player won, in percent."""
        return 100 * sum(self.won) / len(self.won)

    @property
    def close(self) -> float:
        """What the loser had left in the middle of the legs."""
        return median(self.left)


def steady(level: float) -> Skill:
    return lambda visits, left: level


def visit(
    bot: Bot, left: int, level: Callable[[bool], float], closer: int, out_mode: str
) -> tuple[int, str | None, Effort]:
    """A visit: what it leaves, how it ends and what it says of who threw it."""
    darts, start, tries, outcome = [], left, 0, None
    for dart in range(3):
        double = out_mode == DOUBLE and aimed_at(left) is not None
        tries += double
        bed = x01_aim(left, 3 - dart, out_mode)
        darts.append(bot.throw(bed, level(double), closer=closer)[0])
        left, outcome, _ = evaluate_visit(start, darts, out_mode)
        if outcome:
            break
    points = None if outcome == "bust" else start - left
    hits = int(tries > 0 and outcome == "won")
    return left, outcome, Effort(points, start, tries, hits, nowhere=start <= NEAR)


def duel(
    player: Player,
    legs: int,
    seed: int,
    mood: str = EVEN,
    start: int = 501,
    out_mode: str = DOUBLE,
    match: int = 3,
) -> Score:
    """So many legs, in matches of three, after which the evening begins anew. Both
    begin in turn. Where nobody gets anywhere, the player steps closer with the bot."""
    rng = random.Random(seed)
    thrower, rival, score = Bot(rng), Rival(), Score()
    rival.rng, rival.mood = rng, mood
    form = Form()
    for number in range(legs):
        if number % match == 0:
            form, player.visits = Form(), 0
            if player.known is not None:
                form.points.know(does(player.known, POINTS), KNOWN)
            rival.meet([form.levels()] if form.known else [], "points")
        rival.leg()
        left, turn, tries, moved, thrown = [start, start], number % 2, 0, False, 0
        while True:
            closer = steps(rival.level("points"), tries, more=WAITS[mood])
            if turn == 0:
                level = player.skill(player.visits, left[0])
                left[0], outcome, effort = visit(
                    thrower, left[0], lambda _, at=level: at, closer, out_mode
                )
                player.visits, thrown = player.visits + 1, thrown + 1
                moved = moved or not effort.nowhere
                form.follow(effort)
                rival.follow([form.levels()], "points", min(left) <= 170)
            else:
                left[1], outcome, effort = visit(
                    thrower,
                    left[1],
                    lambda double: rival.throws("doubles" if double else "points"),
                    closer,
                    out_mode,
                )
                tries, moved = tries + (effort.nowhere and not moved), False
                rival.threw()
            if outcome == "won":
                break
            turn = 1 - turn
        score.won.append(turn == 0)
        score.left.append(left[1 - turn])
        score.visits.append(thrown)
    return score


__all__ = ["STRAIGHT", "Player", "Score", "Skill", "duel", "steady"]
