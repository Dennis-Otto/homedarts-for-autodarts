/*
 * What holds the screen on while the scoreboard fills it. The way of the browser is a screen wake
 * lock, which a page gets only in a secure context, at an https address. Everywhere else a silent
 * video of our own does it, as no browser lets the screen go dark in front of somebody who watches
 * one.
 *
 * Which videos count, each browser decides for itself, see docs/development.md. In Chromium and
 * Firefox, a picture counts that the page draws and streams to itself, however small it is. It has
 * no sound track, so it takes nothing from the caller, no media key pauses it, no notification
 * tells of it, and it plays without a tap. It is no file either, and one picture is enough, so the
 * browser has next to nothing to do for it.
 */

const VIDEO_SIDE = 2;
// A video that plays begins at once. After so long, it never will.
const VIDEO_BEGINS = 5000;
// The browsers of Apple count only a video with a sound that isn't muted. That would stop the
// music of another app and show on the lock screen, so they get none.
const APPLE = "Apple Computer, Inc.";

// The page has one video, as long as somebody holds one of these locks.
const videoLocks = new Set();
let screenVideo = null;

/**
 * Holds the screen on, and gives a lock with `released` and `release()`, as that of the browser
 * has them. Throws where the browser offers no way.
 */
export async function holdScreen() {
  const { wakeLock } = window.navigator;
  if (typeof wakeLock?.request === "function") {
    try {
      return await wakeLock.request("screen");
    } catch {
      // Refused, as with the battery saver on or to a page in a frame. The video is left.
    }
  }
  return videoLock();
}

async function videoLock() {
  screenVideo ??= silentVideo();
  if (screenVideo) {
    const lock = {
      released: false,
      release() {
        lock.released = true;
        if (videoLocks.delete(lock) && videoLocks.size === 0) endVideo();
      },
    };
    videoLocks.add(lock);
    if (await screenVideo.plays) return lock;
    lock.release();
  }
  throw new Error("This browser lets no page hold the screen on here");
}

// The video, and whether it `plays`. None where the browser wouldn't count it.
function silentVideo() {
  const canvas = document.createElement("canvas");
  canvas.width = VIDEO_SIDE;
  canvas.height = VIDEO_SIDE;
  const pen = canvas.getContext("2d");
  if (!pen || typeof canvas.captureStream !== "function" || window.navigator.vendor === APPLE) return null;
  const video = document.createElement("video");
  video.muted = true;
  video.playsInline = true;
  video.disablePictureInPicture = true;
  video.srcObject = canvas.captureStream();
  video.setAttribute("aria-hidden", "true");
  // Older versions of Chromium count it only within sight, however faint it is.
  const side = `${VIDEO_SIDE}px`;
  Object.assign(video.style, { position: "fixed", left: 0, top: 0, width: side, height: side, opacity: 0, pointerEvents: "none" });
  document.body.append(video);
  // The only picture of the stream.
  pen.fillRect(0, 0, VIDEO_SIDE, VIDEO_SIDE);
  return { video, plays: doesPlay(video) };
}

async function doesPlay(video) {
  let timer;
  const never = new Promise((resolve) => (timer = setTimeout(resolve, VIDEO_BEGINS, false)));
  const begins = video.play().then(
    () => true,
    () => false
  );
  const plays = await Promise.race([begins, never]);
  clearTimeout(timer);
  return plays;
}

function endVideo() {
  const { video } = screenVideo;
  screenVideo = null;
  video.pause();
  video.srcObject.getTracks().forEach((track) => track.stop());
  video.remove();
}
