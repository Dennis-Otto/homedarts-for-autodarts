"""The names of the players in a voice pack, each in the tones that its voice has.

A name is recorded once and said beside many things. "Alex, you require 40" is calm and goes
on after the name, "Game shot, and the leg, Alex!" is loud and ends with it, and one sound
for both fits neither of them. So a voice with moods says each name in a few tones: how it is
said, and whether the sentence goes on. Whoever puts a name beside a call takes the tone that
is nearest to it, see joints.js.

The first tone has the plain file of the name, alex.mp3, the only one of a voice without
moods, of the packs of darts-caller and of those that were recorded before there were tones.
The others stand beside it, such as alex_calm_on.mp3 and alex_loud_end.mp3, and somebody who
makes a pack by hand can add them as well
(docs/decisions/1148-a-name-in-the-tone-of-what-stands-beside-it.md).
"""

from __future__ import annotations

from collections.abc import Collection, Container, Iterable, Mapping
from dataclasses import dataclass, replace

from .moods import Feeling, Mood, felt
from .pack_calls import CALLS, DIALOGUES, Call
from .pack_files import UNSAID, Mark, Recipe, name_files, whose
from .spelling import plain


@dataclass(frozen=True)
class Tone:
    """How a name is said: what the keys of its sounds call it, its mood, the mark behind
    the name, and whether the sentence goes on after it."""

    name: str
    mood: Mood
    mark: str
    goes_on: bool

    @property
    def suffix(self) -> str:
        """What the key of a name has in this tone, and its file."""
        if not self.name:
            return ""
        return f"_{self.name}_{'on' if self.goes_on else 'end'}"

    def words(self, name: str) -> str:
        """The name as an engine gets it: a comma keeps the voice up, and a full stop lets
        it fall."""
        if not self.mark:
            return name
        return f"{name.rstrip(' .,:;!?…') or name}{self.mark}"


# The tone of a name that has no other one: warm, and the sentence ends with it.
PLAIN = Tone("", Mood.HAPPY, "", goes_on=False)
# All of them, as a match needs them: somebody walks on, throws first and requires a score,
# and with the plain one, these four are 97 of 100 names in an evening. Each but the plain one
# has a mark of its own behind the name.
TONES = (
    PLAIN,
    Tone("loud", Mood.EXCITED, "!", goes_on=False),
    Tone("warm", Mood.HAPPY, ",", goes_on=True),
    Tone("calm", Mood.CALM, ",", goes_on=True),
    Tone("calm", Mood.CALM, ".", goes_on=False),
    Tone("whisper", Mood.WHISPER, ",", goes_on=True),
    Tone("loud", Mood.EXCITED, ",", goes_on=True),
)


def tones_of(recipe: Recipe) -> list[Tone]:
    """The tones that a voice tells apart: one without moods has a single one, and one that
    is asked in the same way for two moods says a name for both of them once."""
    if not recipe.ways:
        return [PLAIN]
    feeling = recipe.feeling or Feeling.LIVELY
    said, found = [], []
    for tone in TONES:
        how = recipe.way(felt(tone.mood, feeling)), tone.goes_on
        if how not in said:
            said.append(how)
            found.append(tone)
    return found


_TONES = {tone.suffix: tone for tone in TONES}


def old_tones(mark: Mark) -> dict[str, str]:
    """The names that a recording has said in a tone that its voice has no more, by the key of
    each sound: one that is plain now has no loud "Alex!" for a calm game shot. Whoever is
    called like a tone of somebody else has no mark of that tone behind the name."""
    fits = tones_of(mark.recipe)
    return {
        key: file
        for key, file in (mark.names or {}).items()
        if (tone := _TONES.get(key.removeprefix(whose(key)), PLAIN)) not in fits
        and file in mark.spoken
        and mark.spoken[file].say.endswith(tone.mark)
    }


def is_of(key: str, names: Container[str]) -> bool:
    """Whether a sound is the name of one of these in some tone, by the keys of names."""
    return key in names or whose(key) in names


