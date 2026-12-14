"""A person's answers to the review sheet, kept per place and folded back into the table.

The answers file has a header and one row per place: place,root. A place is chapter:verse:word.
The root is Arabic letters joined by dots, or "-" when the word has no root (a name, a particle
the grammar marked as a content word). Answers are kept apart from the sheet, which is rebuilt
from the draft each time, and per place, so they survive a rebuild and a word whose places turn
out to be two different words can take two roots. The file holds positions and roots only.
"""
import csv
import os

from .letters import is_root

NO_ROOT = "-"


def _loc(place):
    s, a, w = place.split(":")
    return int(s), int(a), int(w)


def read_answers(path):
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        return {_loc(r["place"]): r["root"].strip() for r in csv.DictReader(f) if r["root"].strip()}


def save_answer(path, places, root):
    """Record one answer for the given places, replacing any earlier answer there. The file is
    written whole to a temporary file and moved into place, so a crash never leaves half a file."""
    root = root.strip()
    if root != NO_ROOT and not is_root(root):
        raise ValueError("an answer is Arabic root letters joined by dots, or '-' for no root")
    answers = read_answers(path)
    for loc in places:
        answers[tuple(loc)] = root
    tmp = f"{path}.tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        out = csv.writer(f)
        out.writerow(["place", "root"])
        for loc in sorted(answers):
            out.writerow([":".join(map(str, loc)), answers[loc]])
    os.replace(tmp, path)
    return answers


def apply_answers(table, answers):
    """The table with each answer written at its place; "-" leaves the place without a root."""
    out = dict(table)
    for loc, root in answers.items():
        if root == NO_ROOT:
            out.pop(loc, None)
        else:
            out[loc] = root
    return out
