"""Karino Recuperator integration for Home Assistant."""

import asyncio
import logging
from typing import Dict, Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from .const import (
    CONF_SLAVE,
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
)
from .modbus import KarinoModbusClient

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [
    Platform.SENSOR,
    Platform.CLIMATE,
    Platform.FAN,
    Platform.SWITCH,
]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Karino Recuperator from a config entry."""
    host = entry.data[CONF_HOST]
    port = entry.data[CONF_PORT]
    slave = entry.data[CONF_SLAVE]
    scan_interval = entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)

    # Create Modbus client
    client = KarinoModbusClient(
        host=host,
        port=port,
        slave=slave,
    )

    # Test connection
    if not await client.test_connection():
        await client.disconnect()
        raise ConfigEntryNotReady(f"Cannot connect to Karino Recuperator at {host}:{port}")

    # Store client in hass data
    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = {
        "client": client,
        "scan_interval": scan_interval,
    }

    # Set up platforms
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    # Add update listener
    entry.async_on_unload(entry.add_update_listener(async_update_options))

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

    if unload_ok:
        # Disconnect client
        client = hass.data[DOMAIN][entry.entry_id]["client"]
        await client.disconnect()
        
        # Remove entry data
        hass.data[DOMAIN].pop(entry.entry_id)

    return unload_ok


async def async_update_options(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Update options."""
    scan_interval = entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
    hass.data[DOMAIN][entry.entry_id]["scan_interval"] = scan_interval
    
    # Reload platforms
    await hass.config_entries.async_reload(entry.entry_id)


class KarinoRecuperatorData:
    """Class to hold Karino Recuperator data."""

    def __init__(self, client: KarinoModbusClient, scan_interval: int) -> None:
        """Initialize the data coordinator."""
        self.client = client
        self.scan_interval = scan_interval
        self.data: Dict[str, Any] = {}
        self._lock = asyncio.Lock()

    async def async_update(self) -> Dict[str, Any]:
        """Update data from the device."""
        async with self._lock:
            try:
                self.data = await self.client.read_all_registers()
                return self.data
            except Exception as ex:
                _LOGGER.error("Error updating Karino Recuperator data: %s", ex)
                return self.data

    async def write_register(self, address: int, value: int) -> bool:
        """Write a register to the device."""
        async with self._lock:
            return await self.client.write_register(address, value)

    async def write_multiple_registers(self, registers: Dict[int, int]) -> bool:
        """Write multiple registers to the device."""
        async with self._lock:
            return await self.client.write_multiple_registers(registers)


def get_data_coordinator(hass: HomeAssistant, entry_id: str) -> KarinoRecuperatorData:
    """Get the data coordinator for a config entry."""
    client = hass.data[DOMAIN][entry_id]["client"]
    scan_interval = hass.data[DOMAIN][entry_id]["scan_interval"]
    return KarinoRecuperatorData(client, scan_interval)