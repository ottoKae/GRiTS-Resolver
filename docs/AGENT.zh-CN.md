# 用 AI Agent 读取时间序列

[系列总览](../README.zh-CN.md) · [English](AGENT.md) · [产品目录](specification/tools.json)

用户、普通脚本和智能体可以执行相同命令。离线入口不依赖模型，也不发起网络请求。在仓库根目录用 Python 3.12 运行。

> 比较深圳湾 2025 年 12 月的地表温度和气温。只检查我指定目录中的本地结果，报告产品、格网、取样窗口、单位、有效样本数与缺口。两种温度分别输出。保持离线，原文件不动。

## 从问题到核验

1. **确定测量对象。** 搜索产品描述，核对变量和空间范围。示例用 S3 读取日间地表温度，用 ERA5 读取 2 米气温。目录命中只能说明工具适用，本地是否有数据还需核实。
2. **选择输入。** 先用模拟记录了解格式。读取观测时，将 `local-exports` 替换为获准使用的[汇总文件目录](SHENZHEN.zh-CN.md#运行案例)。最后两条命令需要这个目录，只读取 `fine.json`、`landsat.json` 和 `context.json`。
3. **返回依据。** 给出 `mode`、`spatial`、时间尺度 `support`、单位 `unit`和数量。保留已有的日期、轨道或场景标识。输出可能包含本地场景 ID，分享前应复核。缺少文件时说明所需输入，不据此发起订单或下载。

```sh
python examples/series.py --find temperature
python examples/series.py --source s3
python examples/series.py --demo --month 2025-12
python examples/series.py --demo --overlap s1 s2
python examples/series.py --input local-exports --month 2025-12
python examples/series.py --input local-exports --source s1 --records
```

## 理解 JSON 结果

| 状态 | 含义 |
| --- | --- |
| `missing_input` | 未提供相应来源的汇总文件或数据组。 |
| `outside_sample` | 所查月份在示例设定的时间范围外。 |
| `no_record` | 已读取的输入在所选时段没有记录，需核对抽样方案和导出范围。 |
| `rejected` | 有记录，但都未通过展示规则。数值保留为 `null`。 |
| `partial` | 至少有一条可用记录，同时存在未通过记录或空档。 |
| `pass` | 返回的记录全部通过，预期时间槽没有空档。稀疏选取的 Landsat 不设预期日历。 |

`accepted` 和 `rejected` 按记录计数。`empty_slots` 列出预期日历里没有记录的标签。每条记录的 `valid` 和 `total` 在精细格网中按像元计，在五日窗口中按候选观测计。零值可能有效。按月查询时附带的年度记录仍代表全年。

**历史运行的回答示例。** 12 月 1 至 5 日有 11 个 Sentinel-3 候选过境，没有日间值通过筛选。ERA5 在 0.25° 格点的 5 次 06 UTC 取样均有效，中位数 **23.18 °C**。这个窗口无法计算地表与空气的温差。模拟示例另设数值。

直接读取 S1、S2 立方体请参阅[读取指南](READING.zh-CN.md)。其他项目分别说明认证、费用和处理方式。不要把凭据或本机绝对路径写入提示词、报告或提交。
