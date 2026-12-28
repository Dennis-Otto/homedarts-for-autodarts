---
description: "Mach in zehn Minuten dein eigenes Aussehen für die Anzeigetafel: Ändere einen Skin, der schon läuft, und lass dir von einer KI helfen, wenn du magst."
---

# Dein erster Skin in zehn Minuten

[← Dokumentation](README.de.md) · [English](first-skin.md)

Ein *Skin* ist ein Aussehen für die Anzeigetafel von HomeDarts. In zehn Minuten hast du einen eigenen: Du beginnst im Browser, mit einem Skin, der schon läuft, und änderst ihn, bis er dir gefällt. Es gibt nichts zu installieren. Noch eine Viertelstunde, und er ist zu Hause auf deiner Anzeigetafel.

<img src="images/de/first-skin.webp" alt="Animation in fünf Schritten. 1: Auf der Spielwiese läuft ein Skin auf einer Anzeigetafel, neben seinem Code. 2: Eine andere Farbe wird gewählt, und die Anzeigetafel hat sie. 3: Zwei Ideen werden gewählt, und die Punkte werden größer und leuchten. 4: Der Skin zeigt sich auf Fernseher, Tablet, Handy und in einer Spalte zugleich. 5: Prüfe meinen Skin sagt, dass es nichts zu beanstanden gibt" width="100%">

