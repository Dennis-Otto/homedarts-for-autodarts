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
import logging
import re
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from typing import Any

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er

from .const import DOMAIN
from .moods import EXPRESSIVE
from .pack_files import Voice

_LOGGER = logging.getLogger(__name__)

# The settings of a voice that hold for every mood. Version 4 knows these two alone, and
# version 3 leaves out what it doesn't know.
SETTINGS = {"similarity_boost": 0.75}
# What its errors say when the credits of the month are used up, now and in earlier years.
_NO_CREDITS = {"insufficient_credits", "quota_exceeded"}
# The seconds for a look at the account.
_LOOK = 10
# What makes a voice one for a caller, in its name, its description and its labels.
_ANNOUNCER = re.compile(
    r"announc|commentat|sport|stadium|arena|\bmc\b|\bhost\b|hype|wrestl|boxing|"
    r"energetic|dramatic|booming|powerful|epic|loud|trailer|entertain",
    re.IGNORECASE,
)


class OutOfCreditsError(HomeAssistantError):
    """The account has no credits left for the next sentence."""

    def __init__(self) -> None:
        super().__init__(
            translation_domain=DOMAIN, translation_key="voice_pack_no_credits"
        )


@dataclass(frozen=True)
class Model:
    """A model that acts, and how much of a credit a character costs."""

    id: str
    name: str
    price: float


@dataclass(frozen=True)
class Account:
    """What ElevenLabs tells of the account: the models that act, the best first, and,
    where the key may ask for it, how many credits are left of how many, and until
    when."""

    models: list[Model]
    left: int | None = None
    limit: int | None = None
    resets: int | None = None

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
            labels = getattr(voice, "labels", None) or {}
            about = getattr(voice, "description", None) or ""
            texts[known] = " ".join([texts[known], about, *map(str, labels.values())])
    return {voice for voice, text in texts.items() if _ANNOUNCER.search(text)}


async def async_account(hass: HomeAssistant, engine: str) -> Account:
    """What the account has. Both questions are free, and neither has to be answered: the
    key of Home Assistant may see the models, but the credits only with one more
    permission."""
    client = client_of(hass, engine)

    async def ask(question: Any) -> Any:
        try:
            async with asyncio.timeout(_LOOK):
                return await question()
        except Exception as err:
            _LOGGER.debug("ElevenLabs told nothing: %s", type(err).__name__)
            return None

    if client is None:
        return Account(_models(None))
    models, credits = await asyncio.gather(
        ask(lambda: client.models.list()),
        ask(lambda: client.user.subscription.get()),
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
    )


def _models(told: Any) -> list[Model]:
    """The models that act, of those that the account has; all we know of where it says
    nothing."""
    if not told:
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
            found.append(Model(model, own or name, rate if rate else price))
    return found


async def async_perform(
    client: Any, voice: Voice, model: str, text: str, settings: Mapping[str, float]
) -> tuple[str, bytes]:
    """A sentence with settings of its own: the type of the sound, and the sound."""
    try:
        parts = client.text_to_speech.convert(
            voice.voice,
            text=text,
            model_id=model,
            language_code=re.split(r"[-_]", voice.language)[0].lower(),
            voice_settings=dict(settings),
            output_format="mp3_44100_128",
        )
        return "mp3", b"".join([part async for part in parts])
    except Exception as err:
        raise explained(err) from err


def explained(err: Exception) -> HomeAssistantError:
    """An error of ElevenLabs in its own words, also one that came through Home
    Assistant."""
    source = next(
        (one for one in (err, *err.args) if hasattr(one, "body")),
        err,
    )
    body = getattr(source, "body", None)
    detail = body.get("detail") if isinstance(body, dict) else None
    detail = detail if isinstance(detail, dict) else {}
    if _NO_CREDITS & {detail.get("code"), detail.get("status")}:
        return OutOfCreditsError()
    message = detail.get("message")
    if isinstance(message, str):
        return HomeAssistantError(message)
    if isinstance(err, HomeAssistantError):
        return err
    return HomeAssistantError(str(err) or type(err).__name__)
