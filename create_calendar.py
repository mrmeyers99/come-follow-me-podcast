import requests
from lxml import etree
from io import StringIO
from datetime import datetime
import json

import re

#from the old client

def whole_book(book):
    with open("book_urls.json", encoding="utf-8") as f:
        return [name for name in json.load(f) if re.match(re.escape(book) + r" \d+$", name)]


def split_chapters(chapter_info):
    flattened_chapters = []
    chapters = chapter_info.replace(u'\xa0', u' ').split('; ')
    book = ''
    for chapter in chapters:
        # "Luke 8; 13" leaves out the book the second time.
        if re.match(r"\d+(–\d+)?$", chapter):
            chapter = book + ' ' + chapter
        book = re.sub(r"\s+\d+(–\d+)?$", "", chapter)

        # "1 and 2 Timothy", "1–3 John"
        several_books = re.match(r"(\d)(?: and |–)(\d) (\D+)$", chapter)
        if chapter == 'Enos–Words of Mormon':
            flattened_chapters.append('Enos 1')
            flattened_chapters.append('Jarom 1')
            flattened_chapters.append('Omni 1')
            flattened_chapters.append('Words of Mormon 1')
        elif chapter in ('Easter Week', 'Christmas'):
            flattened_chapters.append('Living Christ')
        elif several_books:
            first, last, name = several_books.groups()
            for number in range(int(first), int(last) + 1):
                flattened_chapters.extend(whole_book(str(number) + ' ' + name))
        elif whole_book(chapter):
            flattened_chapters.extend(whole_book(chapter))
        else:
            m = re.search("([\\w\\s]+)\\s+(\\d+)–(\\d+)", chapter)

            if m:
                flattened_chapters.extend(list(map(lambda x: m.group(1).replace(u'\xa0', u' ') + ' ' + str(x), range(int(m.group(2)), int(m.group(3)) + 1))))
            else:
                flattened_chapters.append(chapter.replace(u'\xa0', u' '))
    print(flattened_chapters)
    return flattened_chapters

year = 2027
if year == 2019:
    manual = "come-follow-me-for-individuals-and-families-new-testament-2019"
elif year == 2020:
    manual = "come-follow-me-for-individuals-and-families-book-of-mormon-2020"
elif year == 2021:
    manual = "come-follow-me-for-individuals-and-families-doctrine-and-covenants-2021"
else:
    manual = "come-follow-me-for-home-and-church-new-testament-2027"

lessons = []

def fetch_lesson_info(week, manual):
    url = "https://www.churchofjesuschrist.org/study/manual/" + manual + "/" + f'{week:02}' + "?lang=eng"
    print(url)
    r = requests.get(url=url)
    if r.status_code == 404:
        return None
    else:
        print(r.status_code)

    parser = etree.HTMLParser(encoding="utf-8")
    r.encoding = "utf-8"
    #print(r.encoding)
    #print(r.text)
    tree = etree.parse(StringIO(r.text), parser)
    res = tree.xpath("//meta[@name='title' or @property='og:title']/@content")[0]
    # print(res)
    # regex = r"(\w+)\s*(\d+)–([A-Za-z]*)\s*(\d+)\.\s*(.*)"
    # matches = re.finditer(regex, res, re.MULTILINE)
    #
    # for matchNum, match in enumerate(matches, start=1):
    #
    #     print("Match {matchNum} was found at {start}-{end}: {match}".format(matchNum = matchNum, start = match.start(), end = match.end(), match = match.group()))
    #
    #     for groupNum in range(0, len(match.groups())):
    #         groupNum = groupNum + 1
    #
    #         print("Group {groupNum} found at {start}-{end}: {group}".format(groupNum = groupNum, start = match.start(groupNum), end = match.end(groupNum), group = match.group(groupNum)))

    dates = "(\\w+)\\s*(\\d+)–([A-Za-z]*)\\s*(\\d+)\\.\\s+"
    if year >= 2027:
        # This manual puts the title before the chapters, and doesn't always quote it.
        m = re.search(dates + "(?P<title>.*):\\s*(?P<chapters>[^:]*)$", res)
    else:
        m = re.search(dates + "(?P<chapters>.*):\\s*[‘\"“]*(?P<title>[^[’\"”]*)[’\"”]*", res)

    if m is None:
        return None
    title = m.group('title').strip('“”"')
    chapters = split_chapters(m.group('chapters'))
    start_month = m.group(1)
    start_date = m.group(2)
    end_month = m.group(3)
    end_date = m.group(4)
    print(chapters)

    image_xpath = tree.xpath("//img[@id = 'figure1_img1']/@src") or tree.xpath("//img[@id = 'img1']/@src") \
        or tree.xpath("//meta[@property='og:image']/@content")
    image = image_xpath[0] if image_xpath else None

    lesson = {
        'chapters': chapters,
        'title': title,
        # The first lesson of a year can start in the last days of the year before.
        'begin': start_month + " " + start_date + " " + str(year - 1 if (start_month, end_month) == ("December", "January") else year),
        'end':  (end_month or start_month) + " " + end_date + " " + str(year),
        'image': image,
        'url': url
    }

    print(json.dumps(lesson))
    return lesson


