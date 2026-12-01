// Advent of Code {{YEAR}} - Day {{DAY}}
// Run: node main.ts [input.txt]   (Node >= 23.6)
//  or: npx tsx main.ts [input.txt]

import { readFileSync } from "node:fs";

function part1(data: string[]): number {
    // TODO: Part 1
    return 0;
}

function part2(data: string[]): number {
    // TODO: Part 2
    return 0;
}

function main(): void {
    const inputPath = process.argv[2] ?? new URL("input.txt", import.meta.url);
    const data = readFileSync(inputPath, "utf8").trimEnd().split("\n");

    console.log(`Part 1: ${part1(data)}`);
    console.log(`Part 2: ${part2(data)}`);
}

main();
