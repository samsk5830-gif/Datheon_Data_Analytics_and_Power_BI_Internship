"""Command-line interface for the reusable analytics."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd

from .churn import analyze_churn
from .superstore import analyze_superstore


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def _save_superstore(result: dict[str, Any], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    _write_json(
        output_dir / "superstore_summary.json",
        {"kpis": result["kpis"], "data_quality": result["data_quality"]},
    )
    csv_outputs = {
        "monthly": "sales_by_month.csv",
        "by_category": "sales_by_category.csv",
        "by_region": "sales_by_region.csv",
        "top_products": "product_performance.csv",
        "loss_making_products": "loss_making_products.csv",
        "discount_analysis": "discount_analysis.csv",
    }
    for key, filename in csv_outputs.items():
        result[key].to_csv(output_dir / filename, index=False)


def _save_churn(result: dict[str, Any], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    _write_json(
        output_dir / "churn_summary.json",
        {
            "summary": result["summary"],
            "data_quality": result["data_quality"],
            "high_risk_profile": result["high_risk_profile"],
        },
    )
    result["segment_rates"].to_csv(
        output_dir / "churn_rates_by_segment.csv", index=False
    )


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="datheon-analytics",
        description="Run reusable analytics for the Datheon internship datasets.",
    )
    subparsers = parser.add_subparsers(dest="dataset", required=True)

    for command, description in (
        ("superstore", "Analyze Superstore sales data."),
        ("churn", "Analyze customer churn data."),
    ):
        command_parser = subparsers.add_parser(command, help=description)
        command_parser.add_argument(
            "csv_path",
            type=Path,
            help="Path to a local UTF-8 CSV file; data is not downloaded automatically.",
        )
        command_parser.add_argument(
            "--output-dir",
            type=Path,
            default=Path("outputs") / command,
            help=f"Directory for aggregate results (default: outputs/{command}).",
        )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run one analysis and return a process-friendly exit code."""
    parser = _build_parser()
    args = parser.parse_args(argv)

    try:
        if not args.csv_path.is_file():
            raise FileNotFoundError(f"CSV file not found: {args.csv_path}")
        data = pd.read_csv(args.csv_path, encoding="utf-8-sig")

        if args.dataset == "superstore":
            result = analyze_superstore(data)
            _save_superstore(result, args.output_dir)
        else:
            result = analyze_churn(data)
            _save_churn(result, args.output_dir)
    except (OSError, UnicodeError, ValueError, pd.errors.ParserError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    print(f"{args.dataset.capitalize()} analysis complete: {args.output_dir}")
    return 0
