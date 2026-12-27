// What a test of the check of a skin (docs/playground/check-skin.mjs) needs: the website, and
// whether a browser is there to draw it.
import { cpSync, existsSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

import { browserAt } from "../../docs/playground/check-skin.mjs";

export const ROOT = fileURLToPath(new URL("../../", import.meta.url));

// The website as MkDocs and its hooks build it, as far as the check needs it.
export function siteIn(folder) {
  const site = join(folder, "site");
  cpSync(join(ROOT, "docs/playground"), join(site, "playground"), { recursive: true });
  cpSync(join(ROOT, "docs/demo"), join(site, "demo"), { recursive: true });
  cpSync(join(ROOT, "docs/skins"), join(site, "skins"), { recursive: true });
  cpSync(join(ROOT, "custom_components/homedarts/frontend"), join(site, "demo"), { recursive: true });
  return site;
}

// Why a test with the installed browser doesn't run, or false: the runners of GitHub have one.
export const noBrowser = (() => {
  try {
    return existsSync(browserAt()) ? false : "no Chrome here";
  } catch {
    return "no Chrome here";
  }
})();
