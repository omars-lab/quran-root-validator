"""The table checks, on made-up words. Never real verses.

Letters are written with escapes so no Arabic run can read as text:
K=kaf, T=ta, B=ba, Q=qaf, Z=zay, M=mim, D=dal, W=waw, A=alif, Y=ya, H=hamza on alif.
"""
from rootcheck.checks import check_table, CHECKS
from rootcheck.letters import in_order

K, T, B, Q, Z, M, D, W, A, Y, H = (
    "ك", "ت", "ب", "ق", "ز", "م", "د", "و", "ا", "ي", "أ")
ROOT_KTB = f"{K}.{T}.{B}"
ROOT_QZB = f"{Q}.{Z}.{B}"
ROOT_MDD = f"{M}.{D}.{D}"
ROOT_QWL = f"{Q}.{W}.{K}"


def test_letters_in_order():
    assert in_order(ROOT_KTB, f"{M}{K}{T}{W}{B}")          # a made-up pattern around k-t-b
    assert not in_order(ROOT_KTB, f"{B}{T}{K}")             # same letters, wrong order
    assert in_order(ROOT_MDD, f"{M}{A}{D}")                 # a doubled letter written once
    assert in_order(ROOT_QWL, f"{Q}{A}{K}")                 # the weak letter changed to alif
    assert in_order(ROOT_QWL, f"{Q}{K}")                    # the weak letter dropped


def words(*rows):
    """(location, stem, tags) -> the shape check_table reads."""
    return {loc: {"stem": stem, "tags": tags} for loc, stem, tags in rows}


def test_letters_check_flags_a_root_not_in_the_word():
    w = words(((1, 1, 1), f"{M}{K}{T}{W}{B}", ["NOUN"]), ((1, 1, 2), f"{Q}{Z}{B}", ["PV"]))
    table = {(1, 1, 1): ROOT_KTB, (1, 1, 2): ROOT_KTB}
    r = check_table(table, w)
    assert r["flags"]["letters_in_order"] == [[1, 1, 2]]
    assert r["counts"]["words_with_root"] == 2


def test_same_stem_two_roots_is_flagged_at_every_place():
    w = words(((1, 1, 1), f"{K}{T}{B}", ["PV"]), ((2, 3, 4), f"{K}{T}{B}", ["PV"]))
    table = {(1, 1, 1): ROOT_KTB, (2, 3, 4): ROOT_QZB}
    r = check_table(table, w)
    assert sorted(r["flags"]["same_stem_same_root"]) == [[1, 1, 1], [2, 3, 4]]


def test_particles_must_have_no_root_and_content_words_must_have_one():
    w = words(((1, 1, 1), f"{M}{A}", ["NEG_PART"]), ((1, 1, 2), f"{K}{T}{B}", ["PV"]))
    table = {(1, 1, 1): ROOT_KTB}
    r = check_table(table, w)
    assert r["flags"]["particle_has_no_root"] == [[1, 1, 1]]
    assert r["flags"]["content_word_has_a_root"] == [[1, 1, 2]]


def test_analyser_and_known_root_checks_use_what_they_are_given():
    w = words(((1, 1, 1), f"{K}{T}{B}", ["PV"]), ((1, 1, 2), f"{Q}{Z}{B}", ["PV"]))
    table = {(1, 1, 1): ROOT_KTB, (1, 1, 2): ROOT_QZB}
    candidates = {(1, 1, 1): {ROOT_KTB}, (1, 1, 2): {ROOT_KTB}}
    r = check_table(table, w, candidates=candidates, known_roots={ROOT_KTB})
    assert r["flags"]["analyser_agrees"] == [[1, 1, 2]]
    assert r["flags"]["known_root"] == [[1, 1, 2]]


def test_checks_without_inputs_are_reported_as_not_run():
    w = words(((1, 1, 1), f"{K}{T}{B}", ["PV"]))
    r = check_table({(1, 1, 1): ROOT_KTB}, w)
    assert r["not_run"] == ["analyser_agrees", "known_root"]
    assert set(r["flags"]) == set(CHECKS) - {"analyser_agrees", "known_root"}


def test_a_root_on_a_place_the_grammar_does_not_have_is_flagged():
    r = check_table({(9, 9, 9): ROOT_KTB}, words())
    assert r["flags"]["place_exists"] == [[9, 9, 9]]


def test_a_root_written_wrongly_is_flagged():
    w = words(((1, 1, 1), f"{K}{T}{B}", ["PV"]))
    r = check_table({(1, 1, 1): "ktb"}, w)
    assert r["flags"]["root_is_well_formed"] == [[1, 1, 1]]


def test_hamza_seats_count_as_one_root():
    w = words(((1, 1, 1), f"{H}{K}{T}", ["PV"]), ((1, 1, 2), f"{H}{K}{T}", ["PV"]))
    table = {(1, 1, 1): f"{H}.{K}.{T}", (1, 1, 2): f"ء.{K}.{T}"}
    r = check_table(table, w)
    assert r["flags"]["same_stem_same_root"] == []
