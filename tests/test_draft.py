"""The draft table: one root per word, the same everywhere the word occurs. Made-up words only.

A word here is its vowelled stem and its word class (the "key" MASAQ gives it in load_words).
The analyser offers candidate roots per place; the draft takes the one root every place of the
word allows, and leaves the word for a person when the places disagree or allow several.
"""
from rootcheck.checks import check_table
from rootcheck.draft import draft_table

K, T, B, Q, Z, M, W = ("ك", "ت", "ب", "ق", "ز", "م", "و")
ROOT_KTB = f"{K}.{T}.{B}"
ROOT_QZB = f"{Q}.{Z}.{B}"


def place(stem, key, tags=("PV",)):
    return {"stem": stem, "key": key, "tags": list(tags)}


def test_a_root_one_place_settles_is_given_to_every_place_of_the_word():
    words = {(1, 1, 1): place(f"{K}{T}{B}", "w1"), (2, 2, 2): place(f"{K}{T}{B}", "w1"), (3, 3, 3): place(f"{K}{T}{B}", "w1")}
    cands = {(1, 1, 1): {ROOT_KTB}, (2, 2, 2): {ROOT_KTB, ROOT_QZB}, (3, 3, 3): set()}
    assert draft_table(words, cands) == {(1, 1, 1): ROOT_KTB, (2, 2, 2): ROOT_KTB, (3, 3, 3): ROOT_KTB}


def test_places_that_disagree_leave_the_word_for_a_person():
    words = {(1, 1, 1): place(f"{K}{T}{B}", "w1"), (2, 2, 2): place(f"{K}{T}{B}", "w1")}
    cands = {(1, 1, 1): {ROOT_KTB}, (2, 2, 2): {ROOT_QZB}}
    assert draft_table(words, cands) == {}


def test_several_roots_everywhere_leave_the_word_for_a_person():
    words = {(1, 1, 1): place(f"{K}{T}{B}", "w1")}
    assert draft_table(words, {(1, 1, 1): {ROOT_KTB, ROOT_QZB}}) == {}


def test_a_root_whose_letters_are_not_in_the_word_is_never_drafted():
    words = {(1, 1, 1): place(f"{M}{W}{T}", "w1")}
    assert draft_table(words, {(1, 1, 1): {ROOT_KTB}}) == {}


def test_particles_get_no_root():
    words = {(1, 1, 1): place(f"{K}{T}{B}", "w1", tags=("NEG_PART",))}
    assert draft_table(words, {(1, 1, 1): {ROOT_KTB}}) == {}


def test_two_different_words_spelled_alike_may_have_different_roots():
    words = {(1, 1, 1): place(f"{K}{T}{B}", "w1"), (2, 2, 2): place(f"{K}{T}{B}", "w2")}
    table = {(1, 1, 1): ROOT_KTB, (2, 2, 2): ROOT_QZB}
    assert check_table(table, words)["flags"]["same_stem_same_root"] == []


def test_one_word_given_two_roots_is_still_flagged():
    words = {(1, 1, 1): place(f"{K}{T}{B}", "w1"), (2, 2, 2): place(f"{K}{T}{B}", "w1")}
    table = {(1, 1, 1): ROOT_KTB, (2, 2, 2): ROOT_QZB}
    assert sorted(check_table(table, words)["flags"]["same_stem_same_root"]) == [[1, 1, 1], [2, 2, 2]]


def test_the_draft_says_how_each_root_was_reached():
    words = {(1, 1, 1): place(f"{K}{T}{B}", "w1"), (2, 2, 2): place(f"{K}{T}{B}", "w1"), (3, 3, 3): place(f"{K}{T}{B}", "w1")}
    cands = {(1, 1, 1): {ROOT_KTB}, (2, 2, 2): {ROOT_KTB, ROOT_QZB}, (3, 3, 3): set()}
    how = {}
    draft_table(words, cands, how=how)
    assert how == {(1, 1, 1): "only_offer", (2, 2, 2): "narrowed_by_other_places", (3, 3, 3): "no_offer_here"}


def test_the_review_sheet_lists_each_undecided_word_once_with_its_places_and_candidates():
    from rootcheck.draft import review_rows
    words = {(1, 1, 1): place(f"{K}{T}{B}", "w1"), (2, 2, 2): place(f"{K}{T}{B}", "w1"),
             (3, 3, 3): place(f"{Q}{Z}{B}", "w2"), (4, 4, 4): place(f"{Q}{Z}{B}", "w3")}
    cands = {(1, 1, 1): {ROOT_KTB, ROOT_QZB}, (2, 2, 2): {ROOT_KTB, ROOT_QZB}, (3, 3, 3): {ROOT_QZB}, (4, 4, 4): set()}
    table = draft_table(words, cands)
    rows = review_rows(words, cands, table)
    assert rows == [
        {"word": 1, "places": "1:1:1 2:2:2", "count": 2, "candidates": " ".join(sorted([ROOT_KTB, ROOT_QZB])), "why": "several"},
        {"word": 2, "places": "4:4:4", "count": 1, "candidates": "", "why": "none"},
    ]
