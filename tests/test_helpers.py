import os
import sys

import pytest

pytest.importorskip("tkinter")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import mp3_device_converter as m  # noqa: E402


def test_simple_name_strips_unicode_and_spaces():
    assert m.simple_name("Hello World (2020) ✓", 1) == "Hello_World_2020"


def test_simple_name_fallback_when_empty():
    assert m.simple_name("গান", 7) == "track_07"


def test_simple_name_is_short():
    assert len(m.simple_name("a" * 200, 1)) <= 40


def test_clean_name_removes_illegal_chars():
    assert m.clean_name('a<b>c:d"e/f\\g|h?i*j') == "abcdefghij"


def test_profiles_are_valid():
    assert len(m.PROFILES) >= 3
    for br, sr, ch, note in m.PROFILES.values():
        assert br.endswith("k")
        assert sr.isdigit()
        assert ch in ("1", "2")
        assert note
