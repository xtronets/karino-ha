# Karino Recuperator Integration for Home Assistant

> This is the maintained continuation of [dpytka/karino-ha](https://github.com/dpytka/karino-ha), which is no longer developed. Thanks to the original author for the initial version.

This integration allows you to control and monitor your Karino Recuperator (heat recovery ventilation system) through Home Assistant using the Modbus TCP protocol.

## Features

- Monitor temperature, humidity, CO2 levels, and pressure
- Control fan speeds for both supply and exhaust
- Set operation modes (auto, manual, boost, night, away)
- Control bypass valve position
- Filter status monitoring and reset
- Support for multiple languages (English, Polish)

## Installation

### HACS Installation

1. Open HACS in Home Assistant
2. Go to Integrations
3. Click the three dots menu and select "Custom repositories"
4. Add this repository URL: `https://github.com/xtronets/karino-ha`
5. Select "Integration" as the category
6. Click "Add"
7. Go to Integrations in Home Assistant
8. Click "+ Add Integration"
9. Search for "Karino Recuperator" and install it

### Manual Installation

1. Copy the `karino_recuperator` directory to your Home Assistant's `config/custom_components` directory
2. Restart Home Assistant
3. Go to Integrations in Home Assistant
4. Click "+ Add Integration"
5. Search for "Karino Recuperator" and install it

## Configuration

1. Add the integration through the UI
2. Enter the IP address of your Karino Recuperator
3. Configure the Modbus TCP port (default: 502)
4. Set the slave ID (default: 1)
5. Give it a name (optional)
6. Test the connection and save

## Configuration Options

After installation, you can configure additional options:

- **Scan Interval**: How often to poll the device for data (default: 30 seconds)

## Entities

This integration creates the following entities:

### Sensors

- Outdoor Temperature
- Indoor Temperature
- Exhaust Temperature
- Supply Temperature
- Outdoor Humidity
- Indoor Humidity
- Exhaust Humidity
- Supply Humidity
- CO2 Level
- Supply Pressure
- Exhaust Pressure
- Filter Status
- Bypass Position

### Climate

- Main climate control with operation modes

### Fans

- Supply Fan (with speed control)
- Exhaust Fan (with speed control)

### Switches

- Bypass Control
- Filter Reset

## Services

The integration provides the following services:

### `karino_recuperator.reset_filter`
Reset the filter status indicator

### `karino_recuperator.set_bypass_position`
Set the bypass position percentage (0-100%)

### `karino_recuperator.set_fan_speed`
Set the fan speed percentage (0-100%)

### `karino_recuperator.set_operation_mode`
Set the operation mode (off, auto, manual, boost, night, away)

## Automation Examples

### Automatic boost mode based on CO2 levels

```yaml
automation:
  - alias: "Boost ventilation when CO2 is high"
    trigger:
      - platform: numeric_state
        entity_id: sensor.karino_recuperator_co2_level
        above: 1000
    action:
      - service: climate.set_preset_mode
        target:
          entity_id: climate.karino_recuperator
        data:
          preset_mode: "boost"
    mode: single
```

### Reset filter reminder

```yaml
automation:
  - alias: "Notify when filter needs replacement"
    trigger:
      - platform: numeric_state
        entity_id: sensor.karino_recuperator_filter_status
        above: 80
    action:
      - service: notify.mobile_app_your_device
        data:
          message: "Karino Recuperator filter needs replacement"
    mode: single
```

## Troubleshooting

### Connection Issues

1. Verify that your Karino Recuperator is connected to your network
2. Check that the Modbus TCP service is enabled on your device
3. Ensure the IP address and port are correct
4. Make sure there are no firewall rules blocking the connection

### Data Not Updating

1. Check the scan interval in the integration options
2. Verify that the device is responding to Modbus queries
3. Check the Home Assistant logs for any error messages

## Modbus Register Map

| Register | Description | Type | Scale |
|----------|-------------|------|-------|
| 0 | Outdoor Temperature | int16 | 0.1 |
| 1 | Indoor Temperature | int16 | 0.1 |
| 2 | Exhaust Temperature | int16 | 0.1 |
| 3 | Supply Temperature | int16 | 0.1 |
| 4 | Outdoor Humidity | uint16 | 1 |
| 5 | Indoor Humidity | uint16 | 1 |
| 6 | Exhaust Humidity | uint16 | 1 |
| 7 | Supply Humidity | uint16 | 1 |
| 8 | Supply Fan Speed | uint16 | 1 (0-4) |
| 9 | Exhaust Fan Speed | uint16 | 1 (0-4) |
| 10 | Bypass Position | uint16 | 1 (0-100) |
| 11 | Filter Status | uint16 | 1 (0-100) |
| 12 | Operation Mode | uint16 | 1 (0-5) |
| 13 | CO2 Level | uint16 | 1 |
| 14 | Supply Pressure | uint16 | 1 |
| 15 | Exhaust Pressure | uint16 | 1 |

## Contributing

Contributions are welcome! Please feel free to submit a pull request or open an issue if you find a bug or have a feature request.

## License

This integration is released under the MIT license.

## Support

If you need help with this integration, please open an issue on the GitHub repository.