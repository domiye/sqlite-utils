.. _cli:

=========================
 sqlite-utils 命令行工具
=========================

``sqlite-utils`` 命令行工具可以用多种不同的方式操作 SQLite 数据库。

:ref:`安装 <installation>` 完成后，即可通过 ``sqlite-utils`` 使用该工具，也可以用 ``python -m sqlite_utils`` 运行。

.. contents:: :local:
   :class: this-will-duplicate-information-and-it-is-still-useful-here

.. _cli_query:

运行 SQL 查询
=============

``sqlite-utils query`` 命令可以直接对 SQLite 数据库文件执行查询。它是默认子命令，因此下面两个例子的效果相同：

.. code-block:: bash

    sqlite-utils query dogs.db "select * from dogs"

.. code-block:: bash

    sqlite-utils dogs.db "select * from dogs"

.. note::
    Python 中对应：:ref:`db.query() <python_api_query>`  命令行参考：:ref:`sqlite-utils query <cli_ref_query>`

把 ``-`` 作为 SQL 查询传入，即可从标准输入读取查询。这适用于较长、需要小心处理 Shell 转义的查询，或通过管道传入由其他工具生成的 SQL：

.. code-block:: bash

    echo "select * from dogs" | sqlite-utils query dogs.db -

.. code-block:: bash

    sqlite-utils query dogs.db - < query.sql

.. _cli_query_json:

返回 JSON
---------

查询默认返回 JSON 格式：

.. code-block:: bash

    sqlite-utils dogs.db "select * from dogs"

.. code-block:: output

    [{"id": 1, "age": 4, "name": "Cleo"},
     {"id": 2, "age": 2, "name": "Pancakes"}]

如果查询返回了多个同名列，后出现的列会被加上数字后缀重命名：``select 1 as id, 2 as id`` 会返回 ``[{"id": 1, "id_2": 2}]``。这只适用于 JSON 输出：:ref:`CSV 和 TSV <cli_query_csv>` 以及 :ref:`表格 <cli_query_table>` 输出会原样保留重复的列标题。

.. _cli_query_nl:

换行分隔的 JSON
~~~~~~~~~~~~~~~

使用 ``--nl`` 获取以换行分隔的 JSON 对象：

.. code-block:: bash

    sqlite-utils dogs.db "select * from dogs" --nl

.. code-block:: output

    {"id": 1, "age": 4, "name": "Cleo"}
    {"id": 2, "age": 2, "name": "Pancakes"}

.. _cli_query_arrays:

JSON 数组
~~~~~~~~~

可以使用 ``--arrays`` 要求返回数组而不是对象：

.. code-block:: bash

    sqlite-utils dogs.db "select * from dogs" --arrays

.. code-block:: output

    [[1, 4, "Cleo"],
     [2, 2, "Pancakes"]]

也可以把 ``--arrays`` 和 ``--nl`` 组合使用：

.. code-block:: bash

    sqlite-utils dogs.db "select * from dogs" --arrays --nl

.. code-block:: output

    [1, 4, "Cleo"]
    [2, 2, "Pancakes"]

如果想进一步美化输出，可以通过管道交给 ``python -mjson.tool``：

.. code-block:: bash

    sqlite-utils dogs.db "select * from dogs" | python -mjson.tool

.. code-block:: output

    [
        {
            "id": 1,
            "age": 4,
            "name": "Cleo"
        },
        {
            "id": 2,
            "age": 2,
            "name": "Pancakes"
        }
    ]

.. _cli_query_json_ascii:

JSON 中的 Unicode 字符
~~~~~~~~~~~~~~~~~~~~~~

JSON 输出会直接包含 Unicode 字符，不做转义：

.. code-block:: bash

    sqlite-utils dogs.db "select '日本語' as text"

.. code-block:: output

    [{"text": "日本語"}]

使用 ``--ascii`` 可以把非 ASCII 字符转义为 ``\uXXXX`` 序列：

.. code-block:: bash

    sqlite-utils dogs.db "select '日本語' as text" --ascii

.. code-block:: output

    [{"text": "\u65e5\u672c\u8a9e"}]

在无法显示或处理 UTF-8 的系统上（例如使用旧代码页的 Windows 控制台），``--ascii`` 选项会有所帮助。在 Windows 上，如果把输出重定向到文件时出现 ``UnicodeEncodeError`` 崩溃，也可以通过设置环境变量 ``PYTHONUTF8=1`` 来解决。

.. _cli_query_binary_json:

JSON 中的二进制数据
~~~~~~~~~~~~~~~~~~~

二进制字符串不是合法的 JSON，因此包含二进制数据的 BLOB 列会以一个包含 base64 编码数据的 JSON 对象返回，形如：

.. code-block:: bash

    sqlite-utils dogs.db "select name, content from images" | python -mjson.tool

.. code-block:: output

    [
        {
            "name": "transparent.gif",
            "content": {
                "$base64": true,
                "encoded": "R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7"
            }
        }
    ]

.. _cli_json_values:

嵌套的 JSON 值
~~~~~~~~~~~~~~

如果某一列中存储的是 JSON，默认它会作为转义后的字符串返回：

.. code-block:: bash

    sqlite-utils dogs.db "select * from dogs" | python -mjson.tool

.. code-block:: output

    [
        {
            "id": 1,
            "name": "Cleo",
            "friends": "[{\"name\": \"Pancakes\"}, {\"name\": \"Bailey\"}]"
        }
    ]

可以使用 ``--json-cols`` 选项自动检测这些 JSON 列，并把它们作为嵌套的 JSON 数据输出：

.. code-block:: bash

    sqlite-utils dogs.db "select * from dogs" --json-cols | python -mjson.tool

.. code-block:: output

    [
        {
            "id": 1,
            "name": "Cleo",
            "friends": [
                {
                    "name": "Pancakes"
                },
                {
                    "name": "Bailey"
                }
            ]
        }
    ]

.. _cli_query_csv:

返回 CSV 或 TSV
---------------

可以使用 ``--csv`` 选项以 CSV 格式返回结果：

.. code-block:: bash

    sqlite-utils dogs.db "select * from dogs" --csv

.. code-block:: output

    id,age,name
    1,4,Cleo
    2,2,Pancakes

默认会把列名作为标题行输出。要去掉标题行，请使用 ``--no-headers``：

.. code-block:: bash

    sqlite-utils dogs.db "select * from dogs" --csv --no-headers

.. code-block:: output

    1,4,Cleo
    2,2,Pancakes

用 ``--tsv`` 代替 ``--csv`` 可以得到制表符分隔的值：

.. code-block:: bash

    sqlite-utils dogs.db "select * from dogs" --tsv

.. code-block:: output

    id	age	name
    1	4	Cleo
    2	2	Pancakes

.. _cli_query_table:

表格格式输出
------------

可以使用 ``--table`` 选项（或简写 ``-t``）以表格形式输出查询结果：

.. code-block:: bash

    sqlite-utils dogs.db "select * from dogs" --table

.. code-block:: output

      id    age  name
    ----  -----  --------
       1      4  Cleo
       2      2  Pancakes

可以使用 ``--fmt`` 选项指定不同的表格格式，例如 reStructuredText 对应的 ``rst``：

.. code-block:: bash

    sqlite-utils dogs.db "select * from dogs" --fmt rst

.. code-block:: output

    ====  =====  ========
      id    age  name
    ====  =====  ========
       1      4  Cleo
       2      2  Pancakes
    ====  =====  ========

可用的 ``--fmt`` 选项有：

.. [[[cog
    import tabulate
    cog.out("\n" + "\n".join('- ``{}``'.format(t) for t in tabulate.tabulate_formats) + "\n\n")
.. ]]]

- ``asciidoc``
- ``colon_grid``
- ``double_grid``
- ``double_outline``
- ``fancy_grid``
- ``fancy_outline``
- ``github``
- ``grid``
- ``heavy_grid``
- ``heavy_outline``
- ``html``
- ``jira``
- ``latex``
- ``latex_booktabs``
- ``latex_longtable``
- ``latex_raw``
- ``mediawiki``
- ``mixed_grid``
- ``mixed_outline``
- ``moinmoin``
- ``orgtbl``
- ``outline``
- ``pipe``
- ``plain``
- ``presto``
- ``pretty``
- ``psql``
- ``rounded_grid``
- ``rounded_outline``
- ``rst``
- ``simple``
- ``simple_grid``
- ``simple_outline``
- ``textile``
- ``tsv``
- ``unsafehtml``
- ``youtrack``

.. [[[end]]]

运行 ``sqlite-utils query --help`` 也可以看到这个列表。

.. _cli_query_raw:

返回原始数据（例如二进制内容）
------------------------------

如果表的 ``BLOB`` 列中包含二进制数据，可以使用 ``--raw`` 选项把指定列直接输出到标准输出。

例如，要从 ``BLOB`` 列中取出一张二进制图片并保存为文件，可以这样做：

.. code-block:: bash

    sqlite-utils photos.db "select contents from photos where id=1" --raw > myphoto.jpg

要以原始数据形式返回每条结果的第一列，并以换行分隔，请使用 ``--raw-lines``：

.. code-block:: bash

    sqlite-utils photos.db "select caption from photos" --raw-lines > captions.txt

.. _cli_query_parameters:

使用命名参数
------------

可以使用 ``-p name value`` 向查询传入命名参数：

.. code-block:: bash

    sqlite-utils query dogs.db "select :num * :num2" -p num 5 -p num2 6

.. code-block:: output

    [{":num * :num2": 30}]

这些参数在 SQL 查询中会被正确地加引号和转义，是把其他值与 SQL 组合在一起的安全方式。

.. _cli_query_update_insert_delete:

UPDATE、INSERT 和 DELETE
------------------------

如果执行的是 ``UPDATE``、``INSERT`` 或 ``DELETE`` 查询，命令会返回受影响的行数：

.. code-block:: bash

    sqlite-utils dogs.db "update dogs set age = 5 where name = 'Cleo'"

.. code-block:: output

    [{"rows_affected": 1}]

.. _cli_query_functions:

定义自定义 SQL 函数
-------------------

可以使用 ``--functions`` 选项传入一段 Python 代码，其中定义的额外函数可以在 SQL 查询中调用。

下面的例子定义了一个从 URL 中提取域名的函数：

.. code-block:: bash

    sqlite-utils query sites.db "select url, domain(url) from urls" --functions '
    from urllib.parse import urlparse

    def domain(url):
        return urlparse(url).netloc
    '

代码块中定义的每个可调用对象都会被注册为同名的 SQL 函数，名称以下划线开头的函数除外。

也可以传入包含函数定义的 Python 文件路径：

.. code-block:: bash

    sqlite-utils query sites.db "select url, domain(url) from urls" --functions functions.py

``--functions`` 选项可以使用多次，从多个来源加载函数：

.. code-block:: bash

    sqlite-utils query sites.db "select url, domain(url), extract_path(url) from urls" \
      --functions domain_funcs.py \
      --functions 'def extract_path(url):
        from urllib.parse import urlparse
        return urlparse(url).path'

.. note::
    Python 中对应：:ref:`db.register_function() <python_api_register_function>`

.. _cli_query_extensions:

SQLite 扩展
-----------

可以使用 ``--load-extension`` 选项加载 SQLite 扩展模块，参见 :ref:`cli_load_extension`。

.. code-block:: bash

    sqlite-utils dogs.db "select spatialite_version()" --load-extension=spatialite

.. code-block:: output

    [{"spatialite_version()": "4.3.0a"}]

.. _cli_query_attach:

附加其他数据库
--------------

SQLite 支持跨数据库的 SQL 查询，可以把多个数据库文件中的表数据 join 起来。

可以使用 ``--attach`` 选项附加一个或多个其他数据库，需要提供该数据库要使用的别名，以及磁盘上 SQLite 文件的路径。

下面的例子以别名 ``books`` 附加 ``books.db`` 数据库，然后执行一个把该数据库与默认的 ``dogs.db`` 数据库中的数据组合起来的查询：

.. code-block:: bash

    sqlite-utils dogs.db --attach books books.db \
       'select * from sqlite_master union all select * from books.sqlite_master'

.. note::
    Python 中对应：:ref:`db.attach() <python_api_attach>`

.. _cli_memory:

使用内存数据库直接查询数据
==========================

``sqlite-utils memory`` 命令与 ``sqlite-utils query`` 类似，但它针对的是内存数据库。

你也可以给这个命令传入 CSV 或 JSON 文件，它们会被加载到临时的内存表中，这样无需先单独把数据转换为 SQLite，就能直接对其执行 SQL。

