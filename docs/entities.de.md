---
description: "Alle Entitäten und Ereignisse eines Autodarts-Boards in Home Assistant: Aufnahmen, Training, Spiele, Spieler, Turniere, Steuerung und der Zustand des Boards."
---

# Entitäten und Ereignisse

[← Dokumentation](README.de.md) · [English](entities.md)

Jedes Board ist ein Gerät mit den folgenden Entitäten. Es heißt so wie das Board in Autodarts, wenn die Board-Suche es gefunden hat, sonst *Autodarts Board*. Die Namen der Entitäten folgen der Sprache von Home Assistant und wiederholen den Gerätenamen nicht. Die Entitäts-IDs leiten sich beim Anlegen einer Entität aus beiden ab, zum Beispiel `sensor.autodarts_board_training_3_dart_average`, und bleiben erhalten, wenn eine spätere Version eine Entität umbenennt.

**Legende:**

| Spalte oder Markierung | Bedeutung |
| --- | --- |
| **BM** | Die Board-Manager-Generation, die die Entität liefert: 1, 2 oder beide |
| *Deaktiviert* | Wird deaktiviert angelegt; bei Bedarf aktivierst du sie in den Entitätseinstellungen |
| *Diagnose*, *Konfiguration* | Die Entitätskategorie; solche Entitäten stehen auf der Geräteseite in eigenen Bereichen |

<img src="images/de/device.png" alt="Geräteseite eines Autodarts-Boards in Home Assistant" width="760">

## Aktuelle Aufnahme

