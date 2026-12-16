# 有机肥—植物—土壤论文研究助手

一个面向有机肥、植物与土壤方向毕业论文的 AI4S skill。它把宽泛选题转成可追溯的研究问题、证据台账、定量准入判断、可复现分析和公开可视化报告。

- **GitHub 仓库**：https://github.com/lin-sco03/ai4s-organic-thesis-research
- **在线交互报告**：https://lin-sco03.github.io/ai4s-organic-thesis-research/
- **可直接填写的提交信息**：[SUBMISSION.md](SUBMISSION.md)

## 评分重点对应的项目证据

| 评价维度 | 仓库中的可核查产物 |
|---|---|
| 工作流建立 | [`skills/organic-thesis-research/SKILL.md`](skills/organic-thesis-research/SKILL.md)，明确任务目标、输入数据规范、分析门控、绘图步骤、质量检查和输出格式 |
| 工作流调用 | [`analysis-plan.md`](examples/tea-demo/analysis-plan.md) 与 [`invocation-log.md`](examples/tea-demo/invocation-log.md)，记录研究需求、实际命令、决策、产物和限制 |
| 分析与可视化 | 原始/派生 CSV、3 个分析脚本、页面数据与质量检查脚本、汇总 JSON、静态 SVG 和可复现报告 |
| Pages 展示 | 方法、结果、局限、数据归属、静态 SVG、筛选/排序/选点交互图和结果明细表 |

## Skill 能做什么

- 把选题收窄成对象、干预、对照、结果与边界清楚的研究问题；
- 用统一证据台账记录来源、研究设计、肥料/对照、比较基准、关键数字和原文定位；
- 按养分同步供应、土壤碳与结构、根际微生物、品质形成和环境风险组织机制；
- 只有报告处理/对照均值、离散度和样本量时，才用 `lrr_meta.py` 计算 lnRR 与逆方差固定效应基线；
- 只有预先计算的对数响应比时，用 `response_landscape.py` 做描述性响应景观，不生成置信区间或显著性；
- 检查项目文件、数据一致性、网页交互与占位文本，再生成可公开报告。

## 安装为 Codex skill

```powershell
Copy-Item -Recurse -Force `
  .\skills\organic-thesis-research `
  "$env:USERPROFILE\.codex\skills\organic-thesis-research"
```

之后直接调用：

```text
使用 $organic-thesis-research，把我的有机肥—土壤—作物选题整理成可追溯的毕业论文分析计划。
```

## 包结构

```text
skills/organic-thesis-research/    标准项目内 skill
├── SKILL.md                       工作流入口与输入/执行/输出契约
├── agents/openai.yaml
├── references/                    证据台账与论文写作方法
├── scripts/                       分析、页面数据与交付检查脚本
└── assets/                        CSV 模板
examples/tea-demo/
├── analysis-plan.md               预注册式分析计划
├── invocation-log.md              skill 实际调用记录
├── report.md                      完整中文分析报告
├── source-and-method.md           数据来源与转换方法
├── data/                          真实输入 CSV
└── output/                        JSON、Markdown、SVG 与质控报告
docs/                              GitHub Pages 静态站与交互图表源码
SUBMISSION.md                      作业提交字段与项目说明
```

## 真实数据分析

演示使用 Qiao 等（2020）公开的 [Zenodo 茶园有机肥数据集](https://doi.org/10.5281/zenodo.4019950)，许可 CC BY 4.0：

- 656 条响应观测，来自 26 个文献标签；
- 正响应比例 76.1%，总体 lnRR 中位数 0.0933，对应中位响应比变化 9.8%；
- 土壤肥力、产量、品质的正响应比例分别为 83.6%、92.7%、65.6%；
- 原表没有逐条观测的抽样方差与独立试验点标识，因此 skill 阻止正式 meta-analysis，只输出描述性结果。

网页允许按结果域、肥料类别和排序方式筛选，并查看每个“指标 × 肥料类别”的 n、中位数、四分位距和正响应比例。

## 复现全部演示

脚本只依赖 Python 3 标准库；以下命令在仓库根目录使用 Python 3.10 或更高版本运行：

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

质量检查结果写入 [`qa_report.md`](examples/tea-demo/output/qa_report.md) 和 `qa_report.json`。检查内容覆盖 skill 路径与契约、数据行数、来源数量、分析边界、网页节点、页面数据同步、SVG 和调用记录。

## 引用与许可

- 本项目代码与说明文档采用 [MIT License](LICENSE)。
- 茶园演示数据来自 Qiao 等（2020），采用 CC BY 4.0；详见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
- 本项目用于研究流程支持，不替代原始实验记录、导师指导、统计分析审查或学术规范检查。