不带任何额外参数时，该命令直接对内存数据库执行 SQL：

.. code-block:: bash

    sqlite-utils memory 'select sqlite_version()'

.. code-block:: output

    [{"sqlite_version()": "3.35.5"}]

它支持与 :ref:`sqlite-utils query <cli_query>` 相同的所有输出格式选项：``--csv``、``--table``、``--nl`` 等：

.. code-block:: bash

    sqlite-utils memory 'select sqlite_version()' --csv

.. code-block:: output

    sqlite_version()
    3.35.5

.. code-block:: bash

    sqlite-utils memory 'select sqlite_version()' --fmt grid

.. code-block:: output

    +--------------------+
    | sqlite_version()   |
    +====================+
    | 3.35.5             |
    +--------------------+

.. _cli_memory_csv_json:

直接对 CSV 或 JSON 执行查询
---------------------------

如果你有 CSV 或 JSON 格式的数据，可以用 ``sqlite-utils memory`` 在一条命令中把它加载到内存 SQLite 数据库并直接查询：

.. code-block:: bash

    sqlite-utils memory data.csv "select * from data"

如果要对不同文件中的数据执行 join，可以向命令传入多个文件：

.. code-block:: bash

    sqlite-utils memory one.csv two.json \
      "select * from one join two on one.id = two.other_id"

JSON 数据的格式应与 :ref:`sqlite-utils insert 命令 <cli_inserting_data>` 支持的格式相同：要么是单个 JSON 对象（视为一行），要么是 JSON 对象列表。

CSV 数据可以用逗号或制表符分隔。

内存表会以去掉扩展名的文件名命名。工具还会为这些表设置别名（使用 SQL 视图）``t1``、``t2`` 等，也可以用别名 ``t`` 指代第一张表：

.. code-block:: bash

    sqlite-utils memory example.csv "select * from t"

如果两个文件同名，会为它们分配数字后缀：

.. code-block:: bash

    sqlite-utils memory foo/data.csv bar/data.csv "select * from data_2"

要从标准输入读取，请使用 ``-`` 或 ``stdin`` 作为文件名，然后用 ``stdin``、``t`` 或 ``t1`` 作为表名：

.. code-block:: bash

    cat example.csv | sqlite-utils memory - "select * from stdin"

输入的 CSV 数据默认使用 ``utf-8`` 编码。如果数据使用其他字符编码，可以用 ``--encoding`` 指定：

.. code-block:: bash

    cat example.csv | sqlite-utils memory - "select * from stdin" --encoding=latin-1

如果要对多个 CSV 文件执行 join，它们必须使用相同的编码。

CSV 或 TSV 数据中的列类型会被自动检测，详见 :ref:`cli_insert_csv_tsv`。可以传入 ``--no-detect-types`` 选项禁用自动类型检测，把所有 CSV 和 TSV 列都视为 ``TEXT``。

.. _cli_memory_explicit:

显式指定格式
------------

默认情况下，``sqlite-utils memory`` 会尝试自动检测输入数据的格式（JSON、TSV 或 CSV）。

你也可以在文件名后加上 ``:csv``、``:tsv``、``:json`` 或 ``:nl`` （换行分隔的 JSON）后缀来显式指定格式。例如：

.. code-block:: bash

    sqlite-utils memory one.dat:csv two.dat:nl \
      "select * from one union select * from two"

这里 ``one.dat`` 的内容会被当作 CSV，``two.dat`` 的内容会被当作换行分隔的 JSON。

要为通过标准输入传入的数据显式指定格式，请使用 ``stdin:format``，例如：

.. code-block:: bash

    cat one.dat | sqlite-utils memory stdin:csv "select * from stdin"

.. _cli_memory_attach:

使用 \-\-attach 将内存数据与已有数据库 join
-------------------------------------------

:ref:`attach 选项 <cli_query_attach>` 可以把数据库文件附加到内存连接上，从而在从文件加载的内存数据与已有 SQLite 数据库文件中的表之间执行 join。示例：

.. code-block:: bash

    echo "id\n1\n3\n5" | sqlite-utils memory - --attach trees trees.db \
      "select * from trees.trees where rowid in (select id from stdin)"

这里的 ``--attach trees trees.db`` 选项使 ``trees.db`` 数据库可以通过别名 ``trees`` 访问。

之后 ``select * from trees.trees where ...`` 就可以查询该数据库中的 ``trees`` 表。

通过管道传入脚本的 CSV 数据位于 ``stdin`` 表中，因此可以用 ``... where rowid in (select id from stdin)`` 返回 ``trees`` 表中 ID 与以 CSV 形式传入的 ID 相匹配的行。

.. _cli_memory_schema_dump_save:

\-\-schema、\-\-analyze、\-\-dump 和 \-\-save
---------------------------------------------

要查看某个或多个文件所对应的内存数据库表结构，请使用 ``--schema``：

.. code-block:: bash

    sqlite-utils memory dogs.csv --schema

.. code-block:: output

    CREATE TABLE "dogs" (
        "id" INTEGER,
        "age" INTEGER,
        "name" TEXT
    );
    CREATE VIEW "t1" AS select * from "dogs";
    CREATE VIEW "t" AS select * from "dogs";

使用 ``--analyze`` 可以执行与 :ref:`analyze-tables <cli_analyze_tables>` 命令等价的操作：

.. code-block:: bash

    sqlite-utils memory dogs.csv --analyze

.. code-block:: output

    dogs.id: (1/3)

      Total rows: 2
      Null rows: 0
      Blank rows: 0

      Distinct values: 2

    dogs.name: (2/3)

      Total rows: 2
      Null rows: 0
      Blank rows: 0

      Distinct values: 2

    dogs.age: (3/3)

      Total rows: 2
      Null rows: 0
      Blank rows: 0

      Distinct values: 2

使用 ``--dump`` 可以输出既创建表、又插入用于填充内存数据库的全部数据的 SQL：

.. code-block:: bash

    sqlite-utils memory dogs.csv --dump

.. code-block:: output

    BEGIN TRANSACTION;
    CREATE TABLE "dogs" (
        "id" INTEGER,
        "age" INTEGER,
        "name" TEXT
    );
    INSERT INTO "dogs" VALUES('1','4','Cleo');
    INSERT INTO "dogs" VALUES('2','2','Pancakes');
    CREATE VIEW "t1" AS select * from "dogs";
    CREATE VIEW "t" AS select * from "dogs";
    COMMIT;

传入 ``--save other.db`` 则会用这些 SQL 填充一个新的数据库文件：

.. code-block:: bash

    sqlite-utils memory dogs.csv --save dogs.db

这些功能主要用作调试工具。如果需要更细粒度地控制数据如何插入 SQLite 数据库文件，请参阅 :ref:`cli_inserting_data` 和 :ref:`cli_insert_csv_tsv`。

.. _cli_rows:

返回表中的所有行
================

可以使用 ``rows`` 命令返回指定表中的每一行：

.. code-block:: bash

    sqlite-utils rows dogs.db dogs

.. code-block:: output

    [{"id": 1, "age": 4, "name": "Cleo"},
     {"id": 2, "age": 2, "name": "Pancakes"}]

该命令接受与 ``query`` 相同的输出选项，因此可以传入 ``--nl``、``--csv``、``--tsv``、``--no-headers``、``--table`` 和 ``--fmt``。

可以使用 ``-c`` 选项指定只返回部分列：

.. code-block:: bash

    sqlite-utils rows dogs.db dogs -c age -c name

.. code-block:: output

    [{"age": 4, "name": "Cleo"},
     {"age": 2, "name": "Pancakes"}]

可以使用 ``--where`` 选项通过 where 子句过滤行：

.. code-block:: bash

    sqlite-utils rows dogs.db dogs -c name --where 'name = "Cleo"'

.. code-block:: output

    [{"name": "Cleo"}]

也可以把 ``--where`` 与 ``-p`` 结合使用，传入命名参数：

.. code-block:: bash

    sqlite-utils rows dogs.db dogs -c name --where 'name = :name' -p name Cleo

.. code-block:: output

    [{"name": "Cleo"}]

可以使用 ``--order column`` 或 ``--order 'column desc'`` 定义排序方式。

使用 ``--limit N`` 只返回前 ``N`` 行。使用 ``--offset N`` 从指定的偏移量开始返回行。

.. note::
    Python 中对应：:ref:`table.rows <python_api_rows>`  命令行参考：:ref:`sqlite-utils rows <cli_ref_rows>`

.. _cli_tables:

列出表
======

可以使用 ``tables`` 命令列出数据库中的表名：

.. code-block:: bash

    sqlite-utils tables mydb.db

.. code-block:: output

    [{"table": "dogs"},
     {"table": "cats"},
     {"table": "chickens"}]

可以使用 ``--csv`` 或 ``--tsv`` 选项以 CSV 输出这个列表：

.. code-block:: bash

    sqlite-utils tables mydb.db --csv --no-headers

.. code-block:: output

    dogs
    cats
    chickens

如果只想查看 FTS4 表，可以使用 ``--fts4`` （FTS5 表则使用 ``--fts5``）：

.. code-block:: bash

    sqlite-utils tables docs.db --fts4

.. code-block:: output

    [{"table": "docs_fts"}]

使用 ``--counts`` 包含每张表的行数：

.. code-block:: bash

    sqlite-utils tables mydb.db --counts

.. code-block:: output

    [{"table": "dogs", "count": 12},
     {"table": "cats", "count": 332},
     {"table": "chickens", "count": 9}]

使用 ``--columns`` 包含每张表的列列表：

.. code-block:: bash

    sqlite-utils tables dogs.db --counts --columns

.. code-block:: output

    [{"table": "Gosh", "count": 0, "columns": ["c1", "c2", "c3"]},
     {"table": "Gosh2", "count": 0, "columns": ["c1", "c2", "c3"]},
     {"table": "dogs", "count": 2, "columns": ["id", "age", "name"]}]

使用 ``--schema`` 包含每张表的表结构：

.. code-block:: bash

    sqlite-utils tables dogs.db --schema --table

.. code-block:: output

    table    schema
    -------  -----------------------------------------------
    Gosh     CREATE TABLE Gosh (c1 text, c2 text, c3 text)
    Gosh2    CREATE TABLE Gosh2 (c1 text, c2 text, c3 text)
    dogs     CREATE TABLE "dogs" (
               "id" INTEGER,
               "age" INTEGER,
               "name" TEXT)

同样支持 ``--nl``、``--csv``、``--tsv``、``--table`` 和 ``--fmt`` 选项。

.. note::
    Python 中对应：:ref:`db.tables 或 db.table_names() <python_api_tables>`  命令行参考：:ref:`sqlite-utils tables <cli_ref_tables>`

.. _cli_views:

列出视图
========

``views`` 命令显示数据库中定义的所有视图：

.. code-block:: bash

    sqlite-utils views sf-trees.db --table --counts --columns --schema

.. code-block:: output

    view         count  columns               schema
    ---------  -------  --------------------  --------------------------------------------------------------
    demo_view   189144  ['qSpecies']          CREATE VIEW demo_view AS select qSpecies from Street_Tree_List
    hello            1  ['sqlite_version()']  CREATE VIEW hello as select sqlite_version()

它接受与 ``tables`` 命令相同的选项：

* ``--columns``
* ``--schema``
* ``--counts``
* ``--nl``
* ``--csv``
* ``--tsv``
* ``--table``

.. note::
    Python 中对应：:ref:`db.views 或 db.view_names() <python_api_views>`  命令行参考：:ref:`sqlite-utils views <cli_ref_views>`

.. _cli_indexes:

列出索引
========

``indexes`` 命令列出数据库中配置的所有索引：

.. code-block:: bash

    sqlite-utils indexes covid.db --table

.. code-block:: output

    table                             index_name                                                seqno    cid  name                 desc  coll      key
    --------------------------------  ------------------------------------------------------  -------  -----  -----------------  ------  ------  -----
    johns_hopkins_csse_daily_reports  idx_johns_hopkins_csse_daily_reports_combined_key             0     12  combined_key            0  BINARY      1
    johns_hopkins_csse_daily_reports  idx_johns_hopkins_csse_daily_reports_country_or_region        0      1  country_or_region       0  BINARY      1
    johns_hopkins_csse_daily_reports  idx_johns_hopkins_csse_daily_reports_province_or_state        0      2  province_or_state       0  BINARY      1
    johns_hopkins_csse_daily_reports  idx_johns_hopkins_csse_daily_reports_day                      0      0  day                     0  BINARY      1
    ny_times_us_counties              idx_ny_times_us_counties_date                                 0      0  date                    1  BINARY      1
    ny_times_us_counties              idx_ny_times_us_counties_fips                                 0      3  fips                    0  BINARY      1
    ny_times_us_counties              idx_ny_times_us_counties_county                               0      1  county                  0  BINARY      1
    ny_times_us_counties              idx_ny_times_us_counties_state                                0      2  state                   0  BINARY      1

