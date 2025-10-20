"""Climate platform for Karino Recuperator integration."""

import logging
from typing import Any, Dict, List, Optional

from homeassistant.components.climate import (
    ClimateEntity,
    ClimateEntityFeature,
    HVACMode,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_TEMPERATURE, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .const import (
    DOMAIN,
    OPERATION_MODES,
    REGISTERS,
)
from .modbus import KarinoModbusClient

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Karino Recuperator climate based on a config entry."""
    client = hass.data[DOMAIN][entry.entry_id]["client"]
    scan_interval = hass.data[DOMAIN][entry.entry_id]["scan_interval"]
    
    coordinator = KarinoRecuperatorClimateCoordinator(
        hass, client, scan_interval
    )
    
    entities = [
        KarinoRecuperatorClimate(
            coordinator,
            entry.entry_id,
        ),
    ]
    
    async_add_entities(entities)


class KarinoRecuperatorClimateCoordinator(DataUpdateCoordinator):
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


class KarinoRecuperatorClimate(ClimateEntity):
    """Representation of a Karino Recuperator climate device."""

    def __init__(
        self,
        coordinator: KarinoRecuperatorClimateCoordinator,
        entry_id: str,
    ) -> None:
        """Initialize the climate device."""
        self.coordinator = coordinator
        self._entry_id = entry_id
        self._attr_name = "Karino Recuperator"
        self._attr_unique_id = f"{entry_id}_climate"
        self._attr_temperature_unit = UnitOfTemperature.CELSIUS
        self._attr_supported_features = ClimateEntityFeature.PRESET_MODE
        self._attr_hvac_modes = [HVACMode.OFF, HVACMode.AUTO, HVACMode.FAN_ONLY]
        self._attr_preset_modes = list(OPERATION_MODES.values())
        self._attr_current_temperature = None
        self._attr_target_temperature = None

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
    def hvac_mode(self) -> Optional[HVACMode]:
        """Return hvac operation."""
        if "operation_mode" not in self.coordinator.data:
            return None
        
        mode = self.coordinator.data["operation_mode"]
        if mode == 0:  # off
            return HVACMode.OFF
        elif mode == 1:  # auto
            return HVACMode.AUTO
        else:  # manual, boost, night, away
            return HVACMode.FAN_ONLY

    @property
    def preset_mode(self) -> Optional[str]:
        """Return the current preset mode."""
        if "operation_mode" not in self.coordinator.data:
            return None
        
        mode = self.coordinator.data["operation_mode"]
        return OPERATION_MODES.get(mode, "unknown")

    @property
    def current_temperature(self) -> Optional[float]:
        """Return the current temperature."""
        if "temperature_indoor" not in self.coordinator.data:
            return None
        
        temp = self.coordinator.data["temperature_indoor"]
        return temp / 10.0 if temp is not None else None

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        """Set new target hvac mode."""
        if hvac_mode == HVACMode.OFF:
            await self.coordinator.client.write_register(REGISTERS["operation_mode"], 0)
        elif hvac_mode == HVACMode.AUTO:
            await self.coordinator.client.write_register(REGISTERS["operation_mode"], 1)
        elif hvac_mode == HVACMode.FAN_ONLY:
            # Default to manual mode for fan control
            await self.coordinator.client.write_register(REGISTERS["operation_mode"], 2)

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        """Set new preset mode."""
        # Find the mode value from the preset name
        mode_value = None
        for value, name in OPERATION_MODES.items():
            if name == preset_mode:
                mode_value = value
                break
        
        if mode_value is not None:
            await self.coordinator.client.write_register(REGISTERS["operation_mode"], mode_value)

    async def async_update(self) -> None:
        """Update the climate."""
        await self.coordinator.async_request_refresh()

    async def async_added_to_hass(self) -> None:
        """When entity is added to hass."""
        self.async_on_remove(
            self.coordinator.async_add_listener(self._handle_coordinator_update)
        )

    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""
        self.async_write_ha_state()