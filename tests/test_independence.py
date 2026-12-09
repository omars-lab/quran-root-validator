"""The validator must stay independent of the GPL corpus, and the repo must hold no scripture.

1. No file in the repo names the Quranic Arabic Corpus's data, an app's root shards built from
   it, or QUL's word roots (which are the corpus's own). Reading any of them would copy their
   answers into the table being checked.
2. No file holds two Arabic words in a row. Single letters and root letters in code are fine;
   a phrase is not, so no verse can slip in.
"""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FORBIDDEN = [
    "quranic-corpus-morphology",
    "corpus.quran.com",
    "assets/roots",
    "quran-word-roots",
    "qul.tarteel.ai/resources/morphology",
]
ARABIC_PHRASE = re.compile("[؀-ۿ]+[  ]+[؀-ۿ]+")
# This file names what it forbids, so it is the one file the name check skips.
SELF = Path(__file__).resolve()


def repo_files():
    out = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"],
                         cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return [ROOT / p for p in out.splitlines() if (ROOT / p).is_file()]


def text_of(p):
    try:
        return p.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return ""


def test_no_file_names_a_forbidden_source():
    hits = [f"{p.relative_to(ROOT)}: {name}" for p in repo_files() if p.resolve() != SELF
            for name in FORBIDDEN if name in text_of(p)]
    assert hits == []


def test_no_file_holds_an_arabic_phrase():
    hits = [str(p.relative_to(ROOT)) for p in repo_files() if ARABIC_PHRASE.search(text_of(p))]
    assert hits == []