@dataclass(frozen=True)
class Names:
    """What an engine says for the names of players, by the key of each sound, in this order:
    every name in the first tone, then the other tones of whoever plays, one tone after the
    other, and then those of each of the others. And whose name each sound is, by the key of
    the first tone. The names of those who `wait` are the ones that the bot may have one
    day. Whose name is there and only has to be said in another way comes `again`. Tones that
    an engine has `begun` to say without a tap, right after the name, belong to it."""

    says: dict[str, Call]
    owners: dict[str, str]
    wait: frozenset[str] = frozenset()
    again: frozenset[str] = frozenset()
    begun: frozenset[str] = frozenset()

    @classmethod
    def of(
        cls,
        players: Iterable[str],
        spoken: Mapping[str, str],
        recipe: Recipe,
        *,
        playing: Container[str] = (),
        bots: Iterable[str] = (),
    ) -> Names:
        """The names as they are written, or as they are `spoken`, by the key, in the tones
        of a recipe. The keys of those who are `playing` say whose tones come first, and then
        the order of the players does, before the names that the `bots` may have."""
        names: dict[str, str] = {}
        for name in players:
            names.setdefault(name.strip().lower(), name)
        wait = {key: name for name in bots if (key := name.lower()) not in names}
        names |= wait
        said = {key: plain(spoken.get(key, name)) for key, name in names.items()}
        # Of one without anything to say, there is no sound.
        texts = {key: text for key, text in said.items() if text}
        files = name_files(texts, CALLS)
        feeling = recipe.feeling or Feeling.LIVELY
        says: dict[str, Call] = {}
        owners: dict[str, str] = {}
        first, *others = tones_of(recipe)
        now = [owner for owner in files if owner in playing]
        later = [owner for owner in files if owner not in playing]
        for tone, owner in (
            *((first, owner) for owner in files),
            *((tone, owner) for tone in others for owner in now),
            *((tone, owner) for owner in later for tone in others),
        ):
            key = f"{owner}{tone.suffix}"
            if key in says:
                # Somebody is called like the tone of another name.
                continue
            words, mood = tone.words(texts[owner]), felt(tone.mood, feeling)
            says[key] = Call(f"{files[owner]}{tone.suffix}", words, mood)
            owners[key] = owner
        return cls(says, owners, frozenset(wait))

    @property
    def files(self) -> dict[str, str]:
        return {key: call.file for key, call in self.says.items()}

    @property
    def players(self) -> set[str]:
        """Whose names these are, by the keys of the plain ones."""
        return {self.owners[key] for key in self.says}

    @property
    def calls(self) -> list[Call]:
        return list(self.says.values())

    def around(self, calls: list[Call]) -> list[Call]:
        """The names in their turn with the calls of a pack: every name once, then what a
        game needs most, and only then the other tones, without which a name is heard as
        well. Those that wait come before the sayings, which nobody misses, and the dialogues,
        which take the place of one of those, behind everything."""
        first = self.first.says
        soon = [call for key, call in first.items() if key not in self.wait]
        later = [call for key, call in first.items() if key in self.wait]
        rest = [call for key, call in self.says.items() if key not in first]
        sayings = (at for at, call in enumerate(calls) if call.file.startswith("say_"))
        at = next(sayings, len(calls))
        last = [call for call in calls if call.file in DIALOGUES]
        said = calls[at : len(calls) - len(last)]
        return [*soon, *calls[:at], *later, *said, *rest, *last]

    def only(self, keys: Container[str]) -> Names:
        says = {key: call for key, call in self.says.items() if key in keys}
        return replace(self, says=says)

    def tone_mark(self, key: str) -> str:
        """What a pack keeps of the words of a name that is about to be said anew, so that
        its tone stays known."""
        return _TONES[key.removeprefix(self.owners[key])].mark

    def but(self, theirs: Collection[str]) -> Names:
        """Without the sounds that are somebody's own. Whose plain name is one of them isn't
        said in another voice beside it, either."""
        return self.only(
            {key for key in self.says if not {key, self.owners[key]} & set(theirs)}
        )

    def ours(self, sounds: Mapping[str, object], named: Mapping[str, str]) -> Names:
        """Those that a recording may say: not one whose sound is there although no
        recording has it among its names, as somebody has put it there."""
        return self.but(sounds.keys() - named.keys())

    def without(self, sounds: Mapping[str, object], mark: Mark | None) -> Names:
        """Those that have no sound yet, or one that says the name otherwise or with another
        model, by what was recorded into each file. A pack of an earlier release doesn't know
        that: there, a name was said as it is written."""
        named = (mark and mark.names) or {}
        heard = mark.spoken if mark else {}

        def before(call: Call) -> bool:
            return mark is not None and mark.is_from_before(call.file)

        def other(key: str, call: Call) -> bool:
            said = heard[call.file].say if call.file in heard else key
            return said.lower() != call.text.lower()

        def new(key: str, call: Call) -> bool:
            return other(key, call) or key not in sounds or before(call)

        def again(key: str, call: Call) -> bool:
            # Whoever corrects how a name is said waits for no button, whatever model has
            # said it before.
            unsaid = call.file in heard and heard[call.file].say in UNSAID
            return unsaid or (before(call) and not other(key, call))

        ours = self.ours(sounds, named).says
        lacks = {key: call for key, call in ours.items() if new(key, call)}
        left = (
            key for key, call in lacks.items() if key in sounds and again(key, call)
        )
        begun = mark.begun - sounds.keys() if mark else frozenset()
        return replace(self, says=lacks, again=frozenset(left), begun=begun)

    @property
    def first(self) -> Names:
        """The plain names among them."""
        return self.only(set(self.owners.values()))

    @property
    def new(self) -> Names:
        """Those of players whose plain name is among them: nobody has said it yet, or
        somebody wants it said otherwise. What another feeling or model asks for `again`
        is no new name, and waits for whoever chose that; and one that the bot may have one
        day is new only once it plays, and until then waits for whoever wants them all. What
        broke off after the plain name goes on, as nobody would tap for the rest of it."""
        news = self.says.keys() - self.again - self.wait
        begun = {key for key in self.begun if self.owners.get(key) not in self.wait}
        says = {key for key in self.says if key in begun or self.owners[key] in news}
        return self.only(says)

    def plainly(self, owners: Container[str]) -> Names:
        """Of these, by the keys of their names, only the plain name."""
        return self.only(
            {
                key
                for key, owner in self.owners.items()
                if key == owner or owner not in owners
            }
        )

    @property
    def more(self) -> Names:
        """The other tones of names that a pack says already, and those that come again."""
        return self.only(self.says.keys() - self.new.says.keys())
