# Changelog

All notable changes of HomeDarts for Autodarts, called Autodarts up to version 1.18. The complete notes of every version, with each pull request, are on the [releases page](https://github.com/Dennis-Otto/homedarts-for-autodarts/releases); what comes next is in the [roadmap](docs/roadmap.md). Versions follow [Semantic Versioning](https://semver.org/).

## Unreleased

## [2.36.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.35.0...v2.36.0) (2026-12-29)

### Features

- **Gotcha shows whom you can catch:** while you throw, the tile of everybody ahead of you says how far, such as "17 ahead", and what sends them back to 0. If one dart can do it, its bed stands out; if it takes two or three, the tile shows an easy way with the darts that you have left. It moves on with every dart. Skins get the same as `chase`.
- **In Gotcha, the caller has something to say when somebody goes back to 0:** each time, also with *Now and then*, and with words of its own for a revenge, for two at once, for the second time tonight and for somebody who had come far. Whoever was sent back hears of it with the next visit. Now and then he also warns somebody whom the next player can catch, notices a near miss and mourns for a gotcha that a bust takes back.
- **The caller no longer goes silent near the end of a match:** before a dart that can win the match, he kept silent each time, and beginners need many of these darts. Now he does so only the first two times that a player comes to it in a leg, and only the first time with *Whenever he can*. With *Ragebait*, he never keeps silent.
- **Whoever takes long hears about the visit as well:** with *Whenever he can* or *Ragebait*, the caller also has something to say to a visit before which he had asked where the player is.
- **Two rules for Gotcha give whoever is far behind a second chance,** so that nobody is out of it near the end. With *Same last two digits*, a dart that brings you exactly 100, 200, 300 … points behind whoever leads sends the leader back to 0, as if you had the same score. With the *Joker number*, whoever is at least 100 points behind gets a number for each visit, and the first dart in it takes everything from the leader. Both are off until you switch them on, alone or together, also for automations with `same_digits` and `joker` of `homedarts.start_game`.

### Bug fixes

- **The caller no longer falls silent when a skin plays its sounds.** With a skin such as Big Show, a surprise, a high visit, a bust, a leg or the match took his saying away, and with *Ragebait* and *Whenever he can* you often heard nothing at all after a visit. Now the saying comes after the score as always, on the screen and from your speakers, with the answer of the second commentator and the words of the host. The sounds of the skin get quieter while he speaks. A film with its own sound still has the room to itself, and your next dart still ends a saying.
- **The keypad shows its dartboard again:** since 2.34.0, its view *Board* was empty, although a tap still counted. Found and mended by redzer-irl.

## [2.35.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.34.0...v2.35.0) (2026-12-29)

### Features

- **You hear the second commentator much more often**, also in the middle of a leg: now and then he answers a saying of the host in one dry sentence, such as "For the record: nothing.", and every few minutes the two have a short dialogue while somebody pulls the darts. With three beginners at the board and cheeky sayings, that is about every three minutes, instead of about once in an hour. Between the legs, with *Often* and *Whenever he can*, two of three lines of the host are now a dialogue, instead of one in three or one in two; *Now and then* stays as it is. Nothing of it comes before a dart that can win, and the next dart ends it. A voice that costs nothing records the new answers by itself; for ElevenLabs, the page **Sound & show → Second commentator** says how many characters they count, and nothing is recorded before you tap **Record the dialogues**.
- **Ten more surprises over the whole screen,** with *Party fun* on *Party*. A dart beside its double by the width of a wire goes to the video referee. After three darts at a double without a hit, you ring at a door where nobody wants to buy anything. Whoever keeps hitting the 1 has a bonus card for it, and a round in which nobody hits much puts the board to sleep. A dart that bounces off hands in its notice, the lift goes down after a strong visit, two players with the same score meet at high noon, and whoever is far ahead lies in a deck chair. Each goes on with the evening, and the next dart ends it at once. [The whole screen](https://dennis-otto.github.io/homedarts-for-autodarts/tricks.html#the-whole-screen)
- **An award for the last one.** With three players or more, the last one of a match of X01, Count-Up or Gotcha gets a medal of their own, once the show of the winner is over: *Place 3 of 3. Bronze!* It leaves the button for the rematch free. Like everything that teases, there is none without the teasing, with children, on a calm evening and for whoever is in *Only nice ones for*.
- **Cobwebs for whoever takes aim for ages.** They grow in the corners of the screen, and a skeleton waits. The scores and the darts stay free, nothing makes a loud noise, and the dart ends it. They come at most twice for each player in an evening, never before a dart that can win a leg, and for nobody who isn’t to be teased.
- **Something happens at nearly every visit now.** Where a visit brought no surprise and the caller said nothing either, a small sticker fills the gap: the mandatory applause for 7 points, the wall that leads 4 to 0, or a dart that was meant exactly like that. In our evenings of three beginners, about 7 of 100 visits still went by without a word or a picture, instead of 13. The scenes over the whole screen take turns with the new ones, so there are about as many as before.

## [2.34.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.33.0...v2.34.0) (2026-12-28)

### Features

- **A voice for each player:** everybody can choose another voice of the house, and it says their points, their bust and their game shot, so at a party you hear at once who is up. Everything else stays with the host. You find it in the dialog of the nickname, on the new game screen and in the menu of the players card, as soon as there is a voice pack in the house; *None* is the start, and then the host says everything. It records nothing and costs nothing, and the calls from the speakers in the room have the same voices. [A voice for each player](https://dennis-otto.github.io/homedarts-for-autodarts/scoreboard.html#a-voice-for-each-player)
- **Delete a dart that does not count.** Somebody threw before their turn, or the board saw a dart that was none: tap it and then **Delete dart**. It scores for nobody, and the player at the board has another one instead. The dart can stay in the board, and pulling it alone does not end the visit.
  - **After the takeout, the scoreboard says who has a dart left,** such as *1 dart left for Alex*, with the button **Next: Kim** beside it. The caller says it once. If Kim has thrown already, delete that dart and tap the button: it counts as Kim's first.
  - **Also once the next player has thrown.** Until now, their first dart closed the way back to the visit before. Delete the darts of the next visit, and *Undo* is there again.
  - **A tap brings a deleted dart back** until the visit ends.
  - For automations there are the actions `homedarts.remove_dart` and `homedarts.bring_back_dart`, and the blueprint *Enter darts by voice* knows "Delete the last dart". An automation from it knows them after the update, with no change from you.
- **What you can do with a running game is in the menu of the scoreboard.** Somebody stops playing? **Menu → Take a player out**, and the others play on. **Undo last visit** and **End game** or **Stop tournament** stand below it, each with a second tap, and the menu says what stays: finished legs count, an unfinished leg or match doesn't, and a tournament ends without a winner. Where nobody can leave, as with only two players, it says why. On the new game screen, *A player has to go home* is called *Take a player out* now, too. [The menu](https://dennis-otto.github.io/homedarts-for-autodarts/scoreboard.html#the-menu-at-the-top)
- **Whole sentences to the last dart.** Near the end of a match, the caller says less and less, down to a whispered "40". Whoever likes "Alex, you require 40" better switches on *Whole sentences*, on the page **Sound & show** below **Calls** or in the settings of the card, and keeps the walk-on, the music and the victory. [How a match ends](https://dennis-otto.github.io/homedarts-for-autodarts/scoreboard.html#the-end-of-a-match-silence-and-victory)
- **Large details, readable from the oche.** **Menu → Sound & show → Look** has three sizes for what stands beside the big numbers: the average, the legs and the checkout route in X01, the marks and the MPR in Cricket, and as much in the other games. *Large* makes the average and the MPR at least one and a half times as large where there is room, *Very large* mostly twice, and the big number gives way a little. Choose it for every screen or for one alone. Nothing jumps during a game. [Large details](https://dennis-otto.github.io/homedarts-for-autodarts/scoreboard.html#large-details)
- **The names on your speakers with one tap:** Many finished voices have no names, so a speaker says "you require 40" and never who throws first, who leads or who has won. The settings of the voice now say so, right below it, and name the text-to-speech engine at your home that can say the names. One tap chooses it. An engine that may cost money says so before, with its limit.
- With *Party fun* on *Party*, what happens to everybody again and again takes the whole screen. Three darts beside the board crack the glass, or a search party looks for them. A visit of two points turns the scoreboard into a desert, your best visit of the match gets the show of a 180, a 26 is served as breakfast, and after the second bust in a row the scoreboard is under water. Each is a joke of a few seconds with noises of its own, which goes on with the evening, and the next dart ends it at once.
- **Photos of the players.** Tap the nickname of a player in a new game, or *Edit profile* in the menu of the players card, and choose a photo or take one: a phone offers its camera, and under an address with https the tablet on the wall has one, too. Move the face into the circle, and it shows wherever the picture of a player shows, on every board of the house and in every skin that shows pictures. It needs no person of Home Assistant.
- **Faces that one recognizes from the oche.** With up to four players, the photo of a player, or the picture of the person they are linked to, is large on the tile, and the score keeps its size. Whoever wins a leg or the match or throws a 180 shows large in the confetti, and the winner also on the second screen, in the match summary and among the surprises that take a bow.
- **A photo stays private.** It stays in your Home Assistant, only pages that are signed in there get it, and it goes with the player. The place and the time that are hidden in many photos are gone, and it is in no report, no stream, no shared file, no log and no diagnosis. Everybody who may control the board can take it away again. Ask first, and for a child the parents. [A photo of a player](https://dennis-otto.github.io/homedarts-for-autodarts/scoreboard.html#a-photo-of-a-player)
- **Ragebait: the caller puts everybody down, after every visit.** Choose it under *Tonight* for one evening, or as the fourth level under *How cheeky*, above *No filter*. He has something to say after practically every visit, a good one too: no comfort, no praise without a sting. He begins with contempt, gets into a rage as the poor visits add up, breaks down in the end, and begins anew. It asks once whether everybody in the room is grown up and wants it.
- **He keeps count, plays parts and tells stories.** The darts in the wall, those since your last triple, your average: what he says is true. As a judge, a satnav or an airport he judges your darts, and some stories take him a whole evening, such as his bet against you. These are in German for now, and the other four languages have more than 200 lines each.
- **Never with children, and never about you.** While *Children are playing* is on, or somebody plays who hears only nice ones, nobody can choose it, and where it is on, it rests until they have finished. And it is about nothing but throwing, playing and losing: never about looks, origin, faith, family or illness.
- **A recorded voice says it once you have recorded it.** The page says how many calls it lacks and how many characters they are, with one button. They come first in the recording, so your evening works even if your monthly limit ends it early. Until then he says the worst that the voice has. In German it is about 27,500 characters for a voice that already has *No filter*, and about 53,000 for one that has only the nice sayings. Nothing of it is recorded before you tap.
- **168 more German lines for *Cheeky* and *No filter*,** for poor visits, misses, busts, missed doubles and lost matches.
- **You also play in the Autodarts app? Then let only your games in HomeDarts count.** The new setting **What counts** has two choices: *Every dart*, as before, or *Only games in HomeDarts*. With the second one, darts outside a game count for nothing: for no session, nor for the heatmap, the darts of the day, the streak, the daily goal, the personal bests and the weekly report. Your lights and automations still react to every dart. The first dart after a match starts no other one then: you do, with **Rematch** or on the new game screen, and alone the next leg waits until you tap **Continue**. A session changes nothing about that, whoever starts it: if free practice shall count as well, choose *Every dart*. You find it in the **Training** view of the automatic dashboard, under *Training settings*. [What counts](https://dennis-otto.github.io/homedarts-for-autodarts/entities.html#what-counts)

### Bug fixes

- The link to the dashboards at the end of the setup loads the page again, so that *Add dashboard* offers HomeDarts there. In a page that was open before the first board, it was missing. The dialog also says that a page on another screen, such as a tablet, needs to load once: until then, its dashboard says *Timeout waiting for strategy element*, which is now explained in the troubleshooting.
- **The start of a match and the score in legs from a speaker:** With a voice without names or without "Game on!", nothing was said there, even with an engine for what the voice lacks. It now says "Alex to throw first. Game on!" and "Alex leads 2 to 1." If the name comes too late the first time, you hear "Game on!" alone.
- **One hiccup of a speaker no longer moves the caller to the phone:** if a speaker refused a single call, such as a Bluetooth speaker whose connection breaks off for a moment, the call was lost, and the phone or tablet at the board said everything for the next minute. HomeDarts now gives the speaker a second try half a second later, so the call is heard and the game goes on from there. Only a speaker that refuses this one as well is left out for a minute. [The page of the speakers](https://dennis-otto.github.io/homedarts-for-autodarts/speakers.html#if-something-is-off) says how to hear everything from the speaker, and nothing from the phone.
- **A nickname, a dart and a birthday stay with their player.** When somebody else took a seat before the first dart, they got those of the player who sat there before, if that one had played only at another board of the house. Now each player keeps their own.
- **A tap on the new game screen counts, even while a nickname arrives.** The rows of the players were drawn anew under the finger, and the tap was lost. The nickname now waits until the finger is gone.
- **The monthly limit of a voice also holds after a clock that was ahead.** If the clock of Home Assistant was weeks ahead for a while and ElevenLabs didn't say just then when your month ends, HomeDarts began a new month, and went on with it once the clock was right again. So up to one more limit could be used in the same month. Now what was said before counts until that month is over, also where the clock was ahead more than once, and where the key lacks the permission for *User* and ElevenLabs never tells your month. [Whose month counts](https://dennis-otto.github.io/homedarts-for-autodarts/scoreboard.html#elevenlabs)
- **The best checkout and the best score of a training game are whole again** below the target of *Checkout training* and *Treble 20*. On a TV 720 lines high and on some phones on their side, the lower edge of that line was cut off.

### Improved

- **Skins load their fonts from their own files,** from Home Assistant or from the code of the skin itself, as with the background of the card. A font from an address on the internet is left out, and whoever builds the skin reads why. [Settings, fonts and files](https://dennis-otto.github.io/homedarts-for-autodarts/skins.html#settings-fonts-and-files)

## [2.33.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.32.0...v2.33.0) (2026-12-28)

### Features

- **More sayings for whoever throws badly.** Until now, only a visit far below your own average counted as a weak one, so beginners heard next to nothing. With *Cheeky* or *No filter*, every visit below what you usually throw counts now, and in Killer or Cricket every visit that brings nothing. With *Whenever he can*, a table of beginners hears something after most visits. Until now it was about every third in 501, and hardly any in Killer.
- **No mercy with *No filter*.** The caller no longer waits for a kind word before he teases you again, and after three weak visits, comfort is a rare surprise. With *Cheeky*, he teases twice in a row and then leaves you alone once. *Nice* stays as it was, and so do *Children are playing* and the players who hear only nice ones.
- **89 new German lines for bad throws,** 58 of them for *No filter* and 31 for *Cheeky*. A recorded voice says them once you have recorded them in **Sound & show**.

### Bug fixes

- **The caller says his sayings to the end.** Whoever pulled the darts cut him off, as the call for the next player took his place, so hardly any saying was heard whole. Now it ends with the next dart, and "you require 40" comes right after it. Whoever switches the sayings off, or chooses a calm evening, ends it at once. A bot waits up to four seconds for him, unless its pause is shorter than a second.
- **A surprise takes away no saying any more.** The short tune of a surprise silenced what the caller had to say about the same visit. In a *Party* evening of beginners, that was two of five sayings.
- **A recorded voice falls silent no longer after you have made the caller cheekier.** The board chose among all sayings, also those that your voice doesn't have, and each of those was silence. Now it chooses among what the voice has, and repeats one after a while rather than say nothing. To hear the cheekier ones, record them in **Sound & show**. **After the update, reload the page on each screen once**; until then, that screen goes on as before.

## [2.32.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.31.0...v2.32.0) (2026-12-28)

### Features

- **Six finished voices for your caller, free and with a few taps.** The settings of the caller offer them under **Voices from others**: Thorsten in German, Cori and LJ Speech in English, davefx in Spanish, SIWIS in French and Pim in Dutch. Listen, load, and the caller speaks with it at your home, without an account and without recording anything. [A finished voice](https://dennis-otto.github.io/homedarts-for-autodarts/free-voice.html#a-finished-voice)
- **For skins: the band can answer the darts.** With [`answers`](https://dennis-otto.github.io/homedarts-for-autodarts/skins.html#music) in a piece of music, each dart that sticks gets three tones that fit the bar that plays, higher with each dart of the visit. After two triples that can still become 140 points or seven marks, the drums roll until the third dart, while the band waits behind a curtain, and a bust stops the music like a record, for two seconds. Before the dart that can win the match there is still nothing but the heart. The example *Groove* shows how; a skin without `answers` sounds as before.
- **The evening as a sports report.** Once the host has said good night, a button on the scoreboard and in the players card opens about a minute to read and to hear, as after a match on television: the headline, the story of your evening, the best moment, a dry word of the expert, how it ended and what is still open for the next time. It comes only on a tap. A tournament has a report of its own, with the podium.
- **Everything in it is true, and nobody who lost is laughed at.** There are 171 lines in each of five languages, written by us, so no AI makes anything up. How cheeky it may be goes by the caller, and with children every line is a nice one. Whoever doesn't want to be in it is chosen in **Sound & show**, **Sayings**, under **Nothing in the report about**. HomeDarts keeps the reports of the last five evenings for 30 days, and one goes at once with the profile of anybody in it.
- **The caller reads the report, with a band and a crowd.** Tap on **Listen**, and it plays on the speakers of the board or on your phone, with a laugh behind the dry word of the expert, who has the voice of the second commentator. With Piper it costs nothing. With a voice of ElevenLabs the button says the price, it counts within your monthly limit, and once it is there, the report plays as often as you like for nothing. Without such a voice, your device reads it aloud. The new action `homedarts.play_report` plays it from an automation, such as with the first coffee.
- **Send the report to whoever wasn't there.** Your phone sends it as a short audio file, after HomeDarts has asked whether that is all right with everybody whose name is in it. The page says what the voice allows, such as with a free account at ElevenLabs, and where a browser has no menu to send a file, it saves it. The report of an evening with children is sent nowhere, also not later.

### Bug fixes

- **The prize for the highest visit** counts Halve-It, Bermuda and Shanghai as well, so nobody hears "higher than anybody" after a better visit there.
- **Whoever goes home before their first leg is over** isn't greeted as somebody new the next time.
- **A long name in the players card** takes a second line in a narrow tile, instead of ending in "…". And whoever has thrown at the board has a place there from the first visit on, not only once a leg is over.
- **Renaming a player** says before when another birthday is saved for the new name, and which day stays.
- **Another name for a seat in the middle of a leg** leaves the birthday with whoever had the seat before, once they have played here on an earlier evening.
- **The ordinary Thorsten of Piper says short calls more clearly, too.** With *thorsten*, the German voice that many have, "5" and "Ziel" lost their first sound and were hard to understand. They have it now, like most other short calls. A voice that you have recorded before gets this once you record it again, in the settings or with the action `homedarts.generate_voice_pack`.
- **With a skin, a tournament goes on after its first match.** From the second match on, the scoreboard stood still at "Next up … starts in 3 s" until the match was over. Thanks to [redzer-irl](https://github.com/redzer-irl) for finding and mending it.

## [2.31.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.30.1...v2.31.0) (2026-12-28)

### Features

- **Birthdays.** Whoever has their birthday is congratulated by the host before their first match of the day, by name, and the band plays a short song while the hall claps along. A small hat sits at the name on every screen all evening. One more line comes at the first good visit, and one before the host says good night.
- **The day and the month of a birthday, never a year,** stand in the dialog of the nickname. Nobody is asked for them, and an empty field is never mentioned. *Celebrate today* in the same place is for a party on another day and for guests. The date stays in the profile in Home Assistant and in the backups of the board, and goes with a player who is deleted.
- **A recorded voice says the lines for a birthday once its new calls are recorded.** Until then, the band plays without them. A skin can show who celebrates with `player.celebrates`.
- **A second commentator.** The host no longer talks only to you: an expert answers him, factual, without any emotion, a complete professional. "Your prediction?" "Somebody wins." "That's bold." "I stand by it." The two talk before a match, between two legs, after a match, at the prize giving and with the good night, about every third time the host says something, and never while somebody throws a leg. There are 115 dialogues in English, 114 in German and more than 90 each in Spanish, French and Dutch, and none comes twice in an evening.
- **You choose the second voice** on the scoreboard, under **Menu**, **Sound & show**, **Second commentator**, with our proposal first: the **Dry expert**, whom ElevenLabs invents for you. The [guide](https://dennis-otto.github.io/homedarts-for-autodarts/scoreboard.html#the-second-commentator) has every step. Any other voice that you could record works as well, also one of another provider, or the host answers himself in a slightly deeper voice. Choosing costs nothing, and what the dialogues count, for the host and for the second voice, stands on the button that records them: the second voice says only its own part, about 3,600 characters in English and 3,800 in German at most. A voice at home, such as Piper, does it for nothing.
- **The dialogues are sayings like the others:** they follow how often and how cheeky the caller may be, children hear only the nice ones, and one tap on 👎 bans one for good. The list of the sayings has them all, with a switch and a sample. They come from the [speakers](https://dennis-otto.github.io/homedarts-for-autodarts/speakers.html) as well, and whoever has no second voice, or only half of a dialogue, hears what the host always says.
- **A party meter that all of you fill together.** Choose *Party* in **Sound & show**, and a thin line above the scores fills with every visit: a good one brings more, and a surprise the most, at any level of skill. For a few seconds the line says what you got and why, such as *Party meter +4 · Flying doubles!* With four friends it is full about every twenty minutes, and then everybody plays a minute of **party fever**: the edge of the screen glows, every surprise is golden, and most visits have one. The caller announces it and counts the last ten seconds down, but never over a dart that can win. Without the music of a skin, the march of the walk-on plays under it. Nothing covers the scores, and no throw waits.
- **The surprises of the evening take a bow.** After a match with at least three new surprises, they come back on a small stage around the dart of the winner. A tap or a dart ends it. Whoever plays with a skin that celebrates a win in its own way keeps that.
- **The quiet hours go for the screens too.** *The screens are softer at night, and nothing flashes* stands below the quiet hours of the speakers: then the caller speaks half as loud on every screen of the board, music and effects are softer still, there is no confetti and no film, and a glow is only dim. If you have quiet hours already, it is off until you switch it on.
- **For automations and skins:** the event `party_fever` for [a lamp in the fever](https://dennis-otto.github.io/homedarts-for-autodarts/automations.html#a-lamp-for-the-fever), and `evening.meter`, `evening.fever` and `ui.quiet` in the [skin interface](https://dennis-otto.github.io/homedarts-for-autodarts/skins.html#scenes-that-live). A skin with `draws: "meter"` draws a meter of its own. *Party meter* in **Sound & show** or `party_meter: false` switches the meter, the fever and the bow off; the surprises stay.

### Bug fixes

- **The caller no longer repeats himself after a restart of Home Assistant.** When it started again within half a minute of the break of a tournament, or of his question for another match, he said it once more in other words. Now he remembers that he has said it.
- **A 26 counts for the evening in the last round as well.** When the last round decided the leg, the caller spoke of the 26 but didn't count it: he could announce the first one of the evening twice, and his total at the end was too low. The same went for three misses, a bust and missed doubles.
- **The prize for the highest visit of the evening also looks at Count-Up and Gotcha.** Whoever threw 180 there heard that nobody went higher than the 137 of somebody else in X01.
- **A caller of Piper says short calls more clearly.** At the start of a sentence, Piper swallows the first sound of a short word, so "vier" sounded like "wir". Its German voice *thorsten_emotional*, the Dutch *pim* and the Spanish *davefx* now say most of the numbers up to twenty, most of the tens and many single words with their first sound; a few calls sound as before. A voice that you have recorded before gets this once you record it again, in the settings or with the action `homedarts.generate_voice_pack`: Piper then says every call anew. What a voice gets by itself are only the calls that it lacks.
- **Make a skin:** where the scene of a skin fails, *Check my skin* names only the failure, and no longer says of the other games of that kind that they show the standard look on purpose.
- **On a full screen, the three beds to throw next no longer cover the lower edge of the points.** Where the points need the room, the beds and what they leave, such as *T20 T20 T16 leaves 40*, now share one line. That was so on phones and on most tablets.
- **You can still take a visit back after changing a setting.** The daily goal, the pause and the level of the bot, the keypad, the achievements, a player's person, the holes of Golf while you play X01: each of them took *Undo* away in the middle of a game. Now the visits before stay, and your setting too. Only what begins the game anew or changes its rules still ends *Undo*.
- **New training plans from the options of the board no longer interrupt a game.** The board started anew for them, which took *Undo* away. Now it has them at once, as it does from the editor of the training card.
- **After a rise in price, new calls come by themselves again.** If ElevenLabs costs more in the middle of a recording, HomeDarts waits for your next tap. If that tap was for the dialogues of the two commentators or for the names of the bot, the waiting never ended: the calls of a later release no longer came by themselves each month, although you had allowed it. Now they do, once such a tap has recorded everything. Calls that the rise itself had held back still have a button of their own.
- **A corrected name is said right away, also after another model.** If you recorded a voice again with another model while a guest was away and then corrected how their name is said, the voice went on saying it the old way until you tapped. Now it learns the name by itself, as before.

## [2.30.1](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.30.0...v2.30.1) (2026-12-28)

### Bug fixes

- **With two boards, you can take back a visit again.** When somebody began a game at the other board with a name that the bot had at yours, the bot took another one, and *Undo* was gone. Now the visits before stay, and the bot keeps its new name.
- **Whoever has gone home from Killer has not lost the match.** It counted in their profile, in the head-to-head and in the last matches. Now it is one of those who stayed, as in every other game.
- **The bot takes a name in Hindi, Thai and other letters with signs for the vowels.** If a player's name began with the same letter, it got another one.
- The caller no longer says who won an evening, or that it ended level, when the training calendar is full and has lost the first matches of it. The calendar holds 3,000 matches.
- **A score no longer waits for house rules.** After a visit with two or three rules at once, the score of the next one could be more than seven seconds late. Now it cuts a rule off, and the scoreboard still shows it. A speaker of Music Assistant can't be interrupted, so it only says the rules that are over about twelve seconds after the visit.
- **A house rule no longer breaks off in the middle of a word** where a speaker has several to say at once. What doesn't fit comes right afterwards, unless the next score is there first.
- **"You require 40" no longer waits for house rules** before a dart that can win a leg. On a speaker, the call and its heart take the place of a rule, and on a screen, the call comes before the rules that still wait.
- **The heart before the last dart beats on every screen of the board when the speaker doesn't play it,** for example because it was busy. Until now, only one screen noticed, and the others stayed silent until the first dart.
- **You pay what the button says.** If your account at ElevenLabs names a higher price for a model than HomeDarts knew, or if a voice from the library costs more than others and Home Assistant hasn't heard of it, the button said too little: at one and a half times the price, 5,078 characters where 7,617 were counted. Now each number goes by the prices of your account. With your tap, HomeDarts asks your account once more, which is free, and if it costs more by then, it records nothing and shows you the new number first. A recording also ends at the number that you have seen. Only its last sentence may go beyond it, and a sentence that failed where ElevenLabs doesn't say what it has cost; that still counts for your monthly limit. If a recording ends for its price, the rest waits for your next tap, also after a restart. That goes for a new voice, new calls, the names of players and of the bot, dialogues, samples and house rules. **If you record a voice before December 31, 2026, update first.**
- **A recording that fails costs less of your limit.** A call without a sound counted in full, also where ElevenLabs had taken nothing for it. Now it counts with what it has really cost, as far as ElevenLabs says so.
- **Trying another model no longer records all names of the bot again.** If a voice had them, another model for it recorded them as well, although nobody had ticked them. Now they stay as they are, and the button for the names of the bot tells what they count in the new model.
- **House rules in a dearer voice tell the right price,** also on a page in another language than the voice: there, the button said that they cost nothing.
- **Many house rules can be recorded with one tap again after a change of the voice.** If they needed more than 3,000 characters together, there was no button for them, only a word about a limit. Now it takes as many as fit into the day, and the rest the next day.

## [2.30.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.29.0...v2.30.0) (2026-12-27)

### Features

- **For makers of skins:** in an extra round after a tie of Killer, Round the World and Gotcha, `side.shot` has the points that everybody has thrown in it, and not only those of the visit at the board.
- **The top of the scoreboard has one *Menu* button now: the caller, *Sound & show* and full screen wait behind it, and `menu: false`, or *One Menu button* switched off in the card editor or in the settings of the dashboard, brings them back to the top.** On a phone, the scores get the room of a whole row. *New game*, the keypad and the thumb down for a saying stay one tap away, a small speaker on the button says whether the caller is on, and the menu says how the running game is played. A tap beside the open menu only closes it, and a line at the top says once on each screen what waits there. The films and the pages of a skin are in the menu as well. A TV that Home Assistant casts to stays as it was. Thanks to [redzer-irl](https://github.com/redzer-irl) for the idea and the code.
- **House rules: what happens here after a 26?** On the page *Sound & show* of the scoreboard, everybody at the board writes down what holds at home: "Breakfast! Kim gets the next round." The caller says it with the name of whoever it hits, and the scoreboard shows it large. Ten rules are ready to use with one tap, a rule of your own takes four, and *Try* plays it at once. There are 15 occasions, from a bust to a match lost without a leg, and you can say a rule yourself into the phone. With children, the ready rules have other words, a calm evening has none, and before a dart that can win the match nobody talks. A paid voice says a rule once, within your limit, and the page tells the price before the tap; a rule that comes true never costs anything. After a change of the voice, one tap records all of them. Without a rule of yours, nothing changes.
- **An event for automations:** `house_rule` tells which rule somebody fulfilled, with the name and the words, to keep count on a list, for example.
- **Skins with music for the whole evening.** A skin can bring music that goes along with the game: calm at the beginning of a leg, fuller towards its end, everybody after a 180, only a heartbeat before the dart that can win the match, and a song for the winner. It changes with the bar, gets quiet before the caller speaks, also from the speakers of your home, and begins at once after a rematch. Between two legs, in the statistics and on the new game screen it plays on, only more quietly. **Sound & show** has a switch and a volume for it on each screen, and a calm evening has none. Authors need one file and its tempo: the new part `music` in the [skin interface](https://dennis-otto.github.io/homedarts-for-autodarts/skins.html#music) does the rest. The playground plays it with **Sound**, its check says when a part has odd bars or is far too loud, and the example *Groove* shows how it is done.
- **The caller says who throws next, if you like.** Switch on *Call who throws next* on the page *Sound & show*, under *Calls*, or in the settings of the scoreboard. In every game with two or more players, whoever comes to the board hears their name, from the screen and from the speakers, in the recorded voice or by the engine that you chose for what it lacks. It stays short, never comes right before "Alex, you require 79", is whispered with the number near the end of a deciding leg, and is silent before a dart that can win the match.
- **The heart beats from the speakers, too.** With *Heartbeat before a dart that can win* on, it beats three times behind "you require 40", in the same sound, and the next dart ends it. Until then, the screen is silent, and has the heart from the first dart on. With a speaker that can't be stopped, such as one of Sonos, all of it stays on the screen.
- **The first page of *Sound & show* says in words which calls are on,** so that you find where to switch one.
- **New calls for a party that is on its way:** a meter that all of you fill together, and a minute of party fever once it is full. A voice that HomeDarts records gets the words for it now, although nobody says them yet, so that a voice of ElevenLabs that is switched off on December 31, 2026 has them as well. They are 22 more sounds, about 900 characters at ElevenLabs, and count to your limit as every other call does. A **plain** voice goes without them.
- **The screen stays on during a game at an `http://` address too:** until now, the scoreboard in full screen could keep the screen on only at an address with `https://`, and a kiosk or a tablet went dark in the middle of a match. In Chrome, Edge and Firefox it now stays on at every address, without a setting. The caller and your music sound as before. On an iPhone or iPad, and in Safari, it still takes `https://`, and the scoreboard says so once. What works where, and how a kiosk of your own never goes dark, is in the guide under [Full screen](https://dennis-otto.github.io/homedarts-for-autodarts/scoreboard.html#full-screen).
- **Dialogues of two commentators for a recorded voice,** for a second one who comes with one of the next versions: a dry expert, with whom the host talks between two legs. You don't hear them yet. They can be recorded now because ElevenLabs switches off its default voices on December 31, 2026, and what is recorded by then stays. For a voice that costs something, they have a button of their own beside it, **Record the dialogues**, with the number of characters: about 5,000 to 9,300 in English and 5,300 to 9,800 in German, depending on how cheeky your caller may be. Without a tap, nothing is recorded or paid. The button goes by the price that Home Assistant knows: if your account at ElevenLabs names another one for the voice or the model, that one counts, always within your monthly limit. A voice at home, such as Piper, records them by itself while nobody plays.
- **"Single 8" instead of "8".** A caller who calls every dart by its bed now says a single by its name as well, as he does with "Double 16" and "Treble 20". The voice of the browser does it at once. A voice that you recorded has 20 new calls for it, 171 characters at ElevenLabs: one at home records them by itself, any other with a tap on **Record … new calls**. Until then, it says the number as before. **With a voice that ElevenLabs switches off on December 31, 2026, record them before that day.** By its points, a dart is called as before, and so are the route, the next target and the numbers of Random Cricket.
- **The caller remembers earlier evenings:** who won last Friday, who has beaten the other one five times in a row and who has just ended that, how it stands between you, and how long the highest visit of the board has stood. He says only what the training calendar and the statistics prove, with two boards what is true at both, and a few times in an evening at most. Whoever loses every week doesn't hear it every week. In the settings of the caller, under **What he remembers**, you switch it off for everybody or for single players, and an administrator can have him forget the earlier evenings. A recorded voice says these lines once they are recorded, and until then what it has always said. They are about 1,900 to 2,700 more characters in English and 2,100 to 3,050 in German; with ElevenLabs, whose voices get stage directions as well, 2,150 to 3,350 and 2,300 to 3,650. If you go back to version 2.29.0, it drops who won the earlier evenings, about whom the caller says nothing, and what he had to forget; the calendar, the statistics and the bests stay.
- **The sticker of a trick covers no score in a skin that has room for it.** A skin can say where the small sticker rests after its large entrance, such as beside the board, on a screen that stands upright and on a wide one. Without that, it lies in the middle at the bottom, as before. Whoever makes a skin finds it at [`rest`](https://dennis-otto.github.io/homedarts-for-autodarts/skins.html#settings-fonts-and-files).

### Bug fixes

- **Whoever has gone home isn't called to the front any more.** If somebody left a match of three or more with *A player has to go home*, the host still gave them a prize at the end of the evening. Now he only names them if they have won it, and calls them again once they play again.
- **The bot takes the name that you choose for it,** also when somebody here is called the same. Often it got another one, such as after a game with a player of that name. Only somebody who plays right now, or who has said their name for a voice themselves, keeps it.
- **A fault in the drawn darts of the players leaves the scoreboard as it is.** Before, it could show no game at all.
- **A restart of Home Assistant no longer takes the prize giving of a tournament away.** If it came right after the last match, nobody was called to the front. Now that happens as soon as Home Assistant is back, once, as long as nobody has begun another game and half an hour hasn't passed.
- **Killer no longer waits for somebody who has gone home.** In a match of several legs, the next leg wanted a number from them, and a rematch had a seat for them. Now those who stayed play on in their order, and whoever you add again by hand is back. A leg without them begins as calmly as any other, and no longer counts in their profile.
- **In Killer, *A player has to go home* offers the right people:** also whoever has no life left, and nobody while only two are left and another leg follows.
- **A locked tablet is quiet at once.** The music of HomeDarts and the crowd of a skin could play on after you had locked the tablet or gone to another app, and after a call, the crowd went on in the middle of an old part. Now all of it stops at once, and the crowd begins anew when you look at the scoreboard again.
- **The bot no longer throws into its own call.** Where "Elias, you require 68" would still be going on with its first dart, as from a speaker that is heard late, the caller says only "68", or a screen with sound says it in time.
- **Skins:** on the TV of the [playground](https://dennis-otto.github.io/homedarts-for-autodarts/playground/index.html), the scoreboard was a little taller than the screen, so a scrollbar stood beside it, also in the pictures of `check-skin.mjs --pictures`. Now it fits, as in Home Assistant.
- When you delete the player who has won an evening, the caller no longer says that the second best has won it.
- A sentence with a name that a voice has recorded in one go is heard even if the voice lacks one of the sounds that it would otherwise be put together from.
- **A recording that pauses because ElevenLabs doesn't name the price of a voice says so.** It said that your limit was reached, though much of it was left. You don't need a higher limit: record again later.
- **A new guest's name gets all its tones,** also when the next guest comes before the caller has learned them. Until now, a voice that may only learn new names kept the plain name for good.
- **Another language no longer breaks the list of voices.** With fewer voices than before, the settings stood still. The voice that you have chosen now also stays chosen when the list has a new order.
- **A sample of a voice without a price says so,** instead of talking about a recording.
- **A file of your own stays.** Whoever put one where a recording had paused found the voice of the engine there after the next one. A name of yours that is exactly as large as the recorded one is now recognized at once, so the caller no longer mixes both voices.

### Improved

- **A dry expert among the ideas for a voice of your own.** He never gets excited and is impressed by nothing. His sample has no shouting in it, only two of his own dry remarks.
- **Recording a better voice fits on a phone.** The voice, a sample, what it costs, your limit, the last day of the voice and the button are in sight without scrolling. Moods, the model, the names of the bot and how it is counted wait behind **More**, and one engine is open at a time. **With a voice that ElevenLabs switches off on December 31, 2026, record before that day.**
- **Before you record a voice on the internet, the settings say clearly that the names of your players go to its provider.** It stands right above the button, no longer in small print.
- **What a sample and a new name count fits the voice,** also with one that costs three times as much, or with the cheaper model. Where ElevenLabs hasn't named the price of a voice yet, the settings say that it may count more. And the limit says that it is a number of characters, not of money.
- **An idea for a voice of your own comes in the language of your caller,** also when you change the language after you have tapped it. Three voices that ElevenLabs has made for you come into sight, wherever you are looking by then.

## [2.29.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.28.0...v2.29.0) (2026-12-27)

### Features

- **Whole sentences for those who play often: with a voice that ElevenLabs switches off on December 31, 2026, record them before that day.** After it, nothing new comes in that voice, and what is recorded goes on speaking. So "Alex, you require 40" comes in one go, without a seam. Tap **Whole sentences** beside a recorded voice, choose for whom and how many, and see what that costs before you say yes, and how much of it still fits by then.
- **They cost what you have seen, and once.** They are recorded while nobody plays, within your limit. Calls and names that the voice still lacks go first, and there is always room for the names of four new guests. A sentence that fails holds up no other one, and one that is recorded stays and speaks, also after an update that words it otherwise.

## [2.28.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.27.0...v2.28.0) (2026-12-27)

### Features

- **Shout the 180 yourself.** *Say it yourself*, beside a recorded voice in the settings of the caller, takes a call or a name with the microphone of your phone, cuts your words out of the noise of the room and puts them into the voice in the place of the engine's, as loud as those. A call can have several takes, nothing recorded later says it over, and it never leaves your Home Assistant. It comes along when you choose another voice, and a name when you rename its player. Whoever deletes a player, or merges two, reads that such a name stays, and how to delete it for good. Browsers give the microphone only to an address with https.
- **Your speakers may speak with a voice that ends soon, and now you hear of it in time.** What has no recording, such as a new name, comes from the speakers in the voice that stands in the options of ElevenLabs in Home Assistant. That is often one of its default voices, which ElevenLabs switches off on December 31, 2026. The settings of the speakers and a notice in the repairs say so, with the voice that ElevenLabs suggests in its place and a link to these options. After that day, HomeDarts goes on asking for the voice, and tells you when ElevenLabs refuses it.
- **Names sound like the sentence around them.** A caller with moods, such as one of ElevenLabs, now says every name in several tones: calm in "Alex, you require 40", loud in "Game shot, and the leg, Alex!", whispered before the last dart, and each as the sentence goes on after the name or ends with it. The sounds of one call are equally loud, without the breath at their ends, and follow each other more closely, on a screen as well as from a speaker. What you have recorded stays: the settings say how many characters the new tones count, about 60 for each player, once.
- **The words before a name are recorded once more,** in every voice that you recorded in the settings, also in one without moods: with a comma at their end, they go on into the name. These are 23 to 30 sayings, about 500 characters, and up to 960 with the cheekiest ones. A voice at home does it by itself, any other only as you have allowed it, within your limit, or with a tap.
- **"180" comes before the last tone of a guest.** A new voice says every name once, then the scores and the calls that a game needs most, and only then the other tones of the names: first those of whoever plays, then those of whoever was there last. So a small limit is enough for a caller who is of use.
- **A pack that you make by hand can have these tones as well,** such as `alex_calm_on.mp3` and `alex_loud_end.mp3`. `alex.mp3` alone works as before.
- **You choose a new voice from the library of ElevenLabs, right in the settings of the caller.** Those that suit a show stand first, in the language of your caller. You listen to one and take it with a tap, which costs nothing, and see how long it stays if somebody takes it back. It needs a paid plan at ElevenLabs. **You do this once:** open your key at ElevenLabs under *Developers*, *API Keys*, and allow it *Voices* for writing as well.
- **You invent a voice of your own.** Describe whom you have in mind, or tap an idea such as the showmaster, and ElevenLabs makes three proposals to listen to. What they count stands on the button before, and your limit holds for it as well. For this, the key also needs *Voice Generation*.
- **Beside a voice that ElevenLabs switches off on December 31, 2026, stands the one that follows it,** to hear and to take with a tap.
- **Before you go back to the free plan of ElevenLabs, the settings say what to record first,** and afterwards which voices learn nothing new. Everything that is recorded goes on speaking.
- **A guide shows how to get a voice that costs nothing,** step by step, with Piper at home or a voice of your own from ElevenLabs. The second way should work with a free account there, but nobody has tried it yet. The settings show the ways as well, as long as you have no better voice yet.
- **A recorded caller calls the bot by its name.** For *Elias (Bot)*, it now says "Elias", in the same voice and mood as everything else. The name is recorded as the match begins, like that of a new player: at home by itself, with a voice that may cost something only as far as you have allowed it for new players, about 60 to 100 characters for each name, once, and never the last ones that a guest may need. **Record names of the bot** beside the voice records all forty at once and says before how many characters they count.
- **Two more free voices of Piper can be shared with their sounds:** *pim* and *ronnie*, both Dutch.
- **Everybody walks on before the first match of an evening.** A march plays and everybody claps while the host says something true about a player: who won the last evening, who has thrown a 180 here before, who is new. Then a roll of the drum, the name, and the band and the crowd let go. A voice of ElevenLabs draws the name out like a hall announcer. Whoever joins later has a walk-on as well, and the others are only named. The first dart ends it at once, and `call_show: false` leaves it out.
- **In a tournament, everybody is called once,** before their first match, and once more before the final. When several boards begin at the same moment, one of them has the march and the others only call the names.
- **The caller is easier to understand over music and a cheering crowd,** also on a tablet with a small speaker. Both are quieter while the caller speaks.
- **A prize giving at the end of the evening.** After a few matches, tap *New evening*, or let the board rest for a quarter of an hour, and the host calls everybody to the front, from the last place to the first, and nobody goes home without a prize: for the highest visit of the day, for the most breakfasts, or for what the wall had to take. Each prize has a reason that really happened. A tournament ends with one of its own, with third, second and first place, also when somebody has to go home before the last match.
- **The host has a tournament in hand:** he announces the final, sends you for a drink in a longer break, and calls you back a minute before it goes on.
- **The question of the evening stays open until somebody answers it.** Who stops the winner of last time? The host comes back to it, and whoever ends a losing streak is told so.
- **Nicknames.** Below every name on the new game screen, there is now room for a nickname: tap it and type one, or roll the die beside it until one fits. Guests get one by themselves, and with *A new one every evening* each evening brings a surprise. The scoreboard shows it small below the name, and the caller calls it over the whole room as everybody walks on: "Alex! The Kettle!" Statistics and records keep the name. The lists are made at home, written for each language on its own, and only as cheeky as the caller may be: while children are playing, all of them are nice.
- **For automations and skins:** `nickname` beside the `name` of a player in `scores`, `player.nickname` for a skin, and `ui.nicknames()` for its own new game screen.
- **In the bull-off, the scoreboard and the caller say plainly that each player has one dart.** Whoever threw three darts at the bull against the bot saw all three in the board, and the distance of the first alone. The rule stays as the professionals play it: the first dart that stays in the board counts. Now the scoreboard says so before the throw, a further dart turns grey in the visit and on the picture of the board, and *The first dart counts* says why. Beside the darts stands how far from the bull the dart is that counts, in place of the points of all three. The caller says it too, once per bull-off, if you let him talk. A voice that you have recorded gets the three new sentences like every other one that it lacks.
- **For makers of skins:** in the bull-off, `game.dart` says which dart counts, every other one is `dead` and adds nothing to `visit.points`, and `game.note` has the words for it. The sensor *Detected visit score* counts the same dart alone.
- **"Names and words" says where each name comes from, and every one of them can go.** The names that you typed in, the players of your boards and the room stand in groups of their own. ✕ beside a player deletes the whole player: it asks first, says what goes along and on which boards, names a board that isn't loaded right now and so keeps the player, and tells why where a board refuses, as during a tournament. ✕ beside the room makes the caller leave it out, and a tap brings it back.

### Bug fixes

- **Another choice for a voice that breaks off is finished later.** From lively to party, a recording that stopped among the names left them as they were, and the settings said that nothing is missing.
- **A name that was recorded once more is heard at once.** A browser could go on playing the old one for days.
- **No more "Bot" where the scoreboard says "Elias (Bot)".** While the name is missing in the voice, the caller leaves it out, or says "the bot" where the sentence needs somebody. In a pack that you made yourself, `bot.mp3` is no longer used: `the_bot_calm_on.mp3` is "the bot", and `nora.mp3` a name.
- **"Alex leads 2 to 1" is one sentence.** It was put together from four single words, slowly and harder to understand. A recorded voice now says each score up to four legs in one go, for 120 to 260 characters once, depending on the language. A voice at home records them by itself, any other only as you have allowed it, or with a tap.
- **What the caller claims is true.** Every one of his sayings, in all languages, now goes through random evenings with a referee who writes down what really happened. That found lines that said too much. *Too many* is only told where it was too many and not where the double was missing, as in Gotcha. *One dart, that's all it took* needs a leg that ends with a double, and no try before it. *Last game* and *You again* wait until there was one, *A thrashing* until it was one, and a hundred points or more that don't count no longer fall asleep in the air. A lead only melts for whoever really had it, also among three or more, and nobody has to come back from the leg before, nor from one that you started again with *New leg*.
- **Nobody is called new who played earlier tonight.** Somebody who had gone home before a leg was over was greeted as if they had never thrown here. And of two who had only lost together, long ago, the caller said that they had never met.
- **A draw counts as the last match.** After one, the caller still spoke of the winner of the match before it. A match that somebody wins because the others go home counts for a winning streak as well.
- **The answer to the question of the evening comes to those who heard the question.** In some languages, the caller said who had stopped the last champion, though he had never asked who would, or that his question still stands. And who only walked on as the winner of last time was taken for such a question.
- **A turn that is passed is no throw.** The caller made fun of its few points, though nobody had thrown.
- **Nothing that is only said can stop a game.** Should a saying, a small surprise or a word of the host ever fail, the visit counts as always, the next player is up, and the log says once what went wrong. An evening that can't be stored or read again costs its prizes and what was said, never the game.
- ***Look for a newer version* never leads to another voice, nor to an earlier one.** Where somebody shares several voices on one page on GitHub, HomeDarts showed the newest of them all, whichever voice you had. It now finds the next version of yours, also behind a release that is broken or gone, and asks GitHub ten times at most. If it finds none, it says so right where you see it, on a phone too, and no longer claims that yours is the newest.
- **A voice whose release has a tag with a slash, such as `kim/1`, has a page of its own as well,** so its next version is found.
- **The Dutch settings suggest a voice of Piper that people understand.** They named *mls* as the example, whose short calls such as "180!" are no words. They now name *pim*.
- **Four free voices of Piper say every number clearly.** Each said one or two of them badly: *ljspeech* 40 and 60, *cori* 12 and 105, for which it took up to four seconds, *davefx* 2 and 8, and *thorsten_emotional* 5 and 10. HomeDarts now writes these for them in a way that they say well. A voice that you have recorded at home gets the better sounds by itself.
- **Nobody pays for the name of a player who is gone.** Whoever deleted or renamed a player while a voice was learning the name still paid for its other tones. It now ends with the one that is on its way.
- **A voice records nothing in the middle of a game any more when its board is set up again.** While Home Assistant loaded a board anew, such as after a change of its options, the caller took it for a board where nobody plays, and a voice that lacked a call could ask its engine for it right then. Now it waits until the board says whether a game goes on.
- **Late into a knockout, as long as somebody hasn't begun.** With a bye in the bracket whose player had moved on already, the board said that it was too late, although others were still waiting for their first match. Now the newcomer plays one of them for the place in the bracket, as in a full one.
- **What you throw at the bull for the start is no visit any more.** Whoever threw three darts there could set a personal best, raise or lower the average of the training session and the week, and find *Last 140* on the scoreboard, all before the match had begun. Now the bull-off only decides who starts: it stays out of the training session, the personal bests, the visits of the week and the last visits, and automations hear of no visit there, so no light celebrates it. Your darts still count for the day. After the bull-off, the tile beside the darts says which dart *Undo* brings back. Personal bests that an earlier bull-off set stay as they are.
- **A long word stays inside the tile of its player on the scoreboard.** *Miss* for a dart beside the board in the bull-off, above all in German, and a score of four digits, such as 1001, were wider than the tile on a phone, or with several players, and ran into the one beside it. Now they get as small as the tile needs, on a scoreboard with or without full height and in the overlay of a stream, and nothing moves on the page. A score of up to three digits keeps its size.
- **A bull-off ends when you pull the darts, also after a dart by hand.** When the board missed the last dart at the bull and you entered it, the bull-off waited for *Next player* even with an empty board, and the first dart of the match counted for nobody.
- **A dart that you took back stays with you.** After *Undo* in a bull-off and a restart of Home Assistant, pulling the darts booked it again before you could put it right.
- **A display shows who throws at the bull.** All through a bull-off, *Practice remaining score* named player 1 as the player at the board, and with it a display with the score, such as an LED matrix, and your own automations. The scoreboard always had it right.
- **A tap on the bed that the board has read already changes nothing.** For a bullseye and for a miss, it counted as a correction: the dart lost its place on the board, and with it its distance in a bull-off, and the correction rate of the detection went up.
- **The keypad is free again once the bot has won:** it went on saying "The bot is throwing; the pad waits for your turn." until the next match, and on the live card, the last visit couldn't be undone. It now works as after a win of your own, in every game.
- **No cheer for darts that bring nothing:** whoever needed the 16 in Round the World and threw 17, 18 and 19 got "Onwards and upwards!", as if they had counted. A visit that is worth nothing in its game gets no cheer now, in every game and in training, however well it was thrown. A joke about it may still come, and the caller says "Look who's in front!" only when your own darts brought you there.
- **A skin knows the points in the play-off of Killer:** after a tie, the visit with the most points wins, but `visit.scored` was `null` there. It has the points of the visit now, as in Round the World and Gotcha.
- **The training week adds up.** Random weeks with sessions, plans and days without Home Assistant went against a referee, over the turn of the year and the change of the clocks. When Home Assistant was off while the week ended, the weekly report said that your training streak was 0; it now has the streak that you had when the week ended.
- **A training game sets its best once its darts are pulled.** When the board read the last bull of *Around the Clock* or the doubles wrongly, the game was over for a moment, and its number of darts stayed as your personal best although you put it right. It now counts with the visit, as a won leg does, and an undone visit takes it back.
- **The end of a training game is told once.** *Around the Clock* and the doubles sent `drill_finished` with the last dart and again once the darts were pulled, so an automation that listens to it ran twice.
- **A new day begins in every country.** Where the clocks go forward at midnight, such as in Chile or Egypt, *Darts today* showed the number of the day before until the first dart.
- **One session, one average.** The calendar and the sensor of the same session could differ by a hundredth.
- **A new name in the middle of a training plan** keeps that you play this game for the first time.
- **Speakers:** a 180 is called on the speaker right away, also from a tablet or a phone that is slow. Now and then it wasn't called at all: the device made the sound of the crowd by itself and brought it to Home Assistant, and the call waited for that until it was too late. The crowd comes with HomeDarts now, and no call waits for a sound behind it any more, such as that of a film.
- **Speakers:** the engine under *Voice for what the recorded one lacks* says names as well. With a voice that HomeDarts recorded, a call left out a name without a recording, such as that of a guest, although you had chosen an engine for it. If the engine takes too long for a name, the call comes without it, and the next one has it. An engine that is out of reach holds up one call at most and takes little of its limit of the month, and the names are back by themselves once it answers.
- **Speakers:** when your voice knows no names, the settings of the speakers say so, and what helps: an engine that says them, or a voice that learns the names of your players. Until now, the calls left them out without a word.
- **The heartbeat before a dart that can win is heard on a phone and a tablet.** Their small speakers play nothing as deep as a heart, so it has higher tones there now, and stays below the voice of the caller. On a television or a computer it is as soft and as deep as before.
- **On a phone, the buttons at the top right of the scoreboard are whole again.** *Sound & show* and the one for full screen stood out of the card at the top, and it cut them off. They now stand beside the title, in a row that is high enough for them, also with a skin and with a long name of the board.
- **"Detection stopped" stands on a phone only once.** While the large note below says it, the small one at the top makes room for the game.
- **On an iPhone, no sign turns into a colored emoji any more.** The triangle of a sample was a blue box there. It has the color of the words beside it now, and so have the arrows of the trends and the hearts in Killer. The button of the caller has a drawn speaker, like the button beside it.
- **When a player can't be deleted, renamed or merged, the players card says why in your language.** It did so in English.
- ***Sound & show* is readable with every skin.** With a dark skin in a light theme of Home Assistant, the page had dark words on a dark ground, and with a light skin in a dark theme light words on a light one. It now takes all of its colors from the skin, on each of its pages, and so do its button and, on a skin with a picture behind the game, the title above the keypad and the explanations of the games.
- **One band at a time.** A skin with music of its own, such as Big Show, had the ticking of HomeDarts over it at the end of a match, the march while its players walked on, and sometimes the band of the winner. Now the music of the skin has the room to itself, and the caller, the drum and the crowd stay. As soon as it is over, the winner has the band again, and without a skin everything sounds as before. If you make a skin: whatever it plays with `loop` in a scene now counts as music, so with a crowd that murmurs all evening, the ticking, the march and the band stay away until the crowd says that it is none, `ui.play("crowd", { loop: true, music: false })`. A tune that plays once says `music: true` to have the room to itself.
- **A triple rate of "100,0 %" stays in its tile.** On a tablet, the training card shows the statistics beside the board, and there the figure ran over the edge of its tile. Where they have little room, they stand in two columns now, as on a phone.

### Performance

- **An old tablet on the wall keeps up with the show.** The music, the drums and the applause at the end of a match go from its memory once the match is over, and are back in time for the next one; those of the walk-on go as soon as the last one has walked on. The spoken words that the scoreboard keeps have a limit as well: those that nobody has heard for the longest go first. So between the matches, the sounds take half the memory they took in 2.26.0.
- **The new game screen does less for each tap.** What a tap doesn't change stays where it is: whoever adds a player no longer has every game drawn anew. With the pictures of the games, each tap had become slower on an old tablet.
- **Longer sayings begin without holding the scoreboard up.** To play every sound equally loud, the card looks at all of it first, which takes less than half of the time now.
- **A skin with its own sounds takes about a third less memory for them.** The long ones, such as the fanfare of a won match, and the music between the visits stay no longer than they are of use. The short ones are there at once, as before.
- **A skin can give its memory back.** A minute after the last scoreboard changed to another skin, the one before can let go of its 3D world, its films and its sounds, and get them again when you come back to it. Whoever only looks at another view of the dashboard finds it as it was for ten minutes. Whoever makes a skin finds it at [`prepare`](https://dennis-otto.github.io/homedarts-for-autodarts/skins.html#big-moments).

## [2.27.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.26.0...v2.27.0) (2026-12-27)

### Features

- **Sound & show: one page for everything you hear and see.** A new button on the scoreboard opens it: the caller on or off and how loud, tonight's mood, the voice, the sayings, the effects, the look, the calls and the speakers. Nothing is more than three taps away, and nobody has to open the settings of Home Assistant. `sound_button: false` hides the button.
- **A mood for tonight,** with one tap for every screen: *Party* brings more sayings and surprises, *Calm* only the calls, and *With children* only nice words. Six hours after the last dart, everything is as usual again by itself.
- **Hear it and see it first.** Every voice, every level of the sayings and every kind of surprise has a sample. A look shows itself for ten seconds on your own scoreboard, and then says how smoothly it ran on this screen, or why it didn't show.
- **Everybody at the table may choose,** also the voice and the look of all screens for good. An administrator who doesn't want that switches *Everybody may change this* off on the page, and whatever costs money, such as recording a voice, stays with administrators anyway. The page never changes your dashboard: one tap takes back all that was chosen there, and the editors say where something of theirs is chosen on the page instead.
- **For automations:** the attribute `household` of the practice sensor says tonight's mood and what is chosen for all screens.
- **The caller, the crowd and the films come from the speakers of your home.** A HomePod, a Sonos, a Chromecast or a Bluetooth speaker that Home Assistant knows: choose it on the scoreboard's page *Sound & show* or in the options of the caller, and the scoreboard sounds from there, with the sayings, the sentences with your names and the band after a victory, also where it shows on a TV that stays silent. It is off until you choose a speaker. Thanks to [gogostoro](https://github.com/gogostoro) for the question ([#1103](https://github.com/Dennis-Otto/homedarts-for-autodarts/discussions/1103)).
- **The sound knows how late your speaker is.** None plays at once, and a HomePod takes more than two seconds. *Test* plays four beeps, you tap along, and HomeDarts knows the delay of yours. What would come too late is left out or stays on the screen, and a film waits for its sound, four seconds at the most. [The sound on your speakers](https://dennis-otto.github.io/homedarts-for-autodarts/speakers.html) shows how late each kind of speaker is.
- **The speaker stays yours.** The volume, quiet hours at night and *Only the calls* are settings of their own. After the last call, the speaker gets its own volume back and on most speakers the radio, too, and if you turn it up or down yourself, your hand wins. A voice that costs money keeps to its limit of the month here as well.
- **You delete a voice in the settings of the caller,** behind *More*, as an administrator. Each voice says how much space it takes. Before one goes, you read how many files of your own are in it, which dashboards, boards, automations and scripts use it, and what recording a voice that you pay for again would cost, or that you can't, as ElevenLabs switches some voices off. For 30 days, a tap brings it back with everything in it. After that, it is gone for good, or earlier if you need the space. The screens that used it speak with the browser's voice meanwhile, and with the old one once it is back.
- **Automations delete a voice pack** with the new action `homedarts.delete_voice_pack`.
- **You load a voice that somebody else has made.** Under *Voices from others* in the settings of the caller, you paste the address of its page on GitHub. You see who speaks, how large it is and what you may do with it, listen to it, and load it with a tap. Where Home Assistant has the same voice, it also learns the names of your players, and says first what that costs where it costs something.
- **You share a voice of your own.** *Share this voice* makes a file for a page on GitHub. It has the sounds where that is allowed. With a voice of ElevenLabs, it has the recipe alone, with which others record the same voice with their own account. That goes for the voices of its library, which need a paid plan, and not for its default voices, which ElevenLabs switches off on December 31, 2026. The names of your players and files of your own never go with it, nor what programs have written into a sound, such as your name. A voice that somebody has made of a person stays at home.
- **Each voice in the settings says where it comes from:** the engine that speaks it, the person who shared it, or files that somebody has put there.
- **The rules of a game are where you choose it:** below the chosen game stands what most depends on it, such as how X01 ends, the holes of Golf, the rounds of Count-Up or the target of Gotcha, which had to be set elsewhere until now. The other rules wait behind *Options*, which says what isn't as usual, so that a quick game needs no tap more.
- **Half a sentence below each rule says what it means,** so that somebody who has never played darts can choose: *The last dart has to be a double: in the narrow ring at the edge or in the red center.*
- **The list of the players is calmer:** each has one row, and the start scores show only with *Different start scores* or *Fair start*.
- **Who plays with whom:** the new game screen shuffles the players at a tap. With *Two teams*, it shows in colors who plays with whom, and what both teams score on average. *New partners* changes the teams, so that after three games everybody has played with everybody, and *Even teams* makes them as even as they get, by the averages of the players.
- **With new partners, somebody else begins:** whoever has waited longest for it, so that after four games each of you has begun once. What you put in order by hand and a bull-off go before that.
- **The caller can be found.** A dashboard that you add has the button **Caller** on its scoreboard from the start, for everybody, and before the first game, a line at the top says once what it does. It stays silent until somebody taps it. A dashboard that you have stays as it is: to have the button there, open the settings of the dashboard with the pencil at the top right, on a phone with the menu (⋮) → **Edit dashboard**, and switch on **Caller** in the section *Scoreboard view*.
- **The new game screen on a phone lying down shows the games at once.** What is being played and the start take one line each, also with a tournament, and with the keyboard open the name that you type is no longer half covered.
- **501 is called 501** when you play against somebody. Alone, it is still *Practice 501*.
- **A skin's own settings are on the scoreboard as well.** Choose a look on the page *Sound & show*, and what it lets you set stands below it: its colors, its music, whatever its maker thought of, for all screens or for this one. *Try for 10 seconds* shows it as you set it.
- **The picture of a game can move in a skin,** on the new game screen and on a wall of games of its own: a film without sound, or a GIF. The still picture is there first and stays for whoever wants less motion. Only a few move at once, the chosen game first, so that an old tablet keeps up.
- **For makers of skins, a skin says more about itself:** what it looks like (`about`), who made it (`author`), a picture (`picture`) and the HomeDarts that it needs (`needs`).
- **For makers of skins, a page has the rules of each game:** `ui.games()` gives them with the same half sentences as the new game screen, and `ui.arrange()` shuffles the players, with their start scores, and makes the teams.
- **For makers of skins, the playground shows the result of a training plan,** with an example that draws it in your first skin.
- **For makers of skins, a setting has its limits:** an `id` of up to 64 letters, and a text as its value up to 200, as Home Assistant keeps no longer ones. Any other setting is left out, and the console of the browser says why.

### Bug fixes

- **A voice that ElevenLabs no longer has is asked for once, not again and again.** ElevenLabs switches its default voices off on December 31, 2026. A voice that you recorded with one of them goes on with everything that is there; only new names and sentences need another one. The settings of the caller now say so for each voice, with the date, and so does a notice in **Settings → Repairs** of Home Assistant where a dashboard or a board of yours speaks with it. After that day, HomeDarts asks for nothing more with such a voice by itself, also where you update only in the new year. Until now, every new name and every whole sentence asked for the lost voice anew and counted to your limit, and nobody told you. The same holds for a voice of the library without a paid plan. *Try again* beside the voice asks once more, for one character.
- **The action *Generate voice pack* keeps the names of a pack until the new voice speaks.** With another voice than that of the pack, it removed the names of the players at once, also when the new voice then said nothing, and the pack learned no new ones any more.
- **The limit of a paid voice holds when the month of your account turns.** What was said in the first minute after the turn, while a voice was being recorded, counted only in the month before, so the new month could cost up to that much more than you allowed. It now counts in both months, also when the clock of Home Assistant is a little off or ElevenLabs doesn't answer.
- **A voice of ElevenLabs that costs more counts more.** Some older voices of its library have a price of their own, such as twice the usual one. HomeDarts counted them like every other, so the number before a tap was too low, and a single sentence could pass your limit before ElevenLabs said what it had cost. The list now names the price beside such a voice, and every number and the limit reckon with it from the first word. That also goes for the words on your speakers and for the action without `voice`, which speak with the voice in the options of the ElevenLabs integration.
- **Files of your own in a recorded voice all stay when you record it anew.** Two files with the same name, such as `kim.mp3` and `kim.jpg`, or `alex.mp3` and `alex.wav`, could cost you one of them, and so could a picture or a note named after a call, such as `180.jpg`. Now each file comes along as it is, also when the power fails just then.
- **A rematch of three players and the bot as two teams keeps the partners.** Until now, everybody moved up by one, and somebody else played with the bot.
- **Everybody keeps a start score of their own in teams.** `start_scores` of `homedarts.start_game` takes one for each of the four, too. Two are still those of the two teams, so your automations start the same match as before; only when the next match has no teams and names no start scores, both partners go on with theirs, and no longer the first one alone. Two players without a name keep theirs in a rematch.
- **A player without a name who plays the bot** sees the legs, the sets and the bull-off that the match starts with.
- **A guest without a name has the same name everywhere.** Whoever was *Player 4* in the match is *Player 4* in the table of the evening as well, and no longer *Guest 2*. And they stay it until the match ends: when *Player 2* goes home, nobody else is called *Player 3* all at once, neither on the scoreboard nor by the caller.
- **An automation that takes a player without a name out by a number means the one on the scoreboard.** Once *Player 2* has gone home, `player: 4` of `homedarts.withdraw_player` is the one the scoreboard calls *Player 4*. Until now it counted the seats, so that player was `3`. If an automation of yours takes the number from an event or an attribute, let it use `place`, and `player` only where there is no `place`. The same goes for messages of your own that say "Player 4"; [the guide](https://dennis-otto.github.io/homedarts-for-autodarts/entities.html#board-events) shows how. With names, nothing changes.
- **Every tap counts, also while something new arrives.** An answer of the board or a new state could take the button away between the press and the release, and then nothing happened: on the new game screen, in the settings of the caller's sayings, and on every other card. The card now waits with its news until your finger is gone.
- **One broken skin no longer takes all the others with it.** A skin that HomeDarts couldn't read left the scoreboard without any skin. Now it costs itself alone, and the console of the browser says which one it is.
- **The check of a skin in the playground calls a drawing slow only when it is slow again.** A busy moment of the computer was enough before.

### Documentation

- **What a whole voice of ElevenLabs counts, put right.** The table in the docs still had the numbers from before the many new sayings, so it said too little: with the nice sayings, it is about 19,000 characters in English and 20,500 in German, not 12,000 and 13,400. The settings have always counted right before you record.

## [2.26.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.25.0...v2.26.0) (2026-12-27)

### Features

- **The caller hosts your evening.** He welcomes everybody, says who plays whom and what is special about it, such as a rematch, a winning streak or two who have never met at your board, knows between the legs where the match stands, asks for one more game, welcomes you back after a break and says good night after a long evening. A bot that begins a leg waits until he has finished. Whoever won the last evening is the question of this one: who stops them? What keeps happening tonight becomes a joke that grows. Give the board an area in Home Assistant, and he greets the room by its name. If you'd rather hear the numbers alone, choose *Never* under *Sayings* in the settings of the caller, or switch off *Say something besides the numbers* for a single scoreboard.
- **The end of a match is a show.** In the last third of the leg that can end it, a low note ticks under the game like a clock, a minute at most, and breaks off before the dart that can win. Then it is silent, and the caller whispers only what is left. Whoever wins gets a blow of the drum, the call, a crowd that jumps up, their name, and a band with three pieces: all of it for the first win of the evening, a final, a comeback and now and then a match that goes to its deciding leg, less for the others, and a short one when the same ones play on and on. It works with every voice, also that of the browser, and `call_show: false` leaves it out.
- **A leg gets applause,** unless the bot won it.
- **Lights can follow how tense it is:** the new attribute `tension` of the practice game goes from 0, when nobody plays, to 4, before a dart that can win the match.
- **The caller says sentences with your names in one go.** "Alex against Sam. We've had that one today already!": before a match, between two legs and after the last dart, a recorded voice now says such a sentence as a whole, instead of putting your names between recorded words. A voice at home does it by itself. One that may cost something does it only once you tick *Say sentences with your names in one go* under *Limit* beside the voice, for at most as many characters in one evening as you enter there, 2,000 to begin with, and never beyond your limit for the month. No sentence is paid twice, so such a voice says none in one go that names the bot, which has another name in the next match. Nobody waits for an engine that is too slow: then the recorded parts speak at once.
- **Names come ahead of time.** *Names and words*, in the settings of the caller, takes the names of everybody who will play sooner or later, and nicknames: typed in, or with a tap on a person of Home Assistant. Every recorded voice learns them at once, so nobody waits for their name in the first game. With a player whom you delete, the name and its spelling go from there as well.
- **A name that sounds wrong gets a spelling for the voices alone.** Write beside it what it sounds like, and listen to it before you keep it. The scoreboard goes on writing the name as it is.
- **The caller may speak another language than the dashboard.** *Record a better voice* now asks for the language of the caller, for whoever wants an English one at home.
- **The bot has a name.** Every new match brings another first name, and the screen writes it as *Nora (Bot)*, so nobody takes it for a player; the caller of the scoreboard and the voice assistant just say Nora. A voice pack has no sound for the name yet: it says "Bot", and calls a game shot without either. A rematch keeps the name, also one that the page of a skin starts, and so does a restart of Home Assistant.
- **Roll another one.** The die beside the bot on the new game screen gives it another name. None comes twice until all of them had their turn, and none is that of a player on any of your boards, not even the first name of a Nora K.: if somebody joins with the name of the bot, the bot takes another one.
- **For automations and skins:** `bot: true` stays, and `bot_name` beside it has the first name, in the events, the attributes and the result of `homedarts.start_game`, which also takes one of your choice. The practice caller goes on saying "Bot", as every new name makes new sentences, which a voice that you pay for charges anew; *Call the bot by its name* switches the name on. The *Word for the bot* of the score display is empty now, which means `Nora (Bot)`; a word of your own stays. Skins find `Nora (Bot)` as the name of the player and `Nora` in `player.rival.name`.
- **The bot plays the party games.** Shanghai, Halve-It, Killer, Golf, Baseball, Count-Up, Bermuda, Round the World and Gotcha now have *+ Bot*, too, beside up to seven players. It aims as somebody of its level would: at the treble or safely at the big single bed, for the double in Golf, for the Shanghai where it can. The one that adapts goes along with you here as well, and Killer no longer needs a second person. On the new game screen, the bot that you have set is there for a party game now as well; tap its ✕ to play without it.
- **In Killer and Gotcha, it picks on nobody.** Whom it goes for is up to chance and changes from visit to visit, with a slight eye on whoever leads, and the scoreboard says so, such as *goes for Sam*.
- **Killer, Round the World and Gotcha can have a last round,** so that a leg never drags on: whoever is ahead after it wins, and after a tie the highest visit decides. Against the bot they always have one, which the scoreboard counts down, such as *3 rounds to go*. Among yourselves everything stays as it was, unless you switch on *With a last round* on the new game screen.
- **Players come first.** Where you take every seat, four in X01 and Cricket and eight in a party game, the bot sits the game out and is back for the next one. Until now, you had to send it home first.
- **For automations and skins:** in a party game, the attribute `bot` of the practice sensors also has the bed that the bot aims at (`aim`) and the seat of the player whom it goes for (`after`); skins find them as `game.aim` and `player.rival.after`, and the playground has a Killer with the bot. `homedarts.start_game` takes `last_round`. Your automations start a party game as before, without the bot, unless they ask for it with `bot`, `bot_level` or `bot_name`.
- **Every game of the new game screen has a small picture**, so that you find yours at a glance, and a guest sees what *Halve-It* or *Killer* is about. They show the same in light and dark. In a skin, they take a tint of its accent color.
- **A skin can bring pictures of its own for the games**, with the new part `pictures`: a file for each game that you want to draw yourself. The playground shows them with *New game screen*, has an idea to begin with, and *Check my skin* finds one that doesn't load.
- **Skins can bring pages of their own over the scoreboard,** such as the rules, an introduction that goes with the first dart, or a quick start for a party, also with the next game after a countdown. Each has a button at the top, and [skins](https://dennis-otto.github.io/homedarts-for-autodarts/skins.html#pages) says how to make one.
- **A skin can have the whole new game screen its own way:** a page with `newGame: true` opens in its place, for a tap and by itself after a game, and knows the games, the players and the last game. The new game screen of HomeDarts stays one tap away, for tournaments, and opens where the page fails.

### Bug fixes

- **A recorded voice keeps its sayings when you switch them off.** Until now, HomeDarts deleted them from the voice as soon as nobody played, also when you only made the caller tamer, and recorded them all again once you wanted them back. With a voice that costs something, such as one of ElevenLabs, you would have paid for them twice.
- **A score typed after *Undo* is yours again.** If you took a visit back and then typed your finish with fewer darts than the visit had, the visit counted a second time, and your finish went to the next player. The same happened after darts typed one by one. Now the score takes the place of those darts.
- **Every dart counts once for the day.** *Darts today*, the daily goal and the streak counted a visit twice when you undid several visits and played them again. A dart that fell out of the board counted for the day and for the week, and again once you entered it by hand. The training, the games and the player profiles were right. If you have built graphs of your own from the long-term statistics of *Darts today*, the darts of the day of this update count twice there, this one time.
- **An undo over the end of the week leaves nothing behind.** The darts of the visits that you took back on Monday stayed in the weekly report of the new week.
- **The first dart after a match says who threw it.** The event `dart_detected` of the dart that begins the next match had the name of the winner of the last one, so an automation could speak of the wrong player. Between two matches of a tournament, a dart has no name now, as it counts for nobody.
- **Undo shows only where it takes something back.** When a player left with three darts in the board and one more dart landed on them, *Undo* was there and took back nothing.
- **Two scoreboards of the same board on one page come back as each of them was.** After the page was loaded again, neither of them filled the screen any more, or one went to idle mode that somebody had just tapped. Now each comes back on its own: the one that filled the screen fills it again, and one that is closed leaves nothing to the other.
- **The caller wakes up again beside a second scoreboard.** When a tablet had slept, the caller stayed silent until somebody tapped the screen, if another scoreboard had left the page before.
- **No page loads itself again while you type.** With one scoreboard in idle mode, a page took the cards of an update although somebody was using another scoreboard or card on it. Now it waits until all of them are in idle mode, or nobody has touched the page for five minutes.
- **A scoreboard in a hidden tab no longer takes the full page,** where nobody could see it.
- **A page that waits for Home Assistant asks once.** While Home Assistant didn't answer, a page that wanted to load itself again for new cards sent one more question every ten seconds, and all of them arrived at once.

## [2.25.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.24.1...v2.25.0) (2026-12-27)

### Features

- **A bot that adapts to you.** *+ Bot* on the new game screen now brings one that plays about as well as you do right now, and goes along with you after every visit: throw better, and so does the bot; throw worse, and so does the bot. It knows you from your statistics or from this evening, and somebody new within a few visits. You choose whether it lets you win more often, plays even or challenges you, and a small arrow beside its name says that it speeds up or slackens. With several players, it plays like the middle of you all.
- **Players instead of a number.** Choose *First time ever*, *Beginner*, *Pub player*, *Club player* or *Pro*, each with a picture and a line that says what to expect. The 3-dart average as a number is still there, further down. Automations, voice commands and your last choice work as before; `homedarts.start_game` takes the new fields `bot` and `bot_mood`, and *Practice bot* and *Practice bot mood* are settings of the board.
- **A bot for real beginners.** The weakest bot was still too good for somebody who has hardly ever thrown. Now it goes down to level 5: *First time ever* scores about 10 points a visit, with many darts beside the board, and *Beginner* about 30. Where nobody hits the double at the end, the bot takes a step closer to the board, so that a leg ends all the same. The scoreboard says so in a large line: you may, too, and it stays even if you don't. In *Practice bot level*, a step up from 0 seats a bot of level 5 now instead of 20, and a step down from 20 gives one of 19 instead of none.
- **For skins and automations:** the attribute `bot` of the practice sensors says who the bot is, the level it plays now, and whether it has just sped up or slackened. Skins find it as `player.rival`, with the events `bot_pace` and `bot_closer`, and the playground has two games against the bot.
- **The darts dashboard can have a theme of its own.** Its editor offers the themes of your Home Assistant: the one you choose dresses the views of this dashboard alone, and everything else keeps its look. Open lists follow it, and so does a skin that has a light and a dark side.
- **ElevenLabs stands in the list of voices, with a button to connect.** It opens the setup of Home Assistant's own integration, which keeps the key. The voices appear by themselves afterwards, those for announcers first, and each mood is there to hear. Its voices act: they shout, whisper and draw a 180 out.
- **You set a limit for the month, and it is never passed.** The settings say before how many characters are still to be recorded, how many of them fit into this month, and how many your account has left. It holds for everything a provider says for you: all its voices together, names, samples and automations, also when something fails or Home Assistant restarts. Nor is what your account has left, even if it would go on after that and cost extra. Until you set one, samples and the names of new players stop at 500 characters together. A recording can be stopped at any time.
- **A voice that costs something grows with your account.** The names come first, then the scores, then the sayings that are heard most. When the month or the credits are used up, what is there stays and speaks. Whether the rest follows by itself next month, the settings ask you before the first recording, and you can change it later. So a free account is enough: names, scores and many sayings in the first month, the rest in the months after.
- **An automation that records with a voice that may cost pays for no sentence twice.** `homedarts.generate_voice_pack` then records only what the pack lacks, takes a `limit`, and answers how many characters it counted. Without a limit, it works as before, and a repair suggests one.
- **Every game says what it is about.** Below the title of a party game, a Cricket game or a training game, one line tells a newcomer what counts, such as *The last player with a life wins* in Killer. It stays there during the game and moves nothing.
- **Killer says what to do next.** After the dart that picks your number, it reads *7 is yours!* and *Now pull your dart*, or without Autodarts *Now go on to the next player*, and then which double makes you a killer.
- **A bust says why.** *Bust: no final double* or *Bust: 1 can't be finished* takes the place of *Bust – the score stays*, in a training game as well. On a small phone with the keypad, where nothing said so, it stands in the place of the name until the darts are pulled, as does *Game shot!*
- **The keys S, D and T say what they mean:** *Single*, *Double* and *Treble* stand below the letters.
- **A training plan ends with its result.** It used to end with a plain 0. Now the scoreboard says how each step went, with its number, the darts and the hit rate, what your best was before, and every new record. It stays until your next dart or game, or for at least a minute before the new game screen opens by itself, and the keypad stays beside it. One tap below it starts what you can practise next.
- **Your best at each step counts, not only that of a whole game.** Ten rounds of doubles compare with your own best ten rounds of doubles, for every player by themselves. A game played to its end compares with your own best as well, and with the record of the board as long as there is none.
- **For automations:** `plan_step_finished` and the results of `plan_finished` say `value`, `unit`, `best`, `board_best`, `new_best` and `first` of a step, and whether it was `stopped`, and `plan_finished` has the `minutes`. The attribute `plan_result` of the practice sensor keeps what the last plan brought.
- **For makers of skins:** the scene `planResult` draws the result of a training plan, with a state of its own.

### Bug fixes

- **A new game starts with a fresh clock for the caller.** Where the last game had stood still for a while, he asked for the first player of the new one right away, or greeted their first dart with "at last". Now everybody gets the usual time again, in a new leg as well.
- **The darts of a player who goes home count for nobody else.** With darts still in the board, a player who left before the bot's turn made the bot throw all its darts at once, and the darts left behind then counted for the next player. They did so too when you started a new leg that the bot begins. And in Killer, the scoreboard kept showing the player who had left until the darts were pulled, and the next player's first darts on the keypad counted for nothing. Now the next player, or the bot, is up at once, and the caller still says whose darts were pulled.
- **The bot no longer throws in your turn.** When you threw so soon that the board never said it was empty, your new dart counted for the bot, and the bot's three darts for you. Now the bot throws first, and the dart is yours.
- **A corrected dart stays corrected when another one falls out.** If a dart that landed before it fell out of the board, the wrong reading came back.
- **A dart thrown too early counts once.** When you threw during the bot's turn, and the bot won the leg, the next leg and with it the set at once, your dart counted twice in the statistics if the bot also began the next set. Now the bot throws every visit that it is up for first.
- **The last question before something ends says what ends.** *Confirm?* is now *Really end the game?*, *Really stop the tournament?*, *Stop the training?* or *Really end the session?*, on the button that you tap again.
- **The setup says what each way does.** The menu cut its long names on a phone. They are short now, with a line below each, and an address where no Board Manager answers says what to check. After the setup, you hear where to find the dashboard.
- **The winning dart of a match says so.** *Game shot and the match!* stands where a leg and a match read the same before.
- **A phone lying down keeps the buttons beside the title** when the line below the title is long.
- **Screen readers no longer hear a hint of the new game screen after it has closed.**
- **The screen on the wall always comes back as it was.** The scoreboard could lose full screen and idle mode until somebody tapped it again: when Home Assistant took longer than ten seconds to give the dashboard after a restart, when you added or renamed a device or an area while the automatic dashboard was open, and after an update of Home Assistant itself. Now it fills the page again at once in all of these cases, on slow devices as well, and takes the whole screen with the next tap.
- **A screen no longer ends on the browser's error page.** A page that is about to load itself again for new cards first asks whether Home Assistant is still there, and otherwise waits.

## [2.24.1](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.24.0...v2.24.1) (2026-12-27)

### Bug fixes

- **The bull-off measures the right dart.** If you leave your dart in the board, as the official rules want for one beside the bull, the next player's dart now counts for the next player, with its own distance. It used to count for nobody: the scoreboard kept showing the distance of the first dart, and the next player had to throw again. So throw one dart each, a second one counts for whoever comes after you, and pull the darts when three are in the board. The practice caller calls nobody to the bull who has thrown already.
- **A dart that nobody threw no longer decides the bull-off.** Newer versions of Autodarts sometimes see a dart right after the takeout and take it back two seconds later. That one counted, in the bull-off with its distance and in every other game as a whole visit. Now it is forgotten, and you stay at the board.
- **A dart that bounces off is thrown again in the bull-off,** as the official rules want. It counted as a miss.
- **The bed and the distance of a bull-off no longer contradict each other.** If you put the bed of a dart right and the board keeps the spot it had misread, the bed counts and no distance shows.
- **The scoreboard marks the same leader as the game** when darts land beside the board: a dart in any bed leads, and two misses throw again.
- **The diagnostics keep the last five bull-offs,** with every dart as the board reported it and without names. If a distance still looks wrong, download them right after the bull-off.
- **Your highest visit in the bull-off shows with its last dart,** also when you go on throwing after the one that counted. It waited for the takeout.

## [2.24.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.23.0...v2.24.0) (2026-12-27)

### Features

- **The caller has something to say.** He teases three darts in the wall, serves breakfast with a 26, praises whoever recovers, wonders where you are when it is your turn, and yawns late at night. More than 300 sayings in German, 270 in English and over 140 each in Spanish, French and Dutch, none of them translated, with a crowd that groans, laughs and claps. The bot gets its share, too: after all, he is a machine himself. Your next dart ends each of them at once, every call goes first, and before a match dart he keeps quiet.
- **You choose how often and how cheeky.** In the settings of the caller, under *Sayings*: from *Never* to *Whenever he can*, and *Nice*, *Cheeky* or *No filter*, which swears and is for adults. It starts with nice ones now and then. Players can be left out of the cheek, and nobody swears then while they play. When children are playing, everybody hears only the nice ones, and neither a tap nor a restored backup changes that.
- **Heard enough of one?** Tap 👎 beside the button of the caller: he falls silent at once and never says it again. The list in the settings has them all, each with a switch and a sample.
- **A voice that you record says them, too.** A voice of an engine at home gets the sayings by itself while nobody plays, one that may cost something with a tap in the settings of the caller, and only those that you allow.

### Bug fixes

- **New names really cost no more than 500 characters a month for each voice.** In 2.21 and 2.22, a recorded voice of a provider that may charge for it, such as ElevenLabs, OpenAI or Google Gemini, could pass this limit: when recording the name of a new player failed, HomeDarts asked for it again whenever the players changed, without counting it, and a provider may bill that too. A power failure forgot what was counted, and so did a clock that went back to an earlier month. Now each attempt counts before it is made and is stored at once, and after a failure such a voice waits half a day. If you have recorded a voice with such a provider and *Record the names of new players* is on, update soon. Piper and every other voice at home, Home Assistant Cloud and Google Translate were never concerned.
- **A provider that is busy no longer takes a mood from your voice.** Two answers such as "too many requests" in a row counted as if the voice couldn't shout or tease at all, and the next recording said those calls a second time. So did a connection that was lost. HomeDarts now waits a moment and asks again, and if that doesn't help, the recording goes on later from where it was.

## [2.23.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.22.0...v2.23.0) (2026-12-26)

### Features

- **Small surprises come often enough for a party.** With *Party*, every visit that has something special in it now brings one, without chance, and where several fit, the one that nobody has seen for longest. With *Normal*, the default, the first of each kind in an evening always comes, such as the first 26, and after that about every third or fourth visit has one, where it was every eighth. *Rare* stays as it was. Nobody is teased more than twice in a row, whichever setting you chose: then comes something kind. A greater moment still goes first, and the next dart ends each of them at once. A dashboard that has *Normal* or *Party* set follows by itself. An automation for the board event `trick` hears of more of them now, too: ask for the `level` that you want, as the [example with the light](https://dennis-otto.github.io/homedarts-for-autodarts/automations.html#light-in-the-color-of-the-mood) does.

## [2.22.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.21.0...v2.22.0) (2026-12-26)

### Features

- **The visit says what it is worth in your game.** The tile beside the darts added up the beds, which says little outside of X01: T18, S18 and Bull were 122 in Cricket, and S2 and D2 were 6 at the second hole of Golf. It now says *6 marks* and *1 stroke*, *2 runs* in Baseball, *1 life* in Killer, the targets you hit in Round the World and the points that count in Halve-It, Shanghai, Bermuda and the training games. *Last* says the same of the visit before, and below each dart stands what that dart counts. Where there is no room for the words, the number stands alone, and a screen reader still says them. X01 and Count-Up stay as they were.
- **Five marks and more in Cricket glow.** A visit of five, seven or nine marks is celebrated as one of 100, 140 or 180 points is in X01, on the scoreboard and on a second screen for the big moments.
- **Golf keeps an early dart with one tap.** The last dart counts there, so stopping after a good one is a normal choice, and the button for the next player no longer asks *Confirm?*. A hole without any dart still asks.
- **A phone lying down has more room for the scores.** With the keypad open, the title and the buttons share one row, the picture of the game gets the room of the second one, and the keys grow into the height that was empty below them.
- **For makers of skins:** `visit.worth` and `event.worth` say what a visit is worth in every game, with the words for it in the language of the user, `dart.worth` the same of a dart, and `great` how great a visit is, from 0 to 3.

### Bug fixes

- **A won leg ends the visit.** After *Game shot!* with one or two darts, the keypad took another dart, and *Continue* asked *Confirm?*. Now it takes none, and one tap goes on. So does the first dart that picks your number in Killer or is thrown at the bull for who begins.
- **After a bust, *Last* says 0.** It showed the points of the darts, such as 120, though none of them counted.
- **In Cricket, only marks that count are called and celebrated.** Three trebles on numbers that nobody needs any more were called as nine marks and glowed in gold, and a film for 100 points or more played for darts that counted nothing.
- **A record of points needs a game that counts points.** *New best: highest visit 114* came in Cricket as well, and after a bust. The highest visit of the board now takes only points that count. A record that Cricket has set before stays, as nobody can tell where it came from.
- **Tactics and Wild Mouse show every row on a phone lying down.** With the keypad open, their last numbers and the points were cut off at the bottom. On a very small phone the numbers scroll, and the points stay in sight.

## [2.21.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.20.3...v2.21.0) (2026-12-26)

### Features

- **The caller has feelings.** A recorded voice shouts a 180, groans at a bust and teases you for a 26, and 180, 140, 100, a bust, a leg and the match come in two or three takes, so that no 180 sounds like the one before. In *Voice*, *Record a better voice* asks how it should call: *Plain*, *Lively* or *Party*.
- **Voices with moods come first in the list, with a button to hear each mood.** Piper has a German voice with seven of them, free and at home, and Home Assistant Cloud and Google Gemini know them as well. Any other voice calls livelier where there is an exclamation mark.
- **A recorded voice speaks from the first minute on.** The most important calls are recorded first. When a recording breaks off, what is there stays, and the rest comes by itself or with a tap.
- **Each recording keeps how it was made,** in the file `recipe.json` beside its sounds: the voice, its settings, and the words and the mood of every call. It has no names of players and no keys.
- **A voice that may cost something says so before you record it,** and gets new calls only after a tap. A switch decides whether it records the names of new players by itself, never more than 500 characters a month. A voice at home still gets everything by itself while nobody plays.
- **A voice that you recorded before gets the new takes by itself.** For its moods, record it once more: until then it speaks as it always did.

### Bug fixes

- **Files of your own in a recorded voice stay.** An update that brought new words replaced your own `180.mp3` as well. Now nothing does, and the settings say how many files of yours are in a voice. What an older recording has replaced lies in its hidden folder `.before`.
- **A tap on *Record* no longer hears that a voice is being recorded,** when that is only HomeDarts filling up another one: whoever taps goes first.

## [2.20.3](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.20.2...v2.20.3) (2026-12-26)

### Bug fixes

- **A screen that stays on gets a new version by itself.** Until now, an open page kept the old cards until somebody loaded it again, so an update never reached a scoreboard that is on for days. After an update, a page with a card of HomeDarts now loads itself again once nobody misses it: as idle mode begins, or after five minutes without a tap and a dart, never during a game or while you edit something. The scoreboard comes back as it was. Load each open page once more after this update; from then on, they do it themselves. [After an update](https://dennis-otto.github.io/homedarts-for-autodarts/scoreboard.html#after-an-update) has the details.
- **Full screen survives a lost connection.** When Home Assistant restarted or the Wi-Fi was away for a moment, the scoreboard dropped out of full screen. It now fills the page again at once, and the whole screen with the next tap.

## [2.20.2](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.20.1...v2.20.2) (2026-12-26)

### Bug fixes

- **The caller falls silent when you throw.** What you require, the route of a checkout and the next target end with your dart, in the middle of a word and in every voice, also when there is nothing new to say. After the last dart of a visit, you hear at once what the visit brought: if you throw quickly or while the caller speaks, the dart itself isn't called before it, and no target follows any more. The next target of a training game comes when the next visit begins.

## [2.20.1](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.20.0...v2.20.1) (2026-12-25)

### Fixed

- **The list of films lies over the scoreboard again instead of in it.** With a skin such as Big Show, or a theme whose cards are see-through, the new game screen shone through the list, and neither could be read. The menu of a player, the question before a profile changes and the note on the heatmap have a solid ground there as well.

## [2.20.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.19.2...v2.20.0) (2026-12-25)

### Features

- **In Cricket, each dart shows its marks.** The darts below the scoreboard told points that count for nothing in Cricket, such as 60 for a T20. They now say *3 marks*, *1 mark* or *No marks*, in every Cricket game, and where a tile is too narrow for the words, the sign of a chalkboard: /, X or Ⓧ.
- **The keypad names who throws next.** The button that ends the visit now says *Next: Sam*, with the picture of the player where a person of Home Assistant is linked. While the darts still decide who throws next, as in the bull-off, it keeps saying *Next player*.
- **One tap passes the turn once the visit is over.** After three darts or a bust, the button for the next player no longer asks *Confirm?*. In the middle of a visit it still does, and a quick double tap never takes the turn of the next player.
- **The result of a game can stay on the scoreboard.** The new game screen opened by itself eight seconds after a game, also while everybody still looked at the scores. The new setting *New game screen opens after* takes the time you like, and 0 keeps the result until you tap *New game*.

### Bug fixes

- **The switch between the keys and the board of the keypad no longer lies over the status of the board,** which could happen in Safari on an iPad after a change between the two.

### Fixed

- **In Golf and Baseball with many players, the row of whoever throws comes into sight with the turn.** On a tablet lying down with eight players, the last rows of the table lay below the edge, also when it was their turn.
- **The check of the playground no longer calls a text cut off that is pressed into its place.** In an SVG, `textLength` makes a long name narrower, but Chrome and Firefox tell the width that it had before. The check now asks the text itself.

## [2.19.2](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.19.1...v2.19.2) (2026-12-24)

### Bug fixes

- **After a bust, the keypad takes no further dart.** The keys, the board and the score view go off, and the button for the next player lights up, as after three darts; a wrong dart can still be corrected or undone. Before, you could enter another dart, which counted nothing.
- **Visit says what the visit counts,** not what its darts are worth: 0 after a bust, and 0 before the double that opens a leg with double in. Before, "Visit 180" stood beside "Bust – the score stays". It is the same for the darts that the board detects.

## [2.19.1](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.19.0...v2.19.1) (2026-12-24)

### Bug fixes

- **The caller says the name of a new player from the first game on, in the voice that you recorded.** Before, the name came only after a finished leg, and until then the robot of the browser said it in the middle of a sentence. The name is recorded as the game begins; a call that comes before it is there leaves the name out.
- **"Game shot" sounds English in every voice.** A recorded voice or a speaker read it by the rules of its own language, in German like "gammeschott", and so "Game on", "Leg", "Match", "Double", "Triple" and more in German, Spanish, French and Dutch.
- **The caller no longer says "eight, eight"** when 8 is left and the way out is a single 8.
- **A voice that you recorded gets the new calls of a release by itself,** after the update and while nobody plays, such as "Game on!" and who throws first; before, the caller left them out until you tapped **Record … new calls**. Calls that sound better now, as above, are recorded anew the same way. A voice pack that you copied stays as it is, and one of the action `homedarts.generate_voice_pack` still waits for the tap.
- **A voice that you record in the settings of the automatic dashboard stays chosen.** Now and then, the settings went back to the browser's voice.

## [2.19.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.18.0...v2.19.0) (2026-12-24)

### Features

- **The caller frames the match.** "Alex to throw first. Game on!", "Game shot, and the second leg, Alex!" and, between two players, "Alex leads 2 to 1." before the next leg. Switch it off with *Call who throws first, the number of the leg and the score in legs* (`call_match: false`). A recorded voice gets the 27 new calls with a tap beside it; until then, it leaves out what it can't say, and a pack of darts-caller plays the sounds that it has for them ([the caller](https://dennis-otto.github.io/homedarts-for-autodarts/scoreboard.html#the-caller)).
- **A crowd cheers after a 180** in place of four beeps, once the call is over and not over it. A film or a skin with a sound of its own takes its place.
- **The caller has a volume of its own,** in its settings beside the voice.
- **A better voice that is on the device already is taken by itself,** such as an *Enhanced* or *Premium* voice of an iPhone, and never one that sends the words to the internet.
- **Two skins are ready for your scoreboard:** [Big Show](https://github.com/Dennis-Otto/homedarts-big-show), a TV final in a 3D hall, and [Pixel](https://github.com/Dennis-Otto/homedarts-pixel), the LED dart machine of the eighties. The page [Skins](https://dennis-otto.github.io/homedarts-for-autodarts/skins.html) shows both with a film and the button that installs them, and a link below the field *Look* leads there.
- **A skin that you install on your phone arrives on the tablet at the wall by itself,** within a second or two after you chose it. Until now, somebody had to load the page there again. If it doesn't come, the scoreboard says so and offers to load again, never in the middle of a visit.
- **When the board counts nothing, everybody sees it.** Is the detection stopped, the board offline or calibrating, or does it report an error during a game, a large band above the scores says so, readable from the oche and over every look, with the button that starts the detection. It leaves the score in sight and stays away from what belongs to a normal game, such as pulling the darts or a connection that is gone for a second.
- **What to throw next, larger.** With four players, the way out is half as large again on a TV, and so are the points below the darts. The keys that correct a dart use the room of a large screen.
- **For skins:** a new best of the board comes with the dart that sets it, in `state.visit.events` beside the 180 or the leg. A moment that says it answers with `best: true`. The check for authors advises where the score of the thrower or the way out can't be read at a glance from three metres.

### Bug fixes

- **The caller keeps up with fast players.** With every dart and the route switched on, as for blind players, it fell half a minute behind within four visits. Now a dart is called as soon as it lands: whatever is over by then is left out or cut short, and what a visit scored and who won a leg is always said. After a dart, the caller names what is left and the next bed alone, and the whole route at the start of a visit.
- **An undo or a correction is not said to its end any more.**
- **The sound is back after a reload,** by itself where the browser allows it, otherwise with the first tap anywhere on the scoreboard, which asks for it once. A caller that you muted stays muted.
- **A device without a voice says so.** In the app of Home Assistant on Android, which can't speak by itself, the button looked as if the caller was on, and nothing was heard. Now it says *No voice*, and the scoreboard says how to record one. A computer that speaks like a robot gets that hint once.
- **A voice pack no longer waits for the Wi-Fi.** The sounds of a game are loaded while nobody speaks, and one that is late doesn't hold up the next call.
- **A tablet that wakes up no longer reads out every dart that it missed,** only the scores of the visits and the darts of the last one.
- **A skin that can't show no longer keeps it to itself.** One quiet line below the title says once why the standard look shows instead: it isn't installed, didn't load, had an error or needs a newer HomeDarts.
- **The field *Look* says *Standard* where nobody has chosen anything,** instead of staying empty.
- **A personal best no longer covers the next player.** It used to take the whole scoreboard for seconds after the darts were pulled, with every skin and film that has a moment for it. Now it belongs to the 180 or the checkout that set it, with one small line such as *New record Highest checkout 121 before 96*, also in the standard look.
- **In Cricket, the numbers that everybody has closed can be read again.** They are struck through and no longer nearly gone, so you see who closed them.

### Performance

- **The new score is there first, then the big moment.** With a skin, a 180 or a leg that is won no longer holds back the score of the dart that brought it. On a slow tablet it came about a tenth of a second late, just with the darts that matter most.
- **A skin that draws by itself, such as Big Show or Pixel, shows every dart one picture earlier.** Where Home Assistant sends the two halves of a dart apart, it no longer waits for a clock either.
- **A scoreboard that is scrolled out of sight rests.** A 3D skin went on drawing there, which cost power and slowed down the rest of the dashboard.
- **The sounds of a skin take memory only once you switch the sound on.** With Big Show, that saves a tablet without sound about 25 MB.

## [2.18.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.17.0...v2.18.0) (2026-12-24)

### Features

- **A better voice for the caller, with one tap.** The settings of the caller show the voices that are there, with a sample of each, and **Record a better voice** lets an engine of Home Assistant, such as Piper or Home Assistant Cloud, say every call once. You need to know neither the name of an engine nor a folder, the recording goes on when you close the page, and only administrators may start one ([a better voice](https://dennis-otto.github.io/homedarts-for-autodarts/scoreboard.html#a-better-voice)).
- **The caller knows your players.** Their names are recorded with the voice, a new player's after the first leg, and a deleted one's goes. A name reaches only the engine that you chose, and the settings say whether it speaks at home or on the internet.
- **A recorded voice says everything.** The marks of Cricket, the runs of Baseball, a draw, the round limit, the score to leave and the next match of a tournament no longer switch to the browser's voice. An earlier pack gets these calls with a tap beside it, and the action *Generate voice pack* records them too, both without names of players.

### Bug fixes

- **An engine that never answers no longer blocks every later recording** until a restart: after a minute, the recording ends and says why.
- **A tablet that slept no longer catches up on old calls** of a voice pack when it wakes.
- **A call of several recordings sounds like one sentence.** The silence at the ends of the files no longer leaves holes between a name and what follows, and recorded sounds are all equally loud.

## [2.17.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.16.0...v2.17.0) (2026-12-24)

### Features

- **Everybody has a dart of their own.** When you throw something special, your little dart is the hero of the picture on the scoreboard. Dress it with a tap on the small dart beside your name, on the players card or the new game screen: eight colors, eight faces, eight hats, or the dice for a surprise. Without a choice, your name decides, and guests have one for the evening. [Your own dart](https://dennis-otto.github.io/homedarts-for-autodarts/tricks.html#your-own-dart) shows it.
- **It lives along with the evening:** hot after three good visits in a row, with a plaster after a bust, sleepy late at night, and with a cape for good from your first 180 on.
- **For skins:** `player.dart` has the color, the face, the hat and what the evening does to it, for every player of the game and of the evening.

## [2.16.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.15.0...v2.16.0) (2026-12-24)

### Features

- **The evening so far:** the players card says who has won what tonight, over all games: matches, legs and the highest visit of everybody, also of guests without a name, and who leads. It begins with the first dart, survives a restart, and after six hours without a dart the next visit begins another evening, so the last one is still there in the morning. *New evening* starts it anew at any time. [The evening](https://dennis-otto.github.io/homedarts-for-autodarts/statistics.html#the-evening) has the rest.
- **For skins, the scoreboard remembers:** `evening` has the players of the evening, who leads, and the surprises and big moments that were seen, each with who and how often. Everybody has a `key` for the whole evening, also a guest who changes seats. `side.lead` says how far a side is ahead and `game.progress` how close the leg is to its end, both from 0 to 1 and by one rule in every game, so a picture can lean and music can grow without a rule of any game in the skin.
- **For automations and templates:** the same is in the attributes `evening`, `leg_progress` and `lead` of *Practice remaining score*, none of them in the history, and the action `homedarts.new_evening` forgets the evening.

### Bug fixes

- **The diagnostics leave out the name of whoever held a personal best before.** It stood in what the last visits did.
- ***Delete player* also forgets somebody who has not finished a leg yet,** and a name of more than 20 characters in every place.
- **After three darts, the keypad turns grey** and the button for the next player stands out, instead of keys and a board that still look ready for a fourth dart. A dart of the visit can still be corrected.

## [2.15.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.14.1...v2.15.0) (2026-12-24)

### Features

- **Your first skin in ten minutes:** a [guide](https://dennis-otto.github.io/homedarts-for-autodarts/first-skin.html) leads you step by step from the playground in your browser to your own scoreboard, by yourself or with an AI. From there, a [template](https://github.com/Dennis-Otto/homedarts-skin-template) makes a repository of your own, with a button to publish your skin.
- **Give the whole answer of an AI to the playground:** *Paste over the code* takes the code out of it, and Ctrl+Z takes back everything, also a color and an idea. *Check my skin* now finds a line that is cut in half, names its element and marks it in the picture.
- **Skins with 3D stay quick without a graphics card.** The scoreboard tells a skin when the processor has to draw, so that it shows its light version there, also in the check on GitHub.
- **Party fun for everybody, not only for a 180.** Three doubles, 26 once more, three darts beside the board or your best visit so far: every now and then, a moving picture bursts onto the scoreboard, large and with a title that makes people smile, in every game and on every screen. A beginner gets as many as a strong player. After a second and a half, it flies out of the way of the scores, and the next dart ends it at once. One in twenty comes in gold, and some gags grow with the evening. There are 61 of them; six are for you to find. [Party fun](https://dennis-otto.github.io/homedarts-for-autodarts/tricks.html) shows the others.
- **You decide how much.** *Party fun* in the settings of the scoreboard and of the automatic dashboard says how often: *Party*, *Normal*, *Rare* or *Off*. *Also tease about darts that went wrong* is a switch of its own, for children for example.
- **The light joins in:** each one is a board event, `trick`, with its mood, so an automation can turn the light green for a cheer and violet for darts that went wrong.
- **For your own films:** a file with the name of a trick, such as `breakfast.mp4` for 26, plays in place of the picture.
- **For skins:** the event `trick` with its name, mood and title. Where a skin has no picture for it, that of the scoreboard shows.

### Bug fixes

- **The scoreboard fills its view to the bottom.** At full height, a strip of 16 pixels stayed below it, pale in a light theme.
- **Leaving full screen no longer makes the scoreboard jump.** For a third of a second, a border that nobody asked for pushed it down.
- ***Check my skin* runs to its end** when you select it right after typing.
- **The check in a terminal waits a minute for a busy computer to start the browser,** and says why when it doesn't start.
- **The button of the keypad that ends the visit says what comes next:** *Next turn* when you play alone and *Continue* after the dart that wins a leg, instead of *Next player*. Once the match is over, it goes.

## [2.14.1](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.14.0...v2.14.1) (2026-12-23)

### Bug fixes

- **The board of the keypad no longer covers its hint and the button below it** in Safari, as on an iPad, when the scoreboard fills the screen.
- **A skin shows everything it has on a second screen, too.** Its films, 3D and other large files never loaded there, so the TV beside the tablet got only the light show. A moment that lies over the scene covers the whole card there, in place of a black one.
- **A skin sounds again after you change a setting.** Sounds that it had played before stayed silent until the page loaded anew, and so did the hit of a dart that landed right behind the last one.
- **On a phone, the full-screen button stays beside the title.** With the button for the sound, it took a second row from the scores.
- **The title of the scoreboard stays readable in full screen on an iPad:** it makes room for the ✕ that Safari puts on the top left corner.

## [2.14.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.13.0...v2.14.0) (2026-12-23)

### Features

- **See every change of your own look on your own board.** Open the dashboard with `?homedarts_skin=live` at the end of its address: this page shows a file of a look in the folder `www` as soon as you save it, and says in a corner what is wrong with it.
- **Try a look before you install it.** A link to the [playground](https://dennis-otto.github.io/homedarts-for-autodarts/playground/index.html) with the name of a repository on GitHub, `?repo=owner/name`, shows it in every game. The page asks first, and keeps the code of somebody else away from everything else and from the internet.
- ***Check my skin* finds more:** a game that never says what to throw at, letters that nobody can read from three metres, and a field with a wrong name, once and with its place. On GitHub, `check-skin.mjs` writes a summary and marks the lines.
- **The full-screen button fills the page where the browser has no full screen for it,** as in the Companion app on an iPad, in a page opened from the home screen of an iPad and on an iPhone: the scoreboard then lies above Home Assistant's header and sidebar. On an iPad, that is the best way to play, as no swipe ends it and quick taps bring up no warning. The [guide](https://dennis-otto.github.io/homedarts-for-autodarts/scoreboard.html#the-ways-to-play-on-an-ipad) compares the ways.
- **Make your own look for the scoreboard, right in your browser.** In the [playground](https://dennis-otto.github.io/homedarts-for-autodarts/playground/index.html), a skin runs in a game beside its code: change a color or a line, and you see it at once, on a TV, a tablet and a phone, in 33 recorded games. *Check my skin* draws every move of all of them and says what is wrong, also in a terminal for you and your AI. Nothing to install, and nothing leaves the page.
- **Your own films at the big moments, as at a bowling alley.** A clip for the 180, the game shot or the match plays over the whole screen, and the next dart ends it. Add one on the scoreboard with *New game* and the film strip, no code and no folder to look for; a name such as `180.mp4` says its moment, `180+2.mp4` is one more for chance to choose, and `match_won-alex.mp4` is for Alex alone. [Films for the big moments](https://dennis-otto.github.io/homedarts-for-autodarts/films.html) explains every step and where to get films. Without films, the scoreboard celebrates as before.
- **A second screen for the big moments.** The automatic dashboard has a view for a TV beside the tablet, at its address with `/show` at the end: nothing but the films, and glow, confetti and large words where there is none.
- **A heartbeat before the last dart,** if you switch it on: the edge of the scoreboard beats while the next dart can win the leg, the set or the match.
- **A replay of the 180,** if you switch it on: the clip that a camera makes with the blueprint *Highlight photo* plays on the scoreboard in the next break, as soon as it is recorded.
- **[Skins](https://dennis-otto.github.io/homedarts-for-autodarts/skins.html) celebrate as well:** at a 180, a leg or the match, a skin can bring films, sounds and pictures of its own.
- **For cards and templates:** beside `stakes`, *Practice remaining score* names in `stakes_beds` every bed with which the next dart wins the leg, the set or the match.
- **Which moments** in the settings says how much big moments, small surprises and what goes wrong may show, each for itself: no film for a bust, for example.
- **Celebrate with** in the settings of the scoreboard and of the automatic dashboard chooses films, only glow and confetti, or nothing. `celebrations: false` of your card still switches everything off.

### Bug fixes

- **Looks know what to throw at in every training game,** such as Bob's 27 and Around the Clock, and in the bull-off. The look showed the points there, and no target.
- **The playground shows the game that you choose.** The list jumped back to the one before.
- **A look that draws by itself fits its place again,** also when a tablet is turned in the middle of a visit, or another game begins. Its picture was cut off or too small until the next change of the size.

## [2.13.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.12.0...v2.13.0) (2026-12-23)

### Features

- **The scoreboard can wear a skin.** *Look* in the editor of the scoreboard and of the automatic dashboard gives it other colors, or a whole picture of its own for the running game, such as a chalkboard. Scores, darts, keypad and caller stay as they are. Install skins from the Marketplace, or [make one yourself](https://dennis-otto.github.io/homedarts-for-autodarts/skins.html) with a few lines of HTML: two to copy are there, and one file that explains it all to an AI. Without a skin, nothing changes.
- **More about a game for your automations and cards of your own:** *Practice target* names the player who trains. *Practice remaining score* says in `next_player` who throws next, and in a party game whether a visit without a hit halves the points. The event `personal_best` names who held the record until then.
- **The scoreboard misses no moment any more.** A 180, a bust or a checkout entered as its score is called and celebrated like one that was thrown, and so is a visit whose takeout the board noticed late. The match is called with the dart that decides it, once, and a visit that you take back stays silent.
- **A leg that ends in a tie says so.** In Shanghai, Halve-It and Bermuda, the scoreboard, its caller, the voice assistant and the practice caller say that the leg is played again. The new event `leg_tied` is there for your automations.
- **For cards and templates:** *Practice remaining score* tells in [`moments`](https://dennis-otto.github.io/homedarts-for-autodarts/entities.html#what-the-last-visits-did) what every dart, visit and leg did, such as a life lost in Killer or a number closed in Cricket, and in `result`, `leg`, `last_leg`, `starter` and `visit_id` what no card could tell from the scores. `stakes` says before the dart whether it can win the leg, the set or the match, for a light that dims or a crowd that falls silent.

### Bug fixes

- **The confetti of a won match falls once.** It came again when a tablet was turned or a window got another size, even in the next game.
- **Killer and Cut-Throat name the right winner.** Whoever loses the own last life no longer reads *Game shot!*, a player who is out is no *Killer* any more, and a leg that a dart gives to somebody else shows and says who won it.

## [2.12.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.11.0...v2.12.0) (2026-12-23)

### Features

- **The scoreboard offers what you need most.** Once Home Assistant knows which skill holds you back, the idle scoreboard offers the training for it in place of the plan of the day: *Alex · Practise next: Doubles*, with the reason below. One tap starts it. Once it is done for today, the plan of the day is back, and a plan of your own keeps its weekday.
- **Your reports say what gets better.** The training report and the weekly report end with *Alex gets better: doubles. Practise next: checkouts.*, in the language of Home Assistant. For your own automations, the new event `form_improved` comes at the end of a session in which a skill got better, at most once in four weeks for each skill.
- **Ask Assist "Am I getting better?" and "What should I practise?",** for yourself or for another player, in English, German, Spanish, French and Dutch. If you changed the blueprint *Ask Assist about your darts*, import it again.
- **A training game for your scoring: 99 at treble 20.** 33 visits, about a quarter of an hour, and the 3-dart average that you score with, as before the checkout of a leg. It has a personal best, and it is the training for the scoring in the plan *Weak spot*.
- **Your lights flash at a 180 without an action of your own.** The blueprint *Light show* has a new setting *Lights*: choose them, save, and they flash three times at a 180, a high finish and a won leg, match or tournament, in the color of the moment, and return to how they were. [Your first automation](https://dennis-otto.github.io/homedarts-for-autodarts/automations.html#your-first-automation) shows it in five steps.
- **"Run actions" shows what a blueprint does.** The menu of an automation in Home Assistant offers it, and for twelve of the seventeen blueprints nothing happened but an error in the log. Now the light show plays a 180, the callers say a number on your speakers, the reports send what they would send now, and the ones for Assist tell you what to say.
- **The training report asks for one entity instead of four,** *Training darts*, and the report, the reminder and the board alert arrive as a notification in Home Assistant unless you choose another way. Your automations keep their settings.
- *Training darts* has the average, the highest visit and the 180s of the session as attributes, and *Weekly report* the week so far as a sentence.
- **The scoreboard helps when the board stands still in the middle of a game.** When the detection is stopped, the scoreboard says so, and one tap on *Start detection* starts it. When the board waits for a takeout that doesn't end, or sees a hand that isn't there, for 15 seconds, it offers *Restart detection*. The game keeps its scores.
- **A new button *Restart detection*** stops the detection, waits for the stop and starts it again, on dashboards and in automations.
- **Are you getting better?** The training card says it after two weeks of practice: for your scoring, hitting a number, doubles and checkouts on their own, as the average of a whole evening mixes them all. The four stand on one scale, the 3-dart average of somebody who throws like that, so you see at a glance what holds you back.
- **Practise next:** the card names your weakest skill, and *Start* begins about a quarter of an hour of training for it, at the finishes that you miss most where it is the checkouts. It works without a player name, too. The training is also the new plan *Weak spot*, `plan: weak_spot` of `homedarts.start_plan`, and the new sensor *Practise next* has it all for your automations.
- The new section stands above the heatmap of the training card. If you want the card as before, turn off *Show whether you get better*.
- **A player who comes late joins every tournament,** not only a round robin. In a knockout and in a double elimination, the newcomer takes a bye, or plays somebody who has not begun yet for the place in the bracket; in groups, the newcomer meets everybody of a group until the knockout begins. All results stay, and the match on the board goes on. Tap *New game*, then *A player comes late*.
- **Undo a whole round:** undo the last visit, and then the one before it, up to the last ten. The visit that came back keeps the arrow on its tile, and *Undo last visit* on the keypad and the action `homedarts.undo_visit` go on in the same way. Until now, only one visit came back.
- **From the end of the set-up to the dashboard:** the last dialog has a link to *Settings → Dashboards*, where *Add dashboard* waits.

### Bug fixes

- **The caller of the scoreboard speaks again after the tablet slept.** Where the screen went off, or a phone call came in between, the browser can leave the sound asleep: the recorded calls of a voice pack and the fanfare then stayed silent until you switched the caller off and on. The sound now wakes up with the page, or with the next tap.
- **A restore no longer pushes out the backup that it brings back.** What the board holds is backed up first, which removed the oldest of the five backups, even when that was the one you were restoring.
- Darts entered by hand that a new game sets aside can no longer be undone in that game, where *Undo* showed a visit of the game before.
- A start score of 3 set for an empty seat no longer gives a player who takes it a leg that nobody can win with double in and double out: the seat then plays the score of the game.
- When a board does not unload for a restore, the message says so in your language, and what helps.
- The small badge beside a name on the live card, such as the start score of a handicap, is easier to read in the light theme.
- The training card shows no empty space above *Completed visits appear here.* before the first visit.
- German: the best result of a training game is called *Bestwert*, no longer *Bestes*.
- **Darts count again a second or two after the Wi-Fi of the board is back.** Until now, it could take up to 15 seconds until the integration found the board again, and a visit thrown in that time was lost. A board that is away is asked every second for ten minutes, then every 15 seconds.
- **A few darts in the pause of a tournament no longer get in the way of *Undo the result*.** They count for no match, and the undo now takes back the visit that decided the last one, also when the pause ended while they were still in the board.
- **The points for a win, a draw and a loss survive a restart one by one.** While they made no sense together yet, such as 5 for a draw before you set 5 for a win, a restart put all three back to 2, 1 and 0.
- **The scores are in sight above the keypad of a small phone.** In German, the buttons of the scoreboard took three rows on a phone of 360 pixels, and the scores of a dartboard without Autodarts kept less than one line. The buttons now show their icons there, and with a party the player at the board comes into sight with the turn.
- **The keypad covers no button on a small tablet:** in a game with a long line of rules, such as Golf, *New game* and the full screen lay below the keys.
- The headings of a tournament's table and the numbers of Killer are large enough to read on a phone.

## [2.11.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.10.0...v2.11.0) (2026-12-23)

### Features

- **A player who has to go home can leave a match,** not only a tournament: the others play on from where they are. Tap *New game* on the scoreboard, then *A player has to go home*. This works in every game of three or more players, X01, Cricket and the party games. Until now, the match had to end, or somebody threw for the player who was gone.
- **A player who comes late joins a tournament,** a round robin of up to eight, and meets everybody. The results so far stay. Whoever left by mistake comes back into any tournament, until its bracket has gone on. The new action is `homedarts.join_tournament`.
- **By voice:** "Sam leaves the match", "Kim joins the tournament" and "Rematch", in English, German, Spanish, French and Dutch. The new action `homedarts.rematch` plays the match that has just ended once more. Re-import the blueprint *Start a game by voice* if you changed it.
- **The view *Game settings* of the automatic dashboard makes sense on the first evening.** It begins with the way to a new game, then come the game and its players, the rules of X01, the next tournament, the rules of single games and the bot. It shows a name and a start score for as many players as the next game has, and of a tournament only the settings that its format uses. Every setting is still there, and a dashboard that you took over as your own stays as it is.
- **Players side by side:** two to four players stand in one table on the players card, a column for each, with the best value of every row marked. On a phone, you no longer scroll from one to the next to compare them.
- **The board is away in the middle of a leg?** The scoreboard says that the game waits, and one tap on *Enter the darts by hand* shows the keypad, so that you can finish it.
- **The new game screen says more.** On a phone, where the players are below all the games, the start bar says who plays, and a tap goes there. A tournament format says in a sentence how it is played, and how many matches it has with your players.
- **The export of the players card fits your spreadsheet:** it takes the CSV with semicolons and decimal commas where the number format of your profile has a decimal comma. If you want the file as before, set *Export format* to *CSV*.

### Bug fixes

- **Both brackets of a double elimination show on a TV.** With eight players, the losers' bracket lay below the edge, where nobody can scroll. And the trophy stays beside a very long name of the winner.
- **New game stays in sight on a phone** at a dartboard without Autodarts: before the first game, the darts of the visit covered half of the button.
- **A second tablet follows a new match.** When somebody started one on another screen while a game was running, the new game screen stayed open here.
- **A new match no longer shows the last visit of the game before** beside the darts.
- **The view *Players* is there from the start.** It came with the first named player, but only after the dashboard was loaded again.
- **The new game screen answers** a name that is in the list already, and says how many players a game takes when no more fit. While a game is being played, it says that the start ends it.
- **Killer says that a number is taken** when somebody throws one that another player has.
- A badge says which goal is the next one, so that *Bronze* no longer reads like the goal of silver, and a trend shows once a player has two weeks of it.
- Home Assistant shows a board that it found as *Autodarts Board* with its address, no longer as a bare address.

### Performance

- **The cards load a fifth less:** 190 instead of 240 KB, once for each version. A phone on a slow connection and an old TV show the first card sooner.

## [2.10.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.9.0...v2.10.0) (2026-12-23)

### Features

- **The scoreboard reads from the oche:** on a full-height scoreboard, every tile now fills itself. On a TV with two players the scores are 40% larger, and the checkout route, the legs and the average nearly twice as large as before; Cricket and the match summary grow with the screen as well. The scores stand side by side at one height, a long name takes two lines instead of pushing its score down, and a party of five or seven stands in even rows. With four players on a small tablet, the checkout route was missing; it is there now. In Killer, everybody's number stands beside the name, large enough to aim at.
- **A rematch with one tap:** after a match, *Rematch* beside the result starts the same game with the same players and settings, and the next player begins, as the button says. After a game of one player it says *Play again*.
- **Start a game from the first view of the dashboard:** between games, the live card of the automatic dashboard has the button *New game*, which opens the new game screen of the scoreboard. A card on a dashboard of your own gets it with the new option *Scoreboard view* (`scoreboard_path`).
- **Take a player out of a tournament on the scoreboard:** while one is played, the new game screen lists who may still have a match under *A player has to go home*, and a second tap takes the player out. The table marks the player, and the bracket shows where an opponent went on without a match.
- **Undo the result** beside the next match of a tournament takes a wrong last visit back, after a second tap.
- **The best of the checkout training** shows beside its rate and among your personal bests on the cards.
- **The export of the players card for Excel:** *Export format* has a CSV that opens in columns in German, French, Spanish and Dutch.
- **A restart of Home Assistant in the middle of a visit keeps its darts.** The player goes on with the same score, with corrections and darts entered by hand, also at a dartboard without Autodarts, and the bot goes on with its visit. A dart that lands while Home Assistant restarts counts as well. Until now, the darts counted for the training but not for the game.
- **A player who has to go home can leave a tournament.** The new action `homedarts.withdraw_player` takes the player out, and the others play on: the matches still to come go to the opponents without a dart, and no statistic counts them. Until now, somebody had to throw for that player, or the tournament had to stop.
- **A wrong last dart no longer decides a tournament match for good.** When the board saw it in the wrong bed, *Undo* takes the visit and the result back until the first dart of the next match. Correct the dart, and the match goes on.

- **Players with a name of several words by voice:** with a profile *Anna Lena*, "Start 501 for Alex and Anna Lena" is a game of two, not of three. The action `homedarts.start_game` takes the players as one text for this, in `spoken_players`, also in automations of your own.
- **The aim map and your grouping learn from Cricket.** Who plays nothing but Cricket had neither. Now the visit tells which number it was thrown at, and all its darts count, also those that went astray.
- **The checkout training has a personal best:** the highest score you checked out.
- **An export that Excel opens in columns** in German, French, Spanish and Dutch: `format: csv_semicolon` of `homedarts.export` has semicolons, decimal commas and local times.
- **The dart caller says "No score"** for a visit without one, in the language of Home Assistant, as a caller does, and no longer "0". A message of your own stays as it is.

### Bug fixes

- **The keypad stays below the header:** on a small tablet, such as 800 × 480 pixels, its first row covered the button *New game* and the status.
- **No lone tile beside an empty space:** the last tile of the board status card and of the players card stood alone at the right of its row, with a hole beside it. It now fills the row.
- **The heading of the match summary no longer breaks inside a word** in German, and leaves its room to the names.
- **Golf with a party fits the screen:** with eight players, the scorecard lay below the tiles and out of sight, and on a phone the total of 18 holes was cut off. The tiles now make room for the card, and all holes and the total show.
- On a phone, the start of the session no longer squeezes the title of the training card into two lines.
- **Voice control finds the tile of the last visit** on the scoreboard by what it shows, such as *Last 85*, and a screen reader says that before what a tap does.
- **After a training plan, the match has as many players as before.** A plan left the board at one player, and a player named for it pushed another one off the seats.

- **The cards show the darts that you enter by hand while the board is off.** They counted, but the darts of the visit stayed empty.
- **A session that ended while Home Assistant was off is announced to your automations.** Its end, and that of its game, came before the automations listened.
- **The expected end of a tournament on several boards** no longer counts on a board that was deleted from Home Assistant.
- French: Assist's answer to an undone visit and three texts of the cards read right with a name that starts with a vowel, such as *Annulé : 75 pour Alex*.
- German: the darts at a double are called *Darts aufs Double* everywhere, in the keypad, in the action `homedarts.enter_visit` and in the documentation.

## [2.9.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.8.3...v2.9.0) (2026-12-23)

### Features

- **Online matches say who it was:** the ready-made lines for Tools for Autodarts now carry the name of the player who is up, so every online event has a `name`, for a caller or a notification such as *Lea busts*. It needs version 3.4 of the extension or later. Lines you imported before keep working without names: delete them in the extension and import the new ones from the options of your board to get them.
- **The triggers of Tools for Autodarts 3.6 arrive:** the extension now joins a trigger with a player, a seat, a game or the winning darts, such as `gameshot+lea`, `180+player2` or `gameshot+t20_t15_d20`. HomeDarts refused all of these but a single winning dart; it now takes them, names the player and the darts, and also knows `next_player`, the start of a turn.
- **The practice caller calls the score of every visit, if you like.** While a game of X01 was played, the dart caller left the floor to the practice caller, which never said what a visit scored. Its new setting *Score of a visit* does, with the number, in your own words or, with `{{ visit_call }}`, as "No score" and "One hundred and eighty!" in the language of Home Assistant, also with the sounds of a voice pack. A short visit and the next player come in one call, so that neither cuts off the other.
- **The events of a visit say what it counts in the game.** In X01, `scored` is what comes off the score, `bust` marks a visit that busts and `won` one that wins the leg, for automations of your own.
- **The scoreboard shows when a tournament at one board will end.** The expected end stands between the next match and the table or the bracket, and in idle mode. So far only a tournament on several boards showed it.

### Bug fixes

- **A card that did not load says so:** when the browser could not load the cards, such as over Wi-Fi that dropped out for a moment, the dashboard showed a blank space, on an iPhone until the page was loaded again. A message is there now, and a tap on it loads the page again.
- **Old dates have their year:** a match, a badge or a training session of more than half a year ago shows its day with the year, such as *09/26/2025*, instead of a day and a time that read like this year's.
- **An answer reaches the dialog that asked for it:** renaming, merging or deleting a profile on the players card, a dialog closed before Home Assistant had answered closed the next one with its late answer, or showed its reason there.
- **A very long time before idle mode is a long time:** with `idle_after` set to 25 days or more, idle mode came at once after every tap instead of staying away.
- **No moment lost to a name:** an online event with a player's name of more than 50 characters or with an invisible character in it, as some emoji have, was refused. The event now comes with the name as the games would keep it.
- **A visit that busts is no high score for the blueprints.** 140 points that bust brought a highlight photo, your celebration or a flash of the pixel display when they reached the score you had set, and the dart caller called them. A visit of X01 now counts what comes off the score, so a bust counts nothing, and neither do darts before the opening double.
- **The score display stays dark after a restart at night.** Every restart of Home Assistant showed the score of the game that was still set for five minutes, even hours after the last dart. After the idle time, a restart now only brings back the clock.
- The heatmap of the training card says "1 hit" for a bed hit once, not "1 hits", in every language, also in the list that a screen reader reads.
- **The cards come back whole after you edit the dashboard:** when you left the edit mode, the darts on the scoreboard and the live card could not be corrected, the keypad stayed away and idle mode never started, until the next dart. All of it is back at once now.
- **A score half typed stays with its player:** a digit typed on the score view of the keypad stayed there when the darts went in on the keys instead, and stood in front of the next player's score. It now goes with the turn, and so does a question about the darts of a checkout.
- **The keypad asks for the darts at a double only where they can differ:** a checkout of 170 has exactly one, and 140 from 180 has none, so the keypad no longer asks there. Elsewhere it offers no more of them than the visit can have.
- **A game that starts elsewhere shows on the scoreboard:** when somebody opened the new game screen on the tablet and the game then started by voice, by an automation or on another screen, the choice stayed in front of the scores. It now makes room for the game.
- **The keyboard keeps its place in the new game screen:** after a name was added, a number reached its limit or the screen opened or closed, a keyboard or a screen reader started again at the top of the page. It now goes on beside the control it used.
- **The editor of the training plans shows the right numbers:** on an iPhone, the number typed in one plan could show in the field of another one after a plan above was removed, although the right one was saved. An answer that comes late no longer replaces what you typed meanwhile, either.
- **Names count alike on every card:** *Weiß* and *WEISS* are one player on the doubles card, the heatmap and the leaderboard too, as everywhere else.
- **New number and time formats show at once:** a change of the formats in your user profile reached the cards only with the next dart.
- **The best of a training game no longer disappears.** The live card and the scoreboard showed the best of the last ten results, so your highest finish of the 121 checkout was gone after ten more attempts, often within half an hour. They now show your personal best, as does the attribute `best` of *Practice target*. The checkout training, which never had one, no longer shows an empty *Best*.
- **Catch 40 gives one point for every finish in the second visit.** When the board missed a dart that bounced out, or you entered fewer than three darts for the first visit, the finish could score two or even three points.
- **The address form keeps what you typed.** While the board was off, or with a typo, the form came back empty and you had to enter the address again. It also takes the address from your browser now, such as `http://192.0.2.10:3180`.
- A new secret address for the online matches, asked for together with a mistake in your training plans, is no longer forgotten without a word when you correct the plans.
- An export that a full disk cuts off no longer leaves half a file behind, and exports started at the same moment keep the limit of 20 per hour together.
- An announcement or a board list with a broken port no longer ends the setup with *Unknown error*.
- The diagnostics tell the number beside the button of a dartboard with Bluetooth, which makes every bed count wrong when it doesn't match the ring, and whether a power, a light or training plans of your own are set, without their names.
- **A tournament goes on by itself after a draw.** With the best of an even number of legs, a match can end level in a round robin and in the groups. The next match then never started when the pause was over, and darts didn't count until somebody pressed *Next tournament match* or *Start now*.
- **A night in the middle of a tournament no longer spoils its expected end.** A match that was interrupted for hours counted as a very slow one, so that the forecast lay days ahead.
- **A voice assistant names the player who really won.** When the round limit of X01 decided a leg for the other player, the answer called the last visit a bust, or congratulated the player who threw it. Cut-Throat and the party games could name the wrong winner too.
- **The recorded calls of a voice pack start faster.** The callers of the blueprints read the folder of the pack with every call; with a few thousand player names in it, that takes about a fifth of the time now, which you notice most on a Raspberry Pi.
- **A new recording of a voice pack that can't take its place leaves the one before,** as it already did when the recording itself failed.
- **The grouping and the aim map know where you aimed:** where the darts in hand can't finish, the cards show a setup, such as T16 for 80 with one dart. Home Assistant still took such a dart for one at the treble 20, so your grouping there looked wider than it is. It now logs the bed that the cards show; darts from before the update stay as they are.
- **A setting no longer throws a game away for nothing:** a start score set during Cricket, a party game or a training game started that game anew, though only X01 has start scores, and so did the legs and sets during a training game. The number of players, the legs, the sets or a start score set to what it already is, such as by a scene or an automation, started a new match, too. All of these now leave the game alone.
- **A renamed player has the new name everywhere at once:** the summary of the last match and the list of the last legs kept the old one until the next match.
- **Names cut at 20 characters** no longer keep a space at their end, by which a player could not be found again.
- **Less work at each takeout:** the copy that *Undo* keeps no longer copies the whole match history, which was most of its work.

## [2.8.3](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.8.2...v2.8.3) (2026-12-22)

### Bug fixes

- **Dartboards with Bluetooth connect again reliably.** A board that failed to connect for about three and a half days was never tried again, and an error of the Bluetooth service of the system ended the connection for good; both needed a reload of the integration. A reload in the moment the board connects no longer leaves it connected to nobody, which kept it from being found again, and the last dart that a board repeats as it connects no longer counts.
- **The song of the winner ends with the next game.** Walk-on music let it play to its end, over the darts, when the next match started with its first dart, when the winning visit was undone, or when the first player of the next game had no song.
- **The detection starts for a board that was still off.** With *Start and stop detection automatically*, someone who arrived before the board was up, for example because its PC starts with the light of the room, had to start the detection by hand. It now starts once the board answers.
- **A board that a newer version stored can be deleted without an error in the log,** and a file in the folder of the backups that can't be read no longer stops a new board from setting up. A backup that a full disk cut off is no longer kept among the newest five.
- **The weekly report no longer says that an average changed by -0.0.**
- **An error of the board shows as a problem, no longer as ready:** while the board reported an error, such as after a calibration that failed, the live card, the board status card and the scoreboard said *Ready – throw!* in green. They now turn red and say *Calibration failed*, or *Board reports an error* for any other one, and the new game screen says it before the start. A status of the board that HomeDarts doesn't know yet reads *Board status unknown* in gray instead of ready. Automations find the reason of the error in the new attribute `reason` of *Detection status* ([#952](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/952)).
- **Calibration problem also turns on after a calibration that failed:** Autodarts Desktop 3 then keeps the earlier calibration and still calls itself calibrated, so the sensor stayed off. It now stays on until a calibration succeeds, also through a standby and a restart, the repair *Calibrate the Autodarts board* comes with it, and the board problem alert reports it if you chose the sensor there. An error that has nothing to do with the calibration leaves it alone ([#952](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/952)).
- A dart that you throw while the bot is at the board always counts for you. When the bot won the bull-off, or a leg before the one that it starts, it was up a second time, and your dart counted as its own and could even end the match.
- The keypad, `homedarts.throw_dart` and `homedarts.enter_visit` work when the board PC has been off since Home Assistant started. The darts vanished without a word before, and the bot played with one dart less.
- Changing a setting in the middle of a visit, such as the daily goal, the pause of the bot or the pause of a tournament, no longer ends a visit entered by hand or the visit of the bot. A new game, a new leg and the end of a training session still do.
- On Board Manager 2.1, a dart that lands while the integration moves to the board's second connection no longer disappears from the cards until the next read.
- The training calendar reads a year of sessions and matches much faster, so that a Raspberry Pi with many of them no longer stops for a moment when the calendar opens. The highlight gallery opens faster too, and it no longer fails when a photo is deleted at the same moment.
- The words of the cards are clearer: a bust in the rules in German, French and Dutch, rounds that the French rules called legs, a draw that the French caller called worthless, two columns of the Dutch tournament table with the same letter, and one word for one thing in Dutch and Spanish.
- **The weekly report arrives when Home Assistant was off as the week ended.** It was announced while Home Assistant was still starting, before the automations listen, so the notification of the blueprint never came. It now follows once Home Assistant has started. A new time zone of Home Assistant no longer splits a week into two reports, either.
- **With the bull mode 50/50, a visit counts the outer bull as 50 everywhere.** The game took 50 off, while the score of the visit and of the dart, their events, the callers of the blueprints, the training and the answer of Assist after *Undo* said 25.
- **Taking over a board of the integration Autodarts loses nothing on a full disk.** When the training could not be saved for HomeDarts, the takeover still deleted the old board with the only copy. It now leaves the old board as it is, says so, and tries again. Highlights, exports and voice packs also move when HomeDarts has saved some of its own already.
- **A streak goes on when you merge the backup of another board.** A player who trained the days before on the other board keeps them, instead of the streak of one of the two boards.
- **Half a blueprint no longer counts as changed by you.** A full disk or a stop of Home Assistant during an update could cut a blueprint off, which then stayed broken. A problem with the blueprints no longer keeps the boards from starting, either.

### Performance

- **Home Assistant no longer pauses while it looks for a checkout.** A score that came up for the first time kept Home Assistant from everything else for up to 16 milliseconds on a fast PC, and several times as long on a small host such as a Raspberry Pi. It now takes less than one. The suggestions are the same.

## [2.8.2](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.8.1...v2.8.2) (2026-12-21)

### Bug fixes

- **Who is at the board, also on an older Chromecast:** cast to the TV of an older Chromecast, a Cricket game showed every player's column alike, as did the rounds of Golf and Baseball, since the browser of such a Chromecast draws no light tint. There the name of the player at the board now takes the accent color, with a bar below it, and so does the round being played; the live card marks its row the same way ([#931](https://github.com/Dennis-Otto/homedarts-for-autodarts/discussions/931)).

## [2.8.1](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.8.0...v2.8.1) (2026-12-20)

### Bug fixes

- On the TV of an older Chromecast, the full-height scoreboard shows the players and their scores again, below the title and the darts of the visit. Its browser didn't know the unit of its height, so the scores had no room.

## [2.8.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.7.0...v2.8.0) (2026-12-20)

### Features

- **Tournament matches as the best of a number of legs, with draws:** *Best of* on the new game screen, *Tournament best of legs* or `best_of` makes every match of a tournament the best of 2 to 21 legs, as many club leagues play it. A match ends once one player is out of reach. In the round robin and in the groups of *Groups and knockout*, a best of an even number of legs ends in a draw when it is level after all its legs, such as 2–2 in a best of 4; a knockout match plays a deciding leg instead, so it always has a winner ([#854](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/854)).
- **Points of your own for the tables:** a win, a draw and a loss are worth 2, 1 and 0 points unless you set others, from 0 to 10 each, such as 3, 1 and 0 as in football, on the new game screen, with *Tournament points for a win*, *for a draw* and *for a loss*, or with `win_points`, `draw_points` and `loss_points`.
- **A draw everywhere it shows:** the table has a column for draws, the scoreboard ends a drawn match with "The match is a draw, 2 : 2!" and its summary, the caller and the voice say it, the history lists it as a draw, and the ratings move as for half a win. Automations get `match_drawn`, the reason `drawn` in `game_ended` and `draw: true` in `tournament_match_finished`, and the practice caller blueprint has a message of its own for it.

### Bug fixes

- **The scoreboard fills the TV of an older Chromecast:** cast to an older Chromecast, such as one of the second generation, the scores stayed as small as the text around them, in a line in the middle of the screen, and the darts of the visit could show as light grey tiles. The browser of such a Chromecast comes with its firmware and lacks what the cards fit themselves to the screen with. The cards now do the same there with a few lines of their own, so the scores fill the TV as on a newer screen, in plain colours, and so do all cards on an old tablet whose browser no longer updates ([#896](https://github.com/Dennis-Otto/homedarts-for-autodarts/discussions/896)).
- **No keypad on the TV:** the TV of Home Assistant Cast leaves out the keypad of a dartboard without Autodarts, which nobody taps there, so the scores take the whole screen ([#914](https://github.com/Dennis-Otto/homedarts-for-autodarts/discussions/914)).

## [2.7.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.6.2...v2.7.0) (2026-12-15)

### Features

- **More dartboards over Bluetooth:** besides the Granboard, HomeDarts now receives the darts of a Unicorn Smartboard, a DARTSLIVE Home, the boards of the Smartness app, such as the Turbo Charger 4.0 of Carromco and the Smart Tec of Sunflex, and the boards of the SDBplay app, such as the Canaveral ED 900 of Decathlon, over Home Assistant's Bluetooth and ESPHome proxies, for every game, the training and the statistics. Home Assistant finds such a board on its own, or you choose it under **Dartboard over Bluetooth (experimental)** in the setup. A Unicorn Smartboard asks for the number beside its button, which you change under **Configure** when you turn its ring. A new board has the diagnostic entity *Bluetooth connection*; a Granboard that is set up already keeps its *Granboard connection*. Each make is experimental until a real board of it has passed every bed: [check every bed](https://dennis-otto.github.io/homedarts-for-autodarts/bluetooth.html#check-every-bed) of yours and report what counts wrong ([#896](https://github.com/Dennis-Otto/homedarts-for-autodarts/discussions/896)).
- **Show or hide the keypad with a tap:** on a dartboard without Autodarts, **Keypad** at the top of the scoreboard and the live card hides the keypad and shows it again, and each screen keeps its own choice, so a phone can show only the scores while the tablet at the board keeps the keys.
- **Dartboards over Bluetooth leave out the keypad:** they enter their own darts, so the scoreboard shows only the scores; **Keypad** at the top shows the keypad for a dart that missed the board, and the card's `keypad: true` shows it from the start ([#909](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/909)).

### Changes

- **The Unicorn Smartboard is no longer experimental:** a real board passed every bed and its button. The other makes over Bluetooth stay experimental until a real board of theirs has passed.

### Bug fixes

- **A dartboard over Bluetooth counts each hit once,** also when it sends the hit twice: a hit in the bed of the last one within 0.3 seconds counts once, and so does a press of the button. In a tester's log, a Unicorn Smartboard sent every hit of one connection twice, and a dart set off both singles of its number, which entered two darts and could pass a visit to the player after next ([#909](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/909)).

## [2.6.2](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.6.1...v2.6.2) (2026-12-14)

### Bug fixes

- **The scoreboard on an older Chromecast:** cast with Home Assistant Cast to an older Chromecast, the scoreboard showed only its top bar with the status, and the rest of the screen stayed dark. The browser of such a Chromecast comes with its firmware and stays old, and the cards called something it doesn't know. They now show there too, in plain colours, as in every older browser, and so do the other cards ([#896](https://github.com/Dennis-Otto/homedarts-for-autodarts/discussions/896)).

## [2.6.1](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.6.0...v2.6.1) (2026-12-14)

### Bug fixes

- **Cloud link of newer boards:** the *Cloud link* sensor of a board on Board Manager 2.2 or later stayed unavailable, although the board was connected to Autodarts, because these versions report the connection under another name. It now shows whether the board is connected again ([#883](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/883)).

## [2.6.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.5.1...v2.6.0) (2026-12-12)

### Features

- **The power and the light of a board on the dashboard:** the options of a board, **Configure** under *Settings → Devices & services → HomeDarts for Autodarts*, have two new fields, **Power** for the socket that powers your whole setup and **Light** for the light of the board. The Board view of the HomeDarts dashboard then shows each as a tile with its toggle, above the board status card, so you can switch your setup on without leaving the dashboard and without *Take control*. Both are optional, a dartboard without Autodarts gets a Board view with these tiles too, and a board without them keeps its views as they are. HomeDarts never switches them by itself, and saving only these two doesn't restart the board ([#859](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/859)).

## [2.5.1](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.5.0...v2.5.1) (2026-12-06)

### Changes

- **License:** from this release on, HomeDarts for Autodarts is licensed under the GNU Affero General Public License v3.0 or later (AGPL-3.0-or-later) instead of MIT. Releases up to 2.5.0 stay under the MIT license that they came with, and the code contributed under it keeps its notice in `custom_components/homedarts/LICENSE-MIT`.

### Bug fixes

- **Repairs that ask first:** the repairs *A backup of … is available*, *Blueprint not updated* and the one of a board that blocks the takeover told you to ignore them to keep things as they are, but Home Assistant offers no Ignore for a repair that opens its own dialog, so the only way to put them away was to restore, replace or take over. Each now asks first: **Restore the backup** or **Keep the new start**, **Replace my file** or **Keep my file**, **Take the board over** or **Leave both**. The second option changes nothing and moves the notice to the ignored repairs, from which you can still change your mind. It works for the notices you already have, too ([#825](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/825)).

### Documentation

- **Autodarts Desktop on Windows:** a player reports that Autodarts Desktop 2.1.1 on Windows 11 with three cameras works with games, bots and statistics, so the supported devices list it as working ([#825](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/825)). The troubleshooting page now lists the three repairs above with both of their options.

## [2.5.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.4.1...v2.5.0) (2026-11-23)

### Features

- **The Board view no longer looks like settings, and its last chip says whose link it is:** the tab of the Board view of the HomeDarts dashboard shows a heart with a pulse line, the state of the board, instead of the cog that Home Assistant uses for its Settings. The board status card calls its last chip *Board cloud*, since it is the board's own link to Autodarts, which HomeDarts doesn't use. Each of its three chips tells in a tooltip, and to a screen reader, what it measures. The entities, their IDs and their names stay as they are, so automations and dashboards keep working.

### Bug fixes

- **The connection chips show and say their state, not only by the colour of their dot:** on the board status card and the live card, a chip keeps its filled green dot while its link is up, shows a grey ring while it is down, and a grey dash while it is unavailable or unknown, so the states read for colour-blind players and in grey too. A screen reader now says each chip's label and its state, such as *Realtime: Disconnected* or *Cameras: Running*, in the words that Home Assistant shows for the entity, in all five languages of the cards. The tooltips stay as they are.

## [2.4.1](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.4.0...v2.4.1) (2026-11-15)

### Bug fixes

- **A profile links a person only by a complete entity ID:** an ID such as `person.alex` followed by a line break no longer counts as a person of a profile, as Home Assistant itself refuses it since 2026.11.

## [2.4.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.3.1...v2.4.0) (2026-11-13)

### Features

- The summary of a finished match opens again: tap a match under *Recent matches* of the players card to see its checkout rate, 180s, best leg and the other numbers of the scoreboard's summary, long after the next game started. The match history now keeps the last 50 matches instead of 20; the card lists the latest ten and the others behind *All 50 matches*. Matches stored before this version have no summary and stay plain rows.
- The training card has an editor of your own training plans: as an administrator, tap *Training plans* in its header to give each plan a name, the weekdays on which it is the plan of the day, and its steps, each a training game with a number of darts or visits or played to its end. *Save* keeps them for the board at once, and the options of the board show the same list in YAML as before.
- When own plans are not valid, the options of the board and the editor now say which plan and which step is at fault and why, such as an unknown training game, more than one limit or a name that another plan has, instead of one message for the whole list.
- A new blueprint, *HomeDarts: training reminder*, reminds you at a time you choose, by default at 7 pm, while today's daily goal is still open or while your training streak would end tonight because no dart was thrown today. You choose the weekdays and the streak from which it reminds you; its ready-made sentence, such as "10 darts left to your daily goal of 10. Throw a dart today to keep your streak of 2 days.", is in the language of Home Assistant, and the *Darts today* and *Training streak* sensors hold it in their new `reminder` attribute.
- The highlight gallery no longer grows until the disk is full: after it saves a photo, it keeps the newest 1000 photos, each with its clip, and deletes older ones. *Highlights kept* of the highlight photo blueprint, or `keep` of `homedarts.save_highlight`, changes the number, and `0` keeps every photo. Only photos and clips that HomeDarts named go, never a file you copied there, and a folder of your own is never pruned. `homedarts.save_highlight` also saves at most 120 photos in an hour, so that an automation that loops cannot fill the disk.

### Bug fixes

- After the switch from the integration under its old name, the repair *Some automations, scripts or dashboards still use the old name* stays when you restart Home Assistant, as the switch asks you to. At each start it looks again: what you changed leaves the list, and once nothing is left, the repair goes by itself. If you restarted after a takeover with an earlier version, the list comes back with this update.
- The takeover of the boards of the integration Autodarts finishes even when something stops it: a media file that can't move stays where it is, with a warning, and the dashboards, the repairs and the removal of the old integration go on. A finish that fails or that a restart interrupts goes on at the next start of Home Assistant, and the board sets up meanwhile.
- A dartboard without Autodarts, entered by hand or fed by a Granboard, has options now: **Configure** of the board keeps your own training plans there too, and one with `weekdays` becomes the plan of the day on the scoreboard. The switches of the bridge for online matches show only for an Autodarts board, which delivers its moments.
- A dartboard without Autodarts that you delete and add again is offered its backup now. Such a board gets a new board ID with every setup, so the repair never found the backup written when it was deleted. Now a dartboard without Autodarts with no backup of its own shows *A backup of … is available for …* with the newest backup of a deleted one, named after the board it belonged to, and once you restore it, the backups of the deleted board become those of the new one, so no other board is offered them again.
- Adding a board through **Search for boards on this network** or **Enter board address** works while Home Assistant already shows the board as discovered: you get the board instead of "Setup of this board is already in progress.", and the waiting discovered card goes away by itself.
- The new game screen of the scoreboard waits for the start: if HomeDarts refuses it, the screen stays open with every player and shows why, and detection stays as it was. A new tournament that HomeDarts refuses, such as one whose players don't fit into the groups, no longer stops the tournament being played. A typed name goes in as HomeDarts keeps it, without curly brackets, percent or number signs (*Tom #2* plays as *Tom 2*), and only once in any upper and lower case (*WEISS* is *Weiß*).
- Escape or a double click on the stream overlay always leaves it for a page of Home Assistant. When you opened the overlay from a bookmark, a link or a typed address in a tab that showed another site before, it now goes to the dashboard's first view instead of back to that site; it still goes back to the page before it when you came there from Home Assistant.
- The bot wins Wild Mouse with three in a bed at every level. A bot below level 40 now throws at three in a bed as one of level 40 does: with a beginner's scatter, three darts almost never landed in one bed, and a low bot needed hundreds of visits for a leg it otherwise finishes in about 80, so it could practically only lose.
- A highlight photo or clip that `homedarts.save_highlight` or the highlight photo blueprint saves into a folder of `www` now gets a random part at the end of its name, as an export there does, and its `/local/` address as `photo_url` and `clip_url`. Home Assistant serves `www` without a login, and before, the name followed from the moment, the player and the score, so anyone who reached Home Assistant could guess it. The description of the folder and the documentation now say that files in `www` are public. Photos in the gallery keep their names.
- A training session no longer reports a visit of more than three darts, such as the 360 of six triple 20s that a missed takeout merges into one visit, as its highest visit. Like the 100+, 140+ and 180 visits, the personal best and the weekly report, the sensor *Training highest visit*, the event `session_ended`, the history of the sessions and the calendar entry now keep the highest real visit; the merged darts still count for the darts, points and average.
- The new game screen of the scoreboard card and the games view of the dashboard keep every player name and start score on its own seat when you give its entity an ID of your own. Before, a renamed field could take another player's place, and a name could come apart from its start score.
- Two scoreboard cards of one board in the same view, such as a large one and a smaller one beside it, both with the caller on, now call every score, checkout, result and fanfare once: before, each card called it, so every call came twice in a row. A call that only one of the cards makes, because the other has that kind of call switched off, is still called.
- A board of the integration under its old name, Autodarts, that you pick in the search or by its address is now taken over, as when Home Assistant discovers it: before, HomeDarts set it up anew beside the old one, which then could no longer be taken over, and the switch to HomeDarts never finished. If that happened to you, a repair names the new board: confirm it, and HomeDarts deletes the new board, with a backup of what it recorded, and takes the old one over with its entities, statistics and training.
- The switch from Autodarts to HomeDarts finishes even when an entry of the old integration is left that HomeDarts can't take over, such as that of a board that an early version set up and that hasn't answered since. Before, the media stayed in the old folders, the cards kept their old names and the old integration stayed installed for good, without a word about why. The entry stays as it is, and a warning in the log names it. A switch that an earlier version left unfinished this way finishes at the next start of Home Assistant, and so does one where you delete the board of the old integration instead of taking it over.
- *Search for boards* lists only boards at an address in your network. Before, it also offered a board that the Autodarts discovery service listed at an address of Home Assistant itself, of no device, of a group of devices or at a link-local address, which an announcement in the network was never allowed to name.
- A dartboard without Autodarts gets its Autodarts board also when you once ignored the discovery of that board. Before, *Reconfigure* stopped with "already configured" for an address you entered, and *Search for boards* didn't list the board at all.
- The new game screen takes two names for one player exactly when HomeDarts does: `WEIẞ` and `Weiß` are one player, as `WEISS` and `Weiß` already were, and a name of emoji is cut to twenty characters without breaking its last emoji. Before, such a pair got into one lineup without a warning, and the rename dialog didn't say that the two players would be merged.
- Merging two players who both played a finished tournament leaves the tournament as it was played. Before, both entrants took the new name, so its table, bracket and podium showed one name twice.
- The cards stay readable in a browser older than they are made for: their status and text colours fall back to the plain colours of the theme, and the *Most hit* list of the training card keeps its columns. The documentation now names the browsers the cards need (Safari 16.4, Chrome, Edge and the Android System WebView 111, Firefox 121 or newer) and what an older wall tablet shows.
- Texts you see call the integration by its name, HomeDarts for Autodarts: the repair notice of a board answer the integration does not understand, in every language, and the highlight photo blueprint, whose gallery the media browser shows under HomeDarts.
- The length of a set is called by what it means: *Legs to win a set* on the new game screen, in the actions and in the number *Practice legs to win a set*, where it said *Legs per set*, and the header of the scoreboard reads *3 legs to win a set* instead of *3 legs per set*. A match with two legs to win a set can end 2 : 1, which the old name hid. The entity ID stays `number.<board>_practice_legs_per_set`, so your automations and dashboards keep working.
- HomeDarts reads at most 1 MB of an answer of a board and 8 MB of a camera picture, counted after a compressed answer is unpacked. A longer answer counts as one in an unknown format, as a web page at the address of a board does.

## [2.3.1](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.3.0...v2.3.1) (2026-11-09)

### Bug fixes

- The end-to-end tests, the visual check, *Same images*, the translation bot and the comment of the visual check stop when Harden-Runner can't block, as in GitHub's outage of 8 November 2026, instead of running without their block; such a job says so and passes when it runs again.

## [2.3.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.2.4...v2.3.0) (2026-11-08)

### Features

- A board with Board Manager 2 shows whether it is calibrated: *Calibration problem* turns on when the board reports that it isn't calibrated or that the calibration of a camera failed, and the repair **Calibrate the Autodarts board** opens with it, before any dart counts wrong. On Board Manager 2.1, *Calibration error* shows in pixels how exact the least exact camera is, with each camera in its attributes, so that its history shows a calibration that drifts over the weeks. The board view of the automatic dashboard shows both, and the board problem alert can alert you of a lost calibration.

## [2.2.4](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.2.3...v2.2.4) (2026-11-08)

### Bug fixes

- A board on Board Manager 2.1 that sees a hand all the time again, after the hand was gone for more than a minute, gets a restart of its detection of its own, also when the hand comes back before the next read of the board.

## [2.2.3](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.2.2...v2.2.3) (2026-11-02)

### Bug fixes

- The pictures of the documentation stay as they are until the screen they show changes. The options of the online bridge no longer show a step that saved them or a button in the colour of a hover, and the blueprints page in German no longer has an English search field.

## [2.2.2](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.2.1...v2.2.2) (2026-11-02)

### Bug fixes

- **Board Manager 2.1:** a bouncer no longer counts as a dart in the centre of the bull. Board Manager 2.1 sends a dart it couldn't place at the position (0, 0), which went into the heatmap, the grouping and the aim map, and into the position of *Last dart*. Such a dart now has no position.

## [2.2.1](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.2.0...v2.2.1) (2026-11-01)

### Fixed

- **Checks that failed at random on a host they may reach:** every job of the end-to-end tests, the visual check, the screenshot bot and the translation bot now first waits until Harden-Runner lets its hosts through, for two minutes at most. A pull request no longer waits for a check that fails on an address that Harden-Runner never saw.

### Performance

- **Pages without a darts card open faster:** every page of Home Assistant and every start of the companion app used to load and parse all the cards, more than half a megabyte of JavaScript, also without a darts card anywhere. A page now loads a small module of less than 20 KB, and the cards follow with the first darts card on a page. Cards, their editors, the card picker, the automatic dashboard and Home Assistant Cast work as before. If you keep your dashboard resources in YAML, the line for `homedarts-card.js` can go.

## [2.2.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.1.1...v2.2.0) (2026-11-01)

### Features

- **A rating for every player:** an Elo rating, starting at 1000, says who beats whom. Every match of X01 or a Cricket game between named players from the same start score moves it, partners split the change of their team, and undoing the deciding visit takes it back. The players card shows it, the leaderboard card ranks it, and `match_won` carries `rating_changes`.
- **Fair start scores:** *Fair start* on the new game screen and `fair_start: true` in `homedarts.start_game` work the start scores of an X01 game out from the players' averages of the last 30 legs, so nobody has to guess a handicap. The strongest player keeps the game's score, teams and the bot count too, and − and + still change the scores.
- **A bot at your level:** the bot's row on the new game screen offers *At my level*, which sets the bot to the players' average.
- **Training plans:** a plan plays several training games in a row, and the scoreboard and the live card show *Step 2 of 4: Bob's 27* with *Skip* and *Stop*. Four plans come with the integration: *Warm-up 15 minutes*, *Doubles day*, *Checkout day* and *JDC week*. Your own come from the options of the board or with the new action `homedarts.start_plan`.
- **Plan of the day:** with no game on the board, the scoreboard offers today's plan with one tap, a different one by weekday.
- **Finished plans count:** the events `plan_step_finished` and `plan_finished` tell the results, and the weekly report, the training calendar and the new achievement *Training plans* count them. A plan goes on after a restart of Home Assistant in the middle of a step.

### Fixed

- **Start scores of a team match:** the new game screen sent a start score for every partner, which the action refused. It now sends one per team, and partners show and change one score.
- **Two icons that never showed:** the section *Games* of the walk-on music blueprint and the action *Link player to person* named icons that Material Design Icons doesn't have. They show a scoreboard and a person with a check mark now.
- **The generated dashboard on Board Manager 2.1:** the board view no longer lists *Automatic recalibration*, a row that could only say unavailable, because Board Manager 2.1 no longer has this option. On Board Manager 2.0 the row stays, also while the board is away.
- **The training calendar when the clocks go back:** a training session or match that ends around the end of daylight saving time no longer makes the calendar fail with *Failed to validate CalendarEvent*: the calendar shows it with its real length. In the hour that repeats, a session or match from the first pass of that hour no longer keeps Home Assistant busy; the attributes of the calendar stay empty until the first update after the clock reaches its end again.
- **A board that sees a hand all the time on Board Manager 2.1:** when a board keeps reporting a hand that doesn't move for a minute, it detects no darts, and a calibration doesn't help. This happened on a real board when its light ring was switched on with the detection running. A repair notice now says so and restarts the detection when you confirm it, and the events `stuck_hand` and `stuck_hand_cleared` let an automation react. While *Free a stuck takeout* is on, the integration restarts the detection by itself, once, if no game it runs itself is running and no dart is on the board; a match on play.autodarts.io doesn't hold it back. If a routine switches the board's light, switch it before the detection starts, or restart the detection after it.

### Improved

- **Pictures of a pull request sooner:** the visual check and the screenshot bot render the images of the documentation in four groups side by side instead of three. A contributor who changes a card waits at most about nine minutes for its pictures, where the longest group took up to eleven, and the runners take about as long as before. The players and their matches no longer have to follow the other games, and matches that only lead up to a picture play as fast as Home Assistant takes them.
- **On Board Manager 2.1, *Hand detected* shows at once:** it and the other motion sensors change the moment the board sees it, also for a takeout too short for the read every 2 seconds. The integration follows the second socket of the board, which sends the darts as well, and reads the board less often meanwhile. If that socket is missing or stops sending, it reads every 2 seconds as before. `scripts/capture_board.py` records this socket too. Thanks to @mharmuth, who recorded this socket (#521).

## [2.1.1](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.1.0...v2.1.1) (2026-11-01)

### Fixed

- **Board Manager 2.1:** darts, visits and takeouts come through again, and every entity, button and switch is right again. Board Manager 2.1 sends the state of the board in a new shape, in which the integration found no darts. The settings show their real state and can be changed, *Camera standby* is back, a new board can be set up, a board with another ID counts as the wrong board again, and the hand, image and takeout sensors work. The version, the detection version, the update, the cloud link and the cameras follow the board, also right after its update. *Automatic recalibration* and the buttons for the camera streams are unavailable there, because Board Manager 2.1 no longer has them. Thanks to @mharmuth, who reported this and fixed the darts.
- **Taking over several boards at once:** the setup of a board can no longer fail when two boards finish at the same moment and both move the media or delete the folder of the integration under its former name.
- **The website and the cards use the same words in Dutch, French and Spanish:** the start page, the quick start, the installation and the frequently asked questions name the buttons and menus as Home Assistant and HACS show them, such as **Configuración** in Spanish and **Découvertes** in French, and use the terms of the integration, such as "carte de chaleur" and "mapa de calor". The quick start also describes the full-screen button of the scoreboard. The last dialog of the setup and the heading of the heatmap on the cards say the same now.
- **A heatmap for color-blind players:** the rainbow of the heatmap, with the same lightness from blue to red, hid the difference between often and rarely hit beds for color-blind players. The training card and the doubles card now use a scale from a dark blue violet to a light yellow that gets lighter with the hits, so it also reads in gray, and the doubles card has a legend. The new option `heatmap_palette: thermal` brings back the former colors.
- **No known vulnerability left in the tools of the tests:** the security scan of the project reported minimatch 10.2.6, which ESLint installs on development machines only; HomeDarts doesn't ship it. It's minimatch 11.0.3 now, and your Home Assistant was not affected.
- **A recording of a board on Board Manager 2.1 no longer holds its ID:** `scripts/capture_board.py` knew the board ID only as `board_id`, so the `boardId` of Board Manager 2.1 stayed in `config.json` and `system.json`. It now recognises a key in every spelling and also replaces the serial numbers of the cameras, the name of the link server and every UUID, e-mail address and MAC address. If you recorded a board on 2.1 before, look through the files again before you share them. Thanks to @mharmuth for the report (#521, #526).

## [2.1.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.0.1...v2.1.0) (2026-10-25)

### Fixed

- **No warning of Home Assistant 2026.10 when a tournament names its boards by their devices:** the tournament on several boards reads the config entry of a board's device the way Home Assistant 2026.10 keeps it, so Home Assistant no longer warns in its log that this stops working in Home Assistant 2027.10. The tests now fail on every such warning of Home Assistant about HomeDarts, also every night against its beta, so the next one is fixed before it reaches your log.
- **The cards keep finding their board's config entry after Home Assistant 2027.10:** the cards read the config entry of a board's device from the field Home Assistant 2026.10 keeps it in, so their actions still reach the right board once Home Assistant drops the two older fields.
- **Every dart position comes back after a restart:** a dart that the board measured at the far edge of the area it reports kept its place in the grouping and the aim map only until Home Assistant restarted, because the stored position, rounded to a tenth of a millimetre, lay just past that edge. Now every stored dart comes back, and new tests play each party game, the bull-off, the dart positions and the double rates on after a restart and check that nothing changes.

### New

- **Deleting a board no longer loses its statistics:** before Home Assistant deletes a board, HomeDarts writes a backup of everything the board stored, with the training, the games, the player profiles with their progress and badges, the personal bests, the weekly report and the calendar, to `homedarts/backups` in the media folder, the newest five per board. Add the board again, and a repair offers to bring it all back. The new actions `homedarts.backup` and `homedarts.restore`, for administrators and automations, write a backup on request and restore one ([Backups](https://dennis-otto.github.io/homedarts-for-autodarts/statistics.html#backups)).
- **One player on two boards:** `homedarts.restore` with `mode: merge` adds the players of a backup of another board to a board, so a player who throws on both gets one profile with the darts, legs, matches, checkouts, doubles, trends and badges of both boards, and the better personal bests. Each other board merges once, so no dart counts twice, and every restore first backs up what the board holds.
- **Your automations know when a game starts and ends:** the board's *Events* entity has two new events, `game_started` and `game_ended`, once per game, however it was set up: from the lobby of the scoreboard, by voice, with `homedarts.start_game`, the *Game* select, *New match*, the next match of a tournament or the first dart after a finished match. `game_started` tells the game, its mode (alone, a match, a party or training game, or a tournament), the players with their names and start scores, the format and the bot; `game_ended` tells whether the game was won, stopped, replaced by another one or ended with the idle time of the training session, with the winner. A restart of Home Assistant announces no game twice, so the light of a game, a board in use or a muted TV follow the games reliably ([Games that start and end](https://dennis-otto.github.io/homedarts-for-autodarts/entities.html#games-that-start-and-end)).
- **Walk-on music, like on stage:** the new blueprint *HomeDarts: walk-on music* plays the walk-on song of every player when a game starts, one after the other until the first dart, and the song of the winner after the match. The songs are files in the media folder named after the players, such as `alex.mp3`, with `bot.mp3` for the bot and `default.mp3` for everybody else; a player without a song walks on in silence ([Walk-on music](https://dennis-otto.github.io/homedarts-for-autodarts/automations.html#walk-on-music)).
- **The light show sets the scene when a game starts:** the light show blueprint has a new moment, *Game starts*, for the light you play in.
- **Rename a player, or make two names of one player one profile, without losing anything:** a typo in a name, a guest typed in twice as *Sam* and *Sammy*, or a kid who wants a new name no longer costs the statistics. The new action `homedarts.rename_player` gives a profile a new name, also a new spelling such as *Sam* for *sam*, and the statistics, personal bests, badges, the match history, head-to-head records, the training calendar, the board's records, the weekly report, the link to a person and the player names of the practice game and the tournaments keep it. A name that another profile has already merges the two, as if one player had thrown every dart: the counts add up, the better bests stay, each badge keeps the date it was first reached, and tiers that both names reach together unlock quietly. The event `player_renamed` tells automations the old and the new name. For administrators, the players card has a ⋮ menu on every profile with *Rename*, *Merge into …* and *Delete*, each behind a dialog that says what it does, and it works with the keyboard and a screen reader ([rename or merge players](docs/entities.md#rename-or-merge-players-homedartsrename_player), #467).
- **Full screen at the board, and a screen that stays on:** the scoreboard has a full-screen button at the top right of its top bar. A tap puts the scoreboard alone on the screen of a tablet, without the bars of the browser and without Home Assistant's header and sidebar, and the scores fill the whole screen; the button, Escape or a double tap on the scoreboard leaves full screen. Meanwhile the screen stays on, also after the tablet showed another app, wherever the browser lets a page keep it on: over HTTPS, such as with Home Assistant Cloud, and in the Companion app. Where it can't, the scoreboard says so once and links to what helps instead. The options `fullscreen_button` and `keep_awake`, in the card editor and in the section *Scoreboard view* of the automatic dashboard, switch either off; the TV of Home Assistant Cast and the stream overlay have no button ([full screen](https://dennis-otto.github.io/homedarts-for-autodarts/scoreboard.html#full-screen), #475).

### Improved

- **The pictures of the documentation are rendered once per change:** a pull request that only catches up with `main`, and the screenshot bot after its merge, take the pictures that the visual check already rendered from the same files, in under a minute instead of about ten, and keep the runners free for the tests. Only pictures of this repository's own runs count, never those of a pull request from a fork, and the weekly run of the screenshot bot still renders every picture anew ([images rendered once](https://dennis-otto.github.io/homedarts-for-autodarts/development.html#images-rendered-once)).
- **The pictures of the documentation follow a change of the cards sooner:** the screenshot bot and the visual check of a pull request render them in about 11 minutes instead of 15. The two big tournaments of 32 players stop once their pictures are taken, and the tests play them to their champion with many random results instead.

## [2.0.1](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v2.0.0...v2.0.1) (2026-10-23)

### Fixed

- **Ask Assist about your darts sounds more natural in German, Spanish, French and Dutch:** the answers use the same words as the rest of the integration, such as "¡Objetivo diario alcanzado!" and "Dagdoel bereikt!", and read as people say them, such as "Alex führt die Bestenliste mit einem 3-Dart-Average von 167 an." or "Vandaag: 3-dart-gemiddelde van 120,2 over 18 darts.". Assist also understands more ways to ask, such as "Was ist mein höchstes Finish?", "Wer steht an der Spitze der Bestenliste?", "¿Cuál es mi mejor checkout?", "¿Cuántos días seguidos llevo entrenando?", "Combien de jours de suite ?" and "Hoeveel dagen achter elkaar?". The update brings the new sentences and answers to every automation made from the blueprint; an automation in which you changed the sentences keeps yours, so add the new ones there yourself.
- **The security scans pass again for the test tools of Home Assistant:** Home Assistant 2026.10 pins Pillow 12.3.0 and uv 0.12.23 for the tests of every integration, and no update of the tests can fix their advisories until Home Assistant moves on, so the OSV-Scanner and Findings checks failed on every change. `osv-scanner.toml` now accepts every advisory of exactly these two versions, with the reason and until 2026-11-22. Nothing that you install changes: the integration ships neither of them.
- **The training report and Assist speak a regional language of Home Assistant:** the ready-made `summary` of the training report now comes in the language of Home Assistant, such as "30 Darts, 3-Dart-Average 57,3, höchste Aufnahme 140, 1 × 180." in German, from the new `summary` attribute of the *Training darts* sensor; an automation made from the blueprint gets it with the update. Assist answers in German, Spanish, French or Dutch also when Home Assistant speaks a regional variant such as `de-CH` or `es-419`, with the name of the game in that language too, instead of in English.

## [2.0.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v1.18.0...v2.0.0) (2026-10-21)

### Breaking changes

- **Autodarts is now HomeDarts for Autodarts:** Autodarts asked the project to stop using its name and logo, so the integration has a name and an icon of its own and the domain `homedarts`. Its actions are now called `homedarts.…`, such as `homedarts.start_game`, its cards `custom:homedarts-…`, its dashboard strategy `custom:homedarts`, and the flat board style of the live and heatmap cards is `flat`; highlights, exports and voice packs live in the media folder `homedarts`. After the update, add **HomeDarts for Autodarts** and choose to take over your boards: they keep their entities, history, statistics and dashboards. Automations and scripts that call the old actions need the new names ([From Autodarts to HomeDarts](https://dennis-otto.github.io/homedarts-for-autodarts/new-name.html)).
- **No cloud link:** Autodarts issues no client IDs to third parties, so the prepared link to the Autodarts cloud is gone, and HomeDarts works locally with the Board Manager. Online matches still reach Home Assistant through Tools for Autodarts.

### Improved

- **An icon of its own:** Home Assistant, HACS and the website show the integration's own icon, a house with a dartboard and a dart in its bull, in place of the Autodarts logo, which Autodarts asked the project to remove.

## [1.18.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v1.17.0...v1.18.0) (2026-10-19)

### Fixed

- **Voice control finds the darts of the visit by what they show:** a dart you can tap to correct now starts its spoken name with the words on its tile, such as "Dart 2 S20 20 points – Correct dart 2" on the Autodarts card and "S20 20 – Correct dart 2" on the scoreboard, so "click S20 20" in Voice Control or Voice Access taps it, and a screen reader no longer runs the bed and the points together.

### New

- **The *Start tournament* button chooses the groups and who goes on:** two settings join the other tournament settings, *Tournament groups* (2 to 8, or 0, the default, for groups of about four players) and *Tournament qualifiers per group* (1 to 4, two by default). *Start tournament* plays groups and knockout with them, and so does `start_tournament` when you leave out `groups` and `advance`; `groups: 0` asks for groups of about four players. The new game screen of the scoreboard starts from them, and the groups you choose there or in the action stay in them for the next tournament ([tournaments](docs/entities.md#tournaments), #389).

## [1.17.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v1.16.0...v1.17.0) (2026-10-19)

### New

- **Tournaments of up to 32 players, in a double elimination or groups with a knockout:** a knockout now takes up to 32 players, with a round of 16 and a round of 32, and two formats join the round robin and the knockout. In a **double elimination**, nobody is out before losing two matches: a loser of the winners' bracket gets a second chance in the losers' bracket, the winners of both meet in the grand final, and a deciding final follows if the winner of the losers' bracket wins it. With **groups and knockout**, six to 32 players play a round robin in two to eight groups, of about four players unless you choose the number, and the best of every group, two unless you choose one to four, go on into a knockout, where the group winners are the top seeds and nobody meets a player of their own group in its first round. Choose them on the new game screen, with steppers for the groups and how many of each go on, or with `start_tournament` (`format: double_knockout` or `groups_knockout`, `groups`, `advance`). Between the matches, the scoreboard shows the tables of the groups side by side with the places that go on marked, and the losers' bracket below the winners' bracket; brackets of 16 and 32 places get smaller boxes. *Tournament players* shows as many names as its 255 characters hold, then `…`, and lists them all in its attribute `players`. A round robin still takes up to eight players ([tournaments](docs/games.md#tournaments), #381, #385).
- **One tournament on several boards at once:** a club evening with two boards or more plays one tournament on all of them, Autodarts boards and dartboards without Autodarts alike. Start it with `start_tournament` and the other boards in `boards`, which the action's device picker fills: every board plays a match of its own at once, and after its pause a board takes the next match whose players play at no other board, as soon as it is clear. The players get their pause too, wherever they played last. The board that started the tournament holds it: the table or the bracket takes the results of every board, and its `tournament_match_finished` events name the board that played the match. Between the matches, the scoreboard of every board shows a box for each board, with the match it plays or when its next one starts, and the expected end of the tournament, worked out from the players' averages and the pace of the matches played; *Tournament* has it as `ends_at` at one board too. *Stop tournament* on any board stops it on all of them, and the boards find each other again after a restart ([a tournament on several boards](docs/games.md#a-tournament-on-several-boards), #394, #396).
- **Random Cricket and Hidden Cricket, as on Scolia, Granboard and Dartsmind:** two more Cricket games for one to four players or two teams, also against the bot and in tournaments. Random Cricket plays six numbers of 1 to 20 and the bull, drawn anew for every leg; Hidden Cricket keeps them hidden, as question marks on the chalkboard, until a dart finds one, and then shows it to everybody. Marks, points and the win follow the rules of Cricket. The numbers stay the same through an undone visit and a restart of Home Assistant, the scoreboard's caller names them, and the bot searches for the hidden ones. Start them from the new game screen, by voice or with `start_game` ([Random Cricket](docs/games.md#random-cricket), [Hidden Cricket](docs/games.md#hidden-cricket), #361, #364).
- **The scoreboard in your stream, and clips of your highlights:** the automatic dashboard has a *Stream overlay* view for a browser source in OBS Studio or Streamlabs, at its address with `/overlay` at its end, which its tabs leave out. It shows the scoreboard alone over the picture of your stream: the game, every player's score, the checkout route, the darts of the visit, the winner and the confetti, on dark plates that stay readable over any video, and nothing between games. It is see-through along the bottom of the picture; the dashboard's settings and the card's options `overlay`, `overlay_layout` and `overlay_color` put it in the top-left corner or across the whole picture, or on a key colour for the chroma key filter of OBS, `#00FF00` unless you choose another. On a dashboard the overlay fills the window and hides Home Assistant around it, and Escape or a double click leaves it. With a *Clip camera*, a camera of the room or of your stream, the highlight photo also records every big moment as an MP4 beside its photo, from a few seconds before the dart, and the highlight gallery plays it; the recording runs in the background, so your notification goes out at once ([stream overlay](docs/scoreboard.md#stream-overlay), [highlight clips](docs/automations.md#highlight-clips), #370, #372).
- **Ask Assist about your darts:** the new blueprint *Autodarts: ask Assist about your darts* answers "What is my average today?", "How many 180s this week?", "How many darts today?", "What is my best checkout?", "How long is my streak?", "Who leads the leaderboard?" and "Where should Sam aim?" in English, German, Spanish, French and Dutch, for example "Wie ist mein Schnitt heute?", "¿Cuántos 180 llevo esta semana?" or "Où dois-je viser ?". Assist answers from the statistics of the board in the language you asked in, such as "Today: a 3-dart average of 120.2 from 18 darts.", or says what is missing before the first dart. Today counts every training session that started today, the week is that of the weekly report, the leaderboard ranks as the scoreboard does, and "Where should I aim?" is for the player linked to the person you are signed in as. With more than one board, the board with the most darts this week answers unless you choose one. Like every blueprint, it now comes with the integration ([ask Assist about your darts](docs/automations.md#ask-assist-about-your-darts), #376, #378).
- **The blueprints come with the integration and stay current:** after installing the integration, all fifteen blueprints are on the blueprints page of Home Assistant without importing them. Every update brings the new versions of the blueprints you haven't changed, also of those you imported before, and the automations made from them reload with their settings, so a blueprint always matches the integration it runs with. A blueprint you changed stays yours, with a repair that offers the version of the integration; one you deleted stays deleted, and *Re-import blueprint* is no longer needed ([updates of the blueprints](docs/automations.md#updates-of-the-blueprints), #383, #384).
- **Granboard over Bluetooth (experimental):** a Granboard sends its darts to Home Assistant over Bluetooth, through an adapter of Home Assistant or an ESPHome Bluetooth proxy anywhere in the house, and you play every game, the training and the statistics with them, as on a dartboard without Autodarts, without entering a dart. Home Assistant finds the board and offers to set it up; every hit goes into the visit, the button beside the board passes to the next player, a dart in the wrong bed is corrected on the scoreboard, and a board that sleeps or goes out of reach connects again on its own. The diagnostic entity *Granboard connection* shows the connection. The integration reads the board's frames as open-source Granboard apps do, but it has not met a real board yet: [check every bed](docs/granboard.md#check-every-bed) with yours to help take the label off ([Granboard over Bluetooth](docs/granboard.md), #386, #388).

## [1.16.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v1.15.0...v1.16.0) (2026-10-18)

### New

- **The score on a pixel display at the board:** the new blueprint *Autodarts: score display* shows the practice game on an AWTRIX 3, such as the Ulanzi TC001, or on a PixelIt: the score of the player at the board after every dart, in green with its route when a checkout is possible, the points in Cricket and the party games, and for a few seconds a 180, a bust, a won leg and the winner of the match. When the game is switched off, or after the idle time, the display goes back to its clock. AWTRIX 3 and PixelIt take the screen over MQTT, and PixelIt also over HTTP through a REST command ([score display](docs/automations.md#score-display-on-an-awtrix-or-a-pixelit), #343, #346).
- **The scoreboard on a TV through Chromecast:** Home Assistant Cast shows the cards and the automatic dashboard on a TV with a Chromecast or on a Google Nest Hub, where it said *Custom element doesn't exist* before. The integration keeps its two modules in the dashboard resources, which Cast loads, brings them up to date with every start of Home Assistant and removes them with its last board; browsers still load them once. With resources in YAML, add the two lines that the documentation names. The pictures of the players come from the address of Home Assistant, so they show on the TV too ([Home Assistant Cast](docs/scoreboard.md#on-a-tv-with-home-assistant-cast), #347, #349).
- **The callers and the weekly report speak your language:** freshly imported, the dart caller, the practice caller and the weekly report speak the language of Home Assistant, in English, German, Dutch, French and Spanish, without a message of your own. In German, for example, the practice caller says "Lea, du brauchst 101", "Überworfen" and "Game shot, und das Match, Lea!", the dart caller "Einhundertachtzig!" and "Triple 20", and the weekly report arrives as *Deine Dartwoche* with a decimal comma. They follow a new language of Home Assistant at once. The board events bring these words in `call`, and the weekly report in `title` and `summary`, for your own automations too. In English, every call stays as it was, and messages you wrote yourself stay as they are; *Word for the bot* and *Word for a player without a name* now only apply to those. Pick a voice that speaks the language of Home Assistant, and to keep English calls in a Home Assistant of another language, enter the English examples as your messages. An automation you set up before speaks your language once you re-import its blueprint; if it saved the English default of before, replace that with `{{ call }}` ([calls in the language of Home Assistant](docs/automations.md#calls-in-the-language-of-home-assistant), #352, #353).
- **A caller for blind and low-vision players:** the caller of the scoreboard can call every dart as it lands, by its bed, such as "Treble 20", or by its points, such as "60"; the route of a checkout, such as "Treble 19, Double 12", and again after each dart that leaves another finish for the darts left; and the next target of a training or party game, such as "Target: Double 16", as soon as it moves on. Switch on *Call every dart*, *Call the checkout route* and *Call the next target* in the caller options of the scoreboard or in the settings of the automatic dashboard; they are off until you do. With a voice pack, the darts, routes and targets play its files of the beds as darts-caller names them, `bs_target_is` and `bs_any_double` included, which *Generate voice pack* now records too, and the browser's voice says what the pack lacks ([for blind and low-vision players](docs/scoreboard.md#for-blind-and-low-vision-players), #358, #360).
- **Online matches from the Autodarts cloud, once it is linked:** the integration is ready for the cloud link, which waits for the client ID that Autodarts issues to the integration. Once linked, the busts, won legs and matches and every dart of your online matches arrive as the same board events as from the online bridge ([the cloud link](docs/online-matches.md#the-cloud-link)), with the source `cloud`, without a browser with Tools for Autodarts, and a board without a Board Manager in your network, such as Lens, gets the Events entity for them. While the bridge is switched on, it alone reports them. A linked board renews its login a minute before it expires, as Autodarts advises (#365).

### Improved

- **Quicker on a Raspberry Pi:** every action, such as a button, a setting or a new game, built the whole store of the training twice: once to save it and once more to compare it with what it had saved, which with a long history and many players took about 20 milliseconds on a desktop PC and several times as long on a Raspberry Pi. It now builds it once, and a dart that lands while it is saved is still saved when Home Assistant stops, as before. The setup hint of the scoreboard and the aim of the bot no longer try 12,341 ways to throw three darts where nothing can be set up, such as 501 at the start of a leg: every setup from 171 to 1001 is found in a tenth of the time, with the same result. Home Assistant also loads the integration about a quarter to half a second faster, because the checkout training no longer works out its 162 scores at every start ([setup hints](docs/how-it-works.md#setup-hints), #329, #333).

## [1.15.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v1.14.0...v1.15.0) (2026-10-18)

### New

- **Bermuda, Round the World and Gotcha, as on play.autodarts.io:** three more party games for one to eight players. Bermuda plays 13 rounds from the 12 to the bullseye, and a visit without a hit halves your points unless you switch *Practice Bermuda halving on a miss* off. Round the World goes from 1 to 20, from 20 to 1 or in a random order, then to the bull; any bed counts, and the first at the bull wins. Gotcha counts up to a target score of 101 to 1001 with your out mode: go past it and the visit busts, reach another player's score exactly and they go back to 0. Start them from the new game screen, by voice or with `start_game` (`halve_on_miss`, `order`, `target_score`); the scoreboard shows the targets, how far everybody has come round the board and the points to go, and the caller calls the visits and the busts ([party games](docs/games.md#party-games), #305, #308).
- **The caller with a real voice:** the caller of the scoreboard, the dart caller and the practice caller play voice packs, recorded calls in `autodarts/voices` of the media folder whose files are named as in the voice packs of darts-caller, so a pack of darts-caller works as it is. The scoreboard plays the sounds of a call one after the other, with a name the pack lacks in the browser's voice, and every call the pack has no sound for is spoken as before. The new action *Autodarts: Generate voice pack* records a complete pack with any text-to-speech engine of Home Assistant, such as Piper for a voice that never leaves your home; enter the pack as *Voice pack* in the caller options of the scoreboard or of the blueprints ([voice packs](docs/scoreboard.md#voice-packs), #316, #320).
- **Try the cards live:** the [live demo](https://dennis-otto.github.io/homedarts-for-autodarts/demo/index.html) on the website plays a 501 against the bot, a Cricket game and a tournament with the scoreboard, the live, training and players cards, right in the browser: nothing to install, on a phone too and in English, German, Dutch, French and Spanish. The integration plays the games itself, and the screenshot bot records them anew whenever the cards change, so the demo always shows the cards as they are (#307).

### Fixed

- **The darts arrow of the trends no longer falls during every week:** the players card compared the darts of the older half of the weeks shown with those of the newer half, which ends with the current week. If you threw the same number of darts every week, the arrow fell for most of each week, and with 5, 7, 9 or 11 weeks shown it rose, because the newer half had one week more. It now compares the darts per week of the complete weeks, so steady practice shows → and only more or fewer darts a week turn it; a week without practice counts as one without darts, so the arrow also shows when you start practicing or take a break. The darts over the weeks and the line still count the current week; the other arrows were not affected (#327, #328).
- **The dart positions come back after a dropped connection:** when the training card could not get the positions of the heatmap, for example while Home Assistant restarted, it said *No dart positions yet.* until your next visit. It now keeps the positions it showed and asks again with the next update (#327, #328).

## [1.14.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v1.13.0...v1.14.0) (2026-10-14)

### New

- **Where to aim, from your own spread:** the heatmap of the training card has a fourth mode, *Aim*, that shows where on the board you score the most points per dart with the spread of your own darts. The treble 20 pays only when your darts land close together: from a spread of about 17 mm the treble 19 scores more, and with a wide spread a spot left of the bull, as Tibshirani, Price and Taylor showed in *A statistician plays darts*. From 30 darts aimed at a treble, the map colors every spot of the board by the points per dart you would score aiming there, rings the best aim and compares it with the treble 20, the treble 19 and the bull; with fewer darts it says how many are missing. The player profile has the best aim and its points per dart as `best_aim` and `expected_ppd`, for automations and Assist. The browser draws the map beside the page, in a worker of its own. Home Assistant works out your spread and the best aim after each visit, in some tens of milliseconds and beside its event loop, so nothing waits for it, and the spread of the session only when the map shows it ([where to aim](docs/statistics.md#where-to-aim), #276, #292).
- **Voice in Spanish, French and Dutch:** the blueprints *Autodarts: start a game by voice* and *Autodarts: enter darts by voice* now understand Spanish, French and Dutch as well as English and German, for example "Juega 501 para Alex y Sam", "Lance la partie Cricket pour Alex", "Speel 501 tegen de bot", "Alex hace 140", "Alex a fait 140", "Dubbel 16", "Joueur suivant" or "Ongedaan maken", and Assist answers in the language of Home Assistant. Numbers work as digits or, in the language of Home Assistant, as words such as "ciento cuarenta", "cent quarante" or "honderdveertig". The description of every blueprint now ends with a link to its settings and examples in the guide. For the new sentences, choose **Re-import blueprint** for both voice blueprints on the blueprints page; sentences you saved in an automation stay as they are (#301).

## [1.13.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v1.12.4...v1.13.0) (2026-10-14)

### New

- **X01 with the rules of play.autodarts.io:** the in and out mode is now *Straight*, *Double* or *Master*. Master in opens a leg with a double, a triple or the bullseye, and master out finishes on one: a master-out 501 takes `T20` for 60, while the route keeps the double of the checkout chart wherever that needs no more darts. With the bull mode *50/50*, the outer bull scores 50 like the bullseye, and the routes aim at the bull for 50, such as `BULL D20` for 90; with double out only the bullseye finishes. *Max rounds*, from 1 to 50, ends a leg after its last round: the lowest score wins, a tie plays on round by round, the scoreboard shows the round, such as *Round 3/10*, and the caller of the cards and the blueprint *Autodarts: practice caller* name the winner. Choose the rules on the new game screen of the scoreboard, with the new entities *Practice in mode*, *Practice out mode*, *Practice bull mode* and *Practice max rounds*, or with `in_mode`, `out_mode`, `bull_mode` and `max_rounds` of `autodarts.start_game`. The bot opens on the triple 20 with master in and plays the out mode and the bull mode of the leg. `double_in` and `double_out` of the action and the switches *Practice double in* and *Practice double out* keep working as the modes double or straight, and a saved game keeps its rules. Checkouts, the checkout rate and the personal bests count legs with double out that a dart checked out; a leg the round limit decided counts for the legs and sets of the match. Tournaments play straight or double in and out, with master as double. For the new messages of the caller, choose **Re-import blueprint** for *Autodarts: practice caller* on the blueprints page (#272).

### Fixed

- **`npm test` no longer fails at random in `tournament.test.mjs`:** on a slow or busy machine, such as a Linux container with little CPU, `npm test` failed with *tournament.test.mjs left 1 timer running after its cards left the page* and the idle timer of a scoreboard, while it passed on a fast one. The cards of a test stayed on the page for the rest of its file, and the countdown of a waiting tournament redrew a scoreboard of an earlier test every second. When that happened while a later test mocked the timers, the scoreboard cleared its idle timer with the mock, which clears nothing, and the real timer ran on. The cards of a test now leave the page when it ends, so no test runs into the timers of another, and a test that leaves a timer running fails with its own name. The cards on your dashboards were not affected. Thanks to @JoeyAwwad for the report (#106, #294).

## [1.12.4](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v1.12.3...v1.12.4) (2026-10-14)

### Improved

- **The pictures of the documentation keep up with the cards:** a change of a card shows how its pictures change in about eight minutes instead of twenty, because the pictures now render in three groups side by side. A language whose pictures fail to render no longer keeps the other language's new pictures out of the documentation or out of the comment on the pull request, and new pictures no longer put a diagram that changed in the meantime back to its earlier version. The pictures of the players, their badges, doubles and progress, the leaderboard and the weekly report now show the games of their own group, so their numbers change once (#259, #269).

### Fixed

- **The highlight photo hands on only photos that were saved:** with a camera entity that was still disabled, as every board camera starts, with a camera that was unavailable, or when the board sent no picture, the highlight photo still gave your actions a `photo` and a `photo_url` of a file that was never written. The notification on your phone then showed a broken picture instead of the live one, and the gallery silently missed the moment. The blueprint now saves the photo with the new action `autodarts.save_highlight`, for administrators and automations, which answers only for a file that is on disk and otherwise says in the log why there is none; `photo` and `photo_url` then stay empty, so `photo_url or image` shows the live picture. `photo_url` now comes from the media folders Home Assistant really has, so it opens the photo wherever the media folder is, and a folder outside them gets none. The *Folder* setting is empty by default now, for the gallery wherever the media folder is: on a Home Assistant Core installation, the earlier default `/media/autodarts/highlights` saved nothing. Two photos of the same second with the same name, from two cameras, no longer overwrite each other. Choose **Re-import blueprint** in the menu of *Autodarts: highlight photo* on the blueprints page; your automations keep their settings ([highlight photo](docs/automations.md#highlight-photo), [`autodarts.save_highlight`](docs/entities.md#save-a-highlight-photo-homedartssave_highlight), #278, #286).
- **A dart you move is drawn where you put it:** to keep camera jitter off the cards, the visit kept a dart where it was as long as it stayed in its bed. A dart you moved within its bed, by tapping its spot on the board of the pad or with `autodarts.correct_dart` and a position, stayed at its old spot on the card, and when the board took back the first of two darts in one bed, the other one was drawn where the first had been. Only a detected dart that the camera sees move by less than about 1.7 mm now stays where it was; a dart that moved farther, or that you placed in Home Assistant, is drawn at its new spot ([live visit](docs/entities.md#live-visit), #260, #271).
- **A bed in an unknown form no longer stops three sensors:** a bed that the board, or a proxy in front of it, sends as a list or another value that is no text stopped *Detected visit score*, *Last dart* and *Last dart score* with an error in the log. Such a dart now counts without its bed, and the three sensors keep updating ([live visit](docs/entities.md#live-visit), #260, #271).
- **Online matches keep the spelling of names:** the online bridge wrote every player name from Tools for Autodarts in lower case, so the light show and the dart caller cheered for *dennis* after `gameshot_Dennis`. A name now keeps its case, and the name of a player in your profiles comes as the profile spells it, *Dennis* also for `gameshot_dennis`. Like every player name, it no longer contains `{`, `}`, `%` or `#`, which a notification or the file name of a snapshot would render as a template, and is at most 20 characters long ([online matches](docs/online-matches.md#triggers-and-events), #260, #271).
- **The local checks pass after a preview of the website:** once you had set up the preview of the website as the contributing guide describes, or built the website, `bash scripts/check.sh` failed with thousands of ESLint errors, because ESLint checked the JavaScript of MkDocs in `.venv-docs/` and the scripts that the build of the website keeps in `.cache/`. ESLint now skips every folder that Git ignores, and still checks every JavaScript file that Git keeps (#282, #284).
- **Enter sends a score typed on a keyboard:** on the keypad of the scoreboard, Enter pressed the key that had the focus again instead of sending the score typed with a keyboard, and after a score went in, the keys of the keyboard reached nothing at all. Digits typed while the pad asked *Darts for the checkout* went into the score: from 4 left, 4, Enter and 2 sent a visit of 42. The pad now takes the focus when its score view opens and keeps it after every score, Enter sends the score also while a digit of the pad has the focus, and during a question a digit only answers it ([correcting and entering darts](docs/cards.md#correcting-and-entering-darts), #287, #293).
- **The caller calls each visit's own score:** when the screen missed a moment between two visits, such as the takeout of a player who plays alone while a tablet woke up or the connection dropped for a moment, the caller added the visit before to the next one and called a visit of 3 as 143. It now counts every X01 visit from the score it started from, as the integration says, and also calls a visit that it first saw with two darts in it ([caller](docs/scoreboard.md#the-caller), #287, #293).
- **A scoreboard you come back to calls no old results:** back on the view of the scoreboard, or when the connection to Home Assistant returned, the caller announced what had happened meanwhile, such as *Game shot, and the match, Alex!* with confetti for a match that ended minutes before. The scoreboard now follows the game from the states it finds on its return, and calls and celebrates only what happens after it (#287, #293).
- **Both winners of a team match carry the trophy:** the panel *Last match* of idle mode crowned one partner of the team that won, such as Alex but not Kim after Alex and Kim beat Sam and Tom, while the players card crowned both. Now both carry the trophy there too ([idle mode](docs/cards.md#idle-mode), #287, #293).

### Documentation

- **Every guide reads well on a phone:** the guides to the cards, the games and the scoreboard set their pictures side by side in tables, which the GitHub app and a phone squeezed into narrow columns, with pictures of 90 to 164 pixels. Each picture now has a sentence that says what it shows and sits at full width below it, in English and German, as in the README (#277, #279).

## [1.12.3](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v1.12.2...v1.12.3) (2026-10-13)

### Improved

- **A hand at the board updates only the motion sensors:** the motion the detection sees, a hand at the board or a takeout, changes several times per visit, and every change updated all of a board's more than a hundred entities and worked out the training and the statistics of the players again: about 4 ms on a desktop, several times as long on a Raspberry Pi, each time between two darts. It now updates the motion sensors alone, in under a tenth of a millisecond, and cameras that start or stop update *Cameras active* alone. An update of every entity does less work too: the training sensors and *Last match* reuse what the board already worked out instead of working it out again each. The integration also no longer depends on internals of Home Assistant that any update of Home Assistant could change and so make every board unavailable. The diagnostics list the motion, the cameras, the frame rates and the load of the board PC under `local_readings` ([data updates](docs/how-it-works.md#data-updates), #266).
- **The cards load four times faster on a slow connection:** every phone, tablet and browser downloaded the file with all the cards, 590 KB, as it was, on its first visit and after every update of the integration. It now comes compressed, about 150 KB, so the cards and the automatic dashboard appear sooner, above all on a phone with an empty cache or slow Wi-Fi (#243).

### Fixed

- **A card you left lets go of its timers:** Home Assistant can still update a card after you left its dashboard or view. A scoreboard then started the countdown to the next match of a tournament again, and nothing stopped it, so the card went on redrawing itself every second in the background. The scoreboard and the live card also started the time their match summary shows, and the training card opened its history stream again and kept it open. A card now starts its timers and its stream only while it is on the page, and starts them again when you come back (#241).
- **Assist understands "and the bot" and says why it refused a sentence:** "Play 501 for Alex and the bot" started a game for Alex, "the", "bot" and the bot, and Assist answered *Game on: 501 with Alex, the, bot and the bot.* The bot at the end of the players, as in "Spiele 501 für Alex und den Bot", is now the bot. Nine players, a name longer than 20 characters or a game of 70 characters made Assist answer *Done* while Home Assistant logged an error; Assist now says what was wrong, such as *This game takes 4 players at most*. When Home Assistant itself refuses, for a board it does not know, Assist says its message in the language of Home Assistant instead of a key such as *service_config_entry_not_found*. The guides also showed numbers in words that Assist does not know: it understands digits in every language, and words written out in full in the language of Home Assistant, such as "one hundred forty" or "einhundertvierzig", but not "one hundred and forty" or "hundertvierzig". `autodarts.start_game` now keeps the players for an empty list of names, as a cleared field sends it, where it failed. Home Assistant keeps a copy of a blueprint you imported, so for the bot and the corrected descriptions choose **Re-import blueprint** in the menu of *Autodarts: start a game by voice* and *Autodarts: enter darts by voice* on the blueprints page; your automations keep their settings (#253).
- **`npm test` names a test that hangs:** a test that never ends fails after 60 seconds with its name, and a test file that renders the cards and leaves a timer running fails with its name and what the timer calls, instead of keeping `npm test` running for ever. Thanks to @JoeyAwwad, whose report of a hanging `tests/frontend/tournament.test.mjs` led there (#106, #241).
- **An undone visit takes back its personal bests:** a 180 that the board misread, that you undid and corrected to 140 stayed your highest visit for good, and an undone checkout kept its highest checkout and fewest darts. The personal bests now go back with the visit, like the statistics and the weekly report; its darts still count for the day, the streak and the daily goal.
- **A pass counts like a turn with darts:** passing the last turn of a party game, such as the last round of Count-Up, ended the match, but the weekly report, the players' progress and the training calendar missed its leg and match. They count now, as after a turn with darts.
- **Party matches of five to eight players are kept:** the training calendar and the export left them out, so they were lost once 20 newer matches pushed them out of the player profiles. They are kept now, the CSV of matches has columns up to `player_8_points`, and the ones still in the player profiles come back into the calendar.
- **One name, one player:** *Practice player N* took a name that another player already had, in another case, such as Alex and alex, and that player then played against themselves in the profiles. It now refuses a name that another player in the game has, as `autodarts.start_game` does, while a player slot outside the game gives the name up. The profiles count a player in two seats once and drop the head-to-head records against themselves that earlier versions stored.
- **Deleting a player updates the weekly report:** after `autodarts.delete_player`, the *Weekly report* sensor kept showing the deleted name in last week's personal bests until it changed for another reason.
- **Every bust goes in as its score:** a visit entered as its score, on the keypad or with `autodarts.enter_visit`, was refused as impossible when no visit could throw all of it before the bust, such as 100 with 32 left, or when it was what the player had left but no double could finish it, such as 159 with double out, although the keypad had just said *Bust*. Such a score now busts: the player keeps the score from before the visit, and the next player throws. The darts after the dart that busts don't count, and neither do their darts at a double. A checkout where none exists, such as `checkout: true` on 159, is still refused, now with a message that says no visit checks it out (#232).
- **The keypad offers only scores a visit can make:** no three darts score 163, 166, 169, 172, 173, 175, 176, 178 or 179. Typed on the keypad, such a score said what it would leave, and OK sent it only to fail with an error. It now says *No visit scores 179*, and OK and the Enter key wait for another score. The same goes for a score the rules don't allow from where the player stands, such as 180 before the opening double with double in, or 180 from 60 without double out, whose first treble 20 checks out (#232).
- **Unloading a board leaves no repair notices behind:** a read of the board that was still under way when you disabled or reloaded the board finished afterwards and could bring back a notice such as *Autodarts board address points to a different board*, *Calibrate the Autodarts board* or *Autodarts board found at a new address* for a board that was no longer loaded. The notice stayed until the board was loaded again, its fix ended with *The board is not loaded*, and the log showed *Error fetching autodarts_local data*. The unload now waits for that read and discards its answer before it removes the notices, and a board that fails to unload keeps them.
- **The light show keeps a stopped board stopped:** with *Pause the detection during effects*, a training session that ended with a new best session average turned the detection on again after the effect, because the light show paused the detection that the training session routine was stopping and then started it again; the cameras then kept running after the session. The same happened when a session ended while the effect of a won match played. A new best session average no longer pauses the detection, and a session that ends during an effect ends the effect at once: the lights come back, and the detection stays off. A new session lets the effect play to its end and starts the detection again ([light show](docs/automations.md#light-show-with-wled-and-other-lights), #247, #252).
- **Automatic detection stops after a restart, too:** the blueprint *Start and stop detection automatically* lost its waiting when Home Assistant restarted or when you saved the automation, so a detection that was waiting for its stop ran on, overnight included. If nobody is there and the detection runs when Home Assistant starts, it now stops after *Stop after*; saving the automation starts the wait over, also the wait after a restart, while a detection you started by hand keeps running then (#247, #252, #265).
- **The board alert warns about a problem at startup:** the blueprint *Board problem alert* never warned about a board that was offline, or had a camera problem, when Home Assistant started, and saving the automation during a grace period swallowed that alert. Both now alert after the grace period, also when you save the automation more than once before the alert; saving other automations changes nothing (#247, #252, #265).

### Documentation

- **The README reads well on a phone:** on GitHub, in its app and in HACS, every feature had a narrow column of text next to a tiny picture. Each feature now has a few short points with its picture at full width below them, the quick start in three steps follows the first animation, and the longer lists, the blueprints and the guides open with a tap. The overviews of the documentation on GitHub, in English and German, follow the same layout (#268, #270).

## [1.12.2](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v1.12.1...v1.12.2) (2026-10-12)

### Fixed

- **The automatic dashboard opens on a slow phone too:** Home Assistant waits five seconds for the dashboard strategy of the integration, and on a phone with an empty cache or slow Wi-Fi the file with all the cards took longer, so the automatic dashboard showed *Error loading the dashboard strategy: Timeout waiting for strategy element* until the page was loaded again. A small file of its own now registers the strategy at once and builds the dashboard as soon as the cards are there.

## [1.12.1](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v1.12.0...v1.12.1) (2026-10-10)

### Fixed

- **Nothing jumps after a tap:** on a phone, choosing a game far down the new game screen scrolled the page back up, so the next one had to be scrolled to again. In Safari, as in the Home Assistant app on an iPhone, the page jumped to its top; in every browser the rules of the game chosen before left above the tapped game and moved it away from the finger. A tapped button now stays where it is, on every card: the same jump hit *All badges* of the players card and the calibration of a camera on the status card in Safari. The heatmap's choice of whose darts and *All badges* keep the focus of a keyboard too.

## [1.12.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v1.11.0...v1.12.0) (2026-10-09)

### New

- **Darts by voice:** the new blueprint *Enter darts by voice* enters the darts of a game when you tell Assist, as at a dart machine: the score of a visit, such as "Alex hat 140" or "140 points", a checkout, such as "Checkout mit zwei Darts", a single dart, such as "Triple 20" or "Fehlwurf", "Next player" and "Undo", in English and German. Assist answers in the words of the scoreboard's caller: "140 for Alex, 361 left. Sam, you require 501." A sentence that names a player who is not at the board is refused, so a misheard visit never counts for the wrong player ([blueprint](docs/automations.md#enter-darts-by-voice)).
- **Answers of the actions at the board:** `autodarts.enter_visit`, `autodarts.throw_dart`, `autodarts.next_player` and `autodarts.undo_visit` answer with `response_variable` in words instead of failing, as `autodarts.start_game` does: what a visit scored and left and who throws next, the bed of a dart, the leg or the match, a visit taken back, or why they refused. `autodarts.enter_visit` takes `checkout: true` for a visit that checks out what the player has left, and both it and `autodarts.throw_dart` take `player`, which refuses the entry while another player is at the board ([actions](docs/entities.md#enter-a-visits-score-homedartsenter_visit)).

### Documentation

- The page about security lists `autodarts.enter_visit` among the actions a login can call.

## [1.11.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v1.10.0...v1.11.0) (2026-10-09)

### New

- **Play without Autodarts:** any dartboard can be set up as a board of its own, under *Dartboard without Autodarts: enter every dart yourself*. Its darts are entered on the keypad, which the live card and the scoreboard show without an option to switch on, and every game, the training sessions and all statistics work as with Autodarts. It has the entities of the games, without detection, cameras or a board PC, and the automatic dashboard leaves out its *Board* view ([guide](docs/without-autodarts.md)).
- **Autodarts later:** *Reconfigure* of a dartboard without Autodarts connects the Autodarts board it got, found on the network or by its address. The dartboard keeps its games, statistics, entity IDs and dashboards, and gets the detection, the cameras and the controls ([how](docs/without-autodarts.md#autodarts-later)).
- **The score of a visit:** in X01, *Score* at the top of the keypad takes a visit as its score, such as 140, instead of its darts, as on a dart machine. A checkout asks for its darts and the darts at a double, a visit that left a double in reach for the darts at it, so the checkout rate stays right; the visit counts for the averages, the 180s and the records, but for no bed. On a narrow pad, such as on a 360 pixel phone, the views of the keypad show icons, so they keep the line of S, D and T. The new action `autodarts.enter_visit` does the same ([how](docs/without-autodarts.md#enter-your-darts), [action](docs/entities.md#enter-a-visits-score-homedartsenter_visit)).
- **The keypad on the live card:** the option `keypad` of the live card shows the scoreboard's keypad below the darts while *Practice manual entry* is on, with *Next player* and *Undo last visit* ([cards](docs/cards.md#live-card)).

### Changed

- **Undo with the keypad:** on the scoreboard, the tile *Last* beside the darts takes the last visit back with the keypad too, as without it, so the keypad keeps the same keys after every visit; on a phone, its keys used to run over their edges in German. The curved arrow of *Last* keeps to its corner, clear of the words and the score, and on a short screen, such as a phone on its side, the score of the visit is as high as the beds of the darts beside it.

## [1.10.0](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v1.9.2...v1.10.0) (2026-10-08)

### New

- **Party games for up to eight:** Shanghai, Halve-It, Killer, Golf, Baseball and Count-Up take a whole party of up to eight players, on the new game screen, in `autodarts.start_game` and in *Practice players*, with four more name fields; the scoreboard shows them in two rows of four. X01, the Cricket and the training games stay at four ([games](docs/games.md#party-games)).
- **Big moments on the scoreboard:** confetti and a golden glow for a 180, confetti for a game shot and the match, and a glow for a ton and for nine marks in Cricket, on top of the scoreboard without moving anything. `celebrations: false` switches them off ([how](docs/scoreboard.md#during-the-game)).
- **How to play:** the new game screen explains the chosen game in a sentence or two, in every language of the cards, for guests who have never played Halve-It or Killer, with a link to all its rules on the documentation website ([how](docs/scoreboard.md#choose-the-next-game)).
- **Aim hints in Cricket:** as on a dart machine, the chalkboard frames the cells of the player at the board: green where a dart scores, because they have closed the number and somebody still needs it, amber where somebody else has closed it and scores on them. A dart that counted nothing is struck through on the live card and the scoreboard, and a tap or a mouse tells why ([how](docs/games.md#cricket-games)).
- **Wild Mouse:** a fourth Cricket game, also known as Minnesota Cricket. Besides 20 to 15 and the bull, every player closes three doubles, three triples and three in a bed. A dart counts for its number while it is open, otherwise for doubles or triples; the chalkboard has a row for each, the board outlines the next target, and teams, the bot and tournaments play it too. *Three in a bed* on the new game screen, or *Practice Wild Mouse three in a bed*, leaves the bed out ([rules](docs/games.md#wild-mouse)).
- **Free a stuck takeout:** Board Manager 2.0.2 sometimes starts a takeout again on the empty board right after one and keeps it, so darts thrown then are not counted and `takeout_finished` never comes. After ten seconds without darts and without a hand at the board, the integration now resets the board, at most three times in a row, and the takeout ends. The new switch *Free a stuck takeout*, on by default, turns it off; the automatic dashboard shows it with the board settings ([how it works](docs/entities.md#a-takeout-the-board-never-finishes)). Found by @JoeyAwwad (#172).

### Fixed

- **The scoreboard's header on a phone:** during a game, the *New game* button, the caller and the status kept to one row wider than the card, which cut off the end of the status, such as *Ready – throw!*, on a small phone in every language and on an iPhone in German and French. Where they do not fit beside each other, they now wrap below the title, and the status still keeps its width, so nothing moves while it changes.

### Documentation

- Animations of Wild Mouse, of the aim hints in Cricket and of a 180 on the scoreboard, pictures of the Wild Mouse chalkboard and of Killer for a party of eight, and diagrams of where a dart counts in Wild Mouse and of how a stuck takeout is freed ([games](docs/games.md#wild-mouse)).
- What changes on the way from Autodarts 1.x to 2.x, as a player reported it: the cameras to choose again in their old order, the first contact with the Autodarts server, the port and the stuck takeout ([troubleshooting](docs/troubleshooting.md#from-autodarts-1x-to-2x)).

## [1.9.2](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v1.9.1...v1.9.2) (2026-10-08)

### New

- **Betas for testers:** every change for users becomes a beta of the next release within minutes, which HACS offers to those who turn on the switch *Pre-release* of the integration ([how](docs/installation.md#betas-for-testers)).

### Changed

- **Help on the documentation website:** the help links of the cards in the card picker and of the automatic dashboard, and the documentation link of the integration, open the [documentation website](https://dennis-otto.github.io/homedarts-for-autodarts/) instead of GitHub, in German when Home Assistant speaks German.

### Documentation

- The website switches between English and German on every page, with German menus, search and dates, and starts with a page of its own for each language. The German pages moved next to the English ones, such as `docs/games.de.md` next to `docs/games.md`; the old addresses of the German overview and card guide lead there.

## [1.9.1](https://github.com/Dennis-Otto/homedarts-for-autodarts/compare/v1.9.0...v1.9.1) (2026-10-07)

### Fixed

- **Readable badges:** the words under a badge of the players card, such as when it was earned, had too little contrast on the gold of the badge in the dark theme. They now take the muted text of every other card and reach the contrast that WCAG 2.1 AA asks for.
- **The keyboard reaches the scores:** when the pad leaves a full-height scoreboard on a phone too little room, its scores scroll. A keyboard can now reach and scroll them as well, and a screen reader names them *Scoreboard*.

### Documentation

- The accessibility check of the cards, which axe-core runs in the browser test on a laptop and a phone in both themes.

## 1.9.0

### New

- **Start a game by voice:** a new blueprint lets Assist start a practice game, for example "Starte 501 für Alex und Sam", "Start the game Cricket for Alex" or "Spiele 501 gegen den Bot", in German or English. Assist answers with the game and the players, or with what was wrong. Every sentence has a number from 101 to 1001 or the word "Spiel" or "game", so Assist's own commands, such as a timer, stay its own (#123).
- **`autodarts.start_game` understands a voice:** a game by its name in any language of the integration, such as "Around the Clock" or "Doppeltraining", or by the beginning of a name that fits one game alone; a player's name in the spelling of the player's profile; and with `response_variable`, an answer in words to say instead of a failure (#123).
- **Hints on a tap:** what a mouse shows as a tooltip, a tap with a finger or a pen now shows in a small bubble over the card, without moving anything: the darts of a last visit, a visit in the training chart, a trend arrow, a double, the columns of a tournament's table, a camera's dot and the hint of a setup (#122).

### Changed

- **Game settings in a view of their own:** the live view of the automatic dashboard shows the live card alone. The rows of the practice game, its players, start scores and the tournament moved to the new view *Game settings* (#121).

### Documentation

- The voice blueprint with its sentences, the names and the answer of the start action, the new view and the hint building block, in English and German, with the screenshots and animations recorded anew. The example of an automation of your own no longer catches "start a timer for 5 minutes".

## 1.8.1

### Fixed

- **Nothing moves while a game goes on:** the scoreboard's tiles grew and shrank with what they showed: the average after the first dart, a route or a setup that took another line on a narrow tile, the points under a thrown dart, and *Undo last visit* as a row of its own after every takeout, which also shrank the numbers of a full-height scoreboard. Every tile, the visit and the Cricket chalkboard now keep their height from the start of a game to its last dart, on every screen from a 360 pixel phone to a 27 inch monitor, and the new browser step *steady heights* keeps it so (#119).
- **The status** keeps the width of its longest words during a game, so *Remove your darts* no longer pushes the scoreboard's buttons onto another line on a phone.
- **Training games:** the checkout rate and the best show a dash until they are known, and a narrow screen lays the facts out in columns; the live card's training head has a line for the game and one for what it says.

### Changed

- **Undo the last visit:** the tile beside the darts shows the last visit while the board is empty, between games too, with a curved arrow where a tap can take it back; a second tap on the red *Undo?* does it. The button below the visit is gone.
- **Killer notes** are shorter in German, Spanish, French and Dutch, so they fit one line.

### Documentation

- The README's animation is recorded anew with tiles that hold still, and the development guide has the rule that nothing moves during a game.

## 1.8.0

### New

- **Correct darts on the live card:** a tap on a dart of the visit opens the scoreboard's pad below the darts, with its keys, its board, the loupe and the zoom. A pencil at the top right marks every dart a tap corrects. The new option `corrections` switches it off.
- **Loupe and zoom on touch screens:** on a small screen, the board of a correction opens zoomed in on where the board saw the dart. A finger held on the board shows a loupe above it and sets the dart where it lets go; two fingers zoom and move the board. A round magnifier switches between the zoomed part and the whole board. The loupe and the fingers work on every touch screen, a 24 or 27 inch touch monitor too.
- **Every double hit counts:** the doubles card counts every double any dart hits, in every game and in plain training, next to the rate where darts were aimed at a double. The doubles sensor carries them as `landed`.

### Improved

- **Phones, tablets and touch monitors:** every card fits and reads well from a 360 pixel phone to a 27 inch touch monitor, upright and on its side. The full-height scoreboard stays one screen high, the board to tap fills the room the scores leave, keys grow on large screens, and every control is at least 40 pixels for a finger on any touch screen, also with a mouse plugged in.
- **Clear at a glance:** a pencil shows what a tap edits, an arrow what a tap opens; static parts such as the player tiles, the visit's total, the status and the beds of a route no longer look like buttons. The second tap that confirms is red on every card, the pad says why it waits while the bot throws, and the new game screen says why a player sits out. States change with calm animations, and not at all where the device asks for less motion.
- **The badge gallery** shows each player's badges earned and the three nearest goals; *All 18 badges* opens the rest.
- **Trends** run on through weeks without darts, and a figure without two halves to compare shows no arrow.
- **Grids** keep a tile from standing alone in a last row: four players stand two by two rather than three and one.

### Fixed

- **The scoreboard on a phone** was cut off at the bottom, and the new game screen's start bar showed what scrolled beneath it.
- **The positions heatmap** drew darts that landed beside the board; only darts on the board show (#112).
- **The doubles card** stayed empty after a game with doubles in it.
- **On a phone on its side,** the board to tap was only 160 pixels high, and a zoomed board drew over the keys.
- **A finger on the board to tap** could outlast a pad that closed under it, and later boards no longer redrew.

### Changed

- **Shorter entity names** where Home Assistant's rows cut them: *Distortion correction* instead of *Automatic distortion correction* in every language, and in German *Übungsspiel neues Match*, *Übungsspiel neues Leg* and *Turnier Dauer der Zusammenfassung*. Existing entity ids stay; a new installation names the distortion switch `switch.<board>_distortion_correction`.
- **Taps that opened details unannounced:** the training card's tiles open nothing any more, *Details* below them does; the live card's board is a picture. The status card's own calibration reads *Calibrate all*.

### Documentation

- The loupe, the zoom and touch monitors, correcting on the live card with a new animation, and the UI building blocks in the development guide.

## 1.7.1

### Fixed

- **No error in the log when Home Assistant restarts:** a board poll that started after Home Assistant had closed its connections logged *Unexpected error fetching autodarts_local data* with a traceback. It now counts as an ordinary lost connection, like the event stream, the camera stream and the cloud requests. Reported by @JoeyAwwad in #107.
- **Board settings show at once:** with Board Manager 1, a setting switched on or off, such as *Auto distortion*, could show its old value for up to 30 seconds when a poll was reading the settings at that moment.

### Documentation

- **Autodarts Desktop on Linux** is listed under the supported devices: a player reported version 2.0.2 on Ubuntu 24.04 working with every feature (#105). Autodarts Desktop on Windows is still untested; a compatibility report helps.

## 1.7.0

### New

- **Where a corrected dart really is:** the scoreboard's pad has a new *🎯 Board* view. Tap the spot where the dart is, and the bed and the position come in one step; a dashed ring shows where the board saw the dart. The keypad for darts entered by hand uses it too. `autodarts.correct_dart` and `autodarts.throw_dart` take the position as `x` and `y`, and the bed follows from it.

### Improved

- **Live dart positions:** the positions heatmap of the training card shows the darts of the current visit the moment they land, as blue pins, and loads the logged darts again as soon as you pull them, instead of a visit later.
- **Clean positions after corrections:** where the board misread a bed, it misread the spot as well. A dart corrected into another bed therefore leaves the board's position behind and stays out of the dart positions, the grouping and a bull-off by distance, unless the correction says where the dart is.

## 1.6.0

### New

- **More games:** Cut-Throat Cricket and Tactics; the party games Golf (9 or 18 holes), Baseball and Count-Up; the training games 121 checkout, Catch 40, JDC Challenge and singles training.
- **Handicap and teams:** every player can start X01 from a score of their own, and four players play X01 or a Cricket game as two teams of two.
- **Tournaments** for three to eight players at one board: a round robin with a table or a knockout with a bracket, in X01 with start scores or a Cricket game; the next match starts by itself, the results go into the player profiles, and `autodarts.start_tournament`, `autodarts.next_tournament_match` and `autodarts.stop_tournament` run them from automations.
- **Match summary:** after an X01 or Cricket match, the scoreboard and the live card show every player's averages, checkout rate, highest checkout, 180s and best leg; `match_won` carries the numbers, and the winner's banner names the result, such as 3 : 2.
- **A bot** to play X01 and the Cricket games against, from level 20 to 120: it aims like a player, its darts land with a scatter calibrated to its 3-dart average and show on the cards, and it never counts in your statistics. Seat it on the new game screen, with *Practice bot level* or with `bot_level` of `autodarts.start_game`.
- **Corrections and darts entered by hand:** a tap on a dart of the scoreboard, or `autodarts.correct_dart`, corrects a dart the board read wrong; with *Practice manual entry*, a keypad or `autodarts.throw_dart` enters darts the board missed; `autodarts.next_player` passes the turn, and `autodarts.undo_visit` takes the last visit back, with the new `visit_undone` event.
- **Setup hints:** where the darts left cannot check out, the cards, `turn_changed` and the callers suggest a setup that leaves a good double, such as T20 T20 S17 to leave 32.
- **Achievements** in bronze, silver, gold and platinum, from the first 180 to a nine-darter, with the `achievement_unlocked` event and badges on the players card.
- **Player progress:** twelve weeks of trends per player, a heatmap of the real dart positions for the session or any player, the grouping of the darts in millimeters, and a new leaderboard card with the records of all players.
- **A game lobby on the scoreboard:** a new game screen to choose the game, the players and the format at the board, idle mode with a leaderboard, personal bests, today's darts, the last match and a clock, and the pictures of players linked to persons of Home Assistant with `autodarts.link_player` and `autodarts.unlink_player`.
- **Reports:** a weekly report with its sensor, the `weekly_report` event and a blueprint; a training calendar of the last 365 days; `autodarts.export` and an export button on the players card for CSV or JSON.
- **Highlights and light:** a highlight gallery in the media browser, fed by the highlight photo blueprint, and a new light show blueprint for WLED and room lights.
- **Online matches** *(experimental)*: an optional bridge brings busts, won legs and matches and the darts of opponents on play.autodarts.io into Home Assistant through the browser extension Tools for Autodarts.
- **Dutch, French and Spanish:** the integration, the cards and the caller speak three more languages.
- **Events in time:** `visit_thrown` announces a visit the moment its third dart lands; dart and visit events name the game and the player.
- **Bull-off by distance:** optionally, the measured distance also decides between two darts in the same bull bed. The scoreboard shows the bed and the distance of every dart and who leads.
- **Double out from the next leg:** switching double out during a leg applies from the next leg, so no leg becomes unwinnable.

### Improved

- **Official rules:** the throw alternates within a set and every set starts with the next player, as in PDC set play; a match ends 3–2 instead of losing the legs of the deciding set; checkout routes follow the professional charts; highest checkout and fewest darts count only legs with double out; Killer and Shanghai follow their rules in every detail.
- **Cards:** Home Assistant's own editor forms with color pickers, an editor for the automatic dashboard, personal bests on the training card, numbers, dates and times in the formats of your profile, a caller that calls only what counts, and better keyboard and screen reader support.
- **Connection:** visits and entities survive short connection faults; realtime reconnects with a back-off; a board that is off at the start no longer blocks the setup; repairs for a board that refuses access, answers in an unknown format or moved to a new address.
- **Entities:** clearer names without a repeated "Board", diagnostic and configuration categories where they belong, and complete diagnostics without player names.
- **Safe statistics:** a board whose stored training cannot be read right now, or was saved by a newer version, waits instead of starting empty, so its data is never overwritten. Every leg and visit counts once in the statistics, undo also rewinds the progress, the weekly report and the calendar, and in a team match only the player who checks out gets the checkout.
- **Rules:** Golf counts a double as a hole in one and a triple as two strokes; in the checkout training, the 121 checkout and Catch 40 a bust voids only its visit, the 121 checkout plays every score up to 170, and Catch 40 scores 3 points for 99 in three darts; Cut-Throat Cricket checks the win after every dart; a tournament hands the practice game its players and settings back when it ends; the bot plays Cricket at the marks per round of its level.
- **Scoreboard:** fits every screen, with the pad and the keypad beside the scores on a full-height screen in landscape; starting a game in the lobby also starts the detection; the automatic dashboard sets the scoreboard's caller, keypad, corrections, lobby games and idle panels without taking control; the training card's chart follows the history live, and an undone visit leaves it.
- **Actions and security:** deleting, linking and exporting the players' data are administrator actions, which automations still run; exports go to the media folder by default, only to folders where Home Assistant allows writing and at most 20 an hour; a board found at a new address moves only after you confirm a repair; the highlight gallery shows small thumbnails; invalid values of an action get a message in your language.
- **Quieter entities:** *Last event* and *CPU usage*, which change all the time, start disabled on boards set up from now on.
- **Blueprints:** the visit score and the light show leave the bot out unless you turn on *Also for the bot*, and the callers and the light show name it "Bot" like the scoreboard; the highlight photo hands the saved photo to your notification as `photo_url`; the light show keeps up to nine moments waiting behind an effect, reacts to the takeout only when you ask, and never pauses the detection in the middle of a visit; player names never become templates.
- Brand icons and logos in the sizes of the Home Assistant brand specification.

### Documentation

- A new structure with illustrated guides for [games and rules](docs/games.md), the [scoreboard at the board](docs/scoreboard.md), [statistics and players](docs/statistics.md) and [online matches](docs/online-matches.md), a [glossary](docs/glossary.md) in English and German and an accessibility section in the card guide.
- A new README for HACS, with an animation of the live card and the scoreboard and a feature overview; many new screenshots and animations, and a demo with four weeks of long-term statistics.

### Quality

- 100 % line and branch coverage of the integration and DOM tests of every card element; an end-to-end test against Home Assistant 2026.8.0, the oldest supported release.
- CodeQL also checks the card JavaScript; releases are published only with their signed package attached.
- Community files: security policy with response times, support routes, Discussions, governance and contributor tooling.

## 1.5.0

- Shanghai, Halve-It and Killer for one to four players; X01 from 101 to 1001 with double in and a bull-off.
- Player profiles with statistics and personal bests per name, a match history, head-to-head records and a players card.
- A doubles analysis with the hit rate of every double, a doubles card and personal checkout routes.
- A caller in the scoreboard that announces the game through the browser, off by default.

## 1.4.0

- Cricket for one to four players with marks, closed numbers, points and marks per round, and a chalkboard in the live card.
- A scoreboard card and a full-screen scoreboard view for a screen at the board.
- Personal bests with an event when one is beaten, a training streak in days and a daily goal.
- `autodarts.start_game` starts X01, Cricket or a training game with players, names and format in one action.
- Detection quality: the share of corrected darts, with a repair that recalibrates the board when it rises.

## 1.3.0

- X01 matches for two to four players at one board, with legs, sets, player names and a scoreboard in the live card.
- Training games: Around the Clock, doubles training, checkout training and Bob's 27.
- Practice statistics: first-9 average, checkout rate, doubles rate and legs per day.
- Two blueprints: a practice caller and a highlight photo after a 180 or a checkout.

## 1.2.0

- X01 practice games (301, 501, 701): remaining score, busts, double out, checkout routes and the last 10 legs, with the `bust` and `leg_won` events.
- A practice panel in the live card with the checkout route and the next bed to aim at.
- Live camera streams from Board Manager 2 instead of snapshots.

## 1.1.0

- Training sessions that start with the first dart or on purpose, end after a pause and keep the last 20 sessions.
- The `session_started` and `session_ended` events, and a blueprint that ties light, detection and calibration to a session.
- The last visits in the live card, and the session state and past sessions in the training card.
- Board PC details from Board Manager 2: operating system, processor and detection software.

## 1.0.2

- The repository is now called `Dennis-Otto/ha-autodarts`; GitHub redirects the old address.

## 1.0.1

- Setup no longer offers the cloud link while Autodarts has not issued its client ID; old cloud entries keep working locally.
- Card colors accept valid CSS colors only.

## 1.0.0

- Local realtime connection to Board Manager 1 and 2, with automatic discovery; no Autodarts cloud account needed.
- Controls, board settings, camera health and Board Manager updates.
- Training analytics with hits per bed, a visit history and the `visit_completed` event.
- Three dashboard cards, an automatic dashboard and six blueprints.
- Documentation in English and German.

## 0.4.2 to 0.4.5

Pre-releases that led to 1.0.0.
