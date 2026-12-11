.. _upgrading:

==========
 升级指南
==========

本页介绍在 ``sqlite-utils`` 主版本之间升级时，你可能需要对自己的代码或脚本做出的修改。

每个版本的完整变更列表请参阅 :ref:`changelog`。

.. _upgrading_3_to_4:

从 3.x 升级到 4.0
=================

环境要求
--------

- 需要 Python 3.10 或更高版本。
- ``click`` 依赖必须为 8.3.1 或更高版本。

命令行变更
----------

**CSV 和 TSV 导入现在默认进行类型检测。** ``sqlite-utils insert`` 和 ``sqlite-utils upsert`` 在导入 CSV 或 TSV 数据时现在会检测列类型；以前除非传入 ``--detect-types``，否则每一列都会被创建为 ``TEXT``。如需恢复旧行为，请传入新的 ``--no-detect-types`` 参数：

.. code-block:: bash

    sqlite-utils insert data.db rows data.csv --csv --no-detect-types

有两项相关内容已被移除：

- ``SQLITE_UTILS_DETECT_TYPES`` 环境变量。
- 旧的 ``-d/--detect-types`` 参数本身。由于检测已成为默认行为，这个参数不再起任何作用，请从使用了它的脚本中删除。

**convert 命令不再跳过假值。** ``sqlite-utils convert`` 以前会跳过求值为 ``False`` 的值（空字符串、``0``），除非传入 ``--no-skip-false``。现在所有值都会被转换，``--no-skip-false`` 参数已被移除。

**drop-table 和 drop-view 会检查对象类型。** ``sqlite-utils drop-table`` 现在拒绝删除视图，``drop-view`` 拒绝删除表。以前如果名称匹配，它们会悄无声息地删除错误类型的对象。如果你依赖这种行为（可能性不大），请改用对应的命令。

**sqlite-utils tui 已移至插件。** 可选的终端界面现在由 `sqlite-utils-tui <https://github.com/simonw/sqlite-utils-tui>`__ 插件提供：

.. code-block:: bash

    sqlite-utils install sqlite-utils-tui

Python API 变更
---------------

**db.query() 现在拒绝不返回行的 SQL。** 这很可能是你需要对已有代码做出的最常见修改。``db.query()`` 以前接受任何 SQL 语句：传入不返回行的语句（例如不带 ``RETURNING`` 子句的 ``INSERT``、``UPDATE``，或 ``CREATE TABLE``）时，它什么也不做，也不报错。现在这类语句会抛出 ``ValueError``，并被回滚，对数据库没有任何影响。事务控制语句（``BEGIN``、``COMMIT``、``END``、``ROLLBACK``、``SAVEPOINT``、``RELEASE``）以及 ``VACUUM``、``ATTACH`` 和 ``DETACH`` 也会被拒绝并抛出 ``ValueError``，且完全不会被执行。对于不返回行的语句，请使用 ``db.execute()``：

.. code-block:: python

    # 3.x 接受这种写法，但悄无声息地什么也不做：
    db.query("update dogs set name = 'Cleopaws'")

    # 4.0 中对不返回行的 SQL 请使用 execute()：
    db.execute("update dogs set name = 'Cleopaws'")

**db.query() 会立即执行。** ``db.query(sql)`` 以前返回一个生成器，直到开始迭代时才执行 SQL。现在调用方法时 SQL 就会立即运行：行仍然是惰性获取的，但 SQL 中的错误会在调用 ``db.query()`` 的位置抛出，而不是在第一次迭代时抛出；带有 ``RETURNING`` 子句的写操作即使你从不迭代其结果也会生效。

**db.table() 不再返回视图。** 如果 ``name`` 是一个 SQL 视图，``db.table(name)`` 现在会抛出 ``sqlite_utils.db.NoTable`` 异常。视图请使用新的 ``db.view(name)`` 方法：

.. code-block:: python

    table = db.table("my_table")
    view = db.view("my_view")

``db["name"]`` 仍然会根据数据库中实际存在的对象返回 ``Table`` 或 ``View``。

**Upsert 使用 INSERT ... ON CONFLICT。** Upsert 操作现在使用 SQLite 的 ``INSERT ... ON CONFLICT SET`` 语法，而不是以前的 ``INSERT OR IGNORE`` 加 ``UPDATE``。如果你的代码依赖旧行为，请向 ``Database()`` 构造函数传入 ``use_old_upsert=True``，参见 :ref:`python_api_old_upsert`。

