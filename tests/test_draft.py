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


def test_the_sample_takes_every_spelling_with_two_roots_and_some_narrowed_words():
    from rootcheck.draft import sample_rows
    words = {(1, 1, 1): place(f"{K}{T}{B}", "w1"), (1, 1, 2): place(f"{K}{T}{B}", "w1"),
             (2, 2, 1): place(f"{K}{T}{B}", "w2"),
             (3, 3, 1): place(f"{Q}{Z}{B}", "w3"), (3, 3, 2): place(f"{Q}{Z}{B}", "w3"),
             (4, 4, 1): place(f"{M}{W}{T}", "w4")}
    cands = {(1, 1, 1): {ROOT_KTB}, (1, 1, 2): {ROOT_KTB}, (2, 2, 1): {ROOT_QZB},
             (3, 3, 1): {ROOT_QZB, ROOT_KTB}, (3, 3, 2): {ROOT_QZB}, (4, 4, 1): {f"{M}.{W}.{T}"}}
    table = {(1, 1, 1): ROOT_KTB, (1, 1, 2): ROOT_KTB, (2, 2, 1): ROOT_QZB,
             (3, 3, 1): ROOT_QZB, (3, 3, 2): ROOT_QZB, (4, 4, 1): f"{M}.{W}.{T}"}
    rows = sample_rows(words, cands, table, n=5, seed=1)
    by_places = {r["places"]: r for r in rows}
    # the spelling shared by w1 and w2 carries two roots: both words are asked
    assert by_places["1:1:1 1:1:2"]["why"] == "spelling" and by_places["2:2:1"]["why"] == "spelling"
    # w3 was narrowed (several offered at one place); w4 had one offer everywhere, so it is not sampled
    assert by_places["3:3:1 3:3:2"]["why"] == "narrowed"
    assert by_places["3:3:1 3:3:2"]["candidates"] == f"{ROOT_QZB} {ROOT_KTB}"
    assert by_places["3:3:1 3:3:2"]["drafted"] == ROOT_QZB
    assert "4:4:1" not in by_places
    assert [r["word"] for r in rows] == [1, 2, 3]


def test_the_sample_is_the_same_each_run_and_no_bigger_than_asked():
    from rootcheck.draft import sample_rows
    words, cands, table = {}, {}, {}
    for i in range(1, 21):
        words[(i, 1, 1)] = place(f"{Q}{Z}{B}", f"w{i}")
        cands[(i, 1, 1)] = {ROOT_QZB, ROOT_KTB}
        table[(i, 1, 1)] = ROOT_QZB
    one = sample_rows(words, cands, table, n=5, seed=7)
    assert len(one) == 5 and one == sample_rows(words, cands, table, n=5, seed=7)
