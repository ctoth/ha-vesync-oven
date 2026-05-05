"""Small VeSync bypassV2 client for Cosori ovens."""

from __future__ import annotations

from typing import Any

from homeassistant.exceptions import HomeAssistantError
from pyvesync import VeSync
from pyvesync.models.vesync_models import RequestDeviceListModel
from pyvesync.utils.helpers import Helpers

from .const import (
    METHOD_END_COOK,
    METHOD_GET_OVEN_STATUS_V2,
    METHOD_SET_LIGHT_SWITCH,
    METHOD_GET_PRESET_RECIPE,
    METHOD_PREHEAT_COOK,
    METHOD_QUIT_SYNC_FINISH,
    METHOD_RESET_ALL_PRESET_RECIPE,
    METHOD_RESET_PRESET_RECIPE,
    METHOD_SET_LEVEL,
    METHOD_SET_TEMP_UNIT,
    METHOD_SET_TIME_OR_TEMP,
    METHOD_SKIP_STEP,
    METHOD_START_COOK,
    METHOD_START_MULTI_COOK,
    METHOD_START_STEP_COOK,
    METHOD_UPDATE_PRESET_RECIPE,
)
from .presets import build_start_preset_kwargs


REQUEST_KEYS = (
    "acceptLanguage",
    "accountID",
    "appVersion",
    "cid",
    "configModule",
    "debugMode",
    "deviceRegion",
    "method",
    "phoneBrand",
    "phoneOS",
    "timeZone",
    "token",
    "traceId",
    "userCountryCode",
    "uuid",
)


