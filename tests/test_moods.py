"""The moods of the caller: which voice has which, what a pack says in them, and the recipe
that a pack keeps of it."""

import json
from pathlib import Path

import pytest

from custom_components.homedarts import moods
from custom_components.homedarts.const import LANGUAGES
from custom_components.homedarts.engines import moods_of
from custom_components.homedarts.moods import (
    CLOUD,
    GEMINI,
    PIPER,
    PIPER_SPEAKERS,
    Feeling,
    Mood,
    Way,
    felt,
    pointed,
    read_ways,
    ways,
)
from custom_components.homedarts.pack_calls import (
    CALLS,
    COUNTDOWN,
    NEVER_OUT,
    NEVER_SCORED,
    Call,
    pack_calls,
    pack_words,
    party_words,
)
from custom_components.homedarts.pack_files import Recipe, Sound
from custom_components.homedarts.sayings import NICE, UNFILTERED, recordings
from custom_components.homedarts.takes import DRAWN, LEG, PARTY_TAKES, TAKES

INTEGRATION = Path(moods.__file__).parent
EMOTIONAL = "de_DE-thorsten_emotional-medium"


# What only a pack with sayings has.
SAID = ("say_", "expert_", "when_")


def messages(language: str) -> dict[str, str]:
    path = INTEGRATION / "translations" / f"{language}.json"
    texts = json.loads(path.read_text("utf-8"))["exceptions"]
    return {key: text["message"] for key, text in texts.items()}


def said(language: str, feeling: Feeling, **how) -> dict[str, Call]:
    calls = pack_calls(messages(language), language, feeling, **how)
    return {call.file: call for call in calls}


def test_a_pack_that_stops_at_the_limit_of_a_month_has_every_call():
    """Then the sayings that few evenings hear are missing, and not a score."""
    how = {"cheek": NICE}
    calls = pack_calls(messages("de"), "de", Feeling.LIVELY, **how)
    files = [call.file for call in calls]
    sayings = [index for index, file in enumerate(files) if file.startswith(SAID)]
    first, last = sayings[0], sayings[-1]
    assert sayings == list(range(first, last + 1))
    # Behind them comes what nobody can score or has left, and the numbers for what is
    # left, which the loud ones stand in for.
    behind = {file for file in files[last + 1 :] if not file.startswith("c_")}
    never = {*map(str, NEVER_SCORED), *(f"yr_{left}" for left in NEVER_OUT)}
    assert behind == never
    # A free month of ElevenLabs has room for the calls and for what is heard most.
    assert sum(len(call.text) for call in calls[:first]) < 7000


# -- the voices ----------------------------------------------------------------------


def test_the_voices_of_piper_with_moods():
    found = ways(PIPER, EMOTIONAL, ["voice", "speaker"], [])
    # Every mood has a speaker of its own voice.
    assert found.keys() == set(Mood)
    assert found[Mood.ANNOYED] == Way({"speaker": "angry"})
    assert found[Mood.TIPSY] == Way({"speaker": "drunk"})
    for speakers in PIPER_SPEAKERS.values():
        assert speakers.keys() == set(Mood)
    # Another voice has none, and so has an engine that takes no speaker.
    assert ways(PIPER, "de_DE-thorsten-high", ["voice", "speaker"], []) == {}
    assert ways(PIPER, None, ["voice", "speaker"], []) == {}
    assert ways(PIPER, EMOTIONAL, ["voice"], []) == {}
    assert ways("google_translate", "de", ["speaker", "style"], []) == {}


def test_the_variants_of_home_assistant_cloud():
    voices = {
        *("ConradNeural", "ConradNeural||cheerful", "ConradNeural||sad"),
        *("KatjaNeural", "AriaNeural||shouting"),
    }
    conrad = ways(CLOUD, "ConradNeural", ["voice"], voices)
    assert conrad[Mood.CALM] == Way()
    assert conrad[Mood.SHOUT] == Way({"voice": "ConradNeural||cheerful"})
    assert conrad[Mood.ANNOYED] == Way({"voice": "ConradNeural||sad"})
    # He can't whisper, so he says it as he says a calm call.
    assert Mood.WHISPER not in conrad
    assert Recipe(ways=conrad).way(Mood.WHISPER) == Way()
    # Whoever chose a variant gets the others all the same.
    assert ways(CLOUD, "ConradNeural||sad", ["voice"], voices) == conrad
    assert ways(CLOUD, "KatjaNeural", ["voice"], voices) == {}
    assert ways(CLOUD, None, ["voice"], voices) == {}


