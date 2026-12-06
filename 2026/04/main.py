#!/usr/bin/env python3
# Advent of Code 2026 - Day 4
# Run: python3 main.py [input.txt]

import itertools
import sys
from pathlib import Path

LETTERS = ['r', 'o', 'v', 'y', 'g', 'b']

def matches_pattern(pattern, line):
    n = len(line)
    m = len(pattern)

    k = int(n / m) + 1

    printed = pattern * k

    for i in range(n):
        if line[i] != printed[i] and line[i] != '?':
            return False

    return True

def produce_possible_patterns(string):
    patterns = []
    
    to_fill = string.count('?')
    product = list(itertools.product(LETTERS, repeat=to_fill))
    for product in product:
        new_string = string
        for ch in product:
            new_string = new_string.replace('?', ch, 1)
        patterns.append(new_string)

    return patterns

def part1(data: list[str]) -> int:
    """Solve part 1."""
    counter = 0

    for line in data:
        flag = False
        for n in range(1, len(line)):
            patterns = produce_possible_patterns(line[:n])
            for pattern in patterns:
                if matches_pattern(pattern, line):
                    counter += len(pattern)
                    flag = True
                    break
            if flag:
                break
        if not flag:
            counter += len(line)

    return counter


def can_be_set(pattern, string):
    step = len(pattern)
    for i, char in enumerate(pattern):
        if char == '?':
            chars = set(string[i % step::step])

            pattern_chars = list(pattern)

            if len(chars) >= 2 and '?' not in chars:
                return None
            elif len(chars) == 2 and '?' in chars:
                chars.remove('?')
                to_replace = list(chars)[0]
                for k in range(i, len(pattern_chars), step):
                    pattern_chars[k] = str(to_replace)
                pattern = "".join(pattern_chars)
            elif '?' in chars:
                for k in range(i, len(pattern_chars), step):
                    pattern_chars[k] = 'x'
                pattern = "".join(pattern_chars)
            else:
                to_replace = list(chars)[0]
                for k in range(i, len(pattern_chars), step):
                    pattern_chars[k] = to_replace
                pattern = "".join(pattern_chars)

    return pattern

def part2(data: list[str]) -> int:
    string = ""
    for line in data:
        string += line
    for n in range(1, len(string)):
        pattern = string[:n]
        pattern = can_be_set(pattern, string)
        if not pattern:
            continue
        if matches_pattern(pattern, string):
            return n
    return len(string)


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