它会显示所有表的索引。要查看特定表的索引，请在数据库之后列出这些表：

.. code-block:: bash

    sqlite-utils indexes covid.db johns_hopkins_csse_daily_reports --table

该命令默认只显示明确属于索引的列。要同时包含辅助列，请使用 ``--aux`` 选项，这些列的 ``key`` 会显示为 ``0``。

该命令接受与 ``tables`` 和 ``views`` 命令相同的格式选项。

.. note::
    Python 中对应：:ref:`table.indexes <python_api_introspection_indexes>`  命令行参考：:ref:`sqlite-utils indexes <cli_ref_indexes>`

.. _cli_triggers:

列出触发器
==========

``triggers`` 命令显示数据库中配置的所有触发器：

.. code-block:: bash

    sqlite-utils triggers global-power-plants.db --table

.. code-block:: output

    name             table      sql
    ---------------  ---------  -----------------------------------------------------------------
    plants_insert    plants     CREATE TRIGGER "plants_insert" AFTER INSERT ON "plants"
                                BEGIN
                                    INSERT OR REPLACE INTO "_counts"
                                    VALUES (
                                      'plants',
                                      COALESCE(
                                        (SELECT count FROM "_counts" WHERE "table" = 'plants'),
                                      0
                                      ) + 1
                                    );
                                END

默认显示所有表的触发器。要查看一个或多个特定表的触发器，请把表名作为参数传入：

.. code-block:: bash

    sqlite-utils triggers global-power-plants.db plants

该命令接受与 ``tables`` 和 ``views`` 命令相同的格式选项。

.. note::
    Python 中对应：:ref:`table.triggers 或 db.triggers <python_api_introspection_triggers>`  命令行参考：:ref:`sqlite-utils triggers <cli_ref_triggers>`

.. _cli_schema:

显示表结构
==========

``sqlite-utils schema`` 命令显示数据库完整的 SQL 表结构：

.. code-block:: bash

    sqlite-utils schema dogs.db

.. code-block:: output

    CREATE TABLE "dogs" (
        "id" INTEGER PRIMARY KEY,
        "name" TEXT
    );

这会显示数据库中每张表和每个索引的结构。若只想查看部分表的结构，请把这些表作为额外参数传入：

.. code-block:: bash

    sqlite-utils schema dogs.db dogs chickens

.. note::
    Python 中对应：:ref:`table.schema <python_api_introspection_schema>` 或 :ref:`db.schema <python_api_schema>`  命令行参考：:ref:`sqlite-utils schema <cli_ref_schema>`

.. _cli_analyze_tables:

分析表
======

接触一个新数据库时，了解数据的大致形态会很有帮助。``sqlite-utils analyze-tables`` 命令会检查指定的表（或所有表），并计算这些表中每一列的一些有用信息。

要检查 ``github.db`` 数据库中的 ``tags`` 表，运行：

.. code-block:: bash

    sqlite-utils analyze-tables github.db tags

.. code-block:: output

    tags.repo: (1/3)

      Total rows: 261
      Null rows: 0
      Blank rows: 0

      Distinct values: 14

      Most common:
        88: 107914493
        75: 140912432
        27: 206156866

      Least common:
        1: 209590345
        2: 206649770
        2: 303218369

    tags.name: (2/3)

      Total rows: 261
      Null rows: 0
      Blank rows: 0

      Distinct values: 175

      Most common:
        10: 0.2
        9: 0.1
        7: 0.3

      Least common:
        1: 0.1.1
        1: 0.11.1
        1: 0.1a2

    tags.sha: (3/3)

      Total rows: 261
      Null rows: 0
      Blank rows: 0

      Distinct values: 261

对于每一列，该工具会显示空值（null）行数、空白行数（包含空字符串的行）、不同值的数量；对于并非所有值都各不相同的列，还会显示最常见和最不常见的值。

如果不指定任何表，会分析数据库中的每一张表：

.. code-block:: bash

    sqlite-utils analyze-tables github.db

如果想分析一个或多个特定列，请使用 ``-c`` 选项：

.. code-block:: bash

    sqlite-utils analyze-tables github.db tags -c sha

要显示超过 10 个常见值，请使用 ``--common-limit 20``。要跳过最常见或最不常见值的分析，请使用 ``--no-most`` 或 ``--no-least``：

.. code-block:: bash

    sqlite-utils analyze-tables github.db tags --common-limit 20 --no-least

.. note::
    Python 中对应：:ref:`table.analyze_column() <python_api_analyze_column>`  命令行参考：:ref:`sqlite-utils analyze-tables <cli_ref_analyze_tables>`

.. _cli_analyze_tables_save:

保存分析结果
------------

对于大型数据库文件，``analyze-tables`` 可能需要运行相当长的时间。可以使用 ``--save`` 选项把分析结果保存到名为 ``_analyze_tables_`` 的数据库表中：

.. code-block:: bash

    sqlite-utils analyze-tables github.db --save

``_analyze_tables_`` 表的结构如下：

.. code-block:: sql

    CREATE TABLE "_analyze_tables_" (
        "table" TEXT,
        "column" TEXT,
        "total_rows" INTEGER,
        "num_null" INTEGER,
        "num_blank" INTEGER,
        "num_distinct" INTEGER,
        "most_common" TEXT,
        "least_common" TEXT,
        PRIMARY KEY ("table", "column")
    );

``most_common`` 和 ``least_common`` 列中会包含最常见和最不常见值的嵌套 JSON 数组，形如：

.. code-block:: json

    [
        ["Del Libertador, Av", 5068],
        ["Alberdi Juan Bautista Av.", 4612],
        ["Directorio Av.", 4552],
        ["Rivadavia, Av", 4532],
        ["Yerbal", 4512],
        ["Cosquín", 4472],
        ["Estado Plurinacional de Bolivia", 4440],
        ["Gordillo Timoteo", 4424],
        ["Montiel", 4360],
        ["Condarco", 4288]
    ]

.. _cli_create_database:

创建空数据库
============

可以使用 ``create-database`` 命令创建一个新的空数据库文件：

.. code-block:: bash

    sqlite-utils create-database empty.db

要在新建的数据库上启用 :ref:`cli_wal`，请加上 ``--enable-wal`` 选项：

.. code-block:: bash

    sqlite-utils create-database empty.db --enable-wal

要在新建的数据库上启用 SpatiaLite 元数据，请加上 ``--init-spatialite`` 参数：

.. code-block:: bash

    sqlite-utils create-database empty.db --init-spatialite

它会在一组常见的位置查找 SpatiaLite。要从其他位置加载，请使用 ``--load-extension`` 选项：

.. code-block:: bash

    sqlite-utils create-database empty.db --init-spatialite --load-extension /path/to/spatialite.so

.. _cli_migrate:

运行迁移
========

``migrate`` 命令会把待应用的 Python 迁移应用到数据库上。完整的迁移文件格式和 Python API 请参阅 :ref:`migrations`。

.. code-block:: bash

    sqlite-utils migrate creatures.db path/to/migrations.py

如果省略迁移路径，它会在当前目录及其子目录中查找名为 ``migrations.py`` 的文件：

.. code-block:: bash

    sqlite-utils migrate creatures.db

名称以 ``.`` 开头的子目录、``node_modules`` 目录以及 Python 虚拟环境（任何包含 ``pyvenv.cfg`` 文件的目录）会被跳过。详见 :ref:`migrations_running`。

使用 ``--list`` 列出已应用和待应用的迁移，而不实际运行它们：

.. code-block:: bash

    sqlite-utils migrate creatures.db --list

使用 ``--stop-before`` 在指定名称的迁移之前停止。该选项可以传入多次，并且可以用 ``migration_set:migration_name`` 指定某个迁移集合中的迁移：

.. code-block:: bash

    sqlite-utils migrate creatures.db path/to/migrations.py \
      --stop-before creatures:add_weight \
      --stop-before sales:drop_index

使用 ``--dry-run`` 在一个随后会被回滚的事务中应用待应用的迁移。这可以在不改动数据库的情况下检查它们能否顺利应用；如果数据库文件不存在，也不会创建它：

.. code-block:: bash

    sqlite-utils migrate creatures.db --dry-run

详见 :ref:`migrations_dry_run`。

.. _cli_create_migration:

创建迁移
========

``create-migration`` 命令会向当前目录或其某个子目录中的 ``migrations.py`` 文件添加一个空的迁移函数，查找方式与 :ref:`sqlite-utils migrate <cli_migrate>` 相同。如果没有找到，会在当前目录创建 ``migrations.py``：

.. code-block:: bash

    sqlite-utils create-migration add_weight

使用 ``-f path/to/migrations.py`` 指定具体文件；如果找到了多个 ``migrations.py`` 文件，则必须指定。使用 ``--migration-set name`` 选择迁移集合。传入 ``--no-transactional`` 会以 ``transactional=False`` 注册该迁移。

要创建一个重建已有数据库表结构的初始迁移，请使用 ``--from-schema``：

.. code-block:: bash

    sqlite-utils create-migration initial --from-schema creatures.db

详见 :ref:`migrations_bootstrap`。

.. _cli_record:

把命令记录为迁移
================

``create-table``、``add-column``、``transform``、``create-index`` 和 ``drop-table`` 命令支持 ``--record`` 选项（简写 ``-R``）。命令不会修改数据库，而是把等价的 Python 代码写成一个新的迁移：

.. code-block:: bash

    sqlite-utils add-column creatures.db creatures weight float -R

该迁移会被添加到当前目录或其某个子目录中的 ``migrations.py`` 文件，查找方式与 :ref:`sqlite-utils migrate <cli_migrate>` 相同。如果没有，会在当前目录创建 ``migrations.py``；找到多个则会报错。使用 ``--record-to path/to/migrations.py`` 可以改为写入指定文件。

迁移会先针对数据库进行检查：在一个随后会被回滚的事务中应用它。详见 :ref:`migrations_record`，其中还介绍了 ``--append``、``--migration-name``、``--migration-set`` 和 ``--no-validate`` 选项。

.. _cli_inserting_data:

插入 JSON 数据
==============

如果你有 JSON 格式的数据，可以使用 ``sqlite-utils insert tablename`` 把它插入数据库。如果表不存在，会以正确的（自动检测出的）列创建该表。

你可以传入单个 JSON 对象或 JSON 对象列表，既可以是文件名，也可以通过管道直接传给标准输入（使用 ``-`` 作为文件名）。

下面是最简单的例子：

.. code-block:: bash

    echo '{"name": "Cleo", "age": 4}' | sqlite-utils insert dogs.db dogs -

要把某一列指定为主键，请使用 ``--pk=column_name``。

要创建跨多列的复合主键，请多次使用 ``--pk``。

如果传入一个 JSON 列表，会插入多条记录。例如，如果 ``dogs.json`` 的内容如下：

.. code-block:: json

    [
        {
            "id": 1,
            "name": "Cleo",
            "age": 4
        },
        {
            "id": 2,
            "name": "Pancakes",
            "age": 2
        },
        {
            "id": 3,
            "name": "Toby",
            "age": 6
        }
    ]

可以像这样把这三条记录导入一个自动创建的 ``dogs`` 表，并把 ``id`` 列设为主键：

.. code-block:: bash

    sqlite-utils insert dogs.db dogs dogs.json --pk=id

多次传入 ``--pk`` 可以定义复合主键。

使用 ``--ignore`` 可以跳过主键已存在的记录：

.. code-block:: bash

    sqlite-utils insert dogs.db dogs dogs.json --pk=id --ignore

使用 ``--truncate`` 可以在插入新记录之前删除表中所有已有的行：

.. code-block:: bash

    sqlite-utils insert dogs.db dogs dogs.json --truncate

如果输入是一个空的 JSON 数组（``[]``），``--truncate`` 仍然会删除已有的行。

可以加上 ``--analyze`` 选项，在行插入之后对该表执行 ``ANALYZE``。

.. note::
    Python 中对应：:ref:`table.insert_all() <python_api_bulk_inserts>`  命令行参考：:ref:`sqlite-utils insert <cli_ref_insert>`

.. _cli_inserting_data_binary:

插入二进制数据
--------------

可以先用 base64 编码二进制数据，然后按如下结构组织，把它插入 BLOB 列：

