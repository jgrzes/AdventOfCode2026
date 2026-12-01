
#include <algorithm>
#include <iostream>
#include <string>
#include <unordered_map>
#include <vector>

using namespace std;

using ll = long long;
using ull = unsigned long long;

// Part 1: Find the three most common values
void part1(const vector<string>& input) {
    unordered_map<int, int> frequency;

    for (const string& line : input) {
        frequency[stoi(line)]++;
    }

    vector<pair<int, int>> values(frequency.begin(), frequency.end());

    sort(values.begin(), values.end(), [](const auto& a, const auto& b) {
        return a.second > b.second;
    });

    int result = 1;

    for (int i = 0; i < 3; ++i) {
        result *= values[i].first;
    }

    cout << "Part 1: " << result << '\n';
}

// Part 2: Find the three least common values
void part2(const vector<string>& input) {
    unordered_map<int, int> frequency;

    for (const string& line : input) {
        frequency[stoi(line)]++;
    }

    vector<pair<int, int>> values(frequency.begin(), frequency.end());

    sort(values.begin(), values.end(), [](const auto& a, const auto& b) {
        return a.second < b.second;
    });

    int result = 1;

    for (int i = 0; i < 3; ++i) {
        result *= values[i].first;
    }

    cout << "Part 2: " << result << '\n';
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    vector<string> input;
    string line;

    while (getline(cin, line)) {
        input.push_back(line);
    }

    part1(input);
    part2(input);

    return 0;
}
