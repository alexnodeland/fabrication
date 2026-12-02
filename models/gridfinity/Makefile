# Gridfinity: build the models with FreeCAD and check them.
FREECADCMD ?= /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd

.PHONY: help
help: ## List the targets
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-8s %s\n", $$1, $$2}'

.PHONY: bins
bins: ## A bin (NX, NY, NU, MAGNETS, LIP_FIT in the environment) and its checks
	cd bins && "$(FREECADCMD)" build.py
	python3 scripts/pin_step.py bins/out

.PHONY: x2d
x2d: ## The X2D parts (so far the hotend and sock holders) and their checks
	cd x2d && "$(FREECADCMD)" build.py
	python3 scripts/pin_step.py x2d/out

.PHONY: trays
trays: ## The trays and their checks
	cd trays && "$(FREECADCMD)" build.py
	python3 scripts/pin_step.py trays/out

.PHONY: electronics
electronics: ## The electronics parts (resistor bins, the breadboard holder, the jumper wire holders, the pin board) and their checks
	cd electronics && "$(FREECADCMD)" resistors.py
	cd electronics && "$(FREECADCMD)" breadboards.py
	cd electronics && "$(FREECADCMD)" wires.py
	cd electronics && "$(FREECADCMD)" pinboard.py
	python3 scripts/pin_step.py electronics/out

.PHONY: lint
lint: ## ruff on the Python, shellcheck on the shell
	ruff check .
	shellcheck bins/slice.sh scripts/scrub.sh

.PHONY: scrub
scrub: ## No home folder in any tracked file, .3mf projects included (this repository is public)
	scripts/scrub.sh

.PHONY: check
check: lint scrub ## Lint and scrub, then every bin we use, the X2D parts, the trays and the electronics parts, each with its checks
	NU=1 $(MAKE) --no-print-directory bins
	NU=2 $(MAKE) --no-print-directory bins
	NU=3 $(MAKE) --no-print-directory bins
	NX=3 NY=1 NU=3 LIP_FIT=0.05 $(MAKE) --no-print-directory bins
	$(MAKE) --no-print-directory x2d
	$(MAKE) --no-print-directory trays
	$(MAKE) --no-print-directory electronics
	@echo "check: all green"
