"""ElevenLabs as an engine of the caller, by way of Home Assistant's own integration.

The key stays with Home Assistant: HomeDarts neither asks for it nor reads it. Home
Assistant's integration takes the voice and the model with each sentence, but how steady a
voice stays, so how much it acts, is one setting for everything. A caller needs it by the
mood of each call, so HomeDarts asks the client that the integration keeps, with the
sentence and its settings.

Home Assistant promises nothing about that client: it has no way for one integration to
offer something to another besides its entities and actions. So nothing here relies on it.
Without a client that looks as expected, ElevenLabs is an engine like every other, which
gets the voice, the model and the tags of the moods through Home Assistant and only stays
as steady as its own settings say. tests/test_elevenlabs.py compares what is used here with
the source of the integration, and the browser test with the client itself, so a change in
Home Assistant is noticed before it reaches anybody
(docs/decisions/1102-elevenlabs-through-home-assistants-client.md).
"""

from __future__ import annotations

import asyncio
import inspect
import logging
import re
from collections.abc import Callable, Iterator, Mapping
from dataclasses import asdict, dataclass
from typing import Any, NamedTuple

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er

from .const import DOMAIN
from .moods import ELEVENLABS, EXPRESSIVE
from .pack_files import Voice
from .voice_budget import PausedError, counted

_LOGGER = logging.getLogger(__name__)

# The settings of a voice that hold for every mood. Version 4 knows these two alone, and
# version 3 leaves out what it doesn't know.
SETTINGS = {"similarity_boost": 0.75}
# What its errors say when the credits of the month are used up, now and in earlier years.
_NO_CREDITS = {"insufficient_credits", "quota_exceeded"}
# The head of an answer in which it says what the sentence has cost, in credits.
_COST = "character-cost"
# The seconds for a look at the account.
_LOOK = 10
# What makes a voice one for a caller, in its name, its description and its labels.
_ANNOUNCER = re.compile(
    r"announc|commentat|sport|stadium|arena|\bmc\b|\bhost\b|hype|wrestl|boxing|"
    r"energetic|dramatic|booming|powerful|epic|loud|trailer|entertain",
    re.IGNORECASE,
)


class OutOfCreditsError(PausedError):
    """The account has no credits left for the next sentence."""

    def __init__(self) -> None:
        super().__init__("voice_pack_no_credits")


class OddClientError(Exception):
    """The client doesn't look as expected, and ElevenLabs was asked for nothing."""


class Said(NamedTuple):
    """A sentence: the type of its sound, such as mp3, the sound, and what its provider says
    that it has cost, None where it says nothing."""

    extension: str
    audio: bytes
    cost: float | None = None


@dataclass(frozen=True)
class Model:
    """A model that acts, and how much of a credit a character costs."""

    id: str
    name: str
    price: float


@dataclass(frozen=True)
class Account:
    """What ElevenLabs tells of the account: the models that act, the best first, and,
    where the key may ask for it, how many credits are left of how many, until when, and
    whether it goes on after them, for money."""

    models: list[Model]
    left: int | None = None
    limit: int | None = None
    resets: int | None = None
    extends: bool = False

    def told(self) -> dict[str, Any]:
        return asdict(self)


@callback
def _runtime(hass: HomeAssistant, engine: str) -> Any:
    """What the integration of an engine keeps while it is loaded, or None."""
    entity = er.async_get(hass).async_get(engine)
    entry = (
        hass.config_entries.async_get_entry(entity.config_entry_id)
        if entity and entity.config_entry_id
        else None
    )
    if entry is None or entry.state is not ConfigEntryState.LOADED:
        return None
    return getattr(entry, "runtime_data", None)


@callback
def is_off(hass: HomeAssistant) -> bool:
    """Whether somebody has connected ElevenLabs, and it doesn't answer Home Assistant now,
    such as with a key that it no longer takes."""
    entries = hass.config_entries.async_entries(
        ELEVENLABS, include_ignore=False, include_disabled=False
    )
    return bool(entries) and all(
        entry.state is not ConfigEntryState.LOADED for entry in entries
    )


@callback
def client_of(hass: HomeAssistant, engine: str) -> Any:
    """The client of the integration, None for one that doesn't look as expected."""
    client = getattr(_runtime(hass, engine), "client", None)
    speech = getattr(client, "text_to_speech", None)
    return client if callable(getattr(speech, "convert", None)) else None


@callback
def announcers(hass: HomeAssistant, engine: str, voices: Mapping[Any, str]) -> set[Any]:
    """The voices that suit a caller, of those with their names: by what ElevenLabs says
    of them, where the integration keeps it."""
    texts = dict(voices)
    for voice in getattr(_runtime(hass, engine), "voices", None) or []:
        known = getattr(voice, "voice_id", None)
        if known in texts:
            labels = getattr(voice, "labels", None)
            labels = labels.values() if isinstance(labels, Mapping) else ()
            about = getattr(voice, "description", None) or ""
            texts[known] = " ".join(map(str, [texts[known], about, *labels]))
    return {voice for voice, text in texts.items() if _ANNOUNCER.search(text)}


