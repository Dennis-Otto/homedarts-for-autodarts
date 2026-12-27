// Every text of every view of the scoreboard is hostile, see hostile.mjs: more than half of all
// views, so they have a process of their own.
import { everyTextIsHostile } from "./hostile.mjs";

await everyTextIsHostile(["homedarts-scoreboard-card"]);
