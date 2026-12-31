<p align="center"><img src="https://raw.githubusercontent.com/jan2web/Blattwerk/main/images/logo.svg" width="120" alt="Logo"></p>

# Blattwerk

**English** · [Deutsch](https://github.com/jan2web/Blattwerk/blob/main/README.de.md)

Your plants tell you when they need water. Blattwerk is an integration for Home Assistant with its own page in the sidebar. It works with any soil moisture sensor, for example on an ESP32 with ESPHome, and also without one.

| What to do today | Find a plant by photo | The best place | Light and water |
|---|---|---|---|
| ![List for today: the peace lily has been watered, water the Monstera, wipe leaves, and the next days](https://raw.githubusercontent.com/jan2web/Blattwerk/main/images/list.jpg) | ![Adding a plant: the button "Take a photo" at the top, below it the search and plants with drawings of their own](https://raw.githubusercontent.com/jan2web/Blattwerk/main/images/photo.jpg) | ![Room from above: green squares are good places, the plant stands on a perfect one](https://raw.githubusercontent.com/jan2web/Blattwerk/main/images/place.jpg) | ![Light at the place for every month and the soil moisture curve](https://raw.githubusercontent.com/jan2web/Blattwerk/main/images/plant.jpg) |

The pictures show made-up plants. The page speaks English and German.

> [!WARNING]
> Blattwerk is in beta, there is no finished version yet. So far it has only been tested with made-up sensors, not in real soil. Keep an eye on your plants yourself.

## Features

- **One list for today:** watering, feeding, pruning, repotting, wiping leaves. You tick off what is done. The next days are listed below.
- **Message to your phone:** at the time you enter, and only when there is something to do. You can tap "Watered" right in the message. This needs the Home Assistant Companion App.
- **Notices watering:** the sensor sees that you have watered and ticks it off. If it was too little, Blattwerk says so.
- **Soil too wet:** if a pot stays as wet as freshly watered for days, Blattwerk warns you and says what helps.
- **The best place:** once per room you drag the door to its wall, tap where the windows are and say which way they face, for example south-west. Blattwerk then calculates the light for every place and the whole year, and suggests the best one. Thanks to the door you always know from where you look into the room.
- **Compass:** the phone can measure the direction at the window itself if you open Home Assistant over https. Otherwise the compass app helps.
- **Measure the light:** put a light sensor or motion sensor next to the plant for three days. After that the calculation fits the whole room. Blattwerk can pause automations that depend on the device and switch them on again afterwards.
- **Find a plant by photo:** you do not know what your plant is called? Take a photo while adding it. Blattwerk suggests a plant and you confirm it. The photo is recognised by an AI that you have set up in Home Assistant, or by the free service [Pl@ntNet](https://plantnet.org).
- **284 plants:** house plants and herbs with a care guide. 100 of them have a drawing of their own, the others get the one of the plant that looks most like them. Search by English, German or botanical name. [All plants, their best place and sources to read on](https://github.com/jan2web/Blattwerk/blob/main/docs/plants.md)
- **Your own plants and reminders:** if a plant is missing in the catalogue, add it with your own values. Reminders such as "Turn the pot" come on the day and at the time you choose.
- **Search in the Open Plantbook:** this free collection on the internet fills in the values of your own plant. You need a free account there.
- **Every pot is calibrated:** 100% means freshly watered, 0% means dry.
- **The room counts:** temperature, humidity and light decide how fast a pot dries. Blattwerk warns you when it is much too cold, too hot, too damp or too dry.
- **Without a sensor:** the plant is watered by calendar, faster or slower depending on the room.
- **Check sensor:** appears instead of a wrong message when a sensor fails or was pulled out.
- **Matches your dashboard:** if you use Nordlicht from version 1.3 (beta), the page takes over its style: Classic, Soft or Colourful. You can also choose it yourself.
- **Automations:** every plant is a device in Home Assistant.

Blattwerk goes well with [Nordlicht](https://github.com/jan2web/Nordlicht), the dashboard card from the same workshop: from version 1.3 (beta) it shows thirsty plants at the top.

## Installation

You need Home Assistant 2026.12 or newer.

[![Open Blattwerk in the Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=jan2web&repository=Blattwerk&category=integration)

1. Click the button. Without it: Settings → Marketplace → "Add from link", enter `https://github.com/jan2web/Blattwerk` and choose "Integration".
2. Install Blattwerk. Then turn on the switch **Pre-release** for Blattwerk in the Marketplace. Without it you only see a string of letters and digits instead of the version number, as long as there is no finished version. The switch is disabled at first: you find it under Settings → Devices & services → Marketplace at the device "Blattwerk", where you have to enable it before you can turn it on.
3. Restart Home Assistant.
4. Go to Settings → Devices & services → Add integration and choose "Blattwerk". Say how your home is heated.

<details>
<summary>Without the Marketplace</summary>

Copy the folder `custom_components/blattwerk` to `/config/custom_components/`, then continue with step 3.

</details>

## Set up

1. Open Blattwerk in the sidebar. Enter the time for messages and choose the phones.
2. Take a photo of your plant or search for it, and choose the sensor in the pot. Every sensor with the device class `moisture` and the unit `%` is listed.
3. Choose the room. The first time, you drag the door to its wall and tap where the windows are. Then you say which way the first window faces. Blattwerk suggests the others, and you confirm or change them. What is confirmed stays that way. Finally you say how the room is heated.
4. Put the plant at the suggested place, or tap where it stands.
5. Water it well once and tap **Just watered**. With a sensor the pot is calibrated after six hours.

After that you only have to water and tick things off.

## Good to know

- **Water** appears when the soil was drier than the limit for six hours. You can change the limit for every plant.
- After you mark a plant with a sensor as watered, Blattwerk stays quiet about it for 24 hours. Without a sensor, the days start counting again.
- **Watering it noticed by itself** stays on the page for up to 18 hours. "Not right" takes it back.
- **Too wet** means one to two weeks depending on the plant, a little longer in winter. These are cautious estimates.
- **Really dry:** if the moisture hardly changes for three days and is below 40%, that counts as 0%. Dry soil still reads more than air.
- Calibrate again after repotting.
- Everybody sees the page, can water and tick off care. Only administrators can set up, change and delete: with the three dots at the top right, on the start page and on every plant.
- The data is stored in `/config/.storage/blattwerk` and is part of your backups. The file stays when you remove the integration.
- **Sensors in the room:** Blattwerk uses the sensors of the area the plant is in: temperature, humidity, illuminance and the thermostat. The sensor in the pot still decides. A temperature sensor on the same probe counts as the temperature of the soil.
- **The compass stays silent?** It needs https. If you once said no when your iPhone asked, it only asks again after you close the app completely and open it again.
- **The calculated light is an estimate.** Blattwerk knows neither the tree in front of the window nor the curtains. That is why measuring is worth it, best with a second light sensor outdoors.
- **Photos** go to the internet: to the provider of your AI, unless it runs at your home, or to Pl@ntNet in France. This only happens when you take a photo. Blattwerk makes it smaller first, removes the place where it was taken and deletes it once the plant is recognised. Depending on the provider, an AI costs a small amount. Pl@ntNet needs a free account. You can change this or turn it off behind the three dots under "Who recognises the photos?". Recognition can be wrong, so compare for a moment.
- **Open Plantbook:** Blattwerk only asks there when you tap the search, and only sends the search text, the plant you chose and the language. Blattwerk has not checked those values.
- Without the Companion App you see everything on the page, just without a message.

## Read on

- [All 284 plants, their best place and sources](https://github.com/jan2web/Blattwerk/blob/main/docs/plants.md)
- [Where the data comes from and how Blattwerk calculates](https://github.com/jan2web/Blattwerk/blob/main/docs/plant-data.md)

All limits are starting values. Those pages say which values rest on sources and which are estimates.

## For automations

| Entity | Meaning |
|---|---|
| Needs water | on when the plant has to be watered, unknown during calibration and when the sensor has to be checked |
| State | `learning`, `good`, `thirsty`, `check` |
| Moisture | percent on the scale of the pot, only with a sensor |
| Next watering | date, with a sensor an estimate |
| Watered | button |

## Development

```
cd frontend-src && npm ci && npm test && npm run build
python -m pytest
```

The built page contains [Lit](https://lit.dev) (BSD-3-Clause).

## Licence

[MIT](https://github.com/jan2web/Blattwerk/blob/main/LICENSE)
