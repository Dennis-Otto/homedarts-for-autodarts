// The integration joins the files of the cards into one and leaves the lines out that are
// comments (custom_components/homedarts/card_bundle.py). A parser says here what those lines
// are, so that no line of a text or of the code is ever taken for one.
import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { test } from "node:test";

import { Linter } from "eslint";

const FOLDER = new URL("../../custom_components/homedarts/frontend/", import.meta.url);
const FILES = readdirSync(FOLDER, { recursive: true }).filter((name) => name.endsWith(".js"));
// As in card_bundle.py: whole lines that begin with // or are between /* and */.
const COMMENT = /^[ \t]*(?:\/\/.*|\/\*[\s\S]*?\*\/[ \t]*)\n/gm;

test("every line that the joined module leaves out is a comment", () => {
  let left = 0;
  for (const name of FILES) {
    const source = readFileSync(new URL(name.replaceAll("\\", "/"), FOLDER), "utf8").replaceAll("\r\n", "\n");
    const linter = new Linter();
    linter.verify(source, { languageOptions: { ecmaVersion: "latest", sourceType: "module" } });
    const code = linter.getSourceCode();
    const comments = code.getAllComments().map(({ range }) => range);
    const templates = code.ast.tokens.filter((token) => token.type === "Template").map(({ range }) => range);
    const inside = (ranges, from, to) => ranges.some(([start, end]) => start <= from && to <= end);
    for (const match of source.matchAll(COMMENT)) {
      const from = match.index + match[0].search(/\S/);
      const to = match.index + match[0].trimEnd().length;
      // Styles are in template strings, where only /* */ is a comment.
      const style = match[0].trimStart().startsWith("/*") && inside(templates, from, to);
      assert.ok(inside(comments, from, to) || style, `${name}: ${match[0].trim().slice(0, 80)}`);
      left += match[0].length;
    }
  }
  assert.ok(left > 50_000, `${left} characters of comments`);
});
