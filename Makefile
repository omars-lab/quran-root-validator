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

report: ## Every check on out/draft.csv; counts on screen, flagged places in out/report.json
	@$(RUN) check out/draft.csv $(DATA) --out out/report.json

review: ## The person's work list in out/review.csv: each word left without a root, its places by position and its candidates; fill the root column
	@$(RUN) review out/review.csv --table out/draft.csv $(DATA)

.PHONY: setup draft report review
