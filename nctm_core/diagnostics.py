"""Subjective opinions, ambiguity, and reference-adjusted contradiction."""

from __future__ import annotations

import numpy as np

PAIRS = ((0, 1), (0, 2), (1, 2))


def opinion_masses(supports):
    supports = np.asarray(supports, dtype=float)
    if not np.isfinite(supports).all() or np.any((supports < 0) | (supports > 1)):
        raise ValueError("Opinion supports must be finite and lie in [0, 1].")
    uncertainty = .05 + .30 * 4 * supports * (1 - supports)
    return (1 - uncertainty) * supports, (1 - uncertainty) * (1 - supports), uncertainty


def fit_conflict_profile(reference_supports):
    """Fit paired support-difference scales in distribution/quality/structure order."""
    values = np.asarray(reference_supports, dtype=float)
    if values.ndim != 2 or values.shape[1] != 3 or values.shape[0] < 2:
        raise ValueError("Expected an N-by-3 reference support array.")
    opinion_masses(values)
    pairs = []
    for left, right in PAIRS:
        difference = values[:, left] - values[:, right]
        center = float(np.mean(difference))
        scale = float(np.quantile(np.abs(difference - center), .95))
        if scale <= 0:
            raise ValueError("Degenerate reference support-difference scale.")
        pairs.append({"source_a": left, "source_b": right,
                      "mean_difference": center, "p95_absolute_deviation": scale})
    return {"n_reference": len(values), "pairs": pairs}


def compute_diagnostics(effective_supports, profile):
    supports = np.asarray(effective_supports, dtype=float)
    if supports.ndim != 2 or supports.shape[1] != 3:
        raise ValueError("Expected an N-by-3 effective support array.")
    belief, disbelief, uncertainty = opinion_masses(supports)
    pair_terms, raw_terms = [], []
    if len(profile["pairs"]) != 3:
        raise ValueError("Exactly three reference pair profiles are required.")
    for reference, (left, right) in zip(profile["pairs"], PAIRS):
        if (reference["source_a"], reference["source_b"]) != (left, right):
            raise ValueError("Conflict profile has a different source order.")
        scale = reference["p95_absolute_deviation"]
        if scale <= 0:
            raise ValueError("Conflict reference scales must be positive.")
        contradiction = belief[:, left] * disbelief[:, right] + disbelief[:, left] * belief[:, right]
        departure = np.abs(supports[:, left] - supports[:, right] - reference["mean_difference"])
        weight = np.clip(departure / scale, 0, 1)
        raw_terms.append(contradiction)
        pair_terms.append(contradiction * weight)
    return {
        "uncertainty": 3 / np.sum(1 / uncertainty, axis=1),
        "conflict": np.mean(pair_terms, axis=0),
        "uncalibrated_conflict": np.mean(raw_terms, axis=0),
    }
