"""Run the DATM core on numerical image evidence and export an offline report."""

import argparse
import csv
from pathlib import Path

from datm_core import DATMScorer, __version__
from datm_core.report import write_reports

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=HERE / "examples/evidence.csv", help="Evidence CSV")
    parser.add_argument("--profile", type=Path, default=HERE / "examples/reference_profile.json", help="Reference summary JSON")
    parser.add_argument("--output", type=Path, default=Path("output"), help="Result directory (default: ./output)")
    parser.add_argument("--compare-pair", action="store_true", help="Print the effect of the paired constraint")
    parser.add_argument("--version", action="version", version=f"DATM {__version__}")
    args = parser.parse_args()
    with args.input.open(newline="", encoding="utf-8-sig") as stream:
        records = list(csv.DictReader(stream))
    scores = DATMScorer.from_file(args.profile).score_rows(records)
    output = args.output.expanduser().resolve()
    output.mkdir(parents=True, exist_ok=True)
    columns = ("case_id", "dataset", "image_id", "label") + tuple(scores[0])
    with (output / "scores.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        for i, (record, score) in enumerate(zip(records, scores)):
            metadata = {field: record.get(field, "") for field in columns[:4]}
            metadata["case_id"] = metadata["case_id"] or f"row_{i + 1}"
            writer.writerow({**metadata, **score})
    write_reports(output, records, scores)
    print(f"DATM {__version__} | {len(scores)} observations")
    print(f"{'Case':<23} {'Trust':>9} {'Uncertainty':>13} {'Conflict':>10}")
    for i, (record, score) in enumerate(zip(records, scores)):
        name = record.get("case_id") or f"row_{i + 1}"
        print(f"{name:<23} {score['trust']:9.4f} {score['uncertainty']:13.4f} {score['conflict']:10.4f}")
    if args.compare_pair:
        print("\nPaired constraint (before -> final Trust):")
        for i, (record, score) in enumerate(zip(records, scores)):
            if score["factor_paired"] < 1:
                print(f"  {record.get('case_id') or f'row_{i + 1}'}: "
                      f"{score['trust_before_pair']:.4f} -> {score['trust']:.4f} "
                      f"(factor {score['factor_paired']:.4f})")
    print(f"\nResults: {output / 'scores.csv'}")
    print(f"Report:  {output / 'report.html'}")


if __name__ == "__main__":
    main()
