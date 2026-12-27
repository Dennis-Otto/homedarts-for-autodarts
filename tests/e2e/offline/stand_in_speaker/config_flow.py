"""Sets the stand-in up without a question."""

from typing import Any

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult


class StandIn(ConfigFlow, domain="stand_in_speaker"):
    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        return self.async_create_entry(title="Kitchen speaker", data={})
