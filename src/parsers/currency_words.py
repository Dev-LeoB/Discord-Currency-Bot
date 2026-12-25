import re
import unicodedata
from collections import defaultdict

from .context import normalize


def numeric_text(text):
    """Convert Unicode decimal digits and currency typography before tokenization."""
    text = unicodedata.normalize("NFKC", text)
    return "".join(
        str(unicodedata.decimal(char)) if char.isdecimal() else char
        for char in text.translate(str.maketrans("٫٬−", ".,-"))
        if unicodedata.category(char) != "Cf"
    )


def spelling_variants(word):
    # Only adjacent transpositions, omissions and doubled letters.
    for index, char in enumerate(word):
        left, right = word[:index], word[index + 1:]
        yield left + right
        yield left + char + char + right
        if right:
            yield left + right[0] + char + right[1:]


class CurrencyWords:
    def __init__(self, config, markers, regional):
        self.names = {name: code for name, code in config.get("names", {}).items() if code in config["aliases"]}
        self.sensitive = set(config.get("case_sensitive_codes", ()))
        self.code_pattern = re.compile(r"(?<![a-zA-Z])[a-zA-Z]{3}(?![a-zA-Z])")
        self.corrections = defaultdict(set)
        reserved = set(markers) | set(regional) | set(self.names)
        reserved.update(normalize(verb) for verb in config["verbs"])
        reserved.update(normalize(unit) for unit in config.get("physical_units", ()))
        for word, code in markers.items():
            if not code or len(word) < 6 or not word.isalpha():
                continue
            for variant in spelling_variants(word):
                if variant not in reserved:
                    self.corrections[variant].add(code)

    def prepare(self, text):
        def protect(match):
            word = match[0]
            if word.upper() in self.sensitive and not word.isupper():
                # Ordinary words like “try” must not become a currency code.
                return " "
            return word

        return normalize(self.code_pattern.sub(protect, numeric_text(text)))

    def adjacent_name(self, gap, *, before=False):
        # Bound work independently of the size of the multilingual dictionary.
        segment = gap[-80:] if before else gap[:80]
        segment = segment.strip(" \t,=:;!?。")
        if not segment:
            return None
        tokens = segment.split()
        for count in range(min(len(tokens), 7), 0, -1):
            phrase = " ".join(tokens[-count:] if before else tokens[:count]).strip(".,;:!?()")
            if phrase in self.names:
                return phrase
        return None

    def correction(self, gap, *, before=False):
        words = gap.split()
        if not words:
            return None
        term = (words[-1] if before else words[0]).strip(".,;:!?()")
        codes = self.corrections.get(term)
        if codes and len(codes) == 1:
            return next(iter(codes))
        return None
