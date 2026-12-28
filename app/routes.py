import math
import os

from werkzeug.utils import redirect

from app import app
from datetime import datetime, timedelta
import json

from app.client import Client, LessonNotFound
from app.voices import VOICES, WAGNER_NOTICE, recording_url
from flask import Response, render_template
from flask_restful import reqparse
from xml.sax.saxutils import escape


# GitHub serves the artwork because the free Render service sleeps when idle.
ARTWORK_URL = 'https://raw.githubusercontent.com/mrmeyers99/come-follow-me-podcast/main/'

# The landing page plays part of this chapter in each voice.
SAMPLE_CHAPTER = 'John 1'
# The Church's male recording is introduced by a woman and the female one by a man, so the samples skip the introductions.
# These are the seconds where the chapter itself begins; they change with SAMPLE_CHAPTER.
SAMPLE_STARTS = {'male': 24, 'female': 27, 'wagner': 6}


def artwork_url(lesson):
    path = 'artwork/' + lesson['start_date'].strftime('%Y-%m-%d') + '.jpg'
    return ARTWORK_URL + path if os.path.exists(path) else None


def parse_flag(value):
    # bool() treats every non-empty string as true, including "false".
    return value.lower() not in ('', '0', 'false', 'no')


@app.route('/')
def index():
    church_url = json.load(open("book_urls.json"))[SAMPLE_CHAPTER][0]
    samples = {voice: recording_url(SAMPLE_CHAPTER, church_url, voice) for voice in VOICES}
    return render_template('index.html', wagner_notice=WAGNER_NOTICE, samples=samples,
                           sample_starts=SAMPLE_STARTS)


@app.route('/feed')
def feed():
    parser = reqparse.RequestParser()
    parser.add_argument('weekly', type=parse_flag, default=False, location='args')
    parser.add_argument('voice', choices=VOICES, default='male', location='args')
    args = parser.parse_args()

    client = Client()
    try:
        lesson = client.get_lesson_for_date(datetime.today())
    except LessonNotFound:
        # Podcast apps handle an empty feed better than an error.
        lesson = {'title': '', 'start_date': datetime.today(), 'chapters': []}

    description = escape(WAGNER_NOTICE) if args['voice'] == 'wagner' else ''

    info = """<?xml version="1.0" encoding="utf-8"?>
<rss xmlns:atom="http://www.w3.org/2005/Atom" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" xmlns:itunesu="http://www.itunesu.com/feed" version="2.0">
<channel>
<link>https://www.lds.org</link>
<language>en-us</language>
<copyright>&#xA9;2019</copyright>
<webMaster>mrmeyers99@gmail.com (Michael)</webMaster>
<managingEditor>mrmeyers99@gmail.com (Michael)</managingEditor>
<image>
<url>https://content.ldschurch.org/templesldsorg/bc/Temples/photo-galleries/salt-lake-city-utah/2018/400x640/slctemple2.jpg</url>
<title>Title or description of your logo</title>
<link>http://www.YourSite.com</link>
</image>
<itunes:owner>
<itunes:name>Michael Meyers</itunes:name>
<itunes:email>mrmeyers99@gmail.com</itunes:email>
</itunes:owner>
<itunes:category text="Religion">
<itunes:category text="Spirituality" />
</itunes:category>
<itunes:keywords>come, follow, me</itunes:keywords>
<itunes:explicit>no</itunes:explicit>
<itunes:image href="https://content.ldschurch.org/templesldsorg/bc/Temples/photo-galleries/salt-lake-city-utah/2018/400x640/slctemple2.jpg" />
<atom:link href="http://www.YourSite.com/feed.xml" rel="self" type="application/rss+xml" />
<title>Come Follow Me Scriptures</title>
<itunes:author></itunes:author>
<description>""" + description + """</description>
<itunes:summary></itunes:summary>
<itunes:subtitle></itunes:subtitle>"""

    chapter_date = lesson['start_date']
    chapters = lesson['chapters']
    artwork = artwork_url(lesson)
    # Podcast apps show the feed's own image for episodes without one.
    image = '\n  <itunes:image href="' + artwork + '" />' if artwork else ''
    chapters_per_day = len(chapters) / 5.0
    count = 0
    days_left = 5.0

    for index in range(0, len(chapters)):
        if not args['weekly'] and chapter_date > datetime.now():
            break

        url = escape(recording_url(chapters[index]['name'], chapters[index]['url'], args['voice']))
        info += """
<item>
  <title>""" + lesson['title'] + ' - ' + chapters[index]['name'] + """</title>
  <description>""" + lesson['title'] + ' - ' + chapters[index]['name'] + """</description>
  <itunes:summary></itunes:summary>
  <itunes:subtitle></itunes:subtitle>
  <itunesu:category itunesu:code="112" />
  <itunes:explicit>no</itunes:explicit>""" + image + """
  <enclosure url=\"""" + url + """\" type="audio/mpeg" />
  <guid>""" + url + lesson['start_date'].strftime('#%Y-%m-%d') + """</guid>
  <pubDate>""" + chapter_date.strftime('%a, %d %b %Y %H:%M:%S EST') + """</pubDate>
</item>"""
        count += 1
        if count == math.ceil(chapters_per_day):
            count = 0
            days_left -= 1
            chapter_date = chapter_date + timedelta(days=1)
            chapters_per_day = 0 if days_left <= 0 else (len(chapters) - index - 1) / days_left
        index += 1
        chapter_date = chapter_date + timedelta(seconds=1)

    info += """
</channel>
</rss>"""

    return Response(info, mimetype='text/xml')


@app.route('/urls')
def urls():
    d2 = json.load(open("book_urls.json"))
    return json.dumps(d2)


@app.route('/currentLesson')
def current_lesson():
    client = Client()
    try:
        lesson = client.get_lesson_for_date(datetime.today())
    except LessonNotFound:
        return Response("There is no lesson for today.", status=404, mimetype='text/plain')
    print(lesson)
    return redirect(lesson['url'])
