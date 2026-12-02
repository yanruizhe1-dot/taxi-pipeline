| 项目 | 我看到的事实 | 链接/备注 |
|---|---|---|
| 上游 | dlt-hub/dlt；默认分支 devel | https://github.com/dlt-hub/dlt |
| 许可 | Apache-2.0；若复制代码，保留相关许可和版权通知 | LICENSE.txt 链接 |
| 本周复现范围 | filesystem 列本地文件，read_parquet 读取记录，写到 DuckDB | 官方 filesystem 教程链接 |
| 贡献边界 | 首次贡献按 CONTRIBUTING 的 issue/批准规则；本周先做个人项目 | CONTRIBUTING.md 链接 |
| 待确认 | 安装后记录实际 dlt 版本；检查文件路径和重复运行行为 | 运行日志 |
## 2026-10-28：10/18 小样本复现记录（M0）

> 实际操作日期为 2026-10-28；本节对应教程中的 10/18 任务。

### 目的

用已知的 3 条数据核对“本地 Parquet 文件 → dlt → DuckDB”的最小流程。以后导入真实数据时，可以用这次已跑通的流程定位问题。

### 本次输入与环境

- Python 3.11.9；dlt 1.31.0；DuckDB 1.5.6；PyArrow 26.0.0（本机核对）。
- `baseline/make_sample.py` 生成 `data/sample/tiny_trips.parquet`，脚本定义了 3 条行程，`trip_id` 为 1、2、3。
- `baseline/smoke_parquet.py` 用 `filesystem` 找到文件，用 `read_parquet()` 读取记录，再由 dlt 写入 `file_smoke.duckdb` 的 `sample_data.tiny_trips` 表。
- 导入时使用 `write_disposition="replace"`。

### 核对结果

| 核对项 | 方法 | 实际结果 |
|---|---|---|
| 输入文件行数 | 读取 Parquet 元数据 | 3 |
| 数据库表行数 | `SELECT COUNT(*) FROM sample_data.tiny_trips` | 3 |
| 数据库行程编号 | 按 `trip_id` 排序查询 | 1、2、3 |
| 重跑后数据库行数 | 再运行一次导入脚本并查询（用户已核对） | 3 |

本机再次以只读方式核对了输入行数、当前数据库行数和行程编号。输入与输出行数一致，说明这一份小样本完成了导入。

### 复现方法

在 PowerShell 中进入项目根目录后，依次运行：

```powershell
.\.venv\Scripts\python.exe .\baseline\make_sample.py
.\.venv\Scripts\python.exe .\baseline\smoke_parquet.py
.\.venv\Scripts\python.exe -c "import duckdb; print(duckdb.connect('file_smoke.duckdb', read_only=True).execute('SELECT COUNT(*) FROM sample_data.tiny_trips').fetchone()[0])"
```

最后一行预期输出 `3`。再次运行导入脚本后仍为 `3`，是因为本例使用 `replace` 替换表内容；这不能证明已实现增量导入、恰好一次处理或性能提升。本次未测量性能。
