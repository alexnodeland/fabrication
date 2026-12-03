# Gridfinity: build the models with FreeCAD and check them. Run from the repository's root (`make models`, `make
# trays`, ...) or from here. Each build exits non-zero when a check fails, so make stops there. After a build, the
# website's summary of the checks (site/reports.json) is refreshed.
FREECADCMD ?= /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd
ROOT := ../..

.PHONY: help
help: ## List the targets
	@grep -E '^[a-z0-9-]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-11s %s\n", $$1, $$2}'

.PHONY: bins
bins: ## A bin (NX, NY, NU, MAGNETS, LIP_FIT in the environment) and its checks
	cd bins && "$(FREECADCMD)" build.py
	python3 $(ROOT)/scripts/pin_step.py bins/out
	python3 $(ROOT)/site/reports.py

.PHONY: x2d
x2d: ## The X2D holders (hotends and nozzle socks) and their checks
	cd x2d && "$(FREECADCMD)" build.py
	python3 $(ROOT)/scripts/pin_step.py x2d/out
	python3 $(ROOT)/site/reports.py

.PHONY: trays
trays: ## The trays and their checks
	cd trays && "$(FREECADCMD)" build.py
	python3 $(ROOT)/scripts/pin_step.py trays/out
	python3 $(ROOT)/site/reports.py

.PHONY: electronics
electronics: ## The electronics parts (resistor bins, the breadboard holder, the jumper wire holders, the pin board) and their checks
	cd electronics && "$(FREECADCMD)" resistors.py
	cd electronics && "$(FREECADCMD)" breadboards.py
	cd electronics && "$(FREECADCMD)" wires.py
	cd electronics && "$(FREECADCMD)" pinboard.py
	python3 $(ROOT)/scripts/pin_step.py electronics/out
	python3 $(ROOT)/site/reports.py

.PHONY: models
models: ## Every bin we use, the X2D holders, the trays and the electronics parts, each with its checks
	NU=1 $(MAKE) --no-print-directory bins
	NU=2 $(MAKE) --no-print-directory bins
	NU=3 $(MAKE) --no-print-directory bins
	NX=3 NY=1 NU=3 LIP_FIT=0.05 $(MAKE) --no-print-directory bins
	$(MAKE) --no-print-directory x2d
	$(MAKE) --no-print-directory trays
	$(MAKE) --no-print-directory electronics
	@echo "gridfinity: every model built and checked"
