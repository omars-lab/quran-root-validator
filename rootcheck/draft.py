"""A first root table from the open analyser alone: one root per word, the same everywhere.

A word is its "key" (the vowelled stem and its word class, from load_words). For each content
word, the roots every one of its places allows (the places the analyser has candidates for) are
intersected; when exactly one is left and its letters are in the word, every place of the word
gets it. Otherwise the word is left for a person. Never reads any other root data.
"""
from collections import defaultdict

from .checks import kind_of
from .letters import in_order


def draft_table(words, candidates, how=None):
    """words: {location: {"stem", "key", "tags"}}; candidates: {location: set of roots}.
    Returns {location: root}. If `how` is a dict, it gets each drafted place's reason:
    "only_offer" (the analyser offered this root alone here), "narrowed_by_other_places"
    (several here, one shared by every place of the word) or "no_offer_here"."""
    places = defaultdict(list)
    for loc, w in words.items():
        if kind_of(w["tags"]) == "content":
            places[w.get("key") or w["stem"]].append(loc)
    table = {}
    for locs in places.values():
        offered = [set(candidates[loc]) for loc in locs if candidates.get(loc)]
        if not offered:
            continue
        allowed = set.intersection(*offered)
        if len(allowed) != 1:
            continue
        root = next(iter(allowed))
        if all(in_order(root, words[loc]["stem"]) for loc in locs):
            for loc in locs:
                table[loc] = root
                if how is not None:
                    n = len(candidates.get(loc) or ())
                    how[loc] = "only_offer" if n == 1 else "narrowed_by_other_places" if n else "no_offer_here"
    return table
