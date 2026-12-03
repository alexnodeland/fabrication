# Every check runs through here; CI calls the same targets. `make check` before every commit; `make models` too
# when a model changed (it needs FreeCAD), then `make models-publish` so the website serves the new files.
.DEFAULT_GOAL := help
SHELL := bash
.SHELLFLAGS := -euo pipefail -c
SH_FILES := $(shell git ls-files '*.sh' 2>/dev/null; find plugins -name '*.sh' -not -path '*/.git/*')
BLENDER ?= /Applications/Blender.app/Contents/MacOS/Blender
PORT ?= 8000

.PHONY: help
help: ## List the targets
	@grep -E '^[a-z][a-z0-9-]*:.*## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*## "}; {printf "  \033[1m%-15s\033[0m %s\n", $$1, $$2}'

# --- the plugin -------------------------------------------------------------------------------------------------------

.PHONY: validate
validate: ## Claude Code's own validation of the marketplace and every plugin
	claude plugin validate .
	@for p in plugins/*/; do claude plugin validate "$$p"; done

.PHONY: skills
skills: ## Every skill: frontmatter, length, references, cross-links; manifest versions
	python3 -I scripts/check_skills.py

.PHONY: test
test: ## Unit tests: hooks, launchers, helper scripts
	python3 -I -m unittest discover -s tests

# --- every file ---------------------------------------------------------------------------------------------------------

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

.PHONY: diagrams
diagrams: ## The README's diagrams are what docs/assets/readme/diagrams.py writes
	python3 -I docs/assets/readme/diagrams.py --check

.PHONY: scrub
scrub: ## No home folder (or private name, from a list outside the repo) in any tracked file: this repository is public
	scripts/scrub.sh

# --- the models ---------------------------------------------------------------------------------------------------------

.PHONY: models
models: ## Build every model with its checks (FreeCAD): the Gridfinity bins, trays, electronics and X2D holders
	$(MAKE) --no-print-directory -C models/gridfinity models

.PHONY: bins x2d trays electronics
bins x2d trays electronics: ## One Gridfinity family and its checks (bins takes NX, NY, NU, MAGNETS, LIP_FIT)
	$(MAKE) --no-print-directory -C models/gridfinity $@

.PHONY: models-files
models-files: ## The files the website needs from the builds, and whether each is here
	python3 -I scripts/models_release.py files

.PHONY: models-check
models-check: ## The model files here are the ones site/models.lock.json pins
	python3 -I scripts/models_release.py check

.PHONY: models-publish
models-publish: ## After make models and make renders: scrub, publish the files as a release, pin it in the lock
	python3 -I scripts/models_release.py publish

.PHONY: models-fetch
models-fetch: ## Download the pinned model files into place (no FreeCAD needed)
	python3 -I scripts/models_release.py fetch

# --- the website --------------------------------------------------------------------------------------------------------

.PHONY: site
site: ## The website, into _site/: site/catalog.toml, the pinned model files, site/reports.json, STANDARDS.md
	python3 site/build.py

.PHONY: site-test
site-test: site ## Build the website and test it: every page, link, picture and number, every model file on a page
	python3 site/test_site.py

.PHONY: serve
serve: site ## Build the website and serve it on http://localhost:$(PORT)
	python3 -m http.server --directory _site --bind 127.0.0.1 $(PORT)

.PHONY: renders
renders: ## The website's pictures and 3D models, in Blender (RENDER_ARGS="--preview --only bin"); commit site/img
	"$(BLENDER)" -b --python-exit-code 1 -P site/render.py -- $(RENDER_ARGS)

# --- all of it ----------------------------------------------------------------------------------------------------------

.PHONY: check
check: validate skills shell python workflows markdown test diagrams scrub models-check site-test ## Everything CI runs (the model files fetched or built)
	@echo "check: all green"
