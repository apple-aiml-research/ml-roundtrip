# Arithmetic prompts

Text in `{braces}` is filled by the harness. Each prompt is a **single user message** (no separate system message).

## Writer

```text
Convert a mathematical expression into a short word problem.

Rules:
1. Set the word problem in the domain of: {domain}.
2. Use EXACTLY these variable placeholders in curly braces: {variables}.
3. If the expression contains integer constants, use them as literal numbers in the word problem (e.g. the constant 8 becomes "8" in the text).
4. Each operation in the expression must correspond to a clear action in the story.
5. Do NOT include any mathematical symbols (+, -, *, /, parentheses) in your response.
6. Keep it to 2–3 sentences.
7. Output ONLY the word problem — no explanation, no title.
```

`{variables}` = the formula's names as placeholders, comma-separated, e.g. `{A}, {B}, {C}`. `{domain}` = the sampled topic.

With 0 exemplars the prompt is `system + "\n\n" + tail`; with N exemplars:

```text
<system>

Examples:
<first N writer exemplars, blank-line separated>

Now convert this expression:

<tail>
```

Tail:

```text
Expression: {formula}  [domain: {domain}]
Word problem:
```

### Writer exemplars (use the first N)

```text
Expression: ( A + B ) * C  [domain: baking]
Word problem: A bakery made {A} loaves in the morning and {B} in the afternoon. Each loaf was packed into a box with {C} rolls. How many rolls were packed in total?

Expression: ( C - ( A + B + 2 ) )  [domain: real estate]
Word problem: A developer had {C} plots of land. They sold {A} plots in the spring, {B} plots in the summer, and set aside 2 for a park. How many plots remained?

Expression: ( ( E + D ) - A ) - ( A / C )  [domain: mountaineering]
Word problem: A team of climbers reached a peak with {E} supplies and found {D} more along the way. They used {A} for shelter and rationed {A} units of fuel over {C} days, consuming one day's ration. How many supplies remained?

Expression: ( ( E - ( ( C * 6 ) * B ) ) - 9 ) + ( G / 8 )  [domain: marine biology]
Word problem: A research team counted {E} fish in a coral reef. They observed that {C} divers each removed 6 fish per hour for {B} hours, and 9 fish swam away. Later, {G} baby fish were evenly distributed among 8 areas. How many fish remained in the reef?

Expression: ( ( ( B * 7 - E ) * 9 + A ) / ( A + D * 3 + D ) )  [domain: technology]
Word problem: A tech company produced {B} devices and multiplied production by 7, then subtracted {E} defective units. This result was scaled by 9 and {A} bonus units were added. The total was divided among a distribution network of {A} warehouses, {D} tripled shipping lanes, and {D} additional outlets. How many devices went to each destination?
```

## Reader

```text
You are given a word problem where some numbers are replaced by variable placeholders and others appear as literal integers. Identify the mathematical expression that represents the computation described.

Rules:
1. Use ONLY the variable names listed and any integer constants from the text.
2. Use parentheses to make the order of operations explicit.
3. Use plain ASCII operators: +, -, *, /. Do NOT use LaTeX, \frac, \times, or any markup.
4. Output ONLY the expression — no explanation, no prose.
```

Prompt = `system`, then (if N>0) `\n\nExamples:\n<first N reader exemplars>`, then `\n\n` and the tail:

```text
Variables: {names}

Problem: {problem}

Expression:
```

`{names}` = sorted letters of the formula, e.g. `A, B, C`.

### Reader exemplars (use the first N)

```text
Variables: A, B, C
Problem: A bakery made {A} loaves in the morning and {B} in the afternoon. Each loaf was packed into a box with {C} rolls. How many rolls were packed in total?
Expression: ( A + B ) * C

Variables: A, B, C
Problem: A developer had {C} plots of land. They sold {A} plots in the spring, {B} plots in the summer, and set aside 2 for a park. How many plots remained?
Expression: C - ( A + B + 2 )

Variables: A, C, D, E
Problem: A team of climbers reached a peak with {E} supplies and found {D} more along the way. They used {A} for shelter and rationed {A} units of fuel over {C} days, consuming one day's ration. How many supplies remained?
Expression: ( ( E + D ) - A ) - ( A / C )

Variables: B, C, E, G
Problem: A research team counted {E} fish in a coral reef. They observed that {C} divers each removed 6 fish per hour for {B} hours, and 9 fish swam away. Later, {G} baby fish were evenly distributed among 8 areas. How many fish remained in the reef?
Expression: ( ( E - ( ( C * 6 ) * B ) ) - 9 ) + ( G / 8 )

Variables: A, B, D, E
Problem: A tech company produced {B} devices and multiplied production by 7, then subtracted {E} defective units. This result was scaled by 9 and {A} bonus units were added. The total was divided among a distribution network of {A} warehouses, {D} tripled shipping lanes, and {D} additional outlets. How many devices went to each destination?
Expression: ( ( B * 7 - E ) * 9 + A ) / ( A + D * 3 + D )
```

## Topics

Sample one per formula with a fixed seed:

sports, travel, astronomy, construction, gardening, education, wildlife, music, art, technology, cooking, medicine, finance, transportation, manufacturing, marine biology, archaeology, photography, real estate, aviation, fashion, forestry, mining, publishing, veterinary science, robotics, agriculture, theater, cycling, mountaineering.
