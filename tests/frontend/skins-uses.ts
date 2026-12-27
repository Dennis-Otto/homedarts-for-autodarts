// What a skin does with the types of docs/skins/homedarts-skin.d.ts, and what they don't let it
// do: TypeScript checks this file in skins-types.test.mjs, and nothing runs it.
import type {
  GameEvent,
  GameState,
  Kind,
  Living,
  LivingMoment,
  LivingScene,
  Moment,
  PlanResult,
  Page,
  Scene,
  Side,
  Skin,
  X01Game,
  X01Side,
} from "../../docs/skins/homedarts-skin.js";

const base = { id: "night", name: { en: "Night", de: "Nacht" }, version: "1.0.0", api: 1, issues: "https://example.com" } as const;

// Music with one file, and with all that it can have.
export const tune: Skin = { ...base, from: "x.js", music: { pieces: [{ bpm: 118, parts: { full: "tune.mp3" } }] } };
export const band: Skin = {
  ...base,
  music: {
    pieces: [{ bpm: 90, beats: 3, bars: 8, parts: { calm: ["a.mp3", () => new ArrayBuffer(8)], dark: "dark.mp3", fill: "fill.mp3", break: "break.mp3", win: "win.mp3" }, hooks: ["melody.mp3"] }],
    level: ({ game }) => (game.kind === "killer" && game.sides.length < 3 ? "full" : undefined),
  },
};
export const lamps: LivingScene<GameState> = {
  mount: (root, state, ui) => ({
    update({ visit }) {
      if (visit.points === 180) ui.music.cue("drop");
      if (ui.music.state === "none") ui.play("layer", { loop: true, music: true });
      ui.frame((time) => (ui.music.beat?.next ?? 0) > time);
    },
  }),
};
// @ts-expect-error a piece says its tempo
export const slow: Skin = { ...base, music: { pieces: [{ parts: { full: "tune.mp3" } }] } };

// A living scene, on a canvas.
const canvas: LivingScene<GameState> = {
  mount(root, state, ui): Living<GameState> {
    const pen = root.appendChild(document.createElement("canvas")).getContext("2d");
    root.addEventListener("pointermove", () => {}, { signal: ui.signal });
    return {
      update({ game, room }, change, ui) {
        if (change.cause === "size") pen?.clearRect(0, 0, room.width, room.height);
        for (const event of change.events) if (event.type === "life_lost") pen?.fillText(event.by.name, event.lives, 0);
        if (game.kind === "killer") for (const side of game.sides) pen?.fillText(side.name, side.lives, 0);
        ui.frame((time, delta) => time < delta);
        ui.render(root, ui.html`<b>${change.before?.visit.points}</b>`);
      },
    };
  },
};

// A scene for each kind of game, one of them living.
const scenes: Partial<Record<Kind, Scene<GameState>>> = {
  golf: ({ game }, ui) => (game.kind === "golf" ? ui.html`${game.players.map((player) => player.scorecard.length)}` : null),
};
export const night: Skin = {
  ...base,
  about: { en: "A dark hall", de: "Eine dunkle Halle" },
  author: "Sam",
  picture: "night.webp",
  needs: "2.24",
  settings: [{ id: "speed", type: "number", label: "Speed", min: 0, max: 1, step: 0.1, default: 0.5 }],
  colors: (state, ui) => (state?.game.kind === "killer" ? { background: "red" } : { accent: String(ui.settings.speed) }),
  pictures: { 501: "501.svg", killer: "killer.png", golf: { still: "golf.webp", moving: "golf.mp4" } },
  shape: ({ game }) => (game.sides.length > 4 ? { narrow: 0.5 } : null),
  scenes: { game: (state, ui) => (state.game.mode === "x01" ? canvas : (scenes[state.game.kind]?.(state, ui) ?? null)) },
};
window.homedartsSkins?.push(night);

// What a training plan brought: in HTML, and as a scene that draws by itself.
const plan: LivingScene<PlanResult> = {
  mount: (root, { steps }) => ({
    update: ({ next, room }, { cause }) => root.append(`${cause} ${steps.length} ${next?.name} ${room.width}`),
  }),
};
export const trained: Skin = {
  ...base,
  scenes: {
    planResult: ({ player, note, steps }, ui) =>
      steps.length > 8 ? plan : ui.html`${player?.name} ${note} ${steps.map((step) => ui.html`<b>${step.name} ${ui.number(step.value)} ${step.best}</b>`)}`,
  },
};

// What to show for one who waits, and a note where there is little room for it.
export const waits: Scene<GameState> = ({ game }, ui) =>
  ui.html`${game.next?.name} ${game.sides.length < game.maxPlayers && game.noteKind === "bust" ? game.shortNote : ui.t("bust_short")}`;
export const rest = (game: X01Game): number | undefined => game.next?.remaining;