def test_the_style_of_google_gemini():
    """Earlier releases of Home Assistant have no option for it."""
    found = ways(GEMINI, "puck", ["voice", "style"], [])
    assert found.keys() == set(Mood)
    assert "whispering" in found[Mood.WHISPER].options["style"]
    assert ways(GEMINI, "puck", ["voice"], []) == {}


def test_only_moods_that_sound_different_are_shown():
    """Piper's German voice has seven speakers for our ten moods."""
    found = moods_of(ways(PIPER, EMOTIONAL, ["voice", "speaker"], []))
    assert found == [
        *(Mood.CALM, Mood.HAPPY, Mood.SHOUT, Mood.ANNOYED),
        *(Mood.WHISPER, Mood.TIPSY, Mood.SLEEPY),
    ]
    assert moods_of(ways(GEMINI, "puck", ["style"], [])) == list(Mood)
    assert moods_of({}) == []


def test_the_feeling_of_a_pack():
    assert {felt(mood, Feeling.SOBER) for mood in Mood} == {Mood.CALM}
    assert [felt(mood, Feeling.LIVELY) for mood in Mood] == list(Mood)
    assert [felt(mood, Feeling.PARTY) for mood in (Mood.CALM, Mood.EXCITED)] == [
        Mood.HAPPY,
        Mood.SHOUT,
    ]
    assert felt(Mood.SLEEPY, Feeling.PARTY) is Mood.SLEEPY


def test_the_punctuation_of_a_mood():
    assert pointed("180", Mood.SHOUT) == "180!"
    assert pointed("Game on!", Mood.EXCITED) == "Game on!"
    assert pointed("26", Mood.TEASING) == "26"
    assert pointed("", Mood.SHOUT) == ""


# -- the calls -----------------------------------------------------------------------


@pytest.mark.parametrize("language", LANGUAGES)
def test_every_language_says_the_same_calls(language):
    """In its own words, each with a mood, and nothing with a place left open."""
    for feeling in Feeling:
        calls = pack_calls(messages(language), language, feeling, cheek=UNFILTERED)
        files = [call.file for call in calls]
        assert len(files) == len(set(files)) and set(files) <= CALLS
        assert not [call for call in calls if not call.text or "{" in call.text]
    # But the sayings, which are written in each language, and when an evening was.
    numbers = {file for file in CALLS if not file.startswith(SAID)}
    assert said(language, Feeling.PARTY).keys() == numbers
    assert DRAWN[language].keys() >= {"180", "gameshot", LEG, "matchshot", "fever"}
    for takes in (TAKES, PARTY_TAKES):
        assert {key: len(found) for key, found in takes[language].items()} == {
            key: len(found) for key, found in takes["de"].items()
        }


def test_the_words_and_the_moods_of_a_lively_pack():
    calls = said("de", Feeling.LIVELY)
    assert (calls["180"].text, calls["180"].mood) == ("180!", Mood.SHOUT)
    assert (calls["45"].text, calls["45"].mood) == ("45", Mood.CALM)
    assert (calls["85"].text, calls["140"].mood) == ("85!", Mood.EXCITED)
    assert calls["26"] == Call("26", "26", Mood.TEASING)
    assert [calls[f"marks_{count}"].mood for count in (3, 5, 9)] == [
        *(Mood.CALM, Mood.HAPPY, Mood.EXCITED),
    ]
    # Several takes, each with words and a mood of its own, spelled for the engine.
    assert calls["busted"].mood is Mood.ANNOYED
    assert calls["busted+2"] == Call("busted+2", "Oh nein, überworfen!", Mood.SURPRISED)
    assert calls["gameshot_l2_n+2"].text == "Und aus! Das zweite Legg ist entschieden!"
    # A loud score says what is left without the joy.
    assert (calls["120"].text, calls["c_120"].text) == ("120!", "120")
    assert calls["c_120"].mood is Mood.CALM


