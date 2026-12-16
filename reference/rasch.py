#
# For licensing see accompanying LICENSE file.
# Copyright (C) 2026 Apple Inc. All Rights Reserved.
#

"""Rasch fit for round-trip outcomes.  needs numpy, scipy, scikit-learn.

    logit P(correct) = c + reader[i] + writer[j] - difficulty[e]

rows: int array (n, 4) of [reader, writer, formula, correct] (0/1); a guard failure is a 0.
    python reference/rasch.py       # self-test on synthetic data
"""
import numpy as np
from scipy import sparse
from sklearn.linear_model import LogisticRegression


def _fit(blocks, y, C=10.0):
    """blocks: list of (index array, n_levels). Ridge logistic regression with
    reference coding (last level of each block dropped), coefficients centred per block,
    SEs from the observed information (+ ridge curvature) propagated through the centring."""
    n = len(y)
    sizes = [k - 1 for _, k in blocks]
    starts = np.concatenate([[0], np.cumsum(sizes)])
    r, c = [], []
    for (idx, k), s in zip(blocks, starts):
        keep = idx < k - 1
        r.append(np.nonzero(keep)[0]); c.append(s + idx[keep])
    X = sparse.csr_matrix((np.ones(sum(map(len, r))), (np.concatenate(r), np.concatenate(c))),
                          shape=(n, starts[-1]))
    clf = LogisticRegression(C=C, max_iter=3000).fit(X, y)
    p = clf.predict_proba(X)[:, 1]
    Xa = sparse.hstack([X, sparse.csr_matrix(np.ones((n, 1)))], format="csr")
    info = (Xa.T @ Xa.multiply((p * (1 - p))[:, None])).toarray()
    info[np.diag_indices_from(info)] += 1.0 / C
    cov = np.linalg.inv(info)
    out = []
    for (_, k), s in zip(blocks, starts):
        raw = np.append(clf.coef_[0][s:s + k - 1], 0.0)
        est = raw - raw.mean()
        se = np.empty(k)
        for i in range(k):
            v = np.zeros(cov.shape[0])
            v[s:s + k - 1] -= 1.0 / k
            if i < k - 1:
                v[s + i] += 1.0
            se[i] = np.sqrt(max(v @ cov @ v, 0.0))
        out.append((est, se))
    return float(clf.intercept_[0]), out


def fit_full(rows, n_models, n_formulas, C=10.0):
    """Reader skill, writer skill, formula difficulty (positive = harder). Needs the full matrix."""
    rd, wr, fm, y = rows.T
    c, ((th, th_se), (be, be_se), (ga, _)) = _fit(
        [(rd, n_models), (wr, n_models), (fm, n_formulas)], y, C)
    return dict(c=c, reader=th, reader_se=th_se, writer=be, writer_se=be_se, difficulty=-ga)


def fit_self(rows, n_models, n_formulas, C=10.0):
    """Diagonal cells only (reader == writer). Identifies only reader+writer per model
    ('self skill'), not the split. Far cheaper: N cells instead of N^2."""
    d = rows[rows[:, 0] == rows[:, 1]]
    c, ((s, s_se), (g, _)) = _fit([(d[:, 0], n_models), (d[:, 2], n_formulas)], d[:, 3], C)
    return dict(c=c, self_skill=s, self_se=s_se, difficulty=-g)


def fit_anchored(rows, n_models, n_formulas, anchor, C=10.0):
    """Diagonal + the anchor's row (anchor reads everyone) and column (everyone reads the anchor).
    Separates reading from writing at O(N) cells per added model. Caveats: the anchor's own
    estimates are not independent of the fit, reading is less stable than writing, and models
    that read themselves unusually well look like better writers than they are."""
    m = (rows[:, 0] == rows[:, 1]) | (rows[:, 0] == anchor) | (rows[:, 1] == anchor)
    return fit_full(rows[m], n_models, n_formulas, C)


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    N, F = 6, 300
    rd, wr, df = rng.normal(0, 1, N), rng.normal(0, 1.5, N), rng.normal(0, 1, F)
    rows = []
    for i in range(N):
        for j in range(N):
            p = 1 / (1 + np.exp(-(-1 + rd[i] + wr[j] - df)))
            rows += [[i, j, f, int(rng.random() < p[f])] for f in range(F)]
    rows = np.array(rows)
    full = fit_full(rows, N, F)
    print("reader corr", np.corrcoef(full["reader"], rd)[0, 1].round(2),
          "writer corr", np.corrcoef(full["writer"], wr)[0, 1].round(2))
    selfs = fit_self(rows, N, F)
    print("self corr", np.corrcoef(selfs["self_skill"], rd + wr)[0, 1].round(2))
    anc = fit_anchored(rows, N, F, anchor=0)
    print("anchored writer corr", np.corrcoef(anc["writer"], wr)[0, 1].round(2))
