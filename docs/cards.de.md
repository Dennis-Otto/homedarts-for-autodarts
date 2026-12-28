---
description: "Die sieben Dashboard-Karten: Live-Karte, Training, Board-Status, Anzeigetafel, Doubles, Spieler und Bestenliste, automatisches Dashboard und Karteneditor."
---

# Dashboard-Karten

[← Dokumentation](README.de.md) · [English](cards.md)

Die Integration bringt sieben Karten mit. Home Assistant lädt sie automatisch; eine Dashboard-Ressource oder ein eigener Download aus dem Marketplace ist nicht nötig, und eine Seite ohne Darts-Karte lädt davon weniger als 20 KB: Die Karten selbst kommen mit der ersten Karte auf einer Seite; für [Home Assistant Cast](#home-assistant-cast) hält die Integration ihr kleines Modul selbst in den Dashboard-Ressourcen. Jede Karte:

- hat einen visuellen Editor und folgt deinem Design (hell oder dunkel) und deiner [Sprache](README.de.md#sprachen) (Deutsch, Englisch, Niederländisch, Französisch oder Spanisch);
- passt sich ihrer Breite an, vom Handy bis zum Wandtablet;
- findet dein Board selbst. Bei mehreren Boards wählst du eines im Editor aus.

**[Probier sie live aus](https://dennis-otto.github.io/homedarts-for-autodarts/demo/index.html?lang=de)**: Die Anzeigetafel, die Live-, Trainings- und Spielerkarte spielen ein 501 gegen den Bot, ein Cricket-Spiel und ein Turnier in deinem Browser, ohne Home Assistant.

Zum Hinzufügen bearbeitest du ein Dashboard, wählst **Karte hinzufügen** und suchst nach **HomeDarts**. Die Kartenauswahl nennt die Karten **HomeDarts**, **HomeDarts-Training**, **HomeDarts-Board-Status**, **HomeDarts-Anzeigetafel**, **HomeDarts-Spieler**, **HomeDarts-Doubles** und **HomeDarts-Bestenliste**, in deiner Sprache, und verlinkt jede auf ihren Abschnitt unten.

**Auf dieser Seite:** [Live-Karte](#live-karte) · [Trainingskarte](#trainingskarte) · [Board-Status](#board-status) · [Anzeigetafel](#anzeigetafel) · [Doubles-Karte](#doubles-karte) · [Spielerkarte](#spielerkarte) · [Bestenliste](#bestenliste) · [Automatisches Dashboard](#automatisches-dashboard) · [Home Assistant Cast](#home-assistant-cast) · [Karteneditor](#karteneditor) · [Barrierefreiheit](#barrierefreiheit) · [Tipps](#tipps)

Die Anleitungen zeigen die Karten im Einsatz: [Spiele und Regeln](games.de.md), [Anzeigetafel am Board](scoreboard.de.md) und [Statistik und Spieler](statistics.de.md).

## Live-Karte

`custom:homedarts-card` zeigt die aktuelle Aufnahme Dart für Dart auf einer Scheibe mit der Geometrie des Autodarts Board Managers.

<picture>
  <source media="(prefers-color-scheme: light)" srcset="images/de/card-light.png">
  <img src="images/de/card.png" alt="Live-Karte mit Aufnahmepunkten, Dart-Feldern, der Scheibe mit blinkenden Treffern, Statistik, Verbindungen und Steuerung" width="760">
</picture>

- **Aufnahme:** Punkte, die drei Dart-Felder und der Fortschritt. Der jüngste Dart ist hervorgehoben. Ein Dart mit einem Stift oben rechts wird mit einem Tipp korrigiert: Das [Tastenfeld der Anzeigetafel](#darts-korrigieren-und-eingeben) öffnet sich unter den Dart-Feldern, mit seinen Tasten, seiner Scheibe, der Lupe und dem Zoom. Die Darts des Bots und Darts, die ältere Integrationen ohne ihre Nummer melden, haben keinen Stift.
- **Vorige Aufnahmen:** die Punkte deiner letzten fünf Aufnahmen, eingefärbt wie im Diagramm der Trainingskarte. Mit dem Mauszeiger siehst du die Darts.
- **Neues Spiel:** Zwischen den Spielen hat die Karte des [automatischen Dashboards](#automatisches-dashboard) über den Darts eine Taste, die die [Spielauswahl](#spielauswahl) der Anzeigetafel öffnet. Die Option `scoreboard_path` gibt einer Karte auf einem eigenen Dashboard dieselbe Taste.
- **Übungsspiel:** Läuft ein [Übungsspiel](games.de.md), steht es über den Dart-Feldern, und die Scheibe umrandet das nächste Zielfeld. Live-Karte und [Anzeigetafel](#anzeigetafel) zeigen ein Spiel auf dieselbe Weise an und sagen daher immer dasselbe.
    - **X01:** Restpunkte, Checkout-Weg und Überwerfen. Wo kein Checkout möglich ist, tritt der [Stellwurf](entities.de.md#stellwürfe) an seine Stelle, etwa *T20 T20 S17 Rest 32*, und die Scheibe umrandet seinen ersten Dart. „Kein Checkout möglich“ erscheint nur, wenn es keinen Stellwurf gibt, bei einem Rest, der sich in einer Aufnahme beenden ließe: bis 170 mit Double-Out, bis 180 ohne.
    - **Ein Match:** alle Spieler mit Restpunkten, Legs, Sätzen und Average, der Spieler am Board hervorgehoben; eigene [Startpunkte](games.de.md#startpunkte-handicap) neben den Namen, die beiden Teams eines Team-Matches und der [Bot](entities.de.md#bot) als *Bot*. Ein gewonnenes Match zeigt sein Ergebnis in großer Schrift, etwa 2 : 1, und statt der Liste die [Match-Zusammenfassung](#match-zusammenfassung).
    - **[Cricket-Spiele](games.de.md#cricket-spiele):** eine Kreidetafel mit den Marks aller Spieler oder Teams auf den Zahlen des Spiels, den Punkten und den Marks pro Runde. Sie blendet Zahlen ab, die alle geschlossen haben, und die Scheibe umrandet die nächste offene. Screenreader lesen die Marks als Wörter vor.
    - **[Partyspiele](games.de.md#partyspiele):** Runde oder Loch, Ziel und die Punkte aller Spieler, bei Killer ihre Zahl und Leben und wer raus ist.
    - **[Trainingsspiele](games.de.md#trainingsspiele):** Ziel, Fortschritt, Darts und Trefferquote. Bob's 27 zeigt stattdessen Punkte und Runde; Checkout-Training und 121-Checkout den Weg, oder den [Stellwurf](entities.de.md#stellwürfe) mit dem Rest, den er lässt, und die Checkout-Quote; Catch 40, JDC Challenge, Singles-Training und 99 auf Triple 20 Runde oder Teil und Punkte, das letzte auch den Average.
    - **Ausbullen:** Feld und Abstand jedes Darts, wer führt, und wenn ein Gleichstand neu wirft.
    - **Das Bull** bei Around the Clock und Halve-It, bei dem auch das äußere Bull zählt, heißt *Bull (25/50)*, und beide Bull-Felder sind umrandet.
- **Scheibe:**
    - Getroffene Felder blinken in der Hervorhebungsfarbe.
    - Nummerierte Markierungen zeigen, wo jeder Dart steckt.
    - Die Scheibe leuchtet in der Statusfarbe deines Designs: grün (Erfolg) für bereit, bernsteinfarben bei der Entnahme, orange (Warnung) bei gestoppter Erkennung, lila bei der Kalibrierung, rot (Fehler) ohne Verbindung, bei einer Kamerastörung oder wenn das Board einen Fehler meldet, und grau, solange das Board einen Status meldet, den die Integration nicht kennt. Die Worte daneben nennen den Status; nach einer fehlgeschlagenen Kalibrierung steht dort *Kalibrierung fehlgeschlagen*, siehe [das Board meldet einen Fehler](troubleshooting.de.md#das-board-meldet-einen-fehler).
- **Trainingsstatistik:** Darts, 3-Dart-Average, Triple, Bulls und 180er der Session.
- **Verbindungen:** Board Manager, Echtzeit und Kameras, mit den Zeichen der [Statuskarte](#verbindungen): ein gefüllter grüner Punkt, solange eine Verbindung steht, ein Ring, solange sie getrennt ist, ein Strich, solange sie nicht verfügbar ist. Ein Screenreader sagt den Zustand, etwa *Kameras: In Betrieb*. Ein Tipp öffnet die Details.
- **Steuerung:** Erkennung starten oder stoppen, zurücksetzen und kalibrieren. Zurücksetzen und Kalibrieren brauchen einen zweiten Tipp zur Bestätigung. Boards ohne Erkennungsschalter bekommen die Start- oder Stopp-Taste, die zum Board-Status passt.
- **Tastenfeld:** An einer [Dartscheibe ohne Autodarts](without-autodarts.de.md) steht das Tastenfeld der [Anzeigetafel](#darts-korrigieren-und-eingeben) unter den Darts, und Verbindungen und Steuerung fallen weg. Sein *Letzte Aufnahme zurück* behält seinen Platz und wartet, solange keine Aufnahme zurückgenommen werden kann. Mit `keypad: true` bekommt es auch ein Board mit Autodarts, solange *Übungsspiel manuelle Eingabe* an ist. An einer Dartscheibe ohne Autodarts blendet **Tastenfeld** neben dem Status es aus und wieder ein, wie auf der Anzeigetafel.

Die Scheibe zeigt die Aufnahme; ein Tipp darauf bewirkt nichts. Zahlen, Daten und Uhrzeiten folgen deinen [Profileinstellungen](https://www.home-assistant.io/docs/configuration/user-configuration/): Zahlenformat, 12- oder 24-Stunden-Uhr und die Zeitzone des Servers oder des Browsers.

<img src="images/de/card-visit.webp" alt="Animation: drei Darts landen, ihre Felder blinken, die Punkte zählen mit; die Entnahme leert die Scheibe" width="620">

<img src="images/de/correct-live.webp" alt="Animation: Die Live-Karte zeigt T20 und S20 für 80; ein Tipp auf den zweiten Dart mit seinem Stift öffnet das Tastenfeld unter den Darts, ein Tipp auf T und auf 20 korrigiert ihn, und die Aufnahme zeigt 120" width="620">

<img src="images/de/practice-checkout.webp" alt="Animation: ein 141er-Checkout in einem 501-Leg. Nach jedem Dart ändern sich Rest, Weg und umrandetes Feld: T20 T19 D12, dann Game shot und ein neues Leg" width="620">

<img src="images/de/card-match.png" alt="Live-Karte in einem 501-Match von Alex und Sam: Alex am Board mit 81 Rest und dem Weg T19 D12, Sam mit 361 Rest" width="760">

Auf dem Handy stapelt die Live-Karte Aufnahme, Scheibe, Statistik und Steuerung:

<img src="images/de/card-mobile.png" alt="Die Live-Karte auf dem Handy: die Aufnahme aus T20, S5 und Bull mit 115 Punkten, die letzten Aufnahmen, die Scheibe mit den drei Darts, die Trainingsstatistik und die Steuerung" width="320">

<img src="images/de/cricket.webp" alt="Animation: Cricket zwischen Alex und Sam. Alex schließt die 20, punktet 60 und trifft eine 19; nach der Entnahme schließt Sam die 19, punktet 57 und trifft ein Double 18" width="620">

<img src="images/de/training-game.webp" alt="Animation: Around the Clock. Jeder Treffer bringt das Ziel von 1 bis 6 weiter und umrandet alle Felder der nächsten Zahl" width="620">

### Optionen

| Option | Werte | Standard | Beschreibung |
| --- | --- | --- | --- |
| `device_id` | Gerät | erstes Board | Das angezeigte Board |
| `title` | Text | Board-Name | Kartentitel |
| `layout` | `auto`, `horizontal`, `vertical`, `board` | `auto` | Scheibe rechts, Scheibe unten oder nur die Scheibe. `auto` wechselt bei schmalen Karten auf unten |
| `board_style` | `classic`, `flat` | `classic` | Klassische Scheibe mit Drähten oder die flache Optik (*Flach* im Editor) |
| `highlight` | `visit`, `last`, `none` | `visit` | Alle Darts der Aufnahme, nur den letzten oder keinen hervorheben |
| `blink` | Wahrheitswert | `true` | Getroffene Felder blinken |
| `show_markers` | Wahrheitswert | `true` | Dart-Positionen anzeigen |
| `show_numbers` | Wahrheitswert | `true` | Zahlen um die Scheibe anzeigen |
| `show_stats` | Wahrheitswert | `true` | Trainingsstatistik anzeigen |
| `show_recent` | Wahrheitswert | `true` | Vorige Aufnahmen anzeigen |
| `show_practice` | Wahrheitswert | `true` | Übungsspiel und nächstes Zielfeld anzeigen |
| `show_summary` | Wahrheitswert | `true` | Die [Match-Zusammenfassung](#match-zusammenfassung) anzeigen, wenn ein X01- oder Cricket-Match endet |
| `summary_seconds` | 0–600 | `0` | Wie lange die Zusammenfassung bleibt, in Sekunden; `0` zeigt sie bis zum nächsten Spiel |
| `scoreboard_path` | Pfad | keiner | Die Ansicht mit deiner [Anzeigetafel](#anzeigetafel), etwa `/homedarts/scoreboard`, oder nur `scoreboard` für eine Ansicht desselben Dashboards: Zwischen den Spielen öffnet **Neues Spiel** dort die Spielauswahl |
| `corrections` | Wahrheitswert | `true` | Einen Dart der Aufnahme mit einem Tipp darauf korrigieren oder löschen |
| `keypad` | Wahrheitswert | `false` | Das [Tastenfeld](#darts-korrigieren-und-eingeben) für von Hand eingegebene Darts zeigen, solange *Übungsspiel manuelle Eingabe* an ist |
| `show_connection` | Wahrheitswert | `true` | Verbindungen anzeigen |
| `show_controls` | Wahrheitswert | `true` | Steuerung anzeigen |
| `accent_color` | [Farbe](#farben) | Primärfarbe des Designs | Beschriftungen und Haupttaste |
| `highlight_color` | [Farbe](#farben) | `#ffd60a` (Gold) | Getroffene Felder und jüngster Dart |

Im Einzelnen:

- **`keypad`:** An einer [Dartscheibe ohne Autodarts](without-autodarts.de.md) erscheint es, außer `false` ist gesetzt, und an einer [über Bluetooth](bluetooth.de.md) ist es zuerst ausgeblendet, außer `true` ist gesetzt.

Mit `layout: vertical` und `board_style: flat` steht die Scheibe unter der Aufnahme, in der flachen Optik:

<img src="images/de/card-flat-style.png" alt="Die Live-Karte mit der Scheibe unten in der flachen Optik: über der Scheibe die Aufnahme aus T20, S5 und Bull mit 115 Punkten, darunter die Trainingssession und die Steuerung" width="400">

Mit `layout: board` zeigt die Karte nur die Scheibe:

<img src="images/de/card-board-only.png" alt="Die Live-Karte mit nur der Scheibe: die drei Darts der Aufnahme und die getroffenen Felder hervorgehoben" width="400">

```yaml
type: custom:homedarts-card
layout: vertical
board_style: flat
highlight: last
highlight_color: "#00e5ff"
```

## Trainingskarte

`custom:homedarts-training-card` macht aus der lokalen [Trainingssession](entities.de.md#trainingssession) ein Dashboard, das du nach jedem Training ansehen willst.

<picture>
  <source media="(prefers-color-scheme: light)" srcset="images/de/training-card-light.png">
  <img src="images/de/training-card.png" alt="Trainingskarte mit 3-Dart-Average, Trefferbild, Statistik, häufigsten Feldern, Bestleistungen und letzten Aufnahmen" width="760">
</picture>

- **3-Dart-Average**, Anzahl der Darts und Aufnahmen und der Beginn der Session.
- **Serie und Tagesziel:** die [Trainingsserie](entities.de.md#bestleistungen-serie-und-tagesziel) in Tagen und die Darts von heute mit einem Balken zum Tagesziel, der grün wird, sobald du es erreichst.
- **Wirst du besser?** Ob du beim Punkten, beim Treffen einer Zahl, bei Doubles und Checkouts besser wirst, alle vier auf der Skala des 3-Dart-Averages, und was du als Nächstes üben solltest: *Starten* beginnt das [Training](games.de.md#trainingspläne) dafür, mit einem zweiten Tipp, solange ein Spiel auf dem Board ist. [Was zählt](statistics.de.md#wirst-du-besser).
- **Trefferbild:**
    - Jedes Feld ist nach Trefferhäufigkeit eingefärbt, von einem dunklen Blauviolett (selten) über Türkis und Grün bis zu einem hellen Gelb (am häufigsten). Die Farben werden mit den Treffern heller, sodass sie auch für farbenblinde Spieler und in Grau lesbar sind, und die Legende unter der Scheibe zeigt die Anzahl an beiden Enden. `heatmap_palette: thermal` holt den früheren Regenbogen zurück.
    - Mit dem Mauszeiger oder einem Tipp auf ein Feld siehst du Anzahl und Anteil. Screenreader bekommen die Anzahlen aller getroffenen Felder als Liste, das häufigste zuerst.
    - Im Modus `numbers` werden Single, Double und Triple jeder Zahl zusammengefasst.
    - Im Modus `positions` zeigt es, wo die Darts gelandet sind, aus den Positionen, die das Board meldet: eine geglättete Dichte von Blauviolett (wenige Darts) bis Gelb (viele), dazu die neuesten 300 Darts als Punkte. Bei der Session erscheinen die Darts der aktuellen Aufnahme sofort als blaue Pins und gehen beim Ziehen in die gespeicherten Darts über. Unter der Scheibe steht die [Streuung](how-it-works.de.md#streuung) auf bis zu drei Zielfeldern, etwa *T20: Streuung 38 mm · 80 % innerhalb 61 mm · 6 mm links der Mitte*, mit *4 mm enger*, wenn die neueren Darts enger liegen.
    - Im Modus `aim` zeigt es, wo der Spieler mit seiner eigenen Streuung die meisten Punkte pro Dart macht, ab 30 Darts auf ein Triple: jeder Zielpunkt nach seinen Punkten pro Dart eingefärbt, ein Ring am besten Zielpunkt und unter der Scheibe der beste Zielpunkt im Vergleich zu Triple 20, Triple 19 und Bull, etwa *T19: Bester Zielpunkt · 18,3 Punkte pro Dart* und *T20: 17,3 Punkte pro Dart -1,0*. Mit weniger Darts sagt die Karte, wie viele fehlen. [Wohin zielen](statistics.de.md#wohin-zielen).
    - Die Umschalter über der Scheibe wählen den Modus und wessen Darts es zeigt: die der Session oder die eines benannten Spielers mit allen seinen Treffern und den Positionen seiner letzten 1000 Darts. Die häufigsten Felder folgen der Wahl. [Wie Positionen gespeichert werden](how-it-works.de.md#dart-positionen).
- **Statistik:** höchste Aufnahme, 100+, 140+ und 180er, Triple-Quote, Doubles, Bulls und Fehlwürfe. 180er leuchten golden. Die Zahlen für 100+, 140+ und 180er wachsen, wenn du die Darts ziehst und die Aufnahme damit abgeschlossen ist. *Details ›* unter den Kacheln öffnet die Details der Darts der Session. Screenreader lesen jede Kachel vor.
- **Häufigste Felder:** die fünf meistgetroffenen Felder mit Anzahl und Anteil: an den Darts der Session oder an den Treffern, die das Profil eines Spielers gezählt hat.
- **Bestleistungen:** jede [Bestleistung](entities.de.md#bestleistungen-serie-und-tagesziel), die einen Wert hat: höchste Aufnahme und höchster Checkout, die wenigsten Darts je Startwert, die beste MPR eines Cricket-Legs, der beste Session-Average, Around the Clock, das Doppeltraining, Bob's 27, der 121-Checkout, Catch 40, die JDC Challenge, das Singles-Training, 99 auf Triple 20 und die längste Trainingsserie. Der Abschnitt erscheint mit der ersten Bestleistung.
- **Letzte Aufnahmen:** ein Balkendiagramm deiner letzten Aufnahmen mit dem Average der Session als gestrichelter Linie.
    - Farben: grau unter 60, Akzentfarbe ab 60, grün ab 100, orange ab 140 und gold für 180.
    - Die Aufnahmen kommen aus dem Recorder und bleiben daher auch nach dem Neuladen der Seite erhalten, und jede Aufnahme erscheint, auch wenn im selben Moment der nächste Spieler an der Reihe ist wie im Übungsspiel.
    - Eine [zurückgenommene Aufnahme](entities.de.md#aufnahme-zurücknehmen-homedartsundo_visit) verschwindet aus dem Diagramm; korrigiert kommt sie als neue Aufnahme zurück. Die Aufnahmen des Bots fehlen, denn sie zählen für niemanden.
- **Vergangene Sessions:** Ende, Dauer, Darts, 3-Dart-Average und höchste Aufnahme deiner letzten fünf beendeten Sessions.
- **Session-Steuerung:**
    - *Session starten* und *Session beenden* schalten die [Trainingssession](entities.de.md#trainingssession) ein und aus. Das Beenden braucht einen zweiten Tipp zur Bestätigung.
    - *Neue Session* beendet die laufende Session und startet die nächste, ebenfalls nach einem zweiten Tipp.
    - Die Zeile neben den Tasten zeigt, ob eine Session läuft oder wann die letzte endete.
- **Trainingspläne:** Für Administratoren öffnet *Trainingspläne* im Kopf den Editor der eigenen [Trainingspläne](games.de.md#trainingspläne) des Boards: Namen, die Wochentage des Plans des Tages und Schritte aus Trainingsspielen mit ihren Grenzen. Er speichert sie in den Optionen des Boards, wo YAML sie weiterhin findet.

### Optionen

| Option | Werte | Standard | Beschreibung |
| --- | --- | --- | --- |
| `device_id` | Gerät | erstes Board | Das angezeigte Board |
| `title` | Text | *Training · Board-Name* | Kartentitel |
| `mode` | `beds`, `numbers`, `positions`, `aim` | `beds` | Trefferbild pro Feld, pro Zahl, der Dart-Positionen oder wohin zielen |
| `player` | Text | die Session | Ein Spielername: Das Trefferbild beginnt mit den Darts dieses Spielers. Der Editor listet die benannten Spieler und nimmt auch jeden anderen Namen |
| `board_style` | `muted`, `classic`, `flat` | `muted` | Die dezente Scheibe lässt das Trefferbild hervortreten |
| `heatmap_palette` | `accessible`, `thermal` | `accessible` | Die Farben des Trefferbilds und der meistgetroffenen Felder: `accessible`, heller mit den Treffern, oder `thermal`, der frühere Regenbogen |
| `history_size` | 5–60 | `20` | Aufnahmen im Diagramm; Zahlen stehen bis 30 Aufnahmen darüber |
| `show_form` | Wahrheitswert | `true` | Anzeigen, ob du besser wirst und was du als Nächstes üben solltest |
| `scoreboard_path` | Pfad | keiner | Die Ansicht mit deiner [Anzeigetafel](#anzeigetafel), die *Starten* mit dem Training öffnet; das automatische Dashboard nennt seine eigene |
| `show_heatmap` | Wahrheitswert | `true` | Trefferbild anzeigen |
| `show_heatmap_controls` | Wahrheitswert | `true` | Die Umschalter für den Modus und wessen Darts das Trefferbild zeigt anzeigen |
| `show_stats` | Wahrheitswert | `true` | Statistik anzeigen |
| `show_bests` | Wahrheitswert | `true` | Bestleistungen anzeigen |
| `show_top` | Wahrheitswert | `true` | Häufigste Felder anzeigen |
| `show_history` | Wahrheitswert | `true` | Letzte Aufnahmen anzeigen |
| `show_sessions` | Wahrheitswert | `true` | Vergangene Sessions anzeigen |
| `show_reset` | Wahrheitswert | `true` | Session-Steuerung anzeigen |
| `accent_color` | [Farbe](#farben) | Primärfarbe des Designs | Beschriftungen und Aufnahmen ab 60 |

Im Einzelnen:

- **`heatmap_palette`:** `accessible` ist für jedes Auge und in Grau lesbar; `thermal` geht von Blau bis Rot, bei gleicher Helligkeit.

```yaml
type: custom:homedarts-training-card
mode: numbers
history_size: 40
show_reset: false
```

Auf dem Handy stapelt die Trainingskarte ihre Abschnitte, vom Average bis zur Session-Steuerung:

<img src="images/de/training-card-mobile.png" alt="Die Trainingskarte auf dem Handy: der 3-Dart-Average mit der Serie und den Darts von heute, das Trefferbild, die Statistikkacheln, die häufigsten Felder, die Bestleistungen, die letzten Aufnahmen, die vergangenen Sessions und die Session-Steuerung" width="320">

Mit `mode: positions` und `player: Alex` zeigt das Trefferbild, wo die Darts von Alex gelandet sind, und unter der Scheibe die Streuung auf jedem Zielfeld:

<img src="images/de/training-positions.png" alt="Das Trefferbild im Modus Positionen mit den Darts von Alex: eine Dichte um das Triple 20, die Doubles 16 und 8 und das Bull, darunter die Streuung auf jedem Zielfeld" width="440">

Die Umschalter über der Scheibe wählen den Modus und wessen Darts das Trefferbild zeigt:

<img src="images/de/heatmap-modes.webp" alt="Animation: das Trefferbild wechselt von Feldern zu Zahlen und Positionen der Session, dann zu den Positionen und Feldern von Alex" width="400">

## Board-Status

`custom:homedarts-status-card` zeigt den Zustand des Boards und bündelt die Wartung an einem Ort.

<picture>
  <source media="(prefers-color-scheme: light)" srcset="images/de/status-card-light.png">
  <img src="images/de/status-card.png" alt="Board-Status mit Erkennungsschalter, Board-Manager-Version und Update, Verbindungen, CPU-Last, Kameras und Wartungstasten" width="760">
</picture>

- **Erkennung:** ein Schalter mit dem aktuellen Status, eingefärbt in der Statusfarbe. Boards ohne Erkennungsschalter starten und stoppen die Erkennung mit ihren Tasten; der Schalter folgt dann dem Board-Status.
- **Board Manager:** die installierte Version. Mit Board Manager 2 zeigt ein Hinweis ein verfügbares Update an, *Update auf 2.0.2 ›*; ein Tipp darauf öffnet die Details.
- **Verbindungen:** ein Chip für jede Verbindung des Boards, mit einem gefüllten grünen Punkt, solange sie steht. [Verbindungen](#verbindungen) sagt, was jeder zeigt.
- **Board-PC** (Board Manager 2): CPU- und Speicherlast, die Erkennungsbildrate und der Anteil der Darts, die das Board korrigiert hat, jeweils wenn du den Sensor aktiviert hast. Ein Wert mit Pfeil öffnet seinen Verlauf, ebenso die Systemzeile. Ohne Werte bleibt die Kachel verborgen.
- **Kameras:** eine Kachel pro Kamera mit Status, Bildrate (wenn der Bildraten-Sensor aktiv ist) und eigener Kalibrierung. Ihr Name mit Pfeil öffnet die Kamera. Eine gestörte Kamera wird rot. Der Tastaturfokus bleibt auf der Kalibrieren-Taste, während sie um Bestätigung bittet.
- **Wartung:** Alle kalibrieren, Erkennung zurücksetzen und Board Manager neu starten, jeweils mit zweitem Tipp zur Bestätigung.

Eine [Dartscheibe ohne Autodarts](without-autodarts.de.md) hat nichts davon; die Karte sagt es in einem Satz unter ihrem Status.

### Verbindungen

Die Kachel *Verbindungen* hat einen Chip für jede Verbindung. Ein Chip zeigt einen gefüllten grünen Punkt, solange seine Entität an ist, einen grauen Ring, solange sie aus ist, und einen grauen Strich, solange sie nicht verfügbar oder unbekannt ist, sodass sich sein Zustand auch ohne die Farbe lesen lässt, auch in Grau. Ein Tipp auf einen Chip öffnet seine Entität mit ihrem Verlauf, der zeigt, wann sich die Verbindung geändert hat. Hältst du den Zeiger über einen Chip, sagt sein Tooltip in einem Satz, was er misst. Ein Screenreader sagt die Beschriftung des Chips und seinen Zustand in den Worten, die Home Assistant für die Entität zeigt, etwa *Echtzeit: Getrennt* oder *Board-Cloud: Nicht verfügbar*, und dann den Satz des Tooltips.

| Chip | Entität | Gefüllter grüner Punkt | Grauer Ring |
| --- | --- | --- | --- |
| **Board Manager** | [*Lokale Verbindung*](entities.de.md#zustand-und-verbindungen) | Home Assistant erreicht den Board Manager in deinem Netzwerk und liest seinen Zustand. | Seine Lesevorgänge scheitern immer wieder, während auch keine Echtzeit-Ereignisse ankommen, etwa solange der Board-PC aus oder nicht im Netzwerk ist. |
| **Echtzeit** | [*Echtzeitverbindung*](entities.de.md#zustand-und-verbindungen) | Die Verbindung für Echtzeitereignisse zwischen Home Assistant und dem Board Manager steht. | Diese Verbindung ist getrennt. Home Assistant liest das Board dann weiter, alle 2 Sekunden, solange es antwortet. |
| **Board-Cloud** | [*Cloud-Verbindung*](entities.de.md#zustand-und-verbindungen), auf Board Manager 2 ein Binärsensor und auf Board Manager 1 ein [Schalter](entities.de.md#steuerung) | Der Board Manager meldet seine eigene Verbindung zu Autodarts als verbunden. | Das Board meldet einen anderen Zustand. Meldet es keinen oder erreicht Home Assistant das Board nicht, ist die Entität nicht verfügbar, und der Chip zeigt einen Strich. |

Im Einzelnen:

- **Board Manager:** Ein oder zwei verpasste Lesevorgänge, also wenige Sekunden, lassen ihn grün.

**Nur auf Board Manager 1 kann Home Assistant die Verbindung des Boards schalten.** Dort ist *Cloud-Verbindung* ein Schalter: Ausschalten bittet das Board, seine Verbindung zu Autodarts zu trennen, Einschalten, sich wieder zu verbinden. Auf Board Manager 2.0 und 2.1 ist sie ein Binärsensor, der nur zeigt, was das Board meldet.

**Der letzte Chip, *Board-Cloud*, ist die eigene Verbindung des Boards zu Autodarts,** so wie der Board Manager sie meldet. Seine Entität heißt weiter *Cloud-Verbindung*. HomeDarts nutzt diese Verbindung nicht: Es spricht mit dem Board Manager in deinem Netzwerk, und keine seiner lokalen Funktionen hängt an der Verbindung. Nur ein [Online-Match](online-matches.de.md) auf play.autodarts.io, und damit die Online-Brücke, braucht die Verbindung des Boards zu Autodarts. Der Chip sagt nichts darüber, ob du bei Autodarts angemeldet bist. Ob das Board seine Verbindung nach dem Abmelden behält und ob es ohne sie arbeitet, entscheidet die Autodarts-Software auf dem Board-PC, etwa Autodarts Desktop, nicht HomeDarts. Ein Spieler hat beobachtet, dass Autodarts Desktop 2.0.2 unter Linux nach jedem Start wartet, bis es den Autodarts-Server einmal erreicht hat ([Von Autodarts 1.x auf 2.x](troubleshooting.de.md#von-autodarts-1x-auf-2x)). [Was verlässt mein Netzwerk?](faq.de.md#was-verlässt-mein-netzwerk) listet, was HomeDarts selbst sendet.

Verwechsle die Entität *Cloud-Verbindung*, die eigene Verbindung des Boards, nicht mit der [Cloud-Verknüpfung](online-matches.de.md#die-cloud-verknüpfung), die HomeDarts nicht hat: HomeDarts selbst hat keine Verbindung zur Autodarts-Cloud.

### Optionen

| Option | Werte | Standard | Beschreibung |
| --- | --- | --- | --- |
| `device_id` | Gerät | erstes Board | Das angezeigte Board |
| `title` | Text | Board-Name | Kartentitel |
| `show_connection` | Wahrheitswert | `true` | Verbindungen anzeigen |
| `show_system` | Wahrheitswert | `true` | Board-PC anzeigen |
| `show_cameras` | Wahrheitswert | `true` | Kameras anzeigen |
| `show_controls` | Wahrheitswert | `true` | Wartungstasten anzeigen |
| `accent_color` | [Farbe](#farben) | Primärfarbe des Designs | Beschriftungen und Erkennungsschalter |

```yaml
type: custom:homedarts-status-card
show_system: false
```

## Anzeigetafel

`custom:homedarts-scoreboard-card` ist für ein Tablet oder einen Fernseher neben dem Board gemacht: groß genug, um sie vom Abwurf aus zu lesen, und sie zeigt immer, was gerade gespielt wird.

<img src="images/de/scoreboard.webp" alt="Animation: die Anzeigetafel in einem 501-Match. Nach jeder Aufnahme wechselt der Wurf zwischen Alex und Sam, und Alex checkt 141 mit T20 T19 D12 zum Matchgewinn" width="760">

- **Trainingspläne:** Ohne Spiel auf dem Board ist der [Plan des Tages](games.de.md#trainingspläne) nur einen Tipp entfernt, oder zuerst das Training für deine schwächste Fähigkeit, sobald sie bekannt ist. Während eines Plans nennt die Kopfzeile den Schritt, etwa *Schritt 2 von 4: Bob's 27*, mit *Überspringen* und *Stoppen*, und danach zeigt die Anzeigetafel, [was der Plan gebracht hat](games.de.md#trainingspläne): jeden Schritt mit seiner Zahl, deinem Bestwert davor und jedem neuen Bestwert. Die Live-Karte zeigt denselben Schritt und dieselben Tasten.
- **X01:** eine Kachel pro Spieler mit Restpunkten, Legs, Sätzen und Average. Der Spieler am Board ist hervorgehoben und bekommt den Checkout-Weg, das Überwerfen oder das Game shot; wo kein Checkout möglich ist, den [Stellwurf](entities.de.md#stellwürfe) mit dem Rest, den er stellt, etwa *T20 T20 S17 Rest 32*. Spieler mit eigenen [Startpunkten](entities.de.md#teams-und-startpunkte) zeigen sie neben dem Namen, der [Bot](entities.de.md#bot) seine Stärke.
- **Teams:** im Team-Match zwei Team-Kacheln wie *Alex & Kim* gegen *Sam & Lea*, mit dem gemeinsamen Rest, dem Average jedes Partners und dem Partner am Board in Fettschrift. Das Banner nennt das Siegerteam.
- **Cricket:** eine große Kreidetafel mit den Marks aller Spieler, den Punkten und den Marks pro Runde; die nächste offene Zahl steht in der Ecke oben links, über den Zahlen, und in einem Match rahmt die Spalte des Spielers am Board grün, wo ein Dart punktet, und gelb, was er schließen sollte. Tactics füllt sie von 20 bis 10 in kleinerer Schrift, Wild Mouse ergänzt Zeilen für Doubles, Triples und 3 in a Bed, Cut-Throat Cricket erinnert daran, dass die wenigsten Punkte gewinnen, Random Cricket zeigt die Zahlen, die das Leg gezogen hat, Hidden Cricket ein Fragezeichen für jede Zahl, die noch kein Dart gefunden hat, und ein Team-Match hat eine Spalte pro Team.
- **Partyspiele:** Runde und Ziel, die Punkte aller Spieler oder bei Killer ihre Zahl und Leben als rote Herzen. Golf und Baseball ergänzen eine Scorekarte aller Löcher oder Innings mit der Summe; nach einem Gleichstand erscheinen die Zusatzrunden als Stechen, und wer nicht mehr dabei ist, wird abgeblendet. Hat ein Leg Killer, Round the World oder Gotcha eine [letzte Runde](games.de.md#die-letzte-runde), zählt eine große Zeile die letzten drei herunter.
- **Ausbullen:** das Feld jedes Darts und sein Abstand zur Mitte, wenn das Board ihn gemessen hat. Sobald zwei Darts stecken, ist der führende markiert. Ein Gleichstand zeigt das Banner *Gleichstand – noch einmal werfen*. Jeder Spieler hat einen Dart, wie die Kachel des Spielers am Board sagt: Ein weiterer ist grau und zählt für niemanden, und die Kachel sagt *Der erste Dart zählt*. Die große Zahl oben ist der Abstand des Darts, der zählt, keine Punktzahl; wo ihn niemand gemessen hat, steht dort sein Feld.
- **Trainingsspiele:** das Ziel in großer Schrift mit Fortschritt, Darts und Trefferquote (Bob's 27: Punkte und Runde; Checkout-Training und 121-Checkout: Rest, Weg, oder wo die übrigen Darts ihn nicht beenden können, der Stellwurf mit dem Rest, den er lässt, Checkout-Quote und das beste erreichte Ziel; Catch 40: Rest, Aufnahme und Punkte; JDC Challenge: Teil und Punkte; Singles-Training: Runde und Punkte; 99 auf Triple 20: Runde, Punkte und Average).
- **Zwischen den Spielen:** der Titel (der Board-Name, wenn du keinen `title` setzt) und die Punkte der aktuellen Aufnahme zusammen mit Darts, 3-Dart-Average, höchster Aufnahme und 180ern der Trainingssession, der Trainingsserie und den Darts von heute zum Tagesziel.
- **Sieger:** Ein Banner nennt den Matchgewinner mit dem Ergebnis, etwa *Alex gewinnt das Match 3 : 2!*, bis zum nächsten Dart. Das Ergebnis zählt Legs, in einem Match mit Sätzen die Sätze; ein Match über ein Leg hat keins.
- **Match-Zusammenfassung:** Endet ein X01- oder Cricket-Match, tritt die [Match-Zusammenfassung](#match-zusammenfassung) an die Stelle der Spieler.
- **Turniere:** die Runde des Matches und zwischen den Matches Tabelle oder Turnierbaum; siehe [Turniere](#turniere).
- **Bilder:** Spieler, die [mit einer Person verknüpft](entities.de.md#spieler-mit-einer-person-verknüpfen-homedartslink_player) sind, zeigen das Bild der Person neben ihrem Namen, und Spieler mit [einem Foto](scoreboard.de.md#ein-foto-eines-spielers) dieses.
- **Aufnahme:** Unten stehen die drei Darts der aktuellen Aufnahme und daneben, was die Aufnahme im Spiel wert ist: Punkte in X01, *6 Marks* bei Cricket, *1 Schlag* bei Golf, *2 Runs* bei Baseball, *1 Leben* bei Killer. [Was die Aufnahme in jedem Spiel sagt](#was-die-aufnahme-wert-ist). Solange das Board leer ist, und zwischen den Spielen, wo die große Zahl die Aufnahme ist, zeigt diese Kachel stattdessen die letzte Aufnahme, die zwei Tipps zurücknehmen. Ein Tipp auf einen Dart korrigiert ihn; siehe [Darts korrigieren und eingeben](#darts-korrigieren-und-eingeben). Während eines Spiels ändert nichts auf der Karte seine Höhe: Die Zeilen für Weg, Hinweis und Details behalten ihren Platz auch leer, und eine schmale Kachel hält von Anfang an zwei Zeilen für einen langen Weg frei.
- **Caller:** Mit `caller: true`, wie es ein Dashboard, das du anlegst, von Anfang an hat, sagt der Bildschirm am Board das Spiel selbst an, in der Sprache von Home Assistant: Deutsch, Englisch, Niederländisch, Französisch oder Spanisch (andere Sprachen hören Englisch). Er sagt nur an, was zählt:
    - X01: die Punkte, die eine Aufnahme gebracht hat, „Überworfen“ nach dem Überwerfen, „Keine Punkte“ für eine Aufnahme vor dem öffnenden Double, „du brauchst 81“, sobald sich der Rest beenden lässt (bis 170 mit Double-Out, 180 ohne), „stell dir die 32“, wenn nur ein [Stellwurf](entities.de.md#stellwürfe) möglich ist, das Game shot von Leg und Match und den Jubel eines Publikums nach einer 180, die gezählt hat. Der Bot wird mit seinem Vornamen angesagt, etwa „Nora“.
    - Jedes Match: wer beginnt, das wievielte Leg gewonnen ist und zwischen zwei Spielern, wie es in Legs steht.
    - Cricket-Spiele: die Marks einer Aufnahme, etwa „5 Marks“. Shanghai, Halve-It und Bermuda: die Punkte auf dem Ziel; Count-Up und Round the World: die Punkte der Aufnahme; Gotcha: die Punkte der Aufnahme oder „Überworfen“ für eine Aufnahme, die zu weit ging; Baseball: die Runs, etwa „3 Runs“. Killer, Golf, wo der letzte Dart zählt, und die Trainingsspiele bekommen keine Punkteansagen.
    - Checkout-Training, 121-Checkout und Catch 40: was der nächste Versuch oder die nächste Aufnahme braucht, etwa „Du brauchst 121“.
    - Darts nach dem Überwerfen oder dem Game shot werden nicht angesagt.

    Er nutzt die Sprachausgabe des Browsers, in Home Assistant muss nichts eingerichtet werden. Browser spielen Ton erst nach einem Tipp: Tippe auf der Anzeigetafel einmal auf *Menü → Caller*, um ihn einzuschalten, und noch einmal zum Stummschalten. Der Bildschirm merkt es sich: Nach dem Neuladen kommt der Ton von selbst wieder oder mit dem ersten Tipp auf die Anzeigetafel. Die Taste behält ihren Namen; ihr gedrückter Zustand und das Lautsprechersymbol zeigen, ob der Caller an ist.

    Eine Aufnahme in X01 zählt ab dem Rest, mit dem sie laut der Integration begann, sodass ein Moment, den der Bildschirm verpasst hat, etwa ein Herausziehen, während ein Tablet aufwachte, nie zwei Aufnahmen zusammenzählt. Eine Anzeigetafel, die weg war, auf einer anderen Ansicht oder ohne ihre Verbindung zu Home Assistant, sagt nichts an und feiert nichts, was in der Zwischenzeit geschah: Sie folgt dem Spiel wieder ab den Zuständen, die sie bei ihrer Rückkehr vorfindet. Zwei Anzeigetafeln desselben Boards in einer Ansicht sagen jede Ansage einmal an.

<img src="images/de/bot-match.webp" alt="Animation: ein 301-Match gegen den Bot auf der Anzeigetafel. Alex wirft und zieht die Darts, die drei Darts des Bots landen nacheinander, und Alex ist wieder am Board" width="760">

<img src="images/de/scoreboard-bot.png" alt="Anzeigetafel eines 301-Matches gegen den Bot: Alex spielt mit 169 Startpunkten und hat noch 169, und statt eines Checkouts zeigt die Karte T20 T20 S17 Rest 32; die Kachel des Bots heißt Nora (Bot) Stärke 80" width="760">

<img src="images/de/killer.webp" alt="Animation: Killer für Alex, Sam und Kim auf der Anzeigetafel. Alle werfen für eine Zahl, Alex wird Killer und nimmt Sam die Leben, Kim wird ebenfalls Killer, und Alex nimmt das letzte Leben zum Sieg" width="760">

<img src="images/de/scoreboard-cricket.png" alt="Anzeigetafel bei Cricket zwischen Alex und Sam: die Kreidetafel mit Marks, Punkten und Marks pro Runde, T19 als nächstes Ziel" width="760">

<img src="images/de/golf.webp" alt="Animation: Golf für Alex und Sam auf der Anzeigetafel. Nach jeder Aufnahme füllt sich die Scorekarte: Alex spielt 2, 3 und 1, Sam 4, 5 und 5, und das vierte Loch läuft" width="760">

<img src="images/de/scoreboard-teams.png" alt="Anzeigetafel eines 501-Team-Matches: Alex und Kim mit Rest 45 gegen Sam und Lea mit Rest 216, Sam am Board fett mit seinem Average" width="760">

Das [automatische Dashboard](#automatisches-dashboard) hat eine Ansicht *Anzeigetafel*, die die Karte über den ganzen Bildschirm zeigt. Mit `full_height` ist die Anzeigetafel genau einen Bildschirm hoch: Jede Kachel und jede Tabelle füllt den Platz, den Banner, Aufnahme und Tastenfeld lassen, mit Rest, Name, Checkout-Weg und Average in einer Schrift für die Abwurflinie, sodass nichts gescrollt werden muss, vom 800 × 480-Display bis zum Fernseher. Ein Tablet im Hochformat zeigt zwei Spieler übereinander, drei oder vier zu zweit nebeneinander. Auf dem Handy lässt die bildschirmfüllende Anzeigetafel Platz für die Adresszeile des Browsers. Die Vollbild-Taste oben rechts zeigt die Anzeigetafel allein auf dem Bildschirm, ohne die Leisten des Browsers und ohne Kopfzeile und Seitenleiste von Home Assistant, und lässt den Bildschirm so lange an; siehe [Vollbild](scoreboard.de.md#vollbild). Die Anleitung [Anzeigetafel am Board](scoreboard.de.md) zeigt Schritt für Schritt, wie du ein Tablet oder einen Fernseher, den Caller und den Ruhemodus einrichtest.

### Spielauswahl

Wähle das nächste Spiel direkt am Board, ohne Handy: Tippe zwischen den Spielen auf **Neues Spiel** unter den Punkten, während eines Spiels oben rechts. Nach einem Match startet **Revanche** neben dem Ergebnis es mit einem Tippen noch einmal, und der nächste Spieler beginnt. Einige Sekunden nach dem Ende eines Trainings- oder Partyspiels, oder nach der [Match-Zusammenfassung](#match-zusammenfassung), öffnet sich die Auswahl auch von selbst, mit der letzten Wahl; wirft stattdessen jemand einen Dart, schließt sie sich wieder, außer es zählen [nur Spiele in HomeDarts](entities.de.md#was-zählt), wo kein Dart eins startet. `lobby_after` legt fest, nach wie vielen Sekunden, und mit `0` bleibt stattdessen das Ergebnis stehen.

<img src="images/de/lobby.webp" alt="Animation: Auf dem Tablet öffnet Neues Spiel die Auswahl, Cricket wird gewählt, Sam kommt zu Alex, die Legs zum Satzgewinn steigen auf drei und das Spiel startet auf der Anzeigetafel" width="760">

- **Gerade am Board:** Während ein Spiel oder ein Turnier läuft, steht oben in der Auswahl, was gespielt wird, und was damit noch geschehen kann:
    - **Spieler rausnehmen** ist für jemanden, der nicht mehr mitspielt, mit einem zweiten Tipp: In einem [Match mit drei oder mehr Spielern](games.de.md#ein-spieler-geht) spielen die anderen von ihrem Stand aus weiter, in einem Turnier gehen die noch offenen Matches an die Gegner.
    - **Ein Spieler kommt später** holt jemanden in das Turnier, **Ein Spieler kommt zurück** jemanden, der ein Turnier aus Versehen verlassen hat. [Die Regeln](games.de.md#ein-spieler-kommt-später-oder-zurück).
    - **Spiel beenden** oder **Turnier beenden** beendet es, mit einem zweiten Tipp.
- **Spiel:** jedes Spiel von *Übungsspiel*, gruppiert in X01, Cricket, Partyspiele und Trainingsspiele. `lobby_games` schränkt die Auswahl ein.
- **Spieler:** bis zu vier, bei einem Partyspiel bis zu acht, in Wurfreihenfolge.
    - **Auswählen:** Tippe auf einen Namen, um den Spieler hinzuzufügen, auf ▲ und ▼, die auf einem schmalen Telefon hinter ⇅ warten, um ihn zu verschieben, und auf ✕, um ihn zu entfernen. Die Namen kommen aus den Spielerprofilen und den Namensfeldern der Spieler; Spieler, die [mit einer Person verknüpft](entities.de.md#spieler-mit-einer-person-verknüpfen-homedartslink_player) sind, die zu Hause ist, stehen vorn, mit ihrem Bild und ⌂.
    - **Ein neuer Name oder ein Gast:** Tippe einen neuen Namen ein oder füge einen Gast ohne Namen hinzu; ein getippter Name kommt so hinein, wie die Integration ihn behält, ohne geschweifte Klammern, Prozentzeichen und Rauten (*Tom #2* spielt als *Tom 2*), und nur einmal, gleich in welcher Groß- und Kleinschreibung (*WEISS* ist *Weiß*). Ein Name, der schon in der Liste steht, bleibt im Feld, mit dem Grund über der Starttaste. Ist niemand gewählt, wirft ein Spieler ohne Namen.
    - **Ein eigener Dart:** Ein Tipp auf den kleinen Dart neben einem Namen oder einem Gast [zieht ihn an](tricks.de.md#dein-eigener-dart).
    - **Ein Spitzname:** Er steht unter dem Namen. Ein Tipp öffnet ihn, für einen eigenen, und der Würfel daneben [würfelt einen anderen](tricks.de.md#spitznamen). Im selben Dialog stehen darüber [ein Foto](scoreboard.de.md#ein-foto-eines-spielers) und darunter eine [eigene Stimme](scoreboard.de.md#eine-stimme-für-jeden-spieler) und ein [Geburtstag](scoreboard.de.md#ein-geburtstag) mit dem Schalter *Heute feiern*.
    - **Der Bot:** Bei X01, den Cricket- und den Partyspielen setzt *+ Bot* den [Bot](entities.de.md#bot) nach den Spielern dazu, und ✕ schickt ihn nach Hause. Unter den Spielern wählst du, wer er ist: einer, der [sich dir anpasst](games.de.md#gegen-den-bot-spielen), mit seiner Laune, oder ein Spieler von *Zum allerersten Mal* bis *Profi*. *Average selbst einstellen* öffnet seine Stärke als Zahl, mit − und + in Zehnerschritten, unter 20 in Fünferschritten. Mit dem Bot spielen bis zu drei Spieler, bei einem Partyspiel bis zu sieben; besetzt ihr jeden Platz, setzt er das Spiel aus, eine Zeile sagt es, und beim nächsten ist er wieder dabei. Der Bot des letzten Spiels steht wieder da, wenn sich die Spielauswahl öffnet, auch für ein Partyspiel: ✕ spielt ohne ihn.
    - **Je nach Spiel:** Killer braucht zwei Spieler; Trainingsspiele nehmen nur den ersten Spieler.
    - **Wer mit wem spielt:** *Mischen* lost die Reihenfolge aus und sagt, wer beginnt. Zu viert bei X01 oder einem Cricket-Spiel, der Bot eingeschlossen, spielen mit *Zwei Teams* 1 und 3 gegen 2 und 4, und die Auswahl sagt, wer gegen wen spielt und was beide Teams im Schnitt werfen. *Partner wechseln* und *Ausgeglichene Teams* [ändern die Teams](games.de.md#teams).
- **Format:** Legs zum Satzgewinn und Sätze zum Sieg, für ein Match mehrerer Spieler, mit einem Satz, der sagt, was sie bedeuten. Bei einem Turnier sagt ein Satz, wie das gewählte Format gespielt wird und wie viele Matches es mit diesen Spielern hat.
- **Die Regel des Spiels:** Unter dem gewählten Spiel steht, was am meisten von ihm abhängt, so, wie es das letzte Spiel hatte: der Out-Modus von X01 und Gotcha, *Straight*, *Double* oder *Master*, das Ziel von Gotcha, die Löcher von Golf, die Runden von Count-Up, die Reihenfolge von Round the World, das Halbieren von Bermuda und Three in a Bed von Wild Mouse.
- **Optionen:** Eine Zeile sagt, welche der übrigen Regeln nicht wie üblich sind, und ein Tipp öffnet sie: bei X01 der In-Modus, der Bull-Modus *25/50* oder *50/50* und *Maximale Runden* in Stufen bis 50, *Mit letzter Runde* für Killer, Round the World und Gotcha ohne den Bot, damit sie [rechtzeitig enden](games.de.md#die-letzte-runde), und für ein Match das Ausbullen, mit Ausbullen nach Abstand, wo das Board es anbietet. Ein Turnier beginnt und endet nur mit Straight oder Double. Bei X01 zeigt *Unterschiedliche Startpunkte* − und + bei jedem Spieler, die eigene [Startpunkte](games.de.md#startpunkte-handicap) in Schritten von 100 einstellen, von 101 bis 1001, und *Fairer Start* rechnet die [Startpunkte](games.de.md#fairer-start) aus den Averages aus.
- **Was das heißt:** Unter jeder Regel sagt ein halber Satz, was der gewählte Wert bedeutet, für jemanden, der noch nie Darts gespielt hat.
- **Start:** startet das Spiel mit [`homedarts.start_game`](entities.de.md#übungsspiel-starten-homedartsstart_game), und die Anzeigetafel zeigt es, sobald die Integration es gestartet hat. Lehnt die Integration den Start ab, bleibt die Auswahl mit ihren Spielern offen und zeigt über der Taste, warum. Ist die Erkennung gestoppt, schaltet der Start sie ein, sobald das Spiel läuft, denn ohne sie zählt kein Dart; die Auswahl sagt es vorher über der Taste, ebenso, wenn das Board einen Fehler meldet. Die Starttaste bleibt am unteren Bildschirmrand, während die Seite scrollt. Auf einem Telefon, wo die Spieler unter allen Spielen stehen, sagt sie, wer spielt, und ein Tipp auf die Namen führt dorthin. Läuft noch ein Spiel, sagt sie, dass der Start es beendet.

In der Vorschau des Karteneditors öffnet sich die Auswahl nie.

<img src="images/de/lobby-bot.png" alt="Die Spielauswahl mit 501: Alex und der Bot, und darunter, wer der Bot ist: einer, der sich anpasst, gewählt und mit seinen drei Launen, und die Spieler von Zum allerersten Mal bis Profi, jeder mit einem Bild und einer Zeile" width="760">

<img src="images/de/scoreboard-lobby.png" alt="Die Spielauswahl auf einem Tablet im Querformat: die Spiele nach Gruppen mit 501 gewählt, Alex und Sam mit ihren Bildern, Sam ab 301 Startpunkten, drei Legs zum Satzgewinn, Double-Out und die Starttaste" width="760">

### Was die Aufnahme wert ist

Die Felder von drei Darts sagen in vielen Spielen wenig: T18, S18 und Bull sind auf dem Board 122 Punkte, bei Cricket aber sechs Marks und bei Golf ein verfehltes Loch. Deshalb sagt die Kachel *Aufnahme* neben den Darts, was die Aufnahme im Spiel wert ist, *Zuletzt* dasselbe von der Aufnahme davor, und unter jedem Dart steht, was er zählt.

| Spiel | Was dort steht |
| --- | --- |
| X01, Count-Up, Gotcha | Die Punkte, die zählen: 0 nach einem Bust und in X01 vor dem Double, das ein Leg mit Double In eröffnet |
| Alle sechs [Cricket-Spiele](games.de.md#cricket-spiele) | Die Marks, die eine Zahl schließen oder punkten, etwa *6 Marks*; drei Darts auf Zahlen, die niemand mehr braucht, sind 0 |
| Golf | Die Schläge des letzten Darts, etwa *1 Schlag* |
| Baseball | Die Runs, etwa *2 Runs* |
| Killer | Zuerst die Zahl, die du geholt hast, dann *Killer* für den Dart, der dich dazu macht, und ab da die Leben, die du geholt hast, etwa *1 Leben*. Mit einem Minus, *−1 Leben*, war es dein eigenes |
| Shanghai, Halve-It, Bermuda | Die Punkte auf dem Ziel, und was eine Aufnahme ohne Treffer kostet, etwa −20 |
| Round the World, Around the Clock, Doppeltraining | Die getroffenen Ziele, etwa *2 Treffer* |
| Bob's 27, Singles-Training, JDC Challenge, 99 auf Triple 20 | Die Punkte des Trainingsspiels; bei Bob's 27 kostet eine Aufnahme ohne Treffer das Double |
| Checkout-Training, 121-Checkout, Catch 40 | Was vom Rest abgeht |

Wo eine Kachel zu schmal für die Wörter ist, steht die Zahl allein, und bei Cricket das Zeichen einer Kreidetafel: /, X oder Ⓧ. Ein Screenreader sagt die Wörter trotzdem.

### Darts korrigieren und eingeben

Die Darts der Aufnahme unten sind Tasten, solange `corrections` an ist, und das ist es standardmäßig.

<img src="images/de/correct-dart.webp" alt="Animation: Die Anzeigetafel zeigt T20, S20 und T20 für 140; ein Tipp auf den zweiten Dart öffnet das Tastenfeld, ein Tipp auf T und auf 20 korrigiert ihn, und die Aufnahme zeigt 180" width="760">

- **Dart korrigieren:** Tippe auf einen Dart, den das Board falsch erkannt hat. Ein Tastenfeld öffnet sich mit S, D und T, den Zahlen 1 bis 20, 25, Bull und Fehlwurf; S, D oder T steht auf dem Feld des Darts. Tippe den Multiplikator und dann die Zahl, oder 25, Bull oder Fehlwurf, und [`homedarts.correct_dart`](entities.de.md#dart-korrigieren-homedartscorrect_dart) legt den Dart dorthin. Restpunkte und Aufnahme folgen sofort. Ein zweiter Tipp auf den Dart oder *Abbrechen* schließt das Tastenfeld. Die Darts des Bots lassen sich nicht korrigieren.
- **Dart löschen:** *Dart löschen* unten im Tastenfeld nimmt einen weg, der nicht zählt, etwa weil jemand geworfen hat, der nicht dran war, mit [`homedarts.remove_dart`](entities.de.md#dart-löschen-homedartsremove_dart). Eine blasse Kachel mit einem gebogenen Pfeil hält seinen Platz frei, und ein Tipp darauf holt den Dart zurück, bis die Aufnahme endet oder ein anderer Dart landet. Sind die Darts gezogen, sagt eine Zeile über den Punkten, wie viele Darts noch fehlen und wem, mit der Taste für den nächsten Spieler daneben; auf der Live-Karte steht sie unter den Darts. Eine Aufnahme, die als Punktzahl eingegeben wurde, hat keine Darts zum Löschen.
- **Wo der Dart steckt:** *Tasten | Scheibe* oben im Tastenfeld wechselt von den Tasten zur Scheibe. Tippe die Stelle an, an der der Dart steckt: Das Feld ergibt sich daraus, und der Dart wird dort in den [Dart-Positionen](how-it-works.de.md#dart-positionen) gespeichert. Der gestrichelte Ring zeigt, wo das Board den Dart gesehen hat. Ein mit den Tasten korrigierter Dart hat keine Position, weil das Board auch die Stelle falsch gesehen hat. Die Scheibe bleibt die Ansicht des Tastenfelds, bis du *Tasten* wählst, und das Tastenfeld für die Eingabe nutzt sie auch.

    <img src="images/de/correct-dart-board.webp" alt="Animation: Das Board hat den zweiten Dart als T20 erkannt, 180 Punkte; ein Tipp darauf öffnet das Tastenfeld, Scheibe zeigt die Scheibe mit einem gestrichelten Ring, wo das Board den Dart gesehen hat, und ein Tipp auf das Single 20 darüber korrigiert die Aufnahme auf 140" width="760">

- **Kleine Bildschirme:** Auf einer Karte schmaler als 600 Pixel oder einem Bildschirm niedriger als das, etwa auf dem Handy hochkant oder quer, öffnet sich die Scheibe einer Korrektur zweieinhalbfach vergrößert um die Stelle, an der das Board den Dart gesehen hat; ein Dart ohne Position und das Tastenfeld öffnen die ganze Scheibe.
    - Eine runde Lupen-Taste wechselt auf jedem Bildschirm zwischen beidem, auf dem Handy aus der Ecke der Scheibe wie bei einer Karte: Mit ihrem Plus vergrößert sie um den Dart, der korrigiert wird, sonst um den letzten Dart mit Position, mit ihrem Minus zeigt sie die ganze Scheibe.
    - Ein Finger auf der Scheibe zeigt eine Lupe über ihm, nahe dem oberen Rand neben ihm, mit der Stelle unter dem Finger vergrößert und einem Kreuz darauf; der Dart landet dort, wo der Finger loslässt.
    - Zwei Finger zoomen bis zum Fünffachen und verschieben die Scheibe, ohne einen Dart zu setzen. Lupe und Finger funktionieren auf jedem Touchscreen, auch einem großen Monitor; eine Maus klickt wie bisher.

    <img src="images/de/correct-dart-loupe.webp" alt="Animation auf einem Handy: Das Board hat den zweiten Dart als T20 erkannt, 180 Punkte; ein Tipp darauf und auf Scheibe öffnet die Scheibe vergrößert um den gestrichelten Ring, wo das Board ihn gesehen hat; ein Finger schiebt vom Ring nach oben, die Lupe darüber zeigt das Single 20 unter einem Kreuz, und wo der Finger loslässt, wird die Aufnahme zu 140" width="360">

- **Tastenfeld:** Mit `keypad: true` erscheint ein Tastenfeld, solange *Übungsspiel manuelle Eingabe* an ist, für Darts, die das Board übersehen hat, oder einen Spieler ohne Kameras; an einer [Dartscheibe ohne Autodarts](without-autodarts.de.md) erscheint es, außer die Karte setzt `keypad: false`, etwa auf einem Fernseher ohne Touch, und an einer [über Bluetooth](bluetooth.de.md), die ihre Darts selbst einträgt, ist es zuerst ausgeblendet, außer die Karte setzt `keypad: true`.
    - An einer Dartscheibe ohne Autodarts blendet **Tastenfeld** oben in der Karte das Tastenfeld aus und wieder ein; jeder Browser behält seine Wahl für das Board, sodass das Tablet am Board und ein Handy jeweils ihre eigene behalten. An einem Board mit Autodarts schaltet es *Übungsspiel manuelle Eingabe*.
    - Jeder Tipp auf ein Feld gibt mit [`homedarts.throw_dart`](entities.de.md#dart-eingeben-homedartsthrow_dart) einen Dart ein, und der nächste Dart beginnt wieder bei S. Nach drei Darts, oder wenn die Aufnahme vorher vorbei ist, etwa mit *Game shot!*, werden die Tasten und die Scheibe grau, und die Taste, die die Aufnahme beendet, hebt sich hervor.
    - *Weiter mit Sam*, mit Namen und Bild des nächsten Spielers, beendet die Aufnahme ohne Entnahme. Ist die Aufnahme vorbei, nach drei Darts, einem Bust oder dem Dart, der das Leg gewinnt, reicht ein Tipp, vorher braucht die Taste einen zweiten. Bei Golf zählt der letzte Dart, deshalb behält dort ein Tipp auch einen frühen Dart. Steht noch nicht fest, wer dran ist, heißt sie *Nächster Spieler*. Spielst du allein, heißt die Taste *Nächste Aufnahme*, und nach dem Dart, der ein Leg gewinnt, *Weiter*. Nach dem Ende des Matches verschwindet sie.
    - Solange der Bot am Board ist, wartet das Tastenfeld. Hat der Bot gewonnen, ist es wieder frei, um die letzte Aufnahme zurückzunehmen oder das nächste Match zu beginnen.
- **Punkte:** In X01 hat *Tasten | Scheibe | Punkte* eine dritte Ansicht, die Punkte einer Aufnahme: die Ziffern in so vielen Reihen wie die Zahlen der Tasten, die getippten Punkte und ihr Rest im Kopf, und **OK**, das [`homedarts.enter_visit`](entities.de.md#aufnahmepunkte-eingeben-homedartsenter_visit) schickt.
    - Punkte, die keine Aufnahme vom Rest des Spielers aus ergibt, etwa 179, oder 180 vor dem Eröffnungs-Double mit Double-In, sagen das, und **OK** wartet auf andere.
    - **Fragen:** Ein Checkout fragt nach seinen Darts, wo er weniger als drei brauchen könnte, und nach den Darts aufs Double, wo sie sich unterscheiden können; eine Aufnahme, die ein Double in Reichweite lässt, fragt nach den Darts darauf. Die Antworten behalten die Reihen der Ziffern, sodass das Tastenfeld seine Höhe behält, und *Abbrechen* geht zurück zu den Punkten.
    - **Mit einer Tastatur:** Auch eine Tastatur tippt die Punkte: Öffnet sich die Ansicht der Punkte, nimmt das Tastenfeld den Fokus; Ziffern tippen die Punkte, die Rücktaste nimmt eine Ziffer zurück, und Enter schickt sie, auch während eine Ziffer des Tastenfelds den Fokus hat. Bei einer Frage beantworten die Ziffern ihrer Antworten sie, und Escape oder die Rücktaste gehen zurück zu den Punkten. Das Tastenfeld behält den Fokus, nachdem eine Aufnahme eingegangen ist, sodass du die nächste gleich tippen kannst, und während der Bot wirft, warten die Tasten wie das Tastenfeld.
    - Auf einem schmalen Tastenfeld, etwa auf einem Handy mit 360 Pixeln, zeigen die drei Ansichten Symbole, die Punkte eines Tastenfelds, die Ringe der Scheibe und eine Summe, damit sie in der Zeile von S, D und T bleiben; ihre Namen bleiben ihre Beschriftung für Screenreader.
- **Auf einem kleinen Handy,** hochkant oder quer, zeigen *Tastenfeld* und *Neues Spiel* nur ihre Symbole, solange die Tasten offen sind, damit die Spielstände ihren Platz behalten. Quer teilen sich Titel und Tasten eine Zeile, wo der Bildschirm hoch genug dafür ist, und das Tastenfeld nutzt die Höhe darunter. Passen sie trotzdem nicht alle hin, etwa bei einer Runde zu acht, kommt der Spieler am Board mit seiner Aufnahme ins Bild, und ein Finger scrollt zu den anderen.
- **Zurücknehmen:** Die Kachel *Zuletzt* neben den Darts zeigt die letzte Aufnahme mit einem gebogenen Pfeil, solange [`homedarts.undo_visit`](entities.de.md#aufnahme-zurücknehmen-homedartsundo_visit) sie zurücknehmen kann, für eine falsche Erkennung, die erst nach dem Ziehen der Darts auffällt, oder einen Vertipper auf dem Tastenfeld. Ein Tipp färbt sie rot und fragt *Zurück?*, ein zweiter Tipp nimmt die Aufnahme zurück; sie kommt zurück, um ihre Darts zu korrigieren, und *Nächster Spieler* des Tastenfelds oder [`homedarts.next_player`](entities.de.md#weitergeben-homedartsnext_player) beendet sie wieder. Die Kachel einer solchen Aufnahme behält den Pfeil, für die Aufnahme davor. Auch mit dem Tastenfeld ist die Kachel das Zurücknehmen, sodass das Tastenfeld nach jeder Aufnahme dieselben Tasten behält.
- **Markierungen:** Ein Dart, den ein Tipp korrigiert, hat einen Rahmen und einen Stift oben rechts; ein von Hand eingegebener oder korrigierter einen gestrichelten Rahmen, und die Darts des Bots sind in der Akzentfarbe getönt. An einer Dartscheibe ohne Autodarts, wo jeder Dart von Hand kommt, bekommen nur korrigierte Darts den gestrichelten Rahmen.
- **Nach einem Bust** nimmt das Tastenfeld keinen weiteren Dart und keine Punktzahl mehr: *Nächster Spieler* beendet die Aufnahme, und ein falscher Dart lässt sich weiterhin korrigieren. *Aufnahme* und danach *Zuletzt* sagen 0, wie vor dem Double, das ein Leg mit Double In eröffnet.

Auf einer bildschirmfüllenden Anzeigetafel im Querformat stehen Tastenfeld und Korrektur neben den Punkten, sodass Spieler, Aufnahme und Tastenfeld zusammen auf den Bildschirm passen. Tastenfeld und Korrektur machen Platz für die Spielauswahl, den Ruhemodus, die Match-Zusammenfassung und die Tabelle eines Turniers und reagieren in der Vorschau des Karteneditors nie.

<img src="images/de/scoreboard-keypad.png" alt="Die Anzeigetafel mit dem Tastenfeld: Alex hat T20 und S19 von Hand eingegeben, gestrichelt umrandet; darunter S, D und T, die Zahlen 1 bis 20, 25, Bull, Miss und Nächster Spieler" width="760">

### Turniere

Während eines [Turniers](entities.de.md#turniere) folgt ihm die Anzeigetafel:

- **Während eines Matches:** Die Titelzeile nennt Runde und Match, etwa *Turnier · Halbfinale · Match 5 von 7*.
- **Zwischen den Matches:** Die [Zusammenfassung](#match-zusammenfassung) eines Matches bleibt für die *Turnier Dauer der Zusammenfassung* (8 Sekunden) stehen, dann erscheint während der *Turnierpause* die Tabelle (jeder gegen jeden), die Tabellen der Gruppen nebeneinander, die Plätze markiert, die weiterkommen, oder der Turnierbaum, im Doppel-K.-o.-System die Verliererrunde unter der Gewinnerrunde, mit dem nächsten Match, seiner Runde, einem Countdown bis zum Beginn und dem voraussichtlichen Ende des Turniers. Turnierbäume mit 16 und 32 Plätzen haben kleinere Kästen. *Jetzt starten* startet es sofort. Während eines Turniers öffnet sich die Spielauswahl nicht von selbst.
- **Tabelle:** Platz, gespielte, gewonnene und verlorene Matches, bei [Unentschieden](games.de.md#best-of-und-unentschieden) auch unentschiedene, gewonnene und verlorene Legs, die Leg-Differenz, der 3-Dart-Average (Cricket: MPR) und die Punkte, deren Titel die Punkte für Sieg, Unentschieden und Niederlage nennt. Die Spieler des nächsten Matches sind hervorgehoben, der Turniersieger bekommt 🏆. Ein unentschiedenes Match endet mit „Das Match endet unentschieden, 2 : 2!“, und der Verlauf führt es als Unentschieden.
- **Ein Spieler, der gegangen ist:** Die Tabelle markiert ihn als *gegangen*, und der Turnierbaum zeigt *w. o.* statt eines Ergebnisses, wo der Gegner ohne Match weitergekommen ist. *Spieler rausnehmen* im Menü und in der [Spielauswahl](#spielauswahl) nennt alle, die noch ein Match vor sich haben können, und *Ein Spieler kommt zurück* alle, die gegangen sind.
- **Ergebnis zurücknehmen** nimmt zwischen den Matches und nach dem letzten die Aufnahme zurück, die ein Match entschieden hat, mit einem zweiten Tipp, solange [`undo`](entities.de.md#aufnahme-zurücknehmen-homedartsundo_visit) von *Übungsspiel Restpunkte* es erlaubt und `corrections` an ist.
- **Turnierbaum:** eine Spalte pro Runde, das Spiel um Platz 3 unter dem Finale; Freilose, offene Plätze und Ergebnisse; das nächste Match ist umrandet. Wer weiterkommt, gleitet in die nächste Runde; auf Geräten, die weniger Bewegung wünschen, füllen sich die Plätze ohne Bewegung.
- **Sieger:** Nach dem letzten Match nennt ein Banner den Turniersieger, und Tabelle oder Turnierbaum bleiben stehen, bis ein neues Match beginnt.
- **Caller:** Mit eingeschaltetem Caller und `call_results` sagt er jedes Match beim Start an, „Nächstes Match: Alex gegen Sam“, ein unentschiedenes Match, „Game shot, und das Leg! Das Match endet unentschieden.“, und den Sieger des Turniers.
- **Spielauswahl:** *Turnier* schaltet die Auswahl auf ein Turnier mit Spielern mit Namen um. *Turnier starten* startet es mit [`homedarts.start_tournament`](entities.de.md#turnier-starten-homedartsstart_tournament).
    - **Spieler und Spiel:** bis zu acht Spieler bei jeder gegen jeden und 32 in den anderen Formaten, für X01, mit Startpunkten als Handicap, oder ein Cricket-Spiel.
    - **Format:** jeder gegen jeden, K.-o.-System, Doppel-K.-o.-System oder Gruppen und K.-o.-System. Bei Gruppen wählst du ihre Zahl (*Automatisch* lässt das Board wählen) und wie viele aus jeder weiterkommen; beides beginnt mit *Turniergruppen* und *Turnier Weiter je Gruppe*.
    - **Matches:** Legs und Sätze oder *Best of* einer Zahl von Legs, die Regeln, das Spiel um Platz 3 und eine zufällige Auslosung; bei einer Tabelle die Punkte für Sieg, Unentschieden und Niederlage.
    - **Ein laufendes Turnier:** *Turnier beenden* beendet es samt seinem Spiel nach einem zweiten Tipp. Ein neues Turnier beendet zuerst das laufende: Die Auswahl sagt es vorher, und der Start braucht einen zweiten Tipp. Die Integration prüft das neue Turnier, bevor etwas endet: Ein Turnier, das sie ablehnt, etwa weil seine Spieler nicht in die Gruppen passen, lässt das laufende weiterlaufen und die Auswahl mit ihren Spielern und dem Grund offen.
- **Mehrere Boards:** In einem [Turnier auf mehreren Boards](games.de.md#ein-turnier-auf-mehreren-boards) spielt die Anzeigetafel jedes Boards ihr eigenes Match. Über Tabelle oder Turnierbaum zeigt ein Kasten je Board die Spieler seines Matches oder wann sein nächstes Match beginnt, der Kasten des eigenen Boards umrandet, und unter den Kästen das voraussichtliche Ende des Turniers.
- **Ruhemodus:** Die Seite `tournament` zeigt Tabelle oder Turnierbaum des laufenden oder gerade beendeten Turniers mit seinem voraussichtlichen Ende, auf mehreren Boards mit den Kästen der Boards.

<img src="images/de/tournament-table.png" alt="Das Turnier jeder gegen jeden mit vier Spielern auf der Anzeigetafel zwischen zwei Matches: als Nächstes Lea gegen Sam mit Countdown und die Tabelle mit Alex vorn mit 4 Punkten" width="760">

<img src="images/de/tournament-groups.png" alt="32 Spieler in acht Vierergruppen auf der Anzeigetafel nach zwei Runden: als Nächstes Tim gegen Alex in Gruppe A mit Countdown, und die Tabellen der Gruppen A bis H nebeneinander, die ersten beiden Plätze jeder Gruppe als weiterkommend markiert" width="760">

<img src="images/de/tournament-double.png" alt="Ein Doppel-K.-o.-System mit 32 Spielern auf der Anzeigetafel nach der ersten Runde beider Hälften: als Nächstes Alex gegen Tim in Runde 2 der Gewinner mit Countdown, die Gewinnerrunde bis zum großen Finale und darunter die Verliererrunde bis zu ihrem Finale, ihre erste Runde gespielt" width="760">

<img src="images/de/tournament-lobby.png" alt="Die Spielauswahl im Turniermodus: X01 und die Cricket-Spiele, sechs Spieler, K.-o.-System mit Spiel um Platz 3 und die Starttaste" width="760">

### Ruhemodus

Läuft kein Spiel oder ist ein Match oder Trainingsspiel entschieden, und wirft oder tippt niemand für `idle_after` Sekunden (3 Minuten), zeigt die Anzeigetafel diese Tafeln im Wechsel, jede für `idle_interval` Sekunden:

| Seite | Zeigt |
| --- | --- |
| `tournament` | Tabelle oder Turnierbaum des laufenden oder gerade beendeten Turniers |
| `leaderboard` | Die fünf besten Spieler nach 3-Dart-Average, dann nach gewonnenen Legs, mit ihren Bildern |
| `records` | Die Bestleistungen des Boards und die längste Trainingsserie |
| `today` | Die Darts von heute zum Tagesziel, 3-Dart-Average, höchste Aufnahme und 180er der Session sowie die Serie |
| `last_match` | Das letzte Match mehrerer Spieler: das Spiel, wann es endete, die Legs oder Sätze und der Average aller Spieler, mit einem Pokal für den Sieger |
| `clock` | Uhrzeit und Datum |

Im Einzelnen:

- **`last_match`:** Ein Match mit Sätzen zeigt seine Sätze. In einem Teamspiel bekommen beide Partner des Siegerteams den Pokal.

Seiten ohne Inhalt werden übersprungen. Ein Dart, ein neues Spiel oder ein Tipp irgendwo beendet den Ruhemodus; eine Spielauswahl, die du selbst geöffnet hattest, kommt so zurück, wie du sie verlassen hast, mit dem gewählten Spiel und den Spielern. Der Bildschirm ändert sich nur, wenn die nächste Seite fällig ist oder die Minute der Uhr endet. Auf Geräten, die weniger Bewegung wünschen, wechseln die Seiten ohne Überblenden.

<img src="images/de/scoreboard-idle.png" alt="Ruhemodus der Anzeigetafel: die Bestenliste mit Alex, Sam und Kim, ihren Bildern, 3-Dart-Averages und gewonnenen Legs" width="760">

### Optionen

| Option | Werte | Standard | Beschreibung |
| --- | --- | --- | --- |
| `device_id` | Gerät | erstes Board | Das anzuzeigende Board |
| `title` | Text | Board-Name | Titel zwischen den Spielen; während eines Spiels nennt der Titel das Spiel |
| `full_height` | Wahrheitswert | `false` | Die Höhe des Bildschirms füllen, für eine Ansicht im Panel-Modus |
| `show_visit` | Wahrheitswert | `true` | Die Darts der aktuellen Aufnahme anzeigen |
| `show_status` | Wahrheitswert | `true` | Den Board-Status anzeigen |
| `fullscreen_button` | Wahrheitswert | `true` | Die [Vollbild-Taste](scoreboard.de.md#vollbild) im Menü zeigen, wo der Browser Vollbild anbietet oder die Seite füllen kann: die Anzeigetafel allein auf dem Bildschirm, ohne die Leisten des Browsers und ohne Kopfzeile und Seitenleiste von Home Assistant |
| `menu` | Wahrheitswert | `true` | [Eine *Menü*-Taste](scoreboard.de.md#das-menü-oben) oben rechts: Sie enthält *Caller*, *Ton & Show* und *Vollbild* und sagt, wie das laufende Spiel gespielt wird. *Neues Spiel* und das Tastenfeld bleiben daneben, einen Tipp entfernt. `false` bringt jede Taste wieder nach oben |
| `keep_awake` | Wahrheitswert | `true` | Den Bildschirm anlassen, solange die Anzeigetafel im Vollbild ist, wo der Browser es erlaubt: Chrome, Edge und Firefox unter jeder Adresse, Safari nur unter einer `https://`-Adresse, siehe [Vollbild](scoreboard.de.md#vollbild) |
| `sound_button` | Wahrheitswert | `true` | Die Taste [Ton & Show](scoreboard.de.md#ton-und-show) im Menü zeigen: eine Seite für den Caller, die Lautstärke, die Stimmung des Abends, die Stimme, die Sprüche, die Effekte und das Aussehen |
| `caller` | Wahrheitswert | `false` | Den Caller einschalten: Der Bildschirm sagt Aufnahmen, den Rest eines Spielers, Überwerfen und Game shot an |
| `call_scores` | Wahrheitswert | `true` | Die Punkte jeder Aufnahme ansagen (Cricket: ihre Marks) |
| `call_checkouts` | Wahrheitswert | `true` | Ansagen, was der nächste Spieler braucht, wenn ein Checkout möglich ist |
| `call_results` | Wahrheitswert | `true` | Überwerfen und Game shot ansagen |
| `call_match` | Wahrheitswert | `true` | Ansagen, wer beginnt, das wievielte Leg es war und wie es in Legs steht |
| `call_turn` | Wahrheitswert | `false` | Ansagen, wer als Nächstes wirft, nur mit dem Namen, in jedem Spiel mit zwei oder mehr Spielern, außer eine andere Ansage nennt ihn schon |
| `call_sayings` | Wahrheitswert | `true` | Auch etwas anderes sagen als Zahlen, wie es in den [Einstellungen](scoreboard.de.md#mehr-als-zahlen-sprüche) des Boards steht |
| `call_show` | Wahrheitswert | `true` | Das Match als Show: Am Anfang ist [Einmarsch](scoreboard.de.md#vor-dem-match-der-einmarsch), am Ende gibt es [Stille und Sieg](scoreboard.de.md#das-ende-eines-matches-stille-und-sieg), mit Musik unter dem letzten Drittel und einer Band für den Sieg. Sie braucht `call_results` |
| `call_sentences` | Wahrheitswert | `false` | Bis zum Ende eines Matches [ganze Sätze](scoreboard.de.md#das-ende-eines-matches-stille-und-sieg) sagen, „Alex, du brauchst 40“ statt „Alex, 40“ und dann nur „40“, mit Einmarsch, Musik und Sieg von `call_show` |
| `call_sounds` | Wahrheitswert | `true` | Nach einer 180 ein Publikum jubeln lassen, und zu den Sprüchen des Callers lachen, raunen oder klatschen |
| `call_darts` | `off`, `score`, `bed` | `off` | [Jeden Dart](scoreboard.de.md#für-blinde-und-sehbehinderte-spieler) ansagen, sobald er steckt: mit seinen Punkten, etwa 60, oder seinem Feld, etwa Triple 20 oder Single 8 |
| `call_route` | Wahrheitswert | `false` | Den Weg eines Checkouts ansagen, und nach jedem Dart, der einen anderen lässt, das Feld, das als Nächstes kommt |
| `call_target` | Wahrheitswert | `false` | Das nächste Ziel eines Trainings- oder Partyspiels ansagen, etwa Doppel 16 |
| `caller_voice` | Text | leer | Ein [Voice-Pack](scoreboard.de.md#voice-packs): der Name eines Ordners in `/media/homedarts/voices` mit aufgenommenen Ansagen, etwa eines Packs von darts-caller oder [einer Stimme, die du aufgenommen hast](scoreboard.de.md#eine-bessere-stimme); leer ist die Stimme des Browsers |
| `caller_volume` | Zahl, 0–100 | `100` | Wie laut Caller und Jubel sind, in Prozent, neben der Lautstärke des Geräts |
| `lobby` | Wahrheitswert | `true` | Die [Spielauswahl](#spielauswahl) und den [Plan des Tages](games.de.md#trainingspläne) anbieten |
| `lobby_games` | Liste von Spielen | jedes Spiel | Die Spiele, die die Spielauswahl anbietet, etwa `["501", cricket, killer]`; den Plan des Tages gibt es nur, wenn alle seine Spiele dazugehören |
| `lobby_after` | Sekunden, 0–600 | `8` | Wie lange das Ergebnis eines Spiels bleibt, bevor sich die Spielauswahl von selbst öffnet, das eines Trainingsplans mindestens eine Minute; `0` zeigt es, bis du auf **Neues Spiel** tippst |
| `idle` | Wahrheitswert | `true` | Den [Ruhemodus](#ruhemodus) einschalten |
| `idle_after` | Sekunden, 10–3600 | `180` | Zeit ohne Darts und Tippen, bis der Ruhemodus beginnt |
| `idle_interval` | Sekunden, 3–120 | `10` | Zeit, die jede Seite zu sehen ist |
| `idle_panels` | Liste von Seiten | jede Seite | Die Seiten des Ruhemodus in dieser Reihenfolge: `tournament`, `leaderboard`, `records`, `today`, `last_match`, `clock` |
| `show_summary` | Wahrheitswert | `true` | Die [Match-Zusammenfassung](#match-zusammenfassung) anzeigen, wenn ein X01- oder Cricket-Match endet |
| `summary_seconds` | 0–600 | `0` | Wie lange die Zusammenfassung bleibt, in Sekunden; `0` zeigt sie bis zum nächsten Spiel |
| `moments` | `full`, `light`, `off` | `full` | Was eine 180, eine Aufnahme ab 100, bei Cricket eine ab fünf Marks, ein Game Shot und das Match zeigen: deine eigenen [Filme](films.de.md), wo es welche gibt, sonst Leuchten und Konfetti; `light` lässt die Filme weg, `off` alles |
| `moment_rules` | Objekt | keine | Wie viel jede [Art von Moment](films.de.md#einstellungen) höchstens zeigt: `big`, `small` und `fails`, jeweils `full`, `light` oder `off` |
| `tricks` | `party`, `normal`, `rare`, `off` | `normal` | Wie oft [Partyspaß](tricks.de.md#wie-oft) kommt: eine kleine Überraschung für Darts, die jeder wirft. Über einem Stream nur, wenn es für das Overlay selbst gesetzt ist, im Layout `full` |
| `teasing` | Wahrheitswert | `true` | Ob er auch [neckt, wenn Darts danebengehen](tricks.de.md#necken) |
| `party_meter` | Wahrheitswert | `true` | Mit `tricks: party`: das [Partymeter](tricks.de.md#das-partymeter), sein Fieber und die Verbeugung nach einem Match |
| `moments_screen` | Wahrheitswert | `true` | Die Filme auf dem ganzen Bildschirm abspielen, mit `false` nur über der Karte |
| `moments_sound` | Wahrheitswert | `true` | Die Filme mit ihrem Ton abspielen, nach dem Tipp, den Browser verlangen |
| `music` | Wahrheitswert | wie `moments_sound` | Die [Musik des Skins](skins.de.md#musik) spielen, wenn er welche hat |
| `music_volume` | Zahl, 0–100 | `70` | Wie laut sie ist, in Prozent; `70` ist so, wie sie gemeint ist |
| `tension` | Wahrheitswert | `false` | Der Rand der Anzeigetafel schlägt wie ein Herz [vor einem Dart, der gewinnen kann](films.de.md#herzschlag-vor-dem-letzten-dart), das Leg, den Satz oder das Match |
| `replay` | Wahrheitswert | `false` | Den Clip, den eine Kamera von einem Highlight macht, [in der nächsten Pause noch einmal](films.de.md#eine-wiederholung-von-der-kamera) abspielen |
| `show_only` | Wahrheitswert | `false` | Nichts als die großen Momente, für einen [zweiten Bildschirm](films.de.md#ein-zweiter-bildschirm) |
| `corrections` | Wahrheitswert | `true` | Ein Tipp auf einen Dart der Aufnahme [korrigiert ihn](#darts-korrigieren-und-eingeben); zwei Tipps auf die letzte Aufnahme neben den Darts nehmen sie zurück, solange es geht |
| `keypad` | Wahrheitswert | `false` | Das [Tastenfeld](#darts-korrigieren-und-eingeben) für von Hand eingegebene Darts zeigen, solange *Übungsspiel manuelle Eingabe* an ist |
| `overlay` | `off`, `transparent`, `chroma` | `off` | Das [Stream-Overlay](scoreboard.de.md#stream-overlay) für eine Browserquelle von OBS: die Anzeigetafel allein über dem Bild eines Streams, durchsichtig oder auf einer Keyfarbe; auf einem Dashboard nimmt es das ganze Fenster ein |
| `overlay_layout` | `lower_third`, `corner`, `full` | `lower_third` | Wo das Overlay im Bild liegt: die Spieler nebeneinander am unteren Rand, ein Kasten in der Ecke oben links oder das ganze Bild |
| `overlay_color` | Farbe | `#00FF00` | Die Keyfarbe unter einem `chroma`-Overlay, die der Chroma-Key-Filter von OBS herausnimmt |
| `details` | `normal`, `large`, `very_large` | `normal` | Wie groß der Average, die Legs, der Checkout-Weg und die Marks neben den großen Zahlen stehen, siehe [große Details](scoreboard.de.md#große-details) |
| `skin` | Text | `standard` | Das [Aussehen](skins.de.md) der Anzeigetafel: der Name eines Skins, den du installiert hast, etwa `chalk` |
| `skin_…` | Einstellungen | die des Skins | Die Einstellungen dieses Skins unter seinem Namen, etwa `skin_chalk` |
| `accent_color` | [Farbe](#farben) | Primärfarbe des Designs | Spieler am Board, Wege und Aufnahmepunkte |

Im Einzelnen:

- **`keypad`:** An einer [Dartscheibe ohne Autodarts](without-autodarts.de.md) erscheint es, außer `false` ist gesetzt, und an einer [über Bluetooth](bluetooth.de.md) ist es zuerst ausgeblendet, außer `true` ist gesetzt.

Im Editor stehen die Optionen des Callers, `call_…`, `caller_voice` und `caller_volume`, im eingeklappten Abschnitt *Caller-Optionen*, zusammen mit den [Lautsprechern deines Zuhauses](speakers.de.md), die sich das Board für alle seine Karten merkt; Spielauswahl, Ruhemodus, Darts korrigieren und eingeben, die großen Momente sowie das Stream-Overlay haben eigene eingeklappte Abschnitte. Die Option `celebrations: false` früherer Versionen bedeutet weiterhin `moments: off`. Ein Overlay lässt Status, Caller, Spielauswahl, Ruhemodus, Tastenfeld und Korrekturen weg, die auf einem Stream niemand antippt, und die Match-Zusammenfassung, solange es nicht das ganze Bild einnimmt.

```yaml
type: custom:homedarts-scoreboard-card
full_height: true
caller: true
lobby_games: ["301", "501", cricket, killer]
idle_after: 300
idle_panels: [leaderboard, today, clock]
summary_seconds: 60
```

### Match-Zusammenfassung

Endet ein X01- oder Cricket-Match mehrerer Spieler, fassen Anzeigetafel und Live-Karte es zusammen: eine Spalte pro Spieler, die des Siegers hervorgehoben, mit dem Ergebnis in der ersten Zeile.

<img src="images/de/match-summary.png" alt="Anzeigetafel, nachdem Alex Sam in 301 mit 2 : 1 geschlagen hat: die Match-Zusammenfassung mit Legs, 3-Dart-Average, First 9, Checkout-Quote, höchstem Checkout, 180ern, 140+, 100+, bestem Leg, Darts aufs Double und Darts beider Spieler" width="760">

- **X01:** Legs (und Sätze), 3-Dart-Average, First-9-Average, Checkout-Quote mit den ausgecheckten Legs und den Darts aufs Double, höchster Checkout, 180er, Aufnahmen mit 140+ und 100+, bestes Leg in Darts, Darts aufs Double und alle Darts. Ohne Double-Out fehlen Checkout-Quote und Darts aufs Double.
- **Cricket:** Legs (und Sätze), Marks pro Runde, Marks, bestes Leg in Darts und alle Darts.
- **Wie lange:** bis zum ersten Dart des nächsten Spiels oder `summary_seconds` nachdem die Karte sie zuerst gezeigt hat. Danach sind Spieler und Ergebnis wieder zu sehen, und auf der Anzeigetafel öffnet sich einige Sekunden später die [Spielauswahl](#spielauswahl). Solange die Zusammenfassung zu sehen ist, öffnet sich die Spielauswahl nur durch Tippen, und der [Ruhemodus](#ruhemodus) kann nach seiner Wartezeit übernehmen. `show_summary: false` schaltet die Zusammenfassung ab. Zwischen den Matches eines [Turniers](#turniere) folgen nach der *Turnierzusammenfassung* Tabelle oder Turnierbaum.

Partyspiele behalten ihre Punkte auf dem Bildschirm. Die Zahlen stammen aus dem Attribut `summary` der [Übungsspiel-Restpunkte](entities.de.md#übungsspiel); [wie sie gezählt werden](how-it-works.de.md#match-zusammenfassung).

## Doubles-Karte

`custom:homedarts-doubles-card` zeigt die [Doppelanalyse](entities.de.md#doppelanalyse): jedes getroffene Double auf dem Doppelring der Scheibe, gefärbt nach seiner Quote in den Farben des Trefferbilds, von einem dunklen Blauviolett (selten getroffen) bis zu einem hellen Gelb (etwa jeder zweite Dart), wo Darts darauf zielten, und sonst in der Akzentfarbe, je kräftiger, desto öfter getroffen. Die Liste darunter zeigt jedes Double, die beste Quote zuerst, mit den Treffern aller Darts, den Treffern und Darts beim Zielen darauf und der Quote; eine Legende darunter zeigt die Farben der Quoten. Das Lieblingsdouble ist ausgefüllt. Mit `player` zeigt sie die Doubles eines benannten Spielers statt die aller; ein Name ohne Profil bekommt den Hinweis, die Schreibweise zu prüfen.

<img src="images/de/doubles-card.png" alt="Doubles-Karte: der Doppelring nach Quote von Blauviolett bis Gelb gefärbt und eine Liste der Doubles mit Treffern, Darts und Quote, das beste zuerst" width="760">

### Optionen

| Option | Werte | Standard | Beschreibung |
| --- | --- | --- | --- |
| `device_id` | Gerät | erstes Board | Das anzuzeigende Board |
| `title` | Text | *Doubles* | Kartentitel |
| `player` | Text | alle | Ein Spielername, für die Doubles dieses Spielers. Der Editor listet die benannten Spieler und nimmt auch jeden anderen Namen |
| `heatmap_palette` | `accessible`, `thermal` | `accessible` | Die Farben der Quoten: `accessible`, heller mit der Quote, wie das Trefferbild, oder `thermal`, die frühere Skala |
| `accent_color` | [Farbe](#farben) | Primärfarbe des Designs | Beschriftungen |

Im Einzelnen:

- **`heatmap_palette`:** `accessible` ist für jedes Auge und in Grau lesbar; `thermal` geht von Rot bis Grün, bei gleicher Helligkeit.

## Spielerkarte

`custom:homedarts-players-card` zeigt die [Spielerprofile](entities.de.md#spielerprofile). Zwei bis vier Spieler stehen nebeneinander in einer Tabelle, mit dem besten Wert jeder Zeile hervorgehoben, auch auf dem Telefon; ein Spieler allein oder mehr als vier haben je eine Kachel. Beide zeigen gewonnene Legs und Matches, die [Wertung](statistics.de.md#wertung), 3-Dart-Average, First 9, Checkout-Quote, Marks pro Runde und die beste MPR eines Cricket-Legs, höchste Aufnahme und höchsten Checkout sowie die wenigsten Darts pro Startwert. Spieler, die [mit einer Person verknüpft](entities.de.md#spieler-mit-einer-person-verknüpfen-homedartslink_player) sind, zeigen das Bild der Person. Darunter die direkten Vergleiche mit Balken und die letzten Matches mit ihrem Ergebnis und dem Sieger in Fett: die Legs, die jeder Spieler gewonnen hat, in einem Match mit Sätzen die Sätze, etwa *Cricket · Sätze*. Die Karte listet die zehn neuesten Matches und den Rest der letzten 50 hinter *Alle 50 Matches*. Ein Tipp auf ein Match öffnet darunter seine [Match-Zusammenfassung](games.de.md#match-zusammenfassung), wie die Anzeigetafel sie am Ende des Matches zeigte, ein zweiter schließt sie. Auf Wunsch lädt eine Taste *Exportieren* alles als Datei herunter; nur Administratoren sehen sie, denn der Export ist eine Aktion für Administratoren.

**Einen Dart anziehen:** Der kleine Dart neben einem Namen öffnet den Editor für [den Dart dieses Spielers](tricks.de.md#dein-eigener-dart), für jeden.

**Profile verwalten:** Für Administratoren öffnet die Taste ⋮ eines Profils sein Menü: *Profil bearbeiten*, *Umbenennen*, *Zusammenführen mit …* und *Löschen*. Der erste Punkt öffnet das [Foto](scoreboard.de.md#ein-foto-eines-spielers), den [Spitznamen](tricks.de.md#spitznamen), die [Stimme](scoreboard.de.md#eine-stimme-für-jeden-spieler) und den [Geburtstag](scoreboard.de.md#ein-geburtstag) des Spielers; jeder andere Punkt fragt zuerst in einem Dialog und sagt, was er tut: *Umbenennen* nimmt den neuen Namen und sagt, wenn ein anderes Profil ihn hat, denn dann werden beide eins, und wenn für ihn ein anderer [Geburtstag](scoreboard.de.md#ein-geburtstag) gespeichert ist, denn der bleibt dann; *Zusammenführen mit …* bietet die anderen Spieler an; *Löschen* sagt, was für immer verschwindet. Ist ein Board nicht geladen, sagen das alle drei, denn ein [Geburtstag](scoreboard.de.md#ein-geburtstag), den es hat, bleibt dort. Hat jemand den Namen [selbst eingesprochen](scoreboard.de.md#deine-eigene-stimme), sagen *Löschen* und *Zusammenführen mit …* auch, dass diese Aufnahme bleibt, und *Umbenennen*, dass der Caller weiter den alten Namen sagt, mit dem Mikrofon für den neuen. Eine Ablehnung, etwa für einen Spieler des laufenden Turniers, zeigt ihren Grund im Dialog. Die Pfeiltasten wandern durch das Menü, Escape und Tab schließen es, und nach dem Dialog kehrt die Tastatur zur Taste ⋮ zurück. Was die Aktionen behalten und zusammenzählen: [`homedarts.rename_player`](entities.de.md#spieler-umbenennen-oder-zusammenführen-homedartsrename_player) und [`homedarts.delete_player`](entities.de.md#spielerprofil-löschen-homedartsdelete_player).

<img src="images/de/players-card.png" alt="Spielerkarte mit den Profilen von Alex, Sam und Kim mit ihren Bildern, ihren Averages und Bestleistungen, den direkten Vergleichen der Spieler und den letzten Matches" width="760">

- **Abzeichen:** die [Erfolge](entities.de.md#erfolge) jedes Spielers. Ein erreichtes Abzeichen zeigt seine Stufe in Bronze, Silber, Gold oder Platin, das nächste Ziel und wie weit der Spieler ist; ein noch nicht erreichtes ist ausgegraut, mit dem Fortschritt, wo er sich zählen lässt. Die Galerie eines Spielers zeigt die erreichten Abzeichen und die drei Ziele, die am nächsten sind; *Alle 17 Abzeichen ▾* öffnet den Rest, *Weniger anzeigen* schließt ihn wieder.
- **Trends:** für jeden Spieler, der in mindestens zwei der gezeigten Wochen geübt hat, eine Kachel pro Kennzahl: 3-Dart-Average, First 9, Checkout-Quote, Doppelquote und Darts über die Wochen, eine Linie der Wochenwerte und ein Pfeil, der die neuere Hälfte der Wochen mit der älteren vergleicht (↗ besser, ↘ schlechter, → etwa gleich). Bei den Darts vergleicht er die Darts pro Woche der abgeschlossenen Wochen, eine Woche ohne Training mit null Darts, sodass weder die laufende Woche, die gerade erst begonnen hat, noch eine ungerade Zahl von Wochen ihn verfälscht. Wochen ohne Training sind ein gestrichelter Abschnitt der Linie; fehlt eine Hälfte zum Vergleich, zeigt die Kachel keinen Pfeil.
- **Streuung:** wo die Darts jedes Spielers um die Felder landen, auf die er am häufigsten gezielt hat, in Millimetern, mit der Änderung der neueren Darts. [Wie die Streuung gemessen wird](how-it-works.de.md#streuung).
- **Datum:** Ein Match oder Abzeichen aus dem letzten halben Jahr zeigt Tag und Uhrzeit, etwa *26.09., 20:00*, ein älteres den Tag mit dem Jahr, etwa *26.09.2025*.

<img src="images/de/players-badges.png" alt="Abzeichen von Alex: erreichte Stufen in Bronze, Silber und Gold, jeweils mit dem nächsten Ziel, dem Fortschritt dorthin und einem Fortschrittsbalken" width="620">

<img src="images/de/players-trends.png" alt="Trends von Alex, Sam und Kim mit 3-Dart-Average, First 9, Checkout-Quote, Doppelquote und Darts pro Woche, und die Streuung jedes Spielers auf dem Triple 20, dem Bull und dem Double 8" width="620">

### Optionen

| Option | Werte | Standard | Beschreibung |
| --- | --- | --- | --- |
| `device_id` | Gerät | erstes Board | Das anzuzeigende Board |
| `title` | Text | *Spieler* | Kartentitel |
| `show_evening` | Wahrheitswert | `true` | Anzeigen, [was der Abend gebracht hat](statistics.de.md#der-abend) |
| `show_head_to_head` | Wahrheitswert | `true` | Direkte Vergleiche anzeigen |
| `show_matches` | Wahrheitswert | `true` | Letzte Matches anzeigen |
| `show_badges` | Wahrheitswert | `true` | Abzeichen anzeigen |
| `show_locked` | Wahrheitswert | `true` | Die nächsten Ziele und auf Wunsch alle noch nicht erreichten Abzeichen anzeigen; ohne sie fehlen Spieler ohne Abzeichen |
| `show_trends` | Wahrheitswert | `true` | Trends anzeigen |
| `trend_weeks` | 4–12 | `12` | Wochen in den Trends |
| `show_spread` | Wahrheitswert | `true` | Streuung anzeigen |
| `export` | Wahrheitswert | `false` | Eine Taste *Exportieren* anzeigen. Sie exportiert Sessions, Matches und Profile mit [`homedarts.export`](entities.de.md#trainingsdaten-exportieren-homedartsexport) nach `homedarts/exports` im Medienordner und lädt die Datei mit deiner Anmeldung über Home Assistant herunter. |
| `export_format` | `auto`, `csv`, `csv_semicolon`, `json` | `auto` | Format des Exports. `auto` nimmt das CSV, das zum Zahlenformat deines Profils passt: `csv_semicolon` mit Dezimalkomma, das Excel auf Deutsch, Französisch, Spanisch und Niederländisch in Spalten öffnet, sonst `csv`. CSV kommt als ZIP-Datei mit je einer Tabelle |
| `accent_color` | [Farbe](#farben) | Primärfarbe des Designs | Beschriftungen, Balken, Fortschritt und Trendlinien |

Im Einzelnen:

- **`export`:** Exporte enthalten Spielernamen, deshalb dürfen nur Administratoren exportieren und herunterladen; für andere Benutzer, etwa den eines Wandtablets, schlägt der Export fehl.

## Bestenliste

`custom:homedarts-leaderboard-card` ordnet die Rekorde aller benannten Spieler, zuerst die [Wertung](statistics.de.md#wertung). Der Führende jedes Rekords bekommt die Krone, die nächsten Plätze folgen.

<img src="images/de/leaderboard-card.png" alt="Bestenliste mit dem Umschalter des Zeitraums und den Rekorden höchste Wertung, bester Average, höchster Checkout, meiste 180er, wenigste Darts bei 501, beste Cricket-MPR, längste Serie, meiste Abzeichen und meiste Darts, jeweils mit dem Führenden und zwei weiteren Plätzen" width="760">

| Rekord | Gesamt | Letzte 4 Wochen, diese Woche |
| --- | --- | --- |
| Bester Average | Der 3-Dart-Average des Spielers in X01 | Der Average der X01-Legs, die im Zeitraum endeten |
| Höchster Checkout | Der höchste Checkout mit Double-Out | Dasselbe im Zeitraum |
| Meiste 180er | X01-Aufnahmen mit 180 Punkten | Dasselbe im Zeitraum |
| Wenigste Darts, 501 | Die wenigsten Darts eines gewonnenen 501-Legs mit Double-Out | Dasselbe im Zeitraum |
| Beste Cricket-MPR | Die beste MPR eines gewonnenen Cricket-Legs | Dasselbe im Zeitraum |
| Längste Serie | Die längste Folge von Tagen mit Darts | – |
| Meiste Abzeichen | Freigeschaltete Stufen von Erfolgen | Im Zeitraum freigeschaltete Stufen |
| Meiste Darts | Geworfene Darts in Übungs- und Trainingsspielen | Dasselbe im Zeitraum |

Ein Zeitraum umfasst ganze Wochen ab Montag: *Diese Woche* die laufende Woche, *Letzte 4 Wochen* die laufende und die drei davor. Bei gleichen Werten teilen sich Spieler den Platz. Der Umschalter oben wechselt den Zeitraum, bis sich die Konfiguration der Karte ändert.

### Optionen

| Option | Werte | Standard | Beschreibung |
| --- | --- | --- | --- |
| `device_id` | Gerät | erstes Board | Das anzuzeigende Board |
| `title` | Text | *Bestenliste* | Kartentitel |
| `period` | `all`, `month`, `week` | `all` | Gesamt, die letzten vier Wochen oder diese Woche |
| `show_period` | Wahrheitswert | `true` | Den Umschalter des Zeitraums anzeigen |
| `limit` | 1–5 | `3` | Angezeigte Plätze je Rekord |
| `accent_color` | [Farbe](#farben) | Primärfarbe des Designs | Beschriftungen und der Umschalter des Zeitraums |

```yaml
type: custom:homedarts-leaderboard-card
period: month
limit: 5
```

## Automatisches Dashboard

Statt die Karten selbst anzuordnen, kann die Integration ein komplettes Dashboard erzeugen:

1. Öffne **Einstellungen → Dashboards → Dashboard hinzufügen**.
2. Wähle **HomeDarts**.

Pro Board entstehen bis zu sechs Ansichten in den Tabs, das Stream-Overlay und die Ansicht der großen Momente. Sie aktualisieren sich selbst, wenn du ein Board hinzufügst oder Entitäten aktivierst. Home Assistant zeigt jeden Tab nur mit seinem Symbol, ohne den Namen seiner Ansicht, wie auf den Bildern unten. Der Tab mit dem Herz und seiner Pulslinie ist darum die Ansicht **Board**, der Zustand des Boards, mit dem Board-Status und, unter der Überschrift *Board-Einstellungen*, den Einstellungen des Boards.

| Ansicht | Tab | Inhalt |
| --- | --- | --- |
| **Live** | Zielscheibe mit Pfeil, `mdi:bullseye-arrow` | Die Live-Karte über die volle Breite, damit Board und Spiel auch auf dem Handy im Blick bleiben; zwischen den Spielen führt **Neues Spiel** zur Spielauswahl der Anzeigetafel |
| **Anzeigetafel** | Anzeigetafel, `mdi:scoreboard-outline` | Die [Anzeigetafel](#anzeigetafel) über den ganzen Bildschirm, für ein Tablet oder einen Fernseher am Board |
| **Training** | Diagramm in einem Kasten, `mdi:chart-box-outline` | Die Trainingskarte, die [Doubles-Karte](#doubles-karte), das Tagesziel, die Serie und die letzte Bestleistung, Diagramme deiner Darts und Averages und die Trainingseinstellungen |
| **Spieler** | Personengruppe, `mdi:account-group` | Die [Spielerkarte](#spielerkarte) und die [Bestenliste](#bestenliste); vor dem ersten Spiel sagen sie, wie Spieler hineinkommen |
| **Spieleinstellungen** | Schieberegler, `mdi:tune-variant` | Der Weg zu einem neuen Spiel und was für das nächste gilt: das Spiel und seine Spieler, die Regeln für X01, das nächste [Turnier](entities.de.md#turniere), die Regeln einzelner Spiele, der Bot und das Tastenfeld |
| **Board** | Herz mit Pulslinie, `mdi:heart-pulse` | [Strom und Licht](#strom-und-licht) des Boards, der Board-Status, die Board-Einstellungen, das Board-Manager-Update und wie gut das Board erkennt |
| **Stream-Overlay** | Keiner | Die Anzeigetafel als [Stream-Overlay](scoreboard.de.md#stream-overlay) einer Browserquelle in OBS, durchsichtig am unteren Rand des Bildes |
| **Große Momente** | Keiner | Ein [zweiter Bildschirm](films.de.md#ein-zweiter-bildschirm), etwa ein Fernseher neben dem Tablet: nichts als die großen Momente, mit deinen Filmen |

Im Einzelnen:

- **Training:** Die Diagramme zeigen die Darts pro Tag der letzten 30 Tage (aus den Langzeitstatistiken, die Home Assistant stündlich berechnet), den 3-Dart-Average der letzten 7 Tage, die Übungslegs pro Tag sowie First-9-Average, Checkout- und Doppelquote des Übungsspiels. Die Einstellungen sagen, [was zählt](entities.de.md#was-zählt), jeder Dart oder nur deine Spiele in HomeDarts, starten Sessions automatisch und beenden sie nach einer Pause.
- **Spieleinstellungen:** Hier steht jede Einstellung der Spiele, auch die, die die Spielauswahl für das nächste Spiel setzt. Namen und Startpunkte zeigen sich für so viele Spieler, wie das nächste Spiel hat, und vom Turnier die Einstellungen, die sein Format nutzt.
- **Board:** Strom und Licht erscheinen, sobald die Optionen des Boards sie nennen. Wie gut das Board erkennt, sagen der Anteil der Darts, die es korrigiert hat, und auf Board Manager 2 sein *Kalibrierungsproblem* und seine *Kalibrierungsabweichung*. Eine [Dartscheibe ohne Autodarts](without-autodarts.de.md) hat hier nur Strom und Licht und ohne sie diese Ansicht nicht.
- **Stream-Overlay und Große Momente:** Bei den Tabs stehen sie nicht; ihre Adressen sind die des Dashboards mit `/overlay` und `/show` am Ende.

Die Ansicht **Live**:

<img src="images/de/dashboard-live.png" alt="Die Ansicht Live des automatischen Dashboards: die Live-Karte mit der aktuellen Aufnahme, ihren drei Darts, den letzten Aufnahmen, der Trainingssession und dem Board" width="760">

Die Ansicht **Anzeigetafel**:

<img src="images/de/dashboard-scoreboard.png" alt="Die Ansicht Anzeigetafel: die Anzeigetafel über den Bildschirm mit der aktuellen Aufnahme in großen Ziffern, den Zahlen der Session und der Taste für ein neues Spiel" width="760">

Die Ansicht **Training**:

<img src="images/de/dashboard-training.png" alt="Die Ansicht Training: die Trainingskarte mit dem Tagesziel, dem 3-Dart-Average, dem Trefferbild und der Statistik" width="760">

Die Ansicht **Spieler**:

<img src="images/de/dashboard-players.png" alt="Die Ansicht Spieler: die Profile von fünf Spielern mit ihren Averages und Bestleistungen und ihre direkten Vergleiche" width="760">

Die Ansicht **Spieleinstellungen**:

<img src="images/de/dashboard-games.png" alt="Die Ansicht Spieleinstellungen: der Weg zu einem neuen Spiel, das Spiel mit seinen Spielern und ihren Namen und daneben die Regeln für X01" width="760">

Die Ansicht **Board**:

<img src="images/de/dashboard-board.png" alt="Die Ansicht Board: die Steckdose des Dartboards und das Board-Licht, jedes mit seinem Schalter, über dem Board-Status mit der Erkennung, dem Board Manager, den Verbindungen und den Kameras, neben den Board-Einstellungen, dem Software-Update, der Korrekturquote und auf Board Manager 2 dem Kalibrierungsproblem und der Kalibrierungsabweichung" width="760">

Die Spieleinstellungen haben außerdem *Ausbullen nach Abstand* bei den Regeln des Übungsspiels und *Turnier Dauer der Zusammenfassung* bei den Turniereinstellungen. Die meisten Spiele brauchen nichts davon: Die [Spielauswahl](#spielauswahl) der Anzeigetafel stellt Spiel, Spieler und Regeln ein.

Die Anzeigetafel eines Dashboards, das du anlegst, hat von Anfang an in ihrem Menü die Taste des [Callers](scoreboard.de.md#der-caller), der stumm bleibt, bis jemand darauf tippt. Ein Dashboard von früher bleibt, wie es ist: Willst du die Taste dort haben, öffne seine Einstellungen, der Stift oben rechts, auf einem Handy das Menü (⋮) → **Dashboard bearbeiten**, und schalte im Abschnitt *Ansicht Anzeigetafel* **Caller** ein.

In YAML ist das ganze Dashboard eine Zeile; `device_id`, `title`, `theme`, `scoreboard` und `overlay_view` sind optional. `theme` nennt ein Theme von Home Assistant nur für die Ansichten dieses Dashboards; die Leiste mit den Tabs, das Stream-Overlay und alles andere behalten ihr Aussehen. Ein Theme mit zwei Modi ist hell oder dunkel wie dein Home Assistant, darum bewirkt eines, das nur einen dunklen Modus hat, nichts, solange Home Assistant hell ist. `scoreboard` setzt Optionen der Karte in der Ansicht *Anzeigetafel*: `caller`, `keypad`, `corrections`, `idle`, `lobby_games`, `idle_panels`, `fullscreen_button`, `keep_awake`, `details`, `moments`, `moment_rules`, `tricks`, `party_meter`, `teasing`, `moments_screen`, `moments_sound`, `tension`, `replay` und `skin` mit den Einstellungen eines [Skins](skins.de.md), wie bei der [Anzeigetafel](#anzeigetafel) beschrieben. `overlay_view` setzt `overlay`, `overlay_layout` und `overlay_color` des Stream-Overlays. Was du weglässt, behält den Standard der Karte; das Stream-Overlay ist durchsichtig. Der Typ `custom:homedarts-dashboard`, den *Dashboard hinzufügen* nimmt, ist dasselbe mit `caller: true`, wo du nichts anderes sagst.

```yaml
strategy:
  type: custom:homedarts
  device_id: 0123456789abcdef   # nur dieses Board
  title: Darts
  theme: Midnight   # eines deiner Themes
  scoreboard:
    caller: true
    keypad: true
    lobby_games: ["501", cricket, killer]
    idle_panels: [leaderboard, clock]
  overlay_view:
    overlay_layout: corner
```

Um später Board, Titel, Theme oder die Optionen der Anzeigetafel zu wählen, wählst du oben rechts im Dashboard den Stift, auf einem Handy das Menü (⋮) → **Dashboard bearbeiten**. Home Assistant zeigt dann den eigenen Editor des Dashboards, die Optionen der Anzeigetafel im Abschnitt *Ansicht Anzeigetafel* und die des Stream-Overlays in *Ansicht Stream-Overlay*:

<img src="images/de/strategy-editor.png" alt="Der Editor des automatischen Dashboards mit Board und Titel" width="608">

Wird das gewählte Board aus Home Assistant entfernt, sagt das Dashboard das, statt leere Ansichten zu zeigen; wähle ein anderes Board oder leere die Auswahl, um jedes Board zu zeigen. Um die Ansichten selbst anzupassen, wählst du im Menü (⋮) dieses Editors **Kontrolle übernehmen**. Home Assistant macht aus den erzeugten Ansichten dann ein normales, frei bearbeitbares Dashboard; es bekommt die Ansichten späterer Versionen nicht mehr, also nutze lieber die Einstellungen des Dashboards, wo sie reichen. Für Strom und Licht des Boards brauchst du **Kontrolle übernehmen** nicht: Die [Optionen des Boards](#strom-und-licht) nennen sie.

### Strom und Licht

Die Ansicht *Board* schaltet die Steckdose, an der dein ganzes Setup hängt, und das Licht des Boards, sobald die Optionen des Boards sie nennen:

1. Öffne **Einstellungen → Geräte & Dienste → HomeDarts for Autodarts**, dort **Konfigurieren** (das Zahnrad) deines Boards.
2. Wähle unter **Strom** den Schalter der Steckdose: einen Schalter oder einen Helfer zum Ein- und Ausschalten. Wähle unter **Licht** das Licht: ein Licht oder den Schalter seiner Steckdose.
3. Sende ab.

Die Ansicht *Board* dieses Boards zeigt dann jedes als Kachel mit seinem Schalter, über dem Board-Status, den Strom zuerst; das Dashboard hat sie, sobald es das nächste Mal lädt. Beide sind optional, und eine Dartscheibe ohne Autodarts bekommt eine Ansicht *Board* mit nur diesen Kacheln. Leere ein Feld, um seine Kachel wieder wegzunehmen. Eine Entität, die du später aus Home Assistant entfernst, zeigt keine Kachel, und mit ihr kommt ihre Kachel zurück.

Die Integration schaltet sie nie von selbst, und das Board verhält sich wie zuvor: Speicherst du nur Strom oder Licht, startet das Board nicht neu. Um sie mit dem Board zu schalten, etwa das Licht beim Start der Erkennung, nimm eine Automation, siehe [Start and stop detection automatically](automations.de.md#start-and-stop-detection-automatically). Ein Lichtring, den du bei laufender Erkennung einschaltest, kann das Board Darts übersehen lassen: Dafür gibt es [Die Erkennung nach dem Licht neu starten](automations.de.md#die-erkennung-nach-dem-licht-neu-starten).

## Home Assistant Cast

[Home Assistant Cast](https://www.home-assistant.io/integrations/cast/#home-assistant-cast) zeigt ein Dashboard über einen Chromecast auf einem Fernseher oder auf einem Google Nest Hub, ohne Browser auf dem Gerät. Die Karten und das automatische Dashboard funktionieren dort auch: Cast lädt die Dashboard-Ressourcen von Home Assistant, und die Integration hält ihr kleines Modul dort, `homedarts-strategy.js`, im Ordner ihrer Version unter `/homedarts/`, etwa `/homedarts/2.8.2-0123abcd/homedarts-strategy.js`. Dieses Modul holt die Karten nach, sobald das Dashboard eine zeigt. Die Integration bringt es mit jedem Start von Home Assistant auf den neuesten Stand und entfernt es mit ihrem letzten Board; eine Ressource für `homedarts-card.js` aus einem früheren Release verschwindet von selbst. *Einstellungen → Dashboards → ⋮ → Ressourcen* listet das Modul, wenn in deinem Benutzerprofil der erweiterte Modus an ist. Im Browser ändert sich nichts: Er lädt es einmal, als Ressource wie als Teil von Home Assistant.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/de/cast-dark.png">
  <img src="images/de/cast-light.png" alt="Wie die Karten über Home Assistant Cast auf einen Fernseher kommen: Ein Handy auf cast.home-assistant.io oder die Aktion cast.show_lovelace_view streamt ein Dashboard. Der Chromecast öffnet den Empfänger von Home Assistant Cast, der sich über HTTPS bei Home Assistant anmeldet und das Dashboard und seine Ressourcen liest. Die Integration hält ihr kleines Modul dort, unter der Adresse ihrer Version, von jedem Start von Home Assistant, bis ihr letztes Board gelöscht ist. Der Empfänger lädt das Modul von Home Assistant, das für die erste Karte des Dashboards die Karten nachholt, und der Fernseher zeigt das Dashboard mit der Anzeigetafel." width="560">
</picture>

- **Ressourcen in YAML:** Hält deine Konfiguration die Ressourcen in YAML (`resource_mode: yaml` oder das ältere `mode: yaml` unter `lovelace:`), kann die Integration keine hinzufügen. Trage die Zeilen dann selbst ein und starte Home Assistant neu:

    ```yaml
    lovelace:
      resource_mode: yaml
      resources:
        - url: /homedarts/homedarts-strategy.js
          type: module
    ```

    Ohne Version in der Adresse fragt der Browser bei jedem Laden nach, ob sich das Modul geändert hat, und behält so nie ein altes. Er lädt das Modul unter dieser Adresse ein zweites Mal, also trage die Zeilen nur ein, wenn du streamst. Zeilen für `homedarts-card.js` aus einem früheren Release können weg: Sie laden alle Karten auf jedem Dashboard.

- **Nach einem Update** startest du Home Assistant neu und streamst das Dashboard noch einmal.

Die Anleitung [Anzeigetafel am Board](scoreboard.de.md#auf-dem-fernseher-mit-home-assistant-cast) zeigt, wie die Anzeigetafel auf den Fernseher neben dem Board kommt.

## Karteneditor

Alle Optionen lassen sich im visuellen Editor einstellen. Er ist ein Formular von Home Assistant und sieht daher aus und funktioniert wie die Editoren der eingebauten Karten:

- Die Geräteauswahl bietet nur die Boards von HomeDarts an.
- Schalter zeigen ihren Standard, bis du sie änderst; Listen nennen ihren Standard unter dem Feld.
- Caller-Optionen, Spielauswahl, Ruhemodus sowie Darts korrigieren und eingeben der Anzeigetafel stehen in eingeklappten Abschnitten; die Doubles-Karte bietet die benannten Spieler an.
- *Aussehen* der Anzeigetafel listet die [Skins](skins.de.md), die du installiert hast, mit den Einstellungen des gewählten darunter.
- Eine Option, die das Formular nicht darstellen kann, etwa ein vertipptes `layout`, schickt den Editor in die Code-Ansicht, mit einer Meldung, die sie nennt.

<img src="images/de/card-editor.png" alt="Der visuelle Editor der Live-Karte" width="608">

### Farben

`accent_color` und `highlight_color` nutzen die Farbauswahl von Home Assistant. Wähle eine Theme-Farbe wie *Primär*, *Akzent* oder *Rot*, die deinem Design folgt, oder tippe eine beliebige CSS-Farbe ein, zum Beispiel `#00e5ff`, `rgb(0 229 255)` oder `var(--accent-color)`. Eine Theme-Variable zählt nur ohne Ersatzwert, als `var(--name)`. Ein leeres Feld oder ein Wert, der keine Farbe ist, nutzt den Standard.

Text in der Akzentfarbe wird mit der Textfarbe deines Designs gemischt, und Tasten, die mit ihr gefüllt sind, werden abgedunkelt, sodass beides auch mit den hellen Primärfarben der Standard-Designs von Home Assistant lesbar bleibt.

## Barrierefreiheit

Die Karten funktionieren mit Tastatur, mit Screenreader und ohne Animationen:

- **Tastatur:** Jedes Bedienelement ist eine Taste mit sichtbarem Fokusrahmen in der Akzentfarbe. Die Statistik der Trainingskarte öffnet ihre Details mit einer eigenen Taste; die Scheibe der Live-Karte zeigt nur die Aufnahme, die Tastatur geht deshalb an ihr vorbei. Die Kalibrieren-Tasten des Board-Status behalten den Fokus, während sie um Bestätigung bitten. In der Spielauswahl und im Tastenfeld der Anzeigetafel behält eine Taste den Fokus, nachdem sie gedrückt wurde, und die Ansicht der Punkte nimmt den Fokus selbst, wo ihre Tasten kommen und gehen, sodass Ziffern und Enter einer Tastatur sie immer erreichen; und ein Name, den du tippst, behält Text und Cursor, während sich die Anzeige ändert; die Eingabetaste fügt den eingetippten Namen hinzu. Scrollen die Punkte einer Anzeigetafel in voller Höhe, etwa auf dem Handy mit offenem Tastenfeld, erreicht und scrollt sie auch die Tastatur.
- **Screenreader:** Tasten ohne Text haben eine Beschriftung, etwa „Alex nach oben“ in der Spielauswahl.
    - Die Live-Scheibe liest die Darts der Aufnahme vor, etwa „Dartscheibe mit der aktuellen Aufnahme: T20, S5, Bull“, das Diagramm der letzten Aufnahmen ihre Punkte, ein Dart der Aufnahme auf der Anzeigetafel sein Feld, seine Punkte und was ein Tipp bewirkt; Cricket-Marks werden als Wörter gelesen und die Herzen im Killer als Leben.
    - Der Spieler am Board ist als aktueller markiert und der Sieger wird genannt, nicht nur eingefärbt.
    - Der Status des Boards und der Sieger eines Matches werden angesagt, sobald sie sich ändern, und nur dann; die Spielauswahl liest einen neuen Wert der Tasten − und + vor und was den Start aufhält.
    - Der Erkennungsschalter des Board-Status ist ein Schalter, und die Caller-Taste und die Optionen der Spielauswahl sagen, ob sie an sind.
- **Reduzierte Bewegung:** Wünscht das Gerät reduzierte Bewegung, blinken getroffene Felder nicht mehr und der jüngste Dart pulsiert nicht; beide bleiben hervorgehoben. Die Seiten des Ruhemodus wechseln ohne Überblendung, und die Plätze eines Turnierbaums füllen sich ohne Gleiten.
- **Farbe und Kontrast:** Die Karten nehmen ihre Farben aus deinem Design, hell oder dunkel, und verlassen sich nie allein auf Farbe: Der Board-Status kommt mit einem Text, die Farben des Trefferbilds und der Doubles-Karte werden mit den Treffern heller, sodass sie auch für farbenblinde Spieler und in Grau lesbar sind, mit den Zahlen an beiden Enden der Legende und der Anzahl eines Feldes beim Überfahren oder Antippen, die Cricket-Marks sind Symbole, und ein Verbindungs-Chip zeigt einen gefüllten Punkt, einen Ring oder einen Strich und sagt einem Screenreader seinen Zustand.
    - Text in der Akzentfarbe, grauer Text auf getönten Kacheln und die Farben der Doubles-Karte sind für einen Kontrast von mindestens 4,5:1 gemischt; ausgeschiedene Spieler werden über die Farbe blasser, nicht durch Transparenz.
    - Im Kontrastmodus von Windows bekommen gedrückte Tasten einen Rahmen, und die Chips behalten ihre Zeichen.
    - Wähle `accent_color` und `highlight_color` mit genug Kontrast zu deinem Design, oder nutze ein Design mit hohem Kontrast, dem die Karten folgen.
- **Touch:** Auf einem Touchscreen sind die kleinen Tasten wie *Neues Spiel*, der Caller, der Zeitraum-Umschalter und *Exportieren* mindestens 40 Pixel hoch.
- **Hinweise per Tipp:** Was die Maus als Tooltip zeigt, zeigt ein Tipp mit Finger oder Stift in einer kleinen Blase über der Karte, ohne dass sich etwas verschiebt: die Darts einer vorigen Aufnahme auf der Live-Karte, eine Aufnahme im Trainingsdiagramm und seine Average-Linie, ein Trendpfeil der Spielerkarte, die Spaltennamen der Turniertabelle, ein Double auf der Doubles-Karte, der Punkt einer Kamera auf der Statuskarte und der Hinweis eines Stellwurfs. Ein weiterer Tipp, Escape oder fünf Sekunden schließen sie. Bedienelemente wie der Caller tun, was sie tun; ihr Tooltip bleibt der Maus.
- **Blinde und sehbehinderte Spieler:** Der Caller der Anzeigetafel sagt jeden Dart an, den Weg eines Checkouts und das nächste Ziel eines Trainings- oder Partyspiels, sodass sich das Board spielen lässt, ohne es zu sehen ([für blinde und sehbehinderte Spieler](scoreboard.de.md#für-blinde-und-sehbehinderte-spieler)).
- **Sprache:** Die Karten folgen der Sprache deines Home-Assistant-Profils, Zahlen, Daten und Uhrzeiten seinen Formaten.
- **Bei jeder Änderung geprüft:** [axe-core](https://github.com/dequelabs/axe-core) prüft jede Karte in einem echten Browser nach WCAG 2.1 in den Stufen A und AA, auf Laptop und Handy, im hellen und im dunklen Design ([Prüfung der Barrierefreiheit](development.de.md#prüfung-der-barrierefreiheit)).

## Tipps

- **Wandtablet:** Die Live-Karte mit `layout: vertical` füllt einen Bildschirm im Hochformat; die Scheibe skaliert mit. Für einen Bildschirm im Querformat am Board nimm die [Anzeigetafel](#anzeigetafel).
- **Kombinieren:** Setze Live-Karte und Trainingskarte in einer Abschnittsansicht mit zwei Spalten nebeneinander.
- **Mehrere Boards:** Lege pro Board eine Karte an und wähle das Board im Editor der Karte.
- **Alte Version im Cache:** Nach einem Update ändert sich die Adresse der Karte automatisch, und eine offene Seite [lädt die neuen Karten von selbst](scoreboard.de.md#nach-einem-update), sobald niemand sie vermisst. Zeigt ein Browser trotzdem eine alte Karte, lade die Seite neu. In der Companion-App hilft *Einstellungen → Companion-App → Fehlerbehebung → Frontend-Cache zurücksetzen*.
- **Dashboards aus Version 1.x:** Bis Version 1.18 hießen die Karten `custom:autodarts-card` und so weiter, und die flache Optik war `board_style: autodarts`. Die Übernahme benennt sie in den Dashboards um, die Home Assistant verwaltet; in einem Dashboard in YAML ersetzt du `custom:autodarts` durch `custom:homedarts` und `board_style: autodarts` durch `board_style: flat` ([was du selbst änderst](new-name.de.md#was-du-selbst-änderst)).
- **Download-Größe:** Alle Karten kommen in einem Modul und ihre Texte in einer kleinen Datei je Sprache, zusammen komprimiert etwa 180 KB. Ein Browser lädt sie beim ersten Besuch und nach einem Update und behält sie bis zum nächsten; bei einer langsamen Verbindung wartet daher nur das erste Laden eines Dashboards auf sie.
