"""Constants for Karino Recuperator integration."""

DOMAIN = "karino_recuperator"

# Modbus registers
REGISTERS = {
    "temperature_outdoor": 0,
    "temperature_indoor": 1,
    "temperature_exhaust": 2,
    "temperature_supply": 3,
    "humidity_outdoor": 4,
    "humidity_indoor": 5,
    "humidity_exhaust": 6,
    "humidity_supply": 7,
    "fan_speed_supply": 8,
    "fan_speed_exhaust": 9,
    "bypass_position": 10,
    "filter_status": 11,
    "operation_mode": 12,
    "co2_level": 13,
    "pressure_supply": 14,
    "pressure_exhaust": 15,
}

# Operation modes
OPERATION_MODES = {
    0: "off",
    1: "auto",
    2: "manual",
    3: "boost",
    4: "night",
    5: "away",
}

# Fan speeds
FAN_SPEEDS = {
    0: "off",
    1: "low",
    2: "medium",
    3: "high",
    4: "boost",
}

# Default values
DEFAULT_PORT = 502
DEFAULT_SLAVE = 1
DEFAULT_SCAN_INTERVAL = 30

# Configuration keys
CONF_HOST = "host"
CONF_PORT = "port"
CONF_SLAVE = "slave"
CONF_SCAN_INTERVAL = "scan_interval"

# Entity names
SENSOR_NAMES = {
    "temperature_outdoor": "Outdoor Temperature",
    "temperature_indoor": "Indoor Temperature",
    "temperature_exhaust": "Exhaust Temperature",
    "temperature_supply": "Supply Temperature",
    "humidity_outdoor": "Outdoor Humidity",
    "humidity_indoor": "Indoor Humidity",
    "humidity_exhaust": "Exhaust Humidity",
    "humidity_supply": "Supply Humidity",
    "fan_speed_supply": "Supply Fan Speed",
    "fan_speed_exhaust": "Exhaust Fan Speed",
    "bypass_position": "Bypass Position",
    "filter_status": "Filter Status",
    "operation_mode": "Operation Mode",
    "co2_level": "CO2 Level",
    "pressure_supply": "Supply Pressure",
    "pressure_exhaust": "Exhaust Pressure",
}

# Units of measurement
UNITS = {
    "temperature_outdoor": "°C",
    "temperature_indoor": "°C",
    "temperature_exhaust": "°C",
    "temperature_supply": "°C",
    "humidity_outdoor": "%",
    "humidity_indoor": "%",
    "humidity_exhaust": "%",
    "humidity_supply": "%",
    "fan_speed_supply": "%",
    "fan_speed_exhaust": "%",
    "bypass_position": "%",
    "filter_status": "%",
    "co2_level": "ppm",
    "pressure_supply": "Pa",
    "pressure_exhaust": "Pa",
}

# Device classes
DEVICE_CLASSES = {
    "temperature_outdoor": "temperature",
    "temperature_indoor": "temperature",
    "temperature_exhaust": "temperature",
    "temperature_supply": "temperature",
    "humidity_outdoor": "humidity",
    "humidity_indoor": "humidity",
    "humidity_exhaust": "humidity",
    "humidity_supply": "humidity",
    "co2_level": "carbon_dioxide",
    "pressure_supply": "pressure",
    "pressure_exhaust": "pressure",
}

# State classes
STATE_CLASSES = {
    "temperature_outdoor": "measurement",
    "temperature_indoor": "measurement",
    "temperature_exhaust": "measurement",
    "temperature_supply": "measurement",
    "humidity_outdoor": "measurement",
    "humidity_indoor": "measurement",
    "humidity_exhaust": "measurement",
    "humidity_supply": "measurement",
    "fan_speed_supply": "measurement",
    "fan_speed_exhaust": "measurement",
    "bypass_position": "measurement",
    "filter_status": "measurement",
    "co2_level": "measurement",
    "pressure_supply": "measurement",
    "pressure_exhaust": "measurement",
}