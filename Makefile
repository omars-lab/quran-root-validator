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
