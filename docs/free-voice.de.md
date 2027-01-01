---
description: "Eine kostenlose Stimme für deinen Dart-Caller in Home Assistant, Schritt für Schritt: Piper zu Hause oder ein selbst erfundener Showmaster von ElevenLabs."
---

# Eine kostenlose Stimme für deinen Caller

[← Dokumentation](README.de.md) · [English](free-voice.md)

Dein Caller klingt wie ein Navi? Das muss nicht sein, und bezahlen musst du dafür auch nichts. Such dir einen der beiden Wege aus. Du kannst später jederzeit wechseln oder beide Stimmen behalten.

**Du willst sofort etwas hören?** [Lade eine fertige Stimme](#eine-fertige-stimme): antippen, anhören, laden. Sie kostet auch nichts und braucht keinen der beiden Wege.

| Was dir wichtig ist | Piper | Deine eigene Stimme |
| --- | --- | --- |
| So klingt sie | Freundlich, ein wenig nach Computer | Wie im Fernsehen |
| Geht das kostenlos? | Ja | Das sollte gehen, ausprobiert hat es noch niemand |
| Was du brauchst | Nur Home Assistant | Ein kostenloses Konto bei ElevenLabs |
| Was du tun musst | Installieren, auswählen, aufnehmen | Einmal fünf Schritte, der Rest kommt von selbst in den Monaten danach |
| Die Namen deiner Spieler | Ja | Ja |
| Wo sie aufgenommen wird | Bei dir zu Hause | Im Internet, bei ElevenLabs |
| Was sie nicht kann | Schauspielern wie ein Mensch | Alles auf einmal: Kostenlos gibt es jeden Monat nur ein Stück |

Was aufgenommen ist, spricht bei beiden bei dir zu Hause, auch ohne Internet.

**Du willst einfach nur Darts werfen?** Nimm Piper. **Du willst eine Show?** Erfinde deine eigene Stimme. Ob sie mit einem kostenlosen Konto auch hier spricht, [weißt du nach dem ersten Anhören](#geht-das-wirklich-kostenlos).

Das alles steht auch in den Einstellungen des Callers, solange du noch keine bessere Stimme hast:

<img src="images/de/free-voice-ways.png" alt="Die Einstellungen des Callers unter Bessere Stimme aufnehmen, überschrieben mit So bekommst du eine Stimme, die nichts kostet: Fertige Stimme laden, mit dem Knopf Stimmen ansehen, Piper, die Stimme zu Hause, mit dem Knopf Piper holen, und darunter Deine eigene, frei erfunden, mit dem Knopf Zeig mir, wie" width="480">

**Auf dieser Seite:** [Eine fertige Stimme](#eine-fertige-stimme) · [Piper](#piper-die-stimme-zu-hause) · [Deine eigene Stimme](#deine-eigene-stimme-von-elevenlabs) · [Beschreibungen zum Kopieren](#beschreibungen-zum-kopieren) · [Was du kostenlos bekommst](#was-du-kostenlos-bekommst) · [Geht das wirklich?](#geht-das-wirklich-kostenlos)

## Eine fertige Stimme

HomeDarts bietet sechs Stimmen an, die schon jemand aufgenommen hat. Jede spricht alle Ansagen und Sprüche ihrer Sprache, außer denen für Erwachsene:

| Stimme | Sprache | Größe |
| --- | --- | --- |
| Thorsten | Deutsch | 30 MB |
| Cori | Englisch, britisch | 31 MB |
| LJ Speech | Englisch, amerikanisch | 32 MB |
| davefx | Spanisch | 29 MB |
| SIWIS | Französisch | 27 MB |
| Pim | Niederländisch | 38 MB |

Für Polnisch nutze eine polnische Stimme auf deinem Gerät oder nimm ein eigenes Paket auf. Ein geteiltes polnisches Paket gibt es noch nicht.

1. Tippe in den Einstellungen des Callers unter **Stimme** auf **Stimmen von anderen**. Das können nur Administratoren.
2. Tippe neben der Stimme, die du willst, auf **Ansehen** und dann auf **Anhören**.
3. Tippe auf **Diese Stimme laden**, und speichere.

Danach spricht sie bei dir zu Hause, auch ohne Internet. Die Namen deiner Spieler kennt sie noch nicht: Die sagt sie, wenn auch Piper bei dir läuft und du auf **Namen deiner Spieler ergänzen** tippst. In allen sechs spricht ein Computer. Auf der [Seite der Stimmen](https://github.com/Dennis-Otto/homedarts-voices/blob/main/README.de.md) steht, aus wessen Aufnahmen jede entstanden ist und was du sonst mit ihr tun darfst.

## Piper, die Stimme zu Hause

1. Öffne in Home Assistant **Einstellungen**, **Apps**, such dort **Piper**, installiere und starte es.
2. Öffne **Einstellungen**, **Geräte & Dienste**. Home Assistant zeigt Piper dort von selbst: Tippe auf **Hinzufügen**.
3. Öffne in HomeDarts die Einstellungen des Callers und tippe auf **Bessere Stimme aufnehmen**. Piper steht jetzt da.
4. Wähl eine Stimme, tippe auf **Anhören** und dann auf **Diese Stimme aufnehmen**. Nach ein paar Minuten ruft dein Caller mit ihr.

<img src="images/de/caller-voice.png" alt="Piper in den Einstellungen des Callers: darüber Sachlich, Lebendig und Party, darunter die Stimme Thorsten emotional mit einem Knopf zum Anhören für jede ihrer sieben Stimmungen, von Ruhig bis Müde, und die Knöpfe Anhören und Diese Stimme aufnehmen" width="480">

Auf Deutsch steht *thorsten_emotional* ganz vorn. Diese Stimme kennt sieben Stimmungen: Sie jubelt, flüstert und ist auch mal beleidigt. Auf Englisch ist es *semaine* mit vier Stimmungen.

Läuft dein Home Assistant ohne Apps, etwa in einem eigenen Container? Dann hilft die [Seite von Home Assistant über Piper](https://www.home-assistant.io/integrations/piper/).

## Deine eigene Stimme, von ElevenLabs

Du beschreibst, wen du dir vorstellst, und ElevenLabs macht eine Stimme daraus, die es nur bei dir gibt. Durch dieselben fünf Schritte führen dich auch die Einstellungen des Callers, mit einem Knopf für jede Seite, die du brauchst: Tippe dort auf **Zeig mir, wie**.

<img src="images/de/free-voice-steps.png" alt="Die fünf Schritte in den Einstellungen des Callers: Konto, Stimme mit sieben Ideen wie Showmaster und Roboter und der Beschreibung zum Kopieren, Schlüssel, Verbinden und Aufnehmen, jeder mit dem Knopf, den er braucht" width="480">

### 1. Ein Konto anlegen

Öffne [elevenlabs.io](https://elevenlabs.io/app/sign-up) und leg ein kostenloses Konto an.

### 2. Die Stimme erfinden

Die erste Stimme machst du auf der Seite von ElevenLabs, denn ein Konto ganz ohne Stimme nimmt Home Assistant nicht an.

1. Kopier dir unten eine der [Beschreibungen](#beschreibungen-zum-kopieren), oder schreib deine eigene.
2. Öffne [Voice Design](https://elevenlabs.io/app/voice-lab?create=true&creationType=voiceDesign). Von Hand kommst du über **Voices**, **My Voices**, **Add a new voice** und **Voice Design** dorthin.
3. Füg deine Beschreibung in das große Feld ein.
4. In das Feld **Text to preview** kommt, was die Stimme zur Probe sagt. Nimm [den Beispielsatz von unten](#der-beispielsatz-dazu) oder für den trockenen Experten [seinen eigenen](#der-beispielsatz-des-trockenen-experten). Jedes Zeichen davon zählt einmal, zusammen für alle drei Vorschläge.
5. Tippe auf **Generate voice** und hör dir die drei Stimmen an.
6. Wähl die beste, gib ihr einen Namen und speichere sie. Gefällt dir keine, tippe noch einmal.

### 3. Den Schlüssel holen

Mit dem Schlüssel darf Home Assistant deine Stimme benutzen.

1. Öffne [API Keys](https://elevenlabs.io/app/developers/api-keys) und leg einen neuen Schlüssel an.
2. Erlaube ihm *Text to Speech*, *Speech to Text*, *Voices*, *Models* und *User*. Mit *User* sagt dir HomeDarts, wie viele Zeichen du noch hast.
3. Lass bei **Expire After** die Einstellung **Never** stehen, sonst verstummt er irgendwann für neue Namen.
4. Kopier den Schlüssel. Zeig ihn niemandem: Er ist wie ein Passwort.

Willst du später noch mehr Stimmen erfinden, geht das direkt in HomeDarts, mit **Eine eigene Stimme erfinden**. Dafür braucht der Schlüssel *Voices* auch zum Schreiben und dazu *Voice Generation*.

### 4. Verbinden

Tippe in den Einstellungen des Callers unter **Bessere Stimme aufnehmen** auf **Mit ElevenLabs verbinden** und füg den Schlüssel ein. Er bleibt bei Home Assistant, HomeDarts sieht ihn nie.

### 5. Aufnehmen

1. Geh zurück zu **Bessere Stimme aufnehmen**. Deine Stimme steht jetzt da: Tippe auf **Anhören**.
2. Trag ein, wie viele Zeichen im Monat sie höchstens zählen darf. `10000` ist alles, was ein kostenloses Konto hat.
3. Die ganze Stimme passt nicht in einen Monat, also fragen die Einstellungen, ob fehlende Ansagen jeden Monat von selbst aufgenommen werden dürfen. Antworte mit **Ja**.
4. Tippe auf **Diese Stimme aufnehmen**. Fertig: Dein Caller spricht schon mit allem, was da ist.

## Beschreibungen zum Kopieren

Schreib einfach, wen du dir vorstellst: Frau oder Mann, alt oder jung, laut oder sanft. Bitte keine echten Personen nachmachen.

### Showmaster

```text
Ein Showmaster aus dem Fernsehen, etwa fünfzig, mit großer, warmer Stimme. Charmant, schlagfertig und immer mit einem Lächeln. Er spricht flott, macht vor großen Momenten eine Pause und ruft dann so laut, dass der Saal mitgeht.
```

### Trockener Experte

```text
Ein Fachkommentator aus dem Sportfernsehen, etwa fünfundfünfzig, mit tiefer, ruhiger, trockener Stimme. Völlig sachlich, nie aufgeregt und von nichts beeindruckt. Er spricht gleichmäßig, deutlich und eher langsam, ohne Lachen und ohne Begeisterung. Gerade weil er alles todernst sagt, ist es komisch.
```

### Stadionsprecher

```text
Ein Stadionsprecher mit tiefer, gewaltiger Stimme. Er zieht Namen und Zahlen in die Länge, wird dabei immer lauter und reißt alle mit. Dazwischen spricht er ruhig und klar.
```

### Alter Schiedsrichter

```text
Ein alter Schiedsrichter, etwa siebzig, mit rauer, warmer Stimme. Er hat alles schon gesehen, spricht ruhig und genau und hat dabei immer ein Augenzwinkern. Bei einer großen Zahl wird auch er laut.
```

### Kneipenwirt

```text
Ein Kneipenwirt um die sechzig, herzlich und laut, mit kratziger Stimme. Er redet, wie man am Tresen redet, lacht gern und freut sich mit jedem.
```

### Märchenonkel

```text
Ein Märchenerzähler mit weicher, tiefer Stimme. Er spricht langsam und geheimnisvoll, flüstert gern und macht aus jedem Wurf ein großes Abenteuer.
```

### Roboter

```text
Ein freundlicher Roboter aus einem alten Science-Fiction-Film. Blechern, abgehackt und sehr genau, mit trockenem Humor. Passiert etwas Großes, überschlägt sich seine Stimme vor Freude.
```

### Der Beispielsatz dazu

```text
Guten Abend, meine Damen und Herren! [shouts] Einhundertachtzig! [whispers] Alex braucht die Doppel zwanzig.
```

### Der Beispielsatz des trockenen Experten

Wer sich nie aufregt, soll auch in der Probe nicht rufen:

```text
Ich habe alle Darts gezählt. Irgendwann waren es Schafe. Der Dart muss in die Scheibe. Neun Jahre Studium.
```

## Was du kostenlos bekommst

Ein kostenloses Konto hat 10.000 Zeichen im Monat und drei Plätze für eigene Stimmen. HomeDarts nimmt das Wichtigste zuerst auf:

| Was er können soll | Fertig im |
| --- | --- |
| Die Namen deiner Spieler, alle Punkte und die großen Momente | 1. Monat |
| Dazu alle netten Sprüche | 4. Monat |
| Dazu die frechen | 5. Monat |
| Auch die ohne Filter | 6. Monat |
| Alles, auch Ragebait | 9. Monat |

Die Sprüche, die du am häufigsten hörst, kommen zuerst, die ersten schon im ersten Monat. Mit dem günstigeren Modell *Turbo* geht alles doppelt so schnell.

Was aufgenommen ist, bleibt für immer, auch wenn du dein Konto löschst. Neue Namen kosten nur ein paar Zeichen. Zeigst du ein Video mit deinem Caller im Internet, schreib *elevenlabs.io* in den Titel: Das verlangt ElevenLabs bei kostenlosen Konten.

## Geht das wirklich kostenlos?

Es sollte gehen, aber ausprobiert hat es noch niemand. ElevenLabs gibt kostenlosen Konten [drei Plätze für eigene Stimmen](https://elevenlabs.io/docs/overview/administration/billing) und schließt für den Schlüssel nur [die Stimmen seiner Bibliothek](https://elevenlabs.io/docs/overview/capabilities/voices) aus. Ausdrücklich steht aber nirgends, dass eine erfundene Stimme dort auch über den Schlüssel spricht.

Ob es klappt, weißt du nach dem ersten Tipp auf **Anhören**. Hörst du deine Stimme, ist alles gut. Sonst steht dort, dass ElevenLabs dein Konto diese Stimme nicht benutzen lässt, und HomeDarts fragt nicht weiter. Dann hast du zwei Möglichkeiten:

- **Nimm Piper.** Das geht immer.
- **Bezahl einen einzigen Monat.** Nimm in dieser Zeit alles auf, trag unter **Namen und Wörter** alle ein, die irgendwann mitspielen, und geh danach zurück ins kostenlose Abo. Dein Caller spricht mit allem weiter. In einem bezahlten Monat kannst du dir auch eine fertige Stimme [aus der Bibliothek](scoreboard.de.md#elevenlabs) aussuchen.
