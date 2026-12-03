// Advent of Code 2026 - Day 1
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

bool comp(pair<string, int> a,pair<string, int> b) {
    return a.second > b.second;
}

ll part1(const vector<string>& input) {
    unordered_map<string, int> counter;
    for (const string& line : input) {
        if (!line.empty()) {
            counter[line]++;
        }
    }

    vector<pair<string, int>> vec(counter.begin(), counter.end());
    sort(vec.begin(), vec.end(), comp);

    ll a = stoll(vec[0].first);
    ll b = stoll(vec[1].first);
    ll c = stoll(vec[2].first);

    return a * b * c;
}

ll part2(const vector<string>& input) {
    unordered_map<string, int> counter;
    for (const string& line : input) {
        if (!line.empty()) {
            counter[line]++;
        }
    }

    vector<pair<string, int>> vec(counter.begin(), counter.end());
    sort(vec.rbegin(), vec.rend(), comp);

    ll a = stoll(vec[0].first);
    ll b = stoll(vec[1].first);
    ll c = stoll(vec[2].first);

    return a * b * c;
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