| Entität | Typ | Beschreibung |
| --- | --- | --- |
| Erkennungsstatus | Sensor (Aufzählung) | `offline`, `starting`, `stopping`, `stopped`, `throw` (bereit), `takeout`, `takeout_in_progress`, `calibrating`, `error`. Unbekannte Zustände künftiger Board-Manager-Versionen erscheinen als *unbekannt*. |
| Letzter Dart | Sensor | Feld des letzten Darts, zum Beispiel `T20`, `D16`, `S5`, `25`, `Bull`. |
| Punkte letzter Dart | Sensor, Punkte | Punkte des letzten Darts. |
| Darts in der Aufnahme | Sensor, Darts | Darts, die gerade im Board erkannt sind (0–3). |
| Erkannte Aufnahmepunkte | Sensor, Punkte | Summe der erkannten Darts; beim [Ausbullen](games.de.md#ausbullen) die Punkte des einen Darts, der zählt. Das Attribut `throws` listet jeden Dart mit `segment`, `number`, `multiplier`, `score`, `bed` und der normierten Position `x`/`y`. |
| Letztes Ereignis | Sensor, *Diagnose*, *Deaktiviert* | Der letzte Ereignistext des Board Managers, etwa `Throw detected` oder `Takeout started`, auf Englisch, wie das Board ihn schreibt; *Erkennungsstatus* zeigt dasselbe übersetzt. |

Im Einzelnen:

- **Erkennungsstatus:** Attribut: `reason`, `calibration_failed`, solange das Board nach einer fehlgeschlagenen Kalibrierung einen Fehler meldet, sonst leer, auch bei einem Fehler, dessen Grund die Integration nicht kennt.
- **Erkannte Aufnahmepunkte:** Ein erkannter Dart behält seine Position, solange die Kamera ihn um weniger als etwa 1,7 mm wandern sieht, damit er auf der Karte stillsteht; ein Dart, der sich weiter bewegt hat oder in Home Assistant gesetzt wurde, steht dort, wo er jetzt ist. Ein `bed`, das das Board in unbekannter Form sendet, bleibt leer. In Home Assistant korrigierte oder eingegebene Darts und die Darts des [Bots](#bot) gehören zur Aufnahme, markiert mit `corrected`, `manual` oder `bot`; `dart` nummeriert die Darts der aktuellen Aufnahme (1–3), so wie [`homedarts.correct_dart`](#dart-korrigieren-homedartscorrect_dart) sie zählt. Das Attribut `recent_visits` listet die letzten zehn abgeschlossenen Aufnahmen, die neueste zuerst, mit `time`, `score`, `darts`, `segments`, `manual` bei einer Aufnahme mit von Hand eingegebenen oder korrigierten Darts und `worth`, was sie [in ihrem Spiel wert war](#was-die-letzten-aufnahmen-bewirkt-haben), etwa `{"value": 6, "unit": "marks"}`, oder 0 Punkte nach einem Bust. Der Recorder speichert beide Attribute nicht.
- **Letztes Ereignis:** Er ändert sich mit jedem Dart und ist daher anfangs deaktiviert.

Außer beim Ausbullen sind die Aufnahmepunkte die reine Summe der Darts, ohne Spielregeln wie Überwerfen. Letzter Dart, seine Punkte und die Aufnahmepunkte folgen Korrekturen, von Hand eingegebenen Darts und den Darts des Bots; *Darts in der Aufnahme* zählt die Darts, die das Board selbst sieht.

## Board-Ereignisse

Die Entität **Ereignisse** (etwa `event.autodarts_board_ereignisse` in einem deutschsprachigen Home Assistant, `event.autodarts_board_events` in einem englischen, bei einem mit einer früheren Version eingerichteten Board etwa `event.autodarts_board_board_ereignisse`) löst native Home-Assistant-Ereignisse aus. Das Attribut `event_type` sagt, was passiert ist; weitere Attribute enthalten die Details. Jedes Ereignis hat zusätzlich `source`: `websocket` für Echtzeit, `poll` beim Abgleich per HTTP, `training` für Session-Ereignisse, den Start eines Turniers und ein Spiel, das in Home Assistant beginnt oder endet, `schedule` für den Wochenbericht, `manual` für [Korrekturen, von Hand eingegebene Darts](#korrekturen-und-von-hand-eingegebene-darts) und was daraus folgt, `bot` für die Darts des [Bots](#bot) und `online` für die Momente von [Online-Matches](online-matches.de.md), die die optionale Online-Brücke von der Browser-Erweiterung Tools for Autodarts empfängt. Die Entität bleibt verfügbar, während das Board fehlt; Ereignisse von Home Assistant selbst wie `session_ended` oder `personal_best` kommen also immer an.

| `event_type` | Wann | Attribute |
| --- | --- | --- |
| `dart_detected` | Ein neuer Dart landet, wird von Hand eingegeben oder vom Bot geworfen | `dart_index` (1–3), `segment` (etwa `T20`, `S5`, `Bull`, `25` oder `M` für einen Fehlwurf), `score`, `game`, `name`; `manual` bei einem von Hand eingegebenen Dart, `bot` bei einem Dart des Bots; `call` |
| `dart_corrected` | Das Board oder [`homedarts.correct_dart`](#dart-korrigieren-homedartscorrect_dart) korrigiert einen Dart | `dart_index`, `segment`, `score`, `previous` (das Feld davor), `game`, `name`; `manual`, wenn der Dart in Home Assistant korrigiert wurde |
| `takeout_started` | Du beginnst, die Darts zu ziehen | keine |
| `takeout_finished` | Das Board ist wieder frei | keine |
| `stuck_hand` | Board Manager 2.1 meldet seit einer Minute eine Hand, die sich nicht bewegt, und erkennt keine Darts, siehe [unten](#eine-hand-die-das-board-ständig-sieht) | keine |
| `stuck_hand_cleared` | Die laufende Erkennung zeigt, dass diese Hand weg ist | keine |
| `visit_thrown` | Der dritte Dart einer Aufnahme landet, solange die Darts noch im Board stecken; einmal pro Aufnahme | `score`, `darts` (3), `segments`, `game`, `name`, `call`; in X01 auch `scored`, `bust` und `won`; `manual` und `bot`, wo sie zutreffen |
| `visit_completed` | Eine Aufnahme endet: bei der Entnahme, wenn nach einer verpassten Entnahme neue Darts folgen, wenn die Erkennung stoppt oder mit [`homedarts.next_player`](#weitergeben-homedartsnext_player) | `score`, `darts`, `segments`, `game`, `name`, `thrown` (`true`, wenn `visit_thrown` die Aufnahme schon gemeldet hat); `scored`, `bust`, `won`, `manual` und `bot` wie bei `visit_thrown`; `call` |
| `visit_undone` | [`homedarts.undo_visit`](#aufnahme-zurücknehmen-homedartsundo_visit) nimmt die letzte Aufnahme zurück | `score`, `darts`, `segments` (die Darts, die wieder die aktuelle Aufnahme sind), `game`, `name`; die [Hausregeln](scoreboard.de.md#hausregeln), die sie erfüllt hatte, in `rules`; beim [Ausbullen](games.de.md#ausbullen) `bull_off` (`true`) und der eine Dart, der zählt |
| `player_left` | Ein Spieler hat [das laufende Match verlassen](#spieler-herausnehmen-homedartswithdraw_player), und die anderen spielen weiter | `game`, `name`, `player`, `players` |
| `player_renamed` | [`homedarts.rename_player`](#spieler-umbenennen-oder-zusammenführen-homedartsrename_player) benennt ein Spielerprofil um oder führt es mit einem anderen zusammen | `old` und `new`, die Namen davor und danach, und `merged`: `true`, wenn das Profil von `new` das von `old` übernommen hat |
| `status_changed` | Der Erkennungsstatus ändert sich | `status` |
| `session_started` | Eine Trainingssession beginnt: mit dem Schalter *Trainingssession*, der Taste *Neue Trainingssession* oder mit dem ersten Dart, wenn *Sessions automatisch starten* an ist | `started` und `reason` (`manual`, `new_session` oder `first_dart`) |
| `session_ended` | Eine Trainingssession endet: mit dem Schalter, der Taste oder nach der Pause aus *Session-Timeout* | `reason` (`manual`, `new_session` oder `idle`), `started`, `ended`, `duration_minutes`, `darts`, `points`, `average`, `visits`, `highest_visit` und die übrigen Trainingssummen |
| `bust` | Ein Dart im [Übungsspiel](#übungsspiel) oder in [Gotcha](games.de.md#gotcha) geht zu weit oder kommt mit einem Feld ans Ziel, das die Regeln nicht nehmen | `game`, `player`, `name`, `players`, `remaining` (der Rest zu Beginn der Aufnahme, der bleibt; in Gotcha die Punkte, die zu Beginn der Aufnahme fehlen); `call` |
| `leg_won` | Ein Dart beendet das Übungsleg | `game`, `player`, `name`, `players`, `darts`, `average`, `checkout`, `start`, `legs`, `sets`, `match`, `call` und die Regeln des Legs; bei Cricket, Partyspielen und Teams andere, siehe unten |
| `match_won` | Ein Dart entscheidet ein Übungsmatch mehrerer Spieler | `game`, `player`, `name`, `players`, `legs`, `sets`, `scores`, `average`, `summary`, `rating_changes`, `call`; bei Cricket `mpr`; im Team-Match zusätzlich `team` und `team_name` |
| `match_drawn` | Ein Dart beendet ein [Turniermatch](games.de.md#best-of-und-unentschieden) ausgeglichen, im Jeder gegen jeden oder in den Gruppen | `game`, `player`, `name`, `players`, `legs`, `sets`, `scores`, `rating_changes`, `call` |
| `leg_tied` | Ein Leg von [Shanghai](games.de.md#shanghai), [Halve-It](games.de.md#halve-it) oder [Bermuda](games.de.md#bermuda) endet mit mehreren Spielern gleichauf an der Spitze und wird deshalb noch einmal gespielt | `game`, `players`, `points`, `scores`, `call` |
| `turn_changed` | Im Übungsspiel wurden die Darts gezogen und die nächste Aufnahme ist dran: im Match der nächste Spieler, allein derselbe | `game`, `player`, `name`, `players`, `remaining`, `checkout`, `setup`, `call`; in anderen Spielen `points`, `target` und `bull_off`; im Team-Match `team` und `team_name` |
| `game_started` | Ein [Spiel beginnt](#spiele-die-beginnen-und-enden): Es ist auf dem Board eingerichtet, wie auch immer, einmal pro Spiel | `game`, `mode`, `players`, `names`, `start_scores`, `legs`, `sets`, `bot_player`, `bot_level`, `resumed`, `underway` |
| `game_ended` | Das Spiel endet: gewonnen, gestoppt, ersetzt oder nach der Leerlaufzeit, einmal pro Spiel | `game`, `mode`, `players`, `names`, `bot_player`, `reason`, `winner`, `player`, `started` |
| `drill_finished` | Ein [Trainingsspiel](#trainingsspiele) endet: Around the Clock, Doppeltraining, Catch 40, JDC Challenge, Singles-Training oder 99 auf Triple 20 sind durch, oder Bob's 27 ist vorbei | `drill`, `darts`, `hits`, `hit_rate` (Prozent) und was das Spiel ergänzt, etwa `score`, `completed`, `checkouts` oder `parts` |
| `plan_step_finished` | Ein Schritt eines [Trainingsplans](games.de.md#trainingspläne) endet: sein Spiel ist zu Ende, er erreicht sein Limit oder er wird übersprungen | `plan`, `plan_name`, `name`, `player`, `step`, `steps`, `drill`, `darts`, `visits`, `finished`, `skipped`, `stopped`, `unit`, `value`, `best`, `board_best`, `new_best`, `first` und das Ergebnis des Spiels, etwa `score` |
| `plan_finished` | Ein Trainingsplan endet | `plan`, `plan_name`, `name`, `player`, `reason`, `completed`, `steps`, `played`, `darts`, `results`, `started`, `ended` |
| `checkout_attempt` | Ein Versuch im Checkout-Training oder im 121-Checkout endet | `drill`, `target`, `success`, `darts`, `attempts`, `successes`, `rate` (Prozent); der 121-Checkout ergänzt `next`, das nächste Ziel |
| `bull_off_won` | Das [Ausbullen](#übungsspiel) entscheidet, wer das Match beginnt | `game`, `player`, `name`, `players`, `hit` (das Feld des Siegerdarts: `BULL`, `25` oder etwa `S20`), `distance` (Millimeter von der Mitte, oder keiner ohne Position vom Board); `call` |
| `tournament_started` | Ein [Turnier](#turniere) beginnt | `format`, `game`, `matches`, `players`, `start_scores`, `legs_to_win`, `sets_to_win`, `best_of`, `seed`; mit Gruppen `groups` und `advance`; auf mehreren Boards `boards` |
| `tournament_match_finished` | Ein Match des Turniers zählt: Die Darts der entscheidenden Aufnahme sind gezogen | `format`, `game`, `matches`, `match`, `round`, `stage`, `group`, `players`, `winner`, `loser`, `draw`, `legs`, `sets`, `next`; auf mehreren Boards `board` |
| `tournament_player_withdrawn` | Ein Spieler hat [das Turnier verlassen](#spieler-herausnehmen-homedartswithdraw_player) | `format`, `game`, `matches`, `name`, `walkovers`, `withdrawn` |
| `tournament_player_joined` | Ein Spieler ist [ins Turnier zurückgekommen oder später eingestiegen](#einem-turnier-beitreten-homedartsjoin_tournament) | `format`, `game`, `matches`, `name`, `returned`, `players`, `withdrawn` |
| `tournament_finished` | Das letzte Match des Turniers zählt | `format`, `game`, `matches`, `winner`, `runner_up`, `third` (keiner im K.-o.-System ohne Spiel um Platz 3; im Doppel-K.-o.-System der Verlierer des Finales der Verlierer), `players` |
| `personal_best` | Ein Wert übertrifft deine [Bestleistung](#bestleistungen-serie-und-tagesziel) | `record`, `value`, `previous`, `name` (der Spieler, falls bekannt), `previous_name` (wer den Rekord bis dahin hielt, falls bekannt) |
| `trick` | Eine Aufnahme ist [etwas Besonderes](tricks.de.md), etwa drei Doppel oder wieder einmal 26; gemeldet wird es einmal je Aufnahme, auch wenn das Board einen Dart korrigiert, und nie für den Bot | `trick` (sein Name), `mood` (`cheer` für Jubel, `funny` für einen Scherz oder `fail` für ein Zwinkern), `rarity` (1 bis 3), `level` (`rare`, `normal` oder `party`: ab welcher Einstellung die Anzeigetafeln es zeigen), `first` (zum ersten Mal in diesem Match), `times` und `times_all` (wie oft es an diesem Abend schon kam, bei diesem Spieler und bei allen), `golden`, `value` (worum es geht, etwa die Punkte), `dice`, `game`, `player`, `name`, `players` |
| `house_rule` | Eine Aufnahme hat eine [Hausregel](scoreboard.de.md#hausregeln) des Boards erfüllt; gemeldet wird es, sobald die Darts gezogen sind, einmal je Regel und nie für den Bot | `rule` (ihre Nummer an diesem Board), `rule_event` (was passiert ist, etwa `twenty_six` oder `leg_lost`), `text` (was zu tun ist, mit dem Namen darin), `player`, `name`, `players`, `times` (wie oft diese Regel diesen Spieler heute Abend getroffen hat) |
| `party_fever` | Das [Partymeter](tricks.de.md#das-partymeter) war voll, und ein Dart hat das Fieber begonnen: Eine Minute lang ist jede Überraschung golden. Das Ereignis kommt an jedem Board, egal was seine Bildschirme zeigen | `game`, `player`, `name`, `players`, `seconds` (60) |
| `daily_goal_reached` | Die Darts von heute erreichen das [Tagesziel](#bestleistungen-serie-und-tagesziel), einmal pro Tag | `goal`, `darts`, `streak` |
| `weekly_report` | Die [Berichtswoche](#wochenbericht) endet, standardmäßig montags um Mitternacht | `week_start`, `week_end`, `darts`, `visits`, `sessions`, `training_minutes`, `average`, `average_change`, `highest_visit`, `scores_180`, `checkout_rate`, `darts_at_double`, `checkouts`, `legs`, `matches`, `streak`, `daily_goals`, `plans`, `personal_bests`, `title` und `summary` |
| `achievement_unlocked` | Ein Spieler mit Namen erreicht eine neue Stufe eines [Erfolgs](#erfolge) | `player`, `name`, `achievement`, `tier`, `tiers`, `threshold` |
| `form_improved` | Eine Trainingssession endet, und ein Spieler ist in einer Fähigkeit [besser geworden](statistics.de.md#wirst-du-besser) | `name`, `skills`, `practise_next`, `level`, `level_before`, `level_now`, `call` |
| `online_game_on` | [Online-Match](online-matches.de.md): Eine Aufnahme beginnt, oder ein Moment ohne eigenen Effekt | `trigger`, `name` |
| `online_visit` | Online-Match: eine Aufnahme | `trigger`, `score`; bei drei Darts auch `darts` und `segments`; bei einem Bereich `score_min` und `score_max` statt `score`; `name` |
| `online_dart` | Online-Match: ein Dart | `trigger`, `segment` (`T20`, `D16`, `S5`, `25`, `BULL` oder `MISS`), `score`, `name` |
| `online_busted` | Online-Match: überworfen | `trigger`, `name` |
| `online_game_shot` | Online-Match: ein gewonnenes Leg | `trigger`, `name`; `segment` des Siegerdarts und `segments` der Siegeraufnahme, wenn der Trigger sie nennt |
| `online_match_shot` | Online-Match: ein gewonnenes Match | `trigger`, `name`, `segment`, `segments` wie bei `online_game_shot` |
| `online_bull_off` | Online-Match: Das Ausbullen beginnt | `trigger`, `name` |
| `online_tournament_ready` | Ein Turniermatch von dir ist bereit | `trigger` |
| `online_match_left` | Du hast das Online-Match verlassen | `trigger` |

Im Einzelnen:

- **`visit_thrown`:** `score`, `darts` (3), `segments` (etwa `["T20", "T20", "S20"]`), `game`, `name`; in einem X01-Spiel `scored`, `bust` und `won`, siehe unten; `manual`, wenn ein Dart der Aufnahme von Hand eingegeben oder korrigiert wurde, `bot` bei einer Aufnahme des Bots; `call`.
- **`bust`:** Ein Dart im [Übungsspiel](#übungsspiel) geht unter null, lässt mit Double-Out 1 übrig oder erreicht 0 ohne Double, oder ein Dart in [Gotcha](games.de.md#gotcha) geht über die Zielpunktzahl hinaus, lässt mit Double- oder Master-Out 1 übrig oder erreicht sie mit einem Dart, den der Out-Modus nicht nimmt.
- **`leg_won`:** `game`, `player`, `name`, `players`, `darts` und `average` des Legs, `checkout` (der ausgecheckte Rest), `start` (die Punkte, mit denen das Leg begann), `double_out` und `double_in` (die Regeln des Legs, wahr beim Out- oder In-Modus Double), `out_mode`, `in_mode` und `bull_mode`, `legs` des Gewinners im Satz einschließlich dieses Legs und `sets` danach, `match` (`true`, wenn das Leg das Match entscheidet); entscheidet die [Rundengrenze](games.de.md#x01) das Leg, kommt es, wenn die Aufnahme der letzten Runde verbucht wird, mit `rounds`, dem Rest des Gewinners in `remaining` und ohne `checkout`, ebenso sein `match_won`; bei den [Cricket-Spielen](#cricket) `points` und `mpr` statt `average`, `checkout`, `start` und der Regeln, bei [Partyspielen](#partyspiele) `points`; im [Team-Match](#teams-und-startpunkte) zusätzlich `team` und `team_name` sowie `darts`, `average` und `mpr` des Teams; `call`.
- **`match_won`:** `game`, `player`, `name`, `players`, `legs` (des Gewinners im entscheidenden Satz) und `sets`, `scores` mit `player`, `name`, `legs` und `sets` aller Spieler, etwa 3 : 2, und der `average` des Matches; bei Cricket `mpr`; im Team-Match zusätzlich `team` und `team_name`, ein `team` für jeden in `scores` und der Average des Teams; `summary` mit den Zahlen jedes Spielers für die [Match-Zusammenfassung](#übungsspiel), wie sie nach dem Buchen der entscheidenden Aufnahme sind; `rating_changes` mit `name`, neuer `rating` und `change` jedes Spielers, leer bei einem Match, das [keine Wertung](statistics.de.md#wertung) bewegt; `call`.
- **`match_drawn`:** `game`, `player` und `name` des Spielers, der sein letztes Leg gewonnen hat, `players`, `legs` und `sets` dieses Spielers, `scores` mit `player`, `name`, `legs` und `sets` beider Spieler, zum Beispiel 2 : 2, und `rating_changes` wie bei `match_won`; `call`.
- **`leg_tied`:** `game`, `players`, `points` (die der Spieler an der Spitze) und `scores` mit `player`, `name` und `points` jedes Spielers; `call`. Niemand gewinnt das Leg, deshalb kommt kein `leg_won`; danach folgt `turn_changed` mit dem Spieler, der es neu beginnt.
- **`turn_changed`:** `game`, `player`, `name`, `players`, `remaining`, `checkout` (der Weg für drei Darts oder keiner), `setup` (bei X01 ohne Checkout der [Stellwurf](#stellwürfe) mit `route` und `leave`, sonst keiner); bei Cricket `points`, bei [Partyspielen](#partyspiele) `points` und `target` des nächsten Spielers; beim Ausbullen `bull_off`, und `thrown` (`true`), wenn der Spieler schon geworfen hat, neben den Dart des Spielers davor: Dann muss ihn niemand mehr aufrufen, und `call` ist leer; im Team-Match `team` und `team_name`; `call`.
- **`game_started`:** `game` (etwa `501`, `cricket`, `shanghai` oder `around_the_clock`), `mode` (`practice` allein, `match`, `party`, `training` oder `tournament`), `players`, `names` (nach Platz, keiner für den Bot und einen Platz ohne Namen), `start_scores` (nach Platz bei X01, sonst keine), `legs` und `sets` zum Sieg (keine bei einem Trainingsspiel), `bot_player`, `bot_level` und `bot_name` (Platz, 3-Dart-Average und Vorname des [Bots](#bot) oder keine), `resumed` (`true`, wenn das Spiel nach seinem Ende weitergeht), `underway` (`true`, wenn das Spiel mit seinem ersten Dart nach einem beendeten Match begann).
- **`game_ended`:** `game`, `mode`, `players`, `names` und `bot_player` wie bei `game_started`, `reason` (`won`, `drawn` bei einem [unentschiedenen Match](games.de.md#best-of-und-unentschieden), `stopped`, `replaced` oder `idle`), `winner` (der Name des Siegers oder seines Teams, keiner für den Bot oder einen Platz ohne Namen) und `player` (der Platz des Siegers), beide keine ohne Sieger, `started` (wann das Spiel begann).
- **`drill_finished`:** `drill`, `darts`, `hits`, `hit_rate` (Prozent); Bob's 27 ergänzt `score` und `completed`; Catch 40 hat `score`, `checkouts` und `darts`, die JDC Challenge `score`, `parts` (die Punkte ihrer drei Teile) und `darts`, das Singles-Training zusätzlich `score` und 99 auf Triple 20 `score` und `average`; seine `hits` sind die Triple 20.
- **`plan_step_finished`:** `plan` (sein Schlüssel, bei einem eigenen Plan sein Name), `plan_name`, `name` (der Spieler, falls benannt), `player` (der Platz, immer `1`), `step`, `steps`, `drill`, `darts`, `visits`, `finished` (das Spiel ist zu Ende), `skipped`, `stopped` (der Plan wurde mitten im Schritt gestoppt), was das Spiel über sein Ergebnis sagt, etwa `hits`, `hit_rate` oder `score`, und wie gut das war: `value` mit seiner `unit` (`darts`, wo weniger besser sind, `hits`, `successes` oder `score`), `best`, der Bestwert des Spielers vor dem Schritt in derselben Einheit (leer, wo es keinen gibt), `board_best` (vom Spieler ist nichts bekannt, darum ist es die Bestleistung des Boards), `new_best` und `first` (der Spieler hat dieses Trainingsspiel noch nie gespielt).
- **`plan_finished`:** `plan`, `plan_name`, `name`, `player`, `reason` (`finished`; `stopped`, auch wenn in keinem Schritt ein Dart landete; oder `replaced` durch ein anderes Spiel), `completed` (`true` bei `finished`), `steps`, `played` (die nicht übersprungenen Schritte), `darts`, `minutes` (zwischen den Aufnahmen; eine Pause zählt höchstens drei), `results` (das Ergebnis jedes Schritts wie in `plan_step_finished`), `started`, `ended`.
- **`tournament_started`:** `format` (`round_robin`, `knockout`, `double_knockout` oder `groups_knockout`), `game`, `matches` (die Zahl der Matches; ein Entscheidungsfinale kommt dazu), `players` (in der Reihenfolge der Auslosung), `start_scores` (in derselben Reihenfolge), `legs_to_win`, `sets_to_win`, `best_of` (die Legs jedes Matches, 0 für die Legs und Sätze), `seed` (einer zufälligen Auslosung, sonst keiner); mit Gruppen auch `groups` und `advance`; auf [mehreren Boards](games.de.md#ein-turnier-auf-mehreren-boards) auch `boards` (ihre Namen, das Board, das das Turnier führt, zuerst).
- **`tournament_match_finished`:** `format`, `game`, `matches`, `match` (seine Nummer im Spielplan), `round`, `stage` (eine der Runden von *Turnier*), `group` (`A` bis `H`, nur in den Gruppen), `players`, `winner`, `loser` (beide keine bei einem Unentschieden), `draw` (`true` bei einem [unentschiedenen Match](games.de.md#best-of-und-unentschieden)), `legs` und `sets` beider Spieler, `next` (die Spieler des nächsten Matches des Boards, nach dem letzten keiner), auf mehreren Boards `board` (der Name des Boards, das es gespielt hat); das Board, das ein Turnier auf mehreren Boards führt, meldet die Matches aller seiner Boards.
- **`tournament_player_withdrawn`:** `format`, `game`, `matches`, `name`, `walkovers` (die Matches, die damit an die Gegner gehen), `withdrawn` (alle Spieler, die gegangen sind, in dieser Reihenfolge).
- **`tournament_player_joined`:** `format`, `game`, `matches`, `name`, `returned` (`true` für einen Spieler, der gegangen war, `false` für einen, der später kam), `players` (alle im Turnier), `withdrawn` (wer noch weg ist).
- **`player_left`:** `game`, `name` (keiner bei einem Spieler ohne Namen), `player` (sein Platz bis dahin), `players` (wie viele weiterspielen). Die Spieler dahinter rücken einen Platz auf. Einer ohne Namen behält die Nummer, mit der er genannt wird; diese Ereignisse und `scores` haben sie ab dann in `place`, wo sie nicht `player` ist: *Spieler 4* auf dem dritten Platz hat `player: 3` und `place: 4`.
- **`achievement_unlocked`:** `player` (der Platz 1–8 des Spielers am Board oder keiner), `name`, `achievement` (etwa `maximum`), `tier` (1–4), `tiers` (wie viele Stufen der Erfolg hat) und `threshold` (der Wert der Stufe, etwa 10 für zehn 180er).
- **`form_improved`:** `name` (keiner, wenn jemand ohne Namen spielt), `skills` (was besser wurde: `scoring`, `numbers`, `doubles` oder `checkouts`), `practise_next` (die Fähigkeit, die als Nächstes dran ist), `level`, `level_before` und `level_now` wie bei [*Als Nächstes üben*](#als-nächstes-üben) und `call`, etwa *Alex wird besser: Doubles.* Jede Fähigkeit kommt höchstens einmal in 28 Tagen.

`game` ist das [Übungsspiel](#übungsspiel), das beim Landen des Darts läuft, etwa `501`, `cricket` oder `shanghai`, und leer ohne Übungsspiel und bei [Trainingsspielen](#trainingsspiele). `name` ist der Name des Spielers am Board in diesem Spiel, auch beim Ausbullen; leer ohne Spiel oder Namen. Eine Aufnahme aus drei Darts wird zweimal gemeldet: mit `visit_thrown`, sobald ihr dritter Dart landet, für 180-Feiern und Caller, und mit `visit_completed`, wenn sie endet, mit den Punkten nach allen Korrekturen. Um auf jede Aufnahme genau einmal und so früh wie möglich zu reagieren, nutze `visit_thrown` und `visit_completed` mit `thrown` gleich `false`; die [Blueprints](automations.de.md#blueprints) machen es so. Was beim [Ausbullen](games.de.md#ausbullen) geworfen wird, ist keine Aufnahme: Seine Darts kommen mit `dart_detected`, und keines der beiden folgt.

`score` sind die Punkte, die die Darts einer Aufnahme auf dem Board ergeben. In einem X01-Spiel ist `scored`, was davon vom Rest abgeht: `0` bei einer überworfenen Aufnahme und bei Darts vor dem Eröffnungs-Double. `bust: true` kennzeichnet eine überworfene Aufnahme, auch in [Gotcha](games.de.md#gotcha), und `won: true` eine, die das Leg gewinnt. Die Blueprints werten eine Aufnahme nach `scored`, wo es das gibt: 140 überworfene Punkte sind also keine hohe Aufnahme.

`call` ist, was ein Caller bei den Ereignissen sagt, die es mitbringen, in der Sprache von Home Assistant, etwa *Sam, du brauchst 81*, *Überworfen* oder *Triple 20*; leer bei einem Spielerwechsel, den ein Caller still vorübergehen lässt. `weekly_report` bringt seinen `title` und eine `summary` der Woche in dieser Sprache mit. Die [Caller und der Wochenbericht](automations.de.md#ansagen-in-der-sprache-von-home-assistant) sagen sie standardmäßig.

**Die Nummer eines Spielers** ist die seines Platzes, ab 1 in der Reihenfolge des Spiels: `player`, `starter`, `next_player`, `winners`, `seat`, `by`, `other`, `after` und `bot_player` in den Ereignissen, den Attributen und [dem, was die letzten Aufnahmen bewirkt haben](#was-die-letzten-aufnahmen-bewirkt-haben). Hat jemand [das Match verlassen](games.de.md#ein-spieler-geht), kann sie eine andere sein als auf der Anzeigetafel: Die Spieler dahinter rücken einen Platz auf, und einer ohne Namen heißt weiter nach der Nummer, mit der er begonnen hat. Diese Nummer steht in `place`, neben dem leeren `name` und nur, wo sie nicht `player` ist. Eine eigene Meldung schreibt also `'Spieler ' ~ event.get('place', event.player)`. Zwei richten sich selbst nach der Nummer auf der Anzeigetafel: der `player` von [`homedarts.withdraw_player`](#spieler-herausnehmen-homedartswithdraw_player) und der `seat` eines Gasts im [Abend](#der-abend-bisher).

Ereignisse des Platzes des [Bots](#bot) tragen `bot: true`, seinen Vornamen in `bot_name` und keinen `name`, von seinen Darts bis zu einem Leg oder Match, das er gewinnt. Nach einem Neustart oder Verbindungsabbruch werden Ereignisse nie wiederholt. Beispiele stehen unter [Automationen](automations.de.md).

### Spiele, die beginnen und enden

`game_started` und `game_ended` sagen, wann ein Spiel auf dem Board beginnt und endet, für Walk-on-Musik, das Licht zum Spielen oder ein Board, das belegt ist. Ein Spiel ist ein Match in X01, einem Cricket- oder Partyspiel, allein oder gegen andere, ein Match eines [Turniers](#turniere) oder ein [Trainingsspiel](#trainingsspiele); jedes beginnt einmal und endet einmal, wie auch immer es eingerichtet wurde:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/de/game-events-dark.png">
  <img src="images/de/game-events-light.png" alt="Wann ein Spiel beginnt und wann es endet: Ein Spiel beginnt, sobald es eingerichtet ist, auf welchem Weg auch immer: in der Lobby der Anzeigetafel, per Sprache, mit homedarts.start_game, der Auswahl Spiel, Neues Match, dem nächsten Match eines Turniers oder dem ersten Dart nach einem beendeten Match; game_started nennt das Spiel, den Modus, die Spieler und ihre Namen. Es endet einmal: won, wenn die Darts der Siegaufnahme gezogen sind, stopped, wenn das Spiel ausgeschaltet wird, replaced, wenn ein anderes Spiel oder eine geänderte Einstellung ein neues Match beginnt, oder idle, wenn die Trainingssession nach ihrer Leerlaufzeit endet; game_ended nennt den Grund und den Sieger. Ein Spiel, das nach dem Leerlauf-Ende oder nach einer zurückgenommenen Siegaufnahme weitergeht, beginnt erneut als resumed." width="560">
</picture>

- **Beginn:** Das Spiel beginnt, sobald es eingerichtet ist, vor dem ersten Dart, damit eine Automation die Walk-ons spielen oder das Licht setzen kann. Mehrere Einstellungen in einem Schritt, wie die Lobby, ein Sprachbefehl und `homedarts.start_game` sie ändern, beginnen es einmal. Eine danach geänderte Einstellung, die das Match neu beginnt, etwa die Zahl der Spieler oder Legs über die Entitäten, beendet das Spiel als `replaced` und beginnt das neue.
- **Gewonnen:** Ein Match endet, sobald die Darts seiner Siegaufnahme gezogen sind, denn dann zählt das Match; `match_won` kommt vorher, mit dem Siegdart. Ein Spiel allein und ein Trainingsspiel haben keinen Sieger: Sie enden, wenn sie gestoppt oder ersetzt werden, oder nach der Leerlaufzeit.
- **Leerlauf:** Endet die Trainingssession nach ihrem *Session-Timeout*, endet das Spiel als `idle`; sein nächster Dart beginnt es erneut mit `resumed: true`, oder ein Tipp auf **Weiter**, wo [nur Spiele in HomeDarts zählen](#was-zählt), und ebenso die Rücknahme der Siegaufnahme. Auf jedes `game_started` folgt genau ein `game_ended`.
- **Neustarts:** Das Board merkt sich das Spiel, das es gemeldet hat, sodass ein Neustart von Home Assistant kein Spiel noch einmal meldet und ein laufendes Spiel danach wie gewohnt endet.

Der [Blueprint für Walk-on-Musik](automations.de.md#walk-on-music) spielt mit `game_started` die Songs der Spieler, und die [Lichtshow](automations.de.md#light-show) setzt die Szene zum Spielen.

## Trainingssession

Die Integration zählt deine Darts in Trainingssessions, in Home Assistant und unabhängig von Autodarts-Spielen. Sessions überstehen Neustarts.

- **Starten und beenden:** Der Schalter *Trainingssession* startet eine Session bei null und beendet sie. *Neue Trainingssession* beendet die laufende Session und startet die nächste.
- **Automatisch:** Ist *Sessions automatisch starten* an, startet der erste Dart eine Session, wenn keine läuft, oder mit [nur Spielen in HomeDarts](#was-zählt) der erste Dart eines Spiels. *Session-Timeout* beendet eine Session so viele Minuten nach ihrem letzten Dart; `0` lässt sie weiterlaufen.
- **Ohne Session** werden Darts und Aufnahmen weiter als [Board-Ereignisse](#board-ereignisse) gemeldet, etwa für eine 180-Feier im Online-Spiel, aber nicht gezählt.
- **Von Hand und der Bot:** Von Hand eingegebene Darts zählen wie erkannte, ein korrigierter Dart zählt korrigiert; die Darts des Bots zählen für keine Session, und die beim [Ausbullen](games.de.md#ausbullen) auch nicht.
- **Historie:** Eine beendete Session behält ihre Summen, bis die nächste beginnt. *Average der letzten Session* hält den 3-Dart-Average jeder beendeten Session mit Darts fest; sein Verlauf zeigt deine Entwicklung.

Mit den Standardwerten, automatischer Start an und keine Pausengrenze, zählt jeder Dart wie in Version 1.0.

| Entität | Typ | Beschreibung |
| --- | --- | --- |
| Training Darts | Sensor, Summe | Darts der Session. Das Attribut `hits` zählt die Treffer pro Feld, etwa `{"T20": 12, "S20": 30, "BULL": 2, "MISS": 3}`; das Trefferbild nutzt es. |
| Training Punkte | Sensor, Summe | Summe aller Punkte. |
| Training 3-Dart-Average | Sensor | Punkte pro drei Darts, der übliche Durchschnitt im Darts. Vor dem ersten Dart *unbekannt*. |
| Training Aufnahmen | Sensor, Summe | Aufnahmen mit mindestens einem gezählten Dart. |
| Training höchste Aufnahme | Sensor | Höchste Aufnahme der Session. |
| Training 100+ Aufnahmen | Sensor, Summe | Aufnahmen mit 100–139 Punkten. |
| Training 140+ Aufnahmen | Sensor, Summe | Aufnahmen mit 140–179 Punkten. |
| Training 180er | Sensor, Summe | Aufnahmen mit drei Triple 20. |
| Training Triples | Sensor, Summe | Darts in einem Triple-Feld. |
| Training Doubles | Sensor, Summe | Darts in einem Double-Feld (ohne Bull). |
| Training Bull-Treffer | Sensor, Summe | Darts im Bull oder Single Bull. |
| Training Fehlwürfe | Sensor, Summe | Darts außerhalb der Wertungsfelder. |
| Beginn der Trainingssession | Sensor, Zeitstempel | Wann die Session begonnen hat. |
| Trainingssession | Schalter | An, solange eine Session läuft. Einschalten startet eine Session bei null, Ausschalten beendet sie. |
| Neue Trainingssession | Taste | Beendet die laufende Session und startet die nächste; das Board selbst bleibt unberührt. |
| Was zählt | Auswahl, *Konfiguration* | Welche Darts zählen: *Jeder Dart*, der Standard, oder [nur Spiele in HomeDarts](#was-zählt). Eine [Dartscheibe ohne Autodarts](without-autodarts.de.md) hat sie nicht, denn ihre Darts kommen nur in HomeDarts an. |
| Sessions automatisch starten | Schalter, *Konfiguration* | Der erste Dart, der zählt, startet eine Session, wenn keine läuft. Standardmäßig an. |
| Session-Timeout | Zahl, *Konfiguration* | Minuten ohne Darts, 0–240, nach denen eine Session von selbst endet. `0`, der Standard, lässt sie weiterlaufen. |
| Average der letzten Session | Sensor, Punkte | 3-Dart-Average der letzten beendeten Session. |

Im Einzelnen:

- **Training Darts:** Das Attribut `summary` ist die Session in einem Satz in der Sprache von Home Assistant, etwa „30 Darts, 3-Dart-Average 57,3, höchste Aufnahme 140, 1 × 180.“, für den [Trainingsbericht](automations.de.md#training-report), und `average`, `highest_visit` und `scores_180` sind der Rest davon. Der Recorder speichert nichts davon.
- **Training höchste Aufnahme:** Darts, die eine verpasste Entnahme zu einer Aufnahme mit mehr als drei Darts zusammenfasst, setzen keine, wie bei den 100+, 140+ und 180er Aufnahmen, zählen aber für Darts, Punkte und Average.
- **Average der letzten Session:** Attribute: `started`, `ended`, `duration_minutes`, die Summen, `manual_darts` (von Hand eingegebene Darts), `total_darts` (Darts von Aufnahmen, die mit ihren Punkten eingegeben wurden) und `sessions` mit den letzten 20 Sessions, die der Recorder nicht speichert.

Die Summen nutzen die Zustandsklasse *total* mit dem Start der Session als `last_reset`: Die Statistik von Home Assistant summiert sie pro Session, und eine Korrektur oder eine zurückgenommene Aufnahme kann sie senken. Die Aufnahmen mit 100+, 140+ und 180 zählen, sobald eine Aufnahme abgeschlossen ist, wenn ihre Darts gezogen werden. [So wird gezählt](how-it-works.de.md#trainingssession).

### Was zählt

Du spielst auch in der Autodarts-App und willst nur deine Spiele in HomeDarts in der Statistik haben? Stelle *Was zählt* auf *Nur Spiele in HomeDarts*, in der Ansicht **Training** des [automatischen Dashboards](cards.de.md#automatisches-dashboard) unter *Trainingseinstellungen* oder auf der Geräteseite des Boards.

- **Außerhalb eines Spiels zählt kein Dart:** nicht für eine Session, die letzten Aufnahmen, die Heatmap, die Darts des Tages, die Serie, das Tagesziel, die Bestleistungen, die Doubles oder den Wochenbericht. Die [Board-Ereignisse](#board-ereignisse) kommen weiter, Licht und Automationen bleiben also, wie sie sind.
- **Im Spiel zählt jeder Dart wie bisher.** Ein Spiel ist ein Match, ein Partyspiel, ein Trainingsspiel, ein Trainingsplan oder ein Match eines Turniers, ab dem Moment, in dem jemand es in HomeDarts startet, bis es entschieden ist.
- **Niemand startet aus Versehen ein Spiel:** Der erste Dart nach einem Match oder Trainingsspiel startet kein neues, denn er kann schon einer der Autodarts-App sein. Das machen **Revanche**, **Noch einmal** oder die [Spielauswahl](cards.de.md#spielauswahl). Auch zwischen zwei Matches eines Turniers zählen Darts für nichts. Ein Turnier und ein Trainingsplan gehen wie bisher von selbst weiter.
- **Allein wartet das nächste Leg auf einen Tipp,** denn sonst beendet niemand dein Spiel: Tippe nach einem gewonnenen Leg auf **Weiter** und spiel weiter. Bis dahin zählen deine Darts für nichts.
- **Ein Spiel, das du mittendrin verlässt,** geht mit dem nächsten Dart weiter, egal was du dann spielst. Tippe in der Spielauswahl auf **Spiel beenden**, bevor du zur Autodarts-App wechselst. Hast du ein *Session-Timeout* eingestellt, wartet das Spiel nach einer so langen Pause auf **Weiter**.
- **Eine Session ändert daran nichts,** auch keine, die du oder eine Automation startet: Sie zählt die Darts deiner Spiele. Soll auch freies Training zählen, wähle *Jeder Dart*, das ist nur ein Tipp.
- ***Sessions automatisch starten*** sagt nur, ob mit dem ersten Dart, der zählt, auch eine Session beginnt. Ist es aus, zählen deine Spiele trotzdem für den Tag und die Bestleistungen, nur in keiner Session.
- **Die Karten sagen, was zuerst kommt:** *Starte ein Spiel*, *Tippe auf „Weiter“* oder in einem Turnier *Gleich geht es weiter*, statt *Bereit – wirf!*.

Eine andere Wahl gilt ab dem nächsten Dart; was schon gezählt hat, bleibt.

## Bestleistungen, Serie und Tagesziel

Home Assistant merkt sich deine besten Werte, die Tage, an denen du trainiert hast, und deine Darts pro Tag. Jeder erkannte Dart zählt für den Tag, mit oder ohne Session, außer du lässt [nur Spiele in HomeDarts](#was-zählt) zählen. Die Rekorde sind die des Boards: Bei mehreren Spielern kann der beste Wert davor auch von jemand anderem sein. Der erste Wert eines Rekords setzt ihn still; wer ihn übertrifft, löst `personal_best` aus, gleiche Werte zählen nicht. Die Rekorde eines Legs zählen, wenn das Leg verbucht wird, also wenn seine Darts gezogen werden; ein Sieg, den eine Korrektur zurücknimmt, setzt also keinen; die eines Trainingsspiels zählen ebenso mit seiner letzten Aufnahme. Eine [zurückgenommene Aufnahme](#aufnahme-zurücknehmen-homedartsundo_visit) nimmt die Rekorde zurück, die sie aufgestellt hat; ihre Darts sind wieder die laufende Aufnahme und zählen weiter für den Tag, die Serie und das Tagesziel. Darts, die ein weiteres Zurücknehmen wegnimmt, und einer, den das Board zurücknimmt, zählen dafür nicht mehr.

| Rekord | Bester Wert | Aus |
| --- | --- | --- |
| `highest_visit` | höchster | einer Aufnahme mit bis zu drei Darts, nach den Punkten, die ihr Spiel zählt: keine bei Cricket |
| `highest_checkout` | höchster | einem gewonnenen X01-Leg mit Double-Out |
| `fewest_darts_101` bis `fewest_darts_1001` | wenigste | einem gewonnenen X01-Leg mit Double-Out, das mit 101, 301, 501, 701, 901 oder 1001 begann, allein gespielt, nicht als Team |
| `best_cricket_mpr` | höchster | den Marks pro Runde eines gewonnenen Cricket-Legs, allein gespielt |
| `around_the_clock`, `doubles` | wenigste | Darts eines beendeten Trainingsspiels |
| `bobs_27` | höchster | den Punkten eines geschafften Bob's 27 |
| `checkout`, `checkout_121` | höchster | dem höchsten Rest, der im Checkout-Training oder im 121-Checkout gecheckt wurde |
| `catch_40`, `jdc_challenge`, `singles`, `treble_20` | höchster | den Punkten eines beendeten Spiels Catch 40, JDC Challenge, Singles-Training oder 99 auf Triple 20 |
| `best_session_average` | höchster | einer beendeten Trainingssession mit mindestens 30 Darts |

| Entität | Typ | Beschreibung |
| --- | --- | --- |
| Letzte Bestleistung | Sensor, Zeitstempel | Wann die letzte Bestleistung fiel; vor der ersten *unbekannt*. Attribute: `record`, `value`, `previous` und `name` dieser Bestleistung sowie der beste Wert jedes Rekords unter seinem Schlüssel, etwa `highest_checkout`. |
| Darts heute | Sensor, Darts, Summe | Heute erkannte Darts; beginnt um Mitternacht bei 0, mit Mitternacht als `last_reset`. |
| Trainingsserie | Sensor, Dauer in Tagen | Tage in Folge mit mindestens einem Dart. Sie bleibt, bis ein ganzer Tag ohne Darts vergeht. |
| Tagesziel | Zahl, Darts, *Konfiguration* | Darts, die du jeden Tag werfen willst, 0–2000 in Zehnerschritten; `0`, der Standard, setzt kein Ziel. Erreichen die Darts von heute das Ziel, löst `daily_goal_reached` einmal aus. |

Im Einzelnen:

- **Darts heute:** Attribute: `goal`, `goal_reached`, `progress` (Prozent des Ziels) und, solange das Ziel offen ist, `reminder`, der Satz der [Trainingserinnerung](automations.de.md#training-reminder) in der Sprache von Home Assistant.
- **Trainingsserie:** Attribute: `best_streak`, `trained_today`, `last_day` und, bis zum ersten Dart eines Tages, der die Serie beenden würde, `reminder`, der Satz der [Trainingserinnerung](automations.de.md#training-reminder).
- **Tagesziel:** Ein höheres Ziel, das du nach dem Erreichen setzt, lässt sich erneut erreichen, wieder mit dem Ereignis.

## Wochenbericht

Home Assistant fasst deine Trainingswoche zusammen. Jeder erkannte Dart zählt, mit oder ohne Session, wie bei den Darts des Tages, und mit [nur Spielen in HomeDarts](#was-zählt) die der Spiele. Endet die Woche, standardmäßig montags um Mitternacht in der Zeitzone von Home Assistant, meldet das Ereignis `weekly_report` die Woche, und die nächste Woche beginnt bei null. Der [Blueprint Weekly report](automations.de.md#weekly-report) schickt ihn auf dein Handy.

| Wert | Bedeutung |
| --- | --- |
| `darts` | In der Woche erkannte Darts |
| `visits`, `average` | Abgeschlossene Aufnahmen und ihr 3-Dart-Average, ohne die Darts beim [Ausbullen](games.de.md#ausbullen) |
| `average_change` | Der Average minus dem Average der Vorwoche; `null`, außer beide Wochen haben einen |
| `highest_visit`, `scores_180` | Die höchste Aufnahme mit bis zu drei Darts und die Aufnahmen aus drei Triple 20 |
| `sessions` | [Trainingssessions](#trainingssession) mit Darts, die in der Woche endeten |
| `training_minutes` | Zeit am Board: die Zeit von Dart zu Dart, ohne Pausen von mehr als fünf Minuten |
| `checkout_rate`, `darts_at_double`, `checkouts` | X01-Übungslegs: ausgecheckte Legs pro Dart aufs Double, wie bei *Übungsspiel Checkout-Quote* |
| `legs`, `matches` | Beendete Übungslegs und entschiedene Übungsmatches mehrerer Spieler, verbucht, wenn die Darts gezogen werden |
| `streak`, `daily_goals` | Die Trainingsserie am Ende der Woche und die Tage, an denen das Tagesziel erreicht wurde |
| `plans` | In der Woche bis zum Ende gespielte [Trainingspläne](games.de.md#trainingspläne) |
| `personal_bests` | Die Bestleistungen der Woche mit `record`, `value` und `name`, die neueste zuerst, höchstens 10 |
| `week_start`, `week_end` | Beginn und Ende der Woche, in UTC |

| Entität | Typ | Beschreibung |
| --- | --- | --- |
| Wochenbericht | Sensor, Darts, Summe | Darts der laufenden Woche; jede Woche beginnt bei 0, mit ihrem Beginn als `last_reset`. |
| Tag des Wochenberichts | Auswahl, *Konfiguration* | Der Tag, der die Woche beendet, `monday` bis `sunday`; standardmäßig `monday`. |
| Uhrzeit des Wochenberichts | Uhrzeit, *Konfiguration* | Die Uhrzeit an diesem Tag, auf die Minute; standardmäßig Mitternacht. |

Im Einzelnen:

- **Wochenbericht:** Attribute: die Werte oben für die bisherige Woche, `average_change` gegenüber dem letzten Bericht `last_week` mit dem letzten Bericht und `title` und `summary`, die bisherige Woche in den Worten des [Berichts](automations.de.md#weekly-report). Der Recorder speichert diese drei nicht, ebenso wenig `personal_bests`.

Ein neuer Tag oder eine neue Uhrzeit beendet die laufende Woche bei ihrem nächsten Eintreten. Ein Bericht, der fällig wurde, während Home Assistant aus war, folgt beim nächsten Start; die Wochen dazwischen hatten keine Darts und entfallen. [Wie die Woche gezählt wird](how-it-works.de.md#wochenbericht).

## Trainingskalender

Der **Trainingskalender** (`calendar.*_trainingskalender`) zeigt deine beendeten Trainingssessions und Übungsmatches im Kalender von Home Assistant, etwa *Training · 312 Darts · Ø 54,2* oder *501 · Alex 3:2 Sam*. Er ist nur lesbar. Seine Titel folgen auf Deutsch, Niederländisch, Französisch und Spanisch der Sprache von Home Assistant, mit dem Dezimalkomma; andere Sprachen lesen sich wie Englisch, etwa *Training · 312 Darts · Ø 54.2*.

<img src="images/de/training-calendar.png" alt="Der Kalender von Home Assistant mit einer Woche voller Trainingssessions und Übungsmatches von Alex, Sam und Kim" width="760">

- **Trainingspläne**, die bis zum Ende gespielt wurden, laufen von ihrem Start bis zu ihrem Ende, etwa *Trainingsplan · Doppel-Tag*. Die Beschreibung nennt die Schritte und die Darts.
- **Sessions** reichen von ihrem Beginn bis zu ihrem Ende. Die Beschreibung nennt die 180er, die 140+- und 100+-Aufnahmen und die höchste Aufnahme (*Max*).
- **Matches** mehrerer Spieler, in jedem Spiel, reichen vom ersten bis zum entscheidenden Dart. Der Titel zeigt die gewonnenen Sätze, oder die Legs, wenn ein Satz das Match entscheidet; Spieler ohne Namen erscheinen als `#1` bis `#8` und der Bot mit seinem Namen, etwa *Nora (Bot)*, und ein Team-Match nennt beide Teams, etwa *501 · Alex & Kim 1:0 Sam & Lea*. Die Beschreibung nennt Average, Marks pro Runde oder Punkte jedes Spielers. Matches von vor Version 1.6 kennen ihren ersten Dart nicht und erscheinen als eine Minute.
- **Ein Jahr Verlauf.** Der Kalender behält die Sessions und Matches der letzten 365 Tage, höchstens je 3.000. Ein Board aus der Zeit vor Version 1.6, die den Kalender brachte, beginnt mit seinen letzten 20 Sessions und Matches.
- **Zustand:** Der Kalender ist *aus*, weil nichts bevorsteht. Seine Attribute zeigen die Session oder das Match, das zuletzt endete. Endete es im ersten Durchlauf der Stunde, die sich wiederholt, wenn die Uhren zurückgestellt werden, bleiben sie leer bis zur ersten Aktualisierung, nachdem die Uhr dieses Ende wieder erreicht hat.

Kalender-Auslöser und die Aktion `calendar.get_events` funktionieren wie bei jedem Kalender, etwa um die Sessions eines Monats in einer Vorlage zu zählen.

## Übungsspiel

Spiele X01, [Cricket](#cricket) oder ein [Partyspiel](#partyspiele) am lokalen Board ohne Autodarts-Spiel. Home Assistant zählt herunter, erkennt Überwerfen und zeigt den Checkout-Weg. Das Spiel braucht keine Cloud und übersteht Neustarts. Die [Anleitung zu Spielen und Regeln](games.de.md) erklärt, wie du ein Spiel startest, und die Regeln jedes Spiels; dieser Abschnitt ist die Referenz seiner Entitäten.

<img src="images/de/practice-checkout.webp" alt="Animation: ein 141er-Checkout in einem 501-Leg. Nach jedem Dart ändern sich Rest, Weg und umrandetes Feld: T20 T19 D12, dann Game shot und ein neues Leg" width="620">

- **Starten:** Wähle 101, 301, 501, 701, 901 oder 1001 in *Übungsspiel*. Darts, die schon im Board stecken, zählen nicht. *Übungsspiel neues Leg* beginnt das Leg wieder beim vollen Rest.
- **Startpunkte und Teams:** Jeder Spieler kann mit eigenen Startpunkten beginnen, und vier Spieler können als zwei Teams spielen; siehe [Teams und Startpunkte](#teams-und-startpunkte).
- **In- und Out-Modus:** *Übungsspiel In-Modus* und *Übungsspiel Out-Modus* sind `straight`, `double` oder `master`, wie auf play.autodarts.io. Mit Double- oder Master-In beginnt die Zählung eines Spielers mit dem ersten Double oder Bullseye des Legs, mit Master auch einem Triple; Darts davor zählen nichts, und ein Überwerfen nimmt die Öffnung zurück. Die Karte fordert es und umrandet den Doppelring. Mit Master-Out checkt auch ein Triple. *Übungsspiel Double-In* und *Übungsspiel Double-Out* bleiben für Automationen: an ist der Modus Double, aus Straight.
- **Bull-Modus und Rundengrenze:** *Übungsspiel Bull-Modus* `50_50` zählt das Single-Bull 50 wie das Bullseye; *Übungsspiel maximale Runden* beendet ein Leg nach so vielen Runden mit der niedrigsten Restpunktzahl als Sieger. [Die Regeln](games.de.md#x01).
- **Ausbullen:** Mit *Übungsspiel Ausbullen* und zwei oder mehr Spielern beginnt ein Match mit einem Dart pro Spieler aufs Bull. Wie in den offiziellen Regeln schlägt das Bullseye das Single-Bull und dieses jedes andere Feld; zwei Darts im selben Bull-Feld werfen noch einmal, in umgekehrter Reihenfolge. Außerhalb des Bulls, und mit *Übungsspiel Ausbullen nach Abstand* auch darin, gewinnt der Dart, der der Mitte am nächsten ist, gemessen an den Dart-Positionen, die das Board meldet; ein Dart ohne Position schlägt nie einen gemessenen. Ein Dart neben einem, der noch steckt, gehört dem nächsten Spieler, bei höchstens drei Darts im Board, und ein abgeprallter wird noch einmal geworfen. [Die Regeln fürs Ausbullen](games.de.md#ausbullen).
- **Aufnahmen:** Eine Aufnahme endet, wenn du die Darts ziehst. Nach dem Überwerfen bleibt der Rest vom Beginn der Aufnahme. Darts nach dem Überwerfen oder nach dem Checkout zählen nicht.
- **Checkout:** der Weg für die restlichen Darts der Aufnahme, etwa `T20 T20 BULL` für 170. [So wird der Weg gewählt](how-it-works.de.md#übungsspiel).
- **Matches:** Stelle *Übungsspiel Spielerzahl* auf 2, 3 oder 4, bei einem [Partyspiel](#partyspiele) auf bis zu 8. Nach einer Aufnahme wirft der nächste Spieler; auch beim Überwerfen ist der Nächste dran. Wer zuerst so viele Legs gewinnt, wie *Übungsspiel Legs zum Satzgewinn* sagt, holt den Satz, und wer zuerst *Übungsspiel Sätze zum Sieg* Sätze holt, gewinnt das Match. Der Anwurf wechselt innerhalb eines Satzes jedes Leg, und jeder Satz beginnt mit dem nächsten Spieler. Das Ergebnis mit den Legs des entscheidenden Satzes bleibt in der Karte stehen, bis der nächste Dart ein neues Match beginnt, außer es zählen [nur Spiele in HomeDarts](#was-zählt). Mit einem Spieler zählen die Legs hoch; es gibt keine Sätze und kein Match. [Die Regeln für Matches](games.de.md#matches-legs-und-sätze).
- **Match-Zusammenfassung:** Ein beendetes Match mehrerer Spieler wird für jeden Spieler zusammengefasst: Legs, Sätze und Darts; bei X01 3-Dart- und First-9-Average, Checkout-Quote, höchster Checkout, Aufnahmen mit 100+, 140+ und 180, bestes Leg und Darts aufs Double; bei Cricket Marks pro Runde und Marks. Die [Anzeigetafel](cards.de.md#match-zusammenfassung) zeigt sie nach einem X01- oder Cricket-Match, `match_won` meldet sie, und *Übungsspiel Restpunkte* behält sie in `summary`, bis das nächste Match endet. [Wie die Zahlen gezählt werden](how-it-works.de.md#match-zusammenfassung).
- **Sessions:** Übungsspiel und [Trainingssessions](#trainingssession) sind unabhängig. Ein Dart zählt in beiden.
- **Korrekturen und von Hand eingegebene Darts:** Einen falsch erkannten Dart korrigierst du mit einer Aktion oder einem Tipp auf der Anzeigetafel, übersehene Darts gibst du von Hand ein, und die letzte Aufnahme lässt sich zurücknehmen; siehe [Korrekturen und von Hand eingegebene Darts](#korrekturen-und-von-hand-eingegebene-darts).
- **Bot:** X01, die Cricket- und die Partyspiele lassen sich gegen den Computer in einer Stärke deiner Wahl spielen; siehe [Bot](#bot).
- **Stellwurf:** Wo die übrigen Darts nicht checken können, schlägt das Spiel vor, wohin du stattdessen wirfst; siehe [Stellwürfe](#stellwürfe).
- **Weitere Spiele:** *Übungsspiel* bietet auch die [Cricket-Spiele](#cricket), neun [Partyspiele](#partyspiele) und acht [Trainingsspiele](#trainingsspiele).

| Entität | Typ | Beschreibung |
| --- | --- | --- |
| Übungsspiel | Auswahl | `off` (*Aus*) oder ein Spiel: X01 von `101` bis `1001`, ein Cricket-, ein Party- oder ein Trainingsspiel. Die Wahl startet ein neues Match oder Spiel. |
| Übungsspiel Restpunkte | Sensor | Restpunkte des Spielers am Board; ohne Spiel *unbekannt*. Seine Attribute beschreiben das ganze Spiel, siehe [unten](#attribute-von-übungsspiel-restpunkte). |
| Übungsspiel Checkout-Weg | Sensor | Der Checkout-Weg, etwa `T20 25 D18`; *unbekannt*, wenn es keinen gibt. |
| Übungsspiel Ziel | Sensor | Das Ziel des [Trainingsspiels](#trainingsspiele), etwa `7`, `D16`, `BULL` oder `81`, oder bei [Cricket](#cricket) die nächste offene Zahl, etwa `T19`; ohne Ziel *unbekannt*. |
| Übungsspiel neues Leg | Taste | Beginnt das Leg wieder beim vollen Rest; Legs und Sätze bleiben. Nach einem beendeten Match beginnt es das nächste Match. |
| Übungsspiel neues Match | Taste | Beginnt das Match wieder bei null Legs und Sätzen. |
| Übungsspiel First-9-Average | Sensor, Punkte | 3-Dart-Average der ersten neun Darts jedes Legs, über die letzten 10 Legs aller Spieler am Board. |
| Übungsspiel Checkout-Quote | Sensor, % | Gewonnene Legs pro Dart auf ein Double, über die letzten 10 Legs. |
| Übungsspiel Doppelquote | Sensor, % | Dieselben Darts aufs Double zusammen mit den letzten 10 Ergebnissen aus Doppeltraining und Bob's 27. |
| Übungsspiel gespielte Legs | Sensor, Summe | Beendete Legs in X01, den Cricket-Spielen und den Partyspielen; die Langzeitstatistik zeigt die Legs pro Tag. Eine zurückgenommene Aufnahme, die ein Leg gewonnen hat, nimmt das Leg mit zurück. |
| Übungsspiel Spielerzahl | Zahl, *Konfiguration* | 1–4 Spieler, bei einem [Partyspiel](#partyspiele) und bevor ein Spiel gewählt ist 1–8; mit dem [Bot](#bot) 1–3 neben ihm, bei einem Partyspiel 1–7. |
| Übungsspiel Legs zum Satzgewinn | Zahl, *Konfiguration* | 1–11 Legs gewinnen einen Satz. Eine Änderung startet ein neues Match; ein Trainingsspiel läuft weiter. |
| Übungsspiel Sätze zum Sieg | Zahl, *Konfiguration* | 1–7 Sätze gewinnen das Match. Eine Änderung startet ein neues Match; ein Trainingsspiel läuft weiter. |
| Übungsspiel Spieler *N* | Text, *Konfiguration* | Name von Spieler 1–8, höchstens 20 Zeichen, für Anzeigetafel und Ereignisse. Ohne Namen zeigt die Karte *Spieler N*. |
| Übungsspiel In-Modus | Auswahl, *Konfiguration* | Wie X01-Legs beginnen: `straight` mit jedem Dart, der Standard, `double` mit einem Double oder dem Bullseye, `master` mit einem Double, einem Triple oder dem Bullseye. |
| Übungsspiel Out-Modus | Auswahl, *Konfiguration* | Wie X01-Legs enden: `straight` auf jedem Dart, `double` auf einem Double oder dem Bullseye, der Standard, oder `master` auf einem Double, einem Triple oder dem Bullseye. |
| Übungsspiel Bull-Modus | Auswahl, *Konfiguration* | `25_50`, der Standard: Das Single-Bull zählt 25 und das Bullseye 50; `50_50`: beide zählen 50, und nur das Bullseye ist ein Double. Eine Änderung startet ein neues Match. |
| Übungsspiel maximale Runden | Zahl, *Konfiguration* | 1–50 Runden, nach denen die niedrigste Restpunktzahl ein X01-Leg gewinnt, bei Gleichstand Runde um Runde weiter; `0`, der Standard, spielt ohne Grenze. Eine Änderung startet ein neues Match. |
| Übungsspiel Double-Out | Schalter, *Konfiguration* | An, solange der Out-Modus Double ist; an setzt ihn auf Double, aus auf Straight. Für Automationen aus der Zeit vor dem Out-Modus. |
| Übungsspiel Double-In | Schalter, *Konfiguration* | An, solange der In-Modus Double ist; an setzt ihn auf Double, aus auf Straight, und eine Änderung startet ein neues Match. Für Automationen aus der Zeit vor dem In-Modus. |
| Übungsspiel Ausbullen | Schalter, *Konfiguration* | Ausbullen entscheidet, wer ein Match mehrerer Spieler beginnt. Standardmäßig aus; eine Änderung startet ein neues Match. |
| Übungsspiel Ausbullen nach Abstand | Schalter, *Konfiguration* | Zwei Darts im selben Bull-Feld entscheidet der Abstand, den das Board gemessen hat, statt eines neuen Wurfs. Standardmäßig aus, wie es die offiziellen Regeln wollen; gilt sofort. |
| Übungsspiel Teams | Schalter, *Konfiguration* | Vier Spieler spielen X01 oder ein Cricket-Spiel als zwei Teams. Standardmäßig aus; eine Änderung startet ein neues Match. |
| Übungsspiel Wild Mouse Three in a Bed | Schalter, *Konfiguration* | [Wild Mouse](games.de.md#wild-mouse) mit 3 in a Bed, wie es die Regeln vorsehen. Standardmäßig an; eine Änderung startet Wild Mouse neu. |
| Übungsspiel Startpunkte Spieler *N* | Zahl, *Konfiguration* | Die X01-Startpunkte von Spieler 1–4 für ein Handicap, 2–1001; `0`, der Standard, spielt die Startpunkte des Spiels. |
| Übungsspiel Golf-Löcher | Auswahl, *Konfiguration* | `9` oder `18` Löcher [Golf](#partyspiele); standardmäßig `9`. Eine Änderung startet eine Runde Golf neu. |
| Übungsspiel Count-Up-Runden | Zahl, *Konfiguration* | 1–20 Runden [Count-Up](#partyspiele); standardmäßig `8`. Eine Änderung startet ein Count-Up neu. |
| Übungsspiel Bermuda halbieren ohne Treffer | Schalter, *Konfiguration* | Ob eine Aufnahme ohne Treffer bei [Bermuda](#partyspiele) die Punkte halbiert, wie bei play.autodarts.io; standardmäßig an. Eine Änderung startet ein Bermuda neu. |
| Übungsspiel Round-the-World-Reihenfolge | Auswahl, *Konfiguration* | Die Reihenfolge von [Round the World](#partyspiele) vor dem Bull: `ascending` (1 bis 20, der Standard), `descending` (20 bis 1) oder `random`, in jedem Leg neu. |
| Übungsspiel Gotcha-Zielpunktzahl | Zahl, *Konfiguration* | 101–1001, die Punktzahl, bis zu der [Gotcha](#partyspiele) zählt; standardmäßig `301`. Eine Änderung startet ein Gotcha neu; das Leg endet, wie es *Übungsspiel Out-Modus* verlangt. |
| Übungsspiel Gotcha gleiche Endziffern | Schalter, *Konfiguration* | Auch ein Dart, der einen Spieler bei [Gotcha](games.de.md#gotcha) auf genau 100, 200, 300 … Punkte Rückstand bringt, schickt den Führenden auf 0 zurück. Standardmäßig aus; eine Änderung startet ein Gotcha neu. |
| Übungsspiel Gotcha Joker-Feld | Schalter, *Konfiguration* | Wer bei [Gotcha](games.de.md#gotcha) mindestens 100 Punkte zurückliegt, bekommt für jede Aufnahme eine Zahl, und der erste Dart darin schickt den Führenden auf 0 zurück. Standardmäßig aus; eine Änderung startet ein Gotcha neu. |
| Übungsspiel letzte Runde | Schalter, *Konfiguration* | [Killer, Round the World und Gotcha](games.de.md#die-letzte-runde) enden auch ohne den Bot nach einer letzten Runde, und wer dann vorn liegt, gewinnt. Standardmäßig aus; eine Änderung startet eines dieser Spiele neu. |
| Übungsspiel manuelle Eingabe | Schalter, *Konfiguration* | Darts lassen sich [von Hand eingeben](#korrekturen-und-von-hand-eingegebene-darts), mit [`homedarts.throw_dart`](#dart-eingeben-homedartsthrow_dart) oder dem Tastenfeld der Anzeigetafel. Standardmäßig aus. |
| Übungsspiel Bot | Auswahl, *Konfiguration* | Wer der [Bot](#bot) ist: `off`, der Standard, `adaptive`, der sich den Spielern anpasst, `first_time`, `beginner`, `pub`, `club`, `pro` oder `level`, eine eigene Stärke aus *Übungsspiel Bot-Stärke*. Den Bot dazuzusetzen oder nach Hause zu schicken, startet ein neues Match. |
| Übungsspiel Bot-Laune | Auswahl, *Konfiguration* | Wie der Bot spielt, der sich anpasst: `kind` lässt dich öfter gewinnen, `even`, der Standard, spielt auf Augenhöhe, `tough` fordert dich heraus. |
| Übungsspiel Bot-Stärke | Zahl, *Konfiguration* | Der 3-Dart-Average, den der [Bot](#bot) spielt, 5–120; `0`, der Standard, spielt ohne Bot. Solange der Bot sich anpasst, ist es die Stärke, die er gerade spielt, und eine Zahl von Hand behält er. |
| Übungsspiel Bot-Pause | Zahl, *Konfiguration* | Sekunden vor jedem Dart des Bots und bevor seine Aufnahme endet, 0–10 in Schritten von 0,5; standardmäßig `2`. |

Im Einzelnen:

- **Übungsspiel:** `off` (*Aus*), `101`, `301`, `501`, `701`, `901`, `1001`, ein Cricket-Spiel (`cricket`, `cut_throat`, `tactics`, `wild_mouse`, `random_cricket`, `hidden_cricket`), ein Partyspiel (`shanghai`, `halve_it`, `killer`, `golf`, `baseball`, `count_up`, `bermuda`, `round_the_world`, `gotcha`) oder ein Trainingsspiel: `around_the_clock`, `doubles` (*Doppeltraining*), `checkout` (*Checkout-Training*), `bobs_27`, `checkout_121` (*121-Checkout*), `catch_40`, `jdc_challenge`, `singles` (*Singles-Training*).
- **Übungsspiel Ziel:** Im Checkout-Training ist das Ziel der Rest zum Auschecken; Wild Mouse zeigt auch `D` oder `T` für jedes Double oder Triple. Attribute: `drill`, `name` (wer trainiert, wenn der Spieler einen Namen hat), `finished`, `visit`, `progress` und `targets`, `darts`, `hits`, `hit_rate`, die [Bestleistung](#bestleistungen-serie-und-tagesziel) des Spiels als `best`, und `results` mit den letzten 10 Ergebnissen, die der Recorder nicht speichert. Bob's 27 ergänzt `score`; Checkout-Training und 121-Checkout ergänzen `remaining`, `checkout`, `bust`, `won`, `attempt_visit`, `attempt_visits`, `attempts`, `successes` und `rate`; Catch 40 ergänzt `score`, `checkouts` und dieselben Werte des Rests, der gerade gecheckt wird; die JDC Challenge ergänzt `part`, `score` und `parts`, das Singles-Training `score` und 99 auf Triple 20 `score` und `average`.
- **Übungsspiel Checkout-Quote:** Ein Dart zählt als Dart aufs Double, wenn ein Double den Rest checken könnte: 2 bis 40 bei geraden Zahlen oder 50. Nur mit Double-Out.
- **Übungsspiel Spielerzahl:** Wer X01, ein Cricket- oder ein Trainingsspiel wählt, behält die ersten vier. Eine Änderung startet ein neues Match.
- **Übungsspiel Spieler *N*:** Einen Namen, den ein anderer Spieler im Spiel schon hat, in welcher Schreibung auch immer, lehnt es ab; ein Spielerplatz außerhalb des Spiels, jenseits von *Übungsspiel Spielerzahl* oder auf dem Platz des Bots, gibt einen solchen Namen ab. Attribut `seat`: die Nummer des Spielers, nach der die Karten den Namen auch unter einer eigenen Entitäts-ID richtig zuordnen. Sie zählt die Plätze, auch nachdem jemand [das Match verlassen](games.de.md#ein-spieler-geht) hat: *Spieler 4* auf dem dritten Platz bekommt seinen Namen in *Übungsspiel Spieler 3*.
- **Übungsspiel In-Modus:** Eine Änderung startet ein neues Match.
- **Übungsspiel Out-Modus:** Vor dem ersten Dart eines Legs gilt eine Änderung sofort, während eines Legs ab dem nächsten Leg; das laufende Leg behält seine Regeln.
- **Übungsspiel Startpunkte Spieler *N*:** Ändern sich die Startpunkte eines Spielers im laufenden X01-Match, beginnt ein neues Match; jedes andere Spiel läuft weiter. Attribut `seat` (siehe die Namen); auch hier zählen die Plätze.
- **Übungsspiel Round-the-World-Reihenfolge:** Eine Änderung startet ein Round the World neu.

### Attribute von Übungsspiel Restpunkte

*Übungsspiel Restpunkte* trägt, was die Karten von einem Spiel in X01 zeigen. Die [Cricket-Spiele](#cricket) und die [Partyspiele](#partyspiele) haben daneben eigene Attribute.

- **Das Spiel und seine Regeln:** `game`, `double_out` (die Regel des laufenden Legs), `double_in`, `in_mode`, `out_mode`, `bull_mode`, `max_rounds`, `players`, `legs_to_win` und `sets_to_win`.
- **Das Match:** `match`, eine Nummer, die mit jedem neuen Match steigt, und `fresh`, das bis zu seinem ersten Dart `true` ist.
- **Das Leg:** `leg`, seine Nummer im Match, ab 1, die auch ein Leg zählt, das unentschieden endete (in einem Trainingsspiel, das wievielte Mal es läuft), `starter`, der Spieler, der es begonnen hat, `round` (ab 1), `darts` und `average` sowie `start`, die Startpunkte des Spielers am Board.
- **Der Spieler am Board,** beim Ausbullen der, der gerade auf das Bull wirft: `player`, `name`, `place` (wie bei jedem Spieler unten) und `opened` (er hat mit Double-In geöffnet oder spielt ohne).
- **Die Aufnahme:** `visit_id`, eine Nummer, die mit jeder Aufnahme steigt und mit einer zurückgenommenen Aufnahme wiederkommt, `visit` (ihre Felder), `checkout`, `setup` (der [Stellwurf](#stellwürfe), wo kein Checkout möglich ist), `bust`, `won`, `worth`, was die Aufnahme im Spiel bisher wert ist, mit jedem Dart in `darts`, wie [unten](#was-die-letzten-aufnahmen-bewirkt-haben), und `undo`, das `true` ist, solange [`homedarts.undo_visit`](#aufnahme-zurücknehmen-homedartsundo_visit) die letzte Aufnahme zurücknehmen kann. Hat jemand einen Dart der Aufnahme gelöscht, steht er in `deleted` als `segment`, null, sobald drei andere Darts da sind, dazu in `left`, wie viele Darts noch zu werfen sind, und in `waits`, ob die Darts gezogen sind und die Aufnahme auf diese wartet; sonst ist es null.
- **Das Ergebnis:** `winner` (der Matchgewinner bis zum nächsten Dart), `draws` (ob das Turniermatch unentschieden enden kann) und `draw` (es ist es, bis zum nächsten Dart). `result` sagt ab dem entscheidenden Dart, wer das Leg gewonnen hat, und ist leer, solange das Leg läuft: `decides` (`leg`, `set` oder `match`, das Höchste, was das Leg entscheidet), `winners` (wer gewonnen hat, beide Partner eines Teams, bei einem Unentschieden niemand), `draw` und `final`, das bis zum Ziehen der Darts `false` ist, weil eine Korrektur das Ergebnis noch zurücknehmen kann. Gewonnen hat nicht immer der Spieler am Board: Bei Killer und Cut-Throat kann ein Dart jemand anderen gewinnen lassen.
- **Was auf dem Spiel steht,** in `stakes`: das Höchste, was der nächste Dart für den Spieler am Board oder sein Team entscheiden kann, `leg`, `set` oder `match`, und nichts, solange kein einzelner Dart es kann. Das ist ein Dart, der das Leg gewinnt, etwa das offene Double in X01, das letzte Leben bei Killer oder die letzte Zahl bei Cricket, wenn der Spieler nicht nach Punkten zurückliegt, und der letzte Dart der letzten Runde eines Legs. Ein Dart, der jemand anderen gewinnen lässt, zählt nicht, und `match` kann auch das Ende eines [unentschiedenen Matches](games.de.md#best-of-und-unentschieden) sein. Leer ist es beim Ausbullen, nach einer vollständigen Aufnahme und in den Trainingsspielen, auch vor dem letzten Dart eines Checkouts dort. `stakes_beds` nennt jedes Feld, das es schafft, etwa `D20`, oder `S20` und `D10` bei Straight Out, und `MISS`, wo der letzte Dart der letzten Runde überall gewinnt.
- **Wie spannend es ist,** in `tension`, von 0 bis 4: 1 ist ein entspanntes Leg, 2 sein letztes Drittel oder ein Leg, mit dem jemand das Match gewinnen kann, 3 ein Dart, der das Leg oder den Satz gewinnen kann, oder ein Leg, das das Match für alle entscheidet, und 4 ein Dart, der das Match gewinnen kann, oder das Ende eines Legs um das Match. Allein ist es höchstens 1, und in einem Trainingsspiel, beim Ausbullen und solange niemand spielt, 0. Ein Licht kann dem folgen, und der Caller tut es: je mehr Spannung, desto weniger Worte, und vor einem Dart, der das Match gewinnen kann, nur [die Zahl](scoreboard.de.md#das-ende-eines-matches-stille-und-sieg).
- **Wer als Nächstes wirft,** in `next_player`: der Spieler, der an der Reihe ist, sobald die Darts gezogen sind, so wie es gerade steht; bei Killer wird übergangen, wer raus ist. Niemand steht darin allein und in Trainingsspielen, nach dem gewonnenen Match und solange es nicht entschieden ist: beim Ausbullen und in der letzten Aufnahme eines Legs mit begrenzten Runden.
- **Was kommen muss, bevor ein Dart zählt,** in `waits_for`, wo [nur Spiele in HomeDarts zählen](#was-zählt): `game`, dass jemand eins startet, `go_on`, dass jemand auf **Weiter** tippt oder [`homedarts.next_player`](#weitergeben-homedartsnext_player) aufruft, oder `next_game`, dass das nächste Match des Turniers beginnt, was von selbst geschieht. Leer, wo der nächste Dart zählt.
- **Das Leg davor,** in `last_leg` bis zum Ende des Matches: `leg` (seine Nummer), `winners`, `tied` (niemand hat es gewonnen, und es wird noch einmal gespielt), `darts` des Gewinners oder seines Teams und in X01 `checkout`.
- **Wie nah das Leg am Ende ist,** in `leg_progress`, von 0 bis 1: der Anteil davon, den der Vorderste geschafft hat, oder in einem Spiel mit Runden der Anteil seiner Aufnahmen. 1 ist es erst, wenn jemand das Leg gewonnen hat, und ohne Spiel ist es leer.
- **Die Darts der Spieler,** in `darts_worn`, nach ihren Plätzen: `color`, `face` und `hat` des [Darts, den jeder trägt](tricks.de.md#dein-eigener-dart), `now` mit `hot`, `plaster` oder `sleepy` und `earned` mit `cape`.
- **Was der Abend gebracht hat,** in `evening`: [wer was gewonnen hat, über alle Spiele](#der-abend-bisher).
- **Was die letzten Aufnahmen bewirkt haben,** in `moments`: [jeder Dart, jede Aufnahme und jedes Leg als Fakt](#was-die-letzten-aufnahmen-bewirkt-haben).
- **Jeder Spieler,** in `scores`: `player`, `name`, `remaining`, `opened`, `start`, `legs` (im laufenden Satz oder im entscheidenden Satz eines beendeten Matches), `sets`, `match_legs` (Legs des ganzen Matches), der Match-`average`, im Team-Match das `team` und `key`, der für einen Spieler bis zum Ende des Matches gleich bleibt, auch wenn jemand geht und die Spieler dahinter aufrücken oder ein Spieler einen anderen Namen bekommt, `place` für einen Spieler ohne Namen, der [mit einer anderen Nummer genannt wird](#board-ereignisse) als der seines Platzes, und `lead`, das von 0 bis 1 sagt, wie weit der Spieler im Leg vorn liegt: wie viele gute Aufnahmen der Beste der anderen zum Aufholen braucht, wobei 1 fünf davon sind oder das ganze Leg, wo das kürzer ist ([was eine gute Aufnahme ist](how-it-works.de.md#wie-ein-spiel-steht)).
- **Spitznamen,** in `nickname` neben dem `name` von allen, die [einen haben](tricks.de.md#spitznamen), in `scores` und in den `throws` des Ausbullens. Sie sind für die Show: Automationen richten sich nach dem `name`.
- **Ein Geburtstag,** als `celebrates: true` neben dem `name` von allen, die [heute Abend feiern](scoreboard.de.md#ein-geburtstag), nur in `scores`, auch während des Ausbullens; bei allen anderen fehlt das Feld. Welcher Tag es ist, sagt keine Entität.
- **Die eigene Stimme eines Spielers,** als `own_caller` neben dem `name` von allen, die [eine gewählt haben](scoreboard.de.md#eine-stimme-für-jeden-spieler), nur in `scores`: der Ordner des Voice-Packs. Danach richtet sich die Anzeigetafel, und eine Automation, die selbst Punkte ansagt, kann es auch.
- **Teams,** in `teams` im [Team-Match](#teams-und-startpunkte), sonst keins: `team`, `name` und `players` beider Teams.
- **Der [Bot](#bot),** in `bot`: sein `player`, die Stärke `level`, die er gerade spielt, und [wer er ist und was er gerade macht](#bot), sonst keins. Seine Einträge in `scores`, in den `throws` des Ausbullens und in den `players` der Zusammenfassung tragen `bot: true` und seinen Vornamen in `bot_name`; ihr `name` bleibt leer, denn er ist kein Spieler.
- **Ein Ausbullen,** in `bull_off`: der `player` am Board, `rethrow`, `by_distance` und `throws` mit `player`, `name`, `hit` und `distance`. `dart` ist der Dart der Aufnahme, der zählt, ab 1, und leer, bis einer steckt; `bounced` sagt, wie viele desselben Spielers davor abgeprallt sind, und `extra`, wie viele derselbe Spieler danach geworfen hat, die für niemanden zählen.
- **Die letzten 10 Legs,** in `legs`: `game`, `player`, `name`, `darts`, `average`, `checkout`, `ended` und `rounds` bei einem Leg, das die Rundengrenze entschieden hat.
- **Das letzte beendete Match mehrerer Spieler,** in `summary`: `game`, `ended`, `winner` (keiner bei einem Unentschieden), `draw`, `legs_to_win`, `sets_to_win`, `double_out` und `players` mit `player`, `name`, `legs` (im ganzen Match gewonnen), `sets` und `darts` aller Spieler. X01 ergänzt `average`, `first_9_average`, `checkouts`, `darts_at_double`, `checkout_rate`, `highest_checkout`, `scores_100`, `scores_140`, `scores_180` und `best_leg` (wenigste Darts eines gewonnenen Legs), Cricket `mpr`, `marks` und `best_leg`.
- **Ein [Trainingsplan](games.de.md#trainingspläne):** `plan`, der laufende Plan, `plan_result`, `plan_of_the_day` und `weak_spot`, das Training, das die Anzeigetafel ohne Spiel vor ihm anbietet: `player`, `skill`, `level`, `best` (das Level der besten Fähigkeit) und `drills`, oder keines, solange keine Fähigkeit hinter den anderen liegt. `plan_result` ist das, was der letzte Plan gebracht hat, bis zum nächsten Dart oder Spiel und höchstens sechs Stunden lang: `plan`, `name`, `player`, `completed`, `steps`, `darts`, `minutes`, `results` (jeder Schritt wie in [`plan_step_finished`](#board-ereignisse)), `started`, `ended` und `streak`, die Tage in Folge, an denen der Spieler trainiert hat.
- **Was jemand auf der Seite [Ton & Show](scoreboard.de.md#ton-und-show) der Anzeigetafel gewählt hat:** `household` mit `mood` (`party`, `calm` oder `children`, leer für „Wie immer“), `options`, die auf allen Bildschirmen gelten, mit den Einstellungen eines Skins unter `skin_` und seiner ID, `everybody`, ob alle sie ändern dürfen, und `sayings`, wie oft der Caller etwas außer den Zahlen sagt und wie frech (`often`, `cheek`, `children`)
- **Die [Hausregeln](scoreboard.de.md#hausregeln) des Boards,** in `house_rules`: `hold`, wie viele gelten, und `changes`, das mit jeder Änderung wächst, damit eine offene Seite weiß, wann sie neu nachsehen muss. Ihre Liste steht nur auf der Seite. Was eine Aufnahme erfüllt hat, steht mit den Worten in `moments` und im Ereignis [`house_rule`](#board-ereignisse).
- **Der [Bericht vom Abend](scoreboard.de.md#der-abend-als-sportbericht):** `broadcast` mit `from`, ab wann die Anzeigetafel ihn anbietet, und `matches`, von wie vielen Matches er erzählt, oder nichts, solange es nichts zu erzählen gibt. Der Bericht selbst steht nur auf seiner Seite.

Der Recorder speichert weder `visit`, `visit_id`, `scores`, `result`, `stakes`, `stakes_beds`, `tension`, `next_player`, `waits_for`, `legs`, `last_leg`, `leg_progress`, `darts_worn`, `moments`, `evening`, `summary`, `plan_result`, `household`, `house_rules` noch `broadcast`.

### Was die letzten Aufnahmen bewirkt haben

Zwei Zustände eines Sensors verraten nicht, was zwischen ihnen geschah: Eine Aufnahme, die als Punktzahl eingegeben wird, beginnt und endet in einem Schritt, und ein neues Leg sieht aus wie gesunkene Punkte. `moments` von *Übungsspiel Restpunkte* sagt es. Es enthält die letzten 20 Fakten der Spiele am Board und immer alle der aktuellen Aufnahme, in der Reihenfolge, in der sie geschahen:

```yaml
moments:
  - {id: 1766523600120, visit: 57, seat: 1, type: dart, dart: 1, bed: D20, points: 40, target: D20}
  - {id: 1766523600121, visit: 57, seat: 1, type: killer_made, dart: 1}
  - {id: 1766523604310, visit: 57, seat: 1, type: dart, dart: 2, bed: D19, points: 38, target: null}
  - {id: 1766523604311, visit: 57, seat: 2, type: life_lost, dart: 2, by: 1, lives: 2}
```

- **`id`** steigt mit jedem Fakt des Boards, auch über Neustarts hinweg. Wer sich die höchste merkt, weiß, was neu ist: jeder Fakt darüber.
- **`visit`** ist die `visit_id` seiner Aufnahme, **`seat`** der Spieler, dem es geschah, und **`dart`** der Dart, der es bewirkt hat, so wie die Karten die Darts im Board zählen; leer für die ganze Aufnahme und für das, was erst das Ziehen der Darts entscheidet.
- **Ein Fakt ändert sich nie.** Einer, den eine Korrektur falsch gemacht hat, verschwindet, und was stattdessen stimmt, kommt als neuer mit `corrected: true`. Eine zurückgenommene Aufnahme bringt ihre Fakten so zurück, wie sie waren, mit ihren alten Nummern.

| `type` | Was geschah | Dazu |
| --- | --- | --- |
| `dart` | Ein Dart ist gelandet | `bed` (etwa `T20`, `25`, `BULL` oder `MISS`), `points` des Felds, `target` (was er treffen sollte) |
| `visit` | Die Aufnahme ist vollständig: mit dem dritten Dart, beim Überwerfen, mit dem Dart, der das Leg entscheidet, oder wenn die Darts vorher gezogen werden | `beds`, `points` der Felder, `scored`, bei Cricket `marks`, `worth`, `bust` und `heat`, die Hundertstel, die sie dem [Partymeter](tricks.de.md#das-partymeter) gebracht hat |
| `bust` | Die Aufnahme ging zu weit, auch in den Checkout-Trainings | |
| `leg_won` | Ein Leg ist gewonnen; `seat` hat gewonnen | `winners`, `decides` (`leg`, `set` oder `match`), `how` (`darts`, `rounds` nach der letzten Runde, `shanghai` oder bei Killer `last_one`), `checkout`, `darts` |
| `match_won`, `match_drawn` | Das Match endet damit | bei einem gewonnenen `winners` |
| `leg_tied` | Niemand hat das Leg gewonnen, und es wird noch einmal gespielt; `seat` hat zuletzt geworfen | |
| `bull_off_won` | Das Ausbullen hat entschieden, wer beginnt | `bed`, `distance` |
| `number_closed`, `number_shown` | Drei Marks in einer Zeile von Cricket, oder ein Dart hat eine Zahl von Hidden Cricket gefunden | `row` (ihr Platz in den Marks, ab 0), `target` und bei einer geschlossenen `dead`, wenn alle sie geschlossen haben |
| `number_claimed`, `number_taken` | Ein Dart hat bei Killer eine Zahl gewählt oder eine getroffen, die schon jemand hat | `number`, bei einer vergebenen `owner` |
| `killer_made`, `life_lost`, `player_out` | Killer: ein neuer Killer, ein Leben weniger, ein Spieler ohne Leben | `by` (wer geworfen hat) bei den letzten beiden, bei `life_lost` die übrigen `lives` |
| `score_halved` | Eine Aufnahme ohne Treffer hat bei Halve-It oder Bermuda die Punkte halbiert | `from`, `to` |
| `sent_back` | Gotcha: Jemand ist auf den Punkten von `seat` gelandet, der wieder bei 0 beginnt | `by`, `from` |
| `target_done` | Round the World oder ein Trainingsspiel geht zum nächsten Ziel | `target`, `hits` |
| `checkout_attempt` | Ein Versuch im Checkout-Training, im 121-Checkout oder in Catch 40 ist vorbei | `goal`, `success`, `darts` |
| `drill_finished` | Ein Trainingsspiel ist zu Ende | `completed` (`false` bei einem verlorenen Bob's 27), `score`, `darts` |
| `personal_best` | Die Aufnahme hat eine [Bestleistung](#bestleistungen-serie-und-tagesziel) übertroffen, eine höchste Aufnahme ab 100 Punkten in einem Spiel, das sie zählt. Gemeldet wird sie mit dem Dart, der sie bringt, und sie zählt, sobald die Darts gezogen sind | `record`, `value`, `previous`, `previous_name` |
| `trick` | Die Aufnahme ist [etwas Besonderes](tricks.de.md), etwa drei Doppel | `trick`, `mood`, `rarity`, `level`, `first`, `times`, `times_all`, `golden`, `value` wie im [Board-Ereignis](#board-ereignisse), `dice`, eine Zahl von 0 bis 1, nach der jeder Bildschirm dieselbe Fassung wählt, und im Fieber `fever: true` |
| `house_rule` | Eine [Hausregel](scoreboard.de.md#hausregeln), die die Aufnahme erfüllt hat; `seat` ist, um wen es geht, und sie kommt anstelle eines `saying` | `rule` (ihre Nummer), `event` (etwa `twenty_six`), `text` mit `{name}` für den Spieler, `language`, die Sprache des Textes, `shows` und `speaks`: ob die Anzeigetafel sie zeigt und der Caller sie sagt, `later`: Sie wartet auf das Ende des Legs, weil der nächste Dart das Match gewinnen kann oder weil sie lang ist, und `late` bei einer, die gewartet hat |
| `bot_pace` | Der [Bot](#bot), der sich anpasst, hat mit der Aufnahme zugelegt oder nachgelassen; `seat` ist der des Bots | `trend` (`up` oder `down`), `before` und `level`, die Stärke, als er das zuletzt tat, und die, die er jetzt spielt |
| `bot_closer` | Ein schwacher Bot geht den ersten Schritt näher an die Scheibe, weil er einige Aufnahmen lang nicht weiterkam; `seat` ist der des Bots | |
| `saying` | Der Caller hat außer den Zahlen [etwas zu sagen](scoreboard.de.md#mehr-als-zahlen-sprüche); `seat` ist, wem er es sagt, und `dart` ist leer, außer bei einem Spieler, der endlich wirft, und bei einem weiteren Dart beim [Ausbullen](games.de.md#ausbullen) | `moment` (etwa `twenty_six`, oder `host_welcome` für das, was der Moderator sagt), `other` (der Platz eines zweiten Spielers, von dem der Moderator spricht), `places` (was sonst noch in den Worten steht: der Raum, eine Zahl wie `visit`, mit `when` ein [früherer Abend](scoreboard.de.md#was-er-sich-merkt), etwa `yesterday`, `friday`, `week`, `weeks_3` oder `october`, und bei einer Siegerehrung der `name` der Person, die er aufruft und die nicht am Board sein muss), `teases`, `say`, der Spruch für jede Sprache mit seiner Kennung, oder ein Gespräch mit dem [zweiten Kommentator](scoreboard.de.md#der-zweite-kommentator), etwa `de_duo_match_07` (leer, wo das Board das Match selbst ansagt, wie in einem Turnier vor dem Finale), `memory`, wo er von einem früheren Abend erzählt, mit dem, was es ist, etwa `met` oder `row`, und seiner Zahl, `instead`, bei so einer Erinnerung oder einem Gespräch, was er sonst gesagt hätte (mit `seat`, `other`, `places`, `teases` und `say`), für eine Stimme, die diese Worte nicht aufgenommen hat, `answer`, wo der zweite Kommentator auf einen Spruch im Leg antwortet, mit `teases` und `say`, etwa `de_answer_weak_05`, `wishes` vor einem Match für alle, die [Geburtstag](scoreboard.de.md#ein-geburtstag) haben, jeweils mit `seat`, `teases` und `say` und mit `brief`, wo ein anderes Board die Band hat, und `walks` vor einem Match mit [Einmarsch](scoreboard.de.md#vor-dem-match-der-einmarsch): alle der Reihe nach, jeweils mit `seat`, `teases` und `say`, mit `nick`, ob der Caller auch den Spitznamen rufen darf, mit `here` bei allen, die schon da sind und nur genannt werden, und mit `brief`, wo der Name nur mit dem Schlag der Band kommt |

- **`beds`** ist leer für jeden Dart einer Aufnahme, die als Punktzahl eingegeben wurde: Ihre Felder kennt niemand, und einen `dart` gibt es von ihr nicht.
- **`scored`** ist, was das Spiel von einer Aufnahme zählt: was in X01 abgeht und was in den Partyspielen dazukommt, weniger als 0 für eine Aufnahme, die die Punkte halbiert. Bei Cricket, Killer und den Trainingsspielen ist es leer.
- **`worth`** sagt in jedem Spiel, was die Aufnahme wert ist, wie die Kachel [*Aufnahme*](cards.de.md#was-die-aufnahme-wert-ist) der Anzeigetafel: `value` und `unit`. Die Einheit ist `points`, bei Cricket `marks`, bei Golf `strokes`, bei Baseball `runs`, `hits`, wo ein Spiel rund ums Board geht, und bei Killer `number`, `killer` oder `lives`. Beim Ausbullen ist es leer.
- **`target`** ist eine Zahl für jedes ihrer Felder, `any_double`, `any_treble`, `any_bull`, ein einzelnes Feld wie `D16` oder in der Zeile von Wild Mouse dafür `three_in_a_bed`. `BULL` ist immer das Bullseye. Leer ist es, wo das Spiel nichts Bestimmtes will, etwa für einen Killer, der die anderen jagt.

Die Fakten sind für Karten und Templates. Eine Automation startet mit einem [Board-Ereignis](#board-ereignisse), das genau einmal kommt: Ein Zustand mit denselben Fakten wird mit jeder Änderung des Sensors geschrieben.

### Der Abend bisher

`evening` von *Übungsspiel Restpunkte* merkt sich, was die Spiele am Board an diesem Abend gebracht haben. Er beginnt mit dem ersten Dart eines Spiels und geht über alle Spiele und einen Neustart hinweg weiter. Nach sechs Stunden ohne Dart beginnt die nächste Aufnahme einen neuen, und bis dahin bleibt der letzte Abend stehen, auch wenn seine Darts im Board bleiben. Eine Korrektur und ein Rückgängig nehmen zurück, was sie zurücknehmen.

```yaml
evening:
  began: "2026-12-23T19:03:11+00:00"
  last: "2026-12-23T21:47:30+00:00"
  legs: 7
  matches: 3
  leaders: ["1"]
  players:
    - {key: "1", name: Alex, player: 1, legs: 4, matches: 2, highest_visit: 140}
    - {key: "2", name: null, guest: 1, seat: 2, player: 2, legs: 3, matches: 1, highest_visit: 57}
  tricks:
    - {trick: breakfast, mood: fail, level: normal, key: "2", times: 2, golden: false, at: 1766523600120}
  moments:
    - {type: visit_140, key: "1", times: 1, value: 140, at: 1766523604310}
  meter: 0.62
  fever: {began: "2026-12-23T21:20:04+00:00", until: "2026-12-23T21:21:04+00:00"}
  finale: null
```

- **`players`** hat alle, die dabei waren, mit den Legs und Matches, die sie gegen jemanden gewonnen haben, und ihrer höchsten Aufnahme in X01 und im Training *99 auf Triple 20*. `key` bleibt den ganzen Abend gleich, auf einem anderen Platz und mit einem anderen Namen: Such einen Spieler in den Listen darunter also mit ihm. `player` ist der Platz im laufenden Spiel oder leer, und `dart` der [Dart](tricks.de.md#dein-eigener-dart) des Spielers. Ein Gast ohne Namen hat in `guest` eine Nummer und in `seat` die Nummer, mit der ihn die Anzeigetafel nennt, *Spieler 2*. Sie bleibt bis zum Ende des Matches, auch wenn er es verlässt, und ist leer, wenn in einem späteren Match ein anderer Gast so heißt. Er behält seinen Abend, wenn die Plätze wechseln, etwa bei einer Revanche, oder wenn er mitten im Match oder gleich danach einen Namen bekommt. Der Bot hat `bot: true`.
- **`leaders`** hat die Schlüssel derer mit den meisten gewonnenen Matches, und unter ihnen mit den meisten Legs: mehrere, solange sie gleichauf liegen, und niemanden, wenn alle gleichauf sind.
- **`last`** ist die Zeit der letzten Aufnahme: Sechs Stunden danach ist der Abend vorbei.
- **`tricks`** hat die letzten 24 [Überraschungen](tricks.de.md) jeder Stufe (`level`), einmal je Spieler, und **`moments`** die letzten 32 großen Momente, einmal je Spieler: `visit_100`, `visit_140` und `visit_180` für so viele Punkte oder mehr, `finish_100` für ein Finish ab 100, `nine_marks` bei Cricket, `shanghai` und `knockout` für den, der bei Killer jemanden rauswirft. `times` zählt alle des Abends, `at` ist die Zeit des letzten in Millisekunden, und `value` der beste davon.
- **`meter`** sagt, wie voll das [Partymeter](tricks.de.md#das-partymeter) ist, von 0 bis 1, und **`fever`**, wann das Fieber begonnen hat, das gerade brennt, und wann es endet; ohne eines, und sobald es vorbei ist, steht dort `null`. Das Board zählt beides, egal was seine Bildschirme zeigen. **`finale`** hat die `id` des gewonnenen Matches, solange sich die Überraschungen des Abends dafür verbeugen dürfen.
- **Vergessen** wird er mit [`homedarts.new_evening`](#neuen-abend-beginnen-homedartsnew_evening). *Spielerprofil löschen* nimmt einen Spieler auch aus dem Abend.

## Teams und Startpunkte

<img src="images/de/scoreboard-teams.png" alt="Anzeigetafel eines 501-Team-Matches: Alex und Kim mit Rest 45 gegen Sam und Lea mit Rest 216, Sam am Board fett mit seinem Average" width="760">

- **Teams:** Schalte *Übungsspiel Teams* ein und stelle *Übungsspiel Spielerzahl* auf 4. Spieler 1 und 3 spielen gegen Spieler 2 und 4, in X01 und den [Cricket-Spielen](#cricket); geworfen wird in der Reihenfolge der Plätze, die Teams wechseln sich also ab. Partner teilen sich einen Stand: den Rest in X01, Marks und Punkte bei Cricket. Die Anzeigetafel zeigt zwei Team-Kacheln, *Alex & Kim* gegen *Sam & Lea*, mit dem Partner am Board in Fettschrift. Beide Partner gewinnen Leg und Match; die Ereignisse ergänzen `team` und `team_name`.
- **Statistik:** Averages, First 9 und Checkout-Quote bleiben pro Person, und die [Spielerprofile](#spielerprofile) zählen Leg und Match für beide Partner. Direkte Vergleiche zählen nur zwischen Gegnern. Ein Team-Leg setzt keine Bestleistung für die wenigsten Darts und für Marks pro Runde, weder in den Bestleistungen noch in den Profilen oder im Wochenfortschritt; sein Checkout zählt für den Partner, der ihn geworfen hat.
- **Startpunkte:** Für ein Handicap stellst du *Übungsspiel Startpunkte Spieler N* ein, etwa 301 für eine Anfängerin gegen 501. `0` spielt die Startpunkte des Spiels. Die Anzeigetafel zeigt eigene Startpunkte neben den Namen, und `leg_won` nennt sie in `start`. Ein Team spielt mit den Startpunkten seines ersten Spielers. Ein Leg zählt für die Bestleistung der wenigsten Darts der Punkte, mit denen es begann: ab 301 für `fewest_darts_301`, ab 401 für keine.
- Party- und Trainingsspiele spielt jeder für sich; mit weniger oder mehr als vier Spielern bewirkt *Übungsspiel Teams* nichts.

<img src="images/de/scoreboard-handicap.png" alt="Anzeigetafel eines 501-Matches mit eigenen Startpunkten: Alex ab 501 mit Rest 361, Sam ab 301 mit Rest 241 und am Board" width="760">

[Die Regeln für Teams und Startpunkte](games.de.md#teams).

## Korrekturen und von Hand eingegebene Darts

<img src="images/de/correct-dart.webp" alt="Animation: Die Anzeigetafel zeigt T20, S20 und T20 für 140; ein Tipp auf den zweiten Dart öffnet das Tastenfeld, ein Tipp auf T und auf 20 korrigiert ihn, und die Aufnahme zeigt 180" width="760">

- **Dart korrigieren:** Erkennt das Board einen Dart falsch, legt [`homedarts.correct_dart`](#dart-korrigieren-homedartscorrect_dart) oder ein Tipp auf den Dart auf der [Anzeigetafel](cards.de.md#darts-korrigieren-und-eingeben) ihn ins richtige Feld. Übungsspiel und Trainingssession zählen den korrigierten Dart sofort: Restpunkte, Überwerfen oder Sieg, die Marks und die Statistik folgen. Das Board behält seine eigene Erkennung; die Korrektur gilt, bis die Darts gezogen sind oder das Board den Dart selbst korrigiert. `dart_corrected` meldet sie mit `previous` und `manual`. Ein Dart, der in ein anderes Feld korrigiert wird, hat keine Position, weil das Board auch die Stelle falsch gesehen hat, außer die Korrektur sagt, wo er steckt: die Ansicht *Scheibe* im Tastenfeld der Anzeigetafel oder `x` und `y` der Aktion.
- **Dart löschen:** [`homedarts.remove_dart`](#dart-löschen-homedartsremove_dart) oder das Tastenfeld des Darts nimmt einen aus der Aufnahme, der nicht zählt. Im Board gehört er niemandem, bis er gezogen wird, und nur ihn zu ziehen beendet die Aufnahme nicht. Eine Entnahme beendet sie erst, wenn der Spieler alles geworfen hat: Bis dahin sagt `deleted` des Sensors *Übungsspiel Restpunkte*, wie viele Darts noch fehlen, und *Nächster Spieler* beendet sie. [`homedarts.bring_back_dart`](#gelöschten-dart-zurückholen-homedartsbring_back_dart) macht das rückgängig, bis die Aufnahme endet.
- **Dart eingeben:** Ist *Übungsspiel manuelle Eingabe* an, fügen [`homedarts.throw_dart`](#dart-eingeben-homedartsthrow_dart) oder das Tastenfeld der Anzeigetafel einen Dart hinzu, den das Board übersehen hat, oder die Darts eines Spielers ohne Kameras, als hätte das Board ihn erkannt, markiert mit `manual`. Die Erkennung muss nicht laufen: Ist sie gestoppt, bilden die eingegebenen Darts die Aufnahme allein. Eine [Dartscheibe ohne Autodarts](without-autodarts.de.md) hat keinen Schalter dafür, weil alle ihre Darts eingegeben werden.
- **Weitergeben:** [`homedarts.next_player`](#weitergeben-homedartsnext_player) beendet die Aufnahme, ohne die Darts zu ziehen. Die Darts im Board gehören zu keiner Aufnahme, bis sie gezogen sind, und neue Darts zählen für den nächsten Spieler. Ohne Darts setzt der Spieler am Board in X01, den Cricket- und den Partyspielen aus; ein Aussetzen, das die letzte Runde eines Partyspiels beendet, verbucht Leg und Match wie eine Aufnahme mit Darts.
- **Aufnahme zurücknehmen:** Wurden die Darts gezogen, bevor jemand die falsche Erkennung bemerkt hat, nimmt [`homedarts.undo_visit`](#aufnahme-zurücknehmen-homedartsundo_visit) die letzte Aufnahme zurück: Das Spiel kehrt zum Stand davor zurück, auch nach einem gewonnenen Leg, und die Darts der Aufnahme verlassen die Trainingssummen und werden wieder die aktuelle Aufnahme, um sie zu korrigieren und die Aufnahme mit *Nächster Spieler* zu beenden. Die Bestleistungen, der Fortschritt der Spieler, der Wochenbericht und der Trainingskalender kehren mit zurück, damit die Aufnahme einmal zählt, wenn sie erneut endet. Aufnahmen des [Bots](#bot) danach werden mit zurückgenommen. Das nächste Zurücknehmen holt die Aufnahme davor, bis zu den letzten zehn. `visit_undone` meldet jede.

[Die Regeln für Korrekturen und von Hand eingegebene Darts](how-it-works.de.md#korrekturen-und-von-hand-eingegebene-darts).

## Bot

<img src="images/de/bot-match.webp" alt="Animation: ein 301-Match auf der Anzeigetafel. Alex wirft und zieht die Darts, die drei Darts des Bots landen nacheinander, und Alex ist wieder am Board" width="760">

- **Gegen den Computer spielen** in X01, den Cricket- und den Partyspielen: Wähl in *Übungsspiel Bot*, wer der Bot ist, einer, der sich [dir anpasst](games.de.md#gegen-den-bot-spielen), oder ein Spieler von *Zum allerersten Mal* bis *Profi*, stell *Übungsspiel Bot-Stärke* auf den 3-Dart-Average, den er spielen soll, von 5 bis 120, starte ein Spiel mit `bot` oder `bot_level` oder setz ihn in der [Spielauswahl](cards.de.md#spielauswahl) der Anzeigetafel dazu. `0` spielt ohne ihn.
- **Was er gerade macht:** Das Attribut `bot` von *Übungsspiel Restpunkte* und *Übungsspiel Ziel* hat den Platz des Bots als `player`, seinen Vornamen `name`, die Stärke `level`, die er gerade spielt, den Spieler `figure`, der er ist, etwa `pub`, und ob er sich anpasst (`adapts`); dann seine Laune `mood` und als `trend` `up` oder `down`, wenn er gerade zugelegt oder nachgelassen hat. `closer` sagt, dass er einen Schritt näher an der Scheibe steht, weil niemand weiterkommt, und `pause`, nach wie vielen Sekunden er einen Dart wirft. Bei einem Partyspiel ist `aim` das Feld, auf das sein nächster Dart geht, solange er am Board ist, etwa `T20`, und bei Killer und Gotcha `after` der Platz des Spielers, auf dessen Leben oder Punkte er es abgesehen hat, sonst keiner.
- **Sein Platz:** Der Bot sitzt nach den Spielern; mit *Übungsspiel Spielerzahl* auf 1 spielt also einer gegen den Bot, und mit dem Bot spielen bis zu drei Spieler, bei einem Partyspiel bis zu sieben. Spieler gehen vor: Besetzen sie jeden Platz, setzt der Bot das Spiel aus und bleibt für das nächste eingestellt. Trainingsspiele und Turniere laufen ohne ihn.
- **Bei einem Partyspiel spielt er nur mit, wenn ihn jemand dazuholt:** in der Spielauswahl, mit `bot`, `bot_level` oder `bot_name` von [`homedarts.start_game`](#übungsspiel-starten-homedartsstart_game) oder mit *Übungsspiel Bot* oder *Übungsspiel Bot-Stärke* vor dem ersten Dart. Ein Bot, der noch von X01 eingestellt ist, kommt zu keinem Partyspiel von selbst dazu; eine Automation, die nichts vom Bot sagt, startet eines also wie immer.
- **Sein Zug:** Der Bot wirft *Übungsspiel Bot-Pause* Sekunden, nachdem die Darts des Spielers vor ihm gezogen sind, Dart für Dart, und beendet seine Aufnahme nach derselben Pause. Seine Darts erscheinen auf den Karten wie erkannte, mit ihren Positionen, und lösen die üblichen Ereignisse mit `bot: true` aus. Wirft ein Spieler, während der Bot noch am Board ist, wirft der Bot den Rest seiner Aufnahme sofort, und die neuen Darts zählen für den Spieler.
- **Wohin er zielt:** wie ein Spieler auf die Triple 20 zum Punkten, entlang des Checkout-Wegs und auf den [Stellwurf](#stellwürfe), wo es keinen Weg gibt; bei Cricket schließt er die Zahlen und punktet, solange er zurückliegt, und bei einem Partyspiel spielt er für die Runde, wie es jemand seiner Stärke täte. Seine Darts streuen um den Zielpunkt, sodass sein Average seiner Stärke entspricht. [Wie der Bot spielt](how-it-works.de.md#bot).
- **Sein Name** ist ein Vorname wie Nora, in jedem Match ein anderer: Die Karten schreiben *Nora (Bot)*, und die Anzeigetafel sagt Nora; der Caller des [Blueprints](automations.de.md#practice-caller) sagt „Bot“, bis du den Namen einschaltest. Er ist kein Spielername, und nichts zählt ihn als Person: kein Profil, keine Statistik, keine Bestenliste und kein Abend. Die Namen kommen aus einer festen Liste in der Sprache von Home Assistant.
- **Seine Darts zählen für niemanden:** nicht für die Trainingssession, die Statistik, die Bestleistungen, die Spielerprofile, die Erfolge, den Wochenbericht oder die Korrekturquote, und sie starten keine Trainingssession. Das Ergebnis eines Matches gegen den Bot zählt in den Profilen der Spieler.

## Stellwürfe

<img src="images/de/scoreboard-bot.png" alt="Anzeigetafel eines 301-Matches gegen den Bot: Alex spielt mit 169 Startpunkten und hat noch 169, und statt eines Checkouts zeigt die Karte T20 T20 S17 Rest 32; die Kachel des Bots heißt Nora (Bot) Stärke 80" width="760">

Können die übrigen Darts einer Aufnahme nicht checken, bei 169, über 170 oder bei 100 mit einem Dart, nennt *Übungsspiel Restpunkte* in `setup` einen Stellwurf: seine Darts in `route`, etwa `T20 T20 S17`, und den Rest, den sie für die nächste Aufnahme stellen, in `leave`, etwa `32`. Die [Anzeigetafel](cards.de.md#anzeigetafel) und die [Live-Karte](cards.de.md#live-karte) zeigen ihn, wo sonst der Checkout steht, und umranden seinen ersten Dart; `turn_changed` enthält ihn, und der Caller der Anzeigetafel sagt *Stell dir die 32*. Über 170 mit drei Darts lohnt nur ein Double; darunter auch ein Finish mit zwei Darts. Mit *Übungsspiel persönliche Checkout-Wege* kommen die stärksten Doubles des Spielers zuerst. [Wie der Stellwurf gewählt wird](how-it-works.de.md#stellwürfe).

## Cricket

Wähle `cricket` in *Übungsspiel*, allein oder als Match mit bis zu vier Spielern, Legs und Sätzen wie bei X01.

<img src="images/de/cricket.webp" alt="Animation: Cricket zwischen Alex und Sam. Alex schließt die 20, punktet 60 und trifft eine 19; nach der Entnahme schließt Sam die 19, punktet 57 und trifft ein Double 18" width="620">

- **Marks:** Nur 20 bis 15 und das Bull zählen. Ein Single ist ein Mark, ein Double zwei, ein Triple drei; das Single-Bull ist ein Mark, das Bullseye zwei. Drei Marks schließen eine Zahl.
- **Punkte:** Treffer auf einer geschlossenen Zahl bringen ihren Wert (25 beim Bull), solange ein anderer Spieler sie noch offen hat.
- **Sieg:** Schließe alle Zahlen und hab mindestens so viele Punkte wie alle anderen. Allein gewinnt das Schließen aller Zahlen das Leg.
- **Ziel:** *Übungsspiel Ziel* zeigt die nächste offene Zahl von 20 abwärts bis zum Bull, etwa `T19` oder `BULL`, und die Karte umrandet sie auf der Scheibe.
- **Marks pro Runde (MPR):** gezählte Marks pro drei Darts, die übliche Cricket-Statistik. Marks auf einer Zahl, die niemand mehr braucht, zählen nicht.

Fünf Varianten zählen dieselben Treffer:

| Spiel | Regeln |
| --- | --- |
| **Cut-Throat Cricket** (`cut_throat`) | Marks auf einer geschlossenen Zahl geben ihren Wert jedem anderen Spieler, der sie noch offen hat. Wer alle Zahlen mit den wenigsten Punkten schließt, gewinnt. |
| **Tactics** (`tactics`) | Cricket auf 20 bis 10 und das Bull, zwölf Zahlen insgesamt. |
| **Wild Mouse** (`wild_mouse`) | Cricket plus Doubles, Triples und 3 in a Bed, jedes wie eine Zahl zu schließen. [Regeln](games.de.md#wild-mouse) |
| **Random Cricket** (`random_cricket`) | Cricket auf sechs Zahlen von 1 bis 20, für jedes Leg neu gezogen, und dem Bull. [Regeln](games.de.md#random-cricket) |
| **Hidden Cricket** (`hidden_cricket`) | Random Cricket, dessen Zahlen verdeckt bleiben, bis ein Dart sie markiert. [Regeln](games.de.md#hidden-cricket) |

Im Einzelnen:

- **Wild Mouse** (`wild_mouse`): Ein Dart markiert seine Zahl, solange sie offen ist, sonst Doubles oder Triples; drei Darts in einem Feld schließen 3 in a Bed sofort.

<img src="images/de/scoreboard-tactics.png" alt="Anzeigetafel bei Tactics zwischen Alex und Sam: die Kreidetafel von 20 bis 10 und dem Bull, Alex mit 94 Punkten, Sam am Board mit T15 als nächstem Ziel" width="760">

<img src="images/de/scoreboard-wild-mouse.png" alt="Anzeigetafel bei Wild Mouse zwischen Alex und Sam: die Kreidetafel mit 20 bis 15, dem Bull, Doubles, Triples und 3 in a Bed; Alex am Board, mit grünen Rahmen auf 18 und 3 in a Bed, wo ein Dart punktet, solange Sam sie noch braucht, und T17 als nächstem Ziel" width="760">

Die Karte zeigt eine Kreidetafel mit den Marks aller Spieler (`/`, `X`, `Ⓧ`), den Punkten und der MPR, mit den Zahlen des Spiels. *Übungsspiel Restpunkte* bleibt bei den Cricket-Spielen *unbekannt*; seine Attribute tragen das Spiel: `game` ist `cricket`, `cut_throat`, `tactics`, `wild_mouse`, `random_cricket` oder `hidden_cricket`, dazu `points`, `mpr`, `target`, `numbers` (20 bis 15 und 25, bei Tactics 20 bis 10 und 25, bei Random und Hidden Cricket die sechs Zahlen, die das Leg gezogen hat, und 25, mit `null` für eine noch verdeckte Zahl von Hidden Cricket) und `scores` mit `marks`, `points`, `legs`, `sets` und `mpr` jedes Spielers; `counted` sagt, wofür jeder Dart der Aufnahme gezählt hat, seine Zahl oder `null` für nichts, und `visit_marks`, wie viele Marks der Aufnahme eine Zahl geschlossen oder gepunktet haben. Wild Mouse ergänzt `targets`, die Ziele nach den Zahlen (`doubles`, `triples` und mit Three in a Bed `bed`), deren Marks in `marks` auf die der Zahlen folgen; `target_row`, die Zeile des Ziels; `doubles` und `triples` in `counted`; und `bed`, ob die Aufnahme ein Bed war, das gezählt hat. Cricket-Legs zählen nicht für die X01-Statistik; die MPR der [Spielerprofile](#spielerprofile) und `best_cricket_mpr` kommen nur aus Cricket.

## Spielerprofile

Jeder Spieler eines Übungsspiels mit Namen bekommt ein Profil mit Gesamtwerten. Ein Name ist derselbe Spieler, gleich ob groß oder klein geschrieben; Spieler ohne Namen zählen für niemanden. Jedes Leg von X01, den Cricket-Spielen und den Partyspielen zählt; X01-Legs ergänzen Averages und Checkout-Quote, Cricket-Legs die Marks pro Runde. Im [Team-Match](#teams-und-startpunkte) gewinnen beide Partner Leg und Match.

| Entität | Typ | Beschreibung |
| --- | --- | --- |
| Spielerprofile | Sensor, Spieler | Die Zahl der Profile. |
| Letztes Match | Sensor, Zeitstempel | Wann das letzte Match mehrerer Spieler endete. |

Im Einzelnen:

- **Spielerprofile:** Attribut `players` mit, für jeden Spieler: `name`, `legs_played`, `legs_won`, `matches_played`, `matches_won`, `average`, `first_9_average`, `checkout_rate`, `mpr`, `highest_visit`, `highest_checkout`, `best_mpr`, `dart` (der [Dart](tricks.de.md#dein-eigener-dart) des Spielers), `fewest_darts` (Startwert → wenigste Darts für ein gewonnenes Leg), `last_played`, `person` (die [verknüpfte Person](#spieler-mit-einer-person-verknüpfen-homedartslink_player) oder keine), `rating` (die [Wertung](statistics.de.md#wertung), keine vor dem ersten Match, das sie bewegt), `rated_matches` und `recent_average` (der 3-Dart-Average der letzten 30 X01-Legs, nach dem ein [fairer Start](games.de.md#fairer-start) geht), dazu der [Fortschritt](#fortschritt-der-spieler) des Spielers: `darts_thrown`, `maximums`, `streak`, `best_streak`, `hits`, `spread`, `best_aim`, `expected_ppd`, `trend`, `practise_next` und `skills` (die Fähigkeiten, die `up`, `down` oder `steady` sind, siehe [*Als Nächstes üben*](#als-nächstes-üben)). `highest_visit` ist die höchste X01-Aufnahme des Spielers; `highest_checkout` und `fewest_darts` kommen nur aus Legs mit Double-Out. Der Recorder speichert die Liste nicht.
- **Fotos:** Attribut `photos` desselben Sensors hat für jeden Spieler des Hauses mit [einem Foto](scoreboard.de.md#ein-foto-eines-spielers) ein Token, nach dem Namen. Die Karten holen das Foto damit unter `/api/homedarts/photo/<Token>`, mit der Anmeldung ihres Benutzers; ohne sie öffnet das Token nichts. Ein anderes Foto hat ein anderes Token. Der Recorder speichert sie nicht.
- **Letztes Match:** Attribute: `game` und `winner` dieses Matches, `matches` mit den letzten 50 Matches (`ended`, `game`, `legs_to_win`, `sets_to_win`, `winner`, `draw` bei einem unentschiedenen Turniermatch, im Team-Match `winners` mit beiden Gewinnern, `name`, `legs` und `sets` am Ende, `match_legs` sowie `average`, `mpr` oder `points` und im Team-Match `team` jedes Spielers, und `details`, wenn der Verlauf die Zahlen der Match-Zusammenfassung behält, die die Spielerkarte mit dem WebSocket-Befehl `homedarts/match_summary` liest) und `head_to_head` mit den Siegen jedes Paars benannter Gegner. Der Recorder speichert keine der Listen.

Die [Spielerkarte](cards.de.md#spielerkarte) zeigt alles davon, und ihr Menü benennt Profile für Administratoren um, führt sie zusammen und löscht sie. Einen Tippfehler im Namen oder einen Spieler unter zwei Namen behebst du mit [`homedarts.rename_player`](#spieler-umbenennen-oder-zusammenführen-homedartsrename_player), das alles behält; [`homedarts.delete_player`](#spielerprofil-löschen-homedartsdelete_player) entfernt ein Profil.

**Spieler und Personen:** Verknüpfe einen Spieler mit [`homedarts.link_player`](#spieler-mit-einer-person-verknüpfen-homedartslink_player) mit einer Person von Home Assistant. Anzeigetafel, Spielerkarte und [Spielauswahl](cards.de.md#spielauswahl) zeigen dann das Bild der Person, und die Spielauswahl nennt die Spieler, die zu Hause sind, zuerst. Die Verknüpfung wird mit dem Profil gespeichert und übersteht Neustarts.

### Fortschritt der Spieler

Neben den Gesamtwerten trägt der Eintrag jedes benannten Spielers in *Spielerprofile* seinen Fortschritt. Er zählt, was der Spieler in Übungs- und Trainingsspielen wirft; Trainingsspiele zählen für *Übungsspiel Spieler 1*. [Wie der Fortschritt zählt](how-it-works.de.md#fortschritt-der-spieler).

| Attribut | Inhalt |
| --- | --- |
| `darts_thrown` | Geworfene Darts in Übungs- und Trainingsspielen |
| `maximums` | X01-Aufnahmen mit 180 Punkten |
| `streak`, `best_streak` | Tage in Folge mit Darts in einem Übungs- oder Trainingsspiel, aktuell und am längsten; `streak` bleibt, bis ein ganzer Tag ohne Darts vergeht |
| `hits` | Treffer pro Feld, wie `hits` von *Training Darts*, für das Trefferbild des Spielers |
| `spread` | Die [Streuung](how-it-works.de.md#streuung) auf bis zu sechs Zielfeldern, die mit den meisten Darts zuerst: `target`, `darts`, `offset_x`, `offset_y`, `r50`, `r80` und `change` |
| `best_aim`, `expected_ppd` | Wo der Spieler die meisten Punkte pro Dart macht: das Feld, etwa `T19`, und seine Punkte pro Dart auf ein Zehntel. [Die Zielkarte](how-it-works.de.md#zielkarte) |
| `trend` | Die letzten 12 Wochen, die älteste zuerst: `weeks` mit dem Montag jeder Woche und eine Liste pro Summe mit einem Wert für jede Woche |

Im Einzelnen:

- **`spread`:** `offset_x` und `offset_y` sind Millimeter von der Mitte des Felds, nach rechts und oben; `r50` und `r80` sind die Radien mit 50 und 80 % der Darts; `change` ist der Radius der neueren Hälfte der Darts minus der älteren, negativ, wenn er enger ist.
- **`best_aim`, `expected_ppd`:** Berechnet aus der eigenen Streuung des Spielers, ab 30 Darts auf ein Triple; mit weniger Darts sind beide leer.
- **`trend`:** Die Summen: `darts`, `x01_darts`, `x01_points`, `first9_points`, `first9_darts`, `at_double`, `checkouts`, `double_attempts`, `double_hits`, `cricket_darts`, `cricket_marks`, `legs`, `legs_won`, `maximums` sowie `highest_checkout`, `best_501` (wenigste Darts eines 501-Legs) und `best_mpr` der Woche, die ohne ein solches Leg leer sind.

Aus den Summen lässt sich jeder Durchschnitt über beliebige Wochen berechnen, etwa der 3-Dart-Average der letzten vier Wochen als dreimal die Summe von `x01_points` geteilt durch die Summe von `x01_darts`.

## Erfolge

Spieler mit Namen schalten Erfolge frei, die meisten in Stufen: Bronze, Silber, Gold und bei der Serie Platin. Sie kommen aus dem, was der Spieler in Übungs- und Trainingsspielen wirft; ein Spieler ohne Namen schaltet nichts frei. Jede neue Stufe löst [`achievement_unlocked`](#board-ereignisse) aus, und die [Spielerkarte](cards.de.md#spielerkarte) zeigt die Abzeichen.

<img src="images/de/players-badges.png" alt="Abzeichen von Alex auf der Spielerkarte: erreichte Stufen in Bronze, Silber und Gold mit dem nächsten Ziel und einem Fortschrittsbalken" width="620">

| Erfolg | `achievement` | Stufen | Gemessen an |
| --- | --- | --- | --- |
| 180 | `maximum` | 1, 10, 100 | X01-Aufnahmen mit 180 Punkten |
| 100+-Aufnahmen | `ton_plus` | 10, 100, 1000 | X01-Aufnahmen mit 100 oder mehr Punkten; Überwerfen zählt nichts |
| 140+-Aufnahmen | `ton_forty` | 10, 100, 500 | X01-Aufnahmen mit 140 oder mehr Punkten |
| High Finish | `high_finish` | 100, 150, 170 | Der höchste Checkout eines gewonnenen X01-Legs mit Double-Out oder ein Finish des Checkout-Trainings in einer Aufnahme |
| Kurzes Leg | `short_leg` | 18, 15, 12 Darts | Die wenigsten Darts eines gewonnenen 501-Legs mit Double-Out |
| Neun-Darter | `nine_darter` | 9 Darts | Dasselbe mit neun Darts |
| Gewonnene Legs | `legs_won` | 1, 50, 500 | Gewonnene Legs in X01, Cricket und den Partyspielen |
| Gewonnene Matches | `matches_won` | 1, 25, 250 | Gewonnene Matches mehrerer Spieler |
| Hattrick | `hat_trick` | 1 | Drei Darts im Single-Bull oder Bullseye in einer Aufnahme eines beliebigen Spiels |
| Alle Doubles | `all_doubles` | 21 | Jedes Double von D1 bis D20 und das Bullseye mindestens einmal getroffen |
| Neun Marks | `cricket_nine` | 1 | Eine Aufnahme aus drei Triples auf den Zahlen von Cricket oder seinen Varianten: 15 bis 20, bei Tactics 10 bis 20 |
| Shanghai | `shanghai` | 1 | Shanghai mit Single, Double und Triple der Zahl der Runde gewonnen |
| Around the Clock | `around_the_clock` | 40, 30, 21 Darts | Die wenigsten Darts eines beendeten Around the Clock; 21 ist perfekt |
| Bob's 27 | `bobs_27` | 100, 250, 500 Punkte | Das beste abgeschlossene Bob's 27 |
| Serie | `streak` | 3, 7, 10, 30 Tage | Die längste Folge von Tagen mit Darts in Übungs- oder Trainingsspielen |
| Geworfene Darts | `darts_thrown` | 1.000, 10.000, 100.000 | Geworfene Darts in Übungs- und Trainingsspielen |
| Trainingspläne | `plans_finished` | 1, 10, 100 | Bis zum Ende gespielte [Trainingspläne](games.de.md#trainingspläne) |

- **Leise.** Ein Erfolg löst nur das Ereignis aus. Nichts spricht, spielt oder blinkt, außer eine Automation tut es.
- **Schon erreicht.** Die Erfolge gibt es seit Version 1.6. Beim ersten Start mit ihr oder einer späteren werden alle Erfolge, die die Spielerprofile schon belegen, leise freigeschaltet, mit dem Datum dieses Tages: gewonnene Legs und Matches, der höchste Checkout, die wenigsten Darts eines 501-Legs, getroffene Doubles und die Darts der X01- und Cricket-Legs. Was die Profile nie gezählt haben, etwa 180er, beginnt bei null.
- **Mehrere Stufen auf einmal**, etwa ein erstes 501-Leg mit 12 Darts, lösen ein Ereignis mit der höchsten Stufe aus.
- **Trainingsspiele** zählen für *Übungsspiel Spieler 1*.

| Entität | Typ | Beschreibung |
| --- | --- | --- |
| Erfolge | Sensor, Abzeichen (`badges`) | Die von allen Spielern zusammen freigeschalteten Stufen. |
| Erfolge freischalten | Schalter, *Konfiguration* | Erfolge freischalten und `achievement_unlocked` auslösen. Standardmäßig an. Solange er aus ist, wird nichts freigeschaltet und nichts gemeldet, der Fortschritt zählt aber weiter; wieder an, wird das inzwischen Erreichte leise freigeschaltet. |

Im Einzelnen:

- **Erfolge:** Attribute: `latest` mit `name`, `achievement`, `tier` und `date` der letzten Freischaltung; `catalogue` mit `id`, `tiers` und `lower` (wahr, wenn weniger besser ist) jedes Erfolgs; `players` mit `name`, `unlocked` (Stufen), `badges` (Erfolg → `tier` und die `dates` seiner Stufen) und `progress` (Erfolg → der Wert, an dem er gemessen wird) jedes Spielers. Der Recorder speichert Katalog und Spieler nicht.

## Als Nächstes üben

Was als Nächstes üben sollte, wer zuletzt allein trainiert hat, und ob jede Fähigkeit besser wird, wie es die [Trainingskarte](statistics.de.md#wirst-du-besser) zeigt.

| Entität | Typ | Beschreibung |
| --- | --- | --- |
| Als Nächstes üben | Sensor | `scoring`, `numbers`, `doubles` oder `checkouts`: die Fähigkeit, die den Spieler am meisten bremst; vor dem ersten Training *unbekannt*. |

Im Einzelnen:

- **Als Nächstes üben:** Attribute: `player` (leer ohne Namen), `level`, der 3-Dart-Average von jemandem, der wie der Spieler wirft, `level_before`, `level_now` und `trend` (`up`, `down` oder `steady`) der beiden Hälften der Trainingstage, `reason` (`weakest`, `unknown` für eine Fähigkeit ohne genug Darts oder `even`), `skills` mit `skill`, `tries`, `missing`, `value`, `level`, `before` und `trend` jeder Fähigkeit und `plan`, die Schritte, die [`homedarts.start_plan`](#trainingspläne-homedartsstart_plan) mit `plan: weak_spot` spielt. Der Recorder speichert `skills` und `plan` nicht.

## Doppelanalyse

Home Assistant zählt jeden Dart, der auf ein Double geworfen wurde, und ob er traf: im X01, wenn ein Double den Rest checken könnte (2 bis 40 bei geraden Zahlen oder 50 fürs Bullseye), im Checkout-Training, beim 121-Checkout und bei Catch 40 genauso, im Doppeltraining auf das aktuelle Double, bei Bob's 27 auf das Double der Runde und im Double-Teil der JDC Challenge auf das Double jedes Darts. Die Zahlen gibt es für alle zusammen und in den [Spielerprofilen](#spielerprofile) für jeden benannten Spieler.

| Entität | Typ | Beschreibung |
| --- | --- | --- |
| Lieblingsdouble | Sensor | Das Double mit der besten Quote unter denen mit mindestens 10 Darts, etwa `D16`; vorher *unbekannt*. |
| Übungsspiel persönliche Checkout-Wege | Schalter, *Konfiguration* | Checkout-Wege bevorzugen die stärksten Doubles des Spielers am Board. Standardmäßig aus. |

Im Einzelnen:

- **Lieblingsdouble:** Attribute: `attempts`, `hits`, `rate` (Prozent), `doubles` mit `double`, `attempts`, `hits` und `rate` jedes geworfenen Doubles und `landed` damit, wie oft jedes Double von irgendeinem Dart getroffen wurde, etwa `{"D16": 12}`. Der Recorder speichert beides nicht.
- **Übungsspiel persönliche Checkout-Wege:** Die Doubles kommen aus dem Profil des Spielers, sonst aus den Darts aller. Ein Weg mit gleich vielen Darts zu einem Double mit besserer Quote gewinnt, ohne Double als Stellwurf; es zählen nur Doubles mit mindestens 10 Darts.

Die [Doubles-Karte](cards.de.md#doubles-karte) zeichnet die Quote jedes Doubles auf die Scheibe.

## Partyspiele

<img src="images/de/killer.webp" alt="Animation: Killer für Alex, Sam und Kim auf der Anzeigetafel. Alle werfen für eine Zahl, Alex wird Killer und nimmt Sam die Leben, Kim wird ebenfalls Killer, und Alex nimmt das letzte Leben zum Sieg" width="760">

Sechs Kneipenklassiker und drei Spiele von play.autodarts.io für einen bis acht Spieler, gewählt in *Übungsspiel*. Sie folgen den Darts wie X01, verbuchen eine Aufnahme beim Ziehen der Darts und gewinnen Legs und Sätze wie jedes Match. Live-Karte und [Anzeigetafel](cards.de.md#anzeigetafel) zeigen Runde, Ziel, Punkte oder Leben aller Spieler und umranden die Felder, auf die es ankommt; bei Golf und Baseball führt die Anzeigetafel eine Scorekarte aller Löcher und Innings.

| Spiel | Regeln |
| --- | --- |
| **Shanghai** (`shanghai`) | Sieben Runden auf die Zahlen 1 bis 7. Jeder Dart in einem Feld der Zahl der Runde zählt seinen Wert, ein Fehlwurf daneben nicht. |
| **Halve-It** (`halve_it`) | Neun Runden, jede auf ein eigenes Ziel, ab 40 Punkten; eine Aufnahme ohne Treffer halbiert die Punkte. Die meisten Punkte gewinnen. |
| **Killer** (`killer`) | Zwei bis acht Spieler, jeder mit einer Zahl und 3 Leben: Ein Treffer auf das Double einer fremden Zahl nimmt ein Leben. Wer als Letzter eines hat, gewinnt. |
| **Golf** (`golf`) | Neun oder 18 Löcher (*Übungsspiel Golf-Löcher*), Loch *n* auf die Zahl *n*. |
| **Baseball** (`baseball`) | Neun Innings, Inning *n* auf die Zahl *n*. Jeder Dart in einem Feld der Zahl bringt Runs: ein Single 1, ein Double 2, ein Triple 3. Die meisten Runs gewinnen. |
| **Count-Up** (`count_up`) | Jeder Dart bringt seinen Wert, über 1 bis 20 Runden (*Übungsspiel Count-Up-Runden*, standardmäßig 8). Die meisten Punkte gewinnen. |
| **Bermuda** (`bermuda`) | Dreizehn Runden, jede auf ein eigenes Ziel; eine Aufnahme ohne Treffer halbiert die Punkte (*Übungsspiel Bermuda halbieren ohne Treffer*). Die meisten Punkte gewinnen. |
| **Round the World** (`round_the_world`) | 1 bis 20 in der *Übungsspiel Round-the-World-Reihenfolge*, dann das Bull; jedes Feld erledigt ein Ziel und bringt seine Punkte. Wer zuerst das Bull erledigt, gewinnt. |
| **Gotcha** (`gotcha`) | Von 0 hochzählen bis zur *Übungsspiel Gotcha-Zielpunktzahl* und beenden, wie es *Übungsspiel Out-Modus* verlangt; darüber hinaus ist die Aufnahme überworfen. |

Im Einzelnen:

- **Shanghai** (`shanghai`): Single, Double und Triple dieser Zahl in einer Aufnahme (ein *Shanghai*) gewinnen das Leg sofort; sonst gewinnen die meisten Punkte nach sieben Runden.
- **Halve-It** (`halve_it`): Die Runden zielen auf 15, 16, ein beliebiges Double (das Bullseye eingeschlossen), 17, 18, ein beliebiges Triple, 19, 20 und das Bull (`25`: das Single-Bull bringt 25, das Bullseye 50); Treffer zählen ihre Punkte. Eine Aufnahme ohne Treffer auf das Ziel halbiert die Punkte, abgerundet.
- **Killer** (`killer`): Jeder wirft zuerst einen Dart für eine eigene Zahl (ein beliebiges Feld einer Zahl, die noch niemand hat; nach einem Fehlwurf, dem Bull oder einer vergebenen Zahl noch einmal). Danach zählen nur Doubles: Wer das Double der eigenen Zahl trifft, ist für den Rest des Legs Killer. Killer nehmen mit jedem Treffer auf das Double eines anderen ein Leben und verlieren selbst eines, wenn sie ihr eigenes treffen. Alle haben 3 Leben; wer keines mehr hat, ist raus, und der Rest seiner Aufnahme bewirkt nichts. Wer als Letzter noch eines hat, gewinnt.
- **Golf** (`golf`): Der letzte Dart einer Aufnahme zählt, zieh deine Darts also nach einem guten Wurf: Ein Double ist 1 Schlag, ein Triple 2, ein inneres Single 3, ein äußeres Single 4, alles andere 5. Die wenigsten Schläge gewinnen.
- **Bermuda** (`bermuda`): Die Ziele sind 12, 13, 14, ein Double, 15, 16, 17, ein Triple, 18, 19, 20, das Bull (`25`) und das Bullseye (`50`). Alle beginnen mit 0 Punkten, und Treffer bringen ihre Punkte.
- **Gotcha** (`gotcha`): Wer genau die Punktzahl eines anderen erreicht, schickt ihn auf 0 zurück.

<img src="images/de/golf.webp" alt="Animation: Golf für Alex und Sam auf der Anzeigetafel. Nach jeder Aufnahme füllt sich die Scorekarte: Alex spielt 2, 3 und 1, Sam 4, 5 und 5, und das vierte Loch läuft" width="760">

Bei Shanghai und Halve-It entscheidet bei Punktgleichheit die Zahl der Treffer; ist auch die gleich, wird das Leg neu gespielt, was `leg_tied` meldet. Bei Golf, Baseball und Count-Up spielen die Gleichauf-Liegenden an der Spitze Zusatzrunden, bis einer von ihnen nach einer Runde vorn liegt. Killer, Round the World und Gotcha haben gegen den Bot eine [letzte Runde](games.de.md#die-letzte-runde), sonst mit *Übungsspiel letzte Runde*: `rounds` sagt, wie viele es sind, ohne sie fehlt es, und nach einem Gleichstand an ihrem Ende gewinnt die höchste Aufnahme einer Zusatzrunde, die `playoff_points` in `scores` für jeden Spieler nennt. Shanghai und Killer gewinnt ein einzelner Dart; spätere Darts der Aufnahme zählen nicht. [Alle Regeln](games.de.md#partyspiele). *Übungsspiel Restpunkte* bleibt *unbekannt*; seine Attribute tragen `game`, `round`, `rounds`, `target` (`D` und `T` stehen für ein beliebiges Double und Triple), `phase` (bei Killer `choose` oder `play`), `playoff` (die Spieler der Zusatzrunden nach einem Gleichstand, sonst keins), `halve_on_miss` (ob eine Aufnahme ohne Treffer die Punkte halbiert, wie bei Halve-It und bei Bermuda, wenn du es nicht ausgeschaltet hast), `goal` (die Zielpunkte von Gotcha, sonst keine), `same_digits` und `joker` (`true`, solange Gotcha mit [dieser Regel](games.de.md#gotcha) gespielt wird), `points` und `scores` mit `points`, `legs`, `sets`, bei Killer `number`, `lives` und `killer`, dazu `gone` für jemanden, der während des Matches nach Hause ging, und bei Golf und Baseball der `scorecard` mit dem Ergebnis jeder Runde, bei Round the World dem `progress` der geschafften Ziele und bei Gotcha den noch fehlenden Punkten `left` jedes Spielers, dazu beim Spieler am Board `joker`, die Zahl seines Joker-Felds, bis ein Dart sie trifft. Solange Darts im Board stecken, ist `scored`, was die Aufnahme bisher gebracht hat, und `bust`, ob eine Gotcha-Aufnahme zu weit ging. *Übungsspiel Ziel* zeigt das Ziel, bei Killer das eigene Double, bis du Killer bist. Partyspiele zählen nicht für die X01-Statistik.

## Trainingsspiele

Neun klassische Übungen, gewählt in *Übungsspiel*. Jede folgt den Darts der aktuellen Aufnahme und verbucht die Aufnahme, wenn du die Darts ziehst. Darts, die beim Start schon im Board stecken, zählen nicht. Ein beendetes Spiel bleibt in der Karte stehen, bis der nächste Dart es neu startet, außer es zählen [nur Spiele in HomeDarts](#was-zählt); *Übungsspiel neues Leg* startet es sofort neu. Jedes Spiel behält seine letzten 10 Ergebnisse.

<img src="images/de/training-game.webp" alt="Animation: Around the Clock. Jeder Treffer bringt das Ziel von 1 bis 6 weiter und umrandet alle Felder der nächsten Zahl" width="620">

| Spiel | Ziel |
| --- | --- |
| **Around the Clock** (`around_the_clock`) | Triff der Reihe nach 1, 2, … 20 und dann das Bull, mit jedem Feld der Zahl. Das Bull-Ziel heißt `25`: Single-Bull und Bullseye zählen beide. Weniger Darts sind besser. |
| **Doppeltraining** (`doubles`) | Dasselbe nur mit den Doubles: D1 bis D20, dann das Bullseye (`BULL`). |
| **Checkout-Training** (`checkout`) | Ein zufälliger Rest von 2 bis 170, der mit drei Darts checkbar ist, auf einem Double in höchstens drei Aufnahmen ausgecheckt. |
| **Bob's 27** (`bobs_27`) | Start mit 27 Punkten, je eine Aufnahme auf jedes Double von D1 bis D20 und dann aufs Bullseye. |
| **121-Checkout** (`checkout_121`) | Checke 121 mit höchstens neun Darts. |
| **Catch 40** (`catch_40`) | Checke 61 bis 100 der Reihe nach, mit je zwei Aufnahmen; ein Checkout mit weniger Darts bringt mehr Punkte. Höchstens 120 Punkte. |
| **JDC Challenge** (`jdc_challenge`) | Das 57-Dart-Programm der Junior Darts Corporation: Shanghai-Aufnahmen auf 10 bis 15, ein Dart auf jedes Double und das Bullseye, Shanghai-Aufnahmen auf 15 bis 20. |
| **Singles-Training** (`singles`) | Eine Aufnahme auf jede Zahl von 1 bis 20 und das Bull; ein Single bringt 1 Punkt, ein Double 2, ein Triple 3. Höchstens 186 Punkte. |
| **99 auf Triple 20** (`treble_20`) | 33 Aufnahmen auf die Triple 20; jeder Dart zählt, was sein Feld wert ist, wie in einem Leg. |

Im Einzelnen:

- **Checkout-Training** (`checkout`): Überwerfen macht wie bei X01 nur seine Aufnahme ungültig; der Weg steht nur, solange der Versuch läuft. Die Checkout-Quote zählt erfolgreiche Versuche, und der höchste ausgecheckte Rest ist die Bestleistung.
- **Bob's 27** (`bobs_27`): Jeder Treffer bringt den Wert des Doubles; eine Aufnahme ohne Treffer zieht ihn ab. Das Spiel ist verloren, sobald die Punkte null oder weniger erreichen, und geschafft nach dem Bullseye.
- **121-Checkout** (`checkout_121`): Ein Checkout hebt das Ziel auf den nächsten Rest bis 170, ein Fehlversuch senkt es um eins, nie unter 121; Überwerfen macht nur seine Aufnahme ungültig. Der höchste gecheckte Rest ist die Bestleistung.
- **Catch 40** (`catch_40`): 3 Punkte für einen Checkout mit zwei Darts (bei 99 mit drei), 2 mit drei Darts, 1 mit vier bis sechs Darts. Überwerfen macht nur seine Aufnahme ungültig.
- **JDC Challenge** (`jdc_challenge`): Höchstens 3.380 Punkte.

<img src="images/de/checkout-121.webp" alt="Animation: der 121-Checkout auf der Live-Karte. T20, S1 und S20 lassen 40, D20 in der zweiten Aufnahme ist der Game shot, und das Ziel steigt auf 122" width="620">

[Alle Regeln der Trainingsspiele](games.de.md#trainingsspiele).

Trainingsspiele sind für einen Spieler; *Übungsspiel Spielerzahl* gilt für X01, die Cricket-Spiele und die Partyspiele und bleibt nach einem Trainingsspiel oder einem [Trainingsplan](games.de.md#trainingspläne) für das nächste Match.

## Turniere

Ein Turnier für drei bis 32 Spieler mit Namen an einem Board oder [auf mehreren Boards zugleich](games.de.md#ein-turnier-auf-mehreren-boards): **jeder gegen jeden** mit bis zu acht, bei dem alle einmal gegeneinander spielen und eine Tabelle die Spieler ordnet, das **K.-o.-System**, bei dem die Sieger über einen Turnierbaum bis ins Finale weiterkommen, das **Doppel-K.-o.-System**, bei dem ein Spieler nach dem zweiten verlorenen Match ausscheidet, oder **Gruppen und K.-o.-System**, bei dem die Besten jeder Gruppe ins K.-o.-System kommen. Jedes Match ist ein [Übungsmatch](#übungsspiel) zwischen zwei Spielern mit den Legs, Sätzen und Regeln des Turniers: X01, bei dem jeder Spieler als Handicap von eigenen Startpunkten beginnen kann, oder eines der [Cricket-Spiele](#cricket). Die Ergebnisse fließen wie bei jedem Match in die [Spielerprofile](#spielerprofile), den Match-Verlauf und die direkten Vergleiche. [Regeln und Entscheidung bei Gleichstand](games.de.md#turniere).

<img src="images/de/tournament-bracket.webp" alt="Animation: der Turnierbaum mit fünf Spielern auf der Anzeigetafel. Lea schlägt Max im Viertelfinale und rückt ins Halbfinale; Alex schlägt Lea und zieht ins Finale ein, Lea ins Spiel um Platz 3; Kim schlägt Sam, Lea wird Dritte und Alex gewinnt das Finale" width="760">

- **Start:** Tippe in der [Spielauswahl](cards.de.md#turniere) der Anzeigetafel auf *Turnier* und wähle Spieler, Format und Spiel; oder stelle die *Turnier*-Entitäten unten ein und drücke *Turnier starten*; oder rufe die Aktion [`homedarts.start_tournament`](#turnier-starten-homedartsstart_tournament) auf:

    ```yaml
    action: homedarts.start_tournament
    data:
      players: [Dennis, Lea, Max, Kim]
      format: knockout
      game: "501"
      legs: 2
      third_place: true
    ```

- **Matches:** Das Turnier richtet das Übungsspiel für jedes Match ein: das Spiel, die beiden Spieler mit ihren Startpunkten, Legs und Sätze, Double-Out, Double-In und das Ausbullen. Seine Matches spielen Straight oder Double In und Out, das Bull 25/50 und keine Rundengrenze. Der zuerst genannte Spieler hat den Anwurf, wenn kein Ausbullen entscheidet; der Spielplan verteilt den Anwurf möglichst gleichmäßig.
- **Zwischen den Matches:** Das Ergebnis zählt, wenn die Darts der entscheidenden Aufnahme gezogen sind. Zuerst steht die [Zusammenfassung](cards.de.md#match-zusammenfassung) des Matches für die *Turnier Dauer der Zusammenfassung*, standardmäßig 8 Sekunden; dann beginnt die *Turnierpause*, standardmäßig 10 Sekunden, in der die Anzeigetafel Tabelle oder Turnierbaum mit dem nächsten Match zeigt. Das nächste Match beginnt also 18 Sekunden nach dem Ende des letzten, aber nie, solange Darts im Board stecken: Dann beginnt es, sobald sie gezogen sind. Mit einer Pause von 0 wartet es auf *Nächstes Turniermatch*. Darts, die in der Pause geworfen werden, zählen für kein Match; die Trainingssession zählt sie wie immer.
- **Ein falsches Ergebnis:** Hat das Board den letzten Dart im falschen Feld gesehen, nimmt [Zurücknehmen](#aufnahme-zurücknehmen-homedartsundo_visit) die Aufnahme, die das Match entschieden hat, bis zum ersten Dart des nächsten Matches zurück: Das Ergebnis verlässt Tabelle oder Turnierbaum, und das Match geht weiter.
- **Spieler rausnehmen:** [`homedarts.withdraw_player`](#spieler-herausnehmen-homedartswithdraw_player) nimmt ihn aus dem Turnier, und die anderen [spielen weiter](games.de.md#ein-spieler-geht).
- **Andere Spiele:** Ein Spiel, das während eines Turniers gewählt wird, läuft wie gewohnt und zählt nicht fürs Turnier. Nach der Pause wartet das nächste Match, bis dieses Spiel entschieden oder beendet ist; *Nächstes Turniermatch* startet es sofort und richtet während eines Turniermatches dieses Match wieder ein. *Turnier beenden* beendet das Turnier; das laufende Match geht als Übungsmatch weiter.
- **Neustarts:** Turnier, Ergebnisse und Pause überstehen einen Neustart von Home Assistant. Ist die Pause inzwischen abgelaufen, beginnt das nächste Match sofort.

| Entität | Typ | Beschreibung |
| --- | --- | --- |
| Turnier | Sensor (Aufzählung) | Die Runde, die gespielt wird, während einer Pause die nächste, etwa `round_1`, `semi_final` oder `final`; sonst `no_tournament` oder `finished`. Die Attribute stehen unten. |
| Turnierformat | Auswahl, *Konfiguration* | `round_robin` (jeder gegen jeden, Standard), `knockout` (K.-o.-System), `double_knockout` (Doppel-K.-o.-System) oder `groups_knockout` (Gruppen und K.-o.-System). Gruppen und K.-o.-System nehmen ihre Gruppen aus *Turniergruppen* und *Turnier Weiter je Gruppe*. |
| Turnierspiel | Auswahl, *Konfiguration* | `101` bis `1001`, `cricket`, `cut_throat`, `tactics`, `wild_mouse`, `random_cricket` oder `hidden_cricket`; standardmäßig `501`. |
| Turnierspieler | Text, *Konfiguration* | Bis zu 32 Namen, durch Kommas getrennt, etwa `Dennis, Lea, Max`. |
| Turniergruppen | Zahl, *Konfiguration* | Gruppen und K.-o.-System: 2–8 Gruppen mit je drei bis acht Spielern; `0`, der Standard, bildet Gruppen von etwa vier Spielern, etwa drei Gruppen für 12 Spieler. |
| Turnier Weiter je Gruppe | Zahl, *Konfiguration* | Gruppen und K.-o.-System: 1–4 Spieler jeder Gruppe kommen ins K.-o.-System, weniger, als die kleinste Gruppe hat; standardmäßig 2. |
| Turnier Best of Legs | Zahl, *Konfiguration* | Jedes Match als [Best of](games.de.md#best-of-und-unentschieden) 2–21 Legs, nur in Legs; `0`, der Standard, spielt die Legs und Sätze zum Sieg des Übungsspiels. |
| Turnier Punkte für einen Sieg | Zahl, *Konfiguration* | 1–10 Punkte eines gewonnenen Matches in den Tabellen des Jeder gegen jeden und der Gruppen; standardmäßig 2. |
| Turnier Punkte für ein Unentschieden | Zahl, *Konfiguration* | 0–10 Punkte eines unentschiedenen Matches, von den Punkten einer Niederlage bis zu denen eines Siegs; standardmäßig 1. |
| Turnier Punkte für eine Niederlage | Zahl, *Konfiguration* | 0–10 Punkte eines verlorenen Matches, weniger als die eines Siegs; standardmäßig 0. Punkte, die diese Ordnung brechen, lehnt der Start ab. |
| Turnierpause | Zahl, Sekunden, *Konfiguration* | 0–600 Sekunden zwischen zwei Matches nach der Zusammenfassung, standardmäßig 10; 0 wartet auf *Nächstes Turniermatch*. Eine Änderung gilt sofort. |
| Turnier Dauer der Zusammenfassung | Zahl, Sekunden, *Konfiguration* | 0–60 Sekunden, die die Zusammenfassung eines Matches zu sehen ist, bevor die Pause beginnt, standardmäßig 8. Eine Änderung gilt sofort. |
| Turnier Spiel um Platz 3 | Schalter, *Konfiguration* | Im K.-o.-System mit mindestens vier Spielern, auch nach den Gruppen, spielen die Verlierer der Halbfinals um Platz 3. Standardmäßig aus. |
| Turnier zufällige Auslosung | Schalter, *Konfiguration* | Lost die Reihenfolge der Spieler zufällig aus, statt die Reihenfolge der Namen zu nehmen. Standardmäßig aus. |
| Turnier starten | Taste | Startet ein Turnier mit diesen Einstellungen und den Legs zum Satzgewinn, Sätzen zum Sieg und Regeln des [Übungsspiels](#übungsspiel). |
| Nächstes Turniermatch | Taste | Startet das nächste Match, ohne das Ende der Pause abzuwarten. |
| Turnier beenden | Taste | Beendet das Turnier. |

Im Einzelnen:

- **Turnier:** Die Runden sind `round_1` bis `round_7` (auch der Gruppen), `round_of_32`, `round_of_16`, `quarter_final`, `semi_final`, `third_place`, `final`; im Doppel-K.-o.-System `winners_round_1` bis `winners_round_4`, `winners_final`, `losers_round_1` bis `losers_round_7`, `losers_final`, `grand_final` und `grand_final_reset` (das Entscheidungsfinale).
- **Turnierspieler:** Eine Liste, die länger ist als die 255 Zeichen eines Zustands, zeigt die Namen, die hineinpassen, und `…`; das Attribut `players` nennt alle, und eine Liste, die mit dem `…` geschrieben wird, behält die Namen, für die es steht, an seiner Stelle.
- **Turniergruppen:** Eine einzige Gruppe gibt es nicht: 1 springt von unten auf 2 und von oben zurück auf 0.
- **Turnier Best of Legs:** Ein Best of 1 gibt es nicht: 1 springt von unten auf 2 und von oben zurück auf 0. Im Jeder gegen jeden und in den Gruppen kann eine gerade Zahl unentschieden enden.

*Turnier* hat die Attribute `status` (`playing`, `waiting` oder `finished`), `format`, `game`, `legs_to_win`, `sets_to_win`, `best_of`, `draws` (ob ein Match des Jeder gegen jeden oder der Gruppen unentschieden enden kann), `win_points`, `draw_points` und `loss_points`, `double_out`, `double_in`, `bull_off`, `bull_off_distance`, `third_place`, `seed`, `players` (in der Reihenfolge der Auslosung), `withdrawn` (die Spieler, die gegangen sind), `active_players` (die, die noch ein Match vor sich haben können), `start_scores` (der Spieler in derselben Reihenfolge; 0 spielt die des Spiels), `round` und `rounds`, `matches_played` und `matches_total`, `current` (das Match am Board), `next` (das Match danach), `next_ready` (ob das Board sein nächstes Match jetzt beginnen kann; false, solange es auf ein Match wartet, das ein anderes Board noch spielt, siehe [mehrere Boards](games.de.md#ein-turnier-auf-mehreren-boards)), `last_result`, `pause`, `summary`, `next_at` (wann das nächste Match beginnt: Ende des letzten Matches, Zusammenfassung und Pause), `ends_at` (wann das Turnier voraussichtlich endet, siehe [die Vorhersage](games.de.md#ein-turnier-auf-mehreren-boards)), `winner`, `started`, `ended` und `fixtures` (alle Matches in der Reihenfolge des Spielplans). Ein Turnier auf mehreren Boards ergänzt `board`, die Nummer des Boards des Sensors ab 1, und `boards`, jedes Board mit seiner Nummer `board`, `name`, `match` (die Nummer seines Matches, keine zwischen den Matches), `players` und `next_at`; `status`, `current`, `next`, `next_at` und `last_result` sind die des Boards des Sensors. Jeder gegen jeden ergänzt `standings`, die anderen Formate `bracket`: seine Runden mit ihren Matches, Freilose eingeschlossen, und das Spiel um Platz 3; im Doppel-K.-o.-System stehen darin die großen Finals, das Entscheidungsfinale, sobald es gespielt wird, und seine Verliererrunde steht in `losers_bracket`. Gruppen und K.-o.-System ergänzen `groups`, die Tabelle jeder Gruppe als `group` (`A` bis `H`) mit ihren `standings`, und `advance`, wie viele aus jeder weiterkommen; die Gruppenmatches haben ihre `group`, und die Plätze des K.-o.-Systems bleiben leer, bis die Gruppen entschieden sind.

`round` ist die Runde des nächsten Matches in seinem eigenen Teil des Turniers: jeder gegen jeden, die Gruppen, das K.-o.-System oder die Gewinner- oder die Verliererrunde des Doppel-K.-o.-Systems, die die `stage` des Matches nennt. Das K.-o.-System nach den Gruppen zählt seine Runden wieder ab 1, und im Doppel-K.-o.-System sind die großen Finals eine Runde nach dem Finale der Gewinner. `rounds` sind die meisten Runden eines Teils: im Doppel-K.-o.-System mit 32 Spielern die acht der Verliererrunde. Für den Fortschritt des ganzen Turniers nimm `matches_played` von `matches_total`.

- Ein **Match** hat `match` (seine Nummer im Spielplan; keine bei einem Freilos), `round`, `stage`, `players`, `winner`, `draw` (`true` bei einem unentschiedenen Match, das keinen `winner` hat), `bye`, `walkover` (`true`, nur bei einem Match, das kampflos an seinen Sieger ging, weil der andere Spieler gegangen ist), `legs` (des ganzen Matches) und `sets` beider Spieler, `ended`, auf mehreren Boards das `board`, das es spielt oder gespielt hat (seine Nummer ab 1), und, sobald gespielt, den `average` (X01) oder `mpr` (Cricket) beider Spieler.
- Eine Zeile der **Tabelle** (`standings`) hat `position`, `name`, `played`, `won`, `drawn`, `lost`, `legs_for`, `legs_against`, `leg_difference`, `points` und `average` oder `mpr`.

Der Recorder speichert weder `fixtures`, `standings`, `bracket`, `active_players`, `current`, `next`, `next_ready`, `last_result`, `boards` noch `ends_at`. Die [Anzeigetafel](cards.de.md#turniere) zeigt während eines Matches die Runde und zwischen den Matches die Tabelle oder den Turnierbaum.

## Steuerung

| Entität | Typ | Beschreibung |
| --- | --- | --- |
| Erkennung | Schalter | Startet oder stoppt die Dart-Erkennung. |
| Erkennung starten, Erkennung stoppen | Tasten | Dieselben Aktionen als Tasten, für Skripte und Dashboards. |
| Erkennung zurücksetzen | Taste | Verwirft die im Board erkannten Darts. |
| Erkennung neu starten | Taste, *Konfiguration* | Stoppt die Erkennung, wartet den Stopp ab und startet sie wieder, für ein Board, das hängen bleibt. Der Board Manager läuft dabei weiter. |
| Hängende Entnahme lösen | Schalter, *Konfiguration* | Setzt das Board zurück, wenn es eine Entnahme bei leerem Board nicht beendet, siehe [unten](#eine-entnahme-die-das-board-nie-beendet), und startet die Erkennung eines Boards neu, das [ständig eine Hand sieht](#eine-hand-die-das-board-ständig-sieht). Standardmäßig an. |
| Automatische Kalibrierung starten | Taste, *Konfiguration* | Kalibriert alle Kameras. |
| Kamera *N* kalibrieren | Taste, *Konfiguration* | Kalibriert eine Kamera. |
| Board Manager neu starten | Taste, *Konfiguration* | Startet den Board-Manager-Dienst neu. |
| Kamerastreams starten, Kamerastreams stoppen | Tasten, *Konfiguration*, *Deaktiviert* | Steuert die Kamerastreams des Board Managers. Mit Board Manager 2.1 nicht verfügbar, weil er diese Befehle nicht mehr hat. |
| Cloud-Verbindung | Schalter, **BM 1** | Stellt die eigene Verbindung des Boards zu Autodarts her oder trennt sie; HomeDarts nutzt sie nicht. Der [Board-Status](cards.de.md#verbindungen) zeigt sie als Chip *Board-Cloud*. |
| Cloud-Verbindung herstellen, Cloud-Verbindung trennen | Tasten, **BM 1**, *Deaktiviert* | Dasselbe als Tasten. |

Jede Aktion wird **genau einmal** gesendet. Lehnt das Board sie ab oder antwortet es nicht, meldet Home Assistant einen Fehler, statt es erneut zu versuchen. So wird keine Aktion doppelt ausgeführt.

### Eine Entnahme, die das Board nie beendet

Board Manager 2.0.2 beginnt manchmal direkt nach einer Entnahme eine neue und bleibt bei leerem Board darin hängen, wie ein Spieler berichtet hat: Der Status bleibt *Darts werden entnommen*, danach geworfene Darts zählen nicht, und `takeout_finished` kommt nie, sodass auch Automationen hängen, die darauf warten. Ein Zurücksetzen löst das Board, und solange *Hängende Entnahme lösen* an ist, schickt die Integration es von selbst, als eine von nur zwei Aktionen, die sie je ungefragt am Board ausführt:

- **Wann:** Die Erkennung läuft, das Board zeigt eine Entnahme ohne Darts und meldet keine Hand davor, zehn Sekunden lang ab dem ersten Zustand, der das zeigt. Eine echte Entnahme dauert höchstens ein paar Sekunden. Jeder andere Zustand, eine Hand am Board, ein fehlgeschlagener Lesevorgang oder das Ausschalten des Schalters beendet das Warten.
- **Dann:** Das Board wartet wieder auf Darts, und mit seinem leeren Zustand folgt `takeout_finished`.
- **Ein Board, das hängen bleibt,** wird zehn Sekunden später erneut zurückgesetzt, höchstens dreimal in Folge. Nach einem Dart im Board bekommt die nächste hängende Entnahme wieder drei Versuche.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/de/stuck-takeout-dark.png">
  <img src="images/de/stuck-takeout-light.png" alt="Wie eine hängende Entnahme gelöst wird: Läuft die Entnahme ohne Darts und ohne Hand am Board, wartet Home Assistant 10 s. Ein Dart, eine Hand, ein Stopp oder ein anderer Status lassen nichts zu tun; sonst setzt es das Board mit POST /api/reset zurück, das Board meldet Throw ohne Darts, und takeout_finished folgt, das Spiel geht weiter. Ein Board, das weiter hängt, wird nach 10 s erneut zurückgesetzt, höchstens dreimal" width="420">
</picture>

Jedes Zurücksetzen steht auf Stufe Info im Protokoll, und die [Diagnosedaten](troubleshooting.de.md#diagnosedaten-herunterladen) zählen es. Schalte den Schalter aus, um das Board in Ruhe zu lassen, etwa während du dem Fehler mit Autodarts nachgehst.

### Eine Hand, die das Board ständig sieht

Auf Board Manager 2.1 kann ein Board ständig eine Hand sehen, die gar nicht da ist, und erkennt dann keine Darts. Ein echtes Board tat das, als sein Lichtring bei laufender Erkennung eingeschaltet wurde: *Hand erkannt* und *Darts vollständig entfernt* blieben über sieben Minuten an, sechs geworfene Darts änderten nichts, und eine Kalibrierung aller Kameras, die den Status auf *Bereit zum Werfen* brachte, ließ die Hand stehen. Das Stoppen und Starten der Erkennung löste es sofort, bei weiter eingeschaltetem Licht. Dass sich das Licht gegenüber dem Referenzbild des Boards geändert hat, ist bisher die beste Erklärung, aber nicht bewiesen. Board Manager 2.0 und 1.x werden darauf nicht überwacht.

- **Wann:** Die Erkennung läuft, und das Board meldet eine Minute lang eine Hand, während sein Bild stillsteht. Eine echte Entnahme dauert 1 bis 3 Sekunden. Eine Hand, die sich bewegt, hält das Bild jedes Mal über eine Sekunde unruhig, und das lässt die Minute neu beginnen; ein landender Dart tut das nicht. Mehr geben die Daten des Boards nicht her: Wer eine Hand eine Minute lang völlig still vor das Board hält, zählt ebenfalls.
- **Dann:** der Reparaturhinweis *Autodarts-Board sieht ständig eine Hand* und das Ereignis `stuck_hand`, das eine Automation nutzen kann.
- **Von selbst:** Solange *Hängende Entnahme lösen* an ist, kein Spiel läuft und kein Dart im Board steckt, stoppt und startet die Integration die Erkennung, einmal, und eine Entnahme, in der das Board hing, endet mit `takeout_finished`. Eine Hand, die innerhalb einer Minute wiederkommt, gehört dazu; eine, die länger weg war, kann einen eigenen Neustart bekommen. Ein Zurücksetzen kommt nicht zum Einsatz: Die Hand hält es zurück, und niemand hat gesehen, dass es hier hilft. Die Integration kennt nur die Spiele, die sie selbst führt, darum hält ein Match auf play.autodarts.io den Neustart nicht auf; auf einem hängenden Board zählt dieses Match ohnehin keine Darts. Schalte den Schalter aus, wenn das Board in Ruhe bleiben soll.
- **Von dir:** Bestätige den Hinweis, um die Erkennung neu zu starten, oder drücke *Erkennung neu starten*. In einem laufenden Spiel [bietet die Anzeigetafel das an](scoreboard.de.md#wenn-etwas-nicht-passt), nach 15 Sekunden.
- **Danach:** Sobald die laufende Erkennung keine Hand mehr zeigt, verschwindet der Hinweis, und `stuck_hand_cleared` folgt. Eine gestoppte Erkennung sagt nichts über die Hand, darum bleibt der Hinweis, bis sie wieder läuft.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/de/stuck-hand-dark.png">
  <img src="images/de/stuck-hand-light.png" alt="Was geschieht, wenn ein Board ständig eine Hand sieht: Auf Board Manager 2.1 gilt eine Hand als hängend, wenn ihr Bild eine Minute lang stillsteht. Geht oder bewegt sie sich, gibt es nichts zu tun. Sonst folgen der Reparaturhinweis und das Ereignis stuck_hand. Ist Hängende Entnahme lösen an und läuft weder ein Spiel noch steckt ein Dart im Board, stoppt und startet die Integration die Erkennung einmal; sonst liegt das bei dir. Zeigt die laufende Erkennung keine Hand mehr, verschwindet der Hinweis, und stuck_hand_cleared folgt" width="420">
</picture>

**Licht, das eine Routine schaltet:** Schalte das Licht, bevor die Erkennung startet, oder starte die Erkennung danach neu. Eine Kalibrierung nach dem Licht löst das auf Board Manager 2.1 nicht. [Ein Beispiel](automations.de.md#die-erkennung-nach-dem-licht-neu-starten) steht auf der Seite der Automationen. Die [Diagnosedaten](troubleshooting.de.md#diagnosedaten-herunterladen) zählen die Neustarts.

## Board-Einstellungen

| Entität | Typ | Beschreibung |
| --- | --- | --- |
| Beim Start kalibrieren | Schalter, *Konfiguration* | Kalibriert beim Start der Erkennung. |
| Automatisch nachkalibrieren | Schalter, *Konfiguration* | Der Board Manager kalibriert bei Bedarf selbst nach. Mit Board Manager 2.1 nicht verfügbar, weil er diese Option nicht mehr hat; das erzeugte Dashboard lässt ihn dort weg. |
| Verzerrungskorrektur | Schalter, *Konfiguration* | Korrigiert die Linsenverzerrung bei der Kalibrierung. |
| Kamera-Standby | Auswahl, *Konfiguration* | Versetzt die Kameras nach 5, 10, 15, 30 oder 60 Minuten ohne Nutzung in den Standby. |

Änderungen werden in die Board-Manager-Konfiguration geschrieben; gesendet wird nur die geänderte Einstellung.

## Zustand und Verbindungen

| Entität | Typ | Beschreibung |
| --- | --- | --- |
| Lokale Verbindung | Binärsensor, *Diagnose* | Home Assistant erreicht den Board Manager. Ein oder zwei verpasste Lesevorgänge, also wenige Sekunden, lassen ihn an. Der [Board-Status](cards.de.md#verbindungen) zeigt ihn als Chip. |
| Bluetooth-Verbindung | Binärsensor, *Diagnose* | Nur auf einer [Dartscheibe über Bluetooth](bluetooth.de.md): Home Assistant ist über Bluetooth mit dem Board verbunden. Ein Granboard, das vor Version 2.7 eingerichtet wurde, hat stattdessen *Granboard-Verbindung*. |
| Echtzeitverbindung | Binärsensor, *Diagnose* | Die Verbindung für Echtzeitereignisse steht. Bis darüber Ereignisse ankommen, liest die Integration alle 2 Sekunden. Der [Board-Status](cards.de.md#verbindungen) zeigt sie als Chip. |
| Cloud-Verbindung | Binärsensor, **BM 2**, *Diagnose* | Die eigene Verbindung des Boards zu Autodarts, so wie das Board sie meldet; nicht verfügbar, solange es keine meldet. HomeDarts nutzt sie nicht, und sie zeigt keine Anmeldung. |
| Kameras aktiv | Binärsensor | Die Kameras laufen. |
| Kalibrierung läuft | Binärsensor | Eine Kalibrierung läuft. |
| Kalibrierungsproblem | Binärsensor, **BM 2**, *Diagnose* | An, wenn ein Board nicht kalibriert ist: Es meldet das selbst, die Kalibrierung einer Kamera fehlt oder ist fehlgeschlagen, oder die letzte Kalibrierung endete mit einem Fehler. |
| Kalibrierungsabweichung | Sensor, px, **BM 2**, *Diagnose* | Um wie viele Pixel der Fit der ungenauesten Kamera danebenliegt, unter den Kameras mit gültiger Kalibrierung; kleiner ist besser. |
| Kamerastörung | Binärsensor, *Diagnose* | An, wenn eine Kamera bei laufender Erkennung 15 Sekunden lang keine Bilder liefert. Normales Stoppen, Kalibrieren und Standby zählen nicht. |
| Störung Kamera *N* | Binärsensor, *Diagnose* | Dasselbe für eine einzelne Kamera. |
| Erkennungsbildrate | Sensor, fps, *Diagnose*, *Deaktiviert* | Bilder pro Sekunde der Erkennung. |
| Korrekturquote der Erkennung | Sensor, %, *Diagnose* | Anteil der letzten 100 erkannten Darts, die nachträglich korrigiert wurden: vom Board, auf der Anzeigetafel oder mit `homedarts.correct_dart`. |
| Bildrate Kamera *N* | Sensor, fps, *Diagnose*, *Deaktiviert* | Bilder pro Sekunde einer Kamera. |
| CPU-Auslastung | Sensor, %, **BM 2**, *Diagnose*, *Deaktiviert* | CPU-Last des Board-PCs. |
| Speichernutzung | Sensor, **BM 2**, *Diagnose*, *Deaktiviert* | Speichernutzung laut Board Manager 2. |
| Betriebssystem | Sensor, **BM 2**, *Diagnose* | Distribution und Version des Board-PCs, etwa *Debian 13*. Attribute: `kernel`, `architecture`. |
| Prozessor | Sensor, **BM 2**, *Diagnose* | Prozessormodell des Board-PCs. Attribut: `cores`. |
| Version der Erkennungssoftware | Sensor, **BM 2**, *Diagnose* | Version der Autodarts-Erkennungssoftware. Attribut: `opencv_version`. |
| Software | Update, **BM 2** | Installierte und neueste Board-Manager-Version. Updates installierst du auf dem Board-PC. |
| Letztes Ereignis der Online-Brücke | Sensor, Zeitstempel, *Diagnose* | Wann der letzte Moment eines [Online-Matches](online-matches.de.md) ankam; vor dem ersten *unbekannt*. Nur, solange die Online-Brücke an ist. Attribute: `trigger`, `event_type`. |

Im Einzelnen:

- **Cloud-Verbindung:** Der [Board-Status](cards.de.md#verbindungen) zeigt sie als Chip *Board-Cloud*.
- **Kalibrierungsproblem:** An, wenn das Board meldet, dass es nicht kalibriert ist, auf Board Manager 2.1, dass die Kalibrierung einer Kamera fehlt oder ihr Fit fehlgeschlagen ist, oder wenn die letzte Kalibrierung mit einem Fehler endete. Nach einem solchen Fehler behält Autodarts Desktop 3 die frühere Kalibrierung und nennt sich weiter kalibriert. Deshalb bleibt der Sensor an, auch über einen Standby und einen Neustart des Boards oder von Home Assistant, bis eine Kalibrierung gelingt; bis Version 2.8.2 zählte ein solcher Fehler nicht. Eine laufende Kalibrierung zählt erst, wenn sie fertig ist. Eine [Reparatur](troubleshooting.de.md#reparaturen) schlägt vor zu kalibrieren, siehe [ein Kalibrierungsproblem](troubleshooting.de.md#das-board-meldet-ein-kalibrierungsproblem). Attribute: `blocker`, was das Board als seinen Blocker nennt, etwa `none`, in seinen eigenen Worten; `failed_cameras`, die Nummern der Kameras, deren Kalibrierung laut Board fehlt oder fehlgeschlagen ist; `last_calibration_failed`, ob die letzte Kalibrierung, die Home Assistant gesehen hat, mit einem Fehler endete, leer, bis es eine gesehen hat.
- **Kalibrierungsabweichung:** Nur Board Manager 2.1 meldet sie; auf 2.0 *unbekannt*. Ihr Verlauf zeigt, ob die Kalibrierung über die Wochen abdriftet. Attribute: `worst_camera` und `cameras` mit `camera`, `calibrated`, `error_px` und `fit_failed` jeder Kamera.
- **Korrekturquote der Erkennung:** Ab 20 % bei mindestens 50 Darts schlägt eine [Reparatur](troubleshooting.de.md#reparaturen) das Nachkalibrieren vor. Attribute: `darts`, `corrected`.

Die Entitäten einer einzelnen Kamera tragen das Attribut `camera` mit der Kameranummer. Die [Board-Status-Karte](cards.de.md#board-status) nutzt es.

## Bewegung

| Entität | Typ | Beschreibung |
| --- | --- | --- |
| Hand erkannt | Binärsensor, *Diagnose* | Eine Hand ist vor dem Board. |
| Bild stabil | Binärsensor, *Diagnose*, *Deaktiviert* | Das Kamerabild ist ruhig. |
| Darts teilweise entfernt | Binärsensor, *Diagnose* | Einige Darts sind entfernt. |
| Darts vollständig entfernt | Binärsensor, *Diagnose*, *Deaktiviert* | Alle Darts sind entfernt. |

Während die Erkennung gestoppt ist, startet, stoppt oder kalibriert, sind diese Sensoren *aus*. Mit Board Manager 2.1 kommen sie im Moment ihrer Änderung über seinen zweiten Socket; nur wenn dieser ausbleibt, aktualisieren sie sich alle 2 Sekunden, solange die Erkennung läuft. Sie ändern sich mit fast jedem Dart und jeder Entnahme, und jede Änderung wird aufgezeichnet. Die Live-Karte zeigt eine Hand am Board und eine Entnahme mit dem ersten und dritten Sensor, deshalb sind diese beiden aktiv; die anderen beiden werden deaktiviert angelegt. Bei einem mit einer früheren Version eingerichteten Board bleiben alle vier aktiv; nicht benötigte deaktivierst du in den Entitätseinstellungen.

## Kameras

| Entität | Typ | Beschreibung |
| --- | --- | --- |
| Kamera *N* | Kamera, *Deaktiviert* | Eine Board-Kamera, etwa für eine Bildkarte oder den Kameradialog. |

Im Einzelnen:

- **Kamera *N*:** Mit **BM 2** leitet die Liveansicht den Kamerastream des Boards über Home Assistant weiter; läuft der Stream nicht, und mit BM 1, zeigt sie Standbilder. Um eine Kamera zu zeigen, startet oder stoppt die Integration weder die Erkennung noch die Streams.

## Aktionen

Mit den Aktionen kann jeder angemeldete Benutzer spielen. `homedarts.delete_player`, `homedarts.rename_player`, `homedarts.link_player`, `homedarts.unlink_player`, `homedarts.export`, `homedarts.backup`, `homedarts.restore`, `homedarts.save_highlight`, `homedarts.generate_voice_pack` und `homedarts.delete_voice_pack` ändern die Daten der Spieler, geben sie heraus oder schreiben oder löschen Dateien und sind Administratoren vorbehalten: Ein Benutzer ohne Administratorrechte, etwa der eines Wandtablets, bekommt eine Fehlermeldung. Automationen führen sie aus, ebenso Skripte, die ein Administrator oder eine Automation startet.

### Übungsspiel starten: `homedarts.start_game`

Richtet ein Spiel mit einem Aufruf ein und startet es, für Automationen, Skripte, Dashboard-Tasten und Sprachsteuerung. Werte, die du weglässt, bleiben, wie sie sind.

| Feld | Werte | Beschreibung |
| --- | --- | --- |
| `game` | X01, ein Cricket-, Party- oder Trainingsspiel mit seinem Schlüssel, etwa `501`, `cricket` oder `around_the_clock`, oder der Name eines Spiels | Das Spiel; Pflichtfeld. |
| `players` | 1–4 Namen, 1–8 bei einem Partyspiel, je bis zu 20 Zeichen | Spieler in Wurfreihenfolge; die Zahl der Namen legt die Spielerzahl fest, und ohne Namen bleiben die Spieler, wie sie sind. |
| `spoken_players` | Text | Anstelle von `players`: die Spieler, wie ein Sprachassistent sie hört, etwa `Alex und Anna Lena`. |
| `legs` | 1–11 | Legs, die einen Satz gewinnen |
| `sets` | 1–7 | Sätze, die das Match gewinnen |
| `in_mode` | `straight`, `double`, `master` | Wie X01-Legs beginnen: mit jedem Dart, einem Double oder dem Bullseye, oder auch einem Triple |
| `out_mode` | `straight`, `double`, `master` | Wie X01-Legs enden: auf jedem Dart, einem Double oder dem Bullseye, oder auch einem Triple |
| `bull_mode` | `25_50`, `50_50` | Das Single-Bull zählt 25, oder 50 wie das Bullseye |
| `max_rounds` | 0–50 | Runden, nach denen die niedrigste Restpunktzahl ein X01-Leg gewinnt; `0` spielt ohne Grenze |
| `double_out` | `true`, `false` | Der Out-Modus aus der Zeit vor den Modi: `true` ist `double`, `false` `straight`. Ein Aufruf setzt `out_mode` oder `double_out`, nicht beides |
| `double_in` | `true`, `false` | Der In-Modus aus der Zeit vor den Modi: `true` ist `double`, `false` `straight`. Ein Aufruf setzt `in_mode` oder `double_in`, nicht beides |
| `bull_off` | `true`, `false` | Ausbullen entscheidet, wer ein Match mehrerer Spieler beginnt |
| `bull_off_distance` | `true`, `false` | Zwei Darts im selben Bull-Feld entscheidet der gemessene Abstand statt eines neuen Wurfs |
| `teams` | `true`, `false` | Vier Spieler spielen X01 oder ein Cricket-Spiel als zwei Teams: Spieler 1 und 3 gegen 2 und 4 |
| `three_in_a_bed` | `true`, `false` | Wild Mouse mit 3 in a Bed |
| `start_scores` | bis zu 4 Zahlen, `0` oder 2–1001 | X01-Startpunkte in Wurfreihenfolge, für ein Handicap: einer pro Spieler und einer für den Platz des Bots nach ihnen. |
| `fair_start` | `true`, `false` | X01: die Startpunkte aus den Averages ausrechnen, siehe [Fairer Start](games.de.md#fairer-start). Nicht zusammen mit `start_scores`. |
| `holes` | `9`, `18` | Löcher beim Golf |
| `rounds` | 1–20 | Runden beim Count-Up |
| `halve_on_miss` | `true`, `false` | Bermuda: ob eine Aufnahme ohne Treffer die Punkte halbiert |
| `last_round` | `true`, `false` | Killer, Round the World und Gotcha: Wer nach einer [letzten Runde](games.de.md#die-letzte-runde) vorn liegt, gewinnt, auch ohne den Bot |
| `order` | `ascending`, `descending`, `random` | Die Reihenfolge von Round the World vor dem Bull |
| `target_score` | 101–1001 | Die Punktzahl, bis zu der Gotcha zählt; `out_mode` entscheidet, wie es endet |
| `same_digits` | `true`, `false` | Gotcha: Auch ein Dart, der einen Spieler auf genau 100, 200, 300 … Punkte Rückstand bringt, schickt [den Führenden](games.de.md#gotcha) auf 0 zurück |
| `joker` | `true`, `false` | Gotcha: Wer mindestens 100 Punkte zurückliegt, bekommt für jede Aufnahme eine Zahl, die [den Führenden](games.de.md#gotcha) auf 0 zurückschickt |
| `bot` | `off`, `adaptive`, `first_time`, `beginner`, `pub`, `club`, `pro` | Gegen den [Bot](#bot) spielen, in X01, den Cricket- und den Partyspielen: gegen einen, der sich dir anpasst, oder gegen einen dieser Spieler; `off` spielt ohne ihn. Nicht zusammen mit `bot_level` |
| `bot_mood` | `kind`, `even`, `tough` | Wie der Bot spielt, der sich anpasst: Er lässt dich öfter gewinnen, spielt auf Augenhöhe oder fordert dich heraus; das bleibt für die nächsten Spiele |
| `bot_name` | ein Vorname | Wie der Bot in diesem Spiel heißt, etwa `Nora`. Ohne Namen, und wo jemand mit diesem Namen [gerade spielt](games.de.md#gegen-den-bot-spielen), bekommt er einen eigenen |
| `bot_level` | `0` oder 5–120 | Gegen den [Bot](#bot) mit diesem 3-Dart-Average spielen, den er behält; `0` spielt ohne ihn |
| `config_entry_id` | HomeDarts-Eintrag | Nur bei mehreren Boards nötig |

Im Einzelnen:

- **`game`:** Die Schlüssel sind `101`, `301`, `501`, `701`, `901`, `1001`, `cricket`, `cut_throat`, `tactics`, `wild_mouse`, `random_cricket`, `hidden_cricket`, `shanghai`, `halve_it`, `killer`, `golf`, `baseball`, `count_up`, `bermuda`, `round_the_world`, `gotcha`, `around_the_clock`, `doubles`, `checkout`, `bobs_27`, `checkout_121`, `catch_40`, `jdc_challenge`, `singles`, `treble_20`. Auch ein Name, wie ihn die Spielauswahl zeigt, in jeder Sprache der Integration, unabhängig von Groß- und Kleinschreibung, Leer- und Satzzeichen: `Around the Clock`, `Bobs 27`, `Doppeltraining`. Der Anfang eines Namens genügt, wo er nur zu einem Spiel passt, etwa `Cut Throat`.
- **`players`:** Ein Name, den ein Spielerprofil schon hat, behält dessen Schreibweise, `alex` spielt also als Alex.
- **`spoken_players`:** „und“, „and“, „y“, „et“, „en“ und Kommas verbinden die Namen nur. Ein Spieler mit Profil wird auch an einem Namen aus mehreren Wörtern erkannt, selbst wenn der Assistent ihn zusammenschreibt; jedes andere Wort ist ein eigener Name.
- **`start_scores`:** Teams spielen von den Startpunkten der Spieler 1 und 2. Gib zwei an, dann haben beide Partner sie; gib einen pro Spieler an, dann behält jeder seine eigenen für das nächste Spiel. `0` oder ein fehlender Wert spielt die Startpunkte des Spiels. Mit Double- oder Master-In und Double- oder Master-Out, außer beide sind Master, lassen sich Startpunkte von 3 nicht gewinnen und werden abgelehnt.
- **`bot`** und **`bot_level`:** Ohne beide spielt der Bot, der am Board eingestellt ist, in X01 und den Cricket-Spielen mit, und ein Partyspiel beginnt ohne ihn, außer `bot_name` ruft ihn dazu; `off` oder `0` schickt ihn nach Hause. Besetzen die Spieler jeden Platz, vier in X01 und Cricket und acht bei einem Partyspiel, setzt er das Spiel aus und bleibt für das nächste eingestellt.

```yaml
action: homedarts.start_game
data:
  game: "501"
  players: [Dennis, Lea]
  legs: 3
```

Gegen den Bot mit einem 3-Dart-Average von 60:

```yaml
action: homedarts.start_game
data:
  game: "501"
  players: [Dennis]
  bot_level: 60
```

Ein Team-Match zu viert:

```yaml
action: homedarts.start_game
data:
  game: "501"
  players: [Alex, Sam, Kim, Lea]
  teams: true
```

Ein Handicap, Mia beginnt mit 301:

```yaml
action: homedarts.start_game
data:
  game: "501"
  players: [Dennis, Mia]
  start_scores: [501, 301]
```

Die Aktion bricht mit einer klaren Meldung ab, wenn kein Board geladen ist, wenn mehrere Boards eingerichtet sind und keines gewählt ist, wenn der gewählte Eintrag unbekannt ist, zu einer anderen Integration gehört oder nicht geladen ist, wenn das Spiel unbekannt ist, wenn es mehr Spieler sind, als das Spiel nimmt, wenn ein Name zweimal unter den Spielern steht, länger als 20 Zeichen ist oder geschweifte Klammern, ein Prozentzeichen, eine Raute oder Steuerzeichen enthält, wenn Killer weniger als zwei Spieler hätte, wenn `teams` Teams ohne vier Spieler oder in einem anderen Spiel als X01 und den Cricket-Spielen verlangt, wenn vier Spieler dem Bot keinen Platz lassen, wenn Startpunkte nicht `0` oder 2–1001 sind, wenn es mehr Startpunkte als Plätze gibt oder bei Teams mehr als zwei, wenn Startpunkte von 3 auf In- und Out-Modi treffen, die sie nicht gewinnen können, oder wenn die Bot-Stärke 1–19 oder über 120 ist. Werte außerhalb der Grenzen oben werden abgelehnt, bevor sich etwas ändert.

**Antwort:** Mit `response_variable` antwortet die Aktion, statt abzubrechen, damit ein Sprachassistent sagen kann, was passiert ist. `started` ist `true` mit dem Schlüssel des Spiels in `game`, den benannten `players`, `bot` und der `message` „Game on: 501 mit Alex und Sam.“; oder `started` ist `false`, und `message` sagt, was nicht gepasst hat, in der Sprache von Home Assistant, auch wenn Home Assistant selbst den Aufruf ablehnt, etwa für einen Eintrag, den es nicht kennt. Der Blueprint [Start a game by voice](automations.de.md#start-a-game-by-voice) spricht die Nachricht aus.

```yaml
action: homedarts.start_game
data:
  game: Around the Clock
  players: [alex, sam]
response_variable: result
```

### Trainingspläne: `homedarts.start_plan`

Startet einen [Trainingsplan](games.de.md#trainingspläne): mehrere Trainingsspiele nacheinander, für Spieler 1. Er tritt an die Stelle des Spiels auf dem Board; während eines Turniers wird er abgelehnt.

```yaml
# Der Plan des Tages, oder ein Plan mit seinem Schlüssel oder dem Namen eines eigenen Plans.
action: homedarts.start_plan
data:
  plan: doubles_day
  player: Alex
```

```yaml
# Ein Plan mit seinen Schritten.
action: homedarts.start_plan
data:
  name: Dienstagabend
  steps:
    - drill: around_the_clock
      darts: 30
    - drill: bobs_27
    - drill: checkout
      rounds: 10
```

Alle Felder sind optional, und `plan` und `steps` schließen sich aus: Ohne beide startet der Plan des Tages. `player` nennt, wer trainiert. `name` benennt einen Plan, der mit seinen `steps` angegeben wird, oder ohne sie wie `plan` den Plan, der starten soll. Nimmt `config_entry_id`, wenn es mehr als ein Board gibt.

`homedarts.next_plan_step` überspringt den aktuellen Schritt, und `homedarts.stop_plan` stoppt den Plan und sein Spiel; beide nehmen `config_entry_id`. Die Ereignisse [`plan_step_finished` und `plan_finished`](#board-ereignisse) melden die Ergebnisse. Die Attribute `plan`, `plan_result` und `plan_of_the_day` des Sensors *Übungsspiel Restpunkte* zeigen den laufenden Plan, was der letzte gebracht hat, und den Plan des Tages.

### Dart korrigieren: `homedarts.correct_dart`

Legt einen Dart der aktuellen Aufnahme für Übungsspiel und Trainingssession in ein anderes Feld, als hätte das Board ihn dort erkannt. Das Board behält seine eigene Erkennung. Wo das Board das Feld falsch gelesen hat, lag es auch bei der Stelle daneben: Der korrigierte Dart verliert die Position des Boards und bleibt aus den [Dart-Positionen](how-it-works.de.md#dart-positionen) heraus, außer `x` und `y` sagen, wo er steckt. [Korrekturen](#korrekturen-und-von-hand-eingegebene-darts).

| Feld | Werte | Beschreibung |
| --- | --- | --- |
| `dart` | 1–3 | Der Dart der aktuellen Aufnahme; Pflicht |
| `segment` | `S1`–`S20`, `D1`–`D20`, `T1`–`T20`, `25` (äußeres Bull, auch `S25`, `SB` oder `OB`), `BULL` (Bullseye, auch `D25`, `DB` oder `50`), `MISS` | Das Feld, in beliebiger Groß- und Kleinschreibung; Pflicht ohne `x` und `y` |
| `x`, `y` | -3 bis 3 | Wo der Dart steckt, wie das Board Positionen meldet: 0 ist die Mitte, 1 der äußere Rand des Doppelrings, und `y` zeigt zur 20. |
| `config_entry_id` | HomeDarts-Eintrag | Nur bei mehreren Boards nötig |

Im Einzelnen:

- **`x`, `y`:** Das Feld ergibt sich aus der Position; ein zusätzlich angegebenes `segment` muss dieses Feld sein.

```yaml
action: homedarts.correct_dart
data:
  dart: 2
  segment: T20
```

Mit der Stelle, an der der Dart steckt, ergibt sich das Feld daraus:

```yaml
action: homedarts.correct_dart
data:
  dart: 2
  x: 0.02
  y: 0.61
```

Die Aktion bricht mit einer klaren Meldung ab, die bei einem unbekannten Feld die gültigen Felder nennt, wenn weder Feld noch Position angegeben sind, wenn nur `x` oder `y` angegeben ist oder ein Wert außerhalb von -3 bis 3 liegt, wenn das Feld nicht das Feld an der Position ist, und wenn die Aufnahme keinen solchen Dart hat oder der Dart dem Bot gehört.

### Dart löschen: `homedarts.remove_dart`

Nimmt einen Dart aus der aktuellen Aufnahme, der keiner war, etwa weil jemand geworfen hat, der nicht dran war, oder weil das Board ihn sich nur eingebildet hat. Er zählt für keinen Spieler, keine Statistik, keinen Rekord und nicht für den Tag, und wer am Board ist, hat stattdessen wieder einen Dart. [Was im Board passiert](#korrekturen-und-von-hand-eingegebene-darts).

| Feld | Werte | Beschreibung |
| --- | --- | --- |
| `dart` | 1–3 | Der Dart der aktuellen Aufnahme; ohne Angabe der letzte |
| `config_entry_id` | HomeDarts-Eintrag | Nur bei mehreren Boards nötig |

```yaml
action: homedarts.remove_dart
data:
  dart: 3
```

Die Aktion bricht mit einer klaren Meldung ab, wenn die Aufnahme keinen solchen Dart hat, wenn der Dart dem Bot gehört und wenn die Aufnahme als Punktzahl eingegeben wurde.

**Antwort:** Mit `response_variable` antwortet die Aktion, statt abzubrechen: `deleted` ist `true`, und `message` nennt das Feld, etwa „Gelöscht: Triple 20.“, oder `deleted` ist `false`, und `message` sagt, warum. Der Blueprint [Enter darts by voice](automations.de.md#enter-darts-by-voice) sagt die Meldung.

### Gelöschten Dart zurückholen: `homedarts.bring_back_dart`

Der zuletzt gelöschte Dart zählt wieder, an seinem alten Platz in der Aufnahme, mit dem Überwerfen, dem Sieg oder dem Leg, das er gebracht hat; noch einmal aufgerufen, der davor gelöschte. Das geht, bis die Aufnahme endet, und nicht, solange sie drei andere Darts hat. Nimmt `config_entry_id`, wenn es mehr als ein Board gibt, und antwortet mit `response_variable` mit `brought_back` und `message`.

```yaml
action: homedarts.bring_back_dart
```

### Dart eingeben: `homedarts.throw_dart`

Fügt der aktuellen Aufnahme einen Dart hinzu, als hätte das Board ihn erkannt, markiert mit `manual`: einen Dart, den das Board übersehen hat, oder die Darts eines Spielers ohne Kameras. Braucht *Übungsspiel manuelle Eingabe*.

| Feld | Werte | Beschreibung |
| --- | --- | --- |
| `segment` | `S1`–`S20`, `D1`–`D20`, `T1`–`T20`, `25`, `BULL`, `MISS` und die anderen Namen der Bulls wie bei `homedarts.correct_dart` | Das Feld; Pflicht ohne `x` und `y` |
| `x`, `y` | -3 bis 3 | Wo der Dart steckt, wie bei `homedarts.correct_dart`; das Feld ergibt sich daraus, und der Dart wird in den [Dart-Positionen](how-it-works.de.md#dart-positionen) gespeichert |
| `player` | Name | Der Spieler, für den der Dart ist, wie ein Sprachassistent ihn hört, in beliebiger Groß- und Kleinschreibung; die Aktion lehnt den Dart ab, solange ein anderer Spieler am Board ist |
| `config_entry_id` | HomeDarts-Eintrag | Nur bei mehreren Boards nötig |

```yaml
action: homedarts.throw_dart
data:
  segment: D16
```

Die Aktion bricht mit einer klaren Meldung ab, wenn das Feld unbekannt ist, wenn weder Feld noch eine vollständige Position zwischen -3 und 3 angegeben ist, wenn das Feld nicht das Feld an der Position ist, wenn die manuelle Eingabe aus ist, wenn die Aufnahme schon drei Darts hat, solange der Bot am Board ist oder wenn `player` nicht am Board ist.

**Antwort:** Mit `response_variable` antwortet die Aktion, statt abzubrechen, damit ein Sprachassistent sagen kann, was passiert ist: `entered` ist `true`, und `message` nennt das Feld, in X01 mit dem Rest, einem Überwerfen oder dem Game Shot, etwa „Triple 20, noch 441.“ oder „Doppel 20. Game shot!“; oder `entered` ist `false`, und `message` sagt, warum, in der Sprache von Home Assistant. Der Blueprint [Enter darts by voice](automations.de.md#enter-darts-by-voice) spricht die Nachricht aus.

### Aufnahmepunkte eingeben: `homedarts.enter_visit`

Gibt eine X01-Aufnahme mit ihrer Punktzahl statt mit ihren Darts ein, wie *Punkte* im Tastenfeld, und gibt weiter: Der nächste Spieler wirft. Braucht *Übungsspiel manuelle Eingabe*. Schon von Hand eingegebene Darts der Aufnahme weichen ihr; Darts im Board lehnen sie ab. Die Aufnahme hat eigene Darts, markiert mit `total`, deren Felder ausgedacht sind und unbekannt bleiben: Sie zählen für die Punkte, die Averages, die 180er, die Checkouts und die Bestleistungen, aber für kein Feld, also nicht für das Trefferbild, die Doubles, die Triples oder die Bulls. Die Punkte, die der Spieler noch hat, checken aus oder sind überworfen, wo keine Aufnahme mit diesen Darts sie checken kann, etwa 159 mit Double-Out. Mehr ist überworfen, ebenso ein Rest von 1 mit Double-Out, auch wo keine Aufnahme alle Punkte vor dem Überwerfen werfen kann, etwa 100 von 32: Die Darts nach dem Dart, der überwirft, zählen nicht.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/de/visit-score-dark.png">
  <img src="images/de/visit-score-light.png" alt="Wie die Punkte einer Aufnahme zählen: Punkte, die ihre Darts nicht ergeben können, etwa 179, werden abgelehnt, zum Prüfen der Punkte. Der Rest des Spielers checkt aus, wo die Darts ihn checken können, und ist überworfen, wo nicht, etwa 159 mit Double-Out. Mehr als der Rest ist überworfen, etwa 100 von 32, ebenso Punkte, die mit Double-Out 1 lassen; der Rest bleibt, wie er war. Alle anderen Punkte lassen den Rest. Nach dem Überwerfen oder dem Rest wirft der nächste Spieler" width="460">
</picture>

| Feld | Werte | Beschreibung |
| --- | --- | --- |
| `score` | 0–180 | Die Punkte der Aufnahme; Pflicht ohne `checkout` |
| `checkout` | `true` | Die Aufnahme checkt den Rest des Spielers, statt `score`; ein `score` dazu muss genau der Rest sein |
| `darts` | 1–3 | Die Darts der Aufnahme, weniger als 3 nur beim Checkout; Standard 3 |
| `darts_at_double` | 0–3 | Wie viele davon aufs Double gingen, für die Checkout-Quote; Standard 1 beim Checkout mit Double-Out, sonst 0. |
| `player` | Name | Der Spieler, für den die Aufnahme ist, wie bei `homedarts.throw_dart`; die Aktion lehnt die Aufnahme ab, solange ein anderer Spieler am Board ist |
| `config_entry_id` | HomeDarts-Eintrag | Nur bei mehreren Boards nötig |

Im Einzelnen:

- **`darts_at_double`:** Ohne Double-Out zählt keiner, und beim Überwerfen nur die bis zu dem Dart, der überwirft.

```yaml
action: homedarts.enter_visit
data:
  score: 40
  darts: 2
  darts_at_double: 2
```

Die Aufnahme meldet sich mit `visit_thrown` und `visit_completed`, beide mit `total` und leeren `segments`, ihre Darts aber nicht: Eine Automation, die jeden Dart ansagt, etwa der [Dart-Caller](automations.de.md#dart-caller), schweigt und sagt die Aufnahme an. Die Aktion bricht mit einer klaren Meldung ab außerhalb eines laufenden X01-Legs und beim Ausbullen, wenn keine Aufnahme mit diesen Darts die Punkte vom Rest des Spielers erreichen kann (etwa 179, das keine drei Darts ergeben, 180 von 60 ohne Double-Out, dessen erstes Triple 20 auscheckt, oder 180 vor dem Eröffnungs-Double mit Double-In), wenn `checkout` angegeben ist, aber keine Aufnahme mit diesen Darts den Rest checken kann (etwa 159 mit Double-Out), wenn mehr Darts aufs Double gingen, als die Aufnahme hatte, oder beim Checkout keiner, solange ein Dart der Aufnahme im Board steckt, wenn die manuelle Eingabe aus ist, solange der Bot am Board ist, wenn weder `score` noch `checkout` angegeben ist, wenn ein `score` mit `checkout` nicht der Rest des Spielers ist oder wenn `player` nicht am Board ist.

Ein Checkout des Rests mit zwei Darts für den Spieler am Board:

```yaml
action: homedarts.enter_visit
data:
  checkout: true
  darts: 2
```

**Antwort:** Mit `response_variable` antwortet die Aktion, statt abzubrechen: `entered` ist `true`, und `message` sagt in den Worten des Callers der Anzeigetafel, was die Aufnahme erzielt hat und was bleibt und wer als Nächstes wirft, etwa „140 für Alex, noch 361. Sam, du brauchst 501.“, ein Überwerfen, „Überworfen: Alex bleibt bei 40.“, oder das Leg oder das Match, „Game shot, und das Match, Alex!“; oder `entered` ist `false`, und `message` sagt, warum, in der Sprache von Home Assistant.

### Weitergeben: `homedarts.next_player`

Beendet die aktuelle Aufnahme, ohne die Darts zu ziehen, damit der nächste Spieler wirft; die Darts im Board zählen für niemanden, bis sie gezogen sind. Ohne Darts setzt der Spieler am Board in X01, den Cricket- und den Partyspielen aus; in einem Partyspiel zählt das Aussetzen als Aufnahme aus drei Fehlwürfen, und ein Aussetzen, das die letzte Runde beendet, verbucht Leg und Match. In Trainingsspielen, beim Ausbullen und bei Killer, solange die Zahlen gewählt werden, bricht die Aktion dann mit einer klaren Meldung ab. Ein Spiel, das auf **Weiter** wartet, weil [nur Spiele in HomeDarts zählen](#was-zählt), geht mit dem ersten Aufruf weiter, und niemand setzt aus.

```yaml
action: homedarts.next_player
```

Nimmt `config_entry_id`, wenn es mehr als ein Board gibt. **Antwort:** Mit `response_variable` sagen `passed` und eine `message`, wer jetzt wirft, in X01, was er braucht, etwa „Sam, du brauchst 501.“, und nach einem Game Shot das Leg oder das Match.

### Aufnahme zurücknehmen: `homedarts.undo_visit`

Nimmt die letzte abgeschlossene Aufnahme zurück: Das Spiel kehrt zum Stand davor zurück, und ihre Darts werden wieder die aktuelle Aufnahme, um sie zu korrigieren und die Aufnahme mit `homedarts.next_player` zu beenden. Aufnahmen des Bots danach werden mit zurückgenommen. Noch einmal aufgerufen, solange diese Darts die aktuelle Aufnahme sind, nimmt sie stattdessen die Aufnahme davor zurück, bis zu den letzten zehn. Das geht, solange kein anderer Dart im Board steckt und niemand das Spiel oder die Trainingssession seitdem geändert hat; ein Neustart vergisst sie. Ein Spiel an einem anderen Board ist keine solche Änderung, und auch keine Einstellung, mit der das Spiel einfach weitergeht, etwa das Tagesziel, die Pause des Bots, das Tastenfeld oder ein Spruch, den du nicht mehr hören willst: Sie bleibt so, wie du sie gesetzt hast. Eine Einstellung, die das Spiel neu beginnt oder seine Regeln ändert, ist eine. Die Aufnahme, die ein Match eines [Turniers](#turniere) entschieden hat, lässt sich bis zum ersten Dart des nächsten Matches am Board zurücknehmen, und ihr Ergebnis mit ihr. Sonst bricht die Aktion mit einer klaren Meldung ab; `undo` von *Übungsspiel Restpunkte* sagt, ob es geht.

```yaml
action: homedarts.undo_visit
```

Nimmt `config_entry_id`, wenn es mehr als ein Board gibt. **Antwort:** Mit `response_variable` sagen `undone` und eine `message`, wessen Aufnahme mit wie vielen Punkten zurückgenommen ist, etwa „Zurückgenommen: 140 von Alex.“

### Neuen Abend beginnen: `homedarts.new_evening`

Vergisst, [was der Abend bisher gebracht hat](#der-abend-bisher): Legs, Matches, wer führt und die Überraschungen. Die nächste Aufnahme beginnt einen neuen Abend: Darts, die noch im Board sind, gehören zu keinem. Das laufende Spiel und alle Statistiken bleiben, nur die Aufnahme davor lässt sich nicht mehr rückgängig machen. Nach dem letzten Match eines langen Abends sagt [der Moderator](scoreboard.de.md#mehr-als-zahlen-sprüche) „Gute Nacht“. Bei mehr als einem Board sagt `config_entry_id`, welches gemeint ist.

```yaml
action: homedarts.new_evening
```

### Spielerprofil löschen: `homedarts.delete_player`

Vergisst Statistik, Bestleistungen, direkte Vergleiche, Fortschritt und Abzeichen eines Spielers seine Verknüpfung mit einer Person und was ihm [der Abend](#der-abend-bisher) gebracht hat. Der Name verschwindet auch aus den [Bestleistungen](#bestleistungen-serie-und-tagesziel) des Boards, deren Werte bleiben, und aus den Spielernamen des Übungsspiels, damit das nächste Leg das Profil nicht wieder anlegt. Der Match-Verlauf behält den Namen, aber der Caller [erinnert sich](scoreboard.de.md#was-er-sich-merkt) an nichts mehr von diesem Spieler. Bei mehreren Boards löschst du das Profil an jedem davon; nur der [Geburtstag](scoreboard.de.md#ein-geburtstag) verschwindet gleich an allen, außer an einem, das nicht geladen ist, und das [Foto](scoreboard.de.md#ein-foto-eines-spielers), von dem es im Haus nur eines gibt. Nur für Administratoren.

| Feld | Werte | Beschreibung |
| --- | --- | --- |
| `name` | Text | Der Spielername, in beliebiger Groß- und Kleinschreibung; Pflichtfeld |
| `config_entry_id` | HomeDarts-Eintrag | Nur bei mehreren Boards nötig |

Die Aktion bricht mit einer klaren Meldung ab, wenn es kein Profil mit diesem Namen gibt, und solange der Spieler im laufenden Turnier mitspielt: Beende zuerst das Turnier. Der Spieler verschwindet auch aus den Spielern des nächsten Turniers.

### Trainingsdaten exportieren: `homedarts.export`

Schreibt deine Trainingssessions, Übungsmatches oder Spielerprofile in eine Datei und gibt zurück, wo sie liegt, für Tabellenkalkulationen, Sicherungen oder eigene Auswertungen. Nur für Administratoren; Automationen können sie ebenfalls nutzen.

| Feld | Werte | Beschreibung |
| --- | --- | --- |
| `format` | `csv` (Standard), `csv_semicolon`, `json` | CSV für Tabellenkalkulationen, `csv_semicolon` für Excel auf Deutsch, Französisch, Spanisch und Niederländisch, oder JSON, eine Datei mit einer Liste pro Tabelle |
| `what` | `sessions`, `matches`, `profiles`, `all` (Standard) | Die Sessions und Matches der letzten 365 Tage (die des [Trainingskalenders](#trainingskalender)), die [Spielerprofile](#spielerprofile) oder alles |
| `folder` | Ordner | Ein Ordner, in den Home Assistant schreiben lässt: `www`, ein Medienordner oder ein Ordner aus [`allowlist_external_dirs`](https://www.home-assistant.io/integrations/homeassistant/#allowlist_external_dirs), relativ zum Konfigurationsordner oder als absoluter Pfad. |
| `config_entry_id` | HomeDarts-Eintrag | Nur bei mehreren Boards nötig |

Im Einzelnen:

- **`format`:** CSV ist in UTF-8 mit Byte-Order-Mark und mit `what: all` eine ZIP-Datei mit `sessions.csv`, `matches.csv` und `profiles.csv`. `csv_semicolon` hat Semikolons zwischen den Spalten, Dezimalkommas und Ortszeiten ohne Zeitzone, wie Excel auf Deutsch, Französisch, Spanisch und Niederländisch sie als Spalten, Zahlen und Daten liest.
- **`folder`:** Ohne Angabe `homedarts/exports` im Medienordner, unter Home Assistant OS `/media/homedarts/exports`. Versteckte Ordner wie `.storage`, Steuerzeichen und Ordner, zu denen `..` oder ein symbolischer Link woandershin führt, werden abgelehnt.

```yaml
action: homedarts.export
data:
  format: json
  what: matches
response_variable: export
```

Die Antwort enthält `path` (die Datei), `url` (ihre `/local/`-Adresse, wenn der Ordner in `www` liegt, sonst `null`), `download` (eine Adresse unter `/api/`, von der Administratoren die Datei bis zum nächsten Neustart von Home Assistant herunterladen), `format`, `what` und `rows` mit den Zeilen jeder Tabelle. Jeder Export ist eine neue Datei mit einem Namen wie `homedarts-all-20260927-201500-<zufällig>.zip`. Home Assistant liefert `www` unter `/local/` nur aus, wenn der Ordner beim Start schon existierte: Nach dem ersten Export in einen neuen Ordner `www` funktioniert `url` nach dem nächsten Neustart, `download` sofort. Pro Stunde werden höchstens 20 Exporte geschrieben.

| Tabelle | Spalten |
| --- | --- |
| Sessions | `started`, `ended`, `duration_minutes`, `average`, `darts`, `points`, `visits`, `highest_visit`, `scores_100`, `scores_140`, `scores_180`, `triples`, `doubles`, `bulls`, `misses` |
| Matches | `started`, `ended`, `game`, `legs_to_win`, `sets_to_win`, `winner`, `winner_name` und die Werte jedes Spielers |
| Profile | Die Werte von *Spielerprofile*; in CSV ist jeder einfache Wert eine Spalte, und die wenigsten Darts pro Startwert heißen `fewest_darts_101` bis `fewest_darts_1001` |

Im Einzelnen:

- **Matches:** `started` (der erste Dart, falls bekannt), `ended`, `game`, `legs_to_win`, `sets_to_win`, `winner` (Spielernummer), `winner_name` und für jeden Spieler `name`, `legs` (im entscheidenden Satz gewonnen), `sets`, `match_legs` (im ganzen Match gewonnen; leer bei Matches vor Version 1.6) und `average`, `mpr` oder `points`; in CSV als `player_1_name` bis `player_8_points`.

> **Datenschutz:** Exporte enthalten Spielernamen. Der Medienordner, in dem sie standardmäßig landen, braucht eine Anmeldung. Dateien in `www` liefert Home Assistant unter `/local/` **ohne Anmeldung** an jeden aus, der Home Assistant erreicht und den Dateinamen kennt; der zufällige Teil des Namens macht ihn unerratbar. Exportiere nur bewusst nach `www` und lösche Exporte dort, die du nicht mehr brauchst.

Die Aktion bricht mit einer klaren Meldung ab, wenn der Ordner nicht erlaubt ist, wenn in der letzten Stunde schon 20 Exporte geschrieben wurden oder wenn die Datei nicht geschrieben werden kann.

### Board sichern: `homedarts.backup`

Schreibt alles, was das Board speichert, in eine Backup-Datei und gibt zurück, wo sie liegt: das Training mit seinen Sessions, die Spiele, die Spielerprofile mit Fortschritt, Abzeichen und Dart-Positionen, die Bestleistungen, das Turnier, den Wochenbericht und den Kalender. Ein Board schreibt selbst eines, bevor es gelöscht wird, siehe [Backups](statistics.de.md#backups). Für Administratoren; Automationen können sie ebenfalls nutzen.

| Feld | Werte | Beschreibung |
| --- | --- | --- |
| `config_entry_id` | HomeDarts-Eintrag | Nur bei mehr als einem Board nötig. Auch ein Board, das nicht startet, etwa weil sich sein Speicher nicht lesen lässt, kann gesichert werden |

```yaml
action: homedarts.backup
response_variable: backup
```

Die Antwort enthält `path` (die Datei in `homedarts/backups/<Board-ID>` im Medienordner, `/media/homedarts/backups/…` unter Home Assistant OS), `download` (eine Adresse unter `/api/`, unter der Administratoren die Datei bis zum Neustart von Home Assistant herunterladen, wie bei Exporten), `id` und `created`. Ein Backup ist eine JSON-Datei, benannt nach dem Board und der Uhrzeit, etwa `kitchen-board-20261024-201500.json`. Die neuesten fünf jedes Boards bleiben, ältere werden gelöscht. Backups enthalten Spielernamen und die [Fotos](scoreboard.de.md#ein-foto-eines-spielers) der Spieler des Boards und landen deshalb im Medienordner, der eine Anmeldung braucht.

### Backup wiederherstellen: `homedarts.restore`

Holt ein Backup in ein Board zurück, das dafür neu lädt. Für Administratoren; Automationen können sie ebenfalls nutzen.

| Feld | Werte | Beschreibung |
| --- | --- | --- |
| `file` | Pfad | Das Backup, relativ zum Konfigurationsordner oder als absoluter Pfad, in einem Ordner, aus dem Home Assistant lesen darf: `www`, ein Medienordner oder ein Ordner aus `allowlist_external_dirs`; Pflichtfeld |
| `mode` | `replace` (Standard), `merge` | `replace`: Das Board hat danach, was das Backup enthält, und nichts von vorher. `merge`: Die Spieler aus dem Backup eines anderen Boards kommen dazu, siehe unten |
| `config_entry_id` | HomeDarts-Eintrag | Das Board, das das Backup bekommt; nur bei mehr als einem Board nötig. |

Im Einzelnen:

- **`file`:** Versteckte Ordner wie `.storage`, Steuerzeichen und Pfade, die `..` oder ein symbolischer Link woandershin führen, werden abgelehnt.
- **`config_entry_id`:** Auch ein Board, das nicht startet, etwa weil sein Speicher aus einer neueren Version stammt, kann ein Backup bekommen.
- **[Fotos](scoreboard.de.md#ein-foto-eines-spielers):** Wer gerade keines hat, bekommt das aus dem Backup, auch jemand, dessen Foto seitdem entfernt wurde. Entferne es dann noch einmal.

```yaml
action: homedarts.restore
data:
  file: /media/homedarts/backups/board-id/kitchen-board-20261024-201500.json
  mode: merge
response_variable: restored
```

**Zusammenführen** vereint die Zahlen eines Spielers von zwei Boards. Ein Name in beliebiger Groß- und Kleinschreibung ist derselbe Spieler: Legs, Matches, Darts, Punkte, Checkouts, Doubles, Wochensummen, Treffer und Dart-Positionen addieren sich, die Bestleistungen sind die besseren beider Boards, die Trainingstage beider ergeben eine Serie, wo sie aneinander anschließen, und Abzeichen werden für das freigeschaltet, was beide Boards zusammen erreichen. Die letzten Matches, die direkten Vergleiche, die beendeten Sessions und die Sessions und Matches des Kalenders kommen zu denen dieses Boards dazu, jedes einmal. Die Bestleistungen des Boards übernehmen die des Backups, die sie übertreffen. Was nur zu diesem Board gehört, bleibt, wie es ist: das laufende Spiel und seine Einstellungen, die laufende Trainingssession, die Drills, das Turnier, das Tagesziel und die laufende Woche des Wochenberichts. Eine Serie, die zwischen den Boards hin und her ging, kann dabei kürzer ausfallen, als sie war: Jedes Board kennt nur die Länge der eigenen und ihren letzten Tag. Ein schon zusammengeführtes Backup ändert beim zweiten Mal nichts. Die Spieler eines Boards werden einmal je Quell-Board zusammengeführt, weil ihre Darts sonst doppelt zählen: Ein Backup dieses Boards, ein zweites Backup eines schon zusammengeführten Boards und ein Backup eines Boards, das dieses Board oder ein hier zusammengeführtes schon enthält, werden abgelehnt. Führe jedes andere Board einmal zusammen, etwa beim Umzug auf ein neues Board.

Bevor einer der beiden Modi schreibt, sichert das Board, was es enthält, sodass sich eine Wiederherstellung ins falsche Board mit diesem Backup rückgängig machen lässt; ein Board ohne Spielerdaten schreibt keins. Die Antwort enthält `mode`, `changed` (`false` für ein schon zusammengeführtes Backup), `previous` (den Pfad dieses Backups oder `null`) sowie `id`, `created` und `board` des Backups. Die Aktion bricht mit einer klaren Meldung ab, wenn die Datei nicht erlaubt oder kein Backup ist, wenn das Backup aus einer neueren Version der Integration stammt oder wenn das Board nicht geschrieben werden kann. Ein Backup aus einer älteren Version wird migriert, wenn das Board es lädt.

### Highlight-Foto speichern: `homedarts.save_highlight`

Speichert, was eine Kamera sieht, als Foto für die [Highlight-Galerie](automations.de.md#highlight-galerie), benannt nach Zeitpunkt, Spieler und dem, was es zeigt, und antwortet mit der Datei und ihrer Adresse erst, wenn die Datei geschrieben ist. Der Blueprint [Highlight photo](automations.de.md#highlight-photo) speichert seine Fotos damit; deine eigenen Automationen können das auch, etwa für ein Foto vom ersten Leg des Abends. Nur für Administratoren; Automationen können sie ebenfalls nutzen.

| Feld | Werte | Beschreibung |
| --- | --- | --- |
| `camera` | Kamera-Entität | Die Kamera, die das Foto macht, etwa eine Board-Kamera; Pflicht. Die Kameras eines Boards sind deaktiviert, bis du sie auf der Seite des Boards aktivierst. Jede andere Kamera geht auch. |
| `folder` | Ordner | Ein Ordner, in den Home Assistant schreiben darf, wie bei [`homedarts.export`](#trainingsdaten-exportieren-homedartsexport). Leer oder weggelassen: die Galerie, `homedarts/highlights` im Medienordner, `/media/homedarts/highlights` unter Home Assistant OS und im Container. |
| `player` | Text | Der Spieler auf dem Foto, für seinen Namen und seinen Titel in der Galerie |
| `label` | Text | Was das Foto zeigt, am Ende seines Namens, etwa `180` oder `checkout-121`; eine Zahl zeigt die Galerie als Punkte, `checkout-121` als Checkout |
| `clip_camera` | Kamera-Entität | Eine Kamera mit Videostream, die den Moment zusätzlich als [Clip](automations.de.md#highlight-clips) neben dem Foto aufnimmt, unter seinem Namen mit `.mp4`. |
| `clip_lookback` | 0 bis 10 Sekunden | Wie viel des Clips vor dem Foto liegt, aus dem, was der laufende Stream vorhält; Standard 5 |
| `clip_duration` | 1 bis 60 Sekunden | Wie viel des Clips auf das Foto folgt; Standard 8 |
| `keep` | 0 bis 100000 | Wie viele der neuesten Highlights die Galerie behält, jedes ein Foto mit seinem Clip; Standard 1000, und `0` behält alle |

Im Einzelnen:

- **`clip_camera`:** Die Aufnahme läuft im Hintergrund, die Aktion wartet also nicht auf sie. Leer oder weggelassen: kein Clip.
- **`keep`:** Nachdem ein Foto in der Galerie gespeichert ist, werden ältere Fotos und Clips gelöscht, die HomeDarts benannt hat, nie eine eigene Datei. Ein eigener `folder` wird nie aufgeräumt.

```yaml
action: homedarts.save_highlight
data:
  camera: camera.autodarts_board_camera_1
  player: Alex
  label: 180
response_variable: highlight
```

Das Foto heißt etwa `2026-09-26_21-05-33_Alex_180.jpg`, in der Zeit von Home Assistant. Spieler und Bezeichnung verlieren, was ein Dateiname oder eine Adresse nicht haben kann, etwa `/`, `:`, `_`, `~`, `..`, `{`, `%` und `#`, und werden auf 20 und 24 Zeichen gekürzt, ohne Punkt am Ende. Ein zweites Foto derselben Sekunde mit demselben Namen heißt `2026-09-26_21-05-33_Alex_180 (2).jpg`, ein drittes bekommt `(3)` und so weiter; nichts wird überschrieben. In `www` bekommt ein Foto einen zufälligen Teil am Ende seines Namens, etwa `2026-09-26_21-05-33_Alex_180-<zufall>.jpg`, und sein Clip denselben Namen mit `.mp4`. Das Bild behält die Art, die die Kamera schickt: `.jpg`, oder `.png` oder `.webp`.

**Antwort:** Mit `response_variable` ist `photo` die gespeicherte Datei und `photo_url` ihre Adresse in der Medienansicht, etwa `/media/local/homedarts/highlights/2026-09-26_21-05-33_Alex_180.jpg`, die die Home-Assistant-App in einer Benachrichtigung lädt; in `www` ihre `/local/`-Adresse, etwa `/local/darts/2026-09-26_21-05-33_Alex_180-<zufall>.jpg`; in jedem anderen Ordner ist `photo_url` leer. Mit einer `clip_camera` sind `clip` und `clip_url` die Datei und die Adresse des Clips, die entsteht, wenn die Aufnahme endet; eine Kamera ohne Stream oder eine, die schon aufnimmt, schreibt keinen Clip, und das Protokoll sagt, warum.

Die Aktion schlägt mit einer klaren Meldung fehl und schreibt nichts, wenn es die Kamera-Entität nicht gibt oder sie deaktiviert ist, wenn die Kamera nicht verfügbar ist oder kein Bild liefert, wenn der Ordner nicht erlaubt ist oder die Datei nicht geschrieben werden kann. Mit `continue_on_error: true` macht eine Automation ohne das Foto weiter, wie der Blueprint. Anders als `camera.snapshot`, das eine deaktivierte oder nicht verfügbare Kamera und ein fehlendes Bild ohne Fehler übergeht, meldet sie nie ein Foto, das nicht auf der Festplatte liegt.

> **Datenschutz:** Ein Highlight-Foto ist ein Bild des Raums, oft mit den Spielern darauf, und ein Clip ein Video von ihnen. Die Galerie, in der sie standardmäßig landen, liegt im Medienordner, der eine Anmeldung braucht. Dateien in `www` liefert Home Assistant unter `/local/` **ohne Anmeldung** an jeden aus, der Home Assistant erreicht und den Dateinamen kennt; der zufällige Teil des Namens verhindert, dass jemand ein Foto oder einen Clip dort aus dem Zeitpunkt, dem Spieler und der Punktzahl errät. Speichere Highlights nur bewusst in `www` und lösche die, die du nicht mehr brauchst. Home Assistant liefert `www` nur dann unter `/local/` aus, wenn der Ordner beim Start schon da war.

### Einen Sound eines Voice-Packs finden: `homedarts.voice_sound`

Sucht den Sound einer Ansage in einem [Voice-Pack](scoreboard.de.md#voice-packs), für einen Mediaplayer, wie es [Dart caller und Practice caller](automations.de.md#voice-packs-der-caller) tun. Jeder Benutzer darf fragen: Die Aktion liest nur, welche Dateien ein Pack hat.

| Feld | Werte | Beschreibung |
| --- | --- | --- |
| `pack` | Ordnername | Der Ordner des Packs in `homedarts/voices` des Medienordners, etwa `russ-bray`; erforderlich |
| `keys` | 1–10 Schlüssel | Der Sound der Ansage, wie darts-caller seine Dateien nennt, etwa `yr_40` und `you_require`; es zählt der erste, den das Pack hat, in Groß- oder Kleinschreibung; erforderlich |

```yaml
action: homedarts.voice_sound
data:
  pack: russ-bray
  keys: [yr_40]
response_variable: sound
```

**Antwort:** `key` ist der Schlüssel, den das Pack hat, `media_content_id` sein Sound als Medium für `media_player.play_media`, etwa `media-source://media_source/local/homedarts/voices/russ-bray/yr_40.mp3`, und `media_content_type` seine Art, etwa `audio/mpeg`. Ein Schlüssel mit mehreren Dateien, etwa `gameshot.mp3` und `gameshot+2.mp3`, antwortet mit einer davon nach Zufall. Hat das Pack keinen der Schlüssel oder gibt es das Pack nicht, sind alle drei leer, damit die Ansage stattdessen gesprochen werden kann. Ein Name mit `/`, `..` oder einem Punkt am Anfang oder Ende wird abgelehnt.

### Den Sportbericht abspielen: `homedarts.play_report`

Spielt den [Bericht vom letzten Abend](scoreboard.de.md#der-abend-als-sportbericht) eines Boards auf dessen [Lautsprechern](speakers.de.md), etwa zum ersten Kaffee.

| Feld | Werte | Beschreibung |
| --- | --- | --- |
| `config_entry_id` | Board | Nur bei mehreren Boards nötig |
| `pack` | Ordnername | Das [Voice-Pack](scoreboard.de.md#voice-packs), das ihn vorliest; leer oder weggelassen für die Stimme, die jemand unter **Ton & Show** für alle Bildschirme des Boards gewählt hat |
| `language` | `de`, `en`, `es`, `fr`, `nl` | Die Sprache des Berichts; leer oder weggelassen für die von Home Assistant |

```yaml
action: homedarts.play_report
response_variable: report
```

**Antwort:** `played` sagt, ob er läuft. Wenn nicht, ist `why` `none` ohne Bericht oder mehr als einen Tag nach dem letzten Dart, `off`, solange die Lautsprecher stumm sind, ruhen oder keine gewählt sind, `busy`, solange sie etwas anderes zu sagen haben, `late`, solange ein Match läuft, bis 15 Minuten nach dem letzten Dart, oder wenn jemand geworfen hat, bevor er anfangen konnte, und `gone`, wenn seine Tondatei nicht zu lesen ist.

- **Sie kostet nie etwas.** Einen Bericht, den noch niemand angehört hat, nimmt sie nur mit einer Stimme auf, die nichts kostet, etwa einer von Piper. Mit jeder anderen Stimme schlägt sie mit einer klaren Meldung fehl, bis jemand auf **Anhören** getippt hat: Danach spielt sie diesen Bericht, so oft du willst.

### Ein Voice-Pack aufnehmen: `homedarts.generate_voice_pack`

Nimmt ein [Voice-Pack](scoreboard.de.md#voice-packs) mit einer Text-to-Speech-Engine von Home Assistant auf: jede Ansage des Callers, die großen in mehreren Fassungen, in etwa 600 Sounds, benannt wie in den Voice-Packs von darts-caller, wo es die Ansage dort gibt, in `homedarts/voices` des Medienordners. Mit [Piper](https://www.home-assistant.io/integrations/piper/) verlässt die Stimme nie dein Zuhause. Nur für Administratoren; Automationen können sie ebenfalls nutzen.

| Feld | Werte | Beschreibung |
| --- | --- | --- |
| `tts_entity` | Text-to-Speech-Entität | Die Engine, die spricht, etwa `tts.piper`; erforderlich |
| `language` | Sprache | Die Sprache der Stimme, wie die Engine sie nennt, etwa `de-DE` oder `de_DE`; erforderlich. |
| `pack` | Ordnername | Der Name des Packs, bis zu 64 Buchstaben, Ziffern, Leerzeichen, Punkte, Bindestriche und Unterstriche, etwa `piper-de`; erforderlich |
| `voice` | Text | Eine Stimme der Engine, etwa `de_DE-thorsten-medium` für Piper; ohne sie die eigene der Engine |
| `feeling` | `sober`, `lively`, `party` | [Wie die Ansagen klingen](scoreboard.de.md#stimmungen-und-party), sonst `lively`; `sober` hat jede Ansage einmal, etwa 500 Sounds |
| `limit` | 0 bis 100.000.000 | Für eine Engine, die etwas kosten kann, etwa ElevenLabs: wie viele Zeichen sie im Monat sagen darf, mit allen ihren Stimmen |

Im Einzelnen:

- **`language`:** Die Ansagen sind in ihrer Sprache, Deutsch, Englisch, Niederländisch, Französisch oder Spanisch, und Englisch für jede andere.
- **`limit`:** Das [Limit der Engine](scoreboard.de.md#elevenlabs), das gesetzt bleibt, und eines aus den Einstellungen gilt ebenso. Ganz ohne Limit nimmt die Aktion trotzdem auf, so weit das Guthaben des Kontos reicht, wo ElevenLabs es nennt, und ein Reparaturhinweis schlägt eines vor.
- **Eine Engine, die etwas kosten kann,** sagt nur, was dem Pack fehlt oder seitdem andere Worte oder eine andere Stimme hat; dieselbe Aktion noch einmal kostet also nichts. Ein Pack aus den Einstellungen geht mit dem Modell und dem `feeling` weiter, die dort gewählt sind. Ist das Limit oder das Guthaben des Kontos aufgebraucht, bleibt im Pack, was aufgenommen ist, und die Aktion schlägt mit dem Grund fehl; ruf sie im nächsten Monat noch einmal auf. Sie schlägt auch bei einer Stimme fehl, die ElevenLabs nicht mehr hat oder dein Konto nicht benutzen lässt, und fragt bei den nächsten Aufrufen erst mit einem Zeichen nach; mehr kostet also auch eine Automation nicht, die jeden Tag läuft.

```yaml
action: homedarts.generate_voice_pack
data:
  tts_entity: tts.piper
  language: de_DE
  voice: de_DE-thorsten-medium
  pack: piper-de
```

Das Pack hat die Punkte `0`, gesagt als „Keine Punkte“, bis `180`, `busted`, `gameshot`, `matchshot`, `you_require`, `yr_2` bis `yr_170` und jeden Dart für den Dart caller: `s1` bis `s20`, `d1` bis `d20`, `t1` bis `t20`, `bull`, `bullseye` und `outside` sowie `bs_target_is` und `bs_any_double` für die Ziele der Trainings- und Partyspiele, dazu [die Ansagen, für die darts-caller keine Datei hat](scoreboard.de.md#voice-packs). Die Namen von Spielern hat nur ein Pack aus [den Einstellungen des Callers](scoreboard.de.md#eine-bessere-stimme), die auch die Engines zur Wahl stellen. Es dauert so lange, wie die Engine für so viele kurze Sätze braucht, einige Minuten. Es wird immer nur ein Pack aufgenommen; ein zweiter Aufruf in der Zeit wird abgelehnt. Die Sounds entstehen neben dem Pack und ersetzen es erst, wenn alle fertig sind, sodass ein Pack, das mittendrin scheitert, das vorige lässt, wie es war. Die Aktion ersetzt nur ein Pack, das sie selbst aufgenommen hat, und Dateien, die jemand dort hineingelegt hat, bleiben darin: Ein Ordner dieses Namens mit anderen Dateien, etwa ein Pack von darts-caller, bleibt, wie er ist, und die Aktion bittet um einen anderen Namen.

**Antwort:** Mit `response_variable` ist `pack` der Name des Packs, `folder` sein Ordner und `sounds` die Zahl seiner Sounds. Bei einer Engine, die etwas kosten kann, ist `characters`, was die Aktion gezählt hat.

### Ein Voice-Pack löschen: `homedarts.delete_voice_pack`

Löscht ein [Voice-Pack](scoreboard.de.md#voice-packs) aus `homedarts/voices` des Medienordners, mit allem, was darin ist, auch deinen eigenen Dateien. [In den Einstellungen des Callers](scoreboard.de.md#eine-stimme-löschen) lässt es sich 30 Tage lang zurückholen, danach ist es endgültig weg; bis dahin braucht es seinen Platz. Nur für Administratoren; Automationen können sie ebenfalls nutzen.

| Feld | Werte | Beschreibung |
| --- | --- | --- |
| `pack` | Ordnername | Der Ordner des Packs in `homedarts/voices` des Medienordners, etwa `piper-de`; erforderlich |

```yaml
action: homedarts.delete_voice_pack
data:
  pack: piper-de
```

Ein Pack, das gerade aufgenommen wird, bleibt, und die Aktion sagt es; was ein Pack von selbst bekommt, etwa der Name eines neuen Spielers, macht Platz. Auch ein Pack, das nur ein Link auf einen Ordner an anderer Stelle ist, bleibt.

**Antwort:** Mit `response_variable` ist `pack` der Name des Packs, `size`, was es auf dem Speicher belegt, in Bytes, und `until`, wann es endgültig weg ist, etwa `2027-01-26T10:00:00+00:00`.

### Spieler mit einer Person verknüpfen: `homedarts.link_player`

Macht einen Spieler zu einer Person von Home Assistant. [Anzeigetafel](cards.de.md#anzeigetafel), [Spielerkarte](cards.de.md#spielerkarte) und [Spielauswahl](cards.de.md#spielauswahl) zeigen das Bild der Person, und die Spielauswahl nennt die Spieler, die zu Hause sind, zuerst. Ein Spieler ohne Profil bekommt eines. Eine Person ist ein Spieler: Verknüpfst du die Person mit einem anderen Spieler, wandert die Verknüpfung dorthin. Nur für Administratoren.

| Feld | Werte | Beschreibung |
| --- | --- | --- |
| `player` | Text | Der Spielername, in beliebiger Groß- und Kleinschreibung; Pflichtfeld |
| `person` | Personen-Entität | Etwa `person.dennis`; Pflichtfeld |
| `config_entry_id` | HomeDarts-Eintrag | Nur bei mehreren Boards nötig |

```yaml
action: homedarts.link_player
data:
  player: Dennis
  person: person.dennis
```

Die Aktion bricht mit einer klaren Meldung ab, wenn Home Assistant diese Person nicht kennt oder der Spielername geschweifte Klammern, ein Prozentzeichen, eine Raute oder Steuerzeichen enthält.

### Spieler-Verknüpfung lösen: `homedarts.unlink_player`

Vergisst, welche Person ein Spieler ist. Die Statistik des Spielers bleibt. Nur für Administratoren.

| Feld | Werte | Beschreibung |
| --- | --- | --- |
| `player` | Text | Der Spielername, in beliebiger Groß- und Kleinschreibung; Pflichtfeld |
| `config_entry_id` | HomeDarts-Eintrag | Nur bei mehreren Boards nötig |

Die Aktion bricht mit einer klaren Meldung ab, wenn es kein Profil mit diesem Namen gibt.

### Spieler umbenennen oder zusammenführen: `homedarts.rename_player`

Gibt einem Spielerprofil einen neuen Namen und behält alles, was dazugehört: Statistik und Bestleistungen, Fortschritt und Abzeichen, den Match-Verlauf und die direkten Vergleiche, die Matches des [Trainingskalenders](#trainingskalender), die [Bestleistungen](#bestleistungen-serie-und-tagesziel) des Boards und den [Wochenbericht](#wochenbericht), die Verknüpfung mit einer Person, die Spielernamen des Übungsspiels und die Spieler des nächsten und eines beendeten Turniers. Auch eine neue Schreibweise desselben Namens, etwa `Sam` für `sam`, benennt um. Nur für Administratoren; die [Spielerkarte](cards.de.md#spielerkarte) bietet es im Menü eines Profils an. Jedes Board hat eigene Profile: Bei mehreren Boards benennst du den Spieler an jedem davon um. Der [Geburtstag](scoreboard.de.md#ein-geburtstag) geht mit dem neuen Namen mit, und kein geladenes Board behält ihn unter dem alten. Ist für den neuen Namen ein anderer Tag gespeichert, auch an einem anderen Board, bleibt dieser. Dasselbe gilt für das [Foto](scoreboard.de.md#ein-foto-eines-spielers).

Ein Name, den schon ein anderes Profil hat, **führt** die beiden Profile zu diesem einen **zusammen**, unter dem neuen Namen, als hätte ein Spieler alle Darts geworfen:

- **Zahlen addieren sich,** etwa Legs, Matches, Darts, Punkte, 180er und die Versuche und Treffer auf jedes Double, ebenso die Summen jeder Woche der Trends.
- **Die besseren Bestleistungen bleiben,** etwa die höchste Aufnahme und der höchste Checkout, die beste MPR und die wenigsten Darts pro Startwert.
- **Abzeichen** behalten jede Stufe mit dem Datum, an dem sie zuerst erreicht wurde, und die Stufen, die beide Namen zusammen erreichen, werden still freigeschaltet, ohne Ansage. Die Trainingstage beider Namen ergeben eine Serie, wo sie aneinanderstoßen; eine, die zwischen den Namen hin und her ging, kann kürzer ausfallen, als sie war.
- **Die Person** ist die des Profils, das seinen Namen behält, oder die des anderen, wenn es keine hat.
- **Direkte Vergleiche** der beiden gegen denselben Spieler addieren sich; die der beiden gegeneinander verschwinden, denn niemand spielt gegen sich selbst. Ein Match der beiden gegeneinander zählt für das zusammengeführte Profil doppelt, einmal für jeden Namen.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/de/rename-player-dark.png">
  <img src="images/de/rename-player-light.png" alt="Was das Umbenennen eines Spielers tut: homedarts.rename_player, oder Umbenennen und Zusammenführen mit im Menü eines Profils auf der Spielerkarte, prüft zuerst den Spieler. Ohne Profil des Spielers, solange der Spieler im laufenden Turnier mitspielt, oder wenn beide Namen im laufenden Match spielen, sagt eine Meldung warum, und nichts ändert sich. Ein neuer Name, den kein anderes Profil hat, benennt das Profil überall um, auch eine neue Schreibweise desselben Namens. Der Name eines anderen Profils führt die beiden zu einem Profil zusammen, als hätte ein Spieler alle Darts geworfen. Beides endet mit dem Ereignis player_renamed." width="480">
</picture>

| Feld | Werte | Beschreibung |
| --- | --- | --- |
| `player` | Text | Der Spielername, in beliebiger Groß- und Kleinschreibung; Pflichtfeld |
| `new_name` | Text | Der neue Name, höchstens 20 Zeichen; der Name eines anderen Profils führt die beiden zusammen; Pflichtfeld |
| `config_entry_id` | HomeDarts-Eintrag | Nur bei mehreren Boards nötig |

```yaml
action: homedarts.rename_player
data:
  player: Sammy
  new_name: Sam
```

Jedes Umbenennen löst [`player_renamed`](#board-ereignisse) mit den Namen davor und danach aus, damit Automationen folgen können. Die Aktion bricht mit einer klaren Meldung ab, wenn es kein Profil mit diesem Namen gibt, wenn der neue Name geschweifte Klammern, ein Prozentzeichen, ein Rautezeichen oder Steuerzeichen enthält oder zu lang ist, solange der Spieler im laufenden Turnier mitspielt, und wenn beide Namen im laufenden Match spielen: Ein Spieler kann nicht zwei Plätze belegen, führe sie also nach dem Match zusammen.

### Turnier starten: `homedarts.start_tournament`

Lost ein [Turnier](#turniere) aus und startet sein erstes Match. Werte, die du weglässt, kommen aus den *Turnier*-Entitäten, Legs, Sätze und Regeln aus dem [Übungsspiel](#übungsspiel); die Werte, die du angibst, bleiben in den *Turnier*-Entitäten fürs nächste Turnier.

| Feld | Werte | Beschreibung |
| --- | --- | --- |
| `players` | 3–32 Namen | Die Spieler, in der Reihenfolge der Auslosung: 3–8 bei jeder gegen jeden, 6–32 mit Gruppen |
| `format` | `round_robin`, `knockout`, `double_knockout`, `groups_knockout` | Jeder gegen jeden, ein Turnierbaum bis ins Finale, ein Turnierbaum, in dem ein Spieler nach der zweiten Niederlage ausscheidet, oder Gruppen mit K.-o.-System |
| `start_scores` | 0 oder 2–1001 pro Spieler | X01-Startpunkte der Spieler in der Reihenfolge von `players`, für ein Handicap, höchstens einer pro Spieler; 0 oder ein fehlender Wert spielt die Startpunkte des Spiels. |
| `game` | `101`, `301`, `501`, `701`, `901`, `1001`, `cricket`, `cut_throat`, `tactics`, `wild_mouse`, `random_cricket`, `hidden_cricket` | Das Spiel jedes Matches |
| `legs` | 1–11 | Legs, die einen Satz gewinnen |
| `sets` | 1–7 | Sätze, die ein Match gewinnen |
| `double_out` | `true`, `false` | X01-Legs auf einem Double oder dem Bullseye beenden |
| `double_in` | `true`, `false` | X01-Legs mit einem Double oder dem Bullseye beginnen |
| `bull_off` | `true`, `false` | Ausbullen entscheidet, wer jedes Match beginnt |
| `bull_off_distance` | `true`, `false` | Zwei Darts im selben Bull-Feld entscheidet der gemessene Abstand statt eines neuen Wurfs |
| `third_place` | `true`, `false` | Im K.-o.-System mit mindestens vier Spielern, auch nach den Gruppen, spielen die Verlierer der Halbfinals um Platz 3 |
| `groups` | 0 oder 2–8 | Gruppen und K.-o.-System: die Zahl der Gruppen mit je drei bis acht Spielern; 0 bildet Gruppen von etwa vier |
| `advance` | 1–4 | Gruppen und K.-o.-System: wie viele aus jeder Gruppe ins K.-o.-System kommen, weniger, als die kleinste Gruppe hat |
| `best_of` | 0 oder 2–21 | Jedes Match als [Best of](games.de.md#best-of-und-unentschieden) so vieler Legs, anstelle von `legs` und `sets`; 0 spielt die Legs und Sätze |
| `win_points` | 1–10 | Jeder gegen jeden und Gruppen: die Punkte eines gewonnenen Matches, standardmäßig 2 |
| `draw_points` | 0–10 | Jeder gegen jeden und Gruppen: die Punkte eines unentschiedenen Matches, von denen einer Niederlage bis zu denen eines Siegs, standardmäßig 1 |
| `loss_points` | 0–10 | Jeder gegen jeden und Gruppen: die Punkte eines verlorenen Matches, weniger als die eines Siegs, standardmäßig 0 |
| `random_draw` | `true`, `false` | Die Reihenfolge der Spieler zufällig auslosen |
| `seed` | 1–999999 | Eine Zahl für eine zufällige Auslosung: Dieselbe Zahl lost dieselbe Reihenfolge aus |
| `pause` | 0–600 | Sekunden zwischen zwei Matches, nach der Zusammenfassung; 0 wartet auf *Nächstes Turniermatch* |
| `summary` | 0–60 | Sekunden, die die Zusammenfassung eines Matches zu sehen ist, bevor die Pause beginnt |
| `config_entry_id` | HomeDarts-Eintrag | Nur bei mehreren Boards nötig; mit `boards` das Board, das das Turnier führt |
| `boards` | Bis zu 8 Geräte oder Einträge | Weitere Boards, die [zur selben Zeit Matches des Turniers](games.de.md#ein-turnier-auf-mehreren-boards) spielen, über ihr Gerät oder die ID ihres Eintrags; das Board der Aktion gehört ohnehin dazu. |

Im Einzelnen:

- **`start_scores`:** Mit Double-In und Double-Out lassen sich Startpunkte von 3 nicht gewinnen und werden abgelehnt.
- **`best_of`:** Eine gerade Zahl kann im Jeder gegen jeden und in den Gruppen unentschieden enden und spielt im K.-o.-System ein Entscheidungsleg.
- **`boards`:** Insgesamt bis zu acht Boards.

```yaml
action: homedarts.start_tournament
data:
  players: [Dennis, Lea, Max, Kim, Sam]
  format: round_robin
  game: cricket
  legs: 3
  pause: 30
```

Ein laufendes Turnier muss beendet sein, bevor das nächste beginnt; ein abgeschlossenes wird ersetzt. Die Aktion bricht mit einer klaren Meldung ab, solange ein Turnier läuft, wenn das Format die Zahl der Spieler nicht nimmt, wenn die Spieler nicht in die Gruppen passen, wenn die Punkte eines Unentschiedens nicht zwischen denen einer Niederlage und eines Siegs liegen oder ein Sieg nicht mehr wert ist als eine Niederlage, wenn ein Name zweimal vorkommt oder geschweifte Klammern, ein Prozentzeichen, eine Raute oder Steuerzeichen enthält, wenn die Startpunkte wie oben nicht passen, wenn ein Board in `boards` kein Board von HomeDarts oder nicht geladen ist, wenn eines der Boards schon in einem Turnier spielt oder wenn es mehr als acht Boards sind. Sie prüft das neue Turnier zuerst: Die Meldung, dass ein Turnier läuft, kommt nur für ein Turnier, das startet, sobald das laufende beendet ist; so ersetzt die [Spielauswahl](cards.de.md#spielauswahl) ein Turnier, ohne es für eines zu beenden, das nicht starten kann. Auf einem Board, das in einem Turnier auf mehreren Boards spielt, sagt sie ebenso, dass ein Turnier läuft: Dort beendet, endet es auf jedem Board, und seine Boards sind frei für das neue.

### Nächstes Turniermatch starten: `homedarts.next_tournament_match`

Startet in der Pause das nächste Match des Turniers oder richtet das Match des Turniers wieder ein, wenn inzwischen ein anderes Spiel gewählt wurde. Auf mehreren Boards startet sie das nächste Match des Boards der Aktion. Die Aktion bricht mit einer klaren Meldung ab, solange das Match des Turniers läuft, wenn kein Turnier läuft und wenn für dieses Board noch kein Match bereit ist.

```yaml
action: homedarts.next_tournament_match
```

### Spieler herausnehmen: `homedarts.withdraw_player`

Nimmt einen Spieler, der nicht mehr mitspielt, aus dem laufenden Turnier oder Match; siehe [die Regeln](games.de.md#ein-spieler-geht). In einem Turnier gehen die Matches, die er noch vor sich hatte, an die Gegner, ohne Legs und Darts, und keine Statistik zählt sie; ein Match, das er gerade spielt, endet, und das nächste beginnt nach der Pause. Auf mehreren Boards nimmt jedes davon die Aktion an. In einem Match mit drei oder mehr Spielern spielen die anderen von ihrem Stand aus weiter.

| Feld | Werte | Beschreibung |
| --- | --- | --- |
| `player` | Text | Der Spielername, in beliebiger Groß- und Kleinschreibung, oder für einen Spieler eines Matches ohne Namen die Nummer, mit der ihn die Anzeigetafel nennt, etwa `3`; erforderlich |
| `config_entry_id` | HomeDarts-Eintrag | Nur bei mehreren Boards nötig |

```yaml
action: homedarts.withdraw_player
data:
  player: Sam
```

**Mit der Nummer:** Hat jemand das Match verlassen, behält ein Spieler ohne Namen seine Nummer, aber nicht seinen Platz: *Spieler 4* auf dem dritten Platz ist hier `4`, nicht `3`. Eine Automation, die die Nummer aus einem Ereignis oder einem Attribut nimmt, gibt `place` an und `player` nur, wo es kein `place` gibt; siehe [die Nummer eines Spielers](#board-ereignisse).

Die Aktion bricht mit einer klaren Meldung ab, wenn nichts gespielt wird, wenn der Spieler nicht mitspielt, wenn er im Turnier kein Match mehr vor sich hat, in einem Teammatch und wenn nur ein Spieler übrig bliebe. **Antwort:** mit `response_variable` `withdrawn` und eine `message`, etwa „Sam ist raus. Alex, du brauchst 341.“

### Einem Turnier beitreten: `homedarts.join_tournament`

Holt einen Spieler in das laufende Turnier: Wer es verlassen hat, kommt zurück, und jeder andere steigt später ein, in jedem Format; siehe [die Regeln](games.de.md#ein-spieler-kommt-später-oder-zurück). Sie hat dieselben Felder wie [`homedarts.withdraw_player`](#spieler-herausnehmen-homedartswithdraw_player), nimmt aber immer einen Namen.

```yaml
action: homedarts.join_tournament
data:
  player: Kim
```

Die Aktion bricht mit einer klaren Meldung ab, wenn kein Turnier läuft, wenn der Spieler schon dabei ist, wenn der Turnierbaum ohne ihn weitergegangen ist, wenn jemand Neues dort keinen freien Platz mehr findet und wenn das Turnier voll ist. **Antwort:** mit `response_variable` `joined` und eine `message`, etwa „Kim ist im Turnier.“

### Eine Revanche spielen: `homedarts.rematch`

Spielt das gerade beendete Match noch einmal, mit denselben Spielern und Regeln, wie *Revanche* auf der Anzeigetafel: Der nächste Spieler in der Reihenfolge beginnt, und der [Bot](#bot) behält seinen Platz nach den Spielern. Partner bleiben Partner, und beide Teams behalten ihre Startpunkte. Spielt der Bot in einem Team, beginnen seine beiden Gegner abwechselnd; haben sie verschiedene Startpunkte, beginnt derselbe noch einmal, weil ihr Team mit denen seines ersten Spielers beginnt. Wer während des Matches [nach Hause ging](games.de.md#ein-spieler-geht), spielt nicht mit. Sie bricht mit einer klaren Meldung ab, während ein Match läuft, wenn keins beendet ist und wenn bei Killer nur ein Spieler übrig ist; das letzte Match eines Turniers hat keine Revanche.

```yaml
action: homedarts.rematch
```

Nimmt `config_entry_id` bei mehreren Boards. **Antwort:** mit `response_variable` `started` und eine `message`, etwa „Game on: 501 mit Sam und Alex. Sam, du brauchst 501.“

### Turnier beenden: `homedarts.stop_tournament`

Beendet das Turnier, auf mehreren Boards auf jedem Board; das laufende Match geht als Übungsmatch weiter. Die Aktion bricht mit einer klaren Meldung ab, wenn es kein Turnier gibt.

Beide Aktionen nehmen `config_entry_id`, wenn es mehr als ein Board gibt.

## Verfügbarkeit

- Lokale Entitäten werden *nicht verfügbar*, wenn der Board Manager nicht antwortet, und erholen sich selbst.
- Trainingsentitäten bleiben verfügbar, weil die Session in Home Assistant gespeichert ist.
- *Erkannte Aufnahmepunkte* bleibt verfügbar, solange *Übungsspiel manuelle Eingabe* an ist; so zeigen die Karten die Darts, die du bei ausgeschaltetem Board von Hand eingibst.
- Antwortet unter der eingerichteten Adresse ein **anderes Board**, bleiben die Entitäten nicht verfügbar, und Home Assistant zeigt einen Reparaturhinweis.
- Beim Umstieg von Board Manager 1 auf 2 lädt sich die Integration selbst neu und ergänzt oder entfernt die generationsspezifischen Entitäten.
- Eine [Dartscheibe ohne Autodarts](without-autodarts.de.md) hat die Entitäten der Spiele, des Trainings und der Statistiken, *Erkennungsstatus* mit dem Zustand *Eingabe von Hand* (`manual`), *Letzter Dart*, *Punkte letzter Dart* und *Erkannte Aufnahmepunkte*. Alles, was einen Board Manager braucht, fällt weg: Erkennung, Verbindung, Bewegung, Kameras, die Board-Einstellungen, der Board-PC, *Übungsspiel manuelle Eingabe* und der Anteil korrigierter Darts. Die Entitäten einer solchen Dartscheibe sind immer verfügbar.
