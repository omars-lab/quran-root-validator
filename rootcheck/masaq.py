"""Read MASAQ version 5 (CC BY 4.0), the open grammar of the Qur'an, into words.

MASAQ is one row per word piece. It is read from the path given and never copied into this
repo; see the README for where to get it and the file hash to expect.
"""
import csv
import hashlib
import re

from .letters import dediac

# The version 5 file. Version 6 has the same bytes but a non-commercial label; version 5 is CC BY 4.0.
MASAQ_V5_SHA256 = "777d0cc8f24f4c17d07ad83a522056fe7ebd5c83dbbae86161f1fdc95aaca900"
# MASAQ writes missing pieces as "(null)" or "None", and a few tags in Latin letters.
PLACEHOLDER = re.compile(r"\(null\)|None|NOUN|[A-Za-z()]")


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_words(path, check_hash=True):
    """{(chapter, verse, word): {"form", "vowelled", "pieces", "tags", "stem", "key", "core"}}.

    "stem" is the main stem piece without vowel marks; "core" adds a present-tense person
    prefix, which MASAQ splits off the verb.
    """
    if check_hash:
        got = sha256_of(path)
        if got != MASAQ_V5_SHA256:
            raise SystemExit(f"ev=masaq_hash_mismatch got={got} want={MASAQ_V5_SHA256}: "
                             "this is not the MASAQ version 5 file; see the README")
    words = {}
    with open(path, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            k = (int(r["Sura_No"]), int(r["Verse_No"]), int(r["Word_No"]))
            w = words.get(k)
            if w is None:
                w = words[k] = {"form": r["Without_Diacritics"], "vowelled": r["Word"], "pieces": []}
            w["pieces"].append((r["Morph_Type"], r["Morph_Tag"], r["Segmented_Word"]))
    from .checks import FUNCTION_TAGS
    for w in words.values():
        stems = [(t, s) for (ty, t, s) in w["pieces"] if ty == "Stem"]
        w["tags"] = [t for t, _ in stems]
        pick = [s for t, s in stems if t not in FUNCTION_TAGS] or [s for _, s in stems]
        stem = dediac(pick[0]) if pick else ""
        w["stem"] = stem if stem and not PLACEHOLDER.search(stem) else dediac(w["form"]).replace(" ", "")
        # The word, for "one word, one root": its vowelled stem and its word class. Two
        # different words can share a spelling without vowels; they never share this.
        w["key"] = f"{pick[0]}|{w['tags'][0]}" if pick and not PLACEHOLDER.search(pick[0]) else f"{w['vowelled']}|"
        core = "".join(dediac(s) for (ty, t, s) in w["pieces"]
                       if (ty == "Stem" and w["tags"] and t == w["tags"][0])
                       or (ty == "Prefix" and (t.startswith("IV") or t in ("IMPERF_PREF", "CV_PREF"))))
        w["core"] = "" if PLACEHOLDER.search(core) else core
    return words
