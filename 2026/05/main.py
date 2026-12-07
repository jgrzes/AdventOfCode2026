#!/usr/bin/env python3
# Advent of Code 2026 - Day 5
# Run: python3 main.py [input.txt]

import sys
from pathlib import Path
from itertools import product
from collections import deque
import re

def to_oct(num: int) -> int:
  return int(oct(num)[2:])

def append_digit(num: int, digit: int) -> int:
  return num * 10 + digit

def replace_digit(num: int, old: str, new: str) -> int:
  return int(str(num).replace(old, new))

OPS: dict[str, callable] = {
    "*9": lambda n: n * 9,
    "bksp": lambda n: 0 if n < 10 else n // 10,
    "oct": to_oct,
    "/2": lambda n: n // 2,
    "9": lambda n: append_digit(n, 9),
    "5": lambda n: append_digit(n, 5),
    "0->1": lambda n: replace_digit(n, "0", "1"),
    "1->9": lambda n: replace_digit(n, "1", "9"),
    "*7": lambda n: n * 7,
}

def safe_func(num, func):
    applied = func(num)
    return applied if applied <= 9999 else num

def part1(instructions: list[str]) -> int:
  possible: set[int] = set()
  for combination in product(instructions, repeat=3):
    num = 0
    for inst in combination:
      num = OPS[inst](num)
    possible.add(num)
  return sum(possible)

def part2(instructions: list[str]) -> int:
    possible = set()

    dq = deque([('9', 0)])

    while dq:
        instruction, num = dq.popleft()
        new_num = safe_func(num, OPS[instruction])
        if new_num not in possible:
            possible.add(new_num)
            for inst in instructions:
                dq.append((inst, new_num))

    return sum(possible)

def parse_instructions(data: list[str]) -> list[str]:
  tokens: list[str] = []
  for line in data:
    tokens.extend(re.findall(r"\[([^\]]+)\]", line))
  return tokens

def main():
    if len(sys.argv) > 1:
        input_path = Path(sys.argv[1])
    else:
        input_path = Path(__file__).parent / "input.txt"

    data = input_path.read_text().splitlines()
    instructions = parse_instructions(data)

    print(f"Part 1: {part1(instructions)}")
    print(f"Part 2: {part2(instructions)}")


if __name__ == "__main__":
    main()
