"""The cards as the one file that a page loads.

In frontend/ the cards are many files that import each other. Home Assistant answers six
requests of a browser at a time, so a page that asked for each of them would show its
first card later: by half a second from outside the home. The integration therefore joins
them when it starts, each file once and after those it takes something from. What a
browser runs is what the files say, line by line, without a build and without a second
copy in the repository.

A file of the cards keeps to this, which tests/test_card_bundle.py checks:

- It takes names from the others with `import { fill } from "./texts.js";`, at the start
  of a line and without giving them other names, and hands on its own with `export` before
  the declaration.
- No other file has the name of one of its functions, constants or classes, exported or
  not: joined, they are all in one scope.
- The files don't import each other in a circle.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from pathlib import PurePosixPath

# The module that names every other one, and the only one whose exports stay.
ENTRY = "homedarts-card.js"
# A statement that takes something from another file, or hands on all of it.
_IMPORT = re.compile(r'^(?:import|export \*)[^;"]*"\./([^"]+)";\n', re.MULTILINE)
_EXPORT = re.compile(
    r"^export (?=(?:async function|function|const|let|class) )", re.MULTILINE
)
# The texts of a language are the only thing that a file hands on without a name.
_TEXTS = re.compile(r"^export default ", re.MULTILINE)


def bundle(files: Mapping[str, bytes]) -> bytes:
    """The card module with every file that it needs, as one module.

    `files` are those of the folder by their paths in it, such as text/de.js.
    """
    joined: list[str] = []
    seen: set[str] = set()

    def add(name: str) -> None:
        if name in seen:
            return
        seen.add(name)
        source = files[name].decode()
        for other in _IMPORT.findall(source):
            add(other)
        code = _IMPORT.sub("", source)
        if name != ENTRY:
            code = _EXPORT.sub("", code)
            # The texts in text/de.js are `de` for the file that imports them.
            code = _TEXTS.sub(f"const {PurePosixPath(name).stem} = ", code)
        joined.append(f"// {name}\n{code}")

    add(ENTRY)
    return "\n".join(joined).encode()
