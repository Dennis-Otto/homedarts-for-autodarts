/*
 * The editor of the playground: a text field of the browser, which every keyboard, screen
 * reader and phone knows, with its colors in a copy below it. Nothing to load, and enough for
 * a file that begins with twenty lines.
 */

const KEYWORDS =
  /^(?:async|await|break|case|catch|class|const|continue|default|delete|do|else|export|extends|false|finally|for|from|function|if|import|in|instanceof|let|new|null|of|return|static|super|switch|this|throw|true|try|typeof|undefined|var|void|while|yield)$/;
// A comment, a text, a number or a name; a template string has code in it, see tokensOf().
const TOKEN = /\/\/[^\n]*|\/\*[\s\S]*?(?:\*\/|$)|"(?:\\.|[^"\\\n])*"?|'(?:\\.|[^'\\\n])*'?|\b\d[\w.]*|[A-Za-z_$][\w$]*|`|[{}]|[^]/g;

// A regular expression, which stands where a value begins: there, no `/` divides anything.
const PATTERN = /\/(?![/*])(?:\\.|\[(?:\\.|[^\]\\\n])*\]|[^/\\\n[])+\/[a-z]*/y;
const BEGINS = /(?:^|[(,=:[!&|?{};+\-*%<>~^]|\b(?:return|typeof|case|in|of|yield|await))\s*$/;

// The code in pieces, each with what it is. A template string goes on after the code in it, so
// the open ones lie on a stack with the braces that their code has open.
export function tokensOf(code) {
  const tokens = [];
  const open = [];
  const put = (kind, text) => {
    const last = tokens.at(-1);
    if (last?.kind === kind) last.text += text;
    else tokens.push({ kind, text });
  };
  let at = 0;
  const template = () => {
    const from = at;
    while (at < code.length) {
      if (code[at] === "\\") at += 2;
      else if (code[at] === "`") {
        at += 1;
        put("text", code.slice(from, at));
        return;
      } else if (code.startsWith("${", at)) {
        put("text", code.slice(from, at));
        at += 2;
        put("mark", "${");
        open.push(0);
        return;
      } else at += 1;
    }
    put("text", code.slice(from));
  };
  while (at < code.length) {
    PATTERN.lastIndex = TOKEN.lastIndex = at;
    const pattern = code[at] === "/" && BEGINS.test(code.slice(Math.max(0, at - 40), at)) ? PATTERN.exec(code) : null;
    const [text] = pattern ?? TOKEN.exec(code);
    at += text.length;
    if (pattern) put("text", text);
    else if (text === "`") {
      put("text", text);
      template();
    } else if (text === "}" && open.at(-1) === 0) {
      open.pop();
      put("mark", text);
      template();
    } else {
      if (open.length && text === "{") open[open.length - 1] += 1;
      if (open.length && text === "}") open[open.length - 1] -= 1;
      put(kindOf(text, code[at]), text);
    }
  }
  return tokens;
}

function kindOf(text, next) {
  if (text.startsWith("//") || text.startsWith("/*")) return "comment";
  if (/^["']/.test(text)) return "text";
  if (/^\d/.test(text)) return "number";
  if (KEYWORDS.test(text)) return "keyword";
  if (/^[A-Za-z_$]/.test(text)) return next === ":" ? "field" : next === "(" ? "call" : "name";
  return "name";
}

// The colors that the code writes as #rrggbb, each with its places and the word before it.
export function colorsOf(code) {
  const found = new Map();
  for (const match of code.matchAll(/(?:([\w-]+)["']?\s*:\s*[^#:;,{\n]*)?(#[0-9a-f]{6})(?=[0-9a-f]{2}\b|\b)/gi)) {
    const [, name = "", color] = match;
    const key = `${name} ${color.toLowerCase()}`;
    const one = found.get(key) ?? { name, color: color.toLowerCase(), places: [] };
    one.places.push(match.index + match[0].length - color.length);
    found.set(key, one);
  }
  return [...found.values()];
}

const LARGE = 200_000;
// Changes of one kind within so many milliseconds are one step back, and so many steps are kept.
const STEP = 1000;
const MOST_STEPS = 300;
// So many letters from its start, a line shows from there.
const NEAR = 12;

// Whether a text is code; nothing of it runs.
function reads(text) {
  try {
    return Boolean(new Function(text.replace(/^\s*(?:import\b.*|export (?:default )?)/gm, "")));
  } catch {
    return false;
  }
}

// The code in the answer of an AI, which has words around it: in a block of Markdown, or as a
// chat shows it. What is code already, or has none, stays as it is.
export function codeIn(text) {
  if (!text.includes("homedartsSkins") || reads(text)) return text;
  const blocks = [...text.matchAll(/^[ \t]*```[^\n]*\n([\s\S]*?)^[ \t]*```/gm)].map(([, code]) => code).filter((code) => code.includes("homedartsSkins"));
  if (blocks.length) return blocks.sort((one, other) => other.length - one.length)[0];
  const lines = text.split("\n");
  const last = lines.findLastIndex((line) => /^\s*[}\])]+;?\s*$/.test(line));
  for (const [first, line] of lines.entries()) {
    if (first > last || line.includes("homedartsSkins") === false && !/^\s*(?:\/[/*]|const |let |var |function |import |"use strict")/.test(line)) continue;
    const code = lines.slice(first, last + 1).join("\n");
    if (reads(code)) return `${code}\n`;
    if (line.includes("homedartsSkins")) break;
  }
  return text;
}

export class Editor {
  // `pasted` hears that a paste was more than code, and only the code of it is there.
  constructor(document, { area, shade, changed, pasted = () => {} }) {
    Object.assign(this, { document, area, shade, changed });
    this.leaving = false;
    // Ctrl+Z of the browser forgets everything as soon as a color or an idea changes the text.
    this.past = [];
    this.future = [];
    area.addEventListener("beforeinput", (event) => {
      const step = { historyUndo: () => this.back(), historyRedo: () => this.forth() }[event.inputType];
      if (!step) this.remember("typing");
      else {
        event.preventDefault();
        step();
      }
    });
    area.addEventListener("paste", (event) => {
      const text = event.clipboardData?.getData("text/plain") ?? "";
      const code = codeIn(text);
      if (code === text) return;
      event.preventDefault();
      this.put(area.selectionStart, area.selectionEnd, code);
      pasted();
    });
    area.addEventListener("input", () => {
      this.paint();
      changed();
    });
    area.addEventListener("keydown", (event) => this.key(event));
    area.addEventListener("blur", () => (this.leaving = false));
    // The start of a line comes back from behind its number.
    area.addEventListener("keyup", () => {
      const { value, selectionStart } = area;
      if (selectionStart - value.lastIndexOf("\n", selectionStart - 1) < NEAR) area.closest(".editor")?.scrollTo?.({ left: 0 });
    });
  }

  get text() {
    return this.area.value;
  }

  // Another text, whose history begins here.
  set(text) {
    this.past = [];
    this.future = [];
    this.area.value = text;
    this.area.setSelectionRange(0, 0);
    this.paint();
  }

  get now() {
    const { value, selectionStart, selectionEnd } = this.area;
    return { value, from: selectionStart, to: selectionEnd };
  }

  // Keeps what is there before a change. A word, or a color that somebody drags to, is one step.
  remember(kind) {
    const now = Date.now();
    if (kind !== this.kind || now - this.at > STEP) {
      this.past.push(this.now);
      if (this.past.length > MOST_STEPS) this.past.shift();
    }
    Object.assign(this, { kind, at: now, future: [] });
  }

  travel(from, to) {
    const step = from.pop();
    if (!step) return;
    to.push(this.now);
    this.kind = null;
    this.area.value = step.value;
    this.area.setSelectionRange(step.from, step.to);
    this.paint();
    this.changed();
  }

  back() {
    this.travel(this.past, this.future);
  }

  forth() {
    this.travel(this.future, this.past);
  }

  // Tab indents, unless Escape came before it: so nobody is caught in the field (WCAG 2.1.2).
  key(event) {
    if (event.key === "Escape") {
      this.leaving = true;
      return;
    }
    const { selectionStart: from, selectionEnd: to, value } = this.area;
    const letter = (event.ctrlKey || event.metaKey) && !event.altKey && event.key.toLowerCase();
    if (letter === "z" || letter === "y") {
      event.preventDefault();
      if (letter === "y" || event.shiftKey) this.forth();
      else this.back();
    } else if (event.key === "Tab" && !this.leaving && !event.ctrlKey && !event.altKey) {
      event.preventDefault();
      const start = value.lastIndexOf("\n", from - 1) + 1;
      if (event.shiftKey) {
        const spaces = /^ {1,2}/.exec(value.slice(start))?.[0].length ?? 0;
        if (spaces) this.put(start, start + spaces, "", Math.max(start, from - spaces));
      } else if (from === to) this.put(from, to, "  ");
      else {
        const lines = value.slice(start, to).replace(/^(?=.)/gm, "  ");
        this.put(start, to, lines, start, start + lines.length);
      }
    } else if (event.key === "Enter" && from === to) {
      event.preventDefault();
      const start = value.lastIndexOf("\n", from - 1) + 1;
      const [indent] = /^ */.exec(value.slice(start, from));
      this.put(from, to, `\n${indent}${/[{([`]$/.test(value.slice(start, from).trimEnd()) ? "  " : ""}`);
    }
    if (event.key !== "Shift") this.leaving = false;
  }

  // Puts a text into the field.
  put(from, to, text, cursor = from + text.length, end = cursor) {
    const { area } = this;
    this.remember("put");
    area.focus();
    area.setRangeText(text, from, to, "end");
    area.setSelectionRange(cursor, end);
    this.paint();
    this.changed();
  }

  // Changes a few letters while the reader is elsewhere, such as in a field for a color.
  change(places, text) {
    this.remember("color");
    for (const place of places) this.area.setRangeText(text, place, place + text.length, "preserve");
    this.paint();
    this.changed();
  }

  // The copy with the colors, line by line, so that each has its number. A library in one file
  // is no code that somebody reads, and its colors would take a second with each key.
  paint(line = null) {
    this.line = line;
    const lines = [[]];
    for (const { kind, text } of this.text.length > LARGE ? [{ kind: "name", text: this.text }] : tokensOf(this.text)) {
      text.split("\n").forEach((part, index) => {
        if (index) lines.push([]);
        if (part) lines.at(-1).push({ kind, part });
      });
    }
    this.shade.replaceChildren(
      ...lines.map((parts, index) => {
        const row = this.document.createElement("span");
        row.className = index + 1 === line ? "row wrong" : "row";
        row.append(
          ...parts.map(({ kind, part }) => {
            if (kind === "name") return part;
            const piece = this.document.createElement("span");
            piece.className = kind;
            piece.textContent = part;
            return piece;
          }),
          "\n"
        );
        return row;
      })
    );
  }

  // Marks the line of an error, or none.
  mark(line) {
    if (line !== this.line) this.paint(line);
  }

  go(line) {
    const rows = this.text.split("\n");
    const from = rows.slice(0, line - 1).join("\n").length + (line > 1 ? 1 : 0);
    this.area.focus();
    this.area.setSelectionRange(from, from + (rows[line - 1] ?? "").length);
    this.shade.children[line - 1]?.scrollIntoView({ block: "center" });
    this.area.closest(".editor")?.scrollTo?.({ left: 0 });
  }
}
