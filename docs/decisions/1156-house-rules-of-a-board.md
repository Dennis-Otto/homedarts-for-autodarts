---
description: "Why a house rule belongs to the board, everybody there may write one, and a paid voice says it once and never during a game."
---

# House rules of a board

- Status: accepted
- Date: 2026-12-27

## Context

Whoever throws a 26 gets the next round: every board has such rules, and they are half the fun of an evening. Nobody remembers them at the right moment, and the caller, who sees every dart, knew nothing of them. An automation could say them for a long time, but only for whoever writes automations, and it would talk over the caller.

Somebody else's words in the voice of the caller bring three questions: who may write them, what a voice costs that says them, and what happens where they meet everything else that he says.

## Options

1. **More sayings,** with a switch for "the loser does something". They would be ours, not those of the people at the board, and chance would decide whether one comes.
2. **A free text for each event in the settings of the card.** Only administrators change a dashboard, each screen would have its own, and a page with a text could make a paid voice say anything.
3. **A list that the board keeps,** written at the board, which goes the same way as every other fact of a visit.

## Decision

Option 3.

- **A rule holds, always.** It is no matter of chance: it comes in the place of the saying of its visit, and whoever hears "Breakfast!" once knows that it will come the next time. Up to four rules of a visit show, two are said, and three at the end of a leg, so that nobody waits for the caller.
- **Everybody who may control the board writes them,** as they choose the voice and the look. Who has to ask an administrator for "Kim sings" doesn't write it down. The switch *Everybody may change this* takes it back for a board where that goes wrong, and an administrator decides what children hear while they play along.
- **The events are those that the journal tells anyway,** and they are about the player who threw. Somebody "lost" where one other has won: of three, nobody knows who has to do it, and of a team, nobody lost alone. The bot fulfills no rule. A list with the surprises would give them away, so it has none.
- **Ready ones first.** An empty field is work. Ten rules take one tap each, and each event has three sentences. They say what somebody does and never what is in the glass, so they hold on an evening without alcohol, and nobody has to drink because of us. Where the words are still nothing for children, a rule has other ones for them.
- **Four taps, and it is heard at once.** *Try* shows the rule on the scoreboard and says it, before somebody keeps it as well: then in the voice of the browser, since nobody pays for words that nobody keeps.
- **A paid voice says a rule once.** The parts around the name are recorded when somebody keeps the rule, and the name comes from the voice pack, where it is already. So no name leaves the house with it, and a rule that comes true never costs anything. It goes by the monthly limit of the voice, without which there is no paid recording at all, and by 3,000 characters a day, so that a tablet at the wall is no money machine: one part comes after the other and counts before the engine hears of it, and only the voice that the caller of this board has may say one. The page tells the price before each tap, what a character costs in this voice included, and [nobody pays more](1102-elevenlabs-through-home-assistants-client.md#the-limit-is-a-promise-about-money). After a change of the voice, one tap records the rules that are on, for the number of characters on its button: as many as the day and the month have room for, and the rest with the tap of another day. While somebody plays, only an engine that costs nothing records. A scoreboard asks for the rule by its number and never with a text.
- **The sounds lie with the takes** and not in the voice pack: a pack can be shared, and whoever loads it has other rules. They stay as long as a rule has them.
- **Never two voices, and never in the way.** A rule comes last behind the calls of its visit and is said while the next player steps up and throws. Before a dart that can win the match it neither shows nor speaks: then the caller makes up for it after the leg. A long one waits for the end of the leg as well, as nobody listens to seven seconds between two visits.
- **What somebody writes is text.** Up to 120 letters in one line, with a name for ten of them and two names at most, without brackets, which would direct some voices, without signs that nobody sees, and never markup. A picture such as 🥐 stays on the scoreboard and isn't read out.
- **The score comes first.** Three rules last for up to ten seconds, and nobody waits so long to hear what the next visit was worth. So its score cuts a rule off, also in the middle of a word, and one that still waits is never said; the scoreboard shows both. On a speaker, all rules of a visit are the end of one play with its score, as each play of its own would come a delay later. The heart before a dart that can win takes their place there as well, since every page of the board waits for it, and so does a call of another board. Where nothing can take the place of a play, as on Music Assistant, it only gets the rules that are over twelve seconds after their visit, or sixteen after a leg. These are estimates for most players: whoever throws quicker still hears the next score late there.
- **It counts when it can't be taken back:** the event of the board comes once the darts are pulled. A correction before takes the rule from the scoreboard, and an undo afterwards says which rules it took back.
- **The list of the rules isn't in the attributes.** The state of a sensor is on every dashboard. The rules stand on their page, and the attribute `house_rules` says only how many hold and that something changed. What a visit has fulfilled is in `moments` with its words, as long as every other fact of it: the scoreboard needs them. The recorder stores neither, and the diagnostics leave the words out.

## Consequences

- A rule is in one language, the one in which somebody wrote it, on every screen. The voice of the browser takes that language, a recorded one has its own accent for a rule in another.
- After a change of the voice, a paid one says a rule once somebody taps *Try*. Until then, or until the tap that records all of them, the browser does.
- A skin gets no fact of a rule. The scoreboard shows it over the skin, so that a rule of the house shows in every look.
