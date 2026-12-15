"""The frames of every make of dartboard with Bluetooth, and the beds they name.

The frames are those that the projects in the documentation of each module
recorded from real boards; tests/test_bluetooth_boards.py connects them."""

from __future__ import annotations

import pytest
from homeassistant.components.bluetooth import BluetoothServiceInfoBleak

from custom_components.homedarts.bluetooth_boards import MODELS
from custom_components.homedarts.bluetooth_boards.dartslive import (
    DartsliveDecoder,
    bed_of_code,
)
from custom_components.homedarts.bluetooth_boards.granboard import (
    FRAMES,
    GranboardDecoder,
)
from custom_components.homedarts.bluetooth_boards.model import BUTTON, NOTHING, Frame
from custom_components.homedarts.bluetooth_boards.sdb import REPEAT_SECONDS, SdbDecoder
from custom_components.homedarts.bluetooth_boards.smartboard import (
    CLOCKWISE,
    SmartboardDecoder,
    button_number,
)
from custom_components.homedarts.bluetooth_boards.smartness import SmartnessDecoder
from custom_components.homedarts.manual import parse_bed

# Every bed of a board, as the actions name them: two singles of each number,
# the inner and the outer one, its double and its treble, and the two bulls.
EVERY_BED = sorted(
    [f"{ring}{number}" for number in range(1, 21) for ring in ("S", "S", "D", "T")]
    + ["25", "BULL"]
)


def beds(frames: list[Frame]) -> list[str | None]:
    return [frame.bed for frame in frames]


def info(name: str | None, uuids: list[str]) -> BluetoothServiceInfoBleak:
    return BluetoothServiceInfoBleak(
        name=name or "",
        address="AA:BB:CC:DD:EE:01",
        rssi=-60,
        manufacturer_data={},
        service_data={},
        service_uuids=uuids,
        source="local",
        device=None,
        advertisement=None,
        connectable=True,
        time=0,
        tx_power=None,
    )


def test_every_bed_of_every_make_is_one_of_the_actions():
    """The link enters every bed that a decoder names as the action would."""
    for bed in [*EVERY_BED, *FRAMES.values()]:
        assert bed == BUTTON or parse_bed(bed)["name"] == bed


def test_a_make_is_known_by_its_name_or_by_its_service():
    smartboard = MODELS["smartboard"]
    assert smartboard.matches(info("joofunn Dartboard", []))
    assert smartboard.matches(info("JOOFUNN DARTBOARD (B)", []))
    # Its service is a common one, so the service alone is no Smartboard.
    assert not smartboard.matches(info("Lamp", [smartboard.service]))
    assert not smartboard.matches(info(None, []))
    granboard = MODELS["granboard"]
    assert granboard.matches(info("", [granboard.service.upper()]))
    assert not granboard.matches(info("GRANBOARD", []))


# -- Granboard -------------------------------------------------------------------

# Frames as the board sends them, one notification each.
RECORDED = {
    b"3.4@": "T20",
    b"3.3@": "S20",
    b"3.5@": "S20",
    b"3.6@": "D20",
    b"2.3@": "S1",
    b"9.0@": "T2",
    b"8.2@": "D2",
    b"11.4@": "S7",
    b"10.0@": "T17",
    b"4.6@": "D5",
    b"8.0@": "25",
    b"4.0@": "BULL",
}


def test_every_bed_of_a_granboard_has_one_frame():
    assert sorted(bed for bed in FRAMES.values() if bed != BUTTON) == EVERY_BED
    assert FRAMES["BTN"] == BUTTON


@pytest.mark.parametrize(("frame", "bed"), RECORDED.items())
def test_recorded_frames_of_a_granboard_name_their_beds(frame, bed):
    assert GranboardDecoder().feed(frame) == [Frame(frame[:-1].decode(), bed)]


def test_the_button_of_a_granboard():
    assert GranboardDecoder().feed(b"BTN@") == [Frame("BTN", BUTTON)]


def test_frames_split_or_joined_by_notifications_stay_whole():
    decoder = GranboardDecoder()
    assert decoder.feed(b"3.") == []
    assert beds(decoder.feed(bytearray(b"4@8.0@4"))) == ["T20", "25"]
    assert beds(decoder.feed(b".0@")) == ["BULL"]
    # Padding and empty frames are no frames.
    assert decoder.feed(b"\x00BTN\r\n@@ @") == [Frame("BTN", BUTTON)]


def test_noise_without_an_end_is_dropped():
    decoder = GranboardDecoder()
    assert decoder.feed(b"x" * 17) == []
    assert beds(decoder.feed(b"3.4@")) == ["T20"]
    assert decoder.feed(b"\xff\xfe@7.7@") == [
        Frame("��", None),
        Frame("7.7", None),
    ]


