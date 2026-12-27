---
description: "Why the host tells of earlier evenings only what the calendar and the statistics prove, and how somebody stays out of it."
---

# The host remembers what is proven

- Status: accepted
- Date: 2026-12-27

## Context

"Kim, last Friday you lost to Alex. I didn't want to mention it. Oops." A host who was there last week makes a board feel like a regulars' table. But a memory is a claim about somebody who sits right there and remembers it as well. One wrong one, and nobody believes the next. And not everybody finds it funny to be reminded.

The board knows a lot already: the matches of a year, with who took part and who won, how often everybody has beaten everybody, the bests with their day. What was missing is who won an evening, as it forgot each of them with the next.

## Options

1. **A memory of its own:** a diary of everything that happens. It begins empty, and it is one more place with the names of people.
2. **Only the statistics:** how it stands between two players. They have no days, so there is no "last Friday".
3. **What is there, read together,** and a few lines for each evening.

## Decision

Option 3. `memory.py` reads the calendar, the statistics and the bests, and an evening leaves a few lines behind: when it began, who won it, and for the last ones what the host said. There are at most 60 of them, for a year at most.

- **Each memory needs its proof, and two sources that disagree are none.** "3 to 2, in all" needs the calendar and the statistics to count the same. A row has to end with a match that it doesn't belong to, or be all that there ever was: it could be longer than anybody knows otherwise. Where a name has more matches in the calendar than in the statistics, somebody else had it before, and he says nothing about it.
- **The words for the time fit everybody who hears them.** There are 28 of them in each language, such as "yesterday", "last Friday", "three weeks ago" and "in October". An evening belongs to the day on which it began, until six in the morning. After midnight, yesterday is another day for some than for others, so what isn't the same for both isn't said. And everything that somebody could mean by the words has to agree: who won "last week" is only said where nobody won more of another evening of it.
- **A few in an evening, and never two in a row.** At most three with *Now and then* and five otherwise, and the same one rests for four evenings, unless its number has changed. Lines that were said on the last two evenings are chosen less often. Memories come before a match, right after it and with the good night, so never into a throw and never before a dart that can win the match.
- **Nobody hears every week that they have lost.** Who has won the last time, a row and how it stands are one matter: after one of them, the same two have two evenings without, whatever the number is by then. With the nice lines alone, with children, and for whoever isn't teased, he counts nobody's defeats in a row, and with children and for them he says how it stands only when the other one has at least half as many wins.
- **What he remembers holds for the whole house.** With two boards, the same two may have met at the other one on that very evening. He reads the matches of both, and tells only what comes out the same with them and without, so the other board can silence him and never gives him something to tell. Who wants to hear nothing and what he has to forget go to every board, also to one that is added later.
- **It is on from the start, and everybody has a switch.** With it, he says nothing about somebody's past, not even that they won the last evening. It is not the switch for the cheek: somebody may like to be teased, and still not want to hear about last week. He never says that he leaves something out.
- **An administrator can have him forget.** He takes only what came afterwards from then on, also for those who walk on, and also after an older backup has come back. The whole sentences that a voice has said about an earlier evening are deleted. The calendar and the statistics stay, as they belong to everybody. Whoever is deleted is forgotten at once: their seats in the calendar are marked, so that somebody new with the same name inherits nothing.
- **A memory is a line as any other,** with a place for the time. So it has a mood and a level, follows a correction and an undo, and can be banned. The board tells every screen and speaker the same day by its key, and each says it in its own language.
- **No voice falls silent by the update.** A voice that was recorded before has none of these sounds. So each fact with a memory brings the line that he would have said without it, and the card takes that one where a sound is missing.

## Consequences

- The tests have a second historian: the referee writes a diary of random weeks, with renames, merges, deletions, visits that are taken back, draws, teams of the calendar evenings past midnight and a second board, and knows only what the words of a line claim (`tests/test_random_memories.py`).
- He says less than he could. Two who beat each other in turns hear seldom who won, eight days ago on a Monday has no words at all, and with two boards he is silent where they disagree.
- A recorded voice needs 28 sounds for the times, a calm and a lively one of each where it has moods, and those for 32 lines: about 1,900 characters in English with the nice ones, 2,550 with the cheeky ones and 2,700 with no filter, and in German 2,100, 2,850 and 3,050. The stage directions of ElevenLabs come on top, with up to 650. The times come before the lines that need them, so that a recording which stops halfway is worth something.
- An older version ignores what is new in its stores, and forgets it with the next save: who has won the evenings, about whom he says nothing, what he had to forget, and that a seat in the calendar belongs to somebody who was deleted. The calendar, the statistics and the bests stay as they are.
