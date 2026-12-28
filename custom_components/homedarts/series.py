"""The party: several short games that everybody plays together, one after the other.

Each game is one leg of X01, of a Cricket or of a party game, and brings points for the
places: 3, 2 and 1 among up to four players, and nothing for whoever has nobody behind
them; from five players on, one point for everybody behind you. The last game counts
double, unless nobody wants that. Whoever has the most points in the end has won. Where
two are level, they throw three darts each, again and again until one has more.

The games are on the practice game of the board, as the matches of a tournament are: the
director sets it up for every game and takes the result once it is booked. Between two
games, darts count for nothing, and the next one starts by itself after a pause, with
somebody else throwing first. Who joins later begins with the points of whoever is last
then; who goes home keeps their points and their place. Another game that somebody starts
meanwhile is none of the party, which waits until somebody goes on with it.

In the code, a party is a series, as `party` was taken by the party games (party.py), the
bot in them (party_bot.py) and the meter of an evening.
"""

from __future__ import annotations

import copy
from collections.abc import Iterable, Sequence
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from typing import Any

import voluptuous as vol

from .ceremony import Tour
from .cricket import CRICKET_GAMES
from .errors import ActionRefused
from .evening import QUIET
from .moments import parse_moment, stamp
from .party import PARTY_GAMES
from .practice import (
    GAMES,
    MATCH_RULES,
    MAX_PLAYERS,
    PARTY_PLAYERS,
    X01_RULES,
    PracticeGame,
    renamed_slots,
    valid_settings,
)
from .profiles import clean_name, valid_name
from .rating import fair_starts
from .rival import MOODS
from .scoring import STRAIGHT

# What the sensor says of the party: none, a game of it on the board, the pause between
# two games, or its end.
IDLE, PLAYING, WAITING, FINISHED = "idle", "playing", "waiting", "finished"
SERIES_STATES = [IDLE, PLAYING, WAITING, FINISHED]
# What became of a game of it: still to come, on the board, played, or left out.
NEXT, PLAYED, SKIPPED = "next", "played", "skipped"
SERIES_EVENTS = (
    "party_started",
    "party_game_finished",
    "party_player_joined",
    "party_player_left",
    "party_finished",
)
# How many games a party has, by its length, and how many somebody can choose.
LENGTHS = {"short": 3, "medium": 4, "long": 6}
MIN_GAMES, MAX_GAMES = 3, 6
MIN_PEOPLE = 2
# The pause between two games in seconds; with 0, somebody has to start each of them.
PAUSE, MAX_PAUSE = 30, 600
# A restart of Home Assistant takes a moment. Whoever comes back later than this after the
# pause finds the party waiting, and no game that began without them.
LATE = timedelta(minutes=10)
# Up to so many, a party is a small one: with more, only party games have a seat for
# everybody, their games are shorter, and there are points for more places.
FEW = 4
POINTS = (3, 2, 1)

# The games of a party by its players: those of a short one, what a medium one adds, and
# what a long one adds to that. The first is one in which everybody scores, and the last one
# can turn with its last darts.
type Mixture = tuple[tuple[Any, ...], tuple[Any, ...]]
EASY_X01 = {"game": 101, "out_mode": STRAIGHT}
TWO: Mixture = ((301, "cricket", "shanghai"), ("halve_it", "count_up", "golf"))
PRACTISED: Mixture = ((301, "shanghai", "killer"), ("cricket", "golf", "halve_it"))
NEW: Mixture = (("count_up", "shanghai", "killer"), (EASY_X01, "golf", "halve_it"))
MANY: Mixture = (("count_up", "shanghai", "killer"), ("golf", "halve_it", "baseball"))
# From this recent average on, somebody is used to the game.
USED_TO_IT = 35

# No game goes on for ever while somebody waits for the next one. X01 has a round limit, the
# games without a last round get one, which is earlier the more people play, and many people
# play fewer rounds of the others. Of 100 games of Killer with this many rounds, somebody
# has won about half before the last one, see tests/party_duels.py.
X01_ROUNDS = 10
OPEN_GAMES = ("killer", "gotcha", "round_the_world")
OPEN_VISITS, OPEN_LEAST, OPEN_MOST = 50, 8, 12
USUAL_ROUNDS = {"count_up": 8, "golf": 9}
SHORT_ROUNDS = {
    "count_up": 5,
    "shanghai": 5,
    "halve_it": 5,
    "bermuda": 5,
    "golf": 6,
    "baseball": 6,
}
# What a forecast reckons with until the party has a pace of its own: how many rounds a game
# has where its rules don't say it, and how long a visit takes.
ROUNDS = {"shanghai": 7, "halve_it": 9, "bermuda": 13, "baseball": 9}
CRICKET_ROUNDS = 14
OPEN_SHARE = 0.75
VISIT_SECONDS = 30
SLOWEST = 3.0


def valid_kind(kind: object) -> bool:
    """Whether a party can have this game: any but those of the training."""
    if isinstance(kind, str):
        return kind in CRICKET_GAMES or kind in PARTY_GAMES
    return type(kind) is int and kind in GAMES


def seats_of(kind: int | str) -> int:
    """The most players of a game."""
    return PARTY_PLAYERS if kind in PARTY_GAMES else MAX_PLAYERS


