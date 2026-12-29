/**
 * The interface for skins of the HomeDarts scoreboard, api 1.
 *
 * A skin gives the scoreboard card another look. It draws; the card keeps the game: the rules, the
 * scores, the keypad, the corrections and the notices about the board.
 *
 * What you can rely on
 * - Everything in this file keeps its name, its type and its meaning as long as `api` stays the same.
 * - What is not in this file is not promised, even if you find it: classes, elements, entities.
 * - `null` means "there is none" or "not known". A field that is listed here is never missing and never
 *   `undefined`.
 * - New fields, events, texts and helpers can come at any time without a new `api`, and types marked
 *   `@open` can get new values: a new game, a new status. Return `null` for a game that you don't
 *   know, and treat any other value that you don't know as the comment at its type says.
 * - Parts marked `@preview` can still change.
 * - The state is plain, frozen data, and you never get half of one.
 *
 * Words
 * - **player, side**: a side is what a scoreboard has a column for: a player, or a team of two.
 * - **visit**: up to three darts of one player, until they are pulled out of the board.
 * - **leg, set, match**: legs make a set, sets make the match. Alone, legs simply count up.
 *
 * Licence of this file: MIT-0. Copy it into your repository.
 */

export as namespace HomeDartsSkins;

/* ------------------------------------------------------------------------------------------- *
 * A skin
 * ------------------------------------------------------------------------------------------- */

declare global {
  interface Window {
    /** Create it if it isn't there, and push: `(window.homedartsSkins ??= []).push({ … })`. It doesn't matter whether the skin or the card loads first. */
    homedartsSkins?: { push(...skins: Skin[]): unknown };
  }
}

/** What a skin pushes. A small skin has its parts right here; a large one names the file that has them. */
export interface Skin extends Partial<SkinParts> {
  /** Lower-case letters, digits and hyphens, 2 to 32 characters, beginning with a letter. Users have it in their dashboards, so it never changes. `standard` is taken. */
  id: string;
  /** The name in the card editor. */
  name: LocalText;
  /** The version of the skin. It stands in the console beside an error, and in the address of its files. */
  version: string;
  /** The interface that the skin is made for. */
  api: 1;
  /** Where people report what is wrong with the skin: a page with `https://`. The card names it beside an error, so that your bugs reach you. */
  issues: string;
  /** One sentence about the look, for those who choose one: what they see, such as `"A hall in 3D, with a crowd."` */
  about?: LocalText;
  /** Who made it, as they want to be called. It stands beside the look for everybody at home. */
  author?: string;
  /**
   * The look in the list of all looks, as a file beside this one: `"arcade.webp"`, 16:9. Needs `from`. Without one,
   * the list shows the name of the look.
   */
  picture?: string;
  /**
   * The first version of HomeDarts that has all that the skin uses: `"2.24"`. An older one shows the standard look
   * and says why. Leave it out if the skin does without what a HomeDarts doesn't have.
   */
  needs?: string;
  /** What users can set. The card editor shows it in this order below the look. */
  settings?: Setting[];
  /** `import.meta.url` of this file: the place of all other files of the skin. */
  from?: string;
  /**
   * The module with the parts, beside this file: `"arcade-parts.js"`. The card loads it once somebody has chosen the
   * skin, always the one of this version. It exports the parts by their names. Load further modules with
   * `import(ui.file("killer.js"))`, never with a static `import`.
   */
  file?: string;
}

/** What a skin draws. Every part is optional: without it, that part looks standard. */
export interface SkinParts {
  /**
   * The colors of the whole card, whatever it shows: colors alone are a skin. As a function, they can
   * follow a setting of the skin, light or dark (`ui.scheme` is that of the dashboard here), and the
   * game: `state` is that of `scenes.game`, and `null` wherever your scene draws no game, such as on the
   * new game screen and in the summary of a match. `null` as the answer: the colors of the dashboard.
   * @preview
   */
  colors: Colors | ((state: GameState | null, ui: Ui) => Colors | null);
  /** CSS for the scenes and the moments of the skin, and for nothing else on the page. No `@font-face`: see `fonts`. */
  styles: string;
  /** Fonts that lie beside the skin. The card loads them; use them by their `family`. */
  fonts: Font[];
  /** What the skin draws. A name that the card doesn't know yet is ignored. */
  scenes: Scenes;
  /**
   * The width of a scene divided by its height, where the card doesn't give it a height: not at full
   * height and not in full screen. As a function, it follows the game, such as the number of its sides.
   */
  shape: Shape | ((state: GameState, ui: Ui) => Shape | null);
  /**
   * Where a small sticker of the card may rest over the running game, so that it covers no score: after its large
   * entrance, that of each trick that you have no picture for. Without it, or with `null`, it rests in the middle at
   * the bottom. As a function, it follows the game and the size of the scene (`state.room`).
   * @preview
   */
  rest: Place | ((state: GameState, ui: Ui) => Place | null);
  /**
   * What the skin shows for a big moment, such as a 180 or a won match: see {@link Moment}.
   * @preview
   */
  moment: Moment;
  /**
   * Gets what the full show needs, such as a library, a film or a shader. The card calls it once for each
   * page, after the first drawing of a game, when the browser has nothing else to do. Until its promise is
   * kept, `ui.effects` is `light`; then everything is drawn anew. It isn't called where the show stays
   * light, and is called again after a minute if it failed. Take breaks: a dart that lands meanwhile waits.
   *
   * It may give a function that gives everything back, such as a WebGL context: the card calls it a minute after
   * the last scoreboard of the page has got another skin, or ten minutes after it left the page, and `prepare` again
   * once somebody comes back to this one.
   * @preview
   */
  prepare(ui: Ui): unknown;
  /**
   * The sounds by their names, as files beside the skin: `{ cheer: "cheer.mp3" }`. A film gives its sound track, and
   * a function the bytes of a file that browsers can play, such as a WAV, each time that it sounds. The card gets
   * them together with `prepare`. Play them with `sound` or `ui.play`. A file of up to 64 KB is decoded ahead of
   * time, once the sound is on, so that a hit comes with its picture also on a slow tablet. Of the others, the last
   * 20 seconds that sounded stay decoded.
   * @preview
   */
  sounds: { readonly [name: string]: string | (() => ArrayBuffer | Uint8Array<ArrayBuffer> | Promise<ArrayBuffer>) };
  /**
   * The music under the evening: its files and their tempo, which the card plays along with the game, see {@link
   * Music}. The card gets the files itself.
   * @preview
   */
  music: Music;
  /**
   * The pictures of the games on the new game screen, as files beside the skin: `{ killer: "killer.svg" }`, or two
   * for one that moves, see {@link MovingPicture}. A page of yours shows them with `ui.picture`.
   * Each is a square of 200 by 200 without words: it shows 34 to 50 pixels wide, with round corners and the name of
   * the game beside it. A short drawing can stand right here as a `data:` address. A game without one, or whose file
   * didn't load, has that of the card in a tint of `colors.accent`. The names of the games are those of the select
   * *Practice game* in Home Assistant: `101`, `301`, `501`, `701`, `901`, `1001`, `cricket`, `cut_throat`, `tactics`,
   * `wild_mouse`, `random_cricket`, `hidden_cricket`, `shanghai`, `halve_it`, `killer`, `golf`, `baseball`,
   * `count_up`, `bermuda`, `round_the_world`, `gotcha`, `around_the_clock`, `doubles`, `checkout`, `bobs_27`,
   * `checkout_121`, `catch_40`, `jdc_challenge`, `singles` and `treble_20`.
   * @preview
   */
  pictures: { readonly [game: string]: string | MovingPicture };
  /**
   * Pages over the whole scoreboard by names of your own, such as `{ rules: { name: "Rules", mount(root, state, ui) { … } } }`:
   * see {@link Page}. Unlike a scene, a page gets taps.
   * @preview
   */
  pages: { readonly [page: string]: Page };
  /**
   * What the skin draws in place of the card: with `"meter"`, neither the line of the party meter shows nor the glow of its
   * fever. Draw both from {@link Evening}.
   * @preview
   */
  draws: "meter" | "meter"[];
}

/** A sound: the name of a file beside the skin, or a function that gives the bytes of one, such as a WAV. */
export type Sound = string | (() => ArrayBuffer | Uint8Array<ArrayBuffer> | Promise<ArrayBuffer>);

/**
 * The music of a skin. One file is enough: what a level lacks, the card makes from another one, quieter and duller. A
 * mistake in it, or a file that doesn't load, costs the music alone and never the game; the console says what is wrong.
 */
export interface Music {
  /** The pieces: each leg has the next one. */
  pieces: MusicPiece[];
  /**
   * How much of the band plays, where the skin knows better than the card, such as in a game whose end nobody sees
   * coming. Called with every new state; nothing or `null` leaves it to the card. Before the dart that can win the match,
   * and after a minute without a dart, the card doesn't ask for it.
   */
  level?(state: GameState, ui: Ui): MusicLevel | null | undefined;
  /**
   * The `id` of a switch in your `settings` that is there for the music. Where somebody has turned it off, your music is
   * silent, and HomeDarts plays what it does in a skin without any. Every user has a switch and a volume for it anyway.
   */
  setting?: string;
}

/**
 * `calm`, `grow` and `full` are the first, the second and the last third of a leg. `dark` is the end of the match,
 * `heart` nothing but a heartbeat before the dart that can win it, and `muffled` the music as if it came from
 * next door, while nobody plays.
 */
export type MusicLevel = "muffled" | "calm" | "grow" | "full" | "dark" | "heart";

export interface MusicPiece {
  /** Beats in a minute, from 40 to 240, exactly as the files have them: every change waits for the bar. */
  bpm: number;
  /** Beats in a bar, 4 if you don't say it. */
  beats?: number;
  /**
   * The bars of each part, where a file has more than that because it rings out. Without it, the card counts them:
   * 1, 2, 4, 8, 16 or 32, whatever fits into the file.
   */
  bars?: number;
  /** At least one of `calm`, `grow` and `full`. */
  parts: MusicParts;
  /** Melodies over the band, without the band in them. They come one after the other, with a rest behind each. */
  hooks?: Sound | Sound[];
  /**
   * What the band does when a dart lands.
   * @preview
   */
  answers?: MusicAnswers;
}

/** After a bust, the band stops like a record for two seconds, also with `{}`. */
export interface MusicAnswers {
  /** One short note, a little softer than the parts. Each dart that sticks gets three, higher with each dart of the visit. */
  note?: Sound;
  /** At least three tones for each bar of `calm`, `grow` and `full`, from low to high, in semitones from `note`. */
  tones?: number[][];
  /** Whole bars of drums that go round after two triples, until the third dart, if it can make 140 points or seven marks. */
  roll?: Sound;
}

