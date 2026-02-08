from __future__ import annotations

import argparse
from pathlib import Path

from .pipeline import detect_anomalies_csv


def main() -> None:
    parser = argparse.ArgumentParser(prog="fraud_anomaly")
    sub = parser.add_subparsers(dest="cmd", required=True)

    detect = sub.add_parser("detect", help="Run anomaly detection on a CSV")
    detect.add_argument("--input", required=True, help="Path to input CSV")
    detect.add_argument("--output", required=True, help="Path to output CSV")
    detect.add_argument("--contamination", type=float, default=0.01, help="Expected anomaly rate, e.g. 0.01")
    detect.add_argument(
        "--id-columns",
        default="transaction_id,customer_id",
        help="Comma-separated columns to exclude from features",
    )
    detect.add_argument(
        "--feature-columns",
        default="",
        help="Comma-separated columns to use as features (overrides auto-infer)",
    )
    detect.add_argument("--random-state", type=int, default=42)

    args = parser.parse_args()

    id_columns = [c.strip() for c in args.id_columns.split(",") if c.strip()]
    feature_columns = [c.strip() for c in args.feature_columns.split(",") if c.strip()]

    output = detect_anomalies_csv(
        Path(args.input),
        Path(args.output),
        contamination=args.contamination,
        id_columns=id_columns if id_columns else None,
        feature_columns=feature_columns if feature_columns else None,
        random_state=args.random_state,
    )

    print(str(output))


if __name__ == "__main__":
    main()
