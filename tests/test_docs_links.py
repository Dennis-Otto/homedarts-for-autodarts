"""Every link of the documentation leads to a file and a heading that exist.

Relative links, the repository's own absolute GitHub links and the links to its
documentation website are checked against the working tree; other external links
are not fetched. The README is also what HACS shows, so it may only use absolute
links and plain images. Where the text counts the blueprints, the dashboard cards
or the actions, the number is the one the code has.
"""

import json
import re
import tomllib
from pathlib import Path
from urllib.parse import unquote

import pytest
import yaml

ROOT = Path(__file__).parents[1]
DOCUMENTS = sorted(
    path
    for pattern in ("*.md", "docs/**/*.md", ".github/*.md", "tests/e2e/*.md")
    for path in ROOT.glob(pattern)
)
IMAGES = ROOT / "docs" / "images"
DOCS = ROOT / "docs"
# The front matter of a page of the website, which MkDocs reads: a description that
# search engines show under its title, as long as Google shows one, or the page that
# took the place of a page that moved (scripts/mkdocs_hooks.py).
FRONT_MATTER = re.compile(r"\A---\n(.*?)^---$", re.MULTILINE | re.DOTALL)
DESCRIPTION = range(50, 161)
MOVED = "moved"
CARD = ROOT / "custom_components" / "homedarts" / "frontend" / "homedarts-card.js"
# The repository's own addresses, which HACS needs instead of relative links.
OWN = re.compile(
    r"^https://(?:github\.com/Dennis-Otto/homedarts-for-autodarts/(?:blob|tree)/main"
    r"|raw\.githubusercontent\.com/Dennis-Otto/homedarts-for-autodarts/main)/"
)
# The documentation website (mkdocs.yml): docs/<page>.md is <page>.html, and its
# page in a further language, such as docs/<page>.de.md, is de/<page>.html, or the
# English page where that language has none; index.md is the start page.
WEBSITE = "https://dennis-otto.github.io/homedarts-for-autodarts/"
FURTHER = ("de", "nl", "fr", "es")
WEBSITE_PAGE = re.compile(rf"^(?:({'|'.join(FURTHER)})/)?([^#?]*)")
# The pages that decide whether someone tries the integration, which every further
# language has (docs/decisions/0027-the-start-pages-in-dutch-french-and-spanish.md).
START_PAGES = ("index", "getting-started", "installation", "faq")
# A button of My Home Assistant: its official picture and a description, on a link to
# the redirect of the same name.
MY_BUTTON = re.compile(
    r"\[!\[([^\]]*)\]\(https://my\.home-assistant\.io/badges/(\w+)\.svg\)\]"
    r"\(https://my\.home-assistant\.io/redirect/(\w+)/[^)]*\)"
)
# The website of the extension of the same author for a shared display, which has
# English and German pages.
PLAYER_SWITCH = "https://dennis-otto.github.io/player-switch-for-autodarts/"
# A line of a page of the website that includes a file of the repository, or a
# section of one, with pymdownx.snippets, such as --8<-- "CHANGELOG.md".
INCLUDE = re.compile(r'^--8<-- "([^":]+)(?::([\w-]+))?"$', re.MULTILINE)
FENCE = re.compile(r"^(```|~~~).*?^\1", re.MULTILINE | re.DOTALL)
LIST_ITEM = re.compile(r"(?:[-*]|\d+\.) ")
CODE = re.compile(r"`[^`\n]*`")
MARKDOWN_LINK = re.compile(
    r"!?\[(?:[^\[\]]|\[[^\]]*\])*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)"
)
# The picture of a link, such as a button: MARKDOWN_LINK takes the whole for one link.
LINKED_PICTURE = re.compile(r"\[!\[[^\]]*\]\(\s*<?([^)\s>]+)")
HTML_LINK = re.compile(r"""\b(?:href|src)=["']([^"']+)["']""")
SRCSET = re.compile(r"""\bsrcset=["']([^"']+)["']""")
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$", re.MULTILINE)
HTML_ANCHOR = re.compile(r"""<a\s+(?:[^>]*\s)?(?:id|name)=["']([^"']+)["']""")
# A file or folder of the repository named in the text, such as `tests/test_api.py`.
REPOSITORY_PATH = re.compile(
    r"`((?:tests|custom_components|blueprints|scripts|\.github|\.devcontainer|docs)"
    r"/[\w./-]*)`"
)
# Folders the tests create while they run, with everything in them.
GENERATED = ("tests/e2e/artifacts/",)
# The patterns of the files that the blueprint leaves to a project, which AGENTS.md
# lists from its copier.yml: a repository has only those of its kind, so they claim
# no file of this one.
PROJECT_PATTERNS = re.compile(
    r"^The files of this project, as `_skip_if_exists`.*?(?=^#)",
    re.MULTILINE | re.DOTALL,
)
# What the text of the blueprint names that a repository may lack: the page of the
# automation, which the hooks of the website write when the project has none, and
# the files that a project adds when it needs them.
OPTIONAL = (
    "docs/automation.md",
    "scripts/check-site.sh",
    "scripts/release-assets.sh",
    ".github/screenshots-paths.txt",
    ".github/screenshots.toml",
)
# The number words of each language, which its text uses for counts. Each text
# reads only its own: the Spanish "once" (11) is an English word, the French
# "onze" (11) a Dutch one and the French "seize" (16) an English verb.
NUMBERS = {
    language: {word: number for number, word in enumerate(words.split(), start=1)}
    for language, words in {
        "en": "one two three four five six seven eight nine ten eleven twelve "
        "thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty",
        "de": "eins zwei drei vier fünf sechs sieben acht neun zehn elf zwölf "
        "dreizehn vierzehn fünfzehn sechzehn siebzehn achtzehn neunzehn zwanzig",
        "nl": "één twee drie vier vijf zes zeven acht negen tien elf twaalf dertien "
        "veertien vijftien zestien zeventien achttien negentien twintig",
        "fr": "un deux trois quatre cinq six sept huit neuf dix onze douze treize "
        "quatorze quinze seize dix-sept dix-huit dix-neuf vingt",
        "es": "uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece "
        "catorce quince dieciséis diecisiete dieciocho diecinueve veinte",
    }.items()
}
# A count starts a word: counts above twenty are written in digits, and the end of
# a compound such as "twenty-one" or "einundzwanzig" is no count of its own.
START = r"(?<![\w-])"
# What the text counts, as it says it in its languages: "thirteen blueprints",
# "sieben Dashboard-Karten", "zeven dashboardkaarten", "sept cartes de tableau de
# bord", "siete tarjetas del panel", "the fourteen `homedarts.*` actions" and "die
# vierzehn Aktionen `homedarts.*`", and the games of which the check of a skin draws
# "every move" ("jeden Zug") and the "**38 recorded games**" ("aufgezeichnete Spiele") of
# the playground. A count of some of them, such as "two voice blueprints", names no
# total and is left alone.
COUNTED_PATTERNS = {
    "blueprints": r"{START}{NUMBER}\s+(?:Autodarts[\s-]+)?Blueprints\b",
    "cards": r"{START}{NUMBER}\s+(?:Dashboard[\s-]*)?"
    r"(?:cards|Karten|kaarten|cartes|tarjetas)\b",
    "actions": r"{START}{NUMBER}\s+"
    r"(?:`homedarts\.\*`\s+actions|Aktionen\s+`homedarts\.\*`)",
    "games": r"(?:(?:every\s+move\s+of|jeden\s+Zug\s+von)\s+"
    r"|\*\*(?=\w+\s+(?:recorded|aufgezeichnete)\b)){NUMBER}\s+"
    r"(?:recorded\s+|aufgezeichnete\s+)?(?:games|Spielen?)\b",
}
COUNTED = {
    language: {
        kind: re.compile(
            pattern.format(START=START, NUMBER=r"(\d+|" + "|".join(words) + r")"),
            re.IGNORECASE,
        )
        for kind, pattern in COUNTED_PATTERNS.items()
    }
    for language, words in NUMBERS.items()
}
# Code blocks, also the indented ones of tabs and admonitions, count nothing.
COUNTED_FENCE = re.compile(r"^[ \t]*(```|~~~).*?^[ \t]*\1", re.MULTILINE | re.DOTALL)
# Where the text counts them: the documents and the descriptions of the website,
# the repository and the project. The roadmap counts what a release brought and a
# decision record the state of its day, so neither has to follow the code.
COUNTING = [
    path
    for path in DOCUMENTS
    if path.name != "CHANGELOG.md"
    and not path.name.startswith("roadmap.")
    and path.parent.name != "decisions"
] + [
    ROOT / "mkdocs.yml",
    ROOT / ".github" / "repository.toml",
    ROOT / ".copier-answers.yml",
]


