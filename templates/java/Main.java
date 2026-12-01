// Advent of Code {{YEAR}} - Day {{DAY}}
// Run: java Main.java [input.txt]

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.*;

public class Main {

    static long part1(List<String> data) {
        // TODO: Part 1
        return 0;
    }

    static long part2(List<String> data) {
        // TODO: Part 2
        return 0;
    }

    public static void main(String[] args) throws IOException {
        Path path = Path.of(args.length > 0 ? args[0] : "input.txt");
        List<String> data = Files.readAllLines(path);

        System.out.println("Part 1: " + part1(data));
        System.out.println("Part 2: " + part2(data));
    }
}
