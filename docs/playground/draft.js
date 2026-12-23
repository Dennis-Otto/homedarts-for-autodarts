/*
 * What somebody changes in the skin of a repository, kept by the browser until they forget it:
 * whoever opens such a link is mostly its author. Only what is typed in the editor comes here,
 * and nothing here runs by itself: the page offers it with the next visit of the same link.
 */

const KEY = "homedarts-playground-draft";
// The browser keeps some five million letters for the whole website.
const MOST = 1_000_000;

// A short mark of a text, by which a later one is known to be another.
export function markOf(text) {
  let [one, other] = [0x811c9dc5, 0x01234567];
  for (let place = 0; place < text.length; place += 1) {
    const code = text.charCodeAt(place);
    one = Math.imul(one ^ code, 0x01000193);
    other = Math.imul(other ^ (other >>> 13) ^ code, 0x5bd1e995);
  }
  return [text.length, one >>> 0, other >>> 0].map((part) => part.toString(36)).join(".");
}

const texts = (value) => value !== null && typeof value === "object" && !Array.isArray(value) && Object.values(value).every((one) => typeof one === "string");

export class Draft {
  // `store` is what the browser keeps for the page, and `repo` the one of the address.
  constructor(store, repo) {
    Object.assign(this, { store, key: `${KEY} ${repo.title.toLowerCase()}` });
    const kept = store.get(this.key);
    this.kept = Number.isFinite(kept?.at) && texts(kept.files) && texts(kept.from) ? kept : null;
    // Whether the code in the editor is the one that is kept, and which of its files were changed
    // on GitHub since.
    this.open = false;
    this.moved = [];
    // Why the last change isn't kept, by the text that says so.
    this.fault = null;
  }

  // The skin comes from GitHub, with the texts `given`, and maybe with the changes, `mine`:
  // those are the texts to lay over it.
  begin(given, mine) {
    this.fault = null;
    // Whoever has saved the changes on GitHub needs them here no more.
    if (this.kept && Object.entries(this.kept.files).every(([name, text]) => given[name] === text)) this.forget();
    const { files, from } = this.kept ?? {};
    this.open = Boolean(mine && files);
    this.moved = this.open ? Object.keys(files).filter((name) => from[name] !== markOf(given[name] ?? "")) : [];
    return this.open ? files : null;
  }

  // Keeps the texts of `files` that differ from those of `given`, the ones of GitHub.
  keep(files, given) {
    const names = Object.keys(files).filter((name) => files[name] !== given[name]);
    const kept = Object.entries(this.kept?.files ?? {});
    this.fault = null;
    if (!names.length) {
      if (this.open) this.forget();
    } else if (kept.length === names.length && kept.every(([name, text]) => files[name] === text)) this.open = true;
    // Changes of an earlier visit stay until their author has decided.
    else if (this.kept && !this.open) this.fault = "draft_other";
    else {
      const pick = (from) => Object.fromEntries(names.map((name) => [name, from(name)]));
      const next = { at: Date.now(), files: pick((name) => files[name]), from: pick((name) => markOf(given[name] ?? "")) };
      if (JSON.stringify(next).length > MOST) this.fault = "draft_large";
      else if (!this.store.set(this.key, next)) this.fault = "draft_full";
      else Object.assign(this, { kept: next, open: true });
    }
  }

  forget() {
    this.store.set(this.key, null);
    Object.assign(this, { kept: null, open: false, moved: [], fault: null });
  }
}