def prose(text: str) -> str:
    """The text without code, whose brackets and parentheses are no links."""
    return CODE.sub("", FENCE.sub("", text))


def slug(heading: str) -> str:
    """The anchor GitHub gives a heading."""
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", heading)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"[^\w\- ]", "", text.lower())
    return text.replace(" ", "-")


def included(text: str) -> str:
    """The text with the files and sections it includes, as the website shows it."""

    def include(match: re.Match[str]) -> str:
        source = (ROOT / match[1]).read_text(encoding="utf-8")
        if section := match[2]:
            source = source.partition(f"[start:{section}]")[2]
            source = source.partition(f"[end:{section}]")[0]
        return source

    return INCLUDE.sub(include, text)


def anchors(path: Path, website: bool = False) -> set[str]:
    """The anchors of a document: its headings, numbered when repeated, and HTML
    anchors, with those of the files it includes on the website."""
    text = path.read_text(encoding="utf-8")
    text = FENCE.sub("", included(text) if website else text)
    found: set[str] = set(HTML_ANCHOR.findall(text))
    seen: dict[str, int] = {}
    for _, heading in HEADING.findall(text):
        base = slug(heading)
        count = seen.get(base, 0)
        seen[base] = count + 1
        found.add(base if count == 0 else f"{base}-{count}")
    return found


def targets(path: Path) -> list[str]:
    return targets_of(path.read_text(encoding="utf-8"))


def targets_of(text: str) -> list[str]:
    """The addresses of the links and pictures of a text."""
    text = prose(text)
    links = MARKDOWN_LINK.findall(text) + LINKED_PICTURE.findall(text)
    links += HTML_LINK.findall(text)
    for srcset in SRCSET.findall(text):
        links += [part.split()[0] for part in srcset.split(",") if part.strip()]
    return links


