#!/usr/bin/env python3
"""Describe precomputed log response ratios without pretending to pool them."""

from __future__ import annotations

import argparse
import csv
import html
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import median


REQUIRED = [
    "observation_id",
    "source_id",
    "amendment_type",
    "outcome_group",
    "outcome",
    "log_response_ratio",
]
COLORS = [
    "#2f6b45",
    "#c65f2e",
    "#3a6ea5",
    "#8b5e83",
    "#b58a1b",
    "#4f8a8b",
    "#a44a3f",
    "#59656f",
]


def percentile(values: list[float], probability: float) -> float:
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    position = (len(ordered) - 1) * probability
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    fraction = position - lower
    return ordered[lower] * (1 - fraction) + ordered[upper] * fraction


def read_observations(path: Path) -> list[dict]:
    rows: list[dict] = []
    problems: list[str] = []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = [column for column in REQUIRED if column not in (reader.fieldnames or [])]
        if missing:
            raise ValueError("缺少字段: " + ", ".join(missing))
        for line_no, raw in enumerate(reader, start=2):
            if not any((value or "").strip() for value in raw.values()):
                continue
            try:
                value = float(raw["log_response_ratio"])
                if not math.isfinite(value):
                    raise ValueError("lnRR 不是有限数值")
            except (TypeError, ValueError) as exc:
                problems.append(f"第 {line_no} 行: {exc}")
                continue
            rows.append(
                {
                    "observation_id": raw["observation_id"].strip(),
                    "source_id": raw["source_id"].strip(),
                    "amendment_type": raw["amendment_type"].strip(),
                    "outcome_group": raw["outcome_group"].strip(),
                    "outcome": raw["outcome"].strip(),
                    "lrr": value,
                }
            )
    if problems:
        raise ValueError("\n".join(problems))
    if not rows:
        raise ValueError("没有可用观测")
    return rows


def describe(values: list[float]) -> dict:
    center = median(values)
    return {
        "n": len(values),
        "median_lrr": center,
        "q1_lrr": percentile(values, 0.25),
        "q3_lrr": percentile(values, 0.75),
        "median_response_percent": (math.exp(center) - 1) * 100,
        "positive_percent": sum(value > 0 for value in values) / len(values) * 100,
        "negative_percent": sum(value < 0 for value in values) / len(values) * 100,
        "zero_percent": sum(value == 0 for value in values) / len(values) * 100,
    }


def build_groups(rows: list[dict]) -> list[dict]:
    grouped: dict[tuple[str, str, str], list[float]] = defaultdict(list)
    for row in rows:
        grouped[(row["outcome_group"], row["outcome"], row["amendment_type"])].append(row["lrr"])
    result = []
    for (group, outcome, amendment), values in grouped.items():
        item = describe(values)
        item.update({"outcome_group": group, "outcome": outcome, "amendment_type": amendment})
        result.append(item)
    return result


