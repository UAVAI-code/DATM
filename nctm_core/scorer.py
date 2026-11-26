"""Frozen current NCTM rule, starting from pre-extracted image evidence.

No image labels, corruption identities, detector outputs, or neural models are
inputs to this numerical core. CSV identifiers and descriptions are metadata.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

import numpy as np

from .calibration import local_residual_risk, normality_supports, paired_shortfall_risk, sigmoid
from .diagnostics import compute_diagnostics, opinion_masses

INPUT_FIELDS = (
    "distribution_percentile", "quality_score", "structure_score",
    "residual_activity", "residual_tail_ratio", "line_excess_risk",
    "optical_excess_risk", "sparse_excess_risk", "diagnostic_max_risk",
)
UNIT_FIELDS = tuple(name for name in INPUT_FIELDS if name not in ("quality_score", "structure_score"))


def _harmonic(left, right):
    return 2 / (1 / np.maximum(left, 1e-12) + 1 / np.maximum(right, 1e-12))


class NCTMScorer:
    """Evaluate the released reference calibration and dependence-aware rule."""

    def __init__(self, profile):
        self.profile = copy.deepcopy(profile)
        if self.profile.get("schema_version") != 1:
            raise ValueError("Unsupported NCTM reference-profile schema.")
        for key in ("calibration", "residual", "paired_quality_structure", "conflict", "parameters"):
            if key not in self.profile:
                raise ValueError(f"Missing reference section: {key}")
        p = self.profile["parameters"]
        unit_parameters = ("distribution_penalty", "local_penalty", "optical_penalty", "paired_strength",
                           "line_strength", "line_cap_penalty", "sparse_penalty", "base_lift",
                           "base_support_threshold", "base_conflict_threshold", "base_diagnostic_threshold")
        if any(not 0 <= float(p[key]) <= 1 for key in unit_parameters):
            raise ValueError("Penalty and gate parameters must lie in [0, 1].")
        if not 0 < p["distribution_tail_start"] < 1:
            raise ValueError("Distribution tail start must lie strictly in (0, 1).")
        if any(p[key] <= 0 for key in ("quality_exponent", "consensus_power", "base_gate_softness", "haar_gate_width")):
            raise ValueError("Powers and gate widths must be positive.")
        r = self.profile["residual"]
        if not (r["activity_floor"] < r["activity_median"] and r["tail_boundary"] < r["tail_ceiling"]):
            raise ValueError("Residual reference ranges must be positive.")
        pair = self.profile["paired_quality_structure"]
        if pair["p99_shortfall"] <= pair["p95_shortfall"]:
            raise ValueError("Paired shortfall reference range must be positive.")

    @classmethod
    def from_file(cls, filename):
        return cls(json.loads(Path(filename).read_text(encoding="utf-8")))

    def score_row(self, row):
        return self.score_rows([row])[0]

    def score_rows(self, rows):
        rows = list(rows)
        if not rows:
            raise ValueError("Provide at least one image-evidence record.")
        values = {}
        for name in INPUT_FIELDS:
            try:
                if any(isinstance(row[name], bool) for row in rows):
                    raise ValueError("Boolean values are not image evidence.")
                value = np.asarray([float(row[name]) for row in rows], dtype=float)
            except (KeyError, TypeError, ValueError) as error:
                raise ValueError(f"Missing or invalid evidence column: {name}") from error
            if not np.isfinite(value).all():
                raise ValueError(f"Evidence column must be finite: {name}")
            if name in UNIT_FIELDS and np.any((value < 0) | (value > 1)):
                raise ValueError(f"Evidence column must lie in [0, 1]: {name}")
            values[name] = value

        p = self.profile["parameters"]
        quality, structure, broad = normality_supports(values["quality_score"], values["structure_score"],
                                                       self.profile["calibration"])
        distribution_risk = np.clip((values["distribution_percentile"] - p["distribution_tail_start"]) /
                                     (1 - p["distribution_tail_start"]), 0, 1)

        # Initial quality/structure support and its consistency gate.
        raw_support = np.column_stack((quality, structure))
        belief, disbelief, _ = opinion_masses(raw_support)
        contradiction = belief[:, 0] * disbelief[:, 1] + disbelief[:, 0] * belief[:, 1]
        softness = p["base_gate_softness"]
        base_gate = (sigmoid((np.minimum(quality, structure) - p["base_support_threshold"]) / softness) *
                     sigmoid((p["base_conflict_threshold"] - contradiction) / softness) *
                     sigmoid((p["base_diagnostic_threshold"] - values["diagnostic_max_risk"]) / softness))
        harmonic = _harmonic(quality, structure)
        lifted = harmonic + p["base_lift"] * base_gate * (1 - harmonic)
        corrected_structure = np.clip(structure + p["line_strength"] * values["line_excess_risk"] *
                                       np.maximum(quality - structure, 0), 0, 1)
        base = np.clip(lifted + _harmonic(quality, corrected_structure) - harmonic, 0, 1)
        base = np.minimum(base, np.minimum(quality, corrected_structure) + p["support_margin"])
        base = np.minimum(base, 1 - p["line_cap_penalty"] * values["line_excess_risk"])
        base *= quality ** p["quality_exponent"]
        base *= 1 - p["sparse_penalty"] * values["sparse_excess_risk"]

        # Preserve local residual abnormalities under favorable Haar support.
        residual_risk = local_residual_risk(values["residual_activity"], values["residual_tail_ratio"],
                                             self.profile["residual"])
        haar_gate = np.clip((structure - p["haar_gate_start"]) / p["haar_gate_width"], 0, 1)
        local_factor = 1 - p["local_penalty"] * residual_risk * haar_gate
        distribution_factor = 1 - p["distribution_penalty"] * distribution_risk
        optical_factor = 1 - p["optical_penalty"] * values["optical_excess_risk"]

        # Broader consensus is followed by all four one-sided constraints.
        consensus = (quality * broad) ** p["consensus_power"] * (1 - distribution_risk)
        paired_risk = paired_shortfall_risk(quality, broad, self.profile["paired_quality_structure"])
        paired_factor = 1 - p["paired_strength"] * paired_risk
        before_pair = (base + consensus * (1 - base)) * distribution_factor * local_factor * optical_factor
        trust = np.clip(before_pair * paired_factor, 0, 1)
        upper_bound = distribution_factor * local_factor * optical_factor * paired_factor

        effective = np.column_stack((1 - distribution_risk, quality, structure * local_factor))
        diagnostic = compute_diagnostics(effective, self.profile["conflict"])
        columns = {
            "trust": trust, **diagnostic,
            "support_distribution": effective[:, 0], "support_quality": quality,
            "support_structure": effective[:, 2], "structure_body_support": structure,
            "structure_broad_support": broad, "base_score": base,
            "initial_consistency_gate": base_gate, "consensus_gate": consensus,
            "distribution_risk": distribution_risk, "local_residual_risk": residual_risk,
            "paired_shortfall_risk": paired_risk,
            "factor_distribution": distribution_factor, "factor_local_structure": local_factor,
            "factor_optical_path": optical_factor, "factor_paired": paired_factor,
            "trust_before_pair": before_pair, "trust_upper_bound": upper_bound,
        }
        if any(not np.isfinite(column).all() for column in columns.values()):
            raise ValueError("Non-finite score; check reference parameters.")
        if np.any(trust > upper_bound + 1e-12):
            raise ArithmeticError("Anomaly upper-bound check failed.")
        return [{name: float(column[i]) for name, column in columns.items()} for i in range(len(rows))]
