import json
from datetime import datetime

import pytest
from lxml import etree

from app import app, routes
from app.voices import WAGNER_NOTICE

CHURCH = "https://media2.ldscdn.org/assets/scriptures/the-new-testament/"


class FrozenDatetime(datetime):
    current = None

    @classmethod
    def now(cls, tz=None):
        return cls.current

    @classmethod
    def today(cls):
        return cls.current


@pytest.fixture
def client():
    return app.test_client()


@pytest.fixture
def freeze(monkeypatch):
    def _freeze(*args):
        monkeypatch.setattr(FrozenDatetime, "current", datetime(*args))
        monkeypatch.setattr(routes, "datetime", FrozenDatetime)
    return _freeze


@pytest.fixture
def seven_chapter_lesson(monkeypatch):
    lesson = {
        "title": "Lesson",
        "start_date": datetime(2021, 1, 4),
        "end_date": datetime(2021, 1, 10),
        "url": "https://example.com/lesson",
        "chapters": [{"name": "Chapter %d" % n, "url": "https://example.com/%d.mp3?a=1&b=2" % n}
                     for n in range(1, 8)],
    }
    monkeypatch.setattr(routes.Client, "get_lesson_for_date", lambda self, date: lesson)


def items(response):
    assert response.status_code == 200
    assert response.mimetype == "text/xml"
    return etree.fromstring(response.data).findall("channel/item")


def test_landing_page_offers_the_feed_options(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.mimetype == "text/html"
    page = etree.HTML(response.data)
    assert page.xpath("//link[@type='application/rss+xml']/@href") == ["/feed"]
    assert page.xpath("//input[@name='weekly']/@value") == ["", "true"]
    assert page.xpath("//input[@name='voice']/@value") == ["", "female", "wagner"]
    assert page.xpath("//noscript//a/@href") == [
        "/feed", "/feed?weekly=true",
        "/feed?voice=female", "/feed?weekly=true&voice=female",
        "/feed?voice=wagner", "/feed?weekly=true&voice=wagner"]


def test_landing_page_has_a_sample_of_each_voice(client):
    page = etree.HTML(client.get("/").data)

    assert page.xpath("//button/@data-src") == [
        CHURCH + "2015-11-0690-john-01-male-voice-64k-eng.mp3?download=true",
        CHURCH + "2015-11-0690-john-01-female-voice-64k-eng.mp3?download=true",
        "https://archive.org/download/kjvaudio/43_John_001.mp3"]
    # The Church's recordings are introduced by the other voice, so their samples start later.
    assert page.xpath("//button/@data-start") == ["60", "60", "0"]


def test_landing_page_shows_the_wagner_notice(client):
    page = etree.HTML(client.get("/").data)

    notice = page.xpath("string(//*[@id='wagner-notice'])")
    assert WAGNER_NOTICE in notice


@pytest.mark.parametrize("query, start", [
    ("", CHURCH + "2015-11-0010-matthew-01-male-voice-"),
    ("&voice=male", CHURCH + "2015-11-0010-matthew-01-male-voice-"),
    ("&voice=female", CHURCH + "2015-11-0010-matthew-01-female-voice-"),
    ("&voice=wagner", "https://archive.org/download/kjvaudio/40_Matthew_001.mp3"),
])
def test_voice_changes_the_recording(client, freeze, query, start):
    freeze(2026, 12, 29, 12)

    item = next(i for i in items(client.get("/feed?weekly=true" + query))
                if i.findtext("title").endswith(" - Matthew 1"))

    assert item.find("enclosure").get("url").startswith(start)
    # Each voice needs its own guid so that apps don't mix up the recordings.
    assert item.findtext("guid").startswith(start)


def test_only_the_wagner_feed_has_his_notice(client, freeze):
    freeze(2027, 1, 5, 12)

    def description(url):
        return etree.fromstring(client.get(url).data).findtext("channel/description")

    assert description("/feed?voice=wagner") == WAGNER_NOTICE
    assert not description("/feed?voice=female")
    assert not description("/feed")


def test_unknown_voice_is_rejected(client):
    assert client.get("/feed?voice=nobody").status_code == 400


def test_weekly_feed_spreads_all_chapters_over_five_days(client, freeze, seven_chapter_lesson):
    freeze(2021, 1, 4, 12)

    feed = items(client.get("/feed?weekly=true"))

    assert [i.findtext("title") for i in feed] == [
        "Lesson - Chapter %d" % n for n in range(1, 8)]
    days = [i.findtext("pubDate").split(" ")[1] for i in feed]
    assert days == ["04", "04", "05", "05", "06", "07", "08"]


def test_daily_feed_only_has_chapters_due_so_far(client, freeze, seven_chapter_lesson):
    freeze(2021, 1, 5, 12)

    assert len(items(client.get("/feed"))) == 4


@pytest.mark.parametrize("value, count", [
    ("true", 7), ("True", 7), ("1", 7), ("false", 2), ("False", 2), ("0", 2), ("", 2)])
def test_weekly_flag(client, freeze, seven_chapter_lesson, value, count):
    freeze(2021, 1, 4, 12)

    assert len(items(client.get("/feed?weekly=" + value))) == count


def test_feed_escapes_enclosure_url(client, freeze, seven_chapter_lesson):
    freeze(2021, 1, 4, 12)

    item = items(client.get("/feed"))[0]

    assert item.find("enclosure").get("url") == "https://example.com/1.mp3?a=1&b=2"
    # The lesson date keeps a chapter that is read again later from looking like an old episode.
    assert item.findtext("guid") == "https://example.com/1.mp3?a=1&b=2#2021-01-04"


def test_feed_with_real_calendar(client, freeze):
    freeze(2021, 1, 24, 12)

    assert [i.findtext("title") for i in items(client.get("/feed"))] == [
        "My Work Shall Go Forth - Doctrine and Covenants 3",
        "My Work Shall Go Forth - Doctrine and Covenants 4",
        "My Work Shall Go Forth - Doctrine and Covenants 5",
    ]


def test_episodes_have_their_lessons_artwork(client, freeze):
    freeze(2027, 1, 5, 12)

    images = [i.find("{http://www.itunes.com/dtds/podcast-1.0.dtd}image") for i in items(client.get("/feed"))]

    assert [i.get("href") for i in images] == [
        "https://raw.githubusercontent.com/mrmeyers99/come-follow-me-podcast/main/artwork/2027-01-04.jpg"] * 2


def test_episodes_have_no_image_when_the_lesson_has_no_artwork(client, freeze):
    freeze(2021, 1, 24, 12)

    assert all(i.find("{http://www.itunes.com/dtds/podcast-1.0.dtd}image") is None
               for i in items(client.get("/feed")))


def test_urls_returns_book_urls(client):
    with open("book_urls.json") as f:
        assert json.loads(client.get("/urls").data) == json.load(f)


def test_current_lesson_redirects_to_lesson(client, freeze, seven_chapter_lesson):
    freeze(2021, 1, 4, 12)

    response = client.get("/currentLesson")

    assert response.status_code == 302
    assert response.headers["Location"] == "https://example.com/lesson"


def test_feed_is_empty_when_there_is_no_lesson(client, freeze):
    freeze(2019, 1, 1, 12)

    assert items(client.get("/feed")) == []


def test_current_lesson_is_not_found_when_there_is_no_lesson(client, freeze):
    freeze(2019, 1, 1, 12)

    assert client.get("/currentLesson").status_code == 404
