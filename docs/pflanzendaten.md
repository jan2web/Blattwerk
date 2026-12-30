# Woher die Pflanzendaten kommen

[English](plant-data.md) · **Deutsch**

Hier steht, wie Blattwerk zu seinen Werten kommt, was belegt ist und was geschätzt. Die Werte jeder einzelnen Pflanze stehen in der [Liste aller 283 Pflanzen](pflanzen.md).

## Was belegt ist und was nicht

| Wert | Grundlage |
|---|---|
| Gießen, Licht, Luft, Wärme | Zuerst von Hand gesetzt, dann mit der Pflanzendatenbank der NC State University (248 der 283 Einträge, einen Teil davon nur auf Ebene der Gattung) und mit den Klassen der Universität Georgia verglichen. Wo sie klar widersprachen, wurde geändert |
| Giftigkeit | Listen der ASPCA und der NC State University, zum Teil über die Gattung. Bei Widerspruch oder fehlender Angabe steht im Katalog nichts |
| Lichtrechnung | Sonnenstand und Geometrie, abgeglichen mit einer veröffentlichten Tabelle der Universität Illinois |
| Schneiden, Umtopfen, Abwischen | Regeln der Fachseiten unten. Welche Regel für welche Pflanze gilt, ist nach Pflanzengruppe zugeordnet, nicht einzeln belegt |
| Tipps, Dünger, Erde | Fachwissen, gestützt auf die allgemeinen Pflegeseiten. Nicht jeder Satz ist einzeln belegt |
| Wie stark der Raum das Gießen verschiebt | Eigene, vorsichtige Schätzung |
| Ab wann ein Topf als gegossen oder zu nass gilt | Eigene, vorsichtige Schätzung |
| Wie viel direkte Sonne eine Pflanze verträgt | Eigene, vorsichtige Schätzung |

## Wie das Licht berechnet wird

1. Aus Standort und Datum folgt, wo die Sonne steht und wie hell der Himmel ist. Gerechnet wird mit einem üblichen Tag: 40 % fast klar, 60 % bedeckt.
2. Aus Himmelsrichtung, Abstand und Seitenversatz folgt, wie viel Himmel und Sonne eine Pflanze durch das Fenster sieht. Angenommen sind ein Raum von 4 × 4 Metern, Fenster von 1,3 × 1,4 Metern an bis zu zwölf Stellen, Doppelglas und die übliche Umgebung mit Häusern und Bäumen.
3. Jedes Fenster hat eine eigene von acht Himmelsrichtungen, auch an einer schrägen Wand. Der Raum selbst wird immer als Quadrat gerechnet. Ein breites Fenster zählt als mehrere nebeneinander.
4. Verglichen wird der Mittelwert der hellsten acht Stunden im Sommerhalbjahr mit dem Bedarf: 270 Lux (wenig Licht), 800 (etwas Schatten), 1.600 (hell), 3.200 (viel Sonne).
5. Zu viel direkte Sonne macht einen Platz schlechter, auch wenn die Helligkeit reicht.

Zwei Werte der Rechnung sind so eingestellt, dass sie die Tabelle aus Illinois möglichst gut trifft: wie viel Himmel zwischen Häusern frei bleibt und wie viel Licht Wände zurückwerfen.

**Nachmessen:** Ein Lichtsensor neben der Pflanze zeigt, was Bäume, Balkone, Vorhänge und schmutziges Glas wirklich wegnehmen. Blattwerk vergleicht drei Tage lang Messung und Rechnung und korrigiert den ganzen Raum. Nächte und Zeiten mit eingeschalteter Lampe zählen nicht.

**Wie genau ist das?** In einem kurzen Versuch im Winter wich die korrigierte Rechnung um etwa ein Viertel ab, wenn ein zweiter Lichtsensor draußen mitlief. Ohne ihn kennt Blattwerk nur das Wetter aus der Vorhersage, dann lagen einzelne Werte um das Zwei- bis Vierfache daneben. Im Sommer ist es noch nicht geprüft.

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

## Wie Blattwerk Gießen und Nässe erkennt

**Gegossen:** Die Feuchte steigt innerhalb von sechs Stunden deutlich, mindestens um 15 % der Topfskala und um 4 Punkte des Sensors, und bleibt 20 Minuten oben. Liegt der Topf danach nicht klar über der Gießgrenze, war es zu wenig.

**Zu nass:** Der Topf erreicht 85 % seiner Skala und fällt so lange nicht unter 80 %:

| Gießen, wenn die Erde … | Warnung nach |
|---|---|
| ganz oder oben trocken ist | 7 Tagen |
| leicht feucht ist | 10 Tagen |
| noch gut feucht ist | 14 Tagen |

Braucht die Pflanze gerade wenig Wasser, zum Beispiel in der Winterruhe, dauert es bis zu 1,4-mal so lange. Alle Zahlen hier sind eigene Schätzungen und noch nicht in echter Erde geprüft.

