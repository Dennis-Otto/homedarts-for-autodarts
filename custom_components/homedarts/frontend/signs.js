/*
 * The signs that the cards draw themselves, in the color of the words beside them. An iPhone draws
 * many a character as a colored picture instead, such as the triangle of a sample in a blue box. A
 * sign inside a sentence stays a character with U+FE0E behind it, which asks for the plain one.
 */

const CONE = '<path d="M3 9.5v5h3.5l5 4.5V5l-5 4.5Z" fill="currentColor"/>';
const SIGNS = {
  play: '<path d="M7 4.5v15l12-7.5Z" fill="currentColor"/>',
  speaker: `${CONE}<path d="M15 15.5a4.5 4.5 0 0 0 0-7M18 18.5a9 9 0 0 0 0-13"/>`,
  muted: `${CONE}<path d="M15.5 9.5l5 5M20.5 9.5l-5 5"/>`,
  music: '<path d="M9 17.5V6l11-2.5V15"/><circle cx="6" cy="17.5" r="3" fill="currentColor"/><circle cx="17" cy="15" r="3" fill="currentColor"/>',
  dislike:
    '<path d="M7 3.5h9.2a2 2 0 0 1 1.9 1.4l2 6.4a1.8 1.8 0 0 1-1.7 2.2H14l.8 4.6a2 2 0 0 1-3.7 1.4L7 13.5ZM7 3.5H3.5v10H7"/>',
  menu: '<path d="M4 6.5h16M4 12h16M4 17.5h16"/>',
  bin: '<path d="M4 6.5h16M9 6.5V4h6v2.5M6 6.5l1 13.5h10l1-13.5M10 10.5v6M14 10.5v6"/>',
};

export const sign = (name) =>
  `<svg data-sign="${name}" viewBox="0 0 24 24" width="1em" height="1em" style="vertical-align: -.125em" aria-hidden="true" ` +
  `fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" stroke-linecap="round">${SIGNS[name]}</svg>`;
