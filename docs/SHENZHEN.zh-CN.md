# 12 个 GRiTS 工具看深圳湾

[系列总览](../README.zh-CN.md) · [English](SHENZHEN.md) · [教学 Notebook](../examples/shenzhen_bay.ipynb) · [读取指南](READING.zh-CN.md)

[总览图](../assets/shenzhen-series.zh-CN.png)从四期岸线影像开始，手机首图只保留首尾两期。十字标记 MGRS 瓦片 `49QHE` 内 **270 米见方**的样区，中心为东经 113.971149°、北纬 22.527422°。样区内的像元、覆盖中心的较大格网和附近的气象格点各自代表不同的空间范围。每条序列都保留了原有单位和时间尺度。

## 本地样本包含哪些观测

表中统计来自本例选取的归档和单点查询。返回的记录可能未通过筛选，空档则表示没有记录可供判断。历史 Landsat 只选取部分年份，没有按月设定预期观测。

### 七类基础数据

| 来源与观测量 | 合格数 / 有记录数 | 空档 |
| --- | ---: | --- |
| [Landsat](https://github.com/ottoKae/LandSat-GRiTS) · 红光与近红外覆盖 | 7 个年份的 23 / 43 景 | 不规则选景 |
| [S2](https://github.com/ottoKae/S2-GRiTS) · 逐景 NDVI | 58 / 72 个日期 | 108 个月中有 36 个月无记录 |
| [S1](https://github.com/ottoKae/S1-GRiTS) · 月度 VV 和 VH，dB | 105 / 106 个月 | 108 个月中有 2 个月无记录 |
| [AEF](https://github.com/ottoKae/AEF-GRiTS) · 相对 2017 年的余弦相似度 | 9 / 9 年 | 9 年均有记录 |
| [NTL](https://github.com/ottoKae/NTL-GRiTS) · 夜光辐亮度，nW cm⁻² sr⁻¹ | 84 / 107 个窗口 | 108 个窗口中有 1 个无记录 |
| [S3](https://github.com/ottoKae/S3-GRiTS) · 日间地表温度，°C | 41 / 90 个窗口 | 92 个窗口中有 2 个无记录 |
| [ERA5](https://github.com/ottoKae/ERA5-GRiTS) · 2 米气温，°C | 108 / 108 个窗口 | 108 个窗口均有记录 |

**哪些观测能放在一起看？** 2017 年 1 月至 2025 年 12 月，S1 雷达和 S2 光学同时合格的有 55 个月，只有雷达合格的有 50 个月，只有光学合格的有 3 个月。加入 NTL、S3 和 ERA5，把时间范围收窄至 2018 年 5 月至 2025 年 12 月，**92 个月中有 25 个月**五类数据均合格。其中只有 **6 个月**的光学成像日期落在当月 1 至 5 日，即便这时各项观测的时刻也可能不同。年度嵌入和稀疏选取的 Landsat 均不计入这次按月匹配。

### 增加的五项核查

| 工具与本次覆盖范围 | 经核对的记录 | 如何读图 |
| --- | --- | --- |
| [HLS-GRiTS](https://github.com/ottoKae/HLS-GRiTS) · 同一 270 米样区 | 2017–2025 年 766 景中 241 景合格 | 108 个月均有候选，84 个月有合格 NDVI |
| [S5P-GRiTS](https://github.com/ottoKae/S5P-GRiTS) · 样区中心所在格点 | 2018 年 7 月起，6,261 个候选资产中有 198 个有效 NO₂ 读数 | 90 个五日窗口中有 73 个可计算中位数 |
| [PS-GRiTS](https://github.com/ottoKae/PS-GRiTS) · 同一 270 米样区 | 2025 年本地选取 23 景，覆盖 12 个月 | 柱高为当月已核验的选景数，不能据此推断重访频率 |
| [LiDAR-GRiTS](https://github.com/ottoKae/LiDAR-GRiTS) · 15.36 公里图幅 | 2021 年 GEDI 有 11 个观测日，ATL08 有 5 个 | 格内数字为各月有记录的 UTC 天数。深色空格为 0 天 |
| [PhenoCam-GRiTS](https://github.com/ottoKae/PhenoCam-GRiTS) · 同一图幅 | 2026-10-23 UTC 的目录快照含 1,087 个站点，图幅内 0 个 | 最近站点距样区中心约 666 公里，保留覆盖核查结果，不绘制异地绿度 |

**怎样得到 89 个月？** 两种光学样本共同合格 53 个月，仅 S2 合格 5 个月，仅 HLS 合格 31 个月，另有 19 个月两者均无合格读数。HLS 也使用 Sentinel-2 影像，两行不能视作两次独立观测。图中共用 0–0.5 的 NDVI 刻度，未拼接、补值或跨传感器平均。若把 HLS 与 S5P 也纳入原来的五类月度匹配，2018 年 7 月至 2025 年 12 月有 **22 / 90 个月**七项均合格。同月只表示时间标签落在同一日历月。

<details>
<summary>复核五项补充数据的空间范围、样本和质量规则</summary>

**HLS 光学序列。** 通过 Earth Engine 读取 NASA HLS v2.0 [L30](https://doi.org/10.5067/HLS/HLSL30.002) 和 [S30](https://doi.org/10.5067/HLS/HLSS30.002)，筛选 `T49QHE_` 开头的影像。沿用 EPSG:32649 上的 30 米原生格网，左上角为 (799980, 2500020)。从第 188 行、第 184 列取 9 × 9 个像元，行列从 0 起算。逐景读取红光 B4 及近红外 B5（L30）或 B8A（S30），使用平台返回的反射率，不重复缩放。

剔除缺失值、Fmask 255、云、邻云和云影（第 1、2、3 位，最低位为 0）。要求红光和近红外均有限、非负且和大于 0。逐像元计算 `(近红外 − 红光) / (近红外 + 红光)`。有效像元至少 65 个才取空间中位数。L30 通过 79 / 228 景，S30 通过 162 / 538 景。每月对合格逐景中位数再取中位数，同日不同景分别计入。用 HLS-GRiTS 的 [掩膜](https://github.com/ottoKae/HLS-GRiTS/blob/main/src/hlsgrits/cloud_mask.py)和[指数](https://github.com/ottoKae/HLS-GRiTS/blob/main/src/hlsgrits/indices.py)复核，未套用其他案例的整景云量上限。

**大气背景。** 在 [Sentinel-5P OFFL L3 NO₂](https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_S5P_OFFL_L3_NO2) 中，按 UTC 资产起始时间取每月 1–5 日。按 S5P-GRiTS 的 0.01° 目标格网定位到 (113.975° E, 22.525° N)。取 `tropospheric_NO2_column_number_density` 未被掩膜且有限的读数，包括有效的零值和负值。按资产取窗口中位数，由 mol m⁻² 乘 10⁶ 换成 µmol m⁻²。采样间距不代表仪器足迹大小。候选资产可以仅有外包框相交，2025 年 12 月的 71 个候选中只有 1 个在此有效。

**PlanetScope 选景。** Planet Labs 的 12 景 SR8 与 11 景 SR4 来自已有的本机选片。核验交付清单、文件摘要、实际日期和掩膜。把原生像元中心变换到样区坐标系，取落在边界内的像元，不对影像重采样。核对红光和近红外的有效覆盖及 [UDM2](https://docs.planet.com/data/imagery/udm/) 清晰标志，每景至少 80% 合格。柱图仅汇总当地归档中符合条件的选景数量，不提供影像、光谱值、逐景标识或资产链接。

**激光雷达。** 按图幅外缘 `(799980, 2484660, 815340, 2500020)` 选取中心或代表点，西、南含边界，东、北不含。核对 LiDAR-GRiTS 的活动分区和唯一观测标识。2021 年有 12,875 个 [GEDI02_A V003](https://data.nasa.gov/dataset/gedi-l2a-elevation-and-height-metrics-data-global-footprint-level-v003) 足迹及 2,229 个 [ATL08 V007](https://nsidc.org/data/atl08/versions/7) 分段。前者有 4,718 个满足 `quality_flag=1` 且 `degrade_flag=0`，后者有 1,368 个具有有限的 `h_canopy`。观测日按全部命中记录去重，不能解读成合格冠层高度日。270 米样区内没有 GEDI 足迹中心，只有 2021-12-01 的 2 个 ATL08 分段。2006 年 [GLAH14 V034](https://nsidc.org/data/glah14/versions/34) 在图幅内没有记录。

**物候相机。** 复核本地 [PhenoCam Network 站点目录](https://phenocam.nau.edu/api/cameras/)两页快照，以站名去重，按相机经纬度检查图幅。最近距离按 WGS84 椭球测地线计算。结论只适用于这份站点快照，未将图幅外的相机当作样区实测。

</details>

## 运行案例

下列命令与 Notebook 演示[七类基础数据](../assets/shenzhen-seven.zh-CN.png)的读取与同月匹配。上面的五项补充核查各有独立的归档或采样方法。

在仓库根目录用 Python 3.12 运行。前两条命令只需标准库，全程离线，无需账户。[双语 Notebook](../examples/shenzhen_bay.ipynb) 演示如何比较时间覆盖，默认使用**模拟数据**。

```sh
python examples/series.py --find temperature
python examples/series.py --demo --month 2025-12
```

### 使用本地观测

以下命令需要相应的归档或单点导出文件。可以为各项目分别准备运行环境。从本仓库根目录执行，替换示例路径，输出放在**版本控制范围外新建的私有空目录**中。示例使用 UTF-8 终端和同级目录。只运行已有输入对应的导出命令即可。

```sh
mkdir ../local-exports
python examples/shenzhen_bay/read_cubes.py --s1 S1_ROOT --s2 S2_ROOT --scl SCL_ROOT --aef AEF_ZARR > ../local-exports/fine.json
python examples/shenzhen_bay/read_landsat.py STORE_A STORE_B > ../local-exports/landsat.json
python examples/shenzhen_bay/read_context.py POINT_EXPORTS > ../local-exports/context.json
python examples/series.py --input ../local-exports
python examples/series.py --input ../local-exports --month 2025-12
```

**比较共同月份。** `expected` 是各来源共同的预期月份数，`any_pass` 表示至少一种来源合格，`all_pass` 表示每种都合格。`months` 只列出全部合格的月份。缺少输入时会列出来源。

```sh
python examples/series.py --input ../local-exports --overlap s1 s2
python examples/series.py --input ../local-exports --overlap s1 s2 ntl s3 era5
```

- [读取固定样区](../examples/shenzhen_bay/read_cubes.py)用到 GRiTS-Resolver，可选 AEF-GRiTS。提供 S1 和 S2 目录根路径、与光学配套的 SCL 根路径，年度 Zarr 路径可选。配套库迁移后，可按 `companion.json` 中记录的原始顺序和路径原文提供 `--old-roots OLD_S2 OLD_SCL`。
- [检查 Landsat 覆盖](../examples/shenzhen_bay/read_landsat.py)用到 LandSat-GRiTS。提供该瓦片一个或多个已写入完成的 Zarr 库。同日相邻行的场景按各自编号统计。
- [筛选单点结果](../examples/shenzhen_bay/read_context.py)调用相应的 NTL、S3 和 ERA5 项目，只读取本地导出文件。在 12 月查询命令中加上 `--source s1 --records` 可单独看雷达，去掉 `--month` 可检查整个时段。[智能体指南](AGENT.zh-CN.md)解释各项状态。

**复核示例。** 2025 年 12 月的 S1 中位数为 +0.43 和 −8.95 dB。ERA5 有 5 次合格取样，中位数为 23.18 °C。SLSTR 的 11 个候选过境均未通过筛选，该窗口无法计算地表和空气的温差。复现历史统计需要匹配输入和选样规则。仓库提供图件、方法与示例代码，原始观测留在本地。

### 准备单点输入

[查询构造函数](../examples/shenzhen_bay/queries.py)描述一个位置的取样请求，不提交任务。实际请求前请核对账户授权、服务条款和额度，凭据和响应内容只在本地保存。

- **Earth Engine**　把初始化后的客户端传给 `earth_engine(ee, "ntl", 2017, 2020)`。`ntl` 每三年一段，`era` 每年一段，取至 2025 年，右端年份不含在内。仅在授权范围内求值。将含 `collection`、`projection` 和 `rows` 的字典存为 JSON，路径按起止日期命名，如 `POINT_EXPORTS/ntl/2017-01-01_2020-01-01.json` 和 `POINT_EXPORTS/era/2017-01-01_2018-01-01.json`。
- **Copernicus Data Space Ecosystem（CDSE）**　`sentinel_hub("2025-12")` 构造单格 Process API 请求。每个授权月份将 `{"request": body, "rows": userdata["pixels"][0]}` 写成 JSON 存入 `POINT_EXPORTS/s3/YYYY-MM.json`。`body` 是当次请求体，`userdata` 是返回的 JSON 对象。保留空结果，勿写入 HTTP 请求头。

## Landsat 历史影像

本地 20 个库只选取 **1973、1978、1979、2001、2010、2011、2025** 七个年份。逐像元检查红光和近红外波段是否都存在、数值有限且归档标识有效。覆盖至少 80% 时纳入。仅凭覆盖比例无法判断是否无云。

| 数据级别 | 49QHE 库的窗口 | 合格景数 |
| --- | --- | ---: |
| MSS L1，60 m | `94, 92, 4, 4`，取中心严格位于样区内部的像元，覆盖西北角 240 米见方区域 | 19 / 30 |
| TM、ETM+、OLI L2，30 m | `188, 184, 9, 9`，完整覆盖 270 米见方样区 | 4 / 13 |

每幅地图宽 15.36 km，北向上，从行列零点起读。按近红外、红光、绿光顺序显示，截断并归一化后取 0.82 次方。首景使用数字量化值，后三景按资产比例系数和偏移量还原反射率，统一拉伸。配色只用于展示，跨数据级别时不能仅凭颜色判断变化幅度。

| 日期 | Collection 2 场景 | 按显示通道排列的范围 |
| --- | --- | --- |
| 1973-12-25 | `LM01_L1TP_131044_19731225_02_T2` | 13–112、28–90、40–75 |
| 2001-11-20 | `LE07_L2SP_122044_20011120_02_T1` | 0.008–0.400、0.016–0.260、0.022–0.230 |
| 2010-12-23 | `LT05_L2SP_122044_20101223_02_T1` | 同上 |
| 2025-12-08 | `LC09_L2SP_122044_20251208_02_T1` | 同上 |

## 环境背景

每月只取 **UTC 1 至 5 日**合格值的中位数，保留候选数。没有合格值就留空。五日取样不能代表全月平均水平。下面三类数据的格网均大于 270 米见方的样区。

- **夜光**　Earth Engine `NASA/VIIRS/002/VNP46A2`，15″ 原生格网 `h29v06` 的第 1793 行、第 953 列。直接使用 `DNB_BRDF_Corrected_NTL` 已提供的物理单位，不补值、不重复缩放。要求辐亮度有效，强制质量标志为 0，雪标志为 0。`QF_Cloud_Mask` 第 0 位为 0，第 4–5 位组成的值至少为 2，第 6–10 位均为 0。用 NTL-GRiTS 核对位置和强制质量。529 条日记录中 **205 条**合格，2022 年 8 月无记录。
- **地表温度**　CDSE Sentinel-3 SLSTR L2，`_NT_` 产品。查询经纬度范围 `[113.97, 22.52, 113.98, 22.53]` 的 0.01° 单格，最近邻取样。用 S3-GRiTS 解析产品名。在各窗口内按平台、周期和相对轨道分组，同一帧优先选处理基线较高、创建较晚的版本。要求恰好一帧覆盖目标，地表温度为有限正值，不确定度为有限非负值，`CONFIDENCE` 第 10 位为 1，第 5、8、9、11、14、15 位均为 0。此处只使用服务提供的标志，未使用完整条带的贝叶斯质量层。**1,005 行**归并为 **997 个候选过境**，其中 **68 个**合格，2020 年 3、4 月无记录。
- **气温**　Earth Engine `ECMWF/ERA5/HOURLY`，东经 114°、北纬 22.5° 的 0.25° 再分析格点，全球第 270 行、第 456 列。取 06 UTC（深圳时间 14:00）的 `temperature_2m`。用 ERA5-GRiTS 把这个格点临时导出为站点格式 CSV，核对格点、UTC 时间、单位和读数。**540 次**取样全部合格，代表区域再分析。两条温度序列均以 K 减去 273.15 换算为 °C。

## 固定样区的三种时间尺度

图中三列分别来自 S2-GRiTS 的逐景反射率与分类层、S1-GRiTS 的月合成和 AEF-GRiTS 的年度向量。三个项目独立建库。本案例在固定的 270 m 见方样区内比较三个时间尺度。

<p align="center">
  <a href="../assets/shenzhen-bay.zh-CN.png">
    <picture>
      <source media="(max-width: 600px)" srcset="../assets/shenzhen-bay-mobile.zh-CN.png">
      <img src="../assets/shenzhen-bay.zh-CN.png" width="100%" alt="深圳湾同一块 270 米见方的样区，2017 至 2025 年有 58 个日期的 NDVI、105 个月的 VV 和 VH、9 年的嵌入相似度。">
    </picture>
  </a>
</p>

**图例**　白框标出同一块地，白圈对应地图的日期。绿点是 NDVI，蓝线与橙线是 VV、VH 后向散射（dB），紫柱是年度嵌入与 2017 年的余弦相似度。

### 观测日历

<p align="center">
  <a href="../assets/shenzhen-bay.zh-CN.png">
    <picture>
      <source media="(max-width: 600px)" srcset="../assets/shenzhen-calendar-mobile.zh-CN.png">
      <img src="../assets/shenzhen-calendar.zh-CN.png" width="100%" alt="深圳湾同一白框，2017 至 2025 年所选本地记录中有 58 个光学日期、105 个雷达月份、9 个年度嵌入通过质控。点击查看三条时间序列。">
    </picture>
  </a>
</p>

**图例**　白框是固定样区。日历中亮格表示合格，橙叉表示未通过筛选，深色格表示本地样本没有记录。光学每月最多选一景，雷达按月合成，嵌入按年比较。日历颜色表示观测是否可用。

[打开曲线](../assets/shenzhen-bay.zh-CN.png) · [查看横图](../assets/shenzhen-calendar.zh-CN.png) · [查看竖图](../assets/shenzhen-calendar-mobile.zh-CN.png)

**为什么两种空档要分开？**　2025 年 6 月没有雷达归档，2025 年 2 月则有月记录但没有合格像元。前者要回查目录与归档范围，后者要检查掩膜、观测数与质量规则。两种情况都不能填成 0 dB。

## 复核深圳湾图件

[三组时间序列](../assets/shenzhen-bay.zh-CN.png)的分母是本地选取的观测。要判断卫星重访频率或其他影像是否可用，还需查询相应产品目录。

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

The AlphaEarth Foundations Satellite Embedding dataset is produced by Google and Google DeepMind. [数据指南](https://developers.google.com/earth-engine/guides/aef_on_gcs_readme)注明 CC BY 4.0。本例对 [Satellite Embedding V1](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_SATELLITE_EMBEDDING_V1_ANNUAL) 做了裁剪、伪彩色显示和余弦相似度统计。各项输入分别遵循来源条款。

四期历史影像来自 [USGS Landsat Collection 2](https://www.usgs.gov/landsat-missions/landsat-collection-2-quality-assessment-bands)，经 Microsoft Planetary Computer 获取。夜光采用 NASA Black Marble [VNP46A2 第 2 版](https://ladsweb.modaps.eosdis.nasa.gov/filespec/VIIRS/2/VNP46A2_v2.0.fs)，通过 [Earth Engine](https://developers.google.com/earth-engine/datasets/catalog/NASA_VIIRS_002_VNP46A2) 取样。地表温度取自 [CDSE SLSTR L2](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Data/S3SLSTRL2.html)，参阅 [SLSTR 产品说明](https://sentiwiki.copernicus.eu/web/slstr-products)。

气温采用 [Copernicus Climate Change Service 的 ERA5 单层小时数据](https://doi.org/10.24381/cds.adbb2d47)，通过 [Earth Engine](https://developers.google.com/earth-engine/datasets/catalog/ECMWF_ERA5_HOURLY) 取样、换算和汇总。Contains modified Copernicus Climate Change Service information 2017–2025. Neither the European Commission nor ECMWF is responsible for any use that may be made of this information.

本仓库自有软件使用 [GRiTS 非商业软件许可 1.0](../LICENSE)。不同工具、数据和派生图件各自保留适用条款与署名要求。
