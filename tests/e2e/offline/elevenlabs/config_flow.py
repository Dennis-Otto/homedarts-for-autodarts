"""Sets the stand-in for ElevenLabs up without a key."""

from typing import Any

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult


class StandIn(ConfigFlow, domain="elevenlabs"):
    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        return self.async_create_entry(title="ElevenLabs", data={})