def website_page(address: str) -> tuple[Path, str]:
    """The file of docs/ and the anchor of an address of the documentation website."""
    language, page = WEBSITE_PAGE.match(address).groups()
    # A file that the website serves as it is, such as the page of the live demo.
    if not language and page.endswith(".html") and (ROOT / "docs" / page).is_file():
        return ROOT / "docs" / page, ""
    name = (page or "index.html").removesuffix(".html")
    anchor = address.partition("#")[2]
    file = ROOT / "docs" / f"{name}.{language}.md"
    if not language or not file.is_file():
        file = ROOT / "docs" / f"{name}.md"
    return file, unquote(anchor)


def resolve(document: Path, target: str) -> tuple[Path, str] | None:
    """The local file and anchor a link points to, or None for a foreign link."""
    if target.startswith(WEBSITE):
        return website_page(target.removeprefix(WEBSITE))
    if match := OWN.match(target):
        target = target[match.end() :]
        base = ROOT
    elif re.match(r"^[a-z][a-z0-9+.-]*:", target, re.IGNORECASE):
        return None
    else:
        base = document.parent
    location, _, anchor = target.partition("#")
    location = unquote(location.split("?", 1)[0])
    file = (base / location).resolve() if location else document
    return file, unquote(anchor)


def test_the_documents_are_found():
    names = {path.relative_to(ROOT).as_posix() for path in DOCUMENTS}
    assert {
        "README.md",
        "docs/README.md",
        "docs/README.de.md",
        "docs/index.md",
    } <= names


def test_every_link_and_picture_of_a_text_is_found():
    text = (
        "[a](a.md#b) ![b](b.png) [![Open c](c.svg)](c.md) `[d](d.md)`\n"
        '<a href="e.md"><img src="e.png" srcset="f.png 1x, g.png 2x"></a>\n'
        "```md\n[h](h.md)\n```\n"
    )
    assert sorted(targets_of(text)) == [
        *("a.md#b", "b.png", "c.md", "c.svg", "e.md", "e.png", "f.png", "g.png"),
    ]


def broken_links(document: Path, found: list[str]) -> list[str]:
    """The links of a file that lead to no file or to no heading, each with why."""
    broken = []
    for target in found:
        resolved = resolve(document, target)
        if resolved is None:
            continue
        file, anchor = resolved
        website = target.startswith(WEBSITE)
        if not file.exists():
            broken.append(f"{target}: no such file")
        elif anchor and file.suffix == ".md" and anchor not in anchors(file, website):
            broken.append(f"{target}: no heading #{anchor}")
    return broken


@pytest.mark.parametrize(
    "document", DOCUMENTS, ids=lambda path: path.relative_to(ROOT).as_posix()
)
def test_links_lead_to_files_and_headings(document):
    broken = broken_links(document, targets(document))
    assert not broken, "\n".join(broken)


# What Home Assistant and GitHub show beside the documentation, and the answers for
# bestpractices.dev: their links leave a user or a reviewer at a page that is gone, or at
# the top of a long one, when a heading of the documentation gets another name.
LINKING = sorted(
    path
    for pattern in (
        "blueprints/**/*.yaml",
        "custom_components/homedarts/*.json",
        "custom_components/homedarts/*.py",
        "custom_components/homedarts/*.yaml",
        "custom_components/homedarts/translations/*.json",
        "mkdocs.yml",
        ".github/*.toml",
        ".github/ISSUE_TEMPLATE/*.yml",
        ".github/DISCUSSION_TEMPLATE/*.yml",
    )
    for path in ROOT.glob(pattern)
)
# An address in a text of any kind, up to a space, a quote, a bracket or a backslash.
OWN_ADDRESS = re.compile(
    rf"(?:{re.escape(WEBSITE)}|{OWN.pattern[1:]})[^\s\"'`<>()\[\]\\|]*"
)


def own_links(text: str) -> list[str]:
    """The addresses of the repository and its website in a text, without the point or
    the comma after one."""
    return [match[0].rstrip(".,;:") for match in OWN_ADDRESS.finditer(text)]


def test_the_links_of_the_blueprints_and_the_forms_lead_to_files_and_headings():
    found = {path: own_links(path.read_text(encoding="utf-8")) for path in LINKING}
    linked = {path.relative_to(ROOT).as_posix() for path in LINKING if found[path]}
    assert {
        "blueprints/automation/homedarts/light_show.yaml",
        "custom_components/homedarts/manifest.json",
        ".github/ISSUE_TEMPLATE/config.yml",
    } <= linked
    broken = [
        f"{path.relative_to(ROOT).as_posix()}: {problem}"
        for path, links in found.items()
        for problem in broken_links(path, links)
    ]
    assert not broken, "\n".join(broken)


def test_a_link_in_any_text_is_found_with_its_end():
    page = f"{WEBSITE}faq.html#top"
    file = "https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/README.md"
    text = f'See {page}. "{file}", [a]({WEBSITE}) and https://autodarts.io/x\\n'
    assert own_links(text) == [page, file, WEBSITE]
    assert broken_links(
        ROOT / "a.yaml", [f"{WEBSITE}faq.html#no-such", f"{file}x"]
    ) == [
        f"{WEBSITE}faq.html#no-such: no heading #no-such",
        f"{file}x: no such file",
    ]


