#!/usr/bin/env python3
"""Validate a response-summary JSON and package it for a static GitHub Pages site."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary_json", type=Path)
    parser.add_argument("output_js", type=Path)
    parser.add_argument("--source-doi", default="")
    parser.add_argument("--source-title", default="")
    parser.add_argument("--source-license", default="")
    args = parser.parse_args()

    summary = json.loads(args.summary_json.read_text(encoding="utf-8"))
    for key in ("analysis_type", "warning", "overall", "unique_sources", "unique_observations", "groups"):
        if key not in summary:
            raise ValueError(f"summary_json 缺少字段: {key}")
    if not summary["groups"]:
        raise ValueError("summary_json 没有可发布的 groups")

    expected_group_keys = {
        "n",
        "median_lrr",
        "q1_lrr",
        "q3_lrr",
        "median_response_percent",
        "positive_percent",
        "negative_percent",
        "zero_percent",
        "outcome_group",
        "outcome",
        "amendment_type",
    }
    for index, group in enumerate(summary["groups"], start=1):
        missing = sorted(expected_group_keys - set(group))
        if missing:
            raise ValueError(f"groups[{index}] 缺少字段: {', '.join(missing)}")

    payload = {
        "analysis_type": summary["analysis_type"],
        "warning": summary["warning"],
        "overall": summary["overall"],
        "unique_sources": summary["unique_sources"],
        "unique_observations": summary["unique_observations"],
        "groups": summary["groups"],
        "source": {
            "doi": args.source_doi,
            "title": args.source_title,
            "license": args.source_license,
        },
    }
    args.output_js.parent.mkdir(parents=True, exist_ok=True)
    text = (
        "// Generated from examples/tea-demo/output/response_summary.json by build_pages_data.py.\n"
        "// Do not hand-edit; rerun the script so the page stays tied to the analysis output.\n"
        "window.RESPONSE_DATA = "
        + json.dumps(payload, ensure_ascii=False, indent=2)
        + ";\n"
    )
    args.output_js.write_text(text, encoding="utf-8")
    print(f"wrote {args.output_js} with {len(summary['groups'])} grouped summaries")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
