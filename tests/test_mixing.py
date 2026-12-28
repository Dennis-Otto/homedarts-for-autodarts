"""One file for a speaker: a call, the pauses in it, and what sounds behind it."""

import io
import math
import wave
from array import array
from dataclasses import replace
from itertools import pairwise

import pytest

from custom_components.homedarts import mixing
from custom_components.homedarts.mixing import (
    BEHIND,
    RATE,
    Behind,
    Voice,
    beeps,
    in_time,
    milliseconds,
    mixed,
    shaped,
    silence,
    wav,
)


def tone(ms: float, height: float = 0.5) -> array:
    """A tone of so many milliseconds, whose loudest sample is `height`."""
    count = round(ms * RATE / 1000)
    return array(
        "h",
        [
            round(32767 * height * math.sin(math.tau * 441 * index / RATE))
            for index in range(count)
        ],
    )


def level(samples: array, begin: float, end: float) -> float:
    """How loud a piece between two milliseconds is, from 0 to 1."""
    piece = samples[round(begin * RATE / 1000) : round(end * RATE / 1000)]
    return max(map(abs, piece), default=0) / 32767


def mean(samples: array) -> float:
    """How loud a sound is, as the root mean square."""
    return math.sqrt(sum(value * value for value in samples) / len(samples)) / 32767


def test_words_that_would_come_too_late_are_left_out_whole():
    """A call of 1.5 seconds and a pause, and three rules of 2 seconds in two parts each."""
    rule = [Voice(tone(1000), rest=0), Voice(tone(1000), rest=100)]
    voice = [Voice(tone(1500), rest=300), *rule, *rule, *rule]

    def kept(*by: int | None, voice_at: int = 0) -> int:
        first, second, third = by
        return in_time(voice, [None, first, None, second, None, third, None], voice_at)

    assert kept(None, None, None) == 7
    assert kept(3800, 5900, 8000) == 7
    # One millisecond less, and a pause before all of it, which goes with the call.
    assert kept(3800, 5900, 7999) == 5
    assert kept(3800, 5900, 8000, voice_at=1) == 1
    # Whatever follows goes as well, however short it is.
    assert kept(3799, 20_000, 20_000) == 1
    # Without a time of its own, a rule belongs to the one before it.
    assert (kept(5900, None, 8000), kept(5899, None, 8000)) == (7, 1)
    assert in_time(rule, [0, None]) == 0


def test_a_sound_loses_the_silence_around_it_and_gets_the_loudness_of_all():
    quiet = array("h", [*silence(300), *tone(500, 0.05), *silence(400)])
    even = shaped(quiet, even=True)
    # A breath stays on both sides, so that no consonant is cut off.
    assert milliseconds(len(even)) == pytest.approx(550, abs=2)
    assert mean(even[441:-1764]) == pytest.approx(0.14, abs=0.005)
    # A pack that somebody else made stays as loud as its maker wanted.
    assert level(shaped(quiet, even=False), 0, 600) == pytest.approx(0.05, abs=0.001)


def test_a_breath_goes_and_a_consonant_stays():
    breath, consonant = tone(400, 0.02), tone(100, 0.03)
    said = array("h", [*breath, *silence(200), *consonant, *tone(500, 0.5)])
    # What is quiet right before the first loud moment belongs to the word.
    assert milliseconds(len(shaped(said, even=True))) == pytest.approx(610, abs=20)


def test_a_soft_word_stays_where_the_sentence_begins_and_ends():
    """21 decibels quieter than the loudest word, and a fifth of a second away from it."""
    soft, word = tone(400, 0.045), tone(600, 0.5)
    said = array("h", [*soft, *silence(200), *word, *silence(300), *soft])
    kept = shaped(said, even=True)
    assert milliseconds(len(kept)) == milliseconds(len(said)) == 1900
    # It makes the sentence no louder.
    assert level(kept, 700, 1100) == pytest.approx(
        level(shaped(word, even=True), 0, 600)
    )


def test_a_pause_in_a_sentence_makes_it_no_quieter_than_a_word():
    word = tone(300, 0.2)
    sentence = array("h", [*word, *silence(600), *word])
    loud = [mean(shaped(one, even=True)[441:13_000]) for one in (word, sentence)]
    assert loud[0] == pytest.approx(loud[1], rel=0.05)


