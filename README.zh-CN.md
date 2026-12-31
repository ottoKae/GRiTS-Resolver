<p align="center">
  <img src="assets/grits-data-cubes.svg" width="313" alt="GRiTS Data Cubes">
</p>
<p align="center">
  <strong>用卫星、气象和地面观测追踪多年变化</strong><br>
  <em>Gridded Time Series · 本地数据立方体</em>
</p>
<p align="center"><strong>简体中文</strong> · <a href="README.md">English</a></p>

<p align="center"><a href="#深圳湾多源时间序列">深圳湾</a> · <a href="#选择数据工具">12 个工具</a> · <a href="#快速开始">快速开始</a> · <a href="docs/specification/README.zh-CN.md">规范</a> · <a href="docs/LICENSING.zh-CN.md">非商业许可</a></p>

---

🛰️ **[GRiTS Data Cubes](#选择数据工具)**　选一个数据源，按位置和时间在本地建库。<br>
📦 **[GRiTS-Resolver](#grits-resolver)**　读取并对齐已有的 Sentinel-1 和 Sentinel-2 数据。

## 深圳湾多源时间序列

**12 个工具看深圳湾。** Landsat 记录了 1973 至 2025 年间的岸线变化。沿着图中的十字往下看，2017–2025 年的 108 个月里，S2 样本有 58 个月通过筛选，HLS 又覆盖了 31 个月。两者合计有 **89 个月**可读到 NDVI。

<p align="center">
  <a href="assets/shenzhen-series.zh-CN.png">
    <picture>
      <source media="(max-width: 600px)" srcset="assets/shenzhen-series-mobile.zh-CN.png">
      <img src="assets/shenzhen-series.zh-CN.png" width="100%" alt="深圳湾 Landsat 岸线与八组跨年时序。S2 和 HLS 合计覆盖 89 个月。下方列出 23 景 PlanetScope 选片、GEDI 与 ATL08 观测日。图幅内没有匹配的 PhenoCam 站点。">
    </picture>
  </a>
</p>

**图例**　十字标记 270 米见方样区。两行 NDVI 使用同一刻度，分别统计。HLS 也使用 Sentinel-2 影像。末四行在各自格网上取每月 1–5 日的数据。轴下的叉号表示未通过筛选，空心圆表示样本无记录。

**覆盖核查**　11 个工具提供了观测值、再分析数据或样本统计。下方按月列出 2025 年的 PlanetScope 选景数和 2021 年的激光雷达观测天数。PhenoCam 在 15.36 公里图幅内没有匹配站点。

[12 项核对结果](docs/SHENZHEN.zh-CN.md) · [样区三图对照](docs/SHENZHEN.zh-CN.md#固定样区的三种时间尺度) · [七源教学 Notebook](examples/shenzhen_bay.ipynb) · [查看大图](assets/shenzhen-series.zh-CN.png)

USGS Landsat、NASA OPERA、HLS、Black Marble 和激光雷达产品，Planet Labs 选景与 PhenoCam Network 站点目录。图中使用经处理的 Copernicus Sentinel 2017–2025 年数据与 Copernicus 气候变化服务信息。AlphaEarth Foundations 卫星嵌入数据由 Google 与 Google DeepMind 制作。[来源与署名](docs/SHENZHEN.zh-CN.md#署名)

## 选择数据工具

12 个项目可独立使用。先选观测量，再看时间粒度、格网和获取条件。点击名称进入对应项目的中文说明。

<p align="center">
  <a href="docs/specification/README.zh-CN.md">
    <picture>
      <source media="(max-width: 600px)" srcset="assets/series-flow-mobile.zh-CN.svg">
      <img src="assets/series-flow.zh-CN.svg" width="100%" alt="从 12 个项目选择数据源，保留各自的格网、时间和质量信息。Resolver 配对 S1 和 S2，其他产品用各项目接口读取。">
    </picture>
  </a>
</p>

[数据立方体规范 v0.1 草案](docs/specification/README.zh-CN.md) · [机器可读目录](docs/specification/tools.json)

[地表影像](#地表影像) · [温度与环境](#温度与环境) · [物候、高度与嵌入](#物候高度与嵌入)

### 地表影像

| 任务与工具 | 数据、格网与获取方式 |
| --- | --- |
| [S1-GRiTS](https://github.com/ottoKae/S1-GRiTS/blob/main/README.zh-CN.md)<br>雷达观测 | OPERA RTC-S1 按 MGRS 瓦片和轨道组织，读取单景或月合成 VV、VH。ASF 公开获取，Zarr 归档。 |
| [S2-GRiTS](https://github.com/ottoKae/S2-GRiTS/blob/main/README.zh-CN.md)<br>多光谱单景 | Sentinel-2 L2A 按 MGRS 瓦片组织。10、20、60 m 各层分别写入 Zarr，保留 SCL。Earth Search 免登录。 |
| [LandSat-GRiTS](https://github.com/ottoKae/LandSat-GRiTS/blob/main/README.zh-CN.md)<br>跨年代对照 | 按 MGRS 范围归档 Landsat 逐景 Zarr。区分 60 m MSS L1 与 30 m 多光谱 L2。可用 Planetary Computer，部分 AWS 路线按请求计费。 |
| [HLS-GRiTS](https://github.com/ottoKae/HLS-GRiTS/blob/main/README.zh-CN.md)<br>光学协调 | NASA HLS 将 Landsat L30 和 Sentinel-2 S30 协调到 30 m。按 MGRS 瓦片查看单景或月合成，输出 GeoTIFF、Zarr。需 Earthdata Login。 |
| [PS-GRiTS](https://github.com/ottoKae/PS-GRiTS/blob/main/README.md)<br>PlanetScope | PSScene 按景保存 TIFF，Basemap 按期和原生 Quad 建库。在线检索需 Planet 账户与 API 密钥，下载受授权和额度限制。 |

### 温度与环境

| 任务与工具 | 数据、格网与获取方式 |
| --- | --- |
| [S3-GRiTS](https://github.com/ottoKae/S3-GRiTS/blob/main/README.zh-CN.md)<br>地表温度 | Sentinel-3 SLSTR 约 1 km 条带按过境保存。原生记录进 Parquet，0.01° 目标格进 Zarr。可从 Planetary Computer 匿名取件。 |
| [ERA5-GRiTS](https://github.com/ottoKae/ERA5-GRiTS/blob/main/README.md)<br>逐小时气象 | NSF NCAR GDEX 的 ERA5 再分析。保留 0.25° 格点，按 UTC 小时读取 2 m 气温、风场等，Zarr 归档。无需 CDS 账户。 |
| [NTL-GRiTS](https://github.com/ottoKae/NTL-GRiTS/blob/main/README.zh-CN.md)<br>夜间灯光 | NASA Black Marble A1–A4 按原生 15″ 格网保存到 Zarr。区分日观测、日校正、月合成和年合成。下载需 Earthdata Login。 |
| [S5P-GRiTS](https://github.com/ottoKae/S5P-GRiTS/blob/main/README.zh-CN.md)<br>大气成分与云 | Sentinel-5P L3 按过境写入 Zarr，在 1° 窗口内以 0.01° 采样。可取 NO₂、SO₂、CO、吸收性气溶胶指数和云分数。需获授权的 Earth Engine 项目。 |

### 物候、高度与嵌入

| 任务与工具 | 数据、格网与获取方式 |
| --- | --- |
| [PhenoCam-GRiTS](https://github.com/ottoKae/PhenoCam-GRiTS/blob/main/README.zh-CN.md)<br>地面物候 | 按站点、相机视场和 ROI 读取逐日绿度表，关联照片与掩膜。Network 免登录，ORNL 的受保护文件需 Earthdata Login。 |
| [LiDAR-GRiTS](https://github.com/ottoKae/LiDAR-GRiTS/blob/main/README.zh-CN.md)<br>冠层与地形 | 用 MGRS 选区，按年将 GEDI 足迹、ATL08 沿轨分段、GLAS 观测点分别存入 GeoParquet。CMR 公开检索，下载需 Earthdata Login。 |
| [AEF-GRiTS](https://github.com/ottoKae/AEF-GRiTS/blob/main/README.zh-CN.md)<br>地表特征 | Google Satellite Embedding V1 每年每个原生 UTM 10 m 像元有 64 个分量。点存 Parquet，格网存 Zarr 或 GeoTIFF。在线获取需获授权的 Earth Engine 项目。 |

---

## GRiTS-Resolver

<p align="center"><img src="assets/logo.svg" width="146" alt="GRiTS-Resolver"></p>

<p align="center">
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&amp;logoColor=white" width="95" alt="Python 3.12"></a>
  <a href="#快速开始"><img src="https://img.shields.io/badge/mode-read--only-117971" width="100" alt="只读"></a>
  <a href="#数据立方体结构"><img src="https://img.shields.io/badge/MGRS-355977" width="49" alt="MGRS"></a>
</p>
<p align="center">
  <a href="#数据产品与波段"><img src="https://img.shields.io/badge/Parquet-117971" width="56" alt="Parquet"></a>
  <a href="#数据立方体结构"><img src="https://img.shields.io/badge/Zarr-v3-117971" width="61" alt="Zarr v3"></a>
  <a href="#脚本示例"><img src="https://img.shields.io/badge/xarray-355977" width="52" alt="xarray"></a>
</p>

本仓库同时维护系列导航和 **GRiTS-Resolver 0.4.0rc2**。读取器从已有的 S1、S2 目录和 Zarr 数组按窗口取数，保留轨道、场景身份、时间差和质量标志。其他数据使用各项目的读取工具。

[离线试用](#快速开始) · [读取雷达窗口](#脚本示例) · [S1 与 S2 对齐](docs/READING.zh-CN.md#虚拟立方体) · [AI Agent](#ai-agent)

## 数据产品与波段

| 字段 | 含义与单位 |
| --- | --- |
| `VV_dB`、`VH_dB` | 同极化与交叉极化后向散射（dB）。`n_obs` 为观测次数。 |
| S1 `static` | 入射角、叠掩与阴影、视数和 RTC 校正因子。[六层顺序](docs/READING.zh-CN.md#雷达轨道) |
| S2 B02–B04、B08 | 10 m 蓝、绿、红和宽近红外。按各景比例因子和偏移量将 DN 换算成反射率。 |
| S2 B05–B07、B8A、B11、B12 | 20 m 红边、窄近红外和短波红外。部分库另有 60 m 的 B01（海岸气溶胶）、B09（水汽）。 |
| S2 `scl` | 20 m 场景分类，0 表示无覆盖。云概率允许有效值 0%，用 255 标记缺测。 |

## 数据立方体结构

**初始目标格网参考**　深圳湾案例从 AlphaEarth 的原生 10 m 格网出发，采用 UTM 49N（`EPSG:32649`）。用 MGRS 编号 `49QHE` 找到瓦片，再用格网的仿射变换定位样区。

<p align="center">
  <a href="assets/native-windows.zh-CN.svg">
    <picture>
      <source media="(max-width: 600px)" srcset="assets/native-windows-mobile.zh-CN.svg">
      <img src="assets/native-windows.zh-CN.svg" width="100%" alt="同一边界覆盖 27 × 27 个 10 米像元和 9 × 9 个 30 米像元。三组数据各自保留时间标签及质量掩膜。">
    </picture>
  </a>
</p>

同一边界在 S2 和 AEF 中各覆盖 **27 × 27** 个像元，在 S1 中覆盖 **9 × 9** 个像元。三组数据保留各自的格网和时间轴。只有 20 m 的 SCL 分类按最近邻映射到光学 10 m 格网。

需要逐像元对照时，也可以指定一条 S1 轨道作为目标，按需[对齐 S2 窗口](docs/READING.zh-CN.md#虚拟立方体)。读取不会改写源 Parquet 目录和 Zarr 数组。源库更新后重新创建读取器。

## 数据质量与时间序列

S2、S1、HLS 和 AlphaEarth 在同一块 270 米见方的样区内统计，至少 80% 的像元合格时计算空间中位数。夜光、NO₂、地表温度和气温分别取月初[五日窗口](docs/SHENZHEN.zh-CN.md#环境背景)。

- **逐景**　72 个光学日期中有 58 个合格。先用 SCL 过滤，再由校准后的 B08 和 B04 逐像元计算 NDVI。
- **逐月**　108 个自然月中有 106 条升轨 TK11 月记录，其中 105 条合格。2024 年 7 月和 2025 年 6 月没有本地记录，2025 年 2 月有记录但合格像元为零。三处均断线。
- **逐年**　9 年均可与 2017 年同位置的 64 维向量配对。2025 年余弦相似度中位数为 **0.624**，不能据此直接推断地表变化概率。

**两种传感器一起能覆盖多少个月？** 在这批本地样本的 108 个月里，S1 和 S2 有 55 个月同时合格，每个月至少有一种合格。两者测量的物理量不同，各自曲线仍保留空档。

[检查筛选门槛与数值](docs/SHENZHEN.zh-CN.md#复算数值) · [质量层、时间与来源](docs/READING.zh-CN.md)

## 快速开始

在仓库根目录用 Python 3.12 试跑**离线示例**。只用标准库，无需安装软件包、登录或准备影像。

```sh
python examples/series.py --find temperature
python examples/series.py --demo --month 2025-12
```

第一条命令找到 S3 和 ERA5。第二条使用七类来源的**模拟观测**，保留有效的雷达 0 dB 读数，并将未通过筛选的地表温度标为 `null`。[改用本地观测](docs/SHENZHEN.zh-CN.md#运行案例)。

使用 **S1 和 S2 读取器**时，在仓库根目录用独立的 Python 3.12 环境安装。安装依赖可能需要联网。

```sh
python -m pip install .
grits-resolver --help
```

在 Python 中试一组**模拟日期**。

```python
import numpy as np
from grits_resolver import join_times

left = np.array(["2025-01-04", "2025-02-20", "2025-03-08"], dtype="datetime64[D]")
right = np.array(["2025-01-02", "2025-02-06", "2025-03-10"], dtype="datetime64[D]")
pairs = join_times(left, right, method="nearest", tolerance=np.timedelta64(5, "D"))
print([m.right_index for m in pairs])
```

输出 `[0, None, 2]`。二月最接近的观测超出五天容差，结果保留左侧日期及其未匹配状态。

## 脚本示例

**查看相差天数。** 在同一会话中，用匹配到的日期减去左侧日期。

```python
day = np.timedelta64(1, "D")
print([None if m.delta is None else int(m.delta / day) for m in pairs])
```

`[-2, None, 2]` 依次表示早两天、未匹配和晚两天。如果分析只能用当时已知的观测，可改用 `backward`。

**复算 2025 年 12 月的雷达读数。** 将环境变量 `GRITS_S1` 设为含 `catalog.parquet` 的 S1 归档根目录。以下中心行列号仅适用于本例格网。

```python
import os
import numpy as np
from grits_resolver import S1GRiTSResolver

reader = S1GRiTSResolver(os.environ["GRITS_S1"])
tracks = reader.tracks("49QHE", product_type="smonthly")
track, = (p for p in tracks if p.track_key == "49QHE_ASCENDING_TK11")
sar, valid, months = reader.read_monthly(track, 1201, 995, patch_size=9)
i, = np.flatnonzero(months == "2025-12")
keep = valid[i]
if keep.sum() >= 65:
    vv, vh = np.median(sar[:, i][:, keep], axis=1)
    print(int(keep.sum()), f"{vv:.2f}", f"{vh:.2f}")
else:
    print(int(keep.sum()), None, None)
```

本例输出 `81 0.43 -8.95`，依次为合格像元数、VV 和 VH 中位数（dB）。读取器会在无效位置填零，统计时要先套用掩膜。

## AI Agent

同一组命令也可以由获准读取本地目录的智能体执行。[只读操作指南](docs/AGENT.zh-CN.md)列出选型、输入检查、时间缺口和输出字段。

> 查找地表温度和气温工具，读取我指定目录中深圳湾 2025 年 12 月的结果。分别列出格网、取样日期、单位和通过筛选的数量。缺少文件与没有合格观测分开报告。不要登录、下载或修改文件。

如需直接读取雷达归档，可指定固定窗口。

> 离线读取 49QHE 升轨 TK11 在 2025 年 12 月的记录。以第 1201 行、第 995 列为中心取 9 × 9 窗口，返回轨道、月份、合格像元数和 VV、VH 中位数（dB）。少于 65 个合格像元时只报数量，中位数留空。找不到归档时列出缺少的输入。保持本地文件原样。

## 文档与引用

**[GRiTS 非商业软件许可 1.0](LICENSE)**　自有代码从本版（`0.4.0rc2`）起免费用于非商业科研、教学和个人项目。**禁止商用及有偿交付**，包括高校承接的有偿委托项目、企业内部商业运营和收费 API。旧版及第三方材料保留原有条款。 [适用范围](docs/LICENSING.zh-CN.md)

- [读取指南](docs/READING.zh-CN.md) · [环境](environment.yml) · [版本记录](CHANGELOG.md)
- [S1 与 S2 对齐](docs/S1_S2_ALIGNMENT_ZH.md) · [跨瓦片质量层](docs/CROSS_TILE_QUALITY_20261016_ZH.md) · [来源核验与迁移](docs/PROVENANCE_READING_ZH.md)
- [软件引用](CITATION.cff) · [数据来源与署名](docs/SHENZHEN.zh-CN.md#署名)。引用时注明提交版本、数据集合、格网、轨道、日期和筛选规则。
- 其他项目、依赖、数据及其衍生图件遵循各自的许可与署名要求。
