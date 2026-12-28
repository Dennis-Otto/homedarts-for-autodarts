---
description: "Make your own look for the scoreboard in ten minutes: change a skin that runs already, put it on your board, and let an AI help if you like."
---

# Your first skin in ten minutes

[← Documentation](README.md) · [Deutsch](first-skin.de.md)

A *skin* is a look for the scoreboard of HomeDarts. In ten minutes, you have one of your own: you begin in the browser, with a skin that runs already, and change it until you like it. There is nothing to install. Another quarter of an hour, and it is on your scoreboard at home.

<img src="images/en/first-skin.webp" alt="Animation in five steps. 1: in the playground, a skin is running on a scoreboard, beside its code. 2: another color is chosen, and the scoreboard has it. 3: two ideas are selected, and the scores get bigger and glow. 4: the skin shows on a TV, a tablet, a phone and in a column at once. 5: Check my skin says that there is nothing to complain about" width="100%">

**You have never written code?** That is fine: steps 1 and 2 are clicks, and [an AI writes the rest](#let-an-ai-write-it) if you tell it what you have in mind.

**On this page:** [1. Open the playground](#1-open-the-playground) · [2. Change something](#2-change-something) · [3. Give it a name](#3-give-it-a-name) · [4. Check it](#4-check-it) · [5. Put it on your scoreboard](#5-put-it-on-your-scoreboard) · [6. Go on at the board](#6-go-on-at-the-board) · [7. Give it to others](#7-give-it-to-others) · [Let an AI write it](#let-an-ai-write-it) · [What comes next](#what-comes-next)

## 1. Open the playground

**Open the [playground](https://dennis-otto.github.io/homedarts-for-autodarts/playground/index.html).** A game of 501 is running there in *My first skin*. Its code stands beside it, on a phone below it.

<img src="images/en/first-skin-start.png" alt="The playground as it opens: on the left the scoreboard on a TV, below it the buttons to play the game and to jump to an event; on the right the code of My first skin with its colors above it" width="760">

Look around: *Pause* stops the game, and *180*, *Bust* or *Killer* under *Show me* jump to that moment. Then choose *501, first to 2 legs* again, at the top.

## 2. Change something

Every change shows at once, and your browser keeps it.

- **A color:** under *Colors in this file*, select the yellow field *accent* and choose another one. The frame around *New game* takes it, and the field with the sum of the visit gets a tint of it.
- **An idea:** below the code, under *Ideas to try*, select *Bigger scores*, then *Let the score of the player glow*. The code changes, and the place is marked, so you see how it is done. The glow takes the color that you have chosen just now; later, it has two fields of its own, *color* and *text-shadow*. An idea that you have taken is gone from the list.
- **By hand:** find `${side.name}` near the end of the code, and write 🎯 and a space in front of it: copy the dartboard from here. Now it stands before every name.
- **Look at it on every screen:** *All*, above the scoreboard, shows a TV, a tablet, a phone and a column at once.

**Something went wrong?** Above the code, it says what and in which line. **Ctrl+Z** in the code, on a Mac **⌘+Z**, takes a change back, one after the other. *Start with* → *My first skin* begins anew, and *Back to the code before* beside it brings yours again.

## 3. Give it a name

At the top of the code, write a name of your own in two lines, here *Neon*:

```js
  id: "neon",
  name: "Neon",
```

<img src="images/en/first-skin-name.png" alt="The line Neon 0.1.0 runs, below it the code of the skin with id neon and name Neon in its first lines, and the buttons to copy it and to download it" width="480">

- **`id`** is for the computer: lower-case letters, digits and hyphens. Dashboards know the skin by it, so it never changes later.
- **`name`** is what people read, and can be anything.
- **`issues`**, a few lines further down, can stay as it is. It is the page where people report what is wrong, and you need it only when you [give your skin to others](#7-give-it-to-others).

## 4. Check it

At your own board, you see your own games. **Select *Check my skin***, further down: it draws every move of 38 games, on a TV, a tablet, a phone and in a column, with eight players, long names and in five languages. That takes half a minute.

<img src="images/en/first-skin-check.png" alt="Check my skin is done: Nothing to complain about. Your skin draws every game on every screen" width="760">

**You have followed the steps so far?** Then it says *Nothing to complain about*, as here, and you can go on.

**You change more later, and it finds something?** Then it looks like this. For the picture, we made a mistake on purpose: in the line of the styles that begins with `b {`, the size of the scores was `min(3.6em, 46cqw / var(--columns))`, so never wider than their place. Now it is `3em`.

<img src="images/en/first-skin-mistake.png" alt="Check my skin after the mistake made on purpose: with four players on a TV, scores such as 226 are cut off on the right. Each finding says what to do and has a button Show" width="760">

- **What it says:** what is wrong, where, and what helps. One mistake often shows in several places: here the scores in the element `<b>` are too wide for four players on a TV, and in Killer they push the line below them out of the picture. ***Show*** takes you to the moment and marks it.
- **What has to be done:** what is *to repair* fails or can't be seen. Look at each of the others with *Show*, and decide.

## 5. Put it on your scoreboard

1. **Select *Download*** below the code. You get one file, `homedarts-neon.js`.
2. **Put it into the folder `www`** of your Home Assistant configuration, the folder that has `configuration.yaml` in it. With the app *File editor*, which you install under **Settings → Apps** if you don't have it: open it in the sidebar, select the folder at the top left, open `www`, or create it there with *New folder*, and select *Upload file*. A network share does it as well.
3. **Look whether it is there:** open `/local/homedarts-neon.js` behind the address of your Home Assistant, such as `http://homeassistant.local:8123/local/homedarts-neon.js`. You see your code. That a 🎯 looks garbled there doesn't matter. It says *404: Not Found*? Then restart Home Assistant once, under **Settings → System** with the button at the top right: it looks for the folder `www` only when it starts.
4. **Tell the dashboards about it.** They call a file that they load a *resource*. Select this button, then **Add resource**, enter `/local/homedarts-neon.js`, choose **JavaScript module** and select **Create**. Home Assistant warns you of files that you don't know; this one is yours:

    [![Open your Home Assistant instance and show the resources of your dashboards.](https://my.home-assistant.io/badges/lovelace_resources.svg)](https://my.home-assistant.io/redirect/lovelace_resources/)

    Without the button: **Settings → Dashboards**, menu (⋮) → **Resources**.

    <img src="images/en/first-skin-resource.png" alt="The dialog of Home Assistant that adds a resource, with the address /local/homedarts-neon.js and JavaScript module chosen" width="440">

5. **Load the page of your scoreboard again,** and choose your skin under **Look**:

    - On the scoreboard itself, open **Menu → [Sound & show](scoreboard.md#sound-and-show) → Look** and choose *Neon*. **Try for 10 seconds** shows it before you decide.
    - In the [automatic dashboard](cards.md#automatic-dashboard), select the pencil at the top right, on a phone the menu (⋮) → **Edit dashboard**. Open *Scoreboard view*, choose *Neon* under *Look*, and select **Save**.
    - In a dashboard of your own, *Look* is in the editor of the scoreboard card.

    <img src="images/en/first-skin-look.png" alt="The editor of the automatic dashboard: in the section Scoreboard view, Look shows Neon" width="440">

6. **Start a 501** with *New game* on the scoreboard. Your picture shows during a game; everything else has your colors.

## 6. Go on at the board

**Open your scoreboard with `?homedarts_skin=live` at the end of its address,** such as `http://homeassistant.local:8123/your-dashboard/scoreboard?homedarts_skin=live`. Whenever the file in `www` changes, this page shows it a second later, in the middle of a game, and says in a corner what became of it.

<img src="images/en/first-skin-live.png" alt="The scoreboard in Home Assistant with the skin Neon in a 501 match, its score large and glowing; in the corner at the bottom it says Live, the time, and that Neon 0.1.0 is there" width="760">

- **A small change:** open the file in *File editor*, change it and save.
- **A larger one:** go on in the playground, which still has your code. Then *Download*, and upload the file again. Its name has to be `homedarts-neon.js`: a browser likes to call the second one `homedarts-neon (1).js`.
- **You have changed it in *File editor*?** Bring it back into the playground with *Open files…*.

**When you are done,** give the file a new address: open the resources again, select your line, write `/local/homedarts-neon.js?v=2` and select **Update**. Every page without `?homedarts_skin=live` keeps the old file for up to a month otherwise. The next time, it is `?v=3`.

## 7. Give it to others

People install a skin from its *repository*, a folder on GitHub that everybody can see, and get your next version with a click. In Home Assistant, the *Marketplace* does that. You need an account on [GitHub](https://github.com), which costs nothing.

**The [template for skins](https://github.com/Dennis-Otto/homedarts-skin-template) sets everything up in your browser,** in a few minutes and without any knowledge of Git: your repository, a check of every change, a readme with pictures of your skin, and a button *Publish*. Its page guides you from the first click to the release, and it takes care of `issues` and of the version. Your code gets there with *Copy the code* in the playground.

**You install your own skin from there as well?** Then take your line out of the resources first, or you have it twice.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/en/skin-way-dark.png">
  <img src="images/en/skin-way-light.png" alt="How a skin gets from the playground to other people: In the playground, you change a skin and check it. From there it goes one of two ways. Download gives you the file for the folder www of your own Home Assistant, and your scoreboard wears it. The template for skins makes a repository of your own on GitHub. There, every change is checked, and Publish makes a release. The Marketplace brings it to other people, and to you." width="420">
</picture>

## Let an AI write it

Any AI that you can chat with will do, such as Claude, ChatGPT or Gemini.

1. **In the playground, select *Copy for an AI*.** You now have your code, the address of the rules for skins, and everything that is wrong at the moment. Your skin has its own name already, from step 3 of this page? For another one, give it a new `id` and `name` first, or it takes the place of the last one.
2. **Paste it into the chat, and say below it what you have in mind.** The more you describe, the better:

    > Make it look like an old pinball machine: a dark blue wall, the scores in glowing orange lights. The player who throws has a light that runs around the frame. After a bust, the lights flicker once.

3. **Copy the answer, and select *Paste over the code* in the playground.** You can copy the whole answer: the page takes the code out of it, as long as the whole file is there. *Write the whole file* gets it from an AI that answers with a part only. It runs at once.
4. **Select *Check my skin*,** then *Copy as text*, and paste that into the chat as well: *Please repair this.* Then step 3 again. Two or three rounds are normal. There is no *Copy as text*? Then nothing is wrong, and [step 5](#5-put-it-on-your-scoreboard) puts your skin on the scoreboard.

- **An answer is worse than the one before?** Select *Back to the code before*, or click into the code and press **Ctrl+Z**.
- **You don't like it?** Say so, in your own words: *The names are too small*, *calmer*, *more like the eighties*. That is how it gets good.
- **Your AI can't open addresses?** [Save the rules](skins/homedarts-skins.txt) as a file and give it that one: the rules, all fields, examples and the state of every game.
- **Your AI works on your computer,** such as Claude Code or Codex? Let it write the skin into a folder. In Chrome or Edge, select *Follow a folder…* in the playground and choose that folder: you see every step. It can [check the skin by itself](skins.md#check-it), also with pictures.

## What comes next

- **More that you can show:** the average, the legs, the beds to aim at, the marks in Cricket, the lives in Killer: [A scene](skins.md#a-scene).
- **Things that move:** darts that fly in, a board that you draw: [Scenes that live](skins.md#scenes-that-live).
- **A larger example to copy from:** under *Start with*, *Chalk* draws every game and has a font of its own.
- **You are stuck?** [Ask us](https://github.com/Dennis-Otto/homedarts-for-autodarts/discussions), with your code.
