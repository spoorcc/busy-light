# SPDX-License-Identifier: Apache-2.0
"""Plan 28 (SYS-054): the animated status pictures of the how-to pages."""

import sys
from pathlib import Path

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import docs_status_gifs as gifs  # noqa: E402


def test_the_ring_has_36_leds_as_in_sys_001() -> None:
    assert len(gifs.POSITIONS) == gifs.RING_LEDS + gifs.CENTRE_LEDS == 36


def test_a_steady_look_is_one_frame_at_full_brightness() -> None:
    assert gifs.frame_count("steady") == 1
    assert gifs.brightness("steady", 0) == 1.0


def test_a_pulse_loops_between_the_floor_and_full_brightness() -> None:
    levels = [gifs.brightness("pulse", i) for i in range(gifs.PULSE_FRAMES)]
    assert min(levels) == pytest.approx(gifs.FLOOR)
    assert max(levels) == pytest.approx(1.0, abs=0.01)
    assert len(set(round(v, 3) for v in levels)) > 2


def test_a_rotating_arc_moves_one_led_per_frame_and_takes_1700_ms() -> None:
    assert gifs.frame_count("rotate") == gifs.ROTATE_FRAMES == 32
    assert gifs.frame_ms("rotate") * gifs.ROTATE_FRAMES == pytest.approx(1700, abs=32)
    head_now = [gifs.led_level("rotate", 5, led) for led in range(gifs.RING_LEDS)]
    head_next = [gifs.led_level("rotate", 6, led) for led in range(gifs.RING_LEDS)]
    assert head_now.index(max(head_now)) == 5
    assert head_next.index(max(head_next)) == 6
    assert sum(1 for level in head_now if level > 0) == gifs.ARC


def test_an_unknown_pattern_is_refused() -> None:
    with pytest.raises(ValueError):
        gifs.brightness("rotate", 0)


def test_the_lit_colour_of_a_look_is_its_hex_value() -> None:
    assert gifs.hex_to_rgb("#1F78D1") == (0x1F, 0x78, 0xD1)


def test_a_steady_frame_shows_the_colour_on_the_ring() -> None:
    look = next(item for item in gifs.LOOKS if item.name == "jenkins-failure")
    image = gifs.frame(look, 0)
    x, y, _ = gifs.POSITIONS[0]
    assert image.getpixel((round(x), round(y))) == gifs.hex_to_rgb(look.colour)


def test_every_look_has_a_unique_name_and_a_known_pattern() -> None:
    names = [look.name for look in gifs.LOOKS]
    assert len(names) == len(set(names))
    assert all(look.pattern in ("steady", "blink", "pulse", "rotate") for look in gifs.LOOKS)


def test_generate_writes_one_animated_gif_per_look(tmp_path: Path) -> None:
    written = gifs.generate(tmp_path)
    assert sorted(p.name for p in written) == sorted(f"{look.name}.gif" for look in gifs.LOOKS)
    for look in gifs.LOOKS:
        with Image.open(tmp_path / f"{look.name}.gif") as image:
            expected = gifs.frame_count(look.pattern)
            assert getattr(image, "n_frames", 1) == expected
            assert image.size == (gifs.SIZE, gifs.SIZE)


def test_a_blink_is_lit_for_half_a_second_and_dark_for_half_a_second() -> None:
    assert gifs.frame_count("blink") == gifs.BLINK_FRAMES == 2
    assert gifs.frame_ms("blink") * gifs.BLINK_FRAMES == 1000  # 1 Hz (SYS-061)
    assert [gifs.brightness("blink", i) for i in range(gifs.BLINK_FRAMES)] == [1.0, 0.0]


def test_the_jenkins_looks_use_the_default_appearance_of_sys_061() -> None:
    looks = {look.name: (look.colour, look.pattern) for look in gifs.LOOKS}
    assert looks["jenkins-success"] == ("#2E9E44", "steady")
    assert looks["jenkins-failure"] == ("#D32F2F", "blink")
    assert looks["jenkins-unstable"] == ("#F2C12E", "steady")
    assert looks["jenkins-aborted"] == ("#7B3FB0", "steady")
    assert looks["jenkins-building"] == ("#1F78D1", "rotate")
