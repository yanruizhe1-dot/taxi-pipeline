# 本地出租车数据导入：第一版设计

## 数据流

TLC 官方月度 Parquet → 路径/Parquet/schema 校验 → PyArrow 分批读取 →
补充 source_file、source_row、record_key → dlt resource（merge）→
DuckDB 的 taxi_data.raw_trips → 行数与逐行核对。

## 命令约定

- 检查：python -m taxi_pipeline check --input data/sample/taxi_20.parquet
- 导入：python -m taxi_pipeline ingest --input data/sample/taxi_20.parquet --db scratch/taxi_fixture.duckdb --pipeline-name taxi_fixture
- 从项目根目录运行；Python 用项目 .venv\Scripts\python.exe。

## 输入和输出


| 项目        | 第一版约定                                                                  |
| ----------- | --------------------------------------------------------------------------- |
| 输入        | 本机 data/ 目录下的一个不可变月度 .parquet 文件；先处理 2024-01 Yellow Taxi |
| 目标库      | scratch/ 下新 DuckDB 文件；旧 taxi_baseline.duckdb 受保护                   |
| 目标表      | taxi_data.raw_trips；原始业务字段保留；另加三个来源字段                     |
| source_file | 相对项目根目录、用 / 分隔的路径，如 data/sample/taxi_20.parquet             |
| source_row  | 原 Parquet 物理遍历顺序，从 0 开始；不是出租车自身的 ID                     |
| record_key  | SHA-256(source_file + 换行 + source_row)；相同来源重跑键不变                |
| 重跑        | dlt merge 按 record_key 合并；重跑后业务行数不得增加                        |
| 文件变动    | 相同目标库遇到同路径但 SHA-256 变动，停止并报告，不静默覆盖                 |
| 异常数据    | 例如跨月时间、负里程先保留并记录，不擅自删除                                |

## 第一版边界

本项目是基于 dlt 做本地复现与小范围二次开发，不修改上游 dlt 源码。
只承诺单文件、本地、单进程导入；暂不处理多个并发进程、云存储或分布式任务。
分批读取只约束 PyArrow 读取/转换阶段，不等于整个 dlt 流程的内存恒定。
