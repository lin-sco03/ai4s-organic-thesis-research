# 证据台账规范

台账用于连接“论文中的一句话”和“来源中的具体位置”。普通综述可从一个轻量表开始；定量综述在此基础上增加统计数值字段。

## 最小字段

| 字段 | 用途 | 示例/约束 |
|---|---|---|
| `source_id` | 唯一来源标识 | `S001`，不得随行重复使用 |
| `citation` | 规范书目 | 作者、年份、题名、期刊/学位授予单位 |
| `doi_or_url` | 可解析定位 | 优先 DOI；无 DOI 时用稳定 URL |
| `source_status` | 来源状态 | `verified_full_text`、`abstract_only`、`secondary` |
| `study_type` | 研究设计 | 田间、盆栽、培养、调查、模型、综述等 |
| `country_region` | 地区 | 多个地点逐一记录 |
| `crop_system` | 作物/系统 | 作物、轮作、茶园等 |
| `soil_context` | 土壤边界 | 类型、初始 pH/SOC（有报告时） |
| `duration` | 年限/时期 | 原单位；不要猜均值 |
| `amendment` | 有机肥描述 | 类型、原料、工艺、养分/含水信息 |
| `control` | 比较基准 | 不施肥、化肥、等氮替代、常规实践等 |
| `comparison_basis` | 是否同基准 | `equal_N`、`equal_C`、`non_equivalent`、`unclear` |
| `outcomes` | 结果指标 | 分号分隔，保留单位 |
| `direction` | 方向 | `positive`、`negative`、`mixed`、`neutral`、`unclear` |
| `key_result` | 最小充分数字 | 效应量、范围、样本量和不确定性 |
| `locator` | 原文定位 | 页码、表号、图号或章节；不得猜页码 |
| `author_interpretation` | 作者解释 | 与“直接观测”分开 |
| `limitations` | 明确局限 | 作者和复核者分别标注 |
| `review_status` | 复核状态 | `checked`、`pending`、`conflict` |

## 轻量综述行

允许一行对应“一条来源中的一个结果域”。若同一来源的产量、SOC 和 N₂O 都进入综合，使用不同 `evidence_id` 并共享 `source_id`。若数值用于定量分析，不使用这个轻量表，改用可保留均值、标准差/标准误、样本量、单位和方差的观测级数据表。

## 编码规则

- `verified_full_text` 才能支撑精确页码、方法细节和数字；`abstract_only` 只能支撑摘要明确陈述的内容。
- 效应方向按预先定义统一。例如 lnRR>0、产量提高不自动等于环境风险降低。
- `neutral` 指作者明确报告无差异；未做检验、未报告或信息不足使用 `unclear`。
- 把矿质氮、总氮、微生物量氮分开；把 SOC、SOM、颗粒态/矿物结合态碳分开；把 N₂O、NH₃、NO₃⁻ 淋洗和总氮损失分开。
- 单位转换写入转换记录。原值缺失时留空并标记 `unclear`，不能从图中大致估读后当精确值。
- 同源多条证据不重复计入“研究数量”。报告数量时分别给出研究、试验点和观测数。

## 质量与适用性记录

无需给普通论文综述套用临床试验评分表。至少核查：处理/对照定义、重复与随机化、试验时长、测定方法、基线与协变量、缺失/脱落、统计单元、效应离散度、结果是否选择性报告，以及是否直接回答当前作物和土壤条件。

## 复核失败情形

- `doi_or_url` 为空且无规范来源；
- `verified_full_text` 没有 `locator`；
- `comparison_basis` 为 `unclear`，但结论使用了“等氮条件下”等表述；
- 同一条 `source_id` 被当成多个独立研究；
- 结果单位缺失，或把相关关系写入因果机制栏。