/**
 * Of a list, another one plays each time, so that nobody hears the same bars all evening. Bring the files to about
 * -18 LUFS: under a game, the card plays them some 9 dB below that.
 */
export interface MusicParts {
  /** The beginning of a leg. */
  calm?: Sound | Sound[];
  /** Its middle. */
  grow?: Sound | Sound[];
  /** Its end, and half a minute after a 180. */
  full?: Sound | Sound[];
  /** The end of the leg that can end the match. */
  dark?: Sound | Sound[];
  /** One bar before everybody plays after a 180, such as a roll of the drums. */
  fill?: Sound | Sound[];
  /** The end of a leg that decides no match, and of a match that the bot wins. */
  break?: Sound | Sound[];
  /** For whoever wins the match, unless it is the bot: it plays to its end. */
  win?: Sound | Sound[];
}

/** The music of the skin for a scene or a moment. */
export interface MusicUi {
  /**
   * Asks for something: `drop` for all of the band from the next bar on, half a minute long, `break` for the end of a
   * leg on the next beat, after which the next piece plays, or `hush` for silence at once, until the next dart or until
   * the scene or the moment is over. Nothing happens where nobody hears the music.
   */
  cue(cue: "drop" | "break" | "hush"): void;
  /**
   * When the next beat comes, as `time` of `ui.frame` has it, how fast they come and which one of its bar it is, from
   * 1: for lamps that flash in time. `null` while no band plays, so never count on it.
   */
  readonly beat: { readonly bpm: number; readonly next: number; readonly count: number } | null;
  /**
   * What this screen has of the music, for a skin with sounds of its own; it can change while a scene lives.
   * `on`: it plays, or will once the browser allows a sound, also in the playground: leave out your own music and heart.
   * `off`: somebody wants none, so play no other in its place; a crowd or a heart may stay.
   * `none`: this screen can't have it, such as an old tablet, or none of its files came: quiet music of your own may come
   * back. The preview of the card says so too, and has no sound at all.
   * @open Treat a value that you don't know as `off`.
   */
  readonly state: "on" | "off" | "none";
}

export interface Scenes {
  /**
   * The running game: from its start, before the first dart, with the bull-off, until the next game or
   * the summary of the match takes its place. The card doesn't ask for it between games, nor for a game
   * that can't be played yet, such as Killer with one player.
   * @preview
   */
  game?: Scene<GameState>;
  /**
   * What a training plan brought: from its last step until the next dart, game or plan, or until somebody closes it.
   * The card keeps its title and `note` above the scene, and its buttons below it. `colors` and `shape` get no state
   * here, as no game is on the board.
   * @preview
   */
  planResult?: Scene<PlanResult>;
}

/** One text for everybody, or one for each language, with `en` for all others. */
export type LocalText = string | { en: string; [language: string]: string };

export interface Shape {
  /** From 500 pixels of width on. Default: 16 / 9. */
  wide?: number;
  /** Below. Default: 4 / 5. */
  narrow?: number;
}

/** A place in the scene, from its upper left corner, in parts of its width and of its height: 0.5 is half of it. */
export interface Place {
  x: number;
  y: number;
  width: number;
  height: number;
}

export interface Font {
  family: string;
  /** `"rye.woff2"`, beside the skin and not on the internet: the Marketplace of Home Assistant brings no folders. The browser loads a font once a scene has text in it. */
  file: string;
  /** As in CSS. Default: `normal`. */
  weight?: string;
  style?: string;
}

/**
 * Colors as data. What you leave out stays that of the dashboard; `text` and `tileText` also serve where
 * `muted` and the text on a tile are left out. The card derives all others. The colors of the board
 * status stay those of the card.
 */
export interface Colors {
  /** The ground of the whole card: any CSS background without an address on the internet, also a gradient or a pattern. */
  background?: string;
  /** Any CSS color, from here on. */
  text?: string;
  /** Secondary text. */
  muted?: string;
  /** Frames and dividers. */
  line?: string;
  /** Frames and buttons of what is chosen, the player at the board, the target. */
  accent?: string;
  /** The ground of the dart tiles, the keys, the buttons and the notices. */
  tile?: string;
  /** The text on them. */
  tileText?: string;
}

/* ------------------------------------------------------------------------------------------- *
 * Settings
 * ------------------------------------------------------------------------------------------- */

/**
 * A setting of the skin. `ui.settings` has its value under its `id`; a stored value that isn't allowed
 * (any more) is the default, so a setting can go or change without breaking a dashboard.
 * @open The card leaves out a type that it doesn't know, and you get the default.
 */
export type Setting = SelectSetting | SwitchSetting | NumberSetting | TextSetting | ColorSetting;

interface SettingBase {
  /** Lower-case letters, digits and `_`, 64 at most. It never changes. */
  id: string;
  label: LocalText;
}
export interface SelectSetting extends SettingBase {
  type: "select";
  /** Each value is a text of at most 200 letters. */
  values: { value: string; label: LocalText }[];
  default: string;
}
export interface SwitchSetting extends SettingBase {
  type: "switch";
  default: boolean;
}
export interface NumberSetting extends SettingBase {
  type: "number";
  min: number;
  max: number;
  /** Default: 1. */
  step?: number;
  /** Shown behind the number, such as `s`. */
  unit?: string;
  default: number;
}
export interface TextSetting extends SettingBase {
  type: "text";
  default: string;
}
/** Any CSS color, or the name of one of the theme's, which you get as a CSS color. */
export interface ColorSetting extends SettingBase {
  type: "color";
  default: string;
}

/* ------------------------------------------------------------------------------------------- *
 * Scenes
 * ------------------------------------------------------------------------------------------- */

/**
 * A scene is a function of the state. It returns
 *
 * - HTML made with `ui.html`, never a plain string, so that the names of the players are safe. Elements that are the
 *   same stay, so transitions and running animations go on. `data-key` ties one to a thing, such as a player
 *   (`player.key`), wherever it moves.
 * - `null`: this game looks standard.
 * - a living scene: an object with `mount()`, for a canvas or animations of your own. Return the same object as long
 *   as the scene goes on.
 *
 * A scene is sealed: it has the styles of the skin and none of the page. Its room is a size container, so `cqw`,
 * `cqh` and `@container` measure it. It is a picture: it takes no taps, and the card tells screen readers the game in
 * its own words. If it throws, the standard look shows, and the game goes on.
 */
export type Scene<State> = (state: State, ui: Ui) => Html | LivingScene<State> | null;

/** A scene that draws by itself. Keep nothing in this object: `mount` runs once for each card, and again whenever the scene comes back. */
export interface LivingScene<State> {
  /** The scene comes. `root` is its empty room: fill it as you like. */
  mount(root: HTMLElement, state: State, ui: LivingUi): Living<State>;
}

export interface Living<State> {
  /** Called right after `mount`, with the cause `first`, and after every change. */
  update(state: State, change: Change, ui: LivingUi): void;
  /** The scene goes: the game ended, the card left the page, another look. `ui.signal` and `ui.frame` have ended by themselves. */
  destroy?(): void;
}

/* ------------------------------------------------------------------------------------------- *
 * Big moments
 * ------------------------------------------------------------------------------------------- */

/**
 * The card asks this function for each event of a change, the greatest first: the match, a leg, then what a dart did,
 * a bust and a visit. `state` is the game with the event in it. It returns
 *
 * - `ui.html`: shows over the card for two and a half seconds
 * - a {@link Show}: the same with more to say, or a moment that draws by itself
 * - `null`: nothing at all, also not the standard celebration
 * - `undefined`: not mine. The card asks for the next event, and at last celebrates by itself
 *
 * What the card keeps, whatever a skin does
 * - Nothing waits for a moment. The next dart ends it, and so do a tap, Escape, a correction, an undo, a page that
 *   nobody sees, and the clock. Everything that it brought fades out and goes: frames, sounds, listeners and WebGL
 *   contexts. `data-keep` at a canvas keeps its context, if you use it again.
 * - One moment at a time. Without a dart, a greater one takes the place of a smaller one, and a smaller one waits.
 * - The films that a user has put there come first.
 * - A best of the board stands beside the visit or the leg that set it, in `state.visit.events`: say it there and
 *   answer with `best: true`, or leave it to the small line behind your moment. A `personal_best` itself comes only
 *   where you had nothing for its visit, and never once the next player is at the board.
 * - What fails within three seconds is asked for once more, with `ui.effects` as `light`. So this function only
 *   answers: it can be called twice for one event. Start films and sounds in `mount` or with `sound`.
 * - Below twelve pictures a second (`ui.frame`), a moment ends, and all others stay light until the page loads again.
 */
export type Moment = (event: GameEvent | HighlightEvent, state: GameState, ui: Ui) => Html | Show | null | undefined;

export type Show = ShowOptions & ({ html: Html } | LivingMoment);

export interface ShowOptions {
  /**
   * What it covers: the picture of the game, the whole card, or the whole screen; `card` where it isn't given.
   * It is a wish: the card takes less where the user or the browser doesn't give the whole screen, and
   * leaves the keypad free for somebody who enters darts by hand. On a second screen, where no picture of the
   * game is, `scene` is the whole card.
   * @open
   */
  over?: "scene" | "card" | "screen";
  /** The longest that it may take, in milliseconds: 2500 for HTML, 8000 for a living one, 20 000 at most. */
  ms?: number;
  /** One of `sounds`, which plays from its start, quieter while the caller speaks: he leaves nothing out for it. */
  sound?: string;
  /** Your moment says itself that the visit has set a best of the board ({@link PersonalBestEvent}): the card leaves its line about it away. */
  best?: boolean;
}

/** A moment that draws by itself. Keep nothing in this object: two scoreboards of a page can show it at once. */
export interface LivingMoment {
  /** The moment begins. `root` is its empty room, a size container. */
  mount(root: HTMLElement, state: GameState, ui: LivingUi): LiveMoment | void;
}

export interface LiveMoment {
  /** The moment is over once this promise is kept. If it is broken, the console names the skin. */
  done?: Promise<unknown>;
  /** The game went on without ending it, such as with the takeout, or its room has another size (`ui.room`). */
  update?(state: GameState, change: Change, ui: LivingUi): void;
  /** The moment is over. `ui.signal`, `ui.frame` and its sounds have ended by themselves. */
  destroy?(): void;
}

export interface FilmOptions extends Omit<ShowOptions, "sound"> {
  /** Another one of `sounds` in place of the film's own, or `false` for none. */
  sound?: string | false;
  /** How it fills a screen of another shape: `contain` with an edge, which is the standard, or `cover`. */
  fit?: "contain" | "cover";
  /**
   * `clear` lets the scoreboard shine through what is black in the film, on a dark ground. With `keep`, the standard,
   * only a WebM with an alpha channel is see-through, which Safari can't show.
   */
  black?: "keep" | "clear";
}

