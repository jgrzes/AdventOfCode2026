// Advent of Code {{YEAR}} - Day {{DAY}}
// Run: g++ -std=c++20 -O2 -o main main.cpp && ./main [input.txt]

#include <algorithm>
#include <array>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <map>
#include <numeric>
#include <queue>
#include <set>
#include <sstream>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <vector>

using namespace std;

using ll = long long;
using ull = unsigned long long;

ll part1(const vector<string>& input) {
    // TODO: Part 1
    return 0;
}

ll part2(const vector<string>& input) {
    // TODO: Part 2
    return 0;
}

int main(int argc, char* argv[]) {
    ios::sync_with_stdio(false);

    const string path = argc > 1 ? argv[1] : "input.txt";
    ifstream file(path);
    if (!file) {
        cerr << "Cannot open " << path << '\n';
        return 1;
    }

    vector<string> input;
    string line;
    while (getline(file, line)) {
        input.push_back(line);
    }

    cout << "Part 1: " << part1(input) << '\n';
    cout << "Part 2: " << part2(input) << '\n';

    return 0;
}
