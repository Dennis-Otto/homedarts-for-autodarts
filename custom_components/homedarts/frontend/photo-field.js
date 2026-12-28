/*
 * The photo of a player in the dialog of the nickname. Whoever stands at the board chooses a file, for which a phone
 * offers its camera, or takes the photo here, which browsers allow under https alone. They move the face into a circle,
 * and the page draws that square anew: small, turned the right way and without what a file knows besides, such as the
 * place. The integration trusts none of it, see photos.py.
 */

import { nameKey } from "./entities.js";
import { photoReady, photoTokens } from "./photos.js";
import { escapeHtml, fill, translate } from "./texts.js";

// The sides of a photo in pixels, and how far somebody can go into the picture.
export const PHOTO_SIDE = 400;
const MOST_ZOOM = 3;
// The short side of what is moved around: a camera's picture is far larger, and an old tablet slow with it.
const WORKING_SIDE = 1000;
// How far an arrow key moves it, in pixels of the photo.
const PHOTO_STEP = 16;
const PHOTO_ARROWS = { ArrowLeft: [-PHOTO_STEP, 0], ArrowRight: [PHOTO_STEP, 0], ArrowUp: [0, -PHOTO_STEP], ArrowDown: [0, PHOTO_STEP] };

export const PHOTO_CSS = `
  .photo { min-width: 0; }
  .photo-now { display: flex; align-items: center; gap: 14px; margin-bottom: 12px; }
  .photo-now img { flex-shrink: 0; width: 112px; height: 112px; border-radius: 50%; object-fit: cover; }
  .photo-ways { display: flex; flex-wrap: wrap; gap: 8px; min-width: 0; }
  .photo-frame { position: relative; width: min(240px, 100%); margin: 0 auto 8px; border-radius: 12px; overflow: hidden; }
  .photo-frame::after { content: ""; position: absolute; inset: 0; border-radius: 50%; box-shadow: 0 0 0 200px rgba(0, 0, 0, .55); pointer-events: none; }
  .photo-frame canvas, .photo-frame video { display: block; width: 100%; height: auto; aspect-ratio: 1; }
  .photo-frame canvas { touch-action: none; cursor: move; }
  .photo-frame canvas:focus-visible { outline: 3px solid var(--ad-accent); outline-offset: -3px; }
  .photo-frame video { object-fit: cover; transform: scaleX(-1); background: #000; }
  .photo-zoom { display: flex; align-items: center; gap: 10px; min-height: 44px; font-size: 14px; }
  .photo-zoom input { flex: 1; min-width: 0; accent-color: var(--ad-accent); }
  .photo-error { color: var(--ad-error-text); }
`;

// Where a picture lies on the square of the photo: it fills it at every zoom, however far somebody moves it.
export function photoPlace({ wide, high, zoom, turns, x, y }) {
  const scale = (PHOTO_SIDE / Math.min(wide, high)) * zoom;
  const [across, down] = turns % 2 ? [high, wide] : [wide, high];
  const within = (at, length) => {
    const room = Math.max(0, (length * scale - PHOTO_SIDE) / 2);
    return Math.min(room, Math.max(-room, at));
  };
  return { scale, x: within(x, across), y: within(y, down) };
}

function drawPhoto(canvas, cut) {
  const { scale, x, y } = photoPlace(cut);
  const context = canvas.getContext("2d");
  context.setTransform(1, 0, 0, 1, 0, 0);
  // Behind a picture that one can look through.
  context.fillStyle = "#fff";
  context.fillRect(0, 0, PHOTO_SIDE, PHOTO_SIDE);
  context.translate(PHOTO_SIDE / 2 + x, PHOTO_SIDE / 2 + y);
  context.rotate((cut.turns * Math.PI) / 2);
  context.scale(scale, scale);
  context.imageSmoothingQuality = "high";
  context.drawImage(cut.source, -cut.wide / 2, -cut.high / 2);
  return { ...cut, x, y };
}