/** HTML made by `ui.html` or `ui.raw`. */
export interface Html {
  readonly html: string;
}

/** What led to the state that a living scene draws. */
export interface Change {
  /**
   * - `first`: the scene has just come, another game began, or the card was away: draw everything as it is
   * - `dart`: at least one dart landed
   * - `visit`: the darts were pulled, or the turn was passed
   * - `correction`: a dart was corrected
   * - `undo`: a visit was taken back
   * - `size`: the room has another size. It always comes by itself: before a dart or another game that is new with it
   * - `settings`: something that `ui` says, such as light or dark, or less motion. The settings of the skin begin a new scene
   * - `other`: anything else, such as a player who left
   * @open Treat a value that you don't know as `other`.
   */
  cause: "first" | "dart" | "visit" | "correction" | "undo" | "size" | "settings" | "other";
  /** What happened since the last call, in its order. Empty for `first`, `undo`, `size` and `settings`. A correction brings only a won or drawn leg or match. */
  events: GameEvent[];
  /** The state of the last call; `null` for `first`, and always in a scene of anything but the game. */
  before: GameState | null;
  /** Whether to move there. `false`: be there at once, for everything but a dart, a visit and `other`, and where the device asks for less motion or nobody sees the page. */
  animate: boolean;
}

/* ------------------------------------------------------------------------------------------- *
 * Helpers
 * ------------------------------------------------------------------------------------------- */

/** The helpers, always the last argument. */
export interface Ui {
  /**
   * Makes HTML and escapes every value that you put in: ``ui.html`<b>${player.name}</b>` ``. HTML of
   * `ui.html` and lists of it go in as they are; `null`, `undefined` and `false` are nothing.
   */
  html(parts: TemplateStringsArray, ...values: unknown[]): Html;
  /** Takes text as HTML as it is. Escape the names of the players in it yourself: a name can be `<b>`. */
  raw(html: string): Html;
  /** Makes text safe inside HTML and inside an attribute in quotes. */
  escape(text: unknown): string;
  /** The address of a file beside the skin, such as a picture or a module, always that of this version. */
  file(name: string): string;
  /** A text of the card in its language. `values` fill the places in braces. */
  t(key: TextKey, values?: Record<string, string | number>): string;
  /** A bed as the card writes it: `T20`, `Bull`, and `Miss` in the language of the card. `null` is `–`. */
  bed(bed: Bed | null): string;
  /** A target as the card writes it: `20`, `Any double`, `Bull (25/50)`. `null` is `–`. */
  target(target: Target | null): string;
  /** A number in the format of the user, such as `57,3`. Without `digits`, a whole number. `null` is `–`. */
  number(value: number | null, digits?: number): string;
  /** `42.5` as `42,5 %`, in the format of the user. `null` is `–`. */
  percent(value: number | null, digits?: number): string;
  /** The language of the texts of the card, such as `en` or `de`. Translate your own with it. @open */
  readonly language: string;
  /** What lies around the scene: light or dark, by your `colors`, else by the dashboard. */
  readonly scheme: "light" | "dark";
  /** `reduced` where the device asks for less motion. The transitions and animations of CSS end at once there; what you move yourself is yours to still. */
  readonly motion: "full" | "reduced";
  /**
   * How much show there shall be. `full`: films, 3D, large files. `light`: HTML, CSS and SVG, and nothing to
   * load. One word for many reasons: the user wants it light, less motion, a slow device or one without a graphics card, mobile data, or `prepare`
   * isn't done yet.
   */
  readonly effects: "full" | "light";
  /**
   * `true` on a second screen that shows nothing but the big moments: no scene of yours is to be seen there. So what
   * a scene shows by itself, such as a number that is closed, needs an answer of `moment` on this one.
   */
  readonly alone: boolean;
  /**
   * `true` in the quiet hours of a board: what you play is softer by itself, and `effects` is `light`. Keep your own lights
   * dim, and let nothing flash.
   */
  readonly quiet: boolean;
  /** Gets a file beside the skin into memory, once for each page, and gives an address that plays at once. For `prepare`. */
  load(name: string): Promise<string>;
  /**
   * A film or a picture beside the skin as the answer of `moment`: `ui.film("180.mp4")`. It starts without a tap, with its
   * sound where one may be heard, covers the whole screen and ends with its last picture; a picture stays for four seconds.
   * MP4 with H.264 plays everywhere. Load it in `prepare` with `ui.load("180.mp4")`, and it starts at once.
   */
  film(name: string, options?: FilmOptions): ShowOptions & LivingMoment;
  /** The settings of the skin by their `id`, with the defaults filled in. */
  readonly settings: { readonly [id: string]: string | number | boolean };
}

/** What a living scene and a living moment have besides. */
export interface LivingUi extends Ui {
  /**
   * Draws with every frame until `callback` returns `false`, only while the scene shows, isn't scrolled away
   * and somebody sees the page. `update` comes before it in the same frame, so it draws what is new at once. While the
   * scene is scrolled away, each `update` has `animate: false` and one frame after it. `time` is in
   * milliseconds, `delta` since the last frame, at most 100. The same function asked for twice is one loop, so
   * `update` can start it anew.
   */
  frame(callback: (time: number, delta: number) => unknown): void;
  /** Brings an element of the scene up to date with HTML, as the card does it with a scene of HTML. */
  render(element: Element, html: Html): void;
  /**
   * Plays one of `sounds`, once however many scoreboards a page has, quieter while the caller speaks, and only where
   * the user wants to hear it. Browsers play none before the first tap: a sound asked for until then is lost, but one
   * with `loop` begins as soon as somebody switches the sound on. In a scene, one with `loop` that still plays
   * doesn't start again, so `update` can ask for it each time; any other one begins anew. It ends with the scene or
   * the moment, or with `stop()`. `volume` makes it louder or quieter within some seconds, 0.3 if you don't say it.
   * Loops of the same length run in step with each other, such as the bass and the drums of one piece, whenever each
   * is asked for. As long as one of them is heard in a scene, HomeDarts keeps its own music out: the ticking at the
   * end of a match, the march and the band.
   */
  play(sound: string, options?: { loop?: boolean; volume?: number }): { stop(): void; volume(value: number, seconds?: number): void };
  /**
   * Says besides whether the sound is music, which HomeDarts takes for granted of one with `loop` and of no other. A
   * crowd or the rain says `music: false`, and HomeDarts' own music stays in; a tune that plays once and should have
   * the room to itself, such as one for the walk-on, says `music: true`. In a skin with `music`, a loop is no music
   * either, unless it says so. In a moment, it changes nothing, and an older HomeDarts takes no
   * notice of it.
   */
  play(sound: string, options: { loop?: boolean; volume?: number; music?: boolean }): { stop(): void; volume(value: number, seconds?: number): void };
  /** What the scene or the moment does with the `music` of the skin. */
  readonly music: MusicUi;
  /**
   * Calls `callback` once after so many milliseconds, such as for the next blink of something that is still
   * otherwise. The clock stands still while nobody sees the page, and ends with the scene or the moment, or with
   * `stop()`. An error in it is reported as one of `frame` is.
   */
  after(milliseconds: number, callback: () => unknown): { stop(): void };
  /**
   * The size of the place in CSS pixels, now: of the scene, or of the moment, which can be larger or smaller than
   * the scene (`state.room`), such as over the whole screen. `update` tells of another one with the cause `size`.
   */
  readonly room: { readonly width: number; readonly height: number };
  /** Ends when the scene goes: `addEventListener(…, { signal: ui.signal })`, `fetch(…, { signal: ui.signal })`. */
  readonly signal: AbortSignal;
}

/* ------------------------------------------------------------------------------------------- *
 * Pages
 * ------------------------------------------------------------------------------------------- */

/**
 * A page lies over the whole scoreboard until somebody closes it: give it a button with `data-close`, which does that
 * by itself, as `ui.close()` and Escape do. A page without one gets a ✕ of the card. The game goes on below. A page
 * that fails goes, and the console names the skin.
 *
 * With `intro`, `outro` or `newGame`, it opens by itself, unless a page is open. Of several pages with the same one,
 * the first counts.
 */
export interface Page {
  /**
   * The words of its button, the first one in the menu of the card, or at its top where somebody switched the menu
   * off. Without a name, only `ui.open` opens the page.
   */
  name?: LocalText;
  /**
   * Opens with a new game, before its first dart, and goes with that dart. Not when the scoreboard opens in the
   * middle of a game.
   */
  intro?: boolean;
  /**
   * Opens once a game is over, and goes when the next one starts or the game goes on after a correction. Not when the
   * scoreboard opens after the end. Leave the ground of `root` clear where the result should show through.
   */
  outro?: boolean;
  /**
   * Opens in the place of the new game screen of HomeDarts: for a tap on the button for a new game, and by itself a
   * while after a game. One that opened by itself goes with the next dart, and each goes when a game starts elsewhere
   * or the board offers none any more, also where `ui.open` has led on from it. Lead to the new game screen with
   * `ui.newGame()`, as only that has tournaments; it also opens where the page fails.
   */
  newGame?: boolean;
  /**
   * The page opens. `root` is its empty room, a size container that scrolls. `state` is `null` without a game. Where it
   * waits for a file, draw something before that: a page that is still empty after three seconds counts as failed.
   */
  mount(root: HTMLElement, state: GameState | null, ui: PageUi): LivePage | void | Promise<LivePage | void>;
}

export interface LivePage {
  /** The card has news, such as a dart or a game that begins or ends: often, so change only what is new. */
  update?(state: GameState | null, ui: PageUi): void;
  /** The page is closed. `ui.signal`, `ui.frame` and its sounds have ended by themselves. */
  destroy?(): void;
}