def test_the_repository_paths_in_the_text_exist():
    """Evidence such as the tests named in the security guide can be found."""
    missing = [
        f"{document.relative_to(ROOT).as_posix()}: {path}"
        for document in DOCUMENTS
        for path in REPOSITORY_PATH.findall(
            PROJECT_PATTERNS.sub("", FENCE.sub("", document.read_text("utf-8")))
        )
        if not path.startswith(GENERATED)
        and path not in OPTIONAL
        and not (ROOT / path).exists()
    ]
    assert not missing, "\n".join(missing)


def test_the_readme_works_in_hacs():
    """HACS shows the README outside GitHub: absolute links and no <picture>."""
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "<picture" not in text
    relative = [
        target
        for target in targets(ROOT / "README.md")
        if not target.startswith(("https://", "http://", "#", "mailto:"))
    ]
    assert not relative, relative


def test_every_image_has_a_description():
    missing = []
    for document in DOCUMENTS:
        text = prose(document.read_text(encoding="utf-8"))
        for tag in re.findall(r"<img\b[^>]*>", text):
            alt = re.search(r"""\balt=["']([^"']*)["']""", tag)
            if not alt or len(alt.group(1).split()) < 2:
                missing.append(f"{document.name}: {tag[:80]}")
        for alt in re.findall(r"!\[([^\]]*)\]\(", text):
            if alt.strip() in ("", "Import", "Image"):
                missing.append(f"{document.name}: ![{alt}]")
    assert not missing, "\n".join(missing)


def test_every_image_is_shown_in_both_languages():
    """The images of the documentation exist in English and German, and are used."""
    english = {path.name for path in (IMAGES / "en").iterdir()}
    german = {path.name for path in (IMAGES / "de").iterdir()}
    assert english == german
    used = set()
    for document in DOCUMENTS:
        for target in targets(document):
            if resolved := resolve(document, target):
                used.add(resolved[0])
    unused = sorted(
        f"{language}/{name}"
        for language in ("en", "de")
        for name in english
        if (IMAGES / language / name).resolve() not in used
    )
    assert not unused, unused


def test_every_button_of_my_home_assistant_is_official_and_described():
    """Its picture comes from My Home Assistant and shows the redirect it leads to."""
    wrong = []
    for document in DOCUMENTS:
        text = prose(document.read_text(encoding="utf-8"))
        buttons = MY_BUTTON.findall(text)
        if len(buttons) != text.count("my.home-assistant.io/badges/"):
            wrong.append(f"{document.name}: a picture outside a button")
        wrong += [
            f"{document.name}: {badge} leads to {redirect}, described as {alt!r}"
            for alt, badge, redirect in buttons
            if badge != redirect or len(alt.split()) < 2
        ]
    assert not wrong, "\n".join(wrong)


@pytest.mark.parametrize(
    ("redirect", "page"),
    [
        *(
            ("lovelace_dashboards", page)
            for page in (
                "README.md",
                "docs/README.de.md",
                "docs/getting-started.md",
                "docs/getting-started.de.md",
                "docs/getting-started.nl.md",
                "docs/getting-started.fr.md",
                "docs/getting-started.es.md",
            )
        ),
        *(
            ("blueprints", page)
            for page in (
                "README.md",
                "docs/README.de.md",
                "docs/automations.md",
                "docs/automations.de.md",
            )
        ),
    ],
)
def test_the_steps_in_home_assistant_have_their_button(redirect, page):
    """The steps that a reader takes in Home Assistant start with one select."""
    buttons = MY_BUTTON.findall((ROOT / page).read_text(encoding="utf-8"))
    assert redirect in {badge for _, badge, _ in buttons}, page


@pytest.mark.parametrize(
    ("page", "language"),
    [
        ("README.md", ""),
        ("docs/README.de.md", "de/"),
        ("docs/online-matches.md", ""),
        ("docs/online-matches.de.md", "de/"),
        ("docs/faq.md", ""),
        ("docs/faq.de.md", "de/"),
        ("docs/faq.nl.md", ""),
        ("docs/faq.fr.md", ""),
        ("docs/faq.es.md", ""),
    ],
)
def test_the_pages_about_a_shared_display_link_to_player_switch(page, language):
    """In the reader's language where the website of the extension has it."""
    text = (ROOT / page).read_text(encoding="utf-8")
    assert f"]({PLAYER_SWITCH}{language})" in text, page


def broken_list_items(text: str) -> list[int]:
    """The lines that MkDocs takes out of their list: what goes on with an item after
    an empty line, a list in it too, needs four spaces, and an empty line after it.
    GitHub takes two, so nobody sees it in the Markdown there."""
    found = []
    fence = item = goes_on = False
    before = ""
    for number, line in enumerate(text.split("\n"), start=1):
        spaces = len(line) - len(line.lstrip(" "))
        inside = item and 0 < spaces < 4
        if inside and (not before.strip() or LIST_ITEM.match(line.lstrip(" "))):
            found.append(number)
        if goes_on and before.strip() and LIST_ITEM.match(line) and not fence:
            found.append(number)
        if line.lstrip(" ").startswith(("```", "~~~")):
            fence = not fence
        elif not fence and line.strip():
            if spaces == 0:
                item, goes_on = bool(LIST_ITEM.match(line)), False
            elif item and spaces >= 4 and not before.strip():
                goes_on = not LIST_ITEM.match(line.lstrip(" "))
        if fence and spaces == 0:
            item = False
        before = line
    return found


