SHELL := bash
.SHELLFLAGS := -o pipefail -ec
.DEFAULT_GOAL := help

ZIZMOR_VERSION ?= 1.33.1
ZIZMOR := uvx zizmor@$(ZIZMOR_VERSION)

.PHONY: help lint zizmor actionlint test precommit

help: ## List targets
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk -F':.*?## ' '{printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

lint: zizmor actionlint ## Run every workflow check

zizmor: ## Static security audit, same flags as the reusable gate
	$(ZIZMOR) --offline --min-severity medium --no-config --no-ignores --strict-collection .github/workflows/*.yml templates/caller-workflow-lint.yml

actionlint: ## Syntax / type check of workflows
	actionlint -config-file /dev/null .github/workflows/*.yml templates/caller-workflow-lint.yml

test: ## Scenario fixtures (vulnerable fail, hardened pass) + offline OIDC policy tests
	@for t in scenarios/*/tests/check.sh; do echo "== $$t"; bash "$$t"; done
	@echo "== oidc-policy-tests"
	cd oidc-policy-tests && uv run --no-project --with pytest==8.4.2 python -m pytest -q

precommit: ## Run pre-commit hooks on all files
	pre-commit run --all-files
