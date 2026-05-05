"""Home Assistant integration for Cosori ovens on VeSync."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from homeassistant.const import (
    CONF_NAME,
    CONF_PASSWORD,
    CONF_SCAN_INTERVAL,
    CONF_USERNAME,
    EVENT_HOMEASSISTANT_STOP,
)
from homeassistant.core import Event, HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError
import homeassistant.helpers.config_validation as cv
from homeassistant.helpers import discovery
from homeassistant.helpers.typing import ConfigType

from .client import VeSyncOvenClient
from .const import (
    CONF_COUNTRY_CODE,
    CONF_DEVICE_NAME,
    CONF_DEVICE_TYPE,
    DATA_CLIENT,
    DATA_COORDINATOR,
    DEFAULT_COUNTRY_CODE,
    DEFAULT_DEVICE_TYPE,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    SERVICE_END_COOK,
    SERVICE_PREHEAT_COOK,
    SERVICE_QUIT_SYNC_FINISH,
    SERVICE_RAW_BYPASS,
    SERVICE_REFRESH,
    SERVICE_REFRESH_PRESETS,
    SERVICE_RESET_ALL_PRESET_RECIPES,
    SERVICE_RESET_PRESET_RECIPE,
    SERVICE_SET_LEVEL,
    SERVICE_SET_LIGHT,
    SERVICE_SET_TEMP_UNIT,
    SERVICE_SET_TIME,
    SERVICE_SKIP_STEP,
    SERVICE_START_COOK,
    SERVICE_START_MULTI_COOK,
    SERVICE_START_PRESET,
    SERVICE_START_STEP_COOK,
    SERVICE_UPDATE_PRESET_RECIPE,
)
from .coordinator import VeSyncOvenCoordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS = ("sensor", "binary_sensor", "switch", "select")
CONFIRM_MODIFY_PRESETS = "MODIFY_PRESETS"
CONFIRM_RAW_BYPASS = "RAW_BYPASS"
CONFIRM_START_OVEN = "START_OVEN"
ACTIVE_COOK_STATUSES = (
    "cooking",
    "heating",
    "keeping",
)

NON_NEGATIVE_INT = vol.All(vol.Coerce(int), vol.Range(min=0))
TEMP_UNIT_SCHEMA = vol.All(cv.string, vol.Lower, vol.In(("f", "c")))
SERVICE_SET_LIGHT_SCHEMA = vol.Schema({vol.Required("enabled"): cv.boolean})
SERVICE_SET_TEMP_UNIT_SCHEMA = vol.Schema({vol.Required("unit"): TEMP_UNIT_SCHEMA})
SERVICE_SET_TIME_SCHEMA = vol.Schema(
    {
        vol.Required("cook_set_time"): NON_NEGATIVE_INT,
        vol.Optional("has_linkage", default=False): cv.boolean,
    }
)
SERVICE_SET_LEVEL_SCHEMA = vol.Schema(
    {
        vol.Required("id"): NON_NEGATIVE_INT,
        vol.Required("level"): NON_NEGATIVE_INT,
        vol.Required("type"): cv.string,
    }
)
SERVICE_SKIP_STEP_SCHEMA = vol.Schema({vol.Required("type"): cv.string})
PRESET_OVERRIDE_FIELDS = {
    vol.Optional("cook_set_time"): NON_NEGATIVE_INT,
    vol.Optional("cook_temp"): NON_NEGATIVE_INT,
    vol.Optional("temp_unit"): TEMP_UNIT_SCHEMA,
    vol.Optional("has_preheat"): vol.All(vol.Coerce(int), vol.In((0, 1))),
    vol.Optional("recipe_id"): NON_NEGATIVE_INT,
    vol.Optional("recipe_name"): cv.string,
    vol.Optional("recipe_type"): NON_NEGATIVE_INT,
    vol.Optional("has_warm"): cv.boolean,
    vol.Optional("level"): NON_NEGATIVE_INT,
    vol.Optional("slices"): NON_NEGATIVE_INT,
    vol.Optional("shade"): NON_NEGATIVE_INT,
    vol.Optional("preheat_temp"): NON_NEGATIVE_INT,
    vol.Optional("shake_time"): NON_NEGATIVE_INT,
    vol.Optional("wind_mode"): NON_NEGATIVE_INT,
    vol.Optional("taste"): NON_NEGATIVE_INT,
    vol.Optional("custom_expand"): dict,
}
SERVICE_START_PRESET_SCHEMA = vol.Schema(
    {
        vol.Required("confirm"): vol.Equal(CONFIRM_START_OVEN),
        vol.Required("mode"): cv.string,
        vol.Optional("ready_start", default=False): cv.boolean,
        **PRESET_OVERRIDE_FIELDS,
    }
)
SERVICE_START_COOK_SCHEMA = vol.Schema(
    {
        vol.Required("confirm"): vol.Equal(CONFIRM_START_OVEN),
        vol.Required("mode"): cv.string,
        vol.Required("cook_set_time"): NON_NEGATIVE_INT,
        vol.Required("cook_temp"): NON_NEGATIVE_INT,
        vol.Optional("recipe_id", default=0): NON_NEGATIVE_INT,
        vol.Optional("recipe_name", default=""): cv.string,
        vol.Optional("recipe_type", default=3): NON_NEGATIVE_INT,
        vol.Optional("has_preheat", default=0): vol.All(vol.Coerce(int), vol.In((0, 1))),
        vol.Optional("temp_unit", default="f"): TEMP_UNIT_SCHEMA,
        vol.Optional("ready_start", default=False): cv.boolean,
        vol.Optional("has_warm", default=False): cv.boolean,
        vol.Optional("has_linkage", default=False): cv.boolean,
        vol.Optional("category_id"): NON_NEGATIVE_INT,
        vol.Optional("upc"): cv.string,
        vol.Optional("preset_id"): cv.string,
        vol.Optional("level"): NON_NEGATIVE_INT,
        vol.Optional("slices"): NON_NEGATIVE_INT,
        vol.Optional("shade"): NON_NEGATIVE_INT,
        vol.Optional("preheat_temp"): NON_NEGATIVE_INT,
        vol.Optional("shake_time"): NON_NEGATIVE_INT,
        vol.Optional("wind_mode"): NON_NEGATIVE_INT,
        vol.Optional("taste"): NON_NEGATIVE_INT,
        vol.Optional("custom_expand"): dict,
        vol.Optional("start_act", default={}): dict,
    }
)
SERVICE_START_STEP_COOK_SCHEMA = vol.Schema(
    {
        vol.Required("confirm"): vol.Equal(CONFIRM_START_OVEN),
        vol.Required("steps"): list,
        vol.Optional("has_preheat", default=0): vol.All(vol.Coerce(int), vol.In((0, 1))),
        vol.Optional("preheat_temp", default=0): NON_NEGATIVE_INT,
        vol.Optional("temp_unit", default="f"): TEMP_UNIT_SCHEMA,
        vol.Optional("ready_start", default=True): cv.boolean,
    }
)
SERVICE_START_MULTI_COOK_SCHEMA = vol.Schema(
    {
        vol.Required("confirm"): vol.Equal(CONFIRM_START_OVEN),
        vol.Required("sync_type"): NON_NEGATIVE_INT,
        vol.Required("temp_unit"): TEMP_UNIT_SCHEMA,
        vol.Required("work_chamber"): NON_NEGATIVE_INT,
        vol.Optional("ready_start", default=True): cv.boolean,
        vol.Required("cook_configs"): list,
    }
)
SERVICE_PREHEAT_COOK_SCHEMA = vol.Schema(
    {vol.Required("confirm"): vol.Equal(CONFIRM_START_OVEN)}
)
SERVICE_RESET_PRESET_RECIPE_SCHEMA = vol.Schema(
    {
        vol.Required("confirm"): vol.Equal(CONFIRM_MODIFY_PRESETS),
        vol.Required("mode"): cv.string,
        vol.Optional("level"): NON_NEGATIVE_INT,
    }
)
SERVICE_RESET_ALL_PRESET_RECIPES_SCHEMA = vol.Schema(
    {vol.Required("confirm"): vol.Equal(CONFIRM_MODIFY_PRESETS)}
)
SERVICE_UPDATE_PRESET_RECIPE_SCHEMA = vol.Schema(
    {
        vol.Required("confirm"): vol.Equal(CONFIRM_MODIFY_PRESETS),
        vol.Required("recipe"): dict,
    }
)
SERVICE_RAW_BYPASS_SCHEMA = vol.Schema(
    {
        vol.Required("confirm"): vol.Equal(CONFIRM_RAW_BYPASS),
        vol.Required("method"): cv.string,
        vol.Optional("data", default={}): dict,
    }
)

CONFIG_SCHEMA = vol.Schema(
    {
        DOMAIN: vol.Schema(
            {
                vol.Optional(CONF_USERNAME): cv.string,
                vol.Optional(CONF_PASSWORD): cv.string,
                vol.Optional(CONF_COUNTRY_CODE, default=DEFAULT_COUNTRY_CODE): cv.string,
                vol.Optional(CONF_DEVICE_TYPE, default=DEFAULT_DEVICE_TYPE): cv.string,
                vol.Optional(CONF_DEVICE_NAME): cv.string,
                vol.Optional(CONF_NAME): cv.string,
                vol.Optional(
                    CONF_SCAN_INTERVAL,
                    default=DEFAULT_SCAN_INTERVAL,
                ): cv.time_period,
            }
        )
    },
    extra=vol.ALLOW_EXTRA,
)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up the VeSync oven integration from YAML."""
    conf: dict[str, Any] | None = config.get(DOMAIN)
    if conf is None:
        return True

    username, password = _get_credentials(hass, conf)
    client = VeSyncOvenClient(
        username=username,
        password=password,
        country_code=conf[CONF_COUNTRY_CODE],
        time_zone=hass.config.time_zone,
    )
    await client.async_login()
    await client.async_select_device(
        device_type=conf[CONF_DEVICE_TYPE],
        device_name=conf.get(CONF_DEVICE_NAME),
    )

    coordinator = VeSyncOvenCoordinator(
        hass,
        client,
        update_interval=conf[CONF_SCAN_INTERVAL],
    )
    await coordinator.async_refresh()

    hass.data[DOMAIN] = {
        DATA_CLIENT: client,
        DATA_COORDINATOR: coordinator,
    }

    async def _async_stop(event: Event) -> None:
        await client.async_close()

    hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, _async_stop)

    async def _async_end_cook(call: ServiceCall) -> None:
        await client.async_end_cook()
        await coordinator.async_request_refresh()

    async def _async_refresh(call: ServiceCall) -> None:
        await coordinator.async_request_refresh()

    async def _async_refresh_presets(call: ServiceCall) -> None:
        await coordinator.async_refresh_presets()

    async def _async_set_light(call: ServiceCall) -> None:
        await client.async_set_light(call.data["enabled"])
        await coordinator.async_request_refresh()

    async def _async_set_temp_unit(call: ServiceCall) -> None:
        await client.async_set_temp_unit(call.data["unit"])
        await coordinator.async_request_refresh()

    async def _async_set_time(call: ServiceCall) -> None:
        await client.async_set_time(
            call.data["cook_set_time"],
            call.data["has_linkage"],
        )
        await coordinator.async_request_refresh()

    async def _async_set_level(call: ServiceCall) -> None:
        await client.async_set_level(
            call.data["id"],
            call.data["level"],
            call.data["type"],
        )
        await coordinator.async_request_refresh()

    async def _async_skip_step(call: ServiceCall) -> None:
        await client.async_skip_step(call.data["type"])
        await coordinator.async_request_refresh()

    async def _async_preheat_cook(call: ServiceCall) -> None:
        _ensure_safe_to_start(coordinator)
        await client.async_preheat_cook()
        await coordinator.async_request_refresh()

    async def _async_quit_sync_finish(call: ServiceCall) -> None:
        await client.async_quit_sync_finish()
        await coordinator.async_request_refresh()

    async def _async_start_cook(call: ServiceCall) -> None:
        _ensure_safe_to_start(coordinator)
        start_act = dict(call.data["start_act"])
        for service_key, payload_key in (
            ("level", "level"),
            ("slices", "slices"),
            ("shade", "shade"),
            ("preheat_temp", "preheatTemp"),
            ("shake_time", "shakeTime"),
            ("wind_mode", "windMode"),
            ("taste", "taste"),
            ("custom_expand", "customExpand"),
        ):
            if service_key in call.data:
                start_act[payload_key] = call.data[service_key]

        await client.async_start_cook(
            mode=call.data["mode"],
            cook_set_time=call.data["cook_set_time"],
            cook_temp=call.data["cook_temp"],
            recipe_id=call.data["recipe_id"],
            recipe_name=call.data["recipe_name"],
            recipe_type=call.data["recipe_type"],
            has_preheat=call.data["has_preheat"],
            temp_unit=call.data["temp_unit"],
            ready_start=call.data["ready_start"],
            has_warm=call.data["has_warm"],
            has_linkage=call.data["has_linkage"],
            category_id=call.data.get("category_id"),
            upc=call.data.get("upc"),
            preset_id=call.data.get("preset_id"),
            start_act=start_act,
        )
        await coordinator.async_request_refresh()

    async def _async_start_preset(call: ServiceCall) -> None:
        _ensure_safe_to_start(coordinator)
        await client.async_start_preset(
            mode=call.data["mode"],
            cook_set_time=call.data.get("cook_set_time"),
            cook_temp=call.data.get("cook_temp"),
            temp_unit=call.data.get("temp_unit"),
            ready_start=call.data["ready_start"],
            has_preheat=call.data.get("has_preheat"),
            recipe_id=call.data.get("recipe_id"),
            recipe_name=call.data.get("recipe_name"),
            recipe_type=call.data.get("recipe_type"),
            has_warm=call.data.get("has_warm"),
            level=call.data.get("level"),
            slices=call.data.get("slices"),
            shade=call.data.get("shade"),
            preheat_temp=call.data.get("preheat_temp"),
            shake_time=call.data.get("shake_time"),
            wind_mode=call.data.get("wind_mode"),
            taste=call.data.get("taste"),
            custom_expand=call.data.get("custom_expand"),
        )
        await coordinator.async_request_refresh()

    async def _async_start_step_cook(call: ServiceCall) -> None:
        _ensure_safe_to_start(coordinator)
        await client.async_start_step_cook(
            steps=call.data["steps"],
            has_preheat=call.data["has_preheat"],
            preheat_temp=call.data["preheat_temp"],
            temp_unit=call.data["temp_unit"],
            ready_start=call.data["ready_start"],
        )
        await coordinator.async_request_refresh()

    async def _async_start_multi_cook(call: ServiceCall) -> None:
        _ensure_safe_to_start(coordinator)
        await client.async_start_multi_cook(
            sync_type=call.data["sync_type"],
            temp_unit=call.data["temp_unit"],
            work_chamber=call.data["work_chamber"],
            ready_start=call.data["ready_start"],
            cook_configs=call.data["cook_configs"],
        )
        await coordinator.async_request_refresh()

    async def _async_reset_all_preset_recipes(call: ServiceCall) -> None:
        await client.async_reset_all_preset_recipes()
        await coordinator.async_refresh_presets()

    async def _async_reset_preset_recipe(call: ServiceCall) -> None:
        await client.async_reset_preset_recipe(
            mode=call.data["mode"],
            level=call.data.get("level"),
        )
        await coordinator.async_refresh_presets()

    async def _async_update_preset_recipe(call: ServiceCall) -> None:
        await client.async_update_preset_recipe(call.data["recipe"])
        await coordinator.async_refresh_presets()

    async def _async_raw_bypass(call: ServiceCall) -> None:
        await client.async_raw_bypass(call.data["method"], call.data["data"])
        await coordinator.async_request_refresh()

    hass.services.async_register(DOMAIN, SERVICE_END_COOK, _async_end_cook)
    hass.services.async_register(DOMAIN, SERVICE_REFRESH, _async_refresh)
    hass.services.async_register(
        DOMAIN,
        SERVICE_REFRESH_PRESETS,
        _async_refresh_presets,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SET_LIGHT,
        _async_set_light,
        schema=SERVICE_SET_LIGHT_SCHEMA,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SET_TEMP_UNIT,
        _async_set_temp_unit,
        schema=SERVICE_SET_TEMP_UNIT_SCHEMA,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SET_TIME,
        _async_set_time,
        schema=SERVICE_SET_TIME_SCHEMA,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SET_LEVEL,
        _async_set_level,
        schema=SERVICE_SET_LEVEL_SCHEMA,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SKIP_STEP,
        _async_skip_step,
        schema=SERVICE_SKIP_STEP_SCHEMA,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_PREHEAT_COOK,
        _async_preheat_cook,
        schema=SERVICE_PREHEAT_COOK_SCHEMA,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_QUIT_SYNC_FINISH,
        _async_quit_sync_finish,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_START_COOK,
        _async_start_cook,
        schema=SERVICE_START_COOK_SCHEMA,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_START_PRESET,
        _async_start_preset,
        schema=SERVICE_START_PRESET_SCHEMA,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_START_STEP_COOK,
        _async_start_step_cook,
        schema=SERVICE_START_STEP_COOK_SCHEMA,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_START_MULTI_COOK,
        _async_start_multi_cook,
        schema=SERVICE_START_MULTI_COOK_SCHEMA,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_RESET_ALL_PRESET_RECIPES,
        _async_reset_all_preset_recipes,
        schema=SERVICE_RESET_ALL_PRESET_RECIPES_SCHEMA,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_RESET_PRESET_RECIPE,
        _async_reset_preset_recipe,
        schema=SERVICE_RESET_PRESET_RECIPE_SCHEMA,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_UPDATE_PRESET_RECIPE,
        _async_update_preset_recipe,
        schema=SERVICE_UPDATE_PRESET_RECIPE_SCHEMA,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_RAW_BYPASS,
        _async_raw_bypass,
        schema=SERVICE_RAW_BYPASS_SCHEMA,
    )

    for platform in PLATFORMS:
        hass.async_create_task(
            discovery.async_load_platform(hass, platform, DOMAIN, {}, config)
        )

    _LOGGER.info("Loaded VeSync oven device %s", client.device.get("deviceName"))
    return True


def _get_credentials(hass: HomeAssistant, conf: dict[str, Any]) -> tuple[str, str]:
    username = conf.get(CONF_USERNAME)
    password = conf.get(CONF_PASSWORD)
    if username and password:
        return username, password

    for entry in hass.config_entries.async_entries("vesync"):
        entry_username = entry.data.get(CONF_USERNAME)
        entry_password = entry.data.get(CONF_PASSWORD)
        if entry_username and entry_password:
            return entry_username, entry_password

    raise HomeAssistantError(
        "vesync_oven needs username/password or an existing VeSync config entry"
    )


def _ensure_safe_to_start(coordinator: VeSyncOvenCoordinator) -> None:
    """Refuse heat-start requests that are unsafe from current HA state."""
    if coordinator.data.get("openDoor"):
        raise HomeAssistantError("Refusing to start VeSync oven while the door is open")

    cook_status = str(coordinator.data.get("cookStatus") or "").casefold()
    if any(status in cook_status for status in ACTIVE_COOK_STATUSES):
        raise HomeAssistantError(
            f"Refusing to start VeSync oven while cookStatus is {cook_status!r}"
        )