def test_the_website_keeps_what_belongs_to_an_item_in_its_list():
    """With two spaces, a numbered list starts at 1 again after each picture, a list in
    a list is flat, and the items after a paragraph run together in it."""
    broken = {
        path.relative_to(ROOT).as_posix(): found
        for path in sorted(DOCS.glob("**/*.md"))
        if not path.name.startswith("README.")
        and (found := broken_list_items(path.read_text(encoding="utf-8")))
    }
    assert not broken, f"Four spaces, and an empty line after: {broken}"


@pytest.mark.parametrize(
    ("text", "lines"),
    [
        ("- one\n  - two\n", [2]),
        ("- one\n    - two\n- three\n", []),
        ("1. one\n\n   more\n\n2. two\n", [3]),
        ("1. one\n\n    more\n\n2. two\n", []),
        ("- one\n\n    more\n- two\n", [4]),
        ("- a long item\n  on two lines\n- two\n", []),
        ("- one\n\n    ```yaml\n    a: 1\n    ```\n\n- two\n", []),
        ("text\n\n```yaml\na:\n\n  b: 1\n```\n", []),
    ],
)
def test_an_item_that_leaves_its_list_is_found(text, lines):
    assert broken_list_items(text) == lines


def test_the_card_picker_links_to_the_card_guide():
    """Each card in the card picker opens its section of the card guide on the website."""
    text = "\n".join(
        path.read_text(encoding="utf-8")
        for path in sorted(CARD.parent.glob("*.js"))
        if path.name != "homedarts-strategy.js"
    )
    assert f'const DOCUMENTATION = "{WEBSITE.rstrip("/")}";' in text
    pages = re.findall(r'"((?:de/)?[a-z-]+\.html#[^"]+)"', text)
    assert len(pages) >= 16
    for page in pages:
        file, anchor = website_page(page)
        assert file.exists() and anchor in anchors(file), page


def test_the_manifest_links_to_the_website():
    manifest = json.loads((CARD.parent.parent / "manifest.json").read_text("utf-8"))
    assert manifest["documentation"] == WEBSITE


def test_every_page_of_a_further_language_sits_next_to_its_english_page():
    """A German page is named like its English page with .de (decision 0009), a
    Dutch, French or Spanish one with .nl, .fr or .es (decision 0027)."""
    german = sorted((ROOT / "docs").glob("**/*.de.md"))
    assert len(german) >= 18
    lonely = [
        path.relative_to(ROOT).as_posix()
        for language in FURTHER
        for path in sorted((ROOT / "docs").glob(f"**/*.{language}.md"))
        if not path.with_name(
            path.name.removesuffix(f".{language}.md") + ".md"
        ).exists()
    ]
    assert not lonely, lonely


@pytest.mark.parametrize("language", FURTHER)
def test_every_further_language_has_the_start_pages(language):
    """The start page, the quick start, the installation and the frequently asked
    questions, which link to each other in their language, and on GitHub the line
    back at the top of each English page links to them, and theirs to it. A link to
    a section that only the English page has, such as installation.md#reconfigure,
    stays English."""
    for name in START_PAGES:
        page = DOCS / f"{name}.{language}.md"
        assert page.is_file(), page
        own = prose(page.read_text(encoding="utf-8"))
        others = {
            f"{other}.md"
            for other in START_PAGES
            if other != name and f"]({other}.md)" in own
        }
        assert not others, f"{page.name} links to {others}, not to its own pages"
        if name == "index":
            continue
        english = (DOCS / f"{name}.md").read_text(encoding="utf-8")
        back = next(line for line in english.splitlines() if line.startswith("[← "))
        assert f"]({name}.{language}.md)" in back, f"{name}.md: {back}"
        back = next(line for line in own.splitlines() if line.startswith("[← "))
        assert f"]({name}.md)" in back, f"{page.name}: {back}"


def front_matter(path: Path) -> dict[str, object]:
    """The front matter of a page, between two lines --- at its start."""
    match = FRONT_MATTER.match(path.read_text("utf-8"))
    return yaml.safe_load(match[1]) if match else {}


def website_pages() -> list[Path]:
    """The pages of the website: the Markdown in docs/ but what mkdocs.yml excludes."""
    excluded = yaml.safe_load((ROOT / "mkdocs.yml").read_text("utf-8"))["exclude_docs"]
    patterns = excluded.split()
    # Each pattern starts at docs/, and one that ends with / is a folder.
    assert all(pattern.startswith("/") for pattern in patterns), patterns
    pages = []
    for path in sorted(DOCS.glob("**/*.md")):
        name = "/" + path.relative_to(DOCS).as_posix()
        if not any(
            name == pattern or (pattern.endswith("/") and name.startswith(pattern))
            for pattern in patterns
        ):
            pages.append(path)
    return pages


