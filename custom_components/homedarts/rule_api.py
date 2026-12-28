"""The house rules of a board for the page "Sound & show" and for the scoreboards that say
them, see house_rules.py and rule_voice.py.

Everybody who may control the board writes them, unless an administrator keeps what holds
for good to the administrators, as with the other choices of that page. While children play
along, only an administrator says which of somebody's own rules are for them, and nobody else
reads the others.
"""

from __future__ import annotations

import base64
from dataclasses import asdict, replace
from functools import partial
from typing import TYPE_CHECKING, Any

from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError

from .calls import speaks
from .const import DOMAIN
from .games_coordinator import AutodartsGamesCoordinator
from .house_rules import (
    EVENTS,
    FIRST,
    LONGEST,
    MOST_POINTS,
    MOST_RULES,
    NUMBERED,
    READY,
    Rule,
    TooManyRulesError,
    are_a_rule,
    clean_words,
)
from .pack_use import async_is_voice_of
from .rule_voice import (
    Yes,
    async_ask_price,
    async_lacks,
    async_own,
    async_record,
    async_sounds,
    async_terms,
    sentences_of,
)
from .speaker_sounds import sounds_of
from .speakers import speakers_of
from .voice_recorder import async_reason, keep_up
from .websocket import LANGUAGE, PACK, controls_board, entry_of, may_control, no_board

if TYPE_CHECKING:
    # As in websocket.py.
    import probatio as vol
else:
    import voluptuous as vol

# The errors by which a page knows what to say: of a rule that can't be kept, and of a price
# that has risen since somebody saw it.
TOO_MANY, NO_RULE, DEARER = "too_many_rules", "no_rule", "dearer"
_NUMBER = vol.All(int, vol.Range(min=1))


@callback
def async_setup_rules(hass: HomeAssistant) -> None:
    for command in (ws_rules, ws_keep, ws_remove, ws_sound, ws_record, ws_voice):
        websocket_api.async_register_command(hass, command)