.. code-block:: json

    [
        {
            "name": "transparent.gif",
            "content": {
                "$base64": true,
                "encoded": "R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7"
            }
        }
    ]

.. _cli_inserting_data_nl_json:

插入换行分隔的 JSON
-------------------

也可以使用 ``--nl`` 选项导入换行分隔的 JSON（参见 `JSON Lines <https://jsonlines.org/>`__）：

.. code-block:: bash

    echo '{"id": 1, "name": "Cleo"}
    {"id": 2, "name": "Suna"}' | sqlite-utils insert creatures.db creatures - --nl

换行分隔的 JSON 由以换行分隔的完整 JSON 对象组成。

如果你在用 ``jq`` 处理数据，可以使用 ``jq -c`` 选项输出合法的换行分隔 JSON。

由于 `Datasette <https://datasette.io/>`__ 可以导出换行分隔的 JSON，你可以像这样把 Datasette 和 ``sqlite-utils`` 组合使用：

.. code-block:: bash

    curl -L "https://latest.datasette.io/fixtures/facetable.json?_shape=array&_nl=on" \
        | sqlite-utils insert nl-demo.db facetable - --pk=id --nl

也可以把多个 ``sqlite-utils`` 用管道串起来，创建一个新的 SQLite 数据库文件，其中包含对另一个数据库执行 SQL 查询的结果：

.. code-block:: bash

    sqlite-utils sf-trees.db \
        "select TreeID, qAddress, Latitude, Longitude from Street_Tree_List" --nl \
      | sqlite-utils insert saved.db trees - --nl

.. code-block:: bash

    sqlite-utils saved.db "select * from trees limit 5" --csv

.. code-block:: output

    TreeID,qAddress,Latitude,Longitude
    141565,501X Baker St,37.7759676911831,-122.441396661871
    232565,940 Elizabeth St,37.7517102172731,-122.441498017841
    119263,495X Lakeshore Dr,,
    207368,920 Kirkham St,37.760210314285,-122.47073935813
    188702,1501 Evans Ave,37.7422086702947,-122.387293152263

.. _cli_inserting_data_flatten:

展平嵌套的 JSON 对象
--------------------

``sqlite-utils insert`` 和 ``sqlite-utils memory`` 都期望输入的 JSON 数据是一个 JSON 对象数组，每个对象的顶层键会成为所创建数据库表中的列。

如果数据是嵌套的，可以使用 ``--flatten`` 选项，根据嵌套数据派生出列。

以下面这个名为 ``log.json`` 的示例文档为例：

.. code-block:: json

    {
        "httpRequest": {
            "latency": "0.112114537s",
            "requestMethod": "GET",
            "requestSize": "534",
            "status": 200
        },
        "insertId": "6111722f000b5b4c4d4071e2",
        "labels": {
            "service": "datasette-io"
        }
    }

使用 ``sqlite-utils insert logs.db logs log.json`` 把它插入表中，会创建如下结构的表：

.. code-block:: sql

    CREATE TABLE "logs" (
       "httpRequest" TEXT,
       "insertId" TEXT,
       "labels" TEXT
    );

使用 ``--flatten`` 选项时，列会以 ``topkey_nextkey`` 的形式命名，因此运行 ``sqlite-utils insert logs.db logs log.json --flatten`` 会创建如下结构：

.. code-block:: sql

    CREATE TABLE "logs" (
       "httpRequest_latency" TEXT,
       "httpRequest_requestMethod" TEXT,
       "httpRequest_requestSize" TEXT,
       "httpRequest_status" INTEGER,
       "insertId" TEXT,
       "labels_service" TEXT
    );

.. _cli_insert_csv_tsv:

插入 CSV 或 TSV 数据
====================

如果数据是 CSV 格式，可以使用 ``--csv`` 选项插入：

.. code-block:: bash

    sqlite-utils insert dogs.db dogs dogs.csv --csv

制表符分隔的数据请使用 ``--tsv``：

.. code-block:: bash

    sqlite-utils insert dogs.db dogs dogs.tsv --tsv

数据应当以 Unicode UTF-8 编码。如果数据使用其他字符编码，可以用 ``--encoding`` 选项指定：

.. code-block:: bash

    sqlite-utils insert dogs.db dogs dogs.tsv --tsv --encoding=latin-1

要在插入指定数量的记录后停止（便于快速预览大文件），请使用 ``--stop-after`` 选项：

.. code-block:: bash

    sqlite-utils insert dogs.db dogs dogs.csv --csv --stop-after=10

从文件插入数据时会显示进度条。可以使用 ``--silent`` 选项隐藏进度条。

默认情况下，CSV 或 TSV 文件的列类型会被自动检测，得到 ``TEXT``、``INTEGER`` 和 ``REAL`` 混合的列。要禁用类型检测、把所有列都视为 ``TEXT``，请使用 ``--no-detect-types`` 选项。

检测出的类型只在表由该命令创建时生效。向已存在的表插入 CSV 或 TSV 数据时，已有的列类型保持不变，值会按照表的现有结构插入。

例如，假设 ``creatures.csv`` 文件内容如下：

.. code-block::

    name,age,weight
    Cleo,6,45.5
    Dori,1,3.5

运行下面的命令：

.. code-block:: bash

    sqlite-utils insert creatures.db creatures creatures.csv --csv

会生成带有自动检测类型的表结构：

.. code-block:: bash

    sqlite-utils schema creatures.db

.. code-block:: output

    CREATE TABLE "creatures" (
       "name" TEXT,
       "age" INTEGER,
       "weight" REAL
    );

.. _cli_insert_csv_tsv_column_types:

覆盖列类型
----------

使用 ``--type column-name type`` 覆盖建表时自动选择的类型。该选项可以使用多次，同时适用于 ``insert`` 和 ``upsert``：

.. code-block:: bash

    sqlite-utils insert places.db places places.csv --csv \
        --type zipcode text \
        --type score real

这对邮政编码这类值很有用：它们看起来像整数，但应当以 ``TEXT`` 存储以保留前导零。

列类型应为 ``TEXT``、``INTEGER``、``FLOAT``、``REAL``、``BLOB`` 或 ``ANY`` 之一，匹配时不区分大小写。

``ANY`` 与 ``--strict`` 搭配使用时尤其有用。严格表（strict table）中的 ``ANY`` 列会原样保留值而不做强制转换，因此 ``000123`` 这样的文本会保持为文本，而不会被转换为整数：

.. code-block:: bash

    sqlite-utils insert events.db events events.csv --csv --strict \
        --type payload any

与检测出的列类型一样，``--type`` 只影响由该命令创建的表。如果表已存在，其现有列类型保持不变。

要禁用类型检测、把所有列都视为 TEXT，请使用 ``--no-detect-types``：

.. code-block:: bash

    sqlite-utils insert creatures.db creatures creatures.csv --csv --no-detect-types

如果 CSV 或 TSV 文件中包含空单元格，例如：

::

    name,age,weight
    Cleo,6,
    Dori,,3.5

它们会作为空字符串值 ``""`` 导入 SQLite。

要把它们导入为 ``NULL`` 值，请使用 ``--empty-null`` 选项：

.. code-block:: bash

    sqlite-utils insert creatures.db creatures creatures.csv --csv --empty-null

.. _cli_insert_csv_tsv_delimiter:

其他分隔符和引号字符
--------------------

如果文件使用 ``,`` 以外的分隔符或 ``"`` 以外的引号字符，可以尝试自动检测，也可以显式指定。

``--sniff`` 选项可以尝试检测分隔符：

.. code-block:: bash

    sqlite-utils insert dogs.db dogs dogs.csv --sniff

或者使用 ``--delimiter`` 和 ``--quotechar`` 选项指定。

下面这个 CSV 文件使用 ``;`` 作为分隔符，``|`` 作为引号字符::

    name;description
    Cleo;|Very fine; a friendly dog|
    Pancakes;A local corgi

可以这样导入：

.. code-block:: bash

    sqlite-utils insert dogs.db dogs dogs.csv --delimiter=";" --quotechar="|"

传入 ``--delimiter``、``--quotechar`` 或 ``--sniff`` 即隐含了 ``--csv``，因此可以省略 ``--csv`` 选项。

.. _cli_insert_csv_tsv_no_header:

没有标题行的 CSV 文件
---------------------

CSV 或 TSV 文件的第一行应当包含文件中各列的名称。

如果文件没有这一行，可以使用 ``--no-headers`` 选项，告诉工具不要把第一行当作标题。

这样做时，表的列会被命名为 ``untitled_1``、``untitled_2`` 等。之后可以使用 ``sqlite-utils transform ... --rename`` 命令重命名它们，参见 :ref:`cli_transform_table`。

.. _cli_insert_unstructured:

使用 \-\-lines 和 \-\-text 插入非结构化数据
===========================================

如果你有一个非结构化文件，可以使用 ``--lines`` 把它的内容插入一张只有 ``line`` 列的表中，每行对应文件中的一行。如果你打算之后用 SQL 字符串函数或 :ref:`sqlite-utils convert <cli_convert>` 进一步分析这些行，这会很有用：

.. code-block:: bash

    sqlite-utils insert logs.db loglines logfile.log --lines

这会生成如下表结构：

.. code-block:: sql

    CREATE TABLE "loglines" (
       "line" TEXT
    );

也可以使用 ``--text`` 把文件的全部内容插入一个名为 ``text`` 的单列中：

.. code-block:: bash

    sqlite-utils insert content.db content file.txt --text

此时的表结构为：

.. code-block:: sql

    CREATE TABLE "content" (
       "text" TEXT
    );

.. _cli_insert_convert:

插入数据时应用转换
==================

``--convert`` 选项可以在导入的数据插入数据库之前，对其应用一个 Python 转换函数。它的工作方式与 :ref:`sqlite-utils convert <cli_convert>` 类似。

对于每一条被导入的数据，你的 Python 函数都会收到一个名为 ``row`` 的字典。你可以修改并返回这个字典，或者返回一个全新的字典，以改变将要插入的数据。

假设 ``dogs.json`` 文件内容如下：

.. code-block:: json

    [
        {"id": 1, "name": "Cleo"},
        {"id": 2, "name": "Pancakes"}
    ]

下面的命令会插入这些数据，并为每只狗添加一个值为 ``1`` 的 ``is_good`` 列：

.. code-block:: bash

    sqlite-utils insert dogs.db dogs dogs.json --convert 'row["is_good"] = 1'

``--convert`` 选项同样适用于 ``--csv``、``--tsv`` 和 ``--nl`` 插入选项。

与 ``sqlite-utils convert`` 一样，可以使用 ``--import`` 导入额外的 Python 模块，详见 :ref:`cli_convert_import`。

也可以传入一段代码，先执行一些初始化步骤，再定义一个 ``convert(value)`` 函数，参见 :ref:`cli_convert_complex`。

.. _cli_insert_convert_lines:

\-\-convert 与 \-\-lines 结合使用
---------------------------------

与 ``--lines`` 或 ``--text`` 选项结合使用时，行为会略有不同。

使用 ``--lines`` 时，你的函数收到的不是 ``row`` 字典，而是代表输入中每一行的 ``line`` 字符串。假设 ``access.log`` 文件内容如下::

    INFO:     127.0.0.1:60581 - GET / HTTP/1.1 200 OK
    INFO:     127.0.0.1:60581 - GET /foo/-/static/app.css?cead5a HTTP/1.1 200 OK

可以像这样把它转换为结构化数据：

.. code-block:: bash

    sqlite-utils insert logs.db loglines access.log --convert '
    type, source, _, verb, path, _, status, _ = line.split()
    return {
        "type": type,
        "source": source,
        "verb": verb,
        "path": path,
        "status": status,
    }' --lines

得到的表如下：

======  ===============  ======  ============================  ========
type    source           verb    path                            status
======  ===============  ======  ============================  ========
INFO:   127.0.0.1:60581  GET     /                                  200
INFO:   127.0.0.1:60581  GET     /foo/-/static/app.css?cead5a       200
======  ===============  ======  ============================  ========

.. _cli_insert_convert_text:

\-\-convert 与 \-\-text 结合使用
--------------------------------

使用 ``--text`` 时，命令的全部输入会以名为 ``text`` 的变量提供给函数。

函数可以返回单个字典，它会作为一行插入；也可以返回字典的列表或迭代器，其中每个字典都会被插入。

下面演示如何用 ``--convert`` 和 ``--text`` 为输入中的每个单词插入一条记录：

.. code-block:: bash

    echo 'A bunch of words' | sqlite-utils insert words.db words - \
        --text --convert '({"word": w} for w in text.split())'

结果如下：

.. code-block:: bash

    sqlite-utils dump words.db

