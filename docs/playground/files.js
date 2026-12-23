/*
 * The files of a skin that somebody writes in the page or opens from the disk, with an address
 * for each, as if they lay beside each other on a server.
 */

// What a module takes from the files beside it: from "./x.js" and import("./x.js").
const TAKES = /(\bfrom\s*|\bimport\s*\(?\s*)(["'])\.\/([^"'?]+)(\?[^"']*)?\2/g;

export const isModule = (name) => /\.m?js$/.test(name);

// The file that pushes the skin; the others belong to it.
export async function mainOf(files) {
  const modules = Object.keys(files).filter(isModule);
  for (const name of modules) if (/\bhomedartsSkins\b/.test(await textOf(files[name]))) return name;
  return modules[0] ?? null;
}

export const textOf = async (content) => (typeof content === "string" ? content : content.text());

// An address for each file. A module names the addresses of those it takes something from, so
// they come first; two that take from each other can't both, and keep their names.
export async function addressesOf(files, make) {
  const addresses = new Map();
  const under = new Set();
  const add = async (name) => {
    if (addresses.has(name) || under.has(name) || !(name in files)) return;
    if (!isModule(name)) {
      addresses.set(name, make(files[name], name));
      return;
    }
    under.add(name);
    const text = await textOf(files[name]);
    for (const [, , , taken] of text.matchAll(TAKES)) await add(taken);
    const linked = text.replace(TAKES, (found, how, quote, taken) =>
      addresses.has(taken) ? `${how}${quote}${addresses.get(taken)}${quote}` : found
    );
    addresses.set(name, make(linked, name));
  };
  for (const name of Object.keys(files)) await add(name);
  return addresses;
}

const TYPES = { js: "text/javascript", mjs: "text/javascript", css: "text/css", svg: "image/svg+xml", json: "application/json" };

export function blobAddress(content, name) {
  const type = TYPES[name.split(".").pop()] ?? content.type ?? "";
  return URL.createObjectURL(new Blob([content], { type }));
}
