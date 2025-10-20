"""Config flow for Karino Recuperator integration."""

import logging
from typing import Any, Dict, Optional

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_PORT, CONF_NAME
from homeassistant.data_entry_flow import FlowResult

from .const import (
    DEFAULT_PORT,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_SLAVE,
    DOMAIN,
    CONF_SLAVE,
    CONF_SCAN_INTERVAL,
)
from .modbus import KarinoModbusClient

_LOGGER = logging.getLogger(__name__)


class KarinoRecuperatorConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Karino Recuperator."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize the config flow."""
        self._host: Optional[str] = None
        self._port: Optional[int] = None
        self._slave: Optional[int] = None
        self._name: Optional[str] = None

    async def async_step_user(
        self, user_input: Optional[Dict[str, Any]] = None
    ) -> FlowResult:
        """Handle the initial step."""
        errors: Dict[str, str] = {}

        if user_input is not None:
            self._host = user_input[CONF_HOST]
            self._port = user_input[CONF_PORT]
            self._slave = user_input[CONF_SLAVE]
            self._name = user_input.get(CONF_NAME, f"Karino Recuperator {self._host}")

            # Test connection
            client = KarinoModbusClient(
                host=self._host,
                port=self._port,
                slave=self._slave,
            )
            
            if await client.test_connection():
                await client.disconnect()
                
                # Check if already configured
                await self.async_set_unique_id(f"{self._host}:{self._port}")
                self._abort_if_unique_id_configured()
                
                return self.async_create_entry(
                    title=self._name,
                    data={
                        CONF_HOST: self._host,
                        CONF_PORT: self._port,
                        CONF_SLAVE: self._slave,
                        CONF_NAME: self._name,
                    },
                )
            else:
                await client.disconnect()
                errors["base"] = "cannot_connect"

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_HOST, default=self._host or ""): str,
                    vol.Required(CONF_PORT, default=self._port or DEFAULT_PORT): int,
                    vol.Required(CONF_SLAVE, default=self._slave or DEFAULT_SLAVE): int,
                    vol.Optional(CONF_NAME, default=self._name or ""): str,
                }
            ),
            errors=errors,
        )

    async def async_step_import(
        self, import_config: Dict[str, Any]
    ) -> FlowResult:
        """Import a configuration from configuration.yaml."""
        return await self.async_step_user(import_config)