# Advent of Code 2026

My [Advent of Code](https://adventofcode.com/) solutions, plus `aoc`: a small
Python CLI that downloads puzzles, scaffolds solution files from templates, runs
them and submits answers.

## Layout

```text
2026/
  01/
    main.cpp        solution
    .lang           languages chosen for this day
    input.txt       puzzle input      (git-ignored)
    example.txt     sample input      (git-ignored)
    README.md       puzzle text       (git-ignored)
    .aoc.json       submitted answers (git-ignored)
templates/          starter file per language
src/aoc/            the CLI
aoc                 wrapper that runs the CLI through uv
```

Puzzle inputs and puzzle text are Eric Wastl's property, so they stay out of git.

## Setup

The CLI is a [uv](https://docs.astral.sh/uv/) project. `./aoc` keeps the
environment in sync on every run, so there is nothing to install by hand and no
virtualenv to activate.

```sh
cp .env.example .env
```

Then set in `.env`:

| Variable         | Meaning                                                        |
| ---------------- | -------------------------------------------------------------- |
| `AOC_SESSION`    | Session cookie (devtools, Application, Cookies, `session`)     |
| `AOC_YEAR`       | Default event year                                             |
| `AOC_LANG`       | Default languages for new days, e.g. `python,cpp`              |
| `AOC_USER_AGENT` | Your contact details, as the site asks for                     |

## Interactive mode

Run it with no arguments and it asks what to do:

```sh
./aoc
```

- **What to do**: download, run, race languages, submit, show progress,
  check toolchains, remove build artifacts
- **Which day**: today, all unlocked days, pick from a list, a range, or wait
  for the next puzzle and download the moment it unlocks
- **Which language**: your defaults, pick from the full list, or random. Random
  comes in three flavours: any language, random without repeating one already
  used this year, or random from a shortlist you pick

## Downloading

```sh
./aoc get                      # every unlocked day, default languages
./aoc get 5                    # day 5
./aoc get 1 3-7                # day 1 and days 3 to 7
./aoc get 1,4,9                # days 1, 4 and 9
./aoc get --today              # today's puzzle only
./aoc get -y 2024 5            # day 5 of 2024
./aoc get --wait               # wait for the next unlock, then download
./aoc get -f                   # re-download files that already exist
```

Each day gets `input.txt`, the puzzle text as `README.md`, `example.txt` (the
sample input lifted out of the puzzle text) and a template per language.
Existing files are never overwritten, so a solution in progress is safe.

Language selection:

```sh
./aoc get 5 -l rust,go         # specific languages
./aoc get 5 -r                 # one random language
./aoc get 5 -r --no-repeat     # random, skipping languages used this year
./aoc get 5 --random-from py,rust,go
./aoc get 5 -r --seed 42       # reproducible random choice
./aoc get 5 --no-lang          # download only, no template files
./aoc langs                    # available languages and their aliases
```

Short names work too: `py`, `rs`, `js`, `ts`, `cc`, `hs`, `rb`, `golang`.

A random choice is written to the day's `.lang` and reused on the next run.
Delete that file to roll again.

## Running

```sh
./aoc run 5                    # language taken from .lang
./aoc run 5 --lang rust
./aoc run 5 --example          # run against example.txt
./aoc run 5 --build-only
./aoc bench 5                  # race every language present for that day
./aoc bench 5 -l rust -l cpp   # only these two
```

`bench` prints run and build times side by side and warns when two languages
disagree on the answer, which is a quick way to spot a port that drifted.

The input is passed both as `argv[1]` and on stdin, so templates that read a
file path and older solutions that read stdin both work.

## Submitting

```sh
./aoc submit 5 --part 1 12345
./aoc submit 5                 # asks for the part and the answer
```

The verdict is parsed (correct, too high, too low, or how long to wait) and
recorded in the day's `.aoc.json`, so the same wrong answer is never sent twice.
Submitting always asks for confirmation first. `--yes` skips it.

## Progress and housekeeping

```sh
./aoc status                   # table of all days: stars, files, languages
./aoc status --offline         # without contacting the site
./aoc doctor                   # which toolchains are installed
./aoc clean                    # remove build artifacts
```

Available languages: C, C++, Go, Haskell, Java, JavaScript, Lua, Python, Ruby,
Rust, TypeScript. `./aoc doctor` shows which of them can actually be built and
run on this machine.

## Notes on the site

The CLI follows Advent of Code's automation guidelines: it sends your own
contact details in the `User-Agent`, throttles itself to one request per second,
caches everything on disk so a puzzle is never fetched twice, and never polls
the site while waiting for a puzzle to unlock.
