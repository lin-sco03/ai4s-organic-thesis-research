#!/usr/bin/env python3
"""Compute log response ratios and a fixed-effect inverse-variance summary.

This is a transparent baseline, not a replacement for random-effects/multilevel
meta-analysis, dependence handling, publication-bias checks, or sensitivity tests.
"""

from __future__ import annotations

import argparse
import csv
import html
import json
import math
from pathlib import Path


NUMERIC_COLUMNS = [
    "n_treatment",
    "mean_treatment",
    "sd_treatment",
    "n_control",
    "mean_control",
    "sd_control",
]


def read_rows(path: Path) -> list[dict]:
    observations: list[dict] = []
    problems: list[str] = []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = [column for column in NUMERIC_COLUMNS if column not in (reader.fieldnames or [])]
        if missing:
            raise ValueError("缺少字段: " + ", ".join(missing))
        for line_no, raw in enumerate(reader, start=2):
            if not any((value or "").strip() for value in raw.values()):
                continue
            try:
                nt = int(float(raw["n_treatment"]))
                nc = int(float(raw["n_control"]))
                mt = float(raw["mean_treatment"])
                mc = float(raw["mean_control"])
                sdt = float(raw["sd_treatment"])
                sdc = float(raw["sd_control"])
                if min(nt, nc) <= 0 or min(mt, mc) <= 0 or min(sdt, sdc) < 0:
                    raise ValueError("样本量/均值必须为正，标准差不能为负")
            except (TypeError, ValueError) as exc:
                problems.append(f"第 {line_no} 行: {exc}")
                continue
            lrr = math.log(mt / mc)
            variance = sdt * sdt / (nt * mt * mt) + sdc * sdc / (nc * mc * mc)
            if variance <= 0:
                problems.append(f"第 {line_no} 行: 方差为 0，无法进行逆方差汇总")
                continue
            observations.append(
                {
                    "line_no": line_no,
                    "study_id": raw.get("study_id", ""),
                    "observation_id": raw.get("observation_id", ""),
                    "outcome": raw.get("outcome", ""),
                    "unit": raw.get("unit", ""),
                    "lrr": lrr,
                    "variance": variance,
                    "weight": 1.0 / variance,
                }
            )
    if problems:
        raise ValueError("\n".join(problems))
    if not observations:
        raise ValueError("没有可用观测")
    return observations


def summarize(observations: list[dict]) -> dict:
    total_weight = sum(item["weight"] for item in observations)
    estimate = sum(item["weight"] * item["lrr"] for item in observations) / total_weight
    se = math.sqrt(1.0 / total_weight)
    q = sum(item["weight"] * (item["lrr"] - estimate) ** 2 for item in observations)
    df = len(observations) - 1
    i2 = None if df <= 0 or q <= 0 else max(0.0, (q - df) / q)
    z = estimate / se
    p = math.erfc(abs(z) / math.sqrt(2.0))
    return {
        "k": len(observations),
        "lrr_fixed_effect": estimate,
        "se": se,
        "ci95_low": estimate - 1.959963984540054 * se,
        "ci95_high": estimate + 1.959963984540054 * se,
        "response_ratio_percent": (math.exp(estimate) - 1.0) * 100.0,
        "response_ratio_ci95_low_percent": (math.exp(estimate - 1.959963984540054 * se) - 1.0) * 100.0,
        "response_ratio_ci95_high_percent": (math.exp(estimate + 1.959963984540054 * se) - 1.0) * 100.0,
        "z": z,
        "p_two_sided": p,
        "Q": q,
        "df": df,
        "I2": i2,
    }


