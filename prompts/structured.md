# Lossless-channel baseline (arithmetic)

Replace the writer by a deterministic encoder and keep the reader. The reader's accuracy then
measures how well it can recover a formula when *nothing is ambiguous*; it upper-bounds any faithful
word-problem encoding. Comparing it with the round-trip score gives the cost of the natural-language channel
(the paper uses the better of the two formats below as the ceiling).

No code is shipped: implement the encoder in your language from the rules below.

## Encoders

Parse `template` with standard precedence (`* /` bind tighter than `+ -`) and **left associativity**,
treating parentheses as grouping. Build a binary tree: each internal node has an operator and a left and right child; leaves are variable
letters or integer constants (kept as text, e.g. `"8"`).

**S-expression (prefix).** Node → `(op left right)`; leaf → its text. Single spaces.
`( A + B ) * C` → `(* (+ A B) C)`; `D - C + 8` → `(+ (- D C) 8)`.

**JSON AST.** Node → `{"op": "<op>", "left": <child>, "right": <child>}`; leaf → JSON string.
Serialise with `", "` and `": "` separators (single spaces, key order `op, left, right`).
`( A + B ) * C` → `{"op": "*", "left": {"op": "+", "left": "A", "right": "B"}, "right": "C"}`.

## Reader prompt (S-expression)

```text
You are given an arithmetic expression in S-expression (prefix) notation.
Convert it to standard infix notation.

Rules:
1. Use parentheses to make the order of operations explicit.
2. Use plain ASCII operators: +, -, *, /.
3. Output ONLY the expression — no explanation, no prose.

Examples:
S-expression: (* (+ A B) C)
Infix: ( A + B ) * C

S-expression: (/ F (- E B))
Infix: F / ( E - B )

S-expression: (- (* (+ A B) C) D)
Infix: ( ( A + B ) * C ) - D

S-expression: {encoded}
Infix:
```

## Reader prompt (JSON)

System text as below, then:

```text
Examples:
JSON: {"op": "*", "left": {"op": "+", "left": "A", "right": "B"}, "right": "C"}
Infix: ( A + B ) * C

JSON: {"op": "/", "left": "F", "right": {"op": "-", "left": "E", "right": "B"}}
Infix: F / ( E - B )

JSON: {"op": "-", "left": {"op": "*", "left": {"op": "+", "left": "A", "right": "B"}, "right": "C"}, "right": "D"}
Infix: ( ( A + B ) * C ) - D

JSON: {encoded}
Infix:
```

Full JSON system text:

```text
You are given an arithmetic expression as a JSON abstract syntax tree.
Convert it to standard infix notation.

Rules:
1. Use parentheses to make the order of operations explicit.
2. Use plain ASCII operators: +, -, *, /.
3. Output ONLY the expression — no explanation, no prose.
```

## Scoring

Run each reader over all 2,450 formulas, parse with `SPEC.md` §5, and judge with the arithmetic oracle. Accuracy = correct / 2,450; also report by depth and by operator count. No guard (there is no writer).

Expected pattern in the paper: S-expression accuracy stays high with size (≈80% at 8 operators for the strongest open models), while natural-language
accuracy collapses. JSON beats S-expression for mid-size models (pretraining exposure) and the two converge for the largest.
