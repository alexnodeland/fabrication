# Gridfinity: build the models with FreeCAD and check them, and build the website from them.
FREECADCMD ?= /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd
BLENDER ?= /Applications/Blender.app/Contents/MacOS/Blender
PORT ?= 8000

.PHONY: help
help: ## List the targets
	@grep -E '^[a-z0-9-]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-11s %s\n", $$1, $$2}'

.PHONY: bins
bins: ## A bin (NX, NY, NU, MAGNETS, LIP_FIT in the environment) and its checks
	cd bins && "$(FREECADCMD)" build.py
	python3 scripts/pin_step.py bins/out
	python3 site/reports.py

.PHONY: x2d
x2d: ## The X2D parts (so far the hotend and sock holders) and their checks
	cd x2d && "$(FREECADCMD)" build.py
	python3 scripts/pin_step.py x2d/out
	python3 site/reports.py

.PHONY: trays
trays: ## The trays and their checks
	cd trays && "$(FREECADCMD)" build.py
	python3 scripts/pin_step.py trays/out
	python3 site/reports.py

.PHONY: electronics
electronics: ## The electronics parts (resistor bins, the breadboard holder, the jumper wire holders, the pin board) and their checks
	cd electronics && "$(FREECADCMD)" resistors.py
	cd electronics && "$(FREECADCMD)" breadboards.py
	cd electronics && "$(FREECADCMD)" wires.py
	cd electronics && "$(FREECADCMD)" pinboard.py
	python3 scripts/pin_step.py electronics/out
	python3 site/reports.py

.PHONY: lint
lint: ## ruff on the Python, shellcheck on the shell
	ruff check .
	shellcheck bins/slice.sh scripts/scrub.sh

.PHONY: scrub
scrub: ## No home folder in any tracked file, .3mf projects included (this repository is public)
	scripts/scrub.sh

.PHONY: check
check: lint scrub ## Lint and scrub, then every bin we use, the X2D parts, the trays and the electronics parts, each with its checks, then the website's test
	NU=1 $(MAKE) --no-print-directory bins
	NU=2 $(MAKE) --no-print-directory bins
	NU=3 $(MAKE) --no-print-directory bins
	NX=3 NY=1 NU=3 LIP_FIT=0.05 $(MAKE) --no-print-directory bins
	$(MAKE) --no-print-directory x2d
	$(MAKE) --no-print-directory trays
	$(MAKE) --no-print-directory electronics
	$(MAKE) --no-print-directory site-test
	@echo "check: all green"

.PHONY: site
site: ## The website, into _site/: site/catalog.toml, the STLs and 3MFs, site/reports.json, STANDARDS.md
	python3 site/build.py

.PHONY: site-test
site-test: site ## Build the website and test it: every page, link, picture and number, every file under out/ on a page
	python3 site/test_site.py

.PHONY: serve
serve: site ## Build the website and serve it on http://localhost:$(PORT)
	python3 -m http.server --directory _site --bind 127.0.0.1 $(PORT)

.PHONY: renders
renders: ## The website's pictures and 3D models, in Blender (RENDER_ARGS="--preview --only bin"); commit site/img and site/glb
	"$(BLENDER)" -b --python-exit-code 1 -P site/render.py -- $(RENDER_ARGS)
