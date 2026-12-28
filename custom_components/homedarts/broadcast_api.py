"""The report of an evening for the pages, and for an automation in the morning, see
broadcast.py and broadcast_sound.py.

Everybody who sees the board reads a report and hears one that is there. Having one made needs
a tap of somebody who may control the board, and in a voice that costs something of whoever
may have it say a house rule. An automation has no report made that costs something.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.components import websocket_api
from homeassistant.components.http.auth import async_sign_path
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.util import dt as dt_util

from .broadcast import Report, broadcasts
from .broadcast_sound import MAKE, THERE, async_heard, async_make, async_offer
from .calls import speaks
from .const import DOMAIN
from .games_coordinator import AutodartsGamesCoordinator
from .pack_use import CALLER
from .rule_api import DEARER, async_pays
from .speakers import speakers_of
from .sports import since
from .voice_budget import DearerError
from .voice_recorder import async_reason
from .websocket import LANGUAGE, PACK, controls_board, entry_of, may_control, no_board

if TYPE_CHECKING:
    # As in websocket.py.
    import probatio as vol
else:
    import voluptuous as vol

# The error for a report that is gone by now, as somebody has played on.
GONE = "no_report"
# So long after the last dart, an automation has nothing to tell any more.
_LATEST = timedelta(days=1)
# So long, a page plays a sound by the address that it gets, without a login for each part.
_PLAYS = timedelta(hours=1)
_ID = vol.All(str, vol.Length(max=64))


@callback
def async_setup_broadcast_api(hass: HomeAssistant) -> None:
    for command in (ws_broadcast, ws_record, ws_play):
        websocket_api.async_register_command(hass, command)


@callback
def _loaded(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> ConfigEntry | None:
    """The board, None once the error is told."""
    entry = entry_of(hass, msg["device_id"])
    if entry and entry.state is ConfigEntryState.LOADED and entry.runtime_data.local:
        return entry
    no_board(connection, msg)
    return None


@callback
def _voice(board: AutodartsGamesCoordinator, asked: Mapping[str, Any]) -> str | None:
    """The voice pack that reads: that of the caller of a page, or else the one that somebody
    has chosen for all screens of the board."""
    return asked.get("pack") or board.games.household.options.get(CALLER) or None


@callback
def _playable(
    hass: HomeAssistant,
    board: AutodartsGamesCoordinator,
    report: Report,
    sound: dict[str, Any],
) -> dict[str, Any]:
    """The same with an address that a page plays as it is. What is told of an evening with
    children, nobody sends anywhere, also later, and nothing at all while they play."""
    if sound["state"] == THERE:
        sound["url"] = async_sign_path(hass, sound["url"], _PLAYS)
        if report.children or board.games.sayings.nice:
            sound["allows"] = None
    return sound


async def _chosen(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> tuple[ConfigEntry, Report] | None:
    """The board and the report that a page means, for somebody who may control the board;
    None once the error is told."""
    if (entry := _loaded(hass, connection, msg)) is None:
        return None
    board: AutodartsGamesCoordinator = entry.runtime_data.local
    if not controls_board(hass, connection, msg, board.board_id):
        return None
    report = await broadcasts(hass).async_one(board, msg["report"])
    if report is None:
        connection.send_error(msg["id"], GONE, "This report is gone")
        return None
    return entry, report


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/broadcast",
        vol.Required("device_id"): str,
        vol.Required("language"): LANGUAGE,
        # The voice of the caller of the page.
        vol.Optional("pack"): PACK,
    }
)
@websocket_api.async_response
async def ws_broadcast(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """The report of the evening at a board to read, and those of the evenings before, each
    with what there is to hear of it."""
    if (entry := _loaded(hass, connection, msg)) is None:
        return
    board: AutodartsGamesCoordinator = entry.runtime_data.local
    pack, reports = _voice(board, msg), broadcasts(hass)
    pays = await async_pays(hass, connection, board, pack)
    controls = may_control(hass, connection.user, board.board_id)

    async def told(report: Report) -> dict[str, Any]:
        sound = await async_offer(hass, report, pack)
        if sound["state"] == MAKE and not (pays if sound["characters"] else controls):
            sound["why"] = "not_yours"
        return {**report.told(), "sound": _playable(hass, board, report, sound)}

    language = speaks(msg["language"])
    report = await reports.async_of(board, language)
    earlier = await reports.async_earlier(board, language, report)
    connection.send_result(
        msg["id"],
        {
            "report": await told(report) if report else None,
            "earlier": [await told(one) for one in earlier],
        },
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/record_broadcast",
        vol.Required("device_id"): str,
        vol.Required("language"): LANGUAGE,
        vol.Required("report"): _ID,
        vol.Optional("pack"): PACK,
        # What it costs by the button, in characters: nobody pays more than that.
        vol.Optional("characters"): vol.All(int, vol.Range(min=0)),
    }
)
@websocket_api.async_response
async def ws_record(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Have the voice of the caller read a report, and answer with its sound once it is there.
    Where that costs more than the button has said, it says nothing. What it has said by the
    time that something else goes wrong stays for the next tap."""
    if (chosen := await _chosen(hass, connection, msg)) is None:
        return
    entry, report = chosen
    board: AutodartsGamesCoordinator = entry.runtime_data.local
    pack = _voice(board, msg)
    pays = await async_pays(hass, connection, board, pack)
    most = msg.get("characters") if pays else None
    try:
        made = await async_make(hass, report, pack, most)
    except DearerError:
        connection.send_error(msg["id"], DEARER, "It is more by now")
        return
    except HomeAssistantError as err:
        reason = await async_reason(hass, err, msg["language"])
        code = websocket_api.ERR_HOME_ASSISTANT_ERROR
        connection.send_error(msg["id"], code, reason)
        return
    connection.send_result(
        msg["id"], _playable(hass, board, made, await async_offer(hass, made, pack))
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/play_broadcast",
        vol.Required("device_id"): str,
        vol.Required("report"): _ID,
    }
)
@websocket_api.async_response
async def ws_play(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Play a report that is there on the speakers of the board. The answer tells whether it
    plays, as with any other sound there, and `speaker_hush` ends it."""
    if (chosen := await _chosen(hass, connection, msg)) is None:
        return
    entry, report = chosen
    if report.sound is None:
        connection.send_error(msg["id"], GONE, "Nobody has had this report made")
        return
    with speakers_of(hass).board(entry).until_a_dart() as thrown:
        answer = await _plays(hass, entry, report, thrown)
    connection.send_result(msg["id"], answer)


async def _plays(
    hass: HomeAssistant, entry: ConfigEntry, report: Report, thrown: Callable[[], bool]
) -> dict[str, Any]:
    try:
        samples = await async_heard(hass, report)
    except HomeAssistantError:
        return {"played": False, "why": "gone"}
    return await speakers_of(hass).board(entry).async_report(samples, thrown)


async def async_play_report(
    hass: HomeAssistant, board: AutodartsGamesCoordinator, asked: Mapping[str, Any]
) -> dict[str, Any]:
    """Play the report of the last evening of a board on its speakers, for an automation, and
    return whether it plays, as ws_play does. Nothing plays after a day without darts, or into
    a match that goes on. One that nobody has heard yet is made in a voice that costs nothing,
    and in no other."""
    if (found := board.games.night()) is None:
        return {"played": False, "why": "none"}
    evening, now = found[0], dt_util.utcnow()
    if evening.last_at is None or now - evening.last_at > _LATEST:
        return {"played": False, "why": "none"}
    # A match that somebody has left goes on for good: as for the button, the last dart counts.
    if board.games.practice.goes_on and now < (since(evening) or now):
        return {"played": False, "why": "late"}
    language = speaks(asked.get("language") or hass.config.language)
    entry = board.config_entry
    assert entry is not None
    # Somebody may throw while it is being made.
    with speakers_of(hass).board(entry).until_a_dart() as thrown:
        report = await broadcasts(hass).async_of(board, language)
        assert report is not None
        try:
            report = await async_make(hass, report, _voice(board, asked))
        except HomeAssistantError as err:
            # The mistake of whoever has written the automation.
            if err.translation_key in ("report_no_voice", "report_costs"):
                raise ServiceValidationError(
                    translation_domain=DOMAIN, translation_key=err.translation_key
                ) from err
            raise
        return await _plays(hass, entry, report, thrown)
