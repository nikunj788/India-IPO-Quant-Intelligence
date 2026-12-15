"""A causal Gaussian emission filter fitted by clustering plus transition counts."""

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment
from scipy.special import softmax
from sklearn.mixture import GaussianMixture
from sklearn.preprocessing import StandardScaler

STATES = ["Expansion", "Euphoria", "Equilibrium", "Contraction", "Recovery"]
PROBS = [f"R{i}" for i in range(5)]


def filter_states(emission, transition, prior):
    rows = []
    for ll in emission:
        prior = softmax(ll + np.log(np.maximum(prior, 1e-200)))
        rows.append(prior)
        prior = prior @ transition
    return np.array(rows)


def regimes(d):
    # One market state per observed closing date. Lagged issuance and returns only.
    x = (
        d.groupby("cut")[["prior_n", "prior_gain", "MMF", "vix", "nifty_5"]]
        .mean()
        .sort_index()
    )
    initial = x.index < "2023-01-01"
    if initial.sum() < 15:
        raise ValueError("insufficient initial regime history")
    x = x.fillna(x[initial].median()).fillna(0)
    z = StandardScaler().fit(x[initial]).transform(x)
    g = GaussianMixture(
        5, covariance_type="diag", reg_covar=0.08, n_init=6, random_state=17
    ).fit(z[initial])
    # Label permutation only. Templates describe signs, not decision boundaries.
    templates = np.array(
        [
            [1, 0.5, 1, -0.4, 0.4],
            [1, 2, 0.3, 0, 0.2],
            [0, 0, 0, 0, 0],
            [-1, -1, -1, 1, -1],
            [-1, -0.4, 0.5, 0.3, 1],
        ]
    )
    order = linear_sum_assignment(((templates[:, None] - g.means_[None]) ** 2).sum(-1))[
        1
    ]
    labels = g.predict(z[initial])
    A = np.ones((5, 5)) * 0.5
    np.add.at(A, (labels[:-1], labels[1:]), 1)
    A /= A.sum(axis=1, keepdims=True)
    ll = -0.5 * (
        ((z[:, None] - g.means_) ** 2 / g.covariances_) + np.log(g.covariances_)
    ).sum(-1)
    p = filter_states(ll, A, g.weights_)[:, order]
    result = pd.DataFrame(p, index=x.index, columns=PROBS)
    result["state"] = np.array(STATES)[p.argmax(axis=1)]
    result["gmm_state"] = np.array(STATES)[g.predict_proba(z)[:, order].argmax(axis=1)]
    return result, pd.DataFrame(A[order][:, order], index=STATES, columns=STATES)
