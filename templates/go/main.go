// Advent of Code {{YEAR}} - Day {{DAY}}
// Run: go run main.go [input.txt]

package main

import (
	"fmt"
	"os"
	"strings"
)

func part1(data []string) int {
	// TODO: Part 1
	return 0
}

func part2(data []string) int {
	// TODO: Part 2
	return 0
}

func main() {
	path := "input.txt"
	if len(os.Args) > 1 {
		path = os.Args[1]
	}

	raw, err := os.ReadFile(path)
	if err != nil {
		fmt.Fprintln(os.Stderr, "Cannot read input:", err)
		os.Exit(1)
	}
	data := strings.Split(strings.TrimRight(string(raw), "\n"), "\n")

	fmt.Println("Part 1:", part1(data))
	fmt.Println("Part 2:", part2(data))
}
