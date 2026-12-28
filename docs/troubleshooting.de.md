---
description: "Probleme von HomeDarts lösen: Einrichtung, Reparaturen, ein Board, das fehlt oder nicht aktualisiert, der Wechsel vom alten Namen, Autodarts 2 und Logs."
---

# Fehlerbehebung

[← Dokumentation](README.de.md) · [English](troubleshooting.md)

Fang mit der schnellen Prüfung an. Darunter stehen die Meldungen der Einrichtung, die Reparaturen, was beim Spielen schiefgehen kann, und wie du an die Logs für eine Fehlermeldung kommst.

**Auf dieser Seite:** [Schnelle Prüfung](#schnelle-prüfung) · [Einrichtung](#einrichtung) · [Reparaturen](#reparaturen) · [Betrieb](#betrieb) · [Von Autodarts 1.x auf 2.x](#von-autodarts-1x-auf-2x) · [Diagnose und Logs](#diagnose-und-logs)

## Schnelle Prüfung

1. **Läuft der Board Manager?** Öffne `http://<Board-IP>:3180` im Browser eines Geräts im selben Netzwerk. Board Manager 1 zeigt seine App; Board Manager 2 antwortet unter `http://<Board-IP>:3180/api/state`.
2. **Ist die Entität *Lokale Verbindung* an?** Wenn nicht, erreicht Home Assistant das Board nicht. Prüfe Adresse, Port und das Netzwerk dazwischen: VLANs, Firewall, Docker-Netzwerk.
3. **Ist die Entität *Echtzeitverbindung* an?** Wenn nicht, kommen Änderungen trotzdem alle 2 Sekunden an, nur nicht sofort. Siehe [Echtzeitverbindung](#keine-echtzeitaktualisierung).

## Einrichtung

- *Gib nur eine IP-Adresse oder einen Hostnamen ein.*: Der Text ist keine Adresse eines Boards, etwa wegen eines Leerzeichens darin oder `https://` davor. Trage die IP-Adresse oder den Hostnamen ein, oder füge die Adresse ein, die der Browser für den Board Manager zeigt und die mit `http://` beginnt.
- *Unter dieser Adresse antwortet kein Board Manager.*: Falsche Adresse oder falscher Port, der Board Manager läuft nicht, oder auf dem Port antwortet etwas anderes. Öffne die Adresse wie in Schritt 1 oben im Browser und berichtige sie im Formular, das deine Eingabe behält.
- *Das Board verweigert den Zugriff (HTTP 401 oder 403).*: Der Board Manager selbst braucht keine Anmeldung. Etwas vor Port 3180 blockiert Home Assistant, zum Beispiel ein Reverse Proxy, eine Firewall oder eine Anmeldeseite. Lass Home Assistant direkt auf das Board zugreifen oder trage die Adresse des Boards selbst ein.
- *Im Board Manager ist noch keine Board-ID eingerichtet.*: Das Board ist noch nicht bei Autodarts eingerichtet. Schließe die Einrichtung im Board Manager ab und versuche es erneut.
- *Es wurden keine neuen Boards automatisch gefunden.*: Die Suche findet nur Boards, die von deinem Internetanschluss aus registriert und noch nicht eingerichtet sind. Gib stattdessen die Adresse ein.
- *Die Board-Suche ist gerade nicht erreichbar.*: Der Suchdienst von Autodarts ist nicht erreichbar. Gib stattdessen die Adresse ein.
- *Dieses Autodarts-Board ist bereits eingerichtet.*: Das Board ist schon vorhanden. Über **Neu konfigurieren** änderst du seine Adresse.
- *Diese Adresse gehört zu einem anderen Board.*: **Neu konfigurieren** hat unter der neuen Adresse ein anderes Board gefunden. Trage die Adresse des Boards ein, zu dem dieser Eintrag gehört, oder füge das andere Board als neuen Eintrag hinzu.
- *Das im Netzwerk gemeldete Board antwortet nicht.*: Ein entdecktes Board hat unter der gemeldeten Adresse nicht geantwortet, etwa weil der Board Manager inzwischen gestoppt ist. Starte den Board Manager und füge das Board erneut hinzu oder gib seine Adresse ein.
- *Die Einrichtung dieses Boards läuft bereits.*: Eine andere Einrichtung desselben Boards ist offen, etwa weil sich das Board meldet, während du es einrichtest. Schließe diese Einrichtung ab oder brich sie ab. Ein entdecktes Board, das auf seine Bestätigung wartet, hält weder **Boards im Netzwerk suchen** noch **Board-Adresse eingeben** auf: Sobald das Board eingerichtet ist, verschwindet seine Karte unter den entdeckten Geräten.
- *Es gibt kein Board der Integration Autodarts mehr zum Übernehmen.*: Jedes Board, das unter dem früheren Namen von HomeDarts eingerichtet war, ist schon übernommen. HomeDarts übernimmt nur seine eigenen Boards, nicht die anderer Integrationen mit dem Namen Autodarts: Füge so ein Board als neues hinzu ([Umstieg von anderen Werkzeugen](coming-from.de.md)).
- **Das Board wird nicht automatisch gefunden:** Die automatische Erkennung braucht Board Manager 2 und mDNS im Netzwerk. Home Assistant in Docker braucht dafür `network_mode: host`; über VLAN-Grenzen hinweg funktioniert mDNS nur mit einem Repeater. Nutze sonst die Suche oder die Adresse.

## Reparaturen

Unter **Einstellungen → Reparaturen** kann Home Assistant diese Hinweise anzeigen:

- **Autodarts-Board-Adresse zeigt auf ein anderes Board:** Unter der eingerichteten Adresse antwortet ein Board mit anderer Board-ID, etwa nach vertauschten IP-Adressen. Die Entitäten bleiben nicht verfügbar, damit sie nie Daten eines fremden Boards zeigen. Öffne die Integration, wähle **Neu konfigurieren** und das richtige Board. Der Hinweis verschwindet dann von selbst.
- **Autodarts-Board kalibrieren:** Mindestens 20 % der letzten 100 Darts, bei mindestens 50 Darts insgesamt, mussten korrigiert werden, vom Board, auf der Anzeigetafel oder mit `homedarts.correct_dart`, siehe *Korrekturquote der Erkennung*. Zieh alle Darts, öffne den Hinweis und bestätige: Die Integration kalibriert alle Kameras und zählt wieder bei null. Der Hinweis verschwindet auch, sobald die Quote unter 10 % fällt. Er kommt auch, wenn eine Kalibrierung mit einem Fehler endete, und auf Board Manager 2, wenn das Board keine Kalibrierung meldet, siehe [unten](#das-board-meldet-ein-kalibrierungsproblem).
- **Board auf den neuen Autodarts Board Manager umstellen:** Das Board nutzt noch den klassischen Board Manager 1, den Autodarts abschalten wird. Installiere Board Manager 2 auf dem Board-PC; die Integration stellt sich selbst um, und der Hinweis verschwindet.
- **Autodarts-Board sieht ständig eine Hand:** Das Board meldet eine Hand, die sich nicht bewegt, und erkennt keine Darts, siehe [unten](#keine-darts-weil-das-board-eine-hand-sieht). Bestätige den Hinweis, um die Erkennung neu zu starten.
- **Autodarts-Board unter neuer Adresse gefunden:** Das Board antwortet unter seiner eingestellten Adresse nicht mehr mit seiner Board-ID, aber unter einer anderen, unter der Board Manager 2 es angekündigt hat (mDNS), etwa nach einer DHCP-Änderung. Öffne den Hinweis und bestätige nur, wenn es dein Board ist: Die Integration prüft die Adresse noch einmal, wechselt zu ihr und lädt neu. Entitäten, Training und Einstellungen bleiben erhalten. Siehe [Adresswechsel](how-it-works.de.md#adresswechsel).
- **Autodarts-Board verweigert den Zugriff:** Das Board antwortet mit HTTP 401 oder 403. Der Board Manager braucht keine Anmeldung, also blockiert ein Reverse Proxy, eine Firewall oder eine Anmeldung vor Port 3180 Home Assistant. Lass Home Assistant auf das Board zugreifen; der Hinweis verschwindet beim nächsten erfolgreichen Lesen.
- **Autodarts-Board antwortet in einem unbekannten Format:** Eine nötige Abfrage (Zustand, Einstellungen oder `/api/system`) hat dreimal hintereinander in einem Format geantwortet, das diese Version nicht versteht, meist nach einem Board-Manager-Update. Aktualisiere die Integration. Bleibt der Hinweis, [melde ihn](#fehler-melden) mit den Diagnosedaten; das Protokoll nennt die betroffenen Abfragen.
- **Ein Backup von … ist vorhanden:** Ein Board wurde mit derselben Board-ID und noch ohne gespeicherte Daten wieder hinzugefügt, und es gibt ein Backup davon, etwa das beim Löschen geschriebene. Der Hinweis fragt zuerst: **Backup wiederherstellen** lädt das Board nach deiner Bestätigung mit dem Backup neu und ersetzt, was es seit dem Hinzufügen gespeichert hat, das es vorher sichert; **Neuanfang behalten** ändert nichts. Siehe [Backups](statistics.de.md#backups).
- **Ein Backup von … ist für … vorhanden:** Dasselbe für eine [Dartscheibe ohne Autodarts](installation.de.md#4-eine-dartscheibe-ohne-autodarts), die mit jeder Einrichtung eine neue Board-ID bekommt: Das Backup ist das neueste mit Spielerdaten einer gelöschten Dartscheibe ohne Autodarts, benannt nach ihr. **Backup wiederherstellen** macht außerdem ihre Backups zu denen des neuen Boards; **Neuanfang behalten** ändert nichts.
- **Blueprint nicht aktualisiert: …:** Du hast einen Blueprint von HomeDarts geändert oder aus einem neueren Stand des Repositorys importiert, deshalb hat das Update der Integration deine Datei so gelassen. Der Hinweis fragt zuerst: **Meine Datei ersetzen** übernimmt nach deiner Bestätigung die Version der Integration, und die Automationen aus dem Blueprint behalten ihre Einstellungen und werden neu geladen; **Meine Datei behalten** ändert nichts. Ändert ein späteres Release den Blueprint, fragt er erneut. Siehe [Updates der Blueprints](automations.de.md#updates-der-blueprints).
- **Das HomeDarts-Board … blockiert die Übernahme des Autodarts-Boards …:** Ein Board wurde neu eingerichtet, während die Integration unter ihrem alten Namen es noch hält, deshalb kann der Wechsel zu HomeDarts das alte Board nicht übernehmen. Der Hinweis fragt zuerst: **Board übernehmen** löscht nach deiner Bestätigung das neue Board, dessen Aufzeichnungen als Sicherung erhalten bleiben, und übernimmt das alte mit seinen Entitäten, Statistiken und seinem Training; **Beide lassen** ändert nichts. Siehe [den neuen Namen](new-name.de.md#fragen).
- **Einige Automationen, Skripte oder Dashboards nutzen noch den alten Namen:** HomeDarts hat deine Boards übernommen, aber die aufgeführten Automationen, Skripte und YAML-Dashboards rufen noch Aktionen wie `autodarts.start_game` auf oder nutzen Karten wie `custom:autodarts-card`. Ersetze in ihren Aktionen `autodarts.` durch `homedarts.` und in den Typen ihrer Karten `custom:autodarts` durch `custom:homedarts`. Bei jedem Start von Home Assistant sieht die Reparatur erneut nach und verschwindet, sobald nichts mehr übrig ist. Siehe [Automationen laufen nach dem Wechsel nicht mehr](#automationen-laufen-nach-dem-wechsel-zu-homedarts-nicht-mehr).
- **Eine Stimme von … wird ohne Limit aufgenommen:** Eine Automation oder ein Skript nimmt ein Voice-Pack mit einer Engine auf, deren Anbieter etwas verlangen kann, und niemand hat gesagt, wie viel es sein darf. Setz das Feld `limit` von [`homedarts.generate_voice_pack`](entities.de.md#ein-voice-pack-aufnehmen-homedartsgenerate_voice_pack) oder ein Limit neben der Stimme in den [Einstellungen des Callers](scoreboard.de.md#elevenlabs). Der Hinweis verschwindet von selbst.
- **Die Stimme … gibt es bei ElevenLabs nicht mehr** und **ElevenLabs verweigert die Stimme …:** Eine Stimme, die auf einem deiner Dashboards, über die Seite [Ton & Show](scoreboard.de.md#ton-und-show) auf allen Bildschirmen eines Boards oder in einer Automation oder einem Skript spricht, wurde mit einer Stimme aufgenommen, die ElevenLabs nicht mehr hat oder dein Konto nicht benutzen lässt. Der Caller spricht mit allem weiter, was aufgenommen ist, lernt aber keine neuen Namen, Ansagen und Sätze. Der Hinweis nennt, wo die Stimme spricht: Nimm eine andere auf und wähle sie dort, oder tippe in den [Einstellungen des Callers](scoreboard.de.md#elevenlabs) neben der Stimme auf **Noch einmal versuchen**, wenn du dein Abo geändert hast. Der Hinweis verschwindet von selbst, sobald dort eine andere Stimme spricht oder diese wieder geht.
- **ElevenLabs schaltet die Stimme … am 31. Dezember 2026 ab:** Dasselbe für eine Stimme, die mit einer der Standardstimmen von ElevenLabs aufgenommen wurde, vor diesem Tag. Nimm bis dahin auf, was noch fehlt, auch die Namen von Leuten, die irgendwann mitspielen könnten. Der Hinweis verschwindet von selbst, sobald dort eine andere Stimme spricht, und nach diesem Tag steht an seiner Stelle **ElevenLabs hat die Stimme … abgeschaltet**: Der Caller spricht mit allem weiter, was aufgenommen ist, und HomeDarts fragt von selbst nichts mehr mit ihr an, weil ElevenLabs vielleicht mit einer anderen Stimme antwortet.
- **ElevenLabs hat die Stimme … nur noch bis …:** Wer die Stimme aus der Bibliothek teilt, mit der deine aufgenommen wurde, nimmt sie zurück. Nimm bis zu diesem Tag auf, was noch fehlt, auch die Namen von Leuten, die irgendwann mitspielen könnten. Alles Aufgenommene spricht danach weiter. Der Hinweis verschwindet von selbst, sobald dort eine andere Stimme spricht.
- **ElevenLabs schaltet …, die Stimme deiner Lautsprecher, am 31. Dezember 2026 ab**, **ElevenLabs hat …, die Stimme deiner Lautsprecher, nur noch bis …** und **ElevenLabs verweigert …, die Stimme deiner Lautsprecher:** Was keine Aufnahme hat, etwa ein neuer Name, kommt aus deinen [Lautsprechern](speakers.de.md#stimme-lautstärke-und-ruhezeit) mit der Stimme, die in Home Assistant in den Optionen von ElevenLabs steht. Die endet an diesem Tag, weil sie eine Standardstimme ist oder weil jemand, der sie teilt, sie zurücknimmt, oder ElevenLabs verweigert sie schon, etwa ohne bezahltes Abo. Folge dem Link im Hinweis zu diesen Optionen und wähle eine andere Stimme. Der Hinweis nennt die, die ElevenLabs als Ersatz vorschlägt, oder führt zu der Seite mit allen. Er verschwindet von selbst, sobald du gewählt hast. Nach dem 31. Dezember fragt HomeDarts weiter nach der Stimme, und einen Hinweis gibt es erst wieder, wenn ElevenLabs sie verweigert.
- **Home Assistant neu starten, um den Wechsel zu HomeDarts abzuschließen:** Die Übernahme hat die Dateien der Integration unter ihrem früheren Namen entfernt; geladen bleibt sie bis zum Neustart von Home Assistant. Öffne den Hinweis und bestätige den Neustart.

**Neuanfang behalten**, **Meine Datei behalten** und **Beide lassen** legen ihren Hinweis zu den ignorierten Reparaturen, die das Menü ⋮ unter **Einstellungen → Reparaturen** zeigt. Für einen Hinweis, der einen eigenen Dialog öffnet, bietet Home Assistant kein **Ignorieren**, deshalb räumen diese Optionen ihn weg. Öffnest du ihn bei den ignorierten Reparaturen, fragt er erneut, sodass du später noch wiederherstellen, ersetzen oder übernehmen kannst.

## Betrieb

### Entitäten sind nicht verfügbar

- **Alle Board-Entitäten:** Der Board Manager hat dreimal hintereinander nicht geantwortet; ein oder zwei verpasste Lesevorgänge, also wenige Sekunden, behalten die letzten Werte. Sobald das Board wieder da ist, erholen sich die Entitäten innerhalb von Sekunden. Training, Übungsspiel, persönliche Bestleistungen und die Board-Ereignisse bleiben verfügbar, auch wenn das Board beim Start von Home Assistant ausgeschaltet ist.
- **Nur Einstellungen und Kameras, der Rest funktioniert:** Das Board hat seine Konfiguration noch nicht gemeldet. Das erledigt sich beim nächsten Lesen, spätestens nach 30 Sekunden.
- **Nach einem Board-Manager-Update:** Beim Wechsel der Generation lädt sich die Integration neu. Warte ein paar Sekunden.

### Meldungen am Eintrag des Boards

**Einstellungen → Geräte & Dienste → HomeDarts for Autodarts** zeigt, warum ein Board nicht geladen ist oder seine Entitäten nicht verfügbar sind:

- *Der Board Manager antwortet nicht.*: Das Board ist offline oder nicht erreichbar. Prüfe, ob Board-PC und Board Manager laufen; die Entitäten erholen sich von selbst.
- *Gib die lokale Adresse des Board Managers ein: Öffne das Menü dieses Eintrags und wähle Neu konfigurieren.*: Der Eintrag hat keine lokale Adresse, etwa ein alter Cloud-Eintrag. Öffne das Menü des Eintrags (⋮) → **Neu konfigurieren** und trage die Adresse ein.
- *Der Board Manager antwortet in einem Format, das diese Version der Integration nicht versteht.*: Meist nach einem Board-Manager-Update. Aktualisiere die Integration; siehe **Autodarts-Board antwortet in einem unbekannten Format** unter [Reparaturen](#reparaturen).
- *Der Board Manager verweigert den Zugriff.*: Siehe **Autodarts-Board verweigert den Zugriff** unter [Reparaturen](#reparaturen).
- *Das gespeicherte Training dieses Boards stammt aus einer neueren Version der Integration.*: Die Integration wurde auf eine ältere Version zurückgesetzt, nachdem eine neuere Training, Übungsspiel und Statistik gespeichert hatte. Installiere diese Version wieder oder stelle ein Backup von Home Assistant von vor dem Update wieder her. Bis dahin lädt das Board nicht, und die gespeicherten Daten bleiben unverändert.
- *Das gespeicherte Training dieses Boards kann gerade nicht gelesen werden.*: Home Assistant konnte seinen Ordner `.storage` nicht lesen, etwa weil der Speicher voll ist oder sich die Berechtigungen geändert haben. Prüfe den freien Speicher und die Berechtigungen von `.storage`; Home Assistant versucht es von selbst erneut und überschreibt bis dahin nichts.
- *Das gespeicherte Training dieses Boards kann nicht wiederhergestellt werden.*: Die gespeicherten Daten passen nicht zu dem, was diese Version erwartet. [Melde einen Fehler](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/new/choose) mit dem Protokoll und den Diagnosedaten; die gespeicherten Daten bleiben unverändert.

### Eine Aktion schlägt fehl

- *Das Board hat die Aktion nicht angenommen.*: Das Board hat den Befehl abgelehnt oder nicht geantwortet. Prüfe die Verbindung und versuche es erneut.
- *Dieses Board unterstützt die Aktion nicht.*: Der Board Manager kennt diesen Befehl nicht, zum Beispiel die Kamerastreams bei Board Manager 1.
- *Der Board Manager verweigert den Zugriff.*: Siehe **Autodarts-Board verweigert den Zugriff** unter [Reparaturen](#reparaturen).
- *Es ist kein Autodarts-Board mit lokaler Verbindung geladen.*: Jede `homedarts`-Aktion braucht ein lokal verbundenes, geladenes Board. Prüfe den Eintrag unter **Einstellungen → Geräte & Dienste**.
- **Home Assistant meldet, dass du dazu nicht berechtigt bist (*Unauthorized*):** `homedarts.delete_player`, `homedarts.rename_player`, `homedarts.export`, `homedarts.backup`, `homedarts.restore`, `homedarts.link_player` und `homedarts.unlink_player` löschen die Daten der Spieler, schreiben sie heraus oder ersetzen sie, und `homedarts.save_highlight`, `homedarts.generate_voice_pack` und `homedarts.delete_voice_pack` schreiben oder löschen Dateien, deshalb dürfen nur Administratoren sie ausführen, etwa nicht der Benutzer des Bildschirms am Board. Automationen führen sie auch aus.
- *Es sind mehrere Autodarts-Boards eingerichtet. Wähle das Board.*: Bei mehreren Boards wählst du das Board in der Aktion, in YAML im Feld `config_entry_id`.
- **Home Assistant meldet, dass der Konfigurationseintrag nicht gefunden wurde, zu einer anderen Integration gehört oder nicht geladen ist:** Das in der Aktion gewählte Board wurde gelöscht, ist ein Eintrag einer anderen Integration oder ist nicht geladen. Wähle das Board neu; lädt ein Board nicht, steht der Grund an seinem Eintrag.
- *… steht mehrfach in der Spielerliste.*: Jeder Spieler braucht einen eigenen Namen. Spieler ohne Namen dürfen mehrfach vorkommen.
- *Ein Spielername darf keine geschweiften Klammern, kein Prozentzeichen, keine Raute (#) und keine Steuerzeichen enthalten.*: Home Assistant würde diese Zeichen als Beginn einer Vorlage lesen. Lass `{`, `}`, `%`, `#` und Steuerzeichen weg.
- *Killer braucht mindestens zwei Spieler.*: Nenne in der Aktion zwei bis acht Spieler oder stelle *Übungsspiel Spielerzahl* auf 2 oder mehr.
- *Es gibt kein Spielerprofil mit dem Namen …*: Prüfe die Schreibweise; Groß- und Kleinschreibung spielen keine Rolle. Der Sensor *Spielerprofile* listet alle Profile.
- *Es gibt keine Person … in Home Assistant.*: `homedarts.link_player` braucht eine Personen-Entität, etwa `person.alex`. Lege die Person zuerst unter **Einstellungen → Personen** an.
- *Teams brauchen vier Spieler: Spieler 1 und 3 gegen Spieler 2 und 4.*: Nenne vier Spieler oder stelle *Übungsspiel Spielerzahl* auf 4.
- *Teams spielen X01 und die Cricket-Spiele.*: Schalte *Teams* für Party- und Trainingsspiele aus.
- *Startpunkte sind 0 (die des Spiels) oder 2 bis 1001.*: Korrigiere `start_scores` in der Aktion oder die Einstellung *Übungsspiel Startpunkte Spieler N*.
- *Die Startpunkte nennen … Werte, es spielen aber nur … Spieler.*: `start_scores` hat höchstens einen Wert pro Spieler, in Wurfreihenfolge; mit dem Bot zählt auch sein Platz. Lass die überzähligen Werte weg.
- *Startpunkte von 3 lassen sich mit Double- oder Master-In und Double- oder Master-Out nicht auschecken, …*: Die einzigen Darts, die eröffnen, D1 und T1, lassen 1 übrig oder enden auf einem Triple. Wähle andere Startpunkte oder andere In- und Out-Modi: Nur Master-In mit Master-Out kann sie gewinnen.
- *… ist kein Feld des Boards.*: `segment` von `homedarts.correct_dart` und `homedarts.throw_dart` nimmt S1 bis S20, D1 bis D20, T1 bis T20, 25 für das äußere Bull, BULL für das Bullseye oder MISS.
- *Nenne das Feld mit segment oder die Stelle des Darts mit x und y.*: `homedarts.correct_dart` und `homedarts.throw_dart` brauchen das Feld, die Position oder beides.
- *Gib die Position mit x und y an …*: Eine Position braucht `x` und `y`, beide von -3 bis 3: 0 ist die Mitte, 1 der äußere Rand des Doppelrings, und `y` zeigt zur 20.
- *Die angegebene Position liegt in …, nicht in …*: Das Feld ergibt sich aus der Position. Lass `segment` weg oder gib das Feld an dieser Stelle an.
- *Die aktuelle Aufnahme hat keinen Dart …*: `homedarts.correct_dart` und `homedarts.remove_dart` nehmen Dart 1, 2 oder 3 der aktuellen Aufnahme, sobald er im Board steckt. Eine Aufnahme, deren Darts gezogen sind, holst du mit `homedarts.undo_visit` zurück.
- *Die Darts des Bots lassen sich weder korrigieren noch löschen.*: Sie kommen von Home Assistant, nicht vom Board. Korrigieren und löschen lassen sich nur die Darts eines Spielers.
- *Eine Aufnahme, die als Punktzahl eingegeben wurde, hat keine einzelnen Darts zum Löschen. …*: Nimm die Aufnahme mit `homedarts.undo_visit` zurück und gib ihre Punkte neu ein.
- *Aus der aktuellen Aufnahme hat niemand einen Dart gelöscht.*: `homedarts.bring_back_dart` holt einen Dart zurück, bis seine Aufnahme endet. Danach nimmt `homedarts.undo_visit` die Aufnahme zurück, ohne den gelöschten Dart.
- *Die manuelle Eingabe ist aus.*: `homedarts.throw_dart` nimmt Darts nur an, solange der Schalter *Übungsspiel manuelle Eingabe* an ist. Schalte ihn zuerst ein.
- *Der Bot ist am Board.*: Der Bot wirft gerade seine Aufnahme. Warte sie ab oder beende sie mit `homedarts.next_player`.
- *Die Aufnahme hat schon drei Darts.*: Gib mit `homedarts.next_player` weiter oder zieh die Darts, bevor du den nächsten Dart eingibst.
- *Die Aufnahme hat keine Darts zum Beenden.*: Ohne Darts gibt `homedarts.next_player` nur weiter, wo ein Spieler aussetzen darf: in X01, den Cricket- und den Partyspielen, nicht aber in Trainingsspielen, beim Ausbullen und während bei Killer die Zahlen gewählt werden.
- *Es gibt keine Aufnahme zum Zurücknehmen.*: `homedarts.undo_visit` nimmt die letzte abgeschlossene Aufnahme zurück, solange die aktuelle Aufnahme keinen Dart hat und sich weder das Spiel noch die Trainingssession seitdem geändert haben. Zieh zuerst die Darts, oder lösche mit `homedarts.remove_dart`, was nicht zählt; die Darts der aktuellen Aufnahme korrigierst du mit `homedarts.correct_dart`.
- *Die Bot-Stärke ist 0 (kein Bot) oder ein 3-Dart-Average von 5 bis 120.*: Korrigiere `bot_level` in der Aktion oder die Einstellung *Übungsspiel Bot-Stärke*.
- *Der Exportordner … darf nicht versteckt sein, und Home Assistant muss dort Schreiben erlauben: …*: Lass den Ordner leer für `homedarts/exports` im Medienordner, oder wähle einen Ordner, der nicht mit einem Punkt beginnt, in `www`, in einem Medienordner oder in einem Ordner aus `allowlist_external_dirs`.
- *Der Export konnte nicht geschrieben werden: …*: Der Ordner ist nicht beschreibbar oder der Speicher voll; die Meldung nennt den Grund.
- *In der letzten Stunde wurden … Exporte geschrieben, mehr schreibt die Integration nicht.*: Die Integration schreibt nur eine begrenzte Zahl von Exporten pro Stunde. Versuche es später erneut.
- *Dieses Turnierformat braucht … bis … Spieler, nicht …*: Nenne so viele Spieler, wie das Format nimmt, jeden mit eigenem Namen: drei bis acht bei jeder gegen jeden, sechs bis 32 mit Gruppen, sonst drei bis 32.
- *… Spieler passen nicht in … Gruppen*: Wähle weniger Gruppen oder lass das Board sie wählen (*Turniergruppen* `0` für den Knopf *Turnier starten*), oder weniger Weiterkommende (*Turnier Weiter je Gruppe*), damit jede Gruppe drei bis acht Spieler hat und mehr, als weiterkommen.
- *Es läuft kein Turnier.*: *Nächstes Turniermatch* und *Turnier beenden* brauchen ein laufendes Turnier.
- *Es läuft bereits ein Turnier.*: Es läuft immer nur ein Turnier. Beende es, bevor du ein neues startest.
- *Das Turnier ist vorbei.*: Das Finale ist gespielt; *Nächstes Turniermatch* hat kein Match mehr. Beende das Turnier oder starte ein neues.
- *… spielt im Turnier mit.*: Einen Spieler des laufenden Turniers kannst du nicht umbenennen, zusammenführen oder löschen. Beende zuerst das Turnier.
- *… und … spielen beide im laufenden Match.*: Ein Spieler kann nicht zwei Plätze haben. Führe die beiden Profile zusammen, wenn das Match vorbei ist.
- *Das Turniermatch … gegen … läuft noch.*: *Nächstes Turniermatch* wartet auf die Pause zwischen zwei Matches. Spiel das Match zu Ende oder beende das Turnier.
- *Für dieses Board ist noch kein Match des Turniers bereit.*: Auf mehreren Boards wartet ein Board, bis ein anderes ein Ergebnis hat. Sein nächstes Match beginnt dann von selbst.
- *… spielt schon in einem Turnier.*: Ein Board spielt immer nur ein Turnier. Beende dieses oder lass das Board in `boards` weg.
- *Ein Sieg muss mehr Punkte bringen als eine Niederlage, …*: Korrigiere `win_points`, `draw_points` und `loss_points` oder die Einstellungen der Turnierpunkte: Ein Unentschieden zählt mindestens wie eine Niederlage und höchstens wie ein Sieg.
- *Es gibt keinen Trainingsplan namens …*: Nenne einen der vier Pläne der Integration mit seinem Schlüssel, etwa `warm_up`, oder einen eigenen mit seinem Namen.
- *Aus diesen Schritten wird kein Trainingsplan.*: Ein Plan hat ein bis zwölf Schritte, jeder ein Trainingsspiel mit höchstens einer Grenze; siehe [Trainingspläne](games.de.md#trainingspläne).
- *Die Punkte einer Aufnahme lassen sich eingeben, solange ein X01-Leg läuft; …*: In anderen Spielen und beim Ausbullen gibst du stattdessen die Darts der Aufnahme ein.
- *Keine Aufnahme ergibt … von … mit diesen Regeln und Darts.*: Prüfe die Punkte: 179 zum Beispiel ergeben keine drei Darts.
- *Keine Aufnahme checkt … mit diesen Regeln und Darts aus.*: Die Darts können den Rest nicht beenden, etwa 159 mit Double-Out. Gib stattdessen die Punkte der Aufnahme ein.
- *Das Board hat Darts dieser Aufnahme.*: Die Kameras haben schon Darts gesehen. Korrigiere sie oder zieh sie, bevor du die Aufnahme als Punkte eingibst.
- *… ist dran, nicht …*: Die Aktion nennt einen Spieler, der nicht am Board ist. Nenne den, der dran ist, oder lass `player` weg.
- *Die Kamera … gibt es nicht, oder sie ist deaktiviert.*: Die Kameras eines Autodarts-Boards sind anfangs deaktiviert: Aktiviere die Kamera auf der Geräteseite des Boards.
- *In der letzten Stunde wurden … Highlight-Fotos gespeichert, …*: Die Integration speichert höchstens 120 Fotos in einer Stunde. Versuche es später erneut, und prüfe, ob eine Automation im Kreis läuft.
- *Diese Stimme gibt es bei ElevenLabs nicht mehr.*, *ElevenLabs lässt dein Konto diese Stimme nicht benutzen.* und *ElevenLabs hat seine Standardstimmen abgeschaltet.*: Was aufgenommen ist, spricht weiter, aber neue Namen und Sätze brauchen eine andere Stimme; siehe [welche Stimmen ein Konto benutzen kann](scoreboard.de.md#elevenlabs).
- *Dein Schlüssel darf die Bibliothek noch nicht benutzen.* und *Dein Schlüssel darf noch keine Stimmen erfinden.*: Öffne den Schlüssel bei ElevenLabs unter *Developers*, *API Keys*, gib ihm das Recht, das die Meldung nennt, und tippe noch einmal. Siehe [eine neue Stimme, gleich in den Einstellungen](scoreboard.de.md#eine-neue-stimme-gleich-in-den-einstellungen).
- *Das Voice-Pack … gibt es schon, und es wurde nicht erzeugt, …*: Ein Pack, das die Integration nicht selbst aufgenommen hat, überschreibt sie nie. Wähle einen anderen Namen.
- *Das Backup … muss eine JSON-Datei außerhalb versteckter Ordner sein, …*: Gib den Pfad eines Backups in `www`, in einem Medienordner oder in einem Ordner aus `allowlist_external_dirs` an.
- *Das Backup … stammt aus einer neueren Version der Integration.*: Installiere diese Version von HomeDarts oder eine spätere, und stelle es dann wieder her.
- *Das Backup … enthält Darts, die dieses Board schon hat: …*: Zusammengeführt würden sie doppelt zählen. Führe jedes andere Board einmal zusammen, oder stelle es mit `mode: replace` wieder her.

### HACS aktualisiert nicht auf 2.0

HACS meldet beim Update von 1.x *No manifest.json file found 'custom_components/autodarts/manifest.json'*. Seit 2.0 liegt die Integration in `custom_components/homedarts`, und ein laufendes HACS behält den Ordner, den es beim Start von Home Assistant gefunden hat. Starte Home Assistant neu, aktualisiere in HACS noch einmal und starte noch einmal neu; dann [steigst du um](new-name.de.md#umsteigen) wie gewohnt.

### Automationen laufen nach dem Wechsel zu HomeDarts nicht mehr

Seit 2.0 beginnen die Aktionen der Integration mit `homedarts.`, etwa `homedarts.start_game`, und ihre Karten mit `custom:homedarts`. Sobald HomeDarts [deine Boards übernommen hat](new-name.de.md), gibt es die Aktionen des alten Namens, etwa `autodarts.start_game`, nicht mehr:

- **Automationen und Skripte**, die sie aufrufen, schlagen fehl, weil Home Assistant die Aktion nicht findet. Ersetze `autodarts.` durch `homedarts.`; die Reparatur *Einige Automationen, Skripte oder Dashboards nutzen noch den alten Namen* listet sie auf.
- **Dashboards in YAML** zeigen *Custom element doesn't exist: autodarts-card*. Ersetze in den Typen der Karten und der Strategie `custom:autodarts` durch `custom:homedarts` und `board_style: autodarts` durch `board_style: flat`.
- **Auslöser und Bedingungen mit Entitäten** funktionieren weiter: Die Entitäts-IDs bleiben, etwa `event.autodarts_board_ereignisse`.

Die Details stehen unter [Was du selbst änderst](new-name.de.md#was-du-selbst-änderst).

### Keine Echtzeitaktualisierung

*Echtzeitverbindung* ist aus, und Änderungen erscheinen mit etwa 2 Sekunden Verzögerung:

- Ein Proxy oder eine Firewall zwischen Home Assistant und dem Board blockiert möglicherweise WebSocket-Verbindungen auf Port 3180. Antwortet das Board auf Lesevorgänge, bleiben seine Echtzeitereignisse aber etwa eine halbe Minute aus, steht einmal eine Warnung im Protokoll.
- Nach einem Neustart des Board Managers verbindet sich die Integration neu, sobald ein Lesevorgang das Board wieder erreicht, sonst spätestens nach 60 Sekunden.

### Darts werden im Training falsch gezählt

- Darts, die beim Start von Home Assistant im Board stecken, werden absichtlich nicht gezählt.
- Wird eine Entnahme nicht erkannt und folgen neue Darts, schließt die Integration die vorige Aufnahme und zählt die neuen Darts.
- Reißt die Verbindung während einer Aufnahme ab, geht die Aufnahme weiter, wenn das Board danach noch ihre Darts zeigt. Wurden die Darts inzwischen gezogen, wird die Aufnahme mit den Darts abgeschlossen, die vor der Unterbrechung bekannt waren; Darts, die danach noch während der Unterbrechung geworfen wurden, zählen nicht.
- Das Training zählt, was das Board erkennt. Korrigierst du ein falsch erkanntes Feld in Autodarts, übernimmt das Training die Korrektur nur, wenn das Board sie meldet.

Neu beginnen: **Neue Trainingssession** oder *Neue Session* auf der Trainingskarte. Soll keine Session mehr zählen, schalte **Trainingssession** und *Sessions automatisch starten* aus. Sollen die Darts einer anderen App, etwa von Autodarts selbst, für gar nichts zählen, stelle [*Was zählt*](entities.de.md#was-zählt) auf *Nur Spiele in HomeDarts*.

### Meine Darts zählen für nichts

*Was zählt*, in der Ansicht **Training** des automatischen Dashboards, steht auf *Nur Spiele in HomeDarts*. Dann zählen Darts nur in einem Spiel, das jemand in HomeDarts gestartet hat, und kein Dart startet eins, auch nicht nach einem Match. Der Status auf den Karten sagt, was zuerst kommt: Starte ein Spiel, oder tippe auf **Weiter**, worauf das nächste Leg wartet, wenn du allein spielst. Soll auch freies Training zählen, wähle *Jeder Dart*. [Was zählt](entities.de.md#was-zählt)

### Der Abstand beim Ausbullen stimmt nicht

Der Abstand kommt aus der Position, die das Board für den Dart meldet. [So wird ausgebullt](games.de.md#ausbullen).

- **Es geht um etwa einen Millimeter:** Genauer sehen die Kameras einen Dart nicht. Kalibriere das Board, wenn auch Darts nah am Draht oft im falschen Feld landen.
- **Der Abstand gehört zum falschen Dart:** Werft jeder nur einen Dart. Ein zweiter zählt für den nächsten Spieler.
- **Ein Dart hat keinen Abstand:** Er wurde von Hand eingegeben oder korrigiert, oder seine Position passte nicht zu seinem Feld.
- **Nichts davon:** Lade gleich nach dem Ausbullen die [Diagnosedaten](#diagnosedaten-herunterladen) herunter, bevor Home Assistant neu startet, und hänge sie an einen Fehlerbericht. Unter `bull_offs` steht jeder Dart, wie ihn das Board gemeldet hat.

### Nach einer Entnahme zählen keine Darts

Der Status bleibt *Darts werden entnommen*, obwohl das Board leer ist, und neue Darts zählen nicht. Board Manager 2.0.2 beginnt manchmal direkt nach einer Entnahme eine neue und bleibt darin hängen, wie ein Spieler berichtet hat. Solange *Hängende Entnahme lösen* an ist, [setzt die Integration das Board](entities.de.md#eine-entnahme-die-das-board-nie-beendet) nach zehn Sekunden zurück, und es geht weiter; das Protokoll nennt jedes Zurücksetzen auf Stufe Info.

- Um das Board sofort zu lösen, drücke **Erkennung zurücksetzen**.
- Hängt das Board noch, oder zeigt es weiter einen Dart oder eine Hand, die nicht da sind, drücke **Erkennung neu starten**; in einem laufenden Spiel bietet die Anzeigetafel das nach 15 Sekunden an. Hilft auch das nicht, starte den Board Manager neu.

### Keine Darts, weil das Board eine Hand sieht

*Hand erkannt* bleibt auf Board Manager 2.1 an, obwohl niemand am Board ist, und kein Dart zählt, auch nach einer Kalibrierung. Bei einem echten Board begann das, als sein Lichtring bei laufender Erkennung eingeschaltet wurde; das Licht ist die wahrscheinliche Ursache, aber nicht bewiesen. Siehe [Eine Hand, die das Board ständig sieht](entities.de.md#eine-hand-die-das-board-ständig-sieht).

- Starte die Erkennung neu, mit der Taste *Erkennung neu starten*, in einem laufenden Spiel auf der Anzeigetafel, oder indem du den Hinweis *Autodarts-Board sieht ständig eine Hand* bestätigst. Solange *Hängende Entnahme lösen* an ist, tut die Integration das nach einer Minute selbst, wenn kein von ihr geführtes Spiel läuft und kein Dart im Board steckt. Ein Match auf play.autodarts.io hält sie nicht auf.
- Schaltet eine Routine das Licht des Boards, schalte es, bevor die Erkennung startet, oder [starte die Erkennung danach neu](automations.de.md#die-erkennung-nach-dem-licht-neu-starten).

### Das Board meldet einen Fehler

Die Live-Karte, die Board-Status-Karte und die Anzeigetafel werden rot und zeigen *Board meldet einen Fehler* oder, wenn das Board diesen Grund nennt, *Kalibrierung fehlgeschlagen*. *Erkennungsstatus* zeigt *Fehler*, und sein Attribut `reason` ist dann `calibration_failed`. Bis der Fehler behoben ist, zählen Darts womöglich nicht.

- **Kalibrierung fehlgeschlagen:** Achte darauf, dass das Licht des Boards an ist, zieh alle Darts und tippe auf der Board-Status-Karte auf *Alle kalibrieren*. Ein Board, das beim Start kalibriert, scheitert im Dunkeln daran: Schalte sein Licht ein, bevor sein PC oder die Erkennung startet. Siehe [ein Kalibrierungsproblem](#das-board-meldet-ein-kalibrierungsproblem).
- **Board meldet einen Fehler:** Autodarts Desktop oder der Board Manager nennt den Fehler, etwa eine Kamera, die nicht startet. Behebe ihn dort, dann stoppe und starte die Erkennung.
- **Board-Status unbekannt**, in Grau, ist kein Fehler: Das Board meldet einen Status, den deine Version von HomeDarts nicht kennt. Aktualisiere HomeDarts; bleibt es dabei, [melde einen Fehler](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/new/choose) mit der [Diagnose](#diagnosedaten-herunterladen), die den Status nennt.

### Eine Kamera wird als gestört gemeldet

*Kamerastörung* geht an, wenn eine Kamera bei laufender Erkennung 15 Sekunden lang keine Bilder liefert. Prüfe Kabel und USB-Anschluss der Kamera und ob sie im Board Manager erscheint. Oft hilft auch eine neue Kalibrierung.

### Das Board meldet ein Kalibrierungsproblem

*Kalibrierungsproblem* geht an, wenn ein Board mit Board Manager 2 meldet, dass es nicht kalibriert ist, auf Board Manager 2.1, dass die Kalibrierung einer Kamera fehlt oder ihr Fit fehlgeschlagen ist, oder wenn die letzte Kalibrierung mit einem Fehler endete; sein Attribut `failed_cameras` nennt die Kameras, die das Board nennt. Bis das Board kalibriert ist, können Darts falsch oder gar nicht zählen, deshalb kommt auch der Hinweis **Autodarts-Board kalibrieren**; er verschwindet, sobald das Board wieder eine Kalibrierung meldet.

Nach einer fehlgeschlagenen Kalibrierung arbeitet Autodarts Desktop 3 mit der früheren weiter, die vielleicht bei anderem Licht entstand oder bevor eine Kamera verrutschte. *Kalibrierungsproblem* und der Hinweis bleiben dann, bis eine Kalibrierung gelingt, auch nach einem Standby oder einem Neustart. Eine Kalibrierung, die gelang, während Home Assistant aus war, zählt nicht: Kalibriere noch einmal.

Zieh alle Darts und bestätige den Hinweis, oder drücke *Automatische Kalibrierung starten*. Schlägt ein Fit erneut fehl, liegt es meist am Board: eine verrutschte oder unscharfe Kamera, ein Dart oder eine Hand im Bild oder Licht, das sich seit der letzten Kalibrierung geändert hat. *Kalibrierungsabweichung* zeigt, wie genau die gültigen Fits sind: Ein Wert, der über Wochen steigt, sagt, dass eine Kamera abdriftet, lange bevor Darts falsch zählen. Das optionale *Calibration problem* des [Board problem alert](automations.de.md#board-problem-alert) schickt dir dann eine Nachricht.

### Karte fehlt oder ist veraltet

- ***Error loading the dashboard strategy: Timeout waiting for strategy element ll-strategy-dashboard-homedarts-dashboard to be registered*:** Lade die Seite neu, auf jedem Bildschirm, der das meldet. Home Assistant gibt einer Seite die Teile von HomeDarts nur, während sie lädt. Einer Seite, die schon offen war, bevor du dein erstes Board eingerichtet hast, oder die du geöffnet hast, während Home Assistant noch startete, fehlen sie bis dahin. Schließe die Companion-App dafür ganz und öffne sie wieder. Kommt die Meldung zurück, hilft dort *Einstellungen → Companion-App → Fehlerbehebung → Frontend-Cache zurücksetzen*, im Browser ein privates Fenster. Sieh dann auch unter *Einstellungen → Dashboards → ⋮ → Ressourcen* nach: Fehlt dort `homedarts-strategy.js`, starte Home Assistant neu.
- ***Dashboard hinzufügen* bietet HomeDarts nicht an:** Das hat denselben Grund. Lade die Seite neu und öffne dann *Einstellungen → Dashboards → Dashboard hinzufügen*. Der Link im Dialog am Ende der Einrichtung macht das von selbst.
- **Custom element doesn't exist: homedarts-card:** Starte Home Assistant nach der Installation neu und lade die Seite neu.
- **Eine leere Stelle, wo eine Karte sein sollte, oder dort *Diese Karte wurde nicht geladen*:** Der Browser konnte die Karten nicht laden, etwa weil das WLAN einen Moment ausfiel. Tippe auf die Meldung oder lade die Seite neu. Kommt sie jedes Mal wieder, meldet die Browser-Konsole `HomeDarts: the card module did not load` mit dem Grund; hinter einem Proxy prüfst du, ob er die große Datei `homedarts-card.js` abschneidet.
- **Nichts oder *Custom element doesn't exist* bei Home Assistant Cast:** Starte Home Assistant nach der Installation oder einem Update der Integration einmal neu und streame dann noch einmal. *Einstellungen → Dashboards → ⋮ → Ressourcen* listet `homedarts-strategy.js` unter `/homedarts/`, im Ordner der Version; mit Ressourcen in YAML trägst du die [Zeilen](cards.de.md#home-assistant-cast) selbst ein.
- **Bei Home Assistant Cast nur die obere Leiste der Anzeigetafel, der Rest bleibt dunkel:** Der Chromecast hat einen älteren Browser, der mit seiner Firmware kommt, und HomeDarts 2.6.1 und älter rufen dort etwas auf, das er nicht kennt. Aktualisiere HomeDarts, starte Home Assistant neu und streame noch einmal: Die Karten zeigen sich dann in schlichten Farben. Ein anderer Chromecast, etwa einer, der in einen Fernseher eingebaut ist, kann einen neueren Browser haben und zeigt die Anzeigetafel wie gewohnt.
- **Bei Home Assistant Cast nur der Titel und die Darts der Aufnahme, ohne die Spieler und ihre Punkte:** Der Chromecast hat einen älteren Browser, und HomeDarts 2.8.0 und älter ließen den Punkten einer Anzeigetafel in voller Höhe, wie das erzeugte Dashboard sie zeigt, dort keinen Platz. Aktualisiere HomeDarts, starte Home Assistant neu und streame noch einmal.
- **Schlichte Farben ohne ihre Tönungen:** Der Browser ist älter, als die Karten vorsehen (Safari 16.4, Chrome 111, Firefox 121 oder neuer, siehe [Browser](scoreboard.de.md#browser)). Die Karten funktionieren dort und passen sich dem Bildschirm an, in schlichten Farben. Für die Tönungen aktualisiere ihn, unter Android das *Android System WebView* im Play Store, oder nimm ein anderes Gerät.
- **Alte Kartenversion nach einem Update:** Eine offene Seite [lädt die neuen Karten von selbst](scoreboard.de.md#nach-einem-update), sobald niemand sie vermisst. Lade die Seite neu, um sie sofort zu haben. In der Companion-App hilft *Einstellungen → Companion-App → Fehlerbehebung → Frontend-Cache zurücksetzen*.
- **Der Aufnahmeverlauf ist leer:** Er kommt aus dem Recorder und braucht daher die Integration `recorder` (standardmäßig aktiv). Er füllt sich mit abgeschlossenen Aufnahmen.

### Momente von Online-Matches kommen nicht an

Gehe die [Online-Brücke](online-matches.de.md) Schritt für Schritt durch und beobachte den Sensor *Letztes Ereignis der Online-Brücke*:

- **Kein Sensor:** Die Brücke ist aus. Schalte sie in den Optionen des Boards (**Konfigurieren**) ein.
- **Die Adresse selbst:** Öffne sie mit angehängtem `?event=gameon` in einem Browser in deinem Heimnetz. Ändert sich der Sensor nicht, erreicht der Browser Home Assistant unter dieser Adresse nicht: Nimm die Adresse, mit der du Home Assistant öffnest. Eine Adresse von außerhalb deines Heimnetzes braucht *Aufrufe von außerhalb deines Heimnetzes annehmen*.
- **Nur von der Autodarts-Seite nicht:** Prüfe, ob die WLED-Funktion von Tools for Autodarts an ist, die Effekte aktiviert sind und die Autodarts-Seite offen ist. Die Entwicklertools des Browsers (F12, *Konsole*) zeigen Aufrufe, die der Browser blockiert hat, etwa als *Mixed Content*; siehe [gemischte Inhalte](online-matches.de.md#grenzen).
- **Nur manche Momente:** Einen Trigger, den die Brücke nicht kennt, nennt einmalig eine Warnung im Protokoll von Home Assistant. Tools for Autodarts spielt pro Trigger einen Effekt, entferne also andere Effekte mit demselben Trigger.

### Der Lautsprecher sagt keine Namen

Du hörst „du brauchst 40“, aber nie, wer beginnt, wer führt oder wer gewonnen hat. Die gewählte Stimme hat keine Namen, wie viele fertige, und ein Lautsprecher kann sich die Stimme deines Browsers nicht leihen. Öffne an der Anzeigetafel **Ton & Show → Stimme** oder die Stimme in den Einstellungen der Karte: Direkt unter der Stimme sagt HomeDarts es und nennt die Sprachausgabe, die die Namen sagen kann. Ein Tipp wählt sie. Steht dort nichts, hat Home Assistant noch keine Sprachausgabe, etwa [Piper](https://www.home-assistant.io/integrations/piper/), das kostenlos ist und zu Hause spricht. Die anderen Gründe stehen unter [Wenn etwas nicht stimmt](speakers.de.md#wenn-etwas-nicht-stimmt).

## Von Autodarts 1.x auf 2.x

Ein Spieler hat einen Board-PC mit Ubuntu 24.04 und drei Kameras von Autodarts 1.x auf Autodarts Desktop 2.0.2 umgestellt und berichtet, was sich dabei geändert hat. Andere Systeme und Versionen können sich anders verhalten. Die Integration selbst braucht keine Änderung: Sie erkennt Board Manager 2 von selbst, lädt neu und ergänzt die Entitäten von Board Manager 2, und Training, Spiele und Statistiken bleiben erhalten ([Board-Manager-Generationen](how-it-works.de.md#board-manager-generationen)).

- **Die Erkennung startet nicht, und das Protokoll von Autodarts meldet, dass keine Kamera streamt:** 2.x übernimmt die Anmeldung des Boards, aber nicht seine Liste der Kameras. Wähle die Kameras neu aus, in derselben Reihenfolge wie vorher: Die Kalibrierung gehört zum Platz der Kamera, nicht zur Kamera. Kameras desselben Modells können dieselbe Seriennummer haben; der USB-Anschluss, an dem sie stecken, unterscheidet sie.
- **Die Erkennung startet nicht, solange der Board-PC offline ist:** Nach jedem Start wartet 2.x, bis es den Autodarts-Server einmal erreicht hat. Danach antwortet das Board im lokalen Netz, und die Integration arbeitet wie vorher.
- **2.x kann Port 3180 beim ersten Start nicht öffnen:** Der alte Board Manager oder ein Browser-Tab, der noch mit ihm verbunden ist, kann den Port kurz belegen. Schließe den Tab und starte die App neu, sobald der Port frei ist.
- **Nach einer Entnahme zählen keine Darts:** Board Manager 2.0.2 bleibt manchmal bei leerem Board in einer Entnahme hängen. Ist [*Hängende Entnahme lösen*](entities.de.md#eine-entnahme-die-das-board-nie-beendet) an, löst die Integration sie nach zehn Sekunden, siehe [Nach einer Entnahme zählen keine Darts](#nach-einer-entnahme-zählen-keine-darts).
- **Die Erkennung stoppt nach einigen Minuten ohne Darts:** Das ist der Standby des Boards. [*Kamera-Standby*](entities.de.md#board-einstellungen) stellt die Minuten ein, 5, 10, 15, 30 oder 60, und der Schalter [*Erkennung*](entities.de.md#steuerung) startet die Erkennung wieder, auch aus einer Automation.

**Home Assistant mit HTTPS:** Die Karten dieser Integration zeigen, was Home Assistant weiß, und rufen seine Aktionen auf; mit dem Board verbinden sie sich nie selbst. Ein Browser, der Home Assistant über HTTPS öffnet, blockiert deshalb nichts von ihnen, mit 1.x wie mit 2.x. Nur die Integration spricht mit dem Board, über HTTP im lokalen Netz.

## Diagnose und Logs

### Diagnosedaten herunterladen

**Einstellungen → Geräte & Dienste → HomeDarts for Autodarts →** Menü des Boards (⋮) → **Diagnosedaten herunterladen**. Die Datei enthält:

- den Board-Zustand und die Zusammenfassung der Einstellungen;
- unter `options` die Zahl neben dem Knopf einer Dartscheibe mit Bluetooth, ob ein Strom- und ein Lichtschalter gewählt sind und wie viele eigene Trainingspläne es gibt;
- unter `local_readings` die Bewegung, ob die Kameras laufen, die Bildraten und die Last des Board-PCs;
- die Board-Manager-Generation, die Verbindungen und das Leseintervall;
- das Übungsspiel mit seinen Regeln und ob gerade ausgebullt wird;
- unter `bull_offs`, was das Board bei den letzten fünf Malen Ausbullen seit dem Start von Home Assistant gemeldet hat, mit dem Feld und der Position jedes Darts;
- die Zahl der gespeicherten Sessions, Bestleistungen, Spielerprofile, Matches und Darts aufs Double;
- unter `connection` den Verlauf der Verbindung: verpasste Lesevorgänge in Folge, die Art des letzten Fehlers, das letzte erfolgreiche Lesen, wie lange das Board schon fehlt, die Dauer des letzten Lesens, Abfragen mit unbekanntem Format und für die Echtzeitverbindung Verbindungsaufbauten, fehlgeschlagene Versuche, den aktuellen Abstand bis zum nächsten Versuch, den Grund des letzten Abbruchs und die Zahl übersprungener Nachrichten, außerdem unter `stuck_takeout`, ob hängende Entnahmen gelöst werden, ob gerade eine abgewartet wird und wie viele Zurücksetzungen das Board angenommen oder abgelehnt hat, und unter `stuck_hand`, ob eine Hand als hängend gilt, ob gerade eine abgewartet wird und wie viele Neustarts das Board angenommen oder abgelehnt hat, mit dem letzten.

Board-ID, Board-Name, Adressen und Spielernamen sind geschwärzt; Fehlermeldungen sind nicht enthalten.

### Debug-Protokollierung

Wähle auf der Integrationsseite **Debug-Protokoll aktivieren**, stelle das Problem nach und wähle **Debug-Protokoll deaktivieren**. Home Assistant lädt dann das Protokoll herunter. Alternativ in `configuration.yaml`:

```yaml
logger:
  default: warning
  logs:
    custom_components.homedarts: debug
```

### Fehler melden

Öffne ein [Issue](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/new/choose) mit:

- Home-Assistant-Version und Board-Manager-Version;
- den Diagnosedaten;
- den passenden Protokollzeilen.

Sicherheitsprobleme meldest du bitte vertraulich, wie in [SECURITY.md](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/SECURITY.md) beschrieben.

Englisch und Deutsch sind beide willkommen. Nach wenigen Minuten setzt der Issue-Assistent die Labels und schreibt eine Erstanalyse: eine Zusammenfassung, die wahrscheinliche Ursache oder die passende Stelle der Dokumentation, verwandte Issues und, wenn nötig, Rückfragen. Der Assistent nutzt derzeit Claude, eine KI von Anthropic; er liest den Text des Issues und das öffentliche Repository und kann sich irren. Der Maintainer liest jedes Issue ebenfalls und entscheidet.

- **Rückfragen** markieren das Issue als wartend auf dich. Antworte als Kommentar oder indem du das Issue bearbeitest. Ohne Antwort folgt nach 15 Tagen eine Erinnerung, nach 30 Tagen wird das Issue geschlossen; eine Antwort öffnet es wieder.
- **Ein wahrscheinliches Duplikat** eines offenen Issues bekommt einen Hinweis und wird 3 Tage später geschlossen, damit alles an einer Stelle bleibt. Geht es um etwas anderes, schreib einen Kommentar oder reagiere auf den Hinweis mit 👎, dann bleibt es offen.
- **Ein Fix** auf `main` markiert das Issue mit `fixed-in-next-release`. Es bleibt offen, bis ein Release den Fix ausliefert, und wird dann mit einem Link auf das Release geschlossen. Besteht das Problem nach dem Update weiter, schreib innerhalb von 30 Tagen einen Kommentar, dann wird das Issue wieder geöffnet.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/de/issue-lifecycle-dark.png">
  <img src="images/de/issue-lifecycle-light.png" alt="Lebenslauf eines Issues: Labels und KI-Erstanalyse; fehlen Informationen, wartet es mit needs-info auf den Melder, mit einer Erinnerung an Tag 15 und dem Schließen an Tag 30, und eine Antwort gibt es an den Maintainer oder öffnet es wieder; ein sicheres Duplikat bekommt einen Hinweis und wird an Tag 3 geschlossen, wenn niemand kommentiert oder mit Daumen runter reagiert. Ein gemergter Fix markiert es mit fixed-in-next-release; das Release schließt es mit einem Link, und ist es noch nicht behoben, geht es zurück an den Maintainer." width="640">
</picture>
