"""quran-root-validator: check a root table against the open grammar of the Qur'an.

  python -m rootcheck draft OUT.csv --masaq MASAQ.csv --analyser-db camel_morph_msa_v1.0.db
  python -m rootcheck review OUT.csv --table TABLE.csv --masaq MASAQ.csv --analyser-db camel_morph_msa_v1.0.db
  python -m rootcheck sample OUT.csv --table DRAFT.csv --masaq MASAQ.csv --analyser-db camel_morph_msa_v1.0.db [--n 60] [--seed 1]
  python -m rootcheck table OUT.csv --draft DRAFT.csv --answers ANSWERS.csv
  python -m rootcheck hub --review REVIEW.csv --answers ANSWERS.csv [--links LINKS.json] [--port 4180]
  python -m rootcheck check TABLE.csv --masaq MASAQ.csv [--analyser-db camel_morph_msa_v1.0.db] [--out report.json]

TABLE.csv has a header and one row per word that has a root: chapter,verse,word,root
(root = Arabic letters joined by dots). Words with no root are left out.
The report lists counts and flagged locations only, never words.
"""
import argparse
import csv
import json
import sys
import time

from . import analyser as camel
from .checks import check_table
from .answers import apply_answers, read_answers
from .draft import draft_table, review_rows, sample_rows
from .masaq import load_words


def log(ev, **kv):
    print(time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), f"ev={ev}",
          *(f"{k}={v}" for k, v in kv.items()), file=sys.stderr)


def read_table(path):
    with open(path, encoding="utf-8") as f:
        return {(int(r["chapter"]), int(r["verse"]), int(r["word"])): r["root"].strip()
                for r in csv.DictReader(f) if r["root"].strip()}


def write_table(path, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        out = csv.writer(f)
        out.writerow(["chapter", "verse", "word", "root"])
        out.writerows([*loc, root] for loc, root in rows)


def main(argv=None):
    p = argparse.ArgumentParser(prog="rootcheck", description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="run every check on a root table")
    c.add_argument("table")
    c.add_argument("--masaq", required=True)
    c.add_argument("--analyser-db")
    c.add_argument("--out")
    d = sub.add_parser("draft", help="a first table: one root per word, the one every place of the word allows")
    d.add_argument("out")
    d.add_argument("--masaq", required=True)
    d.add_argument("--analyser-db", required=True)
    r = sub.add_parser("review", help="the person's work list: each word the draft left without a root, by position only")
    r.add_argument("out")
    r.add_argument("--table", required=True)
    r.add_argument("--masaq", required=True)
    r.add_argument("--analyser-db", required=True)
    r.add_argument("--answers", help="the person's answers so far; answered places leave the sheet")
    s = sub.add_parser("sample", help="a short list to check the draft blind: two-root spellings and some narrowed words")
    s.add_argument("out")
    s.add_argument("--table", required=True)
    s.add_argument("--masaq", required=True)
    s.add_argument("--analyser-db", required=True)
    s.add_argument("--n", type=int, default=60)
    s.add_argument("--seed", type=int, default=1)
    t = sub.add_parser("table", help="the draft with the person's answers written in")
    t.add_argument("out")
    t.add_argument("--draft", required=True)
    t.add_argument("--answers", required=True)
    h = sub.add_parser("hub", help="a page on this computer to go through the review sheet, saving each answer")
    h.add_argument("--review", required=True)
    h.add_argument("--answers", required=True)
    h.add_argument("--links", help="JSON: place -> address of a reader that marks the word there")
    h.add_argument("--port", type=int, default=4180)
    a = p.parse_args(argv)

    if a.cmd == "hub":
        from .hub import serve
        serve(a.review, a.answers, a.links, a.port)
        return 0

    if a.cmd == "table":
        answers = read_answers(a.answers)
        rows = sorted(apply_answers(read_table(a.draft), answers).items())
        write_table(a.out, rows)
        log("table_done", rows=len(rows), answered_places=len(answers), path=a.out)
        return 0

    if a.cmd == "sample":
        words = load_words(a.masaq)
        cands = camel.candidates(words, camel.load(a.analyser_db))
        rows = sample_rows(words, cands, read_table(a.table), n=a.n, seed=a.seed)
        with open(a.out, "w", encoding="utf-8", newline="") as f:
            out = csv.DictWriter(f, fieldnames=["word", "places", "count", "candidates", "why", "drafted"])
            out.writeheader()
            out.writerows(rows)
        log("sample_done", words=len(rows), spelling=sum(r["why"] == "spelling" for r in rows),
            narrowed=sum(r["why"] == "narrowed" for r in rows), seed=a.seed, path=a.out)
        return 0

    if a.cmd == "review":
        words = load_words(a.masaq)
        cands = camel.candidates(words, camel.load(a.analyser_db))
        rows = review_rows(words, cands, read_table(a.table),
                           answered=read_answers(a.answers) if a.answers else None)
        with open(a.out, "w", encoding="utf-8", newline="") as f:
            out = csv.DictWriter(f, fieldnames=["word", "places", "count", "candidates", "why", "root"])
            out.writeheader()
            out.writerows(rows)
        by_why = {}
        for row in rows:
            by_why[row["why"]] = by_why.get(row["why"], 0) + 1
        log("review_done", words=len(rows), places=sum(r["count"] for r in rows), **by_why, path=a.out)
        return 0

    if a.cmd == "draft":
        words = load_words(a.masaq)
        log("analyse_start")
        cands = camel.candidates(words, camel.load(a.analyser_db))
        how = {}
        rows = sorted(draft_table(words, cands, how=how).items())
        by_how = {}
        for reason in how.values():
            by_how[reason] = by_how.get(reason, 0) + 1
        spellings = {}
        for loc, root in rows:
            spellings.setdefault(words[loc]["stem"], set()).add(root)
        log("draft_how", **by_how,
            spellings_without_vowels_with_two_roots=sum(len(r) > 1 for r in spellings.values()))
        write_table(a.out, rows)
        log("draft_done", rows=len(rows), path=a.out)
        return 0


    log("read_start", what="masaq")
    words = load_words(a.masaq)
    table = read_table(a.table)
    log("read_done", words=len(words), table_rows=len(table))
    cands = known = None
    if a.analyser_db:
        log("analyse_start")
        cands = camel.candidates(words, camel.load(a.analyser_db))
        known = set().union(*cands.values())
        log("analyse_done", known_roots=len(known))
    report = check_table(table, words, candidates=cands, known_roots=known)
    text = json.dumps(report, ensure_ascii=False, indent=1)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text)
    print(json.dumps(report["counts"], ensure_ascii=False, indent=1))
    log("check_done", flagged=sum(report["counts"]["flagged_by_check"].values()), not_run=",".join(report["not_run"]) or "none")
    return 0


if __name__ == "__main__":
    sys.exit(main())