.. code-block:: output

    BEGIN TRANSACTION;
    CREATE TABLE "words" (
       "word" TEXT
    );
    INSERT INTO "words" VALUES('A');
    INSERT INTO "words" VALUES('bunch');
    INSERT INTO "words" VALUES('of');
    INSERT INTO "words" VALUES('words');
    COMMIT;


.. _cli_insert_code:

插入由 Python 代码生成的行
==========================

除了提供要导入的 ``FILE``，还可以使用 ``--code`` 选项传入一段生成待插入行的 Python 代码。这相当于在 :ref:`Python API <python_api>` 中调用 ``db["creatures"].insert_all(rows())`` 的命令行版本。

你的代码应当定义一个返回或 yield 字典的 ``rows()`` 函数，或者定义一个 ``rows`` 可迭代对象（例如字典列表）：

.. code-block:: bash

    sqlite-utils insert data.db creatures --code '
    def rows():
        yield {"id": 1, "name": "Cleo"}
        yield {"id": 2, "name": "Suna"}
    ' --pk id

``--code`` 也可以接收一个 Python ``.py`` 文件的路径。

``--code`` 选项同时适用于 ``sqlite-utils insert`` 和 ``sqlite-utils upsert``，并可以与 ``--pk``、``--replace``、``--alter``、``--not-null`` 和 ``--default`` 等表选项组合使用。它不能与 ``FILE`` 参数或 ``--csv``、``--convert`` 等输入格式选项一起使用。

.. _cli_insert_replace:

插入并替换数据
==============

``insert`` 的 ``--replace`` 选项会让具有相同主键的已有记录被新记录完全替换。

要用一条新记录替换 ID 为 2 的狗，运行：

.. code-block:: bash

    echo '{"id": 2, "name": "Pancakes", "age": 3}' | \
        sqlite-utils insert dogs.db dogs - --pk=id --replace

.. note::
    Python 中对应：:ref:`table.insert(..., replace=True) <python_api_insert_replace>`  命令行参考：:ref:`sqlite-utils insert <cli_ref_insert>`

.. _cli_upsert:

Upsert 数据
===========

Upsert 即 "更新或插入"。如果存在具有指定主键的行，就更新所提供的列；如果不存在，就创建该行。

与 ``insert --replace`` 不同，upsert 会忽略那些已存在但没有出现在 upsert 文档中的列值。

例如：

.. code-block:: bash

    echo '{"id": 2, "age": 4}' | \
        sqlite-utils upsert dogs.db dogs - --pk=id

这会把 ID 为 2 的狗的年龄更新为 4；如果该记录不存在，则创建一条新记录（name 为 null）。如果该行确实存在，name 会保持不变。

如果表已存在且有主键，可以省略 ``--pk`` 选项，``sqlite-utils`` 会使用已有的主键。

如果引用了表中不存在的列，命令会失败。要自动创建缺失的列，请使用 ``--alter`` 选项。

.. note::
    sqlite-utils 1.x 中的 ``upsert`` 行为与 2.x 中的 ``insert ... --replace`` 相同。关于这一变更的细节请参阅 `issue #66 <https://github.com/simonw/sqlite-utils/issues/66>`__。


.. note::
    Python 中对应：:ref:`table.upsert() <python_api_upsert>`  命令行参考：:ref:`sqlite-utils upsert <cli_ref_upsert>`

.. _cli_bulk:

批量执行 SQL
============

如果你有 JSON、换行分隔的 JSON、CSV 或 TSV 文件，可以使用 ``sqlite-utils bulk`` 命令，以文件中的每条记录为参数批量执行 SQL 查询。

该命令接受数据库文件、要执行的 SQL，以及包含执行 SQL 查询时所用记录的文件。

SQL 查询中应包含与记录中的键相匹配的 ``:named`` 参数。

例如，假设 ``chickens.csv`` 文件内容如下：

.. code-block::

    id,name
    1,Blue
    2,Snowy
    3,Azi
    4,Lila
    5,Suna
    6,Cardi

可以像这样把这些行插入一个预先创建好的 ``chickens`` 表：

.. code-block:: bash

    sqlite-utils bulk chickens.db \
      'insert into chickens (id, name) values (:id, :name)' \
      chickens.csv --csv

该命令接受与 ``sqlite-utils insert`` 命令相同的选项：默认期望输入 JSON，但可以通过 ``--csv``、``--tsv``、``--nl`` 或上文介绍的其他选项接受其他格式。

默认情况下，所有 SQL 查询都在同一个事务中执行。要每 20 条记录提交一次，请使用 ``--batch-size 20``。

.. _cli_insert_files:

从文件插入数据
==============

``insert-files`` 命令可以把文件内容及其元数据插入 SQLite 表中。

下面的例子把当前目录下所有 GIF 文件插入 ``gifs.db`` 数据库，文件内容放在 ``images`` 表中：

.. code-block:: bash

    sqlite-utils insert-files gifs.db images *.gif

也可以传入一个或多个目录，此时这些目录中的每个文件都会被递归添加：

.. code-block:: bash

    sqlite-utils insert-files gifs.db images path/to/my-gifs

默认情况下，该命令会创建如下结构的表：

.. code-block:: sql

    CREATE TABLE "images" (
        "path" TEXT PRIMARY KEY,
        "content" BLOB,
        "size" INTEGER
    );

内容默认被视为二进制，存储在 ``BLOB`` 列中。可以使用 ``--text`` 选项把内容改为存储在 ``TEXT`` 列中。

可以使用一个或多个 ``-c`` 选项自定义表结构。如果表结构只需要文件的路径、MD5 哈希和最后修改时间，可以这样：

.. code-block:: bash

    sqlite-utils insert-files gifs.db images *.gif -c path -c md5 -c mtime --pk=path

这会得到如下表结构：

.. code-block:: sql

    CREATE TABLE "images" (
        "path" TEXT PRIMARY KEY,
        "md5" TEXT,
        "mtime" REAL
    );

注意这里完全没有 ``content`` 列：如果用 ``-c`` 指定了自定义列，需要包含 ``-c content`` 才会创建该列。

可以使用 ``-c colname:coldef`` 参数修改其中某一列的名称。要把 ``mtime`` 列重命名为 ``last_modified``，可以这样：

.. code-block:: bash

    sqlite-utils insert-files gifs.db images *.gif \
        -c path -c md5 -c last_modified:mtime --pk=path

可以传入 ``--replace`` 或 ``--upsert``，指定插入主键已存在的文件时如何处理。传入 ``--alter`` 会把缺失的列添加到表中。

可用的列定义完整列表如下：

``name``
    文件名，例如 ``cleo.jpg``
``path``
    相对于根目录的文件路径，例如 ``pictures/cleo.jpg``
``fullpath``
    图片的完整解析路径，例如 ``/home/simonw/pictures/cleo.jpg``
``sha256``
    文件内容的 SHA256 哈希
``md5``
    文件内容的 MD5 哈希
``mode``
    文件的权限位，为整数形式，你可能需要把它转换为八进制
``content``
    二进制文件内容，以 BLOB 存储
``content_text``
    文本文件内容，以 TEXT 存储
``mtime``
    文件的修改时间，为自 Unix 纪元以来的浮点秒数
``ctime``
    文件的创建时间，为自 Unix 纪元以来的浮点秒数
``mtime_int``
    修改时间，为整数而非浮点数
``ctime_int``
    创建时间，为整数而非浮点数
``mtime_iso``
    修改时间，为 ISO 时间戳，例如 ``2020-07-27T04:24:06.654246``
``ctime_iso``
    创建时间，为 ISO 时间戳
``size``
    文件大小（字节，整数）
``stem``
    不含扩展名的文件名，对于 ``file.txt.gz`` 为 ``file.txt``
``suffix``
    文件扩展名，对于 ``file.txt.gz`` 为 ``.gz``

可以像这样插入通过管道从标准输入传入的数据：

.. code-block:: bash

    cat dog.jpg | sqlite-utils insert-files dogs.db pics - --name=dog.jpg

``-`` 参数表示从标准输入读取数据。通过 ``--name`` 选项传入的字符串会被用作文件名和路径的值。

从标准输入插入数据时，只支持以下列定义：``name``、``path``、``content``、``content_text``、``sha256``、``md5`` 和 ``size``。

.. _cli_convert:

转换列中的数据
==============

``convert`` 命令可以转换指定列中的数据，例如把日期字符串解析为 ISO 时间戳，或把标签字符串拆分为 JSON 数组。

该命令接受数据库、表、一个或多个列，以及一段针对这些列的值执行的 Python 代码字符串。下面的例子会把 ``articles`` 表中 ``headline`` 列的值替换为大写形式：

.. code-block:: bash

    sqlite-utils convert content.db articles headline 'value.upper()'

Python 代码以字符串形式传入。在这段代码中，``value`` 变量就是当前列的值。

你提供的代码会被编译成一个以 ``value`` 为唯一参数的函数。如果把函数体拆成多行，最后一行应当是 ``return`` 语句：

.. code-block:: bash

    sqlite-utils convert content.db articles headline '
    value = str(value)
    return value.upper()'

你的代码会被自动包装成函数，但你也可以定义一个名为 ``convert(value)`` 的函数，如果存在就会调用它：

.. code-block:: bash

    sqlite-utils convert content.db articles headline '
    def convert(value):
        return value.upper()'

把 ``CODE`` 值设为 ``-`` 可以从标准输入读取代码：

.. code-block:: bash

    cat mycode.py | sqlite-utils convert content.db articles headline -

其中 ``mycode.py`` 包含如下一段 Python 代码：

.. code-block:: python

    def convert(value):
        return value.upper()

转换会应用到指定表的每一行。可以使用 ``--where`` 把范围限制为匹配 ``WHERE`` 子句的行：

.. code-block:: bash

    sqlite-utils convert content.db articles headline 'value.upper()' \
        --where "headline like '%cat%'"

可以在 where 子句中使用命名参数，并通过一个或多个 ``--param`` 选项为其赋值：

.. code-block:: bash

    sqlite-utils convert content.db articles headline 'value.upper()' \
        --where "headline like :query" \
        --param query '%cat%'

``--dry-run`` 选项会针对前十行输出转换的预览，而不修改数据库。

.. note::
    Python 中对应：:ref:`table.convert() <python_api_convert>`  命令行参考：:ref:`sqlite-utils convert <cli_ref_convert>`

.. _cli_convert_import:

导入额外的模块
--------------

可以使用一个或多个 ``--import`` 选项指定需要导入并提供给代码使用的 Python 模块。下面的例子使用 ``textwrap`` 模块把 ``content`` 列按 100 个字符换行：

.. code-block:: bash

    sqlite-utils convert content.db articles content \
        '"\n".join(textwrap.wrap(value, 100))' \
        --import=textwrap

也支持嵌套导入，例如使用 `ElementTree <https://docs.python.org/3/library/xml.etree.elementtree.html>`__：

.. code-block:: bash

    sqlite-utils convert content.db articles content \
        'xml.etree.ElementTree.fromstring(value).attrib["title"]' \
        --import=xml.etree.ElementTree

.. _cli_convert_debugger:

使用调试器
----------

如果在运行转换操作时出错，你可能会看到这样的消息::

    user-defined function raised exception

加上 ``--pdb`` 选项可以捕获错误，并在出错位置打开 Python 调试器。在调试器中输入 ``q`` 后，转换操作会退出。

下面是一次调试会话的示例。首先创建一个 ``articles`` 表，其 ``content`` 列中包含无效的 XML：

.. code-block:: bash

    echo '{"content": "This is not XML"}' | sqlite-utils insert content.db articles -

然后带上 ``--pdb`` 选项运行转换：

.. code-block:: bash

    sqlite-utils convert content.db articles content \
        'xml.etree.ElementTree.fromstring(value).attrib["title"]' \
        --import=xml.etree.ElementTree \
        --pdb

出错时会打开调试器::

    Exception raised, dropping into pdb...: syntax error: line 1, column 0
    > .../python3.11/xml/etree/ElementTree.py(1338)XML()
    -> parser.feed(text)
    (Pdb) args
    text = 'This is not XML'
    parser = <xml.etree.ElementTree.XMLParser object at 0x102c405e0>
    (Pdb) q

这里的 ``args`` 显示调用栈中当前函数的参数。其他可用命令的完整说明请参阅 Python 的 `pdb 文档 <https://docs.python.org/3/library/pdb.html#debugger-commands>`__。

.. _cli_convert_complex:

定义 convert() 函数
-------------------

除了提供针对每个值执行的单行代码，你还可以定义一个名为 ``convert(value)`` 的函数。

