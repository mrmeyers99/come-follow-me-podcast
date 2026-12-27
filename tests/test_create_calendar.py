import json
from types import SimpleNamespace

import pytest

import create_calendar


@pytest.fixture
def page(monkeypatch):
    """Serve a fake manual page from requests.get."""
    monkeypatch.setattr(create_calendar, "year", 2021)

    def _page(title="", image_id="figure1_img1", status_code=200):
        html = ('<html><head><meta name="title" content="%s"></head>'
                '<body><img id="%s" src="https://example.com/a.png"></body></html>' % (title, image_id))
        monkeypatch.setattr(create_calendar.requests, "get",
                            lambda url: SimpleNamespace(status_code=status_code, text=html))
    return _page


@pytest.mark.parametrize("text, expected", [
    ("Moroni 10", ["Moroni 10"]),
    ("1 Nephi 1–3", ["1 Nephi 1", "1 Nephi 2", "1 Nephi 3"]),
    ("Alma 5–6; Mosiah 1", ["Alma 5", "Alma 6", "Mosiah 1"]),
    ("Alma\xa05–6; Mosiah\xa01", ["Alma 5", "Alma 6", "Mosiah 1"]),
    ("Matthew 13; Luke 8; 13", ["Matthew 13", "Luke 8", "Luke 13"]),
    ("Joseph Smith—Matthew 1; Matthew 24–25", ["Joseph Smith—Matthew 1", "Matthew 24", "Matthew 25"]),
    ("Titus; Philemon", ["Titus 1", "Titus 2", "Titus 3", "Philemon 1"]),
    ("1 and 2 Thessalonians", ["1 Thessalonians %d" % n for n in range(1, 6)]
     + ["2 Thessalonians %d" % n for n in range(1, 4)]),
    ("1–3 John; Jude", ["1 John %d" % n for n in range(1, 6)] + ["2 John 1", "3 John 1", "Jude 1"]),
    ("Easter Week", ["Living Christ"]),
    ("Enos–Words of Mormon", ["Enos 1", "Jarom 1", "Omni 1", "Words of Mormon 1"]),
])
def test_split_chapters(text, expected):
    assert create_calendar.split_chapters(text) == expected


@pytest.mark.parametrize("image_id", ["figure1_img1", "img1"])
def test_fetch_lesson_info(page, image_id):
    page("January 18–24. Doctrine and Covenants 3–5: “My Work Shall Go Forth”", image_id)

    assert create_calendar.fetch_lesson_info(4, "manual") == {
        "chapters": ["Doctrine and Covenants 3", "Doctrine and Covenants 4", "Doctrine and Covenants 5"],
        "title": "My Work Shall Go Forth",
        "begin": "January 18 2021",
        "end": "January 24 2021",
        "image": "https://example.com/a.png",
        "url": "https://www.churchofjesuschrist.org/study/manual/manual/04?lang=eng",
    }


@pytest.mark.parametrize("dates, begin, end", [
    ("March 29–April 4", "March 29 2021", "April 4 2021"),
    ("December 28–January 3", "December 28 2020", "January 3 2021"),
])
def test_fetch_lesson_info_spanning_two_months(page, monkeypatch, dates, begin, end):
    monkeypatch.setattr(create_calendar, "year", 2021)
    page(dates + ". Moroni 10: “Title”")

    lesson = create_calendar.fetch_lesson_info(1, "manual")

    assert (lesson["begin"], lesson["end"]) == (begin, end)


def test_fetch_lesson_info_missing_page(page):
    page(status_code=404)
    assert create_calendar.fetch_lesson_info(4, "manual") is None


def test_fetch_lesson_info_unrecognised_title(page):
    page("Appendix")
    assert create_calendar.fetch_lesson_info(4, "manual") is None


def test_fetch_lesson_info_open_graph_tags(monkeypatch):
    html = ('<html><head><meta property="og:title" content="January 11–17. “We Have Found the Messiah”: John 1">'
            '<meta property="og:image" content="https://example.com/b.png"></head></html>')
    monkeypatch.setattr(create_calendar.requests, "get", lambda url: SimpleNamespace(status_code=200, text=html))

    monkeypatch.setattr(create_calendar, "year", 2027)

    lesson = create_calendar.fetch_lesson_info(3, "manual")

    assert (lesson["title"], lesson["image"]) == ("We Have Found the Messiah", "https://example.com/b.png")


def test_fetch_lesson_info_title_before_chapters(page, monkeypatch):
    monkeypatch.setattr(create_calendar, "year", 2027)
    page("July 26–31. “Be of Good Cheer … : Thou Hast Testified of Me”: Acts 27–28", image_id="other")

    lesson = create_calendar.fetch_lesson_info(31, "manual")

    assert lesson["title"] == "Be of Good Cheer … : Thou Hast Testified of Me"
    assert lesson["chapters"] == ["Acts 27", "Acts 28"]
    assert lesson["image"] is None


def test_fetch_lesson_info_unquoted_title_before_chapters(page, monkeypatch):
    monkeypatch.setattr(create_calendar, "year", 2027)
    page("January 4–10. We Have Come to Worship Him: Matthew 2; Luke 2")

    lesson = create_calendar.fetch_lesson_info(2, "manual")

    assert (lesson["title"], lesson["chapters"]) == ("We Have Come to Worship Him", ["Matthew 2", "Luke 2"])


@pytest.mark.parametrize("year, overrides", [
    (2020, {14: "He Shall Rise with Healing in His Wings",
            21: "They Were Steadfast and Immovable",
            35: "Glad Tidings of Great Joy",
            41: "There Could Not Be a Happier People"}),
    (2021, {2: "I Saw a Pillar of Light",
            3: "The Hearts of the Children Shall Turn to Their Fathers",
            7: "Upon You My Fellow Servants",
            14: "I Am He Who Liveth, I Am He Who Was Slain"}),
])
def test_main_uses_overrides_and_skips_missing_weeks(monkeypatch, capsys, year, overrides):
    fetched = []

    def fetch(week, manual):
        fetched.append(week)
        return None if week == 50 else {"title": "week %d" % week}

    monkeypatch.setattr(create_calendar, "year", year)
    monkeypatch.setattr(create_calendar, "lessons", [])
    monkeypatch.setattr(create_calendar, "fetch_lesson_info", fetch)

    create_calendar.main()

    assert not set(overrides) & set(fetched)
    assert len(create_calendar.lessons) == 51  # 52 weeks, one missing
    for week, title in overrides.items():
        assert create_calendar.lessons[week - 1]["title"] == title
    printed = capsys.readouterr().out
    assert json.loads(printed[printed.index("[\n"):])[0] == {"title": "week 1"}
