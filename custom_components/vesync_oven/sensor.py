"""Sensors for VeSync ovens."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorEntityDescription
from homeassistant.const import UnitOfTemperature, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.typing import ConfigType, DiscoveryInfoType

from .const import DATA_COORDINATOR, DOMAIN
from .coordinator import VeSyncOvenCoordinator
from .entity import VeSyncOvenEntity
from .presets import capability_profile


@dataclass(frozen=True, kw_only=True)
class VeSyncOvenSensorDescription(SensorEntityDescription):
    """Description for a VeSync oven sensor."""

    value_key: str | None = None
    value_fn: Callable[[dict[str, Any]], Any] | None = None
    available_fn: Callable[[dict[str, Any]], bool] | None = None


SENSORS: tuple[VeSyncOvenSensorDescription, ...] = (
    VeSyncOvenSensorDescription(key="cook_status", name="Cook status", value_key="cookStatus"),
    VeSyncOvenSensorDescription(key="cook_mode", name="Cook mode", value_key="cookMode"),
    VeSyncOvenSensorDescription(key="mode", name="Mode", value_fn=lambda data: _active_step_value(data, "mode") or _non_empty(data.get("mode"))),
    VeSyncOvenSensorDescription(
        key="recipe_name",
        name="Recipe",
        value_fn=lambda data: _active_step_value(data, "recipeName") or _non_empty(data.get("recipeName")),
        available_fn=lambda data: bool(_active_step_value(data, "recipeName") or _non_empty(data.get("recipeName"))),
    ),
    VeSyncOvenSensorDescription(key="temp_unit", name="Temperature unit", value_key="tempUnit"),
    VeSyncOvenSensorDescription(
        key="set_temp",
        name="Target temperature",
        value_fn=lambda data: _active_step_value(data, "cookTemp") or _start_act_value(data, "cookTemp"),
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.FAHRENHEIT,
    ),
    VeSyncOvenSensorDescription(
        key="current_temp",
        name="Current temperature",
        value_fn=lambda data: _positive_value(data.get("currentTemp")),
        available_fn=lambda data: _positive_value(data.get("currentTemp")) is not None,
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.FAHRENHEIT,
        entity_registry_enabled_default=False,
    ),
    VeSyncOvenSensorDescription(
        key="preheat_temp",
        name="Preheat temperature",
        value_fn=lambda data: _positive_value(data.get("preheatTemp")),
        available_fn=lambda data: _positive_value(data.get("preheatTemp")) is not None,
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.FAHRENHEIT,
        entity_registry_enabled_default=False,
    ),
    VeSyncOvenSensorDescription(
        key="set_time",
        name="Set time",
        value_fn=lambda data: _active_step_value(data, "cookSetTime") or _start_act_value(data, "cookSetTime"),
        native_unit_of_measurement=UnitOfTime.SECONDS,
    ),
    VeSyncOvenSensorDescription(
        key="time_remaining",
        name="Time remaining",
        value_key="totalTimeRemaining",
        native_unit_of_measurement=UnitOfTime.SECONDS,
    ),
    VeSyncOvenSensorDescription(key="step_index", name="Step index", value_key="stepIndex"),
    VeSyncOvenSensorDescription(
        key="wind_mode",
        name="Wind mode",
        value_fn=lambda data: _positive_value(data.get("windMode")),
        available_fn=lambda data: _positive_value(data.get("windMode")) is not None,
        entity_registry_enabled_default=False,
    ),
)


async def async_setup_platform(
    hass: HomeAssistant,
    config: ConfigType,
    async_add_entities: AddEntitiesCallback,
    discovery_info: DiscoveryInfoType | None = None,
) -> None:
    """Set up VeSync oven sensors."""
    coordinator: VeSyncOvenCoordinator = hass.data[DOMAIN][DATA_COORDINATOR]
    entities: list[SensorEntity] = [
        VeSyncOvenSensor(coordinator, description) for description in SENSORS
    ]
    entities.append(VeSyncOvenPresetSensor(coordinator))
    entities.append(VeSyncOvenCapabilitySensor(coordinator))
    async_add_entities(entities)


class VeSyncOvenSensor(VeSyncOvenEntity, SensorEntity):
    """A VeSync oven status sensor."""

    entity_description: VeSyncOvenSensorDescription

    def __init__(
        self,
        coordinator: VeSyncOvenCoordinator,
        description: VeSyncOvenSensorDescription,
    ) -> None:
        super().__init__(
            coordinator,
            key=description.key,
            name=description.name or description.key,
        )
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        """Return the sensor value."""
        if self.entity_description.value_fn is not None:
            return self.entity_description.value_fn(self.coordinator.data)
        return self.coordinator.data.get(self.entity_description.value_key)

    @property
    def available(self) -> bool:
        """Return whether the sensor has a valid value."""
        if self.entity_description.available_fn is not None:
            return super().available and self.entity_description.available_fn(
                self.coordinator.data
            )
        return super().available


class VeSyncOvenPresetSensor(VeSyncOvenEntity, SensorEntity):
    """Expose VeSync oven preset recipes."""

    def __init__(self, coordinator: VeSyncOvenCoordinator) -> None:
        super().__init__(coordinator, key="preset_recipes", name="Preset recipes")

    @property
    def native_value(self) -> int:
        """Return the number of available preset recipes."""
        return len(self._presets)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return preset recipe details."""
        return {"presets": self._presets}

    @property
    def _presets(self) -> list[dict[str, Any]]:
        presets = self.coordinator.data.get("_presets", [])
        return presets if isinstance(presets, list) else []


class VeSyncOvenCapabilitySensor(VeSyncOvenEntity, SensorEntity):
    """Expose a redacted oven capability profile."""

    def __init__(self, coordinator: VeSyncOvenCoordinator) -> None:
        super().__init__(coordinator, key="capabilities", name="Capabilities")

    @property
    def native_value(self) -> int:
        """Return enabled capability count."""
        capabilities = self._profile["capabilities"]
        return sum(1 for enabled in capabilities.values() if enabled)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return capability details."""
        return self._profile

    @property
    def _profile(self) -> dict[str, Any]:
        presets = self.coordinator.data.get("_presets", [])
        return capability_profile(
            device=self.coordinator.client.device,
            status=self.coordinator.data,
            presets=presets if isinstance(presets, list) else [],
        )


def _active_step(data: dict[str, Any]) -> dict[str, Any]:
    steps = data.get("stepArray")
    if not isinstance(steps, list) or not steps:
        return {}

    index = data.get("stepIndex", 0)
    if not isinstance(index, int) or index < 0 or index >= len(steps):
        index = 0

    step = steps[index]
    return step if isinstance(step, dict) else {}


def _active_step_value(data: dict[str, Any], key: str) -> Any:
    return _non_empty(_active_step(data).get(key))


def _start_act_value(data: dict[str, Any], key: str) -> Any:
    start_act = data.get("startAct")
    if not isinstance(start_act, dict):
        return None
    return _non_empty(start_act.get(key))


def _positive_value(value: Any) -> Any:
    if isinstance(value, (int, float)) and value <= 0:
        return None
    return _non_empty(value)


def _non_empty(value: Any) -> Any:
    if value == "":
        return None
    return value
