# Advent of Code - build and run any day in any language
#
#   make                    run today's day, language picked automatically
#   make DAY=5              run day 5   (1 and 01 both work)
#   make DAY=5 L=rust       force the language
#   make YEAR=2024 DAY=5
#   make build DAY=5        compile only (compiled languages)
#   make langs DAY=5        show which languages exist for that day
#   make doctor             show which toolchains are installed
#   make new DAY=5          fetch the puzzle and create the templates
#   make clean              remove build artifacts

SHELL := /bin/bash

YEAR ?= 2026
DAY  ?= $(shell date +%d)

# Accept DAY=5 as well as DAY=05
PADDED := $(shell printf '%02d' $$(( 10#$(DAY) )) )

DIR   := $(YEAR)/$(PADDED)
INPUT := $(DIR)/input.txt
BIN   := $(DIR)/solution

# ---------------------------------------------------------------
# Toolchains (override on the command line: make CXX=clang++)
# ---------------------------------------------------------------
CXX       ?= g++
CXXFLAGS  ?= -std=c++20 -Wall -Wextra -Wpedantic -O2
CC        ?= gcc
CFLAGS    ?= -std=c17 -Wall -Wextra -Wpedantic -O2
RUSTC     ?= rustc
RUSTFLAGS ?= -O
PYTHON    ?= python3
RUBY      ?= ruby
LUA       ?= lua
GO        ?= go
JAVA      ?= java
RUNGHC    ?= runghc

# node is usually installed through nvm, whose shell function does not
# exist in make's non-interactive shell, so fall back to the nvm path.
# Prefer the newest nvm install: a distro node is often too old to run
# .ts directly (needs >= 22.18), and nvm's shell function is not available
# in make's non-interactive shell.
NODE ?= $(firstword $(lastword $(sort $(wildcard $(HOME)/.nvm/versions/node/*/bin/node))) \
                    $(shell command -v node 2>/dev/null) \
                    node)

# ---------------------------------------------------------------
# Language table: source file, build command, run command
# ---------------------------------------------------------------
LANGS := python cpp c rust go java javascript typescript ruby lua haskell

src_python     := main.py
src_cpp        := main.cpp
src_c          := main.c
src_rust       := main.rs
src_go         := main.go
src_java       := Main.java
src_javascript := main.js
src_typescript := main.ts
src_ruby       := main.rb
src_lua        := main.lua
src_haskell    := Main.hs

build_cpp  = $(CXX) $(CXXFLAGS) $(DIR)/$(src_cpp) -o $(BIN)
build_c    = $(CC) $(CFLAGS) $(DIR)/$(src_c) -o $(BIN)
build_rust = $(RUSTC) $(RUSTFLAGS) $(DIR)/$(src_rust) -o $(BIN)

run_python     = $(PYTHON) $(DIR)/$(src_python)
run_cpp        = $(BIN)
run_c          = $(BIN)
run_rust       = $(BIN)
run_go         = $(GO) run $(DIR)/$(src_go)
run_java       = $(JAVA) $(DIR)/$(src_java)
run_javascript = $(NODE) $(DIR)/$(src_javascript)
run_typescript = $(NODE) $(DIR)/$(src_typescript)
run_ruby       = $(RUBY) $(DIR)/$(src_ruby)
run_lua        = $(LUA) $(DIR)/$(src_lua)
run_haskell    = $(RUNGHC) $(DIR)/$(src_haskell)

# ---------------------------------------------------------------
# Language selection
#
# AVAIL: languages whose source file is actually present
# PREF:  languages declared in .lang by download.sh
# L:     the one we run - first declared language that exists,
#        otherwise the first that exists. Override with L=<lang>.
# ---------------------------------------------------------------
AVAIL := $(foreach l,$(LANGS),$(if $(wildcard $(DIR)/$(src_$(l))),$(l)))
PREF  := $(shell cat $(DIR)/.lang 2>/dev/null)
L     ?= $(firstword $(filter $(PREF),$(AVAIL)) $(AVAIL))

.PHONY: all run build clean new langs doctor help

all: run

# Templates take the input path as argv[1]; older solutions read stdin.
# Passing it both ways keeps either style working.
run: build
	@test -n "$(strip $(L))" || { \
	    echo "No solution source in $(DIR). Try: make new DAY=$(DAY)"; exit 1; }
	@test -n "$(run_$(L))" || { \
	    echo "Unknown language '$(L)'. Available here: $(or $(AVAIL),none)"; exit 1; }
	@test -f $(INPUT) || { \
	    echo "Missing $(INPUT). Try: make new DAY=$(DAY)"; exit 1; }
	@command -v $(firstword $(run_$(L))) >/dev/null 2>&1 || { \
	    echo "'$(firstword $(run_$(L)))' not installed - see: make doctor"; exit 1; }
	@echo "==> $(DIR) [$(L)]"
	@$(run_$(L)) $(INPUT) < $(INPUT)

build:
ifneq ($(strip $(build_$(L))),)
	@test -f $(DIR)/$(src_$(L)) || { echo "Missing $(DIR)/$(src_$(L))"; exit 1; }
	@command -v $(firstword $(build_$(L))) >/dev/null 2>&1 || { \
	    echo "'$(firstword $(build_$(L)))' not installed - see: make doctor"; exit 1; }
	$(build_$(L))
endif

langs:
	@echo "day:       $(DIR)"
	@echo "declared:  $(or $(PREF),none)"
	@echo "present:   $(or $(AVAIL),none)"
	@echo "selected:  $(or $(L),none)"

doctor:
	@for t in $(CXX) $(CC) $(RUSTC) $(PYTHON) $(RUBY) $(LUA) $(GO) $(JAVA) $(RUNGHC) $(NODE); do \
	    if command -v "$$t" >/dev/null 2>&1; then s=ok; else s=MISSING; fi; \
	    printf '  %-8s %s\n' "$$s" "$$t"; \
	done

new:
	./download.sh -y $(YEAR) $(DAY)

clean:
	rm -f $(YEAR)/*/solution $(YEAR)/*/*.class $(YEAR)/*/*.o $(YEAR)/*/*.hi

help:
	@sed -n 's/^#   \(make.*\)/\1/p' Makefile
