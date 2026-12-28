---
description: "Installiere HomeDarts for Autodarts aus dem Marketplace, füge dein Board über seine Adresse hinzu und richte es ein. Ohne Anmeldung und API-Schlüssel."
---

# Installation und Einrichtung

[← Dokumentation](README.de.md) · [English](installation.md)

## Voraussetzungen

- **Home Assistant:** **2026.8** oder neuer ([warum 2026.8](decisions/0022-home-assistant-2026-8-as-the-oldest-release.md), auf Englisch)
- **Autodarts-Board:** Im Autodarts Board Manager eingerichtet und funktionsfähig: **Board Manager 2**, also Autodarts 2 ohne Bildschirm (Headless, empfohlen, getestet bis 2.1.0; Spieler nutzen ihn mit 3.0.1 und 3.0.2), oder der klassische **Board Manager 1**. Laut Berichten von Spielern funktioniert auch **Autodarts Desktop**: 2.0.2 unter Linux und 2.1.1 unter Windows. Auch **Autodarts X** von Winmau funktioniert laut einem Spieler: über WLAN, mit Autodarts 3.0.2 ohne Bildschirm auf einem anderen Computer oder in einer virtuellen Maschine. Die anderen Winmau-Autodarts-Geräte sind noch nicht getestet; [berichte](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/new?template=board_compatibility.yml) gern, wie es mit deinem funktioniert. **Autodarts Lens** hat keinen Board Manager, deshalb gibst du seine Darts von Hand ein, wie ohne Autodarts
- **Netzwerk:** Home Assistant erreicht den Board-PC im lokalen Netzwerk, standardmäßig über TCP-Port **3180**
- **Dartscheibe mit Bluetooth:** Ein Unicorn Smartboard oder *(experimentell)* ein Granboard, ein DARTSLIVE Home oder eine Scheibe der App Smartness oder SDBplay, in Reichweite des Bluetooth von Home Assistant, siehe [Dartscheiben über Bluetooth](bluetooth.de.md)
- **Ohne Autodarts:** Jede Dartscheibe: Du gibst die Darts auf einem Tastenfeld ein, siehe [Spielen ohne Autodarts](without-autodarts.de.md); dafür braucht es weder einen Board-PC noch ein Netzwerk zum Board

Die Integration braucht **keine Autodarts-Anmeldung, kein Passwort und keinen API-Schlüssel**. Die Registrierung deines Boards bei Autodarts bleibt unverändert. Eine Verknüpfung mit der Autodarts-Cloud hat sie auch nicht: Autodarts vergibt keine Client-IDs an Integrationen von Dritten ([Entscheidung 0025](decisions/0025-no-cloud-link.md), auf Englisch).