def render_svg(rows: list[dict], groups: list[dict], title: str) -> str:
    amendments = list(dict.fromkeys(row["amendment_type"] for row in rows))
    colors = {name: COLORS[i % len(COLORS)] for i, name in enumerate(amendments)}
    group_order = list(dict.fromkeys(row["outcome_group"] for row in rows))
    outcome_order = {
        group: list(dict.fromkeys(row["outcome"] for row in rows if row["outcome_group"] == group))
        for group in group_order
    }
    values = [item[key] for item in groups for key in ("q1_lrr", "q3_lrr", "median_lrr")]
    lo = min(values + [0.0])
    hi = max(values + [0.0])
    pad = max(0.12, (hi - lo) * 0.08)
    lo -= pad
    hi += pad

    width = 1240
    left, right = 350, 1050
    panel_heights = {group: 72 + len(outcome_order[group]) * 38 for group in group_order}
    height = 180 + sum(panel_heights.values()) + 90

    def x(value: float) -> float:
        return left + (value - lo) / (hi - lo) * (right - left)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#fbfaf4"/>',
        '<style>text{font-family:"Microsoft YaHei","Noto Sans CJK SC",Arial,sans-serif;fill:#23352b}.small{font-size:13px}.label{font-size:14px}.muted{fill:#68756e}</style>',
        f'<text x="50" y="40" font-size="25" font-weight="700">{html.escape(title)}</text>',
        '<text x="50" y="68" font-size="14">中位数点、四分位距横线；按原始对数响应比描述汇总</text>',
        '<text x="50" y="91" font-size="13" fill="#9b3d2f" font-weight="700">描述性结果：缺少抽样方差与独立性信息，不计算合并效应量、标准误或置信区间</text>',
    ]
    legend_x = left
    for amendment in amendments:
        parts.append(f'<circle cx="{legend_x}" cy="118" r="6" fill="{colors[amendment]}"/>')
        parts.append(f'<text class="small" x="{legend_x + 12}" y="123">{html.escape(amendment)}</text>')
        legend_x += 130

    current_y = 150
    for group in group_order:
        outcomes = outcome_order[group]
        panel_height = panel_heights[group]
        parts.append(f'<rect x="42" y="{current_y}" width="1156" height="{panel_height}" rx="12" fill="#ffffff" stroke="#dce3dd"/>')
        parts.append(f'<text x="58" y="{current_y + 27}" font-size="17" font-weight="700">{html.escape(group)}</text>')
        plot_top = current_y + 45
        plot_bottom = current_y + panel_height - 24
        parts.append(f'<line x1="{x(0):.1f}" y1="{plot_top - 6}" x2="{x(0):.1f}" y2="{plot_bottom}" stroke="#77837c" stroke-dasharray="4 4"/>')

        for row_index, outcome in enumerate(outcomes):
            y = plot_top + row_index * 38 + 15
            parts.append(f'<text class="label" x="{left - 16}" y="{y + 5}" text-anchor="end">{html.escape(outcome)}</text>')
            matching = [item for item in groups if item["outcome_group"] == group and item["outcome"] == outcome]
            for series_index, item in enumerate(matching):
                offset = (series_index - (len(matching) - 1) / 2) * 7
                color = colors[item["amendment_type"]]
                parts.append(
                    f'<line x1="{x(item["q1_lrr"]):.1f}" y1="{y + offset:.1f}" x2="{x(item["q3_lrr"]):.1f}" y2="{y + offset:.1f}" stroke="{color}" stroke-width="3" opacity="0.55"/>'
                )
                parts.append(
                    f'<circle cx="{x(item["median_lrr"]):.1f}" cy="{y + offset:.1f}" r="5.5" fill="{color}" stroke="#ffffff" stroke-width="1.5"/>'
                )
        current_y += panel_height + 14

    axis_y = current_y + 10
    parts.append(f'<line x1="{left}" y1="{axis_y}" x2="{right}" y2="{axis_y}" stroke="#68756e"/>')
    for tick_i in range(6):
        value = lo + (hi - lo) * tick_i / 5
        tx = x(value)
        parts.append(f'<line x1="{tx:.1f}" y1="{axis_y}" x2="{tx:.1f}" y2="{axis_y + 5}" stroke="#68756e"/>')
        parts.append(f'<text class="small" x="{tx:.1f}" y="{axis_y + 21}" text-anchor="middle">{value:.2f}</text>')
    parts.append(f'<text class="small muted" x="{(left + right) / 2}" y="{axis_y + 44}" text-anchor="middle">ln(处理/对照)；小于 0 表示处理组较低，大于 0 表示处理组较高</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def render_markdown(summary: dict) -> str:
    lines = [
        "# 响应景观描述性汇总",
        "",
        f"- 观测数：{summary['overall']['n']}",
        f"- 唯一来源：{summary['unique_sources']}",
        f"- 正响应观测占比：{summary['overall']['positive_percent']:.1f}%",
        f"- 总体 lnRR 中位数：{summary['overall']['median_lrr']:.4f}（对应响应比变化 {summary['overall']['median_response_percent']:.1f}%）",
        "",
        "> 该结果只描述现有观测的分布。缺少抽样方差且观测可能来自同一研究，不能据此计算合并效应量、标准误、置信区间或显著性。",
        "",
        "| 结果域 | 指标 | 有机肥类别 | n | lnRR 中位数 | Q1–Q3 | 正响应占比 |",
        "|---|---|---|---:|---:|---:|---:|",
    ]
    for item in summary["groups"]:
        lines.append(
            f"| {item['outcome_group']} | {item['outcome']} | {item['amendment_type']} | {item['n']} | "
            f"{item['median_lrr']:.3f} | {item['q1_lrr']:.3f}–{item['q3_lrr']:.3f} | {item['positive_percent']:.1f}% |"
        )
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input_csv", type=Path)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--title", default="有机肥响应的描述性景观")
    args = parser.parse_args()

    rows = read_observations(args.input_csv)
    groups = build_groups(rows)
    summary = {
        "analysis_type": "descriptive_only",
        "warning": "没有抽样方差与独立性信息；不能计算合并效应量、标准误、置信区间或显著性。",
        "overall": describe([row["lrr"] for row in rows]),
        "unique_sources": len({row["source_id"] for row in rows}),
        "unique_observations": len({row["observation_id"] for row in rows}),
        "groups": groups,
    }
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "response_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (args.output_dir / "response_summary.md").write_text(render_markdown(summary), encoding="utf-8")
    (args.output_dir / "response_landscape.svg").write_text(
        render_svg(rows, groups, args.title), encoding="utf-8"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
