#
# For licensing see accompanying LICENSE file.
# Copyright (C) 2026 Apple Inc. All Rights Reserved.
#

"""Regenerates data/arithmetic.json and data/logic.json exactly (same seed, same RNG call order).

    python reference/generate.py --depths 2 3 4 5 --out d25.json    # the first 1,790 formulas
    python reference/generate.py --depths 6 --out d6.json           # the last 660
    python reference/generate.py --check                            # compare both against data/

The paper's suite is the d2-5 run followed by the separate d6 run (each starts from seed 0).
Needs numpy. See data/GENERATION.md for the algorithm.
"""
import argparse
import json
import random
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

import numpy as np

VARS = list("ABCDEFGH")
OPS = ["+", "-", "*", "/"]
PREC = {"+": 1, "-": 1, "*": 2, "/": 2}


@lru_cache(None)
def skeletons(k):                     # all ordered binary trees with k internal nodes
    if k == 0:
        return ("leaf",),
    return tuple(("bin", l, r) for i in range(k) for l in skeletons(i) for r in skeletons(k - 1 - i))


@lru_cache(None)
def logic_skeletons(k):               # like skeletons(), plus NOT nodes (enumerated first)
    if k == 0:
        return ("leaf",),
    un = tuple(("un", c) for c in logic_skeletons(k - 1))
    bi = tuple(("bin", l, r) for i in range(k) for l in logic_skeletons(i) for r in logic_skeletons(k - 1 - i))
    return un + bi


def depth(t):
    if t[0] == "leaf":
        return 0
    return 1 + max(depth(c) for c in t[1:])


class Gen:
    def __init__(self, seed):
        self.rng = random.Random(seed)            # structure: ops, leaves
        self.np_rng = np.random.RandomState(seed)  # variable values

    def leaf(self):
        if self.rng.random() < 0.7:
            self.has_var = True
            return ("var", self.rng.choice(VARS))
        return ("const", str(self.rng.randint(1, 10)))

    def leaf_different(self, avoid):
        if self.rng.random() < 0.7:
            choices = [v for v in VARS if v != avoid]
            if choices:
                return ("var", self.rng.choice(choices))
        return ("const", str(self.rng.randint(1, 10)))

    def inst(self, sk, force):
        if sk[0] == "leaf":
            if force and not self.has_var:
                self.has_var = True
                return ("var", self.rng.choice(VARS))
            return self.leaf()
        op = self.rng.choice(OPS)
        left = self.inst(sk[1], force)
        right = self.inst(sk[2], force and not self.has_var)
        if op in "-/" and left[0] != "op" and right[0] != "op" and left[1] == right[1]:
            right = self.leaf_different(right[1])
        non_one = [c for c in range(1, 11) if c != 1]
        if right == ("const", "1") and op in "*/":
            right = ("const", str(self.rng.choice(non_one)))
        if left == ("const", "1") and op == "*":
            left = ("const", str(self.rng.choice(non_one)))
        return ("op", op, left, right)

    def values(self):
        return {v: float(self.np_rng.randint(-10, 11)) for v in VARS}


def to_str(n, root=True):             # minimal parentheses, left-associative, outer parens at root
    if n[0] != "op":
        return f"( {n[1]} )" if root else n[1]
    _, op, l, r = n
    p = PREC[op]
    ls = to_str(l, False)
    if l[0] == "op" and PREC[l[1]] < p:
        ls = f"( {ls} )"
    rs = to_str(r, False)
    if r[0] == "op" and (PREC[r[1]] < p or (PREC[r[1]] == p and op in "-/")):
        rs = f"( {rs} )"
    s = f"{ls} {op} {rs}"
    return f"( {s} )" if root else s


def sig4(x):                          # round to 4 significant digits; NaN/inf -> NaN
    x = float(x)
    if np.isnan(x) or np.isinf(x):
        return float("nan")
    if x == 0:
        return 0.0
    d = Decimal(str(x))
    return float(d.quantize(Decimal(f"1E{d.adjusted() - 3}")))


def evaluate(n, vals):                # every node's value is rounded to 4 significant digits
    if n[0] == "var":
        return sig4(vals[n[1]])
    if n[0] == "const":
        return sig4(float(n[1]))
    _, op, l, r = n
    a, b = evaluate(l, vals), evaluate(r, vals)
    if op == "/" and b == 0:
        return float("nan")
    return sig4({"+": a + b, "-": a - b, "*": a * b, "/": a / b if b else float("nan")}[op])


def generate(depths, seed=0, per_skel=5, cap=50):
    g, pick = Gen(seed), random.Random(seed)   # `pick` chooses which skeletons to keep
    out = []
    for k in range(2, 9):
        for d in depths:
            sks = [s for s in skeletons(k) if depth(s) == d]
            if not sks:
                continue
            idx = sorted(pick.sample(range(len(sks)), cap)) if len(sks) > cap else range(len(sks))
            for i in idx:
                made = attempts = 0
                while made < per_skel and attempts < per_skel * 50:
                    attempts += 1
                    g.has_var = False
                    tree = g.inst(sks[i], True)
                    vals = g.values()
                    res = evaluate(tree, vals)
                    if not np.isfinite(res):
                        for _ in range(5):
                            vals = g.values()
                            res = evaluate(tree, vals)
                            if np.isfinite(res):
                                break
                        if not np.isfinite(res):
                            continue
                    out.append({"template": to_str(tree), "variables": vals,
                                "expected_result": round(res, 4), "num_ops": k, "depth": d,
                                "op_type": "arithmetic", "skeleton_index": i})
                    made += 1
    return out


def generate_logic(depths=(2, 3, 4, 5), seed=0, per_skel=5, cap=30):
    rng = random.Random(seed)         # one stream for everything
    pv = list("PQRSTUVW")

    def inst(sk, used):
        if sk[0] == "leaf":
            v = rng.choice(pv)
            used.add(v)
            return v
        if sk[0] == "un":
            op = rng.choice(["NOT"])
            return f"( {op} {inst(sk[1], used)} )"
        op = rng.choice(["AND", "OR", "IMPLIES", "XOR"])
        l = inst(sk[1], used)
        return f"( {l} {op} {inst(sk[2], used)} )"

    out = []
    for k in range(2, 9):
        for d in depths:
            sks = [s for s in logic_skeletons(k) if depth(s) == d][:cap]   # first `cap`, no sampling
            for sk in sks:
                for _ in range(per_skel):
                    used = set()
                    t = inst(sk, used)
                    if len(used) >= 2:                                    # else drop (no retry)
                        out.append({"template": t, "depth": d, "num_ops": k, "op_type": "logic"})
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--depths", type=int, nargs="+", default=[2, 3, 4, 5])
    ap.add_argument("--out", type=Path)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.check:
        ref = json.load(open(Path(__file__).parent.parent / "data" / "arithmetic.json"))["expressions"]
        mine = generate([2, 3, 4, 5]) + generate([6])
        print("arithmetic:", "identical" if mine == ref else "MISMATCH")
        ref = json.load(open(Path(__file__).parent.parent / "data" / "logic.json"))["expressions"]
        print("logic:", "identical" if generate_logic() == ref else "MISMATCH")
    else:
        json.dump({"expressions": generate(a.depths)}, open(a.out, "w"), indent=2)
