import json

import pytest

from app.voices import recording_url, wagner_url


@pytest.fixture
def chapters_2027():
    with open("calendar.json") as f:
        lessons = [lesson for lesson in json.load(f) if lesson["end"].endswith("2027")]
    return {chapter for lesson in lessons for chapter in lesson["chapters"]}


@pytest.fixture
def book_urls():
    with open("book_urls.json") as f:
        return json.load(f)


@pytest.mark.parametrize("chapter, name", [
    ("Matthew 1", "40_Matthew_001"),
    ("1 Corinthians 13", "46_1Corinthians_013"),
    ("Philemon 1", "57_Philemon_001"),
    ("3 John 1", "64_3John_001"),
    ("Revelation 22", "66_Revelation_022"),
])
def test_wagner_url(chapter, name):
    assert wagner_url(chapter) == "https://archive.org/download/kjvaudio/" + name + ".mp3"


def test_wagner_reads_every_2027_chapter_except_two(chapters_2027):
    assert {c for c in chapters_2027 if wagner_url(c) is None} == {"Living Christ", "Joseph Smith—Matthew 1"}


def test_chapters_wagner_did_not_record_use_the_church_recording():
    assert recording_url("Living Christ", "https://example.com/a.mp3", "wagner") == "https://example.com/a.mp3"


def test_only_the_living_christ_has_no_female_recording(chapters_2027, book_urls):
    same = {c for c in chapters_2027 for url in book_urls[c] if recording_url(c, url, "female") == url}

    assert same == {"Living Christ"}
