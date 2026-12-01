-- Advent of Code {{YEAR}} - Day {{DAY}}
-- Run: runghc Main.hs [input.txt]
--  or: ghc -O2 Main.hs -o main && ./main [input.txt]

module Main where

import System.Environment (getArgs)

part1 :: [String] -> Int
part1 _ = 0 -- TODO: Part 1

part2 :: [String] -> Int
part2 _ = 0 -- TODO: Part 2

main :: IO ()
main = do
  args <- getArgs
  let path = case args of
        (p : _) -> p
        [] -> "input.txt"
  contents <- readFile path
  let input = lines contents
  putStrLn $ "Part 1: " ++ show (part1 input)
  putStrLn $ "Part 2: " ++ show (part2 input)
