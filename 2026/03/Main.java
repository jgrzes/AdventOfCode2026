// Advent of Code 2026 - Day 3
// Run: java Main.java [input.txt]

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.*;



public class Main {

    public static int countSquares(List<String> data, int maxLen, int i, int j) {
        int counter = 0;

        for (int sideLength = 1; sideLength + i < maxLen && sideLength + j < maxLen; sideLength++) {
            char leftDown = data.get(i + sideLength).charAt(j);
            char rightUp = data.get(i).charAt(j + sideLength);
            char rightDown = data.get(i + sideLength).charAt(j + sideLength);

            boolean isSquare = leftDown == '#' && rightUp == '#' && rightDown == '#';
            if (isSquare) {
                counter++;
            }
        }

        return counter;
    }

    public static List<int[]> rotate(int[] a, int[] b, int[] c, int[] d, int step) {
        return List.of(
                new int[]{a[0], a[1] + step},
                new int[]{b[0] + step, b[1]},
                new int[]{c[0] - step, c[1]},
                new int[]{d[0], d[1] - step}
        );
    }

    public static boolean inBounds(int r, int c, int h, int w) {
        return r >= 0 && r < h && c >= 0 && c < w;
    }

    public static boolean isSquare(int[] a, int[] b, int[] c, int[] d, List<String> data) {
        int h = data.size();
        int w = data.get(0).length();

        if (!inBounds(a[0], a[1], h, w) || !inBounds(b[0], b[1], h, w)
                || !inBounds(c[0], c[1], h, w) || !inBounds(d[0], d[1], h, w)) {
            return false;
        }

        return data.get(a[0]).charAt(a[1]) == '#'
                && data.get(b[0]).charAt(b[1]) == '#'
                && data.get(c[0]).charAt(c[1]) == '#'
                && data.get(d[0]).charAt(d[1]) == '#';
    }

    private static Set<List<Integer>> toQuadSet(int[] a, int[] b, int[] c, int[] d) {
        return Set.of(
                List.of(a[0], a[1]),
                List.of(b[0], b[1]),
                List.of(c[0], c[1]),
                List.of(d[0], d[1])
        );
    }

    public static int countSquaresRotated(List<String> data, int i, int j) {
        Set<Set<List<Integer>>> seen = new HashSet<>();
        int h = data.size();
        int w = data.get(0).length();
        int limit = Math.min(h, w);
        int counter = 0;

        for (int rotation = 0; rotation <= limit; rotation++) {
            for (int sideLength = 1; sideLength < limit; sideLength++) {
                int[] a = {i, j};
                int[] b = {i, j + sideLength};
                int[] c = {i + sideLength, j};
                int[] d = {i + sideLength, j + sideLength};

                List<int[]> rotated = rotate(a, b, c, d, rotation);
                a = rotated.get(0);
                b = rotated.get(1);
                c = rotated.get(2);
                d = rotated.get(3);

                Set<List<Integer>> quad = toQuadSet(a, b, c, d);

                if (isSquare(a, b, c, d, data) && seen.add(quad)) {
                    counter++;
                }
            }
        }
        return counter;
    }

    static long part1(List<String> data) {
        int h = data.size();
        int w = data.get(0).length();
        int maxLen = Math.min(h, w);
        long result = 0;

        for (int i = 0; i < h; i++) {
            String row = data.get(i);
            for (int j = 0; j < w; j++) {
                if (row.charAt(j) == '#') {
                    result += countSquares(data, maxLen, i, j);
                }
            }
        }

        return result;
    }

    static long part2(List<String> data) {
        int h = data.size();
        int w = data.get(0).length();
        long result = 0;

        for (int i = 0; i < h; i++) {
            for (int j = 0; j < w; j++) {
                result += countSquaresRotated(data, i, j);
            }
        }

        return result;
    }

    public static void main(String[] args) throws IOException {
        Path path = Path.of(args.length > 0 ? args[0] : "input.txt");
        List<String> data = Files.readAllLines(path);

        System.out.println("Part 1: " + part1(data));
        System.out.println("Part 2: " + part2(data));
    }
}