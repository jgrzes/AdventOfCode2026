#include <iostream>
#include <fstream>
#include <string>
#include <unordered_map>
#include <vector>
#include <algorithm>

using namespace std;

bool comp(pair<string, int> a,pair<string, int> b) {
    return a.second > b.second;
}

int main() {
    ifstream file("input_p2.txt");
    unordered_map<string, int> counter;
    string num;

    while (getline(file, num)) {
        counter[num]++;
    }

    vector<pair<string, int>> vec(counter.begin(), counter.end());
    sort(vec.rbegin(), vec.rend(), comp);

    int results[3];

    for(int i = 0; i < 3; i++) {
        results[i] = stoi(vec[i].first);
    }

    cout << results[0] * results[1] * results[2];
    return 0;
}