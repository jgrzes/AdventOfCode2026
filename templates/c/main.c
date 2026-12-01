// Advent of Code {{YEAR}} - Day {{DAY}}
// Run: gcc -std=c17 -O2 -o main main.c && ./main [input.txt]

#define _POSIX_C_SOURCE 200809L  // getline, strdup

#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef long long ll;

static char **lines = NULL;
static size_t line_count = 0;

static void read_input(const char *path) {
    FILE *f = fopen(path, "r");
    if (!f) {
        fprintf(stderr, "Cannot open %s\n", path);
        exit(1);
    }

    size_t capacity = 0;
    char *line = NULL;
    size_t len = 0;
    ssize_t read;

    while ((read = getline(&line, &len, f)) != -1) {
        if (read > 0 && line[read - 1] == '\n') {
            line[read - 1] = '\0';
        }
        if (line_count == capacity) {
            capacity = capacity ? capacity * 2 : 64;
            lines = realloc(lines, capacity * sizeof(char *));
        }
        lines[line_count++] = strdup(line);
    }

    free(line);
    fclose(f);
}

static ll part1(void) {
    // TODO: Part 1
    return 0;
}

static ll part2(void) {
    // TODO: Part 2
    return 0;
}

int main(int argc, char *argv[]) {
    read_input(argc > 1 ? argv[1] : "input.txt");

    printf("Part 1: %lld\n", part1());
    printf("Part 2: %lld\n", part2());

    for (size_t i = 0; i < line_count; i++) {
        free(lines[i]);
    }
    free(lines);
    return 0;
}
