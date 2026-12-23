---
description: "Why the dashboard cards are many small files in the repository, and why the integration joins them into one file for the browser when it starts."
---

# The cards are many files in the repository and one download for a browser

- Status: accepted
- Date: 2026-12-23

## Context

`homedarts-card.js` had grown to 13,393 lines with seven cards, their styles, the games, the caller, the tournaments and the automatic dashboard in one scope. Nobody could change one card without the whole file in view, two changes of different cards met in the same file, and nothing said which part may use which.

A browser gets a module and then asks for the modules that it imports. Home Assistant speaks HTTP/1.1, over which a browser asks a server for six files at a time. The first card in Chrome, with its network slowed down, the median of five to seven visits:

| Connection | One file and the texts, as before | 27 files and the texts, each on its own | All joined into one |
| --- | --- | --- | --- |
| At home, 5 ms and 40 Mbit/s | 0.15 s | 0.20 s | 0.12 s |
| Slow Wi-Fi, 30 ms and 5 Mbit/s | 0.58 s | 0.70 s | 0.52 s |
| Very slow Wi-Fi, 80 ms and 1.5 Mbit/s | 1.65 s | 1.93 s | 1.54 s |
| From outside, 100 ms and 10 Mbit/s | 0.58 s | 1.06 s | 0.46 s |

A phone and an old tablet that have the files already also take longer to start 33 of them than one.

## Options

1. **Keep one file.** The fastest to load, and harder to work on with every card.
2. **Many files, served as they are.** The simplest, and every first visit pays for it, most of all from outside the home.
3. **Fewer files, about six.** Loads about as fast as one, but a file of 2,000 lines holds what does not belong together.
4. **A bundler such as Rollup, with its result in the repository.** The usual way of the cards of others. The repository would hold every card twice, each change would come with a second one that nobody reads, and what runs would no longer be what the code says.
5. **Many files, joined by the integration when it starts.** What the files say is what runs, and a browser gets one file. The files have to keep to a few rules, because in one file all names share one scope.

## Decision

Option 5. Each card is a file of its own in `custom_components/homedarts/frontend/`, on files that several cards share. `card_bundle.py`, 60 lines of Python without a package, starts at `homedarts-card.js`, puts each file after those it imports, takes out the imports and exports, and changes nothing else. The integration does so once when it starts, before it compresses and digests what it serves, and serves the result at the address the card module had before, so the stand-ins of [0028](0028-the-cards-load-on-first-use.md), Home Assistant Cast and resources in YAML find it as they did.

The texts of each language, a file each since [0019](0019-card-texts-per-language.md), go into the same file. A browser asked for them only once the card module had arrived; now they come with it, so the first card shows one round trip earlier than before.

## Consequences

- A change of one card is a change of one file, and `tests/test_card_bundle.py` fails when two files import each other, use one name twice or import in a way that can't be joined. It also makes the elements of the cards from the joined file, in Node.
- The Node tests, the live demo of the website and the coverage read the files as they are; the end-to-end and browser tests see the joined file, as a user does.
- An error in the console of a browser names a line of the joined file. A line such as `// scoreboard-card.js` above it names the file.
- The integration no longer serves the texts at addresses of their own. A page that still has the card module of an earlier release has its texts as well, since it loaded both together.
