#!/usr/bin/env ruby
# Advent of Code 2026 - Day 2
# Run: ruby main.rb [input.txt]

PATTERN = "roygbv".chars

def part1(data)
  dist = 0
  instructions = data[0]

  instructions.each_char do |inst|
    pattern_index = dist % 6
    inst_in_pattern_index = PATTERN.index(inst)
    
    if pattern_index > inst_in_pattern_index
      dist += 6 - pattern_index + inst_in_pattern_index
    elsif pattern_index == inst_in_pattern_index
      dist += 6
    else
      dist += inst_in_pattern_index - pattern_index
    end
  end

  dist
end

def dist(list)
  first_index = PATTERN.index(list[0][0])
  second_index = PATTERN.index(list[0][1])

  to_return = 0
  if second_index > first_index
    to_return = second_index - first_index
  elsif second_index == first_index
    to_return = 6
  else
    to_return = 6 - first_index + second_index
  end

  to_return

end

def part2(data)
  dist = 0
  counts = data[0].chars.tally
  current = "r"

  while !counts.empty?
    if counts[current] == 0
      counts.delete(current)
      if counts.empty?
        break
      end
      to_add = -1
      best = nil
      counts.each_key do |key|
        if dist([current + key]) > to_add
          to_add = dist([current + key])
          best = key
        end
      end
      if best != nil
        counts[best] -= 1
      end
      dist += to_add
      current = best
    else
      dist += 6
      counts[current] -= 1
    end
  end

  dist
end

path = ARGV[0] || File.join(__dir__, "input.txt")
data = File.readlines(path, chomp: true)

puts "Part 1: #{part1(data)}"
puts "Part 2: #{part2(data)}"