# quran-root-validator

Checks a table that gives each word of the Qur'an its Arabic root (the three or four letters a
family of words is built on). It uses only openly licensed sources, and it needs no answer key.

It exists so a root table can be built and trusted without the long-standing GPL-licensed
grammar data most Qur'an apps use. Its code never reads that data, nor any copy of it, and a
test makes sure of that (`tests/test_independence.py`).

## What it checks

| Check | What it catches |
|---|---|
| place exists | a root on a word position the grammar does not have |
| root is well formed | a root that is not two to five Arabic letters joined by dots |
| letters in order | a root whose letters are not in the word, in order (weak letters and hamza may change or drop, and a doubled letter may be written once) |
| same stem, same root | one spelling given two different roots in different places |
| particle has no root | a root on a particle or pronoun |
| content word has a root | a verb, noun or adjective with no root yet |
| analyser agrees | a root the open analyser never proposes for that word |
| known root | a root no word in the analyser's dictionary uses |

The report lists counts and word positions (chapter, verse, word), never the words themselves.

## What it reads

Neither file is in this repository. You fetch both into `data/` (git ignores it), and the tool
checks each file's hash.

| Source | Licence | Where | SHA-256 |
|---|---|---|---|
| MASAQ version 5: an open grammar of the Qur'an, one row per word piece | CC BY 4.0 (version 6 relabels the same file as non-commercial; use version 5) | Mendeley Data, dataset `9yvrzxktmr`, version 5 | `777d0cc8f24f4c17d07ad83a522056fe7ebd5c83dbbae86161f1fdc95aaca900` |
| Camel Morph MSA v1.0: an open Arabic analyser's database | CC BY 4.0 (code MIT) | the URL in `rootcheck/analyser.py` | `110e03baa282874062d076e23d9671e985b6f76520b891d58cba4e55de0b8f60` |

Do not use camel_tools' own downloadable databases: the standard ones are GPL v2.

**MASAQ in a browser.** Mendeley answers a script with a bot check page instead of the file, so
open https://data.mendeley.com/datasets/9yvrzxktmr/5 in a browser, download `MASAQ.csv`, and move
it to `data/MASAQ.csv`. A wrong file stops the tool with `ev=masaq_hash_mismatch`.

Credit: MASAQ, by Sawalha and others; Camel Morph, by the CAMeL Lab at New York University Abu
Dhabi.

## Set up and run

```
make setup      # the repo's environment, plus the analyser library without its heavy extras
make test       # made-up words only
make draft      # a first table: one root per word, the one every place of the word allows
make review     # the person's work list, out/review.csv: one row per word left without a root
                # and not yet answered, its places by position only, its candidate roots and why
make hub        # go through that list on a page at http://127.0.0.1:4180/, one word at a time;
                # each answer is saved to out/answers.csv the moment it is given
make report     # out/table.csv (the draft plus your answers), then every check on it
```

**Going through the list.** `make hub` serves a page on this computer only. Each word shows its
places, the roots the analyser offers and why it was left; pick one, type another, or say the
word has no root. An answer covers every place of the word, or only the places left ticked, so a
word whose places are two different words can take two roots. Answers are kept per place in
`out/answers.csv`, apart from the sheet, so `make review` can be rerun at any time: it leaves out
what is answered. `LINKS=<file>` adds a link per place, from a JSON file mapping each place
(`chapter:verse:word`) to the address of a reader that marks the word there.

**Checking the draft.** The draft settles most words with no person. `make sample` writes
`out/sample.csv`: every word whose spelling without vowels got two roots, and 60 words (the same
60 each run; `SEED=` picks others) that the draft narrowed from several offered roots. `make hub
SHEET=out/sample.csv PORT=4181` goes through it the same way, blind: the draft's root shows only
after you answer, and the page counts how many of your answers differ from it. Answers go in the
same `out/answers.csv` and win over the draft in `make table`. If none of the 60 differ, the
narrowed words are likely right (with 60 checked, an error rate above about 5% would most likely
have shown up); if several differ, the rule that narrows them needs another look.

The analyser library is installed by hand into `.venv` (its full install pulls in machine
learning packages it does not need here). `make setup` names `.venv` on purpose: without it,
`uv pip` installs into whatever Python is active on the machine, and the tool then stops with
"No module named 'camel_tools'".

A word, for "one word, one root", is its vowelled stem and its word class. Two different words
can share a spelling without vowels; they never share both.

```
# the same by hand, on any table (chapter,verse,word,root; words with no root are left out)
uv run python -m rootcheck check TABLE.csv --masaq data/MASAQ.csv --analyser-db data/camel_morph_msa_v1.0.db --out out/report.json
```

`data/` and `out/` are ignored by git: both hold scripture.

## Rules for this repository

- **No Qur'an text in any committed file.** Tests use made-up words, with letters written as
  escapes. A test fails on any two Arabic words in a row.
- **Never read the GPL grammar data or its copies,** not even to compare. Whether comparing
  totals would be allowed is an open question for a licence reader; until it is answered, the
  answer is no.

## Licence

MIT. See `LICENSE`.
