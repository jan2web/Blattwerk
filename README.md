<p align="center"><img src="https://raw.githubusercontent.com/jan2web/Blattwerk/main/images/logo.svg" width="120" alt="Logo"></p>

# Blattwerk

**English** · [Deutsch](https://github.com/jan2web/Blattwerk/blob/main/README.de.md)

Your plants tell you when they need water. Blattwerk is an integration for Home Assistant with its own page in the sidebar. It works with any soil moisture sensor, for example on an ESP32 with ESPHome, and also without one.

| All plants | What a plant likes | Care guide |
|---|---|---|
| ![List of plants by room, a Monstera needs water](https://raw.githubusercontent.com/jan2web/Blattwerk/main/images/list.jpg) | ![Moisture curve and ideal values next to the current ones](https://raw.githubusercontent.com/jan2web/Blattwerk/main/images/plant.jpg) | ![Care guide for a Monstera](https://raw.githubusercontent.com/jan2web/Blattwerk/main/images/care.jpg) |

The pictures show made-up plants. The page speaks English and German.

> [!WARNING]
> Blattwerk is in beta, there is no finished version yet. So far it has only been tested with made-up sensors, not in real soil. Keep an eye on your plants yourself.

## Features

- **Water now:** appears earlier or later depending on the plant. Every pot is calibrated on its own: 100% means freshly watered, 0% means dry.
- **283 plants:** house plants and herbs. Search by English, German or botanical name.
- **Care guide:** water, light, soil temperature, humidity, food, soil and winter rest for every plant in the catalogue. For most of them you also see whether they are poisonous for cats and dogs.
- **The room counts:** temperature, humidity and light decide how fast a pot dries. You see when a plant is too cold, too hot, too dry or too dark.
- **Heating and spot:** when setting up you choose radiators or underfloor heating, and a spot for every plant. On a warm floor or above a radiator Blattwerk expects warmer soil and faster drying while the heating is on. This is an estimate, a sensor in the pot always comes first.
- **Forecast:** when the plant will probably need water next.
- **Without a sensor:** the plant is watered by calendar, faster or slower depending on the room.
- **Check sensor:** appears instead of a wrong message when a sensor fails or was pulled out.
- **Automations:** every plant is a device in Home Assistant.

Blattwerk goes well with [Nordlicht](https://github.com/jan2web/Nordlicht), the dashboard card from the same workshop: from version 1.3 (beta) it shows thirsty plants at the top.

## Installation

You need Home Assistant 2026.12 or newer.

[![Open Blattwerk in the Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=jan2web&repository=Blattwerk&category=integration)

1. Click the button. Without it: Settings → Marketplace → "Add from link", enter `https://github.com/jan2web/Blattwerk` and choose "Integration".
2. Install the newest beta. If you are not offered one, allow pre-releases for Blattwerk first.
3. Restart Home Assistant.
4. Go to Settings → Devices & services → Add integration and choose "Blattwerk". Say how your home is heated.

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
- **Sensors in the room:** Blattwerk uses the sensors of the area the plant is in: temperature, humidity, illuminance and the thermostat. The sensor in the pot still decides. A temperature sensor on the same probe counts as the temperature of the soil.
- All limits are starting values. [Where the plant data comes from](https://github.com/jan2web/Blattwerk/blob/main/docs/pflanzendaten.md) (German)

## For automations

| Entity | Meaning |
|---|---|
| Needs water | on when the plant has to be watered, unknown during calibration and when the sensor has to be checked |
| State | `learning`, `good`, `thirsty`, `check` |
| Moisture | percent on the scale of the pot, only with a sensor |
| Next watering | date, with a sensor an estimate |
| Watered | button |

## Planned

- The new look of Nordlicht 1.3
- Noticing the watering by itself, a daily message, a warning when the soil stays too wet
- Search in the Open Plantbook

## Development

```
cd frontend-src && npm ci && npm test && npm run build
python -m pytest
```

The built page contains [Lit](https://lit.dev) (BSD-3-Clause).

## Licence

[MIT](https://github.com/jan2web/Blattwerk/blob/main/LICENSE)
