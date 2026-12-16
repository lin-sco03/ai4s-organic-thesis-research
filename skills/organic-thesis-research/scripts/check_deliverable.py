#!/usr/bin/env python3
"""Check that an AI4S skill project has the required, internally consistent artifacts."""

from __future__ import annotations

import argparse
import csv
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path


REQUIRED_FILES = [
    "skills/organic-thesis-research/SKILL.md",
    "skills/organic-thesis-research/scripts/evidence_matrix.py",
    "skills/organic-thesis-research/scripts/lrr_meta.py",
    "skills/organic-thesis-research/scripts/response_landscape.py",
    "skills/organic-thesis-research/scripts/build_pages_data.py",
    "skills/organic-thesis-research/scripts/check_deliverable.py",
    "examples/tea-demo/analysis-plan.md",
    "examples/tea-demo/invocation-log.md",
    "examples/tea-demo/data/tea_lnrr_observations.csv",
    "examples/tea-demo/output/response_summary.json",
    "examples/tea-demo/output/response_summary.md",
    "examples/tea-demo/output/response_landscape.svg",
    "docs/index.html",
    "docs/assets/style.css",
    "docs/assets/explorer.js",
    "docs/assets/response-data.js",
    "SUBMISSION.md",
]


class Audit:
    def __init__(self) -> None:
        self.checks: list[dict[str, str]] = []

    def add(self, name: str, passed: bool, detail: str, level: str = "error") -> None:
        status = "pass" if passed else level
        self.checks.append({"name": name, "status": status, "detail": detail})

    @property
    def errors(self) -> list[dict[str, str]]:
        return [item for item in self.checks if item["status"] == "error"]

    @property
    def warnings(self) -> list[dict[str, str]]:
        return [item for item in self.checks if item["status"] == "warning"]


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo_root", type=Path)
    parser.add_argument("--output-dir", type=Path, default=None)
    args = parser.parse_args()
    repo = args.repo_root.resolve()
    audit = Audit()

    missing = [relative for relative in REQUIRED_FILES if not (repo / relative).is_file()]
    audit.add("required_files", not missing, "全部必需文件存在" if not missing else "缺少: " + ", ".join(missing))

    skill_path = repo / "skills/organic-thesis-research/SKILL.md"
    if skill_path.is_file():
        skill_text = skill_path.read_text(encoding="utf-8")
        frontmatter = re.match(r"^---\s*\n(.*?)\n---", skill_text, re.S)
        valid_frontmatter = bool(
            frontmatter
            and re.search(r"^name:\s*organic-thesis-research\s*$", frontmatter.group(1), re.M)
            and re.search(r"^description:\s*.+$", frontmatter.group(1), re.M)
        )
        audit.add("skill_frontmatter", valid_frontmatter, "名称与触发描述有效" if valid_frontmatter else "SKILL.md frontmatter 无效")
        required_contracts = ["### 输入", "### 执行", "### 输出", "交付前自检"]
        absent = [heading for heading in required_contracts if heading not in skill_text]
        audit.add("skill_contract", not absent, "输入、执行、输出与验收契约齐全" if not absent else "缺少章节: " + ", ".join(absent))

    summary_path = repo / "examples/tea-demo/output/response_summary.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8")) if summary_path.is_file() else {}
    csv_path = repo / "examples/tea-demo/data/tea_lnrr_observations.csv"
    rows = load_csv(csv_path) if csv_path.is_file() else []

    if summary and rows:
        observation_count = len({row.get("observation_id", "") for row in rows})
        source_count = len({row.get("source_id", "") for row in rows})
        group_n = sum(group.get("n", 0) for group in summary.get("groups", []))
        overall_n = summary.get("overall", {}).get("n")
        audit.add(
            "observation_count",
            observation_count == overall_n == group_n,
            f"CSV 唯一观测={observation_count}; overall.n={overall_n}; groups n 合计={group_n}",
        )
        audit.add(
            "source_count",
            source_count == summary.get("unique_sources"),
            f"CSV 来源={source_count}; summary.unique_sources={summary.get('unique_sources')}",
        )
        is_descriptive = summary.get("analysis_type") == "descriptive_only" and bool(summary.get("warning"))
        audit.add(
            "analysis_boundary",
            is_descriptive,
            "明确标记为 descriptive_only 并带不确定性限制"
            if is_descriptive
            else "缺少描述性分析标记或限制说明",
        )

    js_path = repo / "docs/assets/response-data.js"
    if js_path.is_file() and summary:
        js_text = js_path.read_text(encoding="utf-8")
        match = re.search(r"window\.RESPONSE_DATA\s*=\s*(\{.*\})\s*;\s*$", js_text, re.S)
        page_data = json.loads(match.group(1)) if match else {}
        audit.add(
            "pages_data_sync",
            page_data.get("overall") == summary.get("overall")
            and page_data.get("groups") == summary.get("groups"),
            "response-data.js 与分析 JSON 一致" if page_data.get("overall") == summary.get("overall") else "页面数据与分析 JSON 不一致",
        )

    html_path = repo / "docs/index.html"
    if html_path.is_file():
        html_text = html_path.read_text(encoding="utf-8")
        required_ids = ["group-filter", "amendment-filter", "sort-order", "interactive-chart", "explorer-table"]
        absent_ids = [element_id for element_id in required_ids if f'id="{element_id}"' not in html_text]
        audit.add("interactive_controls", not absent_ids, "交互筛选、图表和表格节点齐全" if not absent_ids else "缺少页面节点: " + ", ".join(absent_ids))
        audit.add(
            "page_assets",
            "./assets/response-data.js" in html_text and "./assets/explorer.js" in html_text,
            "页面引用本地交互数据与渲染脚本",
        )
        placeholder = re.search(r"\b(?:OWNER|TODO|TBD|PLACEHOLDER)\b", html_text)
        audit.add("no_page_placeholders", placeholder is None, "未发现占位文本" if placeholder is None else "发现页面占位文本")

    svg_path = repo / "examples/tea-demo/output/response_landscape.svg"
    if svg_path.is_file():
        try:
            root = ET.parse(svg_path).getroot()
            valid_svg = root.tag.endswith("svg") and root.attrib.get("viewBox") is not None
        except ET.ParseError:
            valid_svg = False
        audit.add("svg_valid", valid_svg, "响应景观 SVG 可解析且含 viewBox" if valid_svg else "SVG 无法解析或缺少 viewBox")

    invocation_path = repo / "examples/tea-demo/invocation-log.md"
    if invocation_path.is_file():
        invocation = invocation_path.read_text(encoding="utf-8")
        required_trace = ["输入", "门控决策", "执行命令", "输出", "质量检查"]
        absent_trace = [part for part in required_trace if part not in invocation]
        audit.add("invocation_trace", not absent_trace, "调用记录覆盖输入到质量检查" if not absent_trace else "调用记录缺少: " + ", ".join(absent_trace))

    result = {
        "passed": not audit.errors,
        "error_count": len(audit.errors),
        "warning_count": len(audit.warnings),
        "checks": audit.checks,
    }
    output_dir = args.output_dir or (repo / "examples/tea-demo/output")
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "qa_report.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# 交付质量检查",
        "",
        f"- 总结：{'通过' if result['passed'] else '未通过'}",
        f"- 错误：{result['error_count']}",
        f"- 警告：{result['warning_count']}",
        "",
        "| 检查项 | 状态 | 说明 |",
        "|---|---|---|",
    ]
    for item in audit.checks:
        lines.append(f"| {item['name']} | {item['status']} | {item['detail']} |")
    (output_dir / "qa_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
