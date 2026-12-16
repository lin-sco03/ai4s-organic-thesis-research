# 茶园有机肥响应景观分析计划

## 研究需求

有机肥论文经常把产量、品质和土壤肥力统称为“正向效果”，但三者的观测数量、指标方向和证据条件可能不同。本任务使用已公开的真实数据集，回答：

1. 数据覆盖哪些产量、品质和土壤肥力指标；
2. 两类原始肥料代码（IOF、FOF）和三个结果域的响应方向如何分布；
3. 现有数据允许做描述性展示还是正式定量合并；
4. 哪些结果可以转化为毕业论文的待检验问题，哪些结论不能从当前数据推出。

## 输入与来源

- 原始来源：Qiao C., Xu B., Liu Y., Yan R. (2020), Zenodo v1。
- DOI：https://doi.org/10.5281/zenodo.4019950。
- 使用工作表：`Table A2 Database.xlsx` / `Sheet1`；许可 CC BY 4.0；原文件 MD5：`f15ad645c8bda4da3d6fe28e0f2ca274`。
- 输入文件：`data/tea_lnrr_observations.csv`，保留原始 `category`、`response index` 和 `ln_RR`，增加稳定观测/来源 ID 与三个结果域标签。
- 来源核对与方法边界：`evidence_ledger.csv`、`source-and-method.md`。

## 定量准入检查

| 检查 | 本数据结果 | 决策 |
|---|---|---|
| 有预先计算的对数响应比 | 是 | 可做描述性分布 |
| 有处理/对照均值与抽样方差 | 否 | 不计算 lnRR 方差或逆方差合并效应 |
| 可区分试验点与同一文献内的独立研究 | 否 | 不按 656 条观测当作独立研究推断 |
| 比较基准足以统一为等氮/等碳 | 否，台账记为 `unclear` | 不进入等氮/等碳定量综合 |

因此执行 `response_landscape.py`，分析类型固定为 `descriptive_only`。

## 统计与可视化规则

- 统计单元是原始工作表中的响应观测；文献数量只作为来源标签数报告。
- 用 `ln(处理/对照)` 表示对数响应比；`exp(中位 lnRR)-1` 仅用于解释中位响应比变化。
- 按结果域、指标和肥料类别报告中位数、25%/75% 分位数、正/负/零响应比例。
- 静态图同时呈现中位数和四分位距；网页交互视图允许按结果域、肥料类别和排序方式筛选，并在选择后显示精确值。
- 不报告合并效应、标准误、置信区间、显著性、I²或发表偏倚。

## 产物

- `evidence_ledger.csv` 及校验摘要；
- `data/tea_lnrr_observations.csv` 与来源说明；
- `output/response_summary.json`、`.md`、`response_landscape.svg`；
- 网页交互数据 `docs/assets/response-data.js` 与交互脚本；
- `report.md`、`invocation-log.md`、`output/qa_report.json`。

## 停止条件

数据行数、来源数量与汇总 JSON 不一致；SVG 无法解析；网页交互节点或本地脚本缺失；页面数据与 JSON 不一致；出现未解释的占位文本时，不发布，先修复并重跑质量检查。
