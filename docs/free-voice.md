---
description: "A free voice for your darts caller in Home Assistant, step by step: Piper at home, or a showmaster of your own invention from ElevenLabs."
---

# A free voice for your caller

[← Documentation](README.md) · [Deutsch](free-voice.de.md)

Does your caller sound like a sat nav? It doesn't have to, and you don't have to pay for it either. Pick one of these two ways. You can change your mind at any time, or keep both voices.

**You want to hear something right now?** [Load a finished voice](#a-finished-voice): tap, listen, load. It costs nothing either, and needs neither of the two ways.

| What matters to you | Piper | A voice of your own |
| --- | --- | --- |
| What it sounds like | Friendly, a little like a computer | Like television |
| Is it free? | Yes | It should be, but nobody has tried it yet |
| What you need | Only Home Assistant | A free account at ElevenLabs |
| What you have to do | Install, choose, record | Five steps, once; the rest comes by itself in the months after |
| The names of your players | Yes | Yes |
| Where it is recorded | At your home | On the internet, at ElevenLabs |
| What it can't do | Act like a person | Everything at once: for free, there is only a part of it each month |

Whatever is recorded speaks at your home in both cases, without the internet too.

**You only want to throw darts?** Take Piper. **You want a show?** Invent a voice of your own. Whether it speaks here with a free account as well, [you know once you have listened for the first time](#does-it-really-work-for-free).

The settings of the caller show all of this as well, as long as you have no better voice:

<img src="images/en/free-voice-ways.png" alt="The settings of the caller under Record a better voice, headed How to get a voice that costs nothing: Load a finished voice, with the button See the voices, Piper, the voice at home, with the button Get Piper, and below it Your own, freely invented, with the button Show me how" width="480">

**On this page:** [A finished voice](#a-finished-voice) · [Piper](#piper-the-voice-at-home) · [A voice of your own](#a-voice-of-your-own-from-elevenlabs) · [Descriptions to copy](#descriptions-to-copy) · [What you get for free](#what-you-get-for-free) · [Does it really work?](#does-it-really-work-for-free)

## A finished voice

HomeDarts offers six voices that somebody has recorded already. Each says all calls and the sayings of its language, except those for adults:

| Voice | Language | Size |
| --- | --- | --- |
| Thorsten | German | 30 MB |
| Cori | English, British | 31 MB |
| LJ Speech | English, American | 32 MB |
| davefx | Spanish | 29 MB |
| SIWIS | French | 27 MB |
| Pim | Dutch | 38 MB |

For Polish, use a Polish voice on your device or record your own pack. There is no shared Polish pack yet.

1. In the settings of the caller, under **Voice**, tap **Voices from others**. Only administrators can do that.
2. Beside the voice that you want, tap **Look at it**, and then **Listen**.
3. Tap **Load this voice**, and save.

It then speaks at your home, without the internet too. It doesn't know the names of your players yet: it says them once Piper runs at your home as well, with a tap on **Add the names of your players**. A computer speaks in all six. [The page of the voices](https://github.com/Dennis-Otto/homedarts-voices) says whose recordings each comes from, and what else you may do with it.

## Piper, the voice at home

1. In Home Assistant, open **Settings**, **Apps**, search for **Piper**, install and start it.
2. Open **Settings**, **Devices & services**. Home Assistant shows Piper there by itself: select **Add**.
3. In HomeDarts, open the settings of the caller and tap **Record a better voice**. Piper is there now.
4. Choose a voice, tap **Listen** and then **Record this voice**. A few minutes later, your caller speaks with it.

<img src="images/en/caller-voice.png" alt="Piper in the settings of the caller: above it Plain, Lively and Party, below it the voice Semaine with a button to hear each of its moods, Calm, Happy, Annoyed and Tipsy, and the buttons Listen and Record this voice" width="480">

In English, *semaine* stands first. This voice knows four moods, each of them a person of its own. In German, it is *thorsten_emotional* with seven: it cheers, whispers and is offended at times.

Your Home Assistant runs without apps, such as in a container of its own? The [page of Home Assistant about Piper](https://www.home-assistant.io/integrations/piper/) helps then.

## A voice of your own, from ElevenLabs

You describe whom you have in mind, and ElevenLabs turns it into a voice that nobody else has. The settings of the caller lead you through the same five steps, with a button for each page that you need: tap **Show me how** there.

<img src="images/en/free-voice-steps.png" alt="The five steps in the settings of the caller: Account, Voice with seven ideas such as Showmaster and Robot and the description to copy, Key, Connect and Record, each with the button that it needs" width="480">

### 1. Create an account

Open [elevenlabs.io](https://elevenlabs.io/app/sign-up) and create a free account.

### 2. Invent the voice

You make the first voice on the website of ElevenLabs, as Home Assistant doesn't take an account without any.

1. Copy one of the [descriptions](#descriptions-to-copy) below, or write your own.
2. Open [Voice Design](https://elevenlabs.io/app/voice-lab?create=true&creationType=voiceDesign). By hand, you get there through **Voices**, **My Voices**, **Add a new voice** and **Voice Design**.
3. Paste your description into the large field.
4. The field **Text to preview** holds what the voice says as a sample. Take [the sentence below](#the-sentence-for-the-sample), or for the dry expert [his own](#the-sentence-for-the-dry-expert). Each of its characters counts once, for all three proposals together.
5. Select **Generate voice** and listen to the three voices.
6. Choose the best one, give it a name and save it. You like none of them? Try once more.

### 3. Get the key

The key lets Home Assistant use your voice.

1. Open [API Keys](https://elevenlabs.io/app/developers/api-keys) and create a new key.
2. Allow it *Text to Speech*, *Speech to Text*, *Voices*, *Models* and *User*. With *User*, HomeDarts tells you how many characters you have left.
3. Leave **Expire After** at **Never**, or the voice learns no new names one day.
4. Copy the key. Show it to nobody: it is like a password.

If you want to invent more voices later, you can do so right in HomeDarts, with **Invent a voice of your own**. For that, the key needs *Voices* for writing as well, and *Voice Generation*.

### 4. Connect

In the settings of the caller, under **Record a better voice**, tap **Connect with ElevenLabs** and paste the key. It stays with Home Assistant, HomeDarts never sees it.

### 5. Record

1. Go back to **Record a better voice**. Your voice is there now: tap **Listen**.
2. Enter how many characters it may count in a month at most. `10000` is all that a free account has.
3. Not all of the voice fits into one month, so the settings ask whether missing calls may be recorded by themselves each month. Answer **Yes**.
4. Tap **Record this voice**. Done: your caller already speaks with everything that is there.

## Descriptions to copy

Just write whom you have in mind: a woman or a man, old or young, loud or gentle. Please don't imitate real people.

### Showmaster

```text
A showmaster from television, about fifty, with a big, warm voice. Charming, quick-witted and always with a smile. He talks fast, pauses before the big moments and then shouts so loud that the whole hall joins in.
```

### Dry expert

```text
An expert commentator from sports television, about fifty-five, with a deep, calm, dry voice. Strictly factual, never excited and impressed by nothing. He speaks evenly, clearly and rather slowly, without a laugh and without enthusiasm. It is funny precisely because he is dead serious about everything.
```

### Stadium announcer

```text
A stadium announcer with a deep, mighty voice. He draws out names and numbers, gets louder and louder and carries everybody along. In between, he speaks calmly and clearly.
```

### Old referee

```text
An old referee, about seventy, with a rough, warm voice. He has seen everything, speaks calmly and precisely, and always with a twinkle in his eye. At a big number, even he gets loud.
```

### Landlord of a pub

```text
The landlord of a pub, about sixty, hearty and loud, with a scratchy voice. He talks as people talk at the bar, likes to laugh and is happy for everybody.
```

### Storyteller

```text
A storyteller with a soft, deep voice. Slow and full of secrets, likes to whisper, and makes a great adventure of every throw.
```

### Robot

```text
A friendly robot from an old science fiction film. Tinny, choppy and very precise, with a dry sense of humour. When something big happens, its voice cracks with joy.
```

### The sentence for the sample

```text
Good evening, ladies and gentlemen! [shouts] One hundred and eighty! [whispers] Alex requires double twenty.
```

### The sentence for the dry expert

Somebody who never gets excited shouldn't shout in the sample either:

```text
I have counted every dart. At some point, they were sheep. The dart has to go into the board. Nine years at university.
```

## What you get for free

A free account has 10,000 characters a month and three places for voices of your own. HomeDarts records what matters most first:

| What he should know | Complete in |
| --- | --- |
| The names of your players, all scores and the great moments | Month 1 |
| All the nice sayings on top | Month 4 |
| The cheeky ones on top | Month 4 |
| Those with no filter as well | Month 5 |
| Everything, Ragebait as well | Month 6 |

The sayings that you hear most often come first, the first of them in the first month. With the cheaper model, *Turbo*, all of it goes twice as fast.

Whatever is recorded stays for good, even if you delete your account. New names only cost a few characters. If you show a video with your caller on the internet, put *elevenlabs.io* into its title: ElevenLabs asks for it with free accounts.

## Does it really work for free?

It should, but nobody has tried it yet. ElevenLabs gives free accounts [three places for voices of their own](https://elevenlabs.io/docs/overview/administration/billing), and only rules out [the voices of its library](https://elevenlabs.io/docs/overview/capabilities/voices) for the key. But nowhere does it say expressly that an invented voice speaks through the key there as well.

You know after the first tap on **Listen**. If you hear your voice, all is well. Otherwise, the settings say that ElevenLabs doesn't let your account use this voice, and HomeDarts asks no further. Then there are two ways on:

- **Take Piper.** That always works.
- **Pay for a single month.** Record everything in that time, enter everybody who may play one day under **Names and words**, and go back to the free plan. Your caller goes on speaking with all of it. In a month that you have paid for, you can also choose a finished voice [from the library](scoreboard.md#elevenlabs).