**Upsert 的记录必须包含主键。** 如果某条记录缺少任一主键列的值（或该值为 ``None``），``table.upsert()`` 和 ``table.upsert_all()`` 现在会抛出 ``sqlite_utils.db.PrimaryKeyRequired``。以前这类记录会被悄悄地作为新行插入。与此相关，当表已经存在且有主键时，``pk=`` 现在是可选的，会被自动检测。

**浮点列现在是 REAL。** 自动检测出的浮点列会使用正确的 SQLite 类型 ``REAL`` 创建，而不是 ``FLOAT``。检查列类型的代码应当预期得到 ``REAL``。

**生成的表结构使用双引号。** 本库创建的表现在用 ``"双引号"`` 包裹表名和列名，以前使用的是 ``[方括号]``。如果你把 ``table.schema`` 字符串与预期值进行比较，需要更新这些预期值。

**table.convert() 不再跳过假值。** 与上面的命令行变更一致，``table.convert()`` 现在会转换每一个值。``skip_false`` 参数已被移除（以前默认为 ``True``，会跳过空字符串和其他假值）。

**空值不再被提取到查找表中。** 如果所有被提取的列都是 ``null``，``table.extract()`` 和 ``sqlite-utils extract`` 命令会保持这些行不变：新的外键列保留为 ``null``，而不是指向查找表中一条全为 ``null`` 的记录。插入时的 ``extracts=`` 选项同样会把 ``None`` 值保留为 ``null``。与此相关，``table.lookup()`` 现在使用 ``IS`` 比较值，因此查找包含 ``None`` 的值会返回已存在的匹配行；以前每次调用都会插入一条重复的行。

**ensure_autocommit_off() 更名为 ensure_autocommit_on()。** ``db.ensure_autocommit_off()`` 上下文管理器已更名为 ``db.ensure_autocommit_on()``。旧名称描述的是该方法实际行为的反面：它会临时把连接置于驱动层面的自动提交模式（通过设置 ``isolation_level = None``），使 ``PRAGMA journal_mode=wal`` 这类语句可以在隐式事务之外执行。行为本身没有变化，请把调用改为新名称。

**View.enable_fts() 已被移除。** ``View`` 类以前有一个 ``enable_fts()`` 方法，它唯一的作用就是抛出 ``NotImplementedError``，因为视图不支持全文搜索。现在调用它会像其他不存在的方法一样抛出 ``AttributeError``。

**ForeignKey 现在是 dataclass，而不是 namedtuple。** ``table.foreign_keys`` 返回的 ``ForeignKey`` 对象新增了字段：``columns``、``other_columns``、``is_compound``、``on_delete`` 和 ``on_update``，用于表示复合（多列）外键和外键动作。为了干净地容纳这些字段，``ForeignKey`` 现在是一个 dataclass 而不是 ``namedtuple``，因此不能再像元组那样解包或索引。请改为按名称访问字段：

.. code-block:: python

    # 3.x：元组解包，已不再可用：
    for table, column, other_table, other_column in db["courses"].foreign_keys:
        ...

    # 4.0：按名称访问字段：
    for fk in db["courses"].foreign_keys:
        fk.table, fk.column, fk.other_table, fk.other_column

现在尝试旧的解包方式或 ``fk[0]`` 索引会抛出 ``TypeError``，因此使用这些写法的代码会明确地报错，而不是悄悄地产生错误行为。与旧的 namedtuple 一样，``ForeignKey`` 实例是不可变且可哈希的，可以放入集合，也可以用作字典的键。注意相等性比较现在包含 ``on_delete`` 和 ``on_update`` 动作：带有 ``ON DELETE CASCADE`` 的 ``ForeignKey`` 与不带的并不相等。

复合外键以前按每列返回一个 ``ForeignKey``，容易让人误以为是多个独立的单列外键；现在它们会作为一个 ``is_compound=True`` 的 ``ForeignKey`` 返回。对于复合外键，标量字段 ``column`` 和 ``other_column`` 为 ``None``，请改用 ``columns`` 和 ``other_columns`` 元组。单列外键除了类的变化外不受影响：``column``/``other_column`` 的行为与以前相同，``columns``/``other_columns`` 是只含一个元素的元组。

