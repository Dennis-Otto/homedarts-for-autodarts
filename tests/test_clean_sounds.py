"""What is in a sound besides the sound, and that none of it goes with a voice that somebody
shares: programs write names, folders and dates there."""

import io
import struct
import wave

import pytest

from custom_components.homedarts.clean_sounds import clean_sound

SECRETS = (b"Kim Example", b"C:\\Users\\kim", b"2026-12-27", b"voice-id-of-kim")
SECRET = b" ".join(SECRETS)


def mp3(said: str = "") -> bytes:
    """A frame of an MP3 file of 32 kilobits a second, with a text for its sound."""
    return b"\xff\xfb\x10\x00" + said.encode().ljust(100, b"\0")


def wav(said: str = "") -> bytes:
    """A WAV file as an engine makes it, with a text for its samples."""
    file = io.BytesIO()
    with wave.open(file, "wb") as made:
        made.setnchannels(1)
        made.setsampwidth(2)
        made.setframerate(22_050)
        made.writeframes(said.encode().ljust(100, b"\0"))
    return file.getvalue()


def tagged(text: bytes, flags: int = 0) -> bytes:
    """The tags at the beginning of an MP3 file."""
    body = b"TPE1" + struct.pack(">IH", len(text) + 1, 0) + b"\3" + text
    size = bytes(len(body) >> shift & 127 for shift in (21, 14, 7, 0))
    return b"ID3\4\0" + bytes([flags]) + size + body


def part(name: bytes, content: bytes) -> bytes:
    return name + struct.pack("<I", len(content)) + content + bytes(len(content) % 2)


def riff(*parts: bytes) -> bytes:
    body = b"WAVE" + b"".join(parts)
    return b"RIFF" + struct.pack("<I", len(body)) + body


SOUND = mp3("one") + mp3("two")
# One of 417 bytes, longer than most tags.
LONG = b"\xff\xfb\x90\x00".ljust(417, b"\0")
OLD_TAGS = (b"TAG" + SECRET).ljust(128, b"\0")
# The head and the end of an APE tag are alike but for what they say to be.
APE_HEAD, APE_END = (
    struct.pack("<8sIIII8x", b"APETAGEX", 2_000, 200, 1, flags)
    for flags in (0xA0000000, 0x80000000)
)
APE = APE_HEAD + SECRET + b"\xff\xfb\x10\x00" + APE_END
HEAD = struct.pack("<HHIIHH", 1, 1, 22_050, 44_100, 2, 16)


@pytest.mark.parametrize(
    "audio",
    [
        SOUND,
        tagged(SECRET) + SOUND,
        tagged(SECRET) + tagged(SECRET) + SOUND,
        # Tags whose head comes once more behind them, and ones between two frames.
        tagged(SECRET, 16) + b"3DI" + bytes(7) + SOUND,
        mp3("one") + tagged(SECRET) + mp3("two"),
        # Tags at the end, of both kinds, one of them with bytes like those of a frame.
        SOUND + OLD_TAGS,
        SOUND + APE,
        SOUND + APE + OLD_TAGS,
        # The rest of such a tag looks like a last frame.
        SOUND + b"TAG".ljust(24) + mp3(SECRET.decode()),
        # Whatever stands before the first frame, and a frame that breaks off.
        SECRET + b"\xff\xfb" + SECRET + SOUND,
        SOUND + mp3("three")[:50],
        # And one behind which nobody knows what begins: it may not be whole.
        SOUND + mp3("three") + b"\xff",
        SOUND + mp3("three") + SECRET,
    ],
)
def test_an_mp3_file_is_its_frames(audio):
    assert clean_sound(".mp3", audio) == SOUND


@pytest.mark.parametrize(
    "behind",
    [
        OLD_TAGS,
        APE,
        APE + OLD_TAGS,
        # One of an older kind, which has only an end, and one that is cut off itself.
        SECRET * 3 + APE_END,
        SECRET * 3 + APE_END[:8],
        # Another file behind it, with tags of its own.
        tagged(SECRET) + LONG * 2,
        # Tags that nobody knows.
        SECRET * 9,
    ],
)
def test_a_frame_that_breaks_off_takes_nothing_along(behind):
    """Wherever it does: it says to be longer than it is, and what comes next stands in its
    place."""
    for cut in range(1, len(LONG)):
        clean = clean_sound(".mp3", LONG * 2 + LONG[:cut] + behind)
        assert clean and not set(clean) - set(LONG), cut


