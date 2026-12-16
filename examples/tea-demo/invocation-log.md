# Skill 调用记录

## 调用信息

- 调用日期：2026-12-16
- 使用方式：显式调用 `$organic-thesis-research`
- Skill 入口：`skills/organic-thesis-research/SKILL.md`
- 读取的工作资源：证据台账规范、综述与写作指南、响应景观脚本、页面数据脚本和交付检查脚本
- 调用目标：用真实公开数据完成一次可复现的有机肥分析、可视化和 GitHub Pages 发布

## 输入

1. 科研问题：茶园有机肥响应在产量、品质和土壤肥力之间是否存在指标结构差异，当前数据是否支持定量合并。
2. 输入数据：`examples/tea-demo/data/tea_lnrr_observations.csv`。
3. 来源依据：Zenodo DOI `10.5281/zenodo.4019950`，`Table A2 Database.xlsx`，CC BY 4.0。
4. 证据台账：`examples/tea-demo/evidence_ledger.csv`。
5. 计划文件：`examples/tea-demo/analysis-plan.md`。

## 门控决策

1. 先运行证据矩阵校验：DOI 和定位存在，但比较基准编码为 `unclear`，因此禁止进入等氮/等碳合并。
2. 检查数据字段：共有预先计算的 `log_response_ratio`，但没有处理/对照均值、抽样方差、样本量和独立试验点 ID。
3. 按 SKILL 的“定量准入”分支关闭 `lrr_meta.py` 合并路线，选择 `response_landscape.py`，并将 `analysis_type` 写为 `descriptive_only`。

## 执行命令

从仓库根目录执行：

```powershell
python .\skills\organic-thesis-research\scripts\evidence_matrix.py `
  .\examples\tea-demo\evidence_ledger.csv `
  --output-dir .\examples\tea-demo\output

python .\skills\organic-thesis-research\scripts\response_landscape.py `
  .\examples\tea-demo\data\tea_lnrr_observations.csv `
  --output-dir .\examples\tea-demo\output `
  --title "有机肥对茶园产量、品质与土壤肥力的响应景观"

python .\skills\organic-thesis-research\scripts\build_pages_data.py `
  .\examples\tea-demo\output\response_summary.json `
  .\docs\assets\response-data.js `
  --source-doi "10.5281/zenodo.4019950" `
  --source-title "Quantitative efficacy assessments of organic fertilizers in Chinese tea gardens: responses of soil fertility and tea yield and quality" `
  --source-license "CC BY 4.0"

python .\skills\organic-thesis-research\scripts\check_deliverable.py .
```

## 输出

- 证据台账摘要：`output/evidence_summary.json`、`output/evidence_summary.md`
- 描述性统计：`output/response_summary.json`、`output/response_summary.md`
- 静态图：`output/response_landscape.svg`
- 网页数据与交互：`docs/assets/response-data.js`、`docs/assets/explorer.js`
- 分析报告：`report.md`
- 交付检查：`output/qa_report.json`、`output/qa_report.md`

## 核心结果

- 输入包含 656 条响应观测和 26 个文献标签。
- 全部观测中，正响应占 76.1%，lnRR 中位数为 0.0933，对应中位响应比变化 9.8%。
- 土壤肥力、产量、品质的正响应比例分别为 83.6%、92.7% 和 65.6%。
- 上述结果是样本内描述，不是总体处理效应；缺少抽样方差使正式合并和显著性检验被明确阻止。

## 质量检查

最终运行 `check_deliverable.py`，核对 skill 路径和契约、数据行数、来源数、分析边界、网页交互节点、页面数据与 JSON 一致性、SVG 可解析性和调用记录完整性。检查结果写入 `output/qa_report.json`；只有 `passed=true` 才发布到 GitHub Pages。