def test_the_sayings_come_after_what_a_game_needs():
    """Each in its mood, up to the level that somebody wants, and none in a sober pack."""
    calls = said("de", Feeling.LIVELY, cheek=NICE)
    sayings = [file for file in calls if file.startswith("say_")]
    assert sayings == [one.key for one in recordings("de", NICE)]
    order = list(calls)
    assert order.index("180") < order.index("busted+2") < order.index(sayings[0])
    assert order.index("t7") < order.index(sayings[0])
    assert calls["say_de_low_02"] == Call(
        "say_de_low_02", "Das bleibt unter uns.", Mood.WHISPER
    )
    assert "say_de_low_18" not in calls
    assert "say_de_low_18" in said("de", Feeling.PARTY, cheek=UNFILTERED)
    for quiet in (said("de", Feeling.SOBER, cheek=NICE), said("de", Feeling.LIVELY)):
        assert not [file for file in quiet if file.startswith("say_")]


def test_an_engine_that_acts_draws_the_great_calls_out():
    calls = said("de", Feeling.LIVELY, acts=True)
    assert calls["180"].text == "Einhunderrrt... aaachtzig!"
    assert calls["gameshot_l3_n"].text == "Gehm schott... und das dritte Legg!"
    assert calls["busted+2"].text == "Oh neeein... überworfen!"
    assert calls["40"].text == "40"
    assert said("en", Feeling.LIVELY, acts=True)["gameon"].text == "Gaaame on!"


@pytest.mark.parametrize("language", LANGUAGES)
def test_a_party_has_calls_of_its_own(language):
    """They come once a game has all of its calls and before the sayings, and each in full
    before its further takes. Nobody says the same in two of them."""
    order = list(said(language, Feeling.LIVELY, cheek=NICE))
    words = party_words(messages(language))
    party = [file for file in order if file.partition("+")[0] in words]
    places = [order.index(file) for file in party]
    assert places == list(range(places[0], places[-1] + 1))
    assert order[places[-1] + 1].startswith("say_")
    assert party[: len(words)] == list(words)
    assert party[len(words)] == "fever+2" and "bows+3" in party
    assert len(set(words.values())) == len(words)


def test_the_last_seconds_of_a_fever_are_counted_down():
    calls = said("de", Feeling.LIVELY)
    down = [calls[f"count_{number}"] for number in range(COUNTDOWN, 0, -1)]
    assert [call.text for call in down[:2]] == ["Zehn!", "Neun!"]
    assert [call.mood for call in down] == [*[Mood.EXCITED] * 7, *[Mood.SHOUT] * 3]
    # A language that lacks a number says none in the place of another one.
    short = {**messages("de"), "voice_pack_countdown": "Zehn, Neun"}
    assert [party_words(short)[f"count_{number}"] for number in (10, 9, 8, 1)] == [
        *("Zehn", "Neun", "", ""),
    ]


def test_a_voice_that_acts_has_the_fever():
    drawn = said("de", Feeling.LIVELY, acts=True)["fever"]
    assert drawn.text.startswith("Paaarty-Fieber!") and drawn.mood is Mood.SHOUT


def test_a_sober_pack_is_as_it_always_was():
    calls = said("de", Feeling.SOBER, acts=True)
    assert {file: call.text for file, call in calls.items()}.keys() == set(
        pack_words(messages("de"))
    )
    assert calls["180"] == Call("180", "180")
    # A referee has nothing to say at a party.
    assert calls.keys().isdisjoint(party_words(messages("de")))
    assert {call.mood for call in calls.values()} == {Mood.CALM}


def test_a_dart_in_a_single_is_called_by_its_name():
    """The number alone stays what a target, a route and Random Cricket say."""
    singles = {}
    for language in LANGUAGES:
        calls = said(language, Feeling.LIVELY)
        singles[language] = calls["single_8"].text
        assert calls["s8"].text == "8" and calls["single_8"].mood is Mood.CALM
        assert [f"single_{number}" in calls for number in (0, 1, 20, 21)] == [
            *(False, True, True, False),
        ]
    assert singles == {
        **dict.fromkeys(("en", "de"), "Single 8"),
        **dict.fromkeys(("es", "fr"), "Simple 8"),
        "nl": "Singel 8",
        "pl": "Pojedyncze pole 8",
    }


