/* What the page with the report of the evening looks like: a sheet of paper over the card, on a phone the whole screen. */

export const PAPER_CSS = `
  :host { font-size: 16px; line-height: 1.45; }
  dialog {
    width: min(680px, 100%); max-width: 100%; max-height: min(100%, 860px); box-sizing: border-box; margin: auto; padding: 0; border: 0; border-radius: 20px; overflow-y: auto; overscroll-behavior: contain; outline: none;
    color: var(--ad-text); background: linear-gradient(var(--ad-own-tile, transparent), var(--ad-own-tile, transparent)), var(--ad-own-background, var(--card-background-color, #fff)); box-shadow: 0 8px 40px rgba(0, 0, 0, 0.4);
  }
  dialog::backdrop { background: rgba(0, 0, 0, 0.45); }
  .bar {
    position: sticky; top: 0; z-index: 2; display: flex; align-items: center; gap: 8px; min-height: 48px; background: inherit; border-bottom: 1px solid var(--ad-line, rgba(127, 127, 127, 0.4));
    padding: calc(8px + env(safe-area-inset-top, 0px)) calc(8px + env(safe-area-inset-right, 0px)) 8px 20px;
  }
  .bar h2 { flex: 1; margin: 0; font-size: 18px; line-height: 1.2; font-weight: 700; }
  .bar small { display: block; font-size: 13px; font-weight: 400; color: var(--ad-muted-text); }
  .round { flex: none; width: 48px; height: 48px; padding: 0; border: 0; border-radius: 50%; background: none; font-size: 22px; }
  .page { display: grid; gap: 20px; padding: 20px calc(20px + env(safe-area-inset-right, 0px)) calc(24px + env(safe-area-inset-bottom, 0px)) 20px; }
  .paper { display: grid; gap: 14px; min-width: 0; overflow-wrap: anywhere; }
  .paper > * { margin: 0; }
  .paper h3 { font-size: clamp(22px, 5vw, 30px); line-height: 1.2; font-weight: 800; }
  .paper p { font-size: 17px; }
  .paper .aside { font-size: 14px; color: var(--ad-muted-text); }
  .paper blockquote { padding: 2px 0 2px 14px; border-left: 4px solid var(--ad-accent); font-size: 17px; font-style: italic; }
  .words, small { font-size: 13px; line-height: 1.4; color: var(--ad-muted-text); }
  .words { margin: 0; }
  .error { margin: 0; color: var(--ad-error-text); }
  button { font: inherit; color: inherit; cursor: pointer; touch-action: manipulation; }
  button:disabled { cursor: default; opacity: 0.6; }
  button:focus-visible, summary:focus-visible { outline: 2px solid var(--ad-accent); outline-offset: 2px; }
  .pill { justify-self: start; min-height: 48px; padding: 8px 20px; border-radius: 24px; border: 2px solid var(--ad-accent); background: none; font-weight: 700; }
  .player, .ask { display: grid; gap: 8px; }
  .buttons { display: flex; flex-wrap: wrap; gap: 8px; }
  .ask { padding: 12px 16px; border-radius: 16px; border: 1px solid var(--ad-line, rgba(127, 127, 127, 0.4)); }
  .ask p { margin: 0; }
  .player .pill { display: inline-flex; align-items: center; gap: 12px; color: var(--ad-accent-text); }
  .player .pill:not(.plain)::before { content: ""; border-left: 14px solid currentColor; border-block: 9px solid transparent; }
  .player .pill:not(.plain)[data-do="stop"]::before { width: 14px; height: 14px; border: 0; background: currentColor; }
  .player [hidden] { display: none; }
  .earlier { display: grid; gap: 4px; border-top: 1px solid var(--ad-line, rgba(127, 127, 127, 0.4)); padding-top: 12px; }
  .earlier h3 { margin: 0; font-size: 15px; font-weight: 700; }
  summary { min-height: 44px; padding: 10px 0; box-sizing: border-box; cursor: pointer; font-weight: 600; }
  details .paper { padding: 4px 0 16px; }
  details .player { padding-bottom: 10px; }
  @media (max-width: 700px) {
    dialog { width: 100%; height: 100%; max-height: 100%; border-radius: 0; }
  }
`;
