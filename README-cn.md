# sqlite-utils

[![PyPI](https://img.shields.io/pypi/v/sqlite-utils.svg)](https://pypi.org/project/sqlite-utils/)
[![Changelog](https://img.shields.io/github/v/release/simonw/sqlite-utils?include_prereleases&label=changelog)](https://sqlite-utils.datasette.io/en/stable/changelog.html)
[![Python 3.x](https://img.shields.io/pypi/pyversions/sqlite-utils.svg?logo=python&logoColor=white)](https://pypi.org/project/sqlite-utils/)
[![Tests](https://github.com/simonw/sqlite-utils/workflows/Test/badge.svg)](https://github.com/simonw/sqlite-utils/actions?query=workflow%3ATest)
[![Documentation Status](https://readthedocs.org/projects/sqlite-utils/badge/?version=stable)](http://sqlite-utils.datasette.io/en/stable/?badge=stable)
[![codecov](https://codecov.io/gh/simonw/sqlite-utils/branch/main/graph/badge.svg)](https://codecov.io/gh/simonw/sqlite-utils)
[![License](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](https://github.com/simonw/sqlite-utils/blob/main/LICENSE)
[![discord](https://img.shields.io/discord/823971286308356157?label=discord)](https://discord.gg/Ass7bCAMDw)

[English](README.md) | 简体中文

用于操作 SQLite 数据库的 Python 命令行工具和库。

> 中文文档位于 [`docs/`](docs/) 目录下以 `-cn.rst` 结尾的文件中，中文使用案例位于 [`demo/`](demo/) 目录。

## 功能亮点

- 将 [JSON](https://sqlite-utils.datasette.io/en/stable/cli.html#inserting-json-data)（或 [CSV、TSV](https://sqlite-utils.datasette.io/en/stable/cli.html#inserting-csv-or-tsv-data)）数据通过管道直接导入新的 SQLite 数据库文件，并自动创建结构合适的表
- 直接针对 CSV、TSV 或 JSON 文件中的数据[运行内存 SQL 查询](https://sqlite-utils.datasette.io/en/stable/cli.html#querying-data-directly-using-an-in-memory-database)（包括 join）并查看结果
- 为数据库表[配置 SQLite 全文搜索](https://sqlite-utils.datasette.io/en/stable/cli.html#configuring-full-text-search)，并执行按相关度排序的搜索查询
- 对表执行[转换操作](https://sqlite-utils.datasette.io/en/stable/cli.html#transforming-tables)，完成 SQLite `ALTER TABLE` 不直接支持的结构变更，例如修改列的类型
- 将列[提取](https://sqlite-utils.datasette.io/en/stable/cli.html#extracting-columns-into-a-separate-table)到独立的表中，更好地规范化已有数据
- 使用 Python 迁移文件和 `sqlite-utils migrate` 命令[管理数据库迁移](https://sqlite-utils.datasette.io/en/stable/migrations.html)
- [安装插件](https://sqlite-utils.datasette.io/en/stable/plugins.html)，添加自定义 SQL 函数和其他功能

正在从 sqlite-utils 3.x 升级？请参阅 [4.0 升级指南](https://sqlite-utils.datasette.io/en/stable/upgrading.html#upgrading-from-3-x-to-4-0)。

更多内容可以阅读作者博客上的系列文章 [New features in sqlite-utils](https://simonwillison.net/series/sqlite-utils-features/)，以及其他[带有 sqlite-utils 标签的文章](https://simonwillison.net/tags/sqlite-utils/)。

## 安装

    pip install sqlite-utils

国内用户可以使用镜像源加速安装：

    pip install sqlite-utils -i https://pypi.tuna.tsinghua.edu.cn/simple

如果你在 macOS 上使用 [Homebrew](https://brew.sh/)：

    brew install sqlite-utils

## 作为命令行工具使用

安装后可以这样使用命令行工具：

    $ sqlite-utils memory dogs.csv "select * from t"
    [{"id": 1, "age": 4, "name": "Cleo"},
     {"id": 2, "age": 2, "name": "Pancakes"}]

    $ sqlite-utils insert dogs.db dogs dogs.csv --csv
    [####################################]  100%

    $ sqlite-utils tables dogs.db --counts
    [{"table": "dogs", "count": 2}]

    $ sqlite-utils dogs.db "select id, name from dogs"
    [{"id": 1, "name": "Cleo"},
     {"id": 2, "name": "Pancakes"}]

    $ sqlite-utils dogs.db "select * from dogs" --csv
    id,age,name
    1,4,Cleo
    2,2,Pancakes

    $ sqlite-utils dogs.db "select * from dogs" --table
      id    age  name
    ----  -----  --------
       1      4  Cleo
       2      2  Pancakes

可以这样把 JSON 数据导入到新的数据库表中：

    $ curl https://api.github.com/repos/simonw/sqlite-utils/releases \
        | sqlite-utils insert releases.db releases - --pk id

CSV 文件中的数据也可以这样导入：

    $ sqlite-utils insert dogs.db dogs dogs.csv --csv

`sqlite-utils memory` 可以把 CSV 或 JSON 数据导入内存数据库，并在一条命令中对其执行 SQL 查询：

    $ cat dogs.csv | sqlite-utils memory - "select name, age from stdin"

更多命令请参阅[完整的命令行文档](https://sqlite-utils.datasette.io/en/stable/cli.html)（中文版见 [`docs/cli-cn.rst`](docs/cli-cn.rst)）。

## 作为 Python 库使用

也可以 `import sqlite_utils`，把它当作 Python 库使用：

```python
import sqlite_utils
db = sqlite_utils.Database("demo_database.db")
# 如果 "dogs" 表不存在，这一行会自动创建它：
db["dogs"].insert_all([
    {"id": 1, "age": 4, "name": "Cleo"},
    {"id": 2, "age": 2, "name": "Pancakes"}
], pk="id")
```

Python 库的全部用法请参阅[完整的库文档](https://sqlite-utils.datasette.io/en/stable/python-api.html)（中文版见 [`docs/python-api-cn.rst`](docs/python-api-cn.rst)）。

## 相关项目

* [Datasette](https://datasette.io/)：用于探索和发布数据的工具
* [csvs-to-sqlite](https://github.com/simonw/csvs-to-sqlite)：将 CSV 文件转换为 SQLite 数据库
* [db-to-sqlite](https://github.com/simonw/db-to-sqlite)：将 MySQL 或 PostgreSQL 数据库导出为 SQLite 文件的命令行工具
* [dogsheep](https://dogsheep.github.io/)：基于 `sqlite-utils` 构建的一系列个人数据分析工具