借助这一机制，可以执行只在转换开始时运行一次的初始化代码。

下面的例子添加一个新的 ``score`` 列，然后把它更新为一个随机数；在此之前先为随机数生成器设置种子，确保多次运行得到相同的结果：

.. code-block:: bash

    sqlite-utils add-column content.db articles score float --not-null-default 1.0
    sqlite-utils convert content.db articles score '
    import random
    random.seed(10)

    def convert(value):
        return random.random()
    '

.. _cli_convert_recipes:

sqlite-utils convert 内置配方
-----------------------------

内置了多个用于常见操作的配方（recipe）函数：

``r.jsonsplit(value, delimiter=',', type=<class 'str'>)``
  把 ``a,b,c`` 这样的字符串转换为 JSON 数组 ``["a", "b", "c"]``

  ``delimiter`` 参数可以指定其他分隔符。

  ``type`` 参数可以设为 ``float`` 或 ``int``，以生成其他类型的 JSON 数组。例如列的字符串值为 ``1.2,3,4.5`` 时::

      r.jsonsplit(value, type=float)

  会生成这样的数组：``[1.2, 3.0, 4.5]``

``r.parsedate(value, dayfirst=False, yearfirst=False, errors=None)``
  解析日期并转换为 ISO 日期格式：``yyyy-mm-dd``

  对于 ``03/04/05`` 这样的日期，默认按美国的 ``MM/DD/YY`` 格式解释；可以使用 ``dayfirst=True`` 或 ``yearfirst=True`` 改变这类有歧义日期的解释方式。

  使用 ``errors=`` 参数指定值无法解析时的处理方式。

  默认情况下，只要有任何值无法解析就会报错，所有值保持原样。

  设置 ``errors=r.IGNORE`` 会忽略无法解析的值，保持它们不变。

  设置 ``errors=r.SET_NULL`` 会把无法解析的值设为 ``null``。

``r.parsedatetime(value, dayfirst=False, yearfirst=False, errors=None)``
  解析日期时间并转换为 ISO 日期时间格式：``yyyy-mm-ddTHH:MM:SS``

这些配方可以在传给 ``sqlite-utils convert`` 的代码中这样使用：

.. code-block:: bash

    sqlite-utils convert my.db mytable mycolumn \
      'r.jsonsplit(value)'

也可以直接传入配方函数而省略 ``(value)`` 部分，sqlite-utils 会识别出它是可调用对象并自动使用：

.. code-block:: bash

    sqlite-utils convert my.db mytable mycolumn r.parsedate

这种简短写法适用于任何可调用对象，包括从导入模块中获得的函数：

.. code-block:: bash

    sqlite-utils convert my.db mytable mycolumn json.loads --import json

如果要使用文档中列出的参数，请使用完整的函数调用语法：

.. code-block:: bash

    sqlite-utils convert my.db mytable mycolumn \
      'r.jsonsplit(value, delimiter=":")'

.. _cli_convert_output:

把结果保存到其他列
------------------

``--output`` 和 ``--output-type`` 选项可以把转换结果保存到一个单独的列中，如果该列不存在会自动创建：

.. code-block:: bash

    sqlite-utils convert content.db articles headline 'value.upper()' \
      --output headline_upper

新建列的类型默认为 ``text``，可以使用 ``--output-type`` 指定其他列类型。下面的例子会创建一个名为 ``id_as_a_float`` 的浮点列，其中存放每条记录的 ID 加 0.5 后的值：

.. code-block:: bash

    sqlite-utils convert content.db articles id 'float(value) + 0.5' \
      --output id_as_a_float \
      --output-type float

加上 ``--drop`` 可以在操作结束时删除原始列。

.. _cli_convert_multi:

把一列转换为多列
----------------

有时你可能想把一列转换为多个派生列。例如，你可能有一个包含 ``latitude,longitude`` 值的 ``location`` 列，想把它拆分为单独的 ``latitude`` 和 ``longitude`` 列。

可以使用 ``sqlite-utils convert`` 的 ``--multi`` 选项实现。该选项要求你的 Python 代码返回一个 Python 字典：会为字典中的每个键创建并填充新列。

对于 ``latitude,longitude`` 的例子，可以这样：

.. code-block:: bash

    sqlite-utils convert demo.db places location \
    'bits = value.split(",")
    return {
      "latitude": float(bits[0]),
      "longitude": float(bits[1]),
    }' --multi

创建新列时会考虑返回值的类型。在这个例子中，得到的数据库表结构如下：

.. code-block:: sql

    CREATE TABLE "places" (
        "location" TEXT,
        "latitude" REAL,
        "longitude" REAL
    );

代码函数也可以返回 ``None``，此时其输出会被忽略。加上 ``--drop`` 可以在操作结束时删除原始列。

.. _cli_create_table:

创建表
======

大多数情况下，通过插入示例数据来创建表是最快的方式。如果需要在插入数据之前预先创建一张空表，可以使用 ``create-table`` 命令：

.. code-block:: bash

    sqlite-utils create-table mydb.db mytable id integer name text --pk=id

这会创建一张名为 ``mytable`` 的表，包含两列：整数列 ``id`` 和文本列 ``name``，并把 ``id`` 列设为主键。

可以传入任意多个 "列名 列类型" 对。有效的类型有 ``integer``、``text``、``float`` 和 ``blob``。

多次传入 ``--pk`` 可以创建覆盖多列的复合主键。

可以使用 ``--not-null colname`` 指定 NOT NULL 的列，使用 ``--default colname defaultvalue`` 指定列的默认值。

.. code-block:: bash

    sqlite-utils create-table mydb.db mytable \
        id integer \
        name text \
        age integer \
        is_good integer \
        --not-null name \
        --not-null age \
        --default is_good 1 \
        --pk=id

.. code-block:: bash

    sqlite-utils tables mydb.db --schema -t

.. code-block:: output

    table    schema
    -------  --------------------------------
    mytable  CREATE TABLE "mytable" (
                "id" INTEGER PRIMARY KEY,
                "name" TEXT NOT NULL,
                "age" INTEGER NOT NULL,
                "is_good" INTEGER DEFAULT '1'
            )

可以使用 ``--fk colname othertable othercolumn`` 为正在创建的表指定外键关系：

.. code-block:: bash

    sqlite-utils create-table books.db authors \
        id integer \
        name text \
        --pk=id

    sqlite-utils create-table books.db books \
        id integer \
        title text \
        author_id integer \
        --pk=id \
        --fk author_id authors id

.. code-block:: bash

    sqlite-utils tables books.db --schema -t

.. code-block:: output

    table    schema
    -------  -------------------------------------------------
    authors  CREATE TABLE "authors" (
                "id" INTEGER PRIMARY KEY,
                "name" TEXT
             )
    books    CREATE TABLE "books" (
                "id" INTEGER PRIMARY KEY,
                "title" TEXT,
                "author_id" INTEGER REFERENCES "authors"("id")
             )

可以使用 ``--strict`` 以 `SQLite STRICT 模式 <https://www.sqlite.org/stricttables.html>`__ 创建表：

.. code-block:: bash

   sqlite-utils create-table mydb.db mytable id integer name text --strict

对于应当不做强制转换、接受整数、浮点数、文本、二进制数据或 null 的严格列，请使用 ``any`` 类型：

.. code-block:: bash

   sqlite-utils create-table events.db events id integer payload any --strict

.. code-block:: bash

   sqlite-utils tables mydb.db --schema -t

.. code-block:: output

   table    schema
   -------  ------------------------
   mytable  CREATE TABLE "mytable" (
               "id" INTEGER,
               "name" TEXT
            ) STRICT

如果同名的表已经存在，会报错。可以用 ``--ignore`` 静默忽略这个错误，或者用 ``--replace`` 以一张新的空表替换已有的表。

也可以传入 ``--transform``，把已有的表转换为与新结构相匹配。该选项的具体工作方式请参阅 Python 库文档中的 :ref:`python_api_explicit_create`。

.. note::
    Python 中对应：:ref:`table.create() <python_api_explicit_create>`  命令行参考：:ref:`sqlite-utils create-table <cli_ref_create_table>`

.. _cli_renaming_tables:

重命名表
========

可以使用 ``rename-table`` 命令重命名表：

.. code-block:: bash

    sqlite-utils rename-table mydb.db oldname newname

传入 ``--ignore`` 可以忽略因表不存在或新名称已被占用而导致的错误。

.. note::
    Python 中对应：:ref:`db.rename_table() <python_api_rename_table>`  命令行参考：:ref:`sqlite-utils rename-table <cli_ref_rename_table>`

.. _cli_duplicate_table:

复制表
======

``duplicate`` 命令会复制一张表：创建一张结构相同的新表，并复制所有行：

.. code-block:: bash

    sqlite-utils duplicate books.db authors authors_copy

.. note::
    Python 中对应：:ref:`table.duplicate() <python_api_duplicate>`  命令行参考：:ref:`sqlite-utils duplicate <cli_ref_duplicate>`

.. _cli_drop_table:

删除表
======

可以使用 ``drop-table`` 命令删除表：

.. code-block:: bash

    sqlite-utils drop-table mydb.db mytable

使用 ``--ignore`` 可以在表不存在时忽略错误。

.. note::
    Python 中对应：:ref:`table.drop() <python_api_drop>`  命令行参考：:ref:`sqlite-utils drop-table <cli_ref_drop_table>`

.. _cli_transform_table:

转换表
======

``transform`` 命令可以对表执行常规 SQLite ``ALTER TABLE`` 命令无法实现的复杂转换。其工作原理请参阅 :ref:`python_api_transform`。默认情况下，``transform`` 命令会保留表的 ``STRICT`` 模式。

.. code-block:: bash

    sqlite-utils transform mydb.db mytable \
        --drop column1 \
        --rename column2 column_renamed

该命令的每个选项（``--pk-none`` 除外）都可以指定多次。选项如下：

``--type column-name new-type``
    修改指定列的类型。有效的类型有 ``integer``、``text``、``float``、``real``、``blob`` 和 ``any``。把 ``TEXT`` 列改为 ``INTEGER``、``FLOAT`` 或 ``REAL`` 时，恰好为空字符串的值会被转换为 ``NULL``。

``--drop column-name``
    删除指定列。

``--rename column-name new-name``
    把该列重命名为新名称。

``--column-order column``
    多次使用以指定列的新顺序。也可以使用简写 ``-o``。

``--not-null column-name``
    把该列设为 ``NOT NULL``。

``--not-null-false column-name``
    对于当前为 ``NOT NULL`` 的列，去掉 ``NOT NULL``。

``--pk column-name``
    修改该表的主键列。如果要创建复合主键，请多次传入 ``--pk``。

``--pk-none``
    移除该表的主键，使其成为 ``rowid`` 表。

``--default column-name value``
    设置该列的默认值。

``--default-none column``
    移除该列的默认值。

``--drop-foreign-key column``
    删除指定的外键。

``--add-foreign-key column other_table other_column``
    为 ``column`` 添加一个指向 ``other_table.other_column`` 的外键约束。

``--strict``
    把表转换为 `SQLite STRICT 表 <https://www.sqlite.org/stricttables.html>`__。如果当前 SQLite 版本不支持严格表，命令会失败。如果已有的行中包含与其声明的列类型不兼容的值，转换会失败，原表保持不变。

``--no-strict``
    把严格表转换回普通的非严格表。

如果想查看实现该变更将要执行的 SQL 而不实际执行，请加上 ``--sql`` 参数。例如：

.. code-block:: bash

    sqlite-utils transform fixtures.db roadside_attractions \
        --rename pk id \
        --default name Untitled \
        --column-order id \
        --column-order longitude \
        --column-order latitude \
        --drop address \
        --sql

.. code-block:: output

    CREATE TABLE "roadside_attractions_new_4033a60276b9" (
       "id" INTEGER PRIMARY KEY,
       "longitude" FLOAT,
       "latitude" FLOAT,
       "name" TEXT DEFAULT 'Untitled'
    );
    INSERT INTO "roadside_attractions_new_4033a60276b9" ("longitude", "latitude", "id", "name")
       SELECT "longitude", "latitude", "pk", "name" FROM "roadside_attractions";
    DROP TABLE "roadside_attractions";
    PRAGMA legacy_alter_table=ON;
    ALTER TABLE "roadside_attractions_new_4033a60276b9" RENAME TO "roadside_attractions";
    PRAGMA legacy_alter_table=OFF;

被视图引用的表也可以进行转换，视图定义保持不变，详见 :ref:`python_api_transform_views`。

