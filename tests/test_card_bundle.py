"""The cards as the one file that a page loads, joined from the many of the repository, and
the skins, the show, the tricks and the pictures of the scoreboard as others."""

import json
import re
import shutil
import subprocess
from collections import Counter
from pathlib import Path, PurePosixPath

import pytest

from custom_components.homedarts.card_bundle import (
    BROADCAST,
    ENTRY,
    PICTURES,
    SHOW,
    SKINS,
    SOUND_PAGE,
    TRICKS,
    bundle,
)

FRONTEND = Path(__file__).parents[1] / "custom_components/homedarts/frontend"
# Every file but the small module of every page, which is one alone.
FILES = {
    path.relative_to(FRONTEND).as_posix(): path.read_bytes()
    for path in sorted(FRONTEND.rglob("*.js"))
    if path.name != "homedarts-strategy.js"
}
SOURCES = {name: content.decode() for name, content in FILES.items()}
# The folder of each module that a page loads besides the cards; all other files are theirs.
FOLDERS = {
    SHOW: "show/",
    SKINS: "skins/",
    TRICKS: "tricks/",
    SOUND_PAGE: "sound/",
    BROADCAST: "broadcast/",
    PICTURES: "pictures/",
}


def module_of(name: str) -> str:
    """The module that a file is part of."""
    return next(
        (
            entry
            for entry, folder in FOLDERS.items()
            if name == entry or name.startswith(folder)
        ),
        ENTRY,
    )


MODULES = {
    entry: {
        name: source for name, source in SOURCES.items() if module_of(name) == entry
    }
    for entry in (ENTRY, *FOLDERS)
}
JOINED = {entry: bundle(FILES, entry).decode() for entry in MODULES}
each_module = pytest.mark.parametrize("entry", MODULES)
# What a file may say of the others: nothing but this can be joined.
STATEMENTS = re.compile(
    r"""^(?:
        import\ (?:(?P<texts>\w+)\ from\ )?"\./(?P<whole>[\w/-]+\.js)"
      | import\ \{(?P<names>[\w\s,$]+)\}\ from\ "\./(?P<source>[\w/-]+\.js)"
      | export\ \*\ from\ "\./(?P<all>[\w-]+\.js)"
    );$""",
    re.MULTILINE | re.VERBOSE,
)
DECLARED = re.compile(
    r"^(?P<export>export )?(?:(?:async )?function|const|let|class) (?P<name>[\w$]+)",
    re.MULTILINE,
)
# Several names at once, such as const [DARK, LIT] = ["#0c2b22", "#7dffb0"];
TAKEN_APART = re.compile(r"^(?:const|let) [\[{](?P<names>[^=]+)[\]}] = ", re.MULTILINE)
NODE = shutil.which("node")


def beside(name: str, other: str) -> str:
    """The path of a file that another one names from its own folder."""
    return str(PurePosixPath(name).parent / other)


def needed(name: str) -> list[str]:
    """The files that a file takes something from."""
    return [
        beside(name, match["whole"] or match["source"] or match["all"])
        for match in STATEMENTS.finditer(SOURCES[name])
    ]


@each_module
def test_a_module_holds_each_of_its_files_once_after_those_it_needs(entry):
    # The start of each file in the module, in its order.
    order = re.findall(r"^// ((?:\w+/)?[\w-]+\.js)$", JOINED[entry], re.MULTILINE)
    assert sorted(order) == sorted(MODULES[entry])
    assert order[-1] == entry
    for name in order:
        for other in needed(name):
            # Also what no file may do: import each other in a circle.
            assert order.index(other) < order.index(name), f"{name} needs {other}"


@each_module
def test_a_module_names_each_of_its_files(entry):
    """The live demo gets the files one by one, all of them at once from this list."""
    assert set(needed(entry)) == set(MODULES[entry]) - {entry}