@pytest.mark.parametrize(
    ("head", "length"),
    [
        # MPEG 1, 2 and 2.5, with and without a byte that fills up.
        (b"\xff\xfb\x90\x00", 417),
        (b"\xff\xfb\x92\x00", 418),
        (b"\xff\xf3\x84\x00", 192),
        (b"\xff\xe3\x18\x00", 72),
    ],
)
def test_the_length_of_a_frame_is_that_of_its_kind(head, length):
    frame = head.ljust(length, b"\0")
    assert clean_sound(".mp3", SECRET + frame * 3 + OLD_TAGS) == frame * 3
    assert clean_sound(".mp3", frame[:-1]) is None


@pytest.mark.parametrize(
    "head",
    [
        # Of another layer, of no version, and with a rate or samples that no file has.
        *(b"\xff\xfd\x90\x00", b"\xff\xeb\x90\x00", b"\xff\xfb\x00\x00"),
        *(b"\xff\xfb\xf0\x00", b"\xff\xfb\x9c\x00", b"\xff\x1b\x90\x00"),
    ],
)
def test_a_file_without_a_frame_is_no_clean_sound(head):
    assert clean_sound(".mp3", head.ljust(2_000, b"\0")) is None


@pytest.mark.parametrize(
    "audio",
    [b"", b"ID3", tagged(SECRET), tagged(SECRET)[:20], b"ID3\4\0\0\x7f\x7f\x7f\x7f"],
)
def test_tags_alone_are_no_sound(audio):
    assert clean_sound(".mp3", audio) is None


def test_a_wav_file_is_its_samples():
    plain = wav("one")
    sound = part(b"data", b"one!")
    assert clean_sound(".wav", plain) == plain
    known = riff(part(b"fmt ", HEAD), sound)
    for audio in (
        riff(part(b"LIST", SECRET), part(b"fmt ", HEAD), sound),
        # A head with more behind it, parts of any kind, and whatever is behind the last one.
        riff(part(b"fmt ", HEAD + b"\0\0" + SECRET), sound, part(b"id3 ", SECRET)),
        riff(part(b"bext", SECRET + b"!"), part(b"fmt ", HEAD), sound) + SECRET,
        # What stands there twice counts once.
        riff(part(b"fmt ", HEAD), part(b"fmt ", SECRET), sound, part(b"data", SECRET)),
    ):
        assert clean_sound(".wav", audio) == known
    odd = riff(part(b"fmt ", HEAD), part(b"data", b"one"))
    assert clean_sound(".wav", odd) == odd
    # One with a longer head, which says what kind of samples it has.
    head = struct.pack("<HHIIHHHHI16s", 0xFFFE, 1, 1, 1, 2, 16, 22, 16, 0, bytes(16))
    longer = riff(part(b"fmt ", head), sound)
    assert clean_sound(".wav", longer) == longer


@pytest.mark.parametrize(
    "audio",
    [
        b"",
        b"RIFF\0\0\0\0AVI " + part(b"fmt ", HEAD),
        riff(part(b"data", b"one!")),
        riff(part(b"fmt ", HEAD)),
        riff(part(b"fmt ", HEAD), part(b"data", b"")),
        riff(part(b"fmt ", HEAD[:15]), part(b"data", b"one!")),
        # Samples that are packed, such as an MP3 file in a WAV file.
        riff(part(b"fmt ", b"\x55\0" + HEAD[2:]), part(b"data", b"one!")),
        # One that says that it is longer than it is, as if nobody knew its end.
        riff(part(b"fmt ", HEAD)) + b"data\xff\xff\xff\xff" + b"one!",
    ],
)
def test_a_wav_file_that_is_none(audio):
    assert clean_sound(".wav", audio) is None


@pytest.mark.parametrize("suffix", [".ogg", ".flac", ".MP3"])
def test_what_can_not_be_cleaned_stays(suffix):
    assert clean_sound(suffix, SOUND) is None