def test_the_parts_of_a_call_are_as_loud_as_the_quietest_can_be():
    """A click can't get as loud as a word, so the word beside it gets quieter."""
    word = shaped(tone(400, 0.3), even=True)
    click = array("h", [*tone(2, 0.9), *tone(380, 0.05)])
    quiet = shaped(click, even=True)
    mix = mixed([Voice(word, 100, even=True), Voice(quiet, even=True)], [])
    parts = [mix.samples[: len(word)], mix.samples[len(word) + 4410 :]]
    assert mean(parts[1]) == pytest.approx(mean(quiet), rel=0.02)
    assert mean(parts[0]) < 0.8 * mean(word)
    # One that isn't even with the others stays as it is.
    alone = mixed([Voice(word), Voice(quiet, even=True)], [])
    assert mean(alone.samples[: len(word)]) == pytest.approx(mean(word), rel=0.01)


def test_no_sound_gets_louder_than_it_can():
    click = array("h", [*tone(2, 0.9), *([400] * 40_000)])
    assert level(shaped(click, even=True), 0, 1000) <= 0.981


@pytest.mark.parametrize("empty", [array("h"), silence(200)])
def test_silence_is_no_sound(empty):
    assert len(shaped(empty, even=True)) == 0


def test_the_parts_of_a_call_follow_each_other_with_a_pause():
    mix = mixed([Voice(tone(400), 120), Voice(tone(300), 350)], [], lead=200)
    assert (mix.said, mix.spoken, mix.length) == ([600, 1020], 1020, 1020)
    assert level(mix.samples, 0, 200) == 0
    assert level(mix.samples, 200, 600) == pytest.approx(0.5, abs=0.01)
    assert level(mix.samples, 601, 719) == 0
    assert level(mix.samples, 721, 1020) == pytest.approx(0.5, abs=0.01)


def test_the_crowd_gets_quiet_for_the_caller_and_comes_back():
    """A film plays from its beginning, and the caller says two things over it."""
    voice = [Voice(tone(500, 0.1), 200), Voice(tone(300, 0.1))]
    mix = mixed(voice, [Behind(tone(4000, 0.4))])
    assert (mix.spoken, mix.length) == (1000, 4000)
    assert level(mix.samples, 0, 1000) == pytest.approx(0.1 + 0.4 * BEHIND, abs=0.01)
    # Between two parts it stays quiet, and it is back in full soon after the last one.
    assert level(mix.samples, 520, 680) == pytest.approx(0.4 * BEHIND, abs=0.01)
    assert 0.1 < level(mix.samples, 1300, 1400) < 0.35
    assert level(mix.samples, 1800, 4000) == pytest.approx(0.4, abs=0.01)


def test_each_sound_says_how_much_of_it_is_left_behind_the_caller():
    """The band covers more of what he says than a crowd, and the hit after a name comes in
    full with its end."""
    voice = [Voice(tone(600, 0.1))]
    band = mixed(voice, [Behind(tone(3000, 0.4), behind=0.05)])
    assert level(band.samples, 0, 600) == pytest.approx(0.12, abs=0.005)
    hit = mixed(voice, [Behind(tone(500, 0.4), after=1, behind=1)])
    assert level(hit.samples, 601, 650) == pytest.approx(0.4, abs=0.01)
    later = mixed(voice, [Behind(tone(500, 0.4), after=1)])
    assert level(later.samples, 601, 650) == pytest.approx(0.4 * BEHIND, abs=0.01)


def test_the_voice_may_come_after_the_first_blow():
    mix = mixed(
        [Voice(tone(300, 0.1))], [Behind(tone(200, 0.4))], lead=100, voice_at=700
    )
    assert (mix.spoken, mix.length) == (1100, 1100)
    assert level(mix.samples, 100, 300) == pytest.approx(0.4, abs=0.01)
    assert level(mix.samples, 301, 799) == 0
    assert level(mix.samples, 800, 1100) == pytest.approx(0.1, abs=0.01)


def test_a_sound_may_wait_for_the_end_of_a_part():
    mix = mixed(
        [Voice(tone(400, 0.1), 1500), Voice(tone(200, 0.1))],
        [Behind(tone(900, 0.3), volume=0.5, at=100, after=1)],
    )
    assert level(mix.samples, 410, 490) == 0
    # At first the hold of the word before it, then half as loud as it is.
    assert level(mix.samples, 1150, 1390) == pytest.approx(0.15, abs=0.01)
    assert mix.length == 2100