def test_every_page_of_the_website_has_a_description_of_its_own():
    """Search engines and the previews of shared links show it under the title.

    A page that moved leads on to another page and needs none. A copy of the
    template of a decision says what it decided instead of the template's words.
    """
    pages = [path for path in website_pages() if MOVED not in front_matter(path)]
    assert len(pages) >= 50
    template = front_matter(DOCS / "decisions" / "0000-template.md")["description"]
    seen: dict[object, str] = {template: "the template of a decision"}
    wrong = []
    for path in pages:
        name = path.relative_to(ROOT).as_posix()
        description = front_matter(path).get("description")
        if not isinstance(description, str) or len(description) not in DESCRIPTION:
            wrong.append(f"{name}: {description!r} is not 50 to 160 characters long")
        elif description in seen:
            wrong.append(f"{name} has the description of {seen[description]}")
        seen[description] = name
    assert not wrong, wrong


def test_a_page_that_moved_leads_to_a_page_of_the_website():
    pages = website_pages()
    moved = {path: front_matter(path).get(MOVED) for path in pages}
    moved = {path: target for path, target in moved.items() if target}
    assert [path.name for path in moved] == [
        "LOCAL-CONTROL.md",
        "SETUP-DE.md",
        "granboard.de.md",
        "granboard.md",
    ]
    lost = [
        f"{path.name} moved to {target}"
        for path, target in moved.items()
        if not isinstance(target, str)
        or (path.parent / target).resolve() not in pages
        or MOVED in front_matter(path.parent / target)
    ]
    assert not lost, lost


def test_the_repository_has_the_topics_that_github_shows():
    """GitHub shows twenty topics at most, each of small letters, digits and -."""
    settings = tomllib.loads((ROOT / ".github" / "repository.toml").read_text("utf-8"))
    project = ROOT / ".github" / "repository.project.toml"
    extra = tomllib.loads(project.read_text("utf-8"))
    topics = settings["repository"]["topics"]
    topics += [t for t in extra["repository"]["topics"] if t not in topics]
    assert len(topics) == len(set(topics)) <= 20, topics
    assert all(re.fullmatch(r"[a-z0-9][a-z0-9-]{0,49}", topic) for topic in topics)
    # Found by both names: the product it works with and its own.
    assert {"autodarts", "homedarts", "home-assistant", "wled"} <= set(topics)


def counts_in_the_code() -> dict[str, int]:
    """How many blueprints, dashboard cards and actions the integration brings, and how
    many games the playground for skins plays."""
    blueprints = ROOT / "blueprints" / "automation" / "homedarts"
    cards = re.search(
        r"^const CARDS = \[$(.*?)^\];$",
        CARD.read_text("utf-8"),
        re.MULTILINE | re.DOTALL,
    )
    assert cards, "homedarts-card.js has no list CARDS for the card picker"
    services = (CARD.parent.parent / "services.yaml").read_text("utf-8")
    return {
        "blueprints": len(list(blueprints.glob("*.yaml"))),
        "cards": len(re.findall(r"^\s*\{ type: ", cards.group(1), re.MULTILINE)),
        "actions": len(re.findall(r"^[a-z_]+:", services, re.MULTILINE)),
        "games": len(json.loads((DOCS / "playground" / "games.json").read_bytes())),
    }


def language_of(path: Path) -> str:
    """The language of a document: the one its name or folder names, or English."""
    if path.parent == DOCS / "de":
        return "de"
    language = path.suffixes[-2][1:] if len(path.suffixes) > 1 else "en"
    return language if language in FURTHER else "en"


def claims(text: str, language: str = "en"):
    """The counts a text names: what it counts, the number, the line and the words."""
    # Examples in code blocks count nothing; their lines stay for the line numbers.
    text = COUNTED_FENCE.sub(lambda fence: "\n" * fence.group().count("\n"), text)
    for kind, pattern in COUNTED[language].items():
        for match in pattern.finditer(text):
            word = match.group(1).lower()
            number = int(word) if word.isdigit() else NUMBERS[language][word]
            yield kind, number, text.count("\n", 0, match.start()) + 1, match.group()


def wrong_counts(text: str, actual: dict[str, int], language: str = "en") -> list[str]:
    """The counts of a text that differ from the code, with the right number."""
    return [
        f"line {line}: {words!r}, but there are {actual[kind]} {kind}"
        for kind, number, line, words in claims(text, language)
        if number != actual[kind]
    ]


def test_the_code_has_what_the_text_counts():
    """The counts come from the blueprint files, the card picker, the actions and the
    recorded games of the playground."""
    actual = counts_in_the_code()
    assert actual["blueprints"] >= 13
    assert actual["cards"] >= 7
    assert actual["actions"] >= 14
    assert actual["games"] >= 38


def test_the_counts_in_the_prose_match_the_code():
    """A new blueprint, card, action or game updates every sentence that counts them."""
    actual = counts_in_the_code()
    named: set[str] = set()
    wrong: list[str] = []
    for path in COUNTING:
        text = path.read_text(encoding="utf-8")
        language = language_of(path)
        named |= {kind for kind, *_ in claims(text, language)}
        name = path.relative_to(ROOT).as_posix()
        wrong += [
            f"{name}, {problem}" for problem in wrong_counts(text, actual, language)
        ]
    assert named == set(COUNTED_PATTERNS)
    assert not wrong, "\n".join(wrong)


