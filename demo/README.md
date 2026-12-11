# sqlite-utils 中文使用案例

本目录用一个小型“图书馆”数据库，演示 `sqlite-utils` 命令行工具和 Python 库的常见用法。所有示例都可以直接运行，运行时生成的 `*.db` 文件已被仓库的 `.gitignore` 忽略。

完整的中文文档见 [docs/cli-cn.rst](../docs/cli-cn.rst)（命令行）和 [docs/python-api-cn.rst](../docs/python-api-cn.rst)（Python API）。

## 目录结构

| 文件 | 说明 |
| --- | --- |
| `data/books.csv` | 图书数据（中文列名），用于演示 CSV 导入 |
| `data/authors.json` | 作者数据（JSON 数组，含列表类型字段） |
| `data/borrow_log.jsonl` | 借阅记录（换行分隔的 JSON） |
| `cli_demo.sh` | 命令行案例，共 18 个步骤 |
| `python_basic.py` | Python API 基础案例：增删改查、upsert、lookup、事务 |
| `python_advanced.py` | Python API 进阶案例：transform、extract、外键、视图、中文全文搜索、自定义函数、迁移 |
| `migrations.py` | 数据库迁移定义，命令行案例和进阶案例都会用到 |

## 运行方式

在仓库根目录执行（使用 [uv](https://docs.astral.sh/uv/) 运行开发版本）：

```bash
uv run bash demo/cli_demo.sh
uv run python demo/python_basic.py
uv run python demo/python_advanced.py
```

如果已经通过 `pip install sqlite-utils` 安装，也可以直接运行：

```bash
bash demo/cli_demo.sh
python demo/python_basic.py
python demo/python_advanced.py
```

国内网络可以使用镜像源安装依赖，例如：

```bash
pip install sqlite-utils -i https://mirrors.aliyun.com/pypi/simple/
```

运行后会在 `demo/` 下生成 `library.db`、`basic.db` 和 `advanced.db`，每次运行都会先删除旧文件再重新生成。可以用下面的命令查看生成的数据库：

```bash
uv run sqlite-utils tables demo/library.db --counts -t
```

## 案例内容一览

### 命令行（`cli_demo.sh`）

1. 从 CSV 导入数据，自动识别列类型
2. 查看表、行数和表结构（`tables`、`schema`）
3. 以表格形式查看数据（`rows -t`）
4. 执行 SQL 查询、分组统计
5. 使用命名参数（`-p`）查询
6. 导入 JSON 数组，列表字段以 JSON 保存
7. 用 `json_each` 展开 JSON 列
8. 导入换行分隔的 JSON，添加外键（`add-foreign-key`）
9. `upsert`：存在则更新、不存在则插入
10. `extract`：把重复的文本抽取为字典表
11. `transform`：重命名列、调整列顺序
12. `convert`：用 Python 表达式生成新列
13. 创建索引（`create-index`），分析列的取值分布（`analyze-tables`）
14. 中文全文搜索（`enable-fts --tokenize trigram`、`search`）
15. 创建视图（`create-view`）
16. 不建库直接查询 CSV 文件（`memory`）
17. 应用数据库迁移（`migrate`、`migrate --list`）
18. 导出为 CSV

### Python 基础（`python_basic.py`）

插入单行和批量插入、自动加列（`alter=True`）、按主键获取、条件查询（`rows_where`）、任意 SQL 查询（`db.query`）、更新、`upsert_all`、`lookup`、删除（`delete`、`delete_where`），以及用 `db.atomic()` 实现出错整体回滚。

### Python 进阶（`python_advanced.py`）

用 `rows_from_file` 读取 CSV/JSON/NDJSON 文件、用 `transform` 重命名列并修正类型、用 `extract` 抽取作者表、添加外键、创建多表关联视图、中文全文搜索及触发器自动同步索引、用 `register_function` 注册自定义 SQL 函数、用 `convert` 批量转换列值，以及应用 `migrations.py` 中的迁移。

## 关于中文全文搜索

SQLite 默认的 `unicode61` 分词器按空格和标点切分词语，而中文句子之间没有空格，整句会被当成一个词，导致搜索不到结果。示例中使用 SQLite 3.34 及以上版本自带的 `trigram` 分词器，它按连续 3 个字符建立索引，可以匹配任意子串，但**搜索关键词至少需要 3 个字**：

```bash
sqlite-utils enable-fts library.db books 书名 summary --tokenize trigram --create-triggers
sqlite-utils search library.db books 面壁计划
```

```python
db["books"].enable_fts(["title", "summary"], tokenize="trigram", create_triggers=True)
db["books"].search("面壁计划")
```

可以用 `python -c "import sqlite3; print(sqlite3.sqlite_version)"` 查看当前 SQLite 版本。如果需要更精确的中文分词，可以考虑 [simple](https://github.com/wangfenjin/simple) 等第三方 SQLite 分词扩展。

## 关于中文列名

SQLite 支持中文表名和列名。在 SQL 中引用时建议用双引号包裹（如 `"书名"`），而字符串值要用单引号（如 `'科幻'`）。`python_advanced.py` 中演示了用 `transform(rename=...)` 把中文列名批量改为英文列名。
