/*
 * Tells Home Assistant that somebody hears the caller of a board on this page, for as long as that
 * is so: a bot then lets the host finish, see listeners.py. A page without a caller says nothing.
 */

// When a page asks again that Home Assistant had no answer for, such as while it starts: at first
// and at the latest, in milliseconds.
const ASKS_AGAIN = { first: 2000, last: 60_000 };

// Nothing waits for the end of it, and Home Assistant may be gone by then.
async function endQuietly(end) {
  try {
    await end?.();
  } catch {
    // Then it has forgotten this page anyway.
  }
}

export class Listener {
  constructor() {
    this.connection = null;
    this.device = null;
    // What ends it, the question that waits for its answer, and when it is asked again.
    this.stop = null;
    this.asked = null;
    this.timer = null;
    this.wait = ASKS_AGAIN.first;
  }

  // The board that is heard here from now on, by its device; null for none.
  hears(connection, device) {
    const own = device && typeof connection?.subscribeMessage === "function" ? connection : null;
    if (own === this.connection && (!own || device === this.device)) return;
    this.connection?.removeEventListener?.("ready", this.again);
    clearTimeout(this.timer);
    endQuietly(this.stop);
    Object.assign(this, { connection: own, device, stop: null, asked: null, wait: ASKS_AGAIN.first });
    own?.addEventListener?.("ready", this.again);
    if (own) this.ask();
  }

  // Home Assistant is back, and has forgotten everything. What would end the question of before
  // could end another one now.
  again = () => {
    this.stop = null;
    this.ask();
  };

  async ask() {
    clearTimeout(this.timer);
    const asked = (this.asked = {});
    const message = { type: "homedarts/speaker", device_id: this.device, caller: true, sound: true, visible: true, sayings: true };
    // Asked again here, and not by the connection: it would give up while HomeDarts isn't there yet.
    let end;
    try {
      end = await this.connection.subscribeMessage(() => {}, message, { resubscribe: false });
    } catch {
      if (this.asked !== asked) return;
      this.timer = setTimeout(() => this.ask(), this.wait);
      this.wait = Math.min(2 * this.wait, ASKS_AGAIN.last);
      return;
    }
    if (this.asked !== asked) {
      endQuietly(end);
      return;
    }
    this.stop = end;
    this.wait = ASKS_AGAIN.first;
  }
}
