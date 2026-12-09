"""Check a root table: one root (or none) per word position, against the open grammar's words.

Every check needs only the table, the open grammar's stems and tags, and, when given, the open
analyser's candidate roots. None of them needs an answer key.

A location is (chapter, verse, word). Flags list locations only, never words, so a report
carries no scripture.
"""
from collections import defaultdict

from .letters import in_order, is_root, norm_root

# Word tags (from the open grammar) for words that never have a root: particles and pronouns.
FUNCTION_TAGS = {
    "PREP", "REL_PRON", "NEG_PART", "ANNUL_PART", "SUBJUNC_PART", "CONDITION_PART", "CONJ",
    "EXCEPT_PART", "JUSSIVE_PART", "INF_ANNUL_PART", "CERT_PART", "VOC_PART", "INTERROG_PART",
    "INTERROG_PRON", "KAAFA_MAKFOUFA", "PART", "YES_NO_RESP_PART", "FUTUR_PART", "FUT_PART",
    "INF_SUBJUNC_PART", "REL_ADV",
    "PRON", "PRON_1S", "PRON_2MS", "PRON_2MP", "PRON_3MP",
    "DEM_PRON", "DEM_PRON_MS", "DEM_PRON_MP", "DEM_PRON_F", "DEM_PRON_FS",
}
# Names: a root may or may not exist (foreign names usually have none), so neither way is flagged.
NAME_TAGS = {"NOUN_PROP", "NOUN_PROP_FOREIGN", "FOREIGN"}
VAGUE_TAGS = {"", "OTHER"}

CHECKS = [
    "place_exists",             # the table's location is a word the open grammar has
    "root_is_well_formed",      # two to five Arabic letters joined by dots
    "letters_in_order",         # the root's letters are in the stem, in order
    "same_stem_same_root",      # one word (vowelled stem, word class), one root, everywhere it occurs
    "particle_has_no_root",     # particles and pronouns carry no root
    "content_word_has_a_root",  # verbs, nouns and adjectives carry one
    "analyser_agrees",          # the root is one of the open analyser's candidates for the word
    "known_root",               # the root is in the list of known roots
]


def kind_of(tags):
    if any(t not in FUNCTION_TAGS | NAME_TAGS | VAGUE_TAGS for t in tags):
        return "content"
    if any(t in NAME_TAGS for t in tags):
        return "name"
    if any(t in FUNCTION_TAGS for t in tags):
        return "function"
    return "vague"


def check_table(table, words, candidates=None, known_roots=None):
    """table: {location: root}; words: {location: {"stem": str, "tags": [str]}};
    candidates: {location: set of roots} from the open analyser, or None;
    known_roots: a set of roots, or None.
    Returns {"counts", "flags": {check: [location, ...]}, "not_run": [check, ...]}."""
    not_run = []
    if candidates is None:
        not_run.append("analyser_agrees")
    if known_roots is None:
        not_run.append("known_root")
    flags = {c: [] for c in CHECKS if c not in not_run}
    known = {norm_root(r) for r in known_roots} if known_roots is not None else None

    roots_by_stem = defaultdict(set)
    places_by_stem = defaultdict(list)
    for loc, root in table.items():
        w = words.get(loc)
        if w is None:
            flags["place_exists"].append(loc)
            continue
        if not is_root(root):
            flags["root_is_well_formed"].append(loc)
            continue
        root = norm_root(root)
        if not in_order(root, w["stem"]):
            flags["letters_in_order"].append(loc)
        word = w.get("key") or w["stem"]  # one word: vowelled stem and word class
        roots_by_stem[word].add(root)
        places_by_stem[word].append(loc)
        if candidates is not None and root not in {norm_root(r) for r in candidates.get(loc, ())}:
            flags["analyser_agrees"].append(loc)
        if known is not None and root not in known:
            flags["known_root"].append(loc)

    for stem, roots in roots_by_stem.items():
        if len(roots) > 1:
            flags["same_stem_same_root"].extend(places_by_stem[stem])

    for loc, w in words.items():
        kind = kind_of(w["tags"])
        if kind == "function" and loc in table:
            flags["particle_has_no_root"].append(loc)
        if kind == "content" and loc not in table:
            flags["content_word_has_a_root"].append(loc)

    flags = {c: sorted([list(loc) for loc in locs]) for c, locs in flags.items()}
    kinds = defaultdict(int)
    for w in words.values():
        kinds[kind_of(w["tags"])] += 1
    return {
        "counts": {
            "words": len(words),
            "words_by_kind": dict(kinds),
            "words_with_root": len(table),
            "distinct_roots": len({norm_root(r) for r in table.values() if is_root(r)}),
            "flagged_by_check": {c: len(v) for c, v in flags.items()},
        },
        "flags": flags,
        "not_run": not_run,
    }
