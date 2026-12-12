"""Modbus communication for Karino Recuperator."""

import asyncio
import inspect
import logging
from typing import Any, Dict, Optional

# pymodbus 3.x renamed AsyncModbusTCPClient -> AsyncModbusTcpClient
try:
    from pymodbus.client import AsyncModbusTcpClient
except ImportError:  # very old pymodbus
    from pymodbus.client import AsyncModbusTCPClient as AsyncModbusTcpClient
from pymodbus.exceptions import ModbusException

from .const import (
    DEFAULT_PORT,
    DEFAULT_SLAVE,
    REGISTERS,
)

_LOGGER = logging.getLogger(__name__)


def _unit_kwarg(method) -> str:
    """Return the keyword pymodbus uses for the unit id.

    pymodbus >= 3.10 uses ``device_id``, 3.0-3.9 ``slave``, 2.x ``unit``.
    """
    try:
        params = inspect.signature(method).parameters
    except (TypeError, ValueError):
        return "device_id"
    for name in ("device_id", "slave", "unit"):
        if name in params:
            return name
    return "device_id"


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
        self.client: Optional[AsyncModbusTcpClient] = None
        self._unit_key: str = "device_id"
        self._lock = asyncio.Lock()

    def _unit(self) -> Dict[str, int]:
        return {self._unit_key: self.slave}

    async def connect(self) -> bool:
        """Connect to the Modbus device."""
        try:
            self.client = AsyncModbusTcpClient(
                host=self.host,
                port=self.port,
                timeout=10,
            )
            self._unit_key = _unit_kwarg(self.client.read_holding_registers)
            result = await self.client.connect()
            if result:
                _LOGGER.info("Connected to Karino Recuperator at %s:%s", self.host, self.port)
                return True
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
                    **self._unit(),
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
                    **self._unit(),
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
        """Write multiple registers.

        Registers are grouped into contiguous address blocks, so
        non-adjacent addresses are not written to the wrong place.
        """
        async with self._lock:
            if not self.client or not self.client.connected:
                if not await self.connect():
                    return False

            try:
                blocks: list[tuple[int, list[int]]] = []
                for addr, val in sorted(registers.items()):
                    if blocks and addr == blocks[-1][0] + len(blocks[-1][1]):
                        blocks[-1][1].append(val)
                    else:
                        blocks.append((addr, [val]))

                for start, values in blocks:
                    result = await self.client.write_registers(
                        address=start,
                        values=values,
                        **self._unit(),
                    )
                    if result.isError():
                        _LOGGER.error("Error writing registers from %s: %s", start, result)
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