.. note::
    Python 中对应：:ref:`table.transform() <python_api_transform>`  命令行参考：:ref:`sqlite-utils transform <cli_ref_transform>`

.. _cli_transform_table_add_primary_key_to_rowid:

为 rowid 表添加主键
-------------------

没有显式主键的 SQLite 表会被创建为 `rowid 表 <https://www.sqlite.org/rowidtable.html>`__。它们仍然有一个数字主键，位于 ``rowid`` 列中，但这一列不会出现在 ``select *`` 的输出中。示例如下：

.. code-block:: bash

    echo '[{"name": "Azi"}, {"name": "Suna"}]' | \
        sqlite-utils insert chickens.db chickens -
    sqlite-utils schema chickens.db

.. code-block:: output

    CREATE TABLE "chickens" (
       "name" TEXT
    );

.. code-block:: bash

    sqlite-utils chickens.db 'select * from chickens'

.. code-block:: output

    [{"name": "Azi"},
     {"name": "Suna"}]

.. code-block:: bash

    sqlite-utils chickens.db 'select rowid, * from chickens'

.. code-block:: output

    [{"rowid": 1, "name": "Azi"},
     {"rowid": 2, "name": "Suna"}]

可以使用 ``sqlite-utils transform ... --pk id`` 为表添加一个名为 ``id`` 的主键列。该主键会被创建为 ``INTEGER PRIMARY KEY``，已有的 ``rowid`` 值会被复制过去。向表中添加新行时它会自动递增：

.. code-block:: bash

    sqlite-utils transform chickens.db chickens --pk id

.. code-block:: bash

    sqlite-utils schema chickens.db

.. code-block:: output

    CREATE TABLE "chickens" (
       "id" INTEGER PRIMARY KEY,
       "name" TEXT
    );

.. code-block:: bash

    sqlite-utils chickens.db 'select * from chickens'

.. code-block:: output

    [{"id": 1, "name": "Azi"},
     {"id": 2, "name": "Suna"}]

.. code-block:: bash

    echo '{"name": "Cardi"}' | sqlite-utils insert chickens.db chickens -

.. code-block:: bash

    sqlite-utils chickens.db 'select * from chickens'

.. code-block:: output

    [{"id": 1, "name": "Azi"},
     {"id": 2, "name": "Suna"},
     {"id": 3, "name": "Cardi"}]

.. _cli_extract:

把列提取到单独的表中
====================

``sqlite-utils extract`` 命令可以把指定的列提取到一张单独的表中。

关于其工作原理的详细说明（包括执行提取操作前后表结构的示例），请参阅 Python API 文档中的 :ref:`python_api_extract`。

所有被提取的列都为 ``null`` 的行不会被提取：这些行的新外键列会是 ``null``，并且不会在查找表中为它们创建记录。

该命令接受数据库、表以及一个或多个需要提取的列。要从 ``trees`` 表中提取 ``species`` 列，运行：

.. code-block:: bash

    sqlite-utils extract my.db trees species

这会生成如下表结构：

.. code-block:: sql

    CREATE TABLE "trees" (
        "id" INTEGER PRIMARY KEY,
        "TreeAddress" TEXT,
        "species_id" INTEGER,
        FOREIGN KEY(species_id) REFERENCES species(id)
    );
    CREATE TABLE "species" (
        "id" INTEGER PRIMARY KEY,
        "species" TEXT
    );
    CREATE UNIQUE INDEX "idx_species_species"
        ON "species" ("species");

该命令接受以下选项：

``--table TEXT``
    列要被提取到的查找表的名称。默认使用被提取列的名称。

``--fk-column TEXT``
    要添加到原表中的外键列名称。默认为 ``columnname_id``。

``--rename <TEXT TEXT>``
    使用此选项重命名新查找表中创建的列。

``--silent``
    不显示进度条。

下面是一个使用了这些选项的更复杂的例子。它把 `这个包含全球发电厂数据的 CSV 文件 <https://github.com/wri/global-power-plant-database/blob/232a666653e14d803ab02717efc01cdd437e7601/output_database/global_power_plant_database.csv>`__ 转换为 SQLite，然后把 ``country`` 和 ``country_long`` 列提取到单独的 ``countries`` 表中：

.. code-block:: bash

    wget 'https://github.com/wri/global-power-plant-database/blob/232a6666/output_database/global_power_plant_database.csv?raw=true'
    sqlite-utils insert global.db power_plants \
        'global_power_plant_database.csv?raw=true' --csv
    # 提取这些列：
    sqlite-utils extract global.db power_plants country country_long \
        --table countries \
        --fk-column country_id \
        --rename country_long name

运行上述命令后，``sqlite-utils schema global.db`` 会显示如下表结构：

.. code-block:: sql

    CREATE TABLE "countries" (
       "id" INTEGER PRIMARY KEY,
       "country" TEXT,
       "name" TEXT
    );
    CREATE TABLE "power_plants" (
       "country_id" INTEGER,
       "name" TEXT,
       "gppd_idnr" TEXT,
       "capacity_mw" TEXT,
       "latitude" TEXT,
       "longitude" TEXT,
       "primary_fuel" TEXT,
       "other_fuel1" TEXT,
       "other_fuel2" TEXT,
       "other_fuel3" TEXT,
       "commissioning_year" TEXT,
       "owner" TEXT,
       "source" TEXT,
       "url" TEXT,
       "geolocation_source" TEXT,
       "wepp_id" TEXT,
       "year_of_capacity_data" TEXT,
       "generation_gwh_2013" TEXT,
       "generation_gwh_2014" TEXT,
       "generation_gwh_2015" TEXT,
       "generation_gwh_2016" TEXT,
       "generation_gwh_2017" TEXT,
       "generation_data_source" TEXT,
       "estimated_generation_gwh" TEXT,
       FOREIGN KEY("country_id") REFERENCES "countries"("id")
    );
    CREATE UNIQUE INDEX "idx_countries_country_name"
        ON "countries" ("country", "name");

.. note::
    Python 中对应：:ref:`table.extract() <python_api_extract>`  命令行参考：:ref:`sqlite-utils extract <cli_ref_extract>`

.. _cli_create_view:

创建视图
========

可以使用 ``create-view`` 命令创建视图：

.. code-block:: bash

    sqlite-utils create-view mydb.db version "select sqlite_version()"

.. code-block:: bash

    sqlite-utils mydb.db "select * from version"

.. code-block:: output

    [{"sqlite_version()": "3.31.1"}]

使用 ``--replace`` 替换已有的同名视图，使用 ``--ignore`` 在视图已存在时什么也不做。

.. note::
    Python 中对应：:ref:`db.create_view() <python_api_create_view>`  命令行参考：:ref:`sqlite-utils create-view <cli_ref_create_view>`

.. _cli_drop_view:

删除视图
========

可以使用 ``drop-view`` 命令删除视图：

.. code-block:: bash

    sqlite-utils drop-view myview

使用 ``--ignore`` 可以在视图不存在时忽略错误。

.. note::
    Python 中对应：:ref:`view.drop() <python_api_drop>`  命令行参考：:ref:`sqlite-utils drop-view <cli_ref_drop_view>`

.. _cli_add_column:

添加列
======

可以使用 ``add-column`` 命令添加列：

.. code-block:: bash

    sqlite-utils add-column mydb.db mytable nameofcolumn text

最后一个参数是要创建的列的类型，可以是以下之一：

- ``text`` 或 ``str``
- ``integer`` 或 ``int``
- ``float``
- ``blob`` 或 ``bytes``

该参数是可选的，默认为 ``text``。

可以使用 ``--fk`` 选项添加一个引用其他表的外键列：

.. code-block:: bash

    sqlite-utils add-column mydb.db dogs species_id --fk species

这会自动检测 species 表的主键名称，并把它（及其类型）用于新列。

可以使用 ``--fk-col`` 显式指定要引用的列：

.. code-block:: bash

    sqlite-utils add-column mydb.db dogs species_id --fk species --fk-col ref

可以使用 ``--not-null-default`` 为新列设置 ``NOT NULL DEFAULT 'x'`` 约束：

.. code-block:: bash

    sqlite-utils add-column mydb.db dogs friends_count integer --not-null-default 0

.. note::
    Python 中对应：:ref:`table.add_column() <python_api_add_column>`  命令行参考：:ref:`sqlite-utils add-column <cli_ref_add_column>`

.. _cli_add_column_alter:

插入/更新时自动添加列
=====================

如果要插入或 upsert 的数据结构与表不同，可以使用 ``--alter`` 选项自动添加新列：

.. code-block:: bash

    sqlite-utils insert dogs.db dogs new-dogs.json --pk=id --alter

.. note::
    Python 中对应：:ref:`table.insert(..., alter=True) <python_api_add_column_alter>`

.. _cli_add_foreign_key:

添加外键约束
============

``add-foreign-key`` 命令可以为已有的表添加新的外键引用，这是 SQLite 的 ``ALTER TABLE`` 命令所不支持的。

要添加一个外键约束，让 ``books.author_id`` 列指向另一张表的 ``authors.id``，可以这样：

.. code-block:: bash

    sqlite-utils add-foreign-key books.db books author_id authors id

如果省略另一张表和另一列的引用，``sqlite-utils`` 会尝试猜测它们，因此上面的例子也可以写成：

.. code-block:: bash

    sqlite-utils add-foreign-key books.db books author_id

加上 ``--ignore`` 可以忽略已存在的外键（而不是返回错误）：

.. code-block:: bash

    sqlite-utils add-foreign-key books.db books author_id --ignore

更多细节（包括自动猜测表的机制是如何工作的）请参阅 Python API 文档中的 :ref:`python_api_add_foreign_key`。

.. note::
    Python 中对应：:ref:`table.add_foreign_key() <python_api_add_foreign_key>`  命令行参考：:ref:`sqlite-utils add-foreign-key <cli_ref_add_foreign_key>`

.. _cli_add_foreign_keys:

一次添加多个外键
----------------

添加外键需要执行 ``VACUUM``。在大型数据库上这可能是一个开销很大的操作，因此如果要添加多个外键，可以使用 ``add-foreign-keys`` 把它们合并为一次操作（也就只需一次 ``VACUUM``）：

.. code-block:: bash

    sqlite-utils add-foreign-keys books.db \
        books author_id authors id \
        authors country_id countries id

使用该命令时，每个外键都需要用四个参数完整定义：表、列、另一张表和另一列。

.. note::
    Python 中对应：:ref:`db.add_foreign_keys() <python_api_add_foreign_keys>`  命令行参考：:ref:`sqlite-utils add-foreign-keys <cli_ref_add_foreign_keys>`

.. _cli_index_foreign_keys:

为所有外键添加索引
------------------

如果想确保数据库中每个外键列都有对应的索引，可以这样：

.. code-block:: bash

    sqlite-utils index-foreign-keys books.db

.. note::
    Python 中对应：:ref:`db.index_foreign_keys() <python_api_index_foreign_keys>`  命令行参考：:ref:`sqlite-utils index-foreign-keys <cli_ref_index_foreign_keys>`

.. _cli_defaults_not_null:

设置默认值和非空约束
====================

可以使用 ``--not-null`` 和 ``--default`` 选项（``insert`` 和 ``upsert`` 均支持）指定应为 ``NOT NULL`` 的列，或为一个或多个特定列设置数据库默认值：

.. code-block:: bash

    sqlite-utils insert dogs.db dogs_with_scores dogs-with-scores.json \
        --not-null=age \
        --not-null=name \
        --default age 2 \
        --default score 5

.. note::
    Python 中对应：:ref:`not_null= 和 defaults= 参数 <python_api_defaults_not_null>`

.. _cli_create_index:

创建索引
========

可以使用 ``create-index`` 命令为已有的表添加索引：

.. code-block:: bash

    sqlite-utils create-index mydb.db mytable col1 [col2...]

它可以针对单列或多列创建索引。

索引名会根据表和列自动生成。要指定其他名称，请使用 ``--name=name_of_index``。

使用 ``--unique`` 选项创建唯一索引。

使用 ``--if-not-exists`` 可以在同名索引已存在时不再尝试创建。

要按降序为某列添加索引，请在列名前加一个连字符。由于这可能被误认为命令行选项，需要这样写：

.. code-block:: bash

    sqlite-utils create-index mydb.db mytable -- col1 -col2 col3

这会在该表上创建一个 ``(col1, col2 desc, col3)`` 的索引。

如果你的列名本身就以连字符开头，就需要手动执行 ``CREATE INDEX`` SQL 语句来为它们添加索引，而不能使用本工具。

加上 ``--analyze`` 选项，会在索引创建后对其执行 ``ANALYZE``。

