# 读取本地 S1 与 S2 数据立方体

[首页](../README.zh-CN.md) · [深圳湾案例](SHENZHEN.zh-CN.md) · [English](READING.md)

本指南适用于 **GRiTS-Resolver 0.4.0rc1**。先用[离线日期示例](../README.zh-CN.md#快速开始)确认环境。后面的实测读数来自粤港澳大湾区（GBA）归档。若使用其他归档，请先替换瓦片、轨道、场景、窗口和日期。

## 安装与输入

用 Python 3.12 在仓库根目录安装。也可使用 [Conda 环境](../environment.yml)。

```powershell
conda env create -f environment.yml
conda activate py312_grits_resolver
python -m pip install -e . --no-build-isolation
```

下列环境变量只在示例中使用。指向已完成的归档根目录，保留原目录、Parquet 表、Zarr 数组及发布记录不变。

| 变量 | 已有数据 |
| --- | --- |
| `GRITS_S1` | S1 雷达归档，含 `catalog.parquet` |
| `GRITS_S2` | S2 光谱归档，含 `catalog.parquet` |
| `GRITS_SCL` | 独立发布的 SCL 伴随库，仅配对示例需要 |

如果历史 SCL 绑定中的两条绝对路径均已失效，把 `OLD_S2` 和 `OLD_SCL` 分别设为原来记录的光谱路径与质量路径。两个变量一起设置。原位置仍有效时，两者均不设置。详见[迁移与来源核验](PROVENANCE_READING_ZH.md)。

## 雷达轨道

读取前先列出产品。本例 GBA 归档含升轨 TK11、TK113 的月合成和静态数据，单景列表为空。

```python
import os
from grits_resolver import S1GRiTSResolver

reader = S1GRiTSResolver(os.environ["GRITS_S1"])
for product in ("scenes", "smonthly", "static"):
    print(product, [p.track_key for p in reader.product_tracks("49QHE", product)])
```

`product_tracks` 按存储去重，保留 `geometry_group_id`。`tracks("49QHE", product_type="smonthly")` 返回动态产品，存在匹配的 RTC-STATIC 时一并返回。单景使用 `product_type="scenes"`。读取器先检查精确的 `reference_zarr_path`。历史库中单景与月合成共用静态产品时，兼容路径同时核对轨道组和 `grid_id`。如果需要唯一且精确的引用，传入 `require_static=True, strict_static_reference=True`。

复用行列号之前要核对坐标系、仿射变换、范围与尺寸。GBA 历史雷达库和目录记录的格网标识不同。本例独立核对空间元数据后使用目录变换。仅凭瓦片编号无法判断不同轨道能否复用行列号。

- `read_monthly` 依次返回 VV、VH 排列的 `sar[bands,time,y,x]`、`valid[time,y,x]` 和月份标签。即使数值为零，也应根据掩膜判断是否有效。
- `read_static` 返回六个通道和有效掩膜。顺序为 `local_inc_angle`、`inc_angle`、`ls_map`、`number_of_looks`、`rtc_anf_beta0`、`rtc_anf_sigma0`，依次为局部入射角、椭球入射角、叠掩与阴影类别、视数和两个 RTC 面积归一化因子。
- 用 `common_months` 查共同月份。恰有两条兼容轨道时，`read_common_pair(tile_id, row, col, patch_size=9)` 对月份和有效掩膜取交集。结果保留两套 `sar`、`common_valid` 和两套 `static`。其他组合需明确选择轨道。

指定 `require_static=True` 可要求每个动态产品都有匹配的静态产品。两轨配对结果 `common_valid` 的形状为 `[共同月份, 高, 宽]`。需要研究不同轨道时，保留两条时序和各自的来源，不自动取平均。

## 光学波段

可用波段由各 S2 L2A 归档决定。下表给出原生变量名。B8A 和 B08 的近红外响应范围不同。

| 波段 | 变量 |
| --- | --- |
| B02、B03、B04 | `blue`、`green`、`red` |
| B08 | `nir_broad` |
| B05、B06、B07 | `red_edge_1`、`red_edge_2`、`red_edge_3` |
| B8A | `nir_narrow` |
| B11、B12 | `swir_1`、`swir_2` |
| B01、B09 | `coastal`、`water_vapor` |
| 质量层 | `scl`、`cloud_probability` |

变量对齐接口返回原始 DN，同时请求 SCL 也不会改变波段单位。先排除无效值，再按各资产元数据校准。云概率范围为 0–100%，255 表示无覆盖。保留有效的 0%，并核对同景 SCL 或配对的质量层。观测到云也可能有有效分类，只看 `quality_valid` 无法判断是否晴空。

### 配对独立的 SCL 伴随库

深圳湾使用 S2-GRiTS `backfill_quality` 独立发布的 SCL。此例将 20 m 分类读到指定轨道的 30 m 雷达格网上，供检查使用。首页图件在 S2 格网上计算 NDVI。

```python
import os
from pathlib import Path
from grits_resolver import MultiSensorResolver
from grits_resolver.spatial import TargetWindow

root_map = {}
if "OLD_S2" in os.environ or "OLD_SCL" in os.environ:
    root_map = {
        Path(os.environ[old]).resolve(): Path(os.environ[new]).resolve()
        for old, new in (("OLD_S2", "GRITS_S2"), ("OLD_SCL", "GRITS_SCL"))
    }
reader = MultiSensorResolver(
    os.environ["GRITS_S1"], os.environ["GRITS_S2"],
    s2_quality_root=os.environ["GRITS_SCL"],
    s2_quality_pairing="legacy", root_map=root_map,
)
pair = reader.s2_scene_quality("49QHE", "S2C_T49QHE_20251209T030126_L2A")
track, = (p for p in reader.s1_tracks("49QHE") if p.track_key == "49QHE_ASCENDING_TK11")
quality = reader.read_s2_quality_on_s1(
    pair, window=TargetWindow(1197, 991, 9, 9), target_entry=track
)
print(pair.spectral_10m_index, pair.quality_20m_index)
print(quality["scl"].shape, int(quality["quality_valid"].sum()))
```

本次两个索引恰巧都是 71，9 × 9 窗口内 81 个像元均有 SCL 覆盖。10 m 光谱、20 m 光谱和 20 m 质量组的场景顺序可能不同，应根据完整场景身份、UTC 和集合分别取索引。读取器加载时核验 20 m 格网、哈希值和验收回执，仅在同一次发布内复用索引。

质量缺失时默认报错。若创建 `s2_scene_quality` 配对时传入 `allow_missing=True`，应先查看 `quality_available` 和 `reason`。质量值 `uint8(0)` 表示无 SCL 覆盖。原始读取关闭合并元数据和自动填充值掩膜。SCL 只允许最近邻。另见 [S2 质量说明](https://github.com/ottoKae/S2-GRiTS/blob/main/docs/SCL_USAGE_ZH.md) 和[跨瓦片说明](CROSS_TILE_QUALITY_20261016_ZH.md)。

## 虚拟立方体

下列命令用目录和时间坐标匹配光学与雷达。按 UTC 查找最近日期时，命令行默认容差为 20 天，Python 接口默认不设上限。建议明确指定容差。

```bash
grits-resolver --s1-root "$GRITS_S1" --s2-root "$GRITS_S2" \
  --tile 49QHE --s1-track 49QHE_ASCENDING_TK11
```

本地完整目录输出 **S1 条目 4 个、S2 条目 156 个、时间匹配 74/78**。以 S2 的 20 m 时间戳为左表，在 20 天内匹配 TK11 的月度时间戳。命令还包括 2017–2025 年之外的日期，没有按样区筛云。图里的 58/72 对应独立筛选后的 10 m 光学样本。

```python
import os
import numpy as np
from grits_resolver import MultiSensorResolver
from grits_resolver.spatial import TargetWindow

reader = MultiSensorResolver(os.environ["GRITS_S1"], os.environ["GRITS_S2"])
track = "49QHE_ASCENDING_TK11"
pairs = reader.time_join(
    "49QHE", s1_track=track, method="nearest", tolerance=np.timedelta64(20, "D")
)
print(sum(m.right_index is not None for m in pairs), len(pairs))
nir = reader.read_s2_on_s1(
    "49QHE", "nir_narrow", s2_time_index=0, s1_track=track,
    window=TargetWindow(1197, 991, 9, 9),
)
print(nir.shape)
```

第一行输出 `74 78`，第二行输出 `(9, 9)`，表示将第一期 20 m 的 B8A 对齐到 S1 目标窗口后的形状。连续波段默认双线性，SCL 用最近邻。按接口选择 `s1_track` 或 `s1_store` 指定雷达来源，通过 `s2_item_id`、`s2_track`、`s2_store` 或 `s2_collection` 区分光学来源。场景编号与索引同时传入时必须一致。不同场景可以有相同的 UTC 时间戳。

按任务选择 `exact`、`nearest`、`backward` 或 `forward`。记录的时间差为右表时间减左表时间。未匹配时仍保留左表索引。时间接近并不保证观测质量，也不能据此认定同时过境。

### 比较同一个自然月

用 `method="same_month"`、`left="s2"` 将每个光学场景与该月 S1 月产品配对，省略容差。时间差 `delta` 保留双方代表时刻的实际差值。此操作只建立对应关系，不做月合成或补值。光学与雷达单景匹配时另选 `s1_product_type="scenes"`。

跨分辨率读取用场景编号核对每个原生组。自动选择分辨率时，`s2_time_index` 指向 20 m 参考轴。明确选择 `resolution_group` 时使用该组自己的索引。目标产品、轨道或场景选择有歧义时，明确提供标识。缺少波段会报错。下例延用上文的 `reader` 和 `track`，要求匹配场景包含列出的六个波段。

```python
monthly = reader.time_join(
    "49QHE", left="s2", s1_track=track, method="same_month",
)
matched = next((m for m in monthly if m.right_index is not None), None)
if matched is not None:
    bands = reader.read_s2_variables_on_s1(
        "49QHE", ["blue", "green", "red", "nir_narrow", "swir_1", "swir_2"],
        s2_item_id=matched.s2_entry.row["item_id"],
        s2_collection=matched.s2_entry.row["source_collection"],
        target_entry=matched.s1_entry,
        window=TargetWindow(1197, 991, 9, 9),
    )
    days = matched.delta / np.timedelta64(1, "D")
    print(round(float(days), 2), {name: a.shape for name, a in bands.items()})
```

在示例归档中，第一对记录的时间差为 **+12.31 天**，六个波段的形状都是 `(9, 9)`。两条记录属于同一个自然月，代表时刻仍相隔十多天。按事件日筛选时，先检查 `delta`。

## 发布核验

`S1GRiTSResolver` 与 `MultiSensorResolver` 支持 v1、v2 发布元数据，Parquet 表契约仍为 v1。存在 `provenance/current.json` 时，物化数组接口在读取前后检查待发布状态和代次变化。没有来源记录的旧库会标记来源缺失。v2 将历史说明约束到特定输出和代次。可用 `ProvenanceView.explain` 或 `resolver.explain_output` 查看指定层的证据。

新版伴随库选 `s2_quality_pairing="current"`，默认 `"legacy"` 适用于本例 GBA 的旧绑定。归档更新后要重新创建读取器。如果旧版拒绝读取，请升级并保留证据文件。

离线测试使用生成的样本。三项可选测试需要历史厄瓜多尔数据，分别通过 `GRITS_TEST_S1_ROOT`（11 个瓦片）和用于 17MPU 的 `GRITS_TEST_S2_ROOT` 提供。这套样本与覆盖 39 个瓦片、2,430 景的厄瓜多尔 SCL 回填任务分开管理。在 Windows 上给 pytest 指定短路径、独立且尚未使用的 `--basetemp`，加上 `-p no:cacheprovider`。测试目录与归档隔离。

原始质量读取关闭合并元数据与自动填充值掩膜。跨组读取时，光谱与质量索引分别解析。SCL 仅使用最近邻，显式选择双线性会报错。源库完成更新后重新创建读取器。避免在生产写入时并发读取。

### 测试与兼容性

[测试工作流](../.github/workflows/tests.yml)锁定 S1-GRiTS 4.0.0 和 S2-GRiTS 0.2.0 检查生产端兼容性。历史资料不必仅为升级读取器而重新发布。此版本不提供日合成、图形界面或通用的 S1 点、区域、虚拟视图适配器。参阅[产品与场景对齐](S1_S2_ALIGNMENT_ZH.md)。
