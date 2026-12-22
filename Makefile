ifneq ($(strip $(PROJECT_NATIVE_PROFILE)$(PROJECT_NATIVE_ENVIRONMENT)),)
ifdef PROJECT_NIX_ENVIRONMENT
$(error Cannot mix native and Nix environments)
endif
ifneq ($(PROJECT_NATIVE_PROFILE),odin)
$(error Use ./tool/native run odin make)
endif
ifneq ($(PROJECT_ROOT),$(CURDIR))
$(error Native profile belongs to a different checkout)
endif
ifeq ($(filter /%,$(PROJECT_NATIVE_ENVIRONMENT)),)
$(error Expected an absolute native compiler directory)
endif
ifneq ($(ODIN_ROOT),$(PROJECT_NATIVE_ENVIRONMENT))
$(error ODIN_ROOT does not match the native profile)
endif
ifneq ($(ODIN),$(PROJECT_NATIVE_ENVIRONMENT)/odin)
$(error ODIN does not match the native profile)
endif
ifneq ($(filter -linker:% -lto:%,$(ODIN_FLAGS)),)
$(error Native builds require the default Apple linker)
endif
# Keep one stable executable per checkout, separate from immutable runner cache keys.
ifndef ODIN_LINT_NATIVE_BINARY
$(error Missing native executable path)
endif
override build_dir := $(patsubst %/odin-lint,%,$(ODIN_LINT_NATIVE_BINARY))
override linker := -linker:default
else
ifndef PROJECT_NIX_ENVIRONMENT
$(error Run ./tool/dev make from a configured checkout)
endif
ifneq ($(shell uname -s),Linux)
$(error Select ./tool/dev on Apple Silicon)
endif
override build_dir := .work/build
override linker :=
endif

ODIN ?= odin
PYTHON ?= python3
CHECK_FLAGS = -vet -vet-tabs -vet-using-param -vet-nil-deref -vet-uninitialized -vet-atomic-access -strict-style -warnings-as-errors
PROJECT_PACKAGES = src,effects,functions,state,test
PROJECT_CHECK_FLAGS = $(CHECK_FLAGS) -vet-packages:$(PROJECT_PACKAGES) -strict-style-packages:$(PROJECT_PACKAGES)
ODIN_FLAGS ?= -thread-count:2
REVISION ?= $(shell git rev-parse --verify HEAD 2>/dev/null)

.PHONY: build check check-src check-test lint lint-src lint-test test test-odin \
        test-cli test-distribution verify fuzz fuzz-run fuzz-prepare precommit release-check check-deps

build:
	mkdir -p "$(build_dir)"
	"$(ODIN)" build src -debug -o:speed $(ODIN_FLAGS) $(linker) -define:ODIN_LINT_REVISION=$(or $(REVISION),unknown) -out:"$(build_dir)/odin-lint"
ifdef PROJECT_NATIVE_PROFILE
	@printf '%s\n' "$(build_dir)/odin-lint"
endif

check: check-src check-test

check-src:
	"$(ODIN)" check src $(ODIN_FLAGS) $(PROJECT_CHECK_FLAGS)
	"$(ODIN)" check src $(ODIN_FLAGS) $(CHECK_FLAGS) -vet-unused-procedures -vet-packages:src,effects,state

check-test:
	"$(ODIN)" check test -no-entry-point $(ODIN_FLAGS) $(PROJECT_CHECK_FLAGS)

lint: build check
	"$(build_dir)/odin-lint" --root . src test

lint-src: build check-src
	"$(build_dir)/odin-lint" --root . src

lint-test: build check-test
	"$(build_dir)/odin-lint" --root . test

test-odin:
	mkdir -p "$(build_dir)" .work
	"$(ODIN)" test test -debug $(linker) $(ODIN_FLAGS) $(PROJECT_CHECK_FLAGS) -define:ODIN_TEST_THREADS=1 -define:ODIN_TEST_RANDOM_SEED=1 -define:ODIN_TEST_FAIL_ON_BAD_MEMORY=true -out:"$(build_dir)/odin-lint-tests"

# All fixture suites must exercise the same freshly built executable.
TEST_ENV = ODIN_LINT_NATIVE_BINARY="$(build_dir)/odin-lint" ODIN="$(ODIN)" ODIN_FLAGS="$(ODIN_FLAGS)" PYTHONDONTWRITEBYTECODE=1

test-cli: build
	mkdir -p .work
	$(TEST_ENV) $(PYTHON) test/test_cli.py

test-distribution: build
	mkdir -p .work
	$(TEST_ENV) $(PYTHON) test/test_distribution.py

test: build test-odin
	$(TEST_ENV) $(PYTHON) -m unittest discover -s test -p 'test_*.py'

verify: lint test

FUZZ_BUDGET ?= 60
FUZZ_SEED ?= 1
FUZZ_THREADS ?= 2

fuzz-prepare:
	ODIN="$(ODIN)" ODIN_FLAGS="$(ODIN_FLAGS)" $(PYTHON) tool/fuzz.py --prepare-only

fuzz: lint

fuzz fuzz-run:
	./tool/dev --profile fuzz env ODIN_FLAGS="$(ODIN_FLAGS)" $(PYTHON) tool/fuzz.py --budget $(FUZZ_BUDGET) --seed $(FUZZ_SEED) --thread-count $(FUZZ_THREADS)

check-deps:
	./tool/check-deps

# Preserve the original full gate for existing release callers.
precommit: release-check

release-check:
	./tool/check-deps --published
	$(MAKE) verify fuzz
