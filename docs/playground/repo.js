/*
 * A skin from its repository on GitHub, by the address of the playground: ?repo=owner/name, or
 * ?repo=owner/name@branch. Whoever opens such a link has not chosen to run the code of somebody
 * else yet, so the page says whose it is and waits for a click (playground.js).
 */

const API = "https://api.github.com/repos/";
const RAW = "https://raw.githubusercontent.com/";
const ASKED = /^([a-z\d][a-z\d-]{0,38})\/([\w.-]{1,100})(?:@([\w./-]{1,200}))?$/i;
// A skin with a film and a hundred sounds has room here; more is none for a tablet.
const [MOST_FILES, MOST_BYTES] = [500, 50_000_000];

// The repository that an address asks for; nothing where it is no name of one.
export function repoIn(search) {
  const [, owner, name, ref = "HEAD"] = ASKED.exec(new URLSearchParams(search).get("repo") ?? "") ?? [];
  if (!owner || /^\.+$/.test(name) || ref.includes("..")) return null;
  return { owner, name, ref, title: `${owner}/${name}`, page: `https://github.com/${owner}/${name}` };
}

// An error whose words the page has.
const fault = (code) => Object.assign(new Error(code), { code });

async function pushes(files) {
  const modules = Object.entries(files).filter(([name]) => /\.m?js$/.test(name));
  return (await Promise.all(modules.map(([, file]) => file.text()))).some((text) => text.includes("homedartsSkins"));
}

// The files of the skin as they are in the repository now, and where they lie: directly in
// dist/, or else in the repository itself, as the Marketplace takes them.
export async function filesOf({ owner, name, ref }, fetch) {
  const ask = async (address, accept) => {
    const answer = await fetch(address, { cache: "no-store", credentials: "omit", ...(accept && { headers: { accept } }) }).catch(() => {
      throw fault("repo_away");
    });
    if (answer.status === 403 || answer.status === 429) throw fault("repo_busy");
    return answer;
  };
  const repo = `${API}${owner}/${name}`;
  const commit = await ask(`${repo}/commits/${encodeURIComponent(ref)}`, "application/vnd.github.sha");
  if (!commit.ok) throw fault("repo_none");
  // A file of a commit never changes, so what comes is never an older one that is still kept.
  const sha = (await commit.text()).trim();
  for (const folder of ["dist", ""]) {
    const answer = await ask(`${repo}/contents/${folder}?ref=${sha}`);
    const listed = answer.ok ? await answer.json() : [];
    const files = (Array.isArray(listed) ? listed : []).filter((one) => one.type === "file" && !one.name.startsWith("."));
    if (!files.some((one) => /\.m?js$/.test(one.name))) continue;
    if (files.length > MOST_FILES || files.reduce((sum, { size }) => sum + size, 0) > MOST_BYTES) throw fault("repo_large");
    const read = files.map(async (one) => {
      const file = await ask(`${RAW}${owner}/${name}/${sha}/${folder && `${folder}/`}${encodeURIComponent(one.name)}`);
      if (!file.ok) throw fault("repo_away");
      return [one.name, await file.blob()];
    });
    const made = Object.fromEntries(await Promise.all(read));
    // Many a repository has some JavaScript at its top, and no skin.
    if (await pushes(made)) return { folder, files: made };
  }
  throw fault("repo_none");
}
