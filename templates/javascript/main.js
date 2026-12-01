// Advent of Code {{YEAR}} - Day {{DAY}}
// Run: node main.js [input.txt]

const fs = require("fs");
const path = require("path");

function part1(data) {
    // TODO: Part 1
    return 0;
}

function part2(data) {
    // TODO: Part 2
    return 0;
}

function main() {
    const inputPath = process.argv[2] ?? path.join(__dirname, "input.txt");
    const data = fs.readFileSync(inputPath, "utf8").trimEnd().split("\n");

    console.log(`Part 1: ${part1(data)}`);
    console.log(`Part 2: ${part2(data)}`);
}

main();
