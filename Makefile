# Set up a private Python environment and run the examples.
#   make setup      create .venv and install the requirements (run once, or after requirements.txt changes)
#   make examples   build the example STLs into out/
#   make check      build the examples and fail unless every one is watertight
#   make clean      remove out/        make distclean   also remove .venv

PYTHON ?= python3
VENV   ?= .venv
PY     := $(VENV)/bin/python
RUN    := $(PY) svg_to_stl.py
OUT    ?= out

.PHONY: help setup examples check clean distclean

help:
	@sed -n 's/^#   //p' Makefile

setup: $(VENV)/.installed

$(VENV)/.installed: requirements.txt
	$(PYTHON) -m venv $(VENV)
	$(PY) -m pip install --upgrade pip
	$(PY) -m pip install -r requirements.txt
	@touch $@
	@echo
	@echo "Ready. Run the script with:  $(PY) svg_to_stl.py --help"
	@echo "or activate the environment: source $(VENV)/bin/activate"

examples: setup
	@mkdir -p $(OUT)
	$(RUN) examples/hills.svg -t 0.2 -w 150 -o $(OUT)/hills-terrain.stl
	$(RUN) examples/hills.svg --engrave --major-every 5 --fit-stl examples/plaque.stl --face=+Z -o $(OUT)/hills-engraved.stl
	$(RUN) examples/compass.svg --engrave --margin 8 --fit-stl examples/plaque.stl --face=+Z -o $(OUT)/compass-engraved.stl
	$(RUN) examples/hills.svg -t 0.15 --layers 8 --fit-stl examples/plaque.stl --face=+Z --attach -o $(OUT)/hills-on-plaque.stl
	@echo; echo "Example models are in $(OUT)/"

check: setup
	@mkdir -p $(OUT)
	$(PY) -m py_compile svg_to_stl.py
	@$(MAKE) --no-print-directory examples 2>&1 | tee $(OUT)/check.log
	@n=$$(grep -c 'watertight: True, consistently oriented: True' $(OUT)/check.log); \
	  if [ "$$n" -eq 4 ]; then echo "check: all 4 examples are watertight"; else echo "check: FAILED ($$n of 4 watertight)"; exit 1; fi

clean:
	rm -rf $(OUT)

distclean: clean
	rm -rf $(VENV)
