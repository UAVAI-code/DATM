"""Numerical reference profiles used by the frozen DATM scoring rule."""

from __future__ import annotations

import numpy as np


def sigmoid(values):
    """Stable sigmoid with the same bounded exponent as the research scorer."""
    values = np.asarray(values, dtype=float)
    return 1.0 / (1.0 + np.exp(-np.clip(values, -50.0, 50.0)))


def _vector(values, name):
    array = np.asarray(values, dtype=float)
    if array.ndim != 1 or len(array) < 2 or not np.isfinite(array).all():
        raise ValueError(f"{name} must contain at least two finite reference values.")
    return array


def fit_normality_profiles(quality_scores, structure_scores):
    """Summarize raw reference scores; fit only on the supplied reference data."""
    quality = _vector(quality_scores, "quality_scores")
    structure = _vector(structure_scores, "structure_scores")
    if quality.shape != structure.shape:
        raise ValueError("Quality and structure references must be image-aligned.")
    q01, q50 = np.quantile(quality, [.01, .50])
    h50, h80, h99 = np.quantile(structure, [.50, .80, .99])
    if not (q01 < q50 and h50 < h80 <= h99):
        raise ValueError("Reference score quantiles do not define positive widths.")
    return {
        "quality_lower": float(q01), "quality_median": float(q50),
        "structure_median": float(h50), "structure_boundary": float(h80),
        "structure_broad_boundary": float(h99),
    }


def normality_supports(quality_score, structure_score, profile):
    """Return quality, structural, and broad-boundary structural supports."""
    quality_width = .25 * max(profile["quality_median"] - profile["quality_lower"], 1e-12)
    structure_width = .75 * (profile["structure_boundary"] - profile["structure_median"])
    broad_width = .25 * max(profile["structure_broad_boundary"] - profile["structure_median"], 1e-12)
    if structure_width <= 0:
        raise ValueError("Structural calibration width must be positive.")
    quality = sigmoid((np.asarray(quality_score) - profile["quality_lower"]) / quality_width)
    structure = sigmoid((profile["structure_boundary"] - np.asarray(structure_score)) / structure_width)
    broad = sigmoid((profile["structure_broad_boundary"] - np.asarray(structure_score)) / broad_width)
    return quality, structure, broad


def fit_residual_profile(activity, tail_ratio):
    """Fit clean quantiles of pixel-residual activity and extreme-residual ratio."""
    activity = _vector(activity, "activity")
    tail_ratio = _vector(tail_ratio, "tail_ratio")
    if activity.shape != tail_ratio.shape:
        raise ValueError("Residual references must be image-aligned.")
    floor, median = np.quantile(activity, [.05, .50])
    high, ceiling = np.quantile(tail_ratio, [.90, .99])
    if not (floor < median and high < ceiling):
        raise ValueError("Degenerate residual reference quantiles.")
    return {
        "activity_floor": float(floor), "activity_median": float(median),
        "tail_boundary": float(high), "tail_ceiling": float(ceiling),
    }


def local_residual_risk(activity, tail_ratio, profile):
    low = np.clip((profile["activity_median"] - np.asarray(activity)) /
                  (profile["activity_median"] - profile["activity_floor"]), 0, 1)
    tail = np.clip((np.asarray(tail_ratio) - profile["tail_boundary"]) /
                   (profile["tail_ceiling"] - profile["tail_boundary"]), 0, 1)
    return (.30 * low + .70 * tail) ** 2


def fit_pair_profile(quality_support, broad_structure_support):
    """Fit the one-sided shortfall profile using supports from the same images."""
    quality = _vector(quality_support, "quality_support")
    structure = _vector(broad_structure_support, "broad_structure_support")
    if quality.shape != structure.shape:
        raise ValueError("Paired reference supports must have identical shapes.")
    if np.any((quality < 0) | (quality > 1) | (structure < 0) | (structure > 1)):
        raise ValueError("Reference supports must lie in [0, 1].")
    center = float(np.mean(quality - structure))
    shortfall = np.maximum(structure + center - quality, 0)
    low, high = np.quantile(shortfall, [.95, .99])
    if high <= low:
        raise ValueError("Degenerate paired shortfall profile.")
    return {
        "mean_q_minus_h": center, "p95_shortfall": float(low),
        "p99_shortfall": float(high), "n_reference": len(quality),
    }


def paired_shortfall_risk(quality, broad_structure, profile):
    shortfall = np.maximum(np.asarray(broad_structure) + profile["mean_q_minus_h"] -
                           np.asarray(quality), 0)
    return np.clip((shortfall - profile["p95_shortfall"]) /
                   (profile["p99_shortfall"] - profile["p95_shortfall"]), 0, 1)
