"""Constants for the VeSync oven integration."""

from __future__ import annotations

from datetime import timedelta

DOMAIN = "vesync_oven"

CONF_COUNTRY_CODE = "country_code"
CONF_DEVICE_NAME = "device_name"
CONF_DEVICE_TYPE = "device_type"

DEFAULT_COUNTRY_CODE = "US"
DEFAULT_DEVICE_TYPE = "CS100-AO"
DEFAULT_SCAN_INTERVAL = timedelta(seconds=30)

DATA_CLIENT = "client"
DATA_COORDINATOR = "coordinator"

DEVICE_TYPE_CS100_AO = "CS100-AO"
METHOD_END_COOK = "endCook"
METHOD_GET_OVEN_STATUS_V2 = "getOvenStatusV2"
METHOD_GET_PRESET_RECIPE = "getPresetRecipe"
METHOD_PREHEAT_COOK = "preheatCook"
METHOD_QUIT_SYNC_FINISH = "quitSyncFinish"
METHOD_RESET_ALL_PRESET_RECIPE = "resetAllPresetRecipe"
METHOD_RESET_PRESET_RECIPE = "resetPresetRecipe"
METHOD_SET_LEVEL = "setLevel"
METHOD_SET_LIGHT_SWITCH = "setLightSwitch"
METHOD_SET_TEMP_UNIT = "setTempUnit"
METHOD_SET_TIME_OR_TEMP = "setTimeOrTemp"
METHOD_SKIP_STEP = "skipStep"
METHOD_START_COOK = "startCook"
METHOD_START_MULTI_COOK = "startMultiCook"
METHOD_START_STEP_COOK = "startStepCook"
METHOD_UPDATE_PRESET_RECIPE = "updatePresetRecipe"

SERVICE_END_COOK = "end_cook"
SERVICE_PREHEAT_COOK = "preheat_cook"
SERVICE_QUIT_SYNC_FINISH = "quit_sync_finish"
SERVICE_RAW_BYPASS = "raw_bypass"
SERVICE_REFRESH = "refresh"
SERVICE_REFRESH_PRESETS = "refresh_presets"
SERVICE_RESET_ALL_PRESET_RECIPES = "reset_all_preset_recipes"
SERVICE_RESET_PRESET_RECIPE = "reset_preset_recipe"
SERVICE_SET_LEVEL = "set_level"
SERVICE_SET_LIGHT = "set_light"
SERVICE_SET_TEMP_UNIT = "set_temp_unit"
SERVICE_SET_TIME = "set_time"
SERVICE_SKIP_STEP = "skip_step"
SERVICE_START_COOK = "start_cook"
SERVICE_START_MULTI_COOK = "start_multi_cook"
SERVICE_START_PRESET = "start_preset"
SERVICE_START_STEP_COOK = "start_step_cook"
SERVICE_UPDATE_PRESET_RECIPE = "update_preset_recipe"