/** What a page has besides. */
export interface PageUi extends LivingUi {
  /** Closes the page. */
  close(): void;
  /** Opens another one of `pages` in its place. */
  open(page: string): void;
  /**
   * Closes the page and starts a game on the board, for a tap of somebody, or after a countdown that they see and can
   * stop. `false` where it doesn't: a game that the board doesn't offer, one that is being played without `replace`, or
   * a refusal, which the new game screen explains. With more `players` than the game has seats, that screen opens as
   * well and shows who would sit out: `maxPlayers` of `games()` tells it before.
   */
  start(game: GameStart): Promise<boolean>;
  /** Closes the page and opens the new game screen of HomeDarts, which also has tournaments and ends a game. */
  newGame(): void;
  /**
   * The games that the board offers now, without those that the user has left out, in the order of the new game screen.
   * Empty where nobody may start one.
   */
  games(): OfferedGame[];
  /**
   * The picture of a game for `ui.html`: yours from `pictures`, which moves if it can, or that of the card. It is a
   * square as wide as its place, without words, as the element `homedarts-picture`: your `styles` give it `width`,
   * `border-radius` and `object-fit`.
   */
  picture(game: string): Html;
  /** The players that the board knows, those at home first. `average` is that of three darts. */
  people(): { name: string; picture: string | null; home: boolean; average: number | null }[];
  /**
   * Draws the order of the players, and who plays with whom where they are four with the bot: at random, with other
   * partners, or as two teams as even as their averages make them. With `null`, they stay as they are. Give the
   * `starts` as well where somebody has a start score of their own, and take both to `start`.
   */
  arrange(draw: "shuffle" | "partners" | "even" | null, lineup: { players?: string[]; bot?: number | "adaptive"; starts?: number[] }): Lineup;
  /**
   * The nicknames of the players of a new game, in the order of `players`, as the game that `start` begins shows
   * them: `null` for whoever has none. A guest, `""` as in `GameStart`, gets one for the seat. With `roll`, one of
   * them gets another one: 0 is the first of `players`. It takes the place of one that somebody typed, so a page
   * rolls once for each click in it, while it is open, and otherwise gets the nicknames as they are.
   */
  nicknames(players: string[], options?: { roll?: number }): Promise<(string | null)[]>;
  /**
   * What the new game screen would begin with: the last game with its players and its rules, for `start`, as it is or
   * with another `game`. `null` where nobody may start one.
   */
  lastGame(): GameStart | null;
}

/**
 * A picture of a game that moves. The still one is there at once, and stays where somebody wants less motion or the
 * light effects, on a slow device and where the moving one doesn't load. No more than three flashes a second: faster
 * ones can give people with epilepsy a seizure.
 */
export interface MovingPicture {
  still: string;
  /**
   * A film without sound, which runs in a loop, as MP4 or WebM, or a GIF, an animated WebP or AVIF, in the shape of the
   * still one. A film often has a tenth of the size of a GIF.
   */
  moving: string;
}

/** A game that the board offers. */
export interface OfferedGame {
  id: string;
  /** In the language of the card. */
  name: string;
  /** `more` are those that this HomeDarts doesn't know yet. New ones can come. */
  group: "x01" | "cricket" | "party" | "training" | "more" | (string & {});
  minPlayers: number;
  /** With the bot, which takes a seat. */
  maxPlayers: number;
  /** Whether four can play it as two teams. */
  teams: boolean;
  /** Whether the bot plays it. */
  bot: boolean;
  /** The rules that it can be played by, with that of the game itself first. */
  options: GameOption[];
}

/** A rule of a game, in words for somebody who doesn't know darts. */
export interface GameOption {
  /** What it is called in `GameStart`. New ones can come. */
  key: string;
  /** In the language of the card. */
  name: string;
  /** As the last game had it. */
  value: OptionValue;
  /** As it is played by most. */
  usual: OptionValue;
  /** What it can be. `about` says in half a sentence what that means, but where a rule is off. */
  values: { value: OptionValue; name: string; about: string | null }[];
}
export type OptionValue = string | number | boolean | null;

/** Who plays, for `start`, and with whom. */
export interface Lineup {
  players: string[];
  /** Everybody's own start score, which goes along with its player, and that of the bot after them; 0 is that of the game. */
  starts: number[];
  /** The two teams where they are four; the bot is `null`. */
  pairs: (string | null)[][] | null;
  /** What each team scores with three darts on average; `null` where nobody has an average. */
  averages: number[] | null;
  /** Who has no average yet, which makes even teams a guess. */
  unknown: string[];
}

/** A game to start. What you leave out stays as the last game had it, but for the players, the legs, the sets, the teams and the bot. */
export interface GameStart {
  /** One of `ui.games()`: its `id`. */
  game: string;
  /** Their names in the order of throwing. Default: one player without a name. */
  players?: string[];
  /** Default: 1. */
  legs?: number;
  /** Default: 1. */
  sets?: number;
  /** Two teams of two, with four players: the first and the third play together. */
  teams?: boolean;
  /**
   * The bot: its 3-dart average from 5 to 120, `adaptive` for the one that adapts to its players, or 0 without it, which
   * is the default. It keeps its name in a rematch, the last game once more with the same players, and has another one in
   * every other game.
   */
  bot?: number | "adaptive";
  /** How the bot that adapts plays against them. */
  botMood?: "kind" | "even" | "tough";
  /**
   * Start scores of their own in X01, in the order of `players` and with that of the bot after them; 0 is that of the
   * game. A team plays from that of its first player, so in teams the first two count. Default: the same for all.
   */
  starts?: number[];
  /** How a leg of X01 opens and how it ends, as one of Gotcha does. */
  in?: "straight" | "double" | "master";
  out?: "straight" | "double" | "master";
  /** What the outer bull scores in X01. */
  outerBull?: 25 | 50;
  /** The last round of a leg of X01, up to 50, after which the lowest score wins; `null` without a limit. */
  rounds?: number | null;
  /** Whether a throw at the bull decides who begins, with two players or more. */
  bullOff?: boolean;
  /** Whether three in a bed counts in Wild Mouse. */
  threeInABed?: boolean;
  /** Whether a leg of Killer, Round the World or Gotcha has a last round; against the bot, it always has. */
  lastRound?: boolean;
  /** Of Golf. */
  holes?: 9 | 18;
  /** Of Count-Up, up to 20. */
  countUpRounds?: number;
  /** Of Gotcha, from 101 to 1001. */
  targetScore?: number;
  /** Of the targets in Round the World. */
  order?: "ascending" | "descending" | "random";
  /** Whether a visit without a hit halves the points in Bermuda. */
  halveOnMiss?: boolean;
  /** Whether in Gotcha the same last two digits send the leader back as well, from 100 points behind. */
  sameDigits?: boolean;
  /** Whether in Gotcha whoever is 100 points behind gets a number for the visit that sends the leader back. */
  joker?: boolean;
  /** Ends a game that is being played: ask before. */
  replace?: boolean;
}

/** The texts that stay. The card has more, but only these are promised. @open */
export type TextKey =
  | "bot"
  | "score_player"
  | "score_legs"
  | "score_sets"
  | "score_turn"
  | "score_draw"
  | "winner"
  | "out"
  | "bust"
  | "bust_short"
  | "game_shot"
  | "no_checkout"
  | "status_takeout"
  | "leg_darts"
  | "average"
  | "playoff"
  | "cricket_points"
  | "cricket_mpr"
  | "golf_hole"
  | "baseball_inning"
  | "drill_round"
  | "drill_visit"
  | "drill_points"
  | "drill_hits"
  | "drill_checked"
  | "drill_best"
  | "drill_part"
  | "next_player"
  | "gotcha_ahead"
  | `trick_${string}`;

/* ------------------------------------------------------------------------------------------- *
 * The state of the running game
 * ------------------------------------------------------------------------------------------- */

/** Everything that a scene of the running game can know. */
export interface GameState {
  /** Which scene the state is for. @open */
  scene: "game";
  game: Game;
  /** Legs, sets and who won; `null` in a training game, which has neither. */
  match: Match | null;
  /** The darts in the board, 0 to 3, in the order in which they landed. They stay until they are pulled, also after a bust and after the winning dart. */
  darts: Dart[];
  visit: Visit;
  board: Board;
  room: Room;
  /**
   * What the evening has brought so far, over all games of this board: for a finale, a table of the evening, or a gag that
   * comes back.
   * @preview
   */
  evening: Evening;
}

/** A game that is being played, or that is over and still on the board: narrow it with `kind` or `mode`. */
export type Game = X01Game | CricketGame | PartyGame | TrainingGame | BullOffGame;

/** All games of this version. @open Return `null` for a kind that you don't know, or draw it with `sides`. */
export type Kind = Game["kind"];

interface GameBase {
  /** Changes with every match and every training game, also with a rematch. The same on all screens of the board. */
  id: string;
  /** The name of the game in the language of the card: `501`, `Killer`, `Bob's 27`. */
  name: string;
  /** What a scoreboard has a column for, in the order of throwing: each player, or each of the two teams. At least one, and at most `maxPlayers`. */
  sides: Side[];
  /** Every player, in the order of the seats. */
  players: Player[];
  /** The most that this game takes: 4 in X01 and Cricket, 8 in the party games, 1 in training. A layout for that many always fits. */
  maxPlayers: number;
  /** Who throws; `null` once the game is over: `match.result.winners` says who won then. */
  up: Player | null;
  /**
   * Who throws once the darts are pulled, as it stands: a dart that decides the leg changes it. In
   * Killer, whoever is out is passed over. `null` where nobody does, alone and in training, and while it
   * isn't decided: in the bull-off, and in the last visit of a leg with a limit of rounds.
   */
  next: Player | null;
  /** The words that the card has for the moment, in its language: the way to finish, the target, `Bust`, `Game shot`. They belong to the side that is `up`, or once a training game is over, say how it went. `""` where there are none. */
  note: string;
  /**
   * What the note is about; `null` where there is none.
   *
   * - `aim`: what to do now, such as `T20 T19 D12`, `D16` in a training game, `Any double`, `Throw for your number`
   * - `bust`, `won`: the visit went too far, or won the leg
   * - `info`: anything else, such as `No checkout possible` or how a training game went
   * @open Treat a value that you don't know as `info`.
   */
  noteKind: "aim" | "bust" | "won" | "info" | null;
  /** The note in few letters, for little room: `Bust` for `Bust: no final double`. The same as `note` where that is short already. A route stays whole. */
  shortNote: string;
  /** The beds to aim at next, as the card marks them: the next bed of the route, every bed of a number, the doubles that a killer hunts. Empty where there is nothing to aim at. */
  aim: Bed[];
  /**
   * How close the leg is to its end, from 0 before its first dart to 1 once somebody has won it: the share that whoever is
   * furthest has done, such as 0.8 for 100 left of 501, or in a game with rounds the share of its visits. For music that
   * grows, or light that narrows. It changes with a dart and never because the darts are pulled, but for a leg that its
   * last round decides, which is won with that. It can fall, such as when Gotcha sends somebody back. In a training game it counts the steps, and is 0 where the game never ends.
   */
  progress: number;
  /** Nothing more is thrown: the match is over, or the training game is finished. The darts that decided it are pulled. */
  over: boolean;
}

