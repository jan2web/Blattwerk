# Where the plant data comes from

**English** · [Deutsch](pflanzendaten.md)

This page says how Blattwerk gets its values, what rests on sources and what is an estimate. The values of every single plant are in the [list of all 284 plants](plants.md).

## What rests on sources and what does not

| Value | Basis |
|---|---|
| Water, light, air, warmth | First set by hand, then compared with the plant database of NC State University (249 of the 284 entries, some of them only for the genus) and with the classes of the University of Georgia. Clear contradictions were changed |
| Toxicity | Lists of the ASPCA and NC State University, partly by genus. If they disagree or say nothing, the catalogue says nothing |
| Calculated light | Position of the sun and geometry, matched to a table published by the University of Illinois |
| Pruning, repotting, wiping | Rules from the pages below. Which rule applies to which plant was decided by plant group, not proven one by one |
| Tips, food, soil mix | Expert knowledge based on the general care pages. Not every sentence has its own source |
| How much the room shifts watering | Our own, cautious estimate |
| When a pot counts as watered or too wet | Our own, cautious estimate |
| How much direct sun a plant can take | Our own, cautious estimate |

## How the light is calculated

1. Location and date give the position of the sun and the brightness of the sky, for a common day: 40% nearly clear, 60% overcast.
2. Direction, distance and offset give how much sky and sun a plant sees through the window. Assumed are a room of 4 × 4 metres, windows of 1.3 × 1.4 metres at up to twelve spots, double glazing and common surroundings with houses and trees.
3. Every window has its own of eight directions, also in a slanted wall. The room itself is always calculated as a square. A wide window counts as several side by side.
4. The mean of the brightest eight hours in the warm half of the year is compared with the need: 270 lux (little light), 800 (some shade), 1,600 (bright), 3,200 (full sun).
5. Too much direct sun makes a place worse, even if it is bright enough.

Two values are fitted so that the result meets the table from Illinois as well as possible: how much sky is left between houses, and how much light the walls return.

**Measuring:** a light sensor next to the plant shows what trees, balconies, curtains and dirty glass really take away. Blattwerk compares measurement and calculation for three days and corrects the whole room. Nights and times with a lamp on do not count.

**How precise is that?** In a short trial in winter the corrected calculation was off by about a quarter when a second light sensor ran outdoors. Without it Blattwerk only knows the weather from the forecast, and single values were off by a factor of two to four. Summer has not been checked yet.

## What the numbers mean

- **Soil temperature:** there are no reliable measurements of the ideal soil temperature for single house plants. The numbers are the temperature class of the plant: cool 10 to 18 °C, normal 18 to 24 °C, warm 21 to 27 °C. In a pot indoors the soil follows the air.
- **Lowest temperature:** below it damage is likely. For hardy plants the value counts for healthy, established plants.
- **Soil moisture:** percent on the scale of the single pot. 100% is freshly watered, 0% is dry. It is not the water content of the soil.

## How the room counts

The sensor in the pot decides when to water. The sensors in the room set the pace: they shorten or extend the calendar and shift the forecast.

| Sensor | Effect |
|---|---|
| Temperature and humidity, also from the thermostat | Together they give how much water the air can take up (vapour pressure deficit) |
| Illuminance | More light means more thirst. Without a sensor the length of the day counts |
| Temperature on the probe in the pot | Counts as soil temperature if the probe measures only one pot |

- With several sensors of a kind the median counts. A sensor chosen for the room in Home Assistant comes first.
- Hidden and diagnostic entities do not count, nor do temperatures more than 6 °C away from the thermostat.
- Without humidity Blattwerk assumes 50%.
- The room changes the pace to 60 to 160% at most. In winter rest it is halved.
- CO₂, doors, windows and blinds do not count. Their effect shows in temperature, humidity and light.

## How Blattwerk notices watering and wet soil

**Watered:** the moisture rises clearly within six hours, by at least 15% of the scale of the pot and 4 points of the sensor, and stays up for 20 minutes. If the pot is not clearly above the watering limit afterwards, it was too little.

**Too wet:** the pot reaches 85% of its scale and does not fall below 80% for this long:

