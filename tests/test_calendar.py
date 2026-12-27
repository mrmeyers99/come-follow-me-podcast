import json
import re

import pytest

import create_calendar


def test_every_lesson_has_a_url():
    with open("calendar.json") as f:
        missing = [lesson["title"] for lesson in json.load(f) if not lesson.get("url")]

    assert missing == []


@pytest.mark.parametrize("year, weeks", [(2020, [14, 21, 35, 41]), (2021, [2, 3, 7])])
def test_hard_coded_lessons_link_to_their_week(monkeypatch, year, weeks):
    monkeypatch.setattr(create_calendar, "year", year)
    monkeypatch.setattr(create_calendar, "lessons", [])
    monkeypatch.setattr(create_calendar, "fetch_lesson_info", lambda week, manual: {})

    create_calendar.main()

    for week in weeks:
        url = create_calendar.lessons[week - 1]["url"]
        assert re.search(r"-%d/%02d\?lang=eng$" % (year, week), url)
