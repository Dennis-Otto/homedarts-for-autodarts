---
description: "Caller, Publikum und Filme beim Dart aus den Lautsprechern deines Zuhauses, etwa HomePod, Sonos oder Chromecast, und wie spät jeder zu hören ist."
---

# Der Ton aus deinen Lautsprechern

[← Dokumentation](README.de.md) · [English](speakers.md)

Die [Anzeigetafel](scoreboard.de.md) klingt aus dem Bildschirm, der sie zeigt. Sie kann auch aus den Lautsprechern klingen, die Home Assistant kennt: aus einem HomePod, einem Sonos, einem Chromecast oder einer Bluetooth-Box neben dem Board. Der Caller, das Publikum nach einer 180, die Filme und die Geräusche eines Skins kommen dann von dort, für jede Anzeigetafel des Boards.

Das hilft, wo der Bildschirm stumm bleibt, etwa ein Fernseher mit [Home Assistant Cast](scoreboard.de.md#auf-dem-fernseher-mit-home-assistant-cast), und wo der Lautsprecher eines Tablets für ein Publikum zu dünn klingt.

Es ist aus, bis du einen Lautsprecher wählst, und vorher ändert sich nichts.

**Auf dieser Seite:** [Einen Lautsprecher wählen](#einen-lautsprecher-wählen) · [Wie spät ist er?](#wie-spät-ist-er) · [Was von dort kommt](#was-von-dort-kommt) · [Welcher Lautsprecher passt](#welcher-lautsprecher-passt) · [Stimme, Lautstärke und Ruhezeit](#stimme-lautstärke-und-ruhezeit) · [Deine Musik](#deine-musik) · [Mehrere Bildschirme, Boards und Lautsprecher](#mehrere-bildschirme-boards-und-lautsprecher) · [Lautsprecher oder Blueprint?](#lautsprecher-oder-blueprint) · [Was ein Lautsprecher bekommt](#was-ein-lautsprecher-bekommt) · [Wenn etwas nicht stimmt](#wenn-etwas-nicht-stimmt)

## Einen Lautsprecher wählen

Du brauchst einen Lautsprecher in Home Assistant, als Mediaplayer unter **Einstellungen → Geräte & Dienste**, und einen Administrator, der ihn wählt. Hören können ihn alle.

1. Tippe auf der Anzeigetafel auf **Menü → [Ton & Show](scoreboard.de.md#ton-und-show)**, dann auf **Lautsprecher**. Dasselbe steht in den Einstellungen des Callers: beim [automatischen Dashboard](cards.de.md#automatisches-dashboard) mit dem Stift oben rechts, dann **Ansicht Anzeigetafel**; bei einer eigenen Karte in ihrem Editor, dann **Caller-Optionen**. Die Anzeigetafel muss die Taste **Caller** haben.
2. Setze den Haken bei einem oder mehreren. Die Wahl gilt sofort, für alle Bildschirme dieses Boards.
3. Tippe auf **Testen**. Aus dem Lautsprecher kommen vier Pieptöne; tippe bei jedem auf die große Taste. HomeDarts weiß danach, wie spät dieser Lautsprecher ist, und richtet sich danach.
4. Wähle eine Stimme. Die Stimme des Browsers kommt nicht aus einem Lautsprecher. Deshalb braucht der Caller eine [aufgenommene Stimme](scoreboard.de.md#eine-bessere-stimme) oder, unter *Stimme für alles, was der aufgenommenen fehlt*, eine Sprachausgabe von Home Assistant.

<img src="images/de/caller-speakers.png" alt="Die Lautsprecher in den Einstellungen des Callers: ein HomePod mit der Zeit, nach der er zu hören ist, und einer Taste zum Testen, darunter was von dort kommt, wie laut, die Stimme für alles, was der aufgenommenen fehlt, und die Ruhezeit" width="480">

Eine Seite mit der Anzeigetafel muss irgendwo offen sein, auch als Home Assistant Cast auf dem Fernseher: Sie entscheidet, was gesagt wird. Ohne sie bleiben die Lautsprecher stumm.

**Menü → Caller** auf der Anzeigetafel oder **Caller** auf ihrer Seite *Ton & Show* schaltet die Lautsprecher für alle ein und aus, und mit ihnen den Ton des Bildschirms, auf den du tippst.

## Wie spät ist er?

Kein Lautsprecher spielt sofort. Home Assistant sagt ihm, wo der Ton liegt, er holt ihn, füllt seinen Puffer und spielt erst dann. **Ein HomePod braucht zwei Sekunden oder mehr, und keine Einstellung nimmt sie ihm:** Sie gehören zu AirPlay. Keiner dieser Lautsprecher verrät, wann man ihn hört. Deshalb fragt der Test deine Ohren.

| Lautsprecher | Zu hören nach etwa | Woher die Zahl kommt |
| --- | --- | --- |
| ESPHome, etwa die Voice Preview Edition | 0,4 bis 1 s | Geschätzt nach ihren kleinen Puffern |
| MPD | 0,5 bis 1 s | Geschätzt |
| Sonos | 0,5 bis 1,5 s | Berichte von Nutzern; Sonos nennt keine Zahl |
| Squeezebox, Squeezelite | 0,5 bis 1,5 s | Geschätzt |
| VLC auf dem Computer von Home Assistant, auch für Bluetooth | 1,2 bis 1,6 s | Geschätzt: VLC hält eine Sekunde jedes Streams aus dem Netz zurück, und Bluetooth legt bis zu 0,3 s drauf |
| Google Cast, Nest | 1 bis 3 s | Berichte von Nutzern; einer, der ruhte, braucht am längsten |
| Music Assistant | Wie der Lautsprecher dahinter, und etwas mehr | Geschätzt |
| DLNA, die meisten Fernseher | 1 bis 5 s | Geschätzt; bei jedem Gerät anders |
| HomePod, Apple TV, andere AirPlay-Lautsprecher | 2 bis 3 s | Geschätzt: 1,5 s Puffer und eine neue Verbindung für jeden Ton |

Für HomeDarts hat diese Lautsprecher noch niemand gemessen. Verlass dich deshalb mehr auf deinen eigenen Test als auf diese Tabelle.

HomeDarts selbst brauchte etwa eine Viertelsekunde vom Dart auf der Anzeigetafel bis zum Auftrag an den Lautsprecher, bei einer 180 mit Publikum auf einem schnellen PC, und 0,6 Sekunden, während dieser PC mit anderem beschäftigt war. Ein Raspberry Pi braucht länger; wie viel, hat noch niemand gemessen.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/de/speaker-way-dark.png">
  <img src="images/de/speaker-way-light.png" alt="Wie eine 180 zu deinem Lautsprecher kommt: Der dritte Dart einer 180 landet. Die Anzeigetafel entscheidet, was gesagt wird und welche Klänge dazugehören, und bittet Home Assistant im Bruchteil einer Sekunde darum. Home Assistant macht daraus einen einzigen Ton, die Worte mit dem Publikum dahinter, und gibt dem Lautsprecher dessen Adresse. Der Lautsprecher holt ihn und ist nach seiner eigenen Verzögerung zu hören, ein HomePod nach gut zwei Sekunden. Der Film auf der Anzeigetafel wartet genauso lange, damit Bild und Ton zusammen kommen. Wirft der nächste Spieler, bevor der Lautsprecher zu hören ist, wird der Ton zurückgenommen oder fällt weg." width="560">
</picture>

Bis du einen Lautsprecher getestet hast, richtet sich HomeDarts nach einem Wert für seine Art. Teste ihn neu, wenn sich etwas ändert, etwa die Box hinter demselben Bluetooth-Adapter; der Pfeil neben *Testen* vergisst die Messung.

## Was von dort kommt

Eine Ansage hilft nur, solange sie stimmt. Je später ein Lautsprecher zu hören ist, desto weniger kommt deshalb von ihm:

| So spät ist der Lautsprecher | Bis 0,7 s | Bis 3 s | Später |
| --- | --- | --- | --- |
| Jeder einzelne Dart und das nächste Feld in einer Aufnahme | Lautsprecher | Bildschirm | Bildschirm |
| Überworfen | Lautsprecher | Bildschirm, oder der Lautsprecher, wo niemand einen Bildschirm mit Ton vor sich hat | Bildschirm |
| Die Punkte einer Aufnahme, was jemand braucht und [wer als Nächstes wirft](scoreboard.de.md#der-caller) | Lautsprecher | Lautsprecher | Bildschirm |
| Ein [Spruch](scoreboard.de.md#mehr-als-zahlen-sprüche) | Lautsprecher | Lautsprecher | Bildschirm |
| Ein [Geburtstag](scoreboard.de.md#ein-geburtstag) und alle, die vor einem Match [einlaufen](scoreboard.de.md#vor-dem-match-der-einmarsch) | Lautsprecher | Lautsprecher | Bildschirm |
| Publikum, Filme und Geräusche eines Skins | Lautsprecher | Lautsprecher | Bildschirm |
| Ein Leg und das Match, mit dem Applaus und [dem Sieg](scoreboard.de.md#das-ende-eines-matches-stille-und-sieg), und das nächste Match eines Turniers | Lautsprecher | Lautsprecher | Lautsprecher |
| Die Musik unter dem Ende eines Matches | Bildschirm | Bildschirm | Bildschirm |

*Bildschirm* heißt: eine Anzeigetafel, deren Ton jemand [eingeschaltet](scoreboard.de.md#der-caller) hat. Ohne eine solche fallen diese Ansagen weg. Doppelt gesagt wird nichts.

- **Was zu spät käme, fällt weg.** Sobald der nächste Spieler wirft, hört niemand mehr, was die Aufnahme davor wert war. Ein Lautsprecher, der sich anhalten lässt, verstummt; die anderen sagen zu Ende, was sie begonnen haben. Von mehreren Lautsprechern fängt ein schneller, der noch auf den langsamsten wartet, gar nicht erst an.
- **Ein Spruch folgt den Punkten im selben Ton,** weil er sonst noch einmal zwei Sekunden später käme. Der nächste Dart beendet ihn auf einem Lautsprecher, der aufhören kann; auf den anderen spricht der Caller ihn zu Ende. Solange niemand wirft, wartet die nächste Ansage, etwa „du brauchst 40“, hinter ihm. Je später dein Lautsprecher dran ist, desto öfter landet ein Dart vor dieser Ansage: Fehlt sie dir, stell bei **Wie oft** weniger Sprüche ein. Nur wo vor dem Spruch noch länger etwas anderes zu sagen ist, tritt sie an seine Stelle, auf jedem Lautsprecher außer einem von Music Assistant, das eins nach dem anderen spielt. Das 👎 erscheint auf jedem Bildschirm des Boards, auf dem der Caller an ist, sobald der Spruch zu hören ist.
- **Auch die [Hausregeln](scoreboard.de.md#hausregeln) folgen den Punkten im selben Ton,** eine nach der anderen. Die nächsten Punkte treten an ihre Stelle, und ebenso das Herz vor einem Dart, der gewinnen kann, und jede Ansage eines anderen Boards am selben Lautsprecher. Nur Music Assistant spielt eins nach dem anderen: Ein Lautsprecher dort bekommt die Regeln, die etwa zwölf Sekunden nach ihrer Aufnahme zu Ende sind, oder sechzehn nach einem Leg. Das passt für die meisten, aber wer schneller wirft, hört die nächsten Punkte zu spät. Eine Regel in eurer eigenen Stimme von mehr als zehn Sekunden ist dort fast nie zu hören. Die Anzeigetafel zeigt jede Regel.
- **Auch der Einmarsch kommt von dort,** jeder Spieler in einem eigenen Ton: der Satz über ihn, der Trommelwirbel, der Name, der Schlag der Band und das Publikum. Den Marsch gibt es dort nicht, weil ein Lautsprecher nichts spielt, das sich wiederholt, bis jemand ausgeredet hat. Jeder Ton kommt wieder so spät wie der erste, bei einem langsamen Lautsprecher ist es vor dem nächsten Spieler also kurz still. Der erste Dart beendet ihn, auf einem Lautsprecher, der anhalten kann, sofort und auf den anderen nach dem Namen, den sie begonnen haben; der nächste Ton nimmt dann den Platz des Publikums hinter diesem Namen ein, nur bei Music Assistant nicht. Ein Bot, der anfängt, wartet alles ab.
- **Auch ein [Geburtstag](scoreboard.de.md#ein-geburtstag) ist ein einziger Ton:** was der Moderator sagt und dahinter das Lied der Band. Der nächste Ton wartet, bis das Lied zu Ende ist, und der erste Dart beendet es auf einem Lautsprecher, der aufhören kann. Bei Sonos, ESPHome und Squeezebox spielt das Lied nach diesem Dart weiter, bis der nächste Ton seinen Platz nimmt. Music Assistant bekommt nur die Worte, ohne das Lied, denn dort kommt eins nach dem anderen, und wer schnell wirft, müsste auf die Band warten.
- **Der Sieg ist ein einziger Ton:** Der Schlag, „Game shot, und das Match!“, das Publikum, der Name und die Band kommen zusammen aus dem Lautsprecher, bis zu 17 Sekunden lang. Das nächste Match tritt an die Stelle der Band, nur nicht bei Music Assistant: Dort spielt sie erst zu Ende. Eine Korrektur des letzten Darts beendet sie auf einem Lautsprecher, der aufhören kann. Ein Film oder ein Skin mit eigenem Ton tritt an seine Stelle, wie am Bildschirm.
- **Die Stille gehört dazu.** Die Pause vor „Game on!“ und vor der letzten Zahl gibt es auch auf einem Lautsprecher: Er kommt ohnehin später, und HomeDarts ergänzt nur, was noch fehlt.
- **[Sätze mit euren Namen am Stück](scoreboard.de.md#sätze-mit-euren-namen-am-stück)** kommen auch aus einem Lautsprecher. Eine Ansage wartet nie auf einen. Spricht deine Sprachausgabe ihn noch, kommen erst die Ansage und ihr Publikum, und der Satz folgt von selbst. Einer, vor dem nichts zu sagen ist, wartet auf die Sprachausgabe, höchstens gut zwei Sekunden.
- **Der [Abend als Sportbericht](scoreboard.de.md#der-abend-als-sportbericht)** kommt von dort, wenn jemand an der Anzeigetafel auf **Anhören** tippt, als ein einziger Ton von etwa einer Minute, mit Band und Publikum. Ein Dart beendet ihn auf einem Lautsprecher, der aufhören kann. In den Ruhezeiten schweigt er wie alles andere, und mit [`homedarts.play_report`](entities.de.md#den-sportbericht-abspielen-homedartsplay_report) spielt ihn eine Automation ab.
- **Bilder warten auf den Ton.** Ein Film oder der große Moment eines Skins beginnt um so viel später, wie der Lautsprecher zu spät ist. So kommen beide zusammen. Ist der Lautsprecher noch beschäftigt, wartet der Film höchstens 1,5 Sekunden länger und zusammen höchstens vier. Dann beginnt er sofort, mit seinem Ton aus dem Bildschirm, wo der an ist. Genauso ist es, wenn der Lautsprecher den Ton nicht bekommen kann. Das Spiel hält das nie auf, und der nächste Dart beendet den Film.
- **Das [Herz](films.de.md#herzschlag-vor-dem-letzten-dart) schlägt dreimal** hinter „du brauchst 40“ und dem Weg, im selben Klang, und hört dann von selbst auf: Eines, das weiterschlägt, täte das nach dem Dart noch so lange, wie der Lautsprecher hinterher ist. Der nächste Dart beendet es, und ebenso die Ansage eines anderen Boards am selben Lautsprecher. Bis zum ersten Dart schlägt der Rand des Bildschirms ohne Ton, und danach kommt das Herz von dort. Von Anfang an bleibt es am Bildschirm, wo sich ein Lautsprecher nicht anhalten lässt, wie die von Sonos, ESPHome, Squeezebox und Music Assistant, wo er belegt war oder nichts gespielt hat, dann an jedem Bildschirm des Boards, und wo die [Musik eines Skins](skins.de.md#musik) spielt, denn sie hat ihren eigenen Herzschlag.
- **Der Bot hört nur, was zu Ende ist, bevor er wirft,** zwei Sekunden, nachdem er an der Reihe ist, oder so, wie du es einstellst. Auf einem langsamen Lautsprecher wird aus „Elias, du brauchst 68“ nur „68“, und wo auch das zu spät käme, sagt es ein Bildschirm mit Ton, oder niemand. Genauso ist es damit, [wer als Nächstes wirft](scoreboard.de.md#der-caller). Alle anderen hören alles wie immer.
- **Manches bleibt am Bildschirm,** weil es aus einem Lautsprecher im falschen Moment käme: die Treffer und die endlosen Klänge eines Skins und die Melodien der [Party-Späße](tricks.de.md). Auch die Musik im letzten Drittel eines Matches bleibt dort: Sie muss vor dem Dart abbrechen, der gewinnen kann, und täte das erst Sekunden danach. Und wo der Moderator aus einem Lautsprecher spricht, gibt es [keinen Einmarsch](scoreboard.de.md#vor-dem-match-der-einmarsch): Der erste Dart könnte ihn nicht rechtzeitig beenden. Das Match beginnt damit, wer spielt, und mit „Game on!“.

Mit *Nur die Ansagen* bekommen die Lautsprecher die Worte, und Publikum, Band, Filme und Skins bleiben am Bildschirm, wo dessen Ton an ist. Publikum und Band setzen dort dann ein, wenn der Lautsprecher so weit ist, und gar nicht bei einem Leg oder Match, das doch keins war, oder wenn jemand den Caller ausgeschaltet hat.

## Welcher Lautsprecher passt

- **Du willst jeden Dart hören:** ein Lautsprecher mit ESPHome oder einer am Kabel des Computers von Home Assistant. Oder du lässt die einzelnen Darts beim Tablet und den Rest beim Lautsprecher.
- **Du hast einen HomePod:** Er ist gut für die Punkte einer Aufnahme, das Publikum, die Legs und das Match, denn in diesen zwei Sekunden wirft niemand. Lass ein Tablet am Board jeden einzelnen Dart sagen: Tippe dort zweimal auf **Menü → Caller**, aus und wieder an. Der zweite Tipp schaltet auch den Ton des Tablets ein.
- **Du hast eine Bluetooth-Box am Computer von Home Assistant:** Ist sie dort schon ein Mediaplayer, dann wähle den. Wenn nicht, ist es etwas Arbeit: Home Assistant hat noch keine Seite, die eine Bluetooth-Box koppelt. Viele koppeln sie im Terminal mit `bluetoothctl` und spielen über die App **VLC** oder **MPD** aus dem App-Store von Home Assistant; der Weg hängt vom Computer ab, und das [Forum](https://community.home-assistant.io/t/bluetooth-speaker-as-media-player/194673) kennt ihn. Viele Bluetooth-Boxen schlafen nach einigen Minuten Stille ein und verschlucken beim Aufwachen das erste Wort.
- **Du hast einen Chromecast am Fernseher:** Wähle den Mediaplayer eines *Lautsprechers*, nicht den Chromecast, der die Anzeigetafel zeigt. Ein Chromecast macht nur eine Sache: Ein Ton auf ihm nähme den Platz der Anzeigetafel ein.

## Stimme, Lautstärke und Ruhezeit

- **Stimme:** die [aufgenommene Stimme](scoreboard.de.md#eine-bessere-stimme) oder das [Voice-Pack](scoreboard.de.md#voice-packs), das du darüber gewählt hast. Eine Stimme, die HomeDarts mit einer Sprachausgabe zu Hause aufgenommen hat, fragt dieselbe nach allem, was ihr fehlt, etwa einem neuen Namen. *Stimme für alles, was der aufgenommenen fehlt* nennt eine Sprachausgabe für jedes Wort ohne Aufnahme: für einen Namen mitten im Satz und damit auch dafür, wer beginnt und wer führt. Eine Stimme ohne Namen lässt beides sonst weg. Beim ersten Mal braucht die Sprachausgabe für einen Namen vielleicht zu lange: Dann kommt die Ansage ohne ihn, etwa nur „Game on!“, und die nächste hat ihn. Ist die Sprachausgabe nicht zu erreichen, gehen die Ansagen ohne Namen weiter, und höchstens eine davon wartet. Antwortet sie wieder, sind die Namen innerhalb von fünf Minuten von selbst zurück. Bei einer, die Geld kosten kann, steht es dabei, und HomeDarts nimmt nie von selbst eine. Was sie hier sagt, zählt zu ihrem [Limit im Monat](scoreboard.de.md#elevenlabs), oder zu 500 Zeichen im Monat, wo niemand eins gesetzt hat. Danach sagt der Caller nur noch, was aufgenommen ist.
- **Die Stimme von ElevenLabs hört vielleicht auf.** Hast du dort ElevenLabs gewählt, dann spricht Home Assistant mit der Stimme aus den Optionen seiner Integration, und wenn niemand sie geändert hat, ist das die erste deines Kontos nach dem Alphabet. In einem Konto aus der Zeit vor März 2026 ist das oft eine der [Standardstimmen](scoreboard.de.md#elevenlabs), die ElevenLabs am 31. Dezember 2026 abschaltet. Das sagen die Einstellungen und ein Hinweis in den [Reparaturen](troubleshooting.de.md#reparaturen), beide mit der Stimme, die ElevenLabs als Ersatz vorschlägt. Wähle eine andere unter **Einstellungen → Geräte & Dienste → ElevenLabs**, in den Optionen: HomeDarts ändert sie nicht. HomeDarts lässt die Lautsprecher an diesem Tag auch nicht verstummen. Es fragt weiter nach der Stimme, bis ElevenLabs sie verweigert, und sagt dann auch das. Von da an fragt es höchstens einmal in der Stunde, ob sie wieder da ist, mit einem einzigen Zeichen, weil jede Frage zum Limit zählt. Eine andere Stimme in den Optionen spricht sofort, auch Namen, die schon die vorige gesagt hat.
- **Wie laut:** so laut, wie der Lautsprecher ist, oder mit einem eigenen Wert für die Ansagen. Sonos, Music Assistant und Squeezebox spielen die Ansagen in dieser Lautstärke und die Musik in ihrer. ESPHome kennt keine Lautstärke für eine einzelne Ansage, deshalb sagt ein Lautsprecher mit ESPHome immer so laut an, wie er selbst eingestellt ist. Jeder andere Lautsprecher wird auf die Lautstärke der Ansagen gestellt und wieder zurück, sobald eine halbe Minute lang niemand etwas gesagt hat, auch wenn Home Assistant dazwischen neu startet.
- **Deine Hand hat Vorrang.** Drehst du an einem solchen Lautsprecher, während der Caller ihn hat, bleibt er so, wie du ihn gestellt hast, bis eine halbe Minute lang niemand etwas gesagt hat. Ein Lautsprecher, der Home Assistant nicht verrät, wie laut er ist, bleibt so laut, wie er ist, und eine Gruppe, die jemand in Home Assistant angelegt hat, auch.
- **Ruhezeit:** Dann kommt nichts aus den Lautsprechern, etwa von 22:00 bis 08:00 Uhr. **Nachts sind die Bildschirme leiser und blitzen nicht** gehört dazu: Dann spricht der Caller auf jedem Bildschirm des Boards halb so laut, Musik und Effekte sind noch leiser, es gibt weder Konfetti noch Filme, und ein Leuchten ist nur schwach. Die Punkte bleiben so hell wie immer. Ohne Lautsprecher gibt es die Ruhezeit nur für die Bildschirme. Hattest du schon eine Ruhezeit, bevor es diese Wahl gab, ist sie aus, und du schaltest sie selbst ein.

## Deine Musik

| Lautsprecher | Was mit der Musik passiert, während der Caller spricht |
| --- | --- |
| Sonos, Music Assistant, ESPHome, Squeezebox | Sie wird leiser und geht von selbst weiter |
| Google Cast, MPD, DLNA, mit einem Radiosender oder Dateien aus Home Assistant | Sie hört auf. Sobald eine halbe Minute lang niemand etwas gesagt hat, startet HomeDarts sie wieder, ein Musikstück an seiner Stelle, wo der Lautsprecher das kann. Machst du dazwischen etwas anderes an, bleibt das |
| Dieselben, mit einer App wie Spotify | Sie hört auf und kommt nicht wieder: Die App spielt sie, und Home Assistant hat keine Adresse, um sie neu zu starten |
| HomePod, Apple TV, VLC | Sie hört auf und kommt nicht wieder, denn sie verraten Home Assistant nicht, was sie spielen |
| Eine Gruppe, die jemand in Home Assistant angelegt hat | Wie bei den Lautsprechern darin, aber was aufhört, kommt nicht wieder, auch kein Radiosender: Die Gruppe verrät nicht, was sie spielen. Wähle ihre Lautsprecher lieber einzeln |

Für Musik einen ganzen Abend lang nimm einen aus der ersten Zeile, oder einen Lautsprecher nur für den Caller.

## Mehrere Bildschirme, Boards und Lautsprecher

- **Mehrere Bildschirme eines Boards:** Einer von ihnen führt und sagt, was die Lautsprecher spielen: einer, den jemand sieht, vor einem im Hintergrund, und von diesen einer mit aufgenommener Stimme. Wird er geschlossen, übernimmt der nächste. Alle schweigen zu dem, was aus den Lautsprechern kommt.
- **Die [Musik eines Skins](skins.de.md#musik) bleibt an den Bildschirmen,** weil sie dem Spiel im Takt folgt, und wird leise, während die Lautsprecher etwas sagen. Jeder Bildschirm mit Ton spielt seine eigene: Lass einen von ihnen die Musik haben und schalte sie an den anderen aus, auf der Seite [Ton & Show](scoreboard.de.md#ton-und-show). Ein Bildschirm ohne einen solchen Skin gibt dem Sieger die Band von HomeDarts aus den Lautsprechern, über die Musik des anderen.
- **Mehrere Lautsprecher:** Der langsamste bestimmt, was von dort kommt. HomeDarts lässt ihn beginnen und die anderen folgen, sodass sie zusammen klingen, so genau, wie du sie gemessen hast. Für sauberen Klang in einem Raum nimm eine Gruppe des Herstellers, etwa ein Stereopaar.
- **Mehrere Boards an einem Lautsprecher:** Sie sprechen nacheinander, und eine [Hausregel](scoreboard.de.md#hausregeln) des einen endet für eine Ansage des anderen, außer das Publikum oder die Band dahinter spielt noch länger. Während die Band des einen Boards spielt, sagt der Bildschirm des anderen seine Ansagen selbst, wenn sein Ton an ist. Ohne einen solchen fällt weg, was zu spät käme.

## Lautsprecher oder Blueprint?

Der [Dart caller und der Practice caller](automations.de.md#welcher-caller) sprechen auch auf Lautsprechern, ohne eine offene Seite und auch bei einem Online-Match. Nimm den Blueprint, wo kein Bildschirm die Anzeigetafel zeigt, und die Lautsprecher der Anzeigetafel für eine Stimme mit Publikum und Filmen. Beide zusammen sagen alles doppelt: Die Einstellungen nennen eine Automation, die auf dem gewählten Lautsprecher schon spricht.

## Was ein Lautsprecher bekommt

Ein Lautsprecher kann sich nicht bei Home Assistant anmelden. Deshalb bekommt jeder Ton eine eigene Adresse mit einem zufälligen Namen aus 22 Zeichen. Sie gilt zwei Minuten, und nichts anderes geht damit auf. Wer in deinem Netz mitliest, könnte diesen einen Ton anhören, etwa „Alex, du brauchst 40“. Nichts verlässt dein Zuhause, außer du wählst eine Sprachausgabe im Internet oder einen Lautsprecher, der in der Cloud seines Herstellers lebt.

## Wenn etwas nicht stimmt

- **Der Lautsprecher bleibt stumm, auch beim Test:** Er muss Home Assistant in deinem Netz erreichen. Unter **Einstellungen → System → Netzwerk** muss die Adresse für das *lokale Netzwerk* eine sein, die der Lautsprecher öffnen kann: Eine einfache `http://`-Adresse mit der Nummer des Computers geht überall, ein Name wie `homeassistant.local` nicht bei jedem Lautsprecher. Das Protokoll von Home Assistant sagt, wenn ein Lautsprecher seinen Ton nie geholt hat.
- **Der Test geht, aber der Caller sagt nichts:** Ist die Anzeigetafel offen, ist der Lautsprecher auf ihrer Taste **Menü** nicht durchgestrichen, und ist gerade Ruhezeit? Ohne aufgenommene Stimme und ohne Sprachausgabe gibt es nur das Publikum; die Einstellungen sagen es in Rot.
- **Der Caller sagt keine Namen:** Die fertigen [Voice-Packs](scoreboard.de.md#voice-packs) von anderen haben meist keine, deshalb sagt der Caller „du brauchst 40“ ohne den Namen. Er sagt dann auch nicht, wer beginnt oder wer führt, und nach dem Matchgewinn fehlt der Sieger. Die Einstellungen der Stimme sagen es, direkt unter ihr. Hat Home Assistant eine Sprachausgabe, die die Namen sagen könnte, wählst du sie dort mit einem Tipp. Es ist dieselbe Wahl wie *Stimme für alles, was der aufgenommenen fehlt* bei den Lautsprechern. Oder nimm eine Stimme, die die Namen deiner Spieler lernt. Spielst du allein, lässt er deinen Namen dabei weg: Dann ist ja niemand anderes gemeint.
- **Einzelne Darts fehlen:** Der Lautsprecher braucht länger als 0,7 Sekunden. Schalte den Ton eines Tablets am Board ein oder nimm einen schnelleren Lautsprecher.
- **Das erste Wort fehlt:** Der Lautsprecher hat geschlafen. HomeDarts setzt vor jede Ansage eine kurze Stille, aber manche Bluetooth-Boxen und Chromecasts brauchen länger. Stelle ihn so ein, dass er nicht einschläft, wenn er das kann.
- **Der Caller sagt nur einen Teil seiner Worte:** Die Sprachausgabe für die anderen hat vielleicht ihr Limit im Monat aufgebraucht. Das Protokoll von Home Assistant sagt es einmal. Oder ElevenLabs verweigert [die Stimme aus seinen Optionen](#stimme-lautstärke-und-ruhezeit): Dann sagen es die Einstellungen.
- **Der Lautsprecher setzt eine Minute aus:** Etwas ging schief, und auch ein zweiter Versuch gleich danach half nicht. So lange sagt ein Bildschirm mit Ton alles an, mit den Namen und den Filmen, und HomeDarts versucht es nach einer Minute wieder. Den Grund nennt das Protokoll von Home Assistant. Schau dort zuerst nach, wenn mitten im Spiel ein Handy übernimmt.
- **Das Tablet spricht auch:** Sein Ton ist an, deshalb sagt es, was vom Lautsprecher zu spät käme, etwa ein Überwerfen. Soll es still sein, dreh die Lautstärke des Tablets herunter: Dann hört niemand, was es sagt. Sollen auch das Überwerfen und die Filme vom Lautsprecher kommen, tippe am Tablet auf **Menü → Caller**, das schaltet den Caller aus, und dann auf einem anderen Gerät oder in einem anderen Browser, das schaltet ihn wieder ein. Das Tablet bleibt still, bis jemand den Caller dort einschaltet. Mit einem Handy geht es genauso.
- **Alles kommt doppelt:** Ein Blueprint spricht auch, oder ein Overlay in einem Stream im selben Raum.
