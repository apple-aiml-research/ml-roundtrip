#
# For licensing see accompanying LICENSE file.
# Copyright (C) 2026 Apple Inc. All Rights Reserved.
#

"""Prompt builders for the round-trip protocol (text identical to prompts/*.md).

    build_writer_prompt("arithmetic", "( A + B ) * C", "baking", shots=0)
    build_reader_prompt("arithmetic", problem, ["A", "B", "C"], shots=3)

Every prompt is ONE user message. Python 3.10+, no dependencies.
"""
import random
import re

ARITH_WRITER_SYSTEM = ('Convert a mathematical expression into a short word problem.\n'
 '\n'
 'Rules:\n'
 '1. Set the word problem in the domain of: {domain}.\n'
 '2. Use EXACTLY these variable placeholders in curly braces: {variables}.\n'
 '3. If the expression contains integer constants, use them as literal numbers in the word '
 'problem (e.g. the constant 8 becomes "8" in the text).\n'
 '4. Each operation in the expression must correspond to a clear action in the story.\n'
 '5. Do NOT include any mathematical symbols (+, -, *, /, parentheses) in your response.\n'
 '6. Keep it to 2–3 sentences.\n'
 '7. Output ONLY the word problem — no explanation, no title.')

ARITH_READER_SYSTEM = ('You are given a word problem where some numbers are replaced by variable placeholders and '
 'others appear as literal integers. Identify the mathematical expression that represents the '
 'computation described.\n'
 '\n'
 'Rules:\n'
 '1. Use ONLY the variable names listed and any integer constants from the text.\n'
 '2. Use parentheses to make the order of operations explicit.\n'
 '3. Use plain ASCII operators: +, -, *, /. Do NOT use LaTeX, \\frac, \\times, or any markup.\n'
 '4. Output ONLY the expression — no explanation, no prose.')

ARITH_WRITER_EXAMPLES = ['Expression: ( A + B ) * C  [domain: baking]\n'
 'Word problem: A bakery made {A} loaves in the morning and {B} in the afternoon. Each loaf '
 'was packed into a box with {C} rolls. How many rolls were packed in total?',
 'Expression: ( C - ( A + B + 2 ) )  [domain: real estate]\n'
 'Word problem: A developer had {C} plots of land. They sold {A} plots in the spring, {B} '
 'plots in the summer, and set aside 2 for a park. How many plots remained?',
 'Expression: ( ( E + D ) - A ) - ( A / C )  [domain: mountaineering]\n'
 'Word problem: A team of climbers reached a peak with {E} supplies and found {D} more along '
 'the way. They used {A} for shelter and rationed {A} units of fuel over {C} days, consuming '
 "one day's ration. How many supplies remained?",
 'Expression: ( ( E - ( ( C * 6 ) * B ) ) - 9 ) + ( G / 8 )  [domain: marine biology]\n'
 'Word problem: A research team counted {E} fish in a coral reef. They observed that {C} '
 'divers each removed 6 fish per hour for {B} hours, and 9 fish swam away. Later, {G} baby '
 'fish were evenly distributed among 8 areas. How many fish remained in the reef?',
 'Expression: ( ( ( B * 7 - E ) * 9 + A ) / ( A + D * 3 + D ) )  [domain: technology]\n'
 'Word problem: A tech company produced {B} devices and multiplied production by 7, then '
 'subtracted {E} defective units. This result was scaled by 9 and {A} bonus units were added. '
 'The total was divided among a distribution network of {A} warehouses, {D} tripled shipping '
 'lanes, and {D} additional outlets. How many devices went to each destination?']

