"""The index generators print fragments of book_urls.json, so check them against it."""
import json
import runpy

import pytest


@pytest.fixture
def run(capsys):
    def _run(script):
        runpy.run_path(script, run_name="__main__")
        return capsys.readouterr().out
    return _run


@pytest.fixture
def book_urls():
    with open("book_urls.json") as f:
        return json.load(f)


def parse_fragment(text):
    return json.loads("{" + text.strip().rstrip(",") + "}")


@pytest.mark.parametrize("script, count", [
    ("create_book_of_mormon_index.py", 240),
    ("create_doctrine_and_covenants_index.py", 141),
])
def test_index_matches_book_urls(run, book_urls, script, count):
    index = parse_fragment(run(script))

    assert len(index) == count
    assert index == {name: book_urls[name] for name in index}


def test_pearl_of_great_price_index(run):
    index = parse_fragment(run("create_index.py"))

    assert len(index) == 15
    assert index["Moses 1"].endswith("/2015-11-0010-moses-01-male-voice-64k-eng.mp3?download=true")
    # Single-chapter books have no chapter number in the URL.
    assert index["Joseph Smith—History 1"].endswith(
        "/2015-11-0150-joseph-smith-history-male-voice-64k-eng.mp3?download=true")


def test_read_dictionary(run, book_urls):
    assert run("read_dictionary.py").strip() == str(book_urls["Revelation 22"])
