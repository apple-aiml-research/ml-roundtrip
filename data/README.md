# Data

Both files: `{"benchmark_version", "op_type", "seed", ..., "expressions": [...]}`.

**`arithmetic.json`** — 2,450 formulas. Per expression:

| field | meaning |
|---|---|
| `template` | Infix formula, space-separated tokens, minimal parentheses under standard precedence and left associativity, e.g. `( G / ( H + E ) )`. Variables A–H, integer constants 1–10. |
| `variables` | Numeric value for each of A–H (not used by the round-trip; only for numeric variants). |
| `expected_result` | Value of the formula under `variables`. |
| `num_ops` | Operator count k (2–8). |
| `depth` | Tree depth d (2–6). Counts: d2=15, d3=105, d4=840, d5=830, d6=660. |
| `op_type` | `arithmetic`. |
| `skeleton_index` | Index of the tree shape; 5 instantiations share a skeleton. |

**`logic.json`** — 1,970 formulas. Fields `template`, `depth` (2–5), `num_ops`, `op_type`.
Connectives `AND OR NOT IMPLIES XOR`; propositions `P`–`W`. Fully parenthesised.

Both are regenerated exactly by `reference/generate.py`; the algorithm is in `GENERATION.md`.
