---
description: "Partyspaß auf der Dart-Anzeigetafel: kleine Überraschungen für drei Doppel, die nächste 26 oder die beste Aufnahme bisher, wie oft sie kommen und ob sie necken."
---

# Partyspaß: kleine Überraschungen für jeden

[← Dokumentation](README.de.md) · [English](tricks.md)

Die meisten Menschen werfen nie eine 180. Aber jeder wirft 26, trifft aus Versehen drei Doppel oder setzt alle drei Darts neben das Board, und genau darüber lacht ein Abend. Deshalb sucht die [Anzeigetafel](scoreboard.de.md) in jeder Aufnahme nach etwas Besonderem, und hin und wieder springt ein kleines Bild herein, mit einem Titel zum Schmunzeln. Wir nennen sie Kunststücke.

<img src="images/de/tricks-evening.svg" alt="Die Sticker für den Verlauf eines Matches: Vorhang auf, Höhenflug, Wie ein Uhrwerk, Phönix ist zurück, Auf der Überholspur, Turbo-Schildkröte und mehr, jeder eine runde Plakette mit einer kleinen Szene und dem Titel auf einem Band" width="760">

Du musst nichts dafür tun: Es klappt in jedem Spiel, auf Handy, Tablet und Fernseher, und für Anfänger so oft wie für starke Spieler.

