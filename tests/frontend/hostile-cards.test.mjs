// Every text of every view of all cards but the scoreboard is hostile, see hostile.mjs.
import { CARDS, everyTextIsHostile } from "./hostile.mjs";

await everyTextIsHostile(Object.keys(CARDS).filter((card) => card !== "homedarts-scoreboard-card"));
