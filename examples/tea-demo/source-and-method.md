# 茶园有机肥演示：来源与方法

## 数据来源

- 数据标题：*Quantitative efficacy assessments of organic fertilizers in Chinese tea gardens: responses of soil fertility and tea yield and quality*
- 作者：Chunlian Qiao、Burenbayin Xu、Yinzhan Liu、Ruimin Yan
- 仓库版本：Zenodo v1，发布于 2020-09-09
- DOI：https://doi.org/10.5281/zenodo.4019950
- 许可：CC BY 4.0
- 使用文件：`Table A2 Database.xlsx` 的 `Sheet1`
- 原文件 MD5：`f15ad645c8bda4da3d6fe28e0f2ca274`

`data/tea_lnrr_observations.csv` 是对上述工作簿的机械转换：

1. 保留原表的 `category`（改名为 `amendment_type`）、`response index`（`outcome`）和 `ln_RR`（`log_response_ratio`）；
2. 为每条响应生成稳定的 `observation_id`，为 26 个 `literature` 标签生成 `source_id`；
3. 仅增加 `outcome_group` 编码：`Shoot yield`、`Bud number`、`Bud weight` 归入“产量”；`SOM`、`pH`、`AN`、`AK`、`AP`、`TN` 归入“土壤肥力”；其余茶生化/品质指标归入“品质”。

原始文件没有解释 IOF/FOF 的代码本，因此本演示保留原代码，不对缩写含义作未经核验的扩展。

## 分析边界

该表已经给出对数响应比 `ln(处理/对照)`，但没有每条观测的均值、标准差/标准误和样本量，也未提供可区分同一论文内多次观测的唯一研究/试验点标识。因此：

- 可以计算原始观测的中位数、四分位距和正响应比例；
- 可以用这些量作描述性响应景观图；
- 不能由这张表单独计算逆方差合并效应量、置信区间、显著性、I²或发表偏倚；
- 同一来源可能贡献多个观测，观测总数 656 不等于 656 项独立研究。

如果要完成正式定量整合，应回到 26 项原始研究或包含抽样方差的完整数据，提取处理/对照均值、离散度、样本量、试验点、年份、替代比例、施用年限等信息，并使用多层/随机效应模型处理研究内相关性。
