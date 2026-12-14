"""A person's answers to the review sheet, folded back into the table. Made-up words only.

An answer is kept per place (chapter:verse:word), so it survives the sheet being rebuilt and a
word whose places are two different words can take two roots. "-" means "this word has no root".
"""
import pytest

from rootcheck.answers import NO_ROOT, apply_answers, read_answers, save_answer
from rootcheck.draft import review_rows

K, T, B, Q, Z = ("ك", "ت", "ب", "ق", "ز")
ROOT_KTB = f"{K}.{T}.{B}"
ROOT_QZB = f"{Q}.{Z}.{B}"


def place(stem, key, tags=("PV",)):
    return {"stem": stem, "key": key, "tags": list(tags)}


def test_saved_answers_are_read_back_by_place(tmp_path):
    path = tmp_path / "answers.csv"
    save_answer(path, [(1, 1, 1), (2, 2, 2)], ROOT_KTB)
    save_answer(path, [(3, 3, 3)], NO_ROOT)
    assert read_answers(path) == {(1, 1, 1): ROOT_KTB, (2, 2, 2): ROOT_KTB, (3, 3, 3): NO_ROOT}


def test_a_new_answer_replaces_the_old_one_for_the_same_place(tmp_path):
    path = tmp_path / "answers.csv"
    save_answer(path, [(1, 1, 1), (2, 2, 2)], ROOT_KTB)
    save_answer(path, [(2, 2, 2)], ROOT_QZB)
    assert read_answers(path) == {(1, 1, 1): ROOT_KTB, (2, 2, 2): ROOT_QZB}


def test_an_answer_that_is_not_a_root_is_refused(tmp_path):
    with pytest.raises(ValueError):
        save_answer(tmp_path / "answers.csv", [(1, 1, 1)], "abc")


def test_a_missing_answers_file_reads_as_no_answers(tmp_path):
    assert read_answers(tmp_path / "none.csv") == {}


def test_answers_are_added_to_the_table_and_no_root_leaves_the_place_out():
    table = {(9, 9, 9): ROOT_QZB}
    answers = {(1, 1, 1): ROOT_KTB, (3, 3, 3): NO_ROOT}
    assert apply_answers(table, answers) == {(9, 9, 9): ROOT_QZB, (1, 1, 1): ROOT_KTB}


def test_an_answer_overrides_the_draft_at_its_place():
    assert apply_answers({(1, 1, 1): ROOT_QZB}, {(1, 1, 1): ROOT_KTB}) == {(1, 1, 1): ROOT_KTB}


def test_an_answered_word_leaves_the_sheet_and_the_rest_stay():
    words = {(1, 1, 1): place(f"{K}{T}{B}", "w1"), (2, 2, 2): place(f"{K}{T}{B}", "w1"),
             (3, 3, 3): place(f"{Q}{Z}{B}", "w2")}
    cands = {loc: {ROOT_KTB, ROOT_QZB} for loc in words}
    answers = {(1, 1, 1): ROOT_KTB, (2, 2, 2): ROOT_KTB, (3, 3, 3): NO_ROOT}
    assert review_rows(words, cands, {}, answered=answers) == []
    left = review_rows(words, cands, {}, answered={(1, 1, 1): ROOT_KTB, (2, 2, 2): ROOT_KTB})
    assert [r["places"] for r in left] == ["3:3:3"]
