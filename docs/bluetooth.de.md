---
description: "Auf einer Dartscheibe mit Bluetooth in Home Assistant spielen: Ein Granboard, ein Unicorn Smartboard und weitere senden ihre Darts, auch über ESPHome-Proxys."
---

# Dartscheiben über Bluetooth

[← Dokumentation](README.de.md) · [English](bluetooth.md)

Viele elektronische Dartscheiben haben Bluetooth. Home Assistant empfängt die Darts von fünf Marken über sein eigenes Bluetooth, über einen Adapter des Rechners von Home Assistant oder einen ESPHome-Bluetooth-Proxy irgendwo im Haus, und spielt damit jedes Spiel, das Training und die Statistiken wie auf einer [Dartscheibe ohne Autodarts](without-autodarts.de.md). Niemand muss einen Dart eingeben, und kein Handy, kein Browser und keine App des Herstellers muss mit dem Board verbunden bleiben.

**Experimentell, außer beim Unicorn Smartboard.** Die Integration liest die Frames jeder Marke so, wie Open-Source-Projekte sie lesen, und ihre Tests spielen sie ab. Ein echtes Unicorn Smartboard hat jedes Feld und seine Taste bestanden; die übrigen Marken haben noch kein echtes Board getroffen. Zählt ein Feld falsch, [prüfe jedes Feld](#jedes-feld-prüfen) und melde es; die Kennzeichnung fällt für eine Marke, sobald ein echtes Board von ihr bestanden hat.

**Auf dieser Seite:** [Die Boards](#die-boards) · [Was du brauchst](#was-du-brauchst) · [Einrichten](#einrichten) · [Spielen](#spielen) · [Die Verbindung](#die-verbindung) · [Jedes Feld prüfen](#jedes-feld-prüfen) · [Ein anderes Board](#ein-anderes-board) · [Fehlersuche](#fehlersuche) · [Woher die Frames stammen](#woher-die-frames-stammen)

## Die Boards

| Board | Home Assistant findet es als | Beendet die Aufnahme | An einem echten Board |
| --- | --- | --- | --- |
| **Granboard**, etwa das Granboard 3s | seinen eigenen Bluetooth-Dienst | die Taste neben dem Board | noch nicht *(experimentell)* |
| **Unicorn Smartboard**, die Steeldartscheibe mit Sensoren | `joofunn Dartboard` | die Taste neben dem Board | jedes Feld und die Taste |
| **DARTSLIVE Home** | `DARTSLIVE` und mehr | die Taste CHANGE | noch nicht *(experimentell)* |
| **Scheiben der App Smartness**, etwa der Turbo Charger 4.0 von Carromco und die Smart Tec von Sunflex | `Smartness1` | die Taste NEXT | noch nicht *(experimentell)* |
| **Scheiben der App SDBplay**, etwa die Canaveral ED 900 von Decathlon | `SDB-BT` | die Taste, die die Aufnahme beendet | noch nicht *(experimentell)* |

Ein anderes Board mit Bluetooth, etwa die DARTSLIVE-200S, eine Viper Vtooth oder eine Scheibe von VDarts oder DartsBeat, sendet Frames, die noch kein offenes Projekt beschreibt. [Ein anderes Board](#ein-anderes-board) sagt, wie du helfen kannst.

## Was du brauchst

- **Ein Board aus der Tabelle oben,** eingeschaltet.
- **Bluetooth von Home Assistant:** ein Adapter des Rechners, auf dem Home Assistant läuft, oder ein [ESPHome-Bluetooth-Proxy](https://esphome.io/components/bluetooth_proxy.html) in Reichweite des Boards, mit aktiven Verbindungen, wie sie die fertigen Proxys haben. Home Assistant 2026.8 oder neuer, wie für die ganze Integration.
- **Das Board frei:** Ein Board nimmt eine Verbindung zur Zeit an, also schließe die App seines Herstellers oder einen Browser, der mit ihm verbunden ist.

## Einrichten

[![Öffne deine Home-Assistant-Instanz und richte HomeDarts for Autodarts ein.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=homedarts)

1. Schalte das Board ein. Home Assistant findet es von selbst und bietet es unter **Einstellungen → Geräte & Dienste → Entdeckt** an; wähle **Hinzufügen**. Hast du das Angebot verworfen, wähle die Schaltfläche oben oder öffne **Einstellungen → Geräte & Dienste → Integration hinzufügen → HomeDarts for Autodarts**, wähle **Dartscheibe über Bluetooth** und das Board.
2. Gib dem Board einen Namen, etwa *Granboard* oder *Kneipe*. Ein **Unicorn Smartboard** fragt außerdem nach der **Zahl neben der Taste**: der Zahl des Rings neben der Taste des Boards, 15 im Lieferzustand. Wähle **OK**. Die Integration legt ein Gerät mit diesem Namen und der Marke als Modell an, mit den Entitäten der Spiele, des Trainings und der Statistiken und der Diagnose-Entität *Bluetooth-Verbindung*. Ein Granboard, das vor Version 2.7 eingerichtet wurde, behält seine *Granboard-Verbindung*.
3. Lege das Dashboard an: **Einstellungen → Dashboards → Dashboard hinzufügen → HomeDarts**. Wird HomeDarts dort nicht angeboten, [lade die Seite zuerst neu](troubleshooting.de.md#karte-fehlt-oder-ist-veraltet). Seine Ansichten *Live* und *Anzeigetafel* zeigen die Darts, sobald sie das Board treffen.

**Der Ring eines Unicorn Smartboards dreht sich,** damit sich die Felder gleichmäßig abnutzen. Das Board zählt seine Zahlen, als stünde die 15 neben der Taste. Hast du den Ring gedreht, öffne **Einstellungen → Geräte & Dienste → HomeDarts for Autodarts**, wähle **Konfigurieren** am Board und die Zahl, die jetzt neben der Taste steht. Dann zählt jeder Dart wieder in seiner Zahl.

## Spielen

Starte ein Spiel auf der Anzeigetafel wie auf jedem Board und wirf:

- **Jeder Treffer ist ein Dart** des Spielers am Board, in seinem Feld: Single, Double, Triple, Single-Bull oder Bullseye. Das innere und das äußere Single einer Zahl zählen gleich.
- **Die Taste** des Boards, wie sie die [Tabelle](#die-boards) nennt, beendet die Aufnahme, wie **Nächster Spieler**. Ohne Dart passt sie, wo das Spiel ein Passen erlaubt.
- **Ein Dart neben dem Board** ist einer, den das Board nicht sieht: Beende die Aufnahme mit der Taste, oder blende das Tastenfeld ein und tippe **Fehlwurf**.
- **Ein Dart im falschen Feld,** nach einem Abpraller oder einer klemmenden Spitze: Tippe ihn auf der Anzeigetafel an und lege ihn in ein anderes Feld, wie auf jeder [Dartscheibe ohne Autodarts](without-autodarts.de.md#darts-eingeben). Das Tastenfeld, die Aktionen und der Sprach-Blueprint funktionieren neben dem Board weiter.
- **Das Tastenfeld** bleibt ausgeblendet, weil das Board seine Darts selbst einträgt, und die Anzeigetafel zeigt nur die Punkte. **Tastenfeld** oben auf der Anzeigetafel, vor ihren übrigen Tasten, blendet es mit einem Tipp ein und wieder aus; jeder Bildschirm behält seine eigene Wahl. Mit `keypad: true` der Karte erscheint es von Anfang an.
- **Ein vierter Dart** einer Aufnahme zählt nicht, und die Darts, während der [Bot](games.de.md#gegen-den-bot-spielen) wirft, auch nicht; drücke zuerst die Taste.

Die Board-Ereignisse wie `visit_completed` oder `leg_won` kommen mit `manual: true` und der Quelle `manual`, wie für jeden in Home Assistant eingegebenen Dart, also funktionieren die [Blueprints](automations.de.md#blueprints) unverändert. Ein Board meldet nicht, wo in einem Feld ein Dart steckt, also zählen seine Darts nicht für die Dartpositionen und ihre Streuung; das Trefferbild der Felder zählt sie.

## Die Verbindung

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/de/bluetooth-dark.png">
  <img src="images/de/bluetooth-light.png" alt="Wie ein Dart eines Boards mit Bluetooth in die Spiele kommt: Für jeden Treffer sendet das Board einen kurzen Frame über Bluetooth LE, etwa 3.4@ eines Granboards für das Triple 20. Ein Bluetooth-Adapter von Home Assistant oder ein ESPHome-Bluetooth-Proxy in Reichweite gibt ihn weiter. Die Integration liest den Frame nach der Marke des Boards. Ein Feld kommt in die Aufnahme, wie es die Aktion throw_dart tut; die Taste beendet die Aufnahme, wie next_player; ein Frame in den ersten zwei Sekunden nach dem Verbinden wird verworfen, ein Frame ohne Dart, etwa ein Treffer, den das Board zweimal sendet, wird gezählt, und ein unbekannter bleibt für die Diagnose. Die Spiele, das Training und die Statistiken folgen der Aufnahme. Geht das Board weg, verbindet sich die Integration wieder, sobald Home Assistant es sieht, sonst nach 2, 4, 8 bis 300 Sekunden." width="560">
</picture>

- **Bluetooth-Verbindung,** eine Diagnose-Entität des Boards, ist *Verbunden*, solange das Board es ist; für ein Granboard, das vor Version 2.7 eingerichtet wurde, *Granboard-Verbindung*.
- **Ein Unicorn Smartboard** beginnt, seine Treffer zu senden, sobald sich die Integration verbindet; die Lichter seiner Taste werden grün.
- **Ein Board, das weggeht,** weil es schläft, ausgeschaltet oder außer Reichweite ist, verbindet sich wieder, sobald Home Assistant es erneut sieht. Eine Verbindung, die scheitert, wird nach 2, 4, 8 und bis zu 300 Sekunden erneut versucht.
- **In den ersten zwei Sekunden,** nachdem sich das Board verbunden hat, werden seine Frames verworfen, weil ein Board seinen letzten Treffer beim Verbinden noch einmal melden kann. Ein Board kann einen Treffer zweimal senden, wenige Millisekunden auseinander, und ein Dart kann beide Singles seiner Zahl auslösen: Ein Treffer im Feld des letzten innerhalb von 0,3 Sekunden zählt einmal, ebenso ein Druck auf die Taste. Eine Scheibe von SDBplay kann einen Treffer auch später noch einmal senden; derselbe Frame innerhalb einer Sekunde zählt einmal.
- **Ohne Bluetooth von Home Assistant** sagt es das Protokoll, und die Darts werden auf dem Tastenfeld eingegeben, das **Tastenfeld** oben in der Karte einblendet, bis Bluetooth eingerichtet und die Integration neu geladen ist.

## Jedes Feld prüfen

Hilf mit deinem Board, die Kennzeichnung *experimentell* von deiner Marke zu nehmen:

1. Öffne **Einstellungen → Geräte & Dienste → HomeDarts for Autodarts**, das Menü (⋮) → [**Debug-Protokoll aktivieren**](troubleshooting.de.md#debug-protokollierung).
2. Drücke jedes Feld mit einem Dart oder einem Finger, und die Taste. Das Protokoll unter **Einstellungen → System → Protokolle** nennt jeden Frame und sein Feld, etwa `Granboard frame '3.4': T20` oder `Unicorn Smartboard frame '14 03': T20`.
3. Ein Frame, den die Integration nicht kennt, heißt `unknown`. Die [Diagnose](troubleshooting.de.md#diagnosedaten-herunterladen) des Boards, **Diagnosedaten herunterladen** im selben Menü, listet die letzten zehn unter `connection → bluetooth_board → unknown_frames`, mit der Marke unter `model` und den Zahlen der Verbindungen, Frames, Darts, Tastendrücke, Frames ohne Dart und doppelt gesendeten Treffer (`repeats`).
4. Melde ein Feld, das falsch zählt, oder einen unbekannten Frame in einem [Issue](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues), mit der Marke, dem Frame und dem Feld, das du getroffen hast. Die Diagnose lässt die Bluetooth-Adresse des Boards weg.
5. Zählt jedes Feld richtig? Ein [Kompatibilitätsbericht](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/new?template=board_compatibility.yml) mit Marke und Modell sagt es, und die Kennzeichnung fällt für deine Marke weg.

## Ein anderes Board

Ein Board mit Bluetooth, das nicht in der [Tabelle](#die-boards) steht, braucht die Frames, die es für jedes Feld sendet. Hast du eines, öffne ein [Issue](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues) mit:

- seinem Namen, wie ihn **Einstellungen → Bluetooth** oder eine App wie nRF Connect zeigt, und den UUIDs seiner Dienste;
- den Frames einiger Felder und seiner Taste, wie nRF Connect die Benachrichtigungen des Boards zeigt, oder einem Projekt, das sie liest.

Ein Board, dessen Frames bekannt sind, kommt mit einem Release in die Tabelle, und sein Besitzer prüft jedes Feld.

## Fehlersuche

| Symptom | Was zu tun ist |
| --- | --- |
| Kein Board gefunden | Schalte das Board ein, bringe es in Reichweite eines Adapters oder Proxys, und schließe jede App, die mit ihm verbunden ist. **Einstellungen → Bluetooth** listet, was Home Assistant sieht. |
| *Bluetooth-Verbindung* bleibt aus | Ein Proxy verbindet sich mit wenigen Geräten zugleich; gib einen frei oder stelle einen Proxy nahe ans Board. Das Debug-Protokoll nennt den Grund jedes gescheiterten Versuchs. |
| Ein Unicorn Smartboard zählt falsche Zahlen | Der Ring wurde gedreht: Wähle die Zahl neben der Taste unter **Konfigurieren** des Boards. |
| Ein Treffer zählt nicht | Ein vierter Dart, der Zug des Bots und die ersten zwei Sekunden nach dem Verbinden zählen nicht. Sonst [prüfe das Feld](#jedes-feld-prüfen). |
| Ein Feld zählt falsch | [Prüfe jedes Feld](#jedes-feld-prüfen) und melde es. Korrigiere den Dart bis dahin auf der Anzeigetafel. |

## Woher die Frames stammen

Jede Marke hat ein eigenes Modul in `custom_components/homedarts/bluetooth_boards/`, und die Tests spielen die Frames jeder Marke gegen einen Ersatz für Bleak und das Bluetooth von Home Assistant ab.

- **Granboard:** ein paar ASCII-Zeichen pro Treffer, die Zeile und der Pin des Schalters unter dem Feld, etwa `3.4@`, und `BTN@` für die Taste, so wie die MIT-lizenzierten Apps [gran-app](https://github.com/sobassy/gran-app) von sobassy und [granboard-app](https://github.com/bastiennoel93/granboard-app) von bastiennoel93 sie lesen. Die Lichter des Rings bleiben vorerst aus: Keine App dokumentiert, wie man sie verlässlich setzt.
- **Unicorn Smartboard:** zwei Bytes pro Treffer, die Zahl, wie das Board sie zählt, und der Ring, so wie das Projekt [kcapp](https://github.com/kcapp/smartboard) sie beschreibt; [pydarts](https://github.com/sufio/pydarts) liest sie genauso.
- **DARTSLIVE Home:** fünf Bytes pro Treffer mit einem Code für jedes Feld, so wie [dartboard-connector](https://github.com/minimalcorp/dartboard-connector) von minimalcorp und das inzwischen von GitHub verschwundene dartslive-scorer von drfletcher2k sie lesen.
- **Scheiben von Smartness:** ein Byte pro Treffer, mit den Codes des DARTSLIVE Home, so wie [online-dart](https://github.com/GittiMcHub/online-dart) von GittiMcHub sie beschreibt.
- **Scheiben von SDBplay:** zehn Bytes pro Treffer mit einer Prüfsumme, so wie [dartpunk](https://github.com/aassif/dartpunk) von aassif und [smart-dartboard](https://github.com/gamma/smart-dartboard) von gamma sie lesen.

Die Projekte der letzten vier Marken geben keine Lizenz, ihren Code weiterzuverwenden, also nimmt die Integration nur die Fakten der Protokolle von ihnen, in eigenem Code. [Entscheidung 0024](decisions/0024-granboard-over-home-assistant-bluetooth.md) (auf Englisch) erklärt die Wahl für das Granboard, [Entscheidung 0906](decisions/0906-more-dartboards-over-bluetooth.md) (auf Englisch) die für die anderen Marken.
