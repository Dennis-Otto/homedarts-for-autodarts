"""A picture of the documentation shows its subject whole: the screenshot tool brings it
into sight, lets the window grow where it has no room, and ends the run where a part of
it stays hidden, instead of saving a picture of something else."""

import ast
import math
from collections.abc import Callable
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import pytest

TOOL = Path(__file__).parent / "e2e" / "screenshots.py"
SOURCE = ast.parse(TOOL.read_text(encoding="utf-8"))
FUNCTIONS = {node.name: node for node in SOURCE.body if hasattr(node, "name")}
TOOLBAR = 56


class Page:
    """A page with elements below each other, and a toolbar over its top; the title of
    a dialog lies beside what scrolls, and covers nothing."""

    def __init__(self, toolbar: int = TOOLBAR) -> None:
        self.viewport_size = {"width": 1280, "height": 800}
        self.toolbar = toolbar
        self.top = 0
        self.sizes: list[int] = []

    def set_viewport_size(self, size: dict[str, int]) -> None:
        self.viewport_size = size
        self.sizes.append(size["height"])

    def evaluate(self, script: str, *_: Any) -> None:
        if "scrollTo(0, 0)" in script:
            self.top = 0

    def screenshot(self, path: str) -> None:
        Path(path).write_text("picture")