# -- Unicorn Smartboard ----------------------------------------------------------


def test_every_bed_of_a_smartboard():
    decoder = SmartboardDecoder()
    found = []
    for number in range(1, 21):
        frames = [decoder.feed(bytes((number, ring)))[0] for ring in range(4)]
        assert beds(frames) == [
            f"S{number}",
            f"S{number}",
            f"D{number}",
            f"T{number}",
        ]
        found += beds(frames)
    found += beds(decoder.feed(b"\x19\x00") + decoder.feed(b"\x19\x02"))
    assert sorted(found) == EVERY_BED


def test_the_frames_of_a_smartboard_and_its_button():
    decoder = SmartboardDecoder()
    assert decoder.feed(bytearray(b"\x14\x03")) == [Frame("14 03", "T20")]
    assert decoder.feed(b"\x19\x01") == [Frame("19 01", "25")]
    assert decoder.feed(b"\x19\x02") == [Frame("19 02", "BULL")]
    assert decoder.feed(b"\x55\xaa") == [Frame("55 aa", BUTTON)]


@pytest.mark.parametrize(
    "frame",
    [
        # No ring of the bull, a number and a ring the board has not, and
        # frames of other lengths.
        b"\x19\x03",
        b"\x15\x01",
        b"\x00\x01",
        b"\x14\x04",
        b"\x14",
        b"\x14\x03\x00",
        b"",
    ],
)
def test_frames_of_a_smartboard_that_name_no_bed(frame):
    (decoded,) = SmartboardDecoder().feed(frame)
    assert decoded == Frame(frame.hex(" "), None)


@pytest.mark.parametrize("beside", CLOCKWISE)
def test_the_ring_of_a_smartboard_turns_with_the_number_beside_its_button(beside):
    """The board counts as if the 15 were beside its button; the bed beside it
    is the number the options name, and every other number turns alike."""
    decoder = SmartboardDecoder(beside)
    assert beds(decoder.feed(b"\x0f\x03")) == [f"T{beside}"]
    # The numbers keep their order clockwise.
    turned = [decoder.feed(bytes((number, 2)))[0].bed for number in CLOCKWISE]
    start = CLOCKWISE.index(beside)
    assert turned == [f"D{number}" for number in CLOCKWISE[start:] + CLOCKWISE[:start]]
    # The bull does not turn.
    assert beds(decoder.feed(b"\x19\x02")) == ["BULL"]


def test_a_smartboard_turned_by_one_number():
    # The 2 beside the button: the board's 15 is the 2, its 10 the 15.
    decoder = SmartboardDecoder(2)
    assert beds(decoder.feed(b"\x0f\x01")) == ["S2"]
    assert beds(decoder.feed(b"\x0a\x02")) == ["D15"]
    assert beds(decoder.feed(b"\x14\x03")) == ["T1"]


@pytest.mark.parametrize(
    ("options", "number"),
    [
        ({}, 15),
        ({"button_number": 2}, 2),
        ({"button_number": "20"}, 20),
        # A number the board has not, or none, is its own count.
        ({"button_number": 0}, 15),
        ({"button_number": 25}, 15),
        ({"button_number": "x"}, 15),
        ({"button_number": None}, 15),
    ],
)
def test_the_number_beside_the_button_in_the_options(options, number):
    assert button_number(options) == number
    assert MODELS["smartboard"].decoder(options).feed(b"\x0f\x03")[0].bed == (
        f"T{number}"
    )


# -- DARTSLIVE Home and Smartness ------------------------------------------------


def test_every_code_of_a_dartslive_names_one_bed():
    found = [bed_of_code(code) for code in range(0x100)]
    assert sorted(bed for bed in found if bed) == EVERY_BED
    # The codes count up the rings, from the inner singles to the trebles.
    assert [bed_of_code(code) for code in (1, 20, 21, 40, 41, 60, 61, 80)] == [
        "S1",
        "S20",
        "S1",
        "S20",
        "D1",
        "D20",
        "T1",
        "T20",
    ]
    assert (bed_of_code(0x51), bed_of_code(0x52)) == ("25", "BULL")
    assert bed_of_code(0) is None
    assert bed_of_code(0x53) is None


def test_the_frames_of_a_dartslive():
    decoder = DartsliveDecoder()
    assert decoder.feed(bytearray(b"\xa1\x03\x3d\x00\x00")) == [
        Frame("a1 03 3d 00 00", "T1")
    ]
    assert beds(decoder.feed(b"\xa1\x03\x52\x00\x00")) == ["BULL"]
    assert beds(decoder.feed(b"\xa2\x03\x54\x00\x04")) == [BUTTON]
    # Another kind of frame, one too short and one of no bed.
    assert beds(decoder.feed(b"\xa1\x01\x3d\x00\x00")) == [None]
    assert beds(decoder.feed(b"\xa1\x03")) == [None]
    assert beds(decoder.feed(b"\xa1\x03\x00\x00\x00")) == [None]


