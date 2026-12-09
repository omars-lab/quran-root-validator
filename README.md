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

Neither file is in this repository. You fetch both, and the tool checks each file's hash.

| Source | Licence | Where | SHA-256 |
|---|---|---|---|
| MASAQ version 5: an open grammar of the Qur'an, one row per word piece | CC BY 4.0 (version 6 relabels the same file as non-commercial; use version 5) | Mendeley Data, dataset `9yvrzxktmr`, version 5 | `777d0cc8f24f4c17d07ad83a522056fe7ebd5c83dbbae86161f1fdc95aaca900` |
| Camel Morph MSA v1.0: an open Arabic analyser's database | CC BY 4.0 (code MIT) | the URL in `rootcheck/analyser.py` | `110e03baa282874062d076e23d9671e985b6f76520b891d58cba4e55de0b8f60` |

Do not use camel_tools' own downloadable databases: the standard ones are GPL v2.

Credit: MASAQ, by Sawalha and others; Camel Morph, by the CAMeL Lab at New York University Abu
Dhabi.

## Set up and run

```
uv sync --group dev
uv pip install --no-deps camel-tools==1.6.0          # only for the analyser checks
uv pip install cachetools six pyrsistent requests tqdm muddler emoji
make test                                            # made-up words only

# a first table: content words whose single candidate root passes the letters check
uv run python -m rootcheck draft out/draft.csv --masaq data/MASAQ.csv --analyser-db data/camel_morph_msa_v1.0.db
# every check on a table (chapter,verse,word,root; words with no root are left out)
uv run python -m rootcheck check out/draft.csv --masaq data/MASAQ.csv --analyser-db data/camel_morph_msa_v1.0.db --out out/report.json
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