class Element:
    """An element of such a page: from where it begins, how high it is, and what of it
    stays behind something else wherever it is."""

    def __init__(self, page: Page, begins: int, height: int, lost: int = 0) -> None:
        self.page, self.begins, self.height, self.lost = page, begins, height, lost

    def __str__(self) -> str:
        return "the card"

    def scroll_into_view_if_needed(self) -> None:
        """Leaves the page where it is, as for an element in sight below the toolbar."""

    def evaluate(self, script: str) -> dict[str, Any] | None:
        window = self.page.viewport_size["height"]
        if "scrollIntoView" in script:
            self.page.top = max(0, self.begins + self.height // 2 - window // 2)
            return None
        assert script == "HIDDEN"
        above = max(0, self.page.top + self.page.toolbar - self.begins)
        below = max(0, self.begins + self.height - self.page.top - window)
        missing = above + below + self.lost
        return {"what": f"{missing} px", "missing": missing} if missing else None


def tool(name: str, tmp_path: Path, **more: Any) -> Callable[..., Any]:
    """A function of the tool with those it calls; it can't be imported without
    Playwright."""
    names = [
        *("hidden", "grow", "bring_into_sight", "make_room", "require_whole", "whole"),
        name,
    ]
    space = {
        "HIDDEN": "HIDDEN",
        "FRAMES": "FRAMES",
        "GROWTHS": 10,
        "OUTPUT": tmp_path,
        "contextmanager": contextmanager,
        "settle": lambda *_: None,
        "saved": lambda path: None,
        **more,
    }
    body = [
        ast.ImportFrom("__future__", [ast.alias("annotations")], 0),
        *(FUNCTIONS[one] for one in dict.fromkeys(names)),
    ]
    code = ast.fix_missing_locations(ast.Module(body, []))
    exec(compile(code, "screenshots.py", "exec"), space)
    return space[name]


def test_what_is_in_sight_leaves_the_window_as_it_is(tmp_path):
    page = Page()
    with tool("whole", tmp_path)(page, "card.png", Element(page, 100, 500)):
        assert page.top == 0
    assert page.sizes == []


def test_what_is_further_down_scrolls_into_sight_in_the_same_window(tmp_path):
    page = Page()
    with tool("whole", tmp_path)(page, "card.png", Element(page, 2000, 500)):
        assert page.top == 1850
    assert page.sizes == []


@pytest.mark.parametrize("begins", [TOOLBAR, 1500])
@pytest.mark.parametrize("height", [760, 1300, 4000])
def test_the_window_grows_for_what_is_taller_and_is_as_before_afterwards(
    tmp_path, begins, height
):
    page = Page()
    card = Element(page, begins, height)
    with tool("whole", tmp_path)(page, "card.png", card):
        assert card.evaluate("HIDDEN") is None
        assert height < page.viewport_size["height"] <= height + 4 * TOOLBAR
    assert page.viewport_size["height"] == 800


def test_the_window_grows_for_what_is_around_a_setting_as_well(tmp_path):
    page = Page(toolbar=0)
    card = Element(page, 1500, 1300)
    with tool("whole", tmp_path)(page, "voice.png", card, around=8):
        end = page.top + page.viewport_size["height"]
        assert (card.begins - page.top, end - card.begins - card.height) == (8, 8)


def test_the_window_grows_for_all_from_an_element_down_to_the_last(tmp_path):
    page = Page(toolbar=0)
    first, last = Element(page, 1500, 40), Element(page, 3000, 200)
    with tool("whole", tmp_path)(page, "voice.png", first, last=last):
        assert first.evaluate("HIDDEN") is last.evaluate("HIDDEN") is None
    assert page.viewport_size["height"] == 800


def test_a_picture_without_its_subject_ends_the_run_by_its_name(tmp_path):
    page = Page()
    with (
        pytest.raises(RuntimeError, match=r"card\.png doesn't show the card whole: 40"),
        tool("whole", tmp_path)(page, "card.png", Element(page, 100, 500, lost=40)),
    ):
        raise AssertionError("no picture of it")


def test_a_picture_of_the_page_shows_everything_named_from_its_top(tmp_path):
    page = Page()
    page.top = 700
    shot = tool("page_shot", tmp_path)
    shot(page, "lobby", Element(page, 100, 300), Element(page, 1200, 200))
    assert page.top == 0
    assert page.viewport_size["height"] == 1400
    assert (tmp_path / "lobby.png").exists()


def test_a_picture_of_the_page_as_it_is_leaves_the_page_where_it_is(tmp_path):
    page = Page()
    page.top = 700
    tool("page_shot", tmp_path)(page, "board")
    assert (page.top, page.sizes) == (700, [])


def test_a_page_that_never_shows_something_named_gives_no_picture(tmp_path):
    page = Page()
    with pytest.raises(RuntimeError, match=r"^lobby\.png doesn't show"):
        tool("page_shot", tmp_path)(page, "lobby", Element(page, 100, 300, lost=8))
    assert not (tmp_path / "lobby.png").exists()


class Parts(Page):
    """A page with a part of a card at one place, whatever the height of the window."""

    def __init__(self, top: int, height: int) -> None:
        super().__init__()
        self.clip = {"x": 0, "y": top, "width": 400, "height": height}

    def evaluate(self, script: str, *_: Any) -> dict[str, int] | None:
        return self.clip if script == "PARTS" else super().evaluate(script)

    def screenshot(self, path: str, clip: dict[str, int]) -> None:
        super().screenshot(path)
        assert clip["y"] + clip["height"] <= self.viewport_size["height"]


@pytest.mark.parametrize(
    ("top", "height", "sizes"), [(100, 700, []), (100, 1200, [1300, 800])]
)
def test_a_part_of_a_card_has_its_end_in_the_window(tmp_path, top, height, sizes):
    page = Parts(top, height)
    shot = tool("part_shot", tmp_path, PARTS="PARTS", math=math)
    shot(page, "trends", "a-card", [".trends"])
    assert (tmp_path / "trends.png").exists()
    assert page.sizes == sizes


def test_a_part_that_begins_above_the_window_gives_no_picture(tmp_path):
    shot = tool("part_shot", tmp_path, PARTS="PARTS", math=math)
    with pytest.raises(RuntimeError, match=r"^trends\.png doesn't show a-card"):
        shot(Parts(-20, 300), "trends", "a-card", [".trends"])
    assert not (tmp_path / "trends.png").exists()


def test_an_animation_says_which_of_its_frames_miss_a_part(tmp_path):
    recorder = tool("Recorder", tmp_path, RAW=None)
    page = Page()
    page.locator = lambda tag: type("All", (), {"first": Element(page, 100, 500)})
    one = recorder(page)
    one.hidden = ["frame 2: 40 px"]
    with pytest.raises(RuntimeError, match=r"^lobby\.webp .* whole: frame 2: 40 px$"):
        one.save("lobby")
