<p align="center"><img src="https://raw.githubusercontent.com/jan2web/Blattwerk/main/images/logo.svg" width="120" alt="Logo"></p>

# Blattwerk

[English](https://github.com/jan2web/Blattwerk/blob/main/README.md) · **Deutsch**

Deine Pflanzen sagen dir, wann sie Wasser brauchen. Blattwerk ist eine Integration für Home Assistant mit eigener Seite in der Seitenleiste. Sie arbeitet mit jedem Sensor für Bodenfeuchte, zum Beispiel an einem ESP32 mit ESPHome, und auch ganz ohne Sensor.

| Alle Pflanzen | Was eine Pflanze mag | Pflegeanleitung |
|---|---|---|
| ![Pflanzen nach Räumen, eine Monstera braucht Wasser](https://raw.githubusercontent.com/jan2web/Blattwerk/main/images/list-de.jpg) | ![Feuchtekurve und ideale Werte neben den jetzigen](https://raw.githubusercontent.com/jan2web/Blattwerk/main/images/plant-de.jpg) | ![Pflegeanleitung für eine Monstera](https://raw.githubusercontent.com/jan2web/Blattwerk/main/images/care-de.jpg) |

Die Bilder zeigen erfundene Pflanzen. Die Seite gibt es auf Deutsch und Englisch.

> [!WARNING]
> Blattwerk ist eine Beta, eine fertige Version gibt es noch nicht. Getestet ist es bisher nur mit erfundenen Sensoren, nicht in echter Erde. Behalte deine Pflanzen selbst im Blick.

## Was es kann

- **Jetzt gießen:** kommt je nach Pflanze früher oder später. Jeder Topf wird einzeln eingemessen: 100 % heißt frisch gegossen, 0 % heißt trocken.
- **283 Pflanzen:** Zimmerpflanzen und Kräuter. Du suchst nach dem deutschen, englischen oder botanischen Namen.
- **Pflegeanleitung:** Wasser, Licht, Erdtemperatur, Luftfeuchte, Dünger, Erde und Winterruhe für jede Pflanze im Katalog. Bei den meisten steht auch, ob sie für Katzen und Hunde giftig ist.
- **Der Raum zählt mit:** Temperatur, Luftfeuchte und Licht bestimmen, wie schnell ein Topf trocknet. Du siehst, wenn es einer Pflanze zu kalt, zu warm, zu trocken oder zu dunkel ist.
- **Heizung und Standort:** Beim Einrichten wählst du Heizkörper oder Fußbodenheizung, bei jeder Pflanze den Platz. Auf einem warmen Boden oder über einem Heizkörper rechnet Blattwerk mit wärmerer Erde und schnellerem Trocknen, solange geheizt wird. Das ist eine Schätzung, ein Sensor im Topf geht immer vor.
- **Vorhersage:** wann die Pflanze voraussichtlich wieder Wasser braucht.
- **Ohne Sensor:** Die Pflanze läuft nach Kalender, je nach Raum schneller oder langsamer.
- **Sensor prüfen:** erscheint statt einer falschen Meldung, wenn ein Sensor ausfällt oder herausgezogen wurde.
- **Automationen:** Jede Pflanze ist ein eigenes Gerät in Home Assistant.

Blattwerk passt gut zu [Nordlicht](https://github.com/jan2web/Nordlicht/blob/main/README.de.md), der Dashboard-Karte aus derselben Werkstatt: Ab Version 1.3 (Beta) zeigt sie durstige Pflanzen ganz oben an.

## Installieren

Du brauchst Home Assistant 2026.12 oder neuer.

[![Blattwerk im Marketplace öffnen](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=jan2web&repository=Blattwerk&category=integration)

1. Klicke auf den Button. Ohne ihn: Einstellungen → Marketplace → „Über Link hinzufügen“, `https://github.com/jan2web/Blattwerk` eintragen und „Integration“ wählen.
2. Installiere die neueste Beta. Wird dir keine angeboten, erlaube für Blattwerk zuerst Vorabversionen.
3. Starte Home Assistant neu.
4. Öffne Einstellungen → Geräte & Dienste → Integration hinzufügen und wähle „Blattwerk“. Gib an, wie bei dir geheizt wird.

<details>
<summary>Ohne den Marketplace</summary>

Kopiere den Ordner `custom_components/blattwerk` nach `/config/custom_components/` und mach bei Schritt 3 weiter.

</details>

## Pflanze anlegen

1. Tippe auf **+** und suche die Pflanze.
2. Wähle den Sensor im Topf. Es erscheinen alle Sensoren mit der Geräteklasse „Feuchtigkeit“ (`moisture`) und der Einheit `%`.
3. Gieß einmal kräftig und tippe auf **Gerade gegossen**. Nach sechs Stunden ist der Topf eingemessen. Die Seite kannst du vorher schließen.

## Gut zu wissen

- **Jetzt gießen** erscheint, wenn die Erde sechs Stunden lang trockener war als die Grenze. Die Grenze kannst du für jede Pflanze ändern.
- **Gegossen** hält eine Pflanze mit Sensor 24 Stunden lang ruhig. Bei Pflanzen ohne Sensor beginnt der Abstand neu.
- **Wirklich trocken:** Ändert sich die Feuchte drei Tage lang kaum und liegt unter 40 %, gilt das als 0 %. Trockene Erde misst nämlich mehr als Luft.
- **Nach dem Umtopfen** tippe auf „Neu einmessen“.
- Alle sehen die Seite und können „Gegossen“ antippen. Anlegen, ändern und löschen können nur Admins.
- Die Daten liegen in `/config/.storage/blattwerk` und sind Teil deiner Backups. Entfernst du die Integration, bleibt diese Datei erhalten.
- **Sensoren im Raum:** Blattwerk nutzt die Sensoren des Bereichs, in dem die Pflanze steht: Temperatur, Luftfeuchte, Helligkeit und Thermostat. Der Sensor im Topf entscheidet weiterhin. Misst die Topfsonde auch Temperatur, gilt das als Erdtemperatur.
- Alle Grenzen sind Startwerte. [Woher die Pflanzendaten kommen](https://github.com/jan2web/Blattwerk/blob/main/docs/pflanzendaten.md)

## Für Automationen

| Entität | Bedeutung |
|---|---|
| Braucht Wasser | an, wenn gegossen werden muss. „Unbekannt“ beim Einmessen und bei „Sensor prüfen“ |
| Zustand | `learning`, `good`, `thirsty`, `check` |
| Feuchte | Prozent auf der Skala des Topfes, nur mit Sensor |
| Nächstes Gießen | Datum, mit Sensor geschätzt |
| Gegossen | Knopf |

## Geplant

- Das neue Aussehen von Nordlicht 1.3
- Gießen selbst erkennen, tägliche Mitteilung, Warnung vor Nässe
- Suche im Open Plantbook

## Lizenz

[MIT](https://github.com/jan2web/Blattwerk/blob/main/LICENSE)
