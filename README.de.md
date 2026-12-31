<p align="center"><img src="https://raw.githubusercontent.com/jan2web/Blattwerk/main/images/logo.svg" width="120" alt="Logo"></p>

# Blattwerk

[English](https://github.com/jan2web/Blattwerk/blob/main/README.md) · **Deutsch**

Deine Pflanzen sagen dir, wann sie Wasser brauchen. Blattwerk ist eine Integration für Home Assistant mit eigener Seite in der Seitenleiste. Sie arbeitet mit jedem Sensor für Bodenfeuchte, zum Beispiel an einem ESP32 mit ESPHome, und auch ganz ohne Sensor.

| Was heute zu tun ist | Pflanze per Foto finden | Der beste Platz | Licht und Wasser |
|---|---|---|---|
| ![Liste für heute: Einblatt ist gegossen, Monstera gießen, Blätter abwischen, dazu die nächsten Tage](https://raw.githubusercontent.com/jan2web/Blattwerk/main/images/list-de.jpg) | ![Pflanze hinzufügen: oben der Knopf „Foto machen“, darunter die Suche und Pflanzen mit eigener Zeichnung](https://raw.githubusercontent.com/jan2web/Blattwerk/main/images/photo-de.jpg) | ![Raum von oben: grüne Felder sind gute Plätze, die Pflanze steht auf einem perfekten](https://raw.githubusercontent.com/jan2web/Blattwerk/main/images/place-de.jpg) | ![Licht am Platz für jeden Monat und die Kurve der Erdfeuchte](https://raw.githubusercontent.com/jan2web/Blattwerk/main/images/plant-de.jpg) |

Die Bilder zeigen erfundene Pflanzen. Die Seite gibt es auf Deutsch und Englisch.

> [!WARNING]
> Blattwerk ist eine Beta, eine fertige Version gibt es noch nicht. Getestet ist es bisher nur mit erfundenen Sensoren, nicht in echter Erde. Behalte deine Pflanzen selbst im Blick.

## Was es kann

- **Eine Liste für heute:** gießen, düngen, schneiden, umtopfen, Blätter abwischen. Du hakst ab, was erledigt ist. Darunter stehen die nächsten Tage.
- **Nachricht aufs Handy:** zu der Uhrzeit, die du eingibst, und nur wenn etwas zu tun ist. „Gegossen“ tippst du direkt in der Nachricht an. Dafür brauchst du die Home Assistant Companion App.
- **Gießen erkennen:** Der Sensor merkt, wenn du gegossen hast, und hakt es ab. War es zu wenig, sagt Blattwerk das.
- **Zu nasse Erde:** Bleibt ein Topf tagelang so nass wie frisch gegossen, warnt dich Blattwerk und sagt, was hilft.
- **Der beste Platz:** Einmal pro Raum ziehst du die Tür an ihre Wand, tippst an, wo die Fenster sind, und sagst, wohin sie zeigen, zum Beispiel nach Südwesten. Blattwerk berechnet dann das Licht für jeden Platz und das ganze Jahr und schlägt den besten vor. Dank der Tür weißt du immer, von wo du in den Raum schaust.
- **Kompass:** Die Himmelsrichtung kann das Handy am Fenster selbst messen, wenn du Home Assistant über https öffnest. Sonst hilft die Kompass-App.
- **Licht nachmessen:** Leg einen Lichtsensor oder Bewegungsmelder drei Tage neben die Pflanze. Danach stimmt die Rechnung für den ganzen Raum. Automationen, die an dem Gerät hängen, kann Blattwerk so lange pausieren und danach wieder einschalten.
- **Pflanze per Foto finden:** Du weißt nicht, wie deine Pflanze heißt? Mach beim Hinzufügen ein Foto. Blattwerk schlägt sie dir vor, und du bestätigst. Das Foto erkennt eine KI, die du in Home Assistant eingerichtet hast, oder der kostenlose Dienst [Pl@ntNet](https://plantnet.org).
- **284 Pflanzen:** Zimmerpflanzen und Kräuter mit Pflegeanleitung. 100 davon haben eine eigene Zeichnung, die anderen bekommen die ihrer ähnlichsten Verwandten. Du suchst nach dem deutschen, englischen oder botanischen Namen. [Alle Pflanzen, ihr bester Platz und Quellen zum Nachlesen](https://github.com/jan2web/Blattwerk/blob/main/docs/pflanzen.md)
- **Eigene Pflanzen und Erinnerungen:** Fehlt eine Pflanze im Katalog, legst du sie mit deinen eigenen Werten an. Erinnerungen wie „Topf drehen“ stellst du auf Tag und Uhrzeit.
- **Suche im Open Plantbook:** Diese freie Sammlung im Internet füllt die Werte einer eigenen Pflanze für dich aus. Du brauchst dort ein kostenloses Konto.
- **Jeder Topf wird eingemessen:** 100 % heißt frisch gegossen, 0 % heißt trocken.
- **Der Raum zählt mit:** Temperatur, Luftfeuchte und Licht bestimmen, wie schnell ein Topf trocknet. Ist es viel zu kalt, zu warm, zu feucht oder zu trocken, warnt dich Blattwerk.
- **Ohne Sensor:** Die Pflanze läuft nach Kalender, je nach Raum schneller oder langsamer.
- **Sensor prüfen:** erscheint statt einer falschen Meldung, wenn ein Sensor ausfällt oder herausgezogen wurde.
- **Passt zu deinem Dashboard:** Nutzt du Nordlicht ab Version 1.3 (Beta), übernimmt die Seite dessen Stil: Klassisch, Sanft oder Bunt. Du kannst ihn auch selbst wählen.
- **Automationen:** Jede Pflanze ist ein eigenes Gerät in Home Assistant.

Blattwerk passt gut zu [Nordlicht](https://github.com/jan2web/Nordlicht/blob/main/README.de.md), der Dashboard-Karte aus derselben Werkstatt: Ab Version 1.3 (Beta) zeigt sie durstige Pflanzen ganz oben an.

## Installieren

Du brauchst Home Assistant 2026.12 oder neuer.

[![Blattwerk im Marketplace öffnen](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=jan2web&repository=Blattwerk&category=integration)

1. Klicke auf den Button. Ohne ihn: Einstellungen → Marketplace → „Über Link hinzufügen“, `https://github.com/jan2web/Blattwerk` eintragen und „Integration“ wählen.
2. Installiere Blattwerk. Schalte danach bei Blattwerk im Marketplace den Schalter **Vorabversion** ein. Ohne ihn steht statt der Versionsnummer nur eine Folge aus Buchstaben und Zahlen da, solange es keine fertige Version gibt. Der Schalter ist anfangs deaktiviert: Du findest ihn unter Einstellungen → Geräte & Dienste → Marketplace beim Gerät „Blattwerk“ und musst ihn dort erst aktivieren.
3. Starte Home Assistant neu.
4. Öffne Einstellungen → Geräte & Dienste → Integration hinzufügen und wähle „Blattwerk“. Gib an, wie bei dir geheizt wird.

<details>
<summary>Ohne den Marketplace</summary>

Kopiere den Ordner `custom_components/blattwerk` nach `/config/custom_components/` und mach bei Schritt 3 weiter.

</details>

## Einrichten

1. Öffne Blattwerk in der Seitenleiste. Gib die Uhrzeit für Nachrichten ein und wähle die Handys.
2. Mach ein Foto deiner Pflanze oder such sie und wähle den Sensor im Topf. Es erscheinen alle Sensoren mit der Geräteklasse „Feuchtigkeit“ (`moisture`) und der Einheit `%`.
3. Wähle den Raum. Beim ersten Mal ziehst du die Tür an ihre Wand und tippst an, wo die Fenster sind. Dann gibst du an, wohin das erste Fenster zeigt. Für die anderen macht Blattwerk einen Vorschlag, den du bestätigst oder änderst. Was bestätigt ist, bleibt so. Zum Schluss sagst du, wie geheizt wird.
4. Stell die Pflanze an den vorgeschlagenen Platz oder tippe an, wo sie steht.
5. Gieß einmal kräftig und tippe auf **Gerade gegossen**. Mit Sensor ist der Topf nach sechs Stunden eingemessen.

Danach musst du nur noch gießen und abhaken.

## Gut zu wissen

- **Gießen** erscheint, wenn die Erde sechs Stunden lang trockener war als die Grenze. Die Grenze kannst du für jede Pflanze ändern.
- **Gegossen** hält eine Pflanze mit Sensor 24 Stunden lang ruhig. Bei Pflanzen ohne Sensor beginnt der Abstand neu.
- **Selbst erkanntes Gießen** steht bis zu 18 Stunden auf der Seite. Mit „Stimmt nicht“ nimmst du es zurück.
- **Zu nass** gilt je nach Pflanze nach ein bis zwei Wochen, im Winter etwas später. Das sind vorsichtige Schätzwerte.
- **Wirklich trocken:** Ändert sich die Feuchte drei Tage lang kaum und liegt unter 40 %, gilt das als 0 %. Trockene Erde misst nämlich mehr als Luft.
- **Nach dem Umtopfen** tippe auf „Neu einmessen“.
- Alle sehen die Seite, können gießen und Pflege abhaken. Einrichten, ändern und löschen können nur Admins: über die drei Punkte oben rechts, auf der Startseite und bei jeder Pflanze.
- Die Daten liegen in `/config/.storage/blattwerk` und sind Teil deiner Backups. Entfernst du die Integration, bleibt diese Datei erhalten.
- **Sensoren im Raum:** Blattwerk nutzt die Sensoren des Bereichs, in dem die Pflanze steht: Temperatur, Luftfeuchte, Helligkeit und Thermostat. Der Sensor im Topf entscheidet weiterhin. Misst die Topfsonde auch Temperatur, gilt das als Erdtemperatur.
- **Der Kompass bleibt still?** Er braucht https. Hast du die Frage deines iPhones einmal abgelehnt, fragt es erst wieder, wenn du die App ganz schließt und neu öffnest.
- **Das berechnete Licht ist eine Schätzung.** Blattwerk kennt weder den Baum vor dem Fenster noch die Vorhänge. Deshalb lohnt sich das Nachmessen, am besten mit einem zweiten Lichtsensor draußen.
- **Fotos** gehen ins Internet: zum Anbieter deiner KI, außer sie läuft bei dir zu Hause, oder zu Pl@ntNet in Frankreich. Das passiert nur, wenn du ein Foto machst. Blattwerk verkleinert es vorher, entfernt den Aufnahmeort und löscht es nach dem Erkennen. Je nach Anbieter kostet eine KI einen kleinen Betrag. Pl@ntNet braucht ein kostenloses Konto. Ändern oder abschalten kannst du das bei den drei Punkten unter „Wer erkennt die Fotos?“. Die Erkennung kann sich irren, vergleich also kurz.
- **Open Plantbook:** Blattwerk fragt dort nur an, wenn du auf die Suche tippst, und schickt nur den Suchtext, die gewählte Pflanze und die Sprache. Die Werte hat Blattwerk nicht geprüft.
- Ohne die Companion App siehst du alles auf der Seite, nur ohne Nachricht.

## Zum Nachlesen

- [Alle 284 Pflanzen, ihr bester Platz und Quellen](https://github.com/jan2web/Blattwerk/blob/main/docs/pflanzen.md)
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

## Lizenz

[MIT](https://github.com/jan2web/Blattwerk/blob/main/LICENSE)