// A picture to begin with, not larger than it has to be.
function begins(image, width, height) {
  if (!width || !height) throw new Error("No picture");
  const scale = Math.min(1, WORKING_SIDE / Math.min(width, height));
  const source = document.createElement("canvas");
  source.width = Math.round(width * scale);
  source.height = Math.round(height * scale);
  source.getContext("2d").drawImage(image, 0, 0, source.width, source.height);
  return { source, wide: source.width, high: source.height, zoom: 1, turns: 0, x: 0, y: 0 };
}

async function readPhoto(file) {
  const address = URL.createObjectURL(file);
  try {
    const image = new Image();
    image.src = address;
    await image.decode();
    return begins(image, image.naturalWidth, image.naturalHeight);
  } finally {
    URL.revokeObjectURL(address);
  }
}

// Why the integration keeps or removes no photo, by the code of its answer.
const PHOTO_REFUSED = { photos_full: "photo_full", photos_locked: "photo_locked" };

// What the dialog needs for the photo of somebody with this name, or null for a guest without one and where the
// integration doesn't know of photos yet.
export function photoWish(card, name) {
  const tokens = photoTokens(card._state("profiles"));
  if (!tokens || !name) return null;
  const [, token = null] = Object.entries(tokens).find(([other]) => nameKey(other) === nameKey(name)) ?? [];
  const change = (photo) =>
    card._hass.callWS({ type: "homedarts/photo", device_id: card._deviceId, name, photo }).catch((error) => {
      const refused = PHOTO_REFUSED[error?.code];
      if (refused) return { refused };
      throw error;
    });
  return { token, change };
}

