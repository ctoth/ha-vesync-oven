"""Binary sensors for VeSync ovens."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.typing import ConfigType, DiscoveryInfoType

from .const import DATA_COORDINATOR, DOMAIN
from .coordinator import VeSyncOvenCoordinator
from .entity import VeSyncOvenEntity


@dataclass(frozen=True, kw_only=True)
class VeSyncOvenBinarySensorDescription(BinarySensorEntityDescription):
    """Description for a VeSync oven binary sensor."""

    value_key: str


BINARY_SENSORS: tuple[VeSyncOvenBinarySensorDescription, ...] = (
    VeSyncOvenBinarySensorDescription(
        key="door",
        name="Door",
        value_key="openDoor",
        device_class=BinarySensorDeviceClass.DOOR,
    ),
    VeSyncOvenBinarySensorDescription(
        key="light",
        name="Light",
        value_key="light",
        device_class=BinarySensorDeviceClass.LIGHT,
    ),
)


async def async_setup_platform(
    hass: HomeAssistant,
    config: ConfigType,
    async_add_entities: AddEntitiesCallback,
    discovery_info: DiscoveryInfoType | None = None,
) -> None:
    """Set up VeSync oven binary sensors."""
    coordinator: VeSyncOvenCoordinator = hass.data[DOMAIN][DATA_COORDINATOR]
    async_add_entities(
        VeSyncOvenBinarySensor(coordinator, description)
        for description in BINARY_SENSORS
    )


class VeSyncOvenBinarySensor(VeSyncOvenEntity, BinarySensorEntity):
    """A VeSync oven binary sensor."""

    entity_description: VeSyncOvenBinarySensorDescription

    def __init__(
        self,
        coordinator: VeSyncOvenCoordinator,
        description: VeSyncOvenBinarySensorDescription,
    ) -> None:
        super().__init__(
            coordinator,
            key=description.key,
            name=description.name or description.key,
        )
        self.entity_description = description

    @property
    def is_on(self) -> bool | None:
        """Return the binary sensor value."""
        value = self.coordinator.data.get(self.entity_description.value_key)
        return bool(value) if value is not None else None
