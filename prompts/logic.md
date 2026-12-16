# Propositional logic prompts

Text in `{braces}` is filled by the harness. Each prompt is a **single user message** (no separate system message).

## Writer

```text
Convert a logical formula into a short scenario.

Rules:
1. Set the scenario in the domain of: {domain}.
2. Use EXACTLY these proposition placeholders in curly braces: {variables}.
3. Each logical connective must correspond to a clear condition or relationship in the scenario.
4. Do NOT use logical symbols or words: AND, OR, NOT, XOR, IMPLIES, if-then, neither-nor, exclusive.
5. Keep it to 2-3 sentences.
6. Output ONLY the scenario.
```

`{variables}` = the formula's names as placeholders, comma-separated, e.g. `{P}, {Q}, {R}` (logic) or `{A}, {B}, {C}` (arithmetic). `{domain}` = the sampled topic.

With 0 exemplars the prompt is `system + "\n\n" + tail`; with N exemplars:

```text
<system>

Examples:
<first N writer exemplars, blank-line separated>

Now convert this formula:

<tail>
```

Tail:

```text
Formula: {formula}  [domain: {domain}]
Scenario:
```

### Writer exemplars (use the first N)

```text
Formula: ( {P} AND {Q} )  [domain: access control]
Scenario: A user can enter the secure area only when both their badge {P} is valid and their clearance {Q} is active.

Formula: ( {P} OR ( NOT {Q} ) )  [domain: eligibility criteria]
Scenario: An applicant qualifies for the scholarship when they hold citizenship {P}, or alternatively when residency requirement {Q} does not apply to them.

Formula: ( ( {P} AND {Q} ) IMPLIES {R} )  [domain: safety regulations]
Scenario: When equipment {P} is running and the temperature reading {Q} exceeds the threshold, the automatic shutdown protocol {R} activates.
```

## Reader

```text
You are given a scenario where some conditions are represented by proposition placeholders. Identify the logical formula that represents the conditions described.

Rules:
1. Use ONLY the proposition names listed and the connectives: AND, OR, NOT, IMPLIES, XOR.
2. Use parentheses to make the structure explicit.
3. Output ONLY the formula.
```

Prompt = `system`, then (if N>0) `\n\nExamples:\n<first N reader exemplars>`, then `\n\n` and the tail:

```text
Propositions: {names}

Scenario: {problem}

Formula:
```

`{names}` = sorted letters of the formula, e.g. `P, Q, R`.

### Reader exemplars (use the first N)

```text
Propositions: P, Q
Scenario: A user can enter the secure area only when both their badge {P} is valid and their clearance {Q} is active.
Formula: ( P AND Q )

Propositions: P, Q
Scenario: An applicant qualifies for the scholarship when they hold citizenship {P}, or alternatively when residency requirement {Q} does not apply to them.
Formula: ( P OR ( NOT Q ) )

Propositions: P, Q, R
Scenario: When equipment {P} is running and the temperature reading {Q} exceeds the threshold, the automatic shutdown protocol {R} activates.
Formula: ( ( P AND Q ) IMPLIES R )
```

## Topics

Sample one per formula with a fixed seed:

access control, eligibility criteria, safety regulations, game rules, medical protocols, legal requirements, scheduling constraints, insurance policies, hiring criteria, traffic rules, building codes, warranty conditions, loyalty programs, academic requirements, dietary restrictions, environmental regulations, parental controls, trade agreements, flight safety, competition rules.
