<p align="center"><img src="https://raw.githubusercontent.com/jan2web/Blattwerk/main/images/logo.svg" width="120" alt="Logo"></p>

# Blattwerk

**English** · [Deutsch](https://github.com/jan2web/Blattwerk/blob/main/README.de.md)

A Home Assistant integration that tells you for every plant when it needs water. It has its own page in the sidebar and works with any soil moisture sensor, for example on an ESP32 with ESPHome.

> [!WARNING]
> Blattwerk is in beta, there is no finished version yet. So far it has only been tested with made-up sensors, not in real soil. Keep an eye on your plants yourself.

| A plant | The catalogue |
|---|---|
| ![A thirsty Monstera with its moisture curve](https://raw.githubusercontent.com/jan2web/Blattwerk/main/images/plant-de.jpg) | ![Searching the catalogue](https://raw.githubusercontent.com/jan2web/Blattwerk/main/images/catalogue-de.jpg) |

The pictures show made-up plants. The page speaks English and German.

## Features

- **Catalogue:** 171 house plants and herbs. Search by English, German or botanical name.
- **Calibrated pots:** 100% means freshly watered, 0% means dry, for every pot on its own.
- **Water now:** appears earlier or later depending on the plant.
- **Check sensor:** appears instead of a wrong message when a sensor fails or was pulled out.
- **Calendar:** orchids and plants without a sensor are watered by calendar.
- **Devices:** every plant is a device in Home Assistant, ready for your automations.

## Installation

You need Home Assistant 2026.12 or newer.

[![Open Blattwerk in the Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=jan2web&repository=Blattwerk&category=integration)

1. Click the button. Without it: Settings → Marketplace → "Add from link", enter `https://github.com/jan2web/Blattwerk` and choose "Integration".
2. Install the newest beta. If you are not offered one, allow pre-releases for Blattwerk first.
3. Restart Home Assistant.
4. Go to Settings → Devices & services → Add integration and choose "Blattwerk".

<details>
<summary>Without the Marketplace</summary>

Copy the folder `custom_components/blattwerk` to `/config/custom_components/`, then continue with step 3.

</details>

## Add a plant

1. Tap **+** and search for the plant.
2. Choose the sensor in the pot. Every sensor with the device class `moisture` and the unit `%` is listed.
3. Water the plant well once and tap **Just watered**. After six hours the pot is calibrated. You can close the page in the meantime.

## Good to know

- **Water now** appears when the soil was drier than the limit for six hours. You can change the limit for every plant.
- After you mark a plant with a sensor as watered, Blattwerk stays quiet about it for 24 hours. Without a sensor, the days start counting again.
- **Really dry:** if the moisture hardly changes for three days and is below 40%, that counts as 0%. Dry soil still reads more than air.
- Calibrate again after repotting.
- Everybody sees the page and can mark plants as watered. Only administrators can add, change and delete them.
- The data is stored in `/config/.storage/blattwerk` and is part of your backups. The file stays when you remove the integration.
- All limits are starting values.

## For automations

| Entity | Meaning |
|---|---|
| Needs water | on when the plant has to be watered, unknown during calibration and when the sensor has to be checked |
| State | `learning`, `good`, `thirsty`, `check` |
| Moisture | percent on the scale of the pot, only with a sensor |
| Next watering | date, only without a sensor |
| Watered | button |

## Planned

- Forecast, noticing the watering by itself, a daily message, a warning when the soil stays too wet
- Search in the Open Plantbook

## Development

```
cd frontend-src && npm ci && npm test && npm run build
python -m pytest
```

The built page contains [Lit](https://lit.dev) (BSD-3-Clause).

## Licence

[MIT](https://github.com/jan2web/Blattwerk/blob/main/LICENSE)