class VeSyncOvenClient:
    """Direct client for VeSync oven APIs not exposed by pyvesync devices."""

    def __init__(
        self,
        *,
        username: str,
        password: str,
        country_code: str,
        time_zone: str,
    ) -> None:
        self._manager = VeSync(
            username=username,
            password=password,
            country_code=country_code,
            time_zone=time_zone,
        )
        self._entered = False
        self.device: dict[str, Any] | None = None
        self._preset_recipes: list[dict[str, Any]] | None = None

    async def async_login(self) -> None:
        """Open the VeSync session and authenticate."""
        await self._manager.__aenter__()
        self._entered = True
        if not await self._manager.login():
            raise HomeAssistantError("VeSync oven login failed")

    async def async_close(self) -> None:
        """Close the VeSync session."""
        if self._entered:
            await self._manager.__aexit__(None, None, None)
            self._entered = False

    async def async_select_device(
        self, *, device_type: str, device_name: str | None
    ) -> None:
        """Select the raw VeSync oven device."""
        devices = await self._async_raw_devices()
        for device in devices:
            if device_name and device.get("deviceName") != device_name:
                continue
            if device.get("deviceType") == device_type:
                self.device = device
                return
        raise HomeAssistantError(f"No VeSync oven device found for {device_type}")

    async def async_get_status(self) -> dict[str, Any]:
        """Return current oven status."""
        result = await self._async_bypass(METHOD_GET_OVEN_STATUS_V2, {})
        if not isinstance(result, dict):
            raise HomeAssistantError("VeSync oven status response was not an object")
        return result

    async def async_get_preset_recipes(
        self, *, force_refresh: bool = False
    ) -> list[dict[str, Any]]:
        """Return configured oven preset recipes."""
        if self._preset_recipes is not None and not force_refresh:
            return self._preset_recipes

        result = await self._async_bypass(METHOD_GET_PRESET_RECIPE, {})
        if not isinstance(result, dict):
            raise HomeAssistantError("VeSync oven preset response was not an object")

        menu = result.get("menu", [])
        if not isinstance(menu, list):
            raise HomeAssistantError("VeSync oven preset menu was not a list")

        self._preset_recipes = [
            recipe for recipe in menu if isinstance(recipe, dict)
        ]
        return self._preset_recipes

    async def async_set_light(self, enabled: bool) -> None:
        """Set the oven cavity light."""
        await self._async_bypass(
            METHOD_SET_LIGHT_SWITCH,
            {"enabled": enabled, "id": 1},
            expect_result=False,
        )

    async def async_end_cook(self) -> None:
        """Ask the oven to stop the active cook, if any."""
        await self._async_bypass(
            METHOD_END_COOK,
            {},
            expect_result=False,
            allowed_inner_codes={11903000},
        )

    async def async_preheat_cook(self) -> None:
        """Start the oven's preheat action."""
        await self._async_bypass(METHOD_PREHEAT_COOK, {}, expect_result=False)

    async def async_quit_sync_finish(self) -> None:
        """Dismiss the app/device synchronized finish state."""
        await self._async_bypass(METHOD_QUIT_SYNC_FINISH, {}, expect_result=False)

    async def async_set_temp_unit(self, unit: str) -> None:
        """Set the oven temperature unit."""
        await self._async_bypass(
            METHOD_SET_TEMP_UNIT,
            {"unit": unit.lower()},
            expect_result=False,
        )

    async def async_set_time(self, cook_set_time: int, has_linkage: bool) -> None:
        """Adjust active cook time in seconds."""
        await self._async_bypass(
            METHOD_SET_TIME_OR_TEMP,
            {"cookSetTime": cook_set_time, "hasLinkage": has_linkage},
            expect_result=False,
        )

    async def async_set_level(self, level_id: int, level: int, level_type: str) -> None:
        """Set an active level control, such as fan or shade level."""
        await self._async_bypass(
            METHOD_SET_LEVEL,
            {"id": level_id, "level": level, "type": level_type},
            expect_result=False,
        )

    async def async_skip_step(self, step_type: str) -> None:
        """Skip the current cook step."""
        await self._async_bypass(
            METHOD_SKIP_STEP,
            {"type": step_type},
            expect_result=False,
        )

    async def async_start_cook(
        self,
        *,
        mode: str,
        cook_set_time: int,
        cook_temp: int,
        recipe_id: int = 0,
        recipe_name: str = "",
        recipe_type: int = 3,
        has_preheat: int = 0,
        temp_unit: str = "f",
        ready_start: bool = False,
        has_warm: bool = False,
        has_linkage: bool = False,
        category_id: int | None = None,
        upc: str | None = None,
        preset_id: str | None = None,
        start_act: dict[str, Any] | None = None,
    ) -> None:
        """Start a single-stage cook."""
        start_act_data = _drop_none(
            {
                "cookSetTime": cook_set_time,
                "cookTemp": cook_temp,
                **(start_act or {}),
            }
        )
        data = _drop_none(
            {
                "mode": mode,
                "accountId": self._manager.account_id,
                "recipeId": recipe_id,
                "recipeName": recipe_name,
                "recipeType": recipe_type,
                "hasPreheat": has_preheat,
                "tempUnit": temp_unit.lower(),
                "readyStart": ready_start,
                "hasWarm": has_warm,
                "startAct": start_act_data,
                "hasLinkage": has_linkage,
                "categoryId": category_id,
                "upc": upc,
                "presetId": preset_id,
            }
        )
        await self._async_bypass(METHOD_START_COOK, data, expect_result=False)

    async def async_start_preset(
        self,
        *,
        mode: str,
        cook_set_time: int | None = None,
        cook_temp: int | None = None,
        temp_unit: str | None = None,
        ready_start: bool = False,
        has_preheat: int | None = None,
        recipe_id: int | None = None,
        recipe_name: str | None = None,
        recipe_type: int | None = None,
        has_warm: bool | None = None,
        level: int | None = None,
        slices: int | None = None,
        shade: int | None = None,
        preheat_temp: int | None = None,
        shake_time: int | None = None,
        wind_mode: int | None = None,
        taste: int | None = None,
        custom_expand: dict[str, Any] | None = None,
    ) -> None:
        """Start a single-stage cook from a live preset."""
        presets = await self.async_get_preset_recipes()
        kwargs = build_start_preset_kwargs(
            presets,
            mode=mode,
            cook_set_time=cook_set_time,
            cook_temp=cook_temp,
            temp_unit=temp_unit,
            ready_start=ready_start,
            has_preheat=has_preheat,
            recipe_id=recipe_id,
            recipe_name=recipe_name,
            recipe_type=recipe_type,
            has_warm=has_warm,
            level=level,
            slices=slices,
            shade=shade,
            preheat_temp=preheat_temp,
            shake_time=shake_time,
            wind_mode=wind_mode,
            taste=taste,
            custom_expand=custom_expand,
        )
        await self.async_start_cook(**kwargs)

    async def async_start_step_cook(
        self,
        *,
        steps: list[dict[str, Any]],
        has_preheat: int = 0,
        preheat_temp: int = 0,
        temp_unit: str = "f",
        ready_start: bool = True,
    ) -> None:
        """Start a multi-step cook."""
        data = {
            "accountId": self._manager.account_id,
            "hasPreheat": has_preheat,
            "preheatTemp": preheat_temp,
            "tempUnit": temp_unit.lower(),
            "readyStart": ready_start,
            "stepArray": [_drop_none(step) for step in steps],
        }
        await self._async_bypass(METHOD_START_STEP_COOK, data, expect_result=False)

    async def async_start_multi_cook(
        self,
        *,
        sync_type: int,
        temp_unit: str,
        work_chamber: int,
        ready_start: bool,
        cook_configs: list[dict[str, Any]],
    ) -> None:
        """Start a multi-chamber cook request exposed by the VeSync app."""
        data = {
            "syncType": sync_type,
            "tempUnit": temp_unit.lower(),
            "accountId": self._manager.account_id,
            "workChamber": work_chamber,
            "readyStart": ready_start,
            "cookConfigs": [_drop_none(config) for config in cook_configs],
        }
        await self._async_bypass(METHOD_START_MULTI_COOK, data, expect_result=False)

    async def async_reset_all_preset_recipes(self) -> None:
        """Reset all oven presets to VeSync defaults."""
        await self._async_bypass(
            METHOD_RESET_ALL_PRESET_RECIPE,
            {},
            expect_result=False,
        )
        self._preset_recipes = None

    async def async_reset_preset_recipe(
        self, *, mode: str, level: int | None = None
    ) -> None:
        """Reset one oven preset to the VeSync default."""
        await self._async_bypass(
            METHOD_RESET_PRESET_RECIPE,
            _drop_none({"mode": mode, "level": level}),
            expect_result=False,
        )
        self._preset_recipes = None

    async def async_update_preset_recipe(self, recipe: dict[str, Any]) -> None:
        """Update one oven preset recipe."""
        await self._async_bypass(
            METHOD_UPDATE_PRESET_RECIPE,
            _drop_none(recipe),
            expect_result=False,
        )
        self._preset_recipes = None

    async def async_raw_bypass(
        self, method: str, data: dict[str, Any]
    ) -> Any:
        """Call a raw bypassV2 method."""
        return await self._async_bypass(method, data)

    async def _async_raw_devices(self) -> list[dict[str, Any]]:
        request_model = RequestDeviceListModel(
            token=self._manager.token,
            accountID=self._manager.account_id,
            timeZone=self._manager.time_zone,
        )
        response, _ = await self._manager.async_call_api(
            "/cloud/v1/deviceManaged/devices",
            "post",
            headers=Helpers.req_header_bypass(),
            json_object=request_model.to_dict(),
        )
        devices = (response or {}).get("result", {}).get("list", [])
        if not isinstance(devices, list):
            raise HomeAssistantError("Unexpected VeSync device list response")
        return devices

    async def _async_bypass(
        self,
        method: str,
        data: dict[str, Any],
        *,
        expect_result: bool = True,
        allowed_inner_codes: set[int] | None = None,
    ) -> Any:
        if self.device is None:
            raise HomeAssistantError("VeSync oven device has not been selected")

        body = Helpers.get_defaultvalues_attributes(REQUEST_KEYS)
        body.update(Helpers.get_manager_attributes(self._manager, REQUEST_KEYS))
        body.update(
            {
                "cid": self.device.get("cid"),
                "configModule": self.device.get("configModule"),
                "deviceRegion": self.device.get("deviceRegion"),
                "method": "bypassV2",
                "payload": {
                    "data": data,
                    "method": method,
                    "source": "APP",
                },
                "uuid": self.device.get("uuid"),
            }
        )
        response, _ = await self._manager.async_call_api(
            "/cloud/v2/deviceManaged/bypassV2",
            "post",
            headers=Helpers.req_header_bypass(),
            json_object=body,
        )
        if response is None:
            raise HomeAssistantError(f"VeSync oven {method} returned no response")
        if response.get("code") != 0:
            raise HomeAssistantError(f"VeSync oven {method} failed: {response!r}")

        inner = response.get("result") or {}
        inner_code = inner.get("code")
        if inner_code != 0 and inner_code not in (allowed_inner_codes or set()):
            raise HomeAssistantError(f"VeSync oven {method} failed: {inner!r}")
        if not expect_result:
            return None
        return inner.get("result")


def _drop_none(data: dict[str, Any]) -> dict[str, Any]:
    """Return a shallow copy without null values."""
    return {key: value for key, value in data.items() if value is not None}
