# VeSync Oven

Control your air fryer from HA.

VeSync Oven is a Home Assistant custom integration for Cosori/VeSync kitchen
devices that are not exposed by the stock Home Assistant VeSync integration or
by pyvesync's legacy kitchen device models.

The integration talks to VeSync's `bypassV2` kitchen API and exposes oven state,
presets, and guarded cook-start services. It was developed against a Cosori
CS100-AO toaster oven and is structured around live device capabilities so more
Cosori ovens and air fryers can be added without hardcoding every model first.

## Features

- Polls `getOvenStatusV2` for cook state.
- Reads live preset recipes from `getPresetRecipe`.
- Exposes active preset, cook status, target temperature, set time, time
  remaining, door, light, and capability diagnostics.
- Starts a cook from a preset with `vesync_oven.start_preset`.
- Keeps low-level research services available for additional device support.
- Requires explicit `confirm: START_OVEN` for heat-start services.
- Refuses heat-start services when Home Assistant sees the door open or an
  active cook/heating/keeping state.
- Marks unsupported or currently invalid raw values unavailable instead of
  exposing fake zeroes.

## Installation

### HACS custom repository

1. Add `https://github.com/ctoth/ha-vesync-oven` as a HACS custom repository.
2. Select category `Integration`.
3. Install `VeSync Oven`.
4. Restart Home Assistant.

### Manual

Place `custom_components/vesync_oven` in your Home Assistant configuration
directory and restart Home Assistant.

## Configuration

This integration is configured in YAML:

```yaml
vesync_oven:
  device_type: CS100-AO
  scan_interval:
    seconds: 30
```

If `username` and `password` are omitted, the integration reuses credentials
from an existing Home Assistant `vesync` config entry.

Optional keys:

```yaml
vesync_oven:
  username: your-vesync-email
  password: your-vesync-password
  country_code: US
  device_type: CS100-AO
  device_name: Toaster oven
```

## Starting a Cook

Use `vesync_oven.start_preset` for normal operation:

```yaml
service: vesync_oven.start_preset
data:
  confirm: START_OVEN
  mode: Bake
  cook_set_time: 600
  cook_temp: 400
  temp_unit: F
```

`ready_start` defaults to `false`. On the tested CS100-AO, `ready_start: true`
places the oven into the app's confirmation-pending `ready` state; `false`
starts the cook immediately.

## Entities

Typical entities include:

- `sensor.<oven>_cook_status`
- `sensor.<oven>_mode`
- `sensor.<oven>_target_temperature`
- `sensor.<oven>_set_time`
- `sensor.<oven>_time_remaining`
- `sensor.<oven>_temperature_unit`
- `sensor.<oven>_preset_recipes`
- `sensor.<oven>_capabilities`
- `binary_sensor.<oven>_door`
- `binary_sensor.<oven>_light`
- `switch.<oven>_light`
- `select.<oven>_selected_preset`

Some optional raw sensors are disabled by default or become unavailable when the
device does not report a valid value.

## Device Support

Known tested device:

- Cosori CS100-AO toaster oven

The integration should be able to inspect other VeSync kitchen devices that
support the same `bypassV2` status/preset methods. Open an issue with the
redacted capability sensor attributes and preset list for additional models.

## Safety

This is a cloud integration that can start a heating appliance. Keep the oven
physically clear, do not rely on Home Assistant as the only safety system, and
prefer supervised testing for new models.

## License

MIT