@pytest.mark.parametrize("name", sorted(FILES))
def test_a_file_of_the_cards_takes_and_hands_on_names_in_a_way_that_can_be_joined(name):
    source = SOURCES[name]
    # A line that starts so is one of the statements or a declaration.
    starts = len(re.findall(r"^(?:import|export)\b", source, re.MULTILINE))
    exported = [match for match in DECLARED.finditer(source) if match["export"]]
    texts = len(re.findall(r"^export default \{$", source, re.MULTILINE))
    assert texts == name.startswith("text/")
    statements = list(STATEMENTS.finditer(source))
    assert starts == len(statements) + len(exported) + texts
    for match in statements:
        # The texts of de.js are de.
        if match["texts"]:
            assert match["whole"] == f"text/{match['texts']}.js"
        wanted = set(re.findall(r"[\w$]+", match["names"] or ""))
        given = {
            item["name"]
            for item in DECLARED.finditer(
                SOURCES.get(beside(name, match["source"] or ""), "")
            )
            if item["export"]
        }
        assert wanted <= given, f"{match['source']} doesn't export {wanted - given}"


@each_module
def test_no_name_stands_for_two_things_in_a_module(entry):
    names = Counter(
        match["name"]
        for source in MODULES[entry].values()
        for match in DECLARED.finditer(source)
    )
    names.update(
        name
        for source in MODULES[entry].values()
        for match in TAKEN_APART.finditer(source)
        for name in re.findall(r"([\w$]+)\s*(?:,|$)", match["names"])
    )
    names.update(
        name[5:-3] for name in MODULES[entry] if name.startswith("text/")
    )  # each language's texts
    assert [name for name, count in names.items() if count > 1] == []


@pytest.mark.parametrize(
    ("entry", "used"),
    [
        (ENTRY, {"createElements", "register"}),
        (SHOW, {"shows"}),
        (TRICKS, {"tricks"}),
        (PICTURES, {"pictureOf"}),
        (SOUND_PAGE, {"sounds"}),
        (BROADCAST, {"broadcasts"}),
        (SKINS, {"looks"}),
    ],
)
def test_only_what_another_module_uses_leaves_a_module(entry, used):
    lines = re.findall(r"^(?:import|export)\b.*$", JOINED[entry], re.MULTILINE)
    assert lines == re.findall(r"^export (?!\*).*$", SOURCES[entry], re.MULTILINE)
    assert used <= {match["name"] for match in DECLARED.finditer("\n".join(lines))}


@pytest.mark.skipif(NODE is None, reason="the cards run in Node")
def test_the_card_module_makes_the_elements_of_its_files(tmp_path):
    """A browser would show no card at all for a slip in the joined module."""
    (tmp_path / "cards.mjs").write_bytes(bundle(FILES))
    script = (
        "const made = [];\n"
        "for (const url of process.argv.slice(1)) {\n"
        "  const cards = (await import(url)).createElements(class {});\n"
        "  made.push(Object.entries(cards).map(([type, card]) => [type, card.name]));\n"
        "}\n"
        "process.stdout.write(JSON.stringify(made));"
    )
    urls = [(tmp_path / "cards.mjs").as_uri(), (FRONTEND / ENTRY).as_uri()]
    result = subprocess.run(
        [NODE or "node", "--input-type=module", "-e", script, *urls],
        capture_output=True,
        encoding="utf-8",
    )
    assert result.returncode == 0, result.stderr
    joined, apart = json.loads(result.stdout)
    assert joined == apart
    # Seven cards, the strategy by its name of before and by that of a new dashboard, its
    # editor, five fields of a form: the voice of the caller, the second one, his sayings,
    # his speakers and what is chosen elsewhere, and what the players card says of a name of
    # somebody's own.
    assert len(joined) == 16


