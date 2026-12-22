"""The issue and discussion forms are valid GitHub forms, so none silently disappears.

GitHub hides a form with an invalid body from the "new issue" page without an
error, and starts a discussion without its form, so the structure is checked here.
"""

import re
from pathlib import Path

import pytest
import yaml

GITHUB = Path(__file__).parents[1] / ".github"
FORMS = sorted((GITHUB / "ISSUE_TEMPLATE").glob("*.yml"))
FORMS = [form for form in FORMS if form.name != "config.yml"]
# A discussion form is named after the slug of its category, such as show-and-tell.
DISCUSSION_FORMS = sorted((GITHUB / "DISCUSSION_TEMPLATE").glob("*.yml"))
DISCUSSION_KEYS = {"title", "labels", "body"}
ISSUE_KEYS = DISCUSSION_KEYS | {"name", "description", "assignees", "projects", "type"}
TYPES = {"markdown", "textarea", "input", "dropdown", "checkboxes"}


@pytest.mark.parametrize("form", FORMS, ids=lambda path: path.name)
def test_issue_form_is_valid(form):
    data = yaml.safe_load(form.read_text(encoding="utf-8"))
    assert set(data) <= ISSUE_KEYS
    assert data["name"] and data["description"]
    assert_valid_body(data["body"])


@pytest.mark.parametrize("form", DISCUSSION_FORMS, ids=lambda path: path.name)
def test_discussion_form_is_valid(form):
    data = yaml.safe_load(form.read_text(encoding="utf-8"))
    assert set(data) <= DISCUSSION_KEYS
    assert_valid_body(data["body"])


def assert_valid_body(body):
    """The fields of a form are what GitHub can show."""
    assert any(field["type"] != "markdown" for field in body)
    ids = [field["id"] for field in body if "id" in field]
    assert len(ids) == len(set(ids)), "field ids must be unique"
    assert all(re.fullmatch(r"[\w-]+", name, re.ASCII) for name in ids), ids
    labels = [field["attributes"].get("label") for field in body]
    labels = [label for label in labels if label is not None]
    assert len(labels) == len(set(labels)), "field labels must be unique"
    for field in body:
        assert field["type"] in TYPES
        if field["type"] == "markdown":
            assert field["attributes"]["value"].strip()
            continue
        assert "id" in field and field["attributes"]["label"]
        if field["type"] == "dropdown":
            options = field["attributes"]["options"]
            assert options and len(options) == len(set(options))
            # Without quotes, YAML reads Yes and No as true and false, which GitHub
            # refuses, and it adds None itself to a list without a required answer.
            assert all(isinstance(option, str) for option in options), options
            assert "none" not in {option.strip().lower() for option in options}
        if field["type"] == "checkboxes":
            boxes = [option["label"] for option in field["attributes"]["options"]]
            assert all(boxes) and len(boxes) == len(set(boxes))


def test_the_tester_report_asks_the_questions_of_the_tester_call():
    form = next(form for form in FORMS if form.name == "tester_report.yml")
    ids = {field.get("id") for field in yaml.safe_load(form.read_text("utf-8"))["body"]}
    assert {"board_software", "tried", "helped", "problems", "missing"} <= ids


def test_show_and_tell_asks_for_the_board_and_its_setup():
    """The "Show your board" call of the README leads to this form."""
    form = GITHUB / "DISCUSSION_TEMPLATE" / "show-and-tell.yml"
    body = yaml.safe_load(form.read_text("utf-8"))["body"]
    fields = {field.get("id"): field for field in body}
    assert {"photo", "board_software", "screen", "automations"} <= set(fields)
    assert fields["photo"]["validations"]["required"] is True


@pytest.mark.parametrize(
    "form",
    [
        "ISSUE_TEMPLATE/board_compatibility.yml",
        "ISSUE_TEMPLATE/bug_report.yml",
        "ISSUE_TEMPLATE/tester_report.yml",
        "DISCUSSION_TEMPLATE/show-and-tell.yml",
    ],
)
def test_every_form_that_asks_for_the_board_offers_each_kind_of_it(form):
    """Someone at a dartboard with Bluetooth or a Winmau device finds it in the list,
    and needs no version of an Autodarts software that the board does not have."""
    body = yaml.safe_load((GITHUB / form).read_text("utf-8"))["body"]
    (boards,) = [
        field["attributes"]["options"]
        for field in body
        if field.get("id") in ("board_manager", "board_software")
    ]
    for kind in ("Board Manager 1", "Autodarts Desktop", "Winmau", "over Bluetooth"):
        assert any(kind in option for option in boards), kind
    versions = [
        field.get("validations", {}).get("required", False)
        for field in body
        if field.get("id") in ("board_manager_version", "board_software_version")
    ]
    assert not any(versions)