def test_a_voice_from_before_lacks_the_singles_alone():
    """They count like the new calls of any other version, and nothing is said anew."""
    calls = pack_calls(messages("de"), "de", Feeling.LIVELY, cheek=NICE)
    singles = [f"single_{number}" for number in range(1, 21)]
    before = {
        call.file: Sound(call.text, call.mood)
        for call in calls
        if call.file not in singles
    }
    lacks = Recipe(sounds=before).lacks(calls, before)
    assert [call.file for call in lacks] == singles


@pytest.mark.parametrize("feeling", Feeling)
def test_whoever_has_the_darts_called_by_their_beds_gets_these_early(feeling):
    usual = pack_calls(messages("de"), "de", feeling, cheek=NICE)
    darts = pack_calls(messages("de"), "de", feeling, cheek=NICE, darts=True)
    assert sorted(usual, key=lambda call: call.file) == sorted(
        darts, key=lambda call: call.file
    )
    order = [call.file for call in darts]
    beds = [
        f"{ring}{number}" for ring in ("single_", "d", "t") for number in range(1, 21)
    ]
    assert order[0] == "180" and "0" in order[:7]
    assert order[7:70] == [*beds, "bull", "bullseye", "outside"]
    assert [call.file for call in usual].index("single_1") > 300


def test_the_most_useful_calls_come_first():
    order = list(said("de", Feeling.LIVELY))
    places = [order.index(file) for file in ("180", "60", "180+2", "d7", "c_120")]
    assert places == sorted(places) and places[0] == 0
    # What three darts can't score is said last of all scores.
    assert min(order.index(str(score)) for score in NEVER_SCORED) > order.index("t20")


# -- the recipe ----------------------------------------------------------------------


def test_a_recipe_knows_what_a_pack_lacks():
    way = {Mood.CALM: Way({"speaker": "neutral"}), Mood.SHOUT: Way({"speaker": "loud"})}
    sounds = {
        "1": Sound("1", Mood.CALM),
        "2": Sound("two", Mood.CALM),
        "3": Sound("3", Mood.SHOUT),
        "4": Sound("4"),
    }
    recipe = Recipe(ways=way, sounds=sounds)
    calls = [Call(str(number), str(number)) for number in range(1, 7)]
    files = {"1", "2", "3", "4", "5"}
    # Other words, another mood, no mood at all, and no file; the file that somebody put
    # there stays as it is.
    assert [call.file for call in recipe.lacks(calls, files)] == ["2", "3", "4", "6"]
    # A voice without moods says everything alike.
    plain = Recipe(sounds=sounds)
    assert [call.file for call in plain.lacks(calls, files)] == ["2", "6"]
    # A new way to ask for a mood is reason enough to say it anew.
    louder = Recipe(ways={Mood.CALM: Way({"speaker": "other"})})
    assert "1" in {call.file for call in recipe.lacks(calls, files, louder)}
    # Each has an address of its own, and what nobody knows of the plain one.
    versions = [recipe.version(file) for file in ("1", "3", "4")]
    assert len(set(versions)) == 3 and all(one.startswith("?") for one in versions)
    assert recipe.version("5") == ""
    # Recorded once more in the same words, it is another sound all the same.
    again = Recipe(sounds={"1": Sound("1", Mood.CALM, "0a1b2c3d-5")})
    assert again.version("1") == "?0a1b2c3d-5"


def test_what_a_recipe_says_of_the_moods_is_read_with_care():
    saved = {
        "shout": {"options": {"speaker": "loud", "volume": 3}},
        "calm": {"options": "none"},
        "happy": "yes",
        "furious": {"options": {"speaker": "angry"}},
    }
    assert read_ways(saved) == {
        Mood.SHOUT: Way({"speaker": "loud"}),
        Mood.CALM: Way(),
    }
    assert read_ways(None) == read_ways([1]) == {}
    spoken = {"tag": "[shouts]", "settings": {"stability": 0.5, "speed": "fast"}}
    assert read_ways({"shout": spoken}) == {
        Mood.SHOUT: Way({}, "[shouts]", {"stability": 0.5})
    }
    # Whatever stands in a tag is paid for with every call.
    for tag in ("[" + "a" * 50 + "]", "no tag", "[a] and more", 5):
        assert read_ways({"shout": {"tag": tag}}) == {Mood.SHOUT: Way()}