async def async_account(hass: HomeAssistant, engine: str) -> Account:
    """What the account has. Both questions are free, and neither has to be answered: the
    key of Home Assistant may see the models, but the credits only with one more
    permission."""
    client = client_of(hass, engine)

    async def ask(question: Callable[[], Any]) -> Any:
        try:
            async with asyncio.timeout(_LOOK):
                # The client reads each part of itself from the disk when it is first used.
                method = await hass.async_add_executor_job(question)
                return await method()
        except Exception as err:
            _LOGGER.debug("ElevenLabs told nothing: %s", type(err).__name__)
            return None

    if client is None:
        return Account(_models(None))
    models, credits = await asyncio.gather(
        ask(lambda: client.models.list),
        ask(lambda: client.user.subscription.get),
    )
    limit = getattr(credits, "character_limit", None)
    used = getattr(credits, "character_count", None)
    if not isinstance(limit, int) or not isinstance(used, int):
        return Account(_models(models))
    resets = getattr(credits, "next_character_count_reset_unix", None)
    return Account(
        _models(models),
        max(0, limit - used),
        limit,
        resets if isinstance(resets, int) else None,
        # A number of credits, or that there is no end to them.
        getattr(credits, "max_credit_limit_extension", 0) not in (0, None),
    )


def _models(told: Any) -> list[Model]:
    """The models that act, of those that the account has; all we know of where it says
    nothing."""
    if not told or not isinstance(told, list | tuple):
        return [
            Model(model, name, price) for model, (name, price) in EXPRESSIVE.items()
        ]
    there = {getattr(model, "model_id", None): model for model in told}
    found = []
    for model, (name, price) in EXPRESSIVE.items():
        if model in there:
            rates = getattr(there[model], "model_rates", None)
            rate = getattr(rates, "character_cost_multiplier", None)
            own = getattr(there[model], "name", None)
            found.append(Model(model, own or name, counted(rate) or price))
    return found


def price_of(account: Account, model: str | None) -> float:
    """What a character costs with a model, by the account, else by what we know."""
    if model is None:
        return 1
    told = {one.id: one.price for one in account.models}
    return told.get(model, EXPRESSIVE[model][1])


def cost_in(headers: Any) -> float | None:
    """What an answer says that it has cost, None for one that says nothing."""
    if not isinstance(headers, Mapping):
        return None
    told = {str(name).lower(): value for name, value in headers.items()}
    try:
        return counted(float(told[_COST]))
    except (KeyError, TypeError, ValueError):
        return None


def cost_of(err: BaseException) -> float | None:
    """What a sentence has cost that failed, where its provider says so."""
    for cause in causes(err):
        if (cost := cost_in(getattr(cause, "headers", None))) is not None:
            return cost
    return None


def causes(err: BaseException) -> Iterator[BaseException]:
    """An error and what caused it, each once: an engine may raise an error from itself."""
    seen: list[BaseException] = []
    cause: BaseException | None = err
    while cause is not None and cause not in seen:
        seen.append(cause)
        yield cause
        cause = cause.__cause__


async def async_perform(
    client: Any, voice: Voice, model: str, text: str, settings: Mapping[str, float]
) -> Said:
    """A sentence with settings of its own. The client that also gives the head of the
    answer tells what it has cost; without it, the one that Home Assistant uses will do."""
    how = {
        "text": text,
        "model_id": model,
        "language_code": re.split(r"[-_]", voice.language)[0].lower(),
        "voice_settings": dict(settings),
        "output_format": "mp3_44100_128",
    }
    speech = client.text_to_speech
    raw = getattr(speech, "with_raw_response", None)
    answer = _begun(getattr(raw, "convert", None), voice.voice, how, "__aenter__")
    if answer is not None:
        async with answer as heard:
            audio = b"".join([part async for part in heard.data])
            return Said("mp3", audio, cost_in(heard.headers))
    parts = _begun(speech.convert, voice.voice, how, "__aiter__")
    if parts is None:
        raise OddClientError
    return Said("mp3", b"".join([part async for part in parts]))


def _begun(convert: Any, voice: str | None, how: dict[str, Any], has: str) -> Any:
    """What a method of the client gives before anything is sent, None for one that isn't
    there, wants something else or gives something else."""
    if not callable(convert):
        return None
    try:
        begun = convert(voice, **how)
    except TypeError:
        return None
    if hasattr(begun, has):
        return begun
    if inspect.iscoroutine(begun):
        begun.close()
    return None


def explained(err: Exception) -> HomeAssistantError:
    """An error of ElevenLabs in its own words, also one that came through Home Assistant,
    and never with the head of its answer, which is nobody's business."""
    if isinstance(err, PausedError):
        return err
    source = next((one for one in (err, *err.args) if hasattr(one, "body")), None)
    if source is None:
        if isinstance(err, HomeAssistantError):
            return err
        return HomeAssistantError(str(err) or type(err).__name__)
    detail = source.body.get("detail") if isinstance(source.body, dict) else None
    detail = detail if isinstance(detail, dict) else {}
    says = {detail.get("code"), detail.get("status")}
    if _NO_CREDITS & says:
        return OutOfCreditsError()
    if "invalid_api_key" in says:
        return HomeAssistantError(
            translation_domain=DOMAIN, translation_key="voice_pack_key"
        )
    message = detail.get("message")
    if isinstance(message, str):
        return HomeAssistantError(message)
    return HomeAssistantError(
        f"ElevenLabs answers with {getattr(source, 'status_code', None)}"
    )
