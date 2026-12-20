# Development tasks. Run `make help` to list them.
#
# .venv holds the development tools, pinned with hashes in
# requirements-dev.txt, and the runtime packages from requirements.txt, so the
# tests and pylint see the same imports the tool uses. .venv is gitignored.

ROOT := $(abspath $(dir $(lastword $(MAKEFILE_LIST))))
# make splits paths at spaces. In a checkout whose path has a space, the
# targets would not match and `make clean` could delete the wrong folder.
ifneq ($(words $(ROOT)),1)
$(error The path to this checkout has a space in it, which make cannot handle. Move the checkout to a path without spaces)
endif
VENV := $(ROOT)/.venv
PYTHON := $(VENV)/bin/python
# Written once the tools are installed, so a changed lock rebuilds .venv.
DEV_STAMP := $(VENV)/.dev-tools
# The Python that builds .venv.
PYTHON3 ?= python3
# The Python files of the tool, apart from the tests.
SOURCES := $(wildcard $(ROOT)/*.py)

.DEFAULT_GOAL := help

.PHONY: help dev lock lint typecheck test audit check clean

help: ## List targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-9s %s\n", $$1, $$2}'

dev: $(DEV_STAMP) ## Build .venv with the pinned tools and the runtime packages

# A fresh .venv each time, so a package dropped from a lock leaves too. The
# tools go in first with --require-hashes, which refuses any file that does
# not match the lock. requirements.txt has no hashes, and pip needs a hash for
# every package in a --require-hashes call, so it goes in a second call.
# --only-binary refuses to build from source, which would fetch build tools
# that no lock pins.
$(DEV_STAMP): $(ROOT)/requirements-dev.txt $(ROOT)/requirements.txt
	rm -rf "$(VENV)"
	$(PYTHON3) -m venv "$(VENV)"
	"$(PYTHON)" -m pip install --quiet --disable-pip-version-check --require-hashes --only-binary=:all: \
		-r "$(ROOT)/requirements-dev.txt"
	"$(PYTHON)" -m pip install --quiet --disable-pip-version-check --only-binary=:all: \
		-r "$(ROOT)/requirements.txt"
	@touch "$@"

# Each package moves to its newest release that is at least 3 days old, the
# same wait Dependabot uses, so a bad release has time to be pulled first.
lock: dev ## Re-pin requirements-dev.txt to the newest releases at least 3 days old
	cd "$(ROOT)" && "$(VENV)/bin/pip-compile" --quiet --upgrade --generate-hashes --allow-unsafe --strip-extras \
		--no-emit-index-url --pip-args '--uploaded-prior-to=P3D' \
		--output-file requirements-dev.txt requirements-dev.in
	@$(MAKE) --no-print-directory dev

lint: dev ## flake8 and pylint: syntax errors, undefined names, and other errors
	cd "$(ROOT)" && "$(VENV)/bin/flake8" . --count --select=E9,F63,F7,F82 --show-source --statistics \
		--extend-exclude=.venv
	cd "$(ROOT)" && "$(VENV)/bin/pylint" --disable=all --enable=E,F --score=n $(notdir $(SOURCES))

# The settings, and the files it checks, are in pyproject.toml.
typecheck: dev ## mypy --strict on the tool and the tests
	cd "$(ROOT)" && "$(VENV)/bin/mypy"

test: dev ## pytest with coverage
	cd "$(ROOT)" && "$(PYTHON)" -m pytest --cov=. --cov-report=xml --cov-report=term-missing

audit: dev ## pip-audit the pinned tools and the runtime packages
	"$(VENV)/bin/pip-audit" --progress-spinner off --strict --require-hashes --disable-pip -r "$(ROOT)/requirements-dev.txt"
	"$(VENV)/bin/pip-audit" --progress-spinner off --strict -r "$(ROOT)/requirements.txt"

check: lint typecheck test ## lint, typecheck and test

clean: ## Remove .venv and caches
	rm -rf "$(VENV)" "$(ROOT)/.pytest_cache" "$(ROOT)/.coverage" "$(ROOT)/coverage.xml" "$(ROOT)/htmlcov"
