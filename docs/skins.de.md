---
description: "Gib der Anzeigetafel am Board ein anderes Aussehen: Installiere einen Skin aus dem Marketplace, oder mache mit ein paar Zeilen HTML deinen eigenen."
---

# Skins

[← Dokumentation](README.de.md) · [English](skins.md)

Ein Skin gibt der [Anzeigetafel](scoreboard.de.md) ein anderes Aussehen: andere Farben oder ein ganzes eigenes Bild für das laufende Spiel, etwa eine Kreidetafel, eine Leuchtreklame oder eine Dartscheibe, in die die Darts fliegen. Das Spiel selbst bleibt gleich. HomeDarts zählt, der Caller ruft, und Tastenfeld und Korrekturen funktionieren wie immer.

<img src="images/de/skin-chalk.png" alt="Die Anzeigetafel mit dem Skin Kreide während eines 301-Matches: die Namen und Punkte von Alex und Sam in weißer Handschrift auf grüner Tafel, ein gelber Rahmen um Alex, der wirft, und darunter die Darts der Aufnahme" width="760">

**Du willst einen eigenen?** Auf der [Spielwiese](https://dennis-otto.github.io/homedarts-for-autodarts/playground/index.html?lang=de) läuft schon einer in deinem Browser: Ändere etwas, und du siehst es sofort. [Dein erster Skin in zehn Minuten](first-skin.de.md) führt dich von dort bis zu deiner Anzeigetafel, allein oder mit einer KI.

**Auf dieser Seite:** [Zwei für den Anfang](#zwei-für-den-anfang) · [Aussehen wählen](#aussehen-wählen) · [Skin installieren](#skin-installieren) · [Wenn etwas nicht passt](#wenn-etwas-nicht-passt) · [Einen eigenen machen](#einen-eigenen-machen) · [Eine Szene](#eine-szene) · [Das Ergebnis eines Trainingsplans](#das-ergebnis-eines-trainingsplans) · [Farben](#farben) · [Szenen, die leben](#szenen-die-leben) · [Große Momente](#große-momente) · [Musik](#musik) · [Einstellungen, Schriften und Dateien](#einstellungen-schriften-und-dateien) · [Prüfen](#prüfen) · [Testen](#testen) · [Veröffentlichen](#veröffentlichen) · [Worauf du dich verlassen kannst](#worauf-du-dich-verlassen-kannst)

## Zwei für den Anfang

Beide zeichnen jedes Spiel, auf Fernseher, Tablet und Handy, und beide sind kostenlos. Die Schaltfläche öffnet den Skin im Marketplace deines Home Assistant, wo du **Installieren** wählst. Danach wählst du ihn unter [**Aussehen**](#aussehen-wählen).

### Big Show

**Ein TV-Finale für dein Dartboard:** eine Halle in 3D, ein Publikum, das den Atem anhält, und dein Name in Gold, wenn du gewinnst.

<a href="https://github.com/user-attachments/assets/6413965d-d087-4bca-ac3b-a4057d30f75c"><img src="images/skins/big-show-de.webp" alt="Der Film von Big Show: Alex betritt in goldenen Buchstaben die Bühne einer Halle, drei Darts landen in der Triple 20, und eine goldene 180 steht zwischen Feuer und Papier. Tippe, um ihn mit Ton abzuspielen" width="100%"></a>

[![Home Assistant öffnen und Big Show im Marketplace anzeigen.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Dennis-Otto&repository=homedarts-big-show&category=plugin)

[Was Big Show kann](https://github.com/Dennis-Otto/homedarts-big-show/blob/main/README.de.md)

### Pixel

**Der LED-Dartautomat der Achtziger:** jedes Spiel auf einer Wand aus Lampen, und eine 180, die wie ein Jackpot einläuft.

<a href="https://github.com/user-attachments/assets/ca4bb228-e4f5-4814-9596-c2bc9c8966b5"><img src="images/skins/pixel-de.webp" alt="Der Film von Pixel: ein 301-Match auf einer Wand aus LEDs, eine 180, die wie ein Jackpot einläuft, mit Funken, und Killer zu acht. Tippe, um ihn mit Ton abzuspielen" width="100%"></a>

[![Home Assistant öffnen und Pixel im Marketplace anzeigen.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Dennis-Otto&repository=homedarts-pixel&category=plugin)

[Was Pixel kann](https://github.com/Dennis-Otto/homedarts-pixel/blob/main/README.de.md)

Home Assistant 2026.10 und älter haben noch keinen Marketplace: Dort installiert sie [HACS](#skin-installieren).

## Aussehen wählen

**An der Anzeigetafel:** **Menü → [Ton & Show](scoreboard.de.md#ton-und-show) → Aussehen** zeigt jeden Skin, den du installiert hast, mit seinem Bild und wer ihn gemacht hat, und wo einer hier nicht läuft, warum. **10 Sekunden ausprobieren** legt ihn auf die Anzeigetafel, bevor du dich entscheidest.

**In den Einstellungen,** wo ein Skin auch seine eigenen Einstellungen hat: Öffne den Editor der Anzeigetafel-Karte oder im [automatischen Dashboard](cards.de.md#automatisches-dashboard) oben rechts den Stift, auf einem Handy das Menü (⋮) → **Dashboard bearbeiten**, Abschnitt *Ansicht Anzeigetafel*. **Aussehen** bietet *Standard* und jeden Skin, den du installiert hast. Hat der Skin Einstellungen, stehen sie gleich darunter.

Ein Tablet an der Wand, das die Anzeigetafel schon zeigt, holt sich einen Skin, den du gerade auf dem Handy installiert hast, von selbst.

Ein Skin zeichnet das laufende Spiel, und seine Farben gelten für die ganze Karte. Auch eigene Bilder für die Spiele der Spielauswahl kann er mitbringen, und eigene Seiten, sogar eine anstelle der Spielauswahl. Alles andere, etwa die Zusammenfassung eines Matches und das Turnier, sieht aus wie immer, in diesen Farben. Hat ein Skin für ein Spiel kein Bild, sieht auch dieses Spiel aus wie immer. Das [Stream-Overlay](scoreboard.de.md#stream-overlay) behält sein eigenes Aussehen.

In YAML nennt `skin` den Skin, und unter `skin_` mit seinem Namen stehen seine Einstellungen:

```yaml
type: custom:homedarts-scoreboard-card
full_height: true
skin: chalk
skin_chalk:
  chalk: "#9be7ff"
```

## Skin installieren

**Ein Skin ist ein Programm von jemand anderem.** Wie jede Karte aus dem Marketplace kann er in Home Assistant alles, was du kannst. Installiere nur Skins von Leuten, denen du vertraust. HomeDarts hat ihn nicht geprüft.

1. Öffne in Home Assistant **Einstellungen → Marketplace**, suche nach dem Skin und öffne ihn. Hast du nur seine Adresse bei GitHub, wähle **Über Link hinzufügen** und als Typ *Dashboard*. Home Assistant 2026.10 und älter haben noch keinen Marketplace: Geh dieselben Schritte in [HACS](https://hacs.xyz).
2. Wähle **Installieren**, und lade die Seite neu, wenn Home Assistant danach fragt.
3. Wähle den Skin unter [**Aussehen**](#aussehen-wählen).

In HACS, und für einen Skin, den der Marketplace nicht führt, reicht die Adresse, etwa `https://github.com/Dennis-Otto/homedarts-big-show` oder `https://github.com/Dennis-Otto/homedarts-pixel`: In HACS trägst du sie unter **⋮ → Benutzerdefinierte Repositories** ein, mit dem Typ *Dashboard*.

Ein kleiner Skin braucht keinen Marketplace: Leg seine Dateien in den Ordner `www` deiner Konfiguration, etwa als `www/homedarts-chalk.js`, und füge unter **Einstellungen → Dashboards**, Menü (⋮) → **Ressourcen**, `/local/homedarts-chalk.js` als *JavaScript-Modul* hinzu. Drei kleine, alle frei zu benutzen und zu ändern:

- [homedarts-chalk.js](skins/homedarts-chalk.js) mit seiner Schrift [kalam.woff2](skins/kalam.woff2) und seinem [Bild](skins/homedarts-chalk.webp), nebeneinander in `www`: *Kreide*, wie oben auf dieser Seite, für jedes Spiel. Ohne die Schrift schreibt er in schlichten Buchstaben.
- [homedarts-midnight.js](skins/homedarts-midnight.js) mit seinem [Bild](skins/homedarts-midnight.webp): *Mitternacht*, das gewohnte Aussehen in den Farben der Nacht
- [homedarts-groove.js](skins/homedarts-groove.js): *Groove*, das gewohnte Aussehen in warmen Farben, mit [Musik](#musik), die mit dem Spiel mitgeht

<img src="images/de/skin-midnight.png" alt="Die Anzeigetafel mit dem Skin Mitternacht während eines 301-Matches: das gewohnte Aussehen in Weiß auf einem dunklen violetten Verlauf, mit einem violetten Rahmen um Alex, der wirft" width="760">

## Wenn etwas nicht passt

- **Statt des Skins siehst du das gewohnte Aussehen.** Eine leise Zeile unter dem Titel der Anzeigetafel sagt einmal, warum, ebenso die Liste unter *Aussehen* hinter dem Namen des Skins: Er ist nicht installiert, er braucht ein neueres HomeDarts, seine Dateien wurden nicht geladen, oder er hatte einen Fehler. Einzelheiten stehen in der Konsole des Browsers, mit der Adresse, bei der du sie melden kannst.
- **Ein Skin hält die Seite an.** Lade sie neu: Nach dem zweiten Mal lässt HomeDarts diese Version des Skins aus, bis er ein Update bekommt. Mit `?homedarts_skin=standard` am Ende der Adresse startet eine Seite ganz ohne Skins.
- **Etwas stimmt nicht, und du weißt nicht, wessen Fehler es ist.** Wähle unter *Aussehen* den *Standard*. Ist der Fehler noch da, [melde ihn bitte HomeDarts](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/new/choose); ist er weg, möchte der Autor des Skins davon wissen.

## Einen eigenen machen

**Dein erster?** [Dein erster Skin in zehn Minuten](first-skin.de.md) geht Schritt für Schritt. Hier steht, was dahintersteckt.

**Fang auf der [Spielwiese](https://dennis-otto.github.io/homedarts-for-autodarts/playground/index.html?lang=de) an:** Dort läuft schon ein Skin in einem Spiel, neben seinem Code. Ändere etwas, und du siehst es sofort. Nichts zu installieren, und nichts verlässt die Seite.

<img src="images/de/playground.png" alt="Die Spielwiese: links die Anzeigetafel auf einem Fernseher während eines 501, die Punkte des Spielers am Board groß und leuchtend, darunter Schaltflächen, um das Spiel abzuspielen und zu einer 180, zum Überwerfen oder zu einem gewonnenen Leg zu springen; rechts der Code des Skins mit einem Feld für jede seiner Farben und Schaltflächen mit Ideen zum Ausprobieren" width="760">

- **38 aufgezeichnete Spiele** laufen von selbst oder Zug um Zug, und eine Schaltfläche führt zu jedem Ereignis: zu einer 180, zum Überwerfen, zu einem verlorenen Leben bei Killer.
- **Auf Fernseher, Tablet, Handy und in einer Spalte,** oder auf allen zugleich; hell und dunkel, mit langen Namen, mit dem Tastenfeld, mit weniger Bewegung, mit Ton, in fünf Sprachen und mit der Spielauswahl über dem Spiel.
- **Auch deine eigenen Dateien:** Zieh sie auf die Seite, oder lass sie einem Ordner folgen, während du in deinem eigenen Editor schreibst.
- **Für eine KI:** *Für eine KI kopieren* nimmt den Code, die Regeln und alles mit, was nicht stimmt.

Du brauchst etwas HTML und CSS. Ein Skin ist eine Datei in JavaScript, und das hier ist ein ganzer:

```js
// The smallest skin: a name and a number for each side, in every game.
// Licence of this file: MIT-0.
(window.homedartsSkins ??= []).push({
  id: "first",
  name: "My first skin",
  version: "0.1.0",
  api: 1,
  issues: "https://github.com/your-name/homedarts-first/issues",
  colors: { background: "#101820", text: "#ffffff", muted: "#b8c4ce", accent: "#ffcc00", tile: "#22303c" },
  styles: `
    .wall { height: 100%; display: grid; grid-template-columns: repeat(auto-fit, minmax(22cqw, 1fr)); align-content: center; text-align: center; }
    .side { font-size: min(5cqw, 16cqh / var(--rows)); opacity: .6; transition: opacity .3s; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .side.up { opacity: 1; }
    b { display: block; font-size: 2.3em; line-height: 1.1; }
    small { display: block; min-height: 1.3em; font-size: .6em; white-space: normal; }
  `,
  scenes: {
    game: ({ game }, ui) => ui.html`
      <div class="wall" style="--rows: ${Math.ceil(game.sides.length / 4)}">
        ${game.sides.map((side) => ui.html`
          <div class="side ${side.up ? "up" : ""}" data-key=${side.key}>
            ${side.name} <b>${side.score}</b> <small>${(side.up || game.over) && game.note}</small>
          </div>`)}
      </div>`,
  },
});
```

[Speichere ihn](skins/homedarts-first.js), installiere ihn als [einzelne Datei](#skin-installieren) und wähle ihn aus.

**Sieh jede Änderung an deinem eigenen Board:** Öffne das Dashboard mit `?homedarts_skin=live` am Ende seiner Adresse, etwa `http://homeassistant.local:8123/dashboard-darts/0?homedarts_skin=live`. Diese Seite sieht jede Sekunde nach, ob sich eine Datei eines Skins in `www` geändert hat, zeigt sie sofort und sagt in einer Ecke, was daraus geworden ist. Jede andere Seite bleibt, wie sie ist, und Browser behalten eine Datei aus dem Ordner `www` einen Monat lang: Lade so eine Seite einmal mit **Strg+F5** neu, auf einem Mac mit **⌘+Umschalt+R**, oder ändere die Adresse der Ressource, etwa `/local/homedarts-first.js?v=2`.

- **`id`** ist der Name, unter dem Dashboards den Skin kennen. Er ändert sich nie: Kleinbuchstaben, Ziffern und Bindestriche.
- **`version`** steht in der Konsole neben einem Fehler und in der Adresse der Dateien; so erreicht eine neue Version jeden Browser sofort.
- **`issues`** ist die Seite, auf der Leute melden, was am Skin nicht stimmt.
- **`api: 1`** ist die Schnittstelle, für die der Skin gemacht ist.

**Für alle, die ein Aussehen auswählen,** kann ein Skin mehr über sich sagen. Alles davon ist freiwillig:

```js
  about: { en: "A dark hall with a crowd", de: "Eine dunkle Halle mit Publikum" },
  author: "Sam",
  from: import.meta.url,
  picture: "night.webp",
  needs: "2.24",
```

Damit stellt die Seite [Ton & Show](scoreboard.de.md#ton-und-show) deinen Skin vor:

- **`about`** ist ein Satz darüber, was man sieht, und **`author`** sagt, wer ihn gemacht hat.
- **`picture`** ist eine Datei neben dem Skin, aufgenommen mitten in einem Spiel: 16:9, etwa 640 mal 360 Pixel und unter 100 kB. Die [Prüfung](#prüfen) macht dir eins, `501-tv.png`: Verkleinere es auf die halbe Breite.
- **`needs`** ist die erste Version von HomeDarts, die alles hat, was der Skin nutzt. Eine ältere zeigt das Standard-Aussehen und sagt, dass er ein neueres HomeDarts braucht.

[homedarts-chalk.js](skins/homedarts-chalk.js) ist ein Skin zum Weitermachen: rund hundert Zeilen, die jedes Spiel auf jedem Bildschirm zeichnen, mit den Marks von Cricket, den Zahlen von Killer und einer eigenen Schrift. Alles, was ein Skin benutzen kann, steht mit einem Kommentar zu jedem Teil in [homedarts-skin.d.ts](skins/homedarts-skin.d.ts), auf Englisch. Visual Studio Code liest sie: Leg sie neben deine Datei, beginne die Datei mit `/// <reference path="homedarts-skin.d.ts" />`, und der Editor ergänzt die Felder innerhalb von `push({ … })`, während du schreibst.

**Du arbeitest mit einer KI?** Gib ihr [homedarts-skins.txt](skins/homedarts-skins.txt): die Regeln, die Typen, die Beispiele und den Stand jedes Spiels in einer Datei. Dann sag ihr, was dir vorschwebt.

## Eine Szene

`scenes.game` ist eine Funktion. Sie bekommt den Stand des Spiels und gibt zurück, was zu sehen ist. Die Karte fragt sie nach jedem Dart neu.

**Drei Felder reichen für jedes Spiel,** auch für eines, das HomeDarts erst nächstes Jahr bekommt:

| Feld | Was es ist |
| --- | --- |
| `game.sides` | Wofür eine Anzeigetafel eine Spalte hat: jeder Spieler oder jedes der zwei Teams, mit `name`, `up` (wirft gerade), `won`, `out`, `legs` und `sets` |
| `side.score` | Die eine große Zahl: der Rest bei X01, Punkte, Leben bei Killer. `null`, wo es keine gibt, etwa beim Ausbullen |
| `game.note` | Die Worte für den Moment in der Sprache des Nutzers: `T20 T19 D12`, das Ziel `D16`, `Beliebiges Double`, `Überworfen`. Sie gehören der Seite, die `up` ist; ist ein Trainingsspiel vorbei, sagen sie, wie es lief |

Alles andere ist da, wenn du es willst. Einige der Felder:

- **`game.kind`** ist das Spiel, etwa `"x01"`, `"cricket"` oder `"killer"`, und jedes hat eigene Felder: `route` und `leaves` bei X01, `rows` und `marks` bei Cricket, `lives` und `number` bei Killer, `scorecard` bei Golf.
- **`game.aim`** hat die Felder, auf die als Nächstes gezielt wird, für eine Scheibe, die du zeichnest. **`darts`** hat die Darts im Board mit der Stelle, an der sie stecken.
- **`match`** hat das Format, das Leg, wer gewonnen hat, was der nächste Dart entscheiden kann (`stakes`) und mit welchen Feldern (`stakesBeds`). In einem Trainingsspiel ist es `null`.
- **`game.up`** ist, wer wirft, und `null`, sobald das Spiel vorbei ist. Eine Szene, die immer jemanden zeigt, nimmt dann `match?.result?.winners[0]`.
- **`visit`** hat, was die Aufnahme im Spiel wert ist, ob sie überworfen ist, und in `events` alles, was sie bewirkt hat, etwa ein verlorenes Leben. Sag `visit.worth.words`: Das ist *6 Marks* bei Cricket, *1 Schlag* bei Golf und *26* in X01, in der Sprache des Benutzers. Die `points` der Felder sind für sechs Marks 122, und für drei Darts, die bei Cricket nichts zählen, können sie über 100 sein.
- **`room`** ist die Größe der Szene in Pixeln, und ob ein Tastenfeld neben ihr steht.
- **`side.lead`** sagt von 0 bis 1, wie weit eine Seite vorn liegt, in jedem Spiel gleich: 0 ist gleichauf oder hinten, 1 sind fünf gute Aufnahmen. **`game.progress`** sagt von 0 bis 1, wie nah das Leg am Ende ist. So kann sich ein Bild zu dem neigen, der führt, und Musik kann wachsen, ohne eine Regel eines Spiels in deinem Skin. Beide ändern sich mit einem Dart, und jedes Leg beginnt mit 0. [Wie sie berechnet werden](how-it-works.de.md#wie-ein-spiel-steht)
- **`player.dart`** ist der [kleine Dart](tricks.de.md#dein-eigener-dart), den der Spieler angezogen hat: `color`, `face` und `hat`, was der Abend gerade mit ihm macht (`hot`, `plaster`, `sleepy`), und der verdiente Umhang. Mach ihn zum Helden deiner Szenen, oder nimm nur die Farbe: Ohne eigene Wahl haben nie zwei Spieler eines Spiels dieselbe.
- **`evening`** merkt sich, was vorher war, über alle Spiele des Abends: wer wie viele Legs und Matches gewonnen hat (`players`), wer führt (`leaders`) und die Überraschungen (`tricks`) und großen Momente, die diese Anzeigetafel gesehen hat, jede mit wem und wie oft, die neueste zuletzt. Für ein Finale nimm `evening.tricks`: Das sind die Figuren, die alle kennen. `key` findet einen Spieler den ganzen Abend wieder, auch einen Gast auf einem anderen Platz, und `lastVisit` sagt, ob der Abend noch läuft. Zu speichern gibt es nichts.
- **`evening.meter`** ist das [Partymeter](tricks.de.md#das-partymeter), von 0 bis 1, und `evening.fever` sagt, wann die Minute seines Fiebers begonnen hat und wann sie endet: In ihr ist jede Überraschung golden. Die Karte zieht eine Linie über deiner Szene und lässt ihren Rand leuchten. Mit `draws: "meter"` überlässt sie beides dir: Zeichne es aus `state.evening`, und was die letzte Aufnahme gebracht hat, steht in `heat` des Ereignisses `visit`. Deine eigene Antwort auf `match_won` tritt an die Stelle der Verbeugung nach dem Match.

- **`game.next`** ist, wer nach dieser Aufnahme wirft, und **`game.maxPlayers`**, wie viele mitspielen können: 4 bei X01 und Cricket, 8 bei den Partyspielen. Eine Aufteilung für so viele passt immer.
- **Ein Dart mit `dart.dead`** zählt nichts: auf einer Zahl von Cricket, die niemand mehr braucht, oder beim Ausbullen neben dem einen Dart, den jeder Spieler hat. Zeichne ihn grau. Beim Ausbullen sagt `game.dart`, welcher zählt, und sobald ein weiterer dazukommt, sagt `game.note`, warum er nicht zählt: `Der erste Dart zählt`.
- **`game.noteKind`** sagt, worum es in den Worten geht: `aim` (zielen), `bust` (überworfen), `won` (gewonnen) oder `info`. **`game.shortNote`** sagt dasselbe in wenigen Buchstaben, `Überworfen` statt `Überworfen: Double fehlt`.

**Die Karte behält ihren Titel darüber und die Darts der Aufnahme mit ihrer Summe darunter:** Du musst sie nicht zeichnen, und eine Szene erreicht sie nicht. Das können nur die [`colors`](#farben), auch als Funktion des Spiels: Nach dem Überwerfen werden die Kacheln zum Beispiel rot. `visit(state, ui)`, ein Teil des Skins neben `scenes`, kann dort ein paar eigene Worte sagen, etwa `Birdie` bei Golf; `null` lässt stehen, was die Aufnahme wert ist. `guest(ui)`, ein Teil daneben, beschriftet auf dem Bildschirm für ein neues Spiel die Taste, die einen Spieler ohne Namen hinzufügt, etwa `Ohne Namen spielen`; `null` lässt `+ Gast` stehen. Ein Tastenfeld steht neben der Szene oder darunter.

Was eine Szene zurückgibt:

- **`` ui.html`…` ``** macht HTML und macht jeden Wert sicher, den du einsetzt. Ein Name wie `<b>` bleibt ein Name. Listen gehen hinein, wie sie sind, und `null`, `undefined` und `false` sind nichts. Die Karte bringt das, was zu sehen ist, damit auf den neuen Stand: Gleiche Elemente bleiben, also laufen Übergänge. `data-key` bindet ein Element an einen Spieler, wohin er auch wandert.
- **`null`** gibt diesem Spiel das gewohnte Aussehen. Zeichne die Spiele, die du magst, und lass die anderen.
- **Eine lebende Szene** für ein Canvas oder eigene Animationen: [siehe unten](#szenen-die-leben).

`ui` hat auch die Worte der Karte: `ui.bed("BULL")`, `ui.target("any_double")`, `ui.number(57.3, 1)` und `ui.t("score_legs")` in der Sprache und im Zahlenformat des Nutzers.

Eine Szene ist **abgeschlossen**: Sie hat deine Styles und keine der Seite, und deine erreichen nichts anderes. Sie füllt einen Raum, der ein Größen-Container ist; `cqw` und `cqh` sind also ein Hundertstel seiner Breite und Höhe, auf dem Handy wie auf dem Fernseher. Sie ist ein Bild: Sie nimmt keine Tipps an, und Screenreader bekommen das Spiel von der Karte in Worten.

Das sind echte Räume, in Pixeln, allein und mit den *Tasten* oder der *Scheibe* des Tastenfelds. Killer mit acht Spielern im kleinsten ist das schwerste Bild von allen:

| Bildschirm | Die Szene allein | Mit *Tasten* | Mit *Scheibe* |
| --- | --- | --- | --- |
| Handy hochkant, in einem Dashboard | 344 × 430 | 344 × 430 | 344 × 430 |
| Handy hochkant, `full_height` | 360 × 580 | 360 × 270 | 360 × 110 |
| Handy quer, `full_height` | 810 × 190 | 400 × 190 | 400 × 190 |
| Tablet hochkant, `full_height` | 780 × 880 | 780 × 650 | 780 × 170 |
| Tablet quer, `full_height` | 1120 × 420 | 660 × 440 | 660 × 440 |
| Fernseher, 1280 × 720 | 1220 × 350 | 720 × 380 | 720 × 380 |

Ein Ergebnis darüber, etwa *Alex gewinnt das Match*, nimmt noch einmal rund 50: Ein Handy quer lässt dann 810 × 140. Weniger als 96 in der Höhe bekommt eine Szene nie.

## Das Ergebnis eines Trainingsplans

`scenes.planResult` ist eine zweite Szene, für das, was ein [Trainingsplan](games.de.md#trainingspläne) gebracht hat. Sie bekommt einen eigenen Stand: `name` und `note` sagen in Worten, welcher Plan es war und wie er ausging, `steps` hat eine Zeile für jeden Schritt mit seinem `value`, dem Bestwert davor in `best` und `newBest`, und `next` sagt, was als Nächstes dran ist. Eine Szene für bis zu zwölf Schritte passt immer:

```js
planResult: ({ steps }, ui) =>
  ui.html`<div>${steps.map((step) => ui.html`<p class=${step.newBest ? "best" : ""}>${step.name} <b>${ui.number(step.value)}</b></p>`)}</div>`,
```

Die Karte behält über der Szene ihren Titel und diesen Satz und darunter die Knöpfe für das nächste Training und ein neues Spiel. Ohne diese Szene, oder wo sie `null` zurückgibt, sieht das Ergebnis aus wie im Standard, in deinen Farben.

Auf der [Spielwiese](https://dennis-otto.github.io/homedarts-for-autodarts/playground/index.html?lang=de) zeigt *Trainingsplan beendet* eines, und die Idee *Das Ergebnis eines Trainingsplans* zeichnet es in deinem ersten Skin.

## Farben

`colors` allein ist schon ein Skin. Zwölf Farben und zwei Schriften, jede kann fehlen:

| Farbe | Wo sie zu sehen ist |
| --- | --- |
| `background` | Der Grund der ganzen Karte: eine Farbe, ein Verlauf oder ein Bild neben dem Skin |
| `text`, `muted` | Text und Nebentext |
| `line` | Rahmen und Trennlinien |
| `accent` | Was gewählt ist, und der Spieler am Board |
| `tile`, `tileText` | Die Kacheln der Darts, die Tasten und Schaltflächen, und der Text darauf |
| `tileLine` | Die Linie um die Kacheln der Darts und die Punkte der Aufnahme |
| `buttonLine`, `titleLine` | Die Linie um den Status des Boards und die Knöpfe oben, und die unter dem Titel |
| `titleTile`, `titleText` | Der Grund des Titels auf einem Muster und der Text darauf, sonst `tile` und `tileText`; `transparent` lässt das Muster sehen |
| `titleFont`, `tileFont` | Die Schrift des Titels, und die der Darts und der Punkte der Aufnahme: die `family` einer deiner `fonts` |

Bei einem Muster gib auch `tile` an: Die Karte legt es dann unter ihre Texte, damit sie lesbar bleiben. Die Farben des Board-Status bleiben, wie sie sind.

`colors` kann auch eine Funktion sein, `(state, ui) => ({ … })`: für Farben, die einer Einstellung deines Skins folgen oder dem Spiel. Auch sie gilt für die ganze Karte, `state` ist also `null`, wo deine Szene kein Spiel zeichnet, etwa bei der Auswahl des nächsten Spiels: Schreib `state?.game.kind`.

## Szenen, die leben

Gib statt HTML ein Objekt mit `mount()` zurück, und zeichne selbst:

```js
const night = {
  mount(root, state, ui) {
    const canvas = root.appendChild(document.createElement("canvas"));
    const pen = canvas.getContext("2d");
    return {
      update({ darts, room }, change, ui) {
        if (change.cause === "first" || change.cause === "size") Object.assign(canvas, { width: room.width, height: room.height });
        for (const event of change.events) if (event.type === "dart") { /* a dart flies in */ }
        ui.frame((time, delta) => { /* draw; return false when nothing moves any more */ });
      },
      destroy() {},
    };
  },
};
const scenes = { game: (state) => (state.game.mode === "x01" ? night : null) };
```

- **Gib dasselbe Objekt zurück,** solange die Szene weitergeht. Behalte nichts darin: `mount` läuft einmal für jede Karte und wieder, sobald die Karte auf die Seite zurückkommt.
- **`change`** sagt, was zum neuen Stand geführt hat: seine `cause`, etwa `dart`, `visit`, `correction` oder `undo`, die neuen `events`, und ob sich etwas bewegen soll (`animate`). Nach einer Korrektur, einem Zurücknehmen oder einer Pause sei sofort dort. Eine andere Größe (`size`) kommt immer für sich, vor allem anderen, was mit ihr neu ist: Pass dein Canvas dort an.
- **`ui.frame`** zeichnet mit jedem Bild, solange die Szene zu sehen ist, und ruht, während sie weggescrollt ist. `update` kommt zuerst, ein neuer Punktestand ist also gleich im nächsten Bild: Zeichne ihn sofort und lass ihn sich danach bewegen. **`ui.signal`** beendet deine Listener und Anfragen mit der Szene. **`ui.render`** bringt ein Element mit `ui.html` auf den neuen Stand.
- **`ui.after(700, blinken)`** ruft dich einmal nach so vielen Millisekunden. Diese Uhr steht auf einer Seite, die niemand sieht, und endet mit der Szene, eine ruhende Szene kostet also nichts. **`ui.room`** ist die Größe des Platzes.

**Ein Licht, das um einen Rahmen läuft,** ist ein Strich eines SVG, denn `@property` bewirkt in einer Szene nichts. `ui.html` nimmt SVG, wie es HTML nimmt:

```js
const styles = `
  .ring { position: absolute; inset: 0; width: 100%; height: 100%; }
  .ring rect { fill: none; stroke: #ff7a00; stroke-width: 6; stroke-dasharray: 8 92; animation: run 2s linear infinite; }
  @keyframes run { to { stroke-dashoffset: -100; } }
`;
const ring = (ui) => ui.html`<svg class="ring"><rect width="100%" height="100%" pathLength="100"/></svg>`;
```

**Auch HTML kann sich bewegen.** Ein gleiches Element bleibt, seine CSS-Animation läuft also einmal. Gib ihm einen `data-key`, der sich mit dem Dart ändert: Dann bringt jeder Dart ein neues, das sie wieder abspielt:

```js
const last = {
  game({ darts, visit }, ui) {
    const dart = darts.at(-1) ?? null;
    return ui.html`<div class="wall">
      ${dart && ui.html`<b class="hit" data-key="${visit.id}.${darts.length}">${ui.bed(dart.bed)}</b>`}
    </div>`;
  },
};
const styles = `
  .hit { animation: hit .4s; }
  @keyframes hit { from { transform: scale(3); opacity: 0; } }
`;
```

## Große Momente

Auch `moment` ist eine Funktion. Die Karte fragt sie bei jedem großen Moment, etwa einer 180, einem Bust, einem Leg oder dem Match, und was sie zurückgibt, liegt über der Anzeigetafel, die darunter weiterläuft:

```js
const moment = (event, state, ui) => {
  if (event.type === "visit" && event.great === 3) return ui.html`<div class="big">${event.worth.words}!<small>${event.player.name}</small></div>`;
  if (event.type === "match_won") return ui.film("champion.mp4");
};
```

| Du gibst zurück | Was zu sehen ist |
| --- | --- |
| `` ui.html`…` `` | Dein HTML über der Karte, zweieinhalb Sekunden lang. Bewege es mit CSS |
| `{ html, over, ms, sound }` | Dasselbe über der `"scene"`, der `"card"` oder dem ganzen `"screen"`, länger oder mit einem deiner `sounds` |
| `ui.film("180.mp4")` | Einen Film oder ein Bild neben dem Skin, über dem ganzen Bildschirm, mit seinem Ton |
| `{ mount(root, state, ui) { … } }` | Einen Moment, der selbst zeichnet, wie eine [Szene, die lebt](#szenen-die-leben), für ein Canvas oder eine 3D-Welt |
| `null` | Gar nichts |
| `undefined`, oder kein `return` | Das normale Leuchten und Konfetti |

- **Eine große Aufnahme** sagt es selbst: `event.great` ist 3 bei einer 180 und bei neun Marks in Cricket, 2 ab 140 Punkten oder sieben Marks, 1 ab 100 Punkten oder fünf Marks, sonst 0. Richte dich danach, und schreib `event.worth.words`, nicht die `points` der Felder.
- **Er kommt nach dem Punktestand.** Deine Szene zeichnet erst den neuen Stand, und dein Moment beginnt mit dem Bild danach: Etwas Großes aufzubauen kostet niemanden den Punktestand. Der Zustand, den du bekommst, hat ihn schon.
- **Du musst ihn nie beenden.** Das macht der nächste Dart, ein Tipp, eine zurückgenommene Aufnahme oder die Uhr, und Bild und Ton blenden aus. Alles, was du mit `ui.frame`, `ui.play` und `ui.signal` begonnen hast, endet mit ihm.
- **`ui.effects`** ist `"full"` oder `"light"`. Bei `light` antwortest du mit etwas HTML: Jemand will es ruhig, das Gerät ist langsam oder hat keine Grafikkarte, oder die großen Dateien sind noch nicht da.
- **`prepare(ui)`** holt die großen Dateien einmal pro Seite, hinter dem ersten Bild des Spiels: `prepare: (ui) => ui.load("champion.mp4")`. Bis es fertig ist, ist `ui.effects` `light`. Gibt es eine Funktion zurück, ruft die Karte sie, sobald keine Anzeigetafel der Seite sie mehr braucht: Eine 3D-Welt gibt dort ihren Speicher zurück.
- **`sounds`** hat deine Töne unter ihren Namen, `{ cheer: "cheer.mp3" }`, oder eine Funktion, die einen mit Code macht: Sie gibt die Bytes einer WAV-Datei zurück. `sound: "cheer"` spielt einen mit einem Moment ab, `ui.play("cheer")` in dem, was lebt. Vor dem ersten Tipp auf der Anzeigetafel hört ihn niemand, und er wird leiser, während der Caller spricht. Eine Halle, die den ganzen Abend murmelt, ist `ui.play("crowd", { loop: true, music: false })` in einer Szene, die lebt: Sie beginnt, sobald der Ton an ist, und mit `volume(0.1, 2)` hält sie den Atem an. Ein `loop` in einer Szene gilt als Musik, und solange er zu hören ist, lässt HomeDarts seine eigene weg: das Ticken am Ende eines Matches, den Marsch und die Band. Mit `music: false`, für Publikum oder Regen, bleiben sie, und mit `music: true` hat auch eine Melodie die Halle für sich, die nur einmal läuft, etwa für den Einmarsch. Musik, die mit dem Spiel mitgeht, hat [einen eigenen Teil](#musik).
- **`ui.room`** ist die Größe dessen, was dort lebt, denn ein Moment über dem ganzen Bildschirm ist größer als die Szene.
- **`highlight`** ist ein eigenes Ereignis für alle, die eine [Wiederholung](films.de.md#eine-wiederholung-von-der-kamera) wollen: Der Clip einer Kamera ist aufgenommen, einige Sekunden nach der 180. Es hat den `player` und die `points` oder den `checkout`. `ui.film(event.film)` spielt ihn ab, auch in einem Rahmen von dir; mit `undefined` spielt ihn die Karte.
- **`ui.alone`** ist `true` auf einem [zweiten Bildschirm](films.de.md#ein-zweiter-bildschirm), wo keine Szene zu sehen ist. Was deine Szene von selbst zeigt, braucht dort einen Moment.
- **`ui.quiet`** ist `true` in der [Ruhezeit](speakers.de.md#stimme-lautstärke-und-ruhezeit) eines Boards. Deine Geräusche und deine Musik sind dann von selbst leiser, und `ui.effects` ist `light`. Halte deine eigenen Lichter schwach, und lass nichts blitzen.
- **`trick`** ist eine kleine Überraschung für jeden, etwa drei Doppel oder wieder einmal 26: `event.trick` ist ihr [Name](tricks.de.md#die-kunststücke), `event.mood` sagt, ob sie jubelt, scherzt oder neckt, `event.timesAll`, wie oft sie an diesem Abend schon kam, damit ein Gag wachsen kann, und `` ui.t(`trick_${event.trick}`) `` ist ihr Titel in der Sprache des Benutzers. Zufall und [Einstellungen](tricks.de.md#wie-oft) haben schon entschieden: Was bei dir ankommt, ist erwünscht. Wo du `undefined` zurückgibst, zeigt sich der Sticker der Karte; fang also mit den wenigen an, die in deine Welt passen.
- **Ein Spieler kann einen Spitznamen haben.** `player.nickname`, etwa `Blitz-Lisa`, ist für die Show: klein neben oder unter dem Namen, nie an seiner Stelle. Er ist `null` bei allen, die keinen wollen, und beim Bot, und hat bis zu 32 Zeichen: Miss ihn aus wie einen Namen.
- **Ein Spieler kann Geburtstag haben.** `player.celebrates` ist den Abend über `true`: `` ${player.celebrates && ui.html`<i class=hat>🥳</i>`} `` neben dem Namen genügt. Welcher Tag es ist, erfährt kein Skin.
- **Der Bot hat einen Namen.** `player.name` ist, was jeder Bildschirm schreibt, etwa `Nora (Bot)`, und `player.rival.name` ist der Vorname allein, etwa `Nora`, für eine Zeile, die jemand sagt. Zeig immer, dass es einer ist: Wo `player.name` nicht passt, zeichne `player.rival.name`, so weit gekürzt wie nötig, mit einem kleinen Zeichen eines Roboters am Ende, und nie eine halbe Klammer. Bei einem Menschen ist `player.rival` `null`.
- **Der Bot geht mit seinen Spielern mit.** `player.rival` sagt, wer der Bot ist, ob er sich anpasst und in welcher Laune, ob er gerade zugelegt oder nachgelassen hat und ob er einen Schritt näher an der Scheibe steht; `player.bot` ist die Stärke, die er gerade spielt. Ist er bei einem Partyspiel am Board, hat `game.aim` nur das Feld seines nächsten Darts, und bei Killer und Gotcha ist `rival.after` der Platz des Spielers, auf den er es abgesehen hat. Die Ereignisse `bot_pace` und `bot_closer` sagen, wann sich das ändert: kleine, für ein Zwinkern deiner Szene und nicht für einen eigenen Moment.
- **Ein Leg kann eine letzte Runde haben.** Killer, Round the World und Gotcha tragen dann `game.round` und `game.rounds`, gegen den Bot also immer: Sag es, sobald nur noch drei übrig sind, wie die Karte in einer großen Zeile. Nach einem Gleichstand ist `game.playoff` wahr: Das Spiel steht still, und die höchste Aufnahme gewinnt: `side.shot` hat die Punkte von jedem. Bei Round the World entscheiden nach der letzten Runde die Ziele in `side.done`, nicht die Punkte in `side.score`: Zeig sie groß in einem Leg mit `game.rounds`.
- **Eine Bestleistung des Boards gehört zu der Aufnahme oder dem Leg, das sie bringt.** `state.visit.events` hat neben der 180 ein `personal_best`: Sag beides in einer Zeile und antworte mit `best: true`. Ohne das zeigt die Karte hinter deinem Moment eine kleine Zeile. Sobald der nächste Spieler am Board ist, wird niemand mehr nach einer Bestleistung gefragt.
- **Die Filme eines Benutzers kommen zuerst.** Wer einen [Film für die 180](films.de.md) hat, sieht ihn mit jedem Skin.

## Musik

Zwischen zwei Darts wird es ohne Musik schnell still. `music` spielt den ganzen Abend, und was daran schwer ist, macht die Karte. Gib ihr deine Dateien und ihr Tempo:

```js
  from: import.meta.url,
  music: {
    pieces: [
      { bpm: 118, parts: { calm: "calm.mp3", grow: "grow.mp3", full: ["full.mp3", "full-2.mp3"], win: "win.mp3" }, hooks: ["melody.mp3"] },
    ],
  },
```

**Eine Datei genügt,** `parts: { full: "tune.mp3" }`: Die leiseren Stufen macht die Karte daraus, dumpfer und sanfter. Jeder weitere Teil macht es besser:

| Teil | Wann er spielt |
| --- | --- |
| `calm`, `grow`, `full` | Im ersten, zweiten und letzten Drittel eines Legs. Eine starke Aufnahme bringt eine Weile mehr von der Band, ein Überwerfen nimmt etwas weg, und nach einer 180 spielen eine halbe Minute lang alle |
| `dark` | Am Ende des Legs, das das Match beenden kann |
| `fill` | Einen Takt lang, bevor nach einer 180 alle spielen, etwa ein Trommelwirbel |
| `break` | Am Ende eines Legs, das kein Match entscheidet, oder wenn der Bot es gewinnt. Ohne ihn beginnt sofort das nächste Stück |
| `win` | Für den Sieger des Matches, bis zum Schluss |
| `hooks`, neben `parts` | Melodien ohne die Band, die ab und zu darüberliegen |

- **Was die Karte von selbst macht:** Jeder Wechsel wartet auf den nächsten Takt. Die Musik wird leise, bevor der Caller spricht, ob vom Bildschirm oder aus den Lautsprechern der Wohnung, und vor dem Dart, der das Match gewinnen kann, schlägt nur noch ein Herz. Ein Match hat vom ersten Moment an Musik, auch nach einer Revanche. Zwischen zwei Legs spielt sie leise weiter, bei der Statistik und bei der Spielauswahl wie aus dem Nebenzimmer, und nach drei Minuten ohne Dart blendet sie aus. Jedes Leg hat das nächste Stück.
- **`bpm`** muss genau stimmen, sonst kommen die Wechsel neben dem Schlag. Ein Takt hat vier Schläge; für einen Walzer sagst du `beats: 3`. Schneide jeden Teil auf 1, 2, 4, 8, 16 oder 32 ganze Takte. Was dahinter ausklingt, darf bis zu einem Takt lang in der Datei bleiben, und `bars: 8` sagt, wo es beginnt, wenn die Karte es nicht erkennt.
- **Wie laut:** Bring jede Datei auf etwa −18 LUFS. Unter einem Spiel spielt die Karte sie rund 9 dB leiser, und den Rest stellen die Benutzer selbst ein. Hör sie dir auch auf einem Tablet an: Dessen kleiner Lautsprecher spielt unter 300 Hz fast nichts, ein ruhiger Teil nur mit Bass ist dort also Stille.
- **Listen** halten es frisch: Von `["full.mp3", "full-2.mp3"]` spielt jedes Mal eine andere.
- **Die Band kann auf die Darts antworten,** mit `answers: { note: "note.mp3", tones: [[0, 3, 7], [-2, 2, 5]], roll: "roll.mp3" }` neben `parts`. Jeder Dart, der steckt, bekommt drei Töne aus seinem Takt, ein Überwerfen hält die Band zwei Sekunden lang an wie eine Schallplatte, und nach zwei Triples läuft der Trommelwirbel `roll` im Kreis, bis der dritte Dart da ist, wenn daraus noch 140 Punkte oder sieben Marks werden können. Trainingsspiele, Killer, Golf und Baseball zählen beides nicht und haben keinen Wirbel. `tones` sind Halbtöne ab dem Ton der Datei, für jeden Takt von `calm`, `grow` und `full` die, die zu ihm passen.
- **Wie viel von der Band spielt,** kannst du mit `level(state, ui)` neben `pieces` selbst sagen: Es gibt `"muffled"`, `"calm"`, `"grow"`, `"full"`, `"dark"` oder `"heart"` zurück, und nichts, wo es die Karte besser weiß. Was auch immer es zurückgibt: Vor dem Dart, der das Match gewinnen kann, bleibt der Herzschlag, und nach einer Minute ohne Dart ist die Musik `"muffled"`, also gedämpft, wie von nebenan.
- **In einer Szene oder einem Moment, der lebt,** verlangt `ui.music.cue("drop")` im nächsten Takt die ganze Band, `"break"` das Ende eines Legs und `"hush"` Stille bis zum nächsten Dart. Über dem Herzschlag bewirkt nur `"hush"` etwas. `ui.music.beat` sagt, wann der nächste Schlag kommt, `{ bpm, next, count }`, mit `next` in der Zeit von `ui.frame`: Lass deine Lampen damit blitzen. Solange keine Band spielt, ist es `null`.
- **Eigene Klänge daneben:** `ui.music.state` ist `"on"`, wo die Musik spielt oder es mit dem ersten Tippen tun wird: Lass eigene Musik und einen eigenen Herzschlag weg. Bei `"off"` will jemand keine: Spiel auch keine andere. Bei `"none"` kann dieser Bildschirm sie nicht haben: Leise eigene Musik darf zurückkommen. Nimm jedes andere Wort als `"off"`.
- **Nicht jeder hört sie.** Benutzer schalten sie für jeden Bildschirm aus oder leiser, ein ruhiger Abend hat keine, und ebenso wenig ein altes Tablet, ein Fernseher mit Cast, ein Browser, der Daten spart, oder jemand, der jeden Dart angesagt bekommt. Hatte dein Skin schon einen Schalter für seine Musik, nennt ihn `setting: "music"` neben `pieces`, und er schaltet sie weiter aus. Was wichtig ist, darf also nie nur in der Musik liegen.
- **Ein Fehler kostet nur die Musik.** Eine fehlende Datei, ein falsches `bpm` oder eine Funktion, die scheitert, hält nie das Spiel an: Die Konsole sagt, was nicht stimmt.
- **`ui.play` bleibt** für alles andere. In einem Skin mit `music` ist ein Ton mit `loop`, etwa das Publikum, keine Musik, außer er sagt `music: true`: Dann macht die Band ihm Platz.

[homedarts-groove.js](skins/homedarts-groove.js) ist ein Beispiel, das keine Dateien braucht: Eine Funktion macht jeden Teil.

## Seiten

`pages` sind eigene Seiten über der ganzen Anzeigetafel, etwa die Regeln, ein Rückblick auf den Abend oder ein Schnellstart für eine Party. Anders als eine Szene lassen sie sich antippen:

```js
const pages = {
  rules: {
    name: { en: "Rules", de: "Regeln" },
    mount(root, state, ui) {
      ui.render(root, ui.html`<h1>${state?.game.name ?? "HomeDarts"}</h1><button data-close>OK</button>`);
    },
  },
};
```

- **`name`** gibt der Seite eine Schaltfläche im [Menü](scoreboard.de.md#das-menü-oben) der Anzeigetafel, dort die erste, oder mit `menu: false` oben auf ihr. Ohne ihn öffnet sie nur `ui.open("rules")` in einer anderen Seite.
- **`intro: true`** öffnet die Seite mit jedem neuen Spiel. Sie geht mit dem ersten Dart, also muss sie niemand schließen, um zu spielen.
- **`outro: true`** öffnet die Seite, sobald ein Spiel vorbei ist, etwa für das nächste Spiel einer Party. Sie geht, wenn das beginnt. Ohne eigenen Hintergrund scheint das Ergebnis durch.
- **`newGame: true`** öffnet die Seite anstelle der Spielauswahl: nach einem Tipp auf *Neues Spiel*, hier oder auf der Karte *Live*, und von selbst einige Zeit nach einem Spiel. Hat sie sich von selbst geöffnet, geht sie mit dem nächsten Dart. Startet woanders ein Spiel, geht sie immer, auch wenn sie zu einer anderen deiner Seiten geführt hat. Nur die Spielauswahl von HomeDarts hat Turniere und beendet ein Spiel, also gib deiner Seite eine Schaltfläche mit `ui.newGame()`, die sie öffnet. Sie öffnet sich auch, wenn deine Seite scheitert.
- **`mount`** kann `{ update(state, ui), destroy() }` zurückgeben. `state` ist `null`, solange kein Spiel läuft. Es darf `async` sein, aber zeichne sofort etwas: Eine Seite, die nach drei Sekunden noch leer ist, gilt als gescheitert und geht.
- **Eine Schaltfläche mit `data-close`** schließt die Seite, wie `ui.close()` und Escape. Ein Touchscreen hat kein Escape, und niemand soll vor einer Seite festsitzen: Eine ohne sichtbares `data-close` bekommt nach drei Sekunden ein ✕ der Karte in einer freien Ecke, eine Einleitung nach zehn.
- **`ui.start({ game: "killer", players: ["Alex", "Sam"] })`** startet ein Spiel, nach einem Tippen oder nach einem Countdown, den alle sehen und anhalten können. `starts: [501, 301]` gibt bei X01 jedem Spieler einen eigenen Startwert, und die Regeln des Spiels, etwa `out: "double"`, sind die aus seinen `options`; was du weglässt, bleibt wie im letzten Spiel. `bot: 55` setzt den Bot mit diesem Average dazu, und `bot: "adaptive"` den, der sich den Spielern anpasst; er behält seinen Namen, wenn dieselben Spieler dasselbe Spiel noch einmal spielen. Ein laufendes Spiel beendet es nur mit `replace: true`; frag vorher. Lehnt das Board ab, sagt die Spielauswahl, warum. Sie öffnet sich auch, wenn es mehr Spieler sind, als das Spiel Plätze hat, und zeigt, wer aussetzen würde.
- **`ui.games()`** sind die Spiele, die das Board anbietet, ohne die, die der Nutzer weggelassen hat, jedes mit seinem `name`, seiner `group`, wie viele es spielen können, und seinen `options`: den Regeln, die zu ihm passen, als `{ key, name, value, usual, values }`, und zu jedem Wert in `about` ein halber Satz für jemanden, der Darts nicht kennt. `ui.start({ game, players, [key]: value })` spielt nach einer davon. **`ui.people()`** sind die Spieler mit ihren Averages, zuerst die, die zu Hause sind. **`await ui.nicknames(["Alex", ""])`** sind die [Spitznamen](tricks.de.md#spitznamen) der Spieler eines neuen Spiels, auch der eines Gasts ohne Namen, und mit `{ roll: 0 }` bekommt der erste einen anderen, einmal für jeden Klick in deiner Seite. **`ui.lastGame()`** ist das letzte Spiel mit seinen Spielern und Regeln, so, wie `ui.start()` es nimmt: `ui.start({ ...ui.lastGame(), game: "cricket" })` spielt ein anderes mit denselben Leuten.
- **`ui.arrange("shuffle", { players })`** lost die Reihenfolge aus. Zu viert, der Bot eingeschlossen, wechselt `"partners"`, wer mit wem spielt, sodass nach drei Spielen jeder einmal mit jedem gespielt hat, und wer am längsten darauf wartet, ein Spiel zu beginnen, ist dran; `"even"` macht die Teams so ausgeglichen wie möglich. Zurück kommen die `players` für `ui.start()`, mit `teams: true` für zwei Teams. Hat jemand eigene Startpunkte, gib ihm auch die `starts` und nimm beides von ihm, dann bleiben sie bei ihrem Spieler: `const { players, starts } = ui.arrange("shuffle", ui.lastGame())`. Außerdem sagen `pairs`, `averages` und `unknown`, wer mit wem spielt, wie ausgeglichen das ist und wer noch keinen Average hat.

## Einstellungen, Schriften und Dateien

- **`settings`** ist eine Liste dessen, was Nutzer wählen können: `select`, `switch`, `number`, `text` oder `color`. Der Editor der Karte zeigt sie, und auf der Anzeigetafel auch [Ton & Show](scoreboard.de.md#ton-und-show). `ui.settings` hat ihre Werte. Eine `id` hat bis zu 64 Kleinbuchstaben, Ziffern und `_`, und ein Text als Wert bis zu 200 Zeichen. Eine kaputte Einstellung fehlt dort, und die anderen bleiben.
- **`fonts`** lädt Schriften, die neben dem Skin liegen, jede erst, wenn eine Szene Text in ihr hat, wie bei *Kreide*. Eine Schrift hat eine Lizenz: Leg ihren Text daneben. `@font-face` in `styles` bewirkt nichts.
- **`pictures`** hat deine Bilder der Spiele für die Spielauswahl, unter den Namen der Spiele: `{ 501: "501.svg", killer: "killer.png" }`, mit `from: import.meta.url` neben `id`. Jedes ist ein Quadrat von 200 mal 200 Pixeln oder eine Zeichnung, ohne Worte, denn der Name steht daneben. Mach eines oder alle: Ein Spiel ohne eigenes behält das der Karte, das einen Hauch von deinem `accent` annimmt. Ein Bild [darf sich bewegen](#ein-bild-das-sich-bewegt).
- **`shape`** ist die Breite einer Szene geteilt durch ihre Höhe, wo die Karte keine eigene Höhe hat.
- **`rest`** ist der Platz, an dem der kleine Sticker eines [Kunststücks](tricks.de.md) über deiner Szene liegen darf, damit er keinen Punktestand verdeckt: `{ x: 0.62, y: 0.7, width: 0.36, height: 0.26 }` ist ein Platz in der unteren rechten Ecke, in Anteilen der Szene ab ihrer linken oberen Ecke. Als Funktion richtet er sich nach dem Spiel und nach `state.room`, etwa für einen Bildschirm, der hochkant steht. Ein Sticker ist ein Viertel breiter als hoch, und einen, der so hoch ist wie ein Viertel der kürzeren Seite, erkennt man von der Wurflinie aus. Ohne `rest` liegt er unten in der Mitte, was auch immer dort steht.
- **Ein großer Skin** meldet sich mit ein paar Zeilen an und nennt die Datei mit dem Rest: `from: import.meta.url, file: "arcade-parts.js"`. Die Karte lädt sie, sobald jemand den Skin gewählt hat. Diese Datei exportiert ihre Teile mit deren Namen, etwa `export const scenes = { … }`.
- **`ui.file("board.svg")`** ist die Adresse einer Datei neben dem Skin, immer die seiner Version. Wie jede andere Datei neben ihm braucht sie `from: import.meta.url` neben `id`. Für ein weiteres Modul nimm `import(ui.file("killer.js"))`: Die Datei eines einfachen `import` behalten Browser einen Monat, auch nach einem Update.
- **Alle Dateien liegen nebeneinander,** ohne Ordner: Der Marketplace bringt nur die Dateien direkt in `dist/`.
- **Du schreibst in vielen Modulen?** Füge sie mit einem Bundler wie esbuild oder Rollup zu der einen Datei zusammen, die `file` nennt. So bringt ein Update alle auf einmal.

### Ein Bild, das sich bewegt

Das Bild eines Spiels darf sich bewegen, in der Spielauswahl und auf deiner eigenen Wand aus Spielen:

```js
const pictures = {
  501: "501.svg",
  killer: { still: "killer.webp", moving: "killer.mp4" },
};
```

- **`still`** ist sofort da, und `moving` nimmt seinen Platz ein, sobald es geladen ist. Das stehende bleibt, wo jemand weniger Bewegung oder die leichten Effekte möchte, auf einem Gerät, das für einen großen Moment zu langsam war, und auf einem Handy, das Strom spart. Gib also beiden dieselbe Form, und mach das stehende so, dass es allein genügt. Kommt es nicht innerhalb von fünf Sekunden, zeigt sich so lange das der Karte.
- **`moving`** ist ein Film ohne Ton, der in einer Schleife läuft, als MP4 oder WebM, oder ein GIF, ein animiertes WebP oder AVIF. Ein Film hat oft ein Zehntel der Größe eines GIF. MP4 läuft überall, auch auf einem alten iPad. Ein paar Sekunden und 400 mal 400 Pixel genügen.
- **Halte die Dateien klein:** bis 100 KB für ein stehendes Bild, bis 1 MB für ein bewegtes und bis 10 MB für alle bewegten zusammen. *Prüfe meinen Skin* nennt die zu großen.
- **Höchstens dreimal in der Sekunde darf etwas blitzen,** in einem Bild wie in einem Moment: Schnelleres kann bei Menschen mit Epilepsie einen Anfall auslösen.
- **Sechs bewegen sich zugleich,** so viele, wie ein altes Tablet schafft. Das gewählte und das berührte Spiel kommen zuerst, die anderen wechseln sich ab, und was niemand sieht, steht still.
- **Eine Datei allein geht auch,** ein GIF, oder ein WebP, AVIF oder PNG, das sich bewegt: `killer: "killer.gif"`. Es zeigt sich, sobald es ganz geladen ist, wechselt sich mit den anderen ab, und wer weniger Bewegung möchte, sieht sein erstes Bild. Ein SVG, das sich bewegt, hält nichts an, außer du nennst es als beides: `killer: { still: "killer.svg", moving: "killer.svg" }`.
- **Auf einer eigenen Seite** gibt `ui.picture("killer")` das Bild mit all dem, oder das der Karte, wo du keines hast: `` ui.html`<button data-game="killer">${ui.picture("killer")} Killer</button>` ``. Es ist so breit wie sein Platz, und deine `styles` geben ihm eine Größe: `homedarts-picture { width: 160px; border-radius: 16px; }`.

[ffmpeg](https://ffmpeg.org) macht beide aus einem GIF:

```sh
ffmpeg -i killer.gif -an -vf "scale=400:400,format=yuv420p" -movflags +faststart killer.mp4
ffmpeg -i killer.gif -frames:v 1 -vf "scale=400:400" killer.webp
```

## Prüfen

**Prüfe meinen Skin** auf der [Spielwiese](https://dennis-otto.github.io/homedarts-for-autodarts/playground/index.html?lang=de) zeichnet jeden Zug aller Spiele, auf vier Bildschirmen, mit langen Namen, in jeder Sprache, mit jeder Einstellung und mit einem Spiel, das es noch nicht gibt. Was die Prüfung findet, sagt sie in Worten, mit einer Schaltfläche, die die Stelle zeigt: ein abgeschnittener Text, `undefined`, wo ein Name stehen soll, ein Name, der als HTML in die Seite gerät, eine Datei aus dem Internet, ein Bild eines Spiels, das nicht lädt oder viel zu groß ist, Musik mit krummen Takten oder viel zu laute, eine Seite, die auf einem Touchscreen niemand schließen kann, ein Timer, der weiterläuft, wenn die Anzeigetafel weg ist.

Dieselbe Prüfung läuft im Terminal, für dich und für deine KI. Sie braucht Node.js 22 und ein installiertes Chrome, Edge oder Chromium, und deine Dateien bleiben auf deinem Rechner:

```sh
curl -O https://dennis-otto.github.io/homedarts-for-autodarts/playground/check-skin.mjs
node check-skin.mjs dist
node check-skin.mjs dist --pictures pictures
```

- **`--pictures`** macht außerdem sieben Bilder, für deine Readme oder für eine KI, die sehen will, was sie gemacht hat. Ihre Namen bleiben: `501-tv.png`, `cricket-tv.png`, `killer-tv.png`, `count-up-eight-tv.png`, `501-phone.png`, `cricket-tablet.png` und `around-the-clock-column.png`.
- **`--json`** gibt das Gefundene einem Programm. Der Exit-Code ist 1, wenn etwas zu beheben ist.

**Dein Skin zeichnet 3D?** Ohne Grafikkarte, wie auf einem Runner von GitHub, ist `ui.effects` `"light"`, und die Prüfung sieht deinen Skin so, wie ein solches Gerät ihn zeigt. Das sagt sie am Ende. Die volle Show prüfst du auf einem Rechner, der eine hat.

**Andere Geräte haben andere Schriften.** Was unter Windows gerade noch passt, kann unter Linux oder auf einem Tablet abgeschnitten sein, weil die Buchstaben dort breiter sind. Lass ein Zehntel der Breite frei, oder bring [eine Schrift](#einstellungen-schriften-und-dateien) mit.

## Testen

[homedarts-fake-ui.mjs](skins/homedarts-fake-ui.mjs) steht für `ui`, damit eine Szene in Node zeichnet, ohne Browser:

```js
import assert from "node:assert/strict";
import test from "node:test";
import { fakeUi } from "./homedarts-fake-ui.mjs";
import { scenes } from "../dist/arcade-parts.js";

test("a name stays a name", () => {
  const sides = [{ key: "1", name: "<b>", up: true, score: 501 }];
  const { html } = scenes.game({ game: { kind: "x01", sides, note: "" } }, fakeUi());
  assert.match(html, /&lt;b&gt;/);
});
```

Der Stand aller Spiele, auch mit acht Spielern, steht in [homedarts-skins.txt](skins/homedarts-skins.txt). Was du nur für deine Tests exportierst, nenn etwa `_draw`: Mit `_` davor sagt die Karte nichts dazu.

## Veröffentlichen

**Die [Vorlage für Skins](https://github.com/Dennis-Otto/homedarts-skin-template) nimmt dir das alles ab,** im Browser und ohne Git: ein eigenes Repository mit der Prüfung, eine Readme mit Bildern und eine Schaltfläche, die veröffentlicht. Von Hand:

1. Lege ein Repository bei GitHub an, etwa `homedarts-arcade`, mit einer Readme, die ein Bild hat.
2. Leg die Dateien in einen Ordner `dist/`, die erste mit dem Namen des Repositorys: `dist/homedarts-arcade.js`. Dort sucht der Marketplace sie; ein anderer Name braucht `"filename"` in `hacs.json`. Benennst du das Repository später um, benenne die Datei mit um, sonst bekommt niemand mehr ein Update.
3. Füge `hacs.json` mit `{ "name": "Arcade for HomeDarts", "homeassistant": "2026.8.0" }` hinzu.
4. Wähle eine Lizenz, mit der andere ihn benutzen dürfen, etwa MIT, Apache-2.0, GPL-3.0 oder AGPL-3.0. Die Beispiele hier sind MIT-0: Nimm, was du magst, ohne ein Wort darüber. Nur die Schrift von *Kreide*, Kalam von der Indian Type Foundry, hat eine eigene Lizenz, die [SIL Open Font License](skins/kalam-OFL.txt): Gib sie mit der Schrift weiter.
5. Erstelle ein Release. Danach installieren andere den Skin [über seine Adresse](#skin-installieren).

**Zwei Schritte eines Workflows prüfen jede Änderung,** wie in der Vorlage. Was sie finden, steht in der Zusammenfassung des Laufs und in einem Pull Request an der Zeile:

```yaml
- run: curl -fsSO https://dennis-otto.github.io/homedarts-for-autodarts/playground/check-skin.mjs
- run: node check-skin.mjs . --pictures pictures
```

**Lass andere ihn ausprobieren, bevor sie ihn installieren,** mit einem Link zur Spielwiese und dem Namen deines Repositorys, etwa `https://dennis-otto.github.io/homedarts-for-autodarts/playground/index.html?repo=dein-name/homedarts-arcade`. Es ist der Code von jemand anderem, darum fragt die Seite, bevor er läuft, und hält ihn von allem anderen und vom Internet fern. Für dich ist es auch der kürzeste Weg: Was du dort änderst, bleibt in deinem Browser, *Code kopieren* und *Diese Datei auf GitHub öffnen* bringen es in dein Repository, und *Neu laden* zeigt, was dort jetzt steht.

Nimm nur Bilder, Schriften und Logos, die du weitergeben darfst.

## Worauf du dich verlassen kannst

- **Alles, was [homedarts-skin.d.ts](skins/homedarts-skin.d.ts) nennt, behält seinen Namen und seine Bedeutung,** solange `api` 1 ist. Neue Felder, Ereignisse und Spiele können jederzeit dazukommen. Gib für ein Spiel, das du nicht kennst, `null` zurück, oder zeichne es mit den drei Feldern.
- **Was nicht in dieser Datei steht, ist nicht versprochen,** auch wenn du es findest: Klassen, Elemente, Entitäten.
- **Eine neue `api` kommt nur mit einer Hauptversion von HomeDarts,** die die alte dann noch sechs Monate lang ausführt.
- `scenes`, `colors`, `rest`, `moment`, `prepare`, `sounds`, `music`, `pictures`, `pages` und der Abend (`evening`) eines Zustands sind neu und können sich noch ändern, bis die ersten Skins ein Release lang mit ihnen gelaufen sind.
- **Ein Fehler kostet niemanden das Spiel:** Die Karte zeigt an seiner Stelle das gewohnte Aussehen und sagt in der Konsole, was wo nicht stimmt.