def test_a_word_may_be_whispered():
    mix = mixed([Voice(tone(400, 0.5), 100, 0.6), Voice(tone(400, 0.5))], [])
    assert level(mix.samples, 0, 400) == pytest.approx(0.3, abs=0.01)
    assert level(mix.samples, 500, 900) == pytest.approx(0.5, abs=0.01)


def test_a_host_who_answers_himself_speaks_slower_and_deeper():
    host = Voice(tone(440), 350)
    mix = mixed([host, replace(host, deep=True)], [])
    assert mix.said == [440, 1290]
    asked, answered = mix.samples[: len(host.samples)], mix.samples[-22_050:]
    assert level(answered, 0, 500) == pytest.approx(0.5, abs=0.01)
    # As many waves in more time.
    waves = [sum(a < 0 <= b for a, b in pairwise(one)) for one in (asked, answered)]
    assert waves[0] == pytest.approx(waves[1], abs=1)
    assert mixed([Voice(silence(0), deep=True)], []).length == 0


def test_a_sound_that_lasts_has_faded_out_by_then():
    band = Behind(tone(4000, 0.5), at=100, after=1, lasts=2000)
    mix = mixed([Voice(tone(400, 0.1))], [band])
    assert mix.length == 2500
    assert level(mix.samples, 1200, 1890) == pytest.approx(0.5, abs=0.01)
    assert level(mix.samples, 2190, 2210) == pytest.approx(0.25, abs=0.03)
    assert level(mix.samples, 2490, 2500) < 0.02
    # Also without a word, and one that is over before then ends by itself.
    assert mixed([], [Behind(tone(900), lasts=700)]).length == 700
    short = mixed([], [Behind(tone(900, 0.5), lasts=5000)])
    assert short.length == 900
    assert level(short.samples, 800, 900) == pytest.approx(0.5, abs=0.01)


def test_a_mix_is_never_too_loud():
    mix = mixed([Voice(tone(500, 0.95))], [Behind(tone(500, 0.95), at=0)])
    assert 0.9 < level(mix.samples, 0, 500) <= 0.981
    # Nothing at all stays nothing.
    assert level(mixed([], [Behind(silence(50))]).samples, 0, 50) == 0


def test_a_sound_without_a_word_stays_as_it_is():
    film = tone(500, 0.95)
    alone = mixed([], [Behind(film)], lead=100)
    assert (alone.said, alone.spoken, alone.length) == ([], 100, 600)
    assert alone.samples == silence(100) + film
    later = mixed([], [Behind(film, volume=0.5, at=200)])
    assert level(later.samples, 0, 199) == 0
    assert level(later.samples, 200, 700) == pytest.approx(0.475, abs=0.01)


def test_a_play_ends_after_twenty_seconds_and_fades(monkeypatch):
    monkeypatch.setattr(mixing, "LONGEST", 1000)
    mix = mixed([], [Behind(tone(3000, 0.5))])
    assert (mix.spoken, mix.length) == (0, 1000)
    assert level(mix.samples, 200, 390) == pytest.approx(0.5, abs=0.01)
    assert level(mix.samples, 690, 710) == pytest.approx(0.25, abs=0.03)
    assert level(mix.samples, 995, 1000) < 0.02
    long = mixed([Voice(tone(1500))], [], lead=100)
    assert (long.said, long.spoken, long.length) == ([1100], 1100, 1100)


def test_everybody_else_has_a_turn_while_it_mixes(monkeypatch):
    """Python does one thing at a time, and the game goes on beside a long film."""
    turns = []
    monkeypatch.setattr(mixing.time, "sleep", turns.append)
    count = RATE * 3 // mixing._PIECE
    mixed([Voice(tone(500))], [Behind(tone(3000))])
    assert len(turns) > 3 * count and set(turns) == {0}
    turns.clear()
    shaped(tone(3000), even=True)
    assert len(turns) > 2 * count


def test_the_beeps_come_one_second_apart():
    mix = mixed(beeps(4, 1000), [])
    for at in (0, 1000, 2000, 3000):
        assert level(mix.samples, at, at + 50) > 0.45
        assert level(mix.samples, at + 100, at + 990) == 0


def test_the_file_is_one_that_every_speaker_plays():
    with wave.open(io.BytesIO(wav(tone(100)))) as sound:
        assert (sound.getnchannels(), sound.getsampwidth()) == (1, 2)
        assert (sound.getframerate(), sound.getnframes()) == (RATE, 4410)