.. note::
    Python 中对应：:ref:`table.create_index() <python_api_create_index>`  命令行参考：:ref:`sqlite-utils create-index <cli_ref_create_index>`

.. _cli_drop_index:

删除索引
========

可以使用 ``drop-index`` 命令从已有的表上删除索引：

.. code-block:: bash

    sqlite-utils drop-index mydb.db mytable idx_mytable_col1

使用 ``--ignore`` 可以在该表上不存在该索引时忽略错误。

.. note::
    Python 中对应：:ref:`table.drop_index() <python_api_create_index>`  命令行参考：:ref:`sqlite-utils drop-index <cli_ref_drop_index>`

.. _cli_fts:

配置全文搜索
============

可以像这样为一张表及其一组列启用 SQLite 全文搜索：

.. code-block:: bash

    sqlite-utils enable-fts mydb.db documents title summary

默认会使用 SQLite 的 FTS5 模块。如果想使用 FTS4，请加上 ``--fts4``：

.. code-block:: bash

    sqlite-utils enable-fts mydb.db documents title summary --fts4

``enable-fts`` 命令会用所有已有文档填充新索引。如果之后又添加了更多文档，需要使用 ``populate-fts`` 让它们也被索引：

.. code-block:: bash

    sqlite-utils populate-fts mydb.db documents title summary

更好的做法是使用数据库触发器。首次运行 ``enable-fts`` 时，可以使用 ``--create-triggers`` 选项设置自动更新全文索引的数据库触发器：

.. code-block:: bash

    sqlite-utils enable-fts mydb.db documents title summary --create-triggers

要设置自定义的 FTS 分词器（例如启用 Porter 词干提取），请使用 ``--tokenize=``：

.. code-block:: bash

    sqlite-utils populate-fts mydb.db documents title summary --tokenize=porter

要移除你创建的 FTS 表和触发器，请使用 ``disable-fts``：

.. code-block:: bash

    sqlite-utils disable-fts mydb.db documents

要重建一个或多个 FTS 表（参见 :ref:`python_api_fts_rebuild`），请使用 ``rebuild-fts``：

.. code-block:: bash

    sqlite-utils rebuild-fts mydb.db documents

不传任何表名运行 ``rebuild-fts`` 会重建所有 FTS 表：

.. code-block:: bash

    sqlite-utils rebuild-fts mydb.db

.. note::
    Python 中对应：:ref:`table.enable_fts() <python_api_fts_enable>`  命令行参考：:ref:`sqlite-utils enable-fts <cli_ref_enable_fts>`

.. _cli_search:

执行搜索
========

为表配置好全文搜索后，就可以使用 ``sqlite-utils search`` 进行搜索：

.. code-block:: bash

    sqlite-utils search mydb.db documents searchterm

该命令接受与 ``sqlite-utils query`` 相同的输出选项：``--table``、``--csv``、``--tsv``、``--nl`` 等。

默认先显示相关度最高的匹配结果。可以使用 ``-o`` 选项指定其他排序方式，它接受一个列名，或列名后跟 ``desc``：

.. code-block:: bash

    # 按 rowid 排序
    sqlite-utils search mydb.db documents searchterm -o rowid
    # 按 created 降序排序
    sqlite-utils search mydb.db documents searchterm -o 'created desc'

SQLite 的 `高级搜索语法 <https://www.sqlite.org/fts5.html#full_text_query_syntax>`__ 默认启用。如果希望自动为搜索词加引号、避免它们被解释为高级搜索语法，请使用 ``--quote`` 选项。

可以一次或多次使用 ``-c`` 选项，指定只返回部分列：

.. code-block:: bash

    sqlite-utils search mydb.db documents searchterm -c title -c created

默认会返回所有搜索结果。可以使用 ``--limit 20`` 只返回前 20 条结果。

使用 ``--sql`` 选项可以输出将要执行的 SQL，而不实际执行查询：

.. code-block:: bash

    sqlite-utils search mydb.db documents searchterm --sql

.. code-block:: output

    with original as (
        select
            rowid,
            *
        from "documents"
    )
    select
        "original".*
    from
        "original"
        join "documents_fts" on "original".rowid = "documents_fts".rowid
    where
        "documents_fts" match :query
    order by
        "documents_fts".rank

.. note::
    Python 中对应：:ref:`table.search() <python_api_fts_search>`  命令行参考：:ref:`sqlite-utils search <cli_ref_search>`

.. _cli_enable_counts:

启用缓存计数
============

对大表执行 ``select count(*)`` 查询可能耗时很长。``sqlite-utils`` 可以通过添加维护 ``_counts`` 表的触发器来加速这类查询，详见 :ref:`python_api_cached_table_counts`。

``sqlite-utils enable-counts`` 命令可以为数据库中的每张表或特定的表配置这些触发器。

.. code-block:: bash

    # 为数据库中的每张表配置触发器
    sqlite-utils enable-counts mydb.db

    # 只为特定的表配置触发器
    sqlite-utils enable-counts mydb.db table1 table2

如果 ``_counts`` 表与实际的表行数不再同步，可以使用 ``reset-counts`` 命令修复：

.. code-block:: bash

    sqlite-utils reset-counts mydb.db

.. note::
    Python 中对应：:ref:`table.enable_counts() <python_api_cached_table_counts>`  命令行参考：:ref:`sqlite-utils enable-counts <cli_ref_enable_counts>`

.. _cli_analyze:

使用 ANALYZE 优化索引使用
=========================

`SQLite ANALYZE 命令 <https://www.sqlite.org/lang_analyze.html>`__ 会构建一张统计表，查询规划器可以据此更好地决定某个查询应当使用哪些索引。

如果你的数据库很大，并且你认为索引没有被高效地使用，就应该运行 ``ANALYZE``。

要对数据库中的每个索引运行 ``ANALYZE``，请使用：

.. code-block:: bash

    sqlite-utils analyze mydb.db

也可以通过可选参数传入特定的表或指定名称的索引，只针对它们运行：

.. code-block:: bash

    sqlite-utils analyze mydb.db mytable idx_mytable_name

还可以使用 ``--analyze`` 选项，在执行其他命令时顺带运行 ``ANALYZE``。``create-index``、``insert`` 和 ``upsert`` 命令支持该选项。

.. note::
    Python 中对应：:ref:`db.analyze() <python_api_analyze>`  命令行参考：:ref:`sqlite-utils analyze <cli_ref_analyze>`

.. _cli_vacuum:

Vacuum
======

可以像这样运行 VACUUM 来优化数据库：

.. code-block:: bash

    sqlite-utils vacuum mydb.db

.. note::
    Python 中对应：:ref:`db.vacuum() <python_api_vacuum>`  命令行参考：:ref:`sqlite-utils vacuum <cli_ref_vacuum>`

.. _cli_optimize:

Optimize
========

如果你在使用 SQLite 全文搜索，optimize 命令可以大幅缩小数据库的体积。它会对所有 FTS4 和 FTS5 表执行 OPTIMIZE，然后执行 VACUUM。

如果只想执行 OPTIMIZE 而不执行 VACUUM，请使用 ``--no-vacuum`` 参数。

.. code-block:: bash

    # 优化所有 FTS 表，然后执行 VACUUM
    sqlite-utils optimize mydb.db

    # 优化但跳过 VACUUM
    sqlite-utils optimize --no-vacuum mydb.db

要只优化特定的表而不是所有 FTS 表，请把这些表作为额外参数传入：

.. code-block:: bash

    sqlite-utils optimize mydb.db table_1 table_2

.. note::
    Python 中对应：:ref:`table.optimize() <python_api_fts_optimize>`  命令行参考：:ref:`sqlite-utils optimize <cli_ref_optimize>`

.. _cli_wal:

WAL 模式
========

可以使用 ``enable-wal`` 命令为数据库文件启用 `预写式日志（Write-Ahead Logging） <https://www.sqlite.org/wal.html>`__：

.. code-block:: bash

    sqlite-utils enable-wal mydb.db

可以使用 ``disable-wal`` 禁用 WAL 模式：

.. code-block:: bash

    sqlite-utils disable-wal mydb.db

这两个命令都接受一个或多个数据库文件作为参数。

.. note::
    Python 中对应：:ref:`db.enable_wal() 和 db.disable_wal() <python_api_wal>`  命令行参考：:ref:`sqlite-utils enable-wal <cli_ref_enable_wal>`

.. _cli_dump:

把数据库导出为 SQL
==================

``dump`` 命令会输出指定数据库文件的表结构和全部内容的 SQL 转储：

.. code-block:: bash

    sqlite-utils dump mydb.db
    BEGIN TRANSACTION;
    CREATE TABLE ...
    ...
    COMMIT;

.. note::
    Python 中对应：:ref:`db.iterdump() <python_api_itedump>`  命令行参考：:ref:`sqlite-utils dump <cli_ref_dump>`

.. _cli_load_extension:

加载 SQLite 扩展
================

其中许多命令都可以使用 ``--load-extension=/path/to/extension`` 选项加载额外的 SQLite 扩展，可以用 ``--help`` 确认是否支持，例如 ``sqlite-utils rows --help``。

该选项可以使用多次，以加载多个扩展。

由于 `SpatiaLite <https://www.gaia-gis.it/fossil/libspatialite/index>`__ 经常与 SQLite 一起使用，``spatialite`` 这个值比较特殊：它会在最常见的安装位置中查找 SpatiaLite，免得你需要记住该模块的确切位置：

.. code-block:: bash

    sqlite-utils memory "select spatialite_version()" --load-extension=spatialite

.. code-block:: output

    [{"spatialite_version()": "4.3.0a"}]

.. _cli_spatialite:

SpatiaLite 辅助功能
===================

`SpatiaLite <https://www.gaia-gis.it/fossil/libspatialite/home>`_ 为 SQLite 增加了地理信息能力（类似 PostGIS 之于 PostgreSQL）。`SpatiaLite cookbook <http://www.gaia-gis.it/gaia-sins/spatialite-cookbook-5/index.html>`__ 是了解其能力的好资料。

可以使用 ``sqlite-utils add-geometry-column`` 命令添加几何列，把已有的表转换为地理表：

.. code-block:: bash

    sqlite-utils add-geometry-column spatial.db locations geometry --type POLYGON --srid 4326

添加几何列之前，表（上例中的 ``locations``）必须已经存在。请先使用 ``sqlite-utils create-table``，再使用 ``add-geometry-column``。

使用 ``--type`` 选项指定几何类型。默认情况下，``add-geometry-column`` 使用通用的 ``GEOMETRY``，它适用于任何类型，但某些桌面 GIS 应用可能不支持。

允许使用以下八种类型（不区分大小写）：

* POINT
* LINESTRING
* POLYGON
* MULTIPOINT
* MULTILINESTRING
* MULTIPOLYGON
* GEOMETRYCOLLECTION
* GEOMETRY

.. note::
    Python 中对应：:ref:`table.add_geometry_column() <python_api_gis_add_geometry_column>`  命令行参考：:ref:`sqlite-utils add-geometry-column <cli_ref_add_geometry_column>`

.. _cli_spatialite_indexes:

添加空间索引
------------

有了几何列之后，可以添加空间索引来加速边界框查询：

.. code-block:: bash

    sqlite-utils create-spatial-index spatial.db locations geometry

如何使用空间索引的示例请参阅这篇 `SpatiaLite Cookbook 配方 <http://www.gaia-gis.it/gaia-sins/spatialite-cookbook-5/cookbook_topics.03.html#topic_Wonderful_RTree_Spatial_Index>`__。

.. note::
    Python 中对应：:ref:`table.create_spatial_index() <python_api_gis_create_spatial_index>`  命令行参考：:ref:`sqlite-utils create-spatial-index <cli_ref_create_spatial_index>`

.. _cli_install:

安装包
======

:ref:`convert 命令 <cli_convert>` 以及 :ref:`insert -\\-convert <cli_insert_convert>` 和 :ref:`query -\\-functions <cli_query_functions>` 选项都可以接收 Python 脚本，脚本中可以导入 ``sqlite-utils`` 所在环境中的其他模块。

可以使用 ``sqlite-utils install <package>`` 把 PyPI 上的包直接安装到正确的环境中。它是对 ``pip install`` 的封装。

.. code-block:: bash

    sqlite-utils install beautifulsoup4

使用 ``-U`` 升级已有的包。

.. _cli_uninstall:

卸载包
======

可以使用 ``sqlite-utils uninstall <package>`` 卸载通过 ``sqlite-utils install`` 安装的包：

.. code-block:: bash

    sqlite-utils uninstall beautifulsoup4

使用 ``-y`` 跳过确认提示。
