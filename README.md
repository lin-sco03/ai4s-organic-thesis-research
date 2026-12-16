# 有机肥—植物—土壤论文研究助手

一个面向有机肥、植物和土壤方向毕业论文的 Codex skill。它把宽泛选题转成可追溯的证据工作流，而不是直接生成看似完整却无法核对的综述。

在线项目页：https://lin-sco03.github.io/ai4s-organic-thesis-research/

## 这个 skill 做什么

- 把选题收窄成对象、干预、对照、结果与边界清楚的研究问题；
- 用统一证据台账记录来源、研究设计、肥料/对照、比较基准、关键数字和原文定位；
- 按养分同步供应、土壤碳与结构、根际微生物、品质形成和环境风险组织机制；
- 在数据可比且报告抽样方差时，计算 lnRR 与逆方差基线并画森林图；
- 在只有响应比或方向时，只做描述性响应景观，不伪造置信区间或显著性；
- 把证据映射到论文大纲、论证矩阵、图表和答辩问题。

完整说明见 [`organic-thesis-research/SKILL.md`](organic-thesis-research/SKILL.md)。

## 安装为 Codex skill

把内层 `organic-thesis-research` 文件夹复制到 Codex skills 目录：

```powershell
Copy-Item -Recurse -Force `
  .\organic-thesis-research `
  "$env:USERPROFILE\.codex\skills\organic-thesis-research"
```

之后可以直接要求 Codex：

```text
使用 $organic-thesis-research，把我的有机肥—土壤—作物选题整理成一份可追溯的毕业论文证据计划。
```

## 包结构

```text
organic-thesis-research/          可复制到 ~/.codex/skills 的内层 skill
├── SKILL.md
├── agents/openai.yaml
├── references/                   证据台账与综述写作方法
├── scripts/                      3 个仅依赖 Python 3 标准库的脚本
└── assets/                       CSV 模板
examples/tea-demo/                 使用公开数据的完整演示
docs/                              GitHub Pages 项目展示页
```

## 实际演示

演示使用 Zenodo 上一份 CC BY 4.0 的茶园有机肥数据集（DOI: [10.5281/zenodo.4019950](https://doi.org/10.5281/zenodo.4019950)）：

- 原始观测：656 条，来自 26 个文献标签；
- 描述性结果：正响应比例为 76.1%，总体 lnRR 中位数为 0.0933，对应响应比变化 9.8%；
- 土壤肥力、产量、品质三组的正响应比例分别为 83.6%、92.7% 和 65.6%；
- 因为原表没有逐条观测的抽样方差和独立试验点标识，本演示没有计算合并效应、置信区间或显著性。

复查结果：

- [演示报告](examples/tea-demo/report.md)
- [响应景观图](examples/tea-demo/output/response_landscape.svg)
- [数据来源与方法](examples/tea-demo/source-and-method.md)

运行演示：

```powershell
python .\organic-thesis-research\scripts\response_landscape.py `
  .\examples\tea-demo\data\tea_lnrr_observations.csv `
  --output-dir .\examples\tea-demo\output `
  --title "有机肥对茶园产量、品质与土壤肥力的响应景观"
```

## 脚本

```powershell
# 校验证据台账并生成摘要
python .\organic-thesis-research\scripts\evidence_matrix.py .\ledger.csv --output-dir .\out

# 有处理/对照均值、标准差与样本量时，计算 lnRR 与固定效应基线
python .\organic-thesis-research\scripts\lrr_meta.py .\observations.csv --output-dir .\out

# 只有预先计算的对数响应比时，输出描述性响应景观
python .\organic-thesis-research\scripts\response_landscape.py .\responses.csv --output-dir .\out
```

`lrr_meta.py` 是透明、可复核的逆方差固定效应基线；正式毕业论文仍应处理研究内相关性、随机效应/多层结构、发表偏倚和敏感性分析。

## 引用与许可

- 本项目代码与说明文档采用 [MIT License](LICENSE)。
- 茶园演示数据来自 Qiao 等（2020），采用 CC BY 4.0；详细归属见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
- 本项目用于研究流程支持，不替代原始实验记录、导师指导、统计分析审查或学术规范检查。
