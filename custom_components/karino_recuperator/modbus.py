"""Modbus communication for Karino Recuperator."""

import asyncio
import logging
from typing import Any, Dict, Optional

from pymodbus.client import AsyncModbusTCPClient
from pymodbus.exceptions import ModbusException

from .const import (
    DEFAULT_PORT,
    DEFAULT_SLAVE,
    REGISTERS,
)

_LOGGER = logging.getLogger(__name__)


class KarinoModbusClient:
    """Modbus client for Karino Recuperator."""

    def __init__(
        self,
        host: str,
        port: int = DEFAULT_PORT,
        slave: int = DEFAULT_SLAVE,
    ) -> None:
        """Initialize the Modbus client."""
        self.host = host
        self.port = port
        self.slave = slave
        self.client: Optional[AsyncModbusTCPClient] = None
        self._lock = asyncio.Lock()

    async def connect(self) -> bool:
        """Connect to the Modbus device."""
        try:
            self.client = AsyncModbusTCPClient(
                host=self.host,
                port=self.port,
                timeout=10,
            )
            result = await self.client.connect()
            if result:
                _LOGGER.info("Connected to Karino Recuperator at %s:%s", self.host, self.port)
                return True
            else:
                _LOGGER.error("Failed to connect to Karino Recuperator at %s:%s", self.host, self.port)
                return False
        except Exception as ex:
            _LOGGER.error("Error connecting to Karino Recuperator: %s", ex)
            return False

    async def disconnect(self) -> None:
        """Disconnect from the Modbus device."""
        if self.client:
            self.client.close()
            self.client = None
            _LOGGER.info("Disconnected from Karino Recuperator")

    async def read_register(self, address: int) -> Optional[int]:
        """Read a single register."""
        async with self._lock:
            if not self.client or not self.client.connected:
                if not await self.connect():
                    return None

            try:
                result = await self.client.read_holding_registers(
                    address=address,
                    count=1,
                    slave=self.slave,
                )
                if result.isError():
                    _LOGGER.error("Error reading register %s: %s", address, result)
                    return None
                return result.registers[0]
            except ModbusException as ex:
                _LOGGER.error("Modbus error reading register %s: %s", address, ex)
                return None
            except Exception as ex:
                _LOGGER.error("Unexpected error reading register %s: %s", address, ex)
                return None

    async def write_register(self, address: int, value: int) -> bool:
        """Write a single register."""
        async with self._lock:
            if not self.client or not self.client.connected:
                if not await self.connect():
                    return False

            try:
                result = await self.client.write_register(
                    address=address,
                    value=value,
                    slave=self.slave,
                )
                if result.isError():
                    _LOGGER.error("Error writing register %s with value %s: %s", address, value, result)
                    return False
                return True
            except ModbusException as ex:
                _LOGGER.error("Modbus error writing register %s with value %s: %s", address, value, ex)
                return False
            except Exception as ex:
                _LOGGER.error("Unexpected error writing register %s with value %s: %s", address, value, ex)
                return False

    async def read_all_registers(self) -> Dict[str, Any]:
        """Read all registers and return a dictionary."""
        data = {}
        for name, address in REGISTERS.items():
            value = await self.read_register(address)
            if value is not None:
                data[name] = value
            else:
                _LOGGER.warning("Failed to read register %s (%s)", name, address)
        return data

    async def write_multiple_registers(self, registers: Dict[int, int]) -> bool:
        """Write multiple registers."""
        async with self._lock:
            if not self.client or not self.client.connected:
                if not await self.connect():
                    return False

            try:
                # Sort registers by address for efficient writing
                sorted_registers = sorted(registers.items())
                addresses = [addr for addr, _ in sorted_registers]
                values = [val for _, val in sorted_registers]

                result = await self.client.write_registers(
                    address=addresses[0],
                    values=values,
                    slave=self.slave,
                )
                if result.isError():
                    _LOGGER.error("Error writing multiple registers: %s", result)
                    return False
                return True
            except ModbusException as ex:
                _LOGGER.error("Modbus error writing multiple registers: %s", ex)
                return False
            except Exception as ex:
                _LOGGER.error("Unexpected error writing multiple registers: %s", ex)
                return False

    async def test_connection(self) -> bool:
        """Test the connection by reading a register."""
        try:
            value = await self.read_register(0)
            return value is not None
        except Exception:
            return False