@pytest.mark.parametrize(
    ("sentence", "kind", "number", "language"),
    [
        ("Twelve blueprints: light show, callers and reports.", "blueprints", 12, "en"),
        ("Zwölf Blueprints: Lichtshow, Caller und Berichte.", "blueprints", 12, "de"),
        (
            "The blueprints page with the eleven Autodarts blueprints",
            "blueprints",
            11,
            "en",
        ),
        (
            "Die Blueprint-Seite mit den elf Autodarts-Blueprints",
            "blueprints",
            11,
            "de",
        ),
        ("It brings 12 blueprints.", "blueprints", 12, "en"),
        ("The integration includes\nsix cards.", "cards", 6, "en"),
        ("Six dashboard cards and an automatic dashboard", "cards", 6, "en"),
        ("Sechs Dashboard-Karten und ein automatisches Dashboard", "cards", 6, "de"),
        ("It brings seven dashboard\n    cards to the picker.", "cards", 7, "en"),
        ("Some day there are 21 Autodarts\nblueprints.", "blueprints", 21, "en"),
        ("Zestien blueprints: lichtshow, opkomstmuziek.", "blueprints", 16, "nl"),
        ("Zeven dashboardkaarten en een automatisch dashboard", "cards", 7, "nl"),
        ("Alle zeven kaarten en het automatische dashboard", "cards", 7, "nl"),
        ("Seize blueprints : spectacle de lumière", "blueprints", 16, "fr"),
        ("Sept cartes de tableau de bord et un tableau de bord", "cards", 7, "fr"),
        ("Dix-sept blueprints, un jour.", "blueprints", 17, "fr"),
        ("Dieciséis blueprints (planos, en Home Assistant)", "blueprints", 16, "es"),
        ("Siete tarjetas del panel y un panel automático", "cards", 7, "es"),
        ("the thirteen `homedarts.*` actions, which need a login", "actions", 13, "en"),
        (
            "die dreizehn Aktionen `homedarts.*`, die eine Anmeldung brauchen",
            "actions",
            13,
            "de",
        ),
        ("it draws every move of 33 games, on a TV", "games", 33, "en"),
        ("Das zeichnet jeden Zug von 33 Spielen, auf Fernseher", "games", 33, "de"),
        ("- **34 recorded games** play by themselves", "games", 34, "en"),
        ("- **34 aufgezeichnete Spiele** laufen von selbst", "games", 34, "de"),
    ],
)
def test_a_wrong_count_is_found(sentence, kind, number, language):
    """The sentences the docs once had wrong, in each language, and their kin."""
    found = [(found, said) for found, said, *_ in claims(sentence, language)]
    assert found == [(kind, number)]
    code = dict.fromkeys(COUNTED_PATTERNS, 0)
    assert not wrong_counts(sentence, {**code, kind: number}, language)
    wrong = wrong_counts(sentence, {**code, kind: number + 1}, language)
    assert len(wrong) == 1
    assert wrong[0].endswith(f", but there are {number + 1} {kind}")


def test_a_wrong_count_names_its_line():
    text = (
        "# Cards\n\n```yaml\ntype: custom:homedarts-card\n```\n\nSeven dashboard cards."
    )
    assert wrong_counts(text, {"cards": 8}) == [
        "line 7: 'Seven dashboard cards', but there are 8 cards"
    ]


@pytest.mark.parametrize(
    "sentence",
    [
        "Two voice blueprints start games and enter darts.",
        "**Two games** go without a score, and three recorded games have a bot.",
        "Cricket on 20 to 10 and the bull, twelve numbers in all.",
        "The automation runs two actions after the takeout.",
        "One card per player, and a dashboard for all of them.",
        "```yaml\n# three blueprints\n```",
        '=== "YAML"\n\n    ```yaml\n    # three blueprints\n    ```',
        "Some day twenty-one blueprints, einundzwanzig Blueprints.",
        "Once cards are on a dashboard, they follow the board.",
        "Once blueprints are imported, they run on their own.",
    ],
)
def test_a_count_of_some_names_no_total(sentence):
    assert not list(claims(sentence))


@pytest.mark.parametrize(
    ("sentence", "language"),
    [
        ("Onze kaarten tonen elk spel.", "nl"),
        ("Onze cards are on a dashboard.", "en"),
        ("Seize blueprints, they said.", "en"),
    ],
)
def test_a_word_of_another_language_is_no_count(sentence, language):
    """Each text reads only the number words of its own language."""
    assert not list(claims(sentence, language))


@pytest.mark.parametrize(
    ("name", "language"),
    [
        ("README.md", "en"),
        ("README.de.md", "de"),
        ("docs/faq.nl.md", "nl"),
        ("docs/index.fr.md", "fr"),
        ("docs/installation.es.md", "es"),
        ("docs/de/karten.md", "de"),
        ("mkdocs.yml", "en"),
        (".github/repository.toml", "en"),
        ("docs/demo.min.js", "en"),
    ],
)
def test_the_language_of_a_document_is_its_name(name, language):
    assert language_of(ROOT / name) == language


