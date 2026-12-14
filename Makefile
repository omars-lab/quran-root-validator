.DEFAULT_GOAL := help

help: ## List the make targets
	@grep -E '^[a-zA-Z_.-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-16s %s\n", $$1, $$2}'

install-hooks: ## Switch on the committed git hooks in .githooks
	@.claude/hooks/ensure-git-hooks.sh

pre-commit: ## What the pre-commit hook runs: scan staged changes for secrets
	@command -v gitleaks >/dev/null 2>&1 || { echo "gitleaks is not installed: brew install gitleaks"; exit 1; }
	@gitleaks git --staged --redact --no-banner

pre-push: ## What the pre-push hook runs: the tests
	@uv run --quiet --group dev pytest -q

secret-scan: ## Scan the whole git history for secrets
	@command -v gitleaks >/dev/null 2>&1 || { echo "gitleaks is not installed: brew install gitleaks"; exit 1; }
	@gitleaks git --redact --no-banner

.PHONY: help install-hooks pre-commit pre-push secret-scan

test: ## Run the tests (made-up words only)
	@uv run --quiet --group dev pytest -q

.PHONY: test

ANALYSER_DEPS := cachetools six pyrsistent requests tqdm muddler emoji
RUN := uv run --quiet python -m rootcheck
DATA := --masaq data/MASAQ.csv --analyser-db data/camel_morph_msa_v1.0.db

setup: ## The repo's environment, plus the analyser library (camel-tools without its heavy extras)
	@uv sync --quiet --group dev
	@uv pip install --quiet --python .venv/bin/python --no-deps camel-tools==1.6.0
	@uv pip install --quiet --python .venv/bin/python $(ANALYSER_DEPS)

draft: ## A first table in out/draft.csv: one root per word, the one every place of the word allows
	@mkdir -p out
	@$(RUN) draft out/draft.csv $(DATA)

table: ## out/table.csv: the draft with your answers (out/answers.csv) written in
	@$(RUN) table out/table.csv --draft out/draft.csv --answers out/answers.csv

report: table ## Every check on out/table.csv; counts on screen, flagged places in out/report.json
	@$(RUN) check out/table.csv $(DATA) --out out/report.json

review: ## The work list in out/review.csv: each word still without a root and not yet answered, its places by position and its candidates
	@$(RUN) review out/review.csv --table out/draft.csv --answers out/answers.csv $(DATA)

sample: ## A short list in out/sample.csv to check the draft blind: every spelling with two roots, and 60 words it narrowed (SEED=1)
	@$(RUN) sample out/sample.csv --table out/draft.csv --seed $(or $(SEED),1) $(DATA)

hub: ## Go through out/review.csv (or SHEET=out/sample.csv) on a page at http://127.0.0.1:4180/, each answer saved to out/answers.csv (LINKS=<json> adds reader links, PORT= another port)
	@$(RUN) hub --review $(or $(SHEET),out/review.csv) --answers out/answers.csv $(if $(LINKS),--links $(LINKS)) --port $(or $(PORT),4180)

.PHONY: setup draft table report review sample hub