**Du hast noch nie Code geschrieben?** Das macht nichts: Schritt 1 und 2 sind Klicks, und [den Rest schreibt eine KI](#lass-eine-ki-ihn-schreiben), wenn du ihr sagst, was dir vorschwebt.

**Auf dieser Seite:** [1. Öffne die Spielwiese](#1-öffne-die-spielwiese) · [2. Ändere etwas](#2-ändere-etwas) · [3. Gib ihm einen Namen](#3-gib-ihm-einen-namen) · [4. Prüfe ihn](#4-prüfe-ihn) · [5. Bring ihn auf deine Anzeigetafel](#5-bring-ihn-auf-deine-anzeigetafel) · [6. Mach am Board weiter](#6-mach-am-board-weiter) · [7. Gib ihn weiter](#7-gib-ihn-weiter) · [Lass eine KI ihn schreiben](#lass-eine-ki-ihn-schreiben) · [Wie es weitergeht](#wie-es-weitergeht)

## 1. Öffne die Spielwiese

**Öffne die [Spielwiese](https://dennis-otto.github.io/homedarts-for-autodarts/playground/index.html?lang=de).** Dort läuft ein 501 in *My first skin*. Sein Code steht daneben, auf einem Handy darunter.

<img src="images/de/first-skin-start.png" alt="Die Spielwiese, wie sie sich öffnet: links die Anzeigetafel auf einem Fernseher, darunter die Schaltflächen, um das Spiel abzuspielen und zu einem Ereignis zu springen; rechts der Code von My first skin, darüber seine Farben" width="760">

Sieh dich um: *Pause* hält das Spiel an, und *180*, *Überworfen* oder *Killer* unter *Zeig mir* springen zu diesem Moment. Wähle dann oben wieder *501, 2 Legs zum Sieg*.

## 2. Ändere etwas

Jede Änderung zeigt sich sofort, und dein Browser behält sie.

- **Eine Farbe:** Wähle unter *Farben in dieser Datei* das gelbe Feld *accent* und nimm eine andere. Der Rahmen um *Neues Spiel* übernimmt sie, und das Feld mit der Summe der Aufnahme bekommt einen Ton davon.
- **Eine Idee:** Wähle unter dem Code, bei *Ideen zum Ausprobieren*, erst *Größere Punktzahlen*, dann *Die Punktzahl am Zug leuchten lassen*. Der Code ändert sich, und die Stelle ist markiert, so siehst du, wie es geht. Das Leuchten nimmt die Farbe, die du gerade gewählt hast; später hat es zwei eigene Felder, *color* und *text-shadow*. Eine Idee, die du genommen hast, verschwindet aus der Liste.
- **Von Hand:** Such `${side.name}` gegen Ende des Codes, und schreib 🎯 und ein Leerzeichen davor: Kopier die Dartscheibe von hier. Jetzt steht sie vor jedem Namen.
- **Sieh ihn dir auf jedem Bildschirm an:** *Alle*, über der Anzeigetafel, zeigt Fernseher, Tablet, Handy und eine Spalte zugleich.

**Etwas ist schiefgegangen?** Über dem Code steht, was und in welcher Zeile. **Strg+Z** im Code, auf einem Mac **⌘+Z**, nimmt eine Änderung nach der anderen zurück. *Beginne mit* → *Mein erster Skin* fängt neu an, und *Zurück zum Code davor* daneben bringt deinen wieder.

## 3. Gib ihm einen Namen

Schreib oben im Code in zwei Zeilen einen eigenen Namen, hier *Neon*:

```js
  id: "neon",
  name: "Neon",
```

<img src="images/de/first-skin-name.png" alt="Die Zeile Neon 0.1.0 läuft, darunter der Code des Skins mit der id neon und dem name Neon in seinen ersten Zeilen, und die Schaltflächen, um ihn zu kopieren und herunterzuladen" width="480">

- **`id`** ist für den Computer: Kleinbuchstaben, Ziffern und Bindestriche. Dashboards kennen den Skin daran, darum ändert sie sich später nie.
- **`name`** ist, was Leute lesen, und kann alles sein.
- **`issues`**, ein paar Zeilen weiter unten, kann bleiben, wie es ist. Das ist die Seite, auf der andere melden, was nicht stimmt, und du brauchst sie erst, wenn du [deinen Skin weitergibst](#7-gib-ihn-weiter).

## 4. Prüfe ihn

An deinem Board siehst du deine Spiele. **Wähle *Prüfe meinen Skin***, weiter unten: Das zeichnet jeden Zug von 38 Spielen, auf Fernseher, Tablet, Handy und in einer Spalte, mit acht Spielern, langen Namen und in fünf Sprachen. Es dauert eine halbe Minute.

<img src="images/de/first-skin-check.png" alt="Prüfe meinen Skin ist fertig: Nichts zu beanstanden. Dein Skin zeichnet jedes Spiel auf jedem Bildschirm" width="760">

**Du bist den Schritten bis hier gefolgt?** Dann steht dort *Nichts zu beanstanden*, wie hier, und du kannst weitermachen.

**Du änderst später mehr, und es findet etwas?** Dann sieht es so aus. Für das Bild haben wir absichtlich einen Fehler gemacht: In der Zeile der Styles, die mit `b {` beginnt, war die Größe der Punkte `min(3.6em, 46cqw / var(--columns))`, also nie breiter als ihr Platz. Jetzt ist sie `3em`.

<img src="images/de/first-skin-mistake.png" alt="Prüfe meinen Skin nach dem absichtlichen Fehler: Mit vier Spielern auf einem Fernseher sind Punkte wie 226 rechts abgeschnitten. Jeder Fund sagt, was zu tun ist, und hat eine Schaltfläche Zeigen" width="760">

- **Was dort steht:** was nicht stimmt, wo, und was hilft. Ein Fehler zeigt sich oft an mehreren Stellen: Hier sind die Punkte im Element `<b>` zu breit für vier Spieler auf einem Fernseher, und bei Killer schieben sie die Zeile unter sich aus dem Bild. ***Zeigen*** bringt dich zu dem Moment und markiert ihn.
- **Was zu tun ist:** Was *zu beheben* ist, scheitert oder ist nicht zu sehen. Sieh dir jeden anderen Fund mit *Zeigen* an, und entscheide.

## 5. Bring ihn auf deine Anzeigetafel

1. **Wähle *Herunterladen*** unter dem Code. Du bekommst eine Datei, `homedarts-neon.js`.
2. **Leg sie in den Ordner `www`** deiner Home-Assistant-Konfiguration, also in dem Ordner, in dem auch `configuration.yaml` liegt. Mit der App *File editor*, die du unter **Einstellungen → Apps** installierst, wenn du sie noch nicht hast: Öffne sie in der Seitenleiste, wähle oben links den Ordner, öffne `www`, oder leg ihn dort mit *New folder* an, und wähle *Upload file*. Eine Netzwerkfreigabe geht auch.
3. **Sieh nach, ob sie da ist:** Öffne `/local/homedarts-neon.js` hinter der Adresse deines Home Assistant, etwa `http://homeassistant.local:8123/local/homedarts-neon.js`. Du siehst deinen Code. Dass ein 🎯 dort seltsam aussieht, macht nichts. Dort steht *404: Not Found*? Dann starte Home Assistant einmal neu, unter **Einstellungen → System** mit der Schaltfläche oben rechts: Es sucht den Ordner `www` nur beim Start.
4. **Sag den Dashboards davon.** Eine Datei, die sie laden, heißt dort *Ressource*. Wähle diese Schaltfläche, dann **Ressource hinzufügen**, gib `/local/homedarts-neon.js` ein, wähle **JavaScript-Modul** und dann **Erstellen**. Home Assistant warnt vor Dateien, die du nicht kennst; diese ist deine:

    [![Öffne deine Home-Assistant-Instanz und zeige die Ressourcen deiner Dashboards.](https://my.home-assistant.io/badges/lovelace_resources.svg)](https://my.home-assistant.io/redirect/lovelace_resources/)

    Ohne die Schaltfläche: **Einstellungen → Dashboards**, Menü (⋮) → **Ressourcen**.

    <img src="images/de/first-skin-resource.png" alt="Der Dialog von Home Assistant, der eine Ressource hinzufügt, mit der Adresse /local/homedarts-neon.js und JavaScript-Modul als Typ" width="440">

5. **Lade die Seite deiner Anzeigetafel neu,** und wähle deinen Skin unter **Aussehen**:

    - Auf der Anzeigetafel selbst öffnest du **Menü → [Ton & Show](scoreboard.de.md#ton-und-show) → Aussehen** und wählst *Neon*. **10 Sekunden ausprobieren** zeigt ihn, bevor du dich entscheidest.
    - Im [automatischen Dashboard](cards.de.md#automatisches-dashboard) wählst du oben rechts den Stift, auf einem Handy das Menü (⋮) → **Dashboard bearbeiten**. Öffne *Ansicht Anzeigetafel*, wähle *Neon* unter *Aussehen*, und dann **Speichern**.
    - In einem eigenen Dashboard steht *Aussehen* im Editor der Anzeigetafel-Karte.

    <img src="images/de/first-skin-look.png" alt="Der Editor des automatischen Dashboards: Im Abschnitt Ansicht Anzeigetafel zeigt Aussehen Neon" width="440">

6. **Starte ein 501** mit *Neues Spiel* auf der Anzeigetafel. Dein Bild zeigt sich während eines Spiels; alles andere hat deine Farben.

## 6. Mach am Board weiter

**Öffne deine Anzeigetafel mit `?homedarts_skin=live` am Ende ihrer Adresse,** etwa `http://homeassistant.local:8123/dein-dashboard/scoreboard?homedarts_skin=live`. Sobald sich die Datei in `www` ändert, zeigt diese Seite sie eine Sekunde später, mitten im Spiel, und sagt in einer Ecke, was daraus geworden ist.

<img src="images/de/first-skin-live.png" alt="Die Anzeigetafel in Home Assistant mit dem Skin Neon in einem 501, die Punkte groß und leuchtend; unten in der Ecke steht Live, die Uhrzeit und dass Neon 0.1.0 da ist" width="760">

- **Eine kleine Änderung:** Öffne die Datei im *File editor*, ändere sie und speichere.
- **Eine größere:** Mach auf der Spielwiese weiter, die deinen Code noch hat. Dann *Herunterladen*, und die Datei wieder hochladen. Sie muss `homedarts-neon.js` heißen: Ein Browser nennt die zweite gern `homedarts-neon (1).js`.
- **Du hast sie im *File editor* geändert?** Mit *Dateien öffnen …* kommt sie zurück auf die Spielwiese.

**Wenn du fertig bist,** gib der Datei eine neue Adresse: Öffne wieder die Ressourcen, wähle deine Zeile, schreib `/local/homedarts-neon.js?v=2` und wähle **Aktualisieren**. Jede Seite ohne `?homedarts_skin=live` behält sonst bis zu einen Monat lang die alte Datei. Beim nächsten Mal ist es `?v=3`.

## 7. Gib ihn weiter

Andere installieren einen Skin aus seinem *Repository*, einem Ordner auf GitHub, den jeder sehen kann, und deine nächste Version bekommen sie mit einem Klick. In Home Assistant erledigt das der *Marketplace*. Du brauchst ein Konto bei [GitHub](https://github.com), das nichts kostet.

**Die [Vorlage für Skins](https://github.com/Dennis-Otto/homedarts-skin-template) richtet dir im Browser alles ein,** in ein paar Minuten und ohne dass du Git kennen musst: dein Repository, eine Prüfung jeder Änderung, eine Readme mit Bildern deines Skins und eine Schaltfläche zum Veröffentlichen. Ihre Seite führt dich vom ersten Klick bis zum Release, und um `issues` und die Version kümmert sie sich. Dein Code kommt mit *Code kopieren* von der Spielwiese dorthin.

**Du installierst deinen eigenen Skin auch von dort?** Dann nimm vorher deine Zeile aus den Ressourcen, sonst hast du ihn doppelt.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/de/skin-way-dark.png">
  <img src="images/de/skin-way-light.png" alt="Wie ein Skin von der Spielwiese zu anderen kommt: Auf der Spielwiese änderst du einen Skin und prüfst ihn. Von dort geht es auf zwei Wegen weiter. Herunterladen gibt dir die Datei für den Ordner www deines eigenen Home Assistant, und deine Anzeigetafel trägt ihn. Die Vorlage für Skins macht dir ein eigenes Repository auf GitHub. Dort wird jede Änderung geprüft, und Publish macht ein Release. Der Marketplace bringt ihn zu anderen, und zu dir." width="420">
</picture>

## Lass eine KI ihn schreiben

Jede KI, mit der du chatten kannst, ist recht, etwa Claude, ChatGPT oder Gemini.

1. **Wähle auf der Spielwiese *Für eine KI kopieren*.** Damit hast du deinen Code, die Adresse der Regeln für Skins und alles, was gerade nicht stimmt. Dein Skin hat aus Schritt 3 dieser Seite schon seinen eigenen Namen? Für einen weiteren gib ihm vorher eine neue `id` und einen neuen `name`, sonst nimmt er den Platz des letzten ein.
2. **Füge es in den Chat ein, und sag darunter, was dir vorschwebt.** Je genauer du es beschreibst, desto besser:

    > Er soll aussehen wie ein alter Flipper: eine dunkelblaue Wand, die Punkte in leuchtend orangen Lampen. Wer wirft, hat ein Licht, das um den Rahmen läuft. Nach dem Überwerfen flackern die Lampen einmal.

3. **Kopiere die Antwort, und wähle auf der Spielwiese *Über den Code einfügen*.** Du kannst die ganze Antwort kopieren: Die Seite nimmt sich den Code heraus, solange die ganze Datei darin steht. Antwortet eine KI nur mit einem Teil, hilft *Schreib die ganze Datei*. Der Skin läuft sofort.
4. **Wähle *Prüfe meinen Skin*,** dann *Als Text kopieren*, und füge auch das in den Chat ein: *Bitte behebe das.* Dann wieder Schritt 3. Zwei oder drei Runden sind normal. Es gibt kein *Als Text kopieren*? Dann stimmt alles, und [Schritt 5](#5-bring-ihn-auf-deine-anzeigetafel) bringt deinen Skin auf die Anzeigetafel.

- **Eine Antwort ist schlechter als die davor?** Wähle *Zurück zum Code davor*, oder klick in den Code und drück **Strg+Z**.
- **Er gefällt dir nicht?** Sag es, mit deinen Worten: *Die Namen sind zu klein*, *ruhiger*, *mehr wie in den Achtzigern*. So wird er gut.
- **Deine KI kann keine Adressen öffnen?** [Speichere die Regeln](skins/homedarts-skins.txt) als Datei, und gib ihr die: die Regeln, alle Felder, Beispiele und den Stand jedes Spiels, auf Englisch.
- **Deine KI arbeitet auf deinem Computer,** etwa Claude Code oder Codex? Lass sie den Skin in einen Ordner schreiben. Wähle in Chrome oder Edge auf der Spielwiese *Einem Ordner folgen …* und dann diesen Ordner: Du siehst jeden Schritt. Sie kann [den Skin selbst prüfen](skins.de.md#prüfen), auch mit Bildern.

## Wie es weitergeht

- **Mehr, was du zeigen kannst:** den Schnitt, die Legs, die Felder, auf die zu zielen ist, die Zeichen bei Cricket, die Leben bei Killer: [Eine Szene](skins.de.md#eine-szene).
- **Dinge, die sich bewegen:** Darts, die hineinfliegen, ein Board, das du selbst zeichnest: [Szenen, die leben](skins.de.md#szenen-die-leben).
- **Ein größeres Beispiel zum Abschauen:** *Kreide* unter *Beginne mit* zeichnet jedes Spiel und hat eine eigene Schrift.
- **Du kommst nicht weiter?** [Frag uns](https://github.com/Dennis-Otto/homedarts-for-autodarts/discussions), mit deinem Code.