def main():
    for week in range(1, 53):
        print(week)

        if week == 35 and year == 2020:
            lesson = {
                'chapters': ["Helaman 13", "Helaman 14", "Helaman 15", "Helaman 16"],
                'title': "Glad Tidings of Great Joy",
                'begin': "August 31 " + str(year),
                'end':  "September 6 " + str(year),
                'image': "https://assets.ldscdn.org/eb/b2/ebb2f52ceda4db2d4578989c9beda439b0a097be/samuel_the_lamanite_prophesies_friberg.png",
                'url': "https://www.lds.org/study/manual/come-follow-me-for-individuals-and-families-book-of-mormon-2020/35?lang=eng"
            }
        elif week == 41 and year == 2020:
            lesson = {
                'chapters': ["3 Nephi 27", "3 Nephi 28", "3 Nephi 29", "3 Nephi 30", "4 Nephi 1"],
                'title': "There Could Not Be a Happier People",
                'begin': "October 19 " + str(year),
                'end':  "October 25 " + str(year),
                'image': "https://assets.ldscdn.org/aa/1c/aa1c2e599c3271e598aa2f3701ff32d7848a6255/christ_prayer_art_lds.png",
                'url': "https://www.lds.org/study/manual/come-follow-me-for-individuals-and-families-book-of-mormon-2020/41?lang=eng"
            }
        elif week == 21 and year == 2020:
            lesson = {
                'chapters': ["Mosiah 29", "Alma 1", "Alma 2", "Alma 3", "Alma 4"],
                'title': "They Were Steadfast and Immovable",
                'begin': "May 25 " + str(year),
                'end':  "May 31 " + str(year),
                'image': "https://assets.ldscdn.org/e5/6e/e56e47a9820de4fbdbdd9eaa12808c02f5f518dd/alma_younger_talking_men_mormon.png",
                'url': "https://www.lds.org/study/manual/come-follow-me-for-individuals-and-families-book-of-mormon-2020/21?lang=eng"
            }
        elif week == 14 and year == 2020:
            lesson = {
                'chapters': ["Living Christ"],
                'title': "He Shall Rise with Healing in His Wings",
                'begin': "March 30 " + str(year),
                'end':  "April 12 " + str(year),
                'image': "https://assets.ldscdn.org/56/79/56797719a7244fdf4e6ce1d788712c2e95b72907/christ_risen_apostles.png",
                'url': "https://www.lds.org/study/manual/come-follow-me-for-individuals-and-families-book-of-mormon-2020/14?lang=eng"
            }
        elif week == 2 and year == 2021:
            lesson = {
                'chapters': ["Joseph Smith - History"],
                'title': "I Saw a Pillar of Light",
                'begin': "January 4 " + str(year),
                'end':  "January 10 " + str(year),
                'image': "https://assets.ldscdn.org/db/82/db82cb1b5f5ca7536cb9602a7acb3c1e448c36a2/olsen_grove_sacred_lds_mormon.jpeg",
                'url': "https://www.lds.org/study/manual/come-follow-me-for-individuals-and-families-doctrine-and-covenants-2021/02?lang=eng"
            }
        elif week == 3 and year == 2021:
            lesson = {
                'chapters': ["Doctrine and Covenants 2"],
                'title': "The Hearts of the Children Shall Turn to Their Fathers",
                'begin': "January 11 " + str(year),
                'end':  "January 17 " + str(year),
                'image': "https://assets.ldscdn.org/67/b5/67b5b9024bb68329b07a9b7eec3af9d78e8d2bcd/oil_painting_michael_malm.jpeg",
                'url': "https://www.lds.org/study/manual/come-follow-me-for-individuals-and-families-doctrine-and-covenants-2021/03?lang=eng"
            }
        elif week == 7 and year == 2021:
            lesson =   {
               "chapters": [
                   "Doctrine and Covenants 12",
                   "Doctrine and Covenants 13"
               ],
               "title": "Upon You My Fellow Servants",
               "begin": "February 8 2021",
               "end": "February 14 2021",
               "image": "https://assets.ldscdn.org/13/fe/13fe00dc1d2cf16cd4510b7f909b0429d407bb5a/joseph_baptizes_oliver_cowdery_parson.jpeg",
               "url": "https://www.lds.org/study/manual/come-follow-me-for-individuals-and-families-doctrine-and-covenants-2021/07?lang=eng"
           }
        elif week == 14 and year == 2021:
            lesson =     {
                 "chapters": [
                     "Living Christ"
                 ],
                 "title": "I Am He Who Liveth, I Am He Who Was Slain",
                 "begin": "March 29 2021",
                 "end": "April 4 2021",
                 "image": "https://assets.ldscdn.org/9d/cd/9dcd98c44afd0381f97655de08986f50aa9dd477/jesus_christ_prayer_rock.jpeg",
                 "url": "https://www.lds.org/study/manual/come-follow-me-for-individuals-and-families-doctrine-and-covenants-2021/14?lang=eng"
             }
        else:
            lesson = fetch_lesson_info(week, manual)

        if lesson is not None:
            lessons.append(lesson)

    print(json.dumps(lessons, indent=2))


if __name__ == "__main__":
    main()
