"""Switch platform for Karino Recuperator integration."""

import logging
from typing import Any, Dict, Optional

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .const import (
    DOMAIN,
    REGISTERS,
)
from .modbus import KarinoModbusClient

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Karino Recuperator switches based on a config entry."""
    client = hass.data[DOMAIN][entry.entry_id]["client"]
    scan_interval = hass.data[DOMAIN][entry.entry_id]["scan_interval"]
    
    coordinator = KarinoRecuperatorSwitchCoordinator(
        hass, client, scan_interval
    )
    
    entities = [
        KarinoRecuperatorSwitch(
            coordinator,
            entry.entry_id,
            "bypass",
            "Bypass",
            REGISTERS["bypass_position"],
        ),
        KarinoRecuperatorSwitch(
            coordinator,
            entry.entry_id,
            "filter_reset",
            "Filter Reset",
            None,  # Virtual switch, not tied to a register
        ),
    ]
    
    async_add_entities(entities)


class KarinoRecuperatorSwitchCoordinator(DataUpdateCoordinator):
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


class KarinoRecuperatorSwitch(SwitchEntity):
    """Representation of a Karino Recuperator switch."""

    def __init__(
        self,
        coordinator: KarinoRecuperatorSwitchCoordinator,
        entry_id: str,
        switch_type: str,
        name: str,
        register: Optional[int],
    ) -> None:
        """Initialize the switch."""
        self.coordinator = coordinator
        self._entry_id = entry_id
        self._switch_type = switch_type
        self._register = register
        self._attr_name = name
        self._attr_unique_id = f"{entry_id}_switch_{switch_type}"
        self._attr_available = True
        self._attr_is_on = False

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
        """Return True if entity is on."""
        if self._switch_type == "bypass":
            if "bypass_position" not in self.coordinator.data:
                return False
            # Bypass is considered on if position > 50%
            bypass_position = self.coordinator.data["bypass_position"]
            return bypass_position > 50
        elif self._switch_type == "filter_reset":
            # Filter reset is a momentary switch, always return False
            return False
        
        return False

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the entity on."""
        if self._switch_type == "bypass":
            # Open bypass (100%)
            await self.coordinator.client.write_register(self._register, 100)
        elif self._switch_type == "filter_reset":
            # Reset filter (this would need to be implemented based on device protocol)
            # For now, we'll simulate it by writing to a hypothetical register
            # In a real implementation, this might trigger a specific command sequence
            _LOGGER.info("Filter reset requested")
            # This would need to be implemented based on the actual device protocol

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the entity off."""
        if self._switch_type == "bypass":
            # Close bypass (0%)
            await self.coordinator.client.write_register(self._register, 0)
        elif self._switch_type == "filter_reset":
            # Filter reset is a momentary switch, nothing to do
            pass

    async def async_toggle(self, **kwargs: Any) -> None:
        """Toggle the entity."""
        if self.is_on:
            await self.async_turn_off()
        else:
            await self.async_turn_on()

    async def async_update(self) -> None:
        """Update the switch."""
        await self.coordinator.async_request_refresh()

    async def async_added_to_hass(self) -> None:
        """When entity is added to hass."""
        self.async_on_remove(
            self.coordinator.async_add_listener(self._handle_coordinator_update)
        )

    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""
        self.async_write_ha_state()