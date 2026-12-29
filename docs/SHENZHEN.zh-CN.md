# 深圳湾的九年观测

[系列总览](../README.zh-CN.md) · [读取指南](READING.zh-CN.md) · [English](SHENZHEN.md)

图中三列分别来自 S2-GRiTS 的逐景反射率与分类层、S1-GRiTS 的月合成和 AEF-GRiTS 的年度向量。三个项目独立建库。本案例在固定的 270 m 见方样区内比较三个时间尺度。

<p align="center">
  <a href="../README.zh-CN.md#深圳湾的三种时间尺度">
    <picture>
      <source media="(max-width: 600px)" srcset="../assets/shenzhen-calendar-mobile.zh-CN.png">
      <img src="../assets/shenzhen-calendar.zh-CN.png" width="100%" alt="深圳湾同一白框，2017 至 2025 年所选本地记录中有 58 个光学日期、105 个雷达月份、9 个年度嵌入通过质控。点击查看三条时间序列。">
    </picture>
  </a>
</p>

**图例**　白框是固定样区。日历中亮格表示合格，橙叉表示未通过筛选，深色格表示本地样本没有记录。光学每月最多选一景，雷达按月合成，嵌入按年比较。日历颜色表示观测是否可用。

[打开曲线](../README.zh-CN.md#深圳湾的三种时间尺度) · [查看横图](../assets/shenzhen-calendar.zh-CN.png) · [查看竖图](../assets/shenzhen-calendar-mobile.zh-CN.png)

**为什么两种空档要分开？**　2025 年 6 月没有雷达归档，2025 年 2 月则有月记录但没有合格像元。前者要回查目录与归档范围，后者要检查掩膜、观测数与质量规则。两种情况都不能填成 0 dB。

## 复核深圳湾图件

[三组时间序列](../README.zh-CN.md#深圳湾的三种时间尺度)的分母是本地选取的观测。要判断卫星重访频率或其他影像是否可用，还需查询相应产品目录。

### 定位窗口

采用北向上的 UTM 格网，EPSG:32649，单位为米。边界按西、南、东、北四条外缘排列。窗口从零起算，参数依次为 `(起始行, 起始列, 高, 宽)`。

| 图层 | 样区窗口 | 地图窗口 |
| --- | --- | --- |
| AEF、S2 10 m | `564, 552, 27, 27` | `342, 0, 1089, 861` |
| S1 30 m | `1197, 991, 9, 9` | `1123, 807, 363, 287` |

- 10 m 格网左上角为 `(799980, 2500020)`，雷达格网左上角为 `(775770, 2530290)`。列向东增加，行向南增加。
- **样区**边界为 `(805500, 2494110, 805770, 2494380)`，三组读数使用这一固定边界。**地图**范围为 `(799980, 2485710, 808590, 2496600)`，宽 8.61 km、高 10.89 km。样区外的像元只供定位。
- 光学反射率保留原格网，SCL 按像元中心最近邻采样。映射到 10 m 像元后，分类信息仍来自原来的 20 m 单元。

### 地图配色

以下按红、绿、蓝三个显示通道的顺序给出范围。先按范围截断并线性映射到 0–1，仅对 S2 再做幂变换。拉伸只用于制图。

- **S2 · 2025 年 12 月 9 日。** 场景 `S2C_T49QHE_20251209T030126_L2A`，目录 UTC 为 `2025-12-09T03:11:53.054Z`。B04、B03、B02 地表反射率统一用 0.021–0.265，指数 0.63。地图中 937,629 个像元有 937,485 个通过 SCL 4/5/6 和三波段有效性筛选。
- **S1 · 2025 年 12 月。** `49QHE_ASCENDING_TK11` 的 RTC 月合成。依次显示 VH [−24, 0]、VV [−22, 4]、VV − VH [1, 14]，单位 dB。104,181 个像元均合格，每个像元有 2–4 次观测。原图中每个雷达像元沿两个方向各占三个显示像素。
- **AEF · 2025 年。** A02 [−0.19, 0.32]、A16 [−0.25, 0.38]、A09 [−0.23, 0.24]。937,629 个向量均合格。地图用三个维度着色，时序计算使用全部 64 维。

### 复算数值


1. **光学。** 以集合、瓦片、场景编号配对各组。先去掉源数据的无效值，再从 `source_assets_json` 中红光与近红外对应的资产读取 `scale`、`offset`。本批为 `DN × 0.0001 − 0.1`。要求两波段的反射率有限、非负、和大于零，且 SCL 属于 4/5/6。729 个像元至少 584 个合格时，取各像元 NDVI 的中位数。图示日期有 729 个合格像元，结果为 **0.127**。
2. **雷达。** 本批要求两个 dB 通道都为有限值且 `n_obs > 0`。在同一掩膜上分别取中位数，81 个像元至少 65 个合格。2025 年 12 月有 81 个合格像元，结果为 **+0.43 和 −8.95 dB**。月标签代表自然月，不能据此推断某次过境时刻。
3. **嵌入。** 每个年份从当年 1 月 1 日起，到次年 1 月 1 日前结束。把有限且非零的向量与 2017 年同位置向量配对，逐对计算点积除以两个向量长度的乘积。至少有 584 对时取中位数。各年均有 729 对，中位数从 2017 年的 **1.000** 变为 2025 年的 **0.624**。

## 复核时的注意事项

- 先核对坐标系、仿射变换和边界。雷达窗口边长为奇数，中心为第 1201 行、第 995 列，行列从 0 起算。
- 每项统计都保留对应的合格像元数。原始值和质量掩膜一起读，时间轴上区分未归档与未通过质控。
- 用[首页脚本](../README.zh-CN.md#脚本示例)核对雷达窗口。年度向量另从 [AEF-GRiTS](https://github.com/ottoKae/AEF-GRiTS/blob/main/README.zh-CN.md) 读取，核对原生格网与 A00–A63 的顺序。复算需要相同的本地记录，本仓库仅提供汇总图和方法。

## 署名

Contains modified Copernicus Sentinel data 2017–2025. 参阅 [Copernicus 署名要求](https://documentation.dataspace.copernicus.eu/FAQ.html)、[NASA OPERA RTC 产品指南](https://hyp3-docs.asf.alaska.edu/guides/opera_rtc_product_guide/)、[Sentinel-2 处理指南](https://sentiwiki.copernicus.eu/web/s2-processing)。

The AlphaEarth Foundations Satellite Embedding dataset is produced by Google and Google DeepMind. [数据指南](https://developers.google.com/earth-engine/guides/aef_on_gcs_readme)注明 CC BY 4.0。本例对 [Satellite Embedding V1](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_SATELLITE_EMBEDDING_V1_ANNUAL) 做了裁剪、伪彩色显示和余弦相似度统计。各项输入分别遵循来源条款。[软件包元数据](../pyproject.toml)尚未声明软件许可。
