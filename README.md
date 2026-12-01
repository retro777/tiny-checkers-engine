# Tiny Checkers

An entry for the make.fun “Tiny Checkers” competition, the strongest checkers engine in 4 KB of Python.

`main.py` contains the whole engine. It plays English draughts (OpenSpiel dialect) using negamax alpha-beta search with iterative deepening to a fixed 30,000-node budget, a transposition table, capture quiescence, and history move ordering.

The engine sends POST requests to `/game` and `/move` at `MAKEFUN_ENV_URL`. Play is fully deterministic, with no clock checks or randomness.

License MIT.
