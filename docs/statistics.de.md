---
description: "Dein 3-Dart-Average, Trefferbilder deiner Darts, Bestleistungen, Doppelquote und Spielerprofile mit Abzeichen und Wochentrends, in Home Assistant."
---

# Statistik und Spieler

[← Dokumentation](README.de.md) · [English](statistics.md)

Jeder Dart, den das Board erkennt, wird in Home Assistant zu einer Zahl: dein 3-Dart-Average, wohin deine Darts fliegen, deine Bestleistungen, deine Doubles und für jeden Spieler mit Namen ein Profil mit Abzeichen, Wochentrends und direkten Vergleichen. Alles bleibt bei dir zu Hause, übersteht Neustarts und füllt die Langzeitstatistik von Home Assistant, sodass du deine Entwicklung über Wochen und Monate siehst.

<img src="images/de/dashboard-strategy.png" alt="Die Trainingsansicht des automatischen Dashboards: die Trainingskarte mit 3-Dart-Average, Trefferbild, Statistik, Bestleistungen und letzten Aufnahmen, die Doubles-Karte und die Grafiken der Darts pro Tag und des 3-Dart-Averages" width="760">

**Auf dieser Seite:** [Wo du was findest](#wo-du-was-findest) · [Trainingssessions](#trainingssessions) · [Wirst du besser?](#wirst-du-besser) · [Bestleistungen, Serie und Tagesziel](#bestleistungen-serie-und-tagesziel) · [Trefferbild und Dart-Positionen](#trefferbild-und-dart-positionen) · [Wohin zielen](#wohin-zielen) · [Fortschritt über die Zeit](#fortschritt-über-die-zeit) · [Doppelanalyse](#doppelanalyse) · [Spielerprofile](#spielerprofile) · [Der Abend](#der-abend) · [Wertung](#wertung) · [Erfolge](#erfolge) · [Trends und Streuung](#trends-und-streuung) · [Bestenliste](#bestenliste) · [Spieler und Personen](#spieler-und-personen) · [Wochenbericht](#wochenbericht) · [Trainingskalender](#trainingskalender) · [Export](#export) · [Backups](#backups) · [Deine Daten](#deine-daten)

## Wo du was findest

| Wo | Was es zeigt |
| --- | --- |
| [Trainingskarte](cards.de.md#trainingskarte) | Ob du [besser wirst](#wirst-du-besser) und was du als Nächstes übst; die laufende Session: 3-Dart-Average, Trefferbild nach Feldern, Zahlen oder Dart-Positionen für die Session oder jeden Spieler, die Zielkarte, Statistik, Bestleistungen, letzte Aufnahmen und vergangene Sessions |
| [Spielerkarte](cards.de.md#spielerkarte) | Statistik und Bestleistungen jedes Spielers mit Namen, Abzeichen, Wochentrends und Streuung, [wer heute was gewonnen hat](#der-abend), direkte Vergleiche, letzte Matches und der Export |
| [Bestenliste](cards.de.md#bestenliste) | Die Rekorde aller Spieler, insgesamt, in den letzten vier Wochen oder in dieser Woche |
| [Doubles-Karte](cards.de.md#doubles-karte) | Die Quote jedes Doubles, für alle oder einen Spieler |
| Ansichten *Training* und *Spieler* des [automatischen Dashboards](cards.de.md#automatisches-dashboard) | Trainingskarte, Doubles-Karte und Grafiken der Darts pro Tag, des 3-Dart-Averages, der Legs pro Tag und der Quoten des Übungsspiels; Spielerkarte und Bestenliste |
| [Ruhemodus](scoreboard.de.md#zwischen-den-spielen-ruhemodus) der Anzeigetafel | Die Bestenliste, die Bestleistungen des Boards, die Darts von heute und das letzte Match |
| Kalender von Home Assistant | Jede Session und jedes Match des letzten Jahres im [Trainingskalender](#trainingskalender) |
| Dein Handy | Der [Wochenbericht](#wochenbericht) |
| [Sensoren](entities.de.md) | Jeder Wert, für eigene Karten, Grafiken und Automationen |

## Trainingssessions

<picture>
  <source media="(prefers-color-scheme: light)" srcset="images/de/training-card-light.png">
  <img src="images/de/training-card.png" alt="Trainingskarte mit 3-Dart-Average, Trefferbild, Statistik-Kacheln, häufigsten Feldern, Bestleistungen und letzten Aufnahmen" width="760">
</picture>

Eine Trainingssession zählt die Darts, die du wirfst, egal was du spielst: ein Online-Match, ein Übungsspiel oder nur ein paar Aufnahmen auf die 20.

- **Beginn:** Mit *Sessions automatisch starten* (Standard) startet der erste Dart eine Session. Du kannst eine auch bewusst starten, mit *Session starten* auf der Trainingskarte oder dem Schalter *Trainingssession*.
- **Ende:** *Session beenden* auf der Karte oder automatisch nach der Pause, die in *Session-Timeout* eingestellt ist. `0`, der Standard, lässt eine Session laufen, bis du sie beendest. *Neue Session* beendet die laufende Session und startet die nächste.
- **Was zählt:** Darts, Punkte, 3-Dart-Average, Aufnahmen, die höchste Aufnahme, 100+-, 140+- und 180er-Aufnahmen, Triples, Doubles, Bulls, Fehlwürfe und die Treffer jedes Feldes. Eine Aufnahme zählt als 100+, 140+ oder 180, sobald ihre Darts gezogen werden. Korrekturen des Boards oder auf der Anzeigetafel ändern die Summen mit, eine [zurückgenommene Aufnahme](games.de.md#korrekturen-und-von-hand-eingegebene-darts) verlässt sie, bis sie erneut verbucht wird, und [von Hand eingegebene Darts](games.de.md#korrekturen-und-von-hand-eingegebene-darts) zählen wie erkannte; die Darts des [Bots](games.de.md#gegen-den-bot-spielen), die beim [Ausbullen](games.de.md#ausbullen) und Darts, die beim Start von Home Assistant im Board stecken, zählen nicht.
- **Verlauf:** Die letzten 20 Sessions bleiben mit ihren Summen erhalten; die Trainingskarte zeigt die letzten fünf. *Average der letzten Session* hält den 3-Dart-Average jeder beendeten Session, sein Verlauf ist also deine Entwicklung von Session zu Session.
- **Nur deine Spiele in HomeDarts:** Wer auch in der Autodarts-App spielt, stellt [*Was zählt*](entities.de.md#was-zählt) auf *Nur Spiele in HomeDarts*. Darts außerhalb eines Spiels zählen dann für nichts auf dieser Seite.
- **Automationen:** `session_started` und `session_ended` starten die [Routine für Trainingssessions](automations.de.md#training-session-routine), und der [Trainingsbericht](automations.de.md#training-report) schickt deinen Tag.

[Alle Trainingsentitäten](entities.de.md#trainingssession) · [So wird gezählt](how-it-works.de.md#trainingssession)

## Wirst du besser?

Der 3-Dart-Average eines Abends kann das nicht sagen: Hundert Darts auf Doubles ziehen ihn nach unten, so gut sie auch landen. Deshalb betrachtet die Trainingskarte vier Fähigkeiten für sich, über die Tage, an denen du sie geübt hast, und beantwortet zwei Fragen: Wird es besser, und was solltest du als Nächstes üben?

<img src="images/de/training-form.png" alt="Der Abschnitt Wirst du besser der Trainingskarte für Alex: beim Treffen einer Zahl besser; beim Punkten, bei Doubles und Checkouts etwa gleich. Darunter ein Balken für jede der vier Fähigkeiten auf der Skala des 3-Dart-Averages, die Doubles weit hinter den anderen, und Als Nächstes üben: Doubles, mit dem Doppeltraining und Bob's 27 hinter der Taste Starten" width="480">

| Fähigkeit | Was zählt |
| --- | --- |
| **Punkten** | Die Punkte einer X01-Aufnahme, die über 170 beginnt, wo jeder Dart auf Punkte geht, und von [99 auf Triple 20](games.de.md#99-auf-triple-20) |
| **Zahlen treffen** | Die Darts, die ihre Zahl treffen, bei Around the Clock und im Singles-Training |
| **Doubles** | Die Darts, die das Double treffen, auf das sie geworfen wurden, in jedem Spiel |
| **Checkouts** | Die Finishes des Checkout-Trainings und des 121-Checkouts |

- **Besser, schlechter oder gleich:** Die neuere Hälfte deiner Trainingstage wird mit der älteren verglichen, von den letzten 16 Tagen mit dieser Fähigkeit. Bei vier Abenden in der Woche gibt es nach zwei Wochen eine Antwort. Wenige Darts sagen wenig, deshalb gilt als *etwa gleich*, was Zufall sein kann; alle vier zusammen zeigen eine Änderung früher.
- **Eine Skala:** Die Balken zeigen den 3-Dart-Average von jemandem, der so wirft. Wer 50 im Average spielt, trifft 18 % der Darts auf ein Double und schafft 63 % der Finishes von 61 bis 100 in drei Aufnahmen. Der kürzeste Balken bremst dich am meisten. [Woher die Skala kommt](how-it-works.de.md#die-form-eines-spielers).
- **Als Nächstes üben** nennt die schwächste Fähigkeit oder eine, über die noch nichts bekannt ist, und **Starten** beginnt etwa eine Viertelstunde Training dafür: den Plan [*Schwachstelle*](games.de.md#trainingspläne). Das Checkout-Training nimmt dann die Finishes, die dir am meisten fehlen. Im automatischen Dashboard öffnet sich damit die Anzeigetafel.
- **Ohne danach zu suchen:** Die Anzeigetafel bietet ohne Spiel dasselbe Training statt des [Plans des Tages](games.de.md#trainingspläne) an. Der Trainingsbericht und der Wochenbericht enden mit dem, was besser wurde und was als Nächstes kommt, etwa *Alex wird besser: Doubles. Als Nächstes üben: Checkouts.*
- **Frag Assist:** „Werde ich besser?“ und „Was soll ich üben?“, mit dem Blueprint [Ask Assist about your darts](automations.de.md#ask-assist-about-your-darts).
- **Auch ohne Namen:** Wer allein spielt, braucht keinen Spielernamen. Die Karte zeigt, wer zuletzt allein geübt hat, oder den Spieler, den der Schalter über dem Trefferbild wählt.
- **In Automationen:** Der Sensor [*Als Nächstes üben*](entities.de.md#als-nächstes-üben) hat alles davon, zum Beispiel für die [Trainings-Erinnerung](automations.de.md#training-reminder). Das Ereignis [`form_improved`](entities.de.md#board-ereignisse) kommt am Ende einer Trainingssession, mit der eine Fähigkeit besser wurde, für jede Fähigkeit höchstens einmal in vier Wochen.

## Bestleistungen, Serie und Tagesziel

Home Assistant behält den besten Wert jeder Bestleistung und meldet `personal_best`, wenn du eine übertriffst, etwa für die [Lichtshow](automations.de.md#light-show):

| Bestleistung | Aus |
| --- | --- |
| Höchste Aufnahme | Einer Aufnahme mit bis zu drei Darts, nach den Punkten, die ihr Spiel zählt: keine bei Cricket |
| Höchster Checkout | Gewonnenen X01-Legs mit Double-Out, auch im Team-Match, für den Spieler, der ausgecheckt hat |
| Wenigste Darts für 101 bis 1001 | Gewonnenen X01-Legs mit Double-Out, nicht im Team-Match, gezählt von den Startpunkten des Legs |
| Beste Marks pro Runde im Cricket | Gewonnenen Cricket-Legs, nicht im Team-Match |
| Bester Session-Average | Beendeten Sessions mit mindestens 30 Darts |
| Around the Clock, Doppeltraining | Den wenigsten Darts eines beendeten Spiels |
| Bob's 27, Catch 40, JDC Challenge, Singles-Training, 99 auf Triple 20 | Der höchsten Punktzahl |
| Checkout-Training, 121-Checkout | Dem höchsten gecheckten Rest |
| Längste Serie | Tagen in Folge mit mindestens einem Dart |

- **Trainingsserie:** die Tage in Folge mit mindestens einem Dart. Der heutige Tag unterbricht sie nicht; ein ganzer Tag ohne Darts schon. Der Blueprint [Training reminder](automations.de.md#training-reminder) erinnert dich am Abend eines Tages ohne Darts.
- **Tagesziel:** Stelle *Tagesziel* auf die Darts, die du jeden Tag werfen willst. Die Trainingskarte zeigt einen Balken bis dorthin, und `daily_goal_reached` meldet einmal am Tag, wenn du es erreichst; der Training reminder erinnert dich, solange es offen ist.
- Der erste Wert jeder Bestleistung setzt sie still; gleiche Werte zählen nicht als neue Bestleistung.
- Eine [zurückgenommene Aufnahme](games.de.md#korrekturen-und-von-hand-eingegebene-darts) nimmt die Bestleistungen zurück, die sie aufgestellt hat, eine falsch erkannte 180 ist nach der Korrektur also kein Rekord; ihre Darts sind wieder die laufende Aufnahme und zählen weiter für den Tag, die Serie und das Tagesziel. Ein Dart zählt für den Tag einmal: Einer, den das nächste Zurücknehmen ganz wegnimmt, zählt nicht mehr, und ebenso einer, den das Board zurücknimmt, etwa weil er herausgefallen ist. Das Tagesziel wird trotzdem nur einmal am Tag gemeldet, auch wenn der Dart, der es erreicht hat, noch einmal geworfen werden muss; nur ein höheres Ziel, das du einstellst, meldet sich neu.

[Die Bestleistungen im Detail](entities.de.md#bestleistungen-serie-und-tagesziel) · [Welche Legs für welche Bestleistung zählen](how-it-works.de.md#bestleistungen-und-statistik)

## Trefferbild und Dart-Positionen

<img src="images/de/heatmap-modes.webp" alt="Animation: Das Trefferbild der Trainingskarte wechselt von Feldern zu Zahlen und den Dart-Positionen der Session, dann zu den Positionen und Feldern von Alex" width="620">

Das Trefferbild der Trainingskarte hat vier Modi, die die Umschalter über der Scheibe wählen:

- **Felder:** jedes Feld danach eingefärbt, wie oft du es getroffen hast, von einem dunklen Blauviolett (selten) bis zu einem hellen Gelb (am häufigsten), auch für farbenblinde Spieler und in Grau lesbar. Fahre mit der Maus über ein Feld für Anzahl und Anteil.
- **Zahlen:** Single, Double und Triple jeder Zahl zusammengefasst; das zeigt auf einen Blick, ob du zur 5 oder zur 1 abdriftest.
- **Positionen:** wo die Darts wirklich gelandet sind, aus den Positionen, die das Board meldet: eine geglättete Dichte mit den neuesten 300 Darts als Punkten und unter der Scheibe die [Streuung](#trends-und-streuung) an bis zu drei Feldern, auf die du gezielt hast. Bei der Session erscheinen die Darts der aktuellen Aufnahme sofort als blaue Pins; beim Ziehen gehen sie in die gespeicherten Darts über. Ein Dart neben der Scheibe samt Zahlenring wird nicht gezeichnet.
- **Zielpunkt:** wo du mit deiner eigenen Streuung die meisten Punkte pro Dart machst, siehe [Wohin zielen](#wohin-zielen).

<img src="images/de/training-live-positions.png" alt="Die Dart-Positionen der Session: eine Dichte um die 20 und das Bull, dazu die drei Darts der aktuellen Aufnahme, T20, S5 und das Bullseye, als blaue Pins" width="620">

Der zweite Umschalter wählt, wessen Darts es zeigt: die laufende Session oder einen Spieler mit Namen mit all seinen Treffern und den Positionen seiner letzten 1000 Darts. Die häufigsten Felder folgen der Wahl.

<img src="images/de/training-positions.png" alt="Das Trefferbild im Modus Positionen mit den Darts von Alex: eine Dichte um die Triple 20, die Doubles 16 und 8 und das Bull, darunter die Streuung an jedem davon" width="620">

```yaml
type: custom:homedarts-training-card
mode: positions
player: Alex
```

## Wohin zielen

Die Triple 20 bringt nur dann die meisten Punkte, wenn deine Darts eng beieinander landen. Je weiter sie streuen, desto mehr kostet ein Fehlwurf neben der 20, wo die 1 und die 5 liegen, und desto besser ist ein Punkt, dessen Felder ringsum mehr wert sind: die Triple 19 mit der 7 und der 16 daneben und bei weiter Streuung ein Punkt links vom Bull. Tibshirani, Price und Taylor haben das in *A statistician plays darts* (Journal of the Royal Statistical Society, Series A 174, 2011) ausgerechnet; die Zielkarte rechnet es mit deinen eigenen Darts.

<img src="images/de/training-aim.png" alt="Die Zielkarte von Alex: die Scheibe von Blauviolett bis Gelb nach den Punkten pro Dart an jedem Zielpunkt eingefärbt, am hellsten um die Triple 19, mit einem Ring am besten Zielpunkt; darunter der beste Zielpunkt, T19 mit 18,3 Punkten pro Dart, gegen die Triple 20 mit 17,3 und das Bull mit 15,7, und die Streuung, aus der sie stammt" width="620">

- **Aus deinen Darts:** Die Karte braucht 30 Darts, die du auf ein Triple geworfen hast, unter deinen letzten 1000 gespeicherten Darts. In X01 zielt jeder Dart einer Aufnahme zum Punkten auf die Triple 20; Checkout-Wege und Stellwürfe zielen auch auf andere Triples. Bis dahin sagt die Karte, wie viele Darts noch fehlen.
- **Die Karte:** jede Stelle der Scheibe nach den Punkten pro Dart eingefärbt, die du machst, wenn du dorthin zielst, von 60 % des Besten (Blauviolett) bis zum Besten (Gelb). Ein Ring markiert den besten Zielpunkt.
- **Unter der Scheibe:** der beste Zielpunkt mit seinen Punkten pro Dart, die Punkte pro Dart der Triple 20, der Triple 19 und des Bulls mit dem, was sie weniger bringen, und die Streuung, aus der die Karte stammt: seitlich, in der Höhe und wo deine Darts im Mittel landen.
- **Für die Session oder einen Spieler,** wie der zweite Umschalter es wählt.

| Streuung (Standardabweichung) | Bester Zielpunkt bei runder Streuung |
| --- | --- |
| bis etwa 16 mm | die Triple 20 |
| etwa 17 bis 34 mm | die Triple 19, ab etwa 30 mm auch die Triple 7 oder die 7 daneben |
| etwa 35 bis 50 mm | die Singles der 7 und der 16, links unterhalb des Bulls |
| ab etwa 55 mm | die Singles links vom Bull auf seiner Höhe oder das Bull selbst: je weiter die Streuung, desto näher am Bull |

Eine Streuung nach oben und unten hält die 20 länger als eine zur Seite, und Darts, die im Mittel zu tief landen, zielst du am besten um so viel höher. [Wie die Zielkarte gerechnet wird](how-it-works.de.md#zielkarte).

```yaml
type: custom:homedarts-training-card
mode: aim
player: Alex
```

Das Spielerprofil hat den besten Zielpunkt als `best_aim`, etwa `T19`, und seine Punkte pro Dart als `expected_ppd`, für Automationen und Assist. Der beste Zielpunkt von Alex in einem Template:

```jinja
{{ state_attr('sensor.autodarts_board_player_profiles', 'players')
   | selectattr('name', 'eq', 'Alex') | map(attribute='best_aim') | first }}
```

## Fortschritt über die Zeit

Home Assistant führt eine Langzeitstatistik der Summen und Averages, Stunde für Stunde und so lange du die Integration nutzt. Die Ansicht *Training* des automatischen Dashboards zeichnet sie:

<img src="images/de/dashboard-trends.png" alt="Die Grafiken der Trainingsansicht: Ziele und Bestleistungen, Darts pro Tag über vier Wochen, der 3-Dart-Average der letzten sieben Tage, Übungslegs pro Tag und First-9-Average, Checkout- und Doppelquote des Übungsspiels" width="760">

- **Darts pro Tag** und **Übungslegs pro Tag** der letzten 30 Tage;
- der **3-Dart-Average** der letzten sieben Tage;
- **First-9-Average und Checkout-Quote** der letzten 10 X01-Legs und die **Doppelquote** derselben Legs, zusammen mit den letzten 10 Ergebnissen des Doppeltrainings und von Bob's 27.

Eigene Grafiken baust du mit der Statistik-Grafik-Karte von Home Assistant. Der 3-Dart-Average deiner Sessions, Woche für Woche, über drei Monate:

```yaml
type: statistics-graph
title: 3-Dart-Average pro Woche
entities:
  - sensor.autodarts_board_average_der_letzten_session
stat_types: [mean]
period: week
days_to_show: 90
chart_type: line
```

Die Entitäts-IDs hängen vom Namen deines Boards und der Sprache bei der Einrichtung ab; deine findest du auf der Geräteseite. Home Assistant berechnet die Langzeitstatistik einmal pro Stunde, ein neuer Tag erscheint also nach der nächsten vollen Stunde in den Grafiken.

## Doppelanalyse

<img src="images/de/doubles-card.png" alt="Doubles-Karte: der Doppelring nach Quote von Blauviolett bis Gelb eingefärbt und eine Liste der Doubles mit Treffern, Darts und Quote, das beste zuerst" width="760">

Home Assistant zählt jedes Double, das du triffst, in jedem Spiel und im Training ohne Spiel, egal wohin der Dart zielte. Für die Quote zählt es zusätzlich jeden Dart aufs Double und ob er getroffen hat: bei X01 mit Double-Out, sobald ein Double den Rest checken könnte, im Doppeltraining, bei Bob's 27, im Checkout-Training, beim 121-Checkout und bei Catch 40 genauso wie bei X01 und im Double-Teil der JDC Challenge. Die [Doubles-Karte](cards.de.md#doubles-karte) zeigt jedes getroffene Double auf der Scheibe, wie oft du es getroffen hast und, wo Darts darauf zielten, seine Quote, für alle oder mit `player` für einen Spieler mit Namen. Ein Dart in der D20 beim Zielen auf die Triple 20 zählt als Treffer der D20, aber nicht für die Quote der D20. *Lieblingsdouble* nennt dein bestes Double mit mindestens 10 Darts.

Mit *Übungsspiel persönliche Checkout-Wege* bevorzugt der Checkout-Weg die stärksten Doubles des Spielers am Board: Ein Weg mit gleich vielen Darts zu einem Double mit besserer Quote gewinnt, solange er kein Double zum Stellen braucht. Als stark gilt ein Double ab 10 Darts darauf und mit einer Quote mindestens so hoch wie die des Spielers auf alle Doubles; ein nie getroffenes Double wird nie bevorzugt. [So wird der Weg gewählt](how-it-works.de.md#übungsspiel).

## Spielerprofile

<img src="images/de/players-card.png" alt="Spielerkarte mit den Profilen von Alex, Sam und Kim mit ihren Bildern, Averages und Bestleistungen, den direkten Vergleichen der Spieler und den letzten Matches" width="760">

Jeder Spieler mit Namen bekommt im Übungsspiel ein Profil mit Werten über seine ganze Zeit: gespielte und gewonnene Legs und Matches, 3-Dart-Average, First-9-Average, Checkout-Quote, Marks pro Runde, die höchste Aufnahme und der höchste Checkout, die besten Marks pro Runde und die wenigsten Darts für jede Startpunktzahl. Die [Spielerkarte](cards.de.md#spielerkarte) zeigt sie mit den direkten Vergleichen jedes Gegnerpaars und den letzten Matches.

- **Namen:** Ein Name ist derselbe Spieler, egal in welcher Groß- und Kleinschreibung; Spieler ohne Namen zählen für niemanden. Gib deinen Stammspielern Namen, in der [Spielauswahl](scoreboard.de.md#das-nächste-spiel-wählen) oder in *Übungsspiel Spieler N*. Jeder Spieler im Spiel braucht einen eigenen Namen: *Übungsspiel Spieler N* lehnt einen Namen ab, den ein anderer Spieler im Spiel schon hat, in welcher Schreibung auch immer, damit niemand gegen sich selbst spielt. Ein Spielerplatz außerhalb des Spiels, jenseits von *Übungsspiel Spielerzahl* oder auf dem Platz des Bots, gibt einen solchen Namen ab.
- **Was zählt:** jedes Leg von X01, den Cricket-Spielen und den Partyspielen. X01-Legs bringen die Averages und die Checkout-Quote, Cricket-Legs die Marks pro Runde. In einem [Team-Match](games.de.md#teams) gewinnen beide Partner Leg und Match; der Checkout zählt für den Partner, der ihn geworfen hat, und ein Team-Leg setzt keine wenigsten Darts und keine besten Marks pro Runde.
- **Match-Verlauf:** die letzten 50 Matches mehrerer Spieler, mit Legs, Sätzen und Average jedes Spielers und den Zahlen der [Match-Zusammenfassung](games.de.md#match-zusammenfassung), etwa der Checkout-Quote, den 180ern und dem besten Leg. Tippe unter *Letzte Matches* der [Spielerkarte](cards.de.md#spielerkarte) auf ein Match, um seine Zusammenfassung wieder zu öffnen. Matches, die vor Version 2.4 gespeichert wurden, haben keine Zusammenfassung und bleiben einfache Zeilen.
- **Turniere** zählen wie jedes Match: Ihre Legs, Matches und direkten Vergleiche fließen in die Profile. Ein [Unentschieden](games.de.md#best-of-und-unentschieden) zählt für beide Spieler als gespieltes Match, für keinen als gewonnenes, lässt die direkten Vergleiche, wie sie sind, und der Verlauf führt es als Unentschieden. [Turniere](games.de.md#turniere).
- **Ein Tippfehler im Namen?** Benenne das Profil in seinem Menü auf der [Spielerkarte](cards.de.md#spielerkarte) um, oder mit [`homedarts.rename_player`](entities.de.md#spieler-umbenennen-oder-zusammenführen-homedartsrename_player): Statistik, Abzeichen, Bestleistungen, der Match-Verlauf und die Verknüpfung mit einer Person bleiben unter dem neuen Namen erhalten. **Ein Spieler unter zwei Namen,** etwa *Sam* und *Sammy*? Benenne den einen in den anderen um oder wähle *Zusammenführen mit …*, und beide werden ein Profil, als hätte ein Name alle Darts geworfen. [`homedarts.delete_player`](entities.de.md#spielerprofil-löschen-homedartsdelete_player) entfernt ein Profil mit seinem Fortschritt und seinen Abzeichen; der Match-Verlauf behält den Namen.

## Der Abend

Die [Spielerkarte](cards.de.md#spielerkarte) sagt unter *Der Abend bisher*, wer heute was gewonnen hat und wer führt: für alle, auch für Gäste ohne Namen, die Matches und Legs über alle Spiele am Board und die höchste Aufnahme. Einrichten musst du nichts.

<img src="images/de/players-evening.png" alt="Der Abend bisher auf der Spielerkarte: Lea und Alex führen mit je zwei Matches und einer höchsten Aufnahme von 101, dahinter Kim, Max und Sam; darunter, wie viele Matches und Legs gespielt wurden, und die Taste Neuer Abend" width="760">

- **Er beginnt mit dem ersten Dart eines Spiels** und geht über jedes Spiel weiter, auch nach einem Neustart von Home Assistant. Nach sechs Stunden ohne Dart beginnt die nächste Aufnahme einen neuen Abend. Bis dahin bleibt der letzte stehen, auch am nächsten Morgen, wenn seine Darts noch im Board stecken. Ein einzelner Dart, der gleich wieder gezogen wird, beginnt keinen, denn er kann eine Hand am Board sein.
- **Wer führt:** wer die meisten Matches gewonnen hat, und unter ihnen die meisten Legs. Es zählt nur, was jemand gegen jemanden gewinnt: Wer sich allein einwirft, führt damit nicht. Die Tabelle erscheint ab zwei Spielern.
- **Die höchste Aufnahme** ist die aus X01, wie im Profil, und aus dem Training *99 auf Triple 20*. Beim [Preis für die höchste Aufnahme](scoreboard.de.md#die-siegerehrung) zählt der Moderator auch Count-Up, Gotcha, Halve-It, Bermuda und Shanghai, jeweils mit den Punkten, die eine Aufnahme dort bringt. Marks, Runs, Schläge, Treffer und Leben sind keine Punkte, darum gibt es in den anderen Spielen nichts zu vergleichen.
- **Ein Fehler zählt einmal:** Was du korrigierst oder rückgängig machst, stimmt danach auch im Abend.
- **Neu anfangen:** *Neuer Abend*, zweimal angetippt, vergisst den Abend, genau wie [`homedarts.new_evening`](entities.de.md#neuen-abend-beginnen-homedartsnew_evening). Darts, die noch im Board sind, gehören zu keinem von beiden. Das Spiel geht weiter, und alle anderen Statistiken bleiben; nur die Aufnahme davor lässt sich nicht mehr rückgängig machen.
- **Er bleibt zu Hause,** in Home Assistant beim Spiel, und nichts davon geht in den Verlauf. *Löschen* im Menü eines Spielers nimmt ihn auch aus dem Abend.

[Skins](skins.de.md#eine-szene) können darauf aufbauen, etwa für ein Finale mit den Überraschungen des Abends, und [Templates](entities.de.md#der-abend-bisher) auch.

## Wertung

Die Rekorde sagen, wer am höchsten geworfen hat; die Wertung sagt, wer wen schlägt. Jeder Spieler mit Namen hat eine, eine [Elo-Zahl](https://de.wikipedia.org/wiki/Elo-Zahl): Sie beginnt bei 1000, und ein Sieg gegen einen Stärkeren bringt mehr als ein Sieg gegen einen Schwächeren. Die [Spielerkarte](cards.de.md#spielerkarte) zeigt sie, und die [Bestenliste](cards.de.md#bestenliste) ordnet nach ihr.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/de/rating-dark.png">
  <img src="images/de/rating-light.png" alt="Welche Matches die Wertung bewegen: Ein beendetes Match von X01 oder einem Cricket-Spiel bewegt sie, wenn jeder Platz einen Spieler mit Namen hat, also ohne Bot und ohne Gast, und alle mit denselben Punkten starten, also ohne Handicap. Andere Matches lassen die Wertung in Ruhe. Ein Match, das zählt, nimmt den Verlierern, was es den Gewinnern gibt, und das Rückgängigmachen der entscheidenden Aufnahme nimmt es zurück." width="560">
</picture>

- **Was zählt:** ein beendetes Match von X01 oder einem Cricket-Spiel zwischen Spielern mit Namen, alle mit denselben Startpunkten, auch im Turnier. Der Bot und ein Gast haben keine Wertung, und ein [Handicap](games.de.md#startpunkte-handicap) gleicht aus, was ein Sieg über die Stärke sagt; solche Matches lassen die Wertungen, wie sie sind. Die Wertung eines Spielers zeigt sich ab seinem ersten Match, das zählt.
- **Wie weit sie sich bewegt:** um 40 Punkte mal die Überraschung des Ergebnisses für die ersten 10 Matches eines Spielers, die zählen, um 24 bis 30 und danach um 16. Zwei neue Spieler gleicher Wertung tauschen 20 Punkte. Alles kommt aus den Wertungen vor dem Match, die Plätze ändern also nichts.
- **Teams und mehr Spieler:** Jeder Gewinner schlägt jeden Verlierer, und zusammen wiegen diese Ergebnisse wie eines, wie in den [direkten Vergleichen](#spielerprofile). Partner teilen sich, was ihr Team gewinnt oder verliert, und in einem Match zu dritt teilen sich die zwei Verlierer, was der Gewinner bekommt.
- **Ein Unentschieden** eines [Turniermatches](games.de.md#best-of-und-unentschieden) zählt als halber Sieg: Zwei Spieler gleicher Wertung behalten ihre, sonst bekommt der schwächere, was der stärkere verliert.
- **Wird die entscheidende Aufnahme rückgängig gemacht,** geht die Änderung zurück; das Match zählt einmal, wenn seine Aufnahme wieder endet.
- **In Automationen:** `match_won` und `match_drawn` bringen `rating_changes` mit `name`, der neuen `rating` und der Änderung `change` jedes Spielers, eine leere Liste bei einem Match, das nicht zählt. Die Wertungen haben eine Nachkommastelle, die die Karten runden. *Spielerprofile* hat `rating` und `rated_matches` für jeden Spieler.
- **Umbenannt, zusammengeführt, wiederhergestellt:** Eine Wertung bleibt bei einem neuen Namen beim Spieler. Zwei Profile eines Spielers, zusammengeführt oder aus einer [Sicherung](#backups), wiegen ihre Wertungen nach den Matches, die sie bewegt haben.

## Erfolge

<img src="images/de/players-badges.png" alt="Abzeichen eines Spielers auf der Spielerkarte: erreichte Stufen in Bronze, Silber und Gold, jede mit dem nächsten Ziel, dem Fortschritt dorthin und einem Fortschrittsbalken" width="620">

Spieler mit Namen schalten Erfolge in Stufen frei, Bronze, Silber, Gold und für die Serie Platin: von der ersten 180 bis zur hundertsten, vom Checkout ab 100 bis zur 170, ein Leg in 18, 15 oder 12 Darts, ein Neun-Darter, ein Hattrick, jedes Double einmal getroffen, neun Marks im Cricket, ein Shanghai, das beste Around the Clock und Bob's 27, Tage in Folge, geworfene Darts und beendete Trainingspläne. Die Spielerkarte zeigt jedes Abzeichen mit dem nächsten Ziel und dem Fortschritt dorthin.

- Jede neue Stufe meldet `achievement_unlocked`, für eine [Benachrichtigung](automations.de.md#einen-erfolg-feiern) oder die [Lichtshow](automations.de.md#light-show). Nichts spielt oder spricht, solange keine Automation es tut.
- Was die Profile schon belegen, etwa Legs, die vor den Erfolgen von Version 1.6 gewonnen wurden, wird still freigeschaltet.
- Der Schalter *Erfolge freischalten* schaltet sie ab; der Fortschritt zählt weiter und wird still freigeschaltet, wenn du sie wieder einschaltest.

[Alle Erfolge und ihre Stufen](entities.de.md#erfolge)

## Trends und Streuung

<img src="images/de/players-trends.png" alt="Trends von Alex, Sam und Kim mit 3-Dart-Average, First 9, Checkout-Quote, Doppelquote und Darts pro Woche und die Streuung jedes Spielers an der Triple 20, dem Bull und der Double 8" width="620">

- **Wochentrends:** für jeden Spieler, der in den gezeigten Wochen geübt hat, 3-Dart-Average, First 9, Checkout-Quote, Doppelquote und Darts über bis zu 12 Wochen, als Linie mit einem Pfeil, der die neuere Hälfte der Wochen mit der älteren vergleicht: ↗ besser, ↘ schlechter, → etwa gleich. Der Pfeil der Darts vergleicht die Darts pro Woche der abgeschlossenen Wochen, eine Woche ohne Training mit null Darts, sodass die laufende Woche, die gerade erst begonnen hat, ihn nie nach unten zieht.
- **Streuung:** wo die Darts eines Spielers um die Felder landen, auf die er am meisten gezielt hat, in Millimetern. Die Abweichung zeigt die Treffgenauigkeit, etwa *6 mm links der Mitte*, die Streuung die Präzision, den Radius, in dem die Hälfte der Darts liegt, etwa *Streuung 38 mm*, und der Trend, ob die neueren Darts enger liegen. [So wird die Streuung gemessen](how-it-works.de.md#streuung).

Die Wochensummen stehen im Attribut `trend` von *Spielerprofile*, für eigene Grafiken. [Fortschritt der Spieler](entities.de.md#fortschritt-der-spieler).

## Bestenliste

<img src="images/de/leaderboard-card.png" alt="Bestenliste mit dem Umschalter des Zeitraums und den Rekorden höchste Wertung, bester Average, höchster Checkout, meiste 180er, wenigste Darts bei 501, beste Cricket-MPR, längste Serie, meiste Abzeichen und meiste Darts, jeweils mit dem Führenden und zwei weiteren Plätzen" width="760">

Die [Bestenliste](cards.de.md#bestenliste) ordnet die Rekorde aller Spieler mit Namen: höchste [Wertung](#wertung), bester Average, höchster Checkout, meiste 180er, wenigste Darts bei 501, beste Cricket-MPR, längste Serie, meiste Abzeichen und meiste Darts. Der Umschalter oben wählt insgesamt, die letzten vier Wochen oder diese Woche, so kann auch ein neuer Spieler die Woche anführen; die Wertung und die längste Serie zählen nur insgesamt. Auch der [Ruhemodus](scoreboard.de.md#zwischen-den-spielen-ruhemodus) der Anzeigetafel zeigt zwischen den Spielen eine Bestenliste.

## Spieler und Personen

Verknüpfe einen Spieler mit einer Person von Home Assistant, dann zeigen die [Anzeigetafel](scoreboard.de.md), die Spielerkarte und die Spielauswahl das Bild der Person. Die Spielauswahl listet die Spieler, die zu Hause sind, zuerst. Ein [Foto des Spielers](scoreboard.de.md#ein-foto-eines-spielers) kommt vor diesem Bild und braucht keine Person.

```yaml
action: homedarts.link_player
data:
  player: Alex
  person: person.alex
```

Eine Person ist ein Spieler: Verknüpfst du die Person mit einem anderen Spieler, wandert die Verknüpfung. [`homedarts.unlink_player`](entities.de.md#spieler-verknüpfung-lösen-homedartsunlink_player) löst sie; die Statistik bleibt. Die Integration behält nur die Entitäts-ID der Person; Bild und Anwesenheit kommen aus Home Assistant.

## Wochenbericht

<img src="images/de/weekly-report-notification.png" alt="Benachrichtigung „Deine Dartwoche“ in Home Assistant mit Darts, 3-Dart-Average und Trainingsserie der Woche" width="468">

Endet die Woche, standardmäßig montags um Mitternacht, fasst `weekly_report` sie zusammen: Darts, Trainingszeit, Sessions, der 3-Dart-Average und seine Änderung zur Vorwoche, die beste Aufnahme, 180er, die Checkout-Quote, die Serie, die Tage mit erreichtem Tagesziel, die neuen Bestleistungen und [was besser wurde](#wirst-du-besser). Der [Blueprint Weekly report](automations.de.md#deutscher-wochenbericht) schickt ihn auf dein Handy. *Tag des Wochenberichts* und *Uhrzeit des Wochenberichts* verschieben das Ende der Woche; der Sensor *Wochenbericht* zeigt die laufende Woche.

[Alle Werte des Berichts](entities.de.md#wochenbericht) · [So wird die Woche gezählt](how-it-works.de.md#wochenbericht)

## Trainingskalender

<img src="images/de/training-calendar.png" alt="Der Kalender von Home Assistant mit einer Woche Trainingssessions und Übungsmatches von Alex, Sam und Kim" width="760">

Der **Trainingskalender** zeigt deine beendeten Sessions und Übungsmatches jedes Spiels der letzten 365 Tage, auch Partyspiele mit bis zu acht Spielern, im Kalender von Home Assistant, etwa *Training · 312 Darts · Ø 54,2* oder *501 · Alex 3:2 Sam*. Öffne **Kalender** in der Seitenleiste oder frage ihn in einer Automation mit `calendar.get_events` ab, etwa um [die Trainingssessions eines Monats zu zählen](automations.de.md#trainingssessions-des-monats-zählen).

## Export

Nimm deine Daten mit in eine Tabellenkalkulation, eine Sicherung oder deine eigene Auswertung:

- **Auf der Spielerkarte:** Schalte `export` ein und tippe auf *Exportieren*. Der Browser lädt Sessions, Matches und Profile herunter, als ZIP mit CSV-Tabellen oder als JSON.
- **In einer Automation:** Die Aktion [`homedarts.export`](entities.de.md#trainingsdaten-exportieren-homedartsexport) schreibt die Datei und gibt zurück, wo sie liegt. Sie ist eine Aktion für Administratoren; Automationen führen sie auch aus.

```yaml
action: homedarts.export
data:
  format: csv
  what: sessions
response_variable: export
```

Excel auf Deutsch legt eine solche Datei in eine einzige Spalte: Nimm `format: csv_semicolon`, das es in Spalten öffnet, mit Zahlen und Daten.

Exporte enthalten Spielernamen. Standardmäßig landen sie in `homedarts/exports` im Medienordner, der eine Anmeldung braucht; herunterladen dürfen sie nur Administratoren. Ein eigener Ordner muss einer sein, in den Home Assistant schreiben darf (`www`, ein Medienordner oder ein Ordner aus `allowlist_external_dirs`), und darf nicht versteckt sein. Höchstens 20 Exporte werden pro Stunde geschrieben. Dateien in `www` liefert Home Assistant unter `/local/` ohne Anmeldung an jeden aus, der Home Assistant erreicht und den Dateinamen kennt; lösche Exporte dort also, wenn du sie nicht mehr brauchst.

## Backups

Ein Board behält seine Zahlen, wenn es gelöscht wird: Bevor Home Assistant seine Speicher löscht, schreibt HomeDarts ein Backup von allem, was das Board gespeichert hat, mit dem Training, den Spielen, den Spielerprofilen mit Fortschritt und Abzeichen, den Bestleistungen, dem Wochenbericht und dem Kalender. Fügst du das Board wieder hinzu, bietet eine Reparatur an, alles zurückzuholen.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/de/board-backup-dark.png">
  <img src="images/de/board-backup-light.png" alt="Wie ein Board seine Daten behält, wenn es gelöscht wird: Bevor ein gelöschtes Board seine Speicher verliert, schreibt HomeDarts ein Backup nach homedarts/backups im Medienordner, die neuesten fünf je Board; homedarts.backup schreibt eins auf Wunsch. Ein wieder hinzugefügtes Board mit derselben Board-ID bietet das neueste Backup mit einer Reparatur an. homedarts.restore mit Ersetzen holt die Speicher zurück, wie sie waren; mit Zusammenführen kommen die Spieler eines anderen Boards mit ihren Zahlen, Abzeichen und ihrem Kalender dazu, und dasselbe Backup ändert beim zweiten Mal nichts" width="620">
</picture>

- **Wo:** in `homedarts/backups/<Board-ID>` im Medienordner, `/media/homedarts/backups/…` unter Home Assistant OS, der wie bei den Exporten eine Anmeldung braucht. Die neuesten fünf Backups jedes Boards bleiben, und ein älteres, das du wiederherstellst, verdrängt das vorher geschriebene Backup nicht. Backups enthalten Spielernamen.
- **Auf Wunsch:** [`homedarts.backup`](entities.de.md#board-sichern-homedartsbackup) schreibt ein Backup, etwa bevor du etwas ausprobierst, und gibt seinen Pfad und einen Download-Link zurück.
- **Wieder da:** Ein Board, das mit derselben Board-ID und noch ohne gespeicherte Daten wieder hinzugefügt wird, zeigt die Reparatur *Ein Backup von … ist vorhanden*, die zuerst fragt. Wählst du **Backup wiederherstellen** und bestätigst, lädt das Board mit seinem neuesten Backup mit Spielerdaten neu. Mit **Neuanfang behalten** fängt es neu an: Das Board behält, was es seitdem gespeichert hat, das Backup bleibt im Medienordner, und der Hinweis wandert zu den ignorierten Reparaturen, aus denen du es später noch wiederherstellen kannst. Eine [Dartscheibe ohne Autodarts](installation.de.md#4-eine-dartscheibe-ohne-autodarts) bekommt mit jeder Einrichtung eine neue Board-ID; wird sie ohne eigenes Backup wieder hinzugefügt, zeigt sie *Ein Backup von … ist für … vorhanden* mit dem neuesten Backup mit Spielerdaten einer gelöschten Dartscheibe ohne Autodarts, benannt nach dieser Scheibe. Ist es wiederhergestellt, werden die Backups der gelöschten Scheibe die der neuen. [`homedarts.restore`](entities.de.md#backup-wiederherstellen-homedartsrestore) stellt jedes Backup wieder her, auch in einer Automation oder einem Skript.
- **Zwei Boards, ein Spieler:** Jedes Board führt eine eigene Statistik. `homedarts.restore` mit `mode: merge` fügt die Spieler aus dem Backup eines anderen Boards diesem Board hinzu. Ein Name in beliebiger Groß- und Kleinschreibung ist derselbe Spieler, dessen Darts, Legs, Matches, Checkouts, Doubles, Wochentrends und Abzeichen sich addieren, mit den besseren Bestleistungen beider Boards. Die Sessions und Matches aus dem Kalender des anderen Boards kommen zu denen dieses Boards dazu. Was nur zu diesem Board gehört, bleibt, etwa das laufende Spiel und seine Einstellungen, und ein schon zusammengeführtes Backup ändert beim zweiten Mal nichts. Die Spieler eines Boards werden einmal je Quell-Board zusammengeführt, sodass kein Dart doppelt zählt. Bevor eine Wiederherstellung schreibt, sichert das Board, was es enthält.

## Deine Daten

- **Nur lokal.** Sessions, Spiele und Turniere, Bestleistungen, Profile mit Fortschritt, Abzeichen und Dart-Positionen, der Wochenbericht und der Kalender liegen im Ordner `.storage` von Home Assistant und verlassen dein Zuhause nie. [Was wo gespeichert wird](how-it-works.de.md#gespeicherte-daten).
- **Diagnosedaten** schwärzen Spielernamen und Board-Details, du kannst sie also einem Fehlerbericht anhängen.
- **Neu anfangen:** *Neue Session* startet eine neue Trainingssession; [`homedarts.delete_player`](entities.de.md#spielerprofil-löschen-homedartsdelete_player) vergisst einen Spieler. Löschst du das Board unter **Einstellungen → Geräte & Dienste**, werden seine gespeicherten Daten gelöscht, nach einem [Backup](#backups).
