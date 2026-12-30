<p align="center"><img src="https://raw.githubusercontent.com/jan2web/Blattwerk/main/images/logo.svg" width="120" alt="Logo"></p>

# Blattwerk

[English](https://github.com/jan2web/Blattwerk/blob/main/README.md) · **Deutsch**

Eine Integration für Home Assistant, die dir für jede Pflanze sagt, wann sie Wasser braucht. Sie hat eine eigene Seite in der Seitenleiste und arbeitet mit jedem Sensor für Bodenfeuchte, zum Beispiel an einem ESP32 mit ESPHome.

> [!WARNING]
> Blattwerk ist eine Beta, eine fertige Version gibt es noch nicht. Getestet ist es bisher nur mit erfundenen Sensoren, nicht in echter Erde. Behalte deine Pflanzen selbst im Blick.

| Eine Pflanze | Der Katalog |
|---|---|
| ![Durstige Monstera mit Feuchtekurve](https://raw.githubusercontent.com/jan2web/Blattwerk/main/images/plant-de.jpg) | ![Suche im Katalog](https://raw.githubusercontent.com/jan2web/Blattwerk/main/images/catalogue-de.jpg) |

Die Bilder zeigen erfundene Pflanzen. Die Seite gibt es auf Deutsch und Englisch.

## Was es kann

- **Katalog:** 171 Zimmerpflanzen und Kräuter. Du suchst nach dem deutschen, englischen oder botanischen Namen.
- **Eingemessene Töpfe:** 100 % heißt frisch gegossen, 0 % heißt trocken, für jeden Topf einzeln.
- **Jetzt gießen:** kommt je nach Pflanze früher oder später.
- **Sensor prüfen:** erscheint statt einer falschen Meldung, wenn ein Sensor ausfällt oder herausgezogen wurde.
- **Kalender:** Orchideen und Pflanzen ohne Sensor laufen nach Kalender.
- **Geräte:** Jede Pflanze ist ein eigenes Gerät in Home Assistant, auch für deine Automationen.

## Installieren

Du brauchst Home Assistant 2026.12 oder neuer.

[![Blattwerk im Marketplace öffnen](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=jan2web&repository=Blattwerk&category=integration)

1. Klicke auf den Button. Ohne ihn: Einstellungen → Marketplace → „Über Link hinzufügen“, `https://github.com/jan2web/Blattwerk` eintragen und „Integration“ wählen.
2. Installiere die neueste Beta. Wird dir keine angeboten, erlaube für Blattwerk zuerst Vorabversionen.
3. Starte Home Assistant neu.
4. Öffne Einstellungen → Geräte & Dienste → Integration hinzufügen und wähle „Blattwerk“.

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
- Alle Grenzen sind Startwerte.

## Für Automationen

| Entität | Bedeutung |
|---|---|
| Braucht Wasser | an, wenn gegossen werden muss. „Unbekannt“ beim Einmessen und bei „Sensor prüfen“ |
| Zustand | `learning`, `good`, `thirsty`, `check` |
| Feuchte | Prozent auf der Skala des Topfes, nur mit Sensor |
| Nächstes Gießen | Datum, nur ohne Sensor |
| Gegossen | Knopf |

## Geplant

- Vorhersage, Gießen selbst erkennen, tägliche Mitteilung, Warnung vor Nässe
- Suche im Open Plantbook

## Lizenz

[MIT](https://github.com/jan2web/Blattwerk/blob/main/LICENSE)