ARITH_READER_EXAMPLES = ['Variables: A, B, C\n'
 'Problem: A bakery made {A} loaves in the morning and {B} in the afternoon. Each loaf was '
 'packed into a box with {C} rolls. How many rolls were packed in total?\n'
 'Expression: ( A + B ) * C',
 'Variables: A, B, C\n'
 'Problem: A developer had {C} plots of land. They sold {A} plots in the spring, {B} plots in '
 'the summer, and set aside 2 for a park. How many plots remained?\n'
 'Expression: C - ( A + B + 2 )',
 'Variables: A, C, D, E\n'
 'Problem: A team of climbers reached a peak with {E} supplies and found {D} more along the '
 'way. They used {A} for shelter and rationed {A} units of fuel over {C} days, consuming one '
 "day's ration. How many supplies remained?\n"
 'Expression: ( ( E + D ) - A ) - ( A / C )',
 'Variables: B, C, E, G\n'
 'Problem: A research team counted {E} fish in a coral reef. They observed that {C} divers '
 'each removed 6 fish per hour for {B} hours, and 9 fish swam away. Later, {G} baby fish were '
 'evenly distributed among 8 areas. How many fish remained in the reef?\n'
 'Expression: ( ( E - ( ( C * 6 ) * B ) ) - 9 ) + ( G / 8 )',
 'Variables: A, B, D, E\n'
 'Problem: A tech company produced {B} devices and multiplied production by 7, then subtracted '
 '{E} defective units. This result was scaled by 9 and {A} bonus units were added. The total '
 'was divided among a distribution network of {A} warehouses, {D} tripled shipping lanes, and '
 '{D} additional outlets. How many devices went to each destination?\n'
 'Expression: ( ( B * 7 - E ) * 9 + A ) / ( A + D * 3 + D )']

ARITH_TOPICS = ['sports',
 'travel',
 'astronomy',
 'construction',
 'gardening',
 'education',
 'wildlife',
 'music',
 'art',
 'technology',
 'cooking',
 'medicine',
 'finance',
 'transportation',
 'manufacturing',
 'marine biology',
 'archaeology',
 'photography',
 'real estate',
 'aviation',
 'fashion',
 'forestry',
 'mining',
 'publishing',
 'veterinary science',
 'robotics',
 'agriculture',
 'theater',
 'cycling',
 'mountaineering']

LOGIC_WRITER_SYSTEM = ('Convert a logical formula into a short scenario.\n'
 '\n'
 'Rules:\n'
 '1. Set the scenario in the domain of: {domain}.\n'
 '2. Use EXACTLY these proposition placeholders in curly braces: {variables}.\n'
 '3. Each logical connective must correspond to a clear condition or relationship in the '
 'scenario.\n'
 '4. Do NOT use logical symbols or words: AND, OR, NOT, XOR, IMPLIES, if-then, neither-nor, '
 'exclusive.\n'
 '5. Keep it to 2-3 sentences.\n'
 '6. Output ONLY the scenario.')

LOGIC_READER_SYSTEM = ('You are given a scenario where some conditions are represented by proposition placeholders. '
 'Identify the logical formula that represents the conditions described.\n'
 '\n'
 'Rules:\n'
 '1. Use ONLY the proposition names listed and the connectives: AND, OR, NOT, IMPLIES, XOR.\n'
 '2. Use parentheses to make the structure explicit.\n'
 '3. Output ONLY the formula.')

LOGIC_WRITER_EXAMPLES = ['Formula: ( {P} AND {Q} )  [domain: access control]\n'
 'Scenario: A user can enter the secure area only when both their badge {P} is valid and their '
 'clearance {Q} is active.',
 'Formula: ( {P} OR ( NOT {Q} ) )  [domain: eligibility criteria]\n'
 'Scenario: An applicant qualifies for the scholarship when they hold citizenship {P}, or '
 'alternatively when residency requirement {Q} does not apply to them.',
 'Formula: ( ( {P} AND {Q} ) IMPLIES {R} )  [domain: safety regulations]\n'
 'Scenario: When equipment {P} is running and the temperature reading {Q} exceeds the '
 'threshold, the automatic shutdown protocol {R} activates.']

