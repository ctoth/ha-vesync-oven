"""Coordinator for VeSync oven state."""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import VeSyncOvenClient
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


class VeSyncOvenCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Poll VeSync for oven state."""

    def __init__(
        self,
        hass: HomeAssistant,
        client: VeSyncOvenClient,
        update_interval: timedelta,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=update_interval,
        )
        self.client = client

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            status = await self.client.async_get_status()
            status["_presets"] = await self.client.async_get_preset_recipes()
            return status
        except Exception as err:  # noqa: BLE001 - HA wraps coordinator failures.
            raise UpdateFailed(str(err)) from err

    async def async_refresh_presets(self) -> None:
        """Refresh cached presets and notify listeners."""
        await self.client.async_get_preset_recipes(force_refresh=True)
        await self.async_request_refresh()
