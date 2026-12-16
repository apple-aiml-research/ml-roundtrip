# Specification

**Reference implementation:** `examples/hf_roundtrip.py` runs this whole protocol for one model; it uses `reference/prompts.py` (§1 prompts), `reference/oracle.py` (§3 guard and oracle, §5 parsing) and writes the §4 records. Import those modules instead of re-implementing them, and adapt the example for the matrix (§2) and Rasch (§6) steps.

**Checklist of silent mistakes** (each gives plausible but wrong numbers):
- Denominator is the whole suite: guard failures, empty answers and errors are zeros.
- One greedy call per cell; no retries, no best-of-n; the same topic and prompts for every model.
- Reader sees only the problem text, never the formula, and never a problem that failed the guard.
- Reuse each writer's problems across all readers; compare models only on the same panel.

## 1. Protocol

For a writer W, a reader R and a formula e from the suite D:

1. **Write.** `problem = W(writer_prompt(e, topic))`. `topic` is drawn at random from the domain's topic list (`prompts/*.md`) with a fixed seed, once per formula, and shared by all writers.
2. **Guard.** Reject the problem if it breaks the leakage rules (§3). A rejected problem counts as a failure.
3. **Read.** `answer = R(reader_prompt(problem, variables))`, where `variables` are the names occurring in `e`.
4. **Parse** the answer into a bare formula (§5).
5. **Judge.** Correct iff the parsed answer is *equivalent* to `e` (SymPy, §3).

Decoding: temperature 0, thinking/reasoning disabled, output limit sized for 2–3 sentences or one formula.
Shots: the paper's main matrix uses **0 writer exemplars and 3 reader exemplars**. Exemplars are the first N of the lists in `prompts/` (`reference/prompts.py` builds the exact strings).

## 2. Scores

With `Guard(·)` ∈ {0,1} and `1[·]` the equivalence check:

```
q[R][W] = (1/|D|) · Σ_e  Guard(W(e)) · 1[ R(W(e)) ≡ e ]
```

The denominator is the **whole suite**: guard failures, empty outputs and errors all count as zeros.

- **Writing quality** of W: column mean of `q[·][W]` (over readers).
- **Reading quality** of R: row mean of `q[R][·]` (over writers).
- **Self-communication**: diagonal `q[M][M]`.
- **Fault attribution** (optional): if no reader in the panel recovers `e` from `W(e)`, blame the writer; if some do and R fails, blame R.
- Report results per depth too; accuracy falls steeply with depth.

Use the same formulas, topics and prompts for every model, and the same panel of readers when comparing writers (and vice versa); averages over different panels are not comparable.

## 3. Oracle and guards

All in `reference/oracle.py` (functions `arithmetic_equivalent`, `logic_equivalent`, `arithmetic_guard`, `logic_guard`).

- **Arithmetic equivalence**: parse both strings with SymPy, uppercase letters as symbols, `^`→`**`; correct iff `simplify(a − b) == 0`. A parse error is a failure.
- **Logic equivalence**: strict recursive-descent parser (precedence `AND` > `OR`/`XOR` > `IMPLIES`; `NOT` prefix), then `simplify_logic(Equivalent(a, b)) == True`. A missing closing parenthesis or trailing tokens is a failure.
- **Arithmetic guard**: replace every `{X}` placeholder by `X`, then reject if any of these match: `[A-Z0-9]\s*[+*/]`, `[+*/]\s*[A-Z0-9]`, `\(\s*[A-Z]`, `[A-Z]\s*\)`. Minus is deliberately not checked (it appears in ordinary text). Also reject if a required `{X}` placeholder is missing, or if a 2–5 word n-gram repeats three times in a row (degenerate loops).
- **Logic guard**: reject if the problem contains the words `AND OR NOT XOR IMPLIES` (case-sensitive, whole word) or the symbols `→∧∨¬⊕⇒⊃`, or a missing proposition placeholder.

The guard forbids math *symbols*, not operation words: "twice as many" is allowed.

## 4. What to save

One JSON record per (reader, writer, formula):

```json
{"writer": "...", "reader": "...", "template": "( A + B ) * C", "depth": 3, "topic": "baking",
 "problem": "...", "guard_ok": true, "guard_reason": null,
 "raw_answer": "...", "parsed": "( A + B ) * C", "correct": true}
```

**Pitfalls.**

- **Empty answers.** If an API call fails after retries, record it as a failure with `raw_answer: ""`, and *count the empties per file* before analysing. Do not drop the row.
- **Cost.** A full matrix is N² cells × |D| reader calls. Cache each writer's problems (one writer pass) and reuse them for every reader. Hosted APIs rate-limit; keep concurrency modest and check for empties after each phase.
- **Prompt text is part of the benchmark.** Change a word and results stop being comparable.

## 5. Parsing the reader's output

Take the last non-empty line that looks like a formula (arithmetic: only `A–Z 0–9 + - * / ^ ( ) . `; logic: only `A–Z ( )`), strip a leading `Expression:`/`Formula:`/`Answer:`, strip LaTeX wrappers (`$`, `\(`, `\frac{a}{b}`→`(a)/(b)`, `\times`→`*`, `\wedge`→`AND`, …). If nothing looks like a formula, fall back to the last line. `oracle.parse_answer(response, logic=...)` implements this.

## 6. Rasch analysis (optional)

`reference/rasch.py` (`fit_full`, `fit_self`, `fit_anchored`). Model: `logit P(correct) = c + reader_i + writer_j − difficulty_e`, fitted on the per-formula guard-then-correct outcomes (a guard failure is a 0).

- Ridge logistic regression (C=10), **reference coding** (drop one level of each block so the design is full-rank), then centre each block to mean zero. Standard errors from the observed information, plus the ridge curvature, propagated through the centring.
- **Self-only fit** (diagonal cells only) identifies just `reader_i + writer_i`, not each term. Cheap, but gives no reading/writing split.
- **Anchored fit** (diagonal + one trusted anchor model's row and column) separates reading from writing for all other models at O(N) cells per added model instead of O(N²). The anchor's own point is not independent of the fit; reading estimates are less stable than writing estimates; models that read themselves unusually well look better as writers than they are.

## 7. Variants

- **Logic**: same protocol with `prompts/logic.md`; report the shot counts you use.
- **Lossless channel** (`prompts/structured.md`): replace the writer by a deterministic encoder. The reader's accuracy upper-bounds what any faithful word-problem encoding can reach.
