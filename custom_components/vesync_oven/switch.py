"""Switches for VeSync ovens."""

from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.typing import ConfigType, DiscoveryInfoType

from .const import DATA_COORDINATOR, DOMAIN
from .coordinator import VeSyncOvenCoordinator
from .entity import VeSyncOvenEntity


async def async_setup_platform(
    hass: HomeAssistant,
    config: ConfigType,
    async_add_entities: AddEntitiesCallback,
    discovery_info: DiscoveryInfoType | None = None,
) -> None:
    """Set up VeSync oven switches."""
    coordinator: VeSyncOvenCoordinator = hass.data[DOMAIN][DATA_COORDINATOR]
    async_add_entities([VeSyncOvenLightSwitch(coordinator)])


class VeSyncOvenLightSwitch(VeSyncOvenEntity, SwitchEntity):
    """Controls the oven cavity light."""

    def __init__(self, coordinator: VeSyncOvenCoordinator) -> None:
        super().__init__(coordinator, key="light_switch", name="Light")

    @property
    def is_on(self) -> bool | None:
        """Return true if the oven light is on."""
        value = self.coordinator.data.get("light")
        return bool(value) if value is not None else None

    async def async_turn_on(self, **kwargs: object) -> None:
        """Turn the oven light on."""
        await self.coordinator.client.async_set_light(True)
        await self.coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs: object) -> None:
        """Turn the oven light off."""
        await self.coordinator.client.async_set_light(False)
        await self.coordinator.async_request_refresh()