def rounds_of(kind: int | str, players: int) -> int:
    """How many rounds the game has at a party of so many; 0 for as many as always."""
    if isinstance(kind, int):
        return X01_ROUNDS
    if kind in OPEN_GAMES:
        return max(OPEN_LEAST, min(OPEN_MOST, OPEN_VISITS // players))
    return (SHORT_ROUNDS if players > FEW else USUAL_ROUNDS).get(kind, 0)


def mixture(length: str, players: int, practised: bool) -> list[dict[str, Any]]:
    """The games of a party of so many players, who are all `practised` or not."""
    few = PRACTISED if practised else NEW
    kinds, more = TWO if players == MIN_PEOPLE else few if players <= FEW else MANY
    added = more[: LENGTHS[length] - len(kinds)]
    return [
        dict(one) if isinstance(one, dict) else {"game": one}
        for one in (*kinds[:-1], *added, kinds[-1])
    ]


def points_of(places: Sequence[int | None], worth: int = 1) -> list[int | None]:
    """The points of everybody for their places, None for whoever has none."""
    there = [place for place in places if place]
    points: list[int | None] = []
    for place in places:
        if not place:
            points.append(None)
            continue
        behind = sum(other > place for other in there)
        if len(there) <= FEW:
            # Also where all share the first place, it is one.
            behind = POINTS[place - 1] if behind or place == 1 else 0
        points.append(behind * worth)
    return points


@dataclass
class Player:
    """Somebody at the party: a player with a name, a guest without one, who goes by a
    number, or the bot."""

    name: str = ""
    number: int = 1
    bot: bool = False
    # The number of their first game, and the points that they begin with: None until then.
    since: int = 1
    start: int | None = 0
    gone: bool = False
    # The name that the bot had until somebody else needed it, for as long as the table of
    # the pause has to say so.
    was: str = ""

    @property
    def key(self) -> str:
        return self.name.casefold()

    def about(self) -> dict[str, Any]:
        """Who it is, for an event or a card."""
        about: dict[str, Any] = {"name": self.name or None}
        if self.bot:
            return {**about, "bot": True}
        return about if self.name else {**about, "guest": self.number}


@dataclass
class Game:
    """A game of the party. Its places and points go by the players of the party, also
    those who joined later."""

    kind: int | str
    out_mode: str | None = None
    state: str = NEXT
    # The throw for the first place, which brings no points.
    shootout: bool = False
    rounds: int = 0
    # Who throws after whom, by the players of the party.
    order: list[int] = field(default_factory=list)
    began: str | None = None
    ended: str | None = None
    places: list[int | None] = field(default_factory=list)
    points: list[int | None] = field(default_factory=list)

    @property
    def to_come(self) -> bool:
        return self.state in (NEXT, PLAYING)

    def seconds(self, players: int) -> float:
        """How long it takes so many, before anybody has thrown."""
        if self.shootout:
            rounds: float = 1
        elif isinstance(self.kind, int):
            rounds = min(X01_ROUNDS, 3 + self.kind / 60)
        elif self.kind in CRICKET_GAMES:
            rounds = CRICKET_ROUNDS
        else:
            rounds = rounds_of(self.kind, players) or ROUNDS[self.kind]
            rounds *= OPEN_SHARE if self.kind in OPEN_GAMES else 1
        return rounds * players * VISIT_SECONDS


WHO = vol.All(int, vol.Range(min=0))
WHOS = [WHO]
_PLAYER = vol.Schema(
    {
        "name": str,
        "number": vol.All(int, vol.Range(min=1, max=PARTY_PLAYERS)),
        "bot": bool,
        "since": WHO,
        "start": vol.Any(None, WHO),
        "gone": bool,
        "was": str,
    },
    required=True,
    extra=vol.REMOVE_EXTRA,
)
_GAME = vol.Schema(
    {
        "kind": vol.All(
            vol.Any(int, str), vol.Any(*GAMES, *CRICKET_GAMES, *PARTY_GAMES)
        ),
        "out_mode": vol.Any(None, str),
        "state": vol.In((NEXT, PLAYING, PLAYED, SKIPPED)),
        "shootout": bool,
        "rounds": WHO,
        "order": WHOS,
        "began": vol.Any(None, str),
        "ended": vol.Any(None, str),
        "places": [vol.Any(None, WHO)],
        "points": [vol.Any(None, WHO)],
    },
    required=True,
    extra=vol.REMOVE_EXTRA,
)


@dataclass
class Series:
    """A party that is being played, or that is over."""

    id: int
    started: str
    players: list[Player]
    games: list[Game]
    double_last: bool = True
    fair_start: bool = False
    pause: int = PAUSE
    # The level of the bot, whether it adapts to the players, and its mood; None without it.
    bot: dict[str, Any] | None = None
    # Whether the party has put everybody in its mood, which goes with it.
    mood: bool = False
    status: str = PLAYING
    # Whether somebody has begun something else on the board since: the party waits for
    # somebody to go on with it, without a clock.
    aside: bool = False
    # Who has which seat of the practice game, also behind those who play: a guest is known
    # by it, see Evening.guests.
    seats: list[int | None] = field(default_factory=list)
    # When the next game begins by itself; None while somebody has to start it.
    next_at: str | None = None
    winner: int | None = None
    ended: str | None = None

    @property
    def at(self) -> int | None:
        """The place in the list of the game on the board, or of the next one."""
        coming = (number for number, game in enumerate(self.games) if game.to_come)
        return next(coming, None)

    @property
    def current(self) -> Game | None:
        return None if self.at is None else self.games[self.at]

    @property
    def counted(self) -> list[Game]:
        """The games that bring points, without the throw for the first place."""
        return [game for game in self.games if not game.shootout]

    def number(self, game: Game | None) -> int:
        """Which one of them it is; the last one also stands for the throw after it."""
        counted = self.counted
        return counted.index(game) + 1 if game in counted else len(counted)

    def worth(self, game: Game) -> int:
        """How often its points count: a last game counts double, and there is none any
        more once somebody has left it out."""
        return 2 if self.double_last and self.counted[-1] is game else 1

    @property
    def goes_on(self) -> bool:
        """Whether a game is to come in which somebody can still sit down."""
        return any(game.state == NEXT for game in self.counted)

    def who(self, name: str) -> int:
        """Somebody who is there, by the name, or a guest by the number."""
        key = clean_name(name).casefold()
        for who, player in enumerate(self.players):
            called = player.key or str(player.number)
            if called == key and not player.bot and not player.gone:
                return who
        raise ActionRefused("not_in_party", name=name.strip())

    def people(self) -> list[int]:
        """Everybody who is there, without the bot."""
        return [
            who for who, one in enumerate(self.players) if not one.gone and not one.bot
        ]

    def bots(self) -> list[int]:
        return [who for who, one in enumerate(self.players) if one.bot]

    def points(self, who: int) -> int:
        """The points of a player: the table is always the sum of its games."""
        won = [game.points[who] for game in self.games if who < len(game.points)]
        return (self.players[who].start or 0) + sum(points or 0 for points in won)

    def wins(self, who: int) -> int:
        return sum(
            who < len(game.places) and game.places[who] == 1 for game in self.counted
        )

    def lineup(self, game: Game) -> list[int]:
        """Who plays a game, in the order in which they throw: everybody moves up by one,
        whoever is new sits down behind them, and the bot stays the last one. A game that
        begins anew begins as it did."""
        there = self.top() if game.shootout else self.people()
        order = game.order
        if not order:
            before = next((one.order for one in reversed(self.games) if one.order), [])
            order = [*before[1:], *before[:1]]
        order = [who for who in order if who in there]
        return [
            *order,
            *(who for who in there if who not in order),
            *(() if game.shootout else self.bots()),
        ]

    def top(self) -> list[int]:
        """Those with the most points, without the bot; of those who are level only the ones
        who are still there, if anybody is."""
        everybody = [who for who, one in enumerate(self.players) if not one.bot]
        most = max(map(self.points, everybody))
        level = [who for who in everybody if self.points(who) == most]
        return [who for who in level if not self.players[who].gone] or level

    def _rank(self, who: int) -> tuple[int, int, int]:
        """What decides who is ahead: the points, then the throw for the first place."""
        shots = [game.places for game in self.games if game.shootout and game.places]
        place = shots[-1][who] if shots and who < len(shots[-1]) else None
        return self.points(who), int(who == self.winner), -(place or len(self.players))

    def ranked(self) -> list[tuple[int, int]]:
        """Everybody with their place, the first one first. Who has won more games comes
        first of those who are level, and shares the place all the same."""
        ranks = [self._rank(who) for who in range(len(self.players))]
        places = [1 + sum(other > rank for other in ranks) for rank in ranks]
        order = sorted(
            range(len(ranks)), key=lambda who: (places[who], -self.wins(who), who)
        )
        return [(who, places[who]) for who in order]

    def podium(self) -> list[str]:
        """The names of the first three without the bot, for the host: he can call nobody
        without a name, and not two for one place."""
        ranked = [one for one in self.ranked() if not self.players[one[0]].bot]
        names: list[str] = []
        for who, place in ranked[: len(POINTS)] if self.winner is not None else ():
            shared = [other for _, other in ranked].count(place) > 1
            if shared or not self.players[who].name:
                break
            names.append(self.players[who].name)
        return names

    def table(self) -> list[dict[str, Any]]:
        """Everybody with their place, their points and what each game brought them."""
        return [
            {
                **self.players[who].about(),
                **({"was": was} if (was := self.players[who].was) else {}),
                "place": place,
                "points": self.points(who),
                "wins": self.wins(who),
                "start": self.players[who].start,
                "since": self.players[who].since,
                "gone": self.players[who].gone,
                "games": [
                    {"place": game.places[who], "points": game.points[who]}
                    if who < len(game.points) and game.points[who] is not None
                    else None
                    for game in self.counted
                ],
            }
            for who, place in self.ranked()
        ]

    def parted(self, who: int) -> tuple[str, dict[str, Any]]:
        """That somebody has gone home."""
        details = {**self.players[who].about(), "points": self.points(who)}
        return "party_player_left", {**details, "players": len(self.people())}

    def ends_at(self) -> str | None:
        """When the party is expected to end, by the pace of its games so far. Only stored
        times go in, so it changes with the party, and not with the clock."""
        game = self.current
        since = game and (game.began if self.status == PLAYING else self.next_at)
        if (begins := parse_moment(since)) is None:
            return None
        took, expected = 0.0, 0.0
        for one in self.games:
            if one.state == PLAYED and one.began and one.ended:
                lasted = datetime.fromisoformat(one.ended) - datetime.fromisoformat(
                    one.began
                )
                took += lasted.total_seconds()
                expected += one.seconds(len(one.order) + len(self.bots()))
        pace = min(SLOWEST, max(1 / SLOWEST, took / expected)) if expected else 1.0
        players = len(self.people()) + len(self.bots())
        coming = [one.seconds(players) for one in self.games if one.to_come]
        pauses = self.pause * (len(coming) - 1)
        return stamp(begins + timedelta(seconds=sum(coming) * pace + pauses))

    @classmethod
    def restored(cls, saved: object) -> Series | None:
        """A stored party; None for one that nobody could go on with."""
        try:
            data = _SERIES(saved)
        except vol.Invalid:
            return None
        series = cls(
            **{
                **data,
                "players": [Player(**player) for player in data["players"]],
                "games": [Game(**game) for game in data["games"]],
            }
        )
        named = [
            *(who for who in series.seats if who is not None),
            *(who for game in series.games for who in game.order),
            *([] if series.winner is None else [series.winner]),
        ]
        known = len(series.players)
        lists = [one for game in series.games for one in (game.places, game.points)]
        sound = (
            all(who < known for who in named)
            and all(len(one) <= known for one in lists)
            and len(series.seats) == PARTY_PLAYERS
            and len(series.bots()) <= 1
            and (series.status == FINISHED or series.current is not None)
        )
        return series if sound else None


_SERIES = vol.Schema(
    {
        "id": int,
        "started": str,
        "players": vol.All([_PLAYER], vol.Length(min=MIN_PEOPLE)),
        "games": vol.All([_GAME], vol.Length(min=1)),
        "double_last": bool,
        "fair_start": bool,
        "pause": vol.All(int, vol.Range(min=0, max=MAX_PAUSE)),
        "bot": vol.Any(
            None, {"level": int, "adapts": bool, "mood": vol.In(tuple(MOODS))}
        ),
        "mood": bool,
        "status": vol.In((PLAYING, WAITING, FINISHED)),
        "aside": bool,
        "seats": [vol.Any(None, WHO)],
        "next_at": vol.Any(None, str),
        "winner": vol.Any(None, WHO),
        "ended": vol.Any(None, str),
    },
    required=True,
    extra=vol.REMOVE_EXTRA,
)


@dataclass
class SeriesCheckpoint:
    """A party before it took the result of a game."""

    series: Series | None
    saved: dict[str, Any] | None


class SeriesDirector:
    """The party of a board. It sets the practice game up for each game and gives it the
    settings back that it had before, with the next match or the next change of one."""

    def __init__(self) -> None:
        self.series: Series | None = None
        self.saved: dict[str, Any] | None = None

    @property
    def running(self) -> bool:
        return self.series is not None and self.series.status != FINISHED

    @property
    def waiting(self) -> bool:
        return self.series is not None and self.series.status == WAITING

    def plays(self, practice: PracticeGame) -> bool:
        """Whether the match on the board is the game of the party, also one that is over
        already."""
        return self.running and practice.at_party

    def going(self) -> Series:
        """The party that goes on; an action that needs one is refused without it."""
        if self.series is None or not self.running:
            raise ActionRefused("no_party")
        return self.series

    # -- the list of the players and the games -------------------------------------

    def check_players(self, names: Sequence[str], bot: bool) -> list[str]:
        """The names of a new party, empty for guests; refused where it can't be one."""
        if not all(map(valid_name, names)):
            raise ActionRefused("invalid_player_name")
        players = [clean_name(name) for name in names]
        seen: set[str] = set()
        for name in filter(None, players):
            if name.casefold() in seen:
                raise ActionRefused("duplicate_player", name=name)
            seen.add(name.casefold())
        if not MIN_PEOPLE <= len(players) <= PARTY_PLAYERS - bot:
            raise ActionRefused(
                "party_players",
                count=str(len(players)),
                min=str(MIN_PEOPLE),
                max=str(PARTY_PLAYERS - bot),
            )
        return players

    @staticmethod
    def check_games(
        games: Sequence[dict[str, Any]], players: int, least: int = MIN_GAMES
    ) -> list[Game]:
        """The games of a list for so many players; refused with the one that is wrong."""
        if not least <= len(games) <= MAX_GAMES:
            raise ActionRefused(
                "party_games",
                count=str(len(games)),
                min=str(least),
                max=str(MAX_GAMES),
            )
        for game in games:
            kind = game["game"]
            if not valid_kind(kind):
                raise ActionRefused("party_game", game=str(kind))
            if players > seats_of(kind):
                raise ActionRefused(
                    "party_game_players",
                    game=str(kind),
                    count=str(players),
                    max=str(seats_of(kind)),
                )
        return [Game(game["game"], game.get("out_mode")) for game in games]

    def mixed(
        self, practice: PracticeGame, length: str, players: Sequence[str], bot: bool
    ) -> list[dict[str, Any]]:
        """The games for these players: easy ones unless all of them are used to darts."""
        averages = [practice.profiles.recent_average(name) for name in players]
        practised = all(average and average >= USED_TO_IT for average in averages)
        return mixture(length, len(players) + bot, practised)

    def start(
        self,
        practice: PracticeGame,
        now: datetime,
        players: list[str],
        games: list[Game],
        **options: Any,
    ) -> None:
        """The party begins, with its players and games checked before."""
        everybody = [Player(name, at) for at, name in enumerate(players, 1)]
        if options.get("bot"):
            everybody.append(Player(number=len(players) + 1, bot=True))
        seats: list[int | None] = [*range(len(everybody))]
        self.series = Series(
            id=int(now.timestamp()),
            started=stamp(now),
            players=everybody,
            games=games,
            seats=seats + [None] * (PARTY_PLAYERS - len(seats)),
            **options,
        )
        self.begin(practice, now)

    def started(self) -> tuple[str, dict[str, Any]]:
        series = self.going()
        return (
            "party_started",
            {
                "players": [player.about() for player in series.players],
                "games": [game.kind for game in series.games],
                "double_last": series.double_last,
                "pause": series.pause,
            },
        )

    # -- a game of it ----------------------------------------------------------------

    def begin(self, practice: PracticeGame, now: datetime) -> None:
        """The next game begins, or the one that somebody broke off begins anew."""
        series = self.going()
        game = series.current
        assert game is not None
        if self.saved is None:
            # As the party begins, or what somebody has chosen for another match since.
            self.saved = practice.resume or practice.settings()
        lineup = series.lineup(game)
        new = [who for who in lineup if series.players[who].start is None]
        last = min((series.points(who) for who in lineup if who not in new), default=0)
        for who in new:
            series.players[who].start = last
        self._sit(practice, lineup)
        people = [who for who in lineup if not series.players[who].bot]
        game.order, game.state, game.began = people, PLAYING, stamp(now)
        game.rounds = 1 if game.shootout else rounds_of(game.kind, len(lineup))
        series.status, series.aside, series.next_at = PLAYING, False, None
        self._rules(practice, game, lineup)
        practice.hold = False
        for who in series.bots():
            series.players[who].was = ""
            if series.players[who].name:
                practice.bot_names.back(series.players[who].name)
        practice.play_at_party(
            game.kind,
            len(people),
            len(lineup) > len(people),
            0 if isinstance(game.kind, int) else game.rounds,
            [series.players[who].number for who in lineup],
        )

    def _rules(self, practice: PracticeGame, game: Game, lineup: list[int]) -> None:
        """What holds in it: the rules of the board, in one leg, without a throw at the
        bull for who begins, as the party says that."""
        series = self.going()
        saved = self.saved
        assert saved is not None
        practice.resume = None
        for rule in (*MATCH_RULES, *X01_RULES):
            setattr(practice, rule, saved[rule])
        practice.out_mode_next = None
        practice.bull_off, practice.draws = False, False
        practice.out_mode = game.out_mode or practice.out_mode
        if isinstance(game.kind, int):
            practice.max_rounds = X01_ROUNDS
        practice.legs_to_win = practice.sets_to_win = 1
        bot = series.bot or {"level": 0, "adapts": False, "mood": practice.rival.mood}
        practice.bot_level, practice.bot_adapts = bot["level"], bot["adapts"]
        practice.rival.mood = bot["mood"]
        starts = [0] * MAX_PLAYERS
        if series.fair_start and isinstance(game.kind, int):
            known = [self._average(practice, series.players[who]) for who in lineup]
            fair = fair_starts(game.kind, known)
            starts[: len(fair)] = fair
        practice.starts = starts

    def _out_mode(self, practice: PracticeGame, game: Game) -> str | None:
        """How the last dart of the game has to land; None for one without such a rule."""
        if not (isinstance(game.kind, int) or game.kind == "gotcha"):
            return None
        rules = self.saved or practice.resume or practice.settings()
        return game.out_mode or rules["out_mode"]

    def _average(self, practice: PracticeGame, player: Player) -> float | None:
        """How well somebody plays, for a fair start; the level of the bot is its average."""
        if player.bot:
            return None if practice.bot_adapts else float(practice.bot_level)
        return practice.profiles.recent_average(player.name)

    def _sit(self, practice: PracticeGame, lineup: list[int]) -> None:
        """They take their seats, in which a guest is known, and nobody else the seat of a
        guest who has gone home."""
        series = self.going()
        for who in lineup:
            if who not in series.seats:
                free = next(
                    at for at, one in enumerate(series.seats) if one not in lineup
                )
                for guests in (practice.evening.guests, practice.nicknames.guests):
                    guests.pop(free, None)
                series.seats[free] = who
        order = [series.seats.index(who) for who in lineup]
        order += [at for at in range(PARTY_PLAYERS) if at not in order]
        practice.seat_anew()
        practice._sit(order)
        series.seats = [series.seats[at] for at in order]
        names = [
            "" if player.bot else player.name
            for player in (series.players[who] for who in lineup)
        ]
        practice.names = names + [""] * (PARTY_PLAYERS - len(names))

    @property
    def holds(self) -> bool:
        """Whether darts count for nothing now: in the pause, unless somebody has begun
        something else."""
        return self.waiting and not self.going().aside

    @staticmethod
    def _is_empty(practice: PracticeGame) -> bool:
        """Whether nothing is being played: neither a game nor a drill."""
        return practice.kind is None and practice.drill is None

    def follow(self, practice: PracticeGame) -> None:
        """After every step of the board. A guest who got a name there has it at the party
        as well, and so has the bot. Another setting begins the match on the board anew, as
        one of its own: in the pause, it makes way for the party until its first dart, as
        for a tournament."""
        series = self.series
        if series is None or not self.running:
            return
        if practice.at_party:
            for seat, who in zip(practice.seats_taken, series.seats, strict=False):
                assert who is not None
                player, name = series.players[who], seat.name or ""
                if seat.bot:
                    name = practice.bot_name or ""
                    player.was = player.name if player.name != name else player.was
                player.name = name
            return
        idle = practice.fresh or self._is_empty(practice)
        if series.status == PLAYING or not (series.aside or idle):
            self._waits_aside(practice)

    def _waits_aside(self, practice: PracticeGame) -> None:
        """The party waits until somebody goes on with it, and its game begins anew then."""
        series = self.going()
        if series.status == PLAYING:
            assert series.current is not None
            series.current.state = NEXT
        practice.hold = False
        series.status, series.aside, series.next_at = WAITING, True, None

    def steps_aside(self, practice: PracticeGame) -> None:
        """Somebody starts another game, with the settings from before the party. Those that
        they choose now are theirs from then on, also once the party is over."""
        if self.running:
            self._gives_back(practice)
            self._waits_aside(practice)

    def booked(
        self, practice: PracticeGame, now: datetime
    ) -> list[tuple[str, dict[str, Any]]]:
        """The result of its game, which the practice game just booked."""
        series = self.series
        if series is None or series.status != PLAYING:
            return []
        game = series.current
        assert game is not None
        if not practice.at_party or not practice.over:
            return []
        self.follow(practice)
        places: list[int | None] = [None] * len(series.players)
        for who, place in zip(series.seats, practice.places(), strict=False):
            assert who is not None
            places[who] = place
        worth = series.worth(game)
        game.state, game.ended, game.places = PLAYED, stamp(now), places
        game.points = [None] * len(places)
        if game.shootout:
            series.winner = places.index(1)
            return self.finish(practice, now)
        game.points = points_of(places, worth)
        number, of = series.number(game), len(series.counted)
        ends = self._goes_on(practice, now)
        table = [
            {
                **series.players[who].about(),
                "place": place,
                "points": series.points(who),
            }
            for who, place in series.ranked()
        ]
        coming = series.current
        result = {
            "game": game.kind,
            "number": number,
            "of": of,
            "double": worth > 1,
            "places": [
                {
                    **series.players[who].about(),
                    "place": place,
                    "points": game.points[who],
                }
                for place, who in sorted(
                    (place, who) for who, place in enumerate(places) if place
                )
            ],
            "table": table,
            "next": coming and coming.kind,
            "shootout": bool(coming and coming.shootout),
            "next_at": series.next_at,
        }
        return [("party_game_finished", result), *ends]

    def _goes_on(
        self, practice: PracticeGame, now: datetime
    ) -> list[tuple[str, dict[str, Any]]]:
        """After a game: the pause before the next one, or before the throw of those who
        are level at the top, or the end of the party."""
        series = self.going()
        if series.current is None:
            if not any(game.state == PLAYED for game in series.games):
                self.stop(practice)
                return []
            top = series.top()
            if len(top) > 1 and not series.players[top[0]].gone:
                series.games.append(Game("count_up", shootout=True))
            else:
                series.winner = top[0] if len(top) == 1 else None
                return self.finish(practice, now)
        series.status = WAITING
        self._waits(now)
        practice.hold = True
        return []

    def _waits(self, now: datetime) -> None:
        """The pause begins; one without an end waits for somebody."""
        series = self.going()
        pause = timedelta(seconds=series.pause)
        series.next_at = stamp(now + pause) if series.pause else None

    def finish(
        self, practice: PracticeGame, now: datetime
    ) -> list[tuple[str, dict[str, Any]]]:
        """The party is over, and the settings from before it come back."""
        series = self.going()
        series.status, series.ended, series.next_at = FINISHED, stamp(now), None
        self.hand_back(practice)
        winner = series.winner
        return [
            (
                "party_finished",
                {
                    "winner": None
                    if winner is None
                    else series.players[winner].name or None,
                    "winners": [
                        series.players[who].about()
                        for who in (series.top() if winner is None else [winner])
                    ],
                    "podium": series.podium(),
                    "games": sum(game.state == PLAYED for game in series.counted),
                    "table": series.table(),
                },
            )
        ]

    def hand_back(self, practice: PracticeGame) -> None:
        """The board is its own again, with the settings from before the party."""
        practice.hold = False
        self._gives_back(practice)

    def _gives_back(self, practice: PracticeGame) -> None:
        if self.saved is not None:
            practice.resume, self.saved = self.saved, None

    def stop(self, practice: PracticeGame) -> None:
        """The party just stops, without a winner. A game of it that is on the board goes on
        as a match of its own."""
        if self.series is None:
            raise ActionRefused("no_party")
        self.series = None
        self.hand_back(practice)

    def end(
        self, practice: PracticeGame, now: datetime
    ) -> list[tuple[str, dict[str, Any]]]:
        """The party is over with the table as it is; the game on the board counts for
        nobody. Without a game that was played, nobody has won anything."""
        series = self.going()
        self._breaks_off(practice)
        for game in series.games:
            game.state = SKIPPED if game.to_come else game.state
        if not any(game.state == PLAYED for game in series.games):
            self.stop(practice)
            return []
        top = series.top()
        series.winner = top[0] if len(top) == 1 else None
        if self._is_empty(practice):
            # The board is still its own, for whoever comes to see who won, until the next
            # match begins.
            practice.party_serial = practice.serial
        return self.finish(practice, now)

    @staticmethod
    def _breaks_off(practice: PracticeGame) -> None:
        if practice.at_party and not practice.over:
            practice.play(0)

    def skip(
        self, practice: PracticeGame, now: datetime
    ) -> list[tuple[str, dict[str, Any]]]:
        """The game on the board, or the next one, is left out and brings nobody points."""
        series = self.going()
        game = series.current
        assert game is not None
        if game.shootout:
            # Nobody wants to throw for it: they share the first place.
            return self.end(practice, now)
        self._breaks_off(practice)
        game.state = SKIPPED
        return self._goes_on(practice, now)

    # -- who comes and who goes --------------------------------------------------------

    def unseated(self, practice: PracticeGame) -> list[str]:
        """The names of those at the party who have no seat in its game on the board: they wait
        for the next one, or have gone home and may come back. Nobody else gets them."""
        series = self.series
        if series is None or not self.plays(practice):
            return []
        seated = series.seats[: len(practice.players)]
        return [
            one.name
            for who, one in enumerate(series.players)
            if one.name and not one.bot and who not in seated
        ]

    def seat_of(self, practice: PracticeGame, who: int) -> int | None:
        """The seat of a player in the game on the board, if they are still in it."""
        series = self.series
        assert series is not None
        if series.status != PLAYING or practice.over or who not in series.seats:
            return None
        seat = series.seats.index(who)
        inside = seat < len(practice.players) and seat not in practice.gone
        return seat if inside else None

    def left(self, practice: PracticeGame, who: int, seat: int | None) -> None:
        """Somebody has gone home, out of the seat of the game on the board, which the
        practice game knows of already: there, all behind them have moved up."""
        series = self.series
        assert series is not None
        series.players[who].gone = True
        if seat is not None and seat not in practice.gone:
            series.seats.insert(len(practice.players), series.seats.pop(seat))

    @property
    def alone(self) -> bool:
        """Whether too few are left to go on: for a party, or for the throw for the first
        place."""
        series = self.going()
        throws = series.current is not None and series.current.shootout
        return len(series.top() if throws else series.people()) < MIN_PEOPLE

    def join(self, name: str, now: datetime) -> list[tuple[str, dict[str, Any]]]:
        """Somebody joins from the next game on, or is back. Where that makes too many for a
        game to come, a party game takes its place. The bot counts for nobody: it takes
        another name where somebody comes by its own."""
        series = self.going()
        if not valid_name(name):
            raise ActionRefused("invalid_player_name")
        name = clean_name(name)
        people = [one for one in series.players if name and not one.bot]
        player = next((one for one in people if one.key == name.casefold()), None)
        if player and not player.gone:
            raise ActionRefused("in_party", name=name)
        if not series.goes_on:
            raise ActionRefused("party_last_game")
        count = len(series.people()) + len(series.bots()) + 1
        if count > PARTY_PLAYERS:
            raise ActionRefused("party_full", max=str(PARTY_PLAYERS))
        at = series.at
        assert at is not None
        first = at + (2 if series.status == PLAYING else 1)
        if player:
            player.gone = False
        else:
            taken = {one.number for one in series.players}
            here = {one.number for one in series.players if not one.gone}
            numbers = range(1, PARTY_PLAYERS + 1)
            free = [number for number in numbers if number not in taken]
            free += [number for number in numbers if number not in here]
            player = Player(name, free[0], since=first, start=None)
            series.players.append(player)
        games = self._make_room(count)
        joined = {**player.about(), "from": max(player.since, first)}
        joined["players"] = len(series.people())
        return [("party_player_joined", {**joined, "games": games})]

    def _make_room(self, players: int) -> list[int | str]:
        """The games to come take so many, or give way to one that does; which they are."""
        series = self.going()
        coming = [game for game in series.games if game.state == NEXT]
        used = {game.kind for game in series.games}
        spare = [kind for part in MANY for kind in part if kind not in used]
        for game in coming:
            if players > seats_of(game.kind):
                game.kind = spare.pop(0) if spare else MANY[0][0]
                game.out_mode = None
        return [game.kind for game in coming]

    def change(
        self,
        now: datetime,
        games: Sequence[dict[str, Any]] | None = None,
        pause: int | None = None,
        wait: bool | None = None,
        double_last: bool | None = None,
    ) -> None:
        """Another list of the games to come, another pause, or a pause that waits for
        somebody, or goes on from now."""
        series = self.going()
        if games is not None:
            if series.current is not None and series.current.shootout:
                raise ActionRefused("party_shootout")
            players = len(series.people()) + len(series.bots())
            coming = self.check_games(games, players, least=1)
            begun = [game for game in series.games if game.state != NEXT]
            series.games = [*begun, *coming]
        if double_last is not None:
            series.double_last = double_last
        if pause is not None:
            series.pause = pause
        if self.holds and (pause is not None or wait is not None):
            self._waits(now)
            if wait:
                series.next_at = None
            elif wait is False and not series.pause:
                series.next_at = stamp(now)

    # -- the names -----------------------------------------------------------------------

    def entrants(self) -> list[str]:
        """The names of everybody at the party that goes on."""
        series = self.series
        if series is None or not self.running:
            return []
        return [one.name for one in series.players if one.name and not one.bot]

    def check(self, name: str) -> None:
        """Nobody at the party can be deleted or renamed until it is over."""
        key = clean_name(name).casefold()
        if any(player.casefold() == key for player in self.entrants()):
            raise ActionRefused("player_in_party", name=name.strip())

    def forget(self, name: str) -> None:
        """A deleted player leaves a party that is over without a name."""
        self.rename(name, "")

    def rename(self, name: str, new_name: str) -> None:
        self.check(name)
        key = clean_name(name).casefold()
        for player in self.series.players if self.series else ():
            if player.key == key and not player.bot:
                player.name = new_name
        if self.saved:
            self.saved["names"] = renamed_slots(
                self.saved["names"], (name, new_name or name), new_name
            )

    # -- the clock and the store -----------------------------------------------------------

    def due(self, now: datetime) -> bool:
        """Whether the pause before the next game is over."""
        at = parse_moment(self.series and self.series.next_at)
        return at is not None and at <= now

    def silent(self, darts: Iterable[datetime | None]) -> datetime | None:
        """When a party that nobody goes on with ends, as the evening does."""
        series = self.series
        if series is None or not self.running:
            return None
        begun = [parse_moment(game.began) for game in series.games]
        last = [parse_moment(series.started), *begun, *darts]
        return max(at for at in last if at and at.tzinfo) + QUIET

    def next_at(self, darts: Iterable[datetime | None]) -> datetime | None:
        """When something happens to the party without a dart."""
        ends = self.silent(darts)
        begins = parse_moment(self.series.next_at) if self.series else None
        return min(filter(None, (begins, ends)), default=None)

    def tour(self) -> Tour:
        """What the host has to know while the party goes on: that nobody has to be asked
        for one more game."""
        series = self.series
        if series is None or not self.waiting:
            return Tour()
        return Tour(runs=True, until=parse_moment(series.next_at))

    def checkpoint(self) -> SeriesCheckpoint:
        return SeriesCheckpoint(copy.deepcopy(self.series), self.saved)

    def standing(self) -> dict[str, Any] | None:
        """The party as it stands, without its clock: what tells whether anything but that
        has changed since."""
        clock = {"next_at": None, "pause": 0}
        return {**asdict(self.series), **clock} if self.series else None

    def rewind(self, checkpoint: SeriesCheckpoint) -> None:
        """Back to before the result, as when nobody had won the game."""
        self.series, self.saved = checkpoint.series, checkpoint.saved

    def stored(self) -> dict[str, Any] | None:
        if self.series is None:
            return None
        return {
            **asdict(self.series),
            "saved": copy.deepcopy(self.saved) if self.saved else None,
        }

    def restore(self, saved: object, now: datetime) -> None:
        """The party as stored. The settings from before it come back also where nobody can go
        on with it, as after a step back to an older version."""
        self.series = Series.restored(saved)
        stored = saved if isinstance(saved, dict) else {}
        self.saved = valid_settings(stored.get("saved"))
        at = parse_moment(self.series and self.series.next_at)
        if self.series and (at is None or now - at > LATE):
            self.series.next_at = None

    @property
    def state(self) -> str:
        return self.series.status if self.series else IDLE

    def snapshot(self, practice: PracticeGame) -> dict[str, Any]:
        """The party for the sensor and the cards."""
        series = self.series
        if series is None:
            return {}
        game = series.current
        lineup = series.lineup(game) if game and self.running else []
        first = series.players[lineup[0]].about() if lineup else None
        return {
            "id": series.id,
            "games": [
                {
                    "game": one.kind,
                    "out_mode": one.out_mode,
                    "state": one.state,
                    "double": series.worth(one) > 1,
                }
                for one in series.counted
            ],
            "number": series.number(game),
            "of": len(series.counted),
            "table": series.table(),
            "game": game and game.kind,
            "out_mode": game and self._out_mode(practice, game),
            "shootout": bool(game and game.shootout),
            "begins": first,
            "pause": series.pause,
            "double_last": series.double_last,
            "next_at": series.next_at,
            "ends_at": series.ends_at(),
            "winner": None
            if series.winner is None
            else series.players[series.winner].about(),
            "podium": series.podium() if series.status == FINISHED else [],
            # Whether the match on the board is one of its games, also the last one, or waits
            # for the next: somebody can begin another one meanwhile.
            "on_board": practice.at_party or self.holds,
        }