@each_module
def test_the_comments_are_no_part_of_what_a_browser_loads(entry):
    """A fifth of the cards was comments, which only somebody who changes them reads."""
    lines = [line.strip() for line in JOINED[entry].splitlines()]
    comments = [line for line in lines if line.startswith("//")]
    assert sorted(comments) == sorted(f"// {name}" for name in MODULES[entry])
    assert not [line for line in lines if line.startswith("/*")]
    # Pictures are long and need few words.
    share = 0.92 if entry in (TRICKS, PICTURES) else 0.9
    assert len(JOINED[entry]) < share * sum(map(len, MODULES[entry].values()))


@pytest.mark.skipif(NODE is None, reason="the cards run in Node")
def test_the_skins_run_as_one_module(tmp_path):
    """The page of a look that somebody chose would stay empty for a slip in it."""
    (tmp_path / "skins.mjs").write_text(JOINED[SKINS], "utf-8")
    script = (
        "globalThis.HTMLElement = class {};\n"
        "const elements = new Map();\n"
        "globalThis.window = { location: { search: '' }, addEventListener() {},\n"
        "  matchMedia: () => ({}), homedartsSkins: [],\n"
        "  customElements: { get: (name) => elements.get(name),\n"
        "    define: (name, one) => elements.set(name, one) } };\n"
        "const { looks } = await import(process.argv[1]);\n"
        "const { registry } = looks({ cardsVersion: () => '2.24.1' });\n"
        "window.homedartsSkins.push({ id: 'chalk', name: 'Chalk', version: '1', api: 1,\n"
        "  issues: 'https://example.com' });\n"
        "process.stdout.write([...registry.known.keys(), ...elements.keys()].join());"
    )
    result = subprocess.run(
        [
            NODE or "node",
            "--input-type=module",
            "-e",
            script,
            (tmp_path / "skins.mjs").as_uri(),
        ],
        capture_output=True,
        encoding="utf-8",
    )
    assert (result.stdout, result.stderr, result.returncode) == (
        "chalk,homedarts-picture",
        "",
        0,
    )


@pytest.mark.skipif(NODE is None, reason="the cards run in Node")
@pytest.mark.parametrize(
    ("entry", "made", "word", "told"),
    [
        (SOUND_PAGE, "sounds", "sound_calm", "Ruhig"),
        (BROADCAST, "broadcasts", "broadcast_close", "Schließen"),
    ],
)
def test_a_page_behind_a_button_runs_as_one_module(tmp_path, entry, made, word, told):
    """The button would say that something didn't work for a slip in it."""
    (tmp_path / "page.mjs").write_text(JOINED[entry], "utf-8")
    script = (
        "globalThis.HTMLElement = class {};\n"
        "const [, page, made, word] = process.argv;\n"
        "const { words, open } = (await import(page))[made]({});\n"
        "process.stdout.write([words.de[word], typeof open].join());"
    )
    page = (tmp_path / "page.mjs").as_uri()
    result = subprocess.run(
        [NODE or "node", "--input-type=module", "-e", script, page, made, word],
        capture_output=True,
        encoding="utf-8",
    )
    assert (result.stdout, result.stderr, result.returncode) == (
        f"{told},function",
        "",
        0,
    )


@pytest.mark.skipif(NODE is None, reason="the cards run in Node")
def test_the_tricks_run_as_one_module(tmp_path):
    """No sticker would show for a slip in it, and nobody would know why."""
    (tmp_path / "tricks.mjs").write_text(JOINED[TRICKS], "utf-8")
    script = (
        "const { tricks } = await import(process.argv[1]);\n"
        "const { sticker, titles } = tricks();\n"
        "const fact = { trick: 'ton', mood: 'cheer', value: 100 };\n"
        "const { over, ms } = sticker(fact, titles.de.trick_ton, {});\n"
        "process.stdout.write([over, ms, titles.de.trick_ton].join());"
    )
    result = subprocess.run(
        [
            NODE or "node",
            "--input-type=module",
            "-e",
            script,
            (tmp_path / "tricks.mjs").as_uri(),
        ],
        capture_output=True,
        encoding="utf-8",
    )
    assert (result.stdout, result.stderr, result.returncode) == (
        "card,2700,Genau hundert!",
        "",
        0,
    )


