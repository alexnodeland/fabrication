# Every check runs through here; CI calls the same targets. `make check` before every commit.
.DEFAULT_GOAL := help
SHELL := bash
.SHELLFLAGS := -euo pipefail -c
SH_FILES := $(shell git ls-files '*.sh' 2>/dev/null; find plugins -name '*.sh' -not -path '*/.git/*')

.PHONY: help
help: ## List the targets
	@grep -E '^[a-z][a-z-]*:.*## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*## "}; {printf "  \033[1m%-12s\033[0m %s\n", $$1, $$2}'

.PHONY: validate
validate: ## Claude Code's own validation of the marketplace and every plugin
	claude plugin validate .
	@for p in plugins/*/; do claude plugin validate "$$p"; done

.PHONY: skills
skills: ## Every skill: frontmatter, length, references, cross-links; manifest versions
	python3 -I scripts/check_skills.py

.PHONY: shell
shell: ## ShellCheck and shfmt on every shell script
	shellcheck $(sort $(SH_FILES))
	shfmt -i 2 -ci -d $(sort $(SH_FILES))

# The pinned ruff, through uv when it's installed (CI installs exactly this version with pipx).
RUFF ?= $(shell command -v uv >/dev/null 2>&1 && echo "uv tool run ruff@0.17.6" || echo ruff)

.PHONY: python
python: ## ruff on every Python file (config: ruff.toml)
	$(RUFF) check --config ruff.toml .

.PHONY: workflows
workflows: ## actionlint on the GitHub workflows
	actionlint

.PHONY: markdown
markdown: ## markdownlint on every Markdown file
	npx --yes markdownlint-cli2@0.18.1 "**/*.md" "#node_modules"

.PHONY: test
test: ## Unit tests: hooks, launchers, helper scripts
	python3 -I -m unittest discover -s tests

.PHONY: check
check: validate skills shell python workflows markdown test ## Everything
	@echo "check: all green"