interface Standing {
  /** The same from the start of a match to its end, also when seats move up or a player gets another name. Use it for `data-key`. */
  key: string;
  /** The name to show, never empty: `Alex`, `Player 2`, `Nora (Bot)` for the bot, or `Alex & Kim` for a team. */
  name: string;
  /** At the board now. */
  up: boolean;
  /** Has won the leg with the darts in the board, or the match. */
  won: boolean;
  /** Out of the game (Killer), or not among the players of the extra rounds after a tie. */
  out: boolean;
  /**
   * The one big number: what is left in X01 and the checkout trainings, the points in all other games
   * that have them, the lives in Killer, the targets done in Around the Clock and the doubles training.
   * `null` in the bull-off.
   */
  score: number | null;
  /** Legs won in the current set, and once the match is over those of the set that decided it. Alone, they count up. */
  legs: number;
  sets: number;
  /**
   * How far ahead in this leg, from 0 to 1, in every game alike: how many good visits the best of the others needs to
   * catch up. 1 is five of them, or the whole leg where that is shorter, and whoever has won the leg. 0 for everybody
   * who is behind or level, alone and in the bull-off. It changes when `game.progress` does.
   */
  lead: number;
}

/** A column of the scoreboard. It has the values of its player, or those that both partners share. */
export interface Side extends Standing {
  /** One player, or both partners of a team. */
  players: Player[];
}

export interface Player extends Standing {
  /** The nickname for the show, such as `Lightning Lisa`, in the language of the game, up to 32 characters; `null` without one and for the bot. It never replaces `name`. */
  nickname: string | null;
  /** Whether somebody celebrates a birthday this evening. Give them something small, such as a hat. Nothing says which day it is. */
  celebrates: boolean;
  /** The place in the order of throwing, from 1. It can change when somebody goes home, `key` doesn't. */
  seat: number;
  /** Whether somebody gave the name. `false` for a guest without one and for the bot. */
  named: boolean;
  /** The 3-dart average that the bot plays with now; `null` for a person. One that adapts to its players changes it with their visits. */
  bot: number | null;
  /** The bot as an opponent; `null` for a person. */
  rival: Rival | null;
  /** The address of the player's photo, else of the picture of their person. Only this page can open it. */
  avatar: string | null;
  /** The little dart of the player, for the figures of your scenes. */
  dart: HeroDart;
  /** 1 or 2 in a team match. */
  team: 1 | 2 | null;
}

/** Who the bot is, and how it goes along with its players. */
export interface Rival {
  /** Its first name as somebody says it, such as `Nora`; `name` of the player is `Nora (Bot)`. `null` for a bot without a name. */
  name: string | null;
  /**
   * The player that it is: somebody who throws for the first time, a beginner, one of the pub, of a club, or a pro.
   * `null` for one that adapts, and for a level between them. @open Show the level of a figure that you don't know.
   */
  figure: "first_time" | "beginner" | "pub" | "club" | "pro" | null;
  /** It plays about as well as its players do now, and goes along with them after every visit. */
  adapts: boolean;
  /** How it plays against them, where it adapts: it lets them win more often, plays even, or challenges them. */
  mood: "kind" | "even" | "tough" | null;
  /** It has sped up or slackened with the last visit of a player. Show it small: a skin of your own draws its own arrow. */
  trend: "up" | "down" | null;
  /** Nobody gets anywhere, so it has taken a step closer to the board. The card says that its players may, too. */
  closer: boolean;
  /**
   * In Killer and in Gotcha, while it is at the board: the seat of the player whose life or whose points that dart is to cost.
   * It goes for somebody else with every visit, and `game.aim` has the bed. `null` while it is after nobody.
   */
  after: number | null;
}

/**
 * The dart of a player as they dressed it, or as their name has decided: a hero for your scenes. Draw what you like of it: the
 * color alone tells the players apart, as no two of a game have the same without choosing it.
 */
export interface HeroDart {
  /** The color of its flight, as `#rrggbb`. */
  color: string;
  /** `robot` is the bot's. @open Draw a face that you don't know as `happy`. */
  face: "happy" | "cool" | "cheeky" | "starry" | "grumpy" | "moustache" | "amazed" | "cyclops" | "robot";
  /** `antenna` is the bot's. @open Leave out a hat that you don't know. */
  hat: "none" | "cap" | "wool" | "crown" | "cowboy" | "propeller" | "chef" | "viking" | "antenna";
  /**
   * What the evening does to it just now: `hot` after three good visits in a row, `plaster` after a bust until the next visit that
   * counts, `sleepy` late at night until a visit of 100 wakes it, or a good one without points. Empty most of the time. @open
   */
  now: ("hot" | "plaster" | "sleepy")[];
  /** What it has for good: a `cape` since the first 180. @open */
  earned: "cape"[];
}

export interface Match {
  /** Legs that win a set, and sets that win the match. 1 and 1 is a single leg. */
  legsToWin: number;
  setsToWin: number;
  /** The leg being played, counted through the whole match from 1. A leg that ended in a tie and is played again counts as a new one. */
  leg: number;
  /** Who threw first in this leg; `null` in the bull-off, which decides it. */
  starter: Player | null;
  /** No dart of the match has landed yet. */
  fresh: boolean;
  /** The most that the next dart can decide for the player at the board: hold your breath. `null` where it can't win the leg, and once the visit is done. */
  stakes: "leg" | "set" | "match" | null;
  /**
   * Every bed that decides what `stakes` says: one double in most finishes, several in Cricket, with straight or master
   * out, and with the last dart of the last round. There `MISS` is among them where any dart is enough. Empty while
   * `stakes` is `null`.
   */
  stakesBeds: Bed[];
  /** Who won, from the dart that decides it; `null` while the leg goes on. */
  result: Result | null;
  /** The leg before this one in the same match, to show how it ended: the next one begins as soon as the darts are pulled. */
  lastLeg: LastLeg | null;
  /** The match of a tournament, with the words of the header: `Tournament · Semi-final · Match 2 of 3`. */
  tournament: { name: string } | null;
}

/** Who won the leg, and what the leg decides. */
export interface Result {
  /** The most that the leg decides: a leg that decides the match says `match`. */
  decides: "leg" | "set" | "match";
  /** Both partners of a team, nobody in a draw. Not always who threw: in Killer and in Cut-Throat, a dart can make somebody else win. */
  winners: Player[];
  /** A match of a tournament that ended level. */
  draw: boolean;
  /** `false` from the deciding dart until the darts are pulled: until then, a correction can take the result back. */
  final: boolean;
}

export interface LastLeg {
  /** Its number, see `match.leg`. */
  leg: number;
  winners: Player[];
  /** Nobody won, and the leg is played again. */
  tied: boolean;
  /** The darts of the winner, in a team those of both; `null` after a tie. */
  darts: number | null;
  /** The score checked out with the last visit; `null` in other games, and where the round limit decided. */
  checkout: number | null;
}

/* --- The evening ------------------------------------------------------------------------------- */

/**
 * The integration remembers it for all screens of the board: nothing to count and nothing to store. An evening begins with
 * the first dart of a game and goes on over all games, also after a restart. After six hours without a dart, the next one
 * begins another, and until then the last one is still here. The visit in the board counts already; a correction and an undo
 * take back what they take back, and darts that stay in the board overnight end nothing. Users can forget it at any time.
 */
export interface Evening {
  /** When its first dart landed, as `Date.now()` counts; `null` before it. Another time is another evening. */
  began: number | null;
  /** When the newest dart of the last visit landed. Six hours after it, the evening is over, though it still shows. */
  lastVisit: number | null;
  /** The legs that were played to their end, also those that ended in a tie, and the matches. */
  legs: number;
  matches: number;
  /** Everybody who took part, in the order in which they came to the board. */
  players: EveningPlayer[];
  /** Who has won the most matches, and of those the most legs: several while they are level, nobody where all are. */
  leaders: EveningPlayer[];
  /**
   * The tricks that this scoreboard has told, once for each player, the newest last: the figures for a finale. The last 24 of each
   * `level`, so that a scoreboard with few of them loses none to those that it never showed.
   */
  tricks: EveningTrick[];
  /** The last 32 big moments, once for each player, the newest last. */
  moments: EveningMoment[];
  /**
   * How full the party meter is, 0 to 1: everybody fills it together. It stays 1 for as long as its fever lasts, and is 0 where
   * this scoreboard has none. The card draws it, unless the skin does, see `draws`.
   */
  meter: number;
  /** The minute in which every surprise is golden: when it began and when it ends, as `Date.now()` counts. `null` without one. */
  fever: { began: number; until: number } | null;
}

export interface EveningPlayer {
  /**
   * The same for the whole evening: over all games, in another seat, with another name, and for a guest without one. Only where
   * two names turn out to be one player, the second key goes. The `key` of a player in a game is another one.
   */
  key: string;
  /** Never empty. A guest without a name is `Player 2` as in the game, by the seat of now, and `Guest 1` once that is gone. */
  name: string;
  named: boolean;
  bot: boolean;
  avatar: string | null;
  dart: HeroDart;
  /** The same person in the game that is played now; `null` for whoever sits it out. */
  player: Player | null;
  /** Against somebody: whoever plays alone wins against nobody. */
  legsWon: number;
  matchesWon: number;
  /** The most points that a visit scored in X01 and in the training *99 at treble 20*; `null` without any. */
  highestVisit: number | null;
}

export interface EveningTrick {
  trick: Trick;
  mood: TrickEvent["mood"];
  player: EveningPlayer;
  /** How often it came. */
  times: number;
  /** It came in gold at least once. */
  golden: boolean;
  /** When it came last, as `Date.now()` counts. */
  at: number;
}

export interface EveningMoment {
  /**
   * - `visit_100`, `visit_140`, `visit_180`: a visit of so many points or more, up to the next of them
   * - `finish_100`: a finish of 100 or more
   * - `nine_marks`: nine marks in one visit of Cricket
   * - `shanghai`: a leg won with one
   * - `knockout`: somebody put out of the game in Killer
   * @open Ignore a type that you don't know.
   */
  type: "visit_100" | "visit_140" | "visit_180" | "finish_100" | "nine_marks" | "shanghai" | "knockout";
  player: EveningPlayer;
  times: number;
  /** The best of them: the points, the finish or the marks; `null` where there is no such number. */
  value: number | null;
  /** When it came last, as `Date.now()` counts. */
  at: number;
}

/* --- The board --------------------------------------------------------------------------------- */

/** A bed: S, D or T with the number, `25` for the outer bull, `BULL` for the bullseye, `MISS` for everything outside the double ring. */
export type Bed = `${"S" | "D" | "T"}${BoardNumber}` | "25" | "BULL" | "MISS";

export type BoardNumber = 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20;

/** What a game wants to be hit: any bed of a number (`"20"`), any of a kind, or one bed (`"D16"`, `"BULL"` for the bullseye alone). `ui.target` writes it, and `game.aim` has the beds. */
export type Target = `${BoardNumber}` | "any_bull" | "any_double" | "any_treble" | "three_in_a_bed" | Bed;

/**
 * What a visit or a dart is worth in the game that is played, whatever its beds are: a treble 18, a single 18 and the
 * bull are 122 points on the board, but six marks in Cricket. Say `words`, and it is right in every game.
 */
