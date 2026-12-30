# GRiTS 数据立方体规范 v0.1

[系列总览](../../README.zh-CN.md) · [English](README.md) · [JSON Schema](cube.schema.json) · [12 份产品描述](tools.json)

**工作草案。** 产品描述说明一个数据集合如何组织地点、时间和测量值。Schema 校验单份描述。目录为每个工具列出一份代表性描述，具体产品变体和本机库存仍需单独核对。

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="../../assets/series-flow-mobile.zh-CN.svg">
    <img src="../../assets/series-flow.zh-CN.svg" width="100%" alt="各项目保留独立的空间参考、时间轴和质控信息，S1 与 S2 可以配对读取。">
  </picture>
</p>

## 一份描述需要哪些信息

每份描述包含 `version`、`id`、`repository` 和 `access`，并记录以下七类信息。

| 字段 | 产品描述必填 | 读取具体归档时核实 |
| --- | --- | --- |
| `spatial` | 空间参考与观测范围 | 栅格核对坐标系、仿射变换、轴顺序、形状、中心或边界。站点、激光足迹和条带保留原始几何、标识及已知的定位不确定性。 |
| `temporal` | 时间尺度与计时基准 | 时间戳或区间、日历和时区。同时保留观测时间和筛选或合成标签。 |
| `variables` | 至少一个变量名及其单位 | 波段顺序、数据类型、填充值、缩放系数、偏移量、解码单位和处理顺序。 |
| `quality` | 筛选条件和缺失值约定 | 掩膜、标志位定义、合格数量、分母和剔除原因。 |
| `provenance` | 产品和来源标识 | 集合版本、场景或 granule ID、处理版本、选择参数和已有的校验值。 |
| `storage` | 存储形式 | 在选取窗口前核对目录、索引键、分组、分块和完成标记。 |
| `update` | 更新键与版本策略 | 替换时核实来源版本，记录修订过程，检查写入是否完整、有无重复键。 |

产品描述帮助选型。实际坐标、数值和来源记录由归档提供。Schema 只能检查字段结构，无法据此认证数据完整性、物理量纲或空间配准。现有数据立方体无需增加额外文件。

## 多源对照的步骤

1. 在声明的空间参考中定位样区或点位。对北向上的栅格，按从零起算的 `(行、列、高、宽)` 记录窗口，按西、南、东、北顺序记录外缘。四条边都相符才能称为同一空间范围。
2. 保留各自的时间轴。查询使用左闭右开区间 `[start, end)`，请求服务时按接口转换端点。地面相机保留站点地方标准时，年度嵌入保留整年时间范围。
3. 先做产品质控再汇总。需要共用像元时，说明位置集合如何构造。即使结果为空，也报告通过数量和分母。
4. 明确匹配规则，例如相同场景 ID、区间重叠、带容差的最近时刻。返回原始标识、时间和偏差。发生重采样时记录方法。
5. 保留各自的数据形式。可以用 MGRS 瓦片检索激光足迹，结果仍为足迹。0.25° 气温节点可提供区域背景，不能解释成 10 米样区测量。

## 校验目录

在仓库根目录使用 Python 3.12 和开发依赖运行。

```sh
python -m pip install ".[dev]"
python examples/series.py --find temperature
```

```python
import json
from pathlib import Path
from jsonschema import Draft202012Validator

folder = Path("docs/specification")
schema = json.loads((folder / "cube.schema.json").read_text(encoding="utf-8"))
profiles = json.loads((folder / "tools.json").read_text(encoding="utf-8"))
Draft202012Validator.check_schema(schema)
validator = Draft202012Validator(schema)
for profile in profiles:
    validator.validate(profile)
print(len(profiles))
```

[离线测试](../../tests/test_series_guide.py)还检查 ID 唯一性、双语项目链接、示例窗口与缺口处理。[深圳湾案例](../SHENZHEN.zh-CN.md)用到 12 个项目中的 7 个。账户条件和使用条款请查各项目及数据提供方。
