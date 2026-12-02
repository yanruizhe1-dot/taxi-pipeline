# 相同内容文件的重复来源提示

## 发现的问题

多文件管道用“项目内相对路径 + 行号”生成 `record_key`。如果把已完成的 Parquet 文件复制到另一个文件名，来源路径改变，所有记录会生成另一组键。旧实现会静默把这些行再次追加到逻辑数据集中。

这不意味着所有内容相同的文件都一定是误操作：有时两个来源有意相同。因此当前修复默认提示并阻止导入；只有操作者明确确认后才允许保留两份。程序不自动删除或合并记录。

## 修复行为

导入一个尚未登记的新路径时，程序会检查同一登记簿内已完成文件的 SHA-256：

1. 如果发现另一个路径的 SHA-256 一样，打印警告并给出已完成来源路径。
2. 默认以退出码 `2` 停止，不创建新来源登记，不向目标库写入该来源。
3. 只有确认两份来源确实都要保留时，才在命令中加入 `--allow-identical-content`；登记信息会保存 `possible_duplicate_content_of` 供追查。
4. 同一路径已完成后再次运行，仍会核对并跳过，不需要再加确认开关。

检测条件是**文件字节完全一致**。不同编码或 Parquet 排列但业务行相同的文件不会被发现；不同文件部分重叠的行也不会被发现。该逻辑不是业务级去重。

## 隔离验证结果

2026-12-02 在 `scratch/duplicate_guard_verify_20261202_191821.duckdb` 中实测：A、B 是相同字节的 20 行合成文件。B 默认运行时显示警告并以退出码 `2` 停止；只读核对显示目标仍为 20 行，登记簿没有 B。加入 `--allow-identical-content` 后才导入 B，登记簿写入 A 路径，目标变为 40 行、40 个不同键、2 个来源。再次运行 B 时显示跳过，计数保持 40。

完整测试集输出：`11 passed`。

## 可复现命令

以下命令会写入一个新数据库。首次演示时确认 `scratch/duplicate_guard_demo.duckdb` 尚不存在；若已存在，换一个数据库名和对应的 pipeline 名。每条单独粘贴到项目根目录的 PowerShell 提示符 `PS ...>`，不要粘贴 Markdown 围栏：

```powershell
.\.venv\Scripts\python.exe -u -m taxi_pipeline.monthly --input data/sample/batch_a.parquet --db scratch/duplicate_guard_demo.duckdb --pipeline-name duplicate_guard_demo --batch-size 7
.\.venv\Scripts\python.exe -u -m taxi_pipeline.monthly --input data/sample/batch_b.parquet --db scratch/duplicate_guard_demo.duckdb --pipeline-name duplicate_guard_demo --batch-size 7
.\.venv\Scripts\python.exe -u -m taxi_pipeline.monthly --input data/sample/batch_b.parquet --db scratch/duplicate_guard_demo.duckdb --pipeline-name duplicate_guard_demo --batch-size 7 --allow-identical-content
.\.venv\Scripts\python.exe -u -m taxi_pipeline.monthly --input data/sample/batch_b.parquet --db scratch/duplicate_guard_demo.duckdb --pipeline-name duplicate_guard_demo --batch-size 7
.\.venv\Scripts\python.exe -c "import duckdb; c=duckdb.connect('scratch/duplicate_guard_demo.duckdb', read_only=True); print(c.execute('SELECT COUNT(*), COUNT(DISTINCT record_key), COUNT(DISTINCT source_file) FROM taxi_data.raw_trips').fetchone())"
```

第二条命令预期出现警告并以退出码 `2` 停止；第三条显式同意后才导入；第四条预期提示已完成并跳过；最后一条预期输出 `(40, 40, 2)`。A/B 是为验证来源逻辑制作的合成样本，不是真实 TLC 月份数据。
