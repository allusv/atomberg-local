"""Sensor platform: which transport is active, and BLE signal strength."""

from __future__ import annotations

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    EntityCategory,
    SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
    UnitOfEnergy,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import AtombergCoordinator
from .entity import AtombergEntity, setup_atomberg_platform


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    def build(coordinator: AtombergCoordinator, device_id: str, device) -> list:
        entities = [
            AtombergConnectionSensor(coordinator, device_id),
            AtombergRssiSensor(coordinator, device_id),
        ]
        if device.series and device.series.upper() == "M1":
            entities.extend(
                [
                    AtombergRuntimeSensor(coordinator, device_id),
                    AtombergEnergySensor(coordinator, device_id),
                ]
            )
        return entities

    setup_atomberg_platform(hass, entry, async_add_entities, build)


class AtombergConnectionSensor(AtombergEntity, SensorEntity):
    """Active control transport: wifi / ble / offline."""

    _attr_translation_key = "connection"
    _attr_icon = "mdi:transit-connection-variant"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["wifi", "ble", "offline"]

    def __init__(self, coordinator: AtombergCoordinator, device_id: str) -> None:
        super().__init__(coordinator, device_id)
        self._attr_unique_id = self._unique_id("connection")

    @property
    def available(self) -> bool:
        return self._device_id in self.coordinator.manager.devices

    @property
    def native_value(self) -> str:
        return self.device.connection

    @property
    def extra_state_attributes(self) -> dict:
        d = self.device
        return {
            "provisioned": d.is_provisioned,
            "wifi_ip": d.wifi_ip,
            "wifi_available": d.wifi_available,
            "ble_available": d.ble_available,
        }


class AtombergRssiSensor(AtombergEntity, SensorEntity):
    """BLE signal strength."""

    _attr_translation_key = "ble_rssi"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_device_class = SensorDeviceClass.SIGNAL_STRENGTH
    _attr_native_unit_of_measurement = SIGNAL_STRENGTH_DECIBELS_MILLIWATT
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_registry_enabled_default = False

    def __init__(self, coordinator: AtombergCoordinator, device_id: str) -> None:
        super().__init__(coordinator, device_id)
        self._attr_unique_id = self._unique_id("ble_rssi")

    @property
    def available(self) -> bool:
        return self._device_id in self.coordinator.manager.devices

    @property
    def native_value(self) -> int | None:
        return self.device.ble_rssi


class AtombergRuntimeSensor(AtombergEntity, SensorEntity):
    """Cumulative runtime reported by an M1 fan."""

    _attr_translation_key = "runtime"
    _attr_device_class = SensorDeviceClass.DURATION
    _attr_native_unit_of_measurement = UnitOfTime.HOURS
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_suggested_display_precision = 2
    _attr_icon = "mdi:timer-outline"

    def __init__(self, coordinator: AtombergCoordinator, device_id: str) -> None:
        super().__init__(coordinator, device_id)
        self._attr_unique_id = self._unique_id("runtime")

    @property
    def available(self) -> bool:
        state = self.device.state
        return state is not None and state.runtime_seconds is not None

    @property
    def native_value(self) -> float | None:
        state = self.device.state
        if state is None or state.runtime_seconds is None:
            return None
        return state.runtime_seconds / 3600


class AtombergEnergySensor(AtombergEntity, SensorEntity):
    """Cumulative energy reported by an M1 fan."""

    _attr_translation_key = "energy_used"
    _attr_device_class = SensorDeviceClass.ENERGY
    _attr_native_unit_of_measurement = UnitOfEnergy.KILO_WATT_HOUR
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_suggested_display_precision = 2
    _attr_icon = "mdi:lightning-bolt"

    def __init__(self, coordinator: AtombergCoordinator, device_id: str) -> None:
        super().__init__(coordinator, device_id)
        self._attr_unique_id = self._unique_id("energy_used")

    @property
    def available(self) -> bool:
        state = self.device.state
        return state is not None and state.energy_joules is not None

    @property
    def native_value(self) -> float | None:
        state = self.device.state
        if state is None or state.energy_joules is None:
            return None
        return state.energy_joules / 3_600_000
