"""Base entities for the VeSync oven integration."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import VeSyncOvenCoordinator


class VeSyncOvenEntity(CoordinatorEntity[VeSyncOvenCoordinator]):
    """Base class for VeSync oven entities."""

    _attr_has_entity_name = False

    def __init__(
        self,
        coordinator: VeSyncOvenCoordinator,
        *,
        key: str,
        name: str,
    ) -> None:
        super().__init__(coordinator)
        device = coordinator.client.device or {}
        device_name = device.get("deviceName") or "VeSync oven"
        device_type = device.get("deviceType") or "unknown"
        config_module = device.get("configModule") or device_type

        self._attr_unique_id = f"{DOMAIN}_{config_module}_{key}".lower()
        self._attr_name = f"{device_name} {name}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, config_module)},
            manufacturer="Cosori",
            model=device_type,
            name=device_name,
        )