``table.transform()`` 有两处相关的行为变化：复合外键现在在 transform 之后得以保留（以前会被拆分为多个单列外键）；``ON DELETE CASCADE`` 这类 ``ON DELETE``/``ON UPDATE`` 动作现在也会被保留（以前会被悄悄地从表结构中去掉）。

**参数校验错误抛出 ValueError。** 传给 Python API 方法的无效参数（例如不带任何列调用 ``create_table()``，或同时传入 ``ignore=True`` 和 ``replace=True``）现在会抛出 ``ValueError``。以前它们由裸 ``assert`` 语句抛出 ``AssertionError``，而在 ``python -O`` 下这些检查会被悄悄跳过。

**事务行为现在有了明确的定义。** 4.0 引入了 :ref:`db.atomic() <python_api_atomic>` 上下文管理器，并在每个写操作中一致地使用它，完整的模型请参见 :ref:`python_api_transactions`。你可能会注意到以下变化：

- 通过原始 ``db.execute()`` 调用执行的写语句现在会自动提交，除非已经有一个打开的事务，此时它们会加入该事务。以前它们会打开一个没有任何代码去提交的隐式事务。如果你的代码使用 ``db.execute()`` 执行写操作，并依赖 ``db.conn.rollback()`` 撤销它们，请先用新的 ``db.begin()`` 方法显式开启一个事务。
- ``table.transform()`` 这类多步骤操作不再提交你已经打开的事务，而是在其中使用 savepoint。
- 如果在事务打开期间调用 ``db.enable_wal()`` 和 ``db.disable_wal()``，它们会抛出 ``sqlite_utils.db.TransactionError``，而不是悄悄地提交该事务。
- 把 ``Database`` 用作上下文管理器（``with Database(path) as db:``）时，退出时会关闭连接但 *不会* 提交：你用 ``db.begin()`` 显式开启但没有提交的事务会被回滚。
- ``Database()`` 会拒绝使用 Python 3.12+ 的 ``sqlite3.connect(..., autocommit=True)`` 或 ``autocommit=False`` 选项创建的连接，并抛出 ``sqlite_utils.db.TransactionError``。在这类连接上，本库所做的每次写入都会在连接关闭时被悄悄丢弃。

打包变更
--------

- ``sqlite-utils`` 现在使用 ``pyproject.toml`` 取代 ``setup.py``。
- ``pip`` 现在是运行时依赖，供 ``sqlite-utils install`` 和 ``uninstall`` 命令使用。

值得关注的新功能
----------------

这些不是破坏性变更，但都是 4.0 的新功能，升级时值得了解：

- :ref:`数据库迁移系统 <migrations>`，整合了 ``sqlite-migrate`` 插件的功能。如果你使用过该插件，内置系统读取的是同一张 ``_sqlite_migrations`` 表，已经应用过的迁移不会再次运行。请把迁移文件更新为使用 ``from sqlite_utils import Migrations``。
- 支持嵌套事务的 :ref:`db.atomic() <python_api_atomic>`。
- ``table.insert_all()`` 和 ``table.upsert_all()`` 可以接受由列表或元组组成的迭代器来代替字典，参见 :ref:`python_api_insert_lists`。

.. _upgrading_2_to_3:

从 2.x 升级到 3.0
=================

3.0 版本重新设计了搜索功能。破坏性变更很小：

- ``table.search()`` 返回一个按相关度排序的字典生成器。以前返回的是按 ``rowid`` 排序的元组列表。
- 命令行中 ``--csv`` 的简写 ``-c`` 和 ``--fmt`` 的简写 ``-f`` 已被移除，请使用完整的选项名。

.. _upgrading_1_to_2:

从 1.x 升级到 2.0
=================

2.0 版本改变了 *upsert* 的含义。在 1.x 中，``table.upsert()`` 和 ``table.upsert_all()`` 实际执行的是 ``INSERT OR REPLACE`` 操作，会完全替换已有的行。从 2.0 开始，upsert 只更新你提供的列，其他列保持不变。

如果你想要 1.x 的行为，请改用 ``table.insert(..., replace=True)`` 或 ``table.insert_all(..., replace=True)``。
