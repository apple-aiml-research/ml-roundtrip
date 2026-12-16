# How the suites were generated

`reference/generate.py` is the source of truth and reproduces both data files exactly (`python reference/selftest.py`). This page explains the design so you can build variants (other sizes, operators, domains). To reproduce the files themselves, the order of RNG calls matters; follow the code.

## Design (both domains)

- **Skeleton**: an unlabelled ordered binary tree. `k` = operators (internal nodes), `d` = edges from root to the deepest leaf. Mirror images are different skeletons.
- **Cell** `(k, d)`: all skeletons with those values, in enumeration order. Empty cells are skipped. Every skeleton is used equally (5 instantiations), so structure is balanced, not sampled by frequency.
- **Cap per cell**: arithmetic keeps 50 skeletons per cell (random subsample with a dedicated RNG); logic keeps the first 30.
- `depth` and `num_ops` describe the skeleton, never the printed string.

## Arithmetic (2,450 formulas)

Two runs, both seed 0, concatenated: depths 2–5 (1,790), then depth 6 alone (660). The d6 run restarts its RNGs, so it is not a slice of a single run.

- **Operators**: uniform over `+ - * /`. **Leaves**: variable `A`–`H` with probability 0.7, else integer 1–10. The leftmost leaf is always a variable.
- **Degenerate nodes are repaired, not rejected**: `X-X`, `X/X` (same leaf twice) get a different right leaf; a right `1` under `*` or `/`, and a left `1` under `*`, become an integer 2–10. `1/X`, `X+1`, `X-1` are kept.
- **Values** (informational only, not used by the round trip): integers −10..10 for `A`–`H`; every node is rounded to 4 significant digits; a NaN result (division by zero) redraws the values up to 5 times, then discards the attempt. Each skeleton gets up to 250 attempts to yield 5 formulas.
- **Printing**: single spaces, whole formula wrapped in `( ... )`, minimal parentheses with left associativity (the right child of `-` and `/` is parenthesised at equal precedence). So `A + (B + C)` prints as `A + B + C`: equal value, possibly different tree than the skeleton.

## Logic (1,970 formulas)

One run, seed 0, `k` in 2..8, `d` in 2..5.

- Skeletons also include unary `NOT` nodes. **Binary**: `AND OR IMPLIES XOR`, uniform. **Leaves**: propositions `P`–`W`, uniform, no constants.
- A formula with fewer than 2 distinct propositions is dropped (no retry), so some skeletons yield fewer than 5.
- Fully parenthesised: `( l OP r )`, `( NOT x )`.
