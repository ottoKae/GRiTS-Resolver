# S1/S2 读取与对齐

本指南对应 GRiTS-Resolver 0.4.0rc1。契约测试使用 S1-GRiTS 4.0.0
（`b645ebe`）与 S2-GRiTS 0.2.0（`41f904c`）；完整提交号见 CI workflow。
Python 使用 3.12。Resolver 只读已完成的档案，不写回像元，不触发下载。

## 1. 先选产品与目标格网

S1 的 `scenes` 是采集时刻，`smonthly` 是月统计产品。不同轨道与处理变体
独立保留。`grid_id` 描述几何，`processing_signature` 描述处理方式。

```python
from grits_resolver import MultiSensorResolver
from grits_resolver.spatial import TargetWindow

reader = MultiSensorResolver("data/s1", "data/s2")
products = reader.s1_tracks("17MPU", product_type="scenes")
target = reader.s1_entry(
    "17MPU", product_type="scenes", track=18,
    direction="ASCENDING",
    # 多个处理版本同时存在时，可指定 store、grid_id 或 processing_signature。
)
```

示例瓦片、轨道及窗口需要换成自己档案中的值。选择有歧义时明确报错，
不会自动选“最好”的轨道。`item_id` 可选一条目录记录；历史整库摘要条目的
item_id 仍代表整个产品。产品枚举按 store/group 去重，逐月行不会重复列为轨道。

同 MGRS 瓦片不代表 S1/S2 有相同的范围、原点或像元中心。读取依据选定 S1
entry 的 CRS、transform 和 shape，支持 10/30 m 目标格网。S2 继续保留原生
10/20/60 m 存储；映射只发生在当前请求的窗口中。

## 2. 同一场景读取多个原生组

```python
scene = reader.s2_entry("17MPU", "20m", item_id="YOUR_SCENE_ID")
values = reader.read_s2_variables_on_s1(
    "17MPU", ["blue", "green", "red", "nir_narrow", "swir_1", "swir_2"],
    s2_item_id=scene.row["item_id"],
    s2_collection=scene.row["source_collection"],
    target_entry=target,
    window=TargetWindow(100, 100, 32, 32),
)
```

省略 `resolution_group` 时按 Catalog 中的波段分组读取，各组通过相同
item_id、collection 和一致的 UTC/轨道配对。各组的时间索引可以不同；不会把
10 m 的数字索引直接用于 20 m。指定 `resolution_group` 时保持单组读取。
缺少波段或组会明确失败，不会从其他场景补值。

仍可按 `s2_time_index` 读取：自动分组时该索引指向 **20 m 参考轴**，显式组
读取时指向指定组。跨组调用优先使用 item_id。明确指定 target_entry 后，不再
同时传 s1_track/s1_store/s1_product_type；先在 s1_entry 中完成这些选择。

返回值保留 **原始 DN**；连续光谱默认双线性，SCL 和掩膜使用最近邻。
物理反射率须显式使用所选来源的 scale/offset，不能把 DN 当作反射率。

独立 SCL 库通过 `s2_quality_root` 配置。它有自己的场景索引及发布代次检查；
SCL=0 表示无质量覆盖，非零类别包括云。有效 0% 云概率会保留；覆盖有效不等于晴空。

## 3. 时间匹配

### 单景：真实 UTC 与容差

```python
import numpy as np

matches = reader.time_join(
    "17MPU", s1_product_type="scenes", s1_track=18, s2_track=32,
    method="nearest", tolerance=np.timedelta64(3, "D"),
)
```

`exact/nearest/backward/forward` 保持原有定义。Python API 的默认 tolerance
仍为 None（不限距离）；实际分析应明确选择容差。时间筛选和读取共用 S2
track/item/collection/store 选择条件。

默认 `left="s2"` 为每个选中的 S2 场景找一个 S1 时刻。反向 `left="s1"`
遇到同 UTC 多个 S2 候选会报歧义，需要指定轨道或 item，避免静默选中数组首景。
这项保护不自动判断哪一景云少或覆盖更好。

### 月产品：同一日历月

```python
matches = reader.time_join(
    "17MPU", s1_track=18, s2_track=32,
    method="same_month", left="s2",
)
```

此模式仅用于 S1 smonthly；不传 tolerance。每个 S2 场景匹配同日历月的 S1
产品，不生成 S2 月合成。S1 月度 Zarr time 是代表采集时刻，Catalog 的月区间
表达统计支持范围；它们不必相等。月内多个 S2 场景可以对应同一 S1 产品。

每个 TemporalMatch 提供：

- left_index/right_index：对应源组的原始索引，筛选后不重新编号。
- left_time/right_time/delta：实际存储时刻及差值，同月匹配也保留真实差值。
- s1_entry/s2_entry：所选目录记录，可追踪轨道、item、产品和处理变体。
- 未匹配时 right_index/right_time/delta 为 None，缺失侧 entry 为 None。

## 4. 兼容与范围

支持逐月/逐景目录及历史整库时间摘要，默认校验保持开启。Static 引用按与数据
路径相同的 tile/global/root_map 规则解析，兼容迁移后的精确配对。

源库应在生产结束后读取，发布变化后重新打开 Resolver。此版本不发布日合成、
GUI、通用 point/region/view_path 适配，也不自动混合不同传感器的物理量。
对齐后的共同有效区、晴空规则和模型输入选择仍应由具体分析明确指定。
