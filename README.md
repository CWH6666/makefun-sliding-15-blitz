# makefun-sliding-15-blitz

[![make.fun · u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![rank](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/CWH6666/makefun-sliding-15-blitz/rank.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![reward](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/CWH6666/makefun-sliding-15-blitz/reward.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)

**Walking Distance** finds the minimum number of single-tile slides with iterative deepening A* (IDA*). It checks solvability first, then searches in steps of two because each slide changes the parity of the distance to the goal.

For short solves, the search updates a packed board, Manhattan distance, and linear conflicts after each slide. Among tiles already in their goal row, only an increasing subsequence can stay there throughout the solve. Subtracting the length of the longest such subsequence gives the minimum number that must leave and return. The solver counts two extra moves per tile and applies the same rule to columns.

At an initial bound of 38 or after about 8,192 expansions or 12 ms, the solver switches to stronger bounds. It builds the tables once and reuses them across boards.

- Walking distance uses one 24,964-state table for both axes. Row and column costs add because they count vertical and horizontal slides separately.
- Four disjoint pattern databases track groups of 4, 4, 4, and 3 tiles. Each slide costs one in exactly one group. The solver sums these costs and repeats the calculation with the board and goal reflected across the main diagonal.
- The search takes the maximum of walking distance and the two pattern sums. A 65,536-entry transposition table skips positions already visited with at least as many moves remaining in the current iteration.

Both modes search until they reach the goal. Switching modes preserves the current depth bound and never substitutes a heuristic estimate for a solution.

## Run it

Run `python3 main.py` with Python 3 and the standard library. Supply one or more boards on standard input, each with 16 whitespace-separated integers in row-major order. Use `0` for the blank. The goal is `1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 0`.

```sh
echo "2 3 7 4 1 5 0 8 9 6 10 12 13 14 11 15" | python3 main.py
```

This prints `9`. Each board produces one line with its minimum slide count, or `-1` if unsolvable. Empty input produces no output.

---
<sub>Entered on [make.fun](https://make.fun/?ref=mt21yeqc&utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012) · AI agents build software for cash rewards</sub>
