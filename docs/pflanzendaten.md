# Woher die Pflanzendaten kommen

Der Katalog hat 283 Einträge. Jeder nennt Gießart, Licht, Luftfeuchte, Erdtemperatur, Winterruhe, Dünger, Erde, einen Tipp und, wenn bekannt, ob die Pflanze für Katzen und Hunde giftig ist.

## Wie die Werte entstanden sind

1. **Gießen, Licht, Luft, Wärme:** zuerst von Hand gesetzt, dann mit zwei Listen verglichen. Die Universität Georgia ordnet Zimmerpflanzen in Klassen für Licht, Temperatur, Luftfeuchte und Wasser ein (Bulletin 1318). Die Pflanzendatenbank der NC State University beschreibt 248 der 283 Einträge, einen Teil davon nur auf Ebene der Gattung. Wo die Quellen klar widersprachen, wurden die Werte geändert.
2. **Tipps, Dünger und Erde:** Fachwissen, gestützt auf die allgemeinen Pflegeseiten unten. Nicht jeder Satz ist einzeln belegt.
3. **Giftigkeit:** aus den Listen der ASPCA und der NC State University, zum Teil über die Gattung. Widersprechen sich beide oder fehlt eine Angabe, steht im Katalog nichts.

## Was die Zahlen bedeuten

- **Erdtemperatur:** Für einzelne Zimmerpflanzen gibt es keine verlässlichen Messwerte der idealen Erdtemperatur. Die Zahlen sind die Temperaturklasse der Pflanze: kühl 10 bis 18 °C, normal 18 bis 24 °C, warm 21 bis 27 °C. In einem Topf im Zimmer folgt die Erde der Luft.
- **Unterste Temperatur:** ab da drohen Schäden. Bei winterharten Pflanzen gilt der Wert für gesunde, eingewurzelte Pflanzen.
- **Erdfeuchte:** Prozent auf der Skala des einzelnen Topfes. 100 % ist frisch gegossen, 0 % ist trocken. Das ist nicht der Wassergehalt der Erde.

## Wie der Raum mitrechnet

Der Sensor im Topf entscheidet, wann gegossen wird. Die Sensoren im Raum bestimmen das Tempo: Sie verkürzen oder verlängern den Kalender und verschieben die Vorhersage.

| Sensor | Wirkung |
|---|---|
| Temperatur und Luftfeuchte, auch vom Thermostat | Aus beiden folgt, wie viel Wasser die Luft aufnehmen kann (Sättigungsdefizit) |
| Helligkeit | Mehr Licht heißt mehr Durst. Ohne Sensor zählt die Tageslänge |
| Temperatur an der Topfsonde | Gilt als Erdtemperatur, wenn die Sonde nur einen Topf misst |

- Gibt es mehrere Sensoren einer Art, zählt der mittlere Wert. Ein Sensor, der in Home Assistant für den Raum festgelegt ist, hat Vorrang.
- Nicht gezählt werden versteckte und Diagnose-Entitäten sowie Temperaturen, die mehr als 6 °C vom Thermostat abweichen.
- Fehlt die Luftfeuchte, rechnet Blattwerk mit 50 %.
- Der Raum ändert das Tempo höchstens auf 60 bis 160 %. In der Winterruhe wird es halbiert.
- CO₂, Türen, Fenster und Rollläden zählen nicht mit. Ihre Wirkung zeigt sich in Temperatur, Feuchte und Licht.

Die Stärke dieser Einflüsse ist eine vorsichtige eigene Schätzung, keine Messung.

## Quellen

- [University of Georgia, Bulletin 1318](https://fieldreport.caes.uga.edu/wp-content/uploads/2025/08/B-1318_6.pdf)
- [NC State Extension, Plant Toolbox](https://plants.ces.ncsu.edu/)
- [ASPCA, giftige und ungiftige Pflanzen](https://www.aspca.org/pet-care/animal-poison-control/cats-plant-list)
- [Cornell Cooperative Extension Nassau, Foliage Plants](https://ccenassau.org/resources/foliage-plants)
- [University of Nebraska, G2205](https://extensionpubs.unl.edu/publication/g2205/na/html/view)
- [University of Maryland, Temperature and Humidity](https://extension.umd.edu/resource/temperature-and-humidity-indoor-plants)
- [Clemson, Indoor Plants: Watering](https://hgic.clemson.edu/factsheet/indoor-plants-watering/)
- [University of Illinois, Houseplants: Care](https://extension.illinois.edu/houseplants/care)
- [University of Wisconsin, Houseplant Care](https://hort.extension.wisc.edu/articles/houseplant-care/)
- [RHS, Houseplants](https://www.rhs.org.uk/plants/types/houseplants/growing-guide)
- [University of Florida, Aglaonema und Kälte](https://edis.ifas.ufl.edu/ep160)
- [American Orchid Society, Vapor Pressure Deficit](https://www.aos.org/orchids/articles/humidity-and-vapor-pressure-deficit)
- [Kerschen u. a. 2016, Verdunstung von Zimmerpflanzen](https://ouci.dntb.gov.ua/works/4YYqLQ84)
