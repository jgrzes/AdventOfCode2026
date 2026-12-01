#!/usr/bin/env bash

# ============================================================
# Advent of Code downloader
# Downloads puzzle inputs and descriptions into day folders
# and creates solution templates in chosen languages.
# ============================================================

set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

TEMPLATES_DIR="$SCRIPT_DIR/templates"

# Load configuration
if [[ -f "$SCRIPT_DIR/.env" ]]; then
    set -a
    # shellcheck disable=SC1091
    source "$SCRIPT_DIR/.env"
    set +a
fi

AOC_BASE_URL="${AOC_BASE_URL:-https://adventofcode.com}"
AOC_USER_AGENT="${AOC_USER_AGENT:-aoc-download.sh (set AOC_USER_AGENT in .env to your contact)}"

# Puzzles unlock at midnight US Eastern time (06:00 in Poland)
NOW_YEAR=$(TZ=America/New_York date +%Y)
NOW_MONTH=$(TZ=America/New_York date +%-m)
NOW_DAY=$(TZ=America/New_York date +%-d)

YEAR="${AOC_YEAR:-$NOW_YEAR}"
FORCE=false
DAYS=()
LANGS=()
RANDOM_LANG=false
RANDOM_POOL=()
NO_REPEAT=false
SEED=""

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[0;33m'
RED='\033[0;31m'
RESET='\033[0m'

info()    { echo -e "${BLUE}[*]${RESET} $1"; }
success() { echo -e "${GREEN}[+]${RESET} $1"; }
warning() { echo -e "${YELLOW}[!]${RESET} $1"; }
error()   { echo -e "${RED}[-]${RESET} $1" >&2; }

usage() {
    cat <<EOF
Advent of Code downloader

Usage:
  ./download.sh                        Download all unlocked days
  ./download.sh 5                      Download day 5
  ./download.sh 1 2 3                  Download days 1, 2 and 3
  ./download.sh -y 2024                Download all days from 2024
  ./download.sh -y 2024 5              Download day 5 from 2024

Languages:
  -l, --lang LANGS          Create templates for given languages (comma separated,
                            can be repeated), e.g. -l python,cpp -l rust
  -r, --random              Pick one random language per day
      --random-from LANGS   Pick one random language from the given list
      --no-repeat           With random: skip languages already used this year
      --seed N              Make the random choice reproducible
      --list-langs          Show available languages

Other:
  -f, --force               Redownload existing input and README
  -h, --help                Show this help

Without -l or -r the languages from AOC_LANG are used (default: python,cpp).
A random choice is saved in <day>/.lang and reused on the next run.
To roll again, delete that file.

Environment (.env):
  AOC_SESSION      Your Advent of Code session cookie
  AOC_YEAR         Default year
  AOC_LANG         Default languages, e.g. "python,cpp"
  AOC_USER_AGENT   User-Agent with your contact, e.g. "github.com/you/aoc by you@mail.com"
EOF
}

# ------------------------------------------------------------
# Languages
# ------------------------------------------------------------

available_langs() {
    local dir
    for dir in "$TEMPLATES_DIR"/*/; do
        [[ -d "$dir" ]] && basename "$dir"
    done
}

# Map short names to template folder names
normalize_lang() {
    case "${1,,}" in
        py|python3)  echo python ;;
        c++|cc|cxx)  echo cpp ;;
        js|node)     echo javascript ;;
        ts)          echo typescript ;;
        rs)          echo rust ;;
        golang)      echo go ;;
        rb)          echo ruby ;;
        hs)          echo haskell ;;
        *)           echo "${1,,}" ;;
    esac
}

# Split "a,b c" into normalized names, validate, print one per line
parse_lang_list() {
    local item lang
    for item in ${1//,/ }; do
        lang=$(normalize_lang "$item")
        if [[ ! -d "$TEMPLATES_DIR/$lang" ]]; then
            error "Unknown language: $item"
            error "Available: $(available_langs | tr '\n' ' ')"
            exit 1
        fi
        echo "$lang"
    done
}

# Languages already used in this year (for --no-repeat)
USED_LANGS=()

load_used_langs() {
    local file lang
    for file in "$YEAR"/*/.lang; do
        [[ -f "$file" ]] || continue
        while IFS= read -r lang; do
            [[ -n "$lang" ]] && USED_LANGS+=("$lang")
        done < "$file"
    done
}

is_used() {
    local lang
    for lang in "${USED_LANGS[@]}"; do
        [[ "$lang" == "$1" ]] && return 0
    done
    return 1
}

# Sets PICKED_LANG. Not called in $(...) on purpose: a subshell
# would reseed RANDOM and break --seed.
PICKED_LANG=""

pick_random_lang() {
    local pool=() lang

    if [[ "$NO_REPEAT" == true ]]; then
        for lang in "${RANDOM_POOL[@]}"; do
            is_used "$lang" || pool+=("$lang")
        done
        if [[ ${#pool[@]} -eq 0 ]]; then
            # Start a new round: every language can be used once again
            warning "All languages from the pool already used. Starting a new round."
            USED_LANGS=()
            pool=("${RANDOM_POOL[@]}")
        fi
    else
        pool=("${RANDOM_POOL[@]}")
    fi

    PICKED_LANG="${pool[RANDOM % ${#pool[@]}]}"
}

# Copy one language template into the day folder
create_template() {
    local lang="$1" day_dir="$2" day="$3"
    local src name dest

    for src in "$TEMPLATES_DIR/$lang"/* "$TEMPLATES_DIR/$lang"/.[!.]*; do
        [[ -f "$src" ]] || continue
        name=$(basename "$src")
        dest="$day_dir/$name"

        # Never overwrite existing solutions
        if [[ -e "$dest" ]]; then
            warning "$name already exists. Skipping."
            continue
        fi

        sed -e "s/{{YEAR}}/$YEAR/g" \
            -e "s/{{DAY}}/$day/g" \
            -e "s/{{DAY_PADDED}}/$(printf %02d "$day")/g" \
            "$src" > "$dest"

        [[ -x "$src" ]] && chmod +x "$dest"
        success "Created $name ($lang)."
    done
}

# Decide languages for a day, save them in .lang, create templates
setup_languages() {
    local day_dir="$1" day="$2"
    local lang_file="$day_dir/.lang"
    local chosen=() saved=() lang

    if [[ -f "$lang_file" ]]; then
        while IFS= read -r lang; do
            [[ -n "$lang" ]] && saved+=("$lang")
        done < "$lang_file"
    fi

    chosen+=("${LANGS[@]}")

    if [[ "$RANDOM_LANG" == true ]]; then
        if [[ ${#saved[@]} -gt 0 ]]; then
            info "Language already chosen for this day: ${saved[*]}"
            chosen+=("${saved[@]}")
        else
            pick_random_lang
            info "Random language: $PICKED_LANG"
            chosen+=("$PICKED_LANG")
        fi
    fi

    # Merge with previously saved languages, without duplicates
    local all=() seen=" "
    for lang in "${saved[@]}" "${chosen[@]}"; do
        if [[ "$seen" != *" $lang "* ]]; then
            all+=("$lang")
            seen+="$lang "
        fi
    done

    printf '%s\n' "${all[@]}" > "$lang_file"

    for lang in "${chosen[@]}"; do
        if ! is_used "$lang"; then
            USED_LANGS+=("$lang")
        fi
    done

    # Create templates only for languages chosen in this run
    local done_langs=" "
    for lang in "${chosen[@]}"; do
        [[ "$done_langs" == *" $lang "* ]] && continue
        done_langs+="$lang "
        create_template "$lang" "$day_dir" "$day"
    done
}

# ------------------------------------------------------------
# Parse arguments
# ------------------------------------------------------------

LANG_ARGS=()
RANDOM_FROM=""

while [[ $# -gt 0 ]]; do
    case "$1" in
        -y|--year)
            YEAR="${2:?Missing value for $1}"
            shift 2
            ;;
        -l|--lang)
            LANG_ARGS+=("${2:?Missing value for $1}")
            shift 2
            ;;
        -r|--random)
            RANDOM_LANG=true
            shift
            ;;
        --random-from)
            RANDOM_LANG=true
            RANDOM_FROM="${2:?Missing value for $1}"
            shift 2
            ;;
        --no-repeat)
            NO_REPEAT=true
            shift
            ;;
        --seed)
            SEED="${2:?Missing value for $1}"
            shift 2
            ;;
        --list-langs)
            available_langs
            exit 0
            ;;
        -f|--force)
            FORCE=true
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        -*)
            error "Unknown option: $1"
            usage
            exit 1
            ;;
        *)
            DAYS+=("$1")
            shift
            ;;
    esac
done

if [[ ! -d "$TEMPLATES_DIR" ]]; then
    error "Templates folder not found: $TEMPLATES_DIR"
    exit 1
fi

# Command substitution in an assignment stops the script (set -e)
# when parse_lang_list fails on an unknown language.
for arg in "${LANG_ARGS[@]}"; do
    parsed=$(parse_lang_list "$arg")
    [[ -n "$parsed" ]] && mapfile -t -O "${#LANGS[@]}" LANGS <<< "$parsed"
done

if [[ "$RANDOM_LANG" == true ]]; then
    if [[ -n "$RANDOM_FROM" ]]; then
        parsed=$(parse_lang_list "$RANDOM_FROM")
    else
        parsed=$(available_langs)
    fi
    if [[ -z "$parsed" ]]; then
        error "No languages to pick from."
        exit 1
    fi
    mapfile -t RANDOM_POOL <<< "$parsed"
fi

# Default languages when nothing was chosen
if [[ ${#LANGS[@]} -eq 0 && "$RANDOM_LANG" != true ]]; then
    parsed=$(parse_lang_list "${AOC_LANG:-python,cpp}")
    [[ -n "$parsed" ]] && mapfile -t LANGS <<< "$parsed"
fi

if [[ -n "$SEED" ]]; then
    if ! [[ "$SEED" =~ ^[0-9]+$ ]]; then
        error "Seed must be a number."
        exit 1
    fi
    RANDOM=$SEED
fi

# ------------------------------------------------------------
# Year and days
# ------------------------------------------------------------

if ! [[ "$YEAR" =~ ^[0-9]{4}$ ]] || (( YEAR < 2015 || YEAR > NOW_YEAR )); then
    error "Invalid year: $YEAR (Advent of Code runs from 2015 to $NOW_YEAR)."
    exit 1
fi

# Since 2025 the event has 12 days instead of 25
if (( YEAR >= 2025 )); then
    MAX_DAY=12
else
    MAX_DAY=25
fi

# Last unlocked day for the chosen year
if (( YEAR < NOW_YEAR )); then
    LAST_UNLOCKED=$MAX_DAY
elif (( NOW_MONTH == 12 )); then
    LAST_UNLOCKED=$(( NOW_DAY < MAX_DAY ? NOW_DAY : MAX_DAY ))
else
    LAST_UNLOCKED=0
fi

if [[ ${#DAYS[@]} -eq 0 ]]; then
    if (( LAST_UNLOCKED == 0 )); then
        warning "Advent of Code $YEAR has not started yet."
        exit 0
    fi
    mapfile -t DAYS < <(seq 1 "$LAST_UNLOCKED")
fi

# ------------------------------------------------------------
# Setup
# ------------------------------------------------------------

for cmd in curl python3; do
    if ! command -v "$cmd" >/dev/null 2>&1; then
        error "Missing dependency: $cmd"
        exit 1
    fi
done

if [[ -z "${AOC_SESSION:-}" ]]; then
    read -rsp "Enter your AoC session cookie: " AOC_SESSION
    echo
fi

if [[ -z "$AOC_SESSION" ]]; then
    error "Session cookie is required."
    exit 1
fi

# Puzzle inputs should not be published, keep them out of git
if command -v git >/dev/null 2>&1 \
    && git -C "$SCRIPT_DIR" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    GITIGNORE="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel)/.gitignore"
    for pattern in "input.txt" ".env"; do
        if ! grep -qxF "$pattern" "$GITIGNORE" 2>/dev/null; then
            echo "$pattern" >> "$GITIGNORE"
            info "Added '$pattern' to .gitignore"
        fi
    done
fi

[[ "$NO_REPEAT" == true ]] && load_used_langs

TMP_DIR=$(mktemp -d)
trap 'rm -rf "$TMP_DIR"' EXIT

# Download a URL with the session cookie.
# The cookie goes through stdin, so it is not visible in `ps`.
aoc_get() {
    local url="$1" output="$2"
    printf 'header = "Cookie: session=%s"\n' "$AOC_SESSION" \
        | curl --config - \
            --fail --silent --show-error \
            --retry 2 \
            --user-agent "$AOC_USER_AGENT" \
            --output "$output" \
            "$url"
}

# Number of <article> blocks (1 = only part 1, 2 = both parts)
count_articles() {
    grep -o '<article' "$1" 2>/dev/null | wc -l || true
}

# Convert AoC HTML article into readable Markdown
convert_description() {
    python3 - "$1" "$2" "$YEAR" "$3" "$AOC_BASE_URL" <<'PYTHON'
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

source, output, year, day, base_url = sys.argv[1:]
html = Path(source).read_text(encoding="utf-8")

class ArticleParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.active = False
        self.depth = 0
        self.skip = 0
        self.parts = []
        self.pre = False
        self.code = False

    def handle_starttag(self, tag, attrs):
        if tag == "article":
            if self.active:
                self.depth += 1
            else:
                self.active = True
                self.depth = 1
            return

        if not self.active:
            return

        if tag in ("script", "style"):
            self.skip += 1
            return

        if self.skip:
            return

        if tag == "pre":
            self.parts.append("\n\n```\n")
            self.pre = True
        elif tag == "code":
            if not self.pre:
                self.parts.append("`")
            self.code = True
        elif tag in ("h2", "h3"):
            self.parts.append("\n\n## ")
        elif tag == "p":
            self.parts.append("\n\n")
        elif tag in ("em", "strong"):
            # Markdown emphasis does not work inside code
            if not self.code and not self.pre:
                self.parts.append("**" if tag == "strong" else "*")
        elif tag == "li":
            self.parts.append("\n- ")
        elif tag == "br":
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if not self.active:
            return

        if tag == "article":
            self.depth -= 1
            if self.depth == 0:
                self.active = False
            return

        if tag in ("script", "style") and self.skip:
            self.skip -= 1
            return

        if self.skip:
            return

        if tag == "pre":
            if not self.parts[-1].endswith("\n"):
                self.parts.append("\n")
            self.parts.append("```\n")
            self.pre = False
        elif tag == "code":
            if not self.pre:
                self.parts.append("`")
            self.code = False
        elif tag in ("em", "strong"):
            if not self.code and not self.pre:
                self.parts.append("**" if tag == "strong" else "*")
        elif tag in ("p", "h2", "h3", "ul", "ol"):
            self.parts.append("\n")

    def handle_data(self, data):
        if self.active and not self.skip:
            self.parts.append(data)

parser = ArticleParser()
parser.feed(html)

description = "".join(parser.parts).strip()
description = re.sub(r"\n{3,}", "\n\n", description)

if not description:
    raise SystemExit("Could not extract puzzle description from HTML.")

header = f"""# Advent of Code {year} - Day {day}

**[Open original puzzle]({base_url}/{year}/day/{day})**

---

"""

Path(output).write_text(header + description + "\n", encoding="utf-8")
PYTHON
}

# ------------------------------------------------------------
# Download each day
# ------------------------------------------------------------

FAILED=0

for DAY in "${DAYS[@]}"; do

    if ! [[ "$DAY" =~ ^[0-9]+$ ]] || (( 10#$DAY < 1 || 10#$DAY > MAX_DAY )); then
        warning "Invalid day: $DAY (Advent of Code $YEAR has days 1-$MAX_DAY, skipping)"
        continue
    fi
    DAY=$(( 10#$DAY ))

    if (( DAY > LAST_UNLOCKED )); then
        warning "Day $DAY is not unlocked yet (skipping)"
        continue
    fi

    PADDED_DAY=$(printf "%02d" "$DAY")
    DAY_DIR="$YEAR/$PADDED_DAY"
    INPUT="$DAY_DIR/input.txt"
    README="$DAY_DIR/README.md"
    HTML="$TMP_DIR/day${DAY}.html"
    NEW_INPUT="$TMP_DIR/input${DAY}.txt"

    echo
    info "Advent of Code $YEAR - Day $DAY"

    NEED_INPUT=true
    NEED_README=true
    if [[ "$FORCE" != true ]]; then
        [[ -s "$INPUT" ]] && NEED_INPUT=false
        # README is complete only once part 2 is in it
        grep -q -- '--- Part Two ---' "$README" 2>/dev/null && NEED_README=false
    fi

    # Download puzzle page only when something needs it
    if [[ "$NEED_README" == true ]]; then
        if ! aoc_get "$AOC_BASE_URL/$YEAR/day/$DAY" "$HTML"; then
            error "Could not download puzzle page."
            FAILED=$(( FAILED + 1 ))
            continue
        fi

        if ! grep -q '<article' "$HTML"; then
            error "Puzzle unavailable or invalid session cookie."
            FAILED=$(( FAILED + 1 ))
            continue
        fi
    fi

    # Download input
    if [[ "$NEED_INPUT" == true ]]; then
        if ! aoc_get "$AOC_BASE_URL/$YEAR/day/$DAY/input" "$NEW_INPUT"; then
            error "Could not download input (is the session cookie valid?)."
            FAILED=$(( FAILED + 1 ))
            continue
        fi

        if [[ ! -s "$NEW_INPUT" ]] || grep -qiE '<html|please log in' "$NEW_INPUT"; then
            error "Invalid input response (is the session cookie valid?)."
            FAILED=$(( FAILED + 1 ))
            continue
        fi
    fi

    # Everything downloaded, now write files
    mkdir -p "$DAY_DIR"

    if [[ "$NEED_INPUT" == true ]]; then
        mv "$NEW_INPUT" "$INPUT"
        success "Input downloaded."
    else
        warning "Input already exists. Skipping."
    fi

    if [[ "$NEED_README" == true ]]; then
        if [[ -f "$README" && "$FORCE" != true ]] \
            && (( $(count_articles "$HTML") < 2 )); then
            info "README is up to date (part 2 not unlocked yet)."
        elif convert_description "$HTML" "$README" "$DAY"; then
            if (( $(count_articles "$HTML") >= 2 )); then
                success "Problem description saved (parts 1 and 2)."
            else
                success "Problem description saved (part 1)."
            fi
        else
            error "Could not generate README."
            FAILED=$(( FAILED + 1 ))
        fi
    else
        warning "README already contains both parts. Skipping."
    fi

    setup_languages "$DAY_DIR" "$DAY"

    success "Day $DAY completed!"

done

echo
echo "============================================================"
if (( FAILED > 0 )); then
    warning "Advent of Code download finished with $FAILED error(s)."
    echo "============================================================"
    exit 1
fi
success "Advent of Code download finished!"
echo "============================================================"
