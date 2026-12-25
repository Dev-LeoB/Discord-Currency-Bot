import re
import unicodedata

from .numbers import NUMBER, alternatives


CANDIDATE = re.compile(rf"(?<![\d.,:+-])(?:{NUMBER}|\bun(?:a)?\b)(?!\d|[.,:][0-9])")
CLAUSE = re.compile(r"[;!?\n]|(?<!\d)\.(?!\d)|\b(?:y|o|pero|and|or|but)\b")
WORDS = re.compile(r"\w+")


def normalize(text):
    # Fold accents on Latin letters while retaining vowel marks in other scripts.
    result = []
    latin = False
    for char in unicodedata.normalize("NFD", text.casefold()):
        if not unicodedata.combining(char):
            latin = "LATIN" in unicodedata.name(char, "")
        elif latin:
            continue
        result.append(char)
    return unicodedata.normalize("NFC", "".join(result))


def candidates(text):
    matches = list(CANDIDATE.finditer(text))
    for index, match in enumerate(matches):
        previous = matches[index - 1].end() if index else 0
        following = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        before = text[previous:match.start()]
        after = text[match.end():following]
        if previous:
            before = re.sub(r"^\w+", "", before)
        yield match, before, after, index > 0, index + 1 < len(matches)


def window(gap, before=False, bounded=False):
    parts = CLAUSE.split(gap)
    segment = parts[-1] if before else parts[0]
    if len(parts) == 1 and bounded and "," in segment:
        comma_parts = segment.split(",")
        if before:
            segment = comma_parts[-1]
        elif len(comma_parts) > 2 and not comma_parts[0].strip():
            segment = comma_parts[1]
        else:
            segment = comma_parts[0]
    words = WORDS.findall(segment)
    return " ".join(words[-4:] if before else words[:4])


def trigger_pattern(phrases):
    return re.compile(rf"\b(?:{alternatives({normalize(phrase) for phrase in phrases})})\b")
