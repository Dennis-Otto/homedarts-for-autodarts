/*
 * The photos of the players, see photos.py. The players' attribute has a token for each of them, and this page fetches
 * the photo with the login of its user, once and only when it shows. So a card, and a skin with it, gets the address of
 * a picture that this page alone can open.
 */

const TOKEN = /^[\w-]{22}$/;
// How long a photo that couldn't be fetched waits for another try, in milliseconds.
const PHOTO_REST = 60_000;
// The photos that come within this time are drawn at once, in milliseconds.
const TOGETHER = 40;

// A photo is there now, or won't come, for every card on the page.
export const PHOTO_CAME = "homedarts-photo";

// The photos of this page by their tokens: the address, null while it is on its way and "" where there is none.
const photos = new Map();
let telling = null;

const tellCards = () => {
  telling ??= setTimeout(() => {
    telling = null;
    window.dispatchEvent(new CustomEvent(PHOTO_CAME));
  }, TOGETHER);
};

async function fetched(hass, token) {
  const answer = await hass.fetchWithAuth(`/api/homedarts/photo/${token}`);
  if (!answer.ok) throw new Error("No photo");
  return URL.createObjectURL(await answer.blob());
}

function photo(hass, token) {
  const known = photos.get(token);
  if (known && Date.now() < known.until) return known;
  const one = { url: known?.url ?? null, until: Infinity };
  photos.set(token, one);
  one.ready = fetched(hass, token)
    .catch(() => {
      one.until = Date.now() + PHOTO_REST;
      return "";
    })
    .then((url) => {
      if (one.url !== url) tellCards();
      return (one.url = url);
    });
  return one;
}

// The address of a photo, which begins to load with the first question.
export const photoUrl = (hass, token) => (TOKEN.test(token) ? photo(hass, token).url : "");

// The same once it is there.
export const photoReady = async (hass, token) => (TOKEN.test(token) ? photo(hass, token).ready : "");

// The tokens of the photos by the names of the players, or null where the integration has none yet.
export function photoTokens(profiles) {
  const tokens = profiles?.attributes?.photos;
  return tokens && typeof tokens === "object" ? tokens : null;
}
