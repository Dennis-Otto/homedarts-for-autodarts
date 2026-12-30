"""Several takes of the great calls, each with words and a mood of its own.

A 180 that always sounds the same is no moment any more after the third, so a recorded pack
says the great calls in two or three ways. The first take is the call itself, in the words
of the translations; the takes here follow it, written in each language and not translated:
what sounds natural differs. An engine that acts gets `drawn` words, as long as a caller on
stage makes them and with a pause before the result; another would only stumble over them.

Every language has the same number of takes for a call, so that the files of a pack are the
same in all of them, and a take still says all of its call: "Game shot" and the leg, or the
number of points.
"""

from __future__ import annotations

from typing import NamedTuple

from .moods import Mood

# The legs whose number is called in more than one way; a match has seldom more.
TAKEN_LEGS = 5
# The key that stands for all of them, whose words have a place for the number.
LEG = "gameshot_l{number}_n"


class Take(NamedTuple):
    """The words of a take, its mood, and its words for an engine that acts, where they
    differ."""

    text: str
    mood: Mood
    drawn: str = ""


# The drawn words of the first takes, whose plain ones are in the translations. English words
# stay as they are in the other languages: "Gaaame" is no word that an engine knows there.
DRAWN = {
    "de": {
        "180": "Einhunderrrt... aaachtzig!",
        "gameshot": "Game shot... und das Leg!",
        LEG: "Game shot... und das {number} Leg!",
        "matchshot": "Game shot... und das Match!",
        "fever": "Paaarty-Fieber! Ab dem nächsten Dart: sechzig Sekunden Gold!",
    },
    "en": {
        "180": "One hundred... and eeeighty!",
        "gameshot": "Gaaame shot... and the leg!",
        LEG: "Gaaame shot... and the {number} leg!",
        "matchshot": "Gaaame shot... and the maaatch!",
        "gameon": "Gaaame on!",
        "fever": "Paaarty fever! From the next dart on, sixty golden seconds!",
    },
    "es": {
        "180": "¡Ciento... ocheeenta!",
        "gameshot": "¡Game shot... y el leg!",
        LEG: "¡Game shot... y el {number} leg!",
        "matchshot": "¡Game shot... y el partiiido!",
        "fever": "¡Fiebre de fieeesta! ¡Desde el próximo dardo, sesenta segundos de oro!",
    },
    "fr": {
        "180": "Cent... quatre-viiingts\u00a0!",
        "gameshot": "Game shot... et la manche\u00a0!",
        LEG: "Game shot... et la {number} manche\u00a0!",
        "matchshot": "Game shot... et le match\u00a0!",
        "fever": "C'est la fièèèvre\u00a0! Dès la prochaine fléchette, soixante secondes en or\u00a0!",
    },
    "pl": {
        "180": "Sto... osiemdziesiąt!",
        "gameshot": "Koniec... partia wygrana!",
        LEG: "Koniec... to była {number} partia!",
        "matchshot": "I po meczu... zwycięstwo!",
        "fever": "Gorączka imprezy! Od następnej lotki... złota minuta!",
    },
    "nl": {
        "180": "Honderd... taaachtig!",
        "gameshot": "Game shot... en de leg!",
        LEG: "Game shot... en de {number} leg!",
        "matchshot": "Game shot... en de wedstriiijd!",
        "fever": "Feeestkoorts! Vanaf de volgende pijl: zestig gouden seconden!",
    },
}

