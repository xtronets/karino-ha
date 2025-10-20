"""Fan platform for Karino Recuperator integration."""

import logging
from typing import Any, Dict, Optional

from homeassistant.components.fan import (
    FanEntity,
    FanEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .const import (
    DOMAIN,
    FAN_SPEEDS,
    REGISTERS,
)
from .modbus import KarinoModbusClient

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Karino Recuperator fans based on a config entry."""
    client = hass.data[DOMAIN][entry.entry_id]["client"]
    scan_interval = hass.data[DOMAIN][entry.entry_id]["scan_interval"]
    
    coordinator = KarinoRecuperatorFanCoordinator(
        hass, client, scan_interval
    )
    
    entities = [
        KarinoRecuperatorFan(
            coordinator,
            entry.entry_id,
            "supply",
            "Supply Fan",
            REGISTERS["fan_speed_supply"],
        ),
        KarinoRecuperatorFan(
            coordinator,
            entry.entry_id,
            "exhaust",
            "Exhaust Fan",
            REGISTERS["fan_speed_exhaust"],
        ),
    ]
    
    async_add_entities(entities)


class KarinoRecuperatorFanCoordinator(DataUpdateCoordinator):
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


class KarinoRecuperatorFan(FanEntity):
    """Representation of a Karino Recuperator fan."""

    def __init__(
        self,
        coordinator: KarinoRecuperatorFanCoordinator,
        entry_id: str,
        fan_type: str,
        name: str,
        register: int,
    ) -> None:
        """Initialize the fan."""
        self.coordinator = coordinator
        self._entry_id = entry_id
        self._fan_type = fan_type
        self._register = register
        self._attr_name = name
        self._attr_unique_id = f"{entry_id}_fan_{fan_type}"
        self._attr_supported_features = FanEntityFeature.SET_SPEED
        self._attr_speed_count = len(FAN_SPEEDS) - 1  # Exclude "off"
        self._attr_available = True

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
        return self.coordinator.last_update_success

    @property
    def is_on(self) -> bool:
        """Return true if the fan is on."""
        speed_key = f"fan_speed_{self._fan_type}"
        if speed_key not in self.coordinator.data:
            return False
        
        speed = self.coordinator.data[speed_key]
        return speed > 0

    @property
    def percentage(self) -> Optional[int]:
        """Return the current speed percentage."""
        speed_key = f"fan_speed_{self._fan_type}"
        if speed_key not in self.coordinator.data:
            return None
        
        speed = self.coordinator.data[speed_key]
        if speed == 0:
            return 0
        
        # Convert speed (0-4) to percentage (0-100)
        return int((speed / 4) * 100)

    @property
    def speed_list(self) -> list[str]:
        """Get the list of available speeds."""
        return [FAN_SPEEDS[i] for i in range(1, len(FAN_SPEEDS))]

    async def async_turn_on(
        self,
        percentage: Optional[int] = None,
        preset_mode: Optional[str] = None,
        **kwargs: Any,
    ) -> None:
        """Turn on the fan."""
        if percentage is None:
            percentage = 50  # Default to medium speed
        
        await self.async_set_percentage(percentage)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn off the fan."""
        await self.coordinator.client.write_register(self._register, 0)

    async def async_set_percentage(self, percentage: int) -> None:
        """Set the speed percentage of the fan."""
        # Convert percentage (0-100) to speed (0-4)
        if percentage == 0:
            speed = 0
        elif percentage <= 25:
            speed = 1
        elif percentage <= 50:
            speed = 2
        elif percentage <= 75:
            speed = 3
        else:
            speed = 4
        
        await self.coordinator.client.write_register(self._register, speed)

    async def async_update(self) -> None:
        """Update the fan."""
        await self.coordinator.async_request_refresh()

    async def async_added_to_hass(self) -> None:
        """When entity is added to hass."""
        self.async_on_remove(
            self.coordinator.async_add_listener(self._handle_coordinator_update)
        )

    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""
        self.async_write_ha_state()