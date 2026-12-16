#!/usr/bin/env python3
"""Validate an organic-fertilizer evidence ledger and build a compact matrix."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path


REQUIRED_COLUMNS = [
    "evidence_id",
    "source_id",
    "citation",
    "doi_or_url",
    "source_status",
    "study_type",
    "comparison_basis",
    "outcomes",
    "direction",
    "locator",
    "review_status",
]
VALID_STATUS = {"verified_full_text", "abstract_only", "secondary", "unclear"}
VALID_DIRECTIONS = {"positive", "negative", "mixed", "neutral", "unclear"}
VALID_BASES = {"equal_N", "equal_C", "equal_total_nutrients", "non_equivalent", "unclear"}


def split_values(raw: str) -> list[str]:
    return [part.strip() for part in raw.replace("；", ";").split(";") if part.strip()]


def load_and_validate(path: Path) -> tuple[list[dict[str, str]], list[str], list[str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        columns = reader.fieldnames or []
        missing = [column for column in REQUIRED_COLUMNS if column not in columns]
        if missing:
            raise ValueError("缺少字段: " + ", ".join(missing))
        rows = [{key: (value or "").strip() for key, value in row.items()} for row in reader]
        rows = [row for row in rows if any(row.values())]

    errors: list[str] = []
    warnings: list[str] = []
    seen_ids: Counter[str] = Counter(row["evidence_id"] for row in rows)
    for evidence_id, count in seen_ids.items():
        if not evidence_id:
            errors.append(f"存在 {count} 行缺少 evidence_id")
        elif count > 1:
            errors.append(f"evidence_id 重复: {evidence_id} ({count} 行)")

    for line_no, row in enumerate(rows, start=2):
        prefix = f"第 {line_no} 行 ({row.get('evidence_id') or '无 ID'})"
        if not row["source_id"]:
            errors.append(f"{prefix}: 缺少 source_id")
        if row["source_status"] not in VALID_STATUS:
            errors.append(f"{prefix}: source_status={row['source_status']!r} 无效")
        if row["direction"] not in VALID_DIRECTIONS:
            errors.append(f"{prefix}: direction={row['direction']!r} 无效")
        if row["comparison_basis"] not in VALID_BASES:
            errors.append(f"{prefix}: comparison_basis={row['comparison_basis']!r} 无效")
        if not split_values(row["outcomes"]):
            errors.append(f"{prefix}: outcomes 为空")
        if row["source_status"] == "verified_full_text":
            if not row["locator"]:
                errors.append(f"{prefix}: 全文证据缺少 locator")
            if not row["doi_or_url"]:
                errors.append(f"{prefix}: 全文证据缺少 doi_or_url")
        if not row["doi_or_url"]:
            warnings.append(f"{prefix}: 无 DOI/稳定 URL，仍需手工复核来源")
        if row["comparison_basis"] == "unclear":
            warnings.append(f"{prefix}: 比较基准未编码清楚，不能直接归入等氮/等碳综合")
        if "因果" in row.get("author_interpretation", "") and row["study_type"] in {"survey", "correlation"}:
            warnings.append(f"{prefix}: 观察性研究使用因果性表述，请复核")
    return rows, errors, warnings


def count(rows: list[dict[str, str]], field: str) -> dict[str, int]:
    return dict(Counter(row[field] or "unclear" for row in rows).most_common())


def build_summary(rows: list[dict[str, str]], errors: list[str], warnings: list[str]) -> dict:
    outcome_counts: Counter[str] = Counter()
    study_outcomes: dict[str, set[str]] = defaultdict(set)
    for row in rows:
        for outcome in split_values(row["outcomes"]):
            outcome_counts[outcome] += 1
            study_outcomes[row["study_type"] or "unclear"].add(row["source_id"])

    return {
        "records": len(rows),
        "unique_sources": len({row["source_id"] for row in rows if row["source_id"]}),
        "by_source_status": count(rows, "source_status"),
        "by_direction": count(rows, "direction"),
        "by_study_type": count(rows, "study_type"),
        "by_comparison_basis": count(rows, "comparison_basis"),
        "by_review_status": count(rows, "review_status"),
        "outcome_counts": dict(outcome_counts.most_common()),
        "validation": {
            "passed": not errors,
            "errors": errors,
            "warnings": warnings,
        },
    }


def render_markdown(summary: dict) -> str:
    lines = [
        "# 证据矩阵摘要",
        "",
        f"- 证据行：{summary['records']}",
        f"- 唯一来源：{summary['unique_sources']}",
        f"- 校验状态：{'通过' if summary['validation']['passed'] else '未通过'}",
        "",
        "## 证据分布",
        "",
    ]
    for label, key in [
        ("来源状态", "by_source_status"),
        ("效应方向", "by_direction"),
        ("研究类型", "by_study_type"),
        ("比较基准", "by_comparison_basis"),
    ]:
        lines.append(f"### {label}")
        lines.append("")
        if not summary[key]:
            lines.append("- 暂无记录")
        else:
            for name, value in summary[key].items():
                lines.append(f"- {name}: {value}")
        lines.append("")

    lines.extend(["## 结果域计数", ""])
    if summary["outcome_counts"]:
        lines.extend(["| 结果域 | 证据行数 |", "|---|---:|"])
        for name, value in summary["outcome_counts"].items():
            lines.append(f"| {name} | {value} |")
    else:
        lines.append("- 暂无记录")

    for title, key in [("错误", "errors"), ("警告", "warnings")]:
        items = summary["validation"][key]
        if items:
            lines.extend(["", f"## {title}", ""])
            lines.extend(f"- {item}" for item in items)
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input_csv", type=Path)
    parser.add_argument("--output-dir", type=Path, default=None)
    args = parser.parse_args()

    rows, errors, warnings = load_and_validate(args.input_csv)
    summary = build_summary(rows, errors, warnings)
    json_text = json.dumps(summary, ensure_ascii=False, indent=2)
    markdown = render_markdown(summary)

    if args.output_dir:
        args.output_dir.mkdir(parents=True, exist_ok=True)
        (args.output_dir / "evidence_summary.json").write_text(json_text + "\n", encoding="utf-8")
        (args.output_dir / "evidence_summary.md").write_text(markdown, encoding="utf-8")
    else:
        print(json_text)
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
