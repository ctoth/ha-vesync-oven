"""Select entities for VeSync ovens."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.typing import ConfigType, DiscoveryInfoType

from .const import DATA_COORDINATOR, DOMAIN
from .coordinator import VeSyncOvenCoordinator
from .entity import VeSyncOvenEntity
from .presets import preset_modes


async def async_setup_platform(
    hass: HomeAssistant,
    config: ConfigType,
    async_add_entities: AddEntitiesCallback,
    discovery_info: DiscoveryInfoType | None = None,
) -> None:
    """Set up VeSync oven selects."""
    coordinator: VeSyncOvenCoordinator = hass.data[DOMAIN][DATA_COORDINATOR]
    async_add_entities([VeSyncOvenPresetSelect(coordinator)])


class VeSyncOvenPresetSelect(VeSyncOvenEntity, SelectEntity):
    """Select the oven preset mode for dashboards and automations."""

    def __init__(self, coordinator: VeSyncOvenCoordinator) -> None:
        super().__init__(coordinator, key="selected_preset", name="Selected preset")
        self._selected: str | None = None

    @property
    def options(self) -> list[str]:
        """Return available preset modes."""
        presets = self.coordinator.data.get("_presets", [])
        return preset_modes(presets if isinstance(presets, list) else [])

    @property
    def current_option(self) -> str | None:
        """Return selected preset mode."""
        active_mode = _active_step_mode(self.coordinator.data)
        if active_mode in self.options:
            return active_mode

        if self._selected in self.options:
            return self._selected

        current_mode = self.coordinator.data.get("mode")
        if isinstance(current_mode, str) and current_mode in self.options:
            return current_mode

        return self.options[0] if self.options else None

    async def async_select_option(self, option: str) -> None:
        """Select a preset mode without starting the oven."""
        if option not in self.options:
            raise HomeAssistantError(f"Unknown VeSync oven preset: {option}")
        self._selected = option
        self.async_write_ha_state()


def _active_step_mode(data: dict[str, object]) -> str | None:
    steps = data.get("stepArray")
    if not isinstance(steps, list) or not steps:
        return None

    index = data.get("stepIndex", 0)
    if not isinstance(index, int) or index < 0 or index >= len(steps):
        index = 0

    step = steps[index]
    if not isinstance(step, dict):
        return None

    mode = step.get("mode")
    return mode if isinstance(mode, str) and mode else None