@pytest.mark.skipif(NODE is None, reason="the cards run in Node")
def test_the_show_runs_as_one_module(tmp_path):
    """No film would play for a slip in it, and nobody would know why."""
    (tmp_path / "show.mjs").write_text(JOINED[SHOW], "utf-8")
    script = (
        "globalThis.window = { navigator: {} };\n"
        "globalThis.document = { addEventListener() {} };\n"
        "const { shows } = await import(process.argv[1]);\n"
        "const { films, ...made } = shows({ nameKey: (name) => name.toLowerCase() });\n"
        "films.take({ films: [{ file: '180.mp4', moment: '180', player: null }],\n"
        "  problems: [], folder: null });\n"
        "const beds = ['T20', 'T20', 'T20'];\n"
        "const worth = { value: 180, unit: 'points' };\n"
        "const found = films.find({ type: 'visit', beds, worth }, {});\n"
        "process.stdout.write([found.file, ...Object.keys(made)].join());"
    )
    result = subprocess.run(
        [
            NODE or "node",
            "--input-type=module",
            "-e",
            script,
            (tmp_path / "show.mjs").as_uri(),
        ],
        capture_output=True,
        encoding="utf-8",
    )
    assert (result.stdout, result.stderr, result.returncode) == (
        "180.mp4,film,sounds,conductor,join",
        "",
        0,
    )


def test_the_files_are_joined_without_their_comments():
    files = {
        "homedarts-card.js": (
            'import "./text/de.js";\n'
            'import { one } from "./numbers.js";\n'
            'export * from "./numbers.js";\n'
            "\n"
            "export const made = () => one;\n"
        ),
        "numbers.js": (
            'import de from "./text/de.js";\n'
            "import {\n  half,\n  quarter,\n} from "
            '"./parts.js";\n'
            "\n"
            "// export const old = 0;\n"
            "/*\n * Half and half.\n */\n"
            "export const one = half + half; // not a line of its own\n"
            "export async function later() {\n  return quarter;\n}\n"
            "const TEXT = { de };\n"
        ),
        "parts.js": (
            "export let half = 0.5;\n"
            "export class Part {}\n"
            "export function quarter() {\n"
            '  return `\nexport the "quarter";\n  /* A style\n     of two lines. */\n`;\n'
            "}\n"
        ),
        "text/de.js": '// Deutsch\nexport default {\n  "one": "eins"\n};\n',
        "homedarts-strategy.js": "export const other = 1;\n",
    }
    assert bundle({name: text.encode() for name, text in files.items()}).decode() == (
        '// text/de.js\nconst de = {\n  "one": "eins"\n};\n'
        "\n"
        "// parts.js\nlet half = 0.5;\nclass Part {}\nfunction quarter() {\n"
        '  return `\nexport the "quarter";\n`;\n}\n'
        "\n"
        "// numbers.js\n\nconst one = half + half; // not a line of its own\n"
        "async function later() {\n  return quarter;\n}\nconst TEXT = { de };\n"
        "\n"
        "// homedarts-card.js\n\nexport const made = () => one;\n"
    )


def test_the_files_of_another_module_name_each_other_from_their_folder():
    files = {
        "homedarts-skins.js": (
            'import { two } from "./skins/two.js";\n\nexport const all = two;\n'
        ),
        "skins/two.js": (
            'import { one } from "./one.js";\n\nexport const two = 2 * one;\n'
        ),
        "skins/one.js": "export const one = 1;\n",
        "one.js": "export const other = 1;\n",
    }
    joined = bundle({name: text.encode() for name, text in files.items()}, SKINS)
    assert joined.decode() == (
        "// skins/one.js\nconst one = 1;\n"
        "\n"
        "// skins/two.js\n\nconst two = 2 * one;\n"
        "\n"
        "// homedarts-skins.js\n\nexport const all = two;\n"
    )
