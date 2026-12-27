import json
from datetime import datetime


def test_lessons_start_on_monday_end_on_sunday_and_do_not_overlap():
    with open("calendar.json") as f:
        lessons = [(datetime.strptime(lesson["begin"], "%B %d %Y"), datetime.strptime(lesson["end"], "%B %d %Y"))
                   for lesson in json.load(f)]

    for begin, end in lessons:
        assert (begin.weekday(), end.weekday()) == (0, 6), begin
        assert begin < end
    for (_, previous_end), (begin, _) in zip(lessons, lessons[1:]):
        assert previous_end < begin
