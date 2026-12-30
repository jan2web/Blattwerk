"""Writes pflanzen.md and plants.md from the catalogue. Run it after every change there."""

import json
from pathlib import Path

DOCS = Path(__file__).parent
CATALOG = DOCS.parent / "custom_components" / "blattwerk" / "catalog.json"
TOOLBOX = "https://plants.ces.ncsu.edu/plants/"

TEXT = {
    "de": {
        "file": "pflanzen.md",
        "head": """# Alle {count} Pflanzen und ihr bester Platz

[English](plants.md) · **Deutsch**

Die Liste entsteht aus demselben Katalog, mit dem Blattwerk rechnet. Wie die Werte zustande kommen und worauf sie sich stützen, steht unter [Woher die Pflanzendaten kommen](pflanzendaten.md).

## Wie viel Licht heißt das?

| Licht | Südfenster | Ost- oder Westfenster | Nordfenster | Mindestens |
|---|---|---|---|---|
| **Viel Sonne** | bis 0,5 m | bis 1 m | zu dunkel | 3.200 Lux |
| **Hell** | etwa 1 m | bis 2 m | direkt davor | 1.600 Lux |
| **Etwas Schatten** | etwa 2 m | 1 bis 3 m | bis 1,5 m | 800 Lux |
| **Wenig Licht** | ab 2 m | ab 2 bis 2,5 m | überall bis 4 m | 270 Lux |

Berechnet für Deutschland, ein übliches Fenster und den Platz genau davor. Bäume, Balkone und Vorhänge nehmen Licht weg, deshalb kannst du in Blattwerk nachmessen. Die Luxzahl ist der Mittelwert der hellsten acht Stunden im Sommerhalbjahr.

## So liest du die Liste

- **Wärme:** der Bereich, in dem die Pflanze gut wächst, dahinter die Grenze, ab der Schäden drohen.
- **Tiere:** giftig oder ungiftig für Katzen und Hunde. „?“ heißt: Die Quellen sagen nichts oder widersprechen sich. Dann besser vorsichtig sein.
- **Nachlesen:** die Seite der Pflanze in der Datenbank der North Carolina State University (Englisch). „Gattung“ heißt, dass es dort nur eine Seite für die ganze Gattung gibt. Bei „–“ gibt es dort keine, die Werte stützen sich dann auf verwandte Pflanzen und allgemeine Quellen.
- Der Link belegt nicht jeden Wert. Wo er dem Katalog widerspricht, [sag gern Bescheid](https://github.com/jan2web/Blattwerk/issues).

## Die Liste

| Pflanze | Botanisch | Bester Platz | Gießen, wenn die Erde … | Wärme | Tiere | Nachlesen |
|---|---|---|---|---|---|---|
""",
        "light": {
            "sun": "**Viel Sonne:** direkt am Süd-, Ost- oder Westfenster",
            "bright": "**Hell:** am Ost- oder Westfenster, oder 1 m hinter dem Südfenster",
            "half": "**Etwas Schatten:** am Nordfenster, oder 1 bis 2 m hinter einem hellen Fenster",
            "shade": "**Wenig Licht:** ab 2 m hinter einem hellen Fenster, oder am Nordfenster",
        },
        "water": {
            "dry_out": "ganz trocken ist",
            "dry_well": "oben trocken ist",
            "light": "leicht feucht ist",
            "moist": "noch gut feucht ist",
            "calendar": "– (nach Kalender)",
        },
        "warmth": "{} bis {} °C, nie unter {} °C",
        "pets": {"toxic": "giftig", "safe": "ungiftig", None: "?"},
        "page": "Pflanze",
        "genus": "Gattung",
    },
    "en": {
        "file": "plants.md",
        "head": """# All {count} plants and their best place

**English** · [Deutsch](pflanzen.md)

This list is made from the same catalogue that Blattwerk calculates with. How the values came about and what they rest on: [Where the plant data comes from](plant-data.md).

## How much light is that?

| Light | South window | East or west window | North window | At least |
|---|---|---|---|---|
| **Full sun** | up to 0.5 m | up to 1 m | too dark | 3,200 lux |
| **Bright** | about 1 m | up to 2 m | right in front | 1,600 lux |
| **Some shade** | about 2 m | 1 to 3 m | up to 1.5 m | 800 lux |
| **Little light** | from 2 m | from 2 to 2.5 m | anywhere up to 4 m | 270 lux |

Calculated for Germany, a common window and the place straight in front of it. In the southern hemisphere north and south swap. Trees, balconies and curtains take light away, so Blattwerk lets you measure. The lux value is the mean of the brightest eight hours in the warm half of the year.

## How to read the list

- **Warmth:** the range in which the plant grows well, then the limit below which it takes harm.
- **Pets:** toxic or non-toxic for cats and dogs. “?” means that the sources say nothing or disagree. Better be careful then.
- **Read on:** the page of the plant in the database of North Carolina State University. “Genus” means that there is only a page for the whole genus. With “–” there is none, and the values rest on related plants and general sources.
- The link does not prove every value. If it contradicts the catalogue, [please say so](https://github.com/jan2web/Blattwerk/issues).

## The list

| Plant | Botanical | Best place | Water when the soil … | Warmth | Pets | Read on |
|---|---|---|---|---|---|---|
""",
        "light": {
            "sun": "**Full sun:** right at a south, east or west window",
            "bright": "**Bright:** at an east or west window, or 1 m behind a south window",
            "half": "**Some shade:** at a north window, or 1 to 2 m behind a bright window",
            "shade": "**Little light:** from 2 m behind a bright window, or at a north window",
        },
        "water": {
            "dry_out": "is dry all through",
            "dry_well": "is dry at the top",
            "light": "is slightly moist",
            "moist": "is still quite moist",
            "calendar": "– (by calendar)",
        },
        "warmth": "{} to {} °C, never below {} °C",
        "pets": {"toxic": "toxic", "safe": "non-toxic", None: "?"},
        "page": "Plant",
        "genus": "Genus",
    },
}


def write(language: str) -> str:
    """Return the page in one language."""
    text = TEXT[language]
    plants = json.loads(CATALOG.read_text("utf-8"))
    pages = json.loads((DOCS / "ncstate.json").read_text("utf-8"))
    umlauts = str.maketrans("äöüÄÖÜéè", "aouAOUee")
    plants.sort(key=lambda plant: plant[language].translate(umlauts).casefold())
    rows = []
    for plant in plants:
        page = pages.get(plant["id"])
        species = " " in plant["bot"].replace("× ", "")
        name = text["genus" if species and page and "-" not in page else "page"]
        lowest, low, high = plant["soil"]
        cells = (
            plant[language],
            f"*{plant['bot']}*",
            text["light"][plant["light"]],
            text["water"][plant["water"]],
            text["warmth"].format(low, high, lowest).replace(" -", " −"),
            text["pets"][plant.get("pets")],
            f"[{name}]({TOOLBOX}{page}/)" if page else "–",
        )
        rows.append(f"| {' | '.join(cells)} |\n")
    return text["head"].format(count=len(plants)) + "".join(rows)


if __name__ == "__main__":
    for language, text in TEXT.items():
        (DOCS / text["file"]).write_text(write(language), "utf-8", newline="\n")
