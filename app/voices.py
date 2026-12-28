import re

VOICES = ('male', 'female', 'wagner')

# The order of the New Testament in the archive.org file names, which count from the start of the Bible.
WAGNER_BOOKS = [
    'Matthew', 'Mark', 'Luke', 'John', 'Acts', 'Romans', '1 Corinthians', '2 Corinthians', 'Galatians',
    'Ephesians', 'Philippians', 'Colossians', '1 Thessalonians', '2 Thessalonians', '1 Timothy', '2 Timothy',
    'Titus', 'Philemon', 'Hebrews', 'James', '1 Peter', '2 Peter', '1 John', '2 John', '3 John', 'Jude',
    'Revelation']
MATTHEW_NUMBER = 40

# Audio Scriptures International asks that this message go with every copy of the recording.
WAGNER_NOTICE = """Source: http://mp3bible.ca/ - This recording was done in 1999 by Audio Scriptures International. Here is their disclaimer:

"Thank you for listening to this recording of the King James Bible produced by Audio Scriptures International. Audio Scriptures International believes it is more important to spread the Word of God than to make a large profit. Please feel free to make copies of these recordings and distribute them freely so long as you adhere to the following guidelines:
1. You may not charge any more than the cost to duplicate and send them.
2. You must make a complete copy of the recording, including this message.

For commercial and fund raising distribution, please contact Audio Scriptures International for additional information.\""""


def wagner_url(chapter):
    match = re.fullmatch(r'(.+) (\d+)', chapter)
    if not match or match[1] not in WAGNER_BOOKS:
        return None
    book, number = match[1], int(match[2])
    # This address redirects to whichever archive.org server has the file, so don't store the redirect.
    return 'https://archive.org/download/kjvaudio/%d_%s_%03d.mp3' % (
        MATTHEW_NUMBER + WAGNER_BOOKS.index(book), book.replace(' ', ''), number)


def recording_url(chapter, church_url, voice):
    """The recording of a chapter in a voice, or the Church's usual one if that voice has none."""
    if voice == 'female':
        # The Church's two recordings differ only in this part of the file name.
        return church_url.replace('-male-voice-', '-female-voice-')
    if voice == 'wagner':
        return wagner_url(chapter) or church_url
    return church_url