export interface Worth {
  /** How many. Below 0 for a visit that halves the score or costs a double, and for the own life that a killer hits. */
  value: number;
  /**
   * What the game counts:
   *
   * - `points`: X01, Count-Up, Halve-It and all others that go by points; 0 for a bust, and before the opening double
   * - `marks`: every game of Cricket, only those that closed a number or scored
   * - `strokes`: Golf, where the last dart counts. `runs`: Baseball
   * - `lives`: Killer, what a killer took from the others; the own life only where nothing else was hit. Before that `killer`,
   *   1 for the dart that makes one, and while the numbers are chosen `number`, the number that the dart picked, or 0
   * - `hits`: the targets done in Round the World, Around the Clock and the doubles training
   * @open Say `words` for one that you don't know.
   */
  unit: "points" | "marks" | "strokes" | "runs" | "lives" | "killer" | "number" | "hits";
  /** The same in the language of the card, as its tile *Visit* says it: `6 marks`, `1 stroke`, `No runs`, `Killer`. Points are their number alone: `26`. */
  words: string;
}

export interface Dart {
  /** `null` for a dart of a visit that was entered as its score: only the points of the visit are known. */
  bed: Bed | null;
  /** 0 for a miss, 25 for both beds of the bull. */
  number: number;
  /** 0 for a miss. */
  multiplier: 0 | 1 | 2 | 3;
  /** What the bed is worth, whether or not the game counts it. 50 for the outer bull with the bull mode 50/50. */
  points: number;
  /** What it is worth in the game, as the card says it below the bed. `null` for a dart that was thrown before the game began. */
  worth: Worth | null;
  /**
   * Where it landed, seen from the front: 0, 0 is the middle, `y` grows towards the 20 and `x` towards
   * the 6. 1 is the outer edge of the double ring, so a miss lies beyond it. `null` where nobody
   * measured it, such as on a dartboard without cameras.
   */
  x: number | null;
  y: number | null;
  /**
   * It counts nothing: on a number that nobody needs any more, thrown before the game began, or in the
   * bull-off beside the one dart that each player has. Draw it grey, or leave it out.
   */
  dead: boolean;
}

/** The darts in the board as the game counts them so far. */
export interface Visit {
  /** Grows with every visit. The same again when a visit is taken back. */
  id: number;
  /** What the beds are worth together, whatever the game makes of them; in the bull-off, that of the one dart that counts. */
  points: number;
  /**
   * What the game counts of it: the points that come off in X01 (0 for a bust), or the points, runs or
   * strokes that come on; below 0 for a visit that halves the score. In a `playoff` of Killer, Round the
   * World and Gotcha, the points of its beds, which decide there. `null` where a visit has no such number: in
   * Cricket (see `marks`), Killer before a `playoff`, the bull-off and the training games, and once the match
   * is over.
   */
  scored: number | null;
  /** The marks in Cricket; `null` elsewhere. */
  marks: number | null;
  /** What it is worth in the game so far: say this wherever you say what a visit was. `null` before its first dart and in the bull-off. */
  worth: Worth | null;
  /**
   * How great it is by what it is worth, for what you celebrate: 3 for the most there is, a 180 or nine marks, 2 from 140 points or
   * seven marks on, 1 from 100 points or five marks, else 0. Points that the game doesn't count are never great.
   */
  great: 0 | 1 | 2 | 3;
  /** It went too far and counts nothing: X01, Gotcha and the checkout trainings. */
  bust: boolean;
  /** Nothing more can be thrown in it; the darts wait to be pulled. */
  done: boolean;
  /** What it has done so far. An event goes again when a correction or an undo takes back what brought it. */
  events: GameEvent[];
}

export interface Board {
  /** As the header shows it between games. */
  name: string;
  /**
   * - `ready`: throw
   * - `takeout`: the darts have to be pulled
   * - `calibrating`, `stopped`, `problem`, `offline`: the board counts no darts now
   *
   * The card says so itself, with a large band above the scene once it lasts, so words of yours such as "your throw" should
   * go then. @open Treat a value that you don't know as `unknown`.
   */
  status: "ready" | "takeout" | "calibrating" | "stopped" | "problem" | "offline" | "unknown";
  /** A dartboard without Autodarts: the players enter their darts themselves. */
  byHand: boolean;
}

/** The place that the scene has: from 1850 × 730 on a TV down to 360 × 110 on a phone with the board of the keypad open, and never less than 96 of height. */
export interface Room {
  /** In CSS pixels. A living scene hears of another size with the cause `size`. */
  width: number;
  height: number;
  /** What stands beside or below the scene. @open Anything but `null` takes room. */
  keypad: "keys" | "board" | null;
  /** On a dashboard, alone on the screen, or on a TV by Cast. @open Treat a value that you don't know as `card`. */
  screen: "card" | "full" | "cast";
  /** In the card editor and the card picker. */
  preview: boolean;
}

/* --- A training plan --------------------------------------------------------------------------- */

/** What a training plan brought: everything that a scene of its result can know. */
export interface PlanResult {
  /** Which scene the state is for. @open */
  scene: "planResult";
  /** The name of the plan, in the language of the user where it comes with HomeDarts. */
  name: string;
  /** How it ended, in the language of the user: `Alex has done the training!`, or `2 of 4 steps done!`. */
  note: string;
  /** Who trained; `null` without a name. */
  player: { name: string; avatar: string | null } | null;
  /** Whether it was played to its end. */
  completed: boolean;
  /** Darts thrown in the whole plan. */
  darts: number;
  /** How long it took, without the pauses; `null` for less than half a minute. */
  minutes: number | null;
  /** On how many days in a row the player has trained, with today. */
  streak: number;
  /** The steps of the plan. `steps` has those that were played or skipped, 1 to 12. */
  count: number;
  steps: PlanStep[];
  /** What to practise next, as the button of the card says it: the training and why. `null` where the card offers none. */
  next: { name: string; note: string } | null;
  room: Room;
}

export interface PlanStep {
  /** The training game, such as `doubles`. */
  kind: TrainingGame["kind"];
  /** Its name, in the language of the user. */
  name: string;
  /** The number that tells how good the step was, and what it counts. With `darts`, fewer are better. */
  value: number;
  unit: "darts" | "hits" | "checkouts" | "points";
  /** With `checkouts`, how many finishes were tried; else `null`. */
  attempts: number | null;
  /** The best before this step, in the same unit; `null` where there was none. */
  best: number | null;
  /** Whether that is the best of the board, as nothing is known of the player. */
  boardBest: boolean;
  /** Whether the value is better than that. */
  newBest: boolean;
  /** The player has never played this training game before. */
  first: boolean;
  /** Darts thrown in the step. */
  darts: number;
  /** How many of them hit, in percent; `null` in a game that doesn't count that. */
  hitRate: number | null;
  /** It was skipped, or the plan was stopped in the middle of it: neither compares with a best. */
  skipped: boolean;
  stopped: boolean;
}

/* --- X01 --------------------------------------------------------------------------------------- */

interface X01Values {
  /** With the darts in the board. After a bust, what it was before. The same as `score`. */
  remaining: number;
  /** What the leg started from: `game.start`, or a score of their own. */
  start: number;
  /** Scoring has begun. Always `true` with `in: "straight"`. */
  opened: boolean;
}

export interface X01Player extends Player, X01Values {
  /** The 3-dart average of the match, with the darts in the board; `null` before the first dart. */
  average: number | null;
}

export interface X01Side extends Side, X01Values {
  players: X01Player[];
}

export interface X01Game extends GameBase {
  mode: "x01";
  kind: "x01";
  /** 101 to 1001. */
  start: number;
  sides: X01Side[];
  players: X01Player[];
  up: X01Player | null;
  next: X01Player | null;
  /** What the player at the board had before this visit. */
  from: number;
  /**
   * The beds for the darts left, which finish the leg, or prepare it where they can't. After a bust or the
   * third dart, those of the next visit. Empty where there is no way, before the opening double, and
   * once the leg is won.
   */
  route: Bed[];
  /** What the route leaves: 0 when it finishes the leg. `null` without a route. */
  leaves: number | null;
  in: "straight" | "double" | "master";
  out: "straight" | "double" | "master";
  /** What the outer bull scores. */
  outerBull: 25 | 50;
  /** The round of the leg, from 1, and the last one, after which the lowest score wins; `null` without a limit. After a tie, `round` goes beyond `rounds`. */
  round: number;
  rounds: number | null;
}

/* --- Cricket ----------------------------------------------------------------------------------- */

interface CricketValues {
  /** One for each row, in the order of `rows`; 3 is closed. */
  marks: (0 | 1 | 2 | 3)[];
  /** The same as `score`. */
  points: number;
}

export interface CricketPlayer extends Player, CricketValues {
  /** Marks per round in the match; `null` before the first dart. */
  mpr: number | null;
}

export interface CricketSide extends Side, CricketValues {
  players: CricketPlayer[];
}

export interface CricketRow {
  /** As the chalkboard of the card names it: `20`, `Bull`, `Doubles`, or `?` for a hidden number. */
  name: string;
  /** `null` for a number of Hidden Cricket that no dart has found yet. */
  target: Target | null;
  /** Closed by everybody: nobody scores on it any more. */
  dead: boolean;
}

export interface CricketGame extends GameBase {
  mode: "cricket";
  /** @open */
  kind: "cricket" | "cut_throat" | "tactics" | "wild_mouse" | "random_cricket" | "hidden_cricket";
  sides: CricketSide[];
  players: CricketPlayer[];
  up: CricketPlayer | null;
  next: CricketPlayer | null;
  /** What the game closes, in the order of the chalkboard. */
  rows: CricketRow[];
  /** The row to aim at next, as its place in `rows`; `null` where there is none, and in Hidden Cricket while only hidden numbers are left. */
  aimRow: number | null;
  /** The fewest points win: Cut-Throat. */
  lowestWins: boolean;
}

/* --- Party games ------------------------------------------------------------------------------- */

export type PartyGame =
  | ShanghaiGame
  | HalveItGame
  | KillerGame
  | ScorecardGame
  | CountUpGame
  | RoundTheWorldGame
  | GotchaGame;

interface PartyValues {
  /** With the darts in the board: points, runs in Baseball, strokes in Golf. The same as `score`, but always 0 in Killer. */
  points: number;
}

export interface PartyPlayer extends Player, PartyValues {}

export interface PartySide extends Side, PartyValues {
  players: PartyPlayer[];
}

interface PartyBase extends GameBase {
  mode: "party";
  sides: PartySide[];
  players: PartyPlayer[];
  up: PartyPlayer | null;
  next: PartyPlayer | null;
  /** What the player at the board aims at; `null` where the game has no target, for a killer, who hunts all others (see `aim`), and once the leg is decided. */
  target: Target | null;
  /** The fewest points win: Golf. */
  lowestWins: boolean;
}

