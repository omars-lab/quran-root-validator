"""Rules about Arabic letters that a root check needs. No outside data, no answer key.

A root is written as its letters joined by dots, e.g. "k.t.b" in Arabic letters.
"""
import re

# Vowel marks, recitation marks and the stretching line (tatweel).
DIACRITICS = re.compile("[ً-ٰٟۖ-ۭـ]")
# Hamza and its seats, and the weak letters (alif, waw, ya, alif maqsura).
HAMZA_LIKE = "ءأإآؤئ"
WEAK_LIKE = "اويى"
HAMZA = "ء"


def dediac(s: str) -> str:
    """Drop vowel and recitation marks."""
    return DIACRITICS.sub("", s)


def fold_hamza(s: str) -> str:
    """Hamza seats and madda alif written as a bare alif, or as the seat letter."""
    return s.translate(str.maketrans({
        "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا",
        "ؤ": "و", "ئ": "ي",
    }))


def is_root(r: str) -> bool:
    """A real root: two to five Arabic letters joined by dots."""
    if not r or "." not in r:
        return False
    rads = r.split(".")
    return 2 <= len(rads) <= 5 and all(len(x) == 1 and "ء" <= x <= "ي" for x in rads)


def norm_root(r: str) -> str:
    """Every hamza letter in a root written as plain hamza, so one root is never counted twice."""
    return ".".join(HAMZA if ch in HAMZA_LIKE else ch for ch in r.split("."))


def in_order(root: str, stem: str) -> bool:
    """Do the root's letters appear in the stem, in order?

    Allowed: a weak letter or hamza in the root may be missing from the stem or written as any
    weak letter or hamza; a letter repeated in the root may be written once.
    """
    rads = root.split(".")
    parts = []
    for i, r in enumerate(rads):
        if r in HAMZA_LIKE or r in WEAK_LIKE:
            parts.append("[" + HAMZA_LIKE + WEAK_LIKE + "]?")
        elif i > 0 and r == rads[i - 1]:
            parts.append(re.escape(r) + "?")
        else:
            parts.append(re.escape(r))
    return re.search(".*".join(parts), fold_hamza(dediac(stem))) is not None