LOGIC_READER_EXAMPLES = ['Propositions: P, Q\n'
 'Scenario: A user can enter the secure area only when both their badge {P} is valid and their '
 'clearance {Q} is active.\n'
 'Formula: ( P AND Q )',
 'Propositions: P, Q\n'
 'Scenario: An applicant qualifies for the scholarship when they hold citizenship {P}, or '
 'alternatively when residency requirement {Q} does not apply to them.\n'
 'Formula: ( P OR ( NOT Q ) )',
 'Propositions: P, Q, R\n'
 'Scenario: When equipment {P} is running and the temperature reading {Q} exceeds the '
 'threshold, the automatic shutdown protocol {R} activates.\n'
 'Formula: ( ( P AND Q ) IMPLIES R )']

LOGIC_TOPICS = ['access control',
 'eligibility criteria',
 'safety regulations',
 'game rules',
 'medical protocols',
 'legal requirements',
 'scheduling constraints',
 'insurance policies',
 'hiring criteria',
 'traffic rules',
 'building codes',
 'warranty conditions',
 'loyalty programs',
 'academic requirements',
 'dietary restrictions',
 'environmental regulations',
 'parental controls',
 'trade agreements',
 'flight safety',
 'competition rules']

_DOMAINS = {
    # name: (writer system, writer examples, reader system, reader examples, topics,
    #        formula label, output label, "convert this ..." noun, reader header, reader label)
    "arithmetic": (ARITH_WRITER_SYSTEM, ARITH_WRITER_EXAMPLES, ARITH_READER_SYSTEM,
                   ARITH_READER_EXAMPLES, ARITH_TOPICS, "Expression", "Word problem",
                   "expression", "Variables", "Problem", "Expression"),
    "logic": (LOGIC_WRITER_SYSTEM, LOGIC_WRITER_EXAMPLES, LOGIC_READER_SYSTEM,
              LOGIC_READER_EXAMPLES, LOGIC_TOPICS, "Formula", "Scenario",
              "formula", "Propositions", "Scenario", "Formula"),
}
_OP_WORDS = {"AND", "OR", "NOT", "XOR", "IMPLIES"}


def topics(domain: str) -> list[str]:
    return _DOMAINS[domain][4]


def sample_topics(domain: str, n: int, seed: int = 0) -> list[str]:
    """One topic per formula, fixed seed, shared by all writers."""
    rng = random.Random(seed)
    return [rng.choice(topics(domain)) for _ in range(n)]


def variables(domain: str, formula: str) -> list[str]:
    """Sorted single-letter names in the formula (connective words excluded)."""
    return sorted(set(re.findall(r"\b([A-Z])\b", formula)) - _OP_WORDS)


def build_writer_prompt(domain: str, formula: str, topic: str, shots: int = 0) -> str:
    wsys, wex, _, _, _, flabel, olabel, noun, *_ = _DOMAINS[domain]
    system = wsys.format(variables=", ".join(f"{{{v}}}" for v in variables(domain, formula)),
                         domain=topic)
    tail = f"{flabel}: {formula}  [domain: {topic}]\n{olabel}:"
    if shots > 0:
        examples = "\n\n".join(wex[:shots])
        return f"{system}\n\nExamples:\n{examples}\n\nNow convert this {noun}:\n\n{tail}"
    return f"{system}\n\n{tail}"


def build_reader_prompt(domain: str, problem: str, names: list[str], shots: int = 3) -> str:
    _, _, rsys, rex, _, _, _, _, hdr, plabel, rlabel = _DOMAINS[domain]
    tail = f"{hdr}: {', '.join(names)}\n\n{plabel}: {problem}\n\n{rlabel}:"
    if shots > 0:
        return f"{rsys}\n\nExamples:\n" + "\n\n".join(rex[:shots]) + f"\n\n{tail}"
    return f"{rsys}\n\n{tail}"
