import json
from datetime import datetime, timedelta

import pytest

from app.client import Client
from app.routes import artwork_url


@pytest.fixture(scope="module")
def book_urls():
    with open("book_urls.json", encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture(scope="module")
def lessons():
    with open("calendar.json", encoding="utf-8") as f:
        return [lesson for lesson in json.load(f) if lesson["end"].endswith("2027")]


def test_every_day_has_a_lesson():
    date = datetime(2026, 12, 28)
    while date <= datetime(2027, 12, 26):
        assert Client().get_lesson_for_date(date)["chapters"]
        date += timedelta(days=1)


def test_every_lesson_has_artwork(lessons):
    for lesson in lessons:
        assert artwork_url({"start_date": datetime.strptime(lesson["begin"], "%B %d %Y")}), lesson["begin"]


def test_every_new_testament_chapter_is_read(lessons, book_urls):
    new_testament = [name for name, urls in book_urls.items() if "/the-new-testament/" in urls[0]]
    read = {chapter for lesson in lessons for chapter in lesson["chapters"]}

    assert read == set(new_testament) | {"Joseph Smith—Matthew 1", "Living Christ"}


def test_easter_week(lessons):
    lesson = Client.find_lesson(lessons, datetime(2027, 3, 28))

    assert lesson["title"] == "O Grave, Where Is Thy Victory?"
    assert lesson["url"].endswith("/14?lang=eng")