def test_the_frames_of_a_smartness_board():
    decoder = SmartnessDecoder()
    assert decoder.feed(bytearray(b"\x50")) == [Frame("50", "T20")]
    assert beds(decoder.feed(b"\x15")) == ["S1"]
    assert beds(decoder.feed(b"\x51")) == ["25"]
    assert beds(decoder.feed(b"\x65")) == [BUTTON]
    # A code of no bed, and frames of other lengths.
    assert beds(decoder.feed(b"\x00")) == [None]
    assert beds(decoder.feed(b"\x50\x00")) == [None]
    assert beds(decoder.feed(b"")) == [None]


# -- SDB -------------------------------------------------------------------------


class Clock:
    def __init__(self) -> None:
        self.now = 100.0

    def __call__(self) -> float:
        return self.now


def frame(sequence: int, ring: int, ones: int, tens: int, check: int = 0) -> bytes:
    checksum = (ring + ones + tens + check) & 0xFF
    return sequence.to_bytes(4, "little") + bytes((0, 0, ring, ones, tens, checksum))


def test_every_bed_of_an_sdb_board():
    decoder = SdbDecoder(Clock())
    found = []
    for number in range(1, 21):
        for ring in (0x0A, 0x0B, 0x0C, 0x0D):
            data = frame(len(found), ring, number % 10, number // 10)
            found += beds(decoder.feed(data))
    found += beds(decoder.feed(frame(90, 0x0C, 0x00, 0x0E)))
    found += beds(decoder.feed(frame(91, 0x0D, 0x00, 0x0F)))
    assert sorted(found) == EVERY_BED


def test_the_frames_of_an_sdb_board():
    decoder = SdbDecoder(Clock())
    data = frame(7, 0x0B, 0, 2)
    assert data.hex(" ") == "07 00 00 00 00 00 0b 00 02 0d"
    assert decoder.feed(bytearray(data)) == [Frame(data.hex(" "), "T20")]
    assert beds(decoder.feed(frame(8, 0x0A, 9, 1))) == ["S19"]
    assert beds(decoder.feed(frame(9, 0x0D, 5, 0))) == ["D5"]


@pytest.mark.parametrize(
    ("tens", "bed"), [(0xFF, BUTTON), (0xCC, NOTHING), (0xDD, NOTHING), (0xEE, NOTHING)]
)
def test_the_buttons_of_an_sdb_board(tens, bed):
    assert beds(SdbDecoder(Clock()).feed(frame(1, 0, 0, tens))) == [bed]


@pytest.mark.parametrize(
    "data",
    [
        # A wrong checksum, frames of other lengths, a ring, a number and a
        # button the board has not.
        frame(1, 0x0B, 0, 2, check=1),
        frame(1, 0x0B, 0, 2)[:9],
        frame(1, 0x0B, 0, 2) + b"\x00",
        frame(1, 0x0E, 0, 2),
        frame(1, 0x0B, 1, 2),
        frame(1, 0x0B, 0, 0),
        frame(1, 0x00, 0, 0x11),
        frame(1, 0x0C, 0x01, 0x0E),
    ],
)
def test_frames_of_an_sdb_board_that_name_no_bed(data):
    assert beds(SdbDecoder(Clock()).feed(data)) == [None]


def test_an_sdb_board_that_sends_a_hit_twice():
    clock = Clock()
    decoder = SdbDecoder(clock)
    hit = frame(1, 0x0B, 0, 2)
    assert beds(decoder.feed(hit)) == ["T20"]
    clock.now += REPEAT_SECONDS - 0.1
    assert beds(decoder.feed(hit)) == [NOTHING]
    # The next hit in the same bed has its own count.
    assert beds(decoder.feed(frame(2, 0x0B, 0, 2))) == ["T20"]
    # The same frame after a second is another hit.
    clock.now += REPEAT_SECONDS
    assert beds(decoder.feed(frame(2, 0x0B, 0, 2))) == ["T20"]
    # A frame with a wrong checksum does not count as the last one.
    assert beds(decoder.feed(frame(2, 0x0B, 0, 2, check=1))) == [None]
    assert beds(decoder.feed(frame(2, 0x0B, 0, 2))) == [NOTHING]


def test_an_sdb_board_reads_the_clock_of_the_system():
    assert beds(MODELS["sdb"].decoder({}).feed(frame(1, 0x0B, 0, 2))) == ["T20"]
