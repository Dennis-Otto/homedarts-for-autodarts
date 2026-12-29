---
description: "Eine Anzeigetafel auf Tablet oder Fernseher neben dem Board: der Rest vom Abwurf lesbar, Checkout-Wege, ein Caller, Turniere und eine Bestenliste."
---

# Anzeigetafel am Board

[← Dokumentation](README.de.md) · [English](scoreboard.md)

Ein Tablet oder Fernseher neben dem Board macht deinen Dartraum zur Bühne: der Rest groß genug, um ihn vom Abwurf zu lesen, der Checkout-Weg des Spielers am Board, das nächste Spiel oder ein ganzes Turnier direkt dort gewählt, ein Caller und zwischen den Spielen eine Bestenliste. Alles läuft in Home Assistant; der Bildschirm braucht nur einen Browser.

<img src="images/de/scoreboard.webp" alt="Animation: die Anzeigetafel in einem 501-Match; nach jeder Aufnahme wechselt der Wurf zwischen Alex und Sam, und Alex checkt 141 mit T20 T19 D12 zum Sieg" width="760">

**Auf dieser Seite:** [Was du brauchst](#was-du-brauchst) · [Den Bildschirm einrichten](#den-bildschirm-einrichten) · [Das Menü oben](#das-menü-oben) · [Vollbild](#vollbild) · [Auf dem Fernseher mit Home Assistant Cast](#auf-dem-fernseher-mit-home-assistant-cast) · [Quer, hochkant und Fernseher](#quer-hochkant-und-fernseher) · [Das nächste Spiel wählen](#das-nächste-spiel-wählen) · [Während des Spiels](#während-des-spiels) · [Darts korrigieren und eingeben](#darts-korrigieren-und-eingeben) · [Turniere](#turniere) · [Ton und Show](#ton-und-show) · [Der Caller](#der-caller) · [Zwischen den Spielen: Ruhemodus](#zwischen-den-spielen-ruhemodus) · [Nach einem Update](#nach-einem-update) · [Stream-Overlay](#stream-overlay) · [Tipps](#tipps) · [Wenn etwas nicht passt](#wenn-etwas-nicht-passt)

## Was du brauchst

- **Einen Bildschirm mit Browser:** ein Tablet an der Wand, einen Fernseher mit Browser oder einem kleinen PC, ein altes Handy. Jeder davon funktioniert, dessen Browser dein Home Assistant öffnet und [neu genug](#browser) ist, und ein Fernseher mit Chromecast [über Home Assistant Cast](#auf-dem-fernseher-mit-home-assistant-cast).
- **Einen Home-Assistant-Benutzer für den Bildschirm.** Ein eigener Benutzer ohne Administratorrechte verhindert, dass am Bildschirm deine Einstellungen geändert werden. Der Bildschirm zeigt das Dashboard in der Sprache dieses Benutzers: Deutsch, Englisch, Niederländisch, Französisch oder Spanisch, andere [Sprachen](README.de.md#sprachen) auf Englisch.
- **Die Karten der Integration,** die sich von selbst laden. Auf dem Bildschirm musst du nichts installieren.

### Browser

Die Karten sind für **Safari 16.4** und neuer gemacht (iPhone und iPad ab iOS und iPadOS 16.4), für **Chrome, Edge und das Android System WebView 111** und neuer und für **Firefox 121** und neuer. Ein Browser, der sich selbst aktualisiert, gehört immer dazu, und ebenso ein Kiosk-Browser wie Fully Kiosk Browser, solange das Android System WebView, mit dem er die Seite zeigt, seine Updates aus dem Play Store bekommt.

Ein älterer Browser, etwa der eines iPads, das bei iPadOS 15 endet (iPad Air 2, iPad mini 4), eines Android-Tablets, dessen WebView keine Updates mehr bekommt, oder eines älteren Chromecast, dessen Browser mit seiner Firmware kommt, zeigt die Karten noch, in schlichten Farben ohne ihre Tönungen; wo eine Tönung zeigt, wer am Board ist, etwa eine Spalte beim Cricket, steht der Name dort in der Akzentfarbe, mit einem Balken. Einem solchen Browser fehlen die Container-Abfragen, mit denen sich die Karten dem Bildschirm anpassen, deshalb tun die Karten dort dasselbe mit ein paar eigenen Zeilen: Die Punkte füllen ein altes Tablet oder den Fernseher eines älteren Chromecast so, wie sie einen neueren Bildschirm füllen. Bevor du ein altes Tablet an die Wand hängst, öffne die Anzeigetafel einmal darauf; unter Android zeigt *Einstellungen → Apps → Android System WebView* die Version des WebView.

## Den Bildschirm einrichten

1. **Dashboard anlegen.** Öffne **Einstellungen → Dashboards → Dashboard hinzufügen → HomeDarts**. Das [automatische Dashboard](cards.de.md#automatisches-dashboard) hat eine Ansicht *Anzeigetafel*, die die [Anzeigetafel-Karte](cards.de.md#anzeigetafel) über den ganzen Bildschirm zeigt.
2. **Ansicht auf dem Bildschirm öffnen.** Melde dich als Benutzer des Bildschirms an und öffne die Ansicht *Anzeigetafel* des Dashboards. Ihre Adresse endet auf `/scoreboard`, bei mehreren Boards auf `/scoreboard-1`, `/scoreboard-2` und so weiter; lege ein Lesezeichen an oder setze sie auf den Startbildschirm des Tablets.
3. **Vollbild.** Tippe oben rechts auf der Anzeigetafel auf **Menü**, dann auf **Vollbild**: Die Leisten des Browsers, die Kopfzeile von Home Assistant und seine Seitenleiste verschwinden, und der Bildschirm bleibt an, solange die Anzeigetafel ihn füllt. Dieselbe Taste, Escape oder zweimal Tippen beendet das Vollbild wieder. [Vollbild](#vollbild) sagt, welche Browser den Bildschirm anlassen und was in den anderen hilft.
4. **Einschalten, was dir gefällt.** Wähle oben rechts im Dashboard den Stift, auf einem Handy das Menü (⋮) → **Dashboard bearbeiten**. Der [Caller](#der-caller) wartet von Anfang an im Menü. Im Abschnitt *Ansicht Anzeigetafel* schaltest du das [Tastenfeld](#darts-korrigieren-und-eingeben) ein und wählst die Spiele der [Spielauswahl](#das-nächste-spiel-wählen) und die Seiten des [Ruhemodus](#zwischen-den-spielen-ruhemodus); das Dashboard bleibt automatisch und bekommt die Ansichten späterer Versionen. Für jede andere Option baust du eine eigene Ansicht: eine Ansicht im Panel-Modus mit der Anzeigetafel und `full_height: true`, oder du wählst im Menü dieses Editors **Kontrolle übernehmen**, das aus dem Dashboard eines macht, das du selbst bearbeitest:

```yaml
type: custom:homedarts-scoreboard-card
full_height: true
caller: true
lobby_games: ["301", "501", cricket, killer, around_the_clock]
idle_after: 300
idle_panels: [leaderboard, today, last_match, clock]
```

Die [Anleitung zu den Karten](cards.de.md#anzeigetafel) nennt jede Option.

## Das Menü oben

Was ihr nur ab und zu braucht, wartet hinter einer Taste, **Menü** oben rechts auf der Anzeigetafel, damit die Punkte den Platz haben und es oben ruhig bleibt: der [Caller](#der-caller), [Ton & Show](#ton-und-show), [Vollbild](#vollbild), die [Filme](films.de.md) und die [Seiten eines Skins](skins.de.md#seiten). Darunter steht, was ihr mit dem laufenden Spiel tun könnt, und wie es gespielt wird, mit einem Link zu allen Regeln.

<img src="images/de/scoreboard-menu.png" alt="Das offene Menü der Anzeigetafel auf einem Tablet im Querformat, über einem Spiel 501 zwischen Alex und Sam: Caller, Ton & Show und das gedrückte Vollbild, darunter die Gruppe Spiel mit Spieler rausnehmen und Spiel beenden, und wie das Spiel gespielt wird. Die Taste des Menüs hat einen kleinen durchgestrichenen Lautsprecher, denn der Caller ist aus; Neues Spiel bleibt daneben" width="760">

**Das laufende Spiel** hat dort eine eigene Gruppe, für alle, die an dieser Anzeigetafel ein Spiel starten können. Jedes der drei braucht einen zweiten Tipp:

- **Spieler rausnehmen**, wenn jemand nicht mehr mitspielt: Tippe darauf und dann zweimal auf den Spieler. Die anderen spielen weiter, im Match wie im Turnier; [was dann zählt](games.de.md#ein-spieler-geht). Zu zweit oder in einem Teammatch kann niemand aussteigen: Dann steht es da, und *Spiel beenden* ist der Weg.
- **Letzte Aufnahme zurück** tut dasselbe wie ein Tipp auf *Zuletzt* neben den Darts und ist nur da, solange sich die Aufnahme [zurücknehmen lässt](games.de.md#korrekturen-und-von-hand-eingegebene-darts).
- **Spiel beenden** oder **Turnier beenden**. Beendete Legs zählen, ein angefangenes Leg oder Match nicht, und ein Turnier endet ohne Sieger; [was bleibt](games.de.md#ein-spiel-beenden).

Und zum Menü selbst:

- **Wie bisher einen Tipp entfernt:** **Neues Spiel**, der Schalter des Tastenfelds und das 👎 für einen Spruch des Callers bleiben oben.
- **Der Caller auf einen Blick:** Ein kleiner Lautsprecher auf der Taste sagt, ob er an ist; ist er aus, ist der Lautsprecher durchgestrichen. Ohne den Caller steht er für den Ton der Filme. Ein oranger Punkt auf der Taste, und im Menü dort, worum es geht, sagt, dass mit einem Film etwas nicht stimmt oder dieses Gerät keine Stimme hat.
- **Es geht aus dem Weg:** Ein Tipp neben das offene Menü schließt es nur und drückt nichts, was darunter liegt. Auch Escape schließt es, und mit einer Tastatur oder der Fernbedienung eines Fernsehers öffnet es Enter. Wer es offen lässt, sieht mit dem nächsten Dart wieder die Punkte, eine halbe Minute nach dem letzten Tipp darin.
- **Beim ersten Mal** sagt oben eine Zeile einmal auf jedem Bildschirm, was dort wartet, vor einem Spiel und nie über einem.
- **Deine Wahl:** `menu: false`, oder *Eine Menü-Taste* im Editor der Karte und im Abschnitt *Ansicht Anzeigetafel* des [automatischen Dashboards](cards.de.md#automatisches-dashboard) ausgeschaltet, bringt jede Taste wieder nach oben. Auf einem Fernseher [über Home Assistant Cast](#auf-dem-fernseher-mit-home-assistant-cast), wo niemand tippt, gibt es kein Menü.

## Vollbild

**Menü → Vollbild** oben rechts auf der Anzeigetafel zeigt die Anzeigetafel allein auf dem Bildschirm, von Rand zu Rand: ohne die Leisten des Browsers, ohne Kopfzeile und Seitenleiste von Home Assistant. Die Spielstände nehmen die ganze Höhe ein, wie mit `full_height`, und die Taste bleibt gedrückt. Die Taste, Escape oder zweimal Tippen auf die Anzeigetafel beendet das Vollbild; ein Tipp auf eine ihrer Tasten, etwa die des Tastenfelds, zählt nie als halber Doppeltipp.

<img src="images/de/scoreboard-fullscreen.png" alt="Die Anzeigetafel im Vollbild auf einem Tablet im Querformat, ohne Kopfzeile und Seitenleiste von Home Assistant: 501, Alex am Board mit 301 Rest nach einer T20, Sam mit 417, und oben rechts Neues Spiel und die Taste des Menüs, mit einem durchgestrichenen Lautsprecher für den Caller, der aus ist" width="760">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/de/fullscreen-dark.png">
  <img src="images/de/fullscreen-light.png" alt="Wie die Anzeigetafel im Vollbild den Bildschirm eingeschaltet lässt: Ein Tipp auf die Vollbild-Taste zeigt die Anzeigetafel allein auf dem Bildschirm, ohne die Leisten des Browsers und ohne Kopfzeile und Seitenleiste von Home Assistant. Wo der Browser einer Seite erlaubt, den Bildschirm eingeschaltet zu lassen, bleibt er an: Chrome, Edge und Firefox erlauben es unter jeder Adresse, Safari nur unter einer https://-Adresse. Zeigt das Tablet eine andere App, lässt die Anzeigetafel los, und sie hält den Bildschirm wieder an, sobald die Seite wieder zu sehen ist. Wo der Browser es nicht kann, sagt ein Hinweis einmal, die automatische Bildschirmabschaltung des Tablets auszuschalten. Die Taste, Escape oder zweimal Tippen beendet das Vollbild, und der Bildschirm darf wieder ausgehen." width="560">
</picture>

- **Der Bildschirm bleibt an,** solange die Anzeigetafel ihn füllt. Danach, und solange das Tablet eine andere App zeigt, darf er wieder ausgehen. Die Karte hat dafür zwei Wege. Unter einer Adresse, die mit `https://` beginnt, bittet sie den Browser, den Bildschirm anzulassen (Screen Wake Lock). Unter einer Adresse, die mit `http://` beginnt, erlauben Browser das keiner Seite. Dort spielt die Karte ein eigenes Video ab, das den Bildschirm genauso anlässt: ein einziges dunkles Bild, zwei Pixel breit und durchsichtig. Es hat keinen Ton, also bleiben Caller und Musik, wie sie sind, und es kommt von keinem anderen Server.

    | Browser | Unter `https://` | Unter `http://` |
    | --- | --- | --- |
    | Chrome, Edge und andere auf Basis von Chromium, etwa Samsung Internet; die Companion-App auf Android | ja | ja |
    | Firefox | ja | ja |
    | Safari; jeder Browser und die Companion-App auf iPhone und iPad | ja | nein |

    Ausprobiert haben wir das Video unter Linux, mit Chrome 161 und Firefox 162. Für Android kennen wir es nur aus dem Quelltext von Chromium. Wird dein Bildschirm trotzdem dunkel, hilft der nächste Punkt, und [sag uns Bescheid](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues).

- **Wo der Browser es nicht kann,** sagt die Anzeigetafel das einmal, mit einem Link auf diesen Abschnitt. Schalte die automatische Bildschirmabschaltung in den Einstellungen des Tablets aus, zumindest am Ladegerät, oder öffne die Ansicht in einem Kiosk-Browser, der den Bildschirm anlässt. Die Android-Companion-App kann den Bildschirm auch selbst anlassen, mit einer Einstellung unter *Companion-App* in ihren Einstellungen. Bei Safari zählt nur ein Video mit Ton, und das würde auf dem iPad die Musik einer anderen App anhalten. Deshalb hat die Karte dafür keines.
- **Ein eigener Kiosk,** etwa ein kleiner Linux-Rechner hinter dem Fernseher, braucht den Tipp auf **Menü → Vollbild** auch, einmal nach jedem Start: Das Vollbild, in dem der Browser von selbst startet, zählt nicht. Damit der Bildschirm ohne Tipp an bleibt und egal, was er zeigt, schaltest du Bildschirmschoner und Energiesparen in dem Skript aus, das den Browser startet. Unter X11 sind das zwei Befehle, die bis zum nächsten Start gelten:

    ```sh
    xset s off
    xset -dpms
    ```

    Unter Wayland machen das die Einstellungen des Desktops.

- **Wo die Taste erscheint:** in jedem Browser, der eine Seite ins Vollbild lässt, etwa Chrome, Edge, Firefox und Samsung Internet auf einem Tablet, einem Computer oder einem Handy, und Safari auf einem iPad. Wo der Browser einer Seite kein Vollbild gibt, wie auf dem iPhone und in einer Seite, die ein iPad vom Home-Bildschirm öffnet, füllt dieselbe Taste stattdessen die Seite: Kopfzeile und Seitenleiste von Home Assistant verschwinden, und die Leisten des Browsers bleiben, wo er welche hat. Das geht ab Safari 17. Der Fernseher mit [Home Assistant Cast](#auf-dem-fernseher-mit-home-assistant-cast) und das [Stream-Overlay](#stream-overlay) haben auch keine, sie füllen ihren Bildschirm ohnehin.
- **Auf einem iPad** eignet sich für ein Spiel der Home-Bildschirm oder die Companion-App am besten, siehe [die Wege, auf einem iPad zu spielen](#die-wege-auf-einem-ipad-zu-spielen).
- **Deine Wahl:** `fullscreen_button: false` blendet die Taste aus, und `keep_awake: false` überlässt den Bildschirm den Einstellungen des Tablets. Beides steht im Karteneditor und im Abschnitt *Ansicht Anzeigetafel* des [automatischen Dashboards](cards.de.md#automatisches-dashboard).

### Die Wege, auf einem iPad zu spielen

Am Board willst du die Anzeigetafel allein auf dem Bildschirm, und dort soll sie einen ganzen Abend lang bleiben, während du tippst und scrollst. Das iPad kann Home Assistant auf mehrere Arten öffnen, und darin unterscheiden sie sich:

| Weg | Was du bekommst |
| --- | --- |
| **Die Companion-App oder ein Symbol auf dem Home-Bildschirm, mit der Vollbild-Taste** | Die Anzeigetafel allein auf dem Bildschirm. Scrollen, schnelles Tippen auf das Tastenfeld und Drehen des iPads lassen sie dort. Der beste Weg zu spielen. |
| **Dasselbe ohne die Taste** | Keine Leisten eines Browsers, aber Kopfzeile und Seitenleiste von Home Assistant nehmen Platz weg. |
| **Safari mit der Vollbild-Taste** | Die Anzeigetafel allein auf dem Bildschirm, mit dem ✕ von Safari in der Ecke oben links. Schnelles Wischen nach unten beendet das Vollbild, was auf der langen Seite für ein neues Spiel leicht passiert, und schnelles Tippen auf das Tastenfeld kann Safaris Warnung vor dem Tippen im Vollbild auslösen. Beides kann eine Seite nicht verhindern. |
| **Chrome mit der Vollbild-Taste** | Dasselbe ✕ und dieselbe Warnung, denn Chrome läuft auf einem iPad mit der Technik von Safari. |
| **Safari oder Chrome in einem Tab** | Die Leisten des Browsers sowie Kopfzeile und Seitenleiste von Home Assistant nehmen Platz weg. |

Für ein Symbol auf dem Home-Bildschirm öffnest du Home Assistant in Safari und tippst auf **Teilen** und dann auf **Zum Home-Bildschirm**. Von selbst bleibt der Bildschirm nur unter einer Adresse an, die mit `https://` beginnt; stelle sonst in den Einstellungen des iPads die **Automatische Sperre** auf **Nie**, solange du spielst.

## Auf dem Fernseher mit Home Assistant Cast

Ein Fernseher mit Chromecast oder ein Google Nest Hub zeigt die Anzeigetafel ohne eigenen Browser: [Home Assistant Cast](https://www.home-assistant.io/integrations/cast/#home-assistant-cast) bringt ein Dashboard darauf, und die Karten laden dort von selbst.

1. **Home Assistant über HTTPS erreichen.** Cast braucht eine Adresse von Home Assistant, die mit `https://` beginnt, etwa die von Home Assistant Cloud.
2. **Die Ansicht streamen.** Öffne [cast.home-assistant.io](https://cast.home-assistant.io) in Chrome auf einem Computer oder einem Android-Handy im Netzwerk des Fernsehers, verbinde dein Home Assistant, wähle den Fernseher, dann das HomeDarts-Dashboard und seine Ansicht *Anzeigetafel*. Oder lass eine Automation streamen, etwa wenn ein Spiel beginnt, mit der Aktion der Integration [Google Cast](https://www.home-assistant.io/integrations/cast/):

    ```yaml
    action: cast.show_lovelace_view
    data:
      entity_id: media_player.living_room_tv
      dashboard_path: dashboard-darts
      view_path: scoreboard
    ```

    `dashboard_path` ist der erste Teil der Adresse des Dashboards nach dem Host, `view_path` der letzte Teil der Adresse der Ansicht.

3. **Spielen wie immer.** Der Fernseher zeigt das Dashboard; Spiele startest du, Darts gibst du ein und das nächste Spiel wählst du am Board, auf einem Handy oder einem Tablet. Der Fernseher lässt das Tastenfeld weg, das dort niemand antippt, sodass die Punkte den ganzen Bildschirm füllen. Der [Caller](#der-caller) startet mit einem Tipp auf den Bildschirm, deshalb bleibt der Fernseher stumm: Wähle einen [Lautsprecher deines Zuhauses](speakers.de.md), und Caller, Publikum und Filme kommen von dort.

[Wie die Karten auf den Fernseher kommen](cards.de.md#home-assistant-cast), mit den Zeilen für Ressourcen in YAML.

## Quer, hochkant und Fernseher

Die Anzeigetafel passt sich der Form des Bildschirms an. Mit `full_height: true` ist sie genau der Bildschirm unter der Werkzeugleiste: Ein Banner, die Aufnahme oder das Tastenfeld machen Zahlen und Tabellen kleiner, statt die Seite über den Bildschirm hinauszuschieben, sodass nichts gescrollt werden muss, vom kleinen 800 × 480-Display bis zum Fernseher. Auf einem Handy lässt sie Platz für die Adressleiste des Browsers und in der Companion-App für die Statusleiste und den Home-Balken.

- **Tablet im Querformat oder Fernseher:** die beste Wahl für X01 und die Partyspiele, deren Spielerkacheln nebeneinander stehen. Fünf bis acht Spieler stehen in zwei möglichst gleichen Reihen.

    <img src="images/de/scoreboard-teams.png" alt="Die Anzeigetafel auf einem Tablet im Querformat: ein 501-Team-Match von Alex und Kim mit Rest 45 gegen Sam und Lea mit Rest 216" width="760">

- **Tablet im Hochformat:** gut für Cricket, dessen Kreidetafel hoch ist, und für X01: Zwei Spieler stehen übereinander, drei oder vier zu zweit nebeneinander, und die Punkte nutzen die Höhe des Bildschirms.

    <img src="images/de/scoreboard-portrait.png" alt="Die Anzeigetafel auf einem Tablet im Hochformat: die Cricket-Kreidetafel von Alex und Sam mit T19 als nächstem Ziel und der aktuellen Aufnahme am unteren Rand" width="400">

- **Handy:** Alles passt auf einen Bildschirm, hochkant wie quer. Wo das Tastenfeld oder die Scheibe zum Antippen einer Kachel zu wenig Höhe lässt, teilen sich Name und Punktestand eine Zeile, sodass alle Punktestände sichtbar bleiben; quer nimmt das Tastenfeld die rechte Bildschirmhälfte ein, unter einer Zeile mit Titel und Tasten, und in der Spielauswahl haben das laufende Spiel und der Start je eine Zeile, sodass du die Spiele sofort siehst. Zum [Korrigieren eines Darts](#darts-korrigieren-und-eingeben) öffnet sich die Scheibe vergrößert, mit einer Lupe unter dem Finger.
- **Touch-Monitor:** Auf einem 24- oder 27-Zoll-Touchscreen neben dem Board ist jede Taste groß genug für einen Finger, auch mit angeschlossener Maus, und die Scheibe zum Antippen hat die Lupe und den Zwei-Finger-Zoom eines Handys.
- **Entfernung:** Jede Kachel füllt sich selbst: Der Rest ist so groß, wie seine Kachel es zulässt, und Name, Checkout-Weg, Legs und Average wachsen mit, sodass auch sie von der Abwurflinie aus lesbar sind. Alle Kacheln eines Spiels haben dieselben Größen, und ein langer Name bekommt zwei Zeilen, statt die anderen klein zu machen. Je größer der Bildschirm, desto weiter weg ist er lesbar; ein Fernseher bedient also auch die Zuschauer. Sind dir der Average oder die Marks noch zu klein? Mach sie [groß oder sehr groß](#große-details), auch nur für diesen einen Bildschirm.

## Das nächste Spiel wählen

Nach einem Match spielt **Revanche** neben dem Ergebnis es mit einem Tippen noch einmal: dasselbe Spiel mit denselben Spielern und Einstellungen, und es beginnt, wen die Taste nennt, der Nächste in der Reihenfolge. Nach einem Spiel allein heißt sie **Noch einmal**. Ein Bot wirft weiterhin nach den Spielern, und mit einem Ausbullen entscheidet das Bull, wer beginnt.

Für ein anderes Spiel tippe zwischen den Spielen auf **Neues Spiel** unter dem Punktestand, während eines Spiels oben rechts. Einige Sekunden nach dem Ende eines Trainings- oder Partyspiels öffnet sich die Auswahl auch von selbst, mit der letzten Wahl; ein stattdessen geworfener Dart schließt sie wieder. `lobby_after` legt fest, nach wie vielen Sekunden, und mit `0` bleibt stattdessen das Ergebnis stehen. Was ein [Trainingsplan](games.de.md#trainingspläne) gebracht hat, bleibt mindestens eine Minute. In der Ansicht *Live* des [automatischen Dashboards](cards.de.md#automatisches-dashboard) öffnet sie auch **Neues Spiel** unter der Aufnahme, etwa auf dem Handy in der Hand. Auch ein Spiel, das woanders startet, per Sprache, durch eine Automation oder auf einem anderen Bildschirm, schließt sie, selbst wenn du sie geöffnet hast.

Neben **Neues Spiel** startet ein Tipp das Training für [deine schwächste Fähigkeit](statistics.de.md#wirst-du-besser), sobald sie bekannt ist, oder den [Plan des Tages](games.de.md#trainingspläne). Während ein Plan läuft, nennt die Kopfzeile den aktuellen Schritt, und **Überspringen** und **Stoppen** unter dem Punktestand verlassen den Schritt oder beenden den Plan, jeweils nach einem zweiten Tipp.

<img src="images/de/lobby.webp" alt="Animation: Auf dem Tablet öffnet Neues Spiel die Spielauswahl, Cricket wird gewählt, Sam kommt zu Alex dazu, die Legs zum Satzgewinn steigen auf drei und das Spiel startet auf der Anzeigetafel" width="760">

1. **Spiel:** X01, die Cricket-Spiele, die Partyspiele und die Trainingsspiele, in Gruppen, jedes mit einem kleinen Bild davon, worum es geht. Ein [Skin](skins.de.md) kann eigene Bilder mitbringen, oder eine [eigene Seite](skins.de.md#seiten) anstelle dieser Auswahl. `lobby_games` beschränkt die Auswahl auf die Spiele, die ihr spielt. Unter den Spielen erklärt *So wird gespielt* das gewählte Spiel in ein, zwei Sätzen, für Gäste, die es noch nie gespielt haben, und *Alle Regeln* öffnet seine Regeln auf der Dokumentations-Website.
2. **Spieler:** Tippe auf einen Namen, um den Spieler hinzuzufügen, auf ▲ und ▼, um die Reihenfolge zu ändern, und auf ✕, um ihn zu entfernen; *Mischen* lost die Reihenfolge aus. Spieler, die mit einer [Person verknüpft](statistics.de.md#spieler-und-personen) sind, die zu Hause ist, stehen vorn, mit ihrem Bild. Tippe einen neuen Namen ein oder füge einen Gast ohne Namen hinzu. Zu viert könnt ihr bei X01 oder Cricket, der Bot eingeschlossen, als [*Zwei Teams*](games.de.md#teams) spielen, und die Auswahl sagt, wer mit wem spielt. Bei X01, den Cricket- und den Partyspielen setzt **+ Bot** den [Bot](games.de.md#gegen-den-bot-spielen) nach den Spielern dazu, und darunter wählst du, wer er ist: einer, der sich dir anpasst, oder ein Spieler von *Zum allerersten Mal* bis *Profi*. Der Würfel neben seinem Namen würfelt einen anderen.
3. **Format und Regeln:** Legs zum Satzgewinn und Sätze zum Sieg. Die Regel, die am meisten vom Spiel abhängt, steht direkt darunter, etwa wie X01 endet oder wie viele Löcher Golf hat. Die anderen warten hinter *Optionen*, und diese Zeile sagt, was nicht wie üblich ist: Double-In, das [Ausbullen](games.de.md#ausbullen), eine [letzte Runde](games.de.md#die-letzte-runde) für Spiele, die spät enden, und bei X01 [eigene Startpunkte](games.de.md#startpunkte-handicap) oder ein [fairer Start](games.de.md#fairer-start) nach den Averages. Ein halber Satz unter jeder sagt, was sie bedeutet.
4. **Starten.** Die Anzeigetafel zeigt das Spiel sofort. Ist die Erkennung gestoppt, schaltet der Start sie ein, und die Auswahl sagt es vorher über der Taste, ebenso, wenn das Board einen Fehler meldet. Die Starttaste bleibt am unteren Bildschirmrand, während die Seite scrollt. Läuft ein Spiel, beendet es *Spiel beenden* oben in der Auswahl mit einem zweiten Tipp, und *Spieler rausnehmen* nimmt jemanden heraus, wie im [Menü](#das-menü-oben).

<img src="images/de/scoreboard-lobby.png" alt="Die Spielauswahl auf einem Tablet im Querformat: die Spiele nach Gruppen mit 501 gewählt, Alex und Sam mit ihren Bildern, Sam ab 301, drei Legs zum Satzgewinn, Double-Out und die Start-Taste" width="760">

Die Auswahl startet das Spiel mit [`homedarts.start_game`](entities.de.md#übungsspiel-starten-homedartsstart_game), genau wie eine Automation oder ein Sprachbefehl. Die [Anleitung zu Spielen](games.de.md#ein-spiel-starten) zeigt die anderen Wege.

## Während des Spiels

Die Anzeigetafel zeigt immer, was gespielt wird, und der Spieler am Board ist hervorgehoben:

- **X01:** Rest, Legs, Sätze und Average jedes Spielers oder Teams; Checkout-Weg, Überwerfen oder Game shot des Spielers am Board und, wo kein Checkout möglich ist, der [Stellwurf](games.de.md#x01) mit dem Rest, den er stellt
- **Cricket-Spiele:** Eine große Kreidetafel mit den Marks jedes Spielers oder Teams, den Punkten und den Marks pro Runde; die nächste offene Zahl oben links und [Rahmen](games.de.md#cricket-spiele), wo der Spieler am Board punktet oder besser schließt
- **Partyspiele:** Runde und Ziel, die Punkte jedes Spielers, bei Killer die Zahl neben dem Namen und die Leben, bei Golf und Baseball eine Scorekarte jedes Lochs oder Innings
- **Ausbullen:** Das Feld des Darts jedes Spielers und seinen Abstand zur Mitte, den führenden Dart und *Gleichstand – noch einmal werfen*, wenn ein Gleichstand neu wirft. Jeder Spieler hat einen Dart: Ein weiterer desselben Spielers ist grau, und *Der erste Dart zählt* sagt, warum. Die Kachel neben den Darts sagt statt Punkten den Abstand des Darts, der zählt, oder sein Feld, wo ihn niemand gemessen hat
- **Trainingsspiele:** Das Ziel in großer Schrift mit Runde, Punkten oder Trefferquote

Niemand muss das Spiel kennen: Unter dem Titel eines Partyspiels, eines Cricket-Spiels oder eines Trainingsspiels sagt eine Zeile, worum es geht, etwa *Wer als Letzter ein Leben hat, gewinnt*. Ein Überwerfen nennt seinen Grund, etwa *Überworfen: Double fehlt*, und Killer sagt, was als Nächstes zu tun ist, etwa *Zieh jetzt deinen Dart*.

Am unteren Rand stehen die drei Darts der aktuellen Aufnahme und [was sie im Spiel wert sind](cards.de.md#was-die-aufnahme-wert-ist), etwa *6 Marks* bei Cricket, und solange das Board leer ist, die letzte Aufnahme; ein Tipp auf einen Dart [korrigiert ihn](#darts-korrigieren-und-eingeben). Beim Spielen bewegt sich nichts: Die Kacheln behalten ihre Höhe vom ersten Dart bis zum Game Shot. Große Momente werden darüber gefeiert, ohne etwas zu verschieben und nach zweieinhalb Sekunden wieder weg: Konfetti und ein goldenes Leuchten bei einer 180, Konfetti beim Game Shot und beim Match, ein Leuchten bei einer Aufnahme ab 100, bei Cricket ab fünf Marks. An ihrer Stelle spielt die Anzeigetafel [eigene Filme](films.de.md), etwa einen Clip von ein paar Sekunden für die 180. *Feiern mit: Nichts* in den Einstellungen der Karte schaltet alles davon ab, und mit reduzierter Bewegung im System bleibt es aus. Ist ein Match entschieden, nennt ein Banner den Sieger mit dem Ergebnis, etwa *Alex gewinnt das Match 3 : 2!*, und nach einem X01- oder Cricket-Match tritt die [Match-Zusammenfassung](games.de.md#match-zusammenfassung) an die Stelle der Spieler: Averages, Checkout-Quote, höchster Checkout, 180er und das beste Leg aller Spieler.

<img src="images/de/celebration.webp" alt="Animation: eine 180 auf der Anzeigetafel. Alex wirft drei Triple 20, ein goldenes Leuchten erhellt die Anzeigetafel und Konfetti fliegt aus ihrer Mitte, dann zeigt die Anzeigetafel 321 wie zuvor" width="760">

<img src="images/de/match-summary.png" alt="Anzeigetafel, nachdem Alex Sam in 301 mit 2 : 1 geschlagen hat: die Match-Zusammenfassung mit Legs, 3-Dart-Average, First 9, Checkout-Quote, höchstem Checkout, 180ern, 140+, 100+, bestem Leg, Darts aufs Double und Darts beider Spieler" width="760">

Jedes Spiel hat seinen eigenen Bildschirm:

- **Killer:** die Leben jedes Spielers als Herzen, mit seiner Zahl und ob er Killer ist, bis nur noch einer übrig ist.

    <img src="images/de/killer.webp" alt="Animation: Killer für Alex, Sam und Kim auf der Anzeigetafel. Jeder wirft um eine Zahl, Alex wird Killer und nimmt Sam die Leben, Kim wird ebenfalls Killer, und Alex nimmt das letzte Leben zum Sieg" width="760">

- **Cricket:** die Kreidetafel mit den Marks, den Punkten und den Marks pro Runde und das nächste Ziel oben links.

    <img src="images/de/scoreboard-cricket.png" alt="Anzeigetafel bei Cricket zwischen Alex und Sam: die Kreidetafel mit Marks, Punkten und Marks pro Runde, T19 als nächstes Ziel" width="760">

- **Golf:** das Loch, das gespielt wird, und die Schläge jedes Spielers.

    <img src="images/de/golf.webp" alt="Animation: Golf für Alex und Sam auf der Anzeigetafel. Nach jeder Aufnahme füllt sich die Scorekarte: Alex spielt 2, 3 und 1, Sam 4, 5 und 5, und das vierte Loch läuft" width="760">

- **Catch 40:** der Rest zum Checken in großer Schrift, mit dem Weg, der Runde und den bisherigen Punkten.

    <img src="images/de/scoreboard-catch-40.png" alt="Catch 40 auf der Anzeigetafel: In der zweiten Runde lässt ein Single 12 von 62 noch 50 übrig, der Weg ist das Bull, und der erste Checkout brachte 3 Punkte" width="760">

## Darts korrigieren und eingeben

<img src="images/de/correct-dart.webp" alt="Animation: Die Anzeigetafel zeigt T20, S20 und T20 für 140; ein Tipp auf den zweiten Dart öffnet das Tastenfeld, ein Tipp auf T und auf 20 korrigiert ihn, und die Aufnahme zeigt 180" width="760">

- **Ein falsch erkannter Dart:** Tippe ihn in der Aufnahme am unteren Rand an. Ein Tastenfeld öffnet sich mit S, D und T, den Zahlen 1 bis 20, 25, Bull und Fehlwurf; tippe den Multiplikator und die Zahl, und das Spiel zählt den Dart dort. Ein zweiter Tipp auf den Dart oder *Abbrechen* schließt das Tastenfeld.
- **Wo er wirklich steckt:** Wähle oben im Tastenfeld *Scheibe* und tippe auf die Stelle der Scheibe, an der der Dart steckt. Das Feld ergibt sich aus der Stelle, und der Dart zählt dort für die [Dart-Positionen](statistics.de.md#trefferbild-und-dart-positionen). Ein gestrichelter Ring zeigt, wo das Board ihn gesehen hat. Mit den Tasten korrigiert, hat der Dart keine Position, damit eine falsch erkannte Stelle nie die Streuung verfälscht.

    <img src="images/de/correct-dart-board.webp" alt="Animation: Das Board hat den zweiten Dart als T20 erkannt, 180 Punkte; ein Tipp darauf öffnet das Tastenfeld, Scheibe zeigt die Scheibe mit einem gestrichelten Ring, wo das Board den Dart gesehen hat, und ein Tipp auf das Single 20 darüber korrigiert die Aufnahme auf 140" width="760">

- **Auf dem Handy:** Die Scheibe öffnet sich vergrößert um die Stelle, an der das Board den Dart gesehen hat, damit die Fingerkuppe das richtige Feld trifft. Halte einen Finger auf die Scheibe und schiebe ihn: Eine Lupe über dem Finger zeigt die Stelle vergrößert mit einem Kreuz, und der Dart landet dort, wo du loslässt. Mit zwei Fingern zoomst du weiter und verschiebst die Scheibe; die runde Lupen-Taste in der Ecke der Scheibe zeigt sie mit ihrem Minus ganz und vergrößert mit ihrem Plus wieder.

    <img src="images/de/correct-dart-loupe.webp" alt="Animation auf einem Handy: Das Board hat den zweiten Dart als T20 erkannt, 180 Punkte; ein Tipp darauf und auf Scheibe öffnet die Scheibe vergrößert um den gestrichelten Ring, wo das Board ihn gesehen hat; ein Finger schiebt vom Ring nach oben, die Lupe darüber zeigt das Single 20 unter einem Kreuz, und wo der Finger loslässt, wird die Aufnahme zu 140" width="360">

- **Ein Dart, der nicht zählt:** Jemand hat geworfen, der nicht dran war, oder das Board hat einen Dart gesehen, der keiner war. Tippe ihn an und dann auf **Dart löschen**. Er zählt für niemanden, und wer am Board ist, hat stattdessen wieder einen Dart. Der gelöschte kann stecken bleiben, oder du ziehst nur ihn: Beides beendet die Aufnahme nicht.
    - **Alle Darts gezogen?** Dann sagt eine Zeile quer über die Anzeigetafel, wer noch dran ist, etwa *Noch 1 Dart für Alex*. Alex wirft ihn, oder ein Tipp auf **Weiter mit Kim** daneben macht weiter, wenn schon alle drei geworfen waren. Der Caller sagt es einmal.
    - **Kim hat schon hineingeworfen?** Lösche diesen Dart und tippe auf **Weiter mit Kim**: Dann zählt er als Kims erster.
    - **Aus Versehen gelöscht:** Der Dart bleibt als blasse Kachel mit einem gebogenen Pfeil stehen, bis die Aufnahme endet oder ein anderer Dart seinen Platz nimmt. Ein Tipp holt ihn zurück.
    - **Erst bemerkt, als der nächste Spieler schon geworfen hat:** Lösche die Darts der nächsten Aufnahme, nimm die davor zurück, wie unten beschrieben, und lösche dort den falschen Dart.
- **Zu spät bemerkt:** Nach der Entnahme zeigt die Kachel *Zuletzt* neben den Darts die letzte Aufnahme mit einem gebogenen Pfeil; ein Tipp darauf und ein zweiter auf das rote *Zurück?* nehmen sie zurück. Korrigiere ihre Darts und beende sie dann mit *Nächster Spieler*. **War es die Aufnahme davor?** Dann tippe noch zweimal auf die Kachel, die jetzt *Aufnahme* heißt: Stattdessen kommt die Aufnahme davor zurück, bis zu den letzten zehn.
- **Von Hand eingegebene Darts:** Für Darts, die das Board übersehen hat, oder einen Spieler ohne Kameras schaltest du *Übungsspiel manuelle Eingabe* und die Option `keypad` der Karte ein. Das Tastenfeld gibt jedes angetippte Feld als Dart ein; *Nächster Spieler* beendet die Aufnahme. Im Querformat stehen Korrektur und Tastenfeld neben den Punkten, sodass beides auf den Bildschirm passt. Eine [Dartscheibe ohne Autodarts](without-autodarts.de.md) hat das Tastenfeld ohne beides; an einer [über Bluetooth](bluetooth.de.md), die ihre Darts selbst einträgt, bleibt es ausgeblendet, bis **Tastenfeld** oben in der Karte oder `keypad: true` der Karte es zeigt. An einer solchen Dartscheibe blendet **Tastenfeld** oben, vor den übrigen Tasten und auf dem Handy in der Zeile des Titels, das Tastenfeld aus und wieder ein; jeder Bildschirm, etwa das Tablet am Board und ein Handy, behält seine eigene Wahl.
- **Die Punkte einer Aufnahme:** In X01 nimmt *Punkte* oben im Tastenfeld eine Aufnahme mit ihrer Punktzahl, etwa 140, mit **OK**; ein Checkout fragt nach seinen Darts und den Darts aufs Double. Mit einer Tastatur tippst du die Punkte und drückst Enter, und eine Ziffer beantwortet eine Frage; das Tastenfeld behält die Tasten für die nächste Aufnahme. [Wie sie zählt](without-autodarts.de.md#darts-eingeben).
- **Was du siehst:** Ein Stift zeigt jeden Dart, den ein Tipp korrigiert oder löscht; von Hand eingegebene oder korrigierte Darts haben einen gestrichelten Rahmen, die Darts des Bots eine Tönung in der Akzentfarbe.

<img src="images/de/scoreboard-keypad.png" alt="Die Anzeigetafel mit dem Tastenfeld: Alex hat T20 und S19 von Hand eingegeben, gestrichelt umrandet; darunter S, D und T, die Zahlen 1 bis 20, 25, Bull, Miss und Nächster Spieler" width="760">

Was eine Korrektur ändert, erklärt die [Anleitung zu Spielen](games.de.md#korrekturen-und-von-hand-eingegebene-darts), [alle Details](cards.de.md#darts-korrigieren-und-eingeben) stehen in der Anleitung zu den Karten.

## Turniere

Für ein [Turnier](games.de.md#turniere) mit drei bis 32 Spielern führt der Bildschirm am Board durch den Abend:

1. **Hier starten:** Tippe auf **Neues Spiel**, dann auf **Turnier**. Wähle die Spieler mit Namen, bis zu acht bei jeder gegen jeden und 32 in den anderen Formaten, X01 mit Startpunkten als Handicap oder ein Cricket-Spiel, jeder gegen jeden, K.-o.-System, Doppel-K.-o.-System oder Gruppen und K.-o.-System, Legs und Sätze oder das Best of einer Zahl von Legs, die Punkte der Tabelle, die Regeln, das Spiel um Platz 3 und eine zufällige Auslosung, und tippe auf **Turnier starten**.
2. **Während eines Matches** nennt die Titelzeile Runde und Match, etwa *Turnier · Halbfinale · Match 5 von 7* oder *Turnier · Gruppe B · Runde 2 · Match 6 von 63*.
3. **Zwischen den Matches** bleibt die Zusammenfassung des Matches einige Sekunden stehen, dann erscheint die Tabelle (jeder gegen jeden), die Tabellen der Gruppen oder der Turnierbaum, im Doppel-K.-o.-System mit der Verliererrunde darunter, mit dem nächsten Match, einem Countdown und der Uhrzeit, zu der das Turnier voraussichtlich endet. **Jetzt starten** startet das Match sofort; sonst beginnt es von selbst, sobald die Darts aus dem Board sind.
4. **Ein falscher letzter Dart:** **Ergebnis zurücknehmen** neben dem nächsten Match nimmt die Aufnahme zurück, die das letzte entschieden hat, nach einem zweiten Tipp, und das Match geht weiter. Hat das nächste Match schon begonnen, geht es mit einem Tipp auf die letzte Aufnahme, bis zu seinem ersten Dart.
5. **Jemand spielt nicht mehr mit oder kommt später:** Tippe auf **Menü → Spieler rausnehmen** und dann zweimal auf den Spieler. *Ein Spieler kommt später* findest du unter **Neues Spiel**. Die Matches eines Spielers, der geht, bekommen die Gegner, und Tabelle und Turnierbaum sagen es. [Die Regeln](games.de.md#ein-spieler-geht).
6. **Am Ende** nennt ein Banner den Turniersieger, und Tabelle oder Turnierbaum bleiben stehen, bis ein neues Match beginnt. *Turnier beenden* in der Spielauswahl beendet ein Turnier vorzeitig. Ein neues Turnier, das während eines laufenden startet, beendet zuerst das laufende, nach einem zweiten Tipp.
7. **Auf mehreren Boards** zeigt die Anzeigetafel jedes Boards ihr eigenes Match und zwischen den Matches über Tabelle oder Turnierbaum einen Kasten je Board: was es spielt oder wann sein nächstes Match beginnt, der eigene Kasten hervorgehoben, und das voraussichtliche Ende des Turniers. [Ein Turnier auf mehreren Boards](games.de.md#ein-turnier-auf-mehreren-boards).

**Turnier** in der Spielauswahl legt Spieler, Spiel, Format und Regeln fest:

<img src="images/de/tournament-lobby.png" alt="Die Spielauswahl im Turniermodus: X01 und die Cricket-Spiele, sechs Spieler, K.-o.-System mit Spiel um Platz 3 und die Starttaste" width="560">

Zwischen zwei Matches wartet das nächste Match mit seinem Countdown über der Tabelle des Turniers jeder gegen jeden:

<img src="images/de/tournament-table.png" alt="Das Turnier jeder gegen jeden mit vier Spielern auf der Anzeigetafel zwischen zwei Matches: als Nächstes Lea gegen Sam mit Countdown und die Tabelle mit Alex vorn mit 4 Punkten" width="760">

Die Tabelle ordnet nach Punkten, zwei für einen Sieg und einen für ein [Unentschieden](games.de.md#best-of-und-unentschieden), wenn das Turnier keine anderen vorgibt, dann nach der Entscheidung bei Gleichstand aus den [Turnierregeln](games.de.md#turnierregeln). Im Turnierbaum gleitet, wer weiterkommt, in die nächste Runde. [Alle Details](cards.de.md#turniere).

## Ton und Show

**Menü → Ton & Show** oben rechts auf der Anzeigetafel öffnet eine Seite für alles, was ihr hört und seht: lauter oder leiser, ein ruhiger Abend, eine andere Stimme, ein anderes Aussehen. Niemand muss dafür in die Einstellungen von Home Assistant, und nichts ist weiter weg als vier Tipps.

<img src="images/de/sound-and-show.png" alt="Die Seite Ton und Show auf einem Handy. Dieser Bildschirm: der Caller, aus, mit der Lautstärke 100 %. Heute Abend: die Stimmungen Wie immer, Party, Ruhig und Mit Kindern. So soll es immer sein: Stimme, Sprüche, Zweiter Kommentator, Hausregeln, Effekte, Aussehen, Ansagen und Lautsprecher, darunter der Schalter Alle dürfen das ändern" width="380">

Von oben nach unten geht die Seite von dem, was für einen Moment gilt, zu dem, was immer gilt:

- **Dieser Bildschirm:** der Caller an oder aus, und wie laut. Hat das Aussehen [Musik](skins.de.md#musik), hat sie darunter einen eigenen Schalter und eine eigene Lautstärke. Beides gilt nur für dieses eine Gerät. Spricht der Caller aus [Lautsprechern im Raum](speakers.de.md), ist der Schalter der von allen, und die Seite nennt die Lautsprecher; wie laut sie sind, steht auf deren eigener Seite.
- **Heute Abend:** die Stimmung, auf allen Bildschirmen des Boards. Sie geht von selbst: Sechs Stunden nach dem letzten Dart ist alles wieder wie immer.

    | Stimmung | Was sie tut |
    | --- | --- |
    | **Wie immer** | Was ihr weiter unten gewählt habt |
    | **Party** | Der Caller sagt etwas, so oft es geht, und die [Überraschungen](tricks.de.md) kommen, so oft es geht, dazu das [Partymeter](tricks.de.md#das-partymeter) mit seinem Fieber |
    | **Ruhig** | Nur die Ansagen: keine Sprüche, keine Überraschungen, keine Filme, keine Musik und kein Publikum |
    | **Mit Kindern** | Nur Nettes, und niemand wird geneckt |
    | **Ragebait** | Ab 18: Er macht jeden nach jeder Aufnahme runter, auch nach einer guten, aber nur wegen seiner Würfe. Vorher fragt die Seite, ob das für alle im Raum in Ordnung ist, siehe [Ragebait](#ragebait) |

    Eine Stimmung schaltet nie ein, was ihr ausgeschaltet habt, und sie bringt nie schlimmere Worte, als ihr erlaubt habt. Nur *Ragebait* tut das, und fragt vorher. *Mit Kindern* geht auch, wenn der Caller aus ist, und nur ein Administrator beendet es früher. Bis dahin hat auch die Seite der Sprüche nur die netten, auch in ihren Hörproben.

    Schläft nebenan jede Nacht jemand? Dann überlasst es der Uhr: Die [Ruhezeit](speakers.de.md#stimme-lautstärke-und-ruhezeit) unter **Lautsprecher** macht die Bildschirme des Boards leiser, und nichts blitzt.

- **So soll es immer sein:** die Stimme, die Sprüche, der [zweite Kommentator](#der-zweite-kommentator), die [Hausregeln](#hausregeln), die Effekte, das Aussehen, die Ansagen und die Lautsprecher. Ein Tipp öffnet jedes davon, ein Tipp auf eure Wahl genügt, und zu speichern gibt es nichts. Die Seiten fragen, wo die Wahl gilt: auf **allen Bildschirmen** des Boards oder auf **nur diesem hier**. Die Sprüche, die Hausregeln und die [Lautsprecher](speakers.de.md) sind immer die des Boards. Administratoren können hier auch Stimmen [aufnehmen](#eine-bessere-stimme), [laden](#stimmen-von-anderen), [teilen](#eine-stimme-teilen) und [löschen](#eine-stimme-löschen).

**Erst hören und sehen.** ▶ neben einer Stimme und neben jeder Stufe der Sprüche spielt eine Hörprobe, **Eine zeigen** spielt eine Überraschung, und **10 Sekunden ausprobieren** legt ein Aussehen auf die Anzeigetafel, über euer Spiel oder über ein Beispiel. Das Spiel geht dabei weiter, und ein Tipp irgendwohin bringt die Seite zurück. Unter einem Aussehen steht, wer es gemacht hat, und wie flüssig es auf diesem Bildschirm lief, sobald ihr es dort ausprobiert habt, oder warum es nicht zu sehen war. Was ein [Skin](skins.de.md) einstellen lässt, etwa seine Farben oder seine Musik, steht unter ihm, sobald ihr ihn gewählt habt, für alle Bildschirme oder für diesen hier.

**Gäste und Administratoren.** Wer das Board bedienen darf, ändert hier alles, auch dauerhaft die Stimme und das Aussehen aller Bildschirme: **Alles wie eingestellt** nimmt es mit zwei Tipps zurück. Was Geld kostet oder sich nicht zurücknehmen lässt, bleibt bei den Administratoren: eine Stimme aufnehmen, laden und löschen, ihr Limit, der zweite Kommentator und die Lautsprecher im Haus. Ein Administrator, der auch das Dauerhafte behalten will, schaltet unten auf der Seite **Alle dürfen das ändern** aus. Alle anderen sehen es dann mit einem Schloss und ändern weiterhin diesen Bildschirm und den heutigen Abend. Ein Benutzer, der in Home Assistant das Board nur ansehen darf, ändert nichts für andere.

**Nichts geht verloren.** Die Seite ändert nie euer Dashboard. Was jemand hier wählt, liegt über dessen Einstellungen, und **Alles wie eingestellt** nimmt alles davon zurück. Die Sprüche und die Lautsprecher behält das Board selbst, deshalb bleiben sie. Die Editoren der Karte und des Dashboards sagen, wenn stattdessen etwas auf dieser Seite gewählt ist, mit einer Taste, die es zurücknimmt.

- **Deine Wahl:** `sound_button: false` blendet die Taste aus. Auf einem Fernseher mit Home Assistant Cast und im [Stream-Overlay](#stream-overlay) gibt es sie nicht, weil dort niemand tippen kann; beide folgen dem, was für alle Bildschirme gewählt ist.
- **Für Automationen:** Das Attribut [`household`](entities.de.md#attribute-von-übungsspiel-restpunkte) des Übungssensors sagt, welche Stimmung gilt.

### Große Details

Die großen Zahlen liest man vom Abwurf aus, aber der Average, die Legs und die Marks pro Runde stehen klein daneben. **Menü → Ton & Show → Aussehen** hat drei Größen für diese **Details**: *Normal*, *Groß* und *Sehr groß*. Sie gelten für alle Bildschirme oder nur für diesen einen, denn der Fernseher an der Wand braucht andere Größen als das Handy in der Hand.

- **Was größer wird:** bei X01 der Average, die Legs, die Sätze und der Checkout-Weg, bei Cricket die Marks, die Punkte und die Marks pro Runde (MPR), und bei den Partyspielen, den Trainingsspielen und der Zusammenfassung eines Matches das, was um die große Zahl herum steht. *Groß* macht den Average und die MPR mindestens anderthalbmal so groß, wo die Kachel den Platz dafür hat, und *Sehr groß* meist doppelt so groß, in einem Match mit Sätzen und in Teams etwas weniger.
- **Was Platz macht:** die große Zahl, die mehr als die Hälfte ihrer Größe behält, der Spitzname und das große [Foto](#ein-foto-eines-spielers), das dann klein neben dem Namen steht. Reicht das nicht, geht zuerst das Unwichtigste; der Average und die MPR gehen zuletzt.
- **Nichts springt:** Jede Zeile hat die Größe, die ihre längsten Worte brauchen, vom ersten bis zum letzten Dart.
- **Skins:** Farben und Bilder eines [Skins](skins.de.md) bleiben, wie sie sind. Ein Skin, der das Spiel selbst zeichnet, hat seine eigenen Größen, und das [Stream-Overlay](#stream-overlay) auch.

Die Option [`details`](cards.de.md#anzeigetafel) der Karte und des automatischen Dashboards legt es von Anfang an fest.

### Hausregeln

An jedem Board passiert etwas, wenn jemand eine 26 wirft. Schreibt es einmal auf, und der Caller sagt es, mit dem Namen von dem, den es trifft: *„Frühstück! Kim holt die nächste Runde.“* Die Anzeigetafel zeigt es dabei groß, es geht also auch ohne Ton.

<img src="images/de/house-rules.png" alt="Die Seite Hausregeln auf einem Handy: die Taste Neue Regel und darunter zehn fertige Regeln, etwa Eine 26: Frühstück! Name holt die nächste Runde, jede mit einer Taste, die sie nimmt, und einer, die sie ausprobiert" width="380">

**Hausregeln** ist eine Zeile der Seite [Ton & Show](#ton-und-show). Ein Tipp nimmt eine der zehn fertigen Regeln, ein zweiter gibt sie zurück. Eine eigene Regel braucht vier Tipps, den ersten auf **＋ Neue Regel**:

1. **Was passiert:** eine 26, dreimal daneben, überworfen, eine 180, ein Leg oder ein Match gewonnen oder verloren. **Mehr …** hat den Rest: genau 57 Punkte oder jede andere Zahl, eine Aufnahme ab 100, ein Finish ab 100, ein Finish auf Doppel 1, ein Match ohne ein Leg verloren, eine neue Bestleistung und das Bullseye.
2. **Was dann zu tun ist:** einer von drei Sätzen oder eure eigenen Worte, bis zu 120 Buchstaben. **＋ Name** setzt den Spieler hinein, höchstens zweimal, und ein Name zählt wie zehn Buchstaben.
3. **Gilt ab jetzt.** ▶ **Ausprobieren** spielt sie vorher und nachher: Die Anzeigetafel zeigt die Regel, und ihr hört sie.

- **Wann ihr sie hört.** Gleich nach der Aufnahme, anstelle eines [Spruchs](#mehr-als-zahlen-sprüche) und nie über eine Ansage hinweg. Eine Regel mit mehr als 60 Buchstaben ist sofort zu sehen und wird nach dem Leg gesagt. Vor einem Dart, der das Match gewinnen kann, wird keine gezeigt und keine gesagt; der Caller holt es nach dem Leg nach. **Die nächsten Punkte gehen vor:** Sie brechen eine Regel ab, auch mitten im Wort, und eine, die noch wartet, wird nicht mehr gesagt. Auf der Anzeigetafel steht sie trotzdem. Ein Lautsprecher von Music Assistant lässt sich nicht unterbrechen, deshalb sagt er nur die Regeln, die [etwa zwölf Sekunden nach der Aufnahme](speakers.de.md#was-von-dort-kommt) zu Ende sind. Wer eine Aufnahme zurücknimmt, nimmt auch ihre Regeln zurück.
- **Wen sie trifft.** Den, der geworfen hat, und bei einem verlorenen Leg oder Match den, der verloren hat, im Match zu zweit. Im Team und ab drei Spielern hat niemand allein verloren, da schweigen diese Regeln. Der Bot erfüllt nie eine: Er kann keine Runde holen.
- **Mit Kindern.** Die fertigen Regeln haben eigene Worte für einen Abend mit [Kindern](#ton-und-show): „Kim holt Saft für alle“. Eure eigenen ruhen dann, außer denen mit **Auch mit Kindern**; solange die Stimmung oder die Sperre der Sprüche an ist, stellt nur ein Administrator diesen Schalter. An einem **ruhigen** Abend ruhen alle Regeln.
- **Mit welcher Stimme.** Mit der des Callers. Eine [aufgenommene Stimme](#eine-bessere-stimme) aus einer Sprachausgabe, die nichts kostet, sagt eure Regel nach einem Moment. Eine, die etwas kostet, sagt sie ein einziges Mal, rund um den Namen, den sie schon kennt: etwa 50 Zeichen, und die Seite nennt sie vor dem Tipp. Das geht nach dem monatlichen Limit der Stimme: Ohne ein Limit, oder wenn es aufgebraucht ist, steht das auf der Seite, und der Browser sagt die Regel. Eine Regel, die eintrifft, kostet nie etwas.
- **Nach einem Wechsel der Stimme** hat die neue eure Regeln noch nicht gesagt. **In dieser Stimme aufnehmen** oben auf der Seite holt das für alle mit einem Tipp nach, und die Taste nennt die Zeichen dafür. Eine Stimme, die etwas kostet, nimmt an einem Tag höchstens 3.000 Zeichen Regeln auf: Brauchen eure mehr, nimmt die Taste so viele, wie hineinpassen, und den Rest am nächsten Tag. Wer vielleicht zur alten Stimme zurückgeht, schaltet eine Regel lieber aus, statt sie zu löschen: Eine ausgeschaltete behält ihre Töne.
- **Mit eurer eigenen Stimme.** Mit 🎙️ an einer Regel sprecht ihr sie ins Handy. Der Caller sagt den Namen, und dann kommt ihr. Dafür braucht es [eine Adresse mit https](#deine-eigene-stimme), wie für jedes Mikrofon im Browser.
- **Wer sie schreibt.** Alle, die das Board bedienen dürfen, bis zu 30 je Board, und sie gelten auf allen seinen Bildschirmen. Sie bleiben in der Sprache, in der sie jemand geschrieben hat. Schaltet ein Administrator **Alle dürfen das ändern** aus, bleiben sie bei den Administratoren.
- **Für Automationen:** Jede erfüllte Regel ist ein [Ereignis](entities.de.md#board-ereignisse), `house_rule`, mit dem Namen und den Worten. [Ein Beispiel](automations.de.md#die-hausregeln-mitschreiben) schreibt sie auf eine Liste.

## Der Caller

Mit dem Caller sagt der Bildschirm am Board das Spiel selbst an, über den Lautsprecher des Tablets oder Fernsehers. Er braucht keine Lautsprecher und keine Sprachausgabe in Home Assistant, kann sie aber [nutzen](#lautsprecher-im-raum).

1. Ein Dashboard, das du anlegst, hat die Taste **Caller** von Anfang an im [Menü](#das-menü-oben) seiner Anzeigetafel, und vor dem ersten Spiel sagt oben einmal eine Zeile, was sie tut, zwanzig Sekunden lang oder bis jemand tippt. Wo die Taste fehlt, etwa auf einem Dashboard von früher oder einer eigenen Karte, schalte `caller` ein: im Editor der Karte, oder beim automatischen Dashboard in seinen Einstellungen, der Stift oben rechts, auf einem Handy das Menü (⋮) → **Dashboard bearbeiten**, dann *Ansicht Anzeigetafel*. Wer keine Taste will, schaltet sie dort aus.
2. Niemand spricht, bevor du tippst, denn erst dann spielen Browser Ton ab: Tippe auf der Anzeigetafel einmal auf **Menü → Caller**. Die gedrückte Taste und der Lautsprecher auf der des Menüs zeigen, dass er an ist; ein weiterer Tipp schaltet ihn stumm. Die Seite [Ton & Show](#ton-und-show) daneben hat denselben Schalter, mit der Lautstärke darunter.

Der Bildschirm merkt es sich. Wurde die Seite neu geladen, ist der Ton von selbst wieder da, wo der Browser das erlaubt. Überall sonst steht *Für Ton tippen* einen Moment lang groß über der Anzeigetafel, und jeder Tipp darauf bringt den Ton zurück. Ein Caller, den du stumm geschaltet hast, bleibt stumm, in jedem Tab des Geräts. Ein Bildschirm ohne Touch braucht einen Browser, der eine Seite ohne Tipp klingen lässt: Fully Kiosk Browser mit **Autoplay Audio** in seinen Einstellungen, Chromium mit `--autoplay-policy=no-user-gesture-required`.

Er sagt nur an, was zählt, in der Sprache des Benutzers am Bildschirm: Deutsch, Englisch, Niederländisch, Französisch oder Spanisch.

- **X01:** die Punkte einer Aufnahme, „Überworfen“ beim Überwerfen, „Keine Punkte“ vor dem öffnenden Double, „du brauchst 81“, sobald der Rest checkbar ist, „stell dir die 32“, wenn nur ein Stellwurf möglich ist, den Game shot eines Legs und des Matches, und nach der Ansage einer 180 jubelt ein Publikum. Ein Film oder ein Skin mit einem eigenen Ton für die 180 tritt an seine Stelle. Der Bot heißt bei ihm wie auf der Anzeige, nur ohne die Klammer: „Nora“ für *Nora (Bot)*.
- **Das Match drumherum:** wer beginnt, „Alex beginnt. Game on!“, oder allein nur „Game on!“, in einem Match über mehrere Legs, das wievielte gewonnen ist, „Game shot, und das zweite Leg, Alex!“, oder dass es der Satz war, und zwischen zwei Spielern vor dem nächsten Leg, wie es steht, „Alex führt 2 zu 1.“ `call_match: false` lässt es weg.
- **Wer als Nächstes wirft,** wenn du es mit `call_turn: true` einschaltest: nur der Name, etwa „Alex“, in jedem Spiel mit zwei oder mehr Spielern, für einen Raum, in dem nicht immer jemand auf den Bildschirm schaut. Doppelt kommt er nie: Sagt der Caller ohnehin „Alex, du brauchst 79“ oder „Alex beginnt“, dann war es das. Kurz vor dem Ende eines entscheidenden Legs, wo er nur noch die Zahl flüstert, bleibt der Name dabei: „Alex, 121“. Vor einem Dart, der das Match gewinnen kann, sagt er keinen Namen, und auch nicht den des [Bots](games.de.md#gegen-den-bot-spielen), wenn der schon wirft, bevor der Name zu Ende wäre.
- **Cricket-Spiele:** die Marks einer Aufnahme, etwa „5 Marks“; bei [Random Cricket](games.de.md#random-cricket) die Zahlen jedes Legs, wenn es beginnt, etwa „Die Zahlen 18, 14, 11, 7, 5, 2 und das Bull“, und bei [Hidden Cricket](games.de.md#hidden-cricket) eine Zahl, sobald ein Dart sie aufdeckt, etwa „Die 17 ist im Spiel“. **Shanghai**, **Halve-It** und **Bermuda:** die Punkte auf das Ziel; **Count-Up** und **Round the World:** die Punkte der Aufnahme; **Gotcha:** die Punkte der Aufnahme oder „Überworfen“ für eine Aufnahme, die zu weit ging; **Baseball:** die Runs.
- **Checkout-Training, 121-Checkout und Catch 40:** was der nächste Versuch braucht.
- **Das Ende eines Legs oder Matches:** den Game shot mit dem Dart, der es entscheidet, und nur das Match, wenn das Leg es entscheidet. Den Gewinner nennt er in einem Match über mehrere Legs und überall, wo es nicht der Spieler am Board ist, wie bei Killer und Cut-Throat, oder wo die letzte Runde entscheidet. Ein Leg von Shanghai, Halve-It oder Bermuda, das unentschieden endet: „Das Leg endet unentschieden. Es wird noch einmal gespielt.“
- **Eine Aufnahme, die als Punktzahl eingegeben wurde,** und eine, deren Ziehen das Board spät bemerkt hat, sagt er an wie jede andere. Eine zurückgenommene Aufnahme sagt er nicht noch einmal an, eine korrigierte schon.
- **Turniere:** jedes Match beim Start, „Nächstes Match: Alex gegen Sam“, und den Sieger des Turniers.
- Darts nach dem Überwerfen oder einem Game shot werden nicht angesagt. Killer, Golf und die anderen Trainingsspiele bekommen keine Punktansagen.
- **Für blinde und sehbehinderte Spieler**, wenn du es einschaltest: jeden Dart, den Checkout-Weg und das nächste Ziel ([Details](#für-blinde-und-sehbehinderte-spieler)).

**Er bleibt am Spiel dran und verstummt, wenn du wirfst.** Was eine Aufnahme brachte und wer ein Leg gewonnen hat, sagt er immer. Was jemand braucht oder worauf er zielen soll, endet mit dem nächsten Dart, auch mitten im Wort: Danach hörst du nur, was jetzt gilt. Nach dem letzten Dart einer Aufnahme ist das, was sie gebracht hat, und kein Ziel mehr. Eine Aufnahme, die du zurücknimmst oder korrigierst, sagt er nicht zu Ende.

Ein Bildschirm, der weg war, auf einer anderen Ansicht oder ohne seine Verbindung zu Home Assistant, sagt nichts an und feiert nichts, was in der Zwischenzeit geschah, etwa ein Match, das in den Minuten davor endete; ab seiner Rückkehr sagt er das Spiel wieder an.

Zwei Anzeigetafeln desselben Boards in einer Ansicht, etwa eine große und eine kleinere daneben, sagen jede Ansage einmal an: Ein Tipp auf **Menü → Caller** schaltet den Caller für beide ein, und was die eine angesagt hat, lässt die andere aus. Eine Ansage, die nur eine von beiden macht, weil die andere diese Art von Ansage ausgeschaltet hat, sagt diese eine an. Einen Dart oder einen Weg, den beide verschieden ansagen, etwa einen Dart mit seinem Feld auf der einen und mit seinen Punkten auf der anderen, sagt eine von beiden einmal an, mit ihren Worten.

`call_scores`, `call_checkouts`, `call_results`, `call_match`, `call_turn`, `call_sounds`, [`call_sayings`](#mehr-als-zahlen-sprüche) und [`call_show`](#vor-dem-match-der-einmarsch) schalten jede Art von Ansage ein oder aus, [`call_sentences`](#das-ende-eines-matches-stille-und-sieg) lässt sie bis zum Ende eines Matches ganze Sätze sein, und `caller_volume` stellt ein, wie laut der Caller ist, in Prozent neben der Lautstärke des Geräts. Welche Stimme spricht, hängt von Browser und Betriebssystem ab: Offline-Stimmen des Betriebssystems behalten die Ansagen bei dir zu Hause; manche Browser nutzen Online-Stimmen, die den Text an ihren Anbieter schicken. Hat das Gerät eine bessere Offline-Stimme deiner Sprache als seine übliche, etwa eine *erweiterte* oder eine *Premium*-Stimme eines iPhones, nimmt der Caller sie. Ein Gerät ganz ohne Stimme, wie die App von Home Assistant auf Android, zeigt *Keine Stimme* auf der Taste. Eine [bessere Stimme](#eine-bessere-stimme) kostet einen Tipp in den Einstellungen. Für Lautsprecher im Raum nutzt du die [Blueprints Dart caller und Practice caller](automations.de.md#welcher-caller), die ebenfalls Voice-Packs abspielen.

### Mehr als Zahlen: Sprüche

Der Caller hat auch außer den Zahlen etwas zu sagen: Er neckt dich nach drei Darts in der Wand, serviert bei einer 26 Frühstück, lobt jeden, der sich wieder fängt, und fragt, wo du bleibst, wenn du dran bist.

> „26.“ „Mit Ei oder ohne?“

- **Wann:** nach drei Fehlwürfen, sehr wenigen Punkten, einer 26, einer guten oder einer überragenden Aufnahme, beim Überwerfen und bei einem Double, das immer wieder nicht fällt, wenn jemand aufholt oder ein Vorsprung schmilzt, am Ende eines Legs und eines Matches, bei einer Revanche, zu Beginn des Abends und spät in der Nacht. Bei [Gotcha](games.de.md#gotcha) sagt er immer etwas, wenn jemand einen anderen Spieler auf 0 zurückschickt, und wen es erwischt hat, der bekommt bei der nächsten Aufnahme etwas zu hören. Auch der Bot bekommt etwas ab, von einem, der selbst eine Maschine ist: wenn er hochfährt, wenn er trifft und danebenwirft, und wenn einer, der sich dir anpasst, aufdreht oder nachlässt. Auch die Uhr sieht er: Wer viel schneller wirft als sonst, bekommt etwas zu hören, und wer lange mit dem Dart in der Hand dasteht, auch. Gemessen wird jeder an seinem eigenen Tempo. Wirft niemand, obwohl jemand dran ist, fragt er nach. Wer einfach langsam ist, hört das an einem Abend nur einmal, denn dann kennt der Caller dein Tempo; wer immer wieder verschwindet, höchstens dreimal, mit Pausen dazwischen.
- **Er ist nie im Weg.** Ein Spruch füllt nur eine Stille: Dein nächster Dart beendet ihn sofort, die Punkte kommen zuerst, und vor einem Dart, der das Match gewinnen kann, schweigt er, in jedem Spiel: die ersten beiden Male, die ein Spieler in einem Leg so weit ist, und mit *Bei jeder Gelegenheit* nur das erste Mal. Danach redet er weiter, denn bis einer dieser Darts gewinnt, können es viele werden. Mit [*Ragebait*](#ragebait) schweigt er nie. Solange niemand wirft, spricht er aber zu Ende: Das Rausziehen der Darts beendet den Spruch nicht, und was der Nächste wissen muss, etwa „du brauchst 40“, kommt gleich danach. Ein Film mit einem eigenen Ton tritt an seine Stelle. Die Töne eines [Skins](skins.de.md) und die kurze Melodie einer [Überraschung](tricks.de.md) tun das nicht: Er spricht darüber weiter, und sie werden leiser, solange er spricht. War das Tablet kurz ohne WLAN, holt er nichts nach.
- **Er ist so fair, wie ihr ihn haben wollt.** Mit *Nett* wird niemand zweimal geneckt, ohne dass dazwischen etwas Nettes kommt, und nach mehreren schwachen Aufnahmen kommt etwas Freundliches. Mit *Frech* neckt er zweimal hintereinander und lässt dich dann einmal in Ruhe. Mit *Ohne Filter* hört das an einem schlechten Abend nicht auf, und ein freundliches Wort nach mehreren schwachen Aufnahmen ist eine seltene Überraschung. Mit beiden misst er eine schwache Aufnahme so, wie es auch zu Anfängern passt: alles, was weniger ist, als du sonst wirfst, und in einem Spiel ohne Punkte jede Aufnahme, die nichts bringt. Niemand hört mehr als zwei hintereinander, solange andere mitspielen, und auch wer führt, bekommt etwas ab. Kein Spruch kommt an einem Abend zweimal, solange noch andere seiner Art da sind; danach kommt zuerst der, den ihr am längsten nicht gehört habt.
- **Das Publikum macht mit:** Es raunt, klatscht oder macht „psst“, und ab und zu lacht es über einen Spruch. `call_sounds: false` lässt es weg, zusammen mit dem Jubel bei einer 180.

**Er moderiert auch den Abend.** Er begrüßt alle zum ersten Spiel und sagt an, wer gegen wen spielt und was daran besonders ist: eine Revanche, jemand, der immer gewinnt, oder zwei, die an deinem Board noch nie gegeneinander gespielt haben. Zwischen zwei Legs weiß er, wie das Match steht, und wer sich von weit hinten zurückkämpft, wird willkommen geheißen. Ist ein Match vorbei und beginnt niemand ein neues, fragt er nach einer Weile danach. Eine Pause ist noch kein Ende: Wer danach weiterspielt, wird wieder begrüßt, und erst nach einer Viertelstunde ohne Dart endet ein langer Abend mit einer [Siegerehrung](#die-siegerehrung) und einem „Gute Nacht“, oder sobald du auf der Spielerkarte *Neuer Abend* antippst. Jeder dieser Sätze kommt an einem Abend nur einmal, und gegen Ende eines Matches ist er so angespannt wie ihr: Er sagt weniger, und das leiser.

- **Jeder Abend hat eine Frage.** Am Anfang geht es um den Sieg vom letzten Mal: Wer hält Alex heute auf? Bis es jemandem gelingt, kommt er darauf zurück, und das Match, in dem es so weit ist, oder das Ende des Abends gibt die Antwort. Auch wer immer wieder gegen dieselbe Person verloren hat und endlich gewinnt, bekommt das zu hören, und wer zum ersten Mal an deinem Board spielt, wird eigens begrüßt.
- **Er erinnert sich an frühere Abende,** wenn zwei von euch schon gegeneinander gespielt haben: wer letzten Freitag gewonnen hat, wer fünfmal in Folge gegen dieselbe Person gewonnen hat und wer das gerade beendet hat, wie es zwischen euch steht und wie lange die höchste Aufnahme des Boards schon hält. Er sagt nur, was der [Trainingskalender](statistics.de.md#trainingskalender) und die Statistik belegen, bei *Ab und zu* höchstens dreimal an einem Abend, sonst höchstens fünfmal, und nie zweimal hintereinander. Wer das nicht hören möchte, hat einen Schalter, siehe [Was er sich merkt](#was-er-sich-merkt).
- **Witze wachsen.** Das erste Frühstück eines Abends wird erklärt, das nächste ist bei jemand anderem lustiger, und nach vielen 26ern hat die Küche wieder geöffnet. Wer am Ende damit gewinnt, bekommt auch den letzten Satz dazu.
- **Ein Bot wartet auf ihn:** Wirft in einem Leg der Bot zuerst, nimmt er einen kurzen Satz, und der Bot lässt ihm dafür bis zu sechs Sekunden Zeit, solange eine Anzeige offen ist, auf der man ihn sieht und hört. Mitten im Leg wartet der Bot bis zu vier Sekunden auf das Ende dessen, was der Caller zu deiner Aufnahme sagt, außer seine Pause ist kürzer als eine Sekunde. Wer selbst am Board steht, wartet auf niemanden.
- **Er kennt den Raum.** Gib dem Board auf der Seite seines Geräts in Home Assistant einen Bereich, etwa *Dartkeller*, und er begrüßt ihn beim Namen. Eine [aufgenommene Stimme](#eine-bessere-stimme) nimmt ihn mit den Namen der Spieler auf. Unter [Namen und Wörter](#namen-und-wörter) lässt er den Raum mit ✕ aus.

> „Guten Abend zusammen! Ich bin die Stimme, ihr seid das Programm.“

#### Die Siegerehrung

Nach mindestens drei Matches in mindestens 45 Minuten ruft er euch alle nach vorn, vom letzten Platz bis zum ersten. **Niemand geht ohne Preis nach Hause, und jeder Preis hat einen Grund, der stimmt:** die höchste Aufnahme des Tages, die meisten Frühstücke, die meisten Darts in der Wand, das Comeback, mit dem niemand gerechnet hat, oder der eine Dart, der gefehlt hat. Dann kürt er, wer gewonnen hat, sagt, was er gezählt hat, und wünscht eine gute Nacht. Sie kommt, wenn du innerhalb einer halben Stunde nach dem letzten Dart auf der Spielerkarte *Neuer Abend* antippst, oder von selbst nach einer Viertelstunde ohne Dart. Das gibt es einmal an einem Abend, und ein Spiel, das jemand beginnt, beendet es sofort. Er ruft nur Spieler mit einem Namen auf, und mindestens zwei. Wer ein Match mit *Spieler rausnehmen* verlassen hat, wird erst wieder aufgerufen, wenn er wieder mitspielt, als Sieger des Abends aber trotzdem genannt. Wer nur Nettes hören soll, hört auch hier nur Nettes. War ein Gast oder der Bot bei etwas besser als ihr alle, gibt es dafür keinen Preis, und einen Preis für etwas, das danebenging, bekommt niemand zweimal hintereinander oder direkt nach dem Spruch über ein verlorenes Match.

**Ein Turnier hat seine eigene,** gleich nach dem letzten Match, mit dem dritten, dem zweiten und dem ersten Platz. Ein Turnier auf mehreren Boards hat eine für alle, an dem Board, an dem es endet. Sie kommt auch, wenn jemand vor dem letzten Match oder mitten im Finale nach Hause muss und das Turnier damit entschieden ist. Wer schon weg ist, bekommt den Platz auf dem Treppchen und einen freundlichen Satz, wird aber nicht nach vorn gerufen. Startet Home Assistant gleich nach dem letzten Match neu, kommt sie, sobald es wieder läuft, außer jemand hat ein anderes Spiel begonnen oder eine halbe Stunde ist vorbei. Das Finale sagt er als solches an, und in einer Pause ab einer Minute schickt er euch etwas zu trinken holen; dauert sie mindestens drei Minuten, ruft er euch eine Minute vor dem Ende zurück. Wie lang die Pause ist, sagt die [*Turnierpause*](entities.de.md#turniere).

> „Der Preis für Innenarchitektur: Sam. Die Wand sieht jetzt ganz anders aus.“

Was er sagt, handelt vom Werfen, nie von dir. Wie viel davon du hören willst, steht in den Einstellungen des Callers unter **Sprüche**. Das Board merkt es sich für alle seine Bildschirme:

| Einstellung | Auswahl |
| --- | --- |
| Wie oft | *Nie*, *Ab und zu* (etwa bei jeder achten Aufnahme, die Vorgabe), *Oft* (etwa bei jeder fünften, mit *Frech* oder *Ohne Filter* bei jeder dritten) oder *Bei jeder Gelegenheit* (bei jeder zweiten oder dritten; mit *Frech* oder *Ohne Filter* bei mehr als jeder zweiten, unter Anfängern bei etwa zwei von dreien) |
| Wie frech | *Nett* (die Vorgabe) zwinkert und lobt. *Frech* neckt richtig, aber ohne Schimpfwörter. *Ohne Filter* ist für Erwachsene: Er flucht und lästert, und er fragt nach, bevor du es einschaltest. [*Ragebait*](#ragebait) geht noch weiter und fragt ebenfalls nach |
| Kinder spielen mit | Alle hören nur die netten Sprüche, und nur ein Administrator schaltet es wieder aus. Auch ein Backup, das du wiederherstellst, nimmt die Sperre nicht ab und macht den Caller nicht frecher, als er gerade ist |
| Nur Nettes für | Spieler, die von den Frechheiten verschont bleiben. Solange einer von ihnen mitspielt, flucht der Caller bei niemandem, auch nicht beim Bot. Was er allen sagt, etwa die gute Nacht, bleibt den ganzen Abend nett, sobald einer von ihnen gespielt hat |
| Was er sich merkt | Wie viele Abende er kennt, ob er von ihnen erzählt und über wen er nichts von früher sagt, siehe [unten](#was-er-sich-merkt) |
| Die Listen | Alle Sprüche, die bei deiner Einstellung vorkommen, nach Anlässen, jeder mit einem Schalter und einer Hörprobe, darunter die Gespräche mit dem [zweiten Kommentator](#der-zweite-kommentator). Von den frecheren steht nur da, wie viele es sind |

<img src="images/de/caller-sayings.png" alt="Die Sprüche des Callers in den Einstellungen des automatischen Dashboards: wie oft, von Nie bis Bei jeder Gelegenheit, wie frech, mit Nett, Frech und Ohne Filter und was jede Stufe bedeutet, der Schalter Kinder spielen mit, die Spieler, die nur Nettes hören, und die geschlossene Liste der Sprüche" width="520">

**Einen Spruch satt?** Das 👎 oben auf der Anzeigetafel erscheint für einige Sekunden, nachdem er etwas gesagt hat. Ein Tipp, und der Caller verstummt sofort und sagt diesen Spruch nie wieder, auf keinem Board; in der Liste schaltest du ihn wieder ein.

Mit `call_sayings: false` sagt ein einzelner Bildschirm keine, und mit `teasing: false` lässt er die neckenden weg. Eine [aufgenommene Stimme](#eine-bessere-stimme) sagt nur, was sie aufgenommen hat, statt zwei Stimmen zu mischen, und das Board wählt aus dem, was sie hat: Fehlen ihr die frecheren Sprüche, macht sie mit den netten weiter und wiederholt nach einer Weile lieber einen, als nichts zu sagen. Nimmt HomeDarts sie auf, sind die Sprüche dabei, die bei deiner Einstellung vorkommen; machst du den Caller später frecher, kommen die neuen von selbst, sobald niemand spielt, oder mit einem Tipp, wo die Stimme etwas kosten kann, und die Zahl der Zeichen steht daneben. Machst du ihn braver oder schaltest die Sprüche aus, bleiben die aufgenommenen da, damit niemand noch einmal auf sie wartet oder für sie bezahlt. Sprüche gibt es auf Deutsch, Englisch, Spanisch, Französisch und Niederländisch, jeweils in der Sprache geschrieben und nicht übersetzt.

#### Ragebait

**Für Erwachsene, die sich fertigmachen lassen wollen.** Er macht jeden runter, auch nach guten Aufnahmen, und flucht dabei. Es geht nur um das Werfen: nie um Aussehen, Herkunft, Familie oder sonst etwas.

- **Für heute Abend oder für immer.** Auf der Seite [Ton & Show](#ton-und-show) ist *Ragebait* eine Stimmung für den Abend: Er sagt bei jeder Aufnahme etwas, auch wenn die Sprüche auf *Nie* stehen oder für einen Bildschirm aus sind, und auch mit `teasing: false`. Dazu kommen die [Überraschungen](tricks.de.md) so oft wie bei *Party*, außer du hast sie ausgeschaltet. Bei den Sprüchen ist es die Stufe über *Ohne Filter*, so oft, wie du es dort gewählt hast, und ändert sonst nichts. Beide fragen vorher, ob das für alle im Raum in Ordnung ist.
- **Er verliert selbst die Nerven.** Er beginnt mit Verachtung, steigert sich mit jeder schwachen Aufnahme in seine Wut, und am Ende bricht er zusammen. Dann fängt er sich und beginnt von vorn.
- **Er zählt, was stimmt:** die Darts in der Wand, die Darts seit dem letzten Triple, deinen Durchschnitt. Über den Abend erzählt er Geschichten in mehreren Schritten und spielt Rollen, etwa einen Richter, ein Navi oder einen Flughafen. Die Geschichten, die Rollen und die Gespräche gibt es bisher nur auf Deutsch; auf Englisch, Spanisch, Französisch und Niederländisch gibt es die kurzen Sprüche.
- **Kinder gehen vor, und wer nur Nettes hören soll.** Solange jemand von ihnen mitspielt oder in einem Turnier auf das nächste Match wartet, lässt sich *Ragebait* nicht wählen, und die Seite sagt, warum. Ist es schon an, ruht es so lange. Mit Kindern ist alles so, wie du es eingestellt hast, und alle hören nur Nettes, oder bei *Nie* gar nichts. Spielt jemand aus *Nur Nettes für* mit, hört diese Person nur Nettes, und die anderen hören, was für das Haus eingestellt ist, ohne Schimpfwörter und so oft wie in dieser Stimmung, auch bei *Nie*.
- **Eine aufgenommene Stimme muss es erst lernen.** Fehlen ihr Sprüche davon, sagt die Seite, wie viele, und ein Administrator nimmt sie mit einem Tipp auf. Kann die Stimme etwas kosten, steht die Zahl der Zeichen auf dem Knopf, und vor diesem Tipp nimmt niemand etwas auf, auch wenn die Stimme Neues sonst von selbst aufnehmen darf. Danach kommt der Rest innerhalb deines Limits.

#### Der zweite Kommentator

> „Dein Tipp für dieses Spiel?“ „Jemand gewinnt.“ „Mutig.“ „Ich lege mich da fest.“

Der Moderator muss nicht allein sein. Ein Experte kann ihm antworten: sachlich, emotionslos, ein Vollprofi.

| Wann | Was du von ihm hörst |
| --- | --- |
| **Mitten im Leg** | Zu etwa jedem dritten Spruch gibt er einen trockenen Satz ab: „Rein rechnerisch: schade.“ Alle paar Minuten kommt statt eines Spruchs ein kurzes Gespräch der beiden |
| **Zwischen den Legs** und vor oder nach einem Match, bei der Siegerehrung und zur guten Nacht | Ein kurzes Gespräch statt eines Satzes des Moderators: in etwa zwei von drei Fällen, mit *Ab und zu* in einem von dreien |

Mit drei Anfängern am Board und frechen Sprüchen hörst du ihn so etwa alle drei Minuten, mit *Bei jeder Gelegenheit* alle zwei. Sind nur nette erlaubt, gibt es weniger Sprüche und damit auch weniger Antworten. **Er steht nie im Weg:** Nichts davon kommt zwischen einen Dart und seine Punkte oder vor einen Dart, der ein Leg gewinnen kann. Ist dein Name oder deine Zahl dran, kommt das anstelle einer Antwort, die noch nicht begonnen hat. Wer die Darts herauszieht, hört den Satz zu Ende, und der nächste Dart beendet ihn sofort, wie jeden anderen Spruch.

1. Der Moderator braucht eine Stimme, die [hier aufgenommen wurde](#eine-bessere-stimme), und zwar **Lebendig** oder als **Party**. Der Browser hat nur eine Stimme und unterhält sich deshalb mit niemandem.
2. Öffne als Administrator auf der Anzeigetafel **Menü → Ton & Show → Zweiter Kommentator** und wähle, wer ihm antwortet:

    | Wer antwortet | Was du hörst |
    | --- | --- |
    | **Eine zweite Stimme** | Zwei Stimmen, das klingt am besten. Du kannst jede Stimme nehmen, die du auch [aufnehmen](#eine-bessere-stimme) könntest, auch von einem anderen Anbieter, etwa Piper für den Experten und ElevenLabs für den Moderator |
    | **Der Moderator selbst** | Dieselbe Stimme, etwas langsamer und tiefer. So ist es, solange niemand gewählt hat |
    | **Niemand** | Keine Gespräche. Was aufgenommen ist, bleibt da |

3. Mit ElevenLabs steht unser Vorschlag ganz oben: der **Trockene Experte**. **Erfinden** hat seine Beschreibung schon parat, ElevenLabs macht daraus drei Stimmen, und du behältst eine. Was die drei zusammen zählen, steht vorher daneben.
4. Eine Stimme zu wählen kostet nichts. Danach sagt die Seite, wie viele Gespräche und Antworten du hören kannst und was die fehlenden zählen, für den Moderator und für die zweite Stimme. Erst der Tipp auf **Gespräche aufnehmen** bezahlt es, die Antworten zuerst, innerhalb deines [monatlichen Limits](#elevenlabs). Zwei Anbieter haben jeder ihr eigenes.

<img src="images/de/second-commentator.png" alt="Die Seite Zweiter Kommentator auf einem Handy. Oben ein Gespräch: Moderator, Und was sagt die Fachwelt? Experte, Der Dart muss in die Scheibe. Moderator, Das ist alles? Experte, Neun Jahre Studium. Darunter, wer dem Moderator antwortet: Gewählt ist eine zweite Stimme, der Trockene Experte, vor Der Moderator selbst und Niemand. Auswählen kostet nichts. 0 von 174 Gesprächen und Antworten sind zu hören, es fehlen noch 441 Ansagen, zusammen 11.261 Zeichen: 5.639 für den Moderator und 5.622 für die zweite Stimme. Die Knöpfe Gespräche aufnehmen (11.261 Zeichen), Limit und Andere Stimme aussuchen" width="380">

- **Die zweite Stimme sagt nur ihren eigenen Teil,** nie eine ganze Stimme: Alles zusammen sind das mit ElevenLabs auf Deutsch etwa 5.600 Zeichen, mit netteren Sprüchen weniger. Eine Stimme, die nichts kostet, etwa Piper, nimmt ihn von selbst auf, solange niemand spielt, oder sofort mit **Jetzt aufnehmen**. Dass der Moderator gerade nichts aufnehmen darf, etwa weil sein Limit erreicht ist, hält sie nicht auf.
- **Niemand hört ein halbes Gespräch.** Sobald beide Hälften da sind, kann es kommen. Hat der Moderator schon beide gesagt, antwortet er sich in jedem Gespräch weiter selbst, bis die zweite Stimme ihren ganzen Teil davon hat: Wer eine wählt, hört also kein Gespräch weniger. Bis dahin, und auf einem Bildschirm, dessen Stimme es nicht hat, sagt der Moderator, was er allein gesagt hätte. Eine Antwort, die niemand aufgenommen hat, fehlt einfach.
- **Es sind Sprüche wie die anderen:** *Wie oft* und *Wie frech* gelten auch für sie, ebenso Kinder, die Stimmung *Ruhig* und die Spieler, die nur Nettes hören, und ein Tipp auf 👎 verbannt das ganze Gespräch. Während der Experte antwortet, gilt der Tipp seiner Antwort. Mit *Ragebait* sagt er nichts Nettes. Ein Gespräch kommt höchstens einmal am Abend, und keines nach einem Leg von weniger als einer Minute oder während ein Bot auf seinen Wurf wartet. Antworten kommen nie zwei hintereinander, auf Fragen gibt er keine, und wieder von vorn beginnen sie erst, wenn du alle gehört hast. Auch die Liste der Sprüche hat sie, mit Schalter und Hörprobe.
- **Jede Stimme des Moderators hat ihre eigene zweite Stimme.** Hat eine andere Stimme in diesem Zuhause schon etwas von deren Teil aufgenommen, kommt das kostenlos mit.
- **Deine zweite Stimme geht,** etwa eine der *Default Voices* von ElevenLabs am 31. Dezember 2026? Die Seite sagt, bis wann sie noch etwas aufnehmen kann. Was da ist, bleibt und spricht weiter. Wählst du eine andere, hörst du die alte nicht mehr, und die neue muss ihren Teil aufnehmen; der Moderator behält seinen.
- **Auch aus den [Lautsprechern](speakers.de.md),** wenn beide Stimmen aufgenommen sind. Ein Lautsprecher, der jede Durchsage zu Ende spielt, etwa einer von Music Assistant, bekommt mitten im Leg keine Antworten, weil du sonst darauf warten müsstest. [Teilst](#eine-stimme-teilen) du die Stimme des Moderators, bleibt die zweite hier.

#### Was er sich merkt

> „Kim, letzten Freitag hast du gegen Alex verloren. Ich wollte es nicht erwähnen. Hoppla.“

Von früheren Abenden erzählt der Caller von Anfang an. In den Einstellungen änderst du das unter **Was er sich merkt**:

- **Von früheren Abenden erzählen** schaltet es für alle aus.
- **Nichts von früher über** lässt einzelne Spieler aus, an allen Boards im Haus. Ein Board, das in Home Assistant gerade deaktiviert ist, übernimmt das, sobald es wieder da ist; wen du in der Zeit wieder von der Liste nimmst, nimm auch dort herunter. Er sagt dann weder, wie ihre letzten Matches ausgingen, noch, dass sie den letzten Abend gewonnen haben, und erwähnt auch nie, dass er etwas auslässt. Die Preise und Witze von heute bleiben.
- **Frühere Abende vergessen** lässt ihn neu anfangen, auch das an allen Boards: Er erzählt nur noch von dem, was ab jetzt geschieht, und wer einmarschiert, ist für nichts von früher bekannt. Die aufgenommenen Sätze, die von einem früheren Abend erzählen, werden gelöscht. Das kann nur ein Administrator, und nichts bringt ihm die Abende zurück, auch keine ältere Sicherung. Der Kalender und die Statistik bleiben, wie sie sind.

Die Matches des letzten Jahres kennt er aus dem Trainingskalender, er erinnert sich also auch an Abende von vor dieser Version. Wo Kalender und Statistik nicht zusammenpassen, etwa weil den Namen vorher jemand anderes hatte, sagt er nichts. Spielt ihr an zwei Boards, erzählt er nur, was für beide zusammen stimmt. Jedes Board hat eigene Profile, also [benenne](entities.de.md#spieler-umbenennen-oder-zusammenführen-homedartsrename_player) oder lösche einen Spieler an beiden: Zwei Namen sind für ihn zwei Personen. Wen du [löschst](entities.de.md#spielerprofil-löschen-homedartsdelete_player), den vergisst er sofort, und wer später unter diesem Namen spielt, erbt nichts davon.

Wer jede Woche verliert, muss es nicht jede Woche hören: Hat er gesagt, wer letztes Mal gewonnen hat, wer wie oft in Folge gewonnen hat oder wie es steht, haben dieselben zwei danach zwei Abende Ruhe davon. Nur mit den netten Sprüchen, mit Kindern und bei Spielern, die er nicht neckt, zählt er nie jemandem die Niederlagen in Folge vor; mit Kindern und solchen Spielern sagt er auch nur, wie es steht, wenn es knapp ist.

Eine Stimme, die du vor dieser Version aufgenommen hast, sagt stattdessen, was sie schon immer gesagt hat, bis sie die neuen Sätze hat.

### Vor dem Match: der Einmarsch

Das erste Match eines Abends beginnt wie im Fernsehen. Hat der Moderator gesagt, wer spielt, ruft er einen nach dem anderen ans Board:

> *Ein Marsch, alle klatschen mit.* „Für diesen Namen habe ich mir den ganzen Tag die Stimme geschont.“ *Trommelwirbel.* „RUUUUBEN!“ *Die Band haut drauf, die Halle tobt.*

- **Ein eigener Satz,** und er stimmt: wer den letzten Abend gewonnen hat, wer heute vorne liegt, wer hier schon eine 180 geworfen hat, wer lange nicht da war und wer neu ist. Bei drei Spielern bekommen zwei einen, bei vieren einer; wer, entscheidet der Zufall, und die anderen laufen nur mit ihrem Namen ein. Der Bot wird als die Maschine angekündigt, die er ist. Kein Satz kommt an einem Abend zweimal, und *Wie frech* gilt auch hier.
- **Dann der Name.** Eine [Stimme von ElevenLabs](#elevenlabs) zieht ihn lang wie ein Hallensprecher, sobald ihr jemand etwas für den Abend erlaubt hat. Jede andere aufgenommene Stimme ruft den Namen, wie sie es immer tut, und wo einer Stimme der Name fehlt, lässt sie diesen Spieler aus. Ein Gast ohne Namen ist „Spieler 3“, wie auf der Anzeigetafel.
- **Und der [Spitzname](tricks.de.md#spitznamen), wenn jemand einen hat:** „RUUUUBEN! Der Teekessel!“ Die Stimme des Browsers sagt ihn, und eine aufgenommene Stimme dort, wo sie [Sätze mit euren Namen](#sätze-mit-euren-namen-am-stück) sagen darf; sonst steht der Name allein. Der Bot hat keinen.
- **Einmal am Abend,** bei zwei bis vier Spielern. Spielt später jemand Neues mit, läuft nur diese Person ein, und danach nennt der Moderator noch die Namen derer, die schon da sind. Wenn auf einer Party der Sieger stehen bleibt, spielt die Band also für alle genau einmal.
- **In einem [Turnier](#turniere)** werden auch alle einmal ausgerufen, vor ihrem ersten Match. Beginnen mehrere Boards im selben Moment, spielt der Marsch nur an einem, denn zwei wären bloß Lärm; an den anderen kommen die Namen ohne Spitznamen und nur mit dem Schlag der Band. Vor dem Finale gibt es einen zweiten Einmarsch, sobald der Moderator es angekündigt hat.
- **Heute zu lang?** Wirf. Der erste Dart beendet ihn sofort und zählt wie jeder andere. Ein Bot, der anfängt, wartet, bis alle eingelaufen sind, aber nur, solange ihn auch jemand hört, von einem Bildschirm mit eingeschaltetem Caller oder aus einem [Lautsprecher](speakers.de.md).

Er dauert etwa eine halbe Minute. Er gehört zu den Sprüchen: Wer dort *Nie* gewählt oder `call_sayings` oder `call_show` ausgeschaltet hat, beginnt mit „Game on!“. Das gilt auch für ein Board, dessen Moderator aus den [Lautsprechern im Raum](#lautsprecher-im-raum) spricht.

### Ein Geburtstag

Heute feiert jemand? Dann hat der Abend einen eigenen Moment, vor dem ersten Match, in dem diese Person mitspielt, und noch vor dem Einmarsch:

> „Moment noch, heute wird gefeiert! Alles Gute zum Geburtstag, Ruben!“ *Die Band spielt „For he's a jolly good fellow“, und die Halle klatscht mit.*

- **Tag und Monat,** nie ein Jahr. Sie stehen im Dialog des [Spitznamens](tricks.de.md#spitznamen), im neuen Spiel und im Menü der [Spielerkarte](cards.de.md#spielerkarte). Niemand wird danach gefragt: Wer sie leer lässt, hört nie ein Wort davon.
- **Heute feiern** ist der Schalter für eine Party an einem anderen Tag und für einen Gast ohne Namen. Am Tag selbst ausgeschaltet, passiert nichts. Kurz vor Mitternacht eingeschaltet, gilt er für die ganze Nacht, auch wenn das erste Match erst danach beginnt.
- **Ein kleiner Hut** sitzt auf jedem Bildschirm des Boards am Namen, den ganzen Abend, auch wenn es später als Mitternacht wird.
- **Noch ein Spruch** kommt bei der ersten guten Aufnahme danach und ein letzter, bevor der Moderator Gute Nacht sagt. Alles davon kommt am Tag genau einmal, egal wie viele Spiele ihr spielt und an welchem Board im Haus. Über das Alter macht er nie einen Witz, egal was bei *Wie frech* steht.
- **Zu lang?** Wirf. Der erste Dart beendet die Worte und das Lied.
- **Nur, was passt.** Das Lied gehört zu `call_show`: Ohne die Show, mit ausgeschalteten *großen Momenten*, solange an einem anderen Board des Turniers die Band spielt oder über Musik, die nicht vom Skin kommt, bleiben nur die Worte. Die Musik eines Skins macht Pause, solange die Band spielt. An einem *ruhigen* Abend, mit den Sprüchen auf *Nie* oder ohne `call_sayings`, sagt und spielt niemand etwas, und nur der Hut ist da.
- **Wer bei [*Nichts von früher über*](#was-er-sich-merkt) steht,** bekommt weder Worte noch Lied noch Hut.
- **Eine aufgenommene Stimme** hat diese Sprüche, sobald ihre [neuen Ansagen](#eine-bessere-stimme) aufgenommen sind. Bis dahin spielt die Band ohne sie.

Das Datum bleibt im Profil des Spielers in Home Assistant und in den [Backups](entities.de.md#board-sichern-homedartsbackup) des Boards, die es wiederherstellen müssen. Keine Entität hat es, kein Protokoll, keine Diagnose und keine geteilte Stimme; die Anzeigetafel weiß nur, wer heute Abend feiert. Leerst du das Feld oder löschst du den Spieler, ist es an jedem geladenen Board im Haus weg.

### Ein Foto eines Spielers

Ein Gesicht sagt schneller als ein Name, wer als Nächstes wirft. Ein Spieler kann ein Foto haben, und es erscheint überall, wo ein Bild eines Spielers erscheint: auf der Anzeigetafel und ihrer Tastatur, im neuen Spiel, in der Spielerkarte, im Turnier, wenn niemand spielt, und in jedem Skin, der Bilder zeigt.

1. Tippe im [neuen Spiel](cards.de.md#spielauswahl) auf den Spitznamen unter dem Namen, oder öffne *Profil bearbeiten* im Menü der [Spielerkarte](cards.de.md#spielerkarte).
2. Tippe auf **Foto auswählen**. Ein Handy bietet dort auch seine Kamera an. **Kamera benutzen** nimmt das Foto gleich im Dialog auf, etwa am Tablet an der Wand; das gibt es nur unter einer Adresse mit https, denn eine andere bekommt von Browsern keine Kamera.
3. Verschiebe, vergrößere und drehe das Foto, bis das Gesicht im Kreis ist, und tippe auf **Foto übernehmen**.

- **Groß, wo Platz ist.** Bei bis zu vier Spielern steht das Gesicht groß auf der Kachel des Spielers, neben oder über dem Namen, sodass man es von der Abwurflinie erkennt. Die Punkte behalten ihre Größe. Bei mehr Spielern, mit [großen Details](#große-details) und wo eine Kachel klein ist, steht es klein neben dem Namen. Das Bild einer [Person](statistics.de.md#spieler-und-personen) erscheint genauso.
- **In den großen Momenten.** Wer ein Leg oder das Match gewinnt oder eine 180 oder neun Marks wirft, ist groß im Konfetti zu sehen, neben der eigenen Kachel, sodass Name, Punkte und *Game shot* frei bleiben. Nur wenn du eine Punktzahl eintippst, ist sofort der Nächste dran: Dann liegt das Gesicht 2,8 Sekunden lang über dem Namen und dem neuen Stand dessen, der geworfen hat, und die Kachel des Nächsten bleibt frei. Der Sieger steht außerdem über den Worten des [zweiten Bildschirms](films.de.md#ein-zweiter-bildschirm), oben in der Matchstatistik und zwischen den Überraschungen, die sich verbeugen. Eine neue Bestleistung zeigt, wem sie gehört, und ein Turnier, wer als Nächstes spielt. Bei einem Bust oder einer Niederlage erscheint kein Gesicht.
- **Frag vorher,** bei einem Kind die Eltern. *Foto entfernen* nimmt es sofort weg, und das kann jeder, der das Board steuern darf, also auch, wer darauf zu sehen ist.
- **Ein Foto im ganzen Haus.** Es gehört zum Spieler, nicht zu einem Board oder einem Skin: Jedes Board zeigt es, es geht mit, wenn du [den Spieler umbenennst](entities.de.md#spieler-umbenennen-oder-zusammenführen-homedartsrename_player), und es ist weg, sobald jemand den Spieler an einem der Boards löscht. Werden aus zwei Spielern einer, gilt zuerst das Foto dessen, der bleibt. Wer in einem Spiel den Platz eines Spielers einnimmt, übernimmt das Foto nicht. Ein Spieler, der [mit einer Person verknüpft](statistics.de.md#spieler-und-personen) ist, zeigt das Foto statt des Bilds der Person.
- **Nur für Angemeldete.** Das Foto bleibt in deinem Home Assistant. Nur eine Seite, die dort angemeldet ist, bekommt es, und kein Browser speichert es auf dem Gerät. Es ist in keinem Bericht eines Abends, in keinem [Bild eines Streams](#stream-overlay), in keiner Datei, die du teilst, in keinem Export, keinem Protokoll und keiner Diagnose.
- **Nur das Gesicht.** Die Seite schickt ein kleines Quadrat von 400 × 400 Pixeln, und Home Assistant zeichnet es neu. So sind der Ort, die Zeit und das Handy weg, die in vielen Fotos versteckt sind.
- **In den Backups** von Home Assistant und in denen des [Boards](entities.de.md#board-sichern-homedartsbackup), die es wiederherstellen müssen. Ein Backup, das du wiederherstellst, gibt seine Fotos denen, die keines haben. Ein entferntes Foto bleibt also in den Backups von vorher und ist wieder da, sobald du eines davon wiederherstellst: Entferne es dann noch einmal.
- **Ein Gast ohne Namen** hat kein Foto, und ein Haus bewahrt höchstens 200 auf.

### Das Ende eines Matches: Stille und Sieg

Je näher ein Match seinem Ende kommt, desto weniger sagt der Caller, und wer es gewinnt, bekommt eine Show wie im Fernsehen:

- **Musik im letzten Drittel** des Legs, das das Match beenden kann: ein tiefer Ton und ein Ticken wie von einer Uhr. Sie beginnt, während niemand wirft, wird vor jedem Wort leise und bricht mitten im Ton ab, bevor der Dart kommt, der das Match gewinnen kann. Nach einer Minute wird sie von selbst leiser und geht, und in einem Leg kommt sie nur einmal.
- **Dann nichts.** Nach einem Moment Stille flüstert der Caller nur noch, was übrig ist: „40.“ Sobald ein Dart ein Leg gewinnen kann, reicht „Alex, 40“, und je spannender das Match ist, desto länger wartet er vor „Game on!“.
- **Der Sieg:** ein Schlag auf die Pauke, „Game shot, und das Match!“, alle springen auf, der Name, und die Band spielt. Das nächste Match beendet das, und wenn du den letzten Dart zurücknimmst oder korrigierst, ist es sofort still.
- **Wie groß der Sieg wird,** hängt vom Abend ab. Das erste Match, das jemand heute gewinnt, ein Finale und eine Aufholjagd bekommen alles, 17 Sekunden, ebenso ein Match, das ins entscheidende Leg geht, sobald vier Siege weniger bekommen haben. Die anderen bekommen etwa 8 Sekunden, und ab dem vierten solchen Match hintereinander zwischen denselben Leuten etwa 4. Die Band hat drei Stücke und spielt nie zweimal hintereinander dasselbe.
- **Ein Leg auf dem Weg dorthin** bekommt Applaus. Für den Bot jubelt niemand, und wer allein spielt, hat kein Publikum.

Das geht mit der Stimme des Browsers und mit jedem Voice-Pack, in jedem Spiel. Ein Film oder ein Skin mit einem eigenen Ton tritt an die Stelle des Siegs. Solange ein Skin eigene Musik spielt, bleibt die von HomeDarts weg, das Ticken genauso wie der Marsch und die Band, denn beides zugleich wäre bloß Lärm. Ein Skin kann auch [Musik für den ganzen Abend](skins.de.md#musik) mitbringen, die all das übernimmt: Sie begleitet alle beim Einmarsch, wird zum Ende eines Legs hin voller und feiert den Sieger. Wer [jeden Dart, den Weg oder das Ziel](#für-blinde-und-sehbehinderte-spieler) hören will, behält die ganzen Sätze und hat keine Musik unter dem Spiel und beim Einmarsch keinen Marsch, damit nichts zu spät kommt. Ein altes Tablet mit wenig Speicher, ein Fernseher, der die Anzeigetafel über Cast bekommt, und ein Browser, der Daten spart, lassen die Musik unter dem Spiel weg.

**Lieber ganze Sätze?** Manche hören bis zum letzten Dart gern „Alex, du brauchst 40“. Schalte *Ganze Sätze* ein, auf der Seite [Ton & Show](#ton-und-show) unter **Ansagen**, oder in den Optionen des Callers im Editor der Karte und in den Einstellungen des automatischen Dashboards: `call_sentences: true`. Einmarsch, Musik, Stille und Sieg bleiben, und vor dem Dart, der das Match gewinnen kann, flüstert er weiterhin. Nur vor einem Bot, der sofort wirft, sagt er weniger, weil für mehr keine Zeit ist.

**Nur die Ansagen, bitte?** Schalte *Das Match als Show* in den Optionen des Callers im Editor der Karte aus, oder beim automatischen Dashboard in seinen Einstellungen, *Ansicht Anzeigetafel*: `call_show: false`. Ohne die Ergebnisse, `call_results: false`, gibt es auch keine Show. Alles ist so laut wie der Caller, nach `caller_volume`, und endet, wenn du ihn stumm schaltest oder das Dashboard bearbeitest. Die Sprüche und das Publikum nach einer 180 haben eigene Schalter, `call_sayings` und `call_sounds`.

Keine Band und kein Publikum wurde dafür aufgenommen: HomeDarts macht jeden Klang selbst, aus Formeln. Wie spannend ein Match ist, von 0 bis 4, steht im Attribut [`tension`](entities.de.md) des Trainingsspiels, damit auch ein Licht dem folgen kann.

### Der Abend als Sportbericht

> „Alex dreht den Abend! Drei Siege lag Alex zurück, und am Ende ganz oben.“

Sobald der Moderator gute Nacht gesagt hat, oder 15 Minuten nach dem letzten Dart, steht auf der Anzeigetafel und in der [Spielerkarte](cards.de.md#spielerkarte) eine Taste: **Der Abend als Sportbericht**. Dahinter wartet etwa eine Minute zum Lesen und zum Hören, wie nach einem Spiel im Fernsehen: die Schlagzeile, die Geschichte des Abends, der schönste Moment, was der trockene Experte dazu meint, wie es ausging und was fürs nächste Mal offen bleibt. Der Bericht kommt nur, wenn ihr tippt, und mit dem ersten Dart des nächsten Abends geht die Taste.

- **Alles darin stimmt.** HomeDarts erzählt nur, was es heute Abend gezählt hat, und was es nicht belegen kann, steht nicht darin. In jeder Sprache gibt es 171 Sätze, von uns geschrieben, also geht nichts an eine KI, die Texte schreibt.
- **Wer verloren hat, wird nie ausgelacht.** Geneckt wird höchstens, wer gewonnen hat, und nur mit den netten Sprüchen auch das nicht. Wie frech der Bericht sein darf, richtet sich nach dem [Caller](#mehr-als-zahlen-sprüche): Mit Kindern, oder wenn jemand mitspielt, der nur Nettes hört, ist jeder Satz nett, und geflucht wird nur, wo er das auch darf.
- **Anhören:** Der [Caller](#der-caller) des Boards liest den Bericht vor, mit Band, Publikum und einem Lacher hinter dem Satz des Experten, der die Stimme des [zweiten Kommentators](#der-zweite-kommentator) hat, wo es einen gibt. Er kommt aus den [Lautsprechern](speakers.de.md), wo der Caller dort spricht, sonst aus dem Gerät in deiner Hand. Der nächste Tipp oder der nächste Dart beendet ihn, und der Dart schließt auch die Seite.
- **Wer ihn als Erstes anhört, lässt ihn aufnehmen,** das dauert ein paar Sekunden. Mit [Piper](#eine-neue-stimme-gleich-in-den-einstellungen) kostet das nichts. Bei einer Stimme, die etwas kostet, etwa einer von ElevenLabs, steht am Knopf, wie viele Zeichen es sind, meist 500 bis 700. Nur ein Tipp von jemandem, der auch [Hausregeln](#hausregeln) schreiben darf, verbraucht sie, und sie zählen im monatlichen Limit der Stimme. Würde es inzwischen mehr kosten, wird nichts aufgenommen, und am Knopf steht der neue Preis. Danach läuft der Bericht, so oft ihr wollt, und nach einem weiteren Match wird nur neu gesprochen, was neu darin ist. Eine solche Stimme bekommt jeden Abschnitt als einen Text, mit den Namen darin.
- **Ohne eine Stimme, die neue Sätze sagt,** etwa bei einem Pack aus fertigen Aufnahmen, liest die Stimme des Geräts den Bericht vor. Das tut sie auch, solange das monatliche Limit aufgebraucht ist.
- **Verschicken:** Hat jemand den Bericht angehört, schickt ihn das Menü deines Handys an alle, die nicht dabei waren, als ein mp3 von etwa einer Minute, in dessen Titel steht, dass eine KI-Stimme spricht. HomeDarts fragt vorher, ob das für alle in Ordnung ist, deren Namen darin vorkommen. Hat ein Browser kein solches Menü, wie die meisten am Computer oder ohne https, speichert der Knopf die Datei. Beim Bericht von einem Abend mit Kindern gibt es den Knopf nicht, auch später nicht.
- **Was du damit darfst, entscheidet die Stimme,** und die Seite sagt es, bevor du etwas verschickst: Mit einer der freien Stimmen von Piper, also *thorsten_emotional*, *cori*, *ljspeech*, *davefx*, *siwis*, *pim* und *ronnie*, wie beim [Teilen einer Stimme](#eine-stimme-teilen), oder mit ElevenLabs in einem bezahlten Tarif darf der Bericht an alle. Ohne bezahlten Tarif will ElevenLabs seinen Namen im Titel, und niemand darf damit Geld verdienen. Mit jeder anderen Stimme speichert die Seite die Datei nur, denn das weiß allein der Anbieter der Stimme. Band und Publikum sind von uns, und Musik von euch ist nie darin.
- **Ein Abend** braucht ein beendetes Match, auch ein unentschiedenes, und zwei Leute mit Namen. Ein [Turnier](#turniere) hat einen eigenen Bericht mit dem Podest, an jedem Board, das dabei war.
- **Nichts im Bericht über** jemanden: Wer nicht darin vorkommen will, wird unter **Menü**, **Ton & Show**, **Sprüche** bei **Was er sich merkt** ausgewählt, für alle Boards im Haus. Dann fehlt alles über diese Person, auch das, was verraten würde, dass jemand fehlt, und wenn sie den Abend gewonnen hat, gibt es keinen Bericht.
- **HomeDarts behält die Berichte der letzten fünf Abende eines Boards, 30 Tage lang,** in jeder Sprache, in der jemand einen geöffnet hat. Sie stehen unter dem neuesten, mit ihrem Ton, wo ihn jemand angehört hat. Ein Bericht verschwindet sofort und mit seinem Ton, wenn jemand darin gelöscht oder umbenannt wird, wenn jemand nicht mehr darin stehen will, dann auch mit jedem Satz, in dem eine Stimme den Namen für einen Bericht gesagt hat, und wenn ein Administrator den Caller die früheren Abende vergessen lässt.

### Lautsprecher im Raum

Der Caller, das Publikum, die Filme und die Geräusche eines Skins können auch aus den Lautsprechern kommen, die Home Assistant kennt, etwa einem HomePod, einem Sonos oder einem Chromecast: Wähle sie unter **Lautsprecher**, auf der Seite [Ton & Show](#ton-und-show) oder in den Einstellungen des Callers. Ein Test dort misst, wie spät ein Lautsprecher ist, und was von ihm zu spät käme, bleibt am Bildschirm. [Der Ton aus deinen Lautsprechern](speakers.de.md) zeigt jeden Schritt, und wie spät welche Art von Lautsprecher ist.

### Für blinde und sehbehinderte Spieler

Drei Optionen machen das Board spielbar, ohne es zu sehen: Der Caller sagt jeden Dart an, wohin ein Checkout geht und worauf du als Nächstes zielst. Sie sind anfangs aus. Schalte sie in den Caller-Optionen im Editor der Karte ein, oder beim automatischen Dashboard in seinen Einstellungen, *Ansicht Anzeigetafel*:

```yaml
type: custom:homedarts-scoreboard-card
caller: true
call_darts: bed
call_route: true
call_target: true
```

- `call_darts: bed`: Jeden Dart, sobald er steckt, in jedem Spiel, mit seinem Feld: „Triple 20“, „Doppel 16“, „Single 5“, „25“, „Bull“ für das Bullseye oder „Fehlwurf“. `call_darts: score` sagt stattdessen seine Punkte, etwa „60“ oder „50“. Eine Stimme, die du früher aufgenommen hast, sagt bei einem Single „5“, bis sie ihre [neuen Ansagen](#eine-bessere-stimme) hat. Ein Dart, den du korrigierst, wird noch einmal angesagt. Einen, der beim Ausbullen für niemanden zählt, sagt er nicht an.
- `call_route: true`: In X01, im Checkout-Training, im 121-Checkout und in Catch 40: den Weg eines Checkouts nach dem, was der Spieler braucht, etwa „Triple 19, Doppel 12“, und nach jedem Dart, der für die übrigen Darts einen anderen Checkout lässt, den Rest und das Feld, das als Nächstes kommt: „62: Triple 10“.
- `call_target: true`: In Around the Clock, im Doppeltraining und im Singles-Training, in Bob's 27, in der JDC Challenge und in den Partyspielen mit einem Ziel, etwa Shanghai, Halve-It, Bermuda, Round the World, Golf und Baseball: das nächste Ziel, etwa „Ziel: Doppel 16“, „Ziel: Beliebiges Double“ oder „Ziel: Bull“, sobald es weitergeht und immer dann, wenn ein Spieler an der Reihe ist. Ein Ziel, das mit dem letzten Dart einer Aufnahme weitergeht, sagt er, wenn die nächste Aufnahme beginnt.

Eine Aufnahme von Sam bei 81 in einem Match, mit allen dreien:

| Am Board | Der Caller sagt |
| --- | --- |
| Sam ist dran | „Sam, du brauchst 81“, „Triple 19, Doppel 12“ |
| Der erste Dart in die Single 19 | „19“, „62: Triple 10“ |
| Der zweite Dart in die Triple 10 | „Triple 10“, „32: Doppel 16“ |
| Der dritte Dart in die Doppel 16 | „Doppel 16“, „Game shot, und das erste Leg, Sam!“ |
| Die Darts sind gezogen | „Alex beginnt. Game on!“ |

Wer wirft, ohne das Ende abzuwarten, verpasst nichts, was zählt: Der Caller bricht ab, der nächste Dart wird sofort angesagt und die Aufnahme an ihrem Ende. Steckt der letzte Dart einer Aufnahme, während der Caller noch spricht oder höchstens zweieinhalb Sekunden nach dem Dart davor, hörst du sofort, was die Aufnahme gebracht hat, ohne diesen Dart.

Die Aufnahmen des Bots bekommen die Darts, aber keinen Weg und kein Ziel. Mit einem [Voice-Pack](#voice-packs) spielen die Darts, Wege und Ziele die Dateien ihrer Felder, und die Stimme des Browsers sagt eine Ansage, für die dem Pack eine Datei fehlt.

### Eine bessere Stimme

Du willst nichts bezahlen? [Eine kostenlose Stimme für deinen Caller](free-voice.de.md) zeigt dir zwei Wege Schritt für Schritt.

Die Stimme des Browsers klingt auf jedem Gerät anders und auf vielen wie ein Roboter, etwa auf einem kleinen PC mit Linux; die App von Home Assistant auf Android hat gar keine. Home Assistant kann jede Ansage einmal mit einer Stimme einsprechen, die wie ein Mensch klingt, und der Caller spielt diese Aufnahmen von da an auf jedem Bildschirm ab:

1. Öffne die Einstellungen des Callers: beim [automatischen Dashboard](cards.de.md#automatisches-dashboard) der Stift oben rechts, dann **Ansicht Anzeigetafel**; bei einer eigenen Karte ihr Editor, dann **Caller-Optionen**.
2. Tippe unter **Stimme** auf **Bessere Stimme aufnehmen**. Du siehst, welche Sprachausgaben Home Assistant hat. Eine davon ist offen, und ein Tipp auf einen anderen Namen öffnet diese. Wähl eine Stimme deiner Sprache und [wie sie rufen soll](#stimmungen-und-party), und hör mit **Anhören** eine Probe.
3. Tippe auf **Diese Stimme aufnehmen** und speichere. Es dauert ein paar Minuten und läuft weiter, wenn du die Seite schließt. Die wichtigsten Ansagen kommen zuerst, die Stimme spricht also von der ersten Minute an, und was ihr bis dahin fehlt, sagt die Stimme des Browsers.

<img src="images/de/caller-voice.png" alt="Die Stimme des Callers in den Einstellungen des automatischen Dashboards: Unter Bessere Stimme aufnehmen stehen Sachlich, Lebendig und Party, darunter Piper, das zu Hause spricht, mit einer Stimme, die Stimmungen kennt, den Knöpfen Anhören und Diese Stimme aufnehmen und dem Wort Mehr, hinter dem die Stimmungen stehen" width="480">

- **Noch keine Sprachausgabe?** Die Einstellungen zeigen die zwei Wege zu einer: [Piper](https://www.home-assistant.io/integrations/piper/) ist kostenlos und spricht bei dir zu Hause, [Home Assistant Cloud](https://www.nabucasa.com/) ist ein Abo mit den natürlichsten Stimmen.
- **Die Namen deiner Spieler** gehören zur Aufnahme, sodass „Alex, du brauchst 40“ eine Stimme ist. Ein neuer Spieler wird aufgenommen, sobald sein erstes Spiel beginnt, und die erste Ansage mit seinem Namen wartet einen Moment darauf; eine Ansage, die vor der Aufnahme kommt, lässt den Namen weg. Das tut auch jede Ansage für einen Gast, dessen Name nicht aufgenommen ist, auch „du brauchst 79“: Damit du ihn hörst, wähle in den Einstellungen der [Lautsprecher](speakers.de.md#stimme-lautstärke-und-ruhezeit) unter *Stimme für alles, was der aufgenommenen fehlt* eine Sprachausgabe, oder [sprich den Namen selbst ein](#deine-eigene-stimme). Ein umbenannter Spieler wird neu aufgenommen, und der Name eines gelöschten verschwindet. Namen sind persönlich: Nur die Sprachausgabe, die du für diese Stimme gewählt hast, bekommt sie je, und die Einstellungen sagen, ob sie zu Hause oder im Internet spricht. Die Hörprobe einer Sprachausgabe im Internet hat einen erfundenen Namen.
- **Ein Name klingt wie das, was neben ihm steht.** Eine Stimme mit [Stimmungen](#stimmungen-und-party) spricht jeden Namen in bis zu sieben Tonlagen: ruhig in „Alex, du brauchst 40“, laut in „Game shot, und das Leg, Alex!“, geflüstert vor dem letzten Dart, und jeweils so, wie der Satz nach dem Namen weitergeht oder mit ihm endet. Das sind einmal etwa 60 Zeichen mehr für einen Spieler. Eine neue Stimme spricht erst jeden Namen einmal, dann die Punkte und Ansagen und erst danach die anderen Tonlagen, zuerst die der Spieler, die gerade spielen. Eine Stimme, die du schon aufgenommen hast, bekommt nur, was ihr fehlt: eine zu Hause von selbst, jede andere so, wie du es erlaubt hast, oder mit einem Tipp, und die Einstellungen sagen, wie viele Zeichen das sind.
- **Der Bot hat in jedem Match einen eigenen Namen,** etwa *Elias (Bot)*, und der Caller sagt „Elias“. Aufgenommen wird dieser Name, wenn das Match beginnt, wie der eines neuen Spielers und nach derselben Regel: Eine Stimme zu Hause macht das von selbst, jede andere so weit, wie du es für die Namen neuer Spieler erlaubt hast. Ein Name, der schon da ist, kommt in einem späteren Match wieder und kostet nichts. Deine Gäste gehen vor: Der Bot bekommt keinen neuen Namen mehr, wenn das Limit nur noch für ihre reicht, und solange du kein Limit gesetzt hast, bekommt er seinen nur in einem Ton, etwa 5 Zeichen. Alle vierzig Namen zählen bei einer Stimme von ElevenLabs mit Stimmungen etwa 2.700 Zeichen, bei **Party** 3.500; wer sie alle auf einmal will, tippt neben der Stimme auf **Namen des Bots aufnehmen** oder setzt vor dem Aufnehmen einer neuen den Haken dafür. Solange ein Name fehlt, lässt der Caller ihn weg, wie in „Game shot, und das Match“, oder sagt „der Bot“, wo sonst niemand wüsste, wer führt.
- **Bricht eine Aufnahme ab,** etwa weil die Sprachausgabe endet oder Home Assistant neu startet, bleibt, was da ist, und spricht. Eine Stimme zu Hause bekommt den Rest von selbst, während niemand spielt, und ebenso eine, die [innerhalb eines Limits wächst](#elevenlabs), jede andere mit einem Tipp auf **… neue Ansagen aufnehmen**. Bricht der Name eines neuen Spielers ab, etwa wegen eines weiteren Gasts, geht er von selbst weiter.
- **Eigene Dateien bleiben.** Leg deine eigene `180.mp3` in eine aufgenommene Stimme, und keine Aufnahme, kein Update und keine andere Auswahl ersetzt sie je. Die Einstellungen sagen, wie viele es sind. Eine Aufnahme aus der Zeit vor Version 2.21 hat sich nicht gemerkt, was sie selbst aufgenommen hat: Was sie ersetzt, liegt im versteckten Ordner `.before` der Stimme, falls etwas von dir dabei ist.
- **Wer aufnehmen darf:** Administratoren. Alle anderen wählen unter den Stimmen, die da sind, und hören sie an.
- **Neue Ansagen einer späteren Version** kommen nach dem Update von selbst in deine Aufnahme, während niemand spielt, und ebenso eine Ansage, die seitdem bessere Worte hat. **… neue Ansagen aufnehmen** neben einer Stimme erledigt es sofort. Eine Stimme, für die der Anbieter etwas verlangen kann, wartet auf diesen Tipp, außer du lässt sie [innerhalb eines Limits wachsen](#elevenlabs), und die Einstellungen sagen, bei welcher Stimme das so sein kann. Ein Pack, das die Aktion aufgenommen hat, hat keine Namen und bekommt auch keine, denn niemand hat seine Sprachausgabe dafür gewählt; nimm hier eine Stimme auf, um sie zu haben.
- **Misslingt ein Satz,** wartet HomeDarts einen Moment und fragt noch einmal. Eine Stimme, für die der Anbieter etwas verlangen kann, wartet danach einen halben Tag, oder bis du wieder tippst, und was misslang, zählt mit, denn auch dafür kann der Anbieter etwas verlangen.

### Stimmungen und Party

Eine Stimme, die eine 180 wie die Uhrzeit ansagt, macht keinen Spaß. Deshalb hat jede Ansage eine Stimmung: Eine 180 ist ein Schrei, Überwerfen nervt, und bei einer 26 zieht er dich auf. **So soll er rufen** entscheidet, wie viel davon die Aufnahme bekommt:

| Auswahl | Was du hörst |
| --- | --- |
| **Sachlich** | Jede Ansage gleich, wie ein Schiedsrichter sie sagt |
| **Lebendig** | Die großen Momente haben ihre Stimmung, und 180, 140, 100, Überworfen, keine Punkte, ein Leg und das Match gibt es in zwei oder drei Fassungen, damit keine 180 klingt wie die davor |
| **Party** | All das, und auch jede andere Ansage hat etwas mehr |

Wie gut das gelingt, hängt von der Stimme ab. Eine Stimme mit Stimmungen hat unter **Mehr** für jede einen Knopf, hör sie dir also vor der Aufnahme an:

- **Piper**, kostenlos und zu Hause, hat eine deutsche Stimme mit sieben Stimmungen, *thorsten_emotional*, und eine englische, *semaine*, deren vier Stimmungen vier Menschen sind. Sie stehen in der Liste vorn. Fehlen sie bei dir, aktualisiere Piper.
- **Home Assistant Cloud** hat auf Deutsch einen fröhlichen Conrad und auf Englisch viele Stimmen, die schreien, flüstern und murren, etwa Aria.
- **ElevenLabs** spielt jede Stimmung und spricht im Internet: siehe [unten](#elevenlabs).
- **Google Gemini** spielt jede Stimmung, ab Home Assistant 2026.12. Ohne Abo spricht es aber nur wenige Sätze am Tag, viel weniger, als eine Aufnahme hat.
- **Jede andere Stimme** ruft dort etwas lebhafter, wo ein Ausrufezeichen steht, und hat trotzdem alle Fassungen.

Nimmst du dieselbe Stimme mit einer anderen Auswahl auf, ändert das ihre Aufnahme. Eine aus der Zeit vor Version 2.21 bekommt die Fassungen von selbst, ihre Stimmungen aber erst, wenn du die Stimme noch einmal aufnimmst: Bis dahin spricht sie wie immer.

Was mit welcher Stimme und in welcher Stimmung aufgenommen wurde, steht in `recipe.json` neben den Sounds, damit die Stimme später genauso ergänzt werden kann. Namen von Spielern und Schlüssel stehen dort nicht.

### ElevenLabs

[ElevenLabs](https://elevenlabs.io/) hat Stimmen, die schauspielern. Das ist ein Dienst im Internet mit einem kostenlosen Konto von 10.000 Zeichen im Monat. Wie viel eine ganze Stimme zählt, hängt von **So soll er rufen** ab und davon, wie frech seine [Sprüche](#mehr-als-zahlen-sprüche) sein dürfen; auf Deutsch sind es etwa:

| Was er sagt | Zeichen |
| --- | --- |
| **Sachlich**, nur was ein Schiedsrichter sagt | 5.200 |
| **Lebendig**, ohne Sprüche | 8.500 |
| mit den netten Sprüchen | 32.000 |
| auch mit den frechen | 45.500 |
| ohne Filter | 60.000 |
| mit Ragebait | 89.000 |
| **Party** statt **Lebendig**, dazu | 2.800 |
| Die netten Gespräche und Antworten eines zweiten Kommentators, dazu | 5.900 |
| die netten und die frechen | 9.500 |
| auch die ohne Filter | 11.700 |
| alle, auch die von Ragebait | 13.400 |

Namen zählt die Tabelle nicht mit: Jeder eurer Spieler kommt einmal mit etwa 75 Zeichen dazu, mit **Party** mit etwa 90. Und ohne Sprüche sind es bei **Party** nur etwa 850 mehr.

Die Gespräche und Antworten sind die mit dem [zweiten Kommentator](#der-zweite-kommentator). Etwa die Hälfte ihrer Zeichen gehört dem Moderator, der Rest der zweiten Stimme, die sonst nichts sagt. Mit **Party** sind es bis zu ein Zehntel mehr. Bei einer Stimme, die etwas kosten kann, kommen sie nie von selbst, und keine andere Zahl enthält sie: Die Seite **Zweiter Kommentator** sagt, wie viele Zeichen beide Hälften zählen, und nimmt sie mit einem Tipp auf.

Die Zeichen eines kostenlosen Kontos reichen also im ersten Monat für die Namen, alle Punkte und die ersten Sprüche, und in den Monaten danach für den Rest. Genau zählen es die Einstellungen, bevor du aufnimmst, für deine Sprache und deine Wahl. Mit einem kostenlosen Konto geht aber nicht jede Stimme von ElevenLabs:

| Stimmen | Mit einem kostenlosen Konto |
| --- | --- |
| Deine eigenen, die *Voice Design* aus einer Beschreibung macht | [Drei Stück](https://elevenlabs.io/docs/overview/administration/billing). Sie sollten auch hier sprechen, ausprobiert hat es aber noch niemand: Du weißt es [nach dem ersten Anhören](free-voice.de.md#geht-das-wirklich-kostenlos) |
| Die *Default Voices*, die ElevenLabs jedem Konto gegeben hat | Nur in einem Konto aus der Zeit [vor März 2026](https://elevenlabs.io/docs/help-center/product/voices/my-voices/what-are-default-voices), und nur [bis zum 31. Dezember 2026](https://elevenlabs.io/docs/overview/capabilities/voices): Dann schaltet ElevenLabs sie ab, auch mit einem Abo |
| Die Bibliothek (*Voice Library*) | Nein, [sie brauchen ein bezahltes Abo](https://elevenlabs.io/docs/overview/capabilities/voices) |
| Eine geklonte echte Stimme | Nein, [erst ab dem Abo *Starter*](https://elevenlabs.io/docs/overview/administration/billing) |

1. Ein neues kostenloses Konto hat noch keine Stimme, und so kann Home Assistant es nicht verbinden: Leg zuerst bei ElevenLabs mit *Voice Design* eine an. Tippe dann unter **Bessere Stimme aufnehmen** auf **Mit ElevenLabs verbinden**. Das öffnet die Einrichtung der [eigenen Integration von Home Assistant](https://www.home-assistant.io/integrations/elevenlabs), die nach einem API-Schlüssel fragt.
2. Lege den Schlüssel bei ElevenLabs an, unter *Developers*, *API Keys*, mit den Rechten für *Text to Speech*, *Speech to Text*, *Voices* und *Models*, und für *User*, damit die Einstellungen sagen können, wie viele Zeichen du noch hast, und HomeDarts weiß, wann dein Monat endet. Du kannst dem Schlüssel dort auch ein Limit geben. Er bleibt bei Home Assistant: HomeDarts sieht ihn nie.
3. Geh zurück zu den Einstellungen. Die Stimmen stehen von selbst da, die für Ansager zuerst. Mit **Anhören** hörst du eine, und ihre Stimmungen stehen unter **Mehr**. Eine Stimme, die du später anlegst, erscheint, sobald du in Home Assistant die Integration *ElevenLabs* neu geladen hast.
4. Setz das Limit: wie viele Zeichen ElevenLabs im Monat höchstens zählen darf. Tippe dann auf **Diese Stimme aufnehmen**. Passt nicht die ganze Stimme in diesen Monat, fragen die Einstellungen zuerst, ob der Rest jeden Monat von selbst kommt. Passt alles, wartet auf einen Tipp, was später dazukommt, außer du erlaubst es unter **Mehr**.

- **Bevor etwas verbraucht wird,** sagen die Einstellungen über dem Knopf, wie viele Zeichen noch aufzunehmen sind, wie viele davon in den Monat passen, was dein Limit und dein Konto noch hergeben und was später zählt. Direkt über dem Knopf steht auch, ob die Namen deiner Spieler dabei an einen Anbieter im Internet gehen. Wie gezählt wird, das günstigere Modell und die Namen des Bots stehen unter **Mehr**. Eine Stimme, die zum Teil schon da ist, zählt nur, was ihr fehlt. Das günstigere Modell, *Turbo*, zählt die Hälfte. Manche älteren Stimmen aus der Bibliothek von ElevenLabs zählen mehr, weil ihre Besitzer das so wollen: Die Liste sagt es bei ihnen dazu, etwa *zum Preis von 200 %*, und die Zahlen und das Limit rechnen damit. Wo HomeDarts von niemandem erfährt, was eine Stimme kostet, zählt jedes ihrer Zeichen zehnfach für das Limit, bis ElevenLabs es sagt, und die Einstellungen weisen vor dem Tipp darauf hin. Eine Aufnahme kann dann früh pausieren und sagt dir, warum: Nimm später noch einmal auf, ein höheres Limit brauchst du nicht.
- <a id="was-auf-dem-knopf-steht"></a>**Du bezahlst, was auf dem Knopf steht.** Bei deinem Tipp fragt HomeDarts zuerst dein Konto bei ElevenLabs, was ein Zeichen mit dieser Stimme und diesem Modell gerade kostet; das ist kostenlos. Kommt dabei mehr heraus, als auf dem Knopf stand, wird nichts aufgenommen: Der Knopf bekommt die neue Zahl, und du entscheidest noch einmal. Zeigen erst die Antworten von ElevenLabs, dass die Stimme mehr kostet, pausiert die Aufnahme, sobald die Zahl aufgebraucht ist, die du gesehen hast, und der Rest wartet auf einen weiteren Tipp, auch nach einem Neustart. Darüber hinaus gehen kann nur der letzte Satz, und was scheitert, ohne dass ElevenLabs sagt, was es gekostet hat: Diesen Satz versucht HomeDarts noch einmal und zählt beide Versuche bei deinem Monatslimit mit, falls ElevenLabs das auch tut. Das gilt für eine neue Stimme, neue Ansagen, Namen, Gespräche, [Sätze](#sätze-mit-euren-namen-am-stück) und [Hausregeln](#hausregeln), und eine Hörprobe endet mit dem ersten Satz, der mehr kostet, als auf der Seite steht. Hat eine Stimme die Namen des Bots schon und du nimmst sie mit einem anderen Modell auf, bleiben sie, wie sie sind, bis du auf **Namen des Bots aufnehmen** tippst.
- **Das Limit ist ein Versprechen.** Jeder Satz zählt, bevor ElevenLabs ihn hört, auch eine Hörprobe, und was nicht mehr hineinpasst, wird nie angefragt. Einer, der misslingt, zählt mit dem, was er laut ElevenLabs gekostet hat, und als ganzer, wo ElevenLabs nichts dazu sagt. Das Limit gilt für ElevenLabs als Ganzes: für alle seine Stimmen zusammen, für Namen, Hörproben, neue Ansagen, Worte für die [Lautsprecher](speakers.de.md) und Automationen. Sein Monat ist der deines Kontos, wo ElevenLabs ihn nennt. Was in den Minuten um den Monatswechsel gesagt wird, zählt in beiden Monaten, damit keiner mehr kostet, als du erlaubst.
- **Nie mehr, als dein Konto hat.** Aufgenommen wird auch nur, was dein Konto noch hat, selbst wenn dein Limit höher ist und selbst wenn dein Konto danach weiterläuft und extra kostet. HomeDarts fragt ElevenLabs vor jeder Aufnahme danach und währenddessen jede Minute; gekauftes Guthaben zählt also ein paar Minuten später. Ein Schlüssel ohne das Recht für *User* kann das nicht beantworten; dann zählt nur dein Limit, und die Einstellungen sagen das.
- **Wessen Monat zählt:** Mit dem Recht für *User* sagt dein Konto selbst, wann sein Monat endet. Ohne das Recht richtet sich HomeDarts nach dem Kalender und der Uhr von Home Assistant. Geht diese Uhr eine Zeit lang vor, kann HomeDarts zu früh einen neuen Monat beginnen und damit ein weiteres Limit. Sobald die Uhr wieder stimmt, zählt alles davon mit, und was übrig ist, muss dann vielleicht so lange reichen, wie sie vorging. Auch eine Uhr, die mehr als ein Jahr nachgeht, kann einen Monat zu früh beginnen. Ein Limit für den Schlüssel selbst ist deshalb eine gute zweite Sicherung.
- **Ist das Limit oder dein Guthaben aufgebraucht,** bleibt, was da ist, und spricht. Das ist das meiste eines Spiels: Zuerst kommen die Namen, dann die Punkte und die Ansagen der großen Momente, dann die Sprüche, die du am häufigsten hörst, vor den seltenen. Hast du ja gesagt, kommt der Rest von selbst, nächsten Monat oder sobald dein Konto wieder Guthaben hat. Hast du nein gesagt, wartet er auf einen Tipp.
- **Anders überlegt?** **Limit** neben der Stimme hat alles davon: das Limit, das Aufnehmen jeden Monat und die Namen neuer Spieler und des Bots. Es gilt ab dem nächsten Satz, auch während einer Aufnahme, und mit 0 wird nichts mehr gesagt. **Anhalten** beendet eine Aufnahme, und was da ist, bleibt.
- **Ohne Limit** wird in den Einstellungen nichts aufgenommen. Hörproben, die Namen neuer Spieler und des Bots und Worte für die [Lautsprecher](speakers.de.md) zählen dann zusammen höchstens 500 Zeichen im Monat. Wer ElevenLabs aus Home Assistant entfernt und neu hinzufügt, fängt ohne Limit an.
- **Eine aufgenommene Stimme spricht auch ohne das Konto weiter.** Ihre Aufnahmen sind nur für dein Zuhause; teilen kannst du [ihr Rezept](#eine-stimme-teilen).
- **Eine Stimme, die ElevenLabs abschaltet,** steht in der Liste ganz hinten, mit ihrem letzten Tag, und auch eine Stimme, die du damit aufgenommen hast, sagt das, ebenso die [Reparaturen](troubleshooting.de.md#reparaturen) von Home Assistant. Was bis dahin aufgenommen ist, spricht weiter. Nach diesem Tag fragt HomeDarts von selbst nichts mehr mit ihr an: ElevenLabs antwortet vielleicht mit einer anderen Stimme, und die würde dann einen Namen in deinem Paket sagen. Was fehlt, nimmt ein Tipp weiterhin auf. Bei einer Stimme, die niemand genannt hat, sondern die in Home Assistant in den Optionen von ElevenLabs steht, ist das anders: Nach ihr [fragt HomeDarts weiter](speakers.de.md#stimme-lautstärke-und-ruhezeit), bis ElevenLabs sie verweigert.
- **Eine Stimme gibt es nicht mehr,** oder ElevenLabs lässt dein Konto sie nicht mehr benutzen? Der Caller spricht mit allem weiter, was aufgenommen ist. HomeDarts merkt es einmal, sagt es unter der Stimme und, wo die Stimme spricht, auch in den [Reparaturen](troubleshooting.de.md#reparaturen) von Home Assistant, und fragt von selbst nichts mehr an, damit nichts umsonst zählt. Neue Namen und Sätze brauchen dann eine andere Stimme: Nimm eine auf, die alte bleibt. **Noch einmal versuchen** fragt mit einem einzigen Zeichen noch einmal nach, etwa wenn du dein Abo geändert hast.

#### Eine neue Stimme, gleich in den Einstellungen

Ist ElevenLabs verbunden, steht unter **Bessere Stimme aufnehmen** auch **Eine neue Stimme für deinen Caller**. Es gibt zwei Wege, und bei beiden hörst du die Stimme, bevor du sie nimmst.

**Aus der Bibliothek aussuchen** (mit einem bezahlten Abo): Dort teilen andere ihre Stimmen. HomeDarts zeigt zuerst die, die zu einer Show passen, in der Sprache deines Callers. Du kannst auch nach einem Namen oder einem Wort suchen. Anhören und Nehmen kosten nichts, und die Stimme belegt keinen deiner Plätze. Zeichen zählen erst, wenn du sie aufnimmst.

- **Wie lange sie bleibt,** steht an jeder Stimme. Wer sie teilt, kann sie zurücknehmen, und viele versprechen dafür eine Frist, etwa 90 Tage oder zwei Jahre. Nimmt jemand deine zurück, sagen es die Einstellungen und die [Reparaturen](troubleshooting.de.md#reparaturen) von Home Assistant rechtzeitig, mit dem letzten Tag.
- **Manche Stimmen fehlen in der Liste:** die, für die ElevenLabs mehr Zeichen zählt als üblich, und die, bei denen es jeden Text erst prüft. Eine davon kannst du auf elevenlabs.io selbst hinzufügen.
- **Geht deine Stimme am 31. Dezember 2026,** weil sie eine der *Default Voices* ist? Dann steht neben ihr die Stimme, die ElevenLabs als Nachfolger nennt. Hör sie dir an und nimm sie mit einem Tipp.

**Eine eigene Stimme erfinden:** Beschreib, wen du im Kopf hast, oder tippe auf eine der Ideen, etwa den Showmaster oder den trockenen Experten. ElevenLabs macht daraus drei Vorschläge. Was sie zusammen zählen, steht vorher auf dem Knopf, und es geht von deinem Limit ab. Eine davon zu nehmen zählt nichts, belegt aber einen deiner Plätze für eigene Stimmen. Bitte mach keine echten Menschen nach.

**Dein Schlüssel braucht dafür mehr Rechte:** *Voices* auch zum Schreiben, und zum Erfinden dazu *Voice Generation*. Fehlt etwas, sagen es die Einstellungen, und ein Link führt zu [deinen Schlüsseln](https://elevenlabs.io/app/developers/api-keys).

#### Zurück zum kostenlosen Abo

Was aufgenommen ist, bleibt und spricht weiter, für immer und ohne Internet. Neu aufnehmen kann danach aber nicht mehr jede Stimme:

- **Eine Stimme aus der Bibliothek** lernt ohne bezahltes Abo nichts mehr dazu. Nimm deshalb vorher auf, was noch fehlt, und trag unter **Namen und Wörter** alle ein, die irgendwann mitspielen könnten. Nach dem Wechsel sagen es die Einstellungen, und HomeDarts fragt nichts umsonst.
- **Eine selbst erfundene Stimme** ist dafür die bessere Wahl: Auch ein kostenloses Konto hat drei Plätze für sie. Fest zugesagt, dass sie dann von hier aus noch Neues sagt, hat ElevenLabs aber nicht.

Jede andere Stimme im Internet, die etwas kosten kann, etwa eine von OpenAI, fragt genauso nach einem Limit. Jeder Anbieter hat sein eigenes.

### Namen und Wörter

Wer spielt, bekommt mit seinem ersten Spiel einen Sound für den Namen. **Namen und Wörter**, unter den Stimmen, nimmt Namen schon vorher, für Leute, die irgendwann mitspielen, und für Spitznamen:

- **Tippe sie ein,** mit Komma oder jeden in einer Zeile, oder tippe auf eine Person von Home Assistant oder einen Spieler, den es schon gibt. Jede Stimme, die du aufgenommen hast, lernt sie sofort, und jede, die du später aufnimmst, kennt sie von Anfang an. Sie bleiben, obwohl niemand ein Profil mit ihnen hat, bis du sie entfernst.
- **Ein Name klingt falsch?** Schreib daneben, wie er sich anhört, etwa *Schiwohn* für Siobhan, und tippe auf ▶, um ihn in der gewählten Stimme zu hören. Nur die Stimmen bekommen diese Schreibweise: Die Anzeigetafel schreibt den Namen, wie er ist. Mit einem Spitznamen geht das genauso.
- **Wer hier spielt:** Unter den Namen, die du eingetippt hast, stehen die Spieler deiner Boards, deren Namen von selbst kommen. ✕ löscht dort den Spieler, mit Statistik, Abzeichen und Bestleistungen, wie im Menü der [Spielerkarte](cards.de.md#spielerkarte): Vorher kommt eine Frage, und bei mehreren Boards steht dabei, auf welchen. Ein Board, das gerade nicht geladen ist, etwa weil es beim Start von Home Assistant aus war oder du es dort deaktiviert hast, behält den Spieler und bringt den Namen wieder mit: Die Frage nennt es. Wer gerade in einem Turnier spielt, bleibt, bis es vorbei ist. Wer nur als Gast mitspielt, hat nichts zu löschen und verschwindet mit dem Spiel aus der Liste.
- **Der Raum** des Boards steht auch dort, mit dem Namen seines Bereichs, denn der Caller begrüßt ihn. Mit ✕ lässt er ihn aus, und keine Stimme nimmt den Namen auf; **Wieder begrüßen** holt ihn zurück.
- **Namen sind persönlich.** Die Liste bleibt in Home Assistant, und ein Name geht nur an die Sprachausgaben, die du für deine Stimmen gewählt hast. Kann eine Stimme etwas kosten, zählt alles davon: jeder neue Name, jede neue Schreibweise und jedes ▶. Was in eckigen oder spitzen Klammern steht, ist für keine Stimme eine Regieanweisung: Sie bekommt einen Namen ohne die Klammern. Mit einem Spieler, den du löschst, verschwinden der Name und seine Schreibweise auch aus dieser Liste.

Der Caller muss nicht die Sprache des Dashboards sprechen: **Sprache des Callers**, unter **Bessere Stimme aufnehmen**, hat Stimmen in jeder Sprache von HomeDarts, sodass auch hier ein englischer Caller rufen kann. Eine Ansage, die einer solchen Stimme fehlt, sagt die Stimme des Browsers in der Sprache des Dashboards.

### Sätze mit euren Namen am Stück

Eine aufgenommene Stimme hat für jeden Namen einen Sound und für die Worte drumherum weitere, damit sie alles sofort sagen kann. Man hört, wo sie zusammengeklebt sind. Solange niemand wirft, ist Zeit für mehr: Vor einem Match, zwischen zwei Legs und nach dem letzten Dart spricht die Engine der Stimme so einen Satz als Ganzes, mit euren Namen mittendrin.

> „Alex gegen Sam. Das hatten wir heute schon einmal!“

- **Es hält euch nie auf.** Die Anzeigetafel fragt nach dem Satz, während die Ansagen davor noch laufen, und wartet höchstens drei Sekunden darauf, sonst hörst du wie bisher die aufgenommenen Teile. Der nächste Dart beendet beides.
- **Eine Stimme zu Hause macht das von selbst.** Eine, die etwas kosten kann, macht es erst, wenn du ja sagst: Hake unter **Limit** neben der Stimme **Sätze mit euren Namen am Stück sprechen** an und gib an, wie viele Zeichen ein Abend haben darf, am Anfang 2.000. Sie zählen zum Limit des Monats, das ebenso gilt. Ein Abend endet um sechs Uhr morgens.
- **Kein Satz wird zweimal bezahlt.** Jeder bleibt im Ordner `homedarts/takes` des Medienordners und ist beim nächsten Mal sofort da. Er verschwindet, wenn ihn 30 Tage niemand gehört hat, und mit dem Profil eines Spielers, dessen Name darin vorkommt, auch mit dem Spitznamen dahinter; einer mit dem Namen eines Gasts, der nie ein Leg beendet hat, bleibt für diesen Abend. Teil des Voice-Packs wird er nie, also steckt in einem Pack, das du weitergibst, nichts von euren Abenden.
- **Ist die Engine aus oder langsam?** Nach drei Sätzen hintereinander, die nicht rechtzeitig kamen, wartet niemand mehr auf sie, und die aufgenommenen Teile sprechen sofort. Alle zehn Minuten spricht sie einen Satz und zeigt so, ob sie inzwischen schneller ist. Was zu spät kam, bleibt für das nächste Mal.
- **Ist der Medienordner voll?** Dann wird keine Engine gefragt, denn niemand soll für etwas bezahlen, das sich nicht aufheben lässt, und die Zeile der Stimme in den Einstellungen sagt es.

### Die Sätze derer, die oft spielen

„Alex, du brauchst 40“ kommt immer wieder, und zwischen zwei Darts wartet niemand auf eine Sprachausgabe. Deshalb kann HomeDarts solche Sätze vorher aufnehmen, für die Spieler, die oft da sind. **Ganze Sätze**, neben einer Stimme, die du aufgenommen hast, fragt, für wen und wie viele:

| Wie viele | Für jeden | Zeichen für jeden, etwa |
| --- | --- | --- |
| **Die häufigsten:** wer beginnt, die ersten drei Legs, die erste Führung und was du am Doppel brauchst, etwa 40, 32 und 16 | 13 | 320 |
| **Die meisten** | 50 | 1.100 |
| **Fast alle** | 152 | 3.300 |

Mit den häufigsten kommt jeder zweite Satz mit Namen am Stück, und mit fast allen wird nur noch selten einer aus Teilen zusammengesetzt. Die Einstellungen schlagen die erste Wahl vor, für alle, die zehn Legs zu Ende gespielt haben und in den letzten drei Monaten da waren, und zählen die Zeichen für deine Spieler, bevor du ja sagst.

- **Sie kommen, während niemand spielt,** die häufigsten zuerst für alle. Ein neues Spiel, ein neuer Name oder ein Tipp von dir geht vor.
- **Jeder wird einmal bezahlt und bleibt,** solange es den Spieler gibt und du ihn willst, auch wenn du die Stimme löschst und wieder zurückholst. Sagt eine spätere Version einen Satz mit anderen Worten oder in anderer Stimmung, spricht deine Aufnahme weiter, und niemand bezahlt einen zweiten Mal dafür.
- **Wichtigeres geht im Limit vor.** Für das, was der Stimme noch fehlt, und für die Namen von vier neuen Gästen bleibt immer Platz. Die Sätze nehmen nur, was danach übrig ist, und was nicht mehr in den Monat passt, kommt im nächsten.
- **Endet die Stimme an einem Tag,** wie die *Default Voices* von ElevenLabs am 31. Dezember 2026, kommt danach nichts mehr dazu. Die Einstellungen sagen, wie viel bis dahin noch passt, damit du rechtzeitig das Limit erhöhst oder weniger wählst. Was dann da ist, spricht weiter, und für wen, wählst du auch danach noch aus.
- **Du bezahlst nie mehr, als du gesehen hast.** Ist die Stimme seit deinem Ja teurer geworden, wird nichts aufgenommen, bis du dem neuen Preis zustimmst. Nennt ElevenLabs keinen Preis, steht dabei, dass ein Satz mehr zählen kann.
- **Klappt ein Satz nicht, hält er keinen anderen auf.** HomeDarts versucht es später noch einmal, aber nie über die Zeichen hinaus, die du gesehen hast. Klappt es dann immer noch nicht, steht in der Zeile der Stimme, wie viele fehlen, und ein neues Ja unter **Ganze Sätze** versucht es wieder.
- **Ein anderer Name braucht ein neues Ja.** Wer umbenannt wird oder unter **Namen und Wörter** eine andere Schreibweise bekommt, dessen Name selbst wird neu aufgenommen, und die Sätze setzt HomeDarts aus Teilen zusammen, bis du noch einmal ja sagst. Mit einem Spieler, den du löschst, verschwinden sie alle.
- **Deine eigene Stimme geht vor.** Wer den [Namen selbst eingesprochen](#deine-eigene-stimme) hat, hört diesen und lässt sich hier nicht auswählen, und eine selbst gesprochene Ansage erklingt statt des Satzes mit ihr.
- **Eine andere Stimme oder eine andere Art zu rufen** beginnt von vorn und fragt dich vorher.
- **Eine Stimme zu Hause** kostet nichts, also nimm dort fast alle.

### Deine eigene Stimme

Wer die 180 selbst rufen will, tut es: **Selbst einsprechen**, neben einer von HomeDarts aufgenommenen Stimme, nimmt eine Ansage oder einen Namen mit dem Mikrofon deines Handys auf.

<img src="images/de/own-voice.png" alt="Selbst einsprechen in den Einstellungen des Callers: Die Ansage Einhundertachtzig ist gewählt, ein Hinweis bittet um fünf Sekunden Ruhe, und darunter steht der Knopf Aufnehmen" width="480">

- **Wähle die Ansage, nimm sie auf, hör sie dir an und behalte sie.** Was der Raum um deine Worte tut, wird abgeschnitten: die Stille, das Brummen eines Kühlschranks, der Tipp auf **Fertig**. Stimmen und Musik im Hintergrund bleiben darin, bitte also vorher um fünf Sekunden Ruhe. So leise du auch sprichst, deine Ansage ist so laut wie die anderen, auch auf [Lautsprechern](speakers.de.md). Ist der Raum neben deiner Stimme laut, kann ein leises Wortende fehlen: Dann sagen es die Einstellungen, und du entscheidest nach dem Anhören. Deine Ansage ersetzt die der Sprachausgabe, und keine spätere Aufnahme spricht darüber. **Als weitere Fassung behalten** stellt eine zweite neben die erste, und der Caller wechselt zwischen ihnen.
- **Eigene Aufnahme entfernen** gibt die Ansage der Stimme zurück, die sie wieder selbst sagt. Kann die Stimme etwas kosten, wartet das auf einen Tipp auf die Taste neben der Stimme.
- **Es braucht https.** Browser geben das Mikrofon nur auf einer sicheren Adresse frei, etwa der von Home Assistant Cloud; wo es nicht geht, sagen es die Einstellungen. In der App muss es auch das Handy erlauben: auf dem iPhone unter **Einstellungen › Apps › Home Assistant**, auf Android in den Berechtigungen der App.
- **Es kommt in eine andere Stimme mit.** Wer zu einer anderen aufgenommenen Stimme wechselt oder eine neue aufnimmt, wird gefragt: **Deine eigenen Aufnahmen mitnehmen?** Danach haben beide Stimmen sie, und die Sprachausgabe sagt nichts davon.
- **Ein Name geht mit seinem Spieler mit.** Er bleibt, wenn du ihn umbenennst, was für einen Spitznamen genau richtig ist. Bei einem neuen Namen sagt es der Dialog der [Spielerkarte](cards.de.md#spielerkarte) und nimmt dort gleich den neuen mit dem Mikrofon auf. Ist ein Spieler weg, weil du das Profil gelöscht oder sein Board entfernt hast, hört niemand mehr den Namen: Er liegt im versteckten Ordner `.before/own names` der Stimme und ist mit dem nächsten Spieler dieses Namens wieder da. Der Bot kann genauso heißen, aber deine Stimme bekommt er nie. Die Karte warnt dich, bevor sie einen Spieler löscht oder mit einem anderen zusammenführt. Endgültig löschst du den Namen mit **Eigene Aufnahme entfernen**, solange es den Spieler noch gibt, oder indem du diesen Ordner löschst.
- **Es bleibt zu Hause.** Deine Aufnahme geht an Home Assistant und sonst nirgendwohin. Sie ist eine Datei der Stimme: Wer den Ordner von dir bekommt, hört dich.

### Eine Stimme für jeden Spieler

Auf einer Party hört so jeder, wer dran ist: Jeder Spieler kann eine andere Stimme aus dem Haus wählen, und die sagt an, was er wirft.

- **Sie sagt die Punkte** der Aufnahmen dieses Spielers, bei Cricket die Treffer, „Überworfen“ und den Game shot, der ein Leg oder das Match gewinnt. Alles andere sagt weiter der Moderator: wer als Nächstes wirft, was jemand braucht, jeden einzelnen Dart, die Sprüche, den Einmarsch und die Siegerehrung.
- **Du wählst sie** im Dialog des [Spitznamens](tricks.de.md#spitznamen), im neuen Spiel unter dem Namen oder im Menü der [Spielerkarte](cards.de.md#spielerkarte), bei *Eigener Ansager*. Am Anfang steht dort *Keiner*, und der Moderator sagt alles an. Mit **Anhören** sagt die Stimme eine 180, eine 26 und „Überworfen“. Die Wahl gilt in jedem Spiel und an jedem Board im Haus, das den Spieler kennt.
- **In der Liste steht jedes Voice-Pack, das im Haus ist:** hier aufgenommen, [von anderen](#stimmen-von-anderen) oder hineinkopiert. Die Wahl nimmt nichts auf und kostet nichts. Die Stimme einer Engine nimmst du zuerst einmal [als eigene Stimme](#eine-bessere-stimme) auf, dort siehst du Preis und Limit; danach steht sie in der Liste. Ohne ein Voice-Pack sagt der Dialog nichts davon.
- **Eine Ansage kommt nie halb in der einen und halb in der anderen Stimme.** Fehlt der Stimme ein Ton oder käme er zu spät, sagt der Moderator die ganze Ansage. Nur den Namen des Siegers lässt eine Stimme weg, wenn sie ihn nie aufgenommen hat, denn wessen Stimme es ist, hört ja jeder.
- **Eine Stimme, die eine andere Sprache spricht als der Moderator,** sagt nur die Punkte, denn „sixty“ macht auch in einer deutschen Runde Spaß. Die Worte bleiben beim Moderator.
- **Im [Team-Match](games.de.md#teams)** kommen die Punkte in der Stimme dessen, der wirft, und der Sieg des Teams vom Moderator. Ein Gast ohne Namen und der Bot haben keine eigene Stimme.
- **Auch aus den [Lautsprechern](speakers.de.md):** Die Ansagen dort haben dieselben Stimmen.
- **[Löscht jemand die Stimme](#eine-stimme-löschen),** nennt die Rückfrage die Spieler, die sie gewählt haben, und für sie spricht dann der Moderator. Die Wahl bleibt, falls du die Stimme zurückholst.

Die Wahl bleibt im Profil des Spielers und geht mit einem neuen Namen mit. Löschst du das Profil, verschwindet sie an jedem Board. Und sie ist in den [Backups](entities.de.md#board-sichern-homedartsbackup) des Boards.

### Voice-Packs

Eine aufgenommene Stimme ist ein Voice-Pack, und die Packs von anderen sind es auch. Ein Voice-Pack gibt dem Caller eine eigene Stimme: aufgenommene Ansagen im Medienordner von Home Assistant, die der Bildschirm über seinen Lautsprecher abspielt. Seine Dateien heißen wie in den Voice-Packs von [darts-caller](https://github.com/Peschi90/darts-caller), daher funktioniert ein Pack von darts-caller so, wie es ist. Ein Pack, das du dorthin kopiert hast, verändert die Integration nie, auch keines, das HomeDarts in einem anderen Zuhause aufgenommen hat: Die Namen deiner Spieler gehen nie an dessen Sprachausgabe.

1. Lege das Pack in einen Ordner in `homedarts/voices` des Medienordners, etwa `/media/homedarts/voices/russ-bray/` unter Home Assistant OS, mit der App *Samba share* oder *File editor*. Oder [nimm eines auf](#eine-bessere-stimme); für eine Automation tut das die Aktion [`homedarts.generate_voice_pack`](entities.de.md#ein-voice-pack-aufnehmen-homedartsgenerate_voice_pack), ohne die Namen von Spielern.
2. Wähle den Ordner unter **Stimme** in den Einstellungen des Callers, in YAML `caller_voice: russ-bray`.
3. Tippe auf **Menü → Caller**. Jeder Tipp, der ihn einschaltet, fragt das Pack neu ab, sodass Dateien, die du inzwischen hinzugefügt hast, ab dann zählen.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/de/voice-packs-dark.png">
  <img src="images/de/voice-packs-light.png" alt="So spricht der Caller mit einem Voice-Pack: Ein in den Medienordner kopiertes Pack von darts-caller oder eines, das homedarts.generate_voice_pack mit Piper aufgenommen hat, ist ein Ordner in homedarts/voices. Hat das Pack die Dateien einer Ansage, etwa 180, busted, gameshot, matchshot oder yr_40, lädt der Bildschirm sie mit seiner Anmeldung und spielt sie nacheinander ab, einen Namen ohne Datei mit der Stimme des Browsers. Fehlt dem Pack die Ansage oder lädt eine Datei nicht, sagt die Stimme des Browsers die ganze Ansage. Die nächste Ansage wartet, bis diese zu Ende ist" width="560">
</picture>

| Ansage | Dateien des Packs |
| --- | --- |
| Die Punkte einer Aufnahme | `0` bis `180`; `0` ist „Keine Punkte“ |
| Überworfen | `busted` |
| Der Game shot eines Legs | `gameshot`; mit seiner Nummer `gameshot_l2_n`, oder `gameshot` und `leg_2`; dann der Name des Gewinners |
| Das Match | `matchshot`, dann der Name des Siegers |
| Wer beginnt | Der Name des Spielers, `first_to_throw`, dann `matchon` für ein Match, wenn das Pack es hat, oder `gameon` |
| Was ein Spieler braucht | `yr_40`, oder `you_require` und dann `c_40` oder `40`; im Match zuerst der Name des Spielers |
| Wer als Nächstes wirft, mit `call_turn` | Nur der Name des Spielers, und zwar der, der `alex_calm_end` am nächsten kommt |
| Der Name eines Spielers | Eine Datei, die wie der Spieler in Kleinbuchstaben heißt, etwa `alex.mp3`; ohne sie sagt die Stimme des Browsers den Namen, und eine Stimme, die du in den Einstellungen aufgenommen hast, lässt ihn weg. Wenn du magst, auch in anderen Tonlagen: `alex_calm_on`, `alex_warm_on`, `alex_whisper_on` und `alex_loud_on`, wo der Satz nach dem Namen weitergeht, `alex_calm_end` und `alex_loud_end`, wo er mit ihm endet. Gespielt wird die nächstgelegene, die da ist |
| [Jeder Dart](#für-blinde-und-sehbehinderte-spieler) | Mit seinem Feld `t20`, `d16`, `single_5` in Packs, die HomeDarts aufnimmt, sonst `s5` oder `5`, `bull` für die 25 und `bullseye`, mit seinen Punkten `1` bis `60`, und `outside` für einen Fehlwurf |
| Der Weg eines Checkouts | Die Dateien seiner Felder; mit dem Rest zuerst `c_62` oder `62`, und die allein, wo der Weg die Zahl selbst ist, etwa die einfache 8 bei Rest 8 |
| Das nächste Ziel | `bs_target_is`, dann das Ziel: `20` oder `s20`, `d16`, `t20`, `bs_any_double` für ein beliebiges Double, `bull` für das Bull und `bullseye` für das Bullseye allein |
| Nur in Packs, die HomeDarts aufnimmt: Cricket und Baseball | `marks_1` bis `marks_9`, `runs_1` bis `runs_9`; eine Zahl, die Hidden Cricket zeigt, `shown_17`; die Zahlen von Random Cricket `numbers`, `s20`, `s15` und so weiter, `and_the_bull` |
| Nur dort: Legs, Matches und Turniere | `gameshot_set` für einen Satz; der Stand in Legs mit einem Namen und `leads_2_1`, oder `leg_leads`, `2`, `leg_to` und `1` oder `leg_zero`, oder `legs_level_2` ohne Namen; `draw`, `leg_tied`, `limit_leg` und `limit_match` für das Rundenlimit, `next_match`, ein Name, `against` und ein Name, ein Name und `wins_tournament` |
| Nur dort: ein [Spruch](#mehr-als-zahlen-sprüche) | `say_` und seine Kennung, etwa `say_de_bust_01`; steht der Name eines Spielers darin, die Teile um den Namen, `say_de_wait_01_1` |
| Nur dort: ein Dart, der nach der Entnahme noch fehlt, weil jemand [einen gelöscht hat](#darts-korrigieren-und-eingeben) | `dart_left` für einen, `darts_left` für zwei |
| Nur dort, und nicht in einem sachlichen: eine Party | `fever_near`, `fever` und `fever_over` für das Fieber des Abends, `count_10` bis `count_1` für seine letzten Sekunden, `bows` für die Verbeugung nach einem Match. Siehe [Das Partymeter](tricks.de.md#das-partymeter) |
| Nur dort: alles andere | `leave_yourself` und eine Punktzahl, `bs_any_triple`, `player_1` bis `player_4` für Spieler ohne Namen, `the_bot` und `the_bot_calm_on` für einen Bot, dessen Name fehlt, `caller_on` |

Die Dateien sind `.mp3`, `.wav`, `.ogg` oder `.flac`, auch in Ordnern des Packs. Eine Ansage mit mehreren Dateien, etwa `gameshot.mp3` und `gameshot+2.mp3`, spielt eine davon nach Zufall, wie bei darts-caller. Jede Ansage, für die das Pack keine Datei hat, etwa die Marks einer Cricket-Aufnahme bei einem Pack von darts-caller, sagt die Stimme des Browsers, ebenso eine Ansage, deren Datei nicht rechtzeitig lädt. Nur wer beginnt und wie es in Legs steht, entfällt, wenn das Pack keine Dateien dafür hat. Die Dateien einer Ansage folgen aufeinander wie die Wörter eines Satzes, ohne die Stille und den Atem an ihren Enden und mit einer kurzen Pause, wo ein Komma stünde. Die Sounds, die HomeDarts aufgenommen hat, sind alle gleich laut. Ansagen überlagern sich nie. Der Bildschirm lädt die Dateien mit seiner eigenen Anmeldung aus Home Assistant, und nur die, die Home Assistant für das Pack nennt: die dieses Spiels, solange niemand spricht, damit keine Ansage auf das WLAN wartet.

### Stimmen von anderen

Auf GitHub teilen Leute Stimmen für den Caller, und Administratoren laden eine mit ein paar Tipps. **Sechs [fertige Stimmen](free-voice.de.md#eine-fertige-stimme) stehen schon da,** auf Deutsch, Englisch, Spanisch, Französisch und Niederländisch: Tippe neben einer auf **Ansehen**, und mach mit Schritt 3 weiter.

1. Tippe in den Einstellungen des Callers unter **Stimme** auf **Stimmen von anderen**.
2. Füge die Adresse ihrer Seite ein, etwa `https://github.com/owner/repository`, und tippe auf **Ansehen**. Du siehst, wer die Stimme gemacht hat, ihre Sprache, wie groß sie ist, was du mit ihr tun darfst, ob eine KI oder ein Mensch spricht und ob sie Sprüche ohne Filter hat.
3. Tippe auf **Anhören**, dann auf **Diese Stimme laden**, und speichere.

- **HomeDarts hat die sechs geprüft, die schon dastehen, und keine andere.** Hätte jemand eine von ihnen auf ihrer Seite geändert, würde HomeDarts sie ablehnen. Was eine andere Stimme sagt, verantwortet, wer sie teilt; hör sie dir also zuerst an. In dein Zuhause kommen nur Aufnahmen: Jede Datei muss zu einer Ansage von HomeDarts gehören und wirklich eine Aufnahme sein, alles andere bleibt draußen. Du hörst und lädst nur, was du gesehen hast: Hat sich die Stimme geändert, seit du sie angesehen hast, steht ihre Karte noch einmal da.
- **Eine Stimme mit Aufnahmen einer Sprachausgabe** kommt nur herein, wenn jeder diese Stimme benutzen darf, etwa eine freie von Piper. Die anderen lehnt HomeDarts ab, weil niemand sie weitergeben darf.
- **Eine Stimme ohne Aufnahmen** kommt als Rezept: die Sprachausgabe, die Stimme und wie sie ruft. **Diese Stimme aufnehmen** öffnet [deine eigene Aufnahme](#eine-bessere-stimme), in der all das schon gewählt ist. ElevenLabs rechnet sie dann deinem Konto an, innerhalb [deines Limits](#elevenlabs), und verlangt für eine Stimme aus seiner Bibliothek ein bezahltes Abo. Das steht vorher da, und auch, wenn ElevenLabs die Stimme nicht mehr hat, soweit HomeDarts das weiß, ohne zu fragen.
- **Die Namen deiner Spieler:** Hat Home Assistant dieselbe Stimme, nimmt **Namen deiner Spieler ergänzen** sie dazu auf, und sonst nichts. Jede Aufnahme, die mit der Stimme kam, bleibt, wie sie ist, und nur eine Ansage ganz ohne Aufnahme kommt später von selbst dazu, solange die Sprachausgabe bei dir zu Hause läuft und nichts kostet. Ohne diesen Tipp geht kein Name irgendwohin, und der Caller lässt die Namen weg. Eine Sprachausgabe im Internet oder eine, die etwas kosten kann, fragt zuerst und nennt die Zahl der Zeichen, und ohne einen weiteren Tipp sagt sie nichts mehr.
- **Eine neuere Version:** Unter **Mehr** fragt **Nach neuer Version sehen** bei GitHub nach: höchstens zehnmal, nur nach derselben Stimme und nie nach einer früheren Version. Deine eigenen Dateien und die Namen deiner Spieler bleiben. Eine Ansage, die hier aufgenommen wurde, bleibt, bis die neue Version eine eigene dafür hat. Teilt jetzt jemand anderes die Stimme oder unter einer anderen Lizenz, liest du das vor dem Laden, und eine andere Sprachausgabe oder ein anderer Sprecher mit demselben Namen ist eine neue Stimme neben deiner. Von selbst sieht HomeDarts nie nach.
- **Was GitHub erfährt:** die Adresse deines Internetanschlusses, wie von jedem, der die Seite öffnet. HomeDarts schickt keine Anmeldung, keinen Namen und nichts über deine Spiele.
- **Home Assistant kommt nicht ins Internet?** Öffne die Seite mit einem anderen Gerät, nimm `voice.zip` aus ihrem neuesten Release und entpacke es in einen eigenen Ordner in `homedarts/voices`, wie bei den [Voice-Packs](#voice-packs).

### Eine Stimme teilen

Unter **Mehr** neben einer Stimme steht **Diese Stimme teilen**. Es erstellt eine Datei mit allem, was eine Seite auf GitHub braucht, und sagt vorher, was mitgeht:

| Woher die Stimme kommt | Was mitgeht |
| --- | --- |
| Eine freie Stimme von Piper: *thorsten_emotional*, *cori*, *ljspeech*, *davefx*, *siwis*, *pim* und *ronnie* | Die Aufnahmen, mit der Lizenz und den Menschen hinter der Stimme |
| Die anderen Stimmen von Piper, die von Home Assistant Cloud, Google Gemini und Google Translate und bei ElevenLabs die, die in der öffentlichen Bibliothek stehen | Nur das Rezept. Die Bedingungen dieser Dienste oder der Stimme erlauben dir nicht, die Aufnahmen weiterzugeben, und jeder kann dieselbe Stimme mit seiner eigenen Sprachausgabe aufnehmen. Für eine aus der Bibliothek von ElevenLabs braucht er dort ein [bezahltes Abo](#elevenlabs) |
| Eine Stimme, die jemand von einem Menschen gemacht hat, und jede andere, von der HomeDarts nicht weiß, dass jeder sie hat | Nichts. Schon ihr Name oder ihre Nummer bei dem Dienst kann verraten, wer es ist |
| Eine der *Default Voices* von ElevenLabs, die früher jedes Konto hatte | Nichts: ElevenLabs [schaltet sie ab](#elevenlabs), und dann könnte sie niemand mehr aufnehmen |
| Dateien, die du dort abgelegt hast, als MP3 oder WAV | Die Aufnahmen der Ansagen, sobald du bestätigst, dass du sie teilen darfst, mit der Lizenz, die du wählst |

Die Namen deiner Spieler, eigene Dateien in einer aufgenommenen Stimme, Schlüssel und wann du sie aufgenommen hast, stehen nie darin. HomeDarts nimmt auch aus jeder Aufnahme heraus, was Programme ungesehen hineinschreiben, etwa deinen Namen, einen Ordner deines Computers oder das Datum, und lässt eine Datei weg, bei der es das nicht kann, etwa OGG und FLAC. Den Namen, den du als deinen einträgst, sehen alle; ein Spitzname genügt.

1. Trage den Namen der Stimme und deinen eigenen ein und tippe auf **Datei erstellen**. Der Browser lädt sie herunter, und Home Assistant behält eine Kopie im Ordner deiner [Exporte](entities.de.md#trainingsdaten-exportieren-homedartsexport).
2. Entpacke sie. Darin sind `voice.json`, bis zu drei Hörproben und `voice.zip`, das gepackt bleibt.
3. Lege [auf GitHub](https://github.com/new) ein öffentliches Repository an, mit ein paar Worten zur Stimme und ihrer Lizenz in der README.
4. Wähle in diesem Repository **Releases**, **Create a new release**, gib ihm ein Tag wie `1`, zieh die Dateien aus Schritt 2 hinein und veröffentliche es.
5. Probiere es aus: Füge die Adresse des Repositorys unter **Stimmen von anderen** ein.

Eine neuere Version ist ein neues Release mit den Dateien eines neuen Downloads, dessen Tag die nächste Nummer hat, etwa `2`. Alle haben sie nach **Nach neuer Version sehen**. In ein Repository passen mehrere Stimmen: Zähle jede für sich, etwa `kim-1` und `sam-1`, und `kim-2` für die nächste Version der ersten. Dann verwechselt HomeDarts sie nie.

**Teile nie die Stimme von jemandem, der nicht zugestimmt hat,** und keine aus einem Film, einer Fernsehsendung oder von einem bekannten Caller. Eine Stimme gehört dem Menschen, der sie spricht.

### Eine Stimme löschen

Jede Stimme in den Einstellungen des Callers sagt, wie viel Platz sie braucht, und Administratoren finden daneben unter **Mehr** den Knopf **Löschen**. Bevor etwas verschwindet, sagen die Einstellungen, was mitgeht: wie viele eigene Dateien darin sind, auch in ihren Ordnern, etwa Walk-on-Songs, auf welchen Dashboards sie spricht, welche Boards sie auf der Seite [Ton & Show](#ton-und-show) für alle Bildschirme haben und welche Automationen und Skripte sie benutzen. Bei einer Stimme, für die du bezahlst, sagen sie außerdem, wie viele Zeichen eine neue Aufnahme etwa kosten würde, oder dass du sie nicht mehr neu aufnehmen kannst: ElevenLabs [schaltet manche Stimmen ab](#elevenlabs).

Eine Automation, die die Stimme selbst aufnimmt, mit der Aktion `homedarts.generate_voice_pack`, steht getrennt von den anderen. Solange die Stimme da ist, kosten ihre Läufe nichts, denn sie nehmen nur auf, was fehlt. Hast du die Stimme gelöscht, nimmt der nächste Lauf alles neu auf, und eine kostenpflichtige Engine wird ein zweites Mal dafür bezahlt, innerhalb des Limits, das du festgelegt hast.

- **Danach** spricht auf diesen Bildschirmen sofort die Stimme des Browsers, die [Lautsprecher](speakers.de.md) deines Zuhauses sprechen mit der Engine, die du für sie gewählt hast, und die Caller deiner Automationen sprechen mit ihrer Text-to-Speech-Engine. Der Name der Stimme bleibt in ihren Einstellungen, damit alles wie vorher ist, sobald sie zurück ist.
- **30 Tage lang** steht die Stimme unter **Gelöscht** unterhalb der anderen, und **Zurückholen** bringt sie mit allen ihren Dateien zurück, ohne die Namen von Spielern, die du inzwischen gelöscht hast. Hat inzwischen eine neue Stimme ihren Namen, lösche zuerst diese.
- **Danach** ist sie endgültig weg. Es zählen nur Tage, an denen Home Assistant läuft, sodass weder eine falsche Uhr noch ein langer Urlaub eine Stimme wegnimmt. Bis dahin braucht eine gelöschte Stimme ihren Platz; **Endgültig löschen** gibt ihn sofort frei.
- **Gehst du auf eine ältere Version von HomeDarts zurück,** kennt sie keine gelöschten Stimmen: Jede bleibt als versteckter Ordner in `homedarts/voices`, etwa `.piper-en.deleted-1798365600`. Benenne ihn in `piper-en` um, um die Stimme zurückzuhaben, oder lösche den Ordner.

Eine Stimme, die gerade aufgenommen wird, hat kein **Löschen**, bis die Aufnahme fertig ist, und eine, die gerade eine Automation aufnimmt, bleibt mit einer Begründung stehen. Eine Stimme, deren Ordner nur ein Link auf einen Ordner an anderer Stelle ist, bleibt: Entferne den Link selbst. Für eine Automation gibt es die Aktion [`homedarts.delete_voice_pack`](entities.de.md#ein-voice-pack-löschen-homedartsdelete_voice_pack).

## Zwischen den Spielen: Ruhemodus

Läuft kein Spiel oder ist ein Match oder Trainingsspiel entschieden und wirft oder tippt `idle_after` Sekunden lang niemand (standardmäßig 3 Minuten), zeigt die Anzeigetafel ihre Seiten im Wechsel: Tabelle oder Turnierbaum eines Turniers, die Bestenliste, die Bestleistungen des Boards, die Darts von heute zum Tagesziel, das letzte Match und eine Uhr.

<img src="images/de/scoreboard-idle.png" alt="Ruhemodus der Anzeigetafel: die Bestenliste mit Alex, Sam und Kim, ihren Bildern, 3-Dart-Averages und gewonnenen Legs" width="760">

Ein Dart, ein neues Spiel oder ein Tipp irgendwohin beendet den Ruhemodus; eine Spielauswahl, die du geöffnet hattest, kommt so zurück, wie du sie verlassen hast. `idle_panels` wählt die Seiten und ihre Reihenfolge, `idle_interval`, wie lange jede zu sehen ist. Auf Geräten, die reduzierte Bewegung wünschen, wechseln die Seiten ohne Überblendung. [Alle Seiten](cards.de.md#ruhemodus).

## Nach einem Update

Ein Bildschirm, der immer an ist, bekommt die Karten einer neuen Version von selbst. Nach dem Update und dem Neustart von Home Assistant bemerkt jede Seite mit einer Karte von HomeDarts, dass es andere Karten gibt als ihre, und lädt sich neu, sobald niemand sie vermisst:

- **Wann:** sobald der Ruhemodus beginnt, bei mehreren Karten von HomeDarts auf der Seite auf der letzten von ihnen, oder fünf Minuten nach dem letzten Tipp und dem letzten Dart. Ein laufendes Spiel oder Turnier hält die Seite fest, außer es hat sechs Stunden lang niemand weitergespielt; ebenso alles, was du gerade bearbeitest, etwa das Dashboard, seine Einstellungen, während eine Stimme aufgenommen wird, oder ein Feld, in das du tippst, und ein Tab hinter anderen.
- **Wie sie zurückkommt:** im Ruhemodus, wenn sie darin war, mit dem Spiel und seinen Punkten, und im Vollbild: Die Anzeigetafel füllt sofort die Seite, ohne Kopfzeile und Seitenleiste von Home Assistant, und nimmt mit dem ersten Tipp den ganzen Bildschirm ein, denn dafür verlangen Browser einen. Der Ton des [Callers](#der-caller) kommt zurück wie nach jedem Neuladen.
- **Ebenso, wann immer Home Assistant die Anzeigetafel neu auf die Seite setzt:** sobald die Verbindung zurück ist, egal wie lange ein langsamer Server für das Dashboard braucht, wenn du ein Gerät oder einen Bereich hinzufügst oder umbenennst und das automatische Dashboard folgt, und wenn Home Assistant die Seite nach einem eigenen Update neu lädt. Ein Bildschirm an der Wand zeigt, was er vorher gezeigt hat, bis jemand ihn antippt oder eine andere Seite öffnet.
- **Kommen wieder die alten Karten,** aus dem Cache des Browsers oder eines Proxys vor Home Assistant, versucht es die Seite einmal und sagt es dann allen, die sie antippen. Leere diesen Cache und lade die Seite neu; in der Home-Assistant-App nutzt du *Einstellungen → Companion-App → Fehlerbehebung → Frontend-Cache zurücksetzen*.

Der Fernseher mit [Home Assistant Cast](#auf-dem-fernseher-mit-home-assistant-cast) behält seine Karten, bis du das Dashboard neu streamst.

## Stream-Overlay

Streame deine Spiele: Die Anzeigetafel allein, ohne ihre Karte, liegt über dem Bild deines Streams in OBS Studio, Streamlabs oder jeder anderen Software mit einer Browserquelle. Sie zeigt das Spiel und sein Format, die Punkte jedes Spielers, den Checkout-Weg des Spielers am Board, die Darts der Aufnahme, den Sieger und das Konfetti der großen Momente, und zwischen den Spielen gar nichts.

<img src="images/de/scoreboard-overlay.png" alt="Das Stream-Overlay am unteren Rand des Bildes vom Board: 501 mit drei Legs zum Satzgewinn, Alex am Board mit 84 Rest und dem Weg T20 D12, Sam mit 375, und daneben die Aufnahme mit T20 und 60 Punkten" width="760">

1. **Ein Benutzer für OBS.** Lege unter **Einstellungen → Personen** eine Person mit *Anmelden erlauben* an, ohne Administratorrechte und mit *Kann sich nur aus dem lokalen Netzwerk anmelden*, damit OBS deine Einstellungen nicht ändern kann.
2. **Die Ansicht.** Das [automatische Dashboard](cards.de.md#automatisches-dashboard) hat eine Ansicht *Stream-Overlay*, die bei seinen Tabs nicht steht. Ihre Adresse ist die des Dashboards mit `/overlay` am Ende, etwa `http://homeassistant.local:8123/dashboard-homedarts/overlay`; bei mehreren Boards `/overlay-1`, `/overlay-2` und so weiter.
3. **Die Browserquelle.** Füge in OBS eine Quelle **Browser** mit dieser Adresse hinzu, mit einer Breite von 1920 und einer Höhe von 1080, und schalte *Quelle herunterfahren, wenn nicht sichtbar* aus, damit sie angemeldet bleibt. Klicke die Quelle mit der rechten Maustaste an, wähle **Interagieren** und melde dich einmal als Benutzer für OBS an.
4. **Platzieren.** Lege die Quelle in der Szene über die Kamera deines Streams. Das Overlay ist durchsichtig: Wo es nichts zeigt, zeigt OBS deine Kamera.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/de/stream-overlay-dark.png">
  <img src="images/de/stream-overlay-light.png" alt="Wie die Anzeigetafel in einen Stream mit OBS kommt: Ein Dart landet im Board, und Home Assistant zeigt ihn auf der Anzeigetafel-Karte der Ansicht, deren Adresse auf /overlay endet. OBS öffnet diese Adresse als Browserquelle mit 1920 mal 1080 Pixeln, angemeldet als eigener Benutzer. Ein durchsichtiges Overlay geht direkt in die Szene; auf einer Keyfarbe nimmt der Chroma-Key-Filter von OBS die Farbe vorher heraus. Die Szene legt das Overlay über die Kamera des Streams, und der Stream zeigt Punkte, Weg und Aufnahme" width="480">
</picture>

In den Einstellungen des Dashboards wählt der Abschnitt *Ansicht Stream-Overlay* den Rest:

- ***Overlay* (`overlay`):** `transparent`, durchsichtig, für eine Browserquelle; oder `chroma`, auf einer Keyfarbe, für Software, die keine durchsichtigen Seiten zeigen kann, etwa die Aufnahme eines Fensters. Füge der Quelle in OBS den Filter **Chroma Key** hinzu, mit *Schlüsselfarbtyp* *Benutzerdefiniert* und der Keyfarbe.
- ***Platz im Bild* (`overlay_layout`):** `lower_third`, die Spieler nebeneinander am unteren Rand mit der Aufnahme daneben; `corner`, ein Kasten in der Ecke oben links mit einer Zeile für jeden von bis zu vier Spielern; oder `full`, das ganze Bild, für eine eigene Szene, mit der [Match-Zusammenfassung](cards.de.md#match-zusammenfassung) und zwischen den Matches der Tabelle oder dem Turnierbaum eines [Turniers](#turniere).
- ***Keyfarbe* (`overlay_color`):** Die Farbe unter einem `chroma`-Overlay, standardmäßig `#00FF00`. Nimm `#FF00FF`, wenn dein Raum grün ist.

<img src="images/de/scoreboard-overlay-corner.png" alt="Das Stream-Overlay in der Ecke oben links auf der Keyfarbe, bevor der Chroma-Key-Filter von OBS das Grün herausnimmt: 501, Alex mit 84 Rest und dem Weg T20 D12, Sam mit 375, und darunter die Aufnahme mit T20" width="760">

Für eine eigene Ansicht setzt du die [Anzeigetafel-Karte](cards.de.md#anzeigetafel) mit `overlay` in eine Ansicht im Panel-Modus, am besten eine Unteransicht, aber nie die erste Ansicht eines Dashboards: Wer das Overlay verlässt, landet wieder in der ersten Ansicht.

Die Karte:

```yaml
type: custom:homedarts-scoreboard-card
overlay: chroma
overlay_layout: corner
overlay_color: "#FF00FF"
```

- **Auf dem Dashboard nimmt das Overlay das ganze Fenster ein** und verbirgt Home Assistant drumherum, auch die Kopfzeile und die Seitenleiste. **Escape** oder ein Doppelklick verlässt es, immer zu einer Seite von Home Assistant: zur Seite davor, wenn du von einer kamst, sonst zur ersten Ansicht des Dashboards, auch wenn der Tab vorher eine andere Website zeigte oder das Overlay allein läuft wie in OBS. Im Karteneditor und im Bearbeitungsmodus eines Dashboards zeigt sich das Overlay in der Karte, auf seiner Keyfarbe oder, durchsichtig, auf einem Schachbrett.
- **Einen Stream tippt niemand an:** Das Overlay hat keinen Bildschirm für ein neues Spiel, keinen Ruhemodus, kein Tastenfeld und keine Korrekturen; starte Spiele am Board, auf dem Handy oder auf dem Tablet am Board. Sein Caller bleibt still; der [Dart caller](automations.de.md#dart-caller) oder der [Practice caller](automations.de.md#practice-caller) ruft das Spiel stattdessen über deine Lautsprecher aus.
- **Eigene Farben:** Das Overlay behält helle Schrift auf dunklen Tafeln, über jedem Bild und mit jedem Theme, in der Akzentfarbe der Karte für den Spieler am Board und in Gold für den Sieger. Auf einer Keyfarbe lässt es das Leuchten eines großen Moments weg, das ein Chroma Key als Rand stehen ließe; das Konfetti bleibt.
- **Clips deiner Highlights:** Mit einer *Clip camera* nimmt das [Highlight-Foto](automations.de.md#highlight-photo) jeden großen Moment auch als Clip auf, ab ein paar Sekunden vor dem Dart, den die [Highlight-Galerie](automations.de.md#highlight-galerie) abspielt.

## Tipps

- **Filme bei den großen Momenten:** Hol einen Clip für die 180, den Game Shot oder das Match [auf die Anzeigetafel](films.de.md), wie im Bowlingcenter, und ein Fernseher neben dem Tablet kann dafür [die Bühne](films.de.md#ein-zweiter-bildschirm) sein.
- **Ein anderes Aussehen:** Ein [Skin](skins.de.md) gibt der Anzeigetafel andere Farben oder ein eigenes Bild, etwa die 3D-Halle von [Big Show](skins.de.md#big-show) oder die LEDs von [Pixel](skins.de.md#pixel), und du kannst selbst einen machen.
- **Die Live-Karte auf einem zweiten Bildschirm:** Ein Handy oder zweites Tablet mit der [Live-Karte](cards.de.md#live-karte) zeigt die Scheibe mit jedem Dart dort, wo er gelandet ist, neben der Anzeigetafel.
- **Bilder der Spieler:** [Verknüpfe die Spieler mit Personen](statistics.de.md#spieler-und-personen) von Home Assistant; Anzeigetafel, Spielauswahl und Ruhemodus zeigen ihre Bilder, und Spieler, die zu Hause sind, stehen vorn. Oder gib einem Spieler [ein Foto](#ein-foto-eines-spielers).
- **Licht und Ton:** Die [Lichtshow](automations.de.md#light-show) und der [Übungs-Caller](automations.de.md#practice-caller) reagieren auf dasselbe Spiel, mit den Lampen und Lautsprechern deines Zuhauses.
- **Mehrere Boards:** Jedes Board bekommt im automatischen Dashboard eine eigene Ansicht *Anzeigetafel*; für eine eigene Ansicht wählst du das Board im Editor der Karte.
- **Barrierefreiheit:** Die Anzeigetafel folgt deinem Theme mit Text, der in seinen Farben lesbar bleibt, meldet Screenreadern den Sieger, markiert den Spieler am Board, liest die Cricket-Marks als Wörter und die Herzen im Killer als Leben vor, behält den Fokus auf der Taste, die du gedrückt hast, und wünscht das Gerät reduzierte Bewegung, füllt sie den Turnierbaum ohne Gleiten und wechselt die Seiten des Ruhemodus ohne Überblendung. [Barrierefreiheit](cards.de.md#barrierefreiheit).

## Wenn etwas nicht passt

- **Darts werden nicht gezählt:** Die Erkennung ist gestoppt: Der Status oben rechts zeigt *Erkennung gestoppt*. In einem laufenden Spiel sagt das nach drei Sekunden ein großes Band über den Punkten, das man von der Wurflinie aus liest, auch mit jedem [Skin](skins.de.md), und hat die Taste **Erkennung starten**; auch der Start in der Spielauswahl schaltet sie ein, ebenso der [Board-Status](cards.de.md#board-status) und die Live-Karte. Rot ist das Band, wenn das Board nicht erreichbar ist oder [einen Fehler meldet](troubleshooting.de.md#das-board-meldet-einen-fehler) oder eine Kamera gestört ist; zählen die Darts trotzdem, geht es mit dem nächsten. Prüfe außerdem, dass *Übungsspiel* nicht auf *Aus* steht und kein [Online-Match](online-matches.de.md) das Board belegt.
- ***Board nicht erreichbar* während eines Spiels:** Der Board-PC oder sein Netzwerk ist weg. Das Spiel behält seine Punkte und wartet. Um inzwischen weiterzuspielen, tippe auf **Darts von Hand eintragen**: Das Tastenfeld erscheint auf diesem Bildschirm, und *Übungsspiel manuelle Eingabe* wird eingeschaltet. Ist das Board zurück, zählen seine Darts wieder; **Tastenfeld** oben räumt das Tastenfeld weg.
- ***Das Board wartet noch auf die Entnahme* während eines Spiels:** Das Board sieht seit 15 Sekunden eine Hand oder eine Entnahme, die nicht endet, und zählt keinen Dart. Zieht alle Darts und geht vom Board weg. Bleibt das Band, tippe auf **Erkennung neu starten**: Das dauert ein paar Sekunden, und das Spiel behält seine Punkte. Eine Aufnahme, die noch am Board steht, endet damit. Mehr unter [Nach einer Entnahme zählen keine Darts](troubleshooting.de.md#nach-einer-entnahme-zählen-keine-darts).
- **Der Bildschirm geht während eines Spiels aus:** Die Anzeigetafel lässt den Bildschirm nur im Vollbild an, tippe also oben rechts auf **Menü → Vollbild**. Safari und jeder Browser auf iPhone und iPad brauchen dafür außerdem eine `https://`-Adresse; wo es nicht geht, sagt die Anzeigetafel das einmal. Schalte sonst die automatische Bildschirmabschaltung des Tablets aus, oder den Bildschirmschoner eines Kiosks; siehe [Vollbild](#vollbild).
- **Der Caller bleibt stumm:** Tippe nach jedem Neuladen der Seite einmal auf **Menü → Caller**: Browser spielen Ton erst nach einem Tipp ab. Prüfe die Lautstärke des Geräts.
- **Der Caller spricht trotz Voice-Pack mit der Stimme des Browsers:** Der Name des Packs ist der Name seines Ordners in `homedarts/voices` des Medienordners, in derselben Groß- und Kleinschreibung. Ansagen, für die das Pack keine Datei hat, spricht immer der Browser; siehe die [Dateien eines Packs](#voice-packs). Dateien, die nach dem Einschalten des Callers kopiert wurden, zählen nach dem nächsten Tipp auf **Menü → Caller**.
- **Eine Stimme von anderen lädt nicht:** Home Assistant selbst muss `github.com` und `githubusercontent.com` erreichen, ohne Proxy. Eine Firewall für Geräte des Smart Homes oder ein DNS-Filter hält es vielleicht auf. Die Meldung in den Einstellungen sagt, was GitHub oder das Netzwerk geantwortet hat. Ohne einen Weg dorthin [entpackst du die Stimme selbst](#stimmen-von-anderen).
- **Die Spielauswahl öffnet sich nicht:** Sie öffnet sich nie in der Vorschau des Karteneditors und nicht mit `lobby: false`.
- **Nach einem Update zeigt der Bildschirm eine alte Version der Karte:** Er lädt die neue von selbst, sobald niemand spielt oder tippt, siehe [nach einem Update](#nach-einem-update). Lade die Seite neu, um sie sofort zu haben. In der Home-Assistant-App nutzt du *Einstellungen → Companion-App → Fehlerbehebung → Frontend-Cache zurücksetzen*.
- **Der Ruhemodus beginnt während eines Spiels:** Der Ruhemodus wartet `idle_after` Sekunden ohne Darts und Tippen, und nur, wenn kein Spiel läuft oder das Spiel entschieden ist. Erhöhe `idle_after` oder setze `idle: false`.
- **Ein Tipp auf einen Dart bewirkt nichts:** Der Dart gehört dem Bot, die Karte hat `corrections: false`, oder es ist die Vorschau des Karteneditors.
- **Das Tastenfeld erscheint nicht:** Auf dem Fernseher mit [Home Assistant Cast](#auf-dem-fernseher-mit-home-assistant-cast), wo niemand tippt, erscheint es nie. Sonst braucht es `keypad: true` in der Karte (im automatischen Dashboard: seine Einstellungen, *Ansicht Anzeigetafel*) und eingeschaltete *Übungsspiel manuelle Eingabe*, und es wartet, solange der Bot am Board ist. An einer [Dartscheibe ohne Autodarts](without-autodarts.de.md) erscheint es, außer die Karte setzt `keypad: false`, und an einer [über Bluetooth](bluetooth.de.md), sobald die Karte `keypad: true` setzt. Auf einem Bildschirm, auf dem **Tastenfeld** oben in der Karte es ausgeblendet hat, zeigt es ein Tipp darauf wieder.
- **OBS zeigt die Anmeldeseite von Home Assistant:** Klicke die Browserquelle mit der rechten Maustaste an, wähle **Interagieren** und melde dich als Benutzer für OBS an; lass *Quelle herunterfahren, wenn nicht sichtbar* aus, damit sie angemeldet bleibt.
- **Das Overlay zeigt sich auf grünem Grund:** Es steht auf `chroma`: Füge der Quelle in OBS den Filter **Chroma Key** mit der Keyfarbe hinzu, oder stelle es auf `transparent`.
- **OBS zeigt Home Assistant rund um das Overlay:** Die Browserquelle von OBS vor Version 31 ist zu alt, um das Overlay über die Seite zu legen, die es dann in der Karte zeigt: Aktualisiere OBS.
- **Das Overlay verdeckt das Dashboard, und *Dashboard bearbeiten* ist nicht erreichbar:** Öffne die Adresse der Ansicht mit `?edit=1` am Ende, etwa `http://homeassistant.local:8123/darts/overlay?edit=1`: Im Bearbeitungsmodus zeigt sich das Overlay in der Karte, die du dann bearbeiten oder löschen kannst.
- **Das Overlay zeigt nichts:** Es läuft kein Spiel: Zwischen den Spielen überlässt das Overlay das Bild dem Stream. Starte ein Spiel, und das Board erscheint.
- **Kein Bild neben einem Namen:** Der Spieler hat kein [Foto](#ein-foto-eines-spielers) und ist mit keiner Person verknüpft, oder die Person hat kein Bild. Siehe [Spieler und Personen](statistics.de.md#spieler-und-personen).

Mehr Hilfe: [Fehlerbehebung](troubleshooting.de.md).
