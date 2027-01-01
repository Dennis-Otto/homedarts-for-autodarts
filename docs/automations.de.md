---
description: "Automationen während des Spiels: Licht bei einer 180, Punkte ansagen, ein Checkout feiern. Blueprints, Board-Ereignisse und Beispiele für dein Board."
---

# Automationen

[← Dokumentation](README.de.md) · [English](automations.md)

Dein Board ist schnell genug für Automationen, die *während* des Spiels passieren. Das Licht flackert in dem Moment, in dem der dritte Dart einer 180 landet, und der Lautsprecher ruft die Punkte, bevor du am Board bist.

**Auf dieser Seite:** [Deine erste Automation](#deine-erste-automation) · [Blueprints](#blueprints) · [Einstellungen der Blueprints](#einstellungen-der-blueprints) · [Board-Ereignisse](#board-ereignisse) · [Beispiele](#beispiele) · [Online-Matches](#online-matches-experimentell) · [Automationen älterer Versionen anpassen](#automationen-älterer-versionen-anpassen)

## Deine erste Automation

Noch nie eine geschrieben? In einer Minute blinkt dein Licht bei einer 180 golden:

1. Öffne **Einstellungen → Automationen & Szenen → Blueprints** und wähle **HomeDarts: light show**.
2. Wähle unter **Board events** die Entität *Ereignisse* deines Boards.
3. Wähle unter **Flash your lights** deine Lampen.
4. Wähle **Speichern** und gib ihr einen Namen.
5. Öffne das Menü ⋮ der Automation und wähle **Aktionen ausführen**: Das Licht blinkt wie bei einer 180 und ist danach wie vorher.

<img src="images/de/blueprint-light-show.png" alt="Eine neue Automation aus dem Blueprint Light show: seine Beschreibung, die Entität Ereignisse des Boards und der Abschnitt Flash your lights mit den Lampen und den Momenten, eine 180, ein High Finish, ein gewonnenes Leg, Match und Turnier" width="760">

**Aktionen ausführen** zeigt bei jedem dieser Blueprints ohne einen Dart, was er tut: Die Caller sagen eine Zahl auf deinen Lautsprechern, die Berichte senden, was sie jetzt senden würden, die Entnahme führt ihre beiden Aktionen aus, und die für Assist sagen dir, was du sagen kannst. Am Board selbst schaltest du *Übungsspiel manuelle Eingabe* ein, startest ein 501 und gibst auf dem Tastenfeld der [Anzeigetafel](scoreboard.de.md#darts-korrigieren-und-eingeben) 180 ein.

Und dann? Die [Caller](#welcher-caller) brauchen deine Lautsprecher und eine Stimme, der [Training report](#training-report) eine Entität und [Start a game by voice](#start-a-game-by-voice) gar nichts. Für eigene Effekte siehe [die Lichtshow mit WLED](#lichtshow-mit-wled-und-anderem-licht).

## Blueprints

Blueprints sind fertige Automationen, und die Integration bringt alle siebzehn mit: Sobald dein erstes Board eingerichtet ist, stehen sie auf der Blueprint-Seite, **Einstellungen → Automationen & Szenen → Blueprints**. Blueprint wählen, Board und Geräte auswählen, fertig. Sie brauchen Home Assistant ab 2026.8, und jedes Update der Integration bringt ihre neuen Versionen mit, siehe [Updates der Blueprints](#updates-der-blueprints).

[![Home Assistant öffnen und deine Blueprints anzeigen.](https://my.home-assistant.io/badges/blueprints.svg)](https://my.home-assistant.io/redirect/blueprints/)

Du weißt nicht, welcher passt? Geh davon aus, was dein Zuhause tun soll:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/de/choose-blueprint-dark.png">
  <img src="images/de/choose-blueprint-light.png" alt="Welcher Blueprint passt: Für Licht, Musik, eine Pixelanzeige, Fotos und Jubel nimm die Blueprints Light show, Walk-on music, Score display, Celebrate a visit score, Highlight photo oder Takeout actions. Zum Ansagen der Darts nimm den Dart caller für jedes Spiel außer dem Übungsspiel, auch Online-Matches, und den Practice caller für das Übungsspiel; der Caller der Anzeigetafel braucht keine Lautsprecher in Home Assistant. Für ein Board, das sich selbst versorgt, nimm Start and stop detection automatically, Board problem alert oder Training session routine. Für eine Zusammenfassung deines Trainings oder eine Erinnerung daran nimm den Training report jeden Tag, den Weekly report oder den Training reminder. Um mit Assist zu sprechen, nimm Start a game by voice, Enter darts by voice oder Ask Assist about your darts." width="560">
</picture>

- **Celebrate a visit score:** Führt deine Aktionen für Aufnahmen ab einer Mindestpunktzahl aus (Standard 180), sobald der dritte Dart landet. Die Aktionen können `score`, `darts`, `segments` und `game` nutzen. Eine überworfene Aufnahme zählt in X01 nichts, und die Aufnahmen des Bots zählen nur auf Wunsch.

    [![Blueprint „Celebrate a visit score“ importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDennis-Otto%2Fhomedarts-for-autodarts%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhomedarts%2Fvisit_score.yaml)

- **Dart caller:** Sagt jede Aufnahme mit einer beliebigen Sprachausgabe auf deinen Lautsprechern an, mit eigener Ansage für 180, auf Wunsch auch jeden einzelnen Dart. Während eines Übungsspiels schweigt er, das sagt der Übungs-Caller an. Die Texte sind Vorlagen.

    [![Blueprint „Dart caller“ importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDennis-Otto%2Fhomedarts-for-autodarts%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhomedarts%2Fdart_caller.yaml)

- **Takeout actions:** Aktionen, wenn du die Darts ziehst und wenn das Board wieder frei ist, zum Beispiel für helleres Boardlicht.

    [![Blueprint „Takeout actions“ importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDennis-Otto%2Fhomedarts-for-autodarts%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhomedarts%2Ftakeout.yaml)

- **Start and stop detection automatically:** Startet die Erkennung, sobald jemand am Board ist, und stoppt sie nach einer frei wählbaren Pause. Kameras und Board-PC können so ruhen.

    [![Blueprint „Start and stop detection automatically“ importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDennis-Otto%2Fhomedarts-for-autodarts%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhomedarts%2Fauto_detection.yaml)

- **Board problem alert:** Warnt nach einer Karenzzeit, wenn das Board offline geht oder eine Kamera ausfällt, und auf Wunsch, wenn ein Board mit Board Manager 2 seine Kalibrierung verliert. Eine Entwarnung kommt nur nach einer echten Warnung. Die Aktionen können `problem` und `recovered` nutzen.

    [![Blueprint „Board problem alert“ importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDennis-Otto%2Fhomedarts-for-autodarts%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhomedarts%2Fboard_alert.yaml)

- **Training report:** Tägliche Zusammenfassung mit Darts, 3-Dart-Average, höchster Aufnahme und 180ern; Tage ohne Darts werden übersprungen. Die Variable `summary` enthält den fertigen Satz.

    [![Blueprint „Training report“ importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDennis-Otto%2Fhomedarts-for-autodarts%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhomedarts%2Ftraining_report.yaml)

- **Training reminder:** Erinnert dich zu einer Uhrzeit deiner Wahl, standardmäßig um 19 Uhr, solange das Tagesziel von heute offen ist oder deine Trainingsserie heute Nacht endet, weil heute noch kein Dart geworfen wurde. Die Variable `reminder` enthält den fertigen Satz.

    [![Blueprint „Training reminder“ importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDennis-Otto%2Fhomedarts-for-autodarts%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhomedarts%2Ftraining_reminder.yaml)

- **Training session routine:** Beginnt eine [Trainingssession](entities.de.md#trainingssession), führt sie deine Aktionen aus, schaltet die Erkennung ein und kalibriert nach kurzer Wartezeit die Kameras. Endet sie, schaltet sie die Erkennung aus und führt deine Aktionen mit `reason`, `darts`, `average` und `duration_minutes` aus. Erkennungsschalter und Kalibrierungstaste sind optional.

    [![Blueprint „Training session routine“ importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDennis-Otto%2Fhomedarts-for-autodarts%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhomedarts%2Ftraining_session.yaml)

- **Practice caller:** Sagt das [Übungsspiel](entities.de.md#übungsspiel) auf deinen Lautsprechern an: „Sam, du brauchst 81“, wenn ein Checkout möglich ist, „Überworfen“ nach dem Überwerfen, den Game shot eines Legs oder Matches und auf Wunsch die Punkte jeder X01-Aufnahme, den Rest, den ein Stellwurf stellt, wenn kein Checkout möglich ist, und das Ausbullen. Die Texte sind Vorlagen.

    [![Blueprint „Practice caller“ importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDennis-Otto%2Fhomedarts-for-autodarts%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhomedarts%2Fpractice_caller.yaml)

- **Weekly report:** Schickt deine [Trainingswoche](entities.de.md#wochenbericht), wenn das Board sie beendet, standardmäßig montags um Mitternacht: Darts, Trainingszeit, Sessions, den 3-Dart-Average und seine Veränderung zur Vorwoche, beste Aufnahme, 180er, Checkout-Quote, Serie und neue Bestleistungen. Die Nachricht ist eine Vorlage; ohne eigene Aktionen erscheint der Bericht in den Benachrichtigungen von Home Assistant.

    [![Blueprint „Weekly report“ importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDennis-Otto%2Fhomedarts-for-autodarts%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhomedarts%2Fweekly_report.yaml)

- **Highlight photo:** Macht ein Bild mit einer Board-Kamera nach einer Aufnahme ab 180 Punkten (einstellbar) oder einem Checkout im Übungsspiel, solange die Darts noch im Board stecken. Es speichert das Bild in der [Highlight-Galerie](#highlight-galerie) und führt deine Aktionen aus, die `photo_url`, `photo`, `image`, `message`, `score`, `checkout` und `who` nutzen können.

    [![Blueprint „Highlight photo“ importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDennis-Otto%2Fhomedarts-for-autodarts%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhomedarts%2Fhighlight_photo.yaml)

- **Light show:** Lässt die Lampen, die du wählst, bei einer 180, einem High Finish und einem Sieg blinken, [ohne weitere Einstellung](#deine-erste-automation). Oder er spielt deine eigenen Effekte, etwa WLED-Presets, beim Start eines Spiels, bei einer 180, einem High Finish, beim Überwerfen, bei einem gewonnenen Leg oder Match, einer Bestleistung, dem Tagesziel, einem gewonnenen Ausbullen, einem Erfolg und dem Sieger eines Turniers, auf Wunsch auch bei der Entnahme und in [Online-Matches](online-matches.de.md). Danach kann er dein Licht wiederherstellen und die Erkennung während eines Effekts pausieren.

    [![Blueprint „Light show“ importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDennis-Otto%2Fhomedarts-for-autodarts%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhomedarts%2Flight_show.yaml)

- **Walk-on music:** Spielt den Walk-on-Song jedes Spielers auf deinen Lautsprechern, wenn ein Spiel beginnt, einen nach dem anderen bis zum ersten Dart, und den Song des Siegers nach dem Match, wie die Walk-ons der Profis. Die Songs sind Dateien, benannt nach den Spielern, etwa `alex.mp3`, mit `default.mp3` für alle anderen.

    [![Blueprint „Walk-on music“ importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDennis-Otto%2Fhomedarts-for-autodarts%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhomedarts%2Fwalk_on.yaml)

- **Score display:** Zeigt das [Übungsspiel](games.de.md) auf einer Pixelanzeige am Board, einer AWTRIX 3 oder einem PixelIt: den Punktestand nach jedem Dart mit dem Weg eines Checkouts und für ein paar Sekunden eine 180, ein Überwerfen, ein gewonnenes Leg und den Sieger. Wird das Spiel ausgeschaltet, oder nach der Wartezeit, zeigt die Anzeige wieder ihre Uhr.

    [![Blueprint „Score display“ importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDennis-Otto%2Fhomedarts-for-autodarts%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhomedarts%2Fscore_display.yaml)

- **Start a game by voice:** Startet ein Übungsspiel, wenn du es Assist sagst, etwa „Starte 501 für Alex und Sam“, „Starte das Spiel Cricket für Alex“ oder „Spiele 501 gegen den Bot“, auf Deutsch, Englisch, Spanisch, Französisch oder Niederländisch. Assist antwortet mit Spiel und Spielern oder mit dem, was nicht gepasst hat.

    [![Blueprint „Start a game by voice“ importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDennis-Otto%2Fhomedarts-for-autodarts%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhomedarts%2Fstart_game_by_voice.yaml)

- **Enter darts by voice:** Gibt die Darts eines Spiels ein, wenn du sie Assist sagst, wie am Dartautomaten: die Punkte einer Aufnahme, etwa „Alex hat 140“ oder „140 Punkte“, einen Checkout, einen einzelnen Dart wie „Triple 20“, den nächsten Spieler, Rückgängig und „Dart löschen“, auf Deutsch, Englisch, Spanisch, Französisch oder Niederländisch. Assist antwortet in den Worten des Callers der Anzeigetafel: was die Aufnahme übrig lässt und wer als Nächstes wirft, oder warum es nicht ging.

    [![Blueprint „Enter darts by voice“ importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDennis-Otto%2Fhomedarts-for-autodarts%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhomedarts%2Fenter_darts_by_voice.yaml)

- **Ask Assist about your darts:** Beantwortet deine Fragen zu den Darts, etwa „Wie ist mein Schnitt heute?“, „Wie viele 180er diese Woche?“, „Was ist mein höchster Checkout?“, „Wer führt die Bestenliste an?“ oder „Wohin soll ich zielen?“, auf Deutsch, Englisch, Spanisch, Französisch oder Niederländisch, aus den Statistiken des Boards. Assist antwortet in der Sprache deiner Frage.

    [![Blueprint „Ask Assist about your darts“ importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDennis-Otto%2Fhomedarts-for-autodarts%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhomedarts%2Fask_about_darts.yaml)

Die Buttons importieren einen Blueprint von GitHub, etwa einen, den du gelöscht hast. Ohne My Home Assistant öffnest du **Einstellungen → Automationen & Szenen → Blueprints → Blueprint importieren**. Dort fügst du den Link zur Datei aus [`blueprints/automation/homedarts`](https://github.com/Dennis-Otto/homedarts-for-autodarts/tree/main/blueprints/automation/homedarts) ein. Ein importierter Blueprint bleibt aktuell wie die anderen.

Die Blueprints sind auf Englisch beschriftet. Ihre Ansagen, der Trainings- und der Wochenbericht sprechen von sich aus die [Sprache von Home Assistant](#ansagen-in-der-sprache-von-home-assistant), und ihre Texte kannst du beim Anlegen frei wählen.

<img src="images/de/blueprints.png" alt="Die Blueprint-Seite von Home Assistant mit den siebzehn HomeDarts-Blueprints, von den Fragen an Assist zu deinen Darts bis zum Wochenbericht, und ihren Dateinamen" width="760">

### Updates der Blueprints

Die Blueprints gehören zur Integration und passen deshalb immer zu ihr: Nach einem Update im Marketplace und dem Neustart von Home Assistant ist jeder Blueprint, den du nicht geändert hast, die Version des neuen Release. Die Integration hält sie in `/config/blueprints/automation/Dennis-Otto/`, dem Ordner, in dem der Import von Home Assistant die Blueprints dieses Repositorys speichert. Ein früher importierter Blueprint ist also dieselbe Datei und wird ebenfalls aktualisiert.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/de/blueprint-updates-dark.png">
  <img src="images/de/blueprint-updates-light.png" alt="Was jeder Start von Home Assistant mit einem Blueprint der Integration macht: Die Integration sucht die Datei jedes ihrer Blueprints in blueprints/automation/Dennis-Otto. Eine fehlende Datei wird installiert, außer du hast sie gelöscht, dann bleibt sie gelöscht. Eine Datei mit der Version der Integration bleibt, wie sie ist. Eine frühere Version, die niemand geändert hat, so wie die Integration sie mitgebracht oder Home Assistant sie importiert hat, wird aktualisiert, und die Automationen daraus werden mit ihren Einstellungen neu geladen. Eine Datei, die du geändert hast, bleibt, mit einer Reparatur, die die Version der Integration anbietet." width="560">
</picture>

- **Von dir geändert:** Einen Blueprint, den du bearbeitet hast, lässt die Integration, wie er ist. Eine Reparatur unter **Einstellungen → System → Reparaturen**, *Blueprint nicht aktualisiert*, bietet die Version der Integration an und fragt zuerst: **Meine Datei ersetzen** übernimmt diese Version, sobald du bestätigst, und **Meine Datei behalten** lässt deine, wie sie ist, und legt den Hinweis zu den ignorierten Reparaturen, aus denen du sie später noch ersetzen kannst. Ändert ein späteres Release den Blueprint, fragt sie erneut.
- **Von dir gelöscht:** bleibt gelöscht. Sein Button oben importiert ihn wieder.
- **Deine Automationen** behalten ihre Einstellungen, und die aus einem aktualisierten Blueprint werden sofort neu geladen.
- **Blueprint erneut importieren** im Menü eines Blueprints brauchst du nicht mehr. Es holt den Blueprint aus dem Hauptzweig auf GitHub, der deinem Release voraus sein kann; die Integration behandelt ihn dann als geändert und bietet die Version an, die zu deinem Release gehört.
- **Ein eigener Blueprint:** Um einen Blueprint zu ändern und trotzdem die neuen Versionen des Originals zu bekommen, speichere deine Kopie unter einem anderen Namen, etwa `/config/blueprints/automation/Dennis-Otto/meine_light_show.yaml`. Die Integration kümmert sich nur um die Dateien mit den Namen ihrer Blueprints.

Die Integration vergleicht, was ein Blueprint tut, nicht seine Kommentare oder sein Layout: Ein Update ersetzt einen unveränderten Blueprint samt Kommentaren, die du ergänzt hast. Ein Update ersetzt auch eine frühere Version, in der du nur die Optionen einer Einstellung geändert hast, etwa einen Bereich oder einen Filter; bis zum nächsten Update, das den Blueprint ändert, bleibt eine solche Änderung und bekommt die Reparatur.

### Welcher Caller?

- **Dart caller:** sagt jede Aufnahme an, in jedem Spiel am Board, etwa auch bei einem Online-Match. Während ein [Übungsspiel](entities.de.md#übungsspiel) der Integration läuft, schweigt er, damit er dem Übungs-Caller nie ins Wort fällt. Schalte *Stay silent in practice games* aus, wenn du den Übungs-Caller nicht nutzt.
- **Practice caller:** sagt an, worauf es im Übungsspiel ankommt: Rest, Überwerfen, Game shot und auf Wunsch das Ausbullen.
- **Caller der Anzeigetafel:** Die [Anzeigetafel](scoreboard.de.md#der-caller) sagt Aufnahmen und Übungsspiel mit einer Stimme an, über den Browser des Bildschirms am Board, oder mit Publikum und Filmen über [die Lautsprecher deines Zuhauses](speakers.de.md). Die Seite der Anzeigetafel muss dafür offen sein.

Alle drei sprechen ohne jede Einstellung die Sprache von Home Assistant, Deutsch, Englisch, Niederländisch, Französisch, Spanisch und Polnisch, und alle drei können mit einem Voice-Pack aus aufgenommenen Sounds ansagen, etwa einem von darts-caller: siehe [Voice-Packs der Caller](#voice-packs-der-caller) und [der Anzeigetafel](scoreboard.de.md#voice-packs).

## Einstellungen der Blueprints

Jeder Blueprint zeigt diese Einstellungen, wenn du eine Automation daraus anlegst: Wähle den Blueprint auf der Blueprint-Seite, fülle das Formular aus und speichere. Einstellungen mit Standardwert sind optional. **Aktionen ausführen** im Menü der Automation zeigt danach, was sie tut, siehe [deine erste Automation](#deine-erste-automation).

### Celebrate a visit score

| Einstellung | Standard | Was sie bewirkt |
| --- | --- | --- |
| Board events | | Die Entität *Ereignisse* deines Boards. |
| Minimum score | 180 | Die niedrigste Punktzahl einer Aufnahme, die die Aktionen auslöst. Eine Aufnahme aus drei Darts zählt, sobald ihr dritter Dart landet, eine kürzere beim Ziehen der Darts. |
| Actions | | Was nach einer solchen Aufnahme passiert. Nutzbar sind `score`, `darts`, `segments` und `game` (das Übungsspiel oder leer). |
| Also for the bot | aus | Führt die Aktionen auch für die Aufnahmen des [Bots](entities.de.md#bot) im Übungsspiel aus. Seine Darts stecken nicht im Board, deshalb bleiben seine Aufnahmen standardmäßig außen vor. |

Im Einzelnen:

- **Minimum score:** In einem X01-Spiel zählt eine Aufnahme, was vom Rest abgeht; eine überworfene löst also nichts aus.

### Dart caller

| Einstellung | Standard | Was sie bewirkt |
| --- | --- | --- |
| Board events | | Die Entität *Ereignisse* deines Boards. |
| Text-to-speech engine | | Die Sprachausgabe, etwa Home Assistant Cloud oder Piper. |
| Speakers | | Die Mediaplayer, die die Ansagen abspielen. |
| Language | leer | Die Sprache der Stimme, etwa `de-DE`; leer nutzt die Sprache der Sprachausgabe. |
| Voice options | leer | Optionen der Sprachausgabe, etwa `voice: ...` für eine andere Stimme. |
| Voice pack | leer | Ein [Voice-Pack](#voice-packs-der-caller) in `homedarts/voices` des Medienordners, etwa ein Pack von darts-caller. Seine Sounds sagen die Aufnahmen und Darts an, die es hat; den Rest spricht die Sprachausgabe. |
| Call every dart | aus | Sagt zusätzlich jeden Dart an, sobald er landet. Der dritte Dart wird nicht einzeln angesagt, weil gleich die Aufnahme folgt. |
| Stay silent in practice games | an | Überlässt die Ansagen dem Übungs-Caller, solange ein X01-, Cricket- oder Partyspiel der Integration läuft. |
| Visit message | `{{ call }}` | Wird nach einer Aufnahme gesagt: ihre Punkte oder „Keine Punkte“ für eine Aufnahme ohne, in der Sprache von Home Assistant. Nutzbar sind auch `score` (in einem X01-Spiel, was vom Rest abgeht, also `0` nach dem Überwerfen), `darts` und `segments`. |
| Message for 180 | `{{ call }}` | Wird nach einer 180 statt der normalen Ansage gesagt: „Einhundertachtzig!“ in der Sprache von Home Assistant. |
| Dart message | `{{ dart_name }}` | Wird für jeden Dart gesagt. Nutzbar sind `dart_name` (etwa `Triple 20`, `5`, `Bull` oder `Fehlwurf`, in der Sprache von Home Assistant), `segment` (etwa `T20`), `dart_score` und `dart_index`. |

Ein leerer Text bleibt stumm. `call` und `dart_name` sind die [Worte der Integration](#ansagen-in-der-sprache-von-home-assistant), mit einer älteren Version der Integration auf Englisch.

### Takeout actions

| Einstellung | Standard | Was sie bewirkt |
| --- | --- | --- |
| Board events | | Die Entität *Ereignisse* deines Boards. |
| When the takeout starts | keine | Läuft, wenn eine Hand zum Board greift, um die Darts zu ziehen. |
| When the board is clear | keine | Läuft, wenn alle Darts aus dem Board sind. |

Fülle mindestens eines der beiden Felder aus.

### Start and stop detection automatically

| Einstellung | Standard | Was sie bewirkt |
| --- | --- | --- |
| Presence | | Eine beliebige Ein/Aus-Entität, die an ist, solange jemand am Board ist: ein Präsenzmelder, das Raumlicht oder ein Helfer zum Ein- und Ausschalten. |
| Detection switch | | Der Schalter *Erkennung* deines Boards. |
| Stop after | 10 Minuten | Wie lange die Präsenz aus sein muss, bevor die Erkennung stoppt. |

Kombiniere diesen Blueprint nicht mit einem Erkennungsschalter in der *Training session routine*: Beide würden die Erkennung schalten.

Ist das Board noch aus, wenn jemand kommt, etwa weil sein PC mit dem Licht des Raums startet, beginnt die Erkennung fünf Sekunden nachdem das Board antwortet. Ein Board, das nur kurz weg ist, während jemand da ist, behält seine Erkennung, wie sie war.

Eine Erkennung, die du von Hand startest, während die Präsenz aus ist, läuft weiter. Ein Neustart von Home Assistant vergisst, wie lange die Präsenz schon aus ist: Ist niemand da und läuft die Erkennung, wenn Home Assistant startet, stoppt die Erkennung nach *Stop after*, auch eine von Hand gestartete. Auch das Speichern der Automation startet die Wartezeit neu, auch die nach einem Neustart, lässt eine von Hand gestartete Erkennung aber laufen; das Speichern anderer Automationen ändert nichts.

### Board problem alert

| Einstellung | Standard | Was sie bewirkt |
| --- | --- | --- |
| Board connection | | Der Sensor *Lokale Verbindung* deines Boards. |
| Camera problem | | Der Sensor *Kamerastörung* deines Boards. |
| Calibration problem | keiner | Optional. Der Sensor *Kalibrierungsproblem* eines Boards mit Board Manager 2. Braucht Version 2.3.0 oder neuer der Integration. |
| Grace period | 2 Minuten | Wie lange ein Problem dauern muss, bevor gewarnt wird, damit ein Neustart des Board Managers oder eine kurze Kalibrierung ruhig bleibt. |
| Alert actions | eine Benachrichtigung in Home Assistant | Wie du gewarnt wirst, etwa mit einer Benachrichtigung aufs Handy. `problem` ist `offline`, `cameras` oder `calibration` und `sensor` die Entität, die es meldet. |
| Recovery actions | keine | Laufen, wenn ein Problem vorbei ist, vor dem gewarnt wurde; `recovered` ist dann `true`. |

Im Einzelnen:

- **Calibration problem:** Er geht an, wenn das Board meldet, dass es nicht kalibriert ist oder seine letzte Kalibrierung fehlgeschlagen ist, für alle Kameras oder für eine.

Der Blueprint beobachtet nur diese Sensoren. Für jeden anderen Fehler des Boards nimm eine eigene Automation mit *Erkennungsstatus* im Zustand `error` als Auslöser.

Ein Problem zählt auch, wenn es beginnt, während der Sensor nicht verfügbar ist, etwa eine Kamera, die beim Neustart des Boards ausfällt. Endet ein Problem, während das Board offline ist, gibt es dafür keine eigene Entwarnung. War das Board länger als die Karenzzeit offline, folgt die Entwarnung der Verbindung; nach einem kürzeren Neustart bleibt eine Kamerastörung, die der Neustart behoben hat, ohne Entwarnung.

Ein Neustart von Home Assistant vergisst die Karenzzeiten: Ein Problem, das das Board beim Start von Home Assistant hat, warnt nach der Karenzzeit, auch wenn es vor dem Neustart schon gewarnt hat, und seine Entwarnung folgt wie gewohnt. Das Speichern der Automation behält ein Problem, das noch nicht gewarnt hat, weil seine Karenzzeit lief oder ein früheres Speichern noch auf seine Warnung wartete, und es warnt nach einer neuen Karenzzeit; ein Problem, das schon gewarnt hat, bleibt still. Das Speichern anderer Automationen ändert nichts.

Was dieser Blueprint und die [automatische Erkennung](#start-and-stop-detection-automatically) tun, wenn Home Assistant startet:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/de/restart-waits-dark.png">
  <img src="images/de/restart-waits-light.png" alt="Was die automatische Erkennung und der Board problem alert tun, wenn Home Assistant startet: Läuft die Erkennung, während niemand da ist, wartet die automatische Erkennung Stop after ab und stoppt die Erkennung, wenn immer noch niemand da ist; wer währenddessen kommt, lässt sie laufen. Ist das Board offline oder hat es eine Kamerastörung oder, falls gewählt, ein Kalibrierungsproblem, wartet der Board problem alert die Grace period ab und führt die Alert actions aus, wenn es noch dasselbe Problem ist; ein Problem, das währenddessen endet oder wiederkommt, übernehmen die gewohnten Auslöser" width="640">
</picture>

### Training report

| Einstellung | Standard | Was sie bewirkt |
| --- | --- | --- |
| Time | 21:00 | Wann der Bericht kommt. Wähle eine späte Uhrzeit: Darts zählen für den Tag, an dem sie geworfen werden. |
| Minimum darts | 1 | Kein Bericht, wenn heute weniger Darts geworfen wurden. |
| Training darts | | Der Sensor *Training Darts* deines Boards. Von ihm nimmt der Bericht auch den Rest. |
| Training 3-dart average, Training highest visit, Training 180s | von *Training Darts* | Andere Sensoren für diese Zahlen, nach denen der Bericht vor Version 2.12 gefragt hat. |
| Actions | eine Benachrichtigung in Home Assistant | Wie der Bericht kommt, etwa aufs Handy. Nutzbar ist `summary`, etwa „30 Darts, 3-Dart-Average 57,3, höchste Aufnahme 140, 1 × 180.“ in der Sprache von Home Assistant, und [was besser wurde](statistics.de.md#wirst-du-besser), wo das bekannt ist. |

Im Einzelnen:

- **Actions:** Nutzbar sind auch `darts`, `average`, `highest`, `scores_180` und `darts_today`.

Eine beendete Session behält ihre Summen bis zur nächsten. Deshalb prüft der Bericht den Sensor *Darts heute* desselben Boards und überspringt Tage ohne Darts. Ist dieser Sensor deaktiviert, entscheiden die Darts der Session. Für jeden Tag eine neue Session füge *Neue Trainingssession* deines Boards als letzte Aktion hinzu.

Kein Ereignis des Boards startet den Bericht. Deshalb nimmt er `summary` aus dem Attribut `summary` des Sensors *Training Darts*: Der Satz beschreibt die Session dieses Sensors, auch wenn die anderen Sensoren des Berichts von einem anderen Board kommen, und steht in der Sprache von Home Assistant (siehe [Ansagen in der Sprache von Home Assistant](#ansagen-in-der-sprache-von-home-assistant)). Ohne das Attribut, etwa mit einer Version der Integration vor der, die es eingeführt hat, schreibt er den Satz auf Englisch.

### Training reminder

| Einstellung | Standard | Was sie bewirkt |
| --- | --- | --- |
| Board | | Dein Board, dessen Sensoren *Darts heute* und *Trainingsserie* die Erinnerung liest. Das Ziel stellst du mit der Einstellung *Tagesziel* des Boards ein. |
| Time | 19:00 | Wann die Erinnerung kommt. Lass Zeit zum Trainieren: Darts zählen für den Tag, an dem sie geworfen werden. |
| Weekdays | jeden Tag | Die Tage, an denen du eine Erinnerung willst. |
| Minimum streak | 2 Tage | Erinnert an einem Tag ohne Darts erst ab so vielen Tagen in Folge an die Serie. An das offene Tagesziel erinnert sie in jedem Fall. |
| Actions | eine Benachrichtigung in Home Assistant | Wie du erinnert wirst, etwa auf dem Handy. Nutzbar ist `reminder`, ein Satz in der Sprache von Home Assistant. |

Im Einzelnen:

- **Actions:** `reminder` heißt etwa „Noch 10 Darts bis zu deinem Tagesziel von 10. Wirf heute einen Dart, um deine Serie von 2 Tagen zu halten.“ Nutzbar sind auch `left` (die Darts, die noch zum Ziel fehlen), `goal`, `darts_today` und `streak`.

An einem Tag mit erreichtem Ziel bleibt die Erinnerung still, ebenso an einem Tag mit Darts und ohne Ziel: Ein einziger Dart hält die Serie, die erst ein [ganzer Tag ohne Darts](statistics.de.md#bestleistungen-serie-und-tagesziel) beendet. Ohne *Tagesziel* erinnert sie nur an die Serie.

Kein Ereignis des Boards startet die Erinnerung. Deshalb nimmt sie `reminder` aus den Attributen `reminder` der Sensoren *Darts heute* und *Trainingsserie*, die den Satz enthalten, solange das Ziel offen ist und bis zum ersten Dart des Tages, in der Sprache von Home Assistant (siehe [Ansagen in der Sprache von Home Assistant](#ansagen-in-der-sprache-von-home-assistant)). Ohne die Attribute, etwa mit einer Version der Integration vor der, die sie eingeführt hat, schreibt sie den Satz auf Englisch.

### Training session routine

| Einstellung | Standard | Was sie bewirkt |
| --- | --- | --- |
| Board events | | Die Entität *Ereignisse* deines Boards. |
| Detection switch | keiner | Wird beim Start einer Session ein- und am Ende ausgeschaltet. |
| Calibration button | keine | Die Taste *Automatische Kalibrierung starten*, gedrückt nach dem Start der Erkennung. Hat der erste Dart die Session gestartet, entfällt sie, weil dieser Dart noch im Board steckt. |
| Wait before calibrating | 5 Sekunden | Gibt den Kameras Zeit zum Öffnen. |
| When a session starts | keine | Läuft zuerst, zum Beispiel um das Boardlicht einzuschalten. Das Board wird auch vorbereitet, wenn eine dieser Aktionen fehlschlägt. |
| When a session ends | keine | Läuft, nachdem die Erkennung gestoppt ist, mit `reason`, `darts`, `average` und `duration_minutes`. |
| Run for a new training session | aus | *Neue Trainingssession* beendet eine Session und startet sofort die nächste, etwa jeden Morgen per Automation. |

Im Einzelnen:

- **Run for a new training session:** Standardmäßig läuft das Board dann einfach weiter; schalte das ein, damit auch dann der ganze Ablauf läuft.

Lass die Kalibrierungstaste leer, wenn die Board-Einstellung *Beim Start kalibrieren* an ist: Das Board kalibriert dann beim Start der Erkennung von selbst. Kombiniere einen Erkennungsschalter hier nicht mit dem Blueprint, der die Erkennung automatisch startet und stoppt.

### Practice caller

| Einstellung | Standard | Was sie bewirkt |
| --- | --- | --- |
| Board events | | Die Entität *Ereignisse* deines Boards. |
| Text-to-speech engine, Speakers, Language, Voice options | | Wie beim Dart caller. |
| Voice pack | leer | Ein [Voice-Pack](#voice-packs-der-caller): Seine Sounds sagen die Punkte der Aufnahmen, Überworfen, Game shots, das Match und, wenn du allein spielst, was du brauchst, an; jede andere Ansage spricht die Sprachausgabe. |
| Score of a visit | leer | Wird bei jeder Aufnahme eines X01-Spiels gesagt; `{{ score }}` sagt, was vom Rest abgeht, `{{ visit_call }}` dasselbe in den Worten eines Callers. Leer bleibt stumm. |
| Checkout possible | `{{ call }}` | Wird gesagt, wenn die nächste Aufnahme das Leg beenden kann: „Sam, du brauchst 81“, allein „Du brauchst 81“. |
| No checkout, a setup | leer | Wird gesagt, wenn die nächste Aufnahme das Leg nicht beenden, aber ein Finish stellen kann, mit `leave` und `setup`; `{{ call }}` sagt „Sam, stell dir die 32“. |
| Next player | leer | Wird gesagt, wenn die nächste Aufnahme das Leg nicht beenden kann; `{{ call }}` sagt im Match „Sam ist dran.“. Leer bleibt stumm. |
| Bust | `{{ call }}` | Wird gesagt, wenn ein Dart die Aufnahme überwirft: „Überworfen“. |
| Leg won | `{{ call }}` | Wird gesagt, wenn ein Dart ein Leg gewinnt, das nicht das Match entscheidet: „Game shot, und das Leg, Sam!“, im Team-Match mit dem Namen des Teams. |
| Match won | `{{ call }}` | Wird gesagt, wenn ein Dart das Match entscheidet: „Game shot, und das Match, Sam!“, im Team-Match mit dem Namen des Teams. |
| Match drawn | `{{ call }}` | Wird gesagt, wenn das letzte Leg eines [Turniermatches](games.de.md#best-of-und-unentschieden) über eine gerade Zahl von Legs es ausgeglichen lässt. |
| Leg tied | `{{ call }}` | Wird gesagt, wenn ein Leg von [Shanghai](games.de.md#shanghai), [Halve-It](games.de.md#halve-it) oder [Bermuda](games.de.md#bermuda) mit mehreren Spielern gleichauf an der Spitze endet und deshalb noch einmal gespielt wird. |
| Leg won on the round limit | `{{ call }}` | Wird gesagt, wenn die niedrigste Restpunktzahl ein X01-Leg an der [Rundengrenze](games.de.md#x01) gewinnt, außer es entscheidet das Match: „Rundenlimit, und das Leg, Sam!“. |
| Match won on the round limit | `{{ call }}` | Wird gesagt, wenn die Rundengrenze das Match entscheidet: „Rundenlimit, und das Match, Sam!“. |
| Bull-off throw | leer | Wird gesagt, wenn der nächste Spieler zum Ausbullen wirft; `{{ call }}` sagt „Sam, dein Wurf aufs Bull“. Der erste Spieler des Ausbullens wird nicht aufgerufen, und niemand, der schon geworfen hat, neben den Dart des Spielers davor. |
| Bull-off won | leer | Wird gesagt, wenn das Ausbullen entscheidet, wer beginnt, zusammen mit der ersten Ansage des Matches; `{{ bull_off_call }}` sagt „Sam beginnt. Game on!“. Leer bleibt stumm. |
| Word for a player without a name | `Player` | Ergibt „Player 2“ in `who` deiner eigenen Texte, in einem Match ohne Namen. |
| Word for the bot | Bot | Das Wort für den [Bot](entities.de.md#bot) im Übungsspiel in `who` deiner eigenen Texte, etwa „Bot, you require 40“. |
| Call the bot by its name | aus | Nennt den Vornamen, den der Bot in diesem Match hat, etwa „Nora, du brauchst 40“. Jedes Match bringt einen anderen Namen und damit neue Sätze: Eine Stimme, die nach Zeichen kostet, spricht etwa dreimal so viele wie ohne. |

Im Einzelnen:

- **Score of a visit:** `visit_call` sagt „Keine Punkte“ für 0 und „Einhundertachtzig!“. Eine Aufnahme aus drei Darts wird angesagt, sobald ihr dritter Dart landet, eine kürzere oder eine als Punktzahl eingegebene zusammen mit dem nächsten Spieler. Überwerfen und Game shot haben eigene Ansagen. Braucht Version 2.9.0 oder neuer der Integration.
- **No checkout, a setup:** Leer nutzt den Text von *Next player*.
- **Match drawn:** `who` ist der Spieler, der dieses Leg gewonnen hat: „Game shot, und das Leg, Sam! Das Match endet unentschieden.“
- **Leg won on the round limit:** Die letzte Runde endete ohne Checkout. `rounds` ist die Zahl der Runden und `remaining` der Rest des Gewinners.
- **Bull-off throw:** Leer nutzt den Text von *Next player*.

`call` und `bull_off_call` sind die [Worte der Integration](#ansagen-in-der-sprache-von-home-assistant): die Beispiele oben mit Home Assistant auf Deutsch, in jeder anderen Sprache in dieser.

Die erste Aufnahme eines Spiels wird nicht angesagt, weil ein Spiel ohne Spielerwechsel beginnt. Mit [Ausbullen](games.de.md#ausbullen) eröffnet stattdessen die Ansage des Siegers das Spiel.

### Weekly report

| Einstellung | Standard | Was sie bewirkt |
| --- | --- | --- |
| Board events | | Die Entität *Ereignisse* deines Boards. |
| Minimum darts | 1 | Überspringt den Bericht einer Woche mit weniger Darts, etwa einer Urlaubswoche. Mit 0 kommt jede Woche. |
| Title | `{{ week_title }}` | Der Titel der Benachrichtigung, verfügbar als `title`: „Deine Dartwoche“ in der Sprache von Home Assistant. |
| Message | `{{ summary }}` | Der Text der Benachrichtigung, verfügbar als `message`: die Woche in wenigen Sätzen, in der Sprache von Home Assistant. |
| Notification actions | eine Benachrichtigung in Home Assistant | Wie der Bericht verschickt wird, etwa aufs Handy, siehe [unten](#deutscher-wochenbericht). |

Die Nachricht kann `darts`, `visits`, `sessions`, `training_minutes`, `average`, `average_change`, `highest_visit`, `scores_180`, `checkout_rate`, `legs`, `matches`, `streak`, `daily_goals`, `personal_bests` (wie viele es waren), `week_start`, `week_end` und `summary` nutzen, eine fertige Zusammenfassung in der Sprache von Home Assistant. Einen kürzeren eigenen Text zeigt der [deutsche Wochenbericht](#deutscher-wochenbericht). Das Board beendet die Woche an seinem *Tag des Wochenberichts* zur *Uhrzeit des Wochenberichts*, standardmäßig montags um Mitternacht.

### Highlight photo

| Einstellung | Standard | Was sie bewirkt |
| --- | --- | --- |
| Board events | | Die Entität *Ereignisse* deines Boards. |
| Camera | | Die Board-Kamera, die das Foto macht. Aktiviere vorher die Kamera-Entität; Kamera-Entitäten sind standardmäßig deaktiviert. |
| Visits from | 180 | Eine Aufnahme mit mindestens diesen Punkten bekommt ein Foto, sobald ihr dritter Dart landet. In einem X01-Spiel zählt eine Aufnahme, was vom Rest abgeht; eine überworfene bekommt also keines. |
| Checkouts | an | Auch ein Foto, wenn ein Übungsleg mit einem Checkout gewonnen wird. Beendet derselbe Dart eine Aufnahme und ein Leg, bekommst du ein Foto, mit dem Checkout-Text. |
| Save to the gallery | an | Speichert jedes Foto mit [`homedarts.save_highlight`](entities.de.md#highlight-foto-speichern-homedartssave_highlight), standardmäßig in der [Highlight-Galerie](#highlight-galerie) der Medienansicht. |
| Folder | leer | Leer für die Highlight-Galerie: `homedarts/highlights` im Medienordner, `/media/homedarts/highlights` unter Home Assistant OS und im Container, `/config/media/homedarts/highlights` in anderen Installationen. |
| Highlights kept | 1000 | Wie viele der neuesten Fotos die [Highlight-Galerie](#highlight-galerie) behält, jedes mit seinem Clip: Nach dem Speichern eines Fotos dort werden ältere gelöscht. `0` behält jedes Foto. |
| Actions | keine | Zum Beispiel eine Benachrichtigung, siehe [unten](#highlight-foto-aufs-handy). Optional, solange die Fotos in die Galerie gehen. |
| Message for a visit | `{{ score }}!` | Die `message` eines Aufnahme-Fotos. |
| Message for a checkout | `Checkout {{ checkout }}{{ ' by ' ~ who if who }}!` | Die `message` eines Checkout-Fotos. |
| Clip camera | leer | Optional, im eingeklappten Abschnitt *Clip*: eine Kamera mit Videostream, die das Board filmt, etwa eine Kamera im Raum oder die deines Streams. |
| Seconds before | 5 | Wie viel des Clips vor dem Moment des Fotos liegt. Dafür muss der Stream der Kamera vorher laufen: Schalte *Kamera-Stream vorladen* in den Einstellungen der Kamera-Entität ein. |
| Seconds after | 8 | Wie viel des Clips auf den Moment des Fotos folgt. |

Im Einzelnen:

- **Folder:** Ein anderer Ordner muss einer sein, in den Home Assistant schreiben darf, etwa `/media/darts` unter Home Assistant OS oder ein Ordner aus `allowlist_external_dirs`; außerhalb des Medienordners und von `www` hat ein Foto keine `photo_url`. Dateien in `www` sind ohne Anmeldung unter `/local/` erreichbar, deshalb bekommt ein Foto dort einen zufälligen Teil im Namen ([Datenschutz](entities.de.md#highlight-foto-speichern-homedartssave_highlight)).
- **Highlights kept:** Ein eigener Ordner wird nie aufgeräumt.
- **Clip camera:** Sie nimmt jeden Moment als [Clip](#highlight-clips) neben dem Foto auf und braucht deshalb *Save to the gallery*. Die Board-Kameras von Autodarts liefern Bilder, keinen Videostream; die Liste bietet nur Kameras mit einem an.

Deine Aktionen können nutzen:

- `photo_url`: die Adresse des gespeicherten Fotos, für eine Benachrichtigung der Home-Assistant-App, etwa `/media/local/homedarts/highlights/2026-09-26_21-05-33_Alex_180.jpg`.
- `photo`: die Datei, in der das Bild gespeichert wird.
- `image`: das Live-Bild der Kamera, für Fotos, die nicht gespeichert werden.
- `message`, `score`, `checkout` und `who` (der Spieler am Board, wenn das Übungsspiel ihn nennt).
- `clip` und `clip_url`: die Datei und die Adresse des [Clips](#highlight-clips), der aufgenommen wird, leer ohne Clip-Kamera oder ohne gespeichertes Foto. Die Aufnahme läuft im Hintergrund, die Aktionen bekommen also beides sofort und warten nicht auf sie; die Datei entsteht, wenn die Aufnahme endet, *Seconds after* später. Eine Benachrichtigung, die den Clip verlinkt, wartet erst so lange, etwa mit einem `delay`.

`photo` und `photo_url` sind leer, wenn kein Foto gespeichert wurde: *Save to the gallery* ist aus, die Kamera-Entität ist deaktiviert oder nicht verfügbar, die Kamera liefert kein Bild, oder Home Assistant darf nicht in den Ordner schreiben. Das Protokoll von Home Assistant sagt dann, was davon es war. In `www` ist `photo_url` die `/local/`-Adresse des Fotos. `photo_url` ist außerdem leer für einen Ordner außerhalb des Medienordners und von `www`, aus dem die App nicht laden kann. So ist `photo_url or image` immer ein Bild: das gespeicherte Foto oder das Live-Bild der Kamera.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/de/highlight-photo-dark.png">
  <img src="images/de/highlight-photo-light.png" alt="Wie das Highlight-Foto ein Foto speichert und was deine Aktionen bekommen: Nach einer hohen Aufnahme oder einem Checkout speichert homedarts.save_highlight mit Save to the gallery das Foto nur, wenn die Kamera-Entität aktiviert und verfügbar ist, die Kamera ein Bild liefert und Home Assistant in den Ordner schreiben darf; dann ist photo die gespeicherte Datei und photo_url ihre Adresse. Sonst wird nichts gespeichert, das Protokoll sagt warum, und photo und photo_url bleiben leer. Deine Aktionen laufen in jedem Fall, und photo_url or image ist das gespeicherte Foto oder das Live-Bild" width="480">
</picture>

Der Blueprint braucht Version 1.12.4 oder neuer der Integration, die `homedarts.save_highlight` mitbringt. Frühere Versionen des Blueprints speicherten mit `camera.snapshot`, das auch ein Foto meldete, das nie geschrieben wurde. Den neuen bringt das Update der Integration mit; deine Automation behält ihre Einstellungen. Eine *Clip camera* braucht eine Version der Integration nach 1.16.0, deren `homedarts.save_highlight` den Clip aufnimmt.

### Light show

| Einstellung | Standard | Was sie bewirkt |
| --- | --- | --- |
| Board events | | Die Entität *Ereignisse* deines Boards. |
| Lights | keine | Diese Lampen blinken dreimal in der Farbe des Moments, golden bei einer 180 und dem Sieger, grün bei einem Finish oder Leg, rot beim Überwerfen, und sind danach wie vorher. Lampen ohne Farben blinken in ihrer eigenen. |
| Flash at | 180, High Finish, Leg, Match und Turnier gewonnen | Die Momente, bei denen sie blinken. Lass einen Moment weg, der eigene Aktionen für dieselben Lampen hat. |
| Actions when a game starts | keine | Laufen, wenn ein [Spiel beginnt](entities.de.md#spiele-die-beginnen-und-enden), wie auch immer es eingerichtet wurde, etwa die Szene zum Spielen. `who` ist leer. |
| Actions for a 180 | keine | Laufen, sobald der dritte Dart einer 180 landet. |
| High finish from | 100 | Ein Übungsleg, das mit einem Checkout ab diesen Punkten gewonnen wird, ist ein High Finish. |
| Actions for a high finish | keine | Laufen bei einem High Finish, statt der Aktionen für ein gewonnenes Leg. |
| Actions for a bust | keine | Laufen, wenn ein Dart im Übungsspiel die Aufnahme überwirft. |
| Actions for a won leg | keine | Laufen, wenn ein Dart ein Übungsleg gewinnt. Das Leg, das ein Match entscheidet, spielt stattdessen die Aktionen für das Match. |
| Actions for a won match | keine | Laufen, wenn ein Dart ein Übungsmatch entscheidet. |
| Actions for a personal best | keine | Laufen, wenn ein Wert deine [Bestleistung](entities.de.md#bestleistungen-serie-und-tagesziel) übertrifft. |
| Actions for the daily goal | keine | Laufen, wenn die Darts von heute das Tagesziel erreichen. |
| Actions for a won bull-off | keine | Laufen, wenn das Ausbullen entscheidet, wer beginnt. |
| Actions for an achievement | keine | Laufen, wenn ein benannter Spieler eine neue Stufe eines [Erfolgs](entities.de.md#erfolge) erreicht. |
| Actions for a won tournament | keine | Laufen, wenn das letzte Match eines [Turniers](entities.de.md#turniere) zählt, nach den Aktionen für das gewonnene Match; `who` ist der Turniersieger. |
| React to the takeout | aus | Führt die beiden folgenden Aktionen aus, während du die Darts ziehst. Lass die Einstellung ohne solche Aktionen aus, damit eine Entnahme nie hinter einem Effekt wartet. |
| When the takeout starts | keine | Läuft, wenn eine Hand zum Board greift. Wird nicht wiederhergestellt. |
| When the board is clear | keine | Läuft, wenn alle Darts aus dem Board sind. Wird nicht wiederhergestellt. |
| Also for the bot | aus | Spielt auch die Momente des [Bots](entities.de.md#bot) im Übungsspiel: seine 180, sein Überwerfen, sein gewonnenes Leg oder Match und sein gewonnenes Ausbullen. |
| Word for the bot | `Bot` | Der Name des Bots in `who`. |
| Word for a player without a name | `Player` | Ergibt „Player 2“ in `who`. |
| Moments with an effect | keine | Die Momente, deren Aktionen einen Effekt starten. Nur für sie wird das Licht wiederhergestellt und die Erkennung pausiert. |
| Restore these lights | keine | Ihr Zustand wird vor einem Effekt gespeichert und danach wiederhergestellt. |
| Effect duration | 10 Sekunden | Wie lange ein Effekt spielt, bevor das Licht wiederhergestellt wird und die Erkennung wieder startet. Eine Trainingssession, die währenddessen endet, beendet den Effekt sofort und lässt die Erkennung aus. |
| Pause the detection during effects | aus | Schaltet die Erkennung aus, während ein Effekt läuft oder die Lampen blinken, und danach wieder ein, wenn sie an war. |
| Detection switch | keiner | Der Schalter *Erkennung* deines Boards, zum Pausieren. |
| Also react to online matches | aus | Spielt auch die Aktionen für Überwerfen, ein gewonnenes Leg und ein gewonnenes Match eines [Online-Matches](online-matches.de.md). Eine 180 und die Entnahme deiner eigenen Darts kommen sowieso von deinem Board. |

Im Einzelnen:

- **Actions when a game starts:** Sie laufen auch, wenn ein Spiel nach dem Leerlauf-Ende der Trainingssession oder nach einer zurückgenommenen Siegaufnahme weitergeht.
- **Also for the bot:** Ein Leg oder Match, das der Bot im Team-Match gewinnt, spielt immer, weil sein Partner am Board es mitgewinnt.
- **Pause the detection during effects:** Das Tagesziel pausiert sie nie, weil es mitten in einer Aufnahme erreicht wird, und ebenso wenig ein neuer bester Schnitt einer Session, der kommt, wenn eine Trainingssession endet.

Die Aktionen können `moment` (`game_start`, `maximum`, `high_finish`, `bust`, `leg`, `match`, `personal_best`, `daily_goal`, `bull_off`, `achievement`, `tournament`, `takeout` oder `board_clear`), `who` (der Name des Spielers, das Wort für den Bot oder „Player 2“; leer beim Start eines Spiels), `player` (die [Nummer des Platzes](entities.de.md#board-ereignisse)), `score` (einer 180), `checkout` (eines gewonnenen Legs) und `trigger.to_state.attributes` für alle Details des [Board-Ereignisses](entities.de.md#board-ereignisse) nutzen. Siehe [Lichtshow mit WLED und anderem Licht](#lichtshow-mit-wled-und-anderem-licht).

### Walk-on music

Das Formular öffnet sich mit eingeklappten Abschnitten *Winner* und *Games*; die Tabelle nennt auch ihre Einstellungen.

<img src="images/de/blueprint-walk-on.png" alt="Eine neue Automation aus dem Blueprint Walk-on music: seine Beschreibung, die Entität Ereignisse des Boards, die Lautsprecher, das Song-Paket und die Sekunden pro Walk-on, mit eingeklappten Abschnitten Winner und Games" width="760">

| Einstellung | Standard | Was sie bewirkt |
| --- | --- | --- |
| Board events | | Die Entität *Ereignisse* deines Boards. |
| Speakers | | Die Mediaplayer, die die Songs spielen. |
| Song pack | `walk-ons` | Der Ordner der Songs in `homedarts/voices` des Medienordners, etwa `/media/homedarts/voices/walk-ons/alex.mp3` für den Song von Alex. |
| Seconds per walk-on | 20 | Wie lange der Song jedes Spielers spielt, bevor der Song des nächsten kommt. Der erste Dart, oder die erste als Punktzahl eingegebene Aufnahme, beendet die Walk-ons sofort. |
| Song of the winner | an | Spielt den Song des Siegers, sobald die Darts der Siegaufnahme gezogen sind. |
| Seconds for the winner | 30 | Wie lange der Song des Siegers spielt; 0 spielt ihn bis zum Ende. |
| Walk-ons for | ein Spiel allein, ein Match, ein Partyspiel, ein Match eines Turniers | Die Spiele mit Walk-on-Musik, nach ihrem `mode`: `practice`, `match`, `party`, `tournament` und `training`. Ein Trainingsspiel wie Around the Clock hat keine, außer du wählst es. |

Leg für jeden Spieler einen Song in das Song-Paket, benannt nach dem Spieler, so wie die Sounds eines [Voice-Packs](#voice-packs-der-caller) heißen: `alex.mp3` für Alex (der Name in Kleinbuchstaben), `bot.mp3` für den [Bot](entities.de.md#bot) und `default.mp3` für alle ohne eigenen Song; `mp3`, `wav`, `ogg` und `flac` spielen. Ein Spieler mit mehreren Songs, etwa `alex.mp3` und `alex+2.mp3`, bekommt einen davon zufällig. Lade sie unter **Medien → My media → homedarts → voices → walk-ons** hoch oder kopiere sie nach `/media/homedarts/voices/walk-ons/`.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/de/walk-on-dark.png">
  <img src="images/de/walk-on-light.png" alt="Wie die Walk-on-Musik spielt: Wenn ein Spiel beginnt, sucht der Blueprint im Song-Paket den Song jedes Spielers, in der Reihenfolge der Plätze: den eigenen Song, etwa alex.mp3, bot.mp3 für den Bot oder default.mp3. Jeder Song spielt die Sekunden pro Walk-on; ein Spieler ohne Song läuft still ein. Der erste Dart beendet die Walk-ons sofort. Ein Spiel, das gestoppt oder ersetzt wird, stoppt die Musik. Wenn die Darts der Siegaufnahme gezogen sind, spielt der Song des Siegers." width="560">
</picture>

Die Walk-ons folgen den [Ereignissen `game_started` und `game_ended`](entities.de.md#spiele-die-beginnen-und-enden): Sie spielen für jedes Spiel, wie auch immer es beginnt, aus der Lobby der [Anzeigetafel](scoreboard.de.md), per Sprache, mit `homedarts.start_game` oder für das nächste Match eines Turniers, und nicht noch einmal für ein Spiel, das nach dem Leerlauf-Ende der Trainingssession oder nach einer zurückgenommenen Siegaufnahme weitergeht. Ein Spiel, das mit seinem ersten Dart nach einem beendeten Match beginnt, läuft schon und hat keine Walk-ons; spielt der Song des Siegers noch, endet er damit. Ein Spieler ohne Song läuft still ein, wenn es keine `default.mp3` gibt, und ein Song-Paket, das es nicht gibt, lässt den ganzen Walk-on still; beides hält die Automation nicht an. Walk-on-Musik braucht Version 2.1.0 oder neuer der Integration.

### Score display

| Einstellung | Standard | Was sie bewirkt |
| --- | --- | --- |
| Board events | | Die Entität *Ereignisse* deines Boards. |
| Practice remaining score | | Die Entität *Übungsspiel Restpunkte* deines Boards, die jedem Dart des [Übungsspiels](entities.de.md#übungsspiel) folgt. |
| Display | AWTRIX 3, over MQTT | Die Anzeige und ihr Weg: eine AWTRIX 3 über MQTT oder ein PixelIt über MQTT oder HTTP; siehe [Spielstand auf einer AWTRIX oder einem PixelIt](#spielstand-auf-einer-awtrix-oder-einem-pixelit). |
| MQTT prefix | leer | Für MQTT: das Präfix der Topics der Anzeige, wie es ihre MQTT-Einstellungen zeigen, etwa `awtrix_1a2b3c`. Leer nimmt `awtrix` oder `pixelit`. |
| PixelIt REST command | `rest_command.pixelit_screen` | Für PixelIt über HTTP: der REST-Befehl, der `screen` an die Anzeige schickt. |
| AWTRIX icon | leer | Ein Icon der AWTRIX 3 neben dem Text, mit seinem Dateinamen auf der Anzeige oder seiner LaMetric-Nummer. |
| Flash duration | 5 Sekunden | Wie lange eine 180, ein Überwerfen, ein gewonnenes Leg oder der Sieger stehen bleibt, bevor der Punktestand zurückkommt. |
| Back to the clock after | 5 Minuten | Wie lange die Anzeige den Punktestand oder das Ergebnis eines beendeten Spiels ohne einen Dart behält. |
| Score | `{{ remaining if remaining != '' else points }}{{ ' ' ~ checkout if checkout }}` | Was die Anzeige für den Spieler am Board zeigt: bei X01 die Restpunkte und den Weg eines Checkouts, etwa `81 T15 D18`, sonst die Punkte. |
| Color of the score, Color when a checkout is possible | weiß, grün | Die Farbe des Punktestands und seine Farbe, solange die Aufnahme das Leg beenden kann. |
| Minimum score of a visit | 180 | Die niedrigste Punktzahl einer Aufnahme, die aufleuchtet. In einem X01-Spiel zählt eine Aufnahme, was vom Rest abgeht. |
| Visit | `{{ score }}!` | Leuchtet bei einer solchen Aufnahme auf, sobald ihr dritter Dart landet. |
| Bust | `BUST` | Leuchtet auf, wenn ein Dart die Aufnahme überwirft. |
| Leg won | `GAME SHOT` | Leuchtet auf, wenn ein Dart ein Leg gewinnt, das nicht das Match entscheidet. |
| Match won | `{{ team or who }} WINS` | Leuchtet auf, wenn ein Dart das Match entscheidet; in einem Team-Match mit dem Namen des Teams. |
| Color of a visit, Color of a bust, Color of a won leg, Color of the winner | gold, rot, grün, gold | Die Farben der Momente. |
| Word for a player without a name | `Player` | Macht „Player 2“ in `who`, mit `Spieler` etwa „Spieler 2“. |
| Word for the bot | leer | Ein Wort für den Bot in `who`. Leer ist es der Name, den die Anzeigetafel zeigt, etwa „Nora (Bot)“. |

Im Einzelnen:

- **Score:** Leer lässt die Anzeige während des Spiels in Ruhe; nach einem Moment kommt die Uhr sofort zurück.

Eine leere Meldung bleibt stumm. Der Punktestand kann `remaining`, `checkout` (den Weg), `leave` und `setup` (wohin ohne Checkout zielen), `points`, `target`, `who`, `player` (die [Nummer des Platzes](entities.de.md#board-ereignisse)), `players` und `game` nutzen, die Momente `who`, `team`, `score`, `remaining`, `checkout` (die ausgecheckte Punktzahl), `darts` und `average`.

### Start a game by voice

| Einstellung | Standard | Was sie bewirkt |
| --- | --- | --- |
| Sentences | In sechs Sprachen | Was du zu Assist sagst. `{game}` ist das Spiel und `{players}` die Spieler; Teile in [Klammern] sind optional, (a\|b) heißt a oder b. |
| Rematch | In sechs Sprachen | Sätze, die das gerade beendete Match noch einmal spielen. |
| A player leaves | In sechs Sprachen | Sätze, die einen Spieler, `{player}`, aus dem Match oder dem Turnier nehmen. |
| A player joins the tournament | In sechs Sprachen | Sätze, die einen Spieler, `{player}`, ins laufende Turnier holen. |
| Bot | The bot level below | Wer der [Bot](games.de.md#gegen-den-bot-spielen) ist, wenn ein Satz auf „Bot“ endet: *Adapts to you*, der sich dir anpasst, oder ein Spieler von *First time ever* (zum allerersten Mal) bis *Pro* (Profi). |
| Bot level | 60 | Der 3-Dart-Average, den der Bot spielt, wenn ein Satz auf „Bot“ endet, mit *The bot level below* als Bot. |
| Board | | Das Board, auf dem gespielt wird. Nur bei mehr als einem Board nötig. |

Sag zum Beispiel:

- „Starte 501 für Alex und Sam“, „Spiele 301 mit Alex, Sam und Kim“ oder „Starte fünfhunderteins“
- „Starte das Spiel Cricket für Alex und Sam“, „Spiele das Spiel Around the Clock“
- „Starte 501 für Alex gegen den Bot“, „Spiele 501 für Alex und den Bot“, „Spiele das Spiel Cricket gegen den Bot“
- „Revanche“, „Sam verlässt das Spiel“ oder „Kim kommt ins Turnier“
- auf Englisch „Start 501 for Alex and Sam“, „Start the game Doubles training“, „Play 501 against the bot“, „Rematch“ oder „Sam leaves the match“
- auf Spanisch „Juega 501 para Alex y Sam“, „Juega una partida de Around the Clock“, „Juega 501 contra el bot“, „Revancha“ oder „Sam deja la partida“
- auf Französisch „Lance 501 pour Alex et Sam“, „Lance la partie Cricket pour Alex“, „Joue 501 contre le bot“, „Revanche“ oder „Sam quitte la partie“
- auf Niederländisch „Speel 501 voor Alex en Sam“, „Start het spel Dubbeltraining“, „Speel 501 tegen de bot“, „Revanche“ oder „Sam verlaat het spel“
- auf Polnisch „Rozpocznij 501 dla Alex i Sam“, „Uruchom grę Cricket dla Alex“, „Rozpocznij 501 dla Alex z botem“

Assist antwortet „Game on: 501 mit Alex und Sam.“ in der Sprache von Home Assistant oder sagt, was nicht gepasst hat, etwa ein Spiel, das es nicht kennt, Killer mit einem Spieler, mehr Spieler, als das Spiel nimmt, oder ein Name mit mehr als 20 Zeichen.

- **Das Spiel:** X01 ist 101, 301, 501, 701, 901 oder 1001, als Ziffern oder als Wörter in der Sprache von Home Assistant (siehe [Zahlen](#zahlen-per-sprache)). Jedes andere Spiel folgt auf das Wort „Spiel“, „game“, „partida“, „partie“ oder „spel“ und heißt so, wie die Spielauswahl es zeigt, in jeder Sprache der Integration: „Around the Clock“, „Bob's 27“, „Doppeltraining“, „Doubles training“. Der Anfang eines Namens genügt, wo er nur zu einem Spiel passt, etwa „Cut Throat“.
- **Die Spieler:** je ein Wort, verbunden mit „und“, „and“, „y“, „et“, „en“ oder einem Komma. Ein Spieler, der schon ein Profil hat, behält dessen Schreibweise, auch wenn der Sprachassistent den Namen kleinschreibt, und kann einen Namen aus mehreren Wörtern haben: Mit einem Profil *Anna Lena* ist „Starte 501 für Alex und Anna Lena“ ein Spiel zu zweit. Ein neuer Name aus mehreren Wörtern, einmal in der Spielauswahl oder in *Übungsspiel Spieler 1* eingegeben, geht ab dem ersten Spiel. Ohne Spieler bleiben die Spieler, wie sie sind.
- **Der Bot:** Ein Satz, der auf „Bot“ endet, spielt gegen den Bot, der nach den Spielern einen Platz bekommt; jeder andere Satz startet das Spiel ohne Bot. Der Bot ist nie ein Spieler, auch nicht in „Spiele 501 für Alex und den Bot“, „Play 501 for Alex and the bot“, „Juega 501 para Alex y el bot“, „Joue 501 pour Alex et le bot“ oder „Speel 501 voor Alex en de bot“.
- **Kommen und Gehen:** Den Spieler, der geht oder dazukommt, findet die Integration am Namen, auch an einem aus mehreren Wörtern und so, wie der Sprachassistent ihn schreibt. Assist sagt, wer als Nächstes wirft, oder warum es nicht ging. [Die Regeln](games.de.md#ein-spieler-geht).
- **Warum eine Zahl oder das Wort „Spiel“:** Assist hört die Sätze einer Automation vor seinen eigenen Befehlen. Ein Satz wie „Starte {game} für {players}“ würde auch „Starte einen Timer für 5 Minuten“ abfangen, und der Timer liefe nie los. Mit einer Zahl oder dem Wort für ein Spiel bleiben deine anderen Befehle, wie sie sind, in jeder Sprache.
- **Neue Sätze:** Eine Automation behält die Sätze, die du in ihr gespeichert hast. Nach dem Update der Integration und dem Neustart ist die neue Version des Blueprints da; für ihre Sätze lass *Sentences* beim Standard. Eigene Sätze bleiben, wie sie sind.

### Enter darts by voice

| Einstellung | Standard | Was sie bewirkt |
| --- | --- | --- |
| Score of a visit | In sechs Sprachen | Sätze mit den Punkten einer Aufnahme, `{score}` von 0 bis 180, und auf Wunsch dem Spieler, `{player}`; Teile in [Klammern] sind optional, (a\|b) heißt a oder b. |
| Checkout | In sechs Sprachen | Sätze für eine Aufnahme, die den Rest des Spielers checkt, auf Wunsch mit ihren Darts, `{darts}`, und dem Spieler. |
| Single dart | In sechs Sprachen | Sätze für einen Dart, mit der Zahl seines Felds, `{number}`, oder einem Bull oder Fehlwurf. |
| Next player | In sechs Sprachen | Sätze, die die Aufnahme beenden, damit der nächste Spieler wirft. |
| Undo | In sechs Sprachen | Sätze, die die letzte Aufnahme zurücknehmen, um sie neu einzugeben. |
| Delete a dart | In sechs Sprachen | Sätze, die den letzten Dart der Aufnahme löschen, etwa einen, den jemand geworfen hat, bevor er dran war. |
| Board | | Das Board, auf dem die Darts eingegeben werden. Nur bei mehr als einem Board nötig. |

Sag zum Beispiel:

- „Alex hat 140“, „Sam wirft 100“, „140 Punkte“ oder nur „einhundertvierzig“ für die Punkte einer Aufnahme
- „Checkout mit zwei Darts“, „Game Shot in drei Darts“ oder „Alex checkt“
- „Triple 20“, „Doppel 16“, „Single 5“, „Bull“, „Single Bull“ oder „Fehlwurf“
- „Nächster Spieler“, „Rückgängig“ und „Dart löschen“
- mit Home Assistant auf Englisch „Alex has 140“, „140 points“, „Checkout with two darts“, „Double 16“, „Miss“, „Next player“, „Undo“ oder „Delete the last dart“
- mit Home Assistant auf Spanisch „Alex hace 140“, „Tirada 100“, „Cierre con dos dardos“, „Doble 16“, „Fallo“, „Siguiente jugador“, „Deshacer“ oder „Borra el último dardo“
- mit Home Assistant auf Französisch „Alex a fait 140“, „Volée 100“, „Checkout en deux fléchettes“, „Double 16“, „Raté“, „Joueur suivant“, „Annule la dernière volée“ oder „Supprime la dernière fléchette“
- mit Home Assistant auf Niederländisch „Alex heeft 140“, „Beurt 100“, „Uitgooi met twee darts“, „Dubbel 16“, „Mis“, „Volgende speler“, „Ongedaan maken“ oder „Verwijder de laatste dart“
- auf Polnisch „Alex zdobywa 61 punktów“, „Potrójne 20“, „Pudło“, „Zamknięcie w 2 lotkach“

<img src="images/de/manual-voice.webp" alt="Animation: die Anzeigetafel einer Dartscheibe ohne Autodarts mit Assist darüber; Alex hat 140, Triple 20 und Single Bull werden Assist eingetippt, das 140 für Alex, noch 361. Sam, du brauchst 501 antwortet, dann Triple 20, noch 441, und 25, noch 416; der Dialog schließt bei Alex mit 361 und Sam mit 416, mit Triple 20 und 25 in seiner Aufnahme" width="760">

Assist antwortet in den Worten des Callers der Anzeigetafel, in der Sprache von Home Assistant: „140 für Alex, noch 361. Sam, du brauchst 501.“ nach einer Aufnahme, „Triple 20, noch 441.“ nach einem Dart, „Überworfen: Alex bleibt bei 40.“ nach einem Überwerfen, „Game shot, und das Match, Alex!“ nach der letzten Aufnahme, „Zurückgenommen: 140 von Alex.“ nach Rückgängig, „Gelöscht: Triple 20.“ nach einem Dart, der nicht zählt, oder warum es nicht ging.

- **Manuelle Eingabe:** Die Darts brauchen *Übungsspiel manuelle Eingabe*, die eine [Dartscheibe ohne Autodarts](without-autodarts.de.md) immer an hat. An einem Board mit Autodarts schaltest du sie ein für einen Spieler ohne Kameras oder für Darts, die das Board übersehen hat. Der nächste Spieler, Rückgängig und das Löschen eines Darts gehen ohne sie.
- **Der Spieler:** Ein Satz mit Namen gibt die Aufnahme nur ein, solange dieser Spieler am Board ist. „Sam wirft 100“, während Alex wirft, wird mit „Alex ist dran, nicht Sam.“ abgelehnt, damit eine falsch verstandene Aufnahme nie für den falschen Spieler zählt. Ohne Namen ist die Aufnahme für den Spieler am Board.
- **Der Checkout** wirft den Rest des Spielers, mit drei Darts, wenn der Satz nicht weniger sagt, einer davon aufs Double. Was sich nicht checken lässt, etwa 169, wird erklärt.
- **Ein Dart:** Die Darts einer Aufnahme enden mit „Nächster Spieler“, wie im Tastenfeld. Ein Dart, der checkt, sagt „Game shot!“, und der nächste Spieler sagt dann das Leg oder das Match an.
- **Eine Zahl allein** sind die Punkte einer Aufnahme, kein Dart: „zwanzig“ gibt eine Aufnahme mit 20 ein; für einen Dart sag „Single 20“.
- **Andere Befehle:** Jeder Satz ist eine Zahl oder hat Wörter des Darts, damit Assists eigene Befehle wie „Wie spät ist es“ seine eigenen bleiben.
- **Sprachen:** Die Sätze sind auf Deutsch, Englisch, Spanisch, Französisch, Niederländisch und Polnisch, und Assist antwortet in der Sprache von Home Assistant. In einer anderen Sprache ersetzt du sie durch eigene und behältst die Wörter der Felder: triple, double, doble oder dubbel, single bull, bull und miss, raté, fallo oder mis.
- **Neue Sätze:** Eine Automation behält die Sätze, die du in ihr gespeichert hast. Nach dem Update der Integration und dem Neustart ist die neue Version des Blueprints da; für ihre Sätze lass sie beim Standard.

#### Zahlen per Sprache

Beide Sprach-Blueprints verstehen Zahlen als Ziffern in jeder Sprache. Zahlen in Worten folgen der Sprache von Home Assistant und werden ganz ausgeschrieben, so wie Assist sie kennt:

| Home Assistant auf | Sag | Nicht |
| --- | --- | --- |
| Deutsch | „einhundertvierzig“, „fünfhunderteins“, „zwei Darts“ | „hundertvierzig“ |
| Englisch | „one hundred forty“, „five hundred one“, „two darts“ | „one hundred and forty“ |
| Spanisch | „ciento cuarenta“, „quinientos uno“, „dos dardos“ | „ciento y cuarenta“ |
| Französisch | „cent quarante“, „cinq cent un“, „deux fléchettes“ | „cinq cent et un“ |
| Niederländisch | „honderdveertig“, „vijfhonderdeen“, „twee darts“ | „honderd veertig“ |

„Checkout mit zwei Darts“ braucht also Home Assistant auf Deutsch und „Checkout with two darts“ Home Assistant auf Englisch, während „Checkout mit 2 Darts“ und „Checkout with 2 darts“ in beiden gehen.

So antwortet Assist auf einen Satz der Sprach-Blueprints:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/de/voice-dark.png">
  <img src="images/de/voice-light.png" alt="So antwortet Assist auf einen Satz der Sprach-Blueprints: Passt ein Satz zu einem Satz eines Blueprints, mit Zahlen als Ziffern oder als Wörter in der Sprache von Home Assistant, macht der Blueprint daraus die Daten der Aktion, etwa das Spiel 501 und den Spieler Alex, wobei der Bot am Ende des Satzes der Bot ist. Die Aktion prüft die Daten: Passen sie, startet das Spiel oder die Darts werden eingegeben, und Assist sagt, was passiert ist; sonst sagt Assist, warum nicht, etwa dass das Spiel höchstens vier Spieler nimmt. Ein Satz, der zu keinem Blueprint passt, bleibt einer von Assists eigenen Befehlen, etwa ein Timer." width="560">
</picture>

### Ask Assist about your darts

| Einstellung | Standard | Was sie bewirkt |
| --- | --- | --- |
| Average today | In sechs Sprachen | Fragen nach dem 3-Dart-Average der heutigen Trainingssessions; Teile in [Klammern] sind optional, (a\|b) heißt a oder b. |
| Average this week | In sechs Sprachen | Fragen nach dem 3-Dart-Average der Woche des Wochenberichts. |
| 180s this week | In sechs Sprachen | Fragen nach den 180ern der Woche des Wochenberichts. |
| Darts today | In sechs Sprachen | Fragen nach den Darts des Tages, auf dem Weg zum Tagesziel. |
| Best checkout | In sechs Sprachen | Fragen nach dem höchsten Checkout unter den Bestleistungen des Boards. |
| Training streak | In sechs Sprachen | Fragen nach den Tagen in Folge mit Darts und der längsten Serie. |
| Leaderboard | In sechs Sprachen | Fragen nach dem Spieler an der Spitze der Bestenliste. |
| Best aim | In sechs Sprachen | Fragen nach dem besten Zielpunkt eines Spielers, `{player}`: „I“, „ich“, „yo“, „je“ oder „ik“ bist du, ebenso in Sätzen ohne Spieler. |
| What to practise | In sechs Sprachen | Fragen nach der Fähigkeit, die ein Spieler als Nächstes üben sollte, `{player}`, wie beim besten Zielpunkt. |
| Getting better | In sechs Sprachen | Fragen, ob ein Spieler besser wird; nach jemand anderem mit einem Wort vom Dart, etwa „Wird Sam besser beim Darten?“. |
| Board | | Das Board, dessen Statistiken antworten. Ohne Angabe antwortet das Board mit den meisten Darts dieser Woche. |

Frag zum Beispiel:

- „Wie ist mein Schnitt heute?“, „Was ist mein Average?“ oder „Wie ist mein Schnitt diese Woche?“
- „Wie viele 180er habe ich diese Woche geworfen?“, „Wie viele Darts habe ich heute geworfen?“ oder „Was ist mein höchster Checkout?“
- „Wie lang ist meine Serie?“, „Wer führt die Bestenliste an?“, „Wohin soll Sam zielen?“ oder „Wohin soll ich zielen?“
- „Was soll ich als Nächstes üben?“ oder „Werde ich besser?“
- auf Englisch „What is my average today?“, „How many 180s this week?“, „Who leads the leaderboard?“ oder „Where should I aim?“
- auf Spanisch „¿Cuál es mi media de hoy?“, „¿Cuántos 180 llevo esta semana?“, „¿Quién lidera la clasificación?“ oder „¿Dónde debo apuntar?“
- auf Französisch „Quelle est ma moyenne aujourd'hui ?“, „Combien de 180 ai-je faits cette semaine ?“, „Qui est en tête du classement ?“ oder „Où dois-je viser ?“
- auf Niederländisch „Wat is mijn gemiddelde vandaag?“, „Hoeveel 180's heb ik deze week gegooid?“, „Wie staat bovenaan de ranglijst?“ oder „Waar moet ik op mikken?“
- auf Polnisch „Jaka jest moja średnia dzisiaj?“, „Kto prowadzi w rankingu?“, „Gdzie ma celować Sam?“

Assist antwortet aus den Statistiken des Boards, in der Sprache deiner Frage: „Heute: 3-Dart-Average 120,2 aus 18 Darts.“, „180er diese Woche: 2.“, „Heute 18 Darts. Noch 2 bis zu deinem Tagesziel von 20.“, „Dein höchster Checkout ist 141.“, „Ein Tag in Folge. Dein Rekord: 1.“, „Alex führt die Bestenliste mit einem 3-Dart-Average von 167 an.“, „Sam, ziel auf Bull: 11,8 Punkte pro Dart.“ oder „Alex, als Nächstes üben: Doubles.“. Vor dem ersten Dart sagt es, was fehlt, etwa „Heute noch keine Darts.“.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/de/ask-assist-dark.png">
  <img src="images/de/ask-assist-light.png" alt="So beantwortet Assist eine Frage zu deinen Darts: Stellst du eine Frage des Blueprints, etwa Wie ist mein Schnitt heute, findet der Blueprint die Statistiken des Boards an dem, was jeder Sensor enthält, unter jedem Namen und in jeder Sprache - die Trainingssessions des Tages, den Wochenbericht, die Bestleistungen, die Trainingsserie und die Spielerprofile. Gibt es Zahlen für die Frage, antwortet Assist in der Sprache, in der du gefragt hast; sonst sagt es, was fehlt, etwa Heute noch keine Darts. Ein Satz ohne Frage des Blueprints bleibt einer von Assists eigenen Befehlen." width="560">
</picture>

- **Heute** zählt jede [Trainingssession](entities.de.md#trainingssession), die heute begonnen hat, auch eine beendete. Eine Session, die vor Mitternacht begann und weiterläuft, hat keinen eigenen Tag, deshalb antwortet Assist dann mit „Diese Session: …“. Für einen eigenen Tag beende jede Session mit *Session-Timeout* oder starte jeden Morgen eine neue mit *Neue Trainingssession*.
- **Diese Woche** ist die Woche des [Wochenberichts](entities.de.md#wochenbericht), die montags um Mitternacht endet, wenn du keine andere Zeit einstellst; der Average einer neuen Woche wird mit der Vorwoche verglichen, etwa „Diese Woche: 3-Dart-Average 90, 30,1 weniger als letzte Woche.“.
- **Der höchste Checkout** ist der höchste Checkout unter den [Bestleistungen](statistics.de.md#bestleistungen-serie-und-tagesziel) des Boards, und **die Serie** zählt die Tage in Folge mit mindestens einem Dart, wie der Sensor *Trainingsserie*.
- **Die Bestenliste** ordnet die Spieler nach ihrem 3-Dart-Average, dann nach ihren gewonnenen Legs, wie die Bestenliste der Anzeigetafel.
- **Der beste Zielpunkt** ist die Stelle, an der ein Spieler mit der Streuung seiner Darts die meisten Punkte pro Dart holt ([Wohin zielen](statistics.de.md#wohin-zielen)). Er braucht Darts, die das Board erkannt hat, deshalb hat eine Dartscheibe ohne Autodarts keinen. „Ich“ ist der Spieler, der mit der Person verknüpft ist, als die du angemeldet bist ([Spieler und Personen](statistics.de.md#spieler-und-personen)); ein Sprachsatellit hat keine Person, er bekommt den Spieler, der zuletzt gespielt hat.
- **Sprachen:** Die Fragen sind auf Deutsch, Englisch, Spanisch, Französisch, Niederländisch und Polnisch, und Assist antwortet in der Sprache der Frage, der deines Sprachassistenten, auch bei einer regionalen Sprache wie Deutsch für die Schweiz. In einer anderen Sprache schreibst du eigene Fragen; Assist beantwortet sie auf Englisch.
- **Andere Befehle:** Jede Frage hat ein Wort des Darts, etwa Average, 180, Checkout oder Bestenliste, damit Assists eigene Befehle wie „Wie spät ist es“ seine eigenen bleiben. Eine Frage liest nur die Statistiken und ändert nichts.
- **Neue Sätze:** Eine Automation behält die Sätze, die du in ihr gespeichert hast. Nach dem Update der Integration und dem Neustart ist die neue Version des Blueprints da; für ihre Sätze lass sie beim Standard.

### Deutscher Dart-Caller

Mit Home Assistant auf Deutsch sagt der Dart-Caller ohne eigene Texte „Einhundertachtzig!“, „Triple 20“, „Doppel 16“ und „Fehlwurf“. Wähle eine deutsche Stimme für die Sprachausgabe. Eigene Worte trägst du zum Beispiel so ein:

| Feld | Beispiel |
| --- | --- |
| Visit message | `{{ score }} Punkte` |
| Message for 180 | `Einhundertachtzig!` |
| Dart message | `{% if dart_score == 0 %}Daneben{% elif segment[:1] == 'T' %}Triple {{ segment[1:] }}{% elif segment[:1] == 'D' %}Doppel {{ segment[1:] }}{% elif segment[:1] == 'S' %}{{ segment[1:] }}{% else %}{{ segment }}{% endif %}` |

### Deutscher Übungs-Caller

Die Texte des Übungs-Callers sind Vorlagen mit diesen Variablen:

| Variable | Inhalt |
| --- | --- |
| `call` | Was der Caller sagt, in der Sprache von Home Assistant, wie die Standardtexte es sagen: „Sam, du brauchst 81“, „Überworfen“ oder „Game shot, und das Leg, Sam!“ |
| `bull_off_call` | Was der Caller sagt, wenn das Ausbullen gewonnen ist, bei *Bull-off won*: „Sam beginnt. Game on!“ |
| `score`, `visit_call`, `thrower` | Bei *Score of a visit*: was die Aufnahme vom Rest abzieht, dasselbe in den Worten eines Callers, etwa „Keine Punkte“, und wer sie geworfen hat, leer ohne Namen |
| `who` | Der Name des Spielers, „Bot“ für den [Bot](entities.de.md#bot) (siehe *Word for the bot* und *Call the bot by its name*), „Spieler 2“ in einem Match ohne Namen, leer, wenn du allein spielst |
| `team` | Das Team des Spielers im [Team-Match](entities.de.md#teams-und-startpunkte), etwa `Alex & Kim`, wenn beide Partner einen Namen haben; sonst leer |
| `remaining` | Der Rest |
| `checkout` | Der Weg, wenn ein Checkout möglich ist, etwa `T20 T20 BULL`; bei *Leg won* die ausgecheckten Punkte, etwa `121` |
| `darts`, `average` | Darts und 3-Dart-Average des Legs, bei *Leg won* |
| `rounds` | Die Runden eines Legs, das die [Rundengrenze](games.de.md#x01) entschieden hat, bei beiden Texten dazu, mit dem Rest des Gewinners in `remaining`; `0` bei einem Checkout |
| `points` | Punkte bei den Cricket- und Partyspielen; Schläge beim Golf, Runs beim Baseball. |
| `target` | Das nächste Ziel eines Partyspiels, etwa `20`, `D` oder `D16`; das Loch beim Golf und das Inning beim Baseball |
| `leave`, `setup` | Wo kein Checkout möglich ist: der Rest, den ein [Stellwurf](entities.de.md#stellwürfe) stellt, etwa `32`, und seine Darts, etwa `T20 T20 S17`; sonst leer |
| `hit` | Das Feld des siegreichen Darts beim Ausbullen, bei *Bull-off won*: `BULL`, `25` oder etwa `S20` |
| `distance` | Wie weit der siegreiche Dart beim Ausbullen von der Mitte entfernt landete, in Millimetern, bei *Bull-off won*; leer, wenn das Board für ihn keine Position gemeldet hat, nie `None` |

Im Einzelnen:

- **`score`, `visit_call`, `thrower`:** `who` ist dann schon der nächste Spieler, wo eine Ansage beides sagt.
- **`points`:** Killer zählt keine Punkte: Seine Ereignisse bringen die `lives` des Spielers mit und ob er `killer` ist, etwa `trigger.to_state.attributes.lives`.

Mit Home Assistant auf Deutsch sagt der Übungs-Caller seine Ansagen ohne eigene Texte auf Deutsch. Eigene Worte zum Beispiel:

| Feld | Beispiel |
| --- | --- |
| Score of a visit | `{{ thrower ~ ' wirft ' if thrower }}{{ score }}` |
| Checkout possible | `{{ who ~ ', du' if who else 'Du' }} brauchst {{ remaining }}` |
| No checkout, a setup | `{{ who ~ ', stell' if who else 'Stell' }} dir die {{ leave }}` |
| Next player | `{{ who }} ist dran`, bei Partyspielen `{{ who }} ist dran, {{ target }}` |
| Bust | `Überworfen` |
| Leg won | `Game shot und das Leg{{ ' für ' ~ (team or who) if team or who }}!` |
| Match won | `Game shot und das Match für {{ team or who }}!` |
| Match drawn | `Game shot und das Leg für {{ who }}! Das Match endet unentschieden.` |
| Leg tied | `Gleichstand! Noch einmal von vorn.` |
| Leg won on the round limit | `Rundengrenze, das Leg geht an {{ team or who }} mit {{ remaining }} Rest!` |
| Match won on the round limit | `Rundengrenze, das Match geht an {{ team or who }}!` |
| Bull-off throw | `{{ who }}, dein Wurf aufs Bull` |
| Bull-off won | `{{ who }} beginnt. Game on!`, oder `{{ who }} gewinnt das Ausbullen{{ ', ' ~ (distance \| round \| int) ~ ' Millimeter von der Mitte' if distance is number }}` |
| Word for a player without a name | `Spieler` |

### Deutscher Wochenbericht

Mit Home Assistant auf Deutsch heißt der Bericht ohne eigene Texte *Deine Dartwoche*, und `summary` liest sich etwa so: *312 Darts in 95 Minuten am Board, 3 Sessions. 3-Dart-Average 54,2 (+2,1 zur Vorwoche). Beste Aufnahme 140, 1 × 180. Checkout-Quote 31,2 %. 4 Tage in Folge. 2 neue Bestleistungen.* Teile ohne Wert, etwa ohne 180er, fehlen. Für einen kürzeren Bericht trägst du bei *Title* und *Message* eigene Texte ein, im YAML-Modus der Automation zum Beispiel:

```yaml
use_blueprint:
  path: Dennis-Otto/weekly_report.yaml
  input:
    board_events: event.autodarts_board_ereignisse
    report_title: Deine Dartwoche
    report_message: >-
      {{ darts }} Darts{{ ' in ' ~ training_minutes ~ ' Minuten' if training_minutes else '' }}{{ ', 3-Dart-Average ' ~ (average | replace('.', ',')) ~ (' (' ~ ('+' if average_change > 0 else '') ~ (average_change | replace('.', ',')) ~ ')' if average_change is not none else '') if average is not none else '' }}{{ ', ' ~ scores_180 ~ ' × 180' if scores_180 else '' }}{{ ', ' ~ streak ~ (' Tag' if streak == 1 else ' Tage') ~ ' in Folge' if streak else '' }}.
```

Daraus wird etwa: *312 Darts in 95 Minuten, 3-Dart-Average 54,2 (+2,1), 1 × 180, 4 Tage in Folge.* Teile ohne Wert, etwa ohne 180er, lässt die Vorlage weg.

<img src="images/de/weekly-report-notification.png" alt="Benachrichtigung „Deine Dartwoche“ in Home Assistant mit Darts, 3-Dart-Average und Trainingsserie der Woche" width="468">

Aufs Handy kommt der Bericht, wenn du unter *Notification actions* eine Benachrichtigung der Home-Assistant-App einträgst:

```yaml
action: notify.mobile_app_dein_handy
data:
  title: "{{ title }}"
  message: "{{ message }}"
```

### Ansagen in der Sprache von Home Assistant

Home Assistant übersetzt keine Blueprints. Deshalb gibt die Integration jedem Ereignis, das ein Caller ansagt, seine Worte in der Sprache von Home Assistant mit, und die Caller sagen sie standardmäßig: `call` bei den Ereignissen des Dart- und des Übungs-Callers, daneben `named` mit dem Namen des Bots, `title` und `summary` beim Wochenbericht, das Attribut `summary` des Sensors *Training Darts* für den Trainingsbericht und die Attribute `reminder` der Sensoren *Darts heute* und *Trainingsserie* für die Trainingserinnerung, die beide nach Uhrzeit laufen. Sie folgen einer neuen Sprache von Home Assistant sofort, auf Deutsch, Englisch, Niederländisch, Französisch, Spanisch und Polnisch; eine regionale Variante wie `de-CH` spricht ihre Sprache, jede andere Sprache Englisch. Wo eine Sprachausgabe die englischen Wörter einer Ansage falsch lesen würde, wie eine deutsche „Game shot“, hat das Ereignis neben `call` auch `spoken`: dieselbe Ansage so, wie die Sprachausgabe sie bekommen muss, und die sagen die Caller. Es sind die Worte des [Callers der Anzeigetafel](scoreboard.de.md#der-caller) und der Voice-Packs, die `homedarts.generate_voice_pack` aufnimmt.

| Ereignis | `call` auf Deutsch | `call` auf Englisch |
| --- | --- | --- |
| `turn_changed` | „Sam, du brauchst 81“, „Sam, stell dir die 32“, „Sam ist dran.“, „Sam, dein Wurf aufs Bull“ | „Sam, you require 81“, „Sam, leave yourself 32“, „Sam to throw.“, „Sam, throw for the bull“ |
| `bust` | „Überworfen“ | „No score“ |
| `leg_won`, `match_won` | „Game shot, und das Leg, Sam!“, „Rundenlimit, und das Match, Sam!“ | „Game shot, and the leg, Sam!“, „Round limit, and the match, Sam!“ |
| `match_drawn` | „Game shot, und das Leg, Sam! Das Match endet unentschieden.“ | „Game shot, and the leg, Sam! The match is a draw.“ |
| `leg_tied` | „Das Leg endet unentschieden. Es wird noch einmal gespielt.“ | „The leg is a tie. It is played again.“ |
| `bull_off_won` | „Sam beginnt. Game on!“ | „Sam to throw first. Game on!“ |
| `visit_thrown`, `visit_completed` | „Einhundertachtzig!“, „Keine Punkte“ bei 0, sonst die Punkte | „One hundred and eighty!“, „No score“ |
| `dart_detected` | „Triple 20“, „Doppel 16“, „5“, „25“, „Bull“, „Fehlwurf“ | „Treble 20“, „Double 16“, „5“, „25“, „Bull“, „Miss“ |

Den Bot nennen die Standardansagen „Bot“ und einen Spieler ohne Namen auch mit den Worten der Integration, auf Deutsch „Spieler 2“; *Word for the bot* und *Word for a player without a name* gelten für deine eigenen Texte. Wähle eine *Voice*, die die Sprache von Home Assistant spricht, oder lass *Language* leer: Eine englische Stimme liest deutsche Worte schlecht. Für die englischen Ansagen in einem deutschen Home Assistant trägst du die englischen Beispiele der [Practice caller messages](automations.md#practice-caller-messages) als eigene Texte ein.

Ein eigener Text behält seine Worte in jeder Sprache. Eine früher angelegte Automation sagt in deiner Sprache an, sobald das [Update der Integration](#updates-der-blueprints) den neuen Blueprint bringt, außer sie hat einen Text gespeichert, etwa den englischen Standard von früher: Ersetze ihn durch `{{ call }}`, den Titel des Wochenberichts durch `{{ week_title }}`. Mit einer älteren Version der Integration haben die Ereignisse keine Worte, und die Blueprints sagen sie auf Englisch.

### Voice-Packs der Caller

Mit *Voice pack* spielen Dart caller und Practice caller aufgenommene Sounds auf den Lautsprechern statt der Stimme der Sprachausgabe: ein Pack von [darts-caller](https://github.com/Peschi90/darts-caller) oder eines, das [`homedarts.generate_voice_pack`](entities.de.md#ein-voice-pack-aufnehmen-homedartsgenerate_voice_pack) aufgenommen hat, in einem Ordner in `homedarts/voices` des Medienordners, wie für die [Anzeigetafel](scoreboard.de.md#voice-packs). Die Blueprints fragen [`homedarts.voice_sound`](entities.de.md#einen-sound-eines-voice-packs-finden-homedartsvoice_sound) nach dem Sound jeder Ansage und spielen ihn mit `media_player.play_media` ab; eine Ansage, für die das Pack keinen Sound hat, spricht die Sprachausgabe mit deiner Nachricht.

| Blueprint | Ansagen mit einem Sound des Packs |
| --- | --- |
| Dart caller | Die Punkte einer Aufnahme, `0` bis `180`; jeder Dart: `t20`, `d16`, `s5` oder `5`, `bull` für die 25, `bullseye`, und `outside` für einen Fehlwurf |
| Practice caller | Die Punkte einer Aufnahme, `0` bis `180`, `busted`, `gameshot` und `matchshot`, auch im Match; was du brauchst, wenn du allein spielst, `yr_40`. |

Im Einzelnen:

- **Practice caller:** Eine Ansage, die den Spieler am Board nennt, und ein Leg oder Match, das das Rundenlimit entscheidet, bleiben bei der Sprachausgabe.

Auf einem Mediaplayer ersetzt ein neuer Sound den laufenden, deshalb ist jede Ansage der Blueprints ein einziger Sound; die [Anzeigetafel](scoreboard.de.md#voice-packs) spielt auch Ansagen aus mehreren Sounds nacheinander, etwa einen Namen, `you_require` und `40`. Eine leere Nachricht bleibt still, auch mit einem Voice-Pack. Voice-Packs brauchen Version 1.15.0 oder neuer der Integration.

### Highlight-Foto aufs Handy

Füge unter *Actions* des Highlight-Fotos eine Benachrichtigung der Home-Assistant-App hinzu und gib ihr das Bild mit:

```yaml
action: notify.mobile_app_dein_handy
data:
  message: "{{ message }}"
  data:
    image: "{{ photo_url or image }}"
```

Die App lädt das gespeicherte Foto, aufgenommen, als die Darts noch im Board steckten, auch wenn die Benachrichtigung ein schlafendes Handy erst Minuten später erreicht. Ohne gespeichertes Foto nimmt sie `image`, das Live-Bild der Kamera, das sie erst lädt, wenn die Benachrichtigung ankommt, womöglich nachdem die Darts gezogen sind. Aktiviere vorher die Kamera-Entität auf der Geräteseite; Kamera-Entitäten sind standardmäßig deaktiviert.

### Highlight-Galerie

Das Highlight-Foto speichert jedes Bild als Datei, benannt nach Zeitpunkt, Spieler und Punkten, etwa `2026-09-26_21-05-33_Alex_180.jpg` oder `2026-09-26_21-07-10_Alex_checkout-121.jpg`; ein zweites Foto derselben Sekunde mit demselben Namen, etwa von einer zweiten Kamera, bekommt ein Leerzeichen und `(2)` am Ende und bleibt ebenfalls erhalten. Öffne **Medien → HomeDarts** in der Seitenleiste: Die Galerie listet die Monate, die neuesten zuerst, und jedes Foto mit einem Titel wie *180 · Alex · 26.09.*, die [Clips](#highlight-clips) des Highlight-Fotos neben ihren Fotos.

<img src="images/de/media-gallery.png" alt="Die Highlight-Galerie in der Medienansicht von Home Assistant: September 2026 mit einem Checkout von 121 durch Sam, einer 180 von Alex und einer 140 von Kim" width="760">

- Die Galerie zeigt den Ordner `homedarts/highlights` im Medienordner von Home Assistant, also `/media/homedarts/highlights` unter Home Assistant OS und im Container. [So funktioniert die Galerie](how-it-works.de.md#highlight-galerie).
- Fotos, die du selbst dorthin kopierst, erscheinen auch; ohne einen solchen Namen mit ihrem Dateinamen und der Zeit, zu der sie gespeichert wurden.
- Die Galerie behält die neuesten 1000 Fotos, jedes mit seinem Clip, und löscht ältere, nachdem sie ein Foto gespeichert hat; *Highlights kept* des Highlight-Fotos oder `keep` von [`homedarts.save_highlight`](entities.de.md#highlight-foto-speichern-homedartssave_highlight) ändert die Zahl, und `0` behält jedes Foto. Es gehen nur Fotos und Clips, die HomeDarts benannt hat, nie eine Datei, die du selbst dorthin kopiert hast, und ein eigener Ordner wird nie aufgeräumt. Höchstens 120 Fotos werden pro Stunde gespeichert, damit eine Automation in einer Schleife die Festplatte nicht füllen kann.
- Um ein Foto selbst zu löschen, öffne **Medien → My media → homedarts → highlights**.
- Die Galerie braucht die Medienansicht, die zur Standardkonfiguration von Home Assistant gehört.

### Highlight-Clips

Mit einer *Clip camera* nimmt das Highlight-Foto jeden Moment auch als Clip auf: von *Seconds before* vor dem Foto bis *Seconds after* danach, gespeichert als MP4 neben dem Foto, unter seinem Namen mit `.mp4`, etwa `2026-09-26_21-05-33_Alex_180.mp4`. Die [Highlight-Galerie](#highlight-galerie) listet ihn als *Clip · 180 · Alex · 26.09.* mit dem Bild seines Fotos und spielt ihn im Browser ab.

- **Die Kamera:** jede Kamera mit Videostream in Home Assistant, etwa eine RTSP-Kamera über die Integration *Generic Camera* oder *ONVIF*, oder die Kamera deines Streams. Die Board-Kameras von Autodarts liefern nur Bilder, die sich nicht aufnehmen lassen.
- **Die Sekunden vor dem Dart:** Home Assistant hält sie nur, solange der Stream der Kamera läuft. Öffne die Kamera-Entität, ihre Einstellungen (⚙) und schalte *Kamera-Stream vorladen* ein; ohne das beginnt der Clip beim Foto.
- **Ein Clip nach dem anderen:** Eine Kamera nimmt immer nur einen Clip auf. Ein Moment, der kommt, während der Clip des vorigen noch läuft, bekommt sein Foto ohne Clip, und das Protokoll sagt, warum; der Clip davor läuft bis zum Ende.
- [`homedarts.save_highlight`](entities.de.md#highlight-foto-speichern-homedartssave_highlight) nimmt den Clip im Hintergrund mit [`camera.record`](https://www.home-assistant.io/integrations/camera/) von Home Assistant auf, das nur in Ordner schreibt, in die Home Assistant schreiben darf, etwa den Medienordner der Galerie. Eine ältere Version der Integration lässt die Clips im Ordner, ihre Galerie listet aber nur die Fotos.
- Mit dem [Stream-Overlay](scoreboard.de.md#stream-overlay) der Anzeigetafel zeigt die Kamera deines Streams auch die Punkte.
- Die Anzeigetafel kann jeden Clip in der nächsten Pause [als Wiederholung](films.de.md#eine-wiederholung-von-der-kamera) abspielen, sobald er aufgenommen ist.

### Lichtshow mit WLED und anderem Licht

Die Einstellung *Lights* [lässt dein Licht blinken](#deine-erste-automation), ganz ohne Aktion. Für mehr gib jedem Moment, den du magst, eigene Aktionen. Ein WLED-Preset, das du in WLED als „180“ gespeichert hast, für eine 180:

```yaml
action: select.select_option
target:
  entity_id: select.wled_preset
data:
  option: "180"
```

Ein WLED-Effekt in voller Helligkeit, etwa für ein gewonnenes Match:

```yaml
action: light.turn_on
target:
  entity_id: light.wled
data:
  effect: Fireworks
  brightness_pct: 100
```

Normale Raumbeleuchtung in der Farbe des Spielers, der das Leg gewonnen hat, von Spieler 1 bis 4; beim Überwerfen färbt `rgb_color: [255, 0, 0]` sie rot:

```yaml
action: light.turn_on
target:
  entity_id: light.dartraum
data:
  rgb_color: "{{ [[255, 0, 0], [0, 90, 255], [0, 200, 80], [255, 200, 0]][(player - 1) % 4] }}"
  brightness_pct: 100
```

- **Zurück zum normalen Licht:** Wähle unter *Moments with an effect* die Momente mit Aktionen und trage deine Lampen unter *Restore these lights* ein, bei WLED die WLED-Lampe, nicht die Preset-Auswahl. Vor einem Effekt speichert der Blueprint ihren Zustand in einer Szene und stellt nach *Effect duration* Farbe, Helligkeit und Effekt wieder her. Lass die Lampen leer, wenn deine Aktionen den Effekt selbst beenden. Nicht gewählte Momente führen nur ihre Aktionen aus, ein Moment ohne Aktionen hält das Board also nie an.
- **Erkennung pausieren:** Blinkendes Licht neben dem Board kann die Kameras Darts sehen lassen, die nicht da sind. Schalte *Pause the detection during effects* ein und wähle den Schalter *Erkennung*: Die Erkennung stoppt für die Effekte der gewählten Momente und startet danach wieder, aber nur, wenn sie lief. Stoppt die Erkennung, gilt die Aufnahme im Board als beendet, wie nach einer Entnahme: Das Übungsspiel verbucht sie, und der nächste Spieler ist dran.
- **Einer nach dem anderen:** Ein Moment, der während eines Effekts passiert, wartet auf ihn, und jeder Effekt stellt das Licht wieder her, das er vorgefunden hat. Bis zu neun Momente warten, genug für das Match, das ein Turnier entscheidet, mit seinen Bestleistungen und Erfolgen. Die Automation läuft im Modus „queued“, weil ein neu gestarteter Effekt das Licht nie wiederherstellen würde und parallele Effekte sich auf denselben Lampen mischen würden.
- **Das Tagesziel** erreicht ein Dart mitten in einer Aufnahme, deshalb pausiert sein Effekt die Erkennung nie: Der Rest der Aufnahme zählt weiter.
- **Das Ende einer Trainingssession** hält das Board an: Die [Training session routine](#training-session-routine) schaltet die Erkennung aus. Endet eine Session, während ein Effekt spielt, endet der Effekt sofort, das Licht kommt also vor den Aktionen der Routine für das Ende der Session zurück, und die Erkennung bleibt aus. Eine neue Session lässt das Board weiterlaufen: Der Effekt spielt zu Ende, und die Erkennung startet wieder. Ein neuer bester Schnitt einer Session kommt, wenn eine Session endet; sein Effekt spielt, pausiert die Erkennung aber nie, weil er sie danach wieder starten würde.
- **Entnahme und freies Board** setzen ein eigenes Licht, etwa helles Boardlicht beim Ziehen der Darts und danach dein normales Licht. Schalte dafür *React to the takeout* ein. Sie werden nicht wiederhergestellt und pausieren die Erkennung nicht; solange die Einstellung aus ist, wartet keine Entnahme in der Warteschlange.
- **Der Bot:** Seine Darts stecken nicht im Board, deshalb bleiben seine Momente dunkel, bis du *Also for the bot* einschaltest. Ein Leg oder Match, das er im Team-Match gewinnt, spielt trotzdem.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/de/light-show-effect-dark.png">
  <img src="images/de/light-show-effect-light.png" alt="Wie ein Effekt der Lichtshow abläuft: Ein Moment mit Effekt speichert das Licht und pausiert die Erkennung, wenn sie läuft, außer beim Tagesziel und beim neuen besten Schnitt einer Session. Seine Aktionen starten den Effekt, der für die Effektdauer läuft. Endet währenddessen eine Trainingssession, endet der Effekt sofort: Das Licht kommt zurück, und die Erkennung bleibt aus. Eine neue Session lässt den Effekt zu Ende laufen. Nach dem Effekt kommt das Licht zurück, und eine pausierte Erkennung startet wieder" width="460">
</picture>

### Spielstand auf einer AWTRIX oder einem PixelIt

Eine Pixelanzeige am Board zeigt den Spielstand quer durch den Raum, wie an einem Dartautomaten: die Restpunkte des Spielers am Board nach jedem Dart, grün mit ihrem Weg, wenn ein Checkout möglich ist, eine 180 oder ein Überwerfen für ein paar Sekunden und den Sieger des Matches, bis die Wartezeit vorbei ist oder du das nächste Spiel startest.

<img src="images/score-display.svg" alt="Eine Pixelanzeige am Board, fünfmal: 501 in Weiß, der Punktestand des Spielers am Board; 40 D20 in Grün, eine Punktzahl zum Auschecken mit ihrem Weg; 180! in Gold; BUST in Rot; LEA WINS in Gold, der Sieger des Matches" width="408">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/de/score-display-dark.png">
  <img src="images/de/score-display-light.png" alt="Wie die Anzeige dem Spiel folgt: Jeder Dart, jede Korrektur und jeder Wechsel des Spielers am Board zeigt den Punktestand des Spielers am Board, grün mit dem Weg, wenn ein Checkout möglich ist. Eine 180, ein Überwerfen, ein gewonnenes Leg oder der Sieger eines Matches leuchtet für die Flash duration auf; danach kommt der Punktestand zurück, oder der Sieger bleibt stehen, wenn das Match vorbei ist. Wird das Spiel ausgeschaltet oder passiert während der Wartezeit nichts, zeigt die Anzeige wieder ihre Uhr" width="460">
</picture>

- **AWTRIX 3,** etwa auf einer Ulanzi TC001: Verbinde sie in ihrer Weboberfläche unter *MQTT* mit deinem MQTT-Broker, richte in Home Assistant die [MQTT-Integration](https://www.home-assistant.io/integrations/mqtt/) mit demselben Broker ein und trage das *Prefix* der Anzeige als *MQTT prefix* ein. Das Spiel erscheint als Benachrichtigung, die stehen bleibt, bis die nächste sie ersetzt, vor den Apps der Anzeige; ihre mittlere Taste schließt sie. Am Ende des Spiels schließt der Blueprint sie, und die Apps kommen zurück.
- **PixelIt über MQTT:** Schalte in den Einstellungen des PixelIt MQTT mit dem Broker der MQTT-Integration von Home Assistant ein und trage sein *MQTT master topic*, standardmäßig `pixelit`, als *MQTT prefix* ein.
- **PixelIt über HTTP,** ohne MQTT: Füge in `configuration.yaml` einen REST-Befehl für die Anzeige mit der Adresse deines PixelIt hinzu und starte Home Assistant neu. Der Blueprint gibt ihm das Bild in `screen`, und der Befehl schickt es an die Anzeige:

    ```yaml
    rest_command:
      pixelit_screen:
        url: "http://192.0.2.20/api/screen"
        method: post
        content_type: "application/json"
        payload: "{{ screen | to_json }}"
    ```

    Ein PixelIt zeigt jedes Bild bis zum nächsten, deshalb holt der Blueprint am Ende des Spiels seine Uhr zurück.

So folgt die Anzeige dem Spiel:

- **Jeder Dart** ändert *Übungsspiel Restpunkte* und damit die Anzeige: auch eine Korrektur, eine zurückgenommene Aufnahme und der nächste Spieler, wenn du die Darts ziehst. Die Darts des Bots zählen auch, wie auf der Anzeigetafel.
- **Ein Moment** leuchtet für die *Flash duration* auf, danach kommt der Punktestand zurück. Der nächste Dart oder der nächste Spieler nach der Entnahme beendet ihn früher, so zeigt die Anzeige immer das Spiel, wie es ist. Außerhalb des Übungsspiels, etwa im freien Spiel, leuchtet eine 180 ebenfalls auf, und danach kommt die Uhr zurück.
- **Das Ende:** Ein beendetes Match behält seinen Sieger auf der Anzeige. Schaltest du das Übungsspiel aus, kommt die Uhr sofort zurück, sonst nach *Back to the clock after* ohne einen Dart. Ein Neustart von Home Assistant oder das Speichern dieser Automation vor dem Ende der Wartezeit zeigt das Spiel wieder und startet die Wartezeit neu; ein späterer Neustart, etwa nachts, holt nur die Uhr zurück, und das Speichern einer anderen Automation ändert nichts. Ohne Spiel gehört die Anzeige ihren eigenen Apps und Benachrichtigungen: Der Blueprint schickt ihr nur die Momente (und danach die Uhr).

Dein eigener *Score* ist eine Vorlage. Mit dem Namen des Spielers in einem Match vor dem Punktestand, etwa `Sam 81 T15 D18`:

```text
{{ who ~ ' ' if players > 1 }}{{ remaining if remaining != '' else points }}{{ ' ' ~ checkout if checkout }}
```

Mit dem Ziel eines Partyspiels neben den Punkten, etwa `12 D16`:

```text
{{ remaining if remaining != '' else (points ~ ' ' ~ target) }}{{ ' ' ~ checkout if checkout }}
```

## Board-Ereignisse

Alle Echtzeitmomente kommen über die Entität **Ereignisse** des Boards. Jedes Ereignis hat einen `event_type` und seine Details, siehe [Ereignisse](entities.de.md#board-ereignisse). Die Beispiele nutzen `event.autodarts_board_ereignisse`, die Entitäts-ID eines Boards namens *Autodarts Board* in einem deutschsprachigen Home Assistant. Home Assistant bildet die Entitäts-IDs aus den Namen in seiner Sprache, auf Englisch heißt dieselbe Entität etwa `event.autodarts_board_events`. Ein mit einer früheren Version eingerichtetes Board behält die ID von damals, etwa `event.autodarts_board_board_ereignisse`.

<img src="images/de/board-events.png" alt="Die Entität Ereignisse des Boards in Home Assistant: das letzte Ereignis Aufnahme geworfen, sein Verlauf und die Aktivität mit jedem erkannten Dart, der Aufnahme und der Entnahme" width="580">

Öffne die Entität auf der Geräteseite, um die Ereignisse beim Werfen ankommen zu sehen; ihre Aktivität listet jedes Ereignis mit seiner Uhrzeit.

Im Automationseditor wählst du den Auslöser **Ereignis empfangen** (*Entität → Ereignis*), die Entität *Ereignisse* deines Boards und die gewünschten Ereignistypen. In YAML:

```yaml
triggers:
  - trigger: event.received
    target:
      entity_id: event.autodarts_board_ereignisse
    options:
      event_type:
        - visit_thrown
```

Eine Aufnahme aus drei Darts kommt als `visit_thrown`, sobald ihr dritter Dart landet, und als `visit_completed`, wenn die Darts gezogen werden. Für Feiern und Ansagen nutzt du `visit_thrown` und für Aufnahmen mit weniger Darts zusätzlich `visit_completed`, dessen Attribut `thrown` gleich `false` ist.

In Home Assistant eingegebene oder korrigierte Darts tragen `manual: true`, die Ereignisse des [Bots](entities.de.md#bot) `bot: true`; siehe [Den Bot auslassen](#den-bot-auslassen).

Lies die Details aus `trigger.to_state.attributes`, nicht aus dem aktuellen Zustand der Entität. Zwei Ereignisse können innerhalb von Millisekunden aufeinander folgen, etwa `visit_completed` und `takeout_finished`. Der aktuelle Zustand zeigt dann womöglich schon das zweite.

## Beispiele

Die Entitäts-IDs in den Beispielen gehören zu einem Board namens *Autodarts Board* in einem deutschsprachigen Home Assistant; deine hängen vom Namen deines Boards und der Sprache von Home Assistant bei der Einrichtung ab. Du findest sie auf der Geräteseite des Boards.

### Lichtshow bei einer 180

```yaml
alias: Darts – 180-Lichtshow
triggers:
  - trigger: event.received
    target:
      entity_id: event.autodarts_board_ereignisse
    options:
      event_type:
        - visit_thrown
conditions:
  - condition: template
    value_template: "{{ trigger.to_state.attributes.get('score') == 180 }}"
actions:
  - action: light.turn_on
    target:
      entity_id: light.dartraum
    data:
      effect: colorloop
  - delay: 10
  - action: light.turn_on
    target:
      entity_id: light.dartraum
    data:
      effect: none
      brightness_pct: 100
mode: single
```

### Licht in der Farbe der Stimmung

Jedes [Kunststück](tricks.de.md) einer Aufnahme ist ein Ereignis: Grün für Jubel, Gelb für einen Scherz, Violett für Darts, die danebengehen. `level` sagt, ab welcher Einstellung die Anzeigetafeln es zeigen: `rare` und `normal` lassen weg, was nur *Party* zeigt. Das goldene bekommt mehr Licht.

```yaml
alias: Darts – Partylicht
triggers:
  - trigger: event.received
    target:
      entity_id: event.autodarts_board_ereignisse
    options:
      event_type:
        - trick
conditions:
  - condition: template
    value_template: "{{ trigger.to_state.attributes.level in ['rare', 'normal'] }}"
actions:
  - variables:
      trick: "{{ trigger.to_state.attributes }}"
  - action: light.turn_on
    target:
      entity_id: light.dartraum
    data:
      rgb_color: >-
        {{ {'cheer': [0, 220, 60], 'funny': [255, 190, 0], 'fail': [120, 60, 255]}
           .get(trick.mood, [255, 255, 255]) }}
      brightness_pct: "{{ 100 if trick.golden else 60 }}"
      transition: 0.3
  - delay: 3
  - action: light.turn_on
    target:
      entity_id: light.dartraum
    data:
      color_temp_kelvin: 4000
      brightness_pct: 100
      transition: 1
mode: restart
```

Für ein einziges Kunststück frag nach seinem Namen, etwa die Kaffeemaschine mit `{{ trigger.to_state.attributes.trick == 'breakfast' }}`.

### Eine Lampe für das Fieber

Ist das [Partymeter](tricks.de.md#das-partymeter) voll, beginnt ein Dart das Fieber. Das Board meldet es mit `party_fever`, und eine Lampe leuchtet diese Minute lang golden, egal wie viele Überraschungen in ihr kommen. Das Board zählt an jedem Abend mit, egal was seine Bildschirme zeigen; die Lampe ist also etwas für ein Zuhause, das mit *Party* spielt:

```yaml
alias: Darts - Fieber
triggers:
  - trigger: event.received
    target:
      entity_id: event.autodarts_board_events
    options:
      event_type:
        - party_fever
actions:
  - action: scene.create
    data:
      scene_id: darts_vor_dem_fieber
      snapshot_entities:
        - light.bar
  - action: light.turn_on
    target:
      entity_id: light.bar
    data:
      rgb_color: [255, 170, 0]
      brightness_pct: 100
      transition: 1
  - delay: "{{ trigger.to_state.attributes.seconds }}"
  - action: scene.turn_on
    target:
      entity_id: scene.darts_vor_dem_fieber
    data:
      transition: 2
mode: restart
```

### Boardlicht bei der Entnahme

```yaml
alias: Darts – Licht bei der Entnahme
triggers:
  - trigger: event.received
    id: started
    target:
      entity_id: event.autodarts_board_ereignisse
    options:
      event_type:
        - takeout_started
  - trigger: event.received
    id: finished
    target:
      entity_id: event.autodarts_board_ereignisse
    options:
      event_type:
        - takeout_finished
actions:
  - choose:
      - conditions:
          - condition: trigger
            id: started
        sequence:
          - action: light.turn_on
            target:
              entity_id: light.boardlicht
            data:
              brightness_pct: 100
    default:
      - action: light.turn_on
        target:
          entity_id: light.boardlicht
        data:
          brightness_pct: 60
mode: queued
```

### Die Erkennung nach dem Licht neu starten

Auf Board Manager 2.1 kann Licht, das bei laufender Erkennung geschaltet wird, das Board [ständig eine Hand sehen](entities.de.md#eine-hand-die-das-board-ständig-sieht) lassen, und eine Kalibrierung löst das nicht. Darum startet eine Routine die Erkennung nach dem Licht neu, hier mit einer Sekunde, in der der Stopp endet. Die zweite Automation sagt dir, wenn das Board trotzdem hängt.

```yaml
alias: Darts - Boardlicht an
triggers:
  - trigger: state
    entity_id: binary_sensor.board_anwesenheit
    to: "on"
actions:
  - action: light.turn_on
    target:
      entity_id: light.boardlicht
  - action: switch.turn_off
    target:
      entity_id: switch.autodarts_board_erkennung
  - delay:
      seconds: 1
  - action: switch.turn_on
    target:
      entity_id: switch.autodarts_board_erkennung
mode: single
```

```yaml
alias: Darts - Das Board sieht ständig eine Hand
triggers:
  - trigger: event.received
    target:
      entity_id: event.autodarts_board_ereignisse
    options:
      event_type:
        - stuck_hand
actions:
  - action: notify.mobile_app_dein_handy
    data:
      title: Darts
      message: Das Board sieht ständig eine Hand und erkennt keine Darts.
mode: single
```

### Kamerastörung melden

```yaml
alias: Darts – Kamerastörung
triggers:
  - trigger: state
    entity_id: binary_sensor.autodarts_board_kamerastorung
    to: "on"
    for:
      minutes: 2
actions:
  - action: notify.mobile_app_handy
    data:
      title: Darts
      message: Eine Board-Kamera liefert keine Bilder. Prüfe Kamera und Kabel.
mode: single
```

### Erkennung nachts stoppen

```yaml
alias: Darts – Erkennung nachts stoppen
triggers:
  - trigger: time
    at: "01:00:00"
conditions:
  - condition: state
    entity_id: switch.autodarts_board_erkennung
    state: "on"
actions:
  - action: switch.turn_off
    target:
      entity_id: switch.autodarts_board_erkennung
mode: single
```

### Das Board zum Start einer Trainingssession vorbereiten

Schalte beim Start einer Session das Boardlicht ein, starte die Erkennung und kalibriere die Kameras; beim Ende schaltest du alles wieder aus. Schalte *Sessions automatisch starten* aus und starte Sessions mit dem Schalter *Trainingssession*, zum Beispiel über die Trainingskarte. Lass die Kalibrierung weg, wenn die Board-Einstellung *Beim Start kalibrieren* an ist, und kombiniere das nicht mit Automationen, die die Erkennung nach Anwesenheit schalten.

```yaml
alias: Darts – Ablauf der Trainingssession
triggers:
  - trigger: event.received
    target:
      entity_id: event.autodarts_board_ereignisse
    options:
      event_type:
        - session_started
    id: started
  - trigger: event.received
    target:
      entity_id: event.autodarts_board_ereignisse
    options:
      event_type:
        - session_ended
    id: ended
conditions:
  # „Neue Trainingssession“ beendet eine Session und startet sofort die nächste.
  - condition: template
    value_template: "{{ trigger.to_state.attributes.get('reason') != 'new_session' }}"
actions:
  - choose:
      - conditions:
          - condition: trigger
            id: started
        sequence:
          - action: light.turn_on
            target:
              entity_id: light.dart_board
          - action: switch.turn_on
            target:
              entity_id: switch.autodarts_board_erkennung
          # Der Dart, der eine Session gestartet hat, steckt noch im Board.
          - if:
              - condition: template
                value_template: "{{ trigger.to_state.attributes.get('reason') != 'first_dart' }}"
            then:
              # Gib den Kameras Zeit zum Öffnen.
              - delay: 5
              - action: button.press
                target:
                  entity_id: button.autodarts_board_automatische_kalibrierung_starten
      - conditions:
          - condition: trigger
            id: ended
        sequence:
          - action: switch.turn_off
            target:
              entity_id: switch.autodarts_board_erkennung
          - action: light.turn_off
            target:
              entity_id: light.dart_board
mode: queued
```

### Jeden Montag eine neue Trainingssession

```yaml
alias: Darts – wöchentliche Trainingssession
triggers:
  - trigger: time
    at: "04:00:00"
conditions:
  - condition: time
    weekday: mon
actions:
  - action: button.press
    target:
      entity_id: button.autodarts_board_neue_trainingssession
mode: single
```

### Game shot im Übungsspiel ansagen

Sagt ein gewonnenes Leg und ein Überwerfen im [Übungsspiel](entities.de.md#übungsspiel) mit dem Namen des Spielers auf deinen Lautsprechern an.

```yaml
alias: Darts – Ansage im Übungsspiel
triggers:
  - trigger: event.received
    target:
      entity_id: event.autodarts_board_ereignisse
    options:
      event_type:
        - leg_won
        - bust
actions:
  - action: tts.speak
    target:
      entity_id: tts.home_assistant_cloud
    data:
      media_player_entity_id: media_player.dartraum
      message: >-
        {% set event = trigger.to_state.attributes %}
        {# Im Team-Match gewinnt das Team das Leg. #}
        {# Ein Spieler ohne Namen hat ein place, wo ihn die Anzeigetafel mit einer
           anderen Nummer nennt als der seines Platzes. #}
        {% set nummer = event.get('place', event.player) %}
        {% set spieler = event.team_name or event.name or 'Spieler ' ~ nummer %}
        {% if event.event_type == 'leg_won' %}
          Game shot, das Leg für {{ spieler }} mit {{ event.darts }} Darts.
        {% else %}
          Überworfen. {{ spieler }}, du brauchst weiter {{ event.remaining }}.
        {% endif %}
mode: queued
```

Um es zu sagen, wie der Übungs-Caller es sagt, in der Sprache von Home Assistant, nimmst du die Worte des Ereignisses: `message: "{{ trigger.to_state.attributes.call }}"`.

### Die Zusammenfassung eines Matches senden

Schickt nach einem Übungsmatch mehrerer Spieler die Zahlen jedes Spielers aufs Handy. `match_won` bringt die [Match-Zusammenfassung](entities.de.md#übungsspiel) in `summary` mit; X01 hat Averages und Checkouts, Cricket `mpr` und `marks`.

```yaml
alias: Darts – Match-Zusammenfassung
triggers:
  - trigger: event.received
    target:
      entity_id: event.autodarts_board_ereignisse
    options:
      event_type:
        - match_won
actions:
  - action: notify.mobile_app_handy
    data:
      title: >-
        {% set event = trigger.to_state.attributes %}
        {{ event.name or 'Spieler ' ~ event.get('place', event.player) }} gewinnt
      message: >-
        {%- for player in trigger.to_state.attributes.summary %}
        {{ player.name or 'Spieler ' ~ player.get('place', player.player) }}: Legs {{ player.legs }}
        {%- if player.get('average') is not none %}, Average {{ player.average }}{% endif %}
        {%- if 'scores_180' in player %}, 180er {{ player.scores_180 }}{% endif %}
        {%- if player.get('checkout_rate') is not none %}, Checkout {{ player.checkout_rate }} %{% endif %}
        {%- if player.get('mpr') is not none %}, MPR {{ player.mpr }}{% endif %}.
        {%- endfor %}
mode: queued
```

### Der Sportbericht zum ersten Kaffee

Spielt den [Bericht vom letzten Abend](scoreboard.de.md#der-abend-als-sportbericht) auf den Lautsprechern des Boards, sobald morgens jemand in die Küche kommt. Nach einem Abend ohne Darts läuft nichts. Eine Stimme, die etwas kostet, braucht vorher einen Tipp auf **Anhören**, darum übergeht `continue_on_error` einen Morgen, vor dem das niemand getan hat.

```yaml
alias: Darts - der Bericht zum Kaffee
triggers:
  - trigger: state
    entity_id: binary_sensor.kueche_bewegung
    to: "on"
conditions:
  - condition: time
    after: "08:00:00"
    before: "11:00:00"
  - condition: template
    value_template: >-
      {{ this.attributes.last_triggered is none
         or this.attributes.last_triggered < today_at('08:00') }}
actions:
  - action: homedarts.play_report
    continue_on_error: true
mode: single
```

### Bestleistung und Tagesziel feiern

```yaml
alias: Darts – Bestleistung
triggers:
  - trigger: event.received
    target:
      entity_id: event.autodarts_board_ereignisse
    options:
      event_type:
        - personal_best
        - daily_goal_reached
actions:
  - action: notify.mobile_app_handy
    data:
      message: >-
        {% set event = trigger.to_state.attributes %}
        {% if event.event_type == 'personal_best' %}
          Neue Bestleistung: {{ event.record | replace('_', ' ') }} {{ event.value }}
          (vorher {{ event.previous }}){{ ' von ' ~ event.name if event.name }}!
        {% else %}
          Tagesziel erreicht: {{ event.darts }} Darts, {{ event.streak }} Tage in Folge.
        {% endif %}
mode: queued
```

### Trainingssessions des Monats zählen

Der [Trainingskalender](entities.de.md#trainingskalender) beantwortet Fragen zur Vergangenheit, etwa in einem Skript:

```yaml
sequence:
  - action: calendar.get_events
    target:
      entity_id: calendar.autodarts_board_trainingskalender
    data:
      start_date_time: "{{ now().replace(day=1, hour=0, minute=0, second=0) }}"
      end_date_time: "{{ now() }}"
    response_variable: kalender
  - variables:
      sessions: >-
        {{ kalender['calendar.autodarts_board_trainingskalender'].events
           | selectattr('summary', 'match', 'Training ·') | list | count }}
```

### Einen Erfolg feiern

Eine Benachrichtigung mit Spieler, Erfolg und Stufe. Das Attribut `achievement` ist der Schlüssel des [Erfolgs](entities.de.md#erfolge), etwa `maximum` oder `short_leg`; die Tabelle dort nennt jeden.

```yaml
alias: Darts – Erfolg
triggers:
  - trigger: event.received
    target:
      entity_id: event.autodarts_board_ereignisse
    options:
      event_type:
        - achievement_unlocked
actions:
  - action: notify.mobile_app_handy
    data:
      message: >-
        {% set event = trigger.to_state.attributes %}
        {% set titles = {'maximum': '180', 'ton_plus': '100+-Aufnahmen',
           'high_finish': 'High Finish', 'short_leg': 'Kurzes Leg',
           'legs_won': 'Gewonnene Legs', 'streak': 'Serie'} %}
        {% set medal = ['Bronze', 'Silber', 'Gold', 'Platin'][event.tier - 1]
           if event.tiers > 1 else 'freigeschaltet' %}
        {{ event.name }}: {{ titles.get(event.achievement, event.achievement) }}, {{ medal }}!
mode: queued
```

### Spiel per Sprache starten

Der Blueprint [Start a game by voice](#start-a-game-by-voice) macht das mit Sätzen auf Deutsch, Englisch, Spanisch, Französisch, Niederländisch und Polnisch. Für eigene Sätze lass die Aktion antworten: Sie kennt die Spiele unter ihren Namen in jeder Sprache der Integration und sagt mit `response_variable`, was gestartet ist oder was nicht gepasst hat, in Worten, die Assist aussprechen kann. Setze ein festes Wort wie „Spiel“ vor `{game}`, damit der Satz nie einen anderen Befehl von Assist abfängt.

```yaml
alias: Darts – per Sprache starten
triggers:
  - trigger: conversation
    command:
      - "lass uns [das] Spiel {game} mit {names} spielen"
actions:
  - action: homedarts.start_game
    data:
      game: "{{ trigger.slots.game }}"
      spoken_players: "{{ trigger.slots.names }}"
    response_variable: result
  - set_conversation_response: "{{ result.message }}"
mode: single
```

### Eine Aufnahme per Sprache eingeben

Der Blueprint [Enter darts by voice](#enter-darts-by-voice) macht das mit Sätzen auf Deutsch, Englisch, Spanisch, Französisch, Niederländisch und Polnisch. Für eigene Sätze, etwa in einer anderen Sprache, lass die Aktion antworten: Mit `response_variable` sagt sie, was die Aufnahme erzielt hat und was bleibt und wer als Nächstes wirft, oder warum es nicht ging. Mit `player` bekommt ein falsch verstandener Name die Aufnahme nie.

```yaml
alias: Darts - eine Aufnahme per Sprache
triggers:
  - trigger: conversation
    command:
      - "{name} warf {0..180:score}"
actions:
  - action: homedarts.enter_visit
    data:
      score: "{{ trigger.slots.score }}"
      player: "{{ trigger.slots.name }}"
    response_variable: result
  - set_conversation_response: "{{ result.message }}"
mode: queued
```

### Ergebnisse eines Turniers ansagen

Sag jedes Ergebnis eines [Turniers](entities.de.md#turniere), das nächste Match und den Sieger auf deinen Lautsprechern an.

```yaml
alias: Darts – Turnieransage
triggers:
  - trigger: event.received
    target:
      entity_id: event.autodarts_board_ereignisse
    options:
      event_type:
        - tournament_match_finished
        - tournament_finished
actions:
  - action: tts.speak
    target:
      entity_id: tts.home_assistant_cloud
    data:
      media_player_entity_id: media_player.dartraum
      message: >-
        {% set event = trigger.to_state.attributes %}
        {% if event.event_type == 'tournament_finished' %}
          {{ event.winner }} gewinnt das Turnier vor {{ event.runner_up }}!
        {% elif event.draw %}
          {{ event.players | join(' und ') }} trennen sich {{ event.legs | join(' zu ') }}.
          {% if event.next %}Als Nächstes: {{ event.next | join(' gegen ') }}.{% endif %}
        {% else %}
          {{ event.winner }} schlägt {{ event.loser }},
          {{ event.legs | max }} zu {{ event.legs | min }} Legs.
          {% if event.next %}Als Nächstes: {{ event.next | join(' gegen ') }}.{% endif %}
        {% endif %}
mode: queued
```

### Eine Aufnahme von Hand eingeben

Für einen Spieler ohne Kameras oder ein Board mit ausgeschalteter Erkennung: Ein Skript gibt eine ganze Aufnahme ein, etwa „T20 T20 S20“ aus einem Textfeld im Dashboard oder von Assist, und gibt weiter. Schalte zuerst *Übungsspiel manuelle Eingabe* ein; die Darts zählen wie erkannte und sind mit `manual` markiert.

```yaml
script:
  darts_enter_visit:
    alias: Darts - Aufnahme von Hand eingeben
    fields:
      darts:
        description: Die Felder der Aufnahme, etwa T20 T20 S20
        example: T20 T20 S20
        selector:
          text: {}
    sequence:
      - repeat:
          for_each: "{{ darts.split() }}"
          sequence:
            - action: homedarts.throw_dart
              data:
                segment: "{{ repeat.item }}"
      - action: homedarts.next_player
    mode: single
```

Eine Taste im Dashboard nimmt die letzte Aufnahme zurück, für eine falsche Erkennung, die erst nach dem Ziehen der Darts auffällt; die [Anzeigetafel](cards.de.md#darts-korrigieren-und-eingeben) hat eine eingebaut:

```yaml
type: button
name: Letzte Aufnahme zurück
icon: mdi:undo
tap_action:
  action: perform-action
  perform_action: homedarts.undo_visit
  confirmation:
    text: Die letzte Aufnahme zurücknehmen?
```

### Die Hausregeln mitschreiben

Wer die nächste Runde holt, ist ein Leg später vergessen. Diese Automation schreibt jede erfüllte [Hausregel](scoreboard.de.md#hausregeln) zu einer 26 auf eine Liste von Home Assistant, etwa eine der Integration *Lokale To-do-Liste*, mit dem Namen und dem, was zu tun ist:

```yaml
alias: Darts - Hausregeln auf eine Liste
triggers:
  - trigger: event.received
    target:
      entity_id: event.autodarts_board_ereignisse
    options:
      event_type:
        - house_rule
conditions:
  - condition: template
    value_template: "{{ trigger.to_state.attributes.rule_event == 'twenty_six' }}"
actions:
  - action: todo.add_item
    target:
      entity_id: todo.runden
    data:
      item: "{{ trigger.to_state.attributes.name or 'Jemand' }}: {{ trigger.to_state.attributes.text }}"
mode: queued
max: 10
```

Ohne die Bedingung schreibt sie jede Regel auf. `rule_event` ist `twenty_six`, `three_misses`, `bust`, `one_eighty`, `leg_won`, `leg_lost`, `match_won`, `match_lost`, `exactly`, `at_least`, `high_checkout`, `double_one`, `whitewash`, `new_best` oder `bullseye`, und `rule` ist die Nummer der einen Regel an diesem Board. `times` sagt, wie oft sie den Spieler heute Abend getroffen hat. Nimmt jemand die [Aufnahme zurück](entities.de.md#aufnahme-zurücknehmen-homedartsundo_visit), nennt das Ereignis `visit_undone` in `rules` die Regeln, die damit entfallen.

### Den Bot auslassen

Die Darts des [Bots](entities.de.md#bot) lösen die üblichen Ereignisse mit `bot: true` und seinem Vornamen in `bot_name` aus; der `name` seines Platzes bleibt leer. Die Blueprints kennen ihn:

- Celebrate a visit score und die Light show lassen den Bot aus; mit *Also for the bot* nehmen sie ihn mit.
- Der Highlight-Foto-Blueprint macht kein Foto von den Darts des Bots, die nicht im Board stecken.
- Der Übungs-Caller sagt „Bot“; mit *Call the bot by its name* sagt er Nora. Die Anzeigetafel sagt Nora und, wenn ein [Voice-Pack](#voice-packs-der-caller) keinen Sound für seinen Namen hat, `the_bot_calm_on`, wo eine Ansage jemanden braucht: Ein Game Shot kommt ohne ihn aus. Die Punkteanzeige zeigt *Nora (Bot)* wie die Anzeigetafel, auch in deinen eigenen Texten, außer du setzt ein *Word for the bot*.

Eine Automation aus einem Blueprint nimmt keine eigenen Bedingungen, solange du nicht die Kontrolle über sie übernimmst; nutze dort diese Einstellungen. Um in einer eigenen Automation nur deine eigenen Aufnahmen zu feiern, ergänze eine Bedingung:

```yaml
conditions:
  - condition: template
    value_template: "{{ not trigger.to_state.attributes.get('bot', false) }}"
```

## Online-Matches (experimentell)

In Online-Matches auf play.autodarts.io kommen deine eigenen Darts wie gewohnt an. Überwerfen, gewonnene Legs und Matches und die Darts deiner Gegner bringt die optionale Online-Brücke mit der Browser-Erweiterung Tools for Autodarts, als Board-Ereignisse, deren Typ mit `online_` beginnt. Die [Anleitung zu Online-Matches](online-matches.de.md) erklärt die Einrichtung.

## Automationen älterer Versionen anpassen

Ab Version 2.0 heißt die Integration HomeDarts for Autodarts, und ihre Aktionen beginnen mit `homedarts.`: Ersetze in Automationen und Skripten, die eine davon aufrufen, `autodarts.` durch `homedarts.`, zum Beispiel `homedarts.next_player`. Die Entitäts-IDs und die Board-Ereignisse bleiben, wie sie sind, und die Automationen aus den Blueprints laufen weiter. [Von Autodarts zu HomeDarts](new-name.de.md) erklärt den Wechsel.

Automationen, die eine 180 feiern oder eine Aufnahme mit `visit_completed` ansagen, reagieren erst beim Ziehen der Darts. Stelle sie auf `visit_thrown` um, dann reagieren sie, sobald der dritte Dart landet, wie in den [Beispielen](#lichtshow-bei-einer-180).

Ab Version 1.0 meldet der Sensor **Erkennungsstatus** übersetzbare Zustände wie `stopped`, `throw` oder `takeout_in_progress`. Ältere Versionen meldeten den Rohtext des Board Managers, etwa `Stopped` oder `Takeout in progress`. Passe Automationen an, die mit dem alten Text vergleichen:

| Vorher | Jetzt |
| --- | --- |
| `Stopped` | `stopped` |
| `Starting`, `Stopping` | `starting`, `stopping` |
| `Throw` | `throw` |
| `Takeout`, `Takeout in progress` | `takeout`, `takeout_in_progress` |
| `Calibrating` | `calibrating` |
| `Error` | `error` |

Die Oberfläche zeigt diese Zustände übersetzt an. Der Sensor *Letztes Ereignis* liefert weiterhin den Rohtext. Er ist jetzt ein Diagnose-Sensor und startet wie *CPU-Auslastung* auf einem Board, das mit Version 1.6.0 oder neuer eingerichtet wurde, deaktiviert: Aktiviere ihn auf der Geräteseite, bevor eine Automation ihn nutzt. Früher eingerichtete Boards behalten beide Entitäten, wie sie sind.
