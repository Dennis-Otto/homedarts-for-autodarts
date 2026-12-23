"""The cards as the one file that a page loads, joined from the many of the repository."""

import json
import re
import shutil
import subprocess
from collections import Counter
from pathlib import Path

import pytest

from custom_components.homedarts.card_bundle import ENTRY, bundle

FRONTEND = Path(__file__).parents[1] / "custom_components/homedarts/frontend"
# The files that the card module is made of; the small module of every page is another.
FILES = {
    path.relative_to(FRONTEND).as_posix(): path.read_bytes()
    for path in sorted(FRONTEND.rglob("*.js"))
    if path.name != "homedarts-strategy.js"
}
SOURCES = {name: content.decode() for name, content in FILES.items()}
JOINED = bundle(FILES).decode()
# The start of each file in the card module, in its order.
ORDER = re.findall(r"^// ((?:text/)?[\w-]+\.js)$", JOINED, re.MULTILINE)
# What a file may say of the others: nothing but this can be joined.
STATEMENTS = re.compile(
    r"""^(?:
        import\ (?:(?P<texts>\w+)\ from\ )?"\./(?P<whole>[\w/-]+\.js)"
      | import\ \{(?P<names>[\w\s,$]+)\}\ from\ "\./(?P<source>[\w-]+\.js)"
      | export\ \*\ from\ "\./(?P<all>[\w-]+\.js)"
    );$""",
    re.MULTILINE | re.VERBOSE,
)
DECLARED = re.compile(
    r"^(?P<export>export )?(?:(?:async )?function|const|let|class) (?P<name>[\w$]+)",
    re.MULTILINE,
)
NODE = shutil.which("node")


def needed(source: str) -> list[str]:
    """The files that a file takes something from."""
    return [
        match["whole"] or match["source"] or match["all"]
        for match in STATEMENTS.finditer(source)
    ]


def test_the_card_module_holds_every_file_once_after_those_it_needs():
    assert sorted(ORDER) == sorted(FILES)
    assert ORDER[-1] == ENTRY
    for name, source in SOURCES.items():
        for other in needed(source):
            # Also what no file may do: import each other in a circle.
            assert ORDER.index(other) < ORDER.index(name), f"{name} needs {other}"


def test_the_card_module_names_every_file():
    """The live demo gets the files one by one, all of them at once from this list."""
    assert set(needed(SOURCES[ENTRY])) == set(FILES) - {ENTRY}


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
            for item in DECLARED.finditer(SOURCES.get(match["source"] or "", ""))
            if item["export"]
        }
        assert wanted <= given, f"{match['source']} doesn't export {wanted - given}"


def test_no_name_stands_for_two_things_in_the_card_module():
    names = Counter(
        match["name"]
        for source in SOURCES.values()
        for match in DECLARED.finditer(source)
    )
    names.update(
        name[5:-3] for name in SOURCES if name.startswith("text/")
    )  # each language's texts
    assert [name for name, count in names.items() if count > 1] == []


def test_only_what_the_small_module_uses_leaves_the_card_module():
    lines = re.findall(r"^(?:import|export)\b.*$", JOINED, re.MULTILINE)
    assert lines == re.findall(r"^export (?!\*).*$", SOURCES[ENTRY], re.MULTILINE)
    assert {"createElements", "register"} <= {
        match["name"] for match in DECLARED.finditer("\n".join(lines))
    }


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
    assert len(joined) == 9


def test_the_comments_are_no_part_of_what_a_browser_loads():
    """A fifth of the card module was comments, which only somebody who changes it reads."""
    lines = [line.strip() for line in JOINED.splitlines()]
    assert [line for line in lines if line.startswith("//")] == [
        f"// {name}" for name in ORDER
    ]
    assert not [line for line in lines if line.startswith("/*")]
    assert len(JOINED) < 0.9 * sum(map(len, SOURCES.values()))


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
