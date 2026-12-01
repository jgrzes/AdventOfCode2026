// Advent of Code {{YEAR}} - Day {{DAY}}
// Run: rustc -O main.rs -o main && ./main [input.txt]

#![allow(unused_imports, unused_variables)]

use std::collections::{HashMap, HashSet, VecDeque};
use std::env;
use std::fs;

fn part1(data: &[&str]) -> i64 {
    // TODO: Part 1
    0
}

fn part2(data: &[&str]) -> i64 {
    // TODO: Part 2
    0
}

fn main() {
    let path = env::args().nth(1).unwrap_or_else(|| "input.txt".to_string());
    let text = fs::read_to_string(&path).expect("Cannot read input file");
    let data: Vec<&str> = text.lines().collect();

    println!("Part 1: {}", part1(&data));
    println!("Part 2: {}", part2(&data));
}