| Water when the soil … | Warning after |
|---|---|
| is dry throughout or on top | 7 days |
| is slightly moist | 10 days |
| is still quite moist | 14 days |

If the plant needs little water at the moment, for example in winter rest, it takes up to 1.4 times as long. All numbers here are our own estimates and have not been checked in real soil yet.

## Values from the Open Plantbook

The [Open Plantbook](https://open.plantbook.io) is a free collection that Blattwerk does not check. Light and temperature come from there. How dry the soil may get is only roughly derived from the lowest soil moisture, and feeding is a guess. You can change everything before saving.

## When care is due

| Task | When |
|---|---|
| Feeding | March to September, at the interval of the plant. New plants after four weeks, repotted ones after six |
| Pruning | Shrubs in March and April, climbers in April and May, flowering plants after flowering. Bushy plants and herbs are pinched every four weeks from April to August |
| Repotting | in March and April, every one to four years depending on the plant |
| Wiping leaves | November to February, every 60 days, only for large smooth leaves |
| Winter rest | a note in November and December |

In the southern hemisphere everything moves by half a year.

## Sources

**Light**

- [University of Illinois, Houseplants: Lighting](https://extension.illinois.edu/houseplants/lighting): lux by direction and distance from the window
- [University of Florida, Light for Houseplants](https://gardeningsolutions.ifas.ufl.edu/plants/houseplants/light-for-houseplants/): light classes of house plants

**All values of a plant**

- [NC State Extension, Plant Toolbox](https://plants.ces.ncsu.edu/): description, light, pruning, toxicity
- [University of Georgia, Bulletin 1318](https://fieldreport.caes.uga.edu/wp-content/uploads/2025/08/B-1318_6.pdf): classes for light, warmth, humidity and water
- [Cornell Cooperative Extension Nassau, Foliage Plants](https://ccenassau.org/resources/foliage-plants): foliage plants
- [RHS, Houseplants](https://www.rhs.org.uk/plants/types/houseplants/growing-guide): indoor care
- [University of Wisconsin, Houseplant Care](https://hort.extension.wisc.edu/articles/houseplant-care/): indoor care

**Water, warmth and air**

- [Clemson, Indoor Plants: Watering](https://hgic.clemson.edu/factsheet/indoor-plants-watering/): when and how to water
- [University of Illinois, Houseplants: Care](https://extension.illinois.edu/houseplants/care): watering, feeding, warmth
- [University of Nebraska, G2205](https://extensionpubs.unl.edu/publication/g2205/na/html/view): house plants in general
- [University of Maryland, Temperature and Humidity](https://extension.umd.edu/resource/temperature-and-humidity-indoor-plants): warmth and humidity
- [University of Florida, Aglaonema](https://edis.ifas.ufl.edu/ep160): damage by cold
- [American Orchid Society, Vapor Pressure Deficit](https://www.aos.org/orchids/articles/humidity-and-vapor-pressure-deficit): how much water air takes up
- [Kerschen et al. 2016](https://ouci.dntb.gov.ua/works/4YYqLQ84): evaporation of house plants

**Pruning, repotting, feeding**

- [Clemson, Transplanting & Repotting](https://hgic.clemson.edu/factsheet/indoor-plants-transplanting-repotting/): when and how to repot
- [University of Illinois, Repotting](https://extension.illinois.edu/houseplants/repotting): repotting
- [Penn State, Repotting Houseplants](https://extension.psu.edu/repotting-houseplants): repotting
- [University of Arkansas, Repotting Houseplants](https://uaex.uada.edu/counties/white/news/horticulture/20210428RepottingHouseplants.aspx): repotting
- [University of Minnesota, Spring houseplant care](https://extension.umn.edu/houseplants/spring-houseplant-care): pruning and feeding in spring
- [Mississippi State, When and how to prune](https://extension.msstate.edu/blogs/extension-for-real-life/when-and-how-prune-landscape-plants): pruning before or after flowering
- [University of Arizona, Herb Care Reference](https://extension.arizona.edu/sites/extension.arizona.edu/files/attachment/HerbCareReference_0.pdf): herbs

**Pets**

- [ASPCA, toxic and non-toxic plants](https://www.aspca.org/pet-care/animal-poison-control/cats-plant-list): cats and dogs
