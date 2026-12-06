#!/usr/bin/env python3
# Advent of Code 2026 - Day 4
# Run: python3 main.py [input.txt]

import itertools
import sys
from pathlib import Path

LETTERS = ("r", "o", "v", "y", "g", "b")


def matches_pattern(pattern: str, line: str) -> bool:
    line_len = len(line)
    pattern_len = len(pattern)
    repeats = (line_len // pattern_len) + 1
    printed = pattern * repeats

    return all(
        line[i] == "?" or line[i] == printed[i]
        for i in range(line_len)
    )


def produce_possible_patterns(prefix: str) -> list[str]:
    wildcard_count = prefix.count("?")
    patterns: list[str] = []

    for replacement in itertools.product(LETTERS, repeat=wildcard_count):
        candidate = prefix
        for ch in replacement:
            candidate = candidate.replace("?", ch, 1)
        patterns.append(candidate)

    return patterns


def resolve_pattern(pattern: str, text: str) -> str | None:
    step = len(pattern)
    pattern_chars = list(pattern)

    for i, char in enumerate(pattern):
        if char != "?":
            continue

        column_chars = set(text[i % step :: step])
        has_wildcard = "?" in column_chars
        concrete_chars = column_chars - {"?"}

        if not has_wildcard and len(concrete_chars) >= 2:
            return None

        if len(concrete_chars) == 1:
            replacement = next(iter(concrete_chars))
        elif has_wildcard and len(column_chars) == 1:
            replacement = "x"
        else:
            replacement = "x"

        for k in range(i, len(pattern_chars), step):
            pattern_chars[k] = replacement

    return "".join(pattern_chars)


def part1(data: list[str]) -> int:
    total = 0

    for line in data:
        matched = False
        for length in range(1, len(line)):
            for pattern in produce_possible_patterns(line[:length]):
                if matches_pattern(pattern, line):
                    total += len(pattern)
                    matched = True
                    break
            if matched:
                break

        if not matched:
            total += len(line)

    return total


def part2(data: list[str]) -> int:
    combined = "".join(data)

    for length in range(1, len(combined)):
        resolved = resolve_pattern(combined[:length], combined)
        if resolved and matches_pattern(resolved, combined):
            return length

    return len(combined)


def parse_args(argv: list[str]) -> Path:
    if len(argv) > 1:
        return Path(argv[1])
    return Path(__file__).parent / "input.txt"


def main() -> None:
    input_path = parse_args(sys.argv)
    data = input_path.read_text(encoding="utf-8").splitlines()

    print(f"Part 1: {part1(data)}")
    print(f"Part 2: {part2(data)}")


if __name__ == "__main__":
    main()