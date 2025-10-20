"""Sensor platform for Karino Recuperator integration."""

import logging
from typing import Any, Dict, Optional

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    PERCENTAGE,
    UnitOfTemperature,
    UnitOfPressure,
    CONCENTRATION_PARTS_PER_MILLION,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .const import (
    DEVICE_CLASSES,
    DOMAIN,
    OPERATION_MODES,
    REGISTERS,
    SENSOR_NAMES,
    STATE_CLASSES,
    UNITS,
)
from .modbus import KarinoModbusClient

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Karino Recuperator sensors based on a config entry."""
    client = hass.data[DOMAIN][entry.entry_id]["client"]
    scan_interval = hass.data[DOMAIN][entry.entry_id]["scan_interval"]
    
    coordinator = KarinoRecuperatorSensorCoordinator(
        hass, client, scan_interval
    )
    
    entities = []
    for sensor_key in REGISTERS:
        entities.append(
            KarinoRecuperatorSensor(
                coordinator,
                entry.entry_id,
                sensor_key,
            )
        )
    
    async_add_entities(entities)


class KarinoRecuperatorSensorCoordinator(DataUpdateCoordinator):
    """Class to manage fetching data from the Karino Recuperator."""

    def __init__(
        self,
        hass: HomeAssistant,
        client: KarinoModbusClient,
        scan_interval: int,
    ) -> None:
        """Initialize."""
        self.client = client
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=scan_interval,
        )

    async def _async_update_data(self) -> Dict[str, Any]:
        """Update data via library."""
        try:
            return await self.client.read_all_registers()
        except Exception as ex:
            _LOGGER.error("Error updating Karino Recuperator data: %s", ex)
            return {}


class KarinoRecuperatorSensor(SensorEntity):
    """Representation of a Karino Recuperator sensor."""

    def __init__(
        self,
        coordinator: KarinoRecuperatorSensorCoordinator,
        entry_id: str,
        sensor_key: str,
    ) -> None:
        """Initialize the sensor."""
        self.coordinator = coordinator
        self._entry_id = entry_id
        self._sensor_key = sensor_key
        self._register = REGISTERS[sensor_key]
        self._attr_name = SENSOR_NAMES[sensor_key]
        self._attr_unique_id = f"{entry_id}_{sensor_key}"
        self._attr_native_unit_of_measurement = UNITS.get(sensor_key)
        self._attr_device_class = DEVICE_CLASSES.get(sensor_key)
        self._attr_state_class = STATE_CLASSES.get(sensor_key)
        
        # Set suggested display precision for temperature sensors
        if self._attr_device_class == SensorDeviceClass.TEMPERATURE:
            self._attr_suggested_display_precision = 1
        elif self._attr_device_class == SensorDeviceClass.HUMIDITY:
            self._attr_suggested_display_precision = 0
        elif self._attr_device_class == SensorDeviceClass.PRESSURE:
            self._attr_suggested_display_precision = 0

    @property
    def device_info(self) -> DeviceInfo:
        """Return device information."""
        return DeviceInfo(
            identifiers={(DOMAIN, self._entry_id)},
            name="Karino Recuperator",
            manufacturer="Karino",
            model="Recuperator",
        )

    @property
    def available(self) -> bool:
        """Return True if entity is available."""
        return self.coordinator.last_update_success and self._sensor_key in self.coordinator.data

    @property
    def native_value(self) -> Optional[float]:
        """Return the state of the sensor."""
        if self._sensor_key not in self.coordinator.data:
            return None
        
        value = self.coordinator.data[self._sensor_key]
        
        # Handle special cases
        if self._sensor_key == "operation_mode":
            return OPERATION_MODES.get(value, f"Unknown ({value})")
        elif self._sensor_key in ["temperature_outdoor", "temperature_indoor", "temperature_exhaust", "temperature_supply"]:
            # Temperature values might need scaling (assuming they are stored as integer with 1 decimal place)
            return value / 10.0 if value is not None else None
        elif self._sensor_key in ["humidity_outdoor", "humidity_indoor", "humidity_exhaust", "humidity_supply"]:
            # Humidity values might need scaling (assuming they are stored as integer)
            return value
        elif self._sensor_key in ["fan_speed_supply", "fan_speed_exhaust", "bypass_position", "filter_status"]:
            # Percentage values
            return value
        elif self._sensor_key == "co2_level":
            # CO2 level in ppm
            return value
        elif self._sensor_key in ["pressure_supply", "pressure_exhaust"]:
            # Pressure values in Pa
            return value
        
        return value

    async def async_update(self) -> None:
        """Update the sensor."""
        await self.coordinator.async_request_refresh()

    async def async_added_to_hass(self) -> None:
        """When entity is added to hass."""
        self.async_on_remove(
            self.coordinator.async_add_listener(self._handle_coordinator_update)
        )

    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""
        self.async_write_ha_state()