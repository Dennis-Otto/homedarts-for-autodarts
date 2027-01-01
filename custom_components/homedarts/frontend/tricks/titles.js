/*
 * The titles of the tricks, each language with a joke of its own: what makes people smile in
 * one is no translation of the other. Kind, short, and clear to a grandmother and to a child.
 * A title is one line on a ribbon, so it has 24 letters at most.
 */

// English, German, Spanish, French, Dutch and Polish.
const LANGUAGES_OF_TITLES = ["en", "de", "es", "fr", "nl", "pl"];
const WORDS_OF_TRICKS = {
  three_doubles: ["Flying doubles!", "Doppeldecker!", "¡Dobles al vuelo!", "Haute voltige !", "Dubbeldekker!", "Latające duble!"],
  two_doubles: ["Tandem time!", "Doppelt hält besser!", "¡Vamos en tándem!", "En tandem !", "Op de tandem!", "Czas na tandem!"],
  three_triples: ["Triple alarm!", "Triple-Alarm!", "¡Alarma triple!", "Alerte aux triples !", "Tripelalarm!", "Potrójny alarm!"],
  three_twenties: ["The Roaring Twenties!", "Die wilden Zwanziger!", "¡Los locos años veinte!", "Les Années folles !", "De wilde jaren twintig!", "Szalone dwudziestki!"],
  three_of_a_kind: ["It’s triplets!", "Es sind Drillinge!", "¡Son trillizos!", "Ce sont des triplés !", "Het is een drieling!", "Trojaczki!"],
  same_bed: ["Knock, knock, knock!", "Klopf, klopf, klopf!", "¡Toc, toc, toc!", "Toc, toc, toc !", "Klop, klop, klop!", "Puk, puk, puk!"],
  shanghai_hand: ["Shanghai dragon!", "Shanghai-Drache!", "¡Dragón de Shanghái!", "Dragon de Shanghai !", "Shanghaidraak!", "Smok z Szanghaju!"],
  tight_group: ["Group hug!", "Gruppenkuscheln!", "¡Abrazo en grupo!", "Câlin collectif !", "Groepsknuffel!", "Przytulasy!"],
  neighbours: ["Lovely neighbours!", "Gute Nachbarn!", "¡Qué buenos vecinos!", "Fête des voisins !", "Gezellige buren!", "Mili sąsiedzi!"],
  world_tour: ["Globetrotters!", "Einmal um die Welt!", "¡La vuelta al mundo!", "Le tour du monde !", "Rondje om de wereld!", "Obieżyświaty!"],
  straight: ["What a straight!", "Straße frei!", "¡Todo recto!", "Belle suite, en route !", "Wat een straatje!", "Ale strit!"],
  both_bulls: ["Twice the bull!", "Der Stier ist los!", "¡Menudo toro!", "Quel taureau !", "De stier is los!", "Byk do kwadratu!"],
  all_red: ["Hot, hot, hot!", "Dreimal scharf!", "¡Cómo pica!", "Chaud devant !", "Heet, heter, heetst!", "Gorąco, gorąco!"],
  all_green: ["Green all the way!", "Grüne Welle!", "¡Todo en verde!", "Que des feux verts !", "Groene golf!", "Zielona fala!"],
  checkerboard: ["A splash of colour!", "Kunterbunt!", "¡Viva el color!", "Haut en couleur !", "Bonte boel!", "Eksplozja barw!"],
  sandwich: ["Dart sandwich!", "Einmal Dart-Sandwich!", "¡Marchando un bocata!", "Un sandwich, un !", "Broodje dart!", "Kanapka z lotek!"],
  upstairs: ["Onwards and upwards!", "Es geht aufwärts!", "¡Hacia arriba!", "Ça monte, ça monte !", "Trapje op!", "W górę i naprzód!"],
  slide: ["Wheeee!", "Rutschpartie!", "¡Al tobogán!", "Et ça glisse !", "Roetsj!", "Jazdaaa!"],
  rescue: ["Dart to the rescue!", "Super-Dart hilft!", "¡Al rescate!", "Superfléchette !", "Superpijl to the rescue!", "Lotka na ratunek!"],
  repdigit: ["Cheers to that!", "Schnapszahl! Prost!", "¡Chinchín!", "Tchin-tchin !", "Proost!", "Na zdrowie!"],
  ton: ["Right on the money!", "Genau hundert!", "¡Cien, ni más ni menos!", "Cent tout rond !", "Precies honderd!", "W punkt!"],
  echo: ["Echo … echo … echo", "Echo … Echo … Echo", "Eco … eco … eco", "Écho … écho … écho", "Echo … echo … echo", "Echo… echo… echo…"],
  copycat: ["Copycat!", "Nachgemacht!", "¡Copión!", "Copie-chat !", "Kopieerkat!", "Papuga!"],
  counter: ["Right back at you!", "Und Konter!", "¡Contraataque!", "Et la riposte !", "Pats! Terug!", "I wzajemnie!"],
  landing: ["Perfect landing!", "Punktlandung!", "¡Qué aterrizaje!", "Bel atterrissage !", "Zachte landing!", "Miękkie lądowanie!"],
  premiere: ["Curtain up!", "Vorhang auf!", "¡Arriba el telón!", "Grande première !", "Première!", "Kurtyna w górę!"],
  best_so_far: ["Flying high!", "Höhenflug!", "¡Por las nubes!", "Au septième ciel !", "Hoogvlieger!", "Wysokie loty!"],
  steady: ["Like clockwork!", "Wie ein Uhrwerk!", "¡Como un reloj!", "Une vraie horloge !", "Het loopt als een klok!", "Jak w zegarku!"],
  phoenix: ["Up from the ashes!", "Phönix ist zurück!", "¡Como el ave fénix!", "Tel un phénix !", "Uit de as herrezen!", "Powrót z popiołów!"],
  overtake: ["Beep beep! Overtaking!", "Auf der Überholspur!", "¡Adelantando!", "Attention, je double !", "Even inhalen!", "Pip, pip! Wyprzedzam!"],
  comeback: ["Turbo tortoise!", "Turbo-Schildkröte!", "¡Tortuga turbo!", "Tortue turbo !", "Turboschildpad!", "Turbożółw!"],
  long_night: ["Still burning bright!", "Dauerbrenner!", "¡Qué aguante!", "Toujours la flamme !", "Lange adem!", "Wciąż płonie!"],
  cheer_up: ["Chin up!", "Kopf hoch!", "¡Arriba ese ánimo!", "Allez, courage !", "Kop op!", "Głowa do góry!"],
  three_misses: ["A breath of fresh air!", "Luftnummer!", "¿Dónde está la diana?", "Courant d’air !", "Frisse lucht!", "Powiew świeżości!"],
  breakfast: ["Breakfast is ready!", "Frühstück ist fertig!", "¡A desayunar!", "Le petit déj’ est prêt !", "Ontbijt staat klaar!", "Śniadanie gotowe!"],
  lonely_one: ["Slow and steady!", "Einsame Spitze!", "¡Sin prisas!", "Rien ne sert de courir…", "Haastige spoed …", "Powoli do celu!"],
  wrong_door: ["Left with a neighbour!", "Beim Nachbarn abgegeben!", "¡Entregado al vecino!", "Livré chez le voisin !", "Bij de buren bezorgd!", "Zostawiono u sąsiada!"],
  crash: ["Pfffffft …", "Die Luft ist raus!", "¡Se desinfla!", "Pschitt !", "Leeg, pfff …", "Pfffffft…"],
  first_dart_bust: ["Hello, goodbye!", "Kurzbesuch!", "¡Hola y adiós!", "Coucou, au revoir !", "Hallo en doei!", "Cześć i pa!"],
  serial_bust: ["Overflowing again!", "Land unter!", "¡Se desborda!", "Ça déborde !", "Het bad loopt over!", "Znowu się przelewa!"],
  on_one: ["Last stop: number one!", "Endstation: 1", "Fin de trayecto: el 1", "Terminus : le 1 !", "Eindhalte: 1", "Ostatni przystanek 1!"],
  double_trouble: ["Tiptoed away!", "Auf Zehenspitzen weg!", "¡Se fue de puntillas!", "Parti en douce !", "Op kousenvoeten weg!", "Cichutko na palcach!"],
  wire: ["By a whisker!", "Um Haaresbreite!", "¡Por un pelo!", "À un cheveu près !", "Op een haartje na!", "O włos!"],
  bogey: ["Wrong room!", "Falsches Zimmer!", "¡Esta no es la puerta!", "Mauvaise chambre !", "Verkeerde kamer!", "Nie ten pokój!"],
  white_horse: ["White horse!", "Weißes Ross!", "¡Caballo blanco!", "Au galop, cheval blanc !", "Wit paard!", "Biały koń!"],
  closed_shop: ["Sorry, we’re closed!", "Heute Ruhetag!", "¡Cerrado por siesta!", "Fermeture annuelle !", "Even gesloten!", "Niestety zamknięte!"],
  hole_in_one: ["Hole in one!", "Ein Ass!", "¡Hoyo en uno!", "Trou en un !", "Hole-in-one!", "Za pierwszym razem!"],
  bunker: ["Off to the beach!", "Ab in den Sandkasten!", "¡A la playa!", "Vive la plage !", "Lekker naar het strand!", "Na plażę!"],
  home_run: ["Out of the park!", "Raus aus dem Stadion!", "¡Fuera del estadio!", "Hors du stade !", "Het stadion uit!", "Poza stadion!"],
  diet: ["Half a pizza left!", "Nur noch halbe Pizza!", "¡Queda media pizza!", "Reste une demi-pizza !", "Nog een halve pizza!", "Zostało pół pizzy!"],
  revenge: ["Revenge is sweet!", "Rache ist süß!", "¡Dulce venganza!", "Douce revanche !", "Wraak is zoet!", "Słodka zemsta!"],
  own_goal: ["Own goal, oops!", "Eigentor!", "¡Gol en propia puerta!", "But contre son camp !", "Eigen doelpunt!", "Ups, samobój!"],
  nine_lives: ["Nine lives!", "Sieben Leben!", "¡Siete vidas!", "Neuf vies !", "Negen levens!", "Dziewięć żyć!"],
  back_to_start: ["Back to square one!", "Zurück auf Anfang!", "¡Vuelta a empezar!", "Retour au départ !", "Terug naar af!", "Wracamy na start!"],
  seven_leagues: ["Seven-league boots!", "Siebenmeilenstiefel!", "¡Botas de siete leguas!", "Bottes de sept lieues !", "Zevenmijlslaarzen!", "Siedmiomilowe buty!"],
  pi: ["Easy as pi!", "Mathe-Genie!", "¡Genio de las mates!", "Un génie des maths !", "Wiskundewonder!", "Proste jak pi!"],
  answer: ["The answer to it all!", "Die Antwort auf alles!", "¡La respuesta a todo!", "La réponse à tout !", "Het antwoord op alles!", "Odpowiedź na wszystko!"],
  jackpot: ["Jackpot!", "Jackpot!", "¡Premio gordo!", "Jackpot !", "Jackpot!", "Rozbity bank!"],
  thirteen: ["Lucky thirteen, meow!", "Miau! Die Dreizehn!", "¡Trece, miau!", "Treize, miaou !", "Dertien, miauw!", "Szczęśliwa 13, miau!"],
  advent: ["Door number 24!", "Türchen 24!", "¡Casilla 24!", "La case numéro 24 !", "Vakje 24!", "Drzwi numer 24!"],
  night_owl: ["Night owls!", "Nachteulen!", "¡Aves nocturnas!", "Oiseaux de nuit !", "Nachtuilen!", "Nocne marki!"],
  fallen_dart: ["I quit!", "Ich kündige!", "¡Yo dimito!", "Je démissionne !", "Ik neem ontslag!", "Odchodzę!"],
  duel: ["High noon!", "Zwölf Uhr mittags!", "¡Duelo al sol!", "Duel au soleil !", "Klokslag twaalf!", "W samo południe!"],
  deck_chair: ["Wake me when it’s close!", "Weckt mich später!", "¡Despertadme luego!", "Réveillez-moi après !", "Maak me straks wakker!", "Obudźcie mnie na finisz!"],
  last_place: ["A medal for you too!", "Auch eine Medaille!", "¡También hay medalla!", "Médaille quand même !", "Ook een medaille!", "Dla Ciebie też medal!"],
  polite_applause: ["Applause (mandatory)", "Applaus (Pflicht)", "Aplausos (obligatorios)", "Bravo (obligatoire)", "Applaus (verplicht)", "Brawa obowiązkowe"],
  run_up: ["A run-up, and a miss!", "Mit Anlauf daneben!", "¡Carrerilla y fuera!", "Avec élan, à côté !", "Met aanloop ernaast!", "Z rozbiegu i… pudło!"],
  lucky_dart: ["Lucky. Lovely, though.", "Glück. Aber schön.", "Suerte. Pero bonita.", "Du bol. Mais du beau.", "Geluk. Maar wel mooi.", "Fart, ale jaki ładny!"],
  // The 1 stands for the misses of the match, see show/show.js.
  wall_ball: ["Wall 1, you 0", "Wand 1, du 0", "Pared 1, tú 0", "Mur 1, toi 0", "Muur 1, jij 0", "Ściana 1, Ty 0"],
  on_purpose: ["Meant that. Definitely.", "So gewollt. Bestimmt.", "Fue a propósito. Seguro.", "C’était voulu. Si, si.", "Was de bedoeling. Echt.", "Tak miało być. Serio."],
  bonus_card: ["Loyal customer!", "Treuer Stammkunde!", "¡Cliente fiel!", "Client fidèle !", "Trouwe klant!", "Stały klient!"],
  snoring_board: ["Do not disturb!", "Bitte nicht wecken!", "¡No molestar!", "Ne pas déranger !", "Niet storen!", "Nie przeszkadzać!"],
  cobwebs: ["Still alive!", "Er lebt noch!", "¡Sigue vivo!", "Toujours en vie !", "Hij leeft nog!", "Jeszcze żyję!"],
  // The second and the third one of an evening, for the gags that grow.
  breakfast_2: ["Second breakfast!", "Zweites Frühstück!", "¡Segundo desayuno!", "Deuxième petit déj’ !", "Tweede ontbijt!", "Drugie śniadanie!"],
  breakfast_3: ["Breakfast buffet!", "Frühstücksbuffet!", "¡Bufé de desayuno!", "Buffet du matin !", "Ontbijtbuffet!", "Szwedzki stół!"],
  three_misses_2: ["Even more fresh air!", "Noch mehr Frischluft!", "¡Cuánto aire fresco!", "Ça souffle encore !", "Nog meer frisse lucht!", "Jeszcze więcej tlenu!"],
  three_misses_3: ["It’s getting windy!", "Hier zieht’s gewaltig!", "¡Menudo vendaval!", "Quelle tempête !", "Het stormt hier!", "Ale wieje!"],
  sandwich_2: ["Double dart sandwich!", "Doppelt belegt, bitte!", "¡Bocata doble!", "Un double sandwich !", "Dubbel belegd, graag!", "Podwójna kanapka!"],
  sandwich_3: ["The sandwich tower!", "Der Sandwich-Turm!", "¡La torre de bocatas!", "La tour de sandwichs !", "De broodjestoren!", "Wieża z kanapek!"],
  // What every visit of a fever brings that has no other, see fever.py.
  gold_rush: ["Gold rush!", "Goldrausch!", "¡Fiebre del oro!", "La ruée vers l’or !", "Goudkoorts!", "Gorączka złota!"],
  // A trick that this card doesn't know yet.
  surprise: ["Surprise!", "Überraschung!", "¡Sorpresa!", "Surprise !", "Verrassing!", "Niespodzianka!"],
};

// The titles as texts of the cards, trick_three_doubles and so on, by language.
export const TITLES = Object.fromEntries(
  LANGUAGES_OF_TITLES.map((lang, index) => [
    lang,
    Object.fromEntries(Object.entries(WORDS_OF_TRICKS).map(([name, words]) => [`trick_${name}`, words[index]])),
  ])
);