COMPARE = re.compile(
    r"<!-- --8<-- \[start:compare\] -->\n(.*?)<!-- --8<-- \[end:compare\] -->",
    re.DOTALL,
)
BLOB = "https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/"
RELATIVE_LINK = re.compile(r"\]\((?![a-z]+:)([^)#][^)]*)\)")
# A page of the documentation, written as a relative link of docs/ or as a link to
# GitHub, with its anchor.
DOCS_PAGE = re.compile(
    rf"^(?:{re.escape(BLOB)}docs/)?"
    r"(?P<page>(?![a-z][a-z0-9+.-]*:|\.\./|/)[^#]+?)\.md(?P<anchor>#.*)?$"
)
# The READMEs that link to the website: the one of the project, which HACS shows,
# and its German translation, whose links lead to the German website.
READMES = {"README.md": False, "docs/README.de.md": True}
# A section of a page that the website includes, whose links are those of docs/.
SHARED = re.compile(r"\[start:([\w-]+)\].*?\[end:\1\]", re.DOTALL)


def compare_section(name: str) -> str:
    match = COMPARE.search((ROOT / "docs" / name).read_text(encoding="utf-8"))
    assert match, f"docs/{name} has no compare snippet"
    return match.group(1).strip()


def website_address(link: str, german: bool) -> str | None:
    """The address on the website of a link of a README to a page of docs/ or to the
    changelog, for the README of one language, or None for any other link.

    A German page is in de/, and so is the page of every further language in its
    folder, such as nl/. A page without one is English if a German page of its
    name exists; otherwise it is the page of both websites, and the German README
    stays on the German website, as scripts/mkdocs_hooks.py does.
    """
    # The changelog stays on GitHub until the merge of #393 has published
    # changelog.html: the link check would find no page before. Then it is
    # f"{WEBSITE}{'de/' if german else ''}changelog.html".
    match = DOCS_PAGE.match(link)
    if match is None:
        return None
    page, anchor = match["page"], match["anchor"] or ""
    stem, _, language = page.rpartition(".")
    if stem and language in FURTHER:
        return f"{WEBSITE}{language}/{stem}.html{anchor}"
    if page == "README":
        return f"{WEBSITE}{'de/' if german else ''}{anchor}"
    english = (DOCS / f"{page}.de.md").is_file()
    return f"{WEBSITE}{'de/' if german and not english else ''}{page}.html{anchor}"


def website_links(text: str, german: bool) -> str:
    """The links of a docs page to other pages as the READMEs have them."""
    return RELATIVE_LINK.sub(
        lambda link: f"]({website_address(link[1], german) or link[1]})", text
    )


@pytest.mark.parametrize(
    ("link", "german", "address"),
    [
        ("faq.md#top", False, f"{WEBSITE}faq.html#top"),
        (f"{BLOB}docs/faq.md", False, f"{WEBSITE}faq.html"),
        ("faq.de.md#oben", True, f"{WEBSITE}de/faq.html#oben"),
        ("faq.nl.md#spelen", False, f"{WEBSITE}nl/faq.html#spelen"),
        ("index.fr.md", True, f"{WEBSITE}fr/index.html"),
        (f"{BLOB}docs/installation.es.md", False, f"{WEBSITE}es/installation.html"),
        ("development.md", True, f"{WEBSITE}development.html"),
        ("releases.md#x", True, f"{WEBSITE}de/releases.html#x"),
        ("decisions/0001-x.md", True, f"{WEBSITE}de/decisions/0001-x.html"),
        (f"{BLOB}docs/README.md#languages", False, f"{WEBSITE}#languages"),
        # f"{WEBSITE}de/changelog.html" once the changelog page is published.
        (f"{BLOB}CHANGELOG.md", True, None),
        ("README.md", True, f"{WEBSITE}de/"),
        (f"{BLOB}SECURITY.md", False, None),
        ("../CHANGELOG.md", False, None),
        ("https://autodarts.com/", False, None),
    ],
)
def test_a_readme_link_to_a_page_has_its_address_on_the_website(link, german, address):
    assert website_address(link, german) == address


def test_website_links_leave_the_other_links():
    text = "[a](faq.md#top) [b](https://autodarts.com/) [c](#here)"
    assert website_links(text, False) == (
        f"[a]({WEBSITE}faq.html#top) [b](https://autodarts.com/) [c](#here)"
    )


def test_the_readmes_link_to_the_pages_of_the_website():
    """The website has the search, the dark mode and the switch of the language.

    GitHub shows the files of docs/ as plain Markdown; HACS can't follow relative
    links. The German README keeps the line of GitHub at its top, with the project
    page and its English overview, and the section that the website includes.
    """
    found = []
    for name, german in READMES.items():
        text = (ROOT / name).read_text(encoding="utf-8")
        if german:
            text = SHARED.sub("", text.split("\n", 3)[3])
        for target in targets_of(text):
            if (address := website_address(target, german)) is not None:
                found.append(f"{name}: {target} -> {address}")
    assert not found, "Link to the website instead:\n" + "\n".join(found)


@pytest.mark.parametrize(
    ("source", "readme"),
    [("coming-from.md", "README.md"), ("coming-from.de.md", "docs/README.de.md")],
)
def test_the_readmes_carry_the_comparison_of_the_website(source, readme):
    """GitHub and HACS can't include the snippet, so the READMEs copy it, with
    links to the website."""
    section = website_links(compare_section(source), READMES[readme])
    assert section in (ROOT / readme).read_text(encoding="utf-8"), (
        f"{readme} differs from the compare snippet of docs/{source}"
    )