// The part of the `dialog` about it. `change` takes a photo to the integration, or null to take it away, and gives what
// holds then, null where that didn't work.
export function photoField(card, { dialog, shown, token, change }) {
  const t = (key) => escapeHtml(fill(translate(card._hass, key), { name: shown }));
  const button = (does, key, more = "") => `<button type="button" class="action${more}" data-photo="${does}">${t(key)}</button>`;
  const part = document.createElement("div");
  part.className = "photo";
  part.setAttribute("role", "group");
  part.setAttribute("aria-labelledby", "photo-title");
  // The camera that is open, and the last one that somebody asked for: they may have gone on before it opened.
  let stream = null;
  let asked = null;
  let cut = null;
  const one = (selector) => part.querySelector(selector);

  const close = () => {
    asked = null;
    stream?.getTracks().forEach((track) => track.stop());
    stream = null;
  };
  // The camera ends with the dialog, however that goes, and with the page: a browser may keep one that somebody has left,
  // to show it again as it was.
  const left = () => (stream || asked) && rest();
  const gone = () => {
    close();
    window.removeEventListener("pagehide", left);
  };
  for (const ends of ["close", "leave"]) dialog.addEventListener(ends, gone);
  window.addEventListener("pagehide", left);

  // While somebody cuts a photo, the dialog waits: *Done* would lose it.
  const show = (html, focus) => {
    part.innerHTML = `<h3 id="photo-title">${t("photo")}</h3>${html}<p class="photo-error" role="alert"></p>`;
    for (const other of dialog.querySelectorAll("form > .controls button")) other.disabled = Boolean(cut || stream);
    if (focus) one(focus).focus();
  };
  const says = (key) => (one(".photo-error").textContent = key ? fill(translate(card._hass, key), { name: shown }) : "");

  const rest = (focus) => {
    close();
    cut = null;
    const camera = window.isSecureContext && navigator.mediaDevices?.getUserMedia;
    show(
      `<p class="muted">${t("photo_about")}</p><div class="photo-now">${token ? `<img alt="${t("photo_of")}">` : ""}<div class="photo-ways">` +
        `${button("choose", "photo_choose")}${camera ? button("camera", "photo_camera") : ""}${token ? button("remove", "photo_remove") : ""}` +
        `</div></div><input type="file" accept="image/*" hidden>`,
      focus && '[data-photo="choose"]'
    );
    const image = one("img");
    if (image) photoReady(card._hass, token).then((url) => (image.src = url));
  };

  const draw = () => (cut = drawPhoto(one("canvas"), cut));
  const move = (x, y) => {
    Object.assign(cut, { x: cut.x + x, y: cut.y + y });
    draw();
  };
  const cutting = (begun) => {
    close();
    cut = begun;
    show(
      `<div class="photo-frame"><canvas width="${PHOTO_SIDE}" height="${PHOTO_SIDE}" tabindex="0" role="img" aria-label="${t("photo_move")}"></canvas></div>` +
        `<p class="muted">${t("photo_move")}</p>` +
        `<label class="photo-zoom">${t("photo_zoom")}<input type="range" min="1" max="${MOST_ZOOM}" step="0.02" value="1"></label>` +
        `<div class="photo-ways">${button("use", "photo_use", " primary")}${button("turn", "photo_turn")}${button("cancel", "manage_cancel")}</div>`,
      "canvas"
    );
    draw();
  };

  const does = {
    choose: () => one("input[type=file]").click(),
    cancel: () => rest(true),
    async camera() {
      const turn = (asked = {});
      const opened = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "user", width: { ideal: 1280 }, height: { ideal: 1280 } } }).catch(() => null);
      if (asked !== turn) opened?.getTracks().forEach((track) => track.stop());
      else if (!opened) says("photo_camera_denied");
      else {
        stream = opened;
        show(
          `<div class="photo-frame"><video autoplay playsinline muted></video></div>` +
            `<div class="photo-ways">${button("take", "photo_take", " primary")}${button("cancel", "manage_cancel")}</div>`,
          '[data-photo="take"]'
        );
        // As a property: a video that a page writes as HTML isn't muted, and may not begin.
        Object.assign(one("video"), { muted: true, srcObject: opened });
      }
    },
    take() {
      const video = one("video");
      // The first picture may still be on its way.
      if (video.videoWidth) cutting(begins(video, video.videoWidth, video.videoHeight));
    },
    turn() {
      Object.assign(cut, { turns: (cut.turns + 1) % 4, x: -cut.y, y: cut.x });
      draw();
    },
    async use() {
      says(null);
      await keep(one("canvas").toDataURL("image/jpeg", 0.92).split(",")[1]);
    },
    remove: () => keep(null),
  };
  const keep = async (photo) => {
    const answer = await change(photo);
    if (answer?.refused) says(answer.refused);
    else if (answer) {
      token = answer.photo;
      rest(true);
    }
  };

  part.addEventListener("click", ({ target }) => does[target.closest("[data-photo]")?.dataset.photo]?.());
  part.addEventListener("change", async ({ target }) => {
    if (target.type !== "file" || !target.files.length) return;
    says(null);
    const begun = await readPhoto(target.files[0]).catch(() => null);
    target.value = "";
    if (begun) cutting(begun);
    else says("photo_unreadable");
  });
  part.addEventListener("input", ({ target }) => {
    if (target.type !== "range") return;
    // The middle of the circle stays where it is.
    const zoom = Number(target.value);
    Object.assign(cut, { x: (cut.x * zoom) / cut.zoom, y: (cut.y * zoom) / cut.zoom, zoom });
    draw();
  });
  part.addEventListener("keydown", (event) => {
    const arrow = event.target.tagName === "CANVAS" && PHOTO_ARROWS[event.key];
    if (!arrow) return;
    event.preventDefault();
    move(...arrow);
  });
  // A finger or a mouse takes it along, by as much as it moves on the screen.
  let held = null;
  part.addEventListener("pointerdown", (event) => {
    if (event.target.tagName !== "CANVAS") return;
    held = { id: event.pointerId, x: event.clientX, y: event.clientY };
    event.target.setPointerCapture(event.pointerId);
  });
  part.addEventListener("pointermove", (event) => {
    if (held?.id !== event.pointerId) return;
    const scale = PHOTO_SIDE / event.target.getBoundingClientRect().width;
    move((event.clientX - held.x) * scale, (event.clientY - held.y) * scale);
    Object.assign(held, { x: event.clientX, y: event.clientY });
  });
  for (const ends of ["pointerup", "pointercancel"]) part.addEventListener(ends, () => (held = null));
  rest();
  return part;
}