@callback
def _loaded(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> AutodartsGamesCoordinator | None:
    """The board, None once the error is told."""
    entry = entry_of(hass, msg["device_id"])
    if entry and entry.state is ConfigEntryState.LOADED and entry.runtime_data.local:
        board: AutodartsGamesCoordinator = entry.runtime_data.local
        return board
    no_board(connection, msg)
    return None


@callback
def _writes(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> AutodartsGamesCoordinator | None:
    """The board, for somebody who may write its rules."""
    board = _loaded(hass, connection, msg)
    if board is None or not controls_board(hass, connection, msg, board.board_id):
        return None
    if board.games.household.everybody or connection.user.is_admin:
        return board
    connection.send_error(
        msg["id"],
        websocket_api.ERR_UNAUTHORIZED,
        "Only an administrator changes that",
    )
    return None


@callback
def _hidden(
    board: AutodartsGamesCoordinator,
    connection: websocket_api.ActiveConnection,
    rule: Rule,
) -> bool:
    """Whether a rule is none for whoever asks, as children play along."""
    nice = board.games.sayings.nice and not connection.user.is_admin
    return nice and rule.kids is None


async def async_pays(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    board: AutodartsGamesCoordinator,
    pack: str | None,
) -> bool:
    """Whether somebody may have a voice that costs something say a rule, or the report of an
    evening: whoever may write a rule, and only in the voice of the caller of this board."""
    writes = board.games.household.everybody or connection.user.is_admin
    may = writes and may_control(hass, connection.user, board.board_id)
    return bool(may and pack and await async_is_voice_of(hass, board, pack))


async def _told(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
    board: AutodartsGamesCoordinator,
    number: int | None = None,
) -> None:
    """The rules of a board for its page, with the `number` of one that was just kept."""
    language, rules = speaks(msg["language"]), board.games.house_rules
    every = rules.rules.values()
    seen = [rule for rule in every if not _hidden(board, connection, rule)]
    lacks = await async_lacks(hass, msg.get("pack"), seen)
    connection.send_result(
        msg["id"],
        {
            "language": language,
            "nice": board.games.sayings.nice,
            "rules": [
                {
                    **asdict(rule),
                    "own": bool(rule.own),
                    # What it costs in the voice of the caller, in characters, as far as
                    # that hasn't said it yet.
                    "lacks": lacks.each.get(rule.number, 0),
                }
                for rule in seen
            ],
            # And what those cost that one tap has it say, the room that there is for them,
            # and why it isn't more.
            "lacks": lacks.together,
            "fits": lacks.fits,
            "room": lacks.room,
            "why": lacks.why,
            "more": len(rules.rules) - len(seen),
            "number": number,
            "ready": [asdict(one) for one in READY[language].values()],
            "first": FIRST,
            "most": MOST_RULES,
            "longest": LONGEST,
            "voice": await async_terms(hass, msg.get("pack"), language),
        },
    )


_ASKS: dict[str | vol.Marker, Any] = {
    vol.Required("device_id"): str,
    # That of the page, in which a rule is written.
    vol.Required("language"): LANGUAGE,
    # The voice of the caller there.
    vol.Optional("pack"): PACK,
}


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/house_rules", **_ASKS}
)
@websocket_api.async_response
async def ws_rules(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """The rules of a board, those that are ready to take, and what the voice of the caller
    may still say of them. While children play along, an administrator alone reads the rules
    that aren't for them; everybody else hears how many there are."""
    if board := _loaded(hass, connection, msg):
        await _told(hass, connection, msg, board)


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/keep_house_rule",
        **_ASKS,
        # One that is there already. What isn't named of it stays as it is.
        vol.Optional("number"): _NUMBER,
        # A ready one by its name, or what it is about and its words.
        vol.Exclusive("ready", "words"): str,
        vol.Exclusive("text", "words"): vol.All(str, vol.Length(max=4 * LONGEST)),
        vol.Optional("event"): vol.In(EVENTS),
        vol.Optional("points"): vol.All(int, vol.Range(min=0, max=MOST_POINTS)),
        # Whether it holds while children play along, too.
        vol.Optional("children"): bool,
        vol.Optional("on"): bool,
        # What a character costs by the page: nobody pays more than that.
        vol.Optional("price"): vol.All(vol.Any(int, float), vol.Range(min=0)),
    }
)
@websocket_api.async_response
async def ws_keep(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Keep a rule, a new one or one with other words, or switch one off and on. The voice of
    the caller says what it lacks of it, and the answer doesn't wait for that. The answer is
    that of the rules."""
    if (board := _writes(hass, connection, msg)) is None:
        return
    rules, number = board.games.house_rules.rules, msg.get("number")
    before = rules.get(number) if number else None
    if (number and before is None) or (before and _hidden(board, connection, before)):
        connection.send_error(msg["id"], NO_RULE, "No such rule")
        return
    locked = board.games.sayings.nice and not connection.user.is_admin
    rule = _wanted(msg, before, locked)
    if rule is None:
        connection.send_error(
            msg["id"], websocket_api.ERR_INVALID_FORMAT, "This is no rule"
        )
        return
    if before is None:
        # A second tap on the same one makes no second rule.
        same = next((one for one in rules.values() if _is_same(one, rule)), None)
        if same:
            # Whoever can't see one that is off doesn't switch it on without knowing it.
            hidden = _hidden(board, connection, same)
            rule = replace(
                same,
                kids=rule.kids or same.kids,
                ready=rule.ready or same.ready,
                on=msg.get("on", same.on or not hidden),
            )
    try:
        there = rules.get(rule.number) == rule
        kept = rule if there else await board.async_keep_rule(rule)
    except TooManyRulesError:
        connection.send_error(msg["id"], TOO_MANY, f"There are {MOST_RULES} rules")
        return
    if kept.on:
        pack = msg.get("pack")
        pays = await async_pays(hass, connection, board, pack)
        yes = Yes(msg.get("price")) if pays else None
        hass.async_create_background_task(
            async_record(
                hass,
                pack,
                kept,
                kept.for_a_voice,
                yes,
                partial(rules.get, kept.number),
            ),
            f"{DOMAIN} house rule",
        )
    _forget(hass, before, kept)
    await _told(hass, connection, msg, board, kept.number)


@callback
def _forget(hass: HomeAssistant, before: Rule | None, now: Rule | None) -> None:
    """Let the sounds go that a rule has no use for any more."""
    left = sentences_of(now) if now else []
    if before and not set(sentences_of(before)) <= set(left):
        keep_up(hass)


def _is_same(one: Rule, other: Rule) -> bool:
    return (one.event, one.points, one.text) == (other.event, other.points, other.text)


def _wanted(msg: dict[str, Any], before: Rule | None, locked: bool) -> Rule | None:
    """The rule that somebody wants, None where it is none. While children play along, it is
    `locked` whether an own one is for them, for everybody but an administrator."""
    language = speaks(msg["language"])
    if "ready" in msg:
        ready = READY[language].get(msg["ready"])
        if ready is None:
            return None
        about = before or Rule(0, ready.event, "", language)
        rule = replace(
            about,
            event=ready.event,
            points=None if ready.event not in NUMBERED else about.points,
            text=ready.say,
            kids=ready.kids or ready.say,
            language=language,
            ready=ready.id,
        )
    elif "text" in msg:
        text = clean_words(msg["text"])
        about = before or Rule(0, "", "", language)
        same = text == about.text
        rule = about if same else replace(about, text=text, language=language)
        if not same:
            # Whoever writes other words says anew whether they are for children.
            rule = replace(rule, kids=None, ready=None)
    elif before:
        rule = before
    else:
        return None
    rule = replace(
        rule,
        event=msg.get("event", rule.event),
        points=msg.get("points", rule.points),
        on=msg.get("on", True if before is None else before.on),
    )
    if rule.event not in NUMBERED:
        rule = replace(rule, points=None)
    if "children" in msg and rule.ready is None and not locked:
        rule = replace(rule, kids=rule.text if msg["children"] else None)
    if before is None or rule.text != before.text:
        rule = replace(rule, own=None)
    numbered = rule.event not in NUMBERED or rule.points is not None
    known = rule.event in EVENTS and numbered
    return rule if known and are_a_rule(rule.text) else None


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/remove_house_rule",
        **_ASKS,
        vol.Required("number"): _NUMBER,
    }
)
@websocket_api.async_response
async def ws_remove(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Remove a rule for good. The answer is that of the rules."""
    if board := _writes(hass, connection, msg):
        rule = board.games.house_rules.rules.get(msg["number"])
        if rule and not _hidden(board, connection, rule):
            await board.async_remove_rule(rule.number)
            _forget(hass, rule, None)
        await _told(hass, connection, msg, board)


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/house_rule_sound",
        **_ASKS,
        vol.Required("number"): _NUMBER,
        # A WAV file in base64, null to let the voice of the caller say it again.
        vol.Required("audio"): vol.Any(None, vol.All(str, vol.Length(max=4_000_000))),
    }
)
@websocket_api.async_response
async def ws_sound(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Keep what somebody has said themselves for a rule, or remove it. The answer is that of
    the rules."""
    if (board := _writes(hass, connection, msg)) is None:
        return
    rules = board.games.house_rules.rules
    rule = rules.get(msg["number"])
    if rule is None or _hidden(board, connection, rule):
        connection.send_error(msg["id"], NO_RULE, "No such rule")
        return
    own = None
    if msg["audio"] is not None:
        try:
            own = await async_own(hass, _decoded(msg["audio"]))
        except HomeAssistantError as err:
            reason = await async_reason(hass, err, msg["language"])
            code = websocket_api.ERR_HOME_ASSISTANT_ERROR
            connection.send_error(msg["id"], code, reason)
            return
    # Somebody may have changed or removed it meanwhile.
    if (now := rules.get(rule.number)) and now.text == rule.text:
        _forget(hass, now, await board.async_keep_rule(replace(now, own=own)))
    await _told(hass, connection, msg, board, rule.number)


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/record_house_rules",
        **_ASKS,
        # What it costs in characters by the button: nobody pays more than that.
        vol.Required("characters"): vol.All(int, vol.Range(min=0)),
    }
)
@websocket_api.async_response
async def ws_record(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Have the voice of the caller say what it lacks of the rules that are on, as after a
    change of the voice, as many as there is room for, and answer with that of the rules once
    it has. Refused where that costs more by now than somebody has seen."""
    if (board := _writes(hass, connection, msg)) is None:
        return
    rules, pack = board.games.house_rules.rules, msg.get("pack")
    seen = [
        rule
        for rule in rules.values()
        if rule.on and not _hidden(board, connection, rule)
    ]
    await async_ask_price(hass, pack)
    lacks = await async_lacks(hass, pack, seen)
    if lacks.together > msg["characters"]:
        connection.send_error(msg["id"], DEARER, "It is more by now")
        return
    pays = await async_pays(hass, connection, board, pack)
    yes = Yes(most=msg["characters"]) if pays else None
    for rule in seen:
        now = partial(rules.get, rule.number)
        if rule.number in lacks.fits and not await async_record(
            hass, pack, rule, rule.for_a_voice, yes, now
        ):
            break
    await _told(hass, connection, msg, board)


def _decoded(audio: str) -> bytes:
    try:
        return base64.b64decode(audio, validate=True)
    except ValueError:
        return b""


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/house_rule_voice",
        vol.Required("device_id"): str,
        vol.Optional("pack"): PACK,
        # A rule that the board has told, by the identifier of its fact, or one that somebody
        # wants to try, by its number.
        vol.Exclusive("fact", "rule"): int,
        vol.Exclusive("number", "rule"): _NUMBER,
    }
)
@websocket_api.async_response
async def ws_voice(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """The sounds that say a rule in the voice of the caller, one after the other, with null
    where the name of the player goes, and null in place of all of them where one is missing.
    Then `words` tells whether the speakers of the board have a voice that says it for
    nothing. Any user may ask, as a scoreboard does, but only for what the board has told, or
    keeps. An engine that costs something says what is missing only for whoever tries a rule
    and may control the board."""
    if (board := _loaded(hass, connection, msg)) is None:
        return
    rules, words, tap = board.games.house_rules.rules, None, False
    if "fact" in msg:
        told = board.games.practice.facts.told
        fact = next((one for one in told if one["id"] == msg["fact"]), None)
        if fact and fact["type"] == "house_rule":
            rule, words = rules.get(fact["rule"]), fact["text"]
    elif rule := rules.get(msg.get("number", 0)):
        words = None if _hidden(board, connection, rule) else rule.text
        tap = True
    if words is None or rule is None:
        connection.send_error(msg["id"], NO_RULE, "No such rule")
        return
    pack = msg.get("pack")
    sounds = await async_sounds(hass, pack, rule, words)
    if sounds is None:
        pays = tap and await async_pays(hass, connection, board, pack)
        now = partial(rules.get, rule.number)
        await async_record(hass, pack, rule, [words], Yes() if pays else None, now)
        sounds = await async_sounds(hass, pack, rule, words)
    free = sounds is None and await _says_free(hass, msg, rule)
    connection.send_result(msg["id"], {"sounds": sounds, "words": free})


async def _says_free(hass: HomeAssistant, msg: dict[str, Any], rule: Rule) -> bool:
    """Whether the speakers of a board say the words of a rule without a bill."""
    entry = entry_of(hass, msg["device_id"])
    assert entry is not None
    engine = speakers_of(hass).board(entry).settings.engine
    return await sounds_of(hass).async_free(rule.language, engine, msg.get("pack"))