# What follows the first take, by the key of the call.
TAKES: dict[str, dict[str, tuple[Take, ...]]] = {
    "de": {
        "180": (
            Take(
                "Hundertachtzig! Unglaublich!",
                Mood.SHOUT,
                "Huuundertachtzig! Unglaublich!",
            ),
            Take("Ja! Einhundertachtzig!", Mood.SHOUT, "Jaaa! Einhundertaaachtzig!"),
        ),
        "140": (Take("Hundertvierzig! Stark!", Mood.EXCITED),),
        "100": (Take("Hundert! Schön geworfen.", Mood.HAPPY),),
        "0": (Take("Das waren null Punkte.", Mood.TEASING),),
        "busted": (
            Take("Oh nein, überworfen!", Mood.SURPRISED, "Oh neeein... überworfen!"),
            Take("Das war zu viel. Überworfen.", Mood.TEASING),
        ),
        "gameshot": (Take("Und aus! Das Leg ist entschieden!", Mood.EXCITED),),
        LEG: (Take("Und aus! Das {number} Leg ist entschieden!", Mood.EXCITED),),
        "matchshot": (
            Take("Aus und vorbei! Game shot, und das Match!", Mood.SHOUT),
            Take("Das war's! Das Match ist entschieden!", Mood.SHOUT),
        ),
    },
    "en": {
        "180": (
            Take(
                "Maximum! One hundred and eighty!",
                Mood.SHOUT,
                "Maaaximum! One hundred and eighty!",
            ),
            Take(
                "Yes! One hundred and eighty!",
                Mood.SHOUT,
                "Yeees! One hundred and eeeighty!",
            ),
        ),
        "140": (Take("One hundred and forty! Lovely darts!", Mood.EXCITED),),
        "100": (Take("One hundred! Nicely done.", Mood.HAPPY),),
        "0": (Take("Nothing there. No score.", Mood.TEASING),),
        "busted": (
            Take("Oh no, that's a bust!", Mood.SURPRISED, "Oh nooo... that's a bust!"),
            Take("Too many. No score.", Mood.TEASING),
        ),
        "gameshot": (Take("That's it! Game shot, and the leg!", Mood.EXCITED),),
        LEG: (Take("That's it! Game shot, and the {number} leg!", Mood.EXCITED),),
        "matchshot": (
            Take("It's all over! Game shot, and the match!", Mood.SHOUT),
            Take("What a finish! That's the match!", Mood.SHOUT),
        ),
    },
    "es": {
        "180": (
            Take(
                "¡Ciento ochenta! ¡Increíble!",
                Mood.SHOUT,
                "¡Cieeento ochenta! ¡Increíble!",
            ),
            Take("¡Sí! ¡Ciento ochenta!", Mood.SHOUT, "¡Sííí! ¡Ciento ocheeenta!"),
        ),
        "140": (Take("¡Ciento cuarenta! ¡Qué bueno!", Mood.EXCITED),),
        "100": (Take("¡Cien! Muy bien.", Mood.HAPPY),),
        "0": (Take("Nada de nada. Sin puntos.", Mood.TEASING),),
        "busted": (
            Take(
                "¡Oh, no! Te has pasado.", Mood.SURPRISED, "¡Oh, nooo... te has pasado!"
            ),
            Take("Demasiado. Sin puntos.", Mood.TEASING),
        ),
        "gameshot": (Take("¡Se acabó! ¡Game shot, y el leg!", Mood.EXCITED),),
        LEG: (Take("¡Se acabó! ¡Game shot, y el {number} leg!", Mood.EXCITED),),
        "matchshot": (
            Take("¡Se acabó! ¡Game shot, y el partido!", Mood.SHOUT),
            Take("¡Vaya cierre! ¡El partido está decidido!", Mood.SHOUT),
        ),
    },
    "fr": {
        "180": (
            Take(
                "Cent quatre-vingts\u00a0! Incroyable\u00a0!",
                Mood.SHOUT,
                "Ceeent quatre-vingts\u00a0! Incroyable\u00a0!",
            ),
            Take(
                "Oui\u00a0! Cent quatre-vingts\u00a0!",
                Mood.SHOUT,
                "Ouiii\u00a0! Cent quatre-viiingts\u00a0!",
            ),
        ),
        "140": (Take("Cent quarante\u00a0! Superbe\u00a0!", Mood.EXCITED),),
        "100": (Take("Cent\u00a0! Bien joué.", Mood.HAPPY),),
        "0": (Take("Rien du tout. Aucun point.", Mood.TEASING),),
        "busted": (
            Take(
                "Oh non, c'est trop\u00a0!",
                Mood.SURPRISED,
                "Oh nooon... c'est trop\u00a0!",
            ),
            Take("C'était trop. Aucun point.", Mood.TEASING),
        ),
        "gameshot": (
            Take("C'est fini\u00a0! Game shot, et la manche\u00a0!", Mood.EXCITED),
        ),
        LEG: (
            Take(
                "C'est fini\u00a0! Game shot, et la {number} manche\u00a0!",
                Mood.EXCITED,
            ),
        ),
        "matchshot": (
            Take("C'est terminé\u00a0! Game shot, et le match\u00a0!", Mood.SHOUT),
            Take("Quelle fin\u00a0! Le match est joué\u00a0!", Mood.SHOUT),
        ),
    },
    "pl": {
        "180": (
            Take("Maks! Sto osiemdziesiąt!", Mood.SHOUT, "Maks... sto osiemdziesiąt!"),
            Take(
                "Tak jest! Sto osiemdziesiąt!",
                Mood.SHOUT,
                "Tak jest... sto osiemdziesiąt!",
            ),
        ),
        "140": (Take("Sto czterdzieści! Piękna kolejka!", Mood.EXCITED),),
        "100": (Take("Równa setka! Brawo!", Mood.HAPPY),),
        "0": (Take("Tym razem bez punktów.", Mood.TEASING),),
        "busted": (
            Take("O nie! Fura!", Mood.SURPRISED, "O nie... fura!"),
            Take("Fura! Punkty wracają.", Mood.TEASING),
        ),
        "gameshot": (Take("I po wszystkim! Partia wygrana!", Mood.EXCITED),),
        LEG: (Take("I po wszystkim! To była {number} partia!", Mood.EXCITED),),
        "matchshot": (
            Take("Koniec gry! Mecz wygrany!", Mood.SHOUT),
            Take("Ale zamknięcie! I po meczu!", Mood.SHOUT),
        ),
    },
    "nl": {
        "180": (
            Take(
                "Honderdtachtig! Ongelooflijk!",
                Mood.SHOUT,
                "Hooonderdtachtig! Ongelooflijk!",
            ),
            Take("Ja! Honderdtachtig!", Mood.SHOUT, "Jaaa! Honderdtaaachtig!"),
        ),
        "140": (Take("Honderdveertig! Sterk!", Mood.EXCITED),),
        "100": (Take("Honderd! Mooi gegooid.", Mood.HAPPY),),
        "0": (Take("Helemaal niets. Geen score.", Mood.TEASING),),
        "busted": (
            Take("O nee, te veel!", Mood.SURPRISED, "O neee... te veel!"),
            Take("Dat was te veel. Geen score.", Mood.TEASING),
        ),
        "gameshot": (Take("Dat is hem! Game shot, en de leg!", Mood.EXCITED),),
        LEG: (Take("Dat is hem! Game shot, en de {number} leg!", Mood.EXCITED),),
        "matchshot": (
            Take("Klaar! Game shot, en de wedstrijd!", Mood.SHOUT),
            Take("Wat een slot! De wedstrijd is beslist!", Mood.SHOUT),
        ),
    },
}

