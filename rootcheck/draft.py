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


def review_rows(words, candidates, table, answered=None):
    """The person's work list: one row per content word the draft left without a root, most
    places first. Places are positions only (chapter:verse:word), never the word itself, so the
    sheet carries no text; the person reads the word in their own copy. `why` is "several"
    (every place allows more than one root), "none" (no place is offered one), "disagree"
    (the places share no root) or "letters" (the one shared root is not in the word).
    `answered` holds the person's answers by place; an answered place is not asked again."""
    answered = answered or {}
    places = defaultdict(list)
    for loc, w in words.items():
        if kind_of(w["tags"]) == "content" and loc not in table and loc not in answered:
            places[w.get("key") or w["stem"]].append(loc)
    groups = sorted((sorted(locs) for locs in places.values()), key=lambda locs: (-len(locs), locs[0]))
    rows = []
    for n, locs in enumerate(groups, 1):
        offered = [set(candidates[loc]) for loc in locs if candidates.get(loc)]
        union = set().union(*offered) if offered else set()
        shared = set.intersection(*offered) if offered else set()
        why = "none" if not offered else "disagree" if not shared else "several" if len(shared) > 1 else "letters"
        rows.append({"word": n, "places": " ".join(":".join(map(str, l)) for l in locs), "count": len(locs),
                     "candidates": " ".join(sorted(union)), "why": why})
    return rows


def sample_rows(words, candidates, table, n=60, seed=1):
    """A short list for a person to check the draft blind, in the review sheet's shape plus the
    draft's own root ("drafted"). It holds every word whose spelling without vowels carries two
    roots in the draft ("spelling": two different words, or a slip), then up to `n` words picked
    at random, the same pick each run for a given seed, from those the draft reached by
    narrowing: several roots offered at some place, one shared by all ("narrowed"). A word
    reached by a single offer everywhere is not sampled. Positions only, never the word."""
    import random
    keys = defaultdict(list)
    for loc in table:
        if loc in words:
            keys[words[loc].get("key") or words[loc]["stem"]].append(loc)
    roots_of_spelling = defaultdict(set)
    for locs in keys.values():
        for loc in locs:
            roots_of_spelling[words[loc]["stem"]].add(table[loc])
    two = sorted(k for k, locs in keys.items() if len(roots_of_spelling[words[locs[0]]["stem"]]) > 1)
    narrowed = sorted(k for k, locs in keys.items() if k not in two
                      and any(len(candidates.get(loc) or ()) > 1 for loc in locs))
    picked = random.Random(seed).sample(narrowed, min(n, len(narrowed)))
    rows = []
    for why, group in (("spelling", two), ("narrowed", picked)):
        for k in sorted(group, key=lambda k: sorted(keys[k])[0]):
            locs = sorted(keys[k])
            offered = set().union(*(candidates.get(loc) or set() for loc in locs))
            rows.append({"word": len(rows) + 1, "places": " ".join(":".join(map(str, l)) for l in locs),
                         "count": len(locs), "candidates": " ".join(sorted(offered | {table[locs[0]]})),
                         "why": why, "drafted": table[locs[0]]})
    return rows
