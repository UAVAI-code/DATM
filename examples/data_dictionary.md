# Numerical evidence and score definitions

Each row in `evidence.csv` describes one observed image. Numeric evidence columns are read by `NCTMScorer`. Other columns identify the examples.

## Input measurements

| Field | Meaning and direction | Range |
|---|---|---|
| `distribution_percentile` | Percentile of the frozen distributional anomaly measure against its reference distribution. Larger values indicate stronger departure. | `[0, 1]` |
| `quality_score` | TOPIQ perceptual quality measurement before normality calibration. Larger values indicate better estimated quality. | Finite real |
| `structure_score` | Adaptive Haar structural anomaly measurement before normality calibration. Larger values indicate stronger departure. | Finite real |
| `residual_activity` | Proportion of pixels with active high-frequency residuals, as measured by the frozen residual extractor. | `[0, 1]` |
| `residual_tail_ratio` | Proportion of extreme residuals relative to active residuals. | `[0, 1]` |
| `line_excess_risk` | Reference-calibrated excess line anomaly. Used for line-conditioned structural correction and its cap. | `[0, 1]` |
| `optical_excess_risk` | Reference-calibrated excess optical path anomaly. Supplies a one-sided factor on Trust. | `[0, 1]` |
| `sparse_excess_risk` | Reference-calibrated excess sparse anomaly. Modulates the initial base score. | `[0, 1]` |
| `diagnostic_max_risk` | Maximum calibrated excess risk over the fourteen diagnostic families listed below. Controls the initial consistency gate. | `[0, 1]` |

The fourteen diagnostic families are refractive, occlusion, lens blob, ring lens, multiscale lens, optical path, pixelation, JPEG, sparse, line, exposure, luminance, visibility correction, and rain streak correction. In the bundled examples, `diagnostic_max_risk` is computed from their already calibrated excess risks.

The core receives these measurements after extraction. An arbitrary detector confidence or image quality estimate cannot replace a differently defined input field. A compatible upstream extractor and calibration are needed for new image evidence.

## Reference summary

The JSON summary contains five sections:

- `calibration`: quality lower-tail and median quantiles, structural median, 80th percentile, and 99th percentile.
- `residual`: activity 5th/50th and residual-tail 90th/99th percentiles.
- `paired_quality_structure`: mean quality-minus-broad-structure support, and 95th/99th percentiles of the one-sided quality shortfall.
- `conflict`: reference mean support difference and 95th percentile absolute deviation for each evidence pair.
- `parameters`: fixed weights, gate settings, and powers for the current scoring rule.

The first four sections summarize fitted reference statistics. The last section contains fusion settings. Both are required to reproduce the current scores.

## Output measurements

| Output | Interpretation |
|---|---|
| `trust` | Final scalar support for observation reliability after joint support and anomaly constraints. |
| `uncertainty` | Harmonic mean of opinion uncertainty over the three effective supports. |
| `conflict` | Mean pairwise contradiction after reference-difference weighting. |
| `uncalibrated_conflict` | Mean pairwise contradiction before that weighting. |
| `support_distribution` | Distributional support after the percentile-tail mapping. |
| `support_quality` | Calibrated quality support. |
| `support_structure` | Structural body support multiplied by the local residual factor. |
| `structure_body_support` | Structural support using the 80th percentile calibration boundary. |
| `structure_broad_support` | Structural support using the 99th percentile boundary for broader consensus and pairing. |
| `base_score` | Initial corrected quality/structure score before the broader consensus gate. |
| `initial_consistency_gate` | Joint gate on quality/structure support, their contradiction, and diagnostic risk. |
| `consensus_gate` | Broader quality/structure agreement modulated by distributional normality. |
| `distribution_risk` | Excess distributional percentile above the 0.60 tail start. |
| `local_residual_risk` | Combined low-activity and extreme-tail residual anomaly. |
| `paired_shortfall_risk` | Excess quality shortfall relative to its paired structural support. |
| `factor_distribution`, `factor_local_structure`, `factor_optical_path`, `factor_paired` | Final multiplicative constraints, each in `[0, 1]`. |
| `trust_before_pair` | Score immediately before applying the paired factor. |
| `trust_upper_bound` | Product of the four final constraint factors, providing an upper bound on Trust. |

The before/after paired comparison illustrates the action of one constraint on the same evidence. It is a mechanism visualization.