## Werte aus dem Open Plantbook

Das [Open Plantbook](https://open.plantbook.io) ist eine freie Sammlung, die Blattwerk nicht prüft. Licht und Temperatur kommen von dort. Wie trocken die Erde werden darf, leitet Blattwerk nur grob aus der kleinsten Bodenfeuchte ab, das Düngen ist geraten. Du kannst alles vor dem Speichern ändern.

## Wann welche Pflege ansteht

| Aufgabe | Wann |
|---|---|
| Düngen | März bis September im Abstand, der bei der Pflanze steht. Frisch gekaufte Pflanzen erst nach vier Wochen, frisch umgetopfte nach sechs |
| Schneiden | Sträucher im März und April, Kletterpflanzen im April und Mai, Blühendes nach der Blüte. Buschige Pflanzen und Kräuter werden von April bis August alle vier Wochen entspitzt |
| Umtopfen | im März und April, je nach Pflanze alle ein bis vier Jahre |
| Blätter abwischen | November bis Februar, alle 60 Tage, nur bei großen glatten Blättern |
| Winterruhe | Hinweis im November und Dezember |

Auf der Südhalbkugel verschiebt sich alles um ein halbes Jahr.

## Quellen

**Licht**

- [University of Illinois, Houseplants: Lighting](https://extension.illinois.edu/houseplants/lighting): Lux je nach Himmelsrichtung und Abstand zum Fenster
- [University of Florida, Light for Houseplants](https://gardeningsolutions.ifas.ufl.edu/plants/houseplants/light-for-houseplants/): Lichtklassen von Zimmerpflanzen

**Alle Werte einer Pflanze**

- [NC State Extension, Plant Toolbox](https://plants.ces.ncsu.edu/): Beschreibung, Licht, Schnitt, Giftigkeit
- [University of Georgia, Bulletin 1318](https://fieldreport.caes.uga.edu/wp-content/uploads/2025/08/B-1318_6.pdf): Klassen für Licht, Wärme, Luftfeuchte und Wasser
- [Cornell Cooperative Extension Nassau, Foliage Plants](https://ccenassau.org/resources/foliage-plants): Blattpflanzen
- [RHS, Houseplants](https://www.rhs.org.uk/plants/types/houseplants/growing-guide): Pflege im Zimmer
- [University of Wisconsin, Houseplant Care](https://hort.extension.wisc.edu/articles/houseplant-care/): Pflege im Zimmer

**Wasser, Wärme und Luft**

- [Clemson, Indoor Plants: Watering](https://hgic.clemson.edu/factsheet/indoor-plants-watering/): Wann und wie gießen
- [University of Illinois, Houseplants: Care](https://extension.illinois.edu/houseplants/care): Gießen, Dünger, Wärme
- [University of Nebraska, G2205](https://extensionpubs.unl.edu/publication/g2205/na/html/view): Zimmerpflanzen allgemein
- [University of Maryland, Temperature and Humidity](https://extension.umd.edu/resource/temperature-and-humidity-indoor-plants): Wärme und Luftfeuchte
- [University of Florida, Aglaonema](https://edis.ifas.ufl.edu/ep160): Schäden durch Kälte
- [American Orchid Society, Vapor Pressure Deficit](https://www.aos.org/orchids/articles/humidity-and-vapor-pressure-deficit): Wie viel Wasser Luft aufnimmt
- [Kerschen u. a. 2016](https://ouci.dntb.gov.ua/works/4YYqLQ84): Verdunstung von Zimmerpflanzen

**Schneiden, Umtopfen, Düngen**

- [Clemson, Transplanting & Repotting](https://hgic.clemson.edu/factsheet/indoor-plants-transplanting-repotting/): Wann und wie umtopfen
- [University of Illinois, Repotting](https://extension.illinois.edu/houseplants/repotting): Umtopfen
- [Penn State, Repotting Houseplants](https://extension.psu.edu/repotting-houseplants): Umtopfen
- [University of Arkansas, Repotting Houseplants](https://uaex.uada.edu/counties/white/news/horticulture/20210428RepottingHouseplants.aspx): Umtopfen
- [University of Minnesota, Spring houseplant care](https://extension.umn.edu/houseplants/spring-houseplant-care): Schneiden und Düngen im Frühling
- [Mississippi State, When and how to prune](https://extension.msstate.edu/blogs/extension-for-real-life/when-and-how-prune-landscape-plants): Schnitt vor oder nach der Blüte
- [University of Arizona, Herb Care Reference](https://extension.arizona.edu/sites/extension.arizona.edu/files/attachment/HerbCareReference_0.pdf): Kräuter

**Haustiere**

- [ASPCA, giftige und ungiftige Pflanzen](https://www.aspca.org/pet-care/animal-poison-control/cats-plant-list): Katzen und Hunde