def render_svg(observations: list[dict], summary: dict, title: str) -> str:
    width = 1100
    height = 170 + max(1, len(observations)) * 34 + 70
    left = 330
    right = 1050
    top = 85
    lo_values = [item["lrr"] - 1.96 * math.sqrt(item["variance"]) for item in observations]
    hi_values = [item["lrr"] + 1.96 * math.sqrt(item["variance"]) for item in observations]
    lo = min(lo_values + [summary["ci95_low"], 0.0])
    hi = max(hi_values + [summary["ci95_high"], 0.0])
    pad = max(0.15, (hi - lo) * 0.08)
    lo -= pad
    hi += pad

    def x(value: float) -> float:
        return left + (value - lo) / (hi - lo) * (right - left)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#fbfaf4"/>',
        '<style>text{font-family:"Microsoft YaHei","Noto Sans CJK SC",Arial,sans-serif;fill:#23352b}.axis{stroke:#5e6c64}.obs{stroke:#2f6b45}.ci{stroke-width:2}.small{font-size:13px}.body{font-size:14px}</style>',
        f'<text x="50" y="38" font-size="24" font-weight="700">{html.escape(title)}</text>',
        '<text x="50" y="62" font-size="14">逆方差固定效应基线；对数响应比 ln(处理均值/对照均值)，误差条为 95% 置信区间</text>',
    ]
    zero_x = x(0.0)
    parts.append(f'<line class="axis" x1="{zero_x:.1f}" y1="{top - 10}" x2="{zero_x:.1f}" y2="{top + len(observations) * 34 + 8}" stroke-dasharray="4 4"/>')
    parts.append(f'<text class="small" x="{zero_x:.1f}" y="{top - 16}" text-anchor="middle">无变化</text>')

    for index, item in enumerate(observations):
        y = top + index * 34
        ci_lo = item["lrr"] - 1.96 * math.sqrt(item["variance"])
        ci_hi = item["lrr"] + 1.96 * math.sqrt(item["variance"])
        label = item["observation_id"] or item["study_id"] or f"第{item['line_no']}行"
        if item["outcome"]:
            label += " · " + item["outcome"]
        if len(label) > 38:
            label = label[:37] + "…"
        parts.extend(
            [
                f'<text class="body" x="{left - 14}" y="{y + 5}" text-anchor="end">{html.escape(label)}</text>',
                f'<line class="ci" x1="{x(ci_lo):.1f}" y1="{y}" x2="{x(ci_hi):.1f}" y2="{y}" stroke="#2f6b45"/>',
                f'<circle class="obs" cx="{x(item["lrr"]):.1f}" cy="{y}" r="5" fill="#2f6b45"/>',
            ]
        )

    diamond_y = top + len(observations) * 34 + 38
    half = 9
    parts.extend(
        [
            f'<polygon points="{x(summary["ci95_low"]):.1f},{diamond_y} {x(summary["lrr_fixed_effect"]):.1f},{diamond_y-half} {x(summary["ci95_high"]):.1f},{diamond_y} {x(summary["lrr_fixed_effect"]):.1f},{diamond_y+half}" fill="#c65f2e"/>',
            f'<text class="body" x="{left - 14}" y="{diamond_y + 5}" text-anchor="end" font-weight="700">固定效应合并</text>',
        ]
    )

    axis_y = top + len(observations) * 34 + 66
    parts.append(f'<line class="axis" x1="{left}" y1="{axis_y}" x2="{right}" y2="{axis_y}"/>')
    for tick_i in range(6):
        value = lo + (hi - lo) * tick_i / 5
        tx = x(value)
        parts.append(f'<line class="axis" x1="{tx:.1f}" y1="{axis_y}" x2="{tx:.1f}" y2="{axis_y + 5}"/>')
        parts.append(f'<text class="small" x="{tx:.1f}" y="{axis_y + 21}" text-anchor="middle">{value:.2f}</text>')
    parts.append(f'<text class="small" x="{(left + right) / 2}" y="{height - 15}" text-anchor="middle">lnRR（大于 0 表示处理组响应较高）</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input_csv", type=Path)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--title", default="有机肥处理对数响应比")
    args = parser.parse_args()

    observations = read_rows(args.input_csv)
    summary = summarize(observations)
    result = {
        "method": "inverse-variance fixed-effect baseline; log response ratio",
        "warning": "需另行检查研究间异质性、观测非独立性、随机效应/多层模型、发表偏倚和敏感性分析。",
        "summary": summary,
        "observations": observations,
    }
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "meta_summary.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (args.output_dir / "forest_plot.svg").write_text(
        render_svg(observations, summary, args.title), encoding="utf-8"
    )
    md = [
        "# 对数响应比汇总",
        "",
        f"- 观测数 k：{summary['k']}",
        f"- 固定效应 lnRR：{summary['lrr_fixed_effect']:.4f}（95% CI {summary['ci95_low']:.4f} 至 {summary['ci95_high']:.4f}）",
        f"- 换算为响应比变化：{summary['response_ratio_percent']:.2f}%（95% CI {summary['response_ratio_ci95_low_percent']:.2f}% 至 {summary['response_ratio_ci95_high_percent']:.2f}%）",
        f"- Q={summary['Q']:.3f}，df={summary['df']}，I²={summary['I2'] if summary['I2'] is not None else 'NA'}",
        "",
        "> 这是逆方差固定效应基线。进入论文前必须核查观测独立性、异质性、随机效应/多层模型、发表偏倚和敏感性分析。",
    ]
    (args.output_dir / "meta_summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
