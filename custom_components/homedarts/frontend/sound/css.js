/* What the page "Sound & show" looks like: beside the game on a tablet, over it on a phone. */

export const SHEET_CSS = `
  :host { font-size: 16px; line-height: 1.35; }
  dialog {
    position: fixed; inset: 0 0 0 auto; width: 470px; max-width: 100%; height: 100%; max-height: 100%; box-sizing: border-box; margin: 0; padding: 0; border: 0;
    color: var(--ad-text); background: linear-gradient(var(--ad-own-tile, transparent), var(--ad-own-tile, transparent)), var(--ad-own-background, var(--card-background-color, #fff)); box-shadow: -8px 0 32px rgba(0, 0, 0, 0.35); overflow-y: auto; overscroll-behavior: contain; outline: none;
  }
  dialog.wide { width: 980px; }
  dialog::backdrop { background: rgba(0, 0, 0, 0.25); }
  .bar {
    position: sticky; top: 0; z-index: 2; display: flex; align-items: center; gap: 4px; min-height: 48px; background: inherit; border-bottom: 1px solid var(--ad-line, rgba(127, 127, 127, 0.4));
    padding: calc(8px + env(safe-area-inset-top, 0px)) calc(8px + env(safe-area-inset-right, 0px)) 8px 16px;
  }
  .bar h2 { flex: 1; margin: 0; font-size: 20px; line-height: 1.2; font-weight: 700; }
  .bar h2 small { display: block; font-size: 13px; }
  .round { flex: none; width: 48px; height: 48px; padding: 0; border: 0; border-radius: 50%; background: none; font-size: 22px; }
  .round.back { margin: 0 6px 0 -8px; font-size: 38px; line-height: 1; }
  .page { display: grid; gap: 20px; padding: 16px calc(16px + env(safe-area-inset-right, 0px)) calc(24px + env(safe-area-inset-bottom, 0px)) 16px; }
  .page:empty + .own { margin-top: 16px; }
  .own:not(:empty) { padding: 0 calc(16px + env(safe-area-inset-right, 0px)) calc(24px + env(safe-area-inset-bottom, 0px)) 16px; }
  .page:empty { display: none; }
  section { display: grid; gap: 10px; min-width: 0; }
  h3 { margin: 0; font-size: 15px; font-weight: 700; }
  small, .words { font-size: 13px; font-weight: 400; line-height: 1.35; color: var(--ad-muted-text); }
  p { margin: 0; }
  button { font: inherit; color: inherit; cursor: pointer; touch-action: manipulation; }
  button:disabled { cursor: default; }
  button:focus-visible, label:focus-within { outline: 2px solid var(--ad-accent); outline-offset: 2px; }
  .big { min-height: 60px; min-width: 0; padding: 0 12px; border-radius: 16px; border: 2px solid var(--ad-line, rgba(127, 127, 127, 0.4)); background: none; font-weight: 700; }
  .big[aria-pressed="true"], .where [aria-pressed="true"] { color: #fff; background: var(--ad-accent-fill); border-color: var(--ad-accent-fill); }
  .big[aria-pressed="true"] small { color: #fff; }
  .now { display: grid; grid-template-columns: minmax(0, 1fr) 60px 60px; gap: 8px; }
  .now .step { padding: 0; font-size: 26px; }
  .level { display: flex; align-items: center; gap: 10px; }
  .level progress { flex: 1; min-width: 0; height: 8px; accent-color: var(--ad-accent); }
  .moods { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }
  .mood { min-height: 86px; padding: 10px 12px; text-align: left; }
  .mood b, .mood small { display: block; }
  .mood b { font-size: 17px; }
  .mood:disabled:not(.shut), .mood.shut b { opacity: 0.55; }
  /* The fifth has a row of its own. */
  .mood:last-child:nth-child(odd) { grid-column: 1 / -1; min-height: 72px; }
  .ask { display: grid; gap: 10px; }
  .rows { border: 1px solid var(--ad-line, rgba(127, 127, 127, 0.4)); border-radius: 16px; overflow: hidden; }
  .row { width: 100%; min-height: 60px; display: grid; grid-template-columns: 30px minmax(0, 1fr) auto; gap: 10px; align-items: center; padding: 8px 14px; border: 0; background: none; text-align: left; }
  .row + .row { border-top: 1px solid var(--ad-line, rgba(127, 127, 127, 0.4)); }
  .row b, .row small { display: block; overflow-wrap: anywhere; }
  .where { display: grid; grid-template-columns: 1fr 1fr; gap: 4px; padding: 4px; border-radius: 28px; background: color-mix(in srgb, var(--ad-text) 8%, transparent); }
  .where button { min-height: 44px; border: 0; border-radius: 24px; background: none; font-weight: 700; }
  .choice { display: flex; align-items: center; gap: 12px; min-height: 48px; cursor: pointer; }
  .choice span { flex: 1; min-width: 0; }
  .choice small { display: block; }
  .choice input { flex: none; width: 22px; height: 22px; margin: 0; accent-color: var(--ad-accent); }
  .switch { justify-content: space-between; }
  .pill { justify-self: start; min-height: 44px; padding: 8px 16px; border-radius: 24px; border: 2px solid var(--ad-line, rgba(127, 127, 127, 0.4)); background: none; font-weight: 700; }
  a.pill { box-sizing: border-box; display: inline-flex; align-items: center; align-self: start; color: inherit; text-decoration: none; }
  .pill.end { justify-self: center; border-color: var(--ad-accent); }
  .looks { grid-template-columns: repeat(auto-fill, minmax(min(100%, 280px), 1fr)); }
  /* One tile with settings is far higher than the others, which keep their own height beside it. */
  .looks.set { align-items: start; }
  /* The words of a skin can be of any length, also one alone. */
  .look { display: flex; flex-direction: column; gap: 8px; min-width: 0; padding: 12px; overflow-wrap: anywhere; border: 2px solid var(--ad-line, rgba(127, 127, 127, 0.4)); border-radius: 16px; }
  .look > .pill { margin-top: auto; align-self: flex-start; }
  .look.chosen { border-color: var(--ad-accent); }
  .look b { min-width: 0; }
  .look img, .look .plain { display: grid; grid-template-columns: minmax(0, 1fr); place-items: center; width: 100%; aspect-ratio: 16 / 9; object-fit: cover; border-radius: 10px; color: #fff; background: linear-gradient(135deg, #22384f, #101820); font-size: 22px; font-weight: 700; text-align: center; }
  .settings { display: grid; gap: 4px; padding-top: 6px; border-top: 1px solid var(--ad-line, rgba(127, 127, 127, 0.4)); }
  .setting { display: grid; gap: 4px; padding: 4px 0; }
  .setting > span { display: flex; justify-content: space-between; gap: 12px; }
  .setting output { flex: none; font-variant-numeric: tabular-nums; }
  .setting :is(select, input) { box-sizing: border-box; width: 100%; min-width: 0; height: 44px; margin: 0; font: inherit; color: inherit; accent-color: var(--ad-accent); }
  .setting :is(select, input[type="text"]) { padding: 0 10px; border: 1px solid var(--ad-line, rgba(127, 127, 127, 0.4)); border-radius: 12px; background: var(--ad-ground); }
  .setting input[type="color"] { padding: 4px; border: 1px solid var(--ad-line, rgba(127, 127, 127, 0.4)); border-radius: 12px; background: none; }
  /* The house rules: what happens, what somebody has to do then, and the buttons for it, each as large as a finger. */
  .events { display: grid; grid-template-columns: repeat(auto-fill, minmax(140px, 1fr)); gap: 8px; }
  .event { display: grid; grid-template-columns: auto minmax(0, 1fr); gap: 8px; align-items: center; min-height: 64px; padding: 8px 10px; font-size: 14px; text-align: start; overflow-wrap: anywhere; }
  .icon { font-size: 22px; }
  .rule { display: grid; gap: 8px; min-width: 0; padding: 6px 12px 12px; border: 2px solid var(--ad-line, rgba(127, 127, 127, 0.4)); border-radius: 16px; overflow-wrap: anywhere; }
  .rule.fresh { border-color: var(--ad-accent); }
  .rule.off > :not(.switch):not(.tools) { opacity: 0.55; }
  .rule .switch > .icon { flex: none; }
  .rule bdi, .sentence bdi { padding: 0 0.35em; border-radius: 0.5em; font-weight: 700; background: color-mix(in srgb, var(--ad-accent) 18%, transparent); }
  .rule.offer { grid-template-columns: minmax(0, 1fr) auto; align-items: center; gap: 0; padding: 0 8px 0 0; }
  .offer .row { min-height: 68px; padding: 8px 10px; border-radius: 14px; }
  .plus { font-size: 26px; font-weight: 700; color: var(--ad-accent-text); }
  .tools { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
  .rule > .tools { gap: 0; }
  .rule > .tools > .pill { margin-inline-end: auto; padding: 8px 10px; }
  .tool { flex: none; width: 44px; height: 48px; padding: 0; border: 0; border-radius: 50%; background: none; font-size: 20px; }
  .tool svg, .pill svg { width: 1.2em; height: 1.2em; vertical-align: -0.2em; }
  .pill.main { color: #fff; border-color: var(--ad-accent-fill); background: var(--ad-accent-fill); }
  .pill.sure { color: #fff; border-color: #b3261e; background: #b3261e; }
  .row.chosen { border: 2px solid var(--ad-accent); border-radius: 16px; }
  .sentence { min-height: 56px; padding: 10px 14px; border: 2px solid var(--ad-line, rgba(127, 127, 127, 0.4)); border-radius: 16px; background: none; text-align: start; overflow-wrap: anywhere; }
  .sentence[aria-pressed="true"] { border-color: var(--ad-accent); background: color-mix(in srgb, var(--ad-accent) 14%, transparent); }
  textarea { box-sizing: border-box; width: 100%; min-width: 0; padding: 10px 12px; border: 1px solid var(--ad-line, rgba(127, 127, 127, 0.4)); border-radius: 12px; font: inherit; color: inherit; background: var(--ad-ground); resize: vertical; }
  .setting input[type="number"] { padding: 0 10px; border: 1px solid var(--ad-line, rgba(127, 127, 127, 0.4)); border-radius: 12px; background: var(--ad-ground); }
  .tally { flex: 1; min-width: 0; }
  /* The last tap of a new rule is always in reach. */
  .done { position: sticky; bottom: 0; z-index: 1; display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin: 0 -16px; padding: 10px 16px calc(10px + env(safe-area-inset-bottom, 0px)); background: var(--card-background-color, #fff); border-top: 1px solid var(--ad-line, rgba(127, 127, 127, 0.4)); }
  .done .big { padding: 6px 8px; overflow-wrap: anywhere; }
  .done .big:disabled { opacity: 0.55; }
  .big.main { color: #fff; background: var(--ad-accent-fill); border-color: var(--ad-accent-fill); }
  .run::before { content: ""; display: inline-block; width: 10px; height: 10px; margin-right: 6px; border-radius: 50%; background: var(--run); }
  .error { padding: 10px 14px; border-radius: 12px; border: 2px solid var(--error-color, #db4437); }
  .note { padding: 10px 14px; border-radius: 12px; background: color-mix(in srgb, var(--ad-accent) 14%, transparent); }
  /* The standard look, in the colors that this Home Assistant has right now. */
  .drawn { display: block; width: 100%; box-sizing: border-box; border: 1px solid var(--ad-line, rgba(127, 127, 127, 0.4)); border-radius: 10px; font-weight: 700; text-anchor: middle; background: var(--card-background-color, #fff); }
  .drawn text { fill: var(--ad-text); }
  .drawn .at { fill: color-mix(in srgb, var(--ad-accent) 14%, transparent); stroke: var(--ad-accent); stroke-width: 3; }
  .drawn .tile { fill: var(--ad-hover); }
  .drawn .line { fill: none; stroke: var(--ad-accent); stroke-width: 2; }
  .drawn .accent { fill: var(--ad-accent-text); }
  .drawn .muted { fill: var(--ad-muted-text); font-weight: 400; }
  /* A tap anywhere ends it: nobody enters a dart into a game that is only an example. */
  .shield { position: fixed; inset: 0; z-index: 9; }
  .trying { position: absolute; bottom: calc(12px + env(safe-area-inset-bottom, 0px)); left: 50%; transform: translate(-50%, 0); box-sizing: border-box; max-width: calc(100% - 16px); padding: 5px 14px; overflow: hidden; text-overflow: ellipsis; border: 2px solid #fff; border-radius: 20px; color: #fff; background: #101820; font-size: 15px; font-weight: 700; white-space: nowrap; }
  .trying.free { bottom: auto; transform: translate(-50%, -50%); }
  [hidden] { display: none !important; }
  @media (max-width: 480px) { dialog { width: 100%; } }
`;