/** A game with a fixed number of rounds. */
interface RoundsBase extends PartyBase {
  /** From 1. */
  round: number;
  rounds: number;
}

/** The numbers 1 to 7; a single, a double and a treble of the number in one visit win at once. */
export interface ShanghaiGame extends RoundsBase {
  kind: "shanghai";
}

/** A visit without a hit halves the score. */
export interface HalveItGame extends RoundsBase {
  kind: "halve_it" | "bermuda";
  /** `false` in Bermuda played without halving. */
  halves: boolean;
}

interface ExtraRound {
  /** The points in this extra round of a `playoff`, `null` before the first dart. */
  shot: number | null;
}

interface KillerValues extends ExtraRound {
  /** The number whose double the others aim at; `null` until it is thrown for. */
  number: BoardNumber | null;
  /** 3 at the start. Without any, the player is `out`. The same as `score`. */
  lives: number;
  /** Has hit the double of the own number and may take lives. `false` for everybody who is `out`. */
  killer: boolean;
}

export interface KillerPlayer extends PartyPlayer, KillerValues {}

export interface KillerSide extends PartySide, KillerValues {
  players: KillerPlayer[];
}

export interface KillerGame extends PartyBase {
  kind: "killer";
  sides: KillerSide[];
  players: KillerPlayer[];
  up: KillerPlayer | null;
  next: KillerPlayer | null;
  /** `choose` while every player throws for a number, then `play`. */
  phase: "choose" | "play";
  /** While the numbers are chosen: the number of the dart in the board, when somebody else has it and it picks nothing. */
  taken: BoardNumber | null;
  /** Only in a leg with a last round, as against the bot: from 1. Whoever is ahead after `rounds` has won. */
  round?: number;
  rounds?: number;
  /** Extra rounds after a tie at the top: `round` goes beyond `rounds`, those who don't play are `out`, the game stands still, and the visit with the most points wins, see `shot`. */
  playoff: boolean;
}

interface ScorecardValues {
  /** Every finished round, without the visit in the board, which is `visit.scored`. */
  scorecard: number[];
}

export interface ScorecardPlayer extends PartyPlayer, ScorecardValues {}

export interface ScorecardSide extends PartySide, ScorecardValues {
  players: ScorecardPlayer[];
}

/** Golf with 9 or 18 holes, and Baseball with 9 innings. In Golf, the last dart of the visit counts, so players stop by pulling their darts. */
export interface ScorecardGame extends RoundsBase {
  kind: "golf" | "baseball";
  sides: ScorecardSide[];
  players: ScorecardPlayer[];
  up: ScorecardPlayer | null;
  next: ScorecardPlayer | null;
  /** Extra rounds after a tie: `round` goes beyond `rounds`, and those who don't play are `out`. */
  playoff: boolean;
}

export interface CountUpGame extends RoundsBase {
  kind: "count_up";
  playoff: boolean;
}

interface RoundTheWorldValues extends ExtraRound {
  /** Targets done. */
  done: number;
}

export interface RoundTheWorldPlayer extends PartyPlayer, RoundTheWorldValues {}

export interface RoundTheWorldSide extends PartySide, RoundTheWorldValues {
  players: RoundTheWorldPlayer[];
}

/** The numbers 1 to 20 in an order that the game keeps to itself, then the bull. */
export interface RoundTheWorldGame extends PartyBase {
  kind: "round_the_world";
  sides: RoundTheWorldSide[];
  players: RoundTheWorldPlayer[];
  up: RoundTheWorldPlayer | null;
  next: RoundTheWorldPlayer | null;
  /** How many targets there are: 21. */
  targets: number;
  /** Only in a leg with a last round, as against the bot: from 1. Whoever has the most targets `done` after `rounds` has won, not the most points. */
  round?: number;
  rounds?: number;
  /** Extra rounds after a tie at the top, as in `KillerGame`: the most points win, see `shot`. */
  playoff: boolean;
}

interface GotchaValues extends ExtraRound {
  /** Points to go. */
  left: number;
  /**
   * How far ahead of whoever is at the board, and what to throw to send this player back to 0. `null` for whoever is level or
   * behind, while the bot throws, in a `playoff` and once the leg is decided.
   */
  chase: GotchaChase | null;
}

/** It moves on with every dart of the visit. */
export interface GotchaChase {
  /** The points that this player is ahead: `ui.t("gotcha_ahead", { points })` says `17 ahead`. */
  points: number;
  /**
   * The beds that score exactly these points with the darts left in the visit: as few darts as can be, singles before doubles, and
   * a treble or the bull only where nothing else gets there. With one bed, the next dart can do it. Empty where the darts don't get there.
   * For the leader, `sameDigits` and `joker` can leave fewer points to throw: the route is the easiest way then, and `points` stays as it is.
   */
  route: Bed[];
}

export interface GotchaPlayer extends PartyPlayer, GotchaValues {}

export interface GotchaSide extends PartySide, GotchaValues {
  players: GotchaPlayer[];
}

/** Count up to exactly the goal. Who lands on the score of somebody else sends that player back to 0. */
export interface GotchaGame extends PartyBase {
  kind: "gotcha";
  sides: GotchaSide[];
  players: GotchaPlayer[];
  up: GotchaPlayer | null;
  next: GotchaPlayer | null;
  /** 101 to 1001. */
  goal: number;
  out: "straight" | "double" | "master";
  /** Only in a leg with a last round, as against the bot: from 1. Whoever is ahead after `rounds` has won. */
  round?: number;
  rounds?: number;
  /** Extra rounds after a tie at the top, as in `KillerGame`: the most points win, see `shot`. */
  playoff: boolean;
}

/* --- Training games ---------------------------------------------------------------------------- */

/** One player trains alone, so `sides` and `players` have one entry. */
export type TrainingGame =
  | TargetTraining
  | BobsGame
  | CheckoutTraining
  | CatchGame
  | JdcGame
  | SinglesTraining
  | TrebleTraining;

interface TrainingBase extends GameBase {
  mode: "training";
  /** The training plan that the game is a step of. */
  plan: { name: string; step: number; steps: number } | null;
}

interface StepsBase extends TrainingBase {
  /** What to hit now; `null` once the last one is done. */
  target: Target | null;
  /** Steps done, and all of them: `done + 1` is the step being played, until `done` is `steps`. */
  done: number;
  steps: number;
  /** Darts thrown in this game. */
  thrown: number;
}

/** Every number and the bull in turn; in `doubles` only their doubles. */
export interface TargetTraining extends StepsBase {
  kind: "around_the_clock" | "doubles";
  /** Percent of the darts that hit; `null` before the first dart. */
  hitRate: number | null;
  /** The fewest darts ever, or in the last ten games. */
  best: number | null;
}

/** One visit at every double. A visit without a hit costs what the double is worth, and at 0 the game is lost. */
export interface BobsGame extends StepsBase {
  kind: "bobs_27";
  /** From 27; can end at 0 or below. */
  points: number;
  hits: number;
  hitRate: number | null;
  /** The game is over because the points ran out. */
  lost: boolean;
  /** The most points. */
  best: number | null;
}

/** What the trainings of the finish have in common: a score to check out in a few visits. */
interface AttemptBase extends TrainingBase {
  /** The score to check out; `null` once the game is finished. */
  goal: number | null;
  /** What is left of it, with the darts in the board. */
  remaining: number | null;
  /** As in X01. */
  route: Bed[];
  leaves: number | null;
  /** The visit of this attempt, from 1, and how many it has. */
  attempt: { visit: number; visits: number };
  /** Checked out: the next goal comes when the darts are pulled. */
  success: boolean;
}

/**
 * A finish in three visits, again and again: by chance in `checkout`; in `checkout_121` from 121 up
 * with every finish, and one down without. It never ends by itself.
 */
export interface CheckoutTraining extends AttemptBase {
  kind: "checkout" | "checkout_121";
  attempts: number;
  successes: number;
  /** Percent; `null` before the first attempt. */
  rate: number | null;
  /** The highest finish. */
  best: number | null;
}

/** 61 to 100 in turn, with two visits each, for points. */
export interface CatchGame extends AttemptBase {
  kind: "catch_40";
  done: number;
  steps: number;
  thrown: number;
  points: number;
  checkouts: number;
  /** The most points. */
  best: number | null;
}

/** The JDC Challenge: 10 to 15, the doubles, 15 to 20. */
export interface JdcGame extends StepsBase {
  kind: "jdc_challenge";
  part: 1 | 2 | 3;
  /** The points of every part. */
  parts: [number, number, number];
  points: number;
  best: number | null;
}

/** One visit at every number, for a point per mark. */
export interface SinglesTraining extends StepsBase {
  kind: "singles";
  points: number;
  hits: number;
  hitRate: number | null;
  best: number | null;
}

/** 99 darts at the treble 20, for points. */
export interface TrebleTraining extends StepsBase {
  kind: "treble_20";
  points: number;
  /** Trebles 20. */
  hits: number;
  hitRate: number | null;
  /** Three darts of it; `null` before the first dart. */
  average: number | null;
  best: number | null;
}

/* --- The bull-off ------------------------------------------------------------------------------ */

/** One dart each at the bull before a match: the closest throws first. */
export interface BullOffGame extends GameBase {
  mode: "bull_off";
  kind: "bull_off";
  /** Two darts were level, and those players throw again. */
  again: boolean;
  /** The darts in throwing order; after a tie only of those who throw again. */
  throws: BullOffThrow[];
  /**
   * Which dart of the visit counts, from 1, as the `dart` of its event: each player has one, the first
   * that stays in the board. `null` until there is one. Every other one in `darts` is `dead`, and once
   * the player has thrown another one after it, `note` says why.
   */
  dart: number | null;
}

export interface BullOffThrow {
  player: Player;
  /** `null` until the player has thrown. */
  bed: Bed | null;
  /** Millimeters from the middle; `null` where the board didn't measure it. */
  distance: number | null;
  /** Nobody is closer so far. Two players lead while they are level. */
  leads: boolean;
}

/* ------------------------------------------------------------------------------------------- *
 * Events
 * ------------------------------------------------------------------------------------------- */

/**
 * What happened, told by the integration once, on every screen of the board alike, however the darts
 * came: thrown, entered on the keypad or played by the bot.
 *
 * `visit.events` has those of the visit in the board: what is true of it now. `change.events` has what
 * is new since the last call: nothing when the page loads, for what happened while the card was away,
 * or for an undo. A correction brings only `leg_won`, `match_won` and `match_drawn`: a winning dart that
 * the board misread still gets its moment.
 *
 * @open Ignore a type that you don't know.
 */
