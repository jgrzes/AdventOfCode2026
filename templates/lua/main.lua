-- Advent of Code {{YEAR}} - Day {{DAY}}
-- Run: lua main.lua [input.txt]

local function part1(data)
    -- TODO: Part 1
    return 0
end

local function part2(data)
    -- TODO: Part 2
    return 0
end

local path = arg[1] or "input.txt"
local data = {}
for line in io.lines(path) do
    data[#data + 1] = line
end

print("Part 1: " .. part1(data))
print("Part 2: " .. part2(data))
