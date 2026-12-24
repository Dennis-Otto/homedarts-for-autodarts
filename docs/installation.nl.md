---
description: "Installeer HomeDarts for Autodarts uit de Marketplace en voeg je bord toe via zijn adres in je netwerk. Geen Autodarts-login, wachtwoord of API-sleutel nodig."
---

# Installatie en instellen

[← Documentatie](README.md) · [English](installation.md)

Deze pagina beschrijft het installeren en het toevoegen van een bord. Het opnieuw configureren, de opties van het bord, de overstap naar Board Manager 2, de update vanaf versie 1.x, de overstap vanaf de oorspronkelijke integratie en het verwijderen staan op de [Engelse pagina](installation.md#reconfigure).

## Vereisten

- **Home Assistant:** **2026.8** of nieuwer ([waarom 2026.8](decisions/0022-home-assistant-2026-8-as-the-oldest-release.md), in het Engels)
- **Autodarts-bord:** Ingesteld en werkend in de Board Manager van Autodarts: **Board Manager 2**, Autodarts 2 zonder scherm (headless, aanbevolen, getest tot 2.1.0; spelers gebruiken hem met 3.0.1 en 3.0.2), of de klassieke **Board Manager 1**. Volgens spelers werkt ook **Autodarts Desktop**: 2.0.2 op Linux en 2.1.1 op Windows. **Autodarts X** van Winmau werkt volgens een speler ook: via wifi, met Autodarts 3.0.2 zonder scherm op een andere computer of in een virtuele machine. De andere apparaten van Winmau zijn nog niet getest; [laat ons weten](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/new?template=board_compatibility.yml) hoe het met de jouwe werkt. **Autodarts Lens** heeft geen Board Manager, dus de darts voer je met de hand in, zoals zonder Autodarts
- **Netwerk:** Home Assistant bereikt de bord-pc in het lokale netwerk, standaard op TCP-poort **3180**
- **Dartbord met Bluetooth:** Een Unicorn Smartboard, of *(experimenteel)* een Granboard, een DARTSLIVE Home of een bord van de app Smartness of SDBplay, binnen bereik van de Bluetooth van Home Assistant, zie [Dartboards over Bluetooth](bluetooth.md)
- **Zonder Autodarts:** Elk dartbord: je voert de darts in op een toetsenblok, zie [Play without Autodarts](without-autodarts.md); dan heb je geen pc bij het bord en geen netwerk naar het bord nodig

De integratie heeft **geen Autodarts-login, wachtwoord of API-sleutel** nodig. Ze verandert nooit de registratie van je bord bij Autodarts. Ze heeft ook geen koppeling met de cloud van Autodarts: Autodarts geeft geen client-ID's uit aan integraties van derden ([beslissing 0025](decisions/0025-no-cloud-link.md), in het Engels).

De Autodarts-software op de bord-pc heeft wel een **Autodarts-account** nodig: je logt in, of vult een bord-ID en een API-sleutel in, wanneer je het bord daar instelt. In de [veelgestelde vragen](faq.nl.md#werkt-het-zonder-internet) staat wat er zonder internet werkt.

## Installeren

### Via de Marketplace (aanbevolen)

[![Open je Home Assistant en toon deze repository in de Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Dennis-Otto&repository=homedarts-for-autodarts&category=integration)

1. Selecteer de knop hierboven, of open **Instellingen → Marketplace** in Home Assistant, zoek naar **HomeDarts** en open de integratie.
2. Selecteer **Installeren**, en in het venster nog eens **Installeren**.
3. Start Home Assistant opnieuw als het daarom vraagt.

Home Assistant 2026.10 en ouder hebben nog geen Marketplace. Installeer daar [HACS](https://hacs.xyz) en volg daarin dezelfde stappen, met **Download** in plaats van **Installeren**. Werk je Home Assistant bij naar een versie met de Marketplace, dan neemt die over wat HACS heeft geïnstalleerd, met de updates.

De Marketplace toont nieuwe versies als update onder **Instellingen → Updates**. Het updatevenster toont de release notes. De Marketplace installeert het ondertekende releasepakket `homedarts.zip`, hetzelfde bestand als bij een [handmatige installatie](#handmatig).

De integratie staat sinds 20 oktober 2026 in de catalogus ([hacs/default#11306](https://github.com/hacs/default/pull/11306)). Had je haar eerder via een link als aangepaste repository toegevoegd, dan hoef je niets te doen: ze telt als repository van de catalogus en behoudt je installatie en de updates.

Wil je bèta's testen? [Betas for testers](installation.md#betas-for-testers) legt uit hoe de Marketplace ze aanbiedt.

### Handmatig

1. Download `homedarts.zip` van de nieuwste release op [GitHub](https://github.com/Dennis-Otto/homedarts-for-autodarts/releases). Het bevat de bestanden van de integratie, zonder map eromheen.
2. Maak de map `custom_components/homedarts` in je Home Assistant-configuratie en pak het bestand daar uit. Het resultaat is `config/custom_components/homedarts/manifest.json`.
3. Start Home Assistant opnieuw.

De releaseworkflow ondertekent elk pakket: `gh attestation verify homedarts.zip --repo Dennis-Otto/homedarts-for-autodarts` controleert met de GitHub CLI dat het uit deze repository is gebouwd, zie [signed release packages](releases.md#signed-release-packages).

## Je bord toevoegen

[![Open je Home Assistant en begin met het instellen van HomeDarts for Autodarts.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=homedarts)

Er zijn drie manieren om een Autodarts-bord toe te voegen. Ze eindigen allemaal met hetzelfde, volledig lokale bord. Een [dartbord zonder Autodarts](#4-een-dartbord-zonder-autodarts) en een [dartbord via Bluetooth](#5-een-dartbord-via-bluetooth) hebben hun eigen manier.

Welke manier bij je bord past:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/en/add-board-dark.png">
  <img src="images/en/add-board-light.png" alt="Which way to add a board: a dartboard without Autodarts gets the fourth way, Dartboard without Autodarts, and its darts are entered on the keypad; one with Bluetooth, such as a Granboard, gets the fifth, Dartboard over Bluetooth, and sends its darts itself. An Autodarts board with Board Manager 2 usually appears by itself as Autodarts board found under Discovered: select Add and confirm. Otherwise, enter the address of the board PC if you know it, or search for boards on this network, which opens the address form when it finds no board. Every way with Autodarts ends with the same local board, one device with all its entities" lang="en" width="480">
</picture>

<img src="images/en/setup-menu.png" alt="Het menu voor het instellen van HomeDarts: borden zoeken in dit netwerk, een bordadres invoeren, een dartbord via Bluetooth of een dartbord zonder Autodarts" width="580">

### 1. Automatisch gevonden (Board Manager 2)

Board Manager 2 meldt zich in het netwerk aan (mDNS, `_autodarts-board._tcp`). Home Assistant toont dan **Autodarts Board** met het adres onder **Instellingen → Apparaten en diensten → Ontdekt**. Selecteer **Voeg toe** en bevestig **Autodarts-bord gevonden**. Het venster noemt het adres, de versie van de Board Manager en het aantal camera's.

Krijgt het bord later een nieuw IP-adres, dan biedt een reparatie het aan, *Autodarts-bord gevonden op een nieuw adres*: bevestig het, en het bord verbindt daar. Home Assistant vraagt het eerst, omdat elk apparaat in je netwerk een bord kan aankondigen.

### 2. Borden zoeken in dit netwerk

Kies **Borden zoeken in dit netwerk**. De integratie vraagt de openbare zoekdienst van Autodarts, die ook de Board Manager-app gebruikt, welke borden vanaf je internetverbinding zijn geregistreerd. Kies je bord, en de integratie maakt er lokaal verbinding mee. De vermelding en het apparaat krijgen de naam die het bord bij Autodarts heeft.

> De zoekdienst ziet je openbare IP-adres, zoals elke website. Er wordt niets anders verstuurd. Is de dienst niet bereikbaar of vindt hij geen nieuw bord, dan gaat in plaats daarvan het adresformulier open.

### 3. Het bordadres invoeren

Kies **Bordadres invoeren** en voer het IP-adres of de hostnaam van de bord-pc in, bijvoorbeeld `192.0.2.10` of `autodarts.local`. Het adres dat je browser voor Board Manager toont, zoals `http://192.0.2.10:3180`, werkt ook. De poort is normaal **3180**.

<img src="images/en/setup-local.png" alt="Het formulier om het adres en de poort van de Board Manager in te voeren" width="580">

De integratie leest het ID van het bord uit de Board Manager. Ze weigert adressen die niet bereikbaar zijn of waar nog geen bord is ingesteld.

> **Tip:** geef de bord-pc een vast IP-adres in je router. Met Board Manager 2 biedt een reparatie het nieuwe adres aan als het verandert.

### 4. Een dartbord zonder Autodarts

Kies **Dartbord zonder Autodarts: elke dart zelf invoeren** en geef het bord een naam, zoals *Garage*. Je voert de darts in op het toetsenblok van de livekaart en het scorebord, en de spellen, de training en de statistieken werken zoals met Autodarts; [Play without Autodarts](without-autodarts.md) legt alles uit. Je kunt er meerdere hebben, naast Autodarts-borden, en elk kan later [zijn Autodarts-bord krijgen](without-autodarts.md#autodarts-later).

<img src="images/en/setup-manual.png" alt="Het formulier voor een dartbord zonder Autodarts, met de naam Dartboard ingevuld" width="580">

### 5. Een dartbord via Bluetooth

Zet het bord aan. Home Assistant vindt het vanzelf en biedt het aan onder **Instellingen → Apparaten en diensten → Ontdekt**: selecteer **Voeg toe**. Kies anders **Dartbord via Bluetooth (experimenteel)** en dan het bord. Home Assistant heeft een Bluetooth-adapter of een Bluetooth-proxy van ESPHome binnen bereik van het bord nodig, en de app van de fabrikant mag niet met het bord verbonden zijn. [Dartboards over Bluetooth](bluetooth.md) noemt de borden en laat de rest zien.

### Na het instellen

Home Assistant maakt één apparaat, genoemd naar je bord, met alle [entiteiten](entities.md). Voor een dashboard met alles ga je naar **Instellingen → Dashboards → Voeg dashboard toe → HomeDarts**, zoals het venster aan het eind van het instellen zegt: het [automatische dashboard](cards.md#automatic-dashboard) bouwt zijn weergaven op uit je borden. Op een eigen dashboard vindt **Voeg kaart toe** de kaarten als je zoekt naar *HomeDarts*; zie de [handleiding van de kaarten](cards.md).

[Van nul tot het scorebord](getting-started.nl.md) gaat verder met het scorebord op een tablet en je eerste spel.