// The big moments: in HTML, with more to say, as a film, and one that draws by itself.
const rocket: LivingMoment = {
  mount(root, state, ui) {
    const heart = ui.play("heart", { loop: true, volume: ui.alone ? 0.6 : 0.4 });
    heart.volume(0.1, 2);
    ui.play("cheer", { loop: true, music: false }).volume(0.5);
    ui.after(1500, () => root.append(`${ui.room.width} × ${ui.room.height}`)).stop();
    ui.frame((time) => time < 4000);
    return {
      done: new Promise((resolve) => setTimeout(resolve, 4000)),
      update: ({ darts, match }) => void (darts.length === 0 && !match?.stakesBeds.includes("D20") && heart.stop()),
      destroy: () => root.replaceChildren(String(state.game.sides.length)),
    };
  },
};
const moment: Moment = (event, state, ui) => {
  if (ui.effects === "light") return ui.html`<b>${event.player.name}</b>`;
  if (event.type === "match_won") return ui.film("champion.mp4", { sound: false, fit: "cover", black: "clear" });
  if (event.type === "leg_won") return { ...rocket, over: "screen", ms: 6000, sound: "cheer" };
  if (event.type === "bust") return { html: ui.html`<i>${event.player.name}</i>`, over: "scene" };
  return state.match ? undefined : null;
};
export const show: Skin = {
  ...base,
  sounds: { cheer: "cheer.mp3", heart: () => new Uint8Array(44), hit: async () => new ArrayBuffer(44) },
  prepare: async (ui) => [await ui.load("champion.mp4"), await import(ui.file("three.js"))],
  moment,
};

// Two even teams and the first rule of the game by its next value.
export const evenly: Page["mount"] = (root, state, ui) => {
  const { players, starts, pairs, averages, unknown } = ui.arrange("even", { players: ["Alex", "Sam", "Kim"], bot: 50, starts: [0, 301, 0, 401] });
  ui.arrange("shuffle", ui.lastGame() ?? {});
  const [golf] = ui.games().filter(({ id }) => id === "golf");
  const { key, name, value, usual, values } = golf!.options[0]!;
  const next = values.find((one) => one.value !== value && one.value !== usual) ?? values[0]!;
  ui.render(root, ui.html`${pairs?.map((pair) => pair.map((one) => one ?? ui.t("bot")).join(" + "))} ${averages?.[0]} ${unknown.join()} ${name} ${next.name} ${next.about}`);
  void ui.start({ game: "golf", players, starts, holes: 18, countUpRounds: 10, targetScore: 501, order: "random", halveOnMiss: false, lastRound: true, teams: pairs !== null, [key]: next.value });
};

// A page in the place of the new game screen, with the players of the last game.
const wall: Page = {
  newGame: true,
  mount(root, state, ui) {
    const last = ui.lastGame();
    const count = last?.players?.length ?? 1;
    const fitting = ui.games().filter((one) => one.group !== "training" && one.minPlayers <= count && count <= one.maxPlayers);
    ui.render(root, ui.html`${fitting.map(({ id, name }) => ui.html`<button data-game="${id}">${ui.picture(id)} ${name}</button>`)}`);
    root.addEventListener("click", async ({ target }) => {
      const { game } = (target as HTMLElement).dataset;
      if (!game || !(await ui.start({ ...last, game, bot: "adaptive", botMood: "kind" }))) ui.newGame();
    }, { signal: ui.signal });
  },
};
export const inside: Skin = { ...base, pages: { wall } };

// A side of one game is a side of any, and an event says by its type what it has.
export const left = (sides: X01Side[]): number => sides.reduce((sum, side) => sum + side.remaining, 0);
export const any = (sides: X01Side[]): Side[] => sides;
export function words(event: GameEvent): string {
  switch (event.type) {
    case "leg_won":
      return `${event.winners.map((player) => player.name)} ${event.how} ${event.checkout}`;
    case "personal_best":
      return `${event.player.name} ${event.previousName}`;
    case "number_taken":
      return event.owner.name;
    case "trick":
      return `${event.trick === "breakfast" ? event.value : event.mood} ${Math.floor(event.dice * 3)}`;
    case "bot_pace":
      return `${event.trend === "up" ? "+" : "-"} ${event.level - event.before} ${event.player.rival?.mood}`;
    case "bot_closer":
      return String(event.player.rival?.closer);
    case "target_done":
      return `${event.target} ${event.hits}`;
    default:
      return event.player.name;
  }
}

// @ts-expect-error a plain text is no HTML
export const plain: Skin = { ...base, scenes: { game: () => "<b>" } };
// @ts-expect-error a scene can't be async
export const later: Skin = { ...base, scenes: { game: async () => null } };
// @ts-expect-error a skin says where its bugs go
export const silent: Skin = { id: "silent", name: "Silent", version: "1", api: 1 };
// @ts-expect-error a select names its values
export const bare: Skin = { ...base, settings: [{ id: "aim", type: "select", label: "Aim", default: "off" }] };
// @ts-expect-error a picture is the name of a file
export const drawn: Skin = { ...base, pictures: { 501: () => "501.svg" } };
// @ts-expect-error a moving picture needs a still one
export const restless: Skin = { ...base, pictures: { 501: { moving: "501.mp4" } } };
// @ts-expect-error a text of the card that isn't promised
export const word: Scene<GameState> = (_, ui) => ui.html`${ui.t("lobby_title")}`;
