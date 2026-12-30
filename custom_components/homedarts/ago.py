"""How long ago an evening was, in the words of the host: "last Friday", "in October".

A line has one place for all of them, and they fit it wherever it stands. Each is true for
everybody who hears it: an evening belongs to the day on which it began, so a match after
midnight is one of the day before, until six o'clock. Whoever still plays after midnight
may call that day today or yesterday; what isn't the same for both is not said at all, and
neither is what no words fit, such as eight days on a Monday.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

# Until this hour, a day is still the evening before.
MORNING = 6
WEEK = 7
# "Last Friday" is so many days ago at most, and "three weeks ago" up to so many weeks, give
# or take so many days. After that, it is the month, for so many months: a year ago, it has
# the name of this one.
WEEKDAYS, WEEKS, ABOUT = 6, range(2, 9), 3
MONTHS = range(1, 11)
LONG = timedelta(days=60)
# The days until a month has the same name again, whatever day it is.
YEAR = 330

DAYS = (
    *("monday", "tuesday", "wednesday", "thursday"),
    *("friday", "saturday", "sunday"),
)
NAMES_OF_MONTHS = (
    *("january", "february", "march", "april", "may", "june"),
    *("july", "august", "september", "october", "november", "december"),
)
YESTERDAY, LAST_WEEK = "yesterday", "week"
KEYS = (
    YESTERDAY,
    *DAYS,
    LAST_WEEK,
    *(f"weeks_{weeks}" for weeks in WEEKS),
    *NAMES_OF_MONTHS,
)


def _words(
    yesterday: str, day: str, days: str, week: str, ago: str, numbers: str, months: str
) -> dict[str, str]:
    """All of them in a language, from its patterns and its names."""
    return dict(
        zip(
            KEYS,
            (
                yesterday,
                *(day.format(one) for one in days.split()),
                week,
                *(ago.format(one) for one in numbers.split()),
                *months.split(","),
            ),
            strict=True,
        )
    )


def _in(before: str, months: str) -> str:
    return ",".join(f"{before} {month}" for month in months.split())


WORDS = {
    "pl": dict(
        zip(
            KEYS,
            (
                "wczoraj",
                "w poniedziałek",
                "we wtorek",
                "w środę",
                "w czwartek",
                "w piątek",
                "w sobotę",
                "w niedzielę",
                "tydzień temu",
                "dwa tygodnie temu",
                "trzy tygodnie temu",
                "cztery tygodnie temu",
                "pięć tygodni temu",
                "sześć tygodni temu",
                "siedem tygodni temu",
                "osiem tygodni temu",
                "w styczniu",
                "w lutym",
                "w marcu",
                "w kwietniu",
                "w maju",
                "w czerwcu",
                "w lipcu",
                "w sierpniu",
                "we wrześniu",
                "w październiku",
                "w listopadzie",
                "w grudniu",
            ),
            strict=True,
        )
    ),
    "de": _words(
        "gestern",
        "letzten {}",
        "Montag Dienstag Mittwoch Donnerstag Freitag Samstag Sonntag",
        "letzte Woche",
        "vor {} Wochen",
        "zwei drei vier fünf sechs sieben acht",
        _in(
            "im",
            "Januar Februar März April Mai Juni Juli August September Oktober"
            " November Dezember",
        ),
    ),
    "en": _words(
        "yesterday",
        "last {}",
        "Monday Tuesday Wednesday Thursday Friday Saturday Sunday",
        "last week",
        "{} weeks ago",
        "two three four five six seven eight",
        _in(
            "in",
            "January February March April May June July August September October"
            " November December",
        ),
    ),
    "nl": _words(
        "gisteren",
        "afgelopen {}",
        "maandag dinsdag woensdag donderdag vrijdag zaterdag zondag",
        "vorige week",
        "{} weken geleden",
        "twee drie vier vijf zes zeven acht",
        _in(
            "in",
            "januari februari maart april mei juni juli augustus september oktober"
            " november december",
        ),
    ),
    "fr": _words(
        "hier",
        "{} dernier",
        "lundi mardi mercredi jeudi vendredi samedi dimanche",
        "la semaine dernière",
        "il y a {} semaines",
        "deux trois quatre cinq six sept huit",
        _in(
            "en",
            "janvier février mars avril mai juin juillet août septembre octobre"
            " novembre décembre",
        ),
    ),
    "es": _words(
        "ayer",
        "el {} pasado",
        "lunes martes miércoles jueves viernes sábado domingo",
        "la semana pasada",
        "hace {} semanas",
        "dos tres cuatro cinco seis siete ocho",
        _in(
            "en",
            "enero febrero marzo abril mayo junio julio agosto septiembre octubre"
            " noviembre diciembre",
        ),
    ),
}


def evening_of(then: datetime, now: datetime) -> date:
    """The day of the evening to which a moment belongs, where the clock says `now`."""
    local = then.astimezone(now.tzinfo)
    return local.date() - timedelta(days=local.hour < MORNING)


def ago(then: datetime, now: datetime) -> str | None:
    """The words, by their key, for an evening that this moment belongs to; None where there
    are none, or not the same ones for everybody."""
    day = evening_of(then, now)
    [*found] = {_between(day, today) for today in (evening_of(now, now), now.date())}
    return found[0] if len(found) == 1 else None


def _between(day: date, today: date) -> str | None:
    days = (today - day).days
    if days < 1:
        return None
    if days == 1:
        return YESTERDAY
    if days <= WEEKDAYS:
        return DAYS[day.weekday()]
    weeks = (_monday(today) - _monday(day)).days // WEEK
    if weeks == 1:
        return LAST_WEEK
    if weeks in WEEKS and abs(days - WEEK * weeks) <= ABOUT:
        return f"weeks_{weeks}"
    months = 12 * (today.year - day.year) + today.month - day.month
    if today - day >= LONG and months in MONTHS:
        return NAMES_OF_MONTHS[day.month - 1]
    return None


def may_mean(words: str, then: datetime, now: datetime) -> bool:
    """Whether somebody can take these words for this evening as well: "last Monday" for the
    one of last week, and seventeen days for two weeks."""
    day = evening_of(then, now)
    return any(
        _covers(words, day, today) for today in (evening_of(now, now), now.date())
    )


def _covers(words: str, day: date, today: date) -> bool:
    days = (today - day).days
    if words == YESTERDAY:
        return days == 1
    if words in DAYS:
        return 0 < days < 2 * WEEK and DAYS[day.weekday()] == words
    if words == LAST_WEEK:
        return _monday(today) - _monday(day) == timedelta(days=WEEK) or (
            abs(days - WEEK) <= ABOUT
        )
    if words in NAMES_OF_MONTHS:
        return NAMES_OF_MONTHS[day.month - 1] == words and days < YEAR
    return abs(days - WEEK * int(words.partition("_")[2])) <= ABOUT


def _monday(day: date) -> date:
    return day - timedelta(days=day.weekday())


def said_where(words: str, before: str) -> str:
    """The words as they are written after what stands `before` them: with a capital where a
    sentence begins."""
    begins = not before.rstrip(" ¡¿") or before.rstrip(" ¡¿")[-1] in ".!?…"
    return words[:1].upper() + words[1:] if begins else words
