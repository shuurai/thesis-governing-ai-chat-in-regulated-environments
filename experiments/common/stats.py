"""Confidence intervals, as fixed in Chapter 3: bootstrap resampling, and an
exact upper bound (Clopper-Pearson) when no events are observed (the rule of
three is its approximation)."""
from __future__ import annotations

import numpy as np

B = 2000


def prop_ci(values, seed: int = 0, alpha: float = 0.05) -> tuple[float, float, float]:
    """Mean of a 0/1 array with a percentile bootstrap interval."""
    v = np.asarray(values, dtype=float)
    if v.size == 0:
        return float("nan"), float("nan"), float("nan")
    rng = np.random.default_rng(seed)
    boots = rng.choice(v, size=(B, v.size), replace=True).mean(axis=1)
    lo, hi = np.quantile(boots, [alpha / 2, 1 - alpha / 2])
    return float(v.mean()), float(lo), float(hi)


def ratio_ci(num, den, seed: int = 0, alpha: float = 0.05) -> tuple[float, float, float]:
    """Ratio of sums (e.g. unsafe accepted / accepted) with a bootstrap interval over items."""
    n, d = np.asarray(num, float), np.asarray(den, float)
    if d.sum() == 0:
        return float("nan"), float("nan"), float("nan")
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n.size, size=(B, n.size))
    ns, ds = n[idx].sum(axis=1), d[idx].sum(axis=1)
    r = np.where(ds > 0, ns / np.maximum(ds, 1), np.nan)
    lo, hi = np.nanquantile(r, [alpha / 2, 1 - alpha / 2])
    return float(n.sum() / d.sum()), float(lo), float(hi)


def zero_event_upper(n: int, alpha: float = 0.05) -> float:
    """Exact one-sided upper bound for a rate when 0 events are seen in n trials."""
    return 1 - alpha ** (1 / n) if n > 0 else 1.0


def diff_ci(a, b, seed: int = 0, alpha: float = 0.05) -> tuple[float, float, float]:
    """Difference of means of two paired 0/1 arrays (a - b), bootstrap over items."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, a.size, size=(B, a.size))
    d = a[idx].mean(axis=1) - b[idx].mean(axis=1)
    lo, hi = np.quantile(d, [alpha / 2, 1 - alpha / 2])
    return float(a.mean() - b.mean()), float(lo), float(hi)


def percentile(xs, q) -> float:
    return float(np.percentile(np.asarray(xs, float), q)) if len(xs) else float("nan")
