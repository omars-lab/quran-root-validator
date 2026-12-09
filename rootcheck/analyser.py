"""Candidate roots from Camel Morph MSA v1.0 (CC BY 4.0 database, MIT code), read with camel_tools.

Never use camel_tools' own downloadable databases: the standard ones (morphology-db-msa-r13) are
GPL v2. Only the Camel Morph MSA database, whose file hash is pinned below.
"""
import re

from .letters import dediac, is_root, norm_root

CAMEL_MORPH_MSA_SHA256 = "110e03baa282874062d076e23d9671e985b6f76520b891d58cba4e55de0b8f60"
CAMEL_MORPH_MSA_URL = ("https://raw.githubusercontent.com/CAMeL-Lab/camel_morph/"
                       "e818de087015a4419fe58aeaa563147b23bf976b/official_releases/"
                       "lrec-coling2024_release/databases/camel-morph-msa/camel_morph_msa_v1.0.db")
HAMZA, HAMZA_ON_WAW, HAMZA_ON_YA, WAW = "ء", "ؤ", "ئ", "و"


def seat_midword_hamza(s):
    """Older spelling puts a mid-word hamza on the line; modern spelling seats it."""
    s = re.sub(f"(?<=\\S){HAMZA}(?=[^\\s{WAW}])", HAMZA_ON_YA, s)
    return re.sub(f"{HAMZA}(?={WAW})", HAMZA_ON_WAW, s)


def load(db_path, check_hash=True):
    if check_hash:
        from .masaq import sha256_of
        got = sha256_of(db_path)
        if got != CAMEL_MORPH_MSA_SHA256:
            raise SystemExit(f"ev=camel_hash_mismatch got={got} want={CAMEL_MORPH_MSA_SHA256}")
    from camel_tools.morphology.analyzer import Analyzer
    from camel_tools.morphology.database import MorphologyDB
    return Analyzer(MorphologyDB(db_path, "a"), backoff="NONE")


def candidates(words, analyser):
    """{location: set of roots}. Tries the whole word, then with a re-seated hamza, then the
    stem with its person prefix, then the stem alone, and keeps the first that gives a root."""
    cache = {}

    def roots_of(s):
        if s not in cache:
            cache[s] = {norm_root(a.get("root", "")) for part in s.split()
                        for a in analyser.analyze(part) if is_root(a.get("root", ""))}
        return cache[s]

    out = {}
    for loc, w in words.items():
        found = set()
        for s in (dediac(w["form"]), seat_midword_hamza(dediac(w["form"])), w.get("core", ""), w["stem"]):
            if s and (found := roots_of(s)):
                break
        out[loc] = found
    return out
