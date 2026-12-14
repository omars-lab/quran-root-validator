"""The review hub: a page on this computer that saves each answer as it is made. Made-up words."""
import csv
import json
import threading
import urllib.error
import urllib.request

import pytest

from rootcheck.answers import read_answers
from rootcheck.hub import make_server

K, T, B = ("ك", "ت", "ب")
ROOT_KTB = f"{K}.{T}.{B}"


@pytest.fixture
def hub(tmp_path):
    review = tmp_path / "review.csv"
    with open(review, "w", encoding="utf-8", newline="") as f:
        out = csv.DictWriter(f, fieldnames=["word", "places", "count", "candidates", "why", "root"])
        out.writeheader()
        out.writerow({"word": 1, "places": "1:1:1 2:2:2", "count": 2, "candidates": ROOT_KTB, "why": "several", "root": ""})
    links = tmp_path / "links.json"
    links.write_text(json.dumps({"1:1:1": "https://example.test/read/#/ed/1:1?w=1"}))
    answers = tmp_path / "answers.csv"
    server = make_server(review, answers, links, port=0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}", answers
    server.shutdown()


def post(url, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    return urllib.request.urlopen(req)


def test_the_page_and_its_data_are_served_with_the_links(hub):
    base, _ = hub
    assert b"<html" in urllib.request.urlopen(base + "/").read()
    data = json.loads(urllib.request.urlopen(base + "/data").read())
    assert data["rows"][0]["places"] == ["1:1:1", "2:2:2"]
    assert data["links"]["1:1:1"].startswith("https://example.test/")
    assert data["answers"] == {}


def test_an_answer_is_saved_to_the_file_at_once(hub):
    base, answers = hub
    assert post(base + "/answer", {"places": ["1:1:1", "2:2:2"], "root": ROOT_KTB}).status == 200
    assert read_answers(answers) == {(1, 1, 1): ROOT_KTB, (2, 2, 2): ROOT_KTB}
    data = json.loads(urllib.request.urlopen(base + "/data").read())
    assert data["answers"] == {"1:1:1": ROOT_KTB, "2:2:2": ROOT_KTB}


def test_an_answer_that_is_not_a_root_is_refused_and_nothing_is_saved(hub):
    base, answers = hub
    with pytest.raises(urllib.error.HTTPError) as e:
        post(base + "/answer", {"places": ["1:1:1"], "root": "abc"})
    assert e.value.code == 400
    assert read_answers(answers) == {}


def test_a_place_not_on_the_sheet_is_refused(hub):
    base, answers = hub
    with pytest.raises(urllib.error.HTTPError) as e:
        post(base + "/answer", {"places": ["9:9:9"], "root": ROOT_KTB})
    assert e.value.code == 400
    assert read_answers(answers) == {}


def test_a_sample_sheet_carries_the_drafts_root_for_after_the_answer(tmp_path):
    sample = tmp_path / "sample.csv"
    with open(sample, "w", encoding="utf-8", newline="") as f:
        out = csv.DictWriter(f, fieldnames=["word", "places", "count", "candidates", "why", "drafted"])
        out.writeheader()
        out.writerow({"word": 1, "places": "3:3:3", "count": 1, "candidates": ROOT_KTB, "why": "narrowed", "drafted": ROOT_KTB})
    server = make_server(sample, tmp_path / "answers.csv", None, port=0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        base = f"http://127.0.0.1:{server.server_address[1]}"
        row = json.loads(urllib.request.urlopen(base + "/data").read())["rows"][0]
        assert row["drafted"] == ROOT_KTB and row["why"] == "narrowed"
        page = urllib.request.urlopen(base + "/").read().decode()
        assert "narrowed:" in page and "spelling:" in page
    finally:
        server.shutdown()


def test_the_drafts_pick_is_told_in_the_saved_message_shown_above_the_next_word():
    from rootcheck.hub import PAGE
    assert PAGE.index('id="msg"') < PAGE.index('id="card"')
    assert "root === r.drafted" in PAGE.split("async function answer")[1]