**Auf dieser Seite:** [Was du siehst](#was-du-siehst) · [Wie oft](#wie-oft) · [Necken](#necken) · [Dein eigener Dart](#dein-eigener-dart) · [Die Kunststücke](#die-kunststücke) · [Es gibt noch mehr](#es-gibt-noch-mehr) · [Dein eigener Film](#dein-eigener-film) · [Das Licht macht mit](#das-licht-macht-mit) · [Wie oft, gemessen](#wie-oft-gemessen)

## Was du siehst

- **Ein Sticker** mit einer kleinen Szene platzt mitten in die Anzeigetafel, groß und über alles hinweg. Nach anderthalb Sekunden fliegt er in die größte Lücke neben den Punkten, der Kreidetafel und der Punktekarte, und bevor drei Sekunden um sind, ist er weg. Der nächste Dart beendet ihn sofort.
- **Niemand muss auf ihn warten.** Wo schon wieder jemand werfen kann, etwa nach dem Überwerfen mit dem ersten Dart, beginnt er klein in der Lücke, und er macht Platz, sobald der nächste Spieler dran ist. Ein Tipp beendet ihn auch und tut, was er sollte: Ein Knopf geht beim ersten Tipp, egal wo der Sticker gerade ist. Während du Darts mit den Tasten eingibst, bleiben die Tasten frei.
- **Höchstens einer je Aufnahme,** und erst nach ihrem letzten Dart. Ein größerer Moment kommt ohne: ein Leg, 140 oder mehr, oder ein Spieler, der raus ist.
- **Einer von zwanzig kommt in Gold,** so groß wie die Anzeigetafel und mit Sternen ringsum. Glückspilz.
- **Manche Gags wachsen** mit dem Abend: Die zweite 26 ist nicht mehr dasselbe Frühstück wie die erste, egal wer sie wirft, und mehr Darts in der Wand bedeuten mehr Pflaster. Jeder ist größer als der davor. Ein Abend geht über die Matches hinweg weiter und endet nach sechs Stunden ohne Dart.
- **Mit eingeschaltetem Ton** hat jeder eine kleine Melodie von einer Sekunde. Der Lautsprecher dafür erscheint mit dem ersten Kunststück oben auf der Anzeigetafel; mit dem Caller ist *Caller* der Knopf für beides.
- **Wo ein Gerät weniger Bewegung wünscht,** steht der Sticker still und gibt die Punkte genauso früh wieder frei.
- **Über einem Stream** kommt keiner, außer du setzt `tricks` für das Overlay selbst. Dann kommt er nur im Layout *full*, und über dem Video wird nichts dunkel.

Ein [Skin](skins.de.md) kann eigene Bilder für die Kunststücke haben. Hat er keins, zeigt sich der Sticker, aber nie anstelle dessen, was der Skin für die Punkte hat.

## Wie oft

Eine Überraschung, die jedes Mal kommt, ist keine. Also entscheidet der Zufall, und je länger ein Spieler keine hatte, desto sicherer kommt die nächste. Ein seltenes Kunststück wie drei Doppel kommt beim ersten Mal in einem Match immer. Niemand bekommt in einem Match dasselbe zweimal hintereinander. Alle Bildschirme eines Boards zeigen dasselbe. Der [Bot](games.de.md) bekommt keins, aber auf seine Punkte kannst du antworten oder sie nachmachen.

*Partyspaß* im Abschnitt *Große Momente* der Anzeigetafel-Karte oder des [automatischen Dashboards](cards.de.md#automatisches-dashboard) sagt, wie viel du davon willst:

| Einstellung | Option | Wie oft |
| --- | --- | --- |
| *Party* | `tricks: party` | Etwa jede vierte Aufnahme |
| *Normal* | `tricks: normal` | Etwa jede achte Aufnahme; das ist die Voreinstellung |
| *Selten* | `tricks: rare` | Nur bei seltenen Darts |
| *Aus* | `tricks: "off"` | Nie |

```yaml
type: custom:homedarts-scoreboard-card
tricks: party
teasing: true
```

*Feiern mit: Nichts* schaltet auch die Kunststücke aus, und mit *Leuchten und Konfetti* ist der Sticker von Anfang an klein. *Welche Momente* nimmt eine Art davon weg: [Jubel und Scherze](films.de.md#einstellungen) gehören zu den kleinen Überraschungen, Neckendes zu dem, was schiefgeht.

## Necken

Manche Kunststücke zwinkern Darts zu, die danebengehen. Der Witz geht auf die Darts, die Wand und das Board, nie auf den Menschen: Niemand wird ausgelacht, und nirgends steht *Fail*.

- **Nie zweimal hintereinander** für denselben Spieler, egal welche Einstellung du gewählt hast.
- **Mehr Jubel als Necken:** Wer geneckt wurde, wird erst bejubelt, bevor wieder etwas neckt, und das den ganzen Abend lang.
- **Kein Jubel für das, was schiefging:** Drei Doppel in einer überworfenen Aufnahme sind kein Grund zum Feiern, eine halbierte Punktzahl auch nicht.
- **Nach drei schwachen Aufnahmen in Folge** kommt etwas Nettes, und nichts neckt mehr, bis es besser läuft.
- **Lieber gar nicht?** Schalte *Auch necken, wenn Darts danebengehen* aus (`teasing: false`), zum Beispiel für Kinder. Alles andere bleibt.

## Dein eigener Dart

Jeder Spieler hat einen kleinen Dart, den Helden dieser Bilder: Wirfst du etwas Besonderes, springt deiner herein. Zieh ihn an, mit einem Tipp auf den kleinen Dart neben deinem Namen, auf der [Spielerkarte](cards.de.md#spielerkarte) oder in der [Spielauswahl](cards.de.md#spielauswahl): acht Farben, acht Gesichter und acht Hüte, oder der Würfel für eine Überraschung. Das darf jeder, der am Board spielen darf, nicht nur ein Administrator, und es gilt an jedem Board bei dir zu Hause, das dich kennt.

<img src="images/de/dress-dart.png" alt="Der Editor eines Darts auf einem Tablet: der Dart von Alex, groß, mit Farbe, Gesicht und Hut, daneben drei Reihen runder Auswahlknöpfe, darunter derselbe Dart heiß, mit Pflaster, müde und mit Umhang" width="760">

- **Du musst nichts tun.** Was du nicht wählst, entscheidet dein Name, auf jedem Bildschirm gleich: Ein eigener Hut lässt die Farbe, wie sie war. Zwei Spieler eines Spiels, die nie gewählt haben, haben nie dieselbe Farbe.
- **Er lebt mit:** heiß nach drei guten Aufnahmen in Folge, mit Pflaster nach einem Bust bis zu deiner nächsten Aufnahme, die zählt, und müde zwischen elf Uhr nachts und fünf Uhr morgens, bis ihn eine Aufnahme ab 100 weckt, in einem Spiel ohne Punkte eine gute. Gut ist eine Aufnahme, die mindestens so gut ist wie dein Schnitt in diesem Match.
- **Die erste 180 bringt einen Umhang,** für immer, auch wenn sie lange her ist.
- **Ein Gast ohne Namen** hat einen Dart für den Abend, behält ihn auf einem anderen Platz und nimmt ihn mit, wenn er einen Namen bekommt.
- **Der Bot** hat einen Roboter, den sonst niemand tragen kann.

Auf dem Handy bleibt der Dart im Blick, während du durch die Auswahl scrollst:

<img src="images/de/dress-dart-phone.png" alt="Der Editor eines Darts auf einem Handy: oben der Dart, darunter die Auswahl" width="300">

## Die Kunststücke

55 Kunststücke stehen hier. Der Name in der letzten Spalte ist für Filme, Automationen und Skins.

### Darts, die jeder wirft

<img src="images/de/tricks-everybody.svg" alt="Die Sticker für Darts, die jeder wirft: Doppeldecker, Doppelt hält besser, Triple-Alarm, Die wilden Zwanziger, Es sind Drillinge, Klopf, klopf, klopf und mehr, jeder eine runde Plakette mit einer kleinen Szene und dem Titel auf einem Band" width="760">

| Titel | Wann es kommt | Name |
| --- | --- | --- |
| Doppeldecker! | Drei Doppel | `three_doubles` |
| Doppelt hält besser! | Zwei Doppel | `two_doubles` |
| Triple-Alarm! | Drei Triple | `three_triples` |
| Die wilden Zwanziger! | Drei Darts in der 20, egal in welchem Ring | `three_twenties` |
| Es sind Drillinge! | Dreimal dieselbe Zahl, in verschiedenen Ringen | `three_of_a_kind` |
| Klopf, klopf, klopf! | Dreimal genau dasselbe Feld | `same_bed` |
| Shanghai-Drache! | Single, Doppel und Triple einer Zahl | `shanghai_hand` |
| Gruppenkuscheln! | Drei Darts innerhalb von zwei Zentimetern, auf einem Board mit Kameras | `tight_group` |
| Gute Nachbarn! | Drei Zahlen, die auf dem Board nebeneinander liegen, etwa 1, 20 und 5 | `neighbours` |
| Einmal um die Welt! | Drei Zahlen, die auf dem Board weit auseinander liegen | `world_tour` |
| Straße frei! | Drei Zahlen in Folge, etwa 4, 5 und 6 | `straight` |
| Der Stier ist los! | Zwei Bulls oder mehr | `both_bulls` |
| Dreimal scharf! | Alle drei Darts in roten Feldern | `all_red` |
| Grüne Welle! | Alle drei Darts in grünen Feldern | `all_green` |
| Kunterbunt! | Drei Felder in drei Farben | `checkerboard` |
| Einmal Dart-Sandwich! | Der erste und der letzte Dart im selben Feld, dazwischen ein anderes | `sandwich` |
| Es geht aufwärts! | Jeder Dart bringt mehr als der davor | `upstairs` |
| Rutschpartie! | Jeder Dart bringt weniger als der davor | `slide` |
| Super-Dart hilft! | Zwei Darts für fast nichts, und dann einer für 25 oder mehr | `rescue` |
| Schnapszahl! Prost! | 11, 22, 33 und so weiter, geworfen oder als Rest | `repdigit` |
| Genau hundert! | Genau 100 | `ton` |
| Echo … Echo … Echo | Dieselbe Punktzahl wie in deiner Aufnahme davor | `echo` |
| Nachgemacht! | Dieselbe Punktzahl wie der Spieler vor dir | `copycat` |
| Und Konter! | Eine Antwort, die 80 oder mehr des Spielers vor dir übertrifft | `counter` |
| Punktlandung! | Lässt genau 40, 32, 16 oder 8 übrig | `landing` |

Was mit Punkten zu tun hat, kommt in den Spielen, in denen es um sie geht, also X01, Count-Up und Gotcha, und nur, wenn jeder Punkt zählt.

### Dein Match

| Titel | Wann es kommt | Name |
| --- | --- | --- |
| Vorhang auf! | Das erste Doppel, Triple oder Bull des Matches, nach drei Aufnahmen ohne | `premiere` |
| Höhenflug! | Deine beste Aufnahme im Match, und zwar deutlich, in jedem Spiel, das Punkte, Runs, Marks oder Schläge zählt | `best_so_far` |
| Wie ein Uhrwerk! | Drei Aufnahmen in Folge, die höchstens fünf Punkte auseinander liegen | `steady` |
| Phönix ist zurück! | Viel mehr als sonst direkt nach einer Aufnahme unter 10, oder nach zwei Aufnahmen für nichts | `phoenix` |
| Auf der Überholspur! | Die Führung, nach drei Aufnahmen im Rückstand | `overtake` |
| Turbo-Schildkröte! | Die Führung, nach 100 Punkten Rückstand | `comeback` |
| Dauerbrenner! | Jeder hundertste Dart eines Matches | `long_night` |
| Kopf hoch! | Die dritte schwache Aufnahme in Folge: etwas Nettes, und nichts Neckendes, bis es besser läuft. Darts auf ein Doppel machen eine Aufnahme nie schwach | `cheer_up` |

### Darts, die danebengehen

<img src="images/de/tricks-wrong.svg" alt="Die Sticker für Darts, die danebengehen: Luftnummer, Frühstück ist fertig, Einsame Spitze, Beim Nachbarn abgegeben, Die Luft ist raus, Kurzbesuch und mehr, jeder eine runde Plakette mit einer kleinen Szene und dem Titel auf einem Band" width="760">

| Titel | Wann es kommt | Name |
| --- | --- | --- |
| Luftnummer! | Drei Darts neben dem Board, oder eine Aufnahme, die jemand auslässt | `three_misses` |
| Frühstück ist fertig! | 26 mit 20, 5 und 1 | `breakfast` |
| Einsame Spitze! | 5 Punkte oder weniger, aber nicht 0 | `lonely_one` |
| Beim Nachbarn abgegeben! | Zwei Darts in den Nachbarn der Zahl, auf die du gezielt hast, und keiner darin | `wrong_door` |
| Die Luft ist raus! | 20 oder weniger direkt nach 80 oder mehr | `crash` |
| Kurzbesuch! | Überworfen mit dem ersten Dart | `first_dart_bust` |
| Land unter! | Zum zweiten Mal in Folge überworfen | `serial_bust` |
| Endstation: 1 | Überworfen, weil 1 übrig bleibt | `on_one` |
| Auf Zehenspitzen weg! | Drei Darts aufs Doppel, und keiner drin | `double_trouble` |
| Um Haaresbreite! | Ein Dart keine drei Millimeter neben seinem Doppel, auf einem Board mit Kameras | `wire` |
| Falsches Zimmer! | Lässt 169, 168, 166, 165, 163, 162 oder 159 übrig, was niemand in einer Aufnahme auscheckt | `bogey` |

### Nur in einem Spiel

<img src="images/de/tricks-games.svg" alt="Die Sticker, die nur ein Spiel hat: Weißes Ross, Heute Ruhetag, Ein Ass, Ab in den Sandkasten, Raus aus dem Stadion, Nur noch halbe Pizza und mehr, jeder eine runde Plakette mit einer kleinen Szene und dem Titel auf einem Band" width="760">

| Titel | Wann es kommt | Name |
| --- | --- | --- |
| Weißes Ross! | Cricket: drei Triple von drei Zahlen, die zählen | `white_horse` |
| Heute Ruhetag! | Cricket: drei Darts in Zahlen, die nichts mehr zählen | `closed_shop` |
| Ein Ass! | Golf: das Doppel | `hole_in_one` |
| Ab in den Sandkasten! | Golf: fünf Schläge | `bunker` |
| Raus aus dem Stadion! | Baseball: vier Runs oder mehr | `home_run` |
| Nur noch halbe Pizza! | Halve-It und Bermuda: die Punkte werden halbiert | `diet` |
| Rache ist süß! | Killer: ein Leben von dem Spieler, der dir das letzte genommen hat | `revenge` |
| Eigentor! | Killer: das eigene Doppel | `own_goal` |
| Sieben Leben! | Killer: dein letztes Leben hält noch eine Runde länger | `nine_lives` |
| Zurück auf Anfang! | Gotcha: jemand muss kurz vor dem Ziel zurück | `back_to_start` |
| Siebenmeilenstiefel! | Round the World: drei Ziele mit einer Aufnahme | `seven_leagues` |

## Es gibt noch mehr

6 weitere Kunststücke stehen nirgends. Finde sie.

## Dein eigener Film

Ein [eigener Film](films.de.md) kommt vor dem Sticker. Nenne ihn nach dem Kunststück, etwa `breakfast.mp4` für die 26 oder `three_doubles.mp4`; `trick.mp4` läuft bei jedem, das keinen eigenen Film hat. Ein Film für die Punkte, etwa `26.mp4`, läuft jedes Mal, wenn sie fallen, und der Sticker bleibt dann weg.

## Das Licht macht mit

Jedes Kunststück ist auch ein [Board-Ereignis](entities.de.md#board-ereignisse), `trick`, eine Automation kann also etwas daraus machen. [Licht in der Farbe der Stimmung](automations.de.md#licht-in-der-farbe-der-stimmung) zeigt, wie.

## Wie oft, gemessen

Die Zahlen oben sind nicht geraten: Der [Bot](games.de.md) von HomeDarts hat auf jeder von drei Stufen 200 Legs 501 mit Double Out gegen sich selbst gespielt.

| Average des Spielers | Aufnahmen im Leg | *Party* | *Normal* | *Selten* | Jubel | Scherze | Neckendes | Trost |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 25, ein Anfänger | 35 | alle 4,3 Aufnahmen | alle 8,0 | alle 29 | 30 % | 49 % | 19 % | 2 % |
| 50, im Verein | 18 | alle 3,7 Aufnahmen | alle 7,2 | alle 35 | 40 % | 46 % | 15 % | 0 % |
| 85, ein starker Spieler | 11 | alle 3,8 Aufnahmen | alle 7,7 | alle 43 | 63 % | 32 % | 5 % | 0 % |

Gezählt sind die Aufnahmen beider Spieler zusammen, und die Anteile sind die von *Party*; *Kopf hoch!* ist der Trost. Ohne Necken bekommt ein Anfänger mit *Party* alle 5,3 Aufnahmen eins und mit *Normal* alle 9,5.

Die anderen Spiele bringen etwa so viele. Mit *Normal* eins in so vielen Aufnahmen:

| Average des Spielers | 101 | Cricket | Killer | Golf | Halve-It | Baseball | Shanghai |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 25, ein Anfänger | 9,4 | 9,3 | 9,4 | 9,7 | 8,9 | 9,2 | 8,8 |
| 50, im Verein | 8,2 | 8,1 | 7,8 | 8,4 | 7,0 | 8,2 | 8,4 |
| 85, ein starker Spieler | 8,7 | 6,9 | 6,9 | 6,7 | 5,4 | 6,4 | 6,4 |

In jedem davon wird jeder öfter bejubelt als geneckt, auch ein Anfänger.