# The further takes of what he says at a party, see PARTY_CALLS in pack_calls.py: an evening
# has its fever more than once.
PARTY_TAKES: dict[str, dict[str, tuple[Take, ...]]] = {
    "de": {
        "fever": (
            Take(
                "Das Partymeter ist voll! Eine Minute Party-Fieber, ab dem nächsten Dart!",
                Mood.SHOUT,
                "Das Partymeter ist... voll! Eine Minute Paaarty-Fieber, ab dem nächsten Dart!",
            ),
            Take(
                "Da ist es, das Party-Fieber! Wer wirft, startet die Uhr!", Mood.EXCITED
            ),
            Take(
                "Fieber! Eine Minute lang ist hier alles Gold! Los geht's mit dem nächsten Dart!",
                Mood.SHOUT,
                "Fiiieber! Eine Minute lang ist hier alles Gold! Los geht's mit dem nächsten Dart!",
            ),
        ),
        "fever_over": (
            Take("Die Minute ist um! Trinkt was, das kühlt.", Mood.TEASING),
            Take("Das Fieber ist weg. Los, wir holen uns ein neues!", Mood.HAPPY),
        ),
        "fever_near": (
            Take(
                "Zum Party-Fieber fehlt nicht mehr viel. Wer macht das Partymeter voll?",
                Mood.TEASING,
            ),
        ),
        "bows": (
            Take("Die Stars dieses Spiels! Bitte einmal verbeugen!", Mood.HAPPY),
            Take("Applaus für das ganze Ensemble!", Mood.EXCITED),
        ),
    },
    "en": {
        "fever": (
            Take(
                "The meter's full! One minute of party fever, from the next dart on!",
                Mood.SHOUT,
                "The meter's... full! One minute of paaarty fever, from the next dart on!",
            ),
            Take(
                "Here it is, party fever! Whoever throws starts the clock!",
                Mood.EXCITED,
            ),
            Take(
                "Fever! For one minute, everything here is gold! The next dart gets it going!",
                Mood.SHOUT,
                "Feeever! For one minute, everything here is gold! The next dart gets it going!",
            ),
        ),
        "fever_over": (
            Take(
                "That's the minute gone! Have a drink, it cools you down.", Mood.TEASING
            ),
            Take("The fever's gone. Come on, let's get a new one!", Mood.HAPPY),
        ),
        "fever_near": (
            Take(
                "We're this close to party fever. Who's going to fill that meter?",
                Mood.TEASING,
            ),
        ),
        "bows": (
            Take("The stars of this game! Take a bow, please!", Mood.HAPPY),
            Take("A round of applause for the whole cast!", Mood.EXCITED),
        ),
    },
    "es": {
        "fever": (
            Take(
                "¡El medidor está lleno! ¡Un minuto de fiebre de fiesta, desde el próximo dardo!",
                Mood.SHOUT,
                "¡El medidor está... lleno! ¡Un minuto de fiebre de fieeesta, desde el próximo dardo!",
            ),
            Take(
                "¡Aquí está la fiebre de fiesta! ¡Quien tire pone en marcha el reloj!",
                Mood.EXCITED,
            ),
            Take(
                "¡Fiebre! ¡Durante un minuto, aquí todo es oro! ¡Empieza con el próximo dardo!",
                Mood.SHOUT,
                "¡Fieeebre! ¡Durante un minuto, aquí todo es oro! ¡Empieza con el próximo dardo!",
            ),
        ),
        "fever_over": (
            Take("¡Se acabó el minuto! Bebed algo, que refresca.", Mood.TEASING),
            Take("La fiebre ha pasado. ¡Venga, a por otra!", Mood.HAPPY),
        ),
        "fever_near": (
            Take(
                "Falta muy poco para la fiebre de fiesta. ¿Quién llena el medidor?",
                Mood.TEASING,
            ),
        ),
        "bows": (
            Take(
                "¡Las estrellas de este juego! ¡Una reverencia, por favor!", Mood.HAPPY
            ),
            Take("¡Un aplauso para todo el elenco!", Mood.EXCITED),
        ),
    },
    "fr": {
        "fever": (
            Take(
                "La jauge est pleine\u00a0! Une minute de fièvre, dès la prochaine fléchette\u00a0!",
                Mood.SHOUT,
                "La jauge est... pleine\u00a0! Une minute de fièèèvre, dès la prochaine fléchette\u00a0!",
            ),
            Take(
                "La voilà, la fièvre de la fête\u00a0! Le premier qui lance démarre le chrono\u00a0!",
                Mood.EXCITED,
            ),
            Take(
                "La fièvre\u00a0! Pendant une minute, tout est en or ici\u00a0! Ça part avec la prochaine fléchette\u00a0!",
                Mood.SHOUT,
                "La fièèèvre\u00a0! Pendant une minute, tout est en or ici\u00a0! Ça part avec la prochaine fléchette\u00a0!",
            ),
        ),
        "fever_over": (
            Take(
                "La minute est passée\u00a0! Buvez un coup, ça rafraîchit.",
                Mood.TEASING,
            ),
            Take("Plus de fièvre. Allez, on en veut une autre\u00a0!", Mood.HAPPY),
        ),
        "fever_near": (
            Take(
                "Il ne manque plus grand-chose pour la fièvre. Qui va remplir la jauge\u00a0?",
                Mood.TEASING,
            ),
        ),
        "bows": (
            Take(
                "Les stars de cette partie\u00a0! Saluez, s'il vous plaît\u00a0!",
                Mood.HAPPY,
            ),
            Take("Applaudissements pour toute la troupe\u00a0!", Mood.EXCITED),
        ),
    },
    "pl": {
        "fever": (
            Take(
                "Pełna moc! Od następnej lotki złota minuta!",
                Mood.SHOUT,
                "Pełna moc... od następnej lotki złota minuta!",
            ),
            Take("Gorączka imprezy! Następny rzut uruchamia zegar!", Mood.EXCITED),
            Take(
                "Przez minutę wszystko jest złotem! Zaczynamy od kolejnego rzutu!",
                Mood.SHOUT,
                "Złota minuta... rusza z kolejną lotką!",
            ),
        ),
        "fever_over": (
            Take("Minuta minęła! Chwila na oddech.", Mood.TEASING),
            Take("Koniec gorączki! Rozkręcamy następną?", Mood.HAPPY),
        ),
        "fever_near": (
            Take("Jeszcze trochę! Kto napełni wskaźnik do końca?", Mood.TEASING),
        ),
        "bows": (
            Take("Gwiazdy wieczoru, czas na ukłon!", Mood.HAPPY),
            Take("Wielkie brawa dla całej ekipy!", Mood.EXCITED),
        ),
    },
    "nl": {
        "fever": (
            Take(
                "De meter is vol! Eén minuut feestkoorts, vanaf de volgende pijl!",
                Mood.SHOUT,
                "De meter is... vol! Eén minuut feeestkoorts, vanaf de volgende pijl!",
            ),
            Take(
                "Daar is hij, de feestkoorts! Wie gooit, start de klok!", Mood.EXCITED
            ),
            Take(
                "Koorts! Eén minuut lang is hier alles goud! De volgende pijl zet hem aan!",
                Mood.SHOUT,
                "Koooorts! Eén minuut lang is hier alles goud! De volgende pijl zet hem aan!",
            ),
        ),
        "fever_over": (
            Take("De minuut is om! Drink wat, dat koelt af.", Mood.TEASING),
            Take("De koorts is weg. Kom op, op naar de volgende!", Mood.HAPPY),
        ),
        "fever_near": (
            Take(
                "Nog een klein beetje tot de feestkoorts. Wie maakt de meter vol?",
                Mood.TEASING,
            ),
        ),
        "bows": (
            Take("De sterren van dit spel! Een buiging, alsjeblieft!", Mood.HAPPY),
            Take("Applaus voor de hele cast!", Mood.EXCITED),
        ),
    },
}
