#
# For licensing see accompanying LICENSE file.
# Copyright (C) 2026 Apple Inc. All Rights Reserved.
#

"""Reference oracle, parsers and leakage guards. Python 3.10+, needs sympy.

    python reference/oracle.py      # self-test
"""
import re
import string

import sympy
from sympy.logic.boolalg import And, Equivalent, Implies, Not, Or, Xor, simplify_logic
from sympy.parsing.sympy_parser import parse_expr

# ---------------------------------------------------------------- answers

def clean_latex(text: str, logic: bool = False) -> str:
    if "\\" not in text and "$" not in text:
        return text
    s = re.sub(r"\$+", "", text)
    s = re.sub(r"^\s*\\[\(\[]", "", s)
    s = re.sub(r"\\[\)\]]\s*$", "", s)
    if logic:
        for sym, w in {r"\neg": "NOT", r"\lnot": "NOT", r"\wedge": "AND", r"\land": "AND",
                       r"\vee": "OR", r"\lor": "OR", r"\implies": "IMPLIES",
                       r"\Rightarrow": "IMPLIES", r"\rightarrow": "IMPLIES",
                       r"\oplus": "XOR"}.items():
            s = s.replace(sym, f" {w} ")
        s = re.sub(r"\\(?:text|mathrm|operatorname)\{([^{}]*)\}", r"\1", s)
        s = re.sub(r"\\(?:left|right)\b\s*", "", s)
    else:
        s = re.sub(r"\\(?:left|right|text|mathrm|operatorname)\b\s*", "", s)
        for _ in range(5):
            s = re.sub(r"\\frac\{([^{}]*)\}\{([^{}]*)\}", r"(\1)/(\2)", s)
        s = s.replace("\\times", "*").replace("\\cdot", "*").replace("\\div", "/")
    s = re.sub(r"(?<!\\)[{}]", "", s)
    s = re.sub(r"\\[a-zA-Z]+", "", s)
    return re.sub(r"\s+", " ", s).strip()


def parse_answer(response: str, logic: bool = False) -> str:
    """Last line that looks like a formula, minus label prefixes and LaTeX."""
    lines = [l.strip() for l in response.strip().splitlines() if l.strip()]
    if not lines:
        return ""
    prefix = re.compile(r"^(?:expression|formula|answer|result|logic)\s*:\s*", re.I)
    shape = re.compile(r"^[A-Z() ]+$" if logic else r"^[A-Z0-9+\-*/^() .]+$")
    for line in reversed(lines):
        c = clean_latex(prefix.sub("", line).strip(), logic)
        if shape.match(c) and re.search(r"[A-Z]", c):
            return c
    return clean_latex(prefix.sub("", lines[-1]).strip(), logic)

# ---------------------------------------------------------------- arithmetic

_SYMS = {c: sympy.Symbol(c) for c in string.ascii_uppercase}


def arithmetic_equivalent(pred: str, truth: str) -> bool:
    try:
        a = parse_expr(pred.replace("^", "**"), local_dict=_SYMS)
        b = parse_expr(truth.replace("^", "**"), local_dict=_SYMS)
        return bool(sympy.simplify(a - b) == 0)
    except Exception:
        return False                      # unparseable = wrong


_ARITH_LEAK = [re.compile(p) for p in
               (r"[A-Z0-9]\s*[+*/]", r"[+*/]\s*[A-Z0-9]", r"\(\s*[A-Z]", r"[A-Z]\s*\)")]


def _repeats(text: str) -> bool:
    w = text.split()
    for n in range(2, 6):
        for i in range(len(w) - 3 * n + 1):
            if w[i:i + n] == w[i + n:i + 2 * n] == w[i + 2 * n:i + 3 * n]:
                return True
    return False


def arithmetic_guard(problem: str, variables: list[str]) -> tuple[bool, str | None]:
    masked = re.sub(r"\{[A-Z]\}", "X", problem)
    if any(p.search(masked) for p in _ARITH_LEAK):
        return False, "operator_leak"
    for v in variables:
        if f"{{{v}}}" not in problem:
            return False, f"missing_variable_{v}"
    if _repeats(problem):
        return False, "repetition_loop"
    return True, None

# ---------------------------------------------------------------- logic

def logic_to_sympy(text: str):
    """Strict parser: one complete formula, nothing else."""
    sym = {c: sympy.Symbol(c) for c in "PQRSTUVW"}
    binary = {"AND": And, "OR": Or, "IMPLIES": Implies, "XOR": Xor}
    prec = {"IMPLIES": 0, "OR": 1, "XOR": 1, "AND": 2}
    text = text.strip().removesuffix(".")
    if re.sub(r"[A-Z]+|\(|\)|\s", "", text):
        raise ValueError("unexpected characters")
    tok = re.findall(r"[A-Z]+|\(|\)", text)
    pos = [0]

    def atom():
        t = tok[pos[0]]
        if t == "(":
            pos[0] += 1
            inner = expr(0)
            if pos[0] >= len(tok) or tok[pos[0]] != ")":
                raise ValueError("missing closing parenthesis")
            pos[0] += 1
            return inner
        pos[0] += 1
        return Not(atom()) if t == "NOT" else sym[t]

    def expr(min_prec):
        left = atom()
        while pos[0] < len(tok) and tok[pos[0]] in prec and prec[tok[pos[0]]] >= min_prec:
            op = tok[pos[0]]
            pos[0] += 1
            left = binary[op](left, expr(prec[op] + 1))
        return left

    out = expr(0)
    if pos[0] != len(tok):
        raise ValueError("trailing tokens")
    return out


def logic_equivalent(pred: str, truth: str) -> bool:
    try:
        return simplify_logic(Equivalent(logic_to_sympy(pred), logic_to_sympy(truth))) == True  # noqa: E712
    except Exception:
        return False


def logic_guard(problem: str, variables: list[str]) -> tuple[bool, str | None]:
    masked = re.sub(r"\{[A-Z]\}", "X", problem)
    if re.search(r"\b(AND|OR|NOT|XOR|IMPLIES)\b", masked) or re.search(r"[→∧∨¬⊕⇒⊃]", masked):
        return False, "logic_operator_leak"
    for v in variables:
        if f"{{{v}}}" not in problem:
            return False, f"missing_variable_{v}"
    return True, None


if __name__ == "__main__":
    assert arithmetic_equivalent("A*(B+C)", "A * B + A * C")
    assert not arithmetic_equivalent("A + B", "A - B")
    assert not arithmetic_equivalent("A +", "A")
    assert parse_answer("Sure!\nExpression: ( A + B ) * C") == "( A + B ) * C"
    assert parse_answer(r"$\frac{A}{B}$") == "(A)/(B)"
    assert arithmetic_guard("Sold {A} apples and {B} pears.", ["A", "B"])[0]
    assert arithmetic_guard("Sold {A} + {B} apples.", ["A", "B"]) == (False, "operator_leak")
    assert arithmetic_guard("Sold {A} apples.", ["A", "B"]) == (False, "missing_variable_B")
    assert logic_equivalent("( Q AND P )", "( P AND Q )")
    assert logic_equivalent("( NOT ( P AND Q ) )", "( ( NOT P ) OR ( NOT Q ) )")
    assert not logic_equivalent("( P AND Q", "( P AND Q )")
    assert not logic_equivalent("( P AND Q ) extra", "( P AND Q )")
    assert logic_guard("If {P} then {Q}.", ["P", "Q"])[0]
    assert logic_guard("{P} AND {Q}", ["P", "Q"])[0] is False
    print("oracle ok")
