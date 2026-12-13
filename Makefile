SHELL := bash
.SHELLFLAGS := -o pipefail -ec
.DEFAULT_GOAL := help

ZIZMOR_VERSION ?= 1.33.1
ZIZMOR := uvx zizmor@$(ZIZMOR_VERSION)

.PHONY: help lint zizmor actionlint test precommit

help: ## List targets
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk -F':.*?## ' '{printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

lint: zizmor actionlint ## Run every workflow check

zizmor: ## Static security audit of workflows and templates (offline)
	$(ZIZMOR) --offline --min-severity medium --config templates/zizmor.yml .github/workflows templates

actionlint: ## Syntax / type check of workflows
	actionlint .github/workflows/*.yml

test: ## Assert vulnerable fixtures fail and hardened ones pass, per scenario
	@for t in scenarios/*/tests/check.sh; do echo "== $$t"; bash "$$t"; done

precommit: ## Run pre-commit hooks on all files
	pre-commit run --all-files