export type GameEvent =
  | DartEvent
  | VisitEvent
  | BustEvent
  | LegWonEvent
  | MatchWonEvent
  | MatchDrawnEvent
  | LegTiedEvent
  | BullOffWonEvent
  | NumberClosedEvent
  | NumberShownEvent
  | NumberClaimedEvent
  | NumberTakenEvent
  | KillerMadeEvent
  | LifeLostEvent
  | PlayerOutEvent
  | ScoreHalvedEvent
  | SentBackEvent
  | TargetDoneEvent
  | CheckoutAttemptEvent
  | DrillFinishedEvent
  | PersonalBestEvent
  | TrickEvent
  | BotPaceEvent
  | BotCloserEvent;

/**
 * The clip that a camera made of a highlight of this game, such as a 180, is recorded: only `moment` hears of it, some
 * seconds later and between two visits, and only where the user wants a replay. `ui.film(event.film)` plays it, also in
 * a frame of your own; with `undefined`, the card plays it with the word *Replay* in its corner.
 */
export interface HighlightEvent {
  type: "highlight";
  /** Grows with every event, as that of the others. */
  id: number;
  /** Whom it shows. */
  player: Player;
  /** The points of the visit that it shows; `null` for a finish. */
  points: number | null;
  /** The finish that it shows, such as 121; `null` for a visit. */
  checkout: number | null;
  /** Another word for it, where an automation of the user says one in place of both. */
  label: string | null;
  /** The address of the clip, for `ui.film`. */
  film: string;
}

interface EventBase {
  /** Grows with every event of the board, so that two of them are never mistaken for one. */
  id: number;
  /** The visit that brought it, see `visit.id`. */
  visit: number;
  /** The dart of the visit that brought it, from 1; `null` where the whole visit or the takeout did. */
  dart: number | null;
  /** Whom it happened to: who threw, won, lost a life or was sent back. */
  player: Player;
}

/** A dart landed. */
export interface DartEvent extends EventBase {
  type: "dart";
  dart: number;
  bed: Bed;
  points: number;
  /** What the player was to hit before it landed: the state already shows the next target. */
  target: Target | null;
}

/** A visit is complete, once for each: with its third dart, a bust or the deciding dart, or when the darts are pulled before. */
export interface VisitEvent extends EventBase {
  type: "visit";
  /** `null` for the beds of a visit that was entered as its score. */
  beds: (Bed | null)[];
  points: number;
  scored: number | null;
  marks: number | null;
  /** As in {@link Visit}: `event.worth.words` is what a moment of it says, and `event.great` whether it is one. `null` in the bull-off. */
  worth: Worth | null;
  great: 0 | 1 | 2 | 3;
  bust: boolean;
  /** How many hundredths of the party meter it brought: 0 for the bot, and where this scoreboard has none. */
  heat: number;
}

export interface BustEvent extends EventBase {
  type: "bust";
}

/** The dart that decides a leg, or the end of its last round. Playing alone, every leg brings one. */
export interface LegWonEvent extends EventBase {
  type: "leg_won";
  winners: Player[];
  decides: "leg" | "set" | "match";
  /**
   * `darts` where the game was played out, `rounds` where the round limit or the last round decided,
   * `shanghai` for a Shanghai, `last_one` in Killer. @open
   */
  how: "darts" | "rounds" | "shanghai" | "last_one";
  /** The score checked out, in X01. */
  checkout: number | null;
  /** The darts of the winner in the leg, in a team those of both. */
  darts: number;
}

/** Follows `leg_won`. */
export interface MatchWonEvent extends EventBase {
  type: "match_won";
  winners: Player[];
}

/** Follows `leg_won` in a match of a tournament that ends level. `player` won its last leg. */
export interface MatchDrawnEvent extends EventBase {
  type: "match_drawn";
}

/** Nobody won the leg, and it is played again: Shanghai, Halve-It and Bermuda. */
export interface LegTiedEvent extends EventBase {
  type: "leg_tied";
}

export interface BullOffWonEvent extends EventBase {
  type: "bull_off_won";
  bed: Bed;
  distance: number | null;
}

/** Three marks on a row of Cricket. */
export interface NumberClosedEvent extends EventBase {
  type: "number_closed";
  /** Its place in `game.rows`. */
  row: number;
  target: Target;
  /** Everybody has closed it now. */
  dead: boolean;
}

/** A dart found a number of Hidden Cricket. */
export interface NumberShownEvent extends EventBase {
  type: "number_shown";
  row: number;
  target: Target;
}

/** Killer: the player has a number now. */
export interface NumberClaimedEvent extends EventBase {
  type: "number_claimed";
  number: BoardNumber;
}

/** Killer: the dart hit the number of somebody else and picks nothing. */
export interface NumberTakenEvent extends EventBase {
  type: "number_taken";
  number: BoardNumber;
  owner: Player;
}

export interface KillerMadeEvent extends EventBase {
  type: "killer_made";
}

export interface LifeLostEvent extends EventBase {
  type: "life_lost";
  /** Who threw. A killer who hits the own double is both. */
  by: Player;
  /** Lives left. */
  lives: number;
}

export interface PlayerOutEvent extends EventBase {
  type: "player_out";
  by: Player;
}

export interface ScoreHalvedEvent extends EventBase {
  type: "score_halved";
  from: number;
  to: number;
}

/** Gotcha: somebody landed on the score of `player`, who starts from 0 again. */
export interface SentBackEvent extends EventBase {
  type: "sent_back";
  by: Player;
  from: number;
}

/** A target is done: in Round the World with the dart that hits it, in the training games also when its visit ends. */
export interface TargetDoneEvent extends EventBase {
  type: "target_done";
  target: Target;
  /** The darts that hit it; 0 where the game goes on without a hit. */
  hits: number;
}

/** An attempt at a finish ended. */
export interface CheckoutAttemptEvent extends EventBase {
  type: "checkout_attempt";
  goal: number;
  success: boolean;
  darts: number;
}

/** A training game ended. */
export interface DrillFinishedEvent extends EventBase {
  type: "drill_finished";
  /** `false` when Bob's 27 is lost. */
  completed: boolean;
  score: number | null;
  darts: number;
}

/**
 * The player beat the best of this board so far. The board keeps one best for each record, whoever threw it, so
 * `previous` is often somebody else's: write "the best on this board", not "your best".
 *
 * `record` is one of the names in the documentation, such as `bobs_27` or `highest_checkout`. The record
 * `highest_visit` comes from 100 points on, where the game counts them. It is told with the dart that sets it, beside
 * the visit or the leg. Several can come with one leg. @open
 */
export interface PersonalBestEvent extends EventBase {
  type: "personal_best";
  record: string;
  value: number;
  previous: number | null;
  /** Who held it until now, where the board knows: for a leg, not for a visit or a training game. */
  previousName: string | null;
}

/**
 * A small surprise: the visit is something special, though nobody needs a 180 for it. Three doubles, 26 once more, or
 * the best visit of the player so far. At most one for each visit that is complete, and none beside a greater moment,
 * such as a leg. What reaches you is wanted.
 *
 * Without an answer of yours, the card shows its own small picture, but never in place of what you have for the
 * `visit` that came with it.
 */
export interface TrickEvent extends EventBase {
  type: "trick";
  dart: null;
  trick: Trick;
  /** `fail` winks at darts that went wrong. Tease the darts, never the player: whoever doesn't want that gets none. */
  mood: "cheer" | "funny" | "fail";
  /** From 1, now and then, to 3, hardly ever. */
  rarity: 1 | 2 | 3;
  /** Which users are told of it: `rare` everybody who wants tricks at all, `party` only those who want the most. */
  level: "rare" | "normal" | "party";
  /** The first time in this match for this player. */
  first: boolean;
  /**
   * How often it has come this evening, this time included: for this player, and for everybody. A gag can grow with it, such as a
   * second breakfast larger than the first. An evening goes on over the matches and ends after six hours without a dart.
   */
  times: number;
  timesAll: number;
  /** One in twenty comes in gold, never one that teases: larger, with a fanfare. */
  golden: boolean;
  /** Only `moment` hears `true`: the page has a scene over the whole screen for it, which shows where you return `undefined`. */
  scene: boolean;
  /**
   * From 0 up to 1, the same on every screen: `Math.floor(event.dice * versions)` chooses one of your versions. For the same
   * trick and player it goes on by a third to two thirds, so of three versions or more none comes twice in a row.
   */
  dice: number;
  /**
   * What it is about: the points of the visit, the number that all three darts hit or that they were thrown at, what is left,
   * how many hundreds of darts it was, or whatever else its title and its picture count, such as the darts in the wall. `null`
   * where it is about nothing of the kind.
   */
  value: number | null;
}

/**
 * The bot that adapts speeds up or slackens, as a player has just thrown better or worse than before. `player` is the
 * bot, and `before` the level at which it last did so: it comes about every third visit, so no moment for the whole screen.
 */
export interface BotPaceEvent extends EventBase {
  type: "bot_pace";
  trend: "up" | "down";
  before: number;
  level: number;
}

/** A weak bot takes the first step closer to the board, as it has got nowhere for some visits. `player` is the bot. */
export interface BotCloserEvent extends EventBase {
  type: "bot_closer";
}

/**
 * The names of the tricks; the documentation says when each comes. Some are missing here on purpose: they are for people
 * to find. `ui.t("trick_breakfast")` is the title of a trick in the language of the user, a joke of its own in each, and a
 * name that this card doesn't know reads as a surprise. `trick_breakfast_2` and `trick_breakfast_3` are those of the second and
 * the third one of an evening; a trick without them has its first title there. In that of `wall_ball`, put its `value` in place of
 * the 1. @open Return `undefined` for a name that you don't know.
 */
export type Trick =
  | "three_doubles" | "two_doubles" | "three_triples" | "three_twenties" | "three_of_a_kind" | "same_bed"
  | "shanghai_hand" | "tight_group" | "neighbours" | "world_tour" | "straight" | "both_bulls" | "all_red"
  | "all_green" | "checkerboard" | "sandwich" | "upstairs" | "slide" | "rescue" | "repdigit" | "ton" | "echo"
  | "copycat" | "counter" | "landing" | "premiere" | "best_so_far" | "steady" | "phoenix" | "overtake"
  | "comeback" | "long_night" | "cheer_up" | "three_misses" | "breakfast" | "lonely_one" | "wrong_door"
  | "crash" | "first_dart_bust" | "serial_bust" | "on_one" | "double_trouble" | "wire" | "bogey"
  | "white_horse" | "closed_shop" | "hole_in_one" | "bunker" | "home_run" | "diet" | "revenge" | "own_goal"
  | "nine_lives" | "back_to_start" | "seven_leagues" | "gold_rush" | "fallen_dart" | "bonus_card" | "snoring_board"
  | "duel" | "deck_chair" | "cobwebs" | "last_place" | "polite_applause" | "run_up" | "lucky_dart" | "wall_ball"
  | "on_purpose"
  | (string & {});
