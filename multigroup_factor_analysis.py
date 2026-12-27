"""Two-group confirmatory factor analysis with equality constraints.

semopy cannot hold parameters equal across groups, so this fits the three standard
invariance models directly by maximum likelihood on the group means and covariances:

- configural: same factor structure, everything else free;
- metric: loadings equal across groups;
- scalar: loadings and intercepts equal, and the second group's factor means free.

Each factor is identified by its first item (loading 1). The first group's factor
means are 0, so the second group's are the latent change. Answers are treated as
continuous, as in the notebook's single-group CFAs.

Attributes:
    LEVELS: Invariance models, from least to most constrained.
    FLAT: Steepest slope of the chi-square that still counts as a minimum. The optimiser's
        own ``success`` flag isn't used, because it is often false at a good minimum, once
        rounding error stops it from going further.

"""

import warnings
from collections.abc import Sequence
from typing import NamedTuple

import numpy as np
import pandas as pd
from scipy.optimize import approx_fprime, minimize

LEVELS = ('configural', 'metric', 'scalar')
FLAT = 0.1


class Moments(NamedTuple):
    """Sample size, means and covariance matrix (dividing by n) of one group."""

    n: int
    mean: np.ndarray
    cov: np.ndarray


class Params(NamedTuple):
    """Model matrices, one entry per group."""

    loadings: list[np.ndarray]
    intercepts: list[np.ndarray]
    means: list[np.ndarray]
    factor_cov: list[np.ndarray]
    errors: list[np.ndarray]


def moments(answers: np.ndarray, weights: np.ndarray | None = None) -> Moments:
    """Return the (weighted) moments of a complete-case students x items array."""
    x = np.asarray(answers, dtype=float)
    w = np.ones(len(x)) if weights is None else np.asarray(weights, dtype=float)
    w = w / w.sum()
    mean = w @ x
    centred = x - mean
    return Moments(len(x), mean, centred.T @ (centred * w[:, None]))


def _unpack(theta: np.ndarray, factors: Sequence[int], level: str) -> Params:
    """Turn the flat parameter vector into model matrices."""
    p, k = len(factors), max(factors) + 1
    markers = [list(factors).index(f) for f in range(k)]
    others = [j for j in range(p) if j not in markers]
    parts = iter(theta)

    def take(count: int) -> np.ndarray:
        return np.array([next(parts) for _ in range(count)])

    def loading_matrix(free: np.ndarray) -> np.ndarray:
        matrix = np.zeros((p, k))
        matrix[markers, range(k)] = 1
        matrix[others, [factors[j] for j in others]] = free
        return matrix

    first = loading_matrix(take(len(others)))
    second = loading_matrix(take(len(others))) if level == 'configural' else first
    nu = take(p)
    if level == 'scalar':
        intercepts, means = [nu, nu], [np.zeros(k), take(k)]
    else:
        intercepts, means = [nu, take(p)], [np.zeros(k), np.zeros(k)]
    factor_cov, errors = [], []
    for _ in range(2):
        chol = np.zeros((k, k))
        chol[np.tril_indices(k)] = take(k * (k + 1) // 2)
        factor_cov.append(chol @ chol.T)
        errors.append(np.exp(take(p)))
    return Params([first, second], intercepts, means, factor_cov, errors)


def _start(groups: Sequence[Moments], factors: Sequence[int], level: str) -> np.ndarray:
    """Return starting values for the optimiser."""
    p, k = len(factors), max(factors) + 1
    start = [1.0] * ((p - k) * (2 if level == 'configural' else 1))
    start += list(groups[0].mean)
    start += [0.0] * k if level == 'scalar' else list(groups[1].mean)
    chol = [0.45 if i == j else 0.2 for i in range(k) for j in range(i + 1)]
    return np.array(start + 2 * (chol + [np.log(0.3)] * p))


def _chi2(
    theta: np.ndarray, groups: Sequence[Moments], factors: Sequence[int], level: str
) -> float:
    """Return the likelihood-ratio chi-square against the saturated model."""
    m = _unpack(theta, factors, level)
    total = 0.0
    for g, (n, mean, cov) in enumerate(groups):
        sigma = m.loadings[g] @ m.factor_cov[g] @ m.loadings[g].T + np.diag(m.errors[g])
        gap = mean - m.intercepts[g] - m.loadings[g] @ m.means[g]
        inverse = np.linalg.inv(sigma)
        total += n * (
            np.linalg.slogdet(sigma)[1]
            - np.linalg.slogdet(cov)[1]
            + np.trace(cov @ inverse)
            - len(mean)
            + gap @ inverse @ gap
        )
    return total


def fit(groups: Sequence[Moments], factors: Sequence[int], level: str) -> dict:
    """Fit one invariance model to two groups, and warn if the fit isn't at a minimum.

    Args:
        groups: Moments of the two groups; the first is the reference.
        factors: Factor index of each item, e.g. ``[0, 0, 1, 1, 1, 0]``.
        level: One of ``LEVELS``.

    Returns:
        Chi-square, degrees of freedom, CFI, RMSEA (multi-group version) and
        ``latent_change``: the second group's factor means in pooled factor SDs
        (scalar model only, otherwise ``None``).

    """
    args, theta = (groups, factors, level), _start(groups, factors, level)
    for method in ('BFGS', 'L-BFGS-B'):
        options = {'maxiter': 5000}
        theta = minimize(_chi2, theta, args=args, method=method, options=options).x
    slope = np.abs(approx_fprime(theta, _chi2, 1.5e-8, *args)).max()
    if not slope < FLAT:
        msg = f'The {level} model may not have converged (steepest slope {slope:.2g})'
        warnings.warn(msg, RuntimeWarning, stacklevel=2)
    chi2, p, n = _chi2(theta, *args), len(factors), sum(g.n for g in groups)
    df = p * (p + 3) - len(theta)
    base = sum(
        g.n * (np.log(np.diag(g.cov)).sum() - np.linalg.slogdet(g.cov)[1]) for g in groups
    )
    misfit = max(chi2 - df, 0)
    m = _unpack(theta, factors, level)
    pooled = sum(g.n * np.diag(c) for g, c in zip(groups, m.factor_cov, strict=True)) / n
    return {
        'chi2': chi2,
        'df': df,
        'CFI': 1 - misfit / max(base - p * (p - 1), misfit),
        'RMSEA': np.sqrt(2 * misfit / (df * n)),
        'latent_change': m.means[1] / np.sqrt(pooled) if level == 'scalar' else None,
    }


def invariance(groups: Sequence[Moments], factors: Sequence[int]) -> pd.DataFrame:
    """Fit all three models; return fit indices with the change in CFI and RMSEA."""
    table = pd.DataFrame({level: fit(groups, factors, level) for level in LEVELS}).T
    fits = table[['chi2', 'df', 'CFI', 'RMSEA']].astype(float)
    fits['dCFI'], fits['dRMSEA'] = fits['CFI'].diff(), fits['RMSEA'].diff()
    fits['latent_change'] = table['latent_change']
    return fits
