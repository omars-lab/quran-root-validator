# Working in quran-root-validator

A public tool that checks a Qur'an word-root table with openly licensed sources only. It was
started for Hifth (a Qur'an memorisation app) on 2026-12-09, to replace GPL root data. The
README says what it checks and reads.

## Rules

- **No Qur'an text in any commit, issue or PR.** Inputs and outputs live in `data/` and `out/`,
  which git ignores. Tests use made-up words written with `\u` escapes.
  `tests/test_independence.py` fails on two Arabic words in a row.
- **Never read the GPL grammar data, or anything built from it.** That covers the Quranic Arabic
  Corpus file, an app's root shards built from it, and QUL's word roots, which are the corpus's
  own. Don't compare against them either. The same test fails on their names.
- **Only the two pinned inputs.** MASAQ version 5 and Camel Morph MSA v1.0, each checked by hash.
  Never camel_tools' standard databases, which are GPL v2.
- A new check ships with a test on made-up words, written first and seen failing.

## Where things live

- `rootcheck/letters.py`: the letter rules (no data).
- `rootcheck/checks.py`: the checks over a table.
- `rootcheck/masaq.py`: reads the open grammar.
- `rootcheck/analyser.py`: candidate roots from the open analyser.
- `rootcheck/answers.py`: the person's answers, kept per place, folded into the table.
- `rootcheck/hub.py`: the page for going through the review sheet (`make hub`) or the blind sample of the draft (`make sample`, then `SHEET=out/sample.csv`), on 127.0.0.1 only.
- `rootcheck/__main__.py`: the `draft`, `review`, `table`, `hub` and `check` commands.
- `make test`; `make pre-commit` scans for secrets, and `make pre-push` runs the tests.
