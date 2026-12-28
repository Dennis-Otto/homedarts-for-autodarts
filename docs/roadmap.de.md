---
description: "Was in HomeDarts for Autodarts als Nächstes kommen kann, was später kommt, was die Integration nicht tun wird und was jede Version gebracht hat."
---

# Roadmap

[← Dokumentation](README.de.md) · [English](roadmap.md)

Diese Roadmap zeigt, was als Nächstes kommen kann, was später kommt und was die Integration nicht tun wird, und darunter, was jede Version gebracht hat. *Als Nächstes* und *Später* blicken mindestens ein Jahr voraus, bis Dezember 2027, und *Reichweite* sagt, wie viele Menschen die Integration finden. Sie ist eine Richtung, kein Versprechen: Die Prioritäten richten sich nach den Rückmeldungen der Spieler, die Termine nach der verfügbaren Freizeit. Ideen und Stimmen sind als [Funktionswunsch](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/new/choose) willkommen.

## Als Nächstes

Ideen für die kommenden Versionen. Stimmen und Reaktionen auf die [Feature-Wünsche](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/new/choose) bestimmen die Reihenfolge.

| Thema | Was es bringt | Voraussetzung |
| --- | --- | --- |
| **Dartscheiben über Bluetooth an echten Boards** | Jedes Feld eines echten Boards jeder Marke prüfen und die Kennzeichnung *experimentell* davon nehmen; weitere Marken, sobald ihre Frames bekannt sind | Spieler mit einem solchen Board, die [jedes Feld prüfen](bluetooth.de.md#jedes-feld-prüfen) und melden, was falsch zählt, oder die Frames [eines anderen Boards](bluetooth.de.md#ein-anderes-board) |
| **Autodarts Desktop** | Boards mit Autodarts Desktop prüfen und dokumentieren, was funktioniert; Spieler haben 2.0.2 unter Linux ([#105](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/105)) und 2.1.1 unter Windows ([#825](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/825)) als funktionierend gemeldet | Testberichte von Spielern, die es auf anderen Systemen nutzen |
| **Weitere Sprachen** | Integration und Karten in weiteren Sprachen | Beiträge von Muttersprachlern ([so kommt eine Sprache dazu](development.de.md#übersetzungen)) |

Im Einzelnen:

- **Dartscheiben über Bluetooth an echten Boards:** Die Marken sind das Granboard aus 1.17 und das Unicorn Smartboard, das DARTSLIVE Home und die Scheiben von Smartness und SDBplay aus 2.7. Ein echtes Unicorn Smartboard hat in 2.7 bestanden.

## Später

| Thema | Voraussetzung |
| --- | --- |
| **Protokoll-Bibliothek auf PyPI** (`aioautodarts`) | Eine eigene Bibliothek für das Board-Manager-Protokoll, Voraussetzung für einen möglichen Weg in den Home-Assistant-Kern; zurückgestellt, bis das Protokoll sich gesetzt hat |

## Nicht geplant

- **Ein Cloud-Konto für das lokale Spiel.** Alles, was mit dem Board Manager in deinem Netzwerk funktioniert, funktioniert weiter ohne Autodarts-Konto.
- **Eine Verknüpfung mit der Autodarts-Cloud.** Autodarts vergibt keine Client-IDs an Integrationen von Dritten, deshalb bleiben Spieldaten aus der Cloud und Boards ohne Board Manager in deinem Netzwerk wie Lens außer Reichweite; die Momente von Online-Matches kommen über die [Online-Brücke](online-matches.de.md) ([Entscheidung 0025](decisions/0025-no-cloud-link.md), auf Englisch).
- **Telemetrie.** Die Integration sendet nichts über deine Spiele oder dein Zuhause irgendwohin, und im lokalen Betrieb verlässt nichts dein Netzwerk.
- **Brechende Änderungen ohne Weg nach vorn.** Bestehende Integrationseinträge, Entitäts-IDs und Automationen funktionieren weiter, oder ein Release migriert sie und seine Notes sagen, was sich ändert.

## So werden Prioritäten gesetzt

1. Alles, was bei Nutzern kaputtgeht, auch durch neue Board-Manager-Versionen, kommt zuerst.
2. Lokale Funktionen kommen vor Cloud-Funktionen.
3. Danach Wünsche mit den meisten Reaktionen auf GitHub.

## Reichweite

Wie viele Menschen die Integration finden und installieren, einmal im Monat gezählt: aus den Zahlen, die GitHub für das Repository führt, und aus der [Statistik von Home Assistant](https://analytics.home-assistant.io/), die eine benutzerdefinierte Integration aufführt, sobald eine Installation sie hat, die ihre Nutzung teilt. Die Integration selbst zählt nichts (siehe [Nicht geplant](#nicht-geplant)). Das Abzeichen *active installations* in der README zeigt, wie viele die Statistik gerade kennt; weil darin nur steht, wer seine Nutzung teilt, sind es in Wahrheit mehr. `bash scripts/reach.sh de` gibt die Zeile des Monats auf Deutsch aus. Die Statistik führt die Integration unter ihrer Domain, seit 2.0 `homedarts`; andere Integrationen für Autodarts behalten die Domain `autodarts`, die diese bis 1.18 hatte (siehe [Umstieg von anderen Werkzeugen](coming-from.de.md)), und das Skript zählt die Statistik nur für eine Version, die ein Release dieser Integration ist.

| Monat | Downloads der Releases | Besucher in 14 Tagen | Von Google | In der Statistik | Sterne |
| --- | --- | --- | --- | --- | --- |
| Oktober 2026 | 120 | 29 | 0 | Nein | 3 |
| Dezember 2026 | 1650 | 130 | 58 | Ja | 10 |

Die Downloads zählen jede Installation und jedes Update über den Marketplace und HACS seit dem ersten Release, auch die der Betas. Wo die Integration zu finden ist, und die Beiträge, die auf sie zeigen:

| Wo | Stand |
| --- | --- |
| Katalog des Marketplace | Aufgenommen am 20. Oktober 2026, als HACS sie in seinen Standardkatalog nahm ([hacs/default#11306](https://github.com/hacs/default/pull/11306)): Eine Suche nach *HomeDarts* oder *Autodarts* im Marketplace findet sie |
| [awesome-home-assistant](https://github.com/frenck/awesome-home-assistant) | Nimmt Projekte ab einem Alter von sechs Monaten auf, dieses also ab März 2027 |
| Home-Assistant-Forum, Reddit und der Autodarts-Discord | Die [Beiträge zum Start](creator-kit.de.md#beiträge-zum-start) sind fertig |
| Fotos von Boards, an denen sie läuft | [Show and tell](https://github.com/Dennis-Otto/homedarts-for-autodarts/discussions/categories/show-and-tell) |

## Erschienene Versionen

Was jede Version gebracht hat, die neueste zuerst, ohne ihre Fehlerkorrekturen. Die [Änderungen](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/CHANGELOG.md) (auf Englisch) nennen jedes Release vollständig, auch die seit dem letzten Eintrag hier.

### Version 2.10: vom Abwurf aus lesbar, und Turniere, die weitergehen

Erschienen als 2.10.0 im Dezember 2026.

- **Die Anzeigetafel ist vom Abwurf aus lesbar:** Auf dem Fernseher oder Tablet füllen der Rest, der Checkout-Weg und die Namen die Kachel jedes Spielers ([die Anzeigetafel](scoreboard.de.md)).
- **Revanche und neues Spiel mit einem Tippen:** *Revanche* neben dem Ergebnis und *Neues Spiel* auf der ersten Ansicht des Dashboards ([Spielauswahl](cards.de.md#spielauswahl)).
- **Ein Spieler, der nicht mehr mitspielt,** verlässt das Turnier, und die anderen spielen weiter. Ein falscher letzter Dart nimmt sein Ergebnis wieder mit ([ein Spieler geht](games.de.md#ein-spieler-geht)).
- **Ein Neustart von Home Assistant** mitten in einer Aufnahme behält ihre Darts.
- **Wohin zielen, auch aus Cricket:** Die Zielkarte und die Streuung lernen aus jeder Zahl, die du schließt ([wohin zielen](statistics.de.md#wohin-zielen)).

### Version 2.9: Namen in Online-Matches, und jede Punktzahl angesagt

Erschienen als 2.9.0 am 23. Dezember 2026.

- **Online-Matches sagen, wer es war,** und die Auslöser von Tools for Autodarts 3.6 kommen an ([Online-Matches](online-matches.de.md)).
- **Der Ansager des Übungsspiels sagt die Punkte jeder Aufnahme,** wenn du magst, in eigenen Worten oder mit den Sounds eines Voice-Packs ([Practice caller](automations.de.md#practice-caller)).
- **Das voraussichtliche Ende eines Turniers** steht auch bei einem einzigen Board auf der Anzeigetafel ([Turniere](scoreboard.de.md#turniere)).

### Version 2.8: Turniere, wie ein Verein sie spielt

Erschienen als 2.8.0 am 20. Dezember 2026.

- **Best-of einer Zahl von Legs:** Turniermatches als Best-of 2 bis 21 Legs, wie viele Ligen von Vereinen sie spielen ([Best-of und Unentschieden](games.de.md#best-of-und-unentschieden)).
- **Unentschieden und eigene Punkte:** Ein Match einer Tabelle kann unentschieden enden, und Sieg, Unentschieden und Niederlage zählen so viel, wie du einstellst.
- **Die Anzeigetafel auf einem älteren Chromecast** füllt den Fernseher, ohne ein Tastenfeld, das dort niemand antippt ([Home Assistant Cast](scoreboard.de.md#auf-dem-fernseher-mit-home-assistant-cast)).

### Version 2.7: mehr Dartscheiben über Bluetooth

Erschienen als 2.7.0 am 15. Dezember 2026.

- **Vier weitere Marken** neben dem Granboard: das Unicorn Smartboard, das DARTSLIVE Home und die Scheiben der Apps Smartness und SDBplay ([Dartscheiben über Bluetooth](bluetooth.de.md)). Ein echtes Unicorn Smartboard hat jedes Feld bestanden, die anderen sind experimentell.
- **Das Tastenfeld mit einem Tipp:** *Tastenfeld* oben auf der Karte blendet es aus und wieder ein, auf jedem Bildschirm für sich.

### Version 2.6: Strom und Licht eines Boards

Erschienen als 2.6.0 am 12. Dezember 2026.

- **Zwei Kacheln im Dashboard** schalten die Steckdose deines Setups und das Licht des Boards, sobald die Optionen des Boards sie nennen ([Strom und Licht](cards.de.md#strom-und-licht)).

### Version 2.5: Verbindungen, die sagen, was sie sind

Erschienen als 2.5.0 am 23. November 2026.

- **Die Chips des Board-Status** sagen, was jede Verbindung ist, und zeigen ihren Zustand auch ohne die Farbe ([Verbindungen](cards.de.md#verbindungen)).
- **Eine neue Lizenz:** Die Integration steht seit 2.5.1 unter der AGPL-3.0-or-later; Releases bis 2.5.0 standen unter der MIT-Lizenz.

### Version 2.4: eigene Trainingspläne

Erschienen als 2.4.0 am 13. November 2026.

- **Ein Editor für deine Trainingspläne** in der Trainingskarte ([Trainingspläne](games.de.md#trainingspläne)).
- **Match-Zusammenfassungen zum Wiederöffnen,** für die letzten 50 Matches, auf der Spielerkarte.
- **Eine Trainingserinnerung,** der siebzehnte Blueprint ([Training reminder](automations.de.md#training-reminder)).
- **Eine Galerie, die klein bleibt:** Sie behält die neuesten 1000 Highlights, wenn du keine andere Zahl wählst.

### Version 2.3: Ist das Board kalibriert?

Erschienen als 2.3.0 am 8. November 2026.

- **Kalibrierungsproblem und Kalibrierungsabweichung** zeigen, ob und wie genau ein Board mit Board Manager 2 kalibriert ist, und eine Reparatur schlägt eine Kalibrierung vor ([ein Kalibrierungsproblem](troubleshooting.de.md#das-board-meldet-ein-kalibrierungsproblem)).

### Version 2.2: Wertung, faire Starts und Trainingspläne

Erschienen als 2.2.0 am 1. November 2026.

- **Eine Wertung für jeden Spieler** sagt, wer wen schlägt ([Wertung](statistics.de.md#wertung)).
- **Faire Startpunkte** aus den Averages und ein Bot auf deinem Niveau ([fairer Start](games.de.md#fairer-start)).
- **Trainingspläne** spielen mehrere Trainingsspiele nacheinander, mit einem Plan des Tages auf der Anzeigetafel ([Trainingspläne](games.de.md#trainingspläne)).

### Version 2.1: Backups, Walk-on-Musik und Vollbild

Erschienen als 2.1.0 am 25. Oktober 2026.

- **Backups:** Ein gelöschtes Board hinterlässt ein Backup, und die Spieler zweier Boards werden zu einem ([Backups](statistics.de.md#backups)).
- **Walk-on-Musik,** ein neuer Blueprint, und Ereignisse, wenn ein Spiel beginnt und endet ([Walk-on music](automations.de.md#walk-on-music)).
- **Einen Spieler umbenennen,** oder aus zwei Namen ein Profil machen, mit allen Zahlen ([Spielerprofile](statistics.de.md#spielerprofile)).
- **Vollbild** am Board, mit einem Bildschirm, der anbleibt ([Vollbild](scoreboard.de.md#vollbild)).

### Version 2.0: HomeDarts for Autodarts

Erschienen als 2.0.0 am 21. Oktober 2026; die Details stehen im [Changelog](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/CHANGELOG.md#200-2026-10-21) (auf Englisch).

- **Ein eigener Name:** Die Integration heißt auf Wunsch von Autodarts jetzt HomeDarts for Autodarts, mit der Domain `homedarts` und einem eigenen Symbol; ihre Aktionen, Karten und Ordner folgen der Domain, etwa `homedarts.start_game` ([Von Autodarts zu HomeDarts](new-name.de.md), [Entscheidung 0026](decisions/0026-a-name-of-its-own.md), auf Englisch).
- **Die Boards kommen mit:** HomeDarts übernimmt die Boards, die unter dem alten Namen eingerichtet sind: ihre Entitäten mit ihren IDs, Verlauf und Statistiken, die Speicher von Training, Spielen und Berichten, die Highlights, Exporte und Voice-Packs und die Karten in den Dashboards; eine Reparatur listet die Automationen auf, die noch die alten Aktionen aufrufen ([Umsteigen](new-name.de.md#umsteigen)).
- **Keine Cloud-Verknüpfung:** Die vorbereitete Verknüpfung mit der Autodarts-Cloud ist entfernt, weil Autodarts keine Client-IDs an Dritte vergibt; HomeDarts arbeitet lokal, und Online-Matches kommen über Tools for Autodarts ([Entscheidung 0025](decisions/0025-no-cloud-link.md), auf Englisch).

### Version 1.18: Gruppen und Aufsteiger beim Turnierstart

Erschienen als 1.18.0 am 19. Oktober 2026; die Details stehen im [Changelog](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/CHANGELOG.md#1180-2026-10-19) (auf Englisch).

- **Gruppen und Aufsteiger:** *Turniergruppen* und *Turnier Weiter je Gruppe* kommen zu den Turnier-Einstellungen: *Turnier starten* und `homedarts.start_tournament` spielen mit ihnen Gruppen und K.-o.-System, und der Bildschirm für ein neues Spiel übernimmt sie als Vorgabe ([Turniere](entities.de.md#turniere)).
- **Im HACS-Standardkatalog:** In HACS, heute dem Marketplace von Home Assistant, nach *Autodarts* suchen und installieren, ohne vorher ein benutzerdefiniertes Repository hinzuzufügen ([Installieren](installation.de.md#aus-dem-marketplace-empfohlen)). Am 20. Oktober 2026 ([hacs/default#11306](https://github.com/hacs/default/pull/11306)).

### Version 1.17: große Turniere, Streaming und Granboard

Erschienen als 1.17.0 am 19. Oktober 2026; die Details stehen im [Changelog](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/CHANGELOG.md#1170-2026-10-19) (auf Englisch).

- **Turniere bis 32 Spieler:** Ein K.-o.-System mit bis zu 32 Spielern, ein Doppel-K.-o.-System und Gruppen mit K.-o.-System, mit den Tabellen der Gruppen und der Verliererrunde auf der Anzeigetafel ([Turniere](games.de.md#turniere)).
- **Ein Turnier auf mehreren Boards:** Ein Turnier auf zwei oder mehr Boards zugleich, Autodarts-Boards und Dartscheiben ohne Autodarts gleichermaßen, mit dem voraussichtlichen Ende des Turniers auf jeder Anzeigetafel ([Ein Turnier auf mehreren Boards](games.de.md#ein-turnier-auf-mehreren-boards)).
- **Random Cricket und Hidden Cricket:** Cricket auf sechs Zahlen von 1 bis 20, für jedes Leg neu gezogen, und dem Bull, wie bei Scolia, Granboard und Dartsmind; Hidden Cricket hält die Zahlen verborgen, bis ein Dart eine findet, und beide spielen auch gegen den Bot und in Turnieren ([Random Cricket](games.de.md#random-cricket), [Hidden Cricket](games.de.md#hidden-cricket)).
- **Stream-Overlay und Highlight-Clips:** Die Anzeigetafel allein über dem Bild eines Streams in OBS Studio oder Streamlabs, und jeder große Moment als MP4-Clip neben seinem Highlight-Foto ([Stream-Overlay](scoreboard.de.md#stream-overlay), [Highlight-Clips](automations.de.md#highlight-clips)).
- **Fragen an Assist:** „Wie ist mein Schnitt heute?“, „Wie viele 180er diese Woche?“, „Was ist mein höchster Checkout?“, „Wer führt die Bestenliste an?“ und „Wohin soll ich zielen?“ an Assist, auf Deutsch, Englisch, Spanisch, Französisch und Niederländisch, beantwortet aus den Statistiken des Boards ([Blueprint](automations.de.md#ask-assist-about-your-darts)).
- **Blueprints, die mit der Integration kommen:** Alle fünfzehn Blueprints auf der Blueprint-Seite, ohne sie zu importieren, und jedes Update bringt ihre neuen Versionen; ein Blueprint, den du geändert hast, bleibt deiner ([Updates der Blueprints](automations.de.md#updates-der-blueprints)).
- **Granboard über Bluetooth:** *(experimentell)* Ein Granboard schickt seine Darts über Bluetooth, auch über einen ESPHome-Bluetooth-Proxy, für jedes Spiel, das Training und die Statistiken, ohne dass jemand einen Dart eingibt ([Dartscheiben über Bluetooth](bluetooth.de.md)). An einem echten Board noch nicht geprüft (siehe [Als Nächstes](#als-nächstes)).

### Version 1.16: Pixelanzeigen, Chromecast und Caller in deiner Sprache

Erschienen als 1.16.0 am 18. Oktober 2026; die Details stehen im [Changelog](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/CHANGELOG.md#1160-2026-10-18) (auf Englisch).

- **Der Spielstand auf einer Pixelanzeige:** Der Blueprint *Autodarts: score display* zeigt das Übungsspiel auf einer AWTRIX 3, etwa der Ulanzi TC001, oder auf einem PixelIt am Board: die Restpunkte nach jedem Dart, den Checkout-Weg, eine 180, ein Überwerfen und den Sieger ([Spielstand](automations.de.md#spielstand-auf-einer-awtrix-oder-einem-pixelit)).
- **Die Anzeigetafel über Chromecast:** Home Assistant Cast zeigt die Karten und das automatische Dashboard auf einem Fernseher mit Chromecast oder auf einem Google Nest Hub ([Home Assistant Cast](scoreboard.de.md#auf-dem-fernseher-mit-home-assistant-cast)).
- **Ansagen in der Sprache von Home Assistant:** Der Dart-Caller, der Übungs-Caller, der Trainings- und der Wochenbericht sprechen die Sprache von Home Assistant, auf Deutsch, Englisch, Niederländisch, Französisch und Spanisch, ohne eigene Nachricht ([Ansagen](automations.de.md#ansagen-in-der-sprache-von-home-assistant)).
- **Ein Caller für blinde und sehbehinderte Spieler:** Der Caller der Anzeigetafel sagt jeden Dart an, sobald er landet, den Checkout-Weg nach jedem Dart und das nächste Ziel eines Trainings- oder Partyspiels, auch aus einem Voice-Pack ([Für blinde und sehbehinderte Spieler](scoreboard.de.md#für-blinde-und-sehbehinderte-spieler)).
- **Die Cloud-Verknüpfung:** Vorbereitet und verborgen: die Momente von Online-Matches aus der Autodarts-Cloud, ohne Browser-Erweiterung, als dieselben Board-Ereignisse wie von der Online-Brücke, auch für Boards ohne Board Manager in deinem Netzwerk wie Lens. Entfernt, weil Autodarts keine Client-IDs an Dritte vergibt ([Entscheidung 0025](decisions/0025-no-cloud-link.md), auf Englisch; siehe [Nicht geplant](#nicht-geplant)).
- **Schneller auf einem Raspberry Pi:** Jede Aktion speichert das Training einmal statt zweimal, Stellwürfe sind in einem Zehntel der Zeit gefunden, und Home Assistant lädt die Integration bis zu einer halben Sekunde schneller ([Stellwürfe](how-it-works.de.md#stellwürfe)).

### Version 1.15: drei Partyspiele, Voice-Packs und eine Live-Demo

Erschienen als 1.15.0 am 18. Oktober 2026; die Details stehen im [Changelog](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/CHANGELOG.md#1150-2026-10-18) (auf Englisch).

- **Bermuda, Round the World und Gotcha:** Drei weitere Partyspiele für einen bis acht Spieler, wie auf play.autodarts.io, vom Bildschirm für ein neues Spiel, per Sprache oder mit `homedarts.start_game` ([Partyspiele](games.de.md#partyspiele)).
- **Voice-Packs:** Die Caller spielen aufgenommene Ansagen ab, und ein Voice-Pack von darts-caller funktioniert, wie es ist; *Voice-Pack erzeugen* nimmt ein vollständiges Pack mit jeder Text-to-Speech-Engine von Home Assistant auf, etwa Piper ([Voice-Packs](scoreboard.de.md#voice-packs)).
- **Live-Demo:** Die [Live-Demo](https://dennis-otto.github.io/homedarts-for-autodarts/demo/index.html?lang=de) spielt ein 501 gegen den Bot, ein Cricket-Spiel und ein Turnier mit den Karten im Browser, auch auf dem Handy und in fünf Sprachen, ohne dass du etwas installierst.

### Version 1.14: das beste Ziel aus der eigenen Streuung

Erschienen als 1.14.0 am 14. Oktober 2026; die Details stehen im [Changelog](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/CHANGELOG.md#1140-2026-10-14) (auf Englisch).

- **Wohin zielen:** Ein vierter Modus des Trefferbilds, die Zielkarte, färbt die Scheibe nach den Punkten pro Dart, die die Streuung deiner eigenen Darts an jeder Stelle bringt, und zieht einen Ring um den besten Zielpunkt, verglichen mit der Triple 20, der Triple 19 und dem Bull, ab 30 Darts auf ein Triple; das Spielerprofil hat ihn für Automationen und Assist ([Wohin zielen](statistics.de.md#wohin-zielen)).
- **Sprachsteuerung auf Spanisch, Französisch und Niederländisch:** Spiele per Sprache starten und Darts per Sprache eingeben auch auf Spanisch, Französisch und Niederländisch, nicht nur auf Deutsch und Englisch, etwa „Juega 501 para Alex y Sam“, „Alex a fait 140“ oder „Dubbel 16“, mit Zahlen als Ziffern oder als Wörter ([Blueprint](automations.de.md#start-a-game-by-voice)).

### Version 1.13: die Regeln von play.autodarts.io

Erschienen als 1.13.0 am 14. Oktober 2026; die Details stehen im [Changelog](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/CHANGELOG.md#1130-2026-10-14) (auf Englisch).

- **X01 wie auf play.autodarts.io:** In- und Out-Modus *Straight*, *Double* und *Master*, der Bull-Modus *50/50*, in dem das Single-Bull 50 zählt, und eine Rundengrenze von 1 bis 50, nach der die niedrigste Restpunktzahl das Leg gewinnt; auf dem Bildschirm für ein neues Spiel, mit vier neuen Entitäten und in `homedarts.start_game`, auch gegen den Bot ([X01](games.de.md#x01)).

### Version 1.12: Darts per Sprache

Erschienen als 1.12.0 am 9. Oktober 2026; die Details stehen im [Changelog](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/CHANGELOG.md#1120-2026-10-09) (auf Englisch).

- **Darts per Sprache:** „Alex hat 140“, „Checkout mit zwei Darts“, „Triple 20“, „Nächster Spieler“ und „Rückgängig“ zu Assist, auf Deutsch und Englisch, mit einer Antwort in den Worten des Callers ([Blueprint](automations.de.md#enter-darts-by-voice)).
- **Antworten der Aktionen am Board:** `homedarts.enter_visit`, `homedarts.throw_dart`, `homedarts.next_player` und `homedarts.undo_visit` antworten in Worten: was eine Aufnahme gebracht und übrig gelassen hat, wer als Nächstes wirft oder warum sie abgelehnt haben ([Aktionen](entities.de.md#aufnahmepunkte-eingeben-homedartsenter_visit)).

### Version 1.11: Spielen ohne Autodarts

Erschienen als 1.11.0 am 9. Oktober 2026; die Details stehen im [Changelog](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/CHANGELOG.md#1110-2026-10-09) (auf Englisch).

- **Dartscheibe ohne Autodarts:** Jede Dartscheibe als eigenes Board, jeder Dart auf dem Tastenfeld der Live-Karte und der Anzeigetafel eingegeben, mit allen Spielen, dem Training und den Statistiken ([Anleitung](without-autodarts.de.md)).
- **Autodarts später:** Eine Dartscheibe ohne Autodarts wird zum Autodarts-Board, wenn eins kommt, und behält ihre Statistiken ([wie](without-autodarts.de.md#autodarts-später)).
- **Die Punkte einer Aufnahme:** X01-Aufnahmen als Punktzahl eingegeben, etwa 140, mit den Darts aufs Double beim Checkout ([wie](without-autodarts.de.md#darts-eingeben)).
- **Das Tastenfeld auf der Live-Karte:** Das Tastenfeld der Anzeigetafel unter den Darts der Live-Karte, mit *Nächster Spieler* und *Letzte Aufnahme zurück*, solange *Übungsspiel manuelle Eingabe* an ist ([Live-Karte](cards.de.md#live-karte)).

### Version 1.10: wie am Dartautomaten

Erschienen als 1.10.0 am 8. Oktober 2026; die Details stehen im [Changelog](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/CHANGELOG.md#1100-2026-10-08) (auf Englisch).

- Wild Mouse, auch als Minnesota Cricket bekannt: Cricket plus Doubles, Triples und Three in a Bed.
- Zielhilfen auf der Kreidetafel jedes Cricket-Spiels, und Darts ohne Wirkung werden durchgestrichen.
- Konfetti und ein goldenes Leuchten bei 180, Game Shot und Match auf der Anzeigetafel.
- So wird gespielt: jedes Spiel kurz erklärt auf dem Bildschirm für ein neues Spiel.
- Partyspiele für bis zu acht Spieler.
- Eine Entnahme, die Board Manager 2.0.2 nie beendet, löst sich von selbst.
- Animationen und Diagramme der neuen Spiele, und was sich beim Umstieg von Autodarts 1.x auf 2.x ändert.

### Version 1.9: Spiele per Sprache

Erschienen als 1.9.0 am 29. September 2026; die Details stehen im [Changelog](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/CHANGELOG.md#190) (auf Englisch).

- Ein Blueprint, der ein Spiel startet, wenn du es Assist sagst, zum Beispiel „Starte 501 für Alex und Sam“ oder „Starte das Spiel Cricket für Alex“, auf Deutsch und Englisch, mit einer Antwort in Worten.
- Was die Maus als Tooltip zeigt, zeigt auch ein Tipp.
- Die Spieleinstellungen des automatischen Dashboards in einer eigenen Ansicht.

### Version 1.8: jede Karte auf jedem Bildschirm

Erschienen als 1.8.0 am 28. September 2026 und 1.8.1 am 29. September 2026; die Details stehen im [Changelog](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/CHANGELOG.md#180) (auf Englisch).

- Jede Karte passt vom 360-Pixel-Handy bis zum 27-Zoll-Touch-Monitor, hoch und quer, mit Bedienelementen von mindestens 40 Pixeln für den Finger.
- Korrekturen auch auf der Live-Karte, mit Lupe und Zoom auf jedem Touch-Bildschirm.
- Ein Stift zeigt, was ein Tipp bearbeitet, ein Pfeil, was er öffnet; Zustände wechseln mit ruhigen Animationen.
- Die Doubles-Karte zählt jeden Treffer auf ein Double, in jedem Spiel.
- Nichts auf den Karten ändert seine Höhe, solange ein Spiel läuft.

### Version 1.7: Dart-Positionen, auf die du dich verlassen kannst

Erschienen als 1.7.0 am 28. September 2026; die Details stehen im [Changelog](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/CHANGELOG.md#170) (auf Englisch).

- Das Positionen-Trefferbild der Trainingskarte folgt jedem Dart live.
- Korrigierte Darts verlieren die falsch erkannte Position des Boards, oder sie bekommen die Stelle, die du auf der Scheibe der Anzeigetafel antippst, und damit gleich das Feld.

### Version 1.6: mehr Spiele, eine Spielauswahl, Berichte und Online-Matches

Erschienen als 1.6.0 am 27. September 2026; die Details stehen im [Changelog](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/CHANGELOG.md#160) (auf Englisch).

- **Mehr Spiele:** Cut-Throat Cricket, Tactics, Golf, Baseball und Count-Up; die Trainingsspiele 121-Checkout, Catch 40, JDC Challenge und Singles-Training.
- **Handicap und Teams:** Unterschiedliche X01-Startpunkte pro Spieler im selben Match, etwa 501 gegen 301, und zwei Teams zu zwei bei X01 und den Cricket-Spielen.
- **Offizielle Regeln:** Satzfolge der PDC, Match-Ergebnisse wie 3:2, Checkout-Wege wie in den Tabellen der Profis, Ausbullen nach den Regeln von WDF und PDC.
- **Eine Anzeigetafel, die Spiele startet:** Eine Spielauswahl am Board, ein Ruhemodus mit Bestenliste und die Bilder von Spielern, die mit Personen von Home Assistant verknüpft sind.
- **Berichte:** Ein Wochenbericht mit Blueprint, ein Trainingskalender über ein Jahr und Exporte als CSV oder JSON.
- **Highlights und Licht:** Eine Highlight-Galerie in der Medienansicht und ein Blueprint für Lichtshows.
- **Online-Matches:** *(experimentell)* Überwerfen, gewonnene Legs und Matches von Online-Matches über die Browser-Erweiterung Tools for Autodarts.
- **Turniermodus:** Jeder gegen jeden oder K.-o. für drei bis acht benannte Spieler an einem Board: Tabelle oder Turnierbaum auf der Anzeigetafel, das nächste Match startet von selbst, und die Ergebnisse fließen in die Spielerprofile.
- **Match-Zusammenfassung:** Averages, Checkout-Quote, höchster Checkout, 180er und bestes Leg jedes Spielers nach einem Match, auf der Anzeigetafel, der Live-Karte und in `match_won`.
- **Erfolge:** Meilensteine pro Spieler in Stufen, etwa die erste 180, ein Checkout ab 100, ein Neun-Darter oder eine Serie von zehn Tagen, jeweils mit einem Ereignis und als Abzeichen.
- **Trends und Trefferbilder pro Spieler:** Average, Checkout-Quote und Doppelquote pro Woche als Verlauf, das eigene Trefferbild jedes Spielers und eine Bestenliste mit den Rekorden aller Spieler.
- **Trefferbild der Dart-Positionen:** Ein Trefferbild, das zeigt, wo jeder Dart gelandet ist, aus den Positionen, die das Board meldet, mit der Streuung in Millimetern; die Karte wechselt zwischen Feldern, Zahlen und Positionen.
- **Ein Bot und Korrekturen:** Ein Bot mit Stärke 20 bis 120 bei X01 und den Cricket-Spielen, Korrekturen mit einem Tipp, von Hand eingegebene Darts per Tastenfeld, das Zurücknehmen der letzten Aufnahme und Stellwürfe, wo kein Checkout möglich ist.
- **Niederländisch, Französisch und Spanisch:** Die Integration, die Karten und der Caller in drei weiteren Sprachen, mit Tests, die jede Sprache vollständig halten.
- **Dokumentation:** Bebilderte Anleitungen zu Spielen, zur Anzeigetafel und zur Statistik, ein Glossar und ein Abschnitt zur Barrierefreiheit.

### Version 1.5: Partyspiele, Spielerprofile, Doubles und ein Caller

- Shanghai, Halve-It und Killer für einen bis vier Spieler; X01 von 101 bis 1001 mit Double-In und Ausbullen.
- Spielerprofile mit Statistik und Bestleistungen pro Name, Match-Verlauf und direkten Vergleichen sowie eine Spielerkarte.
- Eine Doppelanalyse mit der Quote jedes Doubles, eine Doubles-Karte und persönliche Checkout-Wege.
- Ein Caller in der Anzeigetafel, der das Spiel über den Browser ansagt, standardmäßig aus.
- `homedarts.delete_player` löscht ein Spielerprofil, etwa nach einem Tippfehler im Namen.

### Version 1.4: Cricket, Anzeigetafel und Bestleistungen

- Cricket für einen bis vier Spieler mit Marks, geschlossenen Zahlen, Punkten und Marks pro Runde sowie einer Kreidetafel in der Live-Karte.
- Eine Anzeigetafel als Karte und als Vollbild-Ansicht für einen Bildschirm am Board, lesbar vom Abwurf aus.
- Bestleistungen mit einem Ereignis, sobald eine fällt, eine Trainingsserie in Tagen und ein Tagesziel.
- `homedarts.start_game` startet X01, Cricket oder ein Trainingsspiel mit Spielern, Namen und Format in einer Aktion.
- Erkennungsqualität: der Anteil korrigierter Darts, mit einer Reparatur, die das Board nachkalibriert, wenn er steigt.

### Version 1.3: Matches, Trainingsspiele und Statistik

- X01-Matches für zwei bis vier Spieler an einem Board: Nach dem Ziehen der Darts ist der Nächste dran, mit Legs, Sätzen, Spielernamen und Anzeigetafel in der Live-Karte.
- Trainingsspiele: Around the Clock, Doppeltraining, Checkout-Training und Bob's 27, mit umrandetem Ziel auf der Scheibe.
- Übungsstatistik: First-9-Average, Checkout-Quote, Doppelquote und Legs pro Tag.
- Zwei Blueprints: ein Übungs-Caller und ein Highlight-Foto nach einer 180 oder einem Checkout.

### Version 1.2: Übungsspiele und Live-Kameras

- X01-Übungsspiele (301, 501, 701) am lokalen Board: Restpunkte, Überwerfen, Double-Out, Checkout-Wege und die letzten 10 Legs, mit den Ereignissen `bust` und `leg_won`.
- Ein Übungsspiel-Bereich in der Live-Karte mit Checkout-Weg und nächstem Zielfeld sowie die Steuerung des Übungsspiels im automatischen Dashboard.
- Live-Kamerastreams von Board Manager 2 statt Standbildern.
- Kamerazustand direkt nach dem Start oder Stopp der Erkennung statt erst nach der nächsten Abfrage.

### Version 1.1: Trainingssessions

- Trainingssessions, die mit dem ersten Dart oder bewusst beginnen, nach einer Pause enden und eine Übersicht der letzten 20 Sessions behalten.
- Die Ereignisse `session_started` und `session_ended` und ein siebter Blueprint, der Licht, Erkennung und Kalibrierung an die Session koppelt.
- Die letzten Aufnahmen in der Live-Karte, Sessionstatus und vergangene Sessions in der Trainingskarte.
- Details zum Board-PC aus Board Manager 2: Betriebssystem, Prozessor und Erkennungssoftware.

### Version 1.0: das lokale Fundament

Enthalten, alles ohne Autodarts-Cloud:

- Lokale Echtzeitverbindung zu Board Manager 1 und 2 mit automatischer Erkennung.
- Steuerung, Board-Einstellungen, Kamerazustand und Board-Manager-Updates.
- Trainingsanalyse mit Treffern pro Feld, Aufnahmeverlauf und dem Ereignis `visit_completed`.
- Drei Dashboard-Karten, ein automatisches Dashboard und sechs Blueprints.
- Dokumentation auf Englisch und Deutsch.
