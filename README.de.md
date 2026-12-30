<p align="center"><img src="https://raw.githubusercontent.com/jan2web/Blattwerk/main/images/logo.svg" width="120" alt="Logo"></p>

# Blattwerk

[English](https://github.com/jan2web/Blattwerk/blob/main/README.md) · **Deutsch**

Deine Pflanzen sagen dir, wann sie Wasser brauchen. Blattwerk ist eine Integration für Home Assistant mit eigener Seite in der Seitenleiste. Sie arbeitet mit jedem Sensor für Bodenfeuchte, zum Beispiel an einem ESP32 mit ESPHome, und auch ganz ohne Sensor.

| Was heute zu tun ist | Der beste Platz | Licht und Wasser |
|---|---|---|
| ![Liste für heute: Monstera gießen, Blätter abwischen, dazu die nächsten Tage](https://raw.githubusercontent.com/jan2web/Blattwerk/main/images/list-de.jpg) | ![Raum von oben: grüne Felder sind gute Plätze, die Pflanze steht auf einem perfekten](https://raw.githubusercontent.com/jan2web/Blattwerk/main/images/place-de.jpg) | ![Licht am Platz für jeden Monat und die Kurve der Erdfeuchte](https://raw.githubusercontent.com/jan2web/Blattwerk/main/images/plant-de.jpg) |

Die Bilder zeigen erfundene Pflanzen. Die Seite gibt es auf Deutsch und Englisch.

> [!WARNING]
> Blattwerk ist eine Beta, eine fertige Version gibt es noch nicht. Getestet ist es bisher nur mit erfundenen Sensoren, nicht in echter Erde. Behalte deine Pflanzen selbst im Blick.

## Was es kann

- **Eine Liste für heute:** gießen, düngen, schneiden, umtopfen, Blätter abwischen. Du hakst ab, was erledigt ist. Darunter stehen die nächsten Tage.
- **Nachricht aufs Handy:** zu der Uhrzeit, die du eingibst, und nur wenn etwas zu tun ist. „Gegossen“ tippst du direkt in der Nachricht an. Dafür brauchst du die Home Assistant Companion App.
- **Der beste Platz:** Du sagst einmal pro Raum, wo die Fenster sind und wie geheizt wird. Blattwerk berechnet dann das Licht für jeden Platz und das ganze Jahr und schlägt den besten vor.
- **Licht nachmessen:** Leg einen Lichtsensor oder Bewegungsmelder drei Tage neben die Pflanze. Danach stimmt die Rechnung für den ganzen Raum. Automationen, die an dem Gerät hängen, kann Blattwerk so lange pausieren und danach wieder einschalten.
- **283 Pflanzen:** Zimmerpflanzen und Kräuter mit Pflegeanleitung. Du suchst nach dem deutschen, englischen oder botanischen Namen. [Alle Pflanzen, ihr bester Platz und Quellen zum Nachlesen](https://github.com/jan2web/Blattwerk/blob/main/docs/pflanzen.md)
- **Eigene Pflanzen und Erinnerungen:** Fehlt eine Pflanze im Katalog, legst du sie mit deinen eigenen Werten an. Erinnerungen wie „Topf drehen“ stellst du auf Tag und Uhrzeit.
- **Jeder Topf wird eingemessen:** 100 % heißt frisch gegossen, 0 % heißt trocken.
- **Der Raum zählt mit:** Temperatur, Luftfeuchte und Licht bestimmen, wie schnell ein Topf trocknet. Ist es viel zu kalt, zu warm, zu feucht oder zu trocken, warnt dich Blattwerk.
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

## Einrichten

1. Öffne Blattwerk in der Seitenleiste. Gib die Uhrzeit für Nachrichten ein und wähle die Handys.
2. Such deine Pflanze und wähle den Sensor im Topf. Es erscheinen alle Sensoren mit der Geräteklasse „Feuchtigkeit“ (`moisture`) und der Einheit `%`.
3. Wähle den Raum. Beim ersten Mal fragt Blattwerk nach Fenstern und Heizung.
4. Stell die Pflanze an den vorgeschlagenen Platz oder tippe an, wo sie steht.
5. Gieß einmal kräftig und tippe auf **Gerade gegossen**. Mit Sensor ist der Topf nach sechs Stunden eingemessen.

Danach musst du nur noch gießen und abhaken.

## Gut zu wissen

- **Gießen** erscheint, wenn die Erde sechs Stunden lang trockener war als die Grenze. Die Grenze kannst du für jede Pflanze ändern.
- **Gegossen** hält eine Pflanze mit Sensor 24 Stunden lang ruhig. Bei Pflanzen ohne Sensor beginnt der Abstand neu.
- **Wirklich trocken:** Ändert sich die Feuchte drei Tage lang kaum und liegt unter 40 %, gilt das als 0 %. Trockene Erde misst nämlich mehr als Luft.
- **Nach dem Umtopfen** tippe auf „Neu einmessen“.
- Alle sehen die Seite, können gießen und Pflege abhaken. Einrichten, ändern und löschen können nur Admins.
- Die Daten liegen in `/config/.storage/blattwerk` und sind Teil deiner Backups. Entfernst du die Integration, bleibt diese Datei erhalten.
- **Sensoren im Raum:** Blattwerk nutzt die Sensoren des Bereichs, in dem die Pflanze steht: Temperatur, Luftfeuchte, Helligkeit und Thermostat. Der Sensor im Topf entscheidet weiterhin. Misst die Topfsonde auch Temperatur, gilt das als Erdtemperatur.
- **Das berechnete Licht ist eine Schätzung.** Blattwerk kennt weder den Baum vor dem Fenster noch die Vorhänge. Deshalb lohnt sich das Nachmessen, am besten mit einem zweiten Lichtsensor draußen.
- Ohne die Companion App siehst du alles auf der Seite, nur ohne Nachricht.

## Zum Nachlesen

- [Alle 283 Pflanzen, ihr bester Platz und Quellen](https://github.com/jan2web/Blattwerk/blob/main/docs/pflanzen.md)
- [Woher die Daten kommen und wie Blattwerk rechnet](https://github.com/jan2web/Blattwerk/blob/main/docs/pflanzendaten.md)

Alle Grenzen sind Startwerte. Welche Werte belegt und welche geschätzt sind, steht dort dabei.

## Für Automationen

| Entität | Bedeutung |
|---|---|
| Braucht Wasser | an, wenn gegossen werden muss. „Unbekannt“ beim Einmessen und bei „Sensor prüfen“ |
| Zustand | `learning`, `good`, `thirsty`, `check` |
| Feuchte | Prozent auf der Skala des Topfes, nur mit Sensor |
| Nächstes Gießen | Datum, mit Sensor geschätzt |
| Gegossen | Knopf |

## Geplant

- Gießen selbst erkennen, Warnung vor zu nasser Erde
- Suche im Open Plantbook

## Lizenz

[MIT](https://github.com/jan2web/Blattwerk/blob/main/LICENSE)
