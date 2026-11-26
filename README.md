# Normality Calibrated Trust Measurement (NCTM)

This repository provides a **demo** of NCTM for measuring the reliability of UAV images from complementary visual evidence.

The associated manuscript has been submitted to **IEEE Transactions on Instrumentation and Measurement (TIM)**. **The complete code and data will be released after the paper is accepted.**

## About this demo

The demo starts from pre-extracted numerical image evidence and demonstrates the current reference calibration, dependence-aware fusion, and diagnostic calculations. It produces three continuous measurements:

- **Trust:** support for image reliability after evidence fusion and anomaly constraints.
- **Uncertainty:** ambiguity in the evidence expressed as subjective opinions.
- **Conflict:** disagreement among evidence sources relative to their reference relationships.

The package includes a compact numerical core, fitted reference summaries, nine example observations, and regression tests. The examples cover controlled corruptions and naturally captured RGB observations. Python and NumPy are sufficient to run the demo on a CPU.

## Quick start

Use Python 3.10 or later. From the repository directory:

```bash
python -m pip install -r requirements.txt
python demo.py
```

The command prints the measurements and writes:

```text
output/scores.csv     Computed measurements and intermediate factors
output/report.html    Offline visual report
output/report.svg     Vector version of the report
```

Open `output/report.html` in a browser to inspect the results.

To inspect the effect of the paired constraint or run the regression tests:

```bash
python demo.py --compare-pair
python -m unittest discover -s tests -v
```

## Input and computation

The included `examples/evidence.csv` supplies pre-extracted distributional, perceptual, and structural measurements with local anomaly diagnostics. Their definitions are provided in [examples/data_dictionary.md](examples/data_dictionary.md).

The numerical core maps the measurements to comparable normality supports, combines quality and structural support, and applies the paired relationship and anomaly constraints to compute Trust. Subjective opinions provide Uncertainty, while reference-adjusted pairwise contradictions provide Conflict.

The reference statistics and current fusion settings are stored in `examples/reference_profile.json`. The report recomputes its results from the evidence inputs. Saved expected outputs are used only by the tests.

To use another compatible numerical evidence table:

```bash
python demo.py --input evidence.csv --profile reference_profile.json --output results
```

This demo covers the numerical scoring stage. The complete image evidence extraction pipeline, experiment code, and data are planned for release after acceptance.

## Repository contents

```text
demo.py                         Demo entry point and result export
nctm_core/calibration.py         Reference mappings and paired shortfall
nctm_core/scorer.py              Trust computation and anomaly bounds
nctm_core/diagnostics.py         Subjective opinions, Uncertainty, Conflict
nctm_core/report.py              Offline report generation
examples/                       Numerical examples and reference summaries
tests/test_regression.py         Regression and constraint checks
```

## Data sources and license

The numerical examples originate from [VisDrone](https://github.com/VisDrone/VisDrone-Dataset) and RGB observations from [ATR-UMOD](https://openaccess.thecvf.com/content/ICCV2025/html/Chen_Fusion_Meets_Diverse_Conditions_A_High-diversity_Benchmark_and_Baseline_for_ICCV_2025_paper.html). Identifiers and example-selection details are recorded in `examples/provenance.json`.

The code is distributed under the [MIT License](LICENSE).

Version: **0.2.0**.
