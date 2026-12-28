# Come, Follow Me podcast feed

A small Flask app that serves the current week's Come, Follow Me scripture chapters as a podcast RSS feed. The audio is hosted by the Church; this repo only stores links to it.

## Commands

The app runs on Python 3.14. `.python-version` sets the version for both CI and hosting.

```sh
pip install -r requirements-dev.txt
python -m pytest                          # fails below 90% coverage (setup.cfg)
python -m pytest tests/test_client.py --no-cov
flask run                                 # local server; production uses gunicorn (render.yaml)
```

Run everything from the repo root, because the code opens its JSON files by relative path. Use a UTF-8 locale (`LANG=C.UTF-8`); `book_urls.json` contains non-ASCII characters.

## How it fits together

- `calendar.json`: one entry per weekly lesson, in date order. `begin` and `end` are inclusive and look like `January 4 2027`; lessons run Monday to Sunday. `url` is the lesson's manual page. `image` is not used by the app.
- `book_urls.json`: chapter name to a list of MP3 links. Every name in a lesson's `chapters` must be a key here, spelled exactly the same (`Joseph Smith—Matthew 1` has an em dash).
- `app/client.py`: finds the lesson for a date and joins the two files.
- `app/voices.py`: turns a chapter's link from `book_urls.json` (the Church's male voice) into the chosen voice's link. Chapters a voice lacks keep the link from `book_urls.json`.
- `app/routes.py`: `/` is the landing page, `/feed` is the feed, `/currentLesson` redirects to the manual page, and `/urls` returns `book_urls.json`. The feed spreads a lesson's chapters over five days and shows only those due so far; `?weekly=true` shows the whole week. `?voice=female` and `?voice=wagner` change the recordings; Audio Scriptures International requires its notice (`WAGNER_NOTICE`) wherever Wagner's recording is offered.
- `app/templates/index.html`: the landing page, where people choose feed options and copy the matching feed URL. A new feed option needs a control here. Its week preview reads the feed itself, and its voice samples play 20 seconds of `SAMPLE_CHAPTER` from the same links the feed uses. `SAMPLE_STARTS` skips each recording's introduction, which the other voice reads in the Church's recordings.
- `artwork/`: one 3000×3000 JPEG per lesson, named after its `begin` date (`2027-01-04.jpg`). The feed uses it as the episode image and links to the copy on GitHub's `main` branch. Lessons without one show the feed's own image.
- `create_*_index.py`: print fragments of `book_urls.json`.
- `parse.py` and `test.py`: obsolete. The tests are in `tests/`.

## Hosting

`render.yaml` defines a free Render web service. Render deploys `main` after its CI checks pass.

## Adding a year

1. Set `year` and `manual` in `create_calendar.py`, then run it. It downloads each lesson page from churchofjesuschrist.org and prints the lessons as JSON after its progress output.
2. Append the lessons to `calendar.json` in date order; don't replace earlier years. Page numbers don't always follow the dates: in 2027, Easter week is page 14 but comes before page 13.
3. Check the page titles by hand. Their format changes between manuals, and the first lesson usually starts in the previous December.
4. Easter and Christmas weeks have no assigned chapters, so they use `Living Christ`.
5. Check that every voice has the new chapters. Only the New Testament and Pearl of Great Price names are known to exist in the Church's female voice, and `app/voices.py` maps only the New Testament for Wagner.
6. Add an `artwork/` image for each lesson. Apple recommends no text in episode art.
