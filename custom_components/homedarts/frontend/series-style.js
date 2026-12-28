/*
 * How the party looks: the bills of the new game screen, the stage of the table and the podium with its
 * curtains. A stage is as dark in every theme and under every skin, so its colors are its own.
 *
 * All that moves is moved by the graphics card alone (transform and opacity), and whoever asked for less
 * motion sees where it ends.
 */

const SERIES_STAGE = "radial-gradient(130% 85% at 50% -8%, #7c2bd0 0, #45137f 34%, #1f0a42 68%, #12062a)";
const SERIES_GOLD = "linear-gradient(180deg, #ffe9a3, #ffc93c 55%, #f0a500)";

export const SERIES_CSS = `
  .series-bills { display: grid; gap: 12px; }
  .series-lead { margin: 0; line-height: 1.4; max-width: 62ch; }
  .lobby .bill {
    --picture-size: clamp(38px, 5cqi, 58px);
    position: relative; display: grid; grid-template-columns: minmax(6.2em, auto) minmax(0, 1fr) auto; align-items: center; gap: 6px clamp(10px, 1.6cqi, 24px);
    width: 100%; padding: clamp(12px, 1.4cqi, 20px) clamp(14px, 1.6cqi, 24px); text-align: start; line-height: 1.2; border-radius: 20px; font-weight: 500; overflow: hidden;
  }
  /* Five or six games have smaller pictures, so that they stand apart. */
  .lobby .bill:where(:has(.act:nth-child(5))) { --picture-size: clamp(38px, 4.2cqi, 58px); }
  .bill-head b { display: block; font-size: clamp(20px, 2.3cqi, 32px); font-weight: 800; }
  .bill-count { color: var(--ad-muted-text); }
  .lobby .about.bot-about { margin: 8px 2px 10px; }
  .bill-acts { display: flex; gap: clamp(6px, .9cqi, 14px); }
  .act { flex: 0 1 clamp(58px, 7.4cqi, 104px); min-width: 0; display: grid; justify-items: center; align-content: start; gap: 5px; text-align: center; position: relative; }
  .act-name { font-size: clamp(12px, 1.15cqi, 16px); line-height: 1.15; font-weight: 600; max-width: 100%; overflow-wrap: break-word; hyphens: auto; }
  .act.twice::after {
    content: "×2"; position: absolute; top: -7px; inset-inline-end: max(0px, calc(50% - var(--picture-size) / 2 - 13px)); padding: 2px 6px; border-radius: 99px;
    font-size: 13px; font-weight: 900; color: #2a1500; background: ${SERIES_GOLD};
  }
  .bill-time { text-align: end; }
  .bill-time > * { display: block; }
  .bill-time b { font-size: clamp(16px, 1.7cqi, 24px); }
  .bill-time span { color: var(--ad-muted-text); }
  .lobby.festive .start:not(:disabled, .confirm) { color: #2a1500; border-color: transparent; background: ${SERIES_GOLD}; }
  /* The chosen one is on stage: lights run around it. */
  .lobby .bill[aria-pressed="true"] { color: #fff; background: ${SERIES_STAGE}; border: 0; padding: calc(clamp(12px, 1.4cqi, 20px) + 10px) calc(clamp(14px, 1.6cqi, 24px) + 10px); }
  .bill[aria-pressed="true"] :is(.bill-count, .bill-time span) { color: #dcc9f7; }
  .bill[aria-pressed="true"] :is(.bill-head, .bill-time) b { color: #ffd65c; }
  .bill[aria-pressed="true"]::before {
    content: ""; position: absolute; inset: 0; border-radius: inherit; pointer-events: none;
    padding: 14px; background: radial-gradient(circle, #fffbe6 0 2px, #ffd34d 2.8px, rgba(255, 180, 40, .55) 3.4px, transparent 7px) 0 0 / 14px 14px round;
    -webkit-mask: linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0); -webkit-mask-composite: xor;
    mask: linear-gradient(#000 0 0) content-box exclude, linear-gradient(#000 0 0);
  }
  @container (max-width: 560px) {
    .lobby .bill { grid-template-columns: minmax(0, 1fr) auto; }
    .bill-head b, .bill-head .bill-count, .bill-time > * { display: inline; }
    .bill-head b { margin-inline-end: 6px; }
    .bill-time span { display: none; }
    .bill[aria-pressed="true"] .bill-time span { display: block; font-size: 13px; }
    .bill[aria-pressed="true"] .bill-time b { display: block; }
    .bill-acts { grid-area: 2 / 1 / auto / -1; justify-content: space-between; }
    .act { flex: 1 1 0; }
    .bill:not([aria-pressed="true"]) .act-name { display: none; }
  }
  /* A TV that hangs upright has the bills over its whole width, and the players below them. */
  @media (orientation: portrait) and (min-height: 1400px) {
    @container (min-width: 880.02px) {
      .scoreboard.full.choosing .lobby.festive { grid-template-columns: minmax(0, 1fr); grid-template-rows: auto auto minmax(0, 1fr); row-gap: 36px; }
      .scoreboard.full.choosing .lobby.festive:has(.lobby-now) { grid-template-rows: auto auto auto minmax(0, 1fr); }
      .festive .series-bills { gap: 24px; }
      .festive .series-lead { font-size: 24px; }
      .lobby.festive .bill { --picture-size: clamp(64px, 8.4cqi, 120px); padding-block: 26px; }
      .festive .bill-head b { font-size: 46px; }
      .festive .bill-count, .festive .bill-time span, .festive .act-name { font-size: 20px; }
      .festive .bill-time b { font-size: 32px; }
      .festive .act { flex-basis: 11.4cqi; }
      .festive .act.twice::after { font-size: 20px; }
      .festive .lobby-row { min-height: 64px; font-size: 30px; }
      .lobby.festive button:not(.bill, .mode, .start) { min-height: 60px; font-size: 22px; }
      .lobby.festive :is(.mode, .start) { min-height: 72px; font-size: 32px; }
    }
  }
  .series-more { display: grid; gap: 10px; }
  .series-taps { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 200px), 1fr)); gap: 8px; }
  .lobby .series-roll { display: inline-flex; align-items: center; justify-content: center; gap: 10px; }
  .series-roll svg { width: 26px; height: 26px; }
  .lobby .series-taps .more-options { justify-content: space-between; }
  .series-list { list-style: none; margin: 0; padding: 0; display: grid; gap: 6px; }
  .series-list li {
    --picture-size: 40px;
    display: flex; align-items: center; gap: 6px; padding: 4px 4px 4px 8px; border-radius: 16px; font-weight: 700; background: color-mix(in srgb, var(--ad-accent) 12%, transparent);
  }
  .series-list .who { flex: 1; min-width: 0; margin-inline-start: 6px; font-size: clamp(16px, 1.8cqi, 22px); }
  .series-list button { min-width: 44px; min-height: 44px; padding: 0; }
  .lobby .series-list .move { border-color: transparent; background: none; }

  .series-night {
    --row: clamp(34px, min(58cqh / var(--rows), 9.5cqi), 96px); --gap: clamp(5px, 1cqh, 12px); --edge: clamp(12px, 2.2cqi, 40px);
    position: relative; flex: 1 0 auto; box-sizing: border-box; width: 100%; display: grid; grid-template-columns: minmax(0, 1.35fr) minmax(0, 1fr); gap: clamp(12px, 2.4cqi, 44px);
    align-items: center; padding: var(--edge); border-radius: clamp(18px, 2.4cqi, 36px); overflow: hidden; isolation: isolate; color: #fff; background: ${SERIES_STAGE}; forced-color-adjust: none;
  }
  .series-night :is(h2, h3, p) { margin: 0; }
  .series-night .avatar { width: calc(var(--row) * .62); height: calc(var(--row) * .62); margin: 0; }
  .series-night .sn-letter { display: inline-grid; place-items: center; font-size: calc(var(--row) * .34); font-weight: 900; line-height: 1; color: #fff; background: rgba(255, 255, 255, .2); }
  .sn-row.first .sn-letter { background: rgba(42, 21, 0, .55); }
  /* Three cones of light from above, which sweep slowly. */
  .sn-lights { position: absolute; inset: 0; z-index: -1; overflow: hidden; }
  .sn-lights i {
    position: absolute; top: -12%; left: 50%; width: 46%; height: 135%; margin-inline-start: -23%; transform-origin: 50% 0; opacity: .5;
    background: linear-gradient(180deg, rgba(255, 233, 163, .5), rgba(255, 150, 220, .12) 60%, transparent 88%); clip-path: polygon(47% 0, 53% 0, 100% 100%, 0 100%);
    transform: rotate(var(--lean, 0deg)); animation: sn-sweep 9s ease-in-out infinite alternate;
  }
  .sn-lights i:nth-child(1) { left: 14%; --lean: -16deg; --sway: 9deg; }
  .sn-lights i:nth-child(2) { opacity: .28; --lean: 0deg; --sway: -5deg; animation-duration: 13s; }
  .sn-lights i:nth-child(3) { left: 86%; --lean: 16deg; --sway: -9deg; animation-duration: 11s; }
  @keyframes sn-sweep { to { transform: rotate(calc(var(--lean) + var(--sway))); } }
  .sn-title { font-size: clamp(24px, min(5cqi, 8cqh), 76px); font-weight: 900; line-height: 1.05; text-align: center; text-wrap: balance; color: #ffd65c; text-shadow: 0 2px 18px rgba(0, 0, 0, .45); overflow-wrap: anywhere; }
  .sn-score { display: grid; grid-template-columns: minmax(0, 1fr); gap: clamp(10px, 2.4cqh, 26px); min-width: 0; }
  .sn-table { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: minmax(0, 1fr); gap: var(--gap); }
  .sn-row {
    display: flex; align-items: center; gap: clamp(6px, 1.1cqi, 18px); height: var(--row); box-sizing: border-box; padding: 0 clamp(10px, 1.4cqi, 24px); border-radius: calc(var(--row) * .3);
    font-size: calc(var(--row) * .43); font-weight: 700; background: rgba(255, 255, 255, .13); box-shadow: inset 0 0 0 1px rgba(255, 255, 255, .12);
  }
  .sn-row.first { color: #2a1500; background: ${SERIES_GOLD}; box-shadow: 0 6px 26px rgba(255, 190, 40, .35); }
  .sn-row.gone { opacity: .62; }
  .over .sn-row:not(.first) { background: rgba(78, 47, 122, .86); }
  .sn-place { min-width: 1.1em; font-weight: 900; font-variant-numeric: tabular-nums; }
  .sn-name { flex: 1 1 2em; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: calc(var(--fit, 1) * 1em); line-height: 1.2; }
  .sn-name small { font-size: .6em; font-weight: 500; }
  .sn-name .was { display: block; line-height: 1; }
  .sn-games { flex: none; display: flex; gap: .22em; font-size: min(var(--row) * .3, 15.5cqi / var(--games)); }
  .sn-games i {
    display: grid; place-items: center; width: 1.75em; height: 1.75em; border-radius: .42em; font-style: normal; font-weight: 800; font-variant-numeric: tabular-nums;
    color: #fff; background: rgba(0, 0, 0, .3);
  }
  .sn-games .p1 { color: #2a1500; background: #ffc93c; }
  .sn-games .p2 { color: #14202c; background: #cfd9e4; }
  .sn-games .p3 { color: #fff; background: #a8561f; }
  .sn-games .open { background: none; box-shadow: inset 0 0 0 2px rgba(255, 255, 255, .35); }
  .sn-games .open.twice { box-shadow: inset 0 0 0 2px #ffc93c; }
  .sn-games .out { background: none; box-shadow: inset 0 0 0 1px rgba(255, 255, 255, .15); }
  .sn-row.first .sn-games i { box-shadow: inset 0 0 0 1px rgba(42, 21, 0, .35); }
  .sn-row.first .sn-games .open { box-shadow: inset 0 0 0 2px rgba(42, 21, 0, .4); }
  /* What the games brought below the names, once a name lacks the room beside it, see series-night.js. */
  .below .sn-row { display: grid; grid-template-columns: auto auto minmax(0, 1fr) auto auto; grid-template-rows: auto auto; align-content: center; row-gap: calc(var(--row) * .04); height: auto; min-height: var(--row); padding-block: 2px; }
  .below .sn-row > :not(.sn-name, .sn-games) { grid-row: 1 / 3; align-self: center; }
  .below :is(.sn-name, .sn-games) { grid-column: 3; }
  .below .sn-gain { grid-column: 4; }
  .below .sn-points { grid-column: 5; }
  .below .sn-games { grid-row: 2; font-size: max(9px, var(--row) * .2); }
  .below .sn-name.long { display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; white-space: normal; overflow-wrap: anywhere; font-size: max(11px, var(--row) * .27); line-height: 1.05; }
  .sn-gain { flex: none; min-width: 1.7em; text-align: end; font-weight: 900; color: #7dff9b; }
  .sn-row.first .sn-gain { color: #0d5c25; }
  .sn-points { flex: none; display: grid; min-width: 1.5em; justify-items: end; font-size: 1.3em; font-weight: 900; font-variant-numeric: tabular-nums; }
  .sn-points > :not(.visually-hidden) { grid-area: 1 / 1; }
  .sn-old { opacity: 0; }
  .sn-label { display: flex; flex-wrap: wrap; justify-content: center; gap: 2px .9em; font-size: clamp(13px, min(1.7cqi, 3cqh), 26px); font-weight: 700; color: #dcc9f7; }
  .sn-next { min-width: 0; display: grid; justify-items: center; gap: clamp(6px, 1.7cqh, 20px); text-align: center; }
  .sn-poster { --picture-size: clamp(64px, min(15cqi, 24cqh), 230px); display: grid; justify-items: center; gap: clamp(4px, 1.2cqh, 14px); }
  .sn-poster .game-picture { box-shadow: 0 0 0 4px rgba(255, 214, 92, .9), 0 10px 40px rgba(0, 0, 0, .5); }
  .sn-poster h3 { font-size: clamp(26px, min(5.4cqi, 9cqh), 88px); font-weight: 900; line-height: 1; overflow-wrap: anywhere; }
  .sn-double { padding: .25em .9em; border-radius: 99px; font-size: clamp(14px, min(1.8cqi, 3.2cqh), 30px); font-weight: 900; color: #2a1500; background: ${SERIES_GOLD}; }
  .sn-begins { font-size: clamp(17px, min(2.5cqi, 4.4cqh), 42px); font-weight: 800; }
  .sn-rule { max-width: 34ch; font-size: clamp(16px, min(2.1cqi, 3.5cqh), 36px); font-weight: 600; line-height: 1.3; text-wrap: balance; color: #f3eafd; }
  .sn-go { display: flex; flex-wrap: wrap; align-items: center; justify-content: center; gap: clamp(8px, 1.4cqi, 22px); }
  .sn-clock { position: relative; flex: none; width: clamp(58px, min(8cqi, 13cqh), 128px); aspect-ratio: 1; display: grid; place-items: center; }
  .sn-clock.waits { display: none; }
  .sn-clock svg { position: absolute; inset: 0; transform: rotate(-90deg); }
  .sn-clock circle { fill: none; stroke: rgba(255, 255, 255, .18); stroke-width: 4; }
  .sn-clock .left { stroke: #ffc93c; stroke-linecap: round; stroke-dasharray: var(--left, 1) 1; transition: stroke-dasharray 1s linear; }
  .sn-clock b { font-size: clamp(22px, min(3.4cqi, 5.6cqh), 56px); font-weight: 900; font-variant-numeric: tabular-nums; }
  .sn-clock.soon b { color: #ffd65c; }
  .sn-buttons { display: flex; flex-wrap: wrap; justify-content: center; gap: 8px; }
  .sn-button {
    min-height: 48px; padding: 0 clamp(16px, 2cqi, 30px); border-radius: 99px; cursor: pointer; touch-action: manipulation; font: inherit; font-size: clamp(15px, 1.7cqi, 22px); font-weight: 800;
    color: #fff; border: 2px solid rgba(255, 255, 255, .45); background: rgba(20, 6, 45, .45);
  }
  .sn-button.go { color: #2a1500; border-color: transparent; background: ${SERIES_GOLD}; }
  .sn-button.quiet { font-weight: 600; border-color: transparent; background: none; text-decoration: underline; text-underline-offset: .25em; }
  .sn-button.cross { display: grid; place-items: center; width: 48px; padding: 0; }
  .cross svg { width: 24px; height: 24px; fill: none; stroke: currentColor; stroke-width: 2.6; stroke-linecap: round; }
  .sn-button.confirm { color: #fff; background: #b3261e; text-decoration: none; }
  .sn-button:focus-visible { outline: 3px solid #fff; outline-offset: 2px; }
  /* A screen without a finger or a pointer has nobody who could tap. */
  @media (pointer: none) { .sn-buttons, .sn-tap { display: none; } }

  /* The end. */
  .series-night.over { grid-template-columns: minmax(0, 1fr); --row: clamp(30px, min(26cqh / var(--rows), 8cqi), 60px); cursor: default; }
  .series-night[data-series] { cursor: pointer; }
  .sn-end { display: grid; justify-items: center; gap: clamp(8px, 2cqh, 24px); min-width: 0; }
  .sn-podium { display: flex; align-items: flex-end; justify-content: center; gap: clamp(6px, 1.2cqi, 20px); width: min(100%, 980px); }
  .sn-step { flex: 1 1 0; min-width: 0; max-width: 320px; display: grid; grid-template-columns: minmax(0, 1fr); }
  .sn-window { position: relative; display: grid; grid-template-columns: minmax(0, 1fr); align-items: end; min-height: clamp(96px, 24cqh, 250px); border-radius: 16px 16px 0 0; overflow: hidden; }
  .sn-who { display: grid; grid-template-columns: minmax(0, 1fr); justify-items: center; gap: 4px; padding: 6px 4px 10px; text-align: center; }
  .sn-star { display: grid; grid-template-columns: minmax(0, 1fr); width: 100%; justify-items: center; gap: clamp(2px, .8cqh, 8px); }
  .sn-star .avatar { width: clamp(44px, min(9cqi, 13cqh), 128px); height: clamp(44px, min(9cqi, 13cqh), 128px); box-shadow: 0 0 0 3px rgba(255, 255, 255, .8); }
  .series-night .sn-star .sn-letter { font-size: clamp(22px, min(4.6cqi, 6.6cqh), 64px); background: #6b2fb3; }
  .sn-star b { max-width: 100%; font-size: calc(var(--fit, 1) * clamp(17px, min(3cqi, 5cqh), 48px)); font-weight: 900; line-height: 1.1; }
  .first .sn-star b { font-size: calc(var(--fit, 1) * clamp(20px, min(3.8cqi, 6.4cqh), 60px)); color: #ffd65c; }
  .series-night .sn-star .long { font-size: clamp(14px, 2.4cqi, 30px); overflow-wrap: anywhere; }
  .sn-sum { font-size: clamp(14px, min(1.7cqi, 3cqh), 26px); font-weight: 700; color: #e9dcfb; }
  .sn-crown { width: clamp(38px, min(7cqi, 9cqh), 92px); fill: #ffc93c; stroke: #fff3b0; stroke-width: 1; margin-bottom: -4px; }
  .sn-crown circle { fill: #e0265e; stroke: none; }
  .sn-block {
    display: grid; place-items: center; height: clamp(44px, 13cqh, 150px); border-radius: 6px 6px 0 0; font-size: clamp(24px, 6.4cqh, 84px); line-height: 1; font-weight: 900; color: rgba(255, 255, 255, .92);
    background: linear-gradient(180deg, #9d5bea, #4f1c97); box-shadow: inset 0 3px 0 rgba(255, 255, 255, .35);
  }
  .first .sn-block { height: clamp(64px, 20cqh, 220px); color: #2a1500; background: ${SERIES_GOLD}; }
  .third .sn-block { height: clamp(34px, 9cqh, 110px); }
  /* A curtain of two halves, in folds, with a hem of gold. */
  .sn-curtain { position: absolute; inset: 0; display: grid; grid-template-columns: 1fr 1fr; border-top: 5px solid #ffc93c; border-radius: inherit; overflow: hidden; }
  .sn-curtain i { background: linear-gradient(0deg, #ffc93c 0 5px, transparent 5px), repeating-linear-gradient(90deg, #6d0518 0, #c4163a 9px, #e63a5a 13px, #a80f2e 19px, #6d0518 26px); }
  .sn-curtain i:first-child { transform-origin: 0 0; }
  .sn-curtain i:last-child { transform-origin: 100% 0; }
  .sn-tap { font-size: clamp(14px, 1.7cqi, 22px); color: #dcc9f7; }
  .sn-all { width: min(100%, 980px); }
  .done .sn-window { min-height: 0; }
  /* On its side, a screen has the steps on the left and the table with the buttons beside them. */
  @media (orientation: landscape) {
    @container (min-width: 700.02px) {
      .series-night.over { --row: clamp(30px, min(46cqh / var(--rows), 7cqi), 84px); }
      .sn-end.done { grid-template-columns: minmax(0, 1.2fr) minmax(0, 1fr); grid-template-rows: auto 1fr auto; column-gap: clamp(14px, 3cqi, 60px); align-items: center; }
      .done > .sn-title { grid-column: 1 / -1; }
      .done > .sn-podium { grid-area: 2 / 1 / span 2 / auto; align-self: end; }
      .done > .sn-all { align-self: end; }
      .done > .sn-buttons { grid-column: 2; }
    }
  }
  .over .sn-gain { display: none; }
  /* Behind the winner, rays that turn. */
  .first.open .sn-window { overflow: visible; }
  .first.open .sn-who { position: relative; }
  .first.open .sn-who::before {
    content: ""; position: absolute; z-index: -1; top: 50%; left: 50%; width: clamp(260px, 42cqi, 620px); aspect-ratio: 1; margin: calc(clamp(260px, 42cqi, 620px) / -2) 0 0 calc(clamp(260px, 42cqi, 620px) / -2);
    background: repeating-conic-gradient(rgba(255, 214, 92, .3) 0 9deg, transparent 9deg 24deg); -webkit-mask: radial-gradient(circle, #000 12%, transparent 68%); mask: radial-gradient(circle, #000 12%, transparent 68%);
  }
  /* It falls behind all that somebody reads. */
  .sn-paper { position: absolute; inset: 0; z-index: -1; overflow: hidden; pointer-events: none; }
  .sn-paper i { position: absolute; top: -6%; left: calc(var(--x) * 1%); width: clamp(7px, .9cqi, 14px); aspect-ratio: .6; opacity: 0; background: hsl(calc(var(--c) * 68 + 44) 95% 62%); }

  @container (max-width: 700px) {
    .series-night {
      --row: clamp(32px, min(35cqh / var(--rows), 17cqi), 78px);
      grid-template-columns: minmax(0, 1fr); align-content: space-evenly; gap: 16px; padding: 16px 12px;
    }
    .series-night.over { --row: clamp(28px, min(32cqh / var(--rows), 15cqi), 64px); }
    .sn-end { gap: clamp(12px, 3cqh, 28px); }
    .sn-title { font-size: clamp(26px, 9.4cqi, 48px); }
    .sn-row { font-size: max(12px, min(var(--row) * .4, 6cqi)); }
    .sn-next { gap: clamp(6px, 1.9cqh, 18px); }
    .sn-label { font-size: 15px; }
    .sn-poster { --picture-size: clamp(64px, 14cqh, 116px); grid-template-columns: auto auto; align-items: center; text-align: start; column-gap: 16px; }
    .sn-poster .game-picture { grid-row: span 2; }
    .sn-poster h3 { font-size: clamp(28px, 11cqi, 54px); }
    .sn-poster h3:last-child { grid-row: span 2; }
    .sn-poster .sn-double { justify-self: start; align-self: start; }
    .many .sn-poster { --picture-size: clamp(56px, 9cqh, 90px); }
    .many .sn-poster h3 { font-size: clamp(26px, 8.6cqi, 44px); }
    .many .sn-title { font-size: clamp(22px, 7.4cqi, 40px); }
    .series-night.many { gap: 10px; padding-block: 12px; }
    .sn-begins { font-size: clamp(18px, 5.6cqi, 28px); }
    .sn-rule { font-size: clamp(16px, min(5cqi, 2.8cqh), 23px); }
    .sn-window { min-height: clamp(96px, 36cqh, 380px); }
    .sn-block { height: clamp(44px, 15cqh, 150px); }
    .first .sn-block { height: clamp(64px, 24cqh, 240px); }
    .third .sn-block { height: clamp(34px, 9.5cqh, 100px); }
    .done .sn-window { min-height: 0; }
    .done .sn-block { height: clamp(40px, 10cqh, 150px); }
    .done .first .sn-block { height: clamp(56px, 16cqh, 220px); }
    .done .third .sn-block { height: clamp(34px, 7cqh, 100px); }
    .many .done .first .sn-block { height: clamp(48px, 12.6cqh, 180px); }
    .many .done { gap: 12px; }
  }
  /* The three buttons of the end stand beside each other. */
  @container (max-width: 480px) {
    .done .sn-buttons { gap: 6px; }
    .done .sn-button:not(.cross) { padding-inline: 8px; }
  }
  @container (max-width: 700px) and (max-height: 600px) {
    .series-night:not(.over) { gap: 8px; padding-block: 10px; --row: clamp(30px, min(32cqh / var(--rows), 17cqi), 78px); }
    .series-night:not(.over) .sn-title { font-size: 27px; }
    .sn-score { gap: 8px; }
    .sn-next { gap: 5px; }
    .sn-poster { --picture-size: 58px; }
    .sn-poster h3 { font-size: 30px; }
    .sn-rule { max-width: none; line-height: 1.22; }
    .series-night.over { padding-block: 10px; --row: clamp(26px, min(28cqh / var(--rows), 15cqi), 64px); }
    .sn-end { gap: 10px; }
    .over .sn-title { font-size: 27px; }
    .done .sn-star .avatar { width: 44px; height: 44px; }
    .done .first .sn-block { height: 13cqh; }
  }
  /* Upright and large, as a TV that hangs upright: the next game comes first, where everybody looks, and the table has the whole width. */
  @media (orientation: portrait) {
    @container (min-width: 700.02px) {
      .series-night:not(.over) { grid-template-columns: minmax(0, 1fr); align-content: space-evenly; --row: clamp(44px, min(25cqh / var(--rows) + 1.3cqh, 13cqi), 150px); }
      .series-night:not(.over) > .sn-next { order: -1; }
      .series-night:not(.over) .sn-poster { --picture-size: clamp(120px, min(26cqi, 13.4cqh), 320px); }
      .series-night:not(.over) .sn-poster h3 { font-size: clamp(44px, min(10cqi, 5.6cqh), 130px); }
      .series-night:not(.over) .sn-title { font-size: clamp(34px, min(7cqi, 4cqh), 96px); }
      .series-night:not(.over) .sn-begins { font-size: clamp(24px, 4.4cqi, 60px); }
      .series-night:not(.over) .sn-rule { font-size: clamp(22px, min(3.9cqi, 2.3cqh), 54px); }
      .series-night.many:not(.over) .sn-poster { grid-template-columns: auto auto; align-items: center; text-align: start; column-gap: 4cqi; }
      .many:not(.over) .sn-poster .game-picture { grid-row: span 2; }
      .many:not(.over) .sn-poster h3:last-child { grid-row: span 2; }
      .many:not(.over) .sn-poster .sn-double { justify-self: start; align-self: start; }
      .many:not(.over) .sn-rule { max-width: 44ch; }
      .series-night:not(.over) .sn-label { font-size: clamp(18px, 3cqi, 40px); }
      .series-night:not(.over) .sn-double { font-size: clamp(20px, 3.2cqi, 44px); }
      .sn-button { min-height: clamp(56px, 7cqi, 84px); padding-inline: 1.3em; font-size: clamp(20px, 3cqi, 36px); }
      .sn-button.cross { width: clamp(56px, 7cqi, 84px); padding: 0; }
      .cross svg { width: 50%; height: auto; }
      .sn-tap { font-size: clamp(18px, 2.6cqi, 32px); }
      .sn-lights i { opacity: .4; }
      .sn-clock { width: clamp(80px, min(13cqi, 7.4cqh), 180px); }
      .sn-clock b { font-size: clamp(32px, min(6cqi, 3.4cqh), 84px); }
      .over .sn-star b { font-size: calc(var(--fit, 1) * clamp(24px, 4.4cqi, 60px)); }
      .over .first .sn-star b { font-size: calc(var(--fit, 1) * clamp(30px, 6cqi, 84px)); }
      .over .sn-sum { font-size: clamp(18px, 2.6cqi, 36px); }
      .over .sn-crown { width: clamp(70px, min(13cqi, 7cqh), 170px); }
      .series-night.over { align-content: space-evenly; --row: clamp(40px, min(34cqh / var(--rows), 12cqi), 140px); }
      .over .sn-end { gap: clamp(20px, 3.4cqh, 80px); }
      .over .sn-end.done { gap: clamp(16px, 2.2cqh, 80px); }
      .over .sn-podium { width: 100%; }
      .over .sn-step { max-width: none; }
      .over .sn-window { min-height: clamp(120px, 31cqh, 640px); }
      .over .done .sn-window { min-height: 0; }
      .over .sn-star .sn-letter { font-size: min(8cqi, 4.6cqh); }
      .over .sn-block { height: clamp(80px, 13cqh, 280px); }
      .over .first .sn-block { height: clamp(120px, 21cqh, 440px); }
      .over .third .sn-block { height: clamp(60px, 8cqh, 180px); }
      .over .done .sn-block { height: clamp(70px, 8.6cqh, 240px); }
      .over .done .first .sn-block { height: clamp(100px, 13cqh, 380px); }
      .over .done .third .sn-block { height: clamp(56px, 6cqh, 160px); }
      .over .sn-title { font-size: clamp(38px, min(8.4cqi, 4.8cqh), 110px); }
      .over .sn-star .avatar { width: clamp(80px, min(15cqi, 8.6cqh), 190px); height: clamp(80px, min(15cqi, 8.6cqh), 190px); }
    }
  }
  @media (orientation: portrait) {
    @container (min-width: 700.02px) and (max-height: 1400px) {
      .series-night.over.many { --row: clamp(36px, min(28cqh / var(--rows), 12cqi), 140px); }
    }
  }
  /* A phone on its side has no height for a rule. */
  @media (max-height: 500px) and (orientation: landscape) {
    .series-night { padding: 10px 14px; gap: 14px; --gap: 4px; --row: clamp(20px, calc((100cqh - 62px) / var(--rows) - 4px), 44px); }
    .series-night.over { --row: clamp(20px, calc((100cqh - 66px) / var(--rows) - 4px), 44px); }
    .sn-score { gap: 8px; }
    .sn-row { font-size: max(12px, var(--row) * .5); }
    .done > .sn-podium { grid-area: 2 / 1; }
    .done > .sn-all { grid-area: 2 / 2 / span 2 / auto; align-self: center; }
    .done > .sn-buttons { grid-area: 3 / 1; }
    .sn-window { min-height: 76px; }
    .sn-block { height: 34px; }
    .first .sn-block { height: 54px; }
    .third .sn-block { height: 24px; }
    .second .sn-block { font-size: 22px; }
    .third .sn-block { font-size: 18px; }
    .sn-tap { display: none; }
    .sn-rule { display: none; }
    .sn-poster { --picture-size: 54px; grid-template-columns: auto auto; align-items: center; column-gap: 12px; }
    .sn-poster .game-picture { grid-row: span 2; }
  }

  @media (prefers-reduced-motion: no-preference) {
    .bill[aria-pressed="true"]::before { animation: sn-bulbs .9s ease-in-out infinite alternate; }
    .series-night:not(.settled, .over) .sn-row { animation: sn-come .45s ease-out calc(var(--at) * 70ms) both, sn-move .8s cubic-bezier(.3, 1.25, .5, 1) 2.7s backwards; }
    .series-night:not(.settled, .over) .sn-gain { animation: sn-land .5s cubic-bezier(.2, 1.7, .4, 1) calc(.9s + var(--at) * .18s) both; }
    .series-night:not(.settled, .over) .sn-old { animation: sn-off .25s linear calc(1.5s + var(--at) * .18s) both; }
    .series-night:not(.settled, .over) .sn-new { animation: sn-pop .4s ease-out calc(1.5s + var(--at) * .18s) both; }
    .series-night:not(.settled, .over) :is(.sn-place, .sn-score > .sn-title) { animation: sn-come .5s ease-out 3.2s backwards; }
    .first.open .sn-who::before { animation: sn-turn 40s linear infinite; }
    .sn-clock.soon b { animation: sn-beat 1s ease-in-out infinite; }
    .sn-step.fresh .sn-curtain i { animation: sn-open 1.1s cubic-bezier(.6, 0, .3, 1) both; }
    .sn-step.fresh .sn-star { animation: sn-rise .7s cubic-bezier(.2, 1.5, .4, 1) .45s both; }
    .sn-step.fresh .sn-crown { animation: sn-drop .7s cubic-bezier(.3, 1.6, .5, 1) .9s both; }
    .sn-step:not(.open) .sn-curtain i { animation: sn-stir 2.6s ease-in-out infinite alternate; }
    .sn-paper i { animation: sn-fall calc(var(--slow) * 1s) linear calc(var(--late) * 1s + .5s) 2 both; }
  }
  @media (prefers-reduced-motion: reduce) {
    .sn-lights i { animation: none; }
    .sn-step.fresh .sn-curtain, .sn-paper { display: none; }
    .sn-clock .left { transition: none; }
  }
  @keyframes sn-bulbs { to { opacity: .62; } }
  @keyframes sn-turn { to { transform: rotate(1turn); } }
  @keyframes sn-come { from { opacity: 0; } }
  @keyframes sn-move { from { transform: translateY(calc(var(--from) * (100% + var(--gap)))); } }
  @keyframes sn-land { from { opacity: 0; transform: translateX(120%) scale(1.8); } }
  @keyframes sn-off { from { opacity: 1; } to { opacity: 0; } }
  @keyframes sn-pop { from { opacity: 0; transform: scale(1.9); } }
  @keyframes sn-beat { 40% { transform: scale(1.22); } }
  @keyframes sn-open { to { transform: scaleX(.04); } }
  @keyframes sn-rise { from { opacity: 0; transform: translateY(45%) scale(.7); } }
  @keyframes sn-drop { from { opacity: 0; transform: translateY(-160%) rotate(-24deg); } }
  @keyframes sn-stir { to { transform: scaleX(.985); } }
  @keyframes sn-fall { 0% { opacity: 1; transform: translateY(0); } 85% { opacity: 1; } 100% { opacity: 0; transform: translateY(118cqh) rotate(calc(var(--turn) * 220deg)); } }
`;
