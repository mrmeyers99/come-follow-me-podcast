from datetime import datetime

import pytest

from app.client import Client

CALENDAR = [
    {"title": "First", "begin": "January 4 2021", "end": "January 10 2021"},
    {"title": "Second", "begin": "January 11 2021", "end": "January 17 2021"},
]


@pytest.mark.parametrize("date, title", [
    (datetime(2021, 1, 4), "First"),
    (datetime(2021, 1, 10, 23, 59, 59), "First"),
    (datetime(2021, 1, 11), "Second"),
    (datetime(2021, 1, 17, 12), "Second"),
])
def test_find_lesson_includes_first_and_last_day(date, title):
    assert Client.find_lesson(CALENDAR, date)["title"] == title


@pytest.mark.parametrize("date", [datetime(2021, 1, 3, 23, 59), datetime(2021, 1, 18)])
def test_find_lesson_outside_calendar_raises(date):
    with pytest.raises(Exception, match="Could not find lesson for " + date.strftime("%d/%m/%Y")):
        Client.find_lesson(CALENDAR, date)


def test_get_lesson_for_date_resolves_chapter_urls():
    lesson = Client().get_lesson_for_date(datetime(2021, 1, 20))

    assert lesson["title"] == "My Work Shall Go Forth"
    assert lesson["start_date"] == datetime(2021, 1, 18)
    assert lesson["end_date"] == datetime(2021, 1, 24)
    assert [c["name"] for c in lesson["chapters"]] == [
        "Doctrine and Covenants 3", "Doctrine and Covenants 4", "Doctrine and Covenants 5"]
    for number, chapter in zip((3, 4, 5), lesson["chapters"]):
        assert "-section-%02d-" % number in chapter["url"]
