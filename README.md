# Advent of Code 2026

My [Advent of Code](https://adventofcode.com/) solutions and a small script to download puzzles and create solution files from templates.

## Layout

```text
2026/
  01/
    main.cpp
    .lang
    input.txt
    README.md
templates/
download.sh
Makefile
```

- `input.txt` and `README.md` are git-ignored.
- `.lang` stores the languages used for each day.
- `templates/` contains starter files for each language.

## Setup

```sh
cp .env.example .env
```

Set `AOC_SESSION` to your Advent of Code session cookie and `AOC_USER_AGENT` to your contact details in `.env`.

## Downloading puzzles

```sh
./download.sh              # all unlocked days
./download.sh 5            # day 5
./download.sh 1 2 3        # days 1, 2 and 3
./download.sh -y 2024 5    # day 5 of 2024
```

Language selection:

```sh
./download.sh 5 -l rust,go      # specific languages
./download.sh 5 -r              # random language
./download.sh 5 -r --no-repeat  # skip languages already used this year
./download.sh --list-langs      # list available languages
```

Selected languages are saved in `.lang` and reused on subsequent runs. Delete it to choose again.

Use `-f` to download existing inputs and puzzle descriptions again.

Available languages: C, C++, Go, Haskell, Java, JavaScript, Lua, Python, Ruby, Rust, TypeScript.

## Running solutions

The Makefile builds and runs any day in any of the supported languages. It
picks the language from the day's `.lang` file, falling back to whichever
source file it finds.

```sh
make                    # today's day
make DAY=5              # day 5 (5 and 05 both work)
make DAY=5 L=rust       # force the language
make YEAR=2024 DAY=5
make build DAY=5        # compile only (compiled languages)
make langs DAY=5        # which languages exist for that day
make doctor             # which toolchains are installed
make new DAY=5          # download the puzzle and create templates
make clean              # remove build artifacts
make help
```

Language names are the ones `./download.sh --list-langs` prints.

Solutions can also be run directly from their day folder:

```sh
cd 2026/01 && python3 main.py
```

Templates read `input.txt` from their own folder by default, or accept a file
path as the first argument. `make run` passes the input both as an argument and
on stdin, so either style works.
