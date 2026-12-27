import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


@pytest.fixture(autouse=True)
def run_from_repo_root(monkeypatch):
    # The app and scripts open calendar.json / book_urls.json by relative path.
    monkeypatch.chdir(ROOT)
