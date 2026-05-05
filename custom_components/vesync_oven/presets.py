"""Preset and capability helpers for VeSync ovens."""

from __future__ import annotations

from typing import Any

from homeassistant.exceptions import HomeAssistantError

DEFAULT_RECIPE_TYPE = 3
START_CONFIRMATION_PENDING = True
START_IMMEDIATELY = False

STATUS_METHOD = "getOvenStatusV2"
PRESET_METHOD = "getPresetRecipe"
CONTROL_METHODS = (
    "endCook",
    "preheatCook",
    "quitSyncFinish",
    "setLevel",
    "setLightSwitch",
    "setTempUnit",
    "setTimeOrTemp",
    "skipStep",
    "startCook",
    "startMultiCook",
    "startStepCook",
    "updatePresetRecipe",
    "resetPresetRecipe",
    "resetAllPresetRecipe",
)


def normalize_temp_unit(unit: str | None) -> str:
    """Return VeSync's lowercase temperature unit."""
    normalized = (unit or "f").lower()
    if normalized not in {"f", "c"}:
        raise HomeAssistantError(f"Unsupported VeSync oven temperature unit: {unit}")
    return normalized


def preset_modes(presets: list[dict[str, Any]]) -> list[str]:
    """Return sorted preset mode names."""
    modes = {mode for preset in presets if (mode := _string_value(preset, "mode"))}
    return sorted(modes)


def find_preset(presets: list[dict[str, Any]], mode: str) -> dict[str, Any]:
    """Find a preset by mode, case-insensitively."""
    requested = mode.casefold()
    for preset in presets:
        preset_mode = _string_value(preset, "mode")
        if preset_mode and preset_mode.casefold() == requested:
            return preset
    modes = ", ".join(preset_modes(presets)) or "none"
    raise HomeAssistantError(f"VeSync oven preset {mode!r} not found; available: {modes}")


def build_start_preset_kwargs(
    presets: list[dict[str, Any]],
    *,
    mode: str,
    cook_set_time: int | None = None,
    cook_temp: int | None = None,
    temp_unit: str | None = None,
    ready_start: bool = START_IMMEDIATELY,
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
) -> dict[str, Any]:
    """Build ``async_start_cook`` kwargs from a live preset."""
    preset = find_preset(presets, mode)
    selected_mode = _required_string(preset, "mode")
    selected_time = _optional_int(cook_set_time, "cook_set_time")
    if selected_time is None:
        selected_time = _required_int(preset, "cookSetTime")
    selected_temp = _optional_int(cook_temp, "cook_temp")
    if selected_temp is None:
        selected_temp = _required_int(preset, "cookTemp")

    selected_level = _optional_int(level, "level")
    if selected_level is None:
        selected_level = _optional_int(preset.get("level"), "preset level")

    selected_shake = _optional_int(shake_time, "shake_time")
    if selected_shake is None:
        selected_shake = _optional_int(preset.get("shakeTime"), "preset shakeTime")

    start_act = _drop_none(
        {
            "level": selected_level,
            "slices": _optional_int(slices, "slices")
            if slices is not None
            else _optional_int(preset.get("slices"), "preset slices"),
            "shade": _optional_int(shade, "shade")
            if shade is not None
            else _optional_int(preset.get("shade"), "preset shade"),
            "preheatTemp": _optional_int(preheat_temp, "preheat_temp") or 0,
            "shakeTime": selected_shake,
            "windMode": _optional_int(wind_mode, "wind_mode"),
            "taste": _optional_int(taste, "taste"),
            "customExpand": custom_expand,
        }
    )

    preset_temp_unit = _string_value(preset, "tempUnit")
    return {
        "mode": selected_mode,
        "cook_set_time": selected_time,
        "cook_temp": selected_temp,
        "recipe_id": _optional_int(recipe_id, "recipe_id") or 0,
        "recipe_name": recipe_name if recipe_name is not None else selected_mode,
        "recipe_type": _optional_int(recipe_type, "recipe_type") or DEFAULT_RECIPE_TYPE,
        "has_preheat": _normalize_flag(has_preheat),
        "temp_unit": normalize_temp_unit(temp_unit or preset_temp_unit),
        "ready_start": ready_start,
        "has_warm": has_warm if has_warm is not None else bool(preset.get("hasWarm", False)),
        "start_act": start_act,
    }


def capability_profile(
    *,
    device: dict[str, Any] | None,
    status: dict[str, Any],
    presets: list[dict[str, Any]],
) -> dict[str, Any]:
    """Return a redacted capability profile for HA attributes/diagnostics."""
    status_keys = sorted(key for key in status if not key.startswith("_"))
    capabilities = {
        "status": bool(status_keys),
        "presets": bool(presets),
        "door": "openDoor" in status,
        "light": "light" in status,
        "temperature": "currentTemp" in status,
        "time_remaining": "totalTimeRemaining" in status,
        "step_cook": "stepArray" in status or "stepIndex" in status,
        "wind_mode": "windMode" in status,
    }
    return {
        "device": _redacted_device(device or {}),
        "status_keys": status_keys,
        "preset_modes": preset_modes(presets),
        "preset_count": len(presets),
        "capabilities": capabilities,
        "known_methods": [PRESET_METHOD, STATUS_METHOD, *CONTROL_METHODS],
    }


def _normalize_flag(value: int | None) -> int:
    if value is None:
        return 0
    flag = _optional_int(value, "flag")
    if flag not in {0, 1}:
        raise HomeAssistantError("VeSync oven flag values must be 0 or 1")
    return flag


def _optional_int(value: Any, name: str) -> int | None:
    if value is None:
        return None
    if isinstance(value, bool):
        raise HomeAssistantError(f"VeSync oven {name} must be a number")
    try:
        integer = int(value)
    except (TypeError, ValueError) as err:
        raise HomeAssistantError(f"VeSync oven {name} must be a number") from err
    if integer < 0:
        raise HomeAssistantError(f"VeSync oven {name} must be non-negative")
    return integer


def _required_int(data: dict[str, Any], key: str) -> int:
    value = _optional_int(data.get(key), key)
    if value is None:
        raise HomeAssistantError(f"VeSync oven preset is missing {key}")
    return value


def _string_value(data: dict[str, Any], key: str) -> str | None:
    value = data.get(key)
    if value is None:
        return None
    return str(value)


def _required_string(data: dict[str, Any], key: str) -> str:
    value = _string_value(data, key)
    if not value:
        raise HomeAssistantError(f"VeSync oven preset is missing {key}")
    return value


def _drop_none(data: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in data.items() if value is not None}


def _redacted_device(device: dict[str, Any]) -> dict[str, Any]:
    return {
        key: device.get(key)
        for key in (
            "deviceName",
            "deviceType",
            "configModule",
            "deviceRegion",
            "currentFirmVersion",
            "subDeviceNo",
        )
        if key in device
    }
