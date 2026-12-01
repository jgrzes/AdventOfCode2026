#!/usr/bin/env python3
# Advent of Code {{YEAR}} - Day {{DAY}}
# Run: python3 main.py [input.txt]

import sys
from pathlib import Path


def part1(data: list[str]) -> int:
    """Solve part 1."""
    # TODO
    return 0


def part2(data: list[str]) -> int:
    """Solve part 2."""
    # TODO
    return 0


def main():
    if len(sys.argv) > 1:
        input_path = Path(sys.argv[1])
    else:
        input_path = Path(__file__).parent / "input.txt"

    data = input_path.read_text().splitlines()

    print(f"Part 1: {part1(data)}")
    print(f"Part 2: {part2(data)}")


if __name__ == "__main__":
    main()
