---
description: "Eigene Filme auf der Dart-Anzeigetafel: ein Clip für die 180, den Game Shot oder das Match, wie im Bowlingcenter. Ohne Code, nur Dateien mit einem Namen."
---

# Filme für die großen Momente

[← Dokumentation](README.de.md) · [English](films.md)

Im Bowlingcenter läuft auf dem Bildschirm über der Bahn bei jedem Strike ein Film. Die [Anzeigetafel](scoreboard.de.md) macht dasselbe beim Dart, mit deinen eigenen Filmen: ein Clip für die 180, für den Game Shot, für das Match oder für die Aufnahme mit 26 Punkten, die jeder kennt. Du brauchst dafür keinen Code und keine Einstellung. Ein Film ist eine Datei, deren Name seinen Moment sagt, etwa `180.mp4`.

<img src="images/de/film-180.png" alt="Eine 180 auf der Anzeigetafel eines Tablets: Statt der Punkte füllt ein Bild des Benutzers den Bildschirm, eine goldene 180 zwischen vier Feuerwerken" width="760">

Ohne Filme ändert sich nichts: Die Anzeigetafel feiert mit [Leuchten und Konfetti](scoreboard.de.md#während-des-spiels), wie jeder Moment, für den es keinen Film gibt.

**Auf dieser Seite:** [Den ersten Film hinzufügen](#den-ersten-film-hinzufügen) · [Welche Momente es gibt](#welche-momente-es-gibt) · [Mehrere Filme, und Filme für einen Spieler](#mehrere-filme-und-filme-für-einen-spieler) · [Welche Dateien gehen](#welche-dateien-gehen) · [Ton](#ton) · [Ein zweiter Bildschirm](#ein-zweiter-bildschirm) · [Herzschlag vor dem letzten Dart](#herzschlag-vor-dem-letzten-dart) · [Eine Wiederholung von der Kamera](#eine-wiederholung-von-der-kamera) · [Woher Filme kommen](#woher-filme-kommen) · [Der Ordner](#der-ordner) · [Einstellungen](#einstellungen) · [Wenn ein Film nicht läuft](#wenn-ein-film-nicht-läuft)

## Den ersten Film hinzufügen

Filme fügst du auf der Anzeigetafel selbst hinzu, vom Handy, vom Tablet oder vom Computer. Home Assistant erlaubt das nur einem Administrator, melde dich also als einer an; die Filme laufen danach für alle.

1. Öffne die Anzeigetafel und tippe auf **Neues Spiel**. Tippe oben rechts auf **Menü → Filme**, die Taste mit dem **Filmstreifen**. Sobald es einen Film gibt, bleibt sie immer im Menü.
2. Wähle unter *Film hinzufügen*, **wann** er läuft, etwa *180 Punkte*, und **für** wen: *alle* oder einen deiner Spieler.
3. Tippe auf **Film oder Bild auswählen** und nimm einen von deinem Handy oder Computer. Am besten passt ein Clip von drei bis zehn Sekunden.
4. Der Film erscheint in der Liste. **Tippe ihn an**, und er läuft so, wie er im Spiel laufen wird.

<img src="images/de/films-panel.png" alt="Die Liste der Filme auf der Anzeigetafel: zwei Filme für 180 Punkte, einer fürs Überwerfen und einer für ein Match, das Alex gewinnt, jeder mit einem Dreieck zum Ausprobieren und einem Papierkorb; darunter kommt ein neuer Film hinzu, mit seinem Moment, seinem Spieler und dem Knopf Film oder Bild auswählen" width="760">

Das ist alles: Die nächste 180 spielt ihn ab. Beim ersten Film entsteht auch der Ordner für die Filme, du musst ihn also nie suchen. Um einen Film zu löschen, tippst du auf den Papierkorb daneben und dann auf *Bestätigen?*.

Auch mit einem [Skin](skins.de.md) kommen deine Filme zuerst.

Ein Film steht dem Spiel nie im Weg. Er liegt über der Anzeigetafel, die darunter weiterzählt, und endet von selbst, spätestens nach 20 Sekunden. Der nächste Dart beendet ihn früher, ebenso ein Tipp darauf, die Taste Escape oder eine zurückgenommene Aufnahme.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/de/big-moment-dark.png">
  <img src="images/de/big-moment-light.png" alt="Was ein großer Moment zeigt: Ein Dart bringt einen großen Moment, etwa eine 180, einen Game Shot oder das Match. Gibt es in deinem Ordner einen Film dafür, der sich abspielen lässt, läuft er über den ganzen Bildschirm. Gibt es keinen, leuchtet die Anzeigetafel und Konfetti fliegt wie immer. In jedem Fall zählt die Anzeigetafel darunter weiter. Der nächste Dart, ein Tipp, die Taste Escape, eine zurückgenommene Aufnahme oder das Ende des Films beendet den Moment, spätestens nach zwanzig Sekunden, und die Anzeigetafel ist frei für das Spiel." width="560">
</picture>

## Welche Momente es gibt

Die Liste auf der Anzeigetafel bietet die üblichen Momente an. Jeder andere kommt aus dem Namen der Datei, wenn du sie selbst [in den Ordner legst](#der-ordner):

| Name der Datei | Wann sie läuft |
| --- | --- |
| `180` | Eine Aufnahme mit genau 180 Punkten; so geht auch jede andere Zahl, etwa `26` oder `0` |
| `100+`, `140+` | Eine Aufnahme mit so vielen Punkten oder mehr, wo kein genauerer Name passt: Gibt es beide, spielt eine 140 `140+` |
| `leg_won` | Ein Leg ist gewonnen |
| `checkout_170`, `checkout_100+` | Ein Leg ist mit genau diesem Finish gewonnen, oder mit einem ab 100 |
| `match_won` | Das Match ist gewonnen; sein letztes Leg spielt nur diesen Film |
| `bust` | Überworfen |
| `leg_tied`, `match_drawn` | Ein Leg, das noch einmal gespielt wird, und ein unentschiedenes Match |
| `bull_off_won` | Das Ausbullen ist entschieden |
| `personal_best` | Eine persönliche Bestleistung: mit der Aufnahme, die sie bringt, anstelle des Films für ihre Punkte, und mit einem Leg, das keinen eigenen Film hat |
| `killer_made`, `life_lost`, `player_out` | Killer: Jemand wird zum Killer, verliert ein Leben oder ist raus |
| `number_claimed`, `number_taken` | Killer: Ein Dart wählt eine Zahl oder trifft eine, die schon jemand hat |
| `number_closed`, `number_shown` | Cricket: Eine Zahl ist geschlossen oder zeigt sich bei Hidden Cricket |
| `score_halved`, `sent_back` | Halve-It und Bermuda halbieren die Punkte; Gotcha schickt jemanden auf 0 zurück |
| `target_done` | Round the World oder ein Trainingsspiel geht zum nächsten Ziel |
| `drill_finished`, `checkout_attempt` | Ein Trainingsspiel oder ein Versuch auf ein Finish ist vorbei |

Ein [Kunststück](tricks.de.md) hat auch einen eigenen Namen, etwa `breakfast` für 26 mit 20, 5 und 1 oder `three_doubles`, und `trick` ist ein Film für alle.

Groß oder klein geschrieben macht keinen Unterschied, und zwischen den Wörtern darf ein Unterstrich, ein Bindestrich oder ein Leerzeichen stehen: `Match Won.mp4` geht auch. Die Namen der Voice-Packs gehen ebenso, `busted`, `gameshot` und `matchshot`.

Kommen zwei Momente zugleich, läuft der größere: das Match vor dem Leg, das Leg vor der Aufnahme.

## Mehrere Filme, und Filme für einen Spieler

- **Mehr als ein Film für einen Moment:** Hänge `+2`, `+3` und so weiter an den Namen, etwa `180.mp4`, `180+2.mp4` und `180+3.mp4`. Jedes Mal läuft zufällig einer davon. Auf der Anzeigetafel bekommt ein zweiter Film für denselben Moment seine Nummer von selbst.
- **Ein Film für einen Spieler:** Hänge einen Bindestrich und den Namen an den Moment, etwa `match_won-alex.mp4`. Er läuft, wenn Alex gewinnt, und für alle anderen `match_won.mp4`. In einem Team reicht der Film von einem der beiden.

## Welche Dateien gehen

| Was | Welche |
| --- | --- |
| **Film** | `.mp4`, `.m4v`, `.mov`, `.webm`. **MP4 mit H.264 läuft auf jedem Bildschirm.** |
| **Bild** | `.gif`, `.webp`, `.avif`, `.png`, `.jpg`; es ist vier Sekunden zu sehen, eine Animation ebenso |
| **Länge** | So lang du willst, nach 20 Sekunden ist aber Schluss |
| **Größe** | Bis 20 MB von der Anzeigetafel aus, bis 200 MB im Ordner |
| **Form** | Jede; ein Film in einer anderen Form als der Bildschirm bekommt einen schwarzen Rand |

- **Vom iPhone:** Neue iPhones filmen in einem Format (HEVC), das viele Tablets und Fernseher nicht abspielen. Wähle vor dem Filmen **Einstellungen → Kamera → Formate → Maximale Kompatibilität**. Aus einem Clip, den es schon gibt, macht jede Video-App ein MP4 mit H.264, die in 1080p exportiert.
- **Durchsichtige Filme:** Hinter einem `.webm` mit VP9 und durchsichtigem Hintergrund ist die Anzeigetafel zu sehen, in Chrome, Edge, Firefox und auf Android.
- **Klein ist besser:** Der Bildschirm lädt bis zu 64 MB an Filmen im Voraus, die größten Momente zuerst, damit sie sofort starten. Ein größerer Film startet auch, aber aus dem Netzwerk. In 1080p haben zehn Sekunden 5 bis 10 MB.

**Mit mobilen Daten:** Android sagt der Seite, dass sie über mobile Daten kommt oder Daten sparen soll. Dann lädt kein Film, und die Anzeigetafel feiert mit Leuchten und Konfetti. Ein iPhone sagt davon nichts, Firefox auch nicht. Dort lädt eine Seite, die du von unterwegs öffnest, etwa über Home Assistant Cloud, deshalb keinen Film im Voraus: Jeder kommt erst mit seinem Moment, 5 bis 10 MB. Wähle in den [Einstellungen](#einstellungen) einer Karte für das Handy *Feiern mit: Leuchten und Konfetti*, dann lädt gar keiner. Auch ein Gerät, auf dem reduzierte Bewegung eingestellt ist, bekommt keine Filme.

## Ton

Browser spielen Ton erst nach einem Tipp ab. Ein Film startet darum stumm, bis jemand einmal auf den Knopf für den Ton getippt hat:

- **Ohne den Caller:** **Menü → Ton** schaltet den Ton der Filme ein und aus.
- **Mit dem Caller:** **Menü → Caller** ist die Taste für beides. Während der Caller spricht, wird der Film leiser.

Zwei Anzeigetafeln desselben Boards auf einer Seite spielen den Ton einmal.

## Ein zweiter Bildschirm

Ein Fernseher neben dem Tablet kann die Bühne sein, während das Tablet die Punkte zeigt. Das [automatische Dashboard](cards.de.md#automatisches-dashboard) hat dafür eine Ansicht, die bei seinen Tabs nicht steht: die Adresse des Dashboards mit `/show` am Ende, etwa `http://homeassistant.local:8123/dashboard-homedarts/show`; bei mehreren Boards `/show-1`, `/show-2` und so weiter.

Sie zeigt nichts als die großen Momente mit ihren Filmen, und wo es für einen Moment keinen Film gibt, sein Konfetti mit großen Worten: *180 · Alex*. Auf einem eigenen Dashboard macht die Option `show_only: true` der Anzeigetafel dasselbe. Für ein ruhiges Tablet daneben wählst du in den [Einstellungen](#einstellungen) *Feiern mit: Nichts*; der Fernseher feiert weiter.

Ein Fernseher mit Chromecast zeigt die Filme über [Home Assistant Cast](scoreboard.de.md#auf-dem-fernseher-mit-home-assistant-cast) ohne ihren Ton, weil dort niemand tippen kann. Mit einem [Lautsprecher deines Zuhauses](speakers.de.md) und eingeschaltetem Caller kommt der Ton aus dem Lautsprecher.

## Herzschlag vor dem letzten Dart

Ist *Herzschlag vor einem Dart, der gewinnen kann* eingeschaltet, schlägt der Rand der Anzeigetafel wie ein Herz, solange der nächste Dart das Leg, den Satz oder das Match gewinnen kann, beim Match am stärksten. Mit eingeschaltetem Ton ist er auch zu hören: weich und tief am Fernseher und am Computer, heller auf dem Handy und dem Tablet, deren kleine Lautsprecher nichts so Tiefes wie ein Herz spielen. Aus einem [Lautsprecher deines Zuhauses](speakers.de.md#was-von-dort-kommt) schlägt er dreimal hinter dem, was jemand braucht. Er ist aus, bis du ihn einschaltest.

## Eine Wiederholung von der Kamera

Eine Kamera, die das Board filmt, kann die 180 noch einmal zeigen. Der Blueprint [Highlight photo](automations.de.md#highlight-photo) nimmt davon einen [Clip](automations.de.md#highlight-clips) auf, und mit *Highlight-Clips als Wiederholung* spielt die Anzeigetafel ihn ab, sobald er aufgenommen ist, mit dem Wort *Wiederholung*, dem Spieler und den Punkten in der Ecke:

1. Importiere den Blueprint **Highlight photo** und wähle in seinem Abschnitt *Clip* eine **Clip camera**. Es muss eine Kamera mit Videostream sein; die Board-Kameras von Autodarts haben keinen.
2. Schalte in den [Einstellungen](#einstellungen) der Anzeigetafel **Highlight-Clips als Wiederholung** ein. Bis dahin ist sie aus.

Der Clip ist einige Sekunden nach den Darts da, weil die Kamera auch aufnimmt, was darauf folgt. Eine Aufnahme stört er nie: Solange jemand Darts im Board hat, wartet er auf das Ziehen, höchstens eine Minute lang, und der nächste Dart beendet ihn. Ein kürzerer Clip kommt früher: *Seconds after* im Blueprint sagt, wie lange die Kamera weiterläuft.

## Woher Filme kommen

Die eigenen sind die besten: Alex' Siegestanz, mit dem Handy gefilmt, schlägt jeden fertigen Clip. Für alles andere gibt es auf diesen Seiten Filme, die du zu Hause kostenlos nutzen darfst:

| Seite | Was es dort gibt | Was die Lizenz verlangt |
| --- | --- | --- |
| [Pexels](https://www.pexels.com/de-de/videos/) | Kurze Filme: Feuerwerk, Konfetti, Publikum, Tiere | Nichts; kein Name nötig ([Lizenz](https://www.pexels.com/de-de/lizenz/)) |
| [Pixabay](https://pixabay.com/de/videos/) | Filme, Animationen und GIFs, auch auf schwarzem Grund | Nichts; kein Name nötig ([Lizenz](https://pixabay.com/de/service/license-summary/)) |
| [Wikimedia Commons](https://commons.wikimedia.org/wiki/Category:Videos?uselang=de) | Filme aller Art, meist als WebM | Das steht auf der Seite jedes Films |
| [NASA](https://images.nasa.gov/) | Raketenstarts | Meist frei von Urheberrecht; die NASA wird als Quelle genannt ([Richtlinien](https://www.nasa.gov/nasa-brand-center/images-and-media/), englisch) |

Eine Szene aus einem Film, einer Serie oder einer Sportübertragung gehört jemandem. Was du damit zu Hause darfst, hängt vom Recht deines Landes ab; zeig sie nicht in einem Stream oder einem Video, das du veröffentlichst.

## Der Ordner

Die Filme liegen im Ordner `homedarts/films` der Medien von Home Assistant, unter Home Assistant OS `/media/homedarts/films`. Dorthin kannst du viele auf einmal kopieren:

- **Mit dem Medienbrowser:** Öffne **Medien** in der Seitenleiste von Home Assistant, dann *My media*, `homedarts` und `films`. **Verwalten** fügt dort Dateien hinzu und löscht sie.
- **Vom Computer aus:** Mit der App *Samba share* erscheint der Ordner `media` von Home Assistant in deinem Netzwerk.

Die Anzeigetafel bemerkt neue Dateien mit dem nächsten Match, oder sofort, wenn du die Seite neu lädst. Sie liest die ersten 200 Dateien.

Einen Film kann jeder sehen, der sich an deinem Home Assistant anmelden kann, wie jede Datei dort. Nichts davon verlässt dein Zuhause, und die Integration lädt von sich aus keinen Film aus dem Internet.

## Einstellungen

Im Editor der Anzeigetafel stehen sie im Abschnitt *Große Momente*, für das automatische Dashboard in seinem Menü (⋮) → **Dashboard bearbeiten** → *Ansicht Anzeigetafel*.

| Einstellung | Option | Standard |
| --- | --- | --- |
| *Feiern mit*: Filmen, Leuchten und Konfetti; nur Leuchten und Konfetti; nichts | `moments`: `full`, `light`, `off` | `full` |
| *Welche Momente*: dieselbe Wahl für jede Art von ihnen, siehe unten | `moment_rules`: `big`, `small`, `fails` | wie oben |
| *Partyspaß* und ob er necken darf, siehe [Partyspaß](tricks.de.md) | `tricks`: `party`, `normal`, `rare`, `off`; `teasing` | `normal`, `true` |
| *Partymeter*, siehe [Das Partymeter](tricks.de.md#das-partymeter) | `party_meter` | `true` |
| *Filme auf dem ganzen Bildschirm* statt nur über der Karte | `moments_screen` | `true` |
| *Filme mit ihrem Ton* | `moments_sound` | `true` |
| *Herzschlag vor einem Dart, der gewinnen kann* | `tension` | `false` |
| *Highlight-Clips als Wiederholung*, siehe [oben](#eine-wiederholung-von-der-kamera) | `replay` | `false` |
| *Zweiter Bildschirm: nur die großen Momente* | `show_only` | `false` |

*Welche Momente* nimmt einer Art etwas weg, etwa *Was schiefgeht: Nichts* für jemanden, der kein Überworfen auf dem Fernseher sehen mag. Mehr, als *Feiern mit* erlaubt, wird es nie.

| Art | Was dazugehört | Option |
| --- | --- | --- |
| *Große Momente* | Ein Leg, das Match, eine Aufnahme ab 100, bei Cricket eine ab fünf Marks, das Ende eines Trainingsspiels, eine persönliche Bestleistung, ein Spieler, der raus ist | `big` |
| *Kleine Überraschungen* | Alles andere, etwa eine geschlossene Zahl, eine Aufnahme mit 41, für die du einen Film hast, oder ein [Kunststück](tricks.de.md), das jubelt oder scherzt | `small` |
| *Was schiefgeht* | Überworfen, halbierte Punkte, ein Spieler, der zurückmuss, ein [Kunststück](tricks.de.md#necken), das neckt | `fails` |

```yaml
type: custom:homedarts-scoreboard-card
moments: full
moment_rules:
  small: light
  fails: "off"
```

Solange du Darts [von Hand eingibst](scoreboard.de.md#darts-korrigieren-und-eingeben), liegt ein Film nur über den Punkten, und das Tastenfeld bleibt frei. Im [Stream-Overlay](scoreboard.de.md#stream-overlay) läuft kein Film, außer es nimmt das ganze Bild ein.

## Wenn ein Film nicht läuft

Tippe auf der Anzeigetafel auf **Menü → Filme**: Ein Film, der nicht laufen kann, sagt das in der Liste, und beide Tasten haben einen orangen Punkt, wenn mit einer Datei etwas nicht stimmt.

| Was dort steht | Was hilft |
| --- | --- |
| *Kein Moment heißt so.* | Der Name der Datei ist keiner der [Momente](#welche-momente-es-gibt). Benenne sie um, etwa in `180.mp4` |
| *Dieser Bildschirm kann ihn nicht abspielen.* | Der Film hat ein Format, das dieser Browser nicht kennt, oft HEVC vom iPhone. Exportiere ihn als MP4 mit H.264 |
| *Diese Art von Datei läuft nicht.* | Kein Browser zeigt sie, etwa ein Foto als HEIC oder einen Film als MKV. Exportiere sie als JPG oder MP4 |
| *Er ist nicht rechtzeitig gestartet.* | Der Film wartet 2,5 Sekunden auf das Netzwerk, dann ist sein Moment vorbei. Tippe ihn noch einmal an. Ein kleinerer Film, in 720p, startet früher |
| *Zu groß für einen Film* | Er ist größer als 200 MB. Kürze ihn |
| *Der Film ist zu groß, um ihn von hier zu senden* | Home Assistant nimmt dort Dateien bis 20 MB an. Kürze ihn, oder kopiere ihn in [den Ordner](#der-ordner) |

- **Im Menü steht kein *Filme*:** Ohne einen Film sieht es nur ein Administrator, bei der Spielauswahl. Mit *Feiern mit: Leuchten und Konfetti* oder *Nichts* gibt es keine Filme.
- **Er läuft ohne Ton:** Tippe einmal auf **Menü → Ton** oder **Menü → Caller**; nach jedem Laden der Seite will der Browser einen neuen Tipp.
- **Er läuft nur auf der Karte statt auf dem ganzen Bildschirm:** Der Browser ist älter als Safari 17, Chrome 114 oder Firefox 125.
- **Er ruckelt:** Das Gerät ist zu langsam für den Film. Exportiere ihn in 720p.