Die Autodarts-Software auf dem Board-PC braucht dagegen ein **Autodarts-Konto**: Du meldest dich an oder trägst eine Board-ID und einen API-Schlüssel ein, wenn du das Board dort einrichtest. Was ohne Internet funktioniert, steht in den [häufigen Fragen](faq.de.md#funktioniert-es-ohne-internet).

## Installieren

### Aus dem Marketplace (empfohlen)

[![Home Assistant öffnen und dieses Repository im Marketplace anzeigen.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Dennis-Otto&repository=homedarts-for-autodarts&category=integration)

1. Wähle die Schaltfläche oben, oder öffne in Home Assistant **Einstellungen → Marketplace**, suche nach **HomeDarts** und öffne es.
2. Wähle **Installieren** und im Dialog noch einmal **Installieren**.
3. Fragt Home Assistant nach einem Neustart, starte es neu: Eine Reparatur unter **Einstellungen → System → Reparaturen** erinnert dich daran und kann den Neustart für dich auslösen.

Home Assistant 2026.10 und älter haben noch keinen Marketplace. Dort installierst du [HACS](https://hacs.xyz) und gehst darin dieselben Schritte, mit **Download** statt **Installieren**. Aktualisierst du Home Assistant auf ein Release mit Marketplace, übernimmt er, was HACS installiert hat, samt seinen Updates.

Neue Versionen zeigt der Marketplace als Update unter **Einstellungen → Updates** an, samt Versionshinweisen, und nach dem Update bittet eine Reparatur um einen Neustart von Home Assistant. Der Marketplace installiert das signierte Release-Paket `homedarts.zip`, dieselbe Datei wie bei der [manuellen Installation](#manuell).

Seit dem 20. Oktober 2026 steht die Integration im Katalog ([hacs/default#11306](https://github.com/hacs/default/pull/11306)). Hast du sie vorher über einen Link als benutzerdefiniertes Repository hinzugefügt, musst du nichts tun: Sie zählt als Repository des Katalogs und behält deine Installation und ihre Updates.

#### Betas für Tester

Jede Änderung für Nutzer wird wenige Minuten, nachdem sie in `main` ankommt, zu einer Beta des nächsten Releases, etwa `2.4.0-beta.2`. Um sie zu testen, öffne **HomeDarts for Autodarts** im Marketplace, dann sein Menü (⋮) → **Vorabversionen einschließen**. Der Marketplace bietet dann jede Beta als Update an, samt ihren Hinweisen; wählst du im selben Menü **Vorabversionen ausschließen**, bringt dich das nächste Release zurück. Eine Beta kann Fehler haben, die das Release nicht hat: Bitte melde sie in einem [Testerbericht](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/new?template=tester_report.yml).

### Manuell

1. Lade `homedarts.zip` der neuesten Version von [GitHub](https://github.com/Dennis-Otto/homedarts-for-autodarts/releases) herunter. Die Datei enthält die Dateien der Integration ohne umgebenden Ordner.
2. Lege in deiner Home-Assistant-Konfiguration den Ordner `custom_components/homedarts` an und entpacke die Datei dort. Danach gibt es `config/custom_components/homedarts/manifest.json`.
3. Starte Home Assistant neu.

Der Release-Workflow signiert jedes Paket: `gh attestation verify homedarts.zip --repo Dennis-Otto/homedarts-for-autodarts` prüft mit der GitHub CLI, dass es aus diesem Repository gebaut wurde, siehe [signierte Release-Pakete](releases.md#signed-release-packages) (auf Englisch).

## Board hinzufügen

[![Home Assistant öffnen und HomeDarts for Autodarts einrichten.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=homedarts)

Es gibt drei Wege für ein Autodarts-Board; alle führen zum selben, vollständig lokalen Board. Eine [Dartscheibe ohne Autodarts](#4-eine-dartscheibe-ohne-autodarts) und eine [Dartscheibe über Bluetooth](#5-eine-dartscheibe-über-bluetooth) haben ihren eigenen Weg.

Welcher Weg zu deinem Board passt:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/de/add-board-dark.png">
  <img src="images/de/add-board-light.png" alt="Welcher Weg zum Board passt: Eine Dartscheibe ohne Autodarts bekommt den vierten Weg, Dartscheibe ohne Autodarts, und ihre Darts gibst du auf dem Tastenfeld ein; eine mit Bluetooth, etwa ein Granboard, bekommt den fünften, Dartscheibe über Bluetooth, und sendet ihre Darts selbst. Ein Autodarts-Board mit Board Manager 2 erscheint meist von selbst als Autodarts-Board gefunden unter Entdeckt: Wähle Hinzufügen und bestätige. Sonst gibst du die Adresse des Board-PCs ein, wenn du sie kennst, oder suchst Boards im Netzwerk; findet die Suche kein Board, öffnet sich das Adressformular. Jeder Weg mit Autodarts endet beim selben lokalen Board, einem Gerät mit all seinen Entitäten" width="480">
</picture>

<img src="images/de/setup-menu.png" alt="Das Einrichtungsmenü von HomeDarts: Boards im Netzwerk suchen, Board-Adresse eingeben, eine Dartscheibe über Bluetooth oder eine ohne Autodarts" width="580">

### 1. Automatische Erkennung (Board Manager 2)

Board Manager 2 meldet sich selbst im Netzwerk (mDNS, `_autodarts-board._tcp`). Home Assistant zeigt dann **Autodarts Board** mit seiner Adresse unter **Einstellungen → Geräte & Dienste → Entdeckt**. Wähle **Hinzufügen** und bestätige *Autodarts-Board gefunden*. Der Dialog nennt Adresse, Board-Manager-Version und Anzahl der Kameras.

Bekommt das Board später eine neue IP-Adresse, bietet eine Reparatur sie an, *Autodarts-Board unter neuer Adresse gefunden*: Bestätige sie, und das Board verbindet sich dort. Home Assistant fragt vorher, weil jedes Gerät in deinem Netzwerk ein Board ankündigen kann.

### 2. Boards im Netzwerk suchen

Wähle **Boards im Netzwerk suchen**. Die Integration fragt den öffentlichen Autodarts-Suchdienst, den auch die Board-Manager-App nutzt, welche Boards von deinem Internetanschluss aus registriert sind. Du wählst dein Board, und die Integration verbindet sich lokal mit ihm. Eintrag und Gerät tragen den Namen, den das Board in Autodarts hat.

> Der Suchdienst sieht wie jede Website deine öffentliche IP-Adresse; sonst wird nichts übertragen. Ist der Dienst nicht erreichbar oder findet er kein neues Board, öffnet sich stattdessen das Adressformular.

### 3. Board-Adresse eingeben

Wähle **Board-Adresse eingeben** und trage die IP-Adresse oder den Hostnamen des Board-PCs ein, zum Beispiel `192.0.2.10` oder `autodarts.local`. Die Adresse, die dein Browser für den Board Manager zeigt, etwa `http://192.0.2.10:3180`, geht ebenso. Der Port ist normalerweise **3180**.

<img src="images/de/setup-local.png" alt="Das Formular für Adresse und Port des Board Managers" width="580">

Die Board-ID liest die Integration selbst aus. Nicht erreichbare Adressen und Boards ohne abgeschlossene Einrichtung werden abgelehnt.

> **Tipp:** Gib dem Board-PC in deinem Router eine feste IP-Adresse. Mit Board Manager 2 bietet eine Reparatur die neue Adresse an, wenn sie sich ändert.

### 4. Eine Dartscheibe ohne Autodarts

Wähle **Dartscheibe ohne Autodarts** und gib dem Board einen Namen, etwa *Keller*. Seine Darts gibst du auf dem Tastenfeld der Live-Karte und der Anzeigetafel ein, und die Spiele, das Training und die Statistiken funktionieren wie mit Autodarts; [Spielen ohne Autodarts](without-autodarts.de.md) erklärt alles. Ein Zuhause kann mehrere davon haben, neben Autodarts-Boards, und jede kann [später ihr Autodarts-Board bekommen](without-autodarts.de.md#autodarts-später).

<img src="images/de/setup-manual.png" alt="Das Formular der Einrichtung für eine Dartscheibe ohne Autodarts, mit dem eingetragenen Namen Dartboard" width="580">

### 5. Eine Dartscheibe über Bluetooth

Schalte die Scheibe ein. Home Assistant findet sie von selbst und bietet sie unter **Einstellungen → Geräte & Dienste → Entdeckt** an: Wähle **Hinzufügen**. Sonst wählst du **Dartscheibe über Bluetooth** und dann die Scheibe. Home Assistant braucht einen Bluetooth-Adapter oder einen ESPHome-Bluetooth-Proxy in ihrer Reichweite, und die App des Herstellers darf nicht mit der Scheibe verbunden sein. [Dartscheiben über Bluetooth](bluetooth.de.md) nennt die Scheiben und zeigt den Rest.

### Nach der Einrichtung

Home Assistant legt ein Gerät mit dem Namen deines Boards und allen [Entitäten](entities.de.md) an. Für ein Dashboard mit allem öffnest du **Einstellungen → Dashboards → Dashboard hinzufügen → HomeDarts**, wie es auch der Dialog am Ende der Einrichtung sagt: Das [automatische Dashboard](cards.de.md#automatisches-dashboard) baut seine Ansichten aus deinen Boards. Wird HomeDarts dort nicht angeboten, [lade die Seite zuerst neu](troubleshooting.de.md#karte-fehlt-oder-ist-veraltet). Wo Home Assistant auf einem anderen Bildschirm offen ist, etwa auf einem Tablet am Board, lade die Seite dort auch einmal neu. Auf einem eigenen Dashboard findet **Karte hinzufügen** die Karten, wenn du nach *HomeDarts* suchst; siehe [Dashboard-Karten](cards.de.md).

## Neu konfigurieren

Öffne **Einstellungen → Geräte & Dienste → HomeDarts for Autodarts** und im Menü des Boards (⋮) **Neu konfigurieren**. Du kannst dort:

- das Board neu suchen oder eine neue Adresse eintragen, etwa nach einer Netzwerkänderung;
- das Autodarts-Board anschließen, das eine [Dartscheibe ohne Autodarts](without-autodarts.de.md#autodarts-später) bekommen hat, die dabei ihre Spiele und Statistiken behält.

Board, Entitäten, Verlauf und Dashboards bleiben erhalten. Eine Adresse, die zu einem anderen Board gehört, lehnt die Integration ab.

## Optionen

Öffne **Einstellungen → Geräte & Dienste → HomeDarts for Autodarts**, dort **Konfigurieren** (das Zahnrad) deines Boards. Jedes Feld ist optional:

- **Strom** und **Licht:** der Schalter der Steckdose, an der dein ganzes Setup hängt, und das Licht des Boards. Die Ansicht *Board* des [automatischen Dashboards](cards.de.md#strom-und-licht) zeigt sie als Kacheln zum Schalten; die Integration schaltet sie nie von selbst. Speicherst du nur diese beiden, startet das Board nicht neu.
- **Online-Matches von Tools for Autodarts empfangen:** die [Online-Brücke](online-matches.de.md) für Online-Matches, für ein Board in deinem lokalen Netz; eine Dartscheibe ohne Autodarts hat sie nicht.
- **Eigene Trainingspläne:** deine [Trainingspläne](games.de.md#trainingspläne) in YAML, die auch die Trainingskarte bearbeitet.

## Von Board Manager 1 auf Board Manager 2 umsteigen

Autodarts ersetzt den klassischen Board Manager durch den Headless **Board Manager 2** und schaltet die alte Version ab, sobald die meisten Spieler umgestiegen sind. Solange ein Board noch Board Manager 1 nutzt, zeigt Home Assistant einen **Reparaturhinweis**.

1. Installiere Board Manager 2 nach der Anleitung von Autodarts auf dem Board-PC.
2. An der Integration musst du nichts ändern. Sie erkennt die neue Generation beim nächsten Lesen, lädt sich neu und ergänzt die neuen Entitäten: die Cloud-Verbindung, CPU und Speicher, Betriebssystem, Prozessor und Erkennungssoftware des Board-PCs und das Board-Manager-Update. Aktivierte Kamera-Entitäten zeigen statt Standbildern den Livestream.
3. Entitäten, die es nur bei Board Manager 1 gibt, der Schalter für die Cloud-Verbindung und seine Tasten zum Herstellen und Trennen, werden automatisch entfernt.

Trainingssession, Entitäts-IDs und Dashboards bleiben erhalten. Was ein Spieler dabei am Board-PC selbst bemerkt hat, etwa Kameras, die neu auszuwählen sind, steht unter [Von Autodarts 1.x auf 2.x](troubleshooting.de.md#von-autodarts-1x-auf-2x).

## Von Version 1.x aktualisieren

Bis Version 1.18 hieß diese Integration Autodarts, mit der Domain `autodarts`; seit 2.0 heißt sie HomeDarts for Autodarts, mit der Domain `homedarts`. Aktualisiere sie wie gewohnt im Marketplace oder in HACS und starte Home Assistant neu; meldet HACS *No manifest.json file found*, starte Home Assistant zuerst neu und aktualisiere noch einmal ([HACS aktualisiert nicht auf 2.0](troubleshooting.de.md#hacs-aktualisiert-nicht-auf-20)). Füge dann **HomeDarts for Autodarts** hinzu, oder wähle beim gefundenen Board **Hinzufügen**, und wähle **Boards der Integration Autodarts übernehmen**: Deine Boards behalten ihre Einstellungen, Entitäten, ihren Verlauf, ihre Statistiken und Dashboards. Danach bittet eine Reparatur um einen weiteren Neustart. Bei einer manuellen Installation entpackst du die neue Version in `config/custom_components/homedarts`; den alten Ordner entfernt die Übernahme.

[Von Autodarts zu HomeDarts](new-name.de.md) erklärt jeden Schritt, was die Übernahme behält und was du selbst änderst, etwa Automationen, die `autodarts.start_game` aufrufen.

## Von der ursprünglichen Integration umsteigen

[Trkal/HACSAutodarts](https://github.com/Trkal/HACSAutodarts), der Prototyp, mit dem HomeDarts begann, hat die Domain `autodarts`, HomeDarts die Domain `homedarts`. Deshalb können beide nebeneinander installiert sein, und vorher musst du nichts entfernen. Die Einträge der ursprünglichen Integration übernimmt HomeDarts nicht, deshalb fügst du dein Board in HomeDarts hinzu.

1. Installiere HomeDarts, wie unter [Installieren](#aus-dem-marketplace-empfohlen) beschrieben, und [füge dein Board hinzu](#board-hinzufügen). Die ursprüngliche Integration läuft weiter.
2. Stell deine Automationen auf die Entitäten und Ereignisse von HomeDarts um. [Umstieg von anderen Werkzeugen](coming-from.de.md#die-ursprüngliche-integration) nennt, was an die Stelle jedes Sensors der ursprünglichen Integration tritt.
3. Nutzt nichts mehr die ursprüngliche Integration, lösche ihren Eintrag unter **Einstellungen → Geräte & Dienste**: Er enthält die Anmeldung deines Autodarts-Kontos.
4. Öffne unter **Einstellungen → Marketplace** die ursprüngliche Integration, dann ihr Menü (⋮) → **Deinstallieren**. Um auch `Trkal/HACSAutodarts` von der Liste zu nehmen, wähle **Über Link hinzufügen** und entferne es dort. Starte Home Assistant neu.

## Entfernen

1. Öffne **Einstellungen → Geräte & Dienste → HomeDarts for Autodarts**, im Menü des Boards (⋮) wählst du **Löschen**. Dabei wird auch alles gelöscht, was die Integration für das Board gespeichert hat: die Trainingssessions, das Übungsspiel, die Bestleistungen, die Spielerprofile mit Match-Verlauf und Doubles, der Wochenbericht, der Trainingskalender und die Reparaturhinweise; mit dem letzten Board gehen auch die [Namen](scoreboard.de.md#namen-und-wörter), die die Stimmen schon vorher kennen. Vorher schreibt HomeDarts ein [Backup](statistics.de.md#backups) davon nach `homedarts/backups` im Medienordner, `/media/homedarts/backups` unter Home Assistant OS: Fügst du das Board wieder hinzu, bietet eine Reparatur an, es wiederherzustellen. Highlight-Fotos, aufgenommene Stimmen, Exporte und Backups bleiben, wo sie sind.
2. Um den Code zu deinstallieren, öffnest du unter **Einstellungen → Marketplace** **HomeDarts for Autodarts**, dann sein Menü (⋮) → **Deinstallieren**. Löschst du in Schritt 1 das letzte Board, fragt Home Assistant gleich, ob es die Integration auch deinstallieren soll. Bei einer manuellen Installation löschst du `config/custom_components/homedarts`.
3. Starte Home Assistant neu. Die Dashboard-Karten verschwinden mit der Integration. Entferne Karten und Automationen, die sie verwenden.

Am Board selbst ändert die Integration nichts; es funktioniert danach wie zuvor.
