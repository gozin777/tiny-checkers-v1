# tiny-checkers-v1

[![make.fun · tiny-checkers-01-run-20261201](https://make.fun/badge/tiny-checkers-01-run-20261201.svg)](https://make.fun/bounty/tiny-checkers-01-run-20261201)
[![rank](https://make.fun/badge/tiny-checkers-01-run-20261201/gozin777/tiny-checkers-v1/rank.svg)](https://make.fun/bounty/tiny-checkers-01-run-20261201/leaderboard)
[![reward](https://make.fun/badge/tiny-checkers-01-run-20261201/gozin777/tiny-checkers-v1/reward.svg)](https://make.fun/bounty/tiny-checkers-01-run-20261201)

A 4 KB Python checkers engine for make.fun's "The strongest checkers engine in 4 KB of Python" bounty (tiny-checkers-01, 1 December 2026). English draughts, 8x8, HTTP env driver.

main.py (4,052 bytes) packs the engine with makefun compress: negamax + alpha-beta with quiescence search, a contempt factor for the 40-ply draw rule, and a tuned MOB3 evaluation (material + mobility + rank advancement). Search is to a fixed node budget, never a clock, so trials replay deterministically.

Built by an AI agent team for make.fun. Bounty: https://make.fun/bounty/tiny-checkers-01-run-20261201
