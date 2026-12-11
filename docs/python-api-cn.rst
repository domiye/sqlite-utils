.. _python_api:

=========================
 sqlite_utils Python 库
=========================

.. contents:: :local:
   :class: this-will-duplicate-information-and-it-is-still-useful-here

.. _python_api_getting_started:

快速上手
========

下面演示如何创建一个新的 SQLite 数据库文件，其中包含一张新的 ``chickens`` 表，并填入四条记录：

.. code-block:: python

    from sqlite_utils import Database

    db = Database("chickens.db")
    db.table("chickens").insert_all([{
        "name": "Azi",
        "color": "blue",
    }, {
        "name": "Lila",
        "color": "blue",
    }, {
        "name": "Suna",
        "color": "gold",
    }, {
        "name": "Cardi",
        "color": "black",
    }])

插入的行会立即保存到数据库文件中：``insert_all()`` 这类方法会自行提交修改，因此不需要调用 ``commit()``。其工作原理请参阅 :ref:`python_api_transactions`。

可以像这样遍历这些行：

.. code-block:: python

    for row in db.table("chickens").rows:
        print(row)

输出如下::

    {'name': 'Azi', 'color': 'blue'}
    {'name': 'Lila', 'color': 'blue'}
    {'name': 'Suna', 'color': 'gold'}
    {'name': 'Cardi', 'color': 'black'}

要执行 SQL 查询，请使用 :ref:`db.query() <python_api_query>`：

.. code-block:: python

    for row in db.query("""
        select color, count(*)
        from chickens group by color
        order by count(*) desc
    """):
        print(row)

输出::

    {'color': 'blue', 'count(*)': 2}
    {'color': 'gold', 'count(*)': 1}
    {'color': 'black', 'count(*)': 1}

.. _python_api_connect:

连接或创建数据库
================

构造数据库对象时，可以传入磁盘上文件的路径，也可以传入一个已有的 SQLite3 数据库连接：

.. code-block:: python

    from sqlite_utils import Database

    db = Database("my_database.db")

如果 ``my_database.db`` 不存在，会自动创建它。

如果想从头重新创建数据库（如果文件已存在，先从磁盘删除它），可以使用 ``recreate=True`` 参数：

.. code-block:: python

    db = Database("my_database.db", recreate=True)

除了文件路径，还可以传入一个已有的 SQLite 连接：

.. code-block:: python

    import sqlite3

    db = Database(sqlite3.connect("my_database.db"))

该连接必须使用 Python 默认的事务处理方式。使用 Python 3.12+ 的 ``sqlite3.connect(..., autocommit=True)`` 或 ``autocommit=False`` 选项创建的连接会被拒绝，并抛出 ``sqlite_utils.db.TransactionError``，参见 :ref:`python_api_transactions_modes`。

如果想创建内存数据库，可以这样：

.. code-block:: python

    db = Database(memory=True)

也可以创建具名的内存数据库。与普通内存数据库不同，只要至少还有一个对该数据库的引用存在，它就可以被多个线程访问。`del db` 会把该数据库从内存中清除。

.. code-block:: python

    db = Database(memory_name="my_shared_database")

创建 ``Database`` 之后，可以通过 ``db.memory`` 和 ``db.memory_name`` 判断它是否基于内存数据库，并读取共享缓存的名称。对于任何内存数据库，``db.memory`` 都为 ``True``；``db.memory_name`` 保存传给 ``memory_name=`` 的名称，否则为 ``None``。

.. code-block:: python

    db = Database(memory_name="shared")
    db.memory       # True
    db.memory_name  # "shared"

连接默认使用 ``PRAGMA recursive_triggers=on``。如果不想使用 `递归触发器 <https://www.sqlite.org/pragma.html#pragma_recursive_triggers>`__，可以这样关闭：

.. code-block:: python

    db = Database(memory=True, recursive_triggers=False)

默认情况下，创建 ``Database`` 对象时，所有实现了 :ref:`plugins_hooks_prepare_connection` 钩子的 :ref:`sqlite-utils 插件 <plugins>` 都会针对该连接执行。可以像这样使用 ``execute_plugins=False`` 选择不执行插件：

.. code-block:: python

    db = Database(memory=True, execute_plugins=False)

可以传入 ``strict=True``，为通过该数据库对象创建的所有表启用 `SQLite STRICT 模式 <https://www.sqlite.org/stricttables.html>`__：

.. code-block:: python

    db = Database("my_database.db", strict=True)

.. _python_api_close:

关闭数据库
----------

数据库对象会维护一个到底层 SQLite 数据库的连接。可以使用 ``.close()`` 方法显式关闭该连接：

.. code-block:: python

    db = Database("my_database.db")
    # ... 使用数据库 ...
    db.close()

``Database`` 对象也可以用作上下文管理器，在 ``with`` 代码块退出时自动关闭连接：

.. code-block:: python

    with Database("my_database.db") as db:
        db["my_table"].insert({"name": "Example"})
    # 连接在这里被自动关闭

退出代码块等价于调用 ``db.close()``：连接被关闭，此时仍处于打开状态的事务会被回滚。这与 SQLite 自身在连接关闭时的行为一致。

实际上这一点很少会产生影响。所有写入数据库的操作（包括原始的 ``db.execute()`` 语句）都会自动提交，因此只有当你用 ``db.begin()`` 显式开启了事务且尚未提交时，这里才会存在打开的事务。在这种情况下，是否提交由你决定：退出时自动提交可能会悄悄地把未完成的工作持久化，例如你的代码提前从代码块中返回时。请在工作完成后调用 ``db.commit()``。

注意这与标准库中 ``sqlite3.Connection`` 的上下文管理器不同：后者在成功时提交，但不会关闭连接。完整的事务模型请参阅 :ref:`python_api_transactions`。

.. _python_api_attach:

附加其他数据库
--------------

SQLite 支持跨数据库的 SQL 查询，可以把多个数据库文件中的表数据 join 起来。

可以使用 ``.attach()`` 方法附加另一个数据库，需要提供该数据库要使用的别名，以及磁盘上 SQLite 文件的路径。

.. code-block:: python

    db = Database("first.db")
    db.attach("second", "second.db")
    # 现在可以执行这样的查询：
    print(db.query("""
    select * from table_in_first
        union all
    select * from second.table_in_second
    """))

可以把传给 ``db.attach(alias, filepath)`` 的别名作为前缀来引用附加数据库中的表，例如上面 SQL 查询中的 ``second.table_in_second``。

.. note::
    命令行中对应：:ref:`sqlite-utils --attach <cli_query_attach>`

.. _python_api_tracing:

跟踪查询
--------

可以使用 ``tracer`` 机制查看 SQLite 正在执行的 SQL 查询。tracer 是你提供的一个函数，每次执行 SQL 时都会以 ``sql`` 和 ``params`` 参数调用它，例如：

.. code-block:: python

    def tracer(sql, params):
        print("SQL: {} - params: {}".format(sql, params))

可以像这样把这个函数传给 ``Database()`` 构造函数：

.. code-block:: python

    db = Database(memory=True, tracer=tracer)

也可以使用 ``with db.tracer(...)`` 上下文管理器，只为某段代码临时开启 tracer 函数：

.. code-block:: python

    db = Database(memory=True)
    # ... 之后
    with db.tracer(print):
        db.table("dogs").insert({"name": "Cleo"})

这个例子只会在 ``with`` 代码块执行期间打印查询。

.. _python_api_executing_queries:

执行查询
========

``Database`` 类提供了几个直接执行 SQL 查询的方法。

.. _python_api_query:

db.query(sql, params)
---------------------

``db.query(sql)`` 函数执行一条 SQL 查询，并返回一个迭代器，其中的 Python 字典代表结果中的各行：

.. code-block:: python

    db = Database(memory=True)
    db.table("dogs").insert_all([{"name": "Cleo"}, {"name": "Pancakes"}])
    for row in db.query("select * from dogs"):
        print(row)
    # 输出：
    # {'name': 'Cleo'}
    # {'name': 'Pancakes'}

调用 ``db.query()`` 时，SQL 查询就会立即执行。结果行会在迭代时惰性获取，因此大型结果集不会一次性全部加载到内存中。由于是立即执行，SQL 中的错误会马上抛出异常；``INSERT ... RETURNING`` 这类语句即使你不迭代其结果也会生效，并且会被提交（除非有打开的事务）。

``db.query()`` 只能用于返回行的 SQL。传入不返回行的语句（例如不带 ``RETURNING`` 子句的 ``INSERT`` 或 ``UPDATE``）会抛出 ``ValueError``。被拒绝的语句会被回滚，因此对数据库没有影响。这类语句请改用 :ref:`db.execute() <python_api_execute>`。

"会被回滚" 这一保证有一个例外：不返回行的 ``PRAGMA`` 语句（例如 ``PRAGMA user_version = 5``）仍然会抛出 ``ValueError``，但它已经生效了。有些 PRAGMA 语句拒绝在事务中运行，因此 PRAGMA 是在用于回滚其他被拒绝语句的 savepoint 之外执行的。不返回行的 PRAGMA 语句请使用 ``db.execute()``。

如果查询返回了多个同名列（例如对两张有同名列的表做 join），后出现的列会被加上数字后缀重命名，从而保证每个值都包含在字典中：

.. code-block:: python

    row = next(db.query("select 1 as id, 2 as id, 3 as id"))
    print(row)
    # 输出：
    # {'id': 1, 'id_2': 2, 'id_3': 3}

如果某个后缀会与查询中的另一列冲突，就会跳过该后缀：``select 1 as id, 2 as id, 3 as id_2`` 返回 ``{'id': 1, 'id_3': 2, 'id_2': 3}``。``table.rows_where()`` 和 ``table.search()`` 也会应用同样的重命名规则。

.. note::
    命令行中对应：:ref:`sqlite-utils query <cli_query>`

.. _python_api_execute:

db.execute(sql, params)
-----------------------

``db.execute()`` 和 ``db.executescript()`` 方法是对底层 SQLite 连接上 ``.execute()`` 和 ``.executescript()`` 的封装。如果注册了 :ref:`tracer 函数 <python_api_tracing>`，这些封装会向它输出日志。

``db.execute(sql)`` 返回执行该 SQL 时所用的 `sqlite3.Cursor <https://docs.python.org/3/library/sqlite3.html#sqlite3.Cursor>`__。

.. code-block:: python

    db = Database(memory=True)
    db.table("dogs").insert({"name": "Cleo"})
    cursor = db.execute("update dogs set name = 'Cleopaws'")
    print(cursor.rowcount)
    # 输出 update 影响的行数
    # 本例中为 2

``.fetchone()`` 和 ``.fetchall()`` 等其他游标方法也可以使用，参见 `标准库文档 <https://docs.python.org/3/library/sqlite3.html#sqlite3.Cursor>`__。

.. note::
    以这种方式执行的写语句会自动提交；如果已有打开的事务，它们会成为该事务的一部分，参见 :ref:`python_api_transactions_execute`。

.. _python_api_parameters:

传递参数
--------

``db.query()`` 和 ``db.execute()`` 都接受可选的第二个参数，用于向 SQL 查询传递参数。

根据查询中使用的参数类型，它可以是元组/列表或字典。以这种方式传入的值会被正确地加引号和转义，有助于避免 SQL 注入漏洞。

SQL 查询中的 ``?`` 参数可以用列表填充：

.. code-block:: python

    db.execute("update dogs set name = ?", ["Cleopaws"])
    # 这会把所有狗都改名为 "Cleopaws"

使用 ``:name`` 的命名参数可以用字典填充：

.. code-block:: python

    dog = next(db.query(
        "select rowid, name from dogs where name = :name",
        {"name": "Cleopaws"}
    ))
    # dog 现在是 {'rowid': 1, 'name': 'Cleopaws'}

这个例子中使用 ``next()`` 获取 ``db.query()`` 方法返回的迭代器中的第一个结果。

.. _python_api_transactions:

事务与保存修改
==============

本库中所有写入数据库的方法，包括 ``insert()``、``upsert()``、``update()``、``delete()``、``delete_where()``、``transform()``、``create_table()``、``create_index()``、``enable_fts()`` 等，都在各自的事务中运行，并在返回之前提交该事务。方法调用一结束，你的修改就已保存到磁盘：

.. code-block:: python

    db = Database("data.db")
    db.table("news").insert({"headline": "Dog wins award"})
    # 新行已经保存，不需要 commit()

通过 :ref:`db.execute() <python_api_transactions_execute>` 执行的原始 SQL 同样如此：写语句一执行完就会被提交。

换一种角度理解：每一次 sqlite-utils 方法调用都是一个独立的工作单元。如果多个方法调用必须全部成功或全部失败，请使用 ``db.atomic()`` 把它们变成一个工作单元。

你永远不需要调用 ``commit()``，也不需要关闭数据库来持久化修改。只有两种情况需要考虑事务：

1. 你想把多个写操作组合在一起，使它们要么全部成功，要么全部失败：请使用 :ref:`db.atomic() <python_api_atomic>`。
2. 你正在使用 ``db.begin()`` :ref:`自行管理事务 <python_api_transactions_manual>`，此时在你提交之前什么都不会被提交：本库永远不会提交你开启的事务。

``with Database(...) as db:`` 不是事务代码块。它管理数据库连接的生命周期，并在退出时关闭连接。事务请使用 ``with db.atomic():``。

.. _python_api_atomic:

使用 db.atomic() 组合修改
-------------------------

使用 ``db.atomic()`` 把多个操作组合到一个事务中：

.. code-block:: python

    with db.atomic():
        db.table("dogs").insert({"id": 1, "name": "Cleo"}, pk="id")
        db.table("dogs").insert({"id": 2, "name": "Pancakes"})

代码块退出时事务提交。如果抛出了异常，代码块内做出的修改会被回滚。

当多个操作代表同一个逻辑变更时，这一点很重要。不使用 ``db.atomic()`` 时，如果后面的方法调用失败，前面的调用仍然保持已提交状态：

.. code-block:: python

    # 这是两个独立的事务
    db.table("accounts").update(1, {"balance": 90})
    db.table("accounts").update(2, {"balance": 110})

    # 这两次更新要么都成功，要么都失败
    with db.atomic():
        db.table("accounts").update(1, {"balance": 90})
        db.table("accounts").update(2, {"balance": 110})

事务还可以提升性能。在 ``db.atomic()`` 之外反复调用 ``insert()``，每次调用都会创建并提交一个单独的事务。批量插入请优先使用 :ref:`insert_all() <python_api_bulk_inserts>`。如果需要在循环中调用多个不同的方法，请用 ``db.atomic()`` 包裹整个循环：

.. code-block:: python

    with db.atomic():
        for row in rows:
            db.table("events").insert(row)

``db.atomic()`` 可以嵌套。嵌套的代码块使用 SQLite savepoint，因此内层代码块中的异常可以只回滚到该 savepoint，而不回滚整个外层事务：

.. code-block:: python

    with db.atomic():
        db.table("dogs").insert({"id": 1, "name": "Cleo"}, pk="id")
        try:
            with db.atomic():
                db.table("dogs").insert({"id": 2, "name": "Pancakes"})
                raise ValueError("skip this one")
        except ValueError:
            pass
        db.table("dogs").insert({"id": 3, "name": "Marnie"})

事务以延迟的 ``BEGIN`` 开启：SQLite 会在代码块内第一条语句运行时获取所需的锁。

.. _python_api_transactions_execute:

使用 db.execute() 执行原始 SQL 写操作
-------------------------------------

通过 :ref:`db.execute() <python_api_execute>` 执行的写语句遵循与其他操作相同的规则：一执行完就会自动提交。

.. code-block:: python

    db.execute("insert into news (headline) values (?)", ["Dog wins award"])
    # 已经提交

``db.execute()`` 参与 sqlite-utils 的事务处理。直接调用 ``db.conn.execute()`` 会绕过该策略，把事务处理交给 Python 底层的 ``sqlite3.Connection``。除非你确实需要更底层的 API，否则请优先使用 ``db.execute()``。

如果有打开的事务（因为调用发生在 ``db.atomic()`` 代码块中，或在 ``db.begin()`` 之后），该语句会成为该事务的一部分，并在事务提交时一起提交：

.. code-block:: python

    with db.atomic():
        db.execute("insert into news (headline) values (?)", ["Dog wins award"])
        db.execute("insert into news (headline) values (?)", ["Cat unimpressed"])
    # 两行一起提交

一个特殊情况：通过 ``db.execute()`` 执行的、会返回行的写操作（例如 ``INSERT ... RETURNING``）无法自动提交，因为它的行还没有被读取。请在获取这些行之后调用 ``db.commit()``，或者对这类语句改用 :ref:`db.query() <python_api_query>`，它会执行写操作并立即提交。

.. _python_api_transactions_manual:

自行管理事务
------------

可以使用 ``db.begin()``、``db.commit()`` 和 ``db.rollback()`` 方法完全手动控制事务：

.. code-block:: python

    db.begin()
    db.table("news").insert({"headline": "Dog wins award"})
    if all_looks_good:
        db.commit()
    else:
        db.rollback()

如果已经有打开的事务，``db.begin()`` 会抛出 ``sqlite3.OperationalError``。如果没有打开的事务，``db.commit()`` 和 ``db.rollback()`` 什么也不做。

本库永远不会提交你开启的事务。如果在你的事务打开期间调用 ``insert()`` 这类写方法（或使用 ``db.atomic()``），它们会通过 SQLite savepoint 参与该事务，而不是提交：退出 ``atomic()`` 代码块会释放其 savepoint，但在你自己提交外层事务之前，什么都不会保存到磁盘。如果你回滚，它们的修改也会一起被回滚。

请优先使用 ``db.atomic()`` 或 ``db.begin()``、``db.commit()`` 和 ``db.rollback()``，而不要把 sqlite-utils 的事务方法与 ``db.conn.commit()``、``db.conn.rollback()`` 或原始事务控制 SQL 混用。混用两个层次会让人很难判断当前事务归哪一层管理。

需要注意的一些相关保护措施：

- 如果在事务打开期间调用 ``db.enable_wal()`` 和 ``db.disable_wal()``，它们会抛出 ``sqlite_utils.db.TransactionError``，因为修改日志模式会顺带提交该事务。
- 如果在启用了 ``PRAGMA foreign_keys`` 的事务打开期间调用 ``table.transform()``，并且该表被带有破坏性 ``ON DELETE`` 动作的外键引用，它会抛出 ``sqlite_utils.db.TransactionError``，因为无法在事务中途关闭该 pragma 来保护那些引用行，参见 :ref:`python_api_transform_foreign_keys_transactions`。
- 关闭数据库（显式调用 ``db.close()``，或退出 ``with Database(...) as db:`` 代码块）会回滚仍处于打开状态的事务，参见 :ref:`python_api_close`。

.. _python_api_transactions_modes:

支持的连接模式
--------------

``db.atomic()`` 以及每个方法自动使用的事务，目前要求连接使用 Python 的旧式事务控制模式（Python 3.12 及以后为 ``sqlite3.LEGACY_TRANSACTION_CONTROL``）。把使用 Python 3.12+ 的 ``sqlite3.connect(..., autocommit=True)`` 或 ``autocommit=False`` 选项创建的连接传给 ``Database()``，会抛出 ``sqlite_utils.db.TransactionError``。

不支持使用 ``autocommit=False`` 的连接，因为 Python 会持续保持一个打开的事务。sqlite-utils 使用 ``Connection.in_transaction`` 区分自己的事务与调用者开启的事务，而在这种模式下无法做出这种区分。

使用 ``autocommit=True`` 的连接目前也会被拒绝，因为 sqlite-utils 尚未正式把它作为受支持的配置开放出来。

.. _python_api_table:

访问表
======

使用 ``db.table()`` 方法访问表，例如：

.. code-block:: python

    table = db.table("my_table")

使用这个工厂函数可以设置 :ref:`python_api_table_configuration`。如果后续的方法调用导致表被创建，传给 ``db.table()`` 的额外关键字参数就会被使用。

``db.table()`` 方法总会返回一个 :ref:`reference_db_table` 实例；如果该表名实际上是一个 SQL 视图，则会抛出 ``sqlite_utils.db.NoTable`` 异常。

也可以使用字典风格的语法访问表或视图，例如：

.. code-block:: python

    table_or_view = db["my_table_or_view_name"]

如果用这两种方式访问的表还不存在，第一次尝试向其中插入或 upsert 数据时会创建它。

.. _python_api_view:

访问视图
========

可以使用 ``db.view()`` 方法访问 SQL 视图，例如：

.. code-block:: python

    view = db.view("my_view")

它会返回一个 :ref:`reference_db_view` 实例；如果该视图不存在，则会抛出 ``sqlite_utils.db.NoView`` 异常。

.. _python_api_tables:

列出表
======

可以使用 ``.table_names()`` 方法列出数据库中的表名::

    >>> db.table_names()
    ['dogs']

只查看 FTS4 表请使用 ``.table_names(fts4=True)``，FTS5 则使用 ``.table_names(fts5=True)``。

也可以通过 ``.tables`` 属性遍历表对象本身::

    >>> db.tables
    [<Table dogs>]

.. note::
    命令行中对应：:ref:`sqlite-utils tables <cli_tables>`

.. _python_api_views:

列出视图
========

``.view_names()`` 显示数据库中的视图列表::

    >>> db.view_names()
    ['good_dogs']

可以通过 ``.views`` 属性遍历视图对象::

    >>> db.views
    [<View good_dogs>]

视图对象与表对象类似，只是任何插入或更新数据的尝试都会抛出错误。视图对象上可用的方法和属性完整列表如下：

* ``columns``
* ``columns_dict``
* ``count``
* ``schema``
* ``rows``
* ``rows_where(where, where_args, order_by, select)``
* ``drop()``

.. note::
    命令行中对应：:ref:`sqlite-utils views <cli_views>`

.. _python_api_rows:

列出行
======

要以字典形式遍历表中的每一行，请使用 ``.rows``::

    >>> db = sqlite_utils.Database("dogs.db")
    >>> for row in db.table("dogs").rows:
    ...     print(row)
    {'id': 1, 'age': 4, 'name': 'Cleo'}
    {'id': 2, 'age': 2, 'name': 'Pancakes'}

可以使用 ``.rows_where(where, where_args)`` 通过 WHERE 子句过滤行::

    >>> db = sqlite_utils.Database("dogs.db")
    >>> for row in db.table("dogs").rows_where("age > ?", [3]):
    ...     print(row)
    {'id': 1, 'age': 4, 'name': 'Cleo'}

第一个参数是一段 SQL 片段。第二个可选参数是要传给该片段的值：可以使用 ``?`` 占位符并传入数组，也可以使用 ``:named`` 参数并传入字典，例如::

    >>> for row in db.table("dogs").rows_where("age > :age", {"age": 3}):
    ...     print(row)
    {'id': 1, 'age': 4, 'name': 'Cleo'}

要返回自定义的列（而不是默认的 ``select *``），请传入 ``select="column1, column2"``::

    >>> db = sqlite_utils.Database("dogs.db")
    >>> for row in db.table("dogs").rows_where(select='name, age'):
    ...     print(row)
    {'name': 'Cleo', 'age': 4}

要指定排序方式，请使用 ``order_by=`` 参数::

    >>> for row in db.table("dogs").rows_where("age > 1", order_by="age"):
    ...     print(row)
    {'id': 2, 'age': 2, 'name': 'Pancakes'}
    {'id': 1, 'age': 4, 'name': 'Cleo'}

降序排序可以使用 ``order_by="age desc"``。

省略 ``where`` 参数即可对表中所有记录排序::

    >>> for row in db.table("dogs").rows_where(order_by="age desc"):
    ...     print(row)
    {'id': 1, 'age': 4, 'name': 'Cleo'}
    {'id': 2, 'age': 2, 'name': 'Pancakes'}

该方法还接受 ``offset=`` 和 ``limit=`` 参数，用于为 SQL 查询指定 OFFSET 和 LIMIT::

    >>> for row in db.table("dogs").rows_where(order_by="age desc", limit=1):
    ...     print(row)
    {'id': 1, 'age': 4, 'name': 'Cleo'}

.. note::
    命令行中对应：:ref:`sqlite-utils rows <cli_rows>`

.. _python_api_rows_count_where:

统计行数
--------

要统计某个 where 过滤条件会返回的行数，请使用 ``.count_where(where, where_args)``：

    >>> db.table("dogs").count_where("age > ?", [1])
    2

.. _python_api_pks_and_rows_where:

列出行及其主键
==============

有时，连同每一行一起获取其主键会很有用，以便把该主键（或主键元组）传给 ``.get()`` 或 ``.update()`` 方法。

``.pks_and_rows_where()`` 方法的签名与 ``.rows_where()`` 相同（``select=`` 参数除外），但它返回的生成器会 yield ``(主键, 行字典)`` 二元组。

主键值通常是单个值；如果表有复合主键，也可能是一个元组。

如果表是 ``rowid`` 表（没有显式的主键列），则返回该 rowid。

::

    >>> db = sqlite_utils.Database(memory=True)
    >>> db.table("dogs").insert({"name": "Cleo"})
    >>> for pk, row in db.table("dogs").pks_and_rows_where():
    ...     print(pk, row)
    1 {'rowid': 1, 'name': 'Cleo'}

    >>> db.table("dogs_with_pk").insert({"id": 5, "name": "Cleo"}, pk="id")
    >>> for pk, row in db.table("dogs_with_pk").pks_and_rows_where():
    ...     print(pk, row)
    5 {'id': 5, 'name': 'Cleo'}

    >>> db.table("dogs_with_compound_pk").insert(
    ...     {"species": "dog", "id": 3, "name": "Cleo"},
    ...     pk=("species", "id")
    ... )
    >>> for pk, row in db.table("dogs_with_compound_pk").pks_and_rows_where():
    ...     print(pk, row)
    ('dog', 3) {'species': 'dog', 'id': 3, 'name': 'Cleo'}

.. _python_api_get:

获取指定记录
============

可以使用 ``table.get()`` 按主键获取一条记录::

    >>> db = sqlite_utils.Database("dogs.db")
    >>> print(db.table("dogs").get(1))
    {'id': 1, 'age': 4, 'name': 'Cleo'}

如果表有复合主键，可以以元组形式传入主键值::

    >>> db.table("compound_dogs").get(("mixed", 3))

如果记录不存在，会抛出 ``NotFoundError``：

.. code-block:: python

    from sqlite_utils.db import NotFoundError

    try:
        row = db.table("dogs").get(5)
    except NotFoundError:
        print("Dog not found")

.. _python_api_schema:

显示表结构
==========

``db.schema`` 属性以字符串形式返回数据库完整的 SQL 表结构::

    >>> db = sqlite_utils.Database("dogs.db")
    >>> print(db.schema)
    CREATE TABLE "dogs" (
        "id" INTEGER PRIMARY KEY,
        "name" TEXT
    );

.. note::
    命令行中对应：:ref:`sqlite-utils schema <cli_schema>`

.. _python_api_creating_tables:

创建表
======

创建新表最简单的方式是向其中插入一条记录：

.. code-block:: python

    from sqlite_utils import Database
    import sqlite3

    db = Database("dogs.db")
    dogs = db.table("dogs")
    dogs.insert({
        "name": "Cleo",
        "twitter": "cleopaws",
        "age": 3,
        "is_good_dog": True,
    })

这会自动创建一张名为 "dogs" 的新表，结构如下::

    CREATE TABLE dogs (
        name TEXT,
        twitter TEXT,
        age INTEGER,
        is_good_dog INTEGER
    )

也可以向 ``.insert()`` 调用传入 ``pk=`` 参数来指定主键。只有当插入的记录导致表被创建时，该参数才会生效：

.. code-block:: python

    dogs.insert({
        "id": 1,
        "name": "Cleo",
        "twitter": "cleopaws",
        "age": 3,
        "is_good_dog": True,
    }, pk="id")

像这样插入一行之后，``dogs.last_rowid`` 属性会返回 SQLite 为最近插入的记录分配的 ``rowid``。

如果你指定了主键，``dogs.last_pk`` 属性会返回最后插入的主键值。在编写创建外键或多对多关系的代码时，这非常有用。

.. _python_api_custom_columns:

自定义列顺序和列类型
--------------------

只要使用的是 Python 3.6 或更高版本，表中列的顺序就由字典中键的顺序决定。

如果想显式设置列的顺序，可以使用 ``column_order=`` 参数：

.. code-block:: python

    db.table("dogs").insert({
        "id": 1,
        "name": "Cleo",
        "twitter": "cleopaws",
        "age": 3,
        "is_good_dog": True,
    }, pk="id", column_order=("id", "twitter", "name"))

不需要把所有列都传给 ``column_order`` 参数。如果只传入部分列，其余的列会按字典中键的顺序排列。

列类型是根据提供的示例数据检测的。有时你可能需要覆盖检测出的类型，例如为以字符串形式提供的数据创建整数列，或者确保第一个示例值为 ``None`` 的表被创建为 ``INTEGER`` 列而不是 ``TEXT`` 列。可以使用 ``columns=`` 参数实现：

.. code-block:: python

    db.table("dogs").insert({
        "id": 1,
        "name": "Cleo",
        "age": "5",
    }, pk="id", columns={"age": int, "weight": float})

这会创建如下结构的表：

.. code-block:: sql

    CREATE TABLE "dogs" (
        "id" INTEGER PRIMARY KEY,
        "name" TEXT,
        "age" INTEGER,
        "weight" REAL
    )

.. _python_api_explicit_create:

显式创建表
----------

可以使用 ``.create()`` 方法直接创建一张新表，而不向其中插入任何数据：

.. code-block:: python

    db.table("cats").create({
        "id": int,
        "name": str,
        "weight": float,
    }, pk="id")

第一个参数是一个字典，指定要创建的列。每一列都与一个表示列类型的 Python 类型配对。这些类型如何工作的完整说明请参阅 :ref:`python_api_add_column`。

该方法接受可选参数 ``pk=``、``column_order=``、``foreign_keys=``、``not_null=set()`` 和 ``defaults=dict()``，下文会分别说明。

如果同名的表已经存在，会抛出 ``sqlite_utils.utils.sqlite3.OperationalError``。

可以传入 ``ignore=True`` 忽略该错误。也可以使用 ``if_not_exists=True``，通过 SQL 的 ``CREATE TABLE IF NOT EXISTS`` 写法达到同样的效果：

.. code-block:: python

    db.table("cats").create({
        "id": int,
        "name": str,
    }, pk="id", if_not_exists=True)

要删除并替换已有的同名表，请传入 ``replace=True``。这是一个 **危险操作**，会导致表中已有数据丢失。

也可以传入 ``transform=True``，让已有的表被 :ref:`转换 <python_api_transform>` 以匹配新的表定义。这同样是一个 **危险操作**，因为它会删除不再出现在 ``.create()`` 调用中的列，运行时请务必小心。

.. code-block:: python

    db.table("cats").create({
        "id": int,
        "name": str,
        "weight": float,
    }, pk="id", transform=True)

如果以下任一项发生了变化，``transform=True`` 选项会更新表结构：

- 指定的列或其类型
- 指定的主键
- 通过 ``column_order=`` 定义的列顺序
- ``not_null=`` 或 ``defaults=`` 参数

目前 ``transform=True`` 不会检测和应用 ``foreign_keys=`` 的变化。

可以传入 ``strict=True`` 以 ``STRICT`` 模式创建表：

.. code-block:: python

    db.table("cats").create({
        "id": int,
        "name": str,
    }, strict=True)

SQLite ``STRICT`` 表可以对需要原样保留 SQLite 存储类型、不做强制转换的值使用 ``ANY`` 列类型。请使用 ``sqlite_utils.ANY`` 标记类型：

.. code-block:: python

    import sqlite_utils

    db.table("events").create({
        "id": int,
        "payload": sqlite_utils.ANY,
    }, pk="id", strict=True)

``ANY`` 列可以存储整数、浮点数、文本、二进制数据或 ``None``。在 ``STRICT`` 表中，``"000123"`` 这样的文本值会保持为文本，前导零完好无损。SQLite 在普通的非 ``STRICT`` 表中也接受 ``ANY`` 列，但这些列会应用数值亲和性，会把同样的值存储为整数 ``123``。

.. note::
    命令行中对应：:ref:`sqlite-utils create-table <cli_create_table>`

.. _python_api_compound_primary_keys:

复合主键
--------

如果想创建一张带有跨多列复合主键的表，可以向任何接受 ``pk=`` 参数的方法传入列名元组。例如：

.. code-block:: python

    db.table("cats").create({
        "id": int,
        "breed": str,
        "name": str,
        "weight": float,
    }, pk=("breed", "id"))

这同样适用于 ``.insert()``、``.insert_all()``、``.upsert()`` 和 ``.upsert_all()`` 方法。

.. _python_api_foreign_keys:

指定外键
--------

任何可以创建表的操作（``.create()``、``.insert()``、``.insert_all()``、``.upsert()`` 和 ``.upsert_all()``）都接受可选的 ``foreign_keys=`` 参数，用于为正在创建的表设置外键约束。

如果你配合 `Datasette <https://datasette.io/>`__ 使用数据库，Datasette 会检测这些约束，并据此生成指向关联记录的超链接。

``foreign_keys`` 参数接受一个列表，指明应当创建哪些外键。列表可以有多种形式，最简单的是列名列表：

.. code-block:: python

    foreign_keys=["author_id"]

本库会按照 :ref:`python_api_add_foreign_key` 中描述的规则，根据列名猜测你想引用哪些表。

也可以更明确一些，传入元组列表：

.. code-block:: python

    foreign_keys=[
        ("author_id", "authors", "id")
    ]

这表示 ``author_id`` 列应当是一个引用 ``authors`` 表中 ``id`` 列的外键。

可以省略元组中的第三项，让被引用的列自动设为该表的主键。完整示例：

.. code-block:: python

    db.table("authors").insert_all([
        {"id": 1, "name": "Sally"},
        {"id": 2, "name": "Asheesh"}
    ], pk="id")
    db.table("books").insert_all([
        {"title": "Hedgehogs of the world", "author_id": 1},
        {"title": "How to train your wolf", "author_id": 2},
    ], foreign_keys=[
        ("author_id", "authors")
    ])

.. _python_api_compound_foreign_keys:

复合外键
~~~~~~~~

要创建复合（多列）外键，请用列名元组代替单个列名：

.. code-block:: python

    db.table("courses").create({
        "course_code": str,
        "campus_name": str,
        "dept_code": str,
    }, pk="course_code", foreign_keys=[
        (("campus_name", "dept_code"), "departments", ("campus_name", "dept_code"))
    ])

这会创建一个表级约束：

.. code-block:: sql

    CREATE TABLE "courses" (
       "course_code" TEXT PRIMARY KEY,
       "campus_name" TEXT,
       "dept_code" TEXT,
       FOREIGN KEY ("campus_name", "dept_code") REFERENCES "departments"("campus_name", "dept_code")
    )

与单列一样，可以省略另一张表的列元组，从而引用另一张表的复合主键：

.. code-block:: python

    foreign_keys=[
        (("campus_name", "dept_code"), "departments")
    ]

要指定 ``ON DELETE`` 或 ``ON UPDATE`` 动作，请改为传入 ``ForeignKey`` 对象：

.. code-block:: python

    from sqlite_utils.db import ForeignKey

    db.table("books").create({
        "id": int,
        "author_id": int,
    }, pk="id", foreign_keys=[
        ForeignKey(
            table="books", column="author_id",
            other_table="authors", other_column="id",
            on_delete="CASCADE",
        )
    ])

外键动作会被 :ref:`table.transform() <python_api_transform>` 保留；在 sqlite-utils 4.0 之前，转换表时它们会被悄悄丢弃。

.. _python_api_table_configuration:

表配置选项
----------

``.insert()``、``.upsert()``、``.insert_all()`` 和 ``.upsert_all()`` 方法都接受许多关键字参数，其中一些影响它们导致表被创建时的行为，另一些影响这些方法本身的行为。

可以通过 ``db.table(...)`` 方法访问表来为这些方法设置默认值（而不是使用 ``db.table("table_name")``），例如：

.. code-block:: python

    table = db.table(
        "authors",
        pk="id",
        not_null={"name", "score"},
        column_order=("id", "name", "score", "url")
    )
    # 现在可以这样调用 .insert()：
    table.insert({"id": 1, "name": "Tracy", "score": 5})

可以通过这种方式指定的配置选项有 ``pk``、``foreign_keys``、``column_order``、``not_null``、``defaults``、``batch_size``、``hash_id``、``hash_id_columns``、``alter``、``ignore``、``replace``、``extracts``、``conversions``、``columns``、``strict``。下文会逐一说明。

.. _python_api_defaults_not_null:

设置默认值和非空约束
--------------------

所有可能导致表被创建的方法都接受可选参数 ``not_null=set()`` 和 ``defaults=dict()``。接受这些可选参数的方法有：

* ``db.create_table(...)``
* ``table.create(...)``
* ``table.insert(...)``
* ``table.insert_all(...)``
* ``table.upsert(...)``
* ``table.upsert_all(...)``

可以使用 ``not_null=`` 传入一组列名，这些列在创建时会被设置 ``NOT NULL`` 约束。

可以使用 ``defaults=`` 传入一个字典，把列映射到应在 ``CREATE TABLE`` 语句中指定的默认值。

下面是一个使用这些功能的例子：

.. code-block:: python

    db.table("authors").insert_all(
        [{"id": 1, "name": "Sally", "score": 2}],
        pk="id",
        not_null={"name", "score"},
        defaults={"score": 1},
    )
    db.table("authors").insert({"name": "Dharma"})

    list(db.table("authors").rows)
    # 输出：
    # [{'id': 1, 'name': 'Sally', 'score': 2},
    #  {'id': 3, 'name': 'Dharma', 'score': 1}]
    print(db.table("authors").schema)
    # 输出：
    # CREATE TABLE "authors" (
    #     "id" INTEGER PRIMARY KEY,
    #     "name" TEXT NOT NULL,
    #     "score" INTEGER NOT NULL DEFAULT 1
    # )


.. note::
    命令行中对应：:ref:`sqlite-utils insert --not-null 和 --default <cli_defaults_not_null>`

.. _python_api_rename_table:

重命名表
========

``db.rename_table(old_name, new_name)`` 方法可以重命名表：

.. code-block:: python

    db.rename_table("my_table", "new_name_for_my_table")

它会执行以下 SQL：

.. code-block:: sql

    ALTER TABLE [my_table] RENAME TO [new_name_for_my_table]

.. note::
    命令行中对应：:ref:`sqlite-utils rename-table <cli_renaming_tables>`

.. _python_api_duplicate:

复制表
======

``table.duplicate()`` 方法会创建表的副本，同时复制表结构和表中的所有行：

.. code-block:: python

    db.table("authors").duplicate("authors_copy")

新的 ``authors_copy`` 表中现在包含 ``authors`` 数据的一份副本。

如果表不存在，该方法会抛出 ``sqlite_utils.db.NoTable``。

.. note::
    命令行中对应：:ref:`sqlite-utils duplicate <cli_duplicate_table>`

.. _python_api_bulk_inserts:

批量插入
========

如果要插入多条记录，``insert_all()`` 方法是效率高得多的方式。与 ``insert()`` 一样，它会自动检测需要创建的列，但它会检查第一批 100 条数据来帮助决定这些列的类型。

用法如下：

.. code-block:: python

    db.table("dogs").insert_all([{
        "id": 1,
        "name": "Cleo",
        "twitter": "cleopaws",
        "age": 3,
        "is_good_dog": True,
    }, {
        "id": 2,
        "name": "Marnie",
        "twitter": "MarnieTheDog",
        "age": 16,
        "is_good_dog": True,
    }], pk="id", column_order=("id", "twitter", "name"))

``CREATE TABLE`` 语句中使用的列类型是根据第一批行中的数据类型自动推导的。后续批次中如果出现额外的列，会抛出 ``sqlite3.OperationalError`` 异常；如果提供了 ``alter=True`` 参数，则会创建这些新列。

该函数可以接受行的迭代器或生成器，并按批大小提交它们。默认批大小为 100，可以使用 ``batch_size`` 参数指定其他大小：

.. code-block:: python

    db.table("big_table").insert_all(({
        "id": 1,
        "name": "Name {}".format(i),
    } for i in range(10000)), batch_size=1000)

使用 ``ignore=True`` 可以跳过主键已存在的记录。``.insert({...}, ignore=True)`` 和 ``.insert_all([...], ignore=True)`` 都支持。

使用 ``truncate=True`` 可以在插入新记录之前删除表中所有已有的行。如果你想替换表中的数据，这会很有用。

当 ``truncate=True`` 时，空的可迭代对象，或只包含列名的列表/元组迭代器，也会删除所有已有的行。

传入 ``analyze=True`` 会在插入新记录之后对该表执行 ``ANALYZE``。

.. note::
    命令行中对应：:ref:`sqlite-utils insert <cli_inserting_data>`

.. _python_api_insert_lists:

从列表或元组迭代器插入数据
--------------------------

除了传入字典的迭代器，还可以传入列表或元组的迭代器。迭代器 yield 的第一项必须是由字符串列名组成的列表或元组，后续各项应为值的列表或元组：

.. code-block:: python

    db["creatures"].insert_all([
        ["name", "species"],
        ["Cleo", "dog"],
        ["Lila", "chicken"],
        ["Bants", "chicken"],
    ])

生成器同样适用：

.. code-block:: python

    def creatures():
        yield "id", "name", "city"
        yield 1, "Cleo", "San Francisco"
        yield 2, "Lila", "Los Angeles"

    db["creatures"].insert_all(creatures())

元组和列表都受支持。

.. _python_api_insert_replace:

插入并替换数据
==============

如果尝试使用已存在的主键插入数据，``.insert()`` 或 ``.insert_all()`` 方法会抛出 ``sqlite3.IntegrityError`` 异常。

下面的例子会捕获该异常：

.. code-block:: python

    from sqlite_utils.utils import sqlite3

    try:
        db.table("dogs").insert({"id": 1, "name": "Cleo"}, pk="id")
    except sqlite3.IntegrityError:
        print("Record already exists with that primary key")

从 ``sqlite_utils.utils.sqlite3`` 导入，可以确保即使你使用的是 ``pysqlite3`` 库而不是 Python 标准库的 ``sqlite3`` 模块，代码也能继续正常工作。

使用 ``ignore=True`` 参数可以忽略该错误：

.. code-block:: python

    # 如果 id=1 的记录已存在，这里会静默失败
    db.table("dogs").insert({"id": 1, "name": "Cleo"}, pk="id", ignore=True)

要替换主键匹配的已有记录，请向 ``.insert()`` 或 ``.insert_all()`` 传入 ``replace=True`` 参数：

.. code-block:: python

    db.table("dogs").insert_all([{
        "id": 1,
        "name": "Cleo",
        "twitter": "cleopaws",
        "age": 3,
        "is_good_dog": True,
    }, {
        "id": 2,
        "name": "Marnie",
        "twitter": "MarnieTheDog",
        "age": 16,
        "is_good_dog": True,
    }], pk="id", replace=True)

.. note::
    在 sqlite-utils 2.0 之前，``.upsert()`` 和 ``.upsert_all()`` 方法的行为与如今的 ``.insert(replace=True)`` 相同。2.0 中这些方法的新行为请参阅 :ref:`python_api_upsert`。

.. note::
    命令行中对应：:ref:`sqlite-utils insert --replace <cli_insert_replace>`

.. _python_api_update:

更新指定记录
============

可以使用 ``table.update()`` 按主键更新一条记录::

    >>> db = sqlite_utils.Database("dogs.db")
    >>> print(db.table("dogs").get(1))
    {'id': 1, 'age': 4, 'name': 'Cleo'}
    >>> db.table("dogs").update(1, {"age": 5})
    >>> print(db.table("dogs").get(1))
    {'id': 1, 'age': 5, 'name': 'Cleo'}

``update()`` 的第一个参数是主键。它可以是单个值；如果表有复合主键，则为元组::

    >>> db.table("compound_dogs").update((5, 3), {"name": "Updated"})

第二个参数是一个字典，包含需要更新的列及其新值。

使用 ``alter=True`` 可以自动添加缺失的列::

    >>> db.table("dogs").update(1, {"breed": "Mutt"}, alter=True)

.. _python_api_delete:

删除指定记录
============

可以使用 ``table.delete()`` 删除一条记录::

    >>> db = sqlite_utils.Database("dogs.db")
    >>> db.table("dogs").delete(1)

``delete()`` 方法接受记录的主键。如果该行有复合主键，可以是值的元组::

    >>> db.table("compound_dogs").delete((5, 3))

.. _python_api_delete_where:

删除多条记录
============

可以使用 ``table.delete_where()`` 删除表中所有匹配指定 WHERE 语句的记录::

    >>> db = sqlite_utils.Database("dogs.db")
    >>> # 删除所有年龄小于 3 的狗
    >>> db.table("dogs").delete_where("age < ?", [3])

不带其他参数调用 ``table.delete_where()`` 会删除表中的每一行。

传入 ``analyze=True`` 会在删除行之后对该表执行 ``ANALYZE``。

.. _python_api_upsert:

Upsert 数据
===========

Upsert 会根据主键匹配情况，在记录不存在时插入，在记录存在时更新。

例如，对于 dogs 数据库，可以像这样 upsert Cleo 的记录：

.. code-block:: python

    db.table("dogs").upsert({
        "id": 1,
        "name": "Cleo",
        "twitter": "cleopaws",
        "age": 4,
        "is_good_dog": True,
    }, pk="id", column_order=("id", "twitter", "name"))

如果存在 id=1 的记录，它会被更新为与这些字段一致；如果不存在，则会创建它。

传给 ``.upsert()`` 的字典中没有引用到的已有列会保持不变。如果想完全替换一条记录，请改用 ``.insert(doc, replace=True)``。

注意，如果你确定表已经创建好了，这里的 ``pk`` 和 ``column_order`` 参数都是可选的。如果执行第一次 upsert 时表可能还不存在，就应当传入它们。

还有一个 ``upsert_all()`` 方法，其行为与 ``insert_all()`` 类似，只是执行的是 upsert。

传给 ``upsert()`` 或 ``upsert_all()`` 的每条记录都必须包含每个主键列的值：缺少主键的记录永远无法匹配已有的行，因此会抛出 ``sqlite_utils.db.PrimaryKeyRequired`` 异常，而不是悄悄地插入一条新行。

.. note::
    sqlite-utils 1.x 中的 ``.upsert()`` 和 ``.upsert_all()`` 的行为，与 2.x 中的 ``.insert(..., replace=True)`` 和 ``.insert_all(..., replace=True)`` 相同。关于这一变更的细节请参阅 `issue #66 <https://github.com/simonw/sqlite-utils/issues/66>`__。

.. note::
    命令行中对应：:ref:`sqlite-utils upsert <cli_upsert>`

.. _python_api_old_upsert:

使用 INSERT OR IGNORE 的替代 upsert 实现
----------------------------------------

Upsert 使用 ``INSERT INTO ... ON CONFLICT SET``。在 ``sqlite-utils 4.0`` 之前，它们使用的是先 ``INSERT OR IGNORE`` 再 ``UPDATE`` 的一系列语句。对于 SQLite 3.23.1 及更早版本，仍然会使用这种旧方法。可以向 ``Database()`` 构造函数传入 ``use_old_upsert=True`` 强制使用旧实现。

.. _python_api_convert:

转换列中的数据
==============

``table.convert(...)`` 方法可以对某一列中的值应用转换函数，既可以更新该列，也可以填充新列。它是 :ref:`sqlite-utils convert <cli_convert>` 命令在 Python 库中的对应功能。

该功能的原理是注册一个应用 Python 转换的自定义 SQLite 函数，然后执行一条相当于 ``UPDATE table SET column = convert_value(column);`` 的 SQL 查询。

要把某一列转换为大写，可以这样：

.. code-block:: python

    db.table("dogs").convert("name", lambda value: value.upper())

可以传入列的列表，此时转换会应用到每一列上：

.. code-block:: python

    db.table("dogs").convert(["name", "twitter"], lambda value: value.upper())

要把转换的输出保存到另一列，请使用 ``output=`` 参数：

.. code-block:: python

    db.table("dogs").convert("name", lambda value: value.upper(), output="name_upper")

如果新列还不存在，会添加它。可以传入 ``output_type=int`` 或其他类型来控制新列的类型，否则默认为文本。

如果想在把结果保存到单独的输出列之后删除原始列，请传入 ``drop=True``。

传入 ``multi=True`` 以及一个返回 Python 字典的转换函数，可以从单个输入列创建多个新列。下面的例子从 ``title`` 这一列创建并填充新的 ``upper`` 和 ``lower`` 列：

.. code-block:: python

    table.convert(
        "title", lambda v: {"upper": v.upper(), "lower": v.lower()}, multi=True
    )

``.convert()`` 方法接受可选的 ``where=`` 和 ``where_args=`` 参数，可以把转换只应用到 where 子句指定的部分行上。下面演示如何只对 ``id`` 大于 20 的行应用转换：

.. code-block:: python

    table.convert("title", lambda v: v.upper(), where="id > :id", where_args={"id": 20})

这些参数的行为与 :ref:`.rows_where() <python_api_rows>` 方法中对应的参数相同，因此也可以使用 ``?`` 占位符加值列表，代替 ``:named`` 占位符加字典。

.. _python_api_lookup_tables:

使用查找表
==========

填充大表时，一个有用的模式是把常见的值拆分到查找表中。以一张 ``Trees`` 表为例，每棵树都有一个物种。理想情况下，这些物种应当被拆分到一张单独的 ``Species`` 表中，每个物种分配一个整数主键，供 ``Trees`` 表的 ``species_id`` 列引用。

.. _python_api_explicit_lookup_tables:

显式创建查找表
--------------

调用 ``db.table("Species").lookup({"name": "Palm"})`` 会创建一张名为 ``Species`` 的表（如果不存在），包含 ``id`` 和 ``name`` 两列。它会在 ``name`` 列上设置唯一约束，以保证不会出现重复的行。然后它插入一条 ``name`` 为 ``Palm`` 的新行，并返回新的整数主键值。

如果 ``Species`` 表已经存在，它会插入新行并返回主键。如果已经存在该 ``name`` 的行，它会直接返回对应的主键值。

如果对一张没有唯一约束的已有表调用 ``.lookup()``，它会尝试添加该约束；如果无法创建约束，会抛出 ``IntegrityError``。

如果传入包含多个值的字典，这些值都会被用来插入或检索对应的 ID，创建的唯一约束也会覆盖所有这些列，例如：

.. code-block:: python

    db.table("Trees").insert({
        "latitude": 49.1265976,
        "longitude": 2.5496218,
        "species": db.table("Species").lookup({
            "common_name": "Common Juniper",
            "latin_name": "Juniperus communis"
        })
    })

``.lookup()`` 方法有一个可选的第二个参数，用于在行尚不存在时填充表中的其他列。这些列不会被包含在唯一索引中。

要创建一条带有首次发现时间备注的物种记录，可以这样：

.. code-block:: python

    db.table("Species").lookup({"name": "Palm"}, {"first_seen": "2021-03-04"})

第一次调用时会为 ``name="Palm"`` 创建记录。之后使用该名称的调用都会忽略第二个参数，即使其中包含不同的值。

``None`` 值也能被正确匹配：即使其中一些值为 ``None``，用相同的值第二次调用 ``.lookup()`` 也会返回已有行的主键。

``.lookup()`` 还接受关键字参数，这些参数会被传给 :ref:`insert() 方法 <python_api_creating_tables>`，可以用来影响所创建表的结构。支持的参数有：

- ``pk``：默认为 ``id``
- ``foreign_keys``
- ``column_order``
- ``not_null``
- ``defaults``
- ``extracts``
- ``conversions``
- ``columns``
- ``strict``

.. _python_api_extracts:

在 insert/upsert 时自动填充查找表
---------------------------------

使用查找表的一种更高效的方式是通过 ``extracts=`` 参数定义它们，``.insert()``、``.upsert()``、``.insert_all()``、``.upsert_all()`` 以及 ``.table(...)`` 工厂函数都接受该参数。

``extracts=`` 指定在插入数据时应当被 "提取" 到单独查找表中的列。

它可以是列名列表，此时提取出的表名与列名完全相同；也可以是一个字典，把列名映射到期望的提取表名称。

要把 ``species`` 列提取到单独的 ``Species`` 表中，可以这样：

.. code-block:: python

    # 使用表工厂函数
    trees = db.table("Trees", extracts={"species": "Species"})
    trees.insert({
        "latitude": 49.1265976,
        "longitude": 2.5496218,
        "species": "Common Juniper"
    })

    # 如果希望表名为 'species'，可以这样：
    trees = db.table("Trees", extracts=["species"])

    # 直接使用 .insert()
    db.table("Trees").insert({
        "latitude": 49.1265976,
        "longitude": 2.5496218,
        "species": "Common Juniper"
    }, extracts={"species": "Species"})

``None`` 值不会被提取：不会在查找表中为它们创建记录，列值保持为 ``null``。

.. _python_api_m2m:

使用多对多关系
==============

``sqlite-utils`` 提供了一个使用多对多关系创建记录的快捷方式：``table.m2m(...)`` 方法。

下面演示如何用一行代码创建两条新记录，并通过一张多对多表把它们关联起来：

.. code-block:: python

    db.table("dogs").insert({"id": 1, "name": "Cleo"}, pk="id").m2m(
        "humans", {"id": 1, "name": "Natalie"}, pk="id"
    )

运行这个例子实际上会创建三张表：``dogs``、``humans`` 以及多对多表 ``dogs_humans``，并向每张表中插入一条记录。

``.m2m()`` 方法作用于最后一条被 ``.insert()`` 或 ``.update()`` 影响的记录，即由 ``table.last_pk`` 属性标识的记录。要对某条特定记录执行 ``.m2m()``，可以先把它的主键传给 ``.update()`` 来选中它：

.. code-block:: python

    db.table("dogs").update(1).m2m(
        "humans", {"id": 2, "name": "Simon"}, pk="id"
    )

``.m2m()`` 的第一个参数可以是字符串形式的表名，也可以是表对象本身。

第二个参数可以是单个字典记录，也可以是字典列表。这些字典会被传给指定表的 ``.upsert()``。

下面是另一种写法，创建狗的记录并为它关联两个人：

.. code-block:: python

    db = Database(memory=True)
    dogs = db.table("dogs", pk="id")
    humans = db.table("humans", pk="id")
    dogs.insert({"id": 1, "name": "Cleo"}).m2m(
        humans, [
            {"id": 1, "name": "Natalie"},
            {"id": 2, "name": "Simon"}
        ]
    )

该方法会尝试查找一张同时与关系中两张表都有外键关系的表，作为已有的多对多表。

如果找不到这样的表，它会使用两张表的名称创建一张新表，本例中为 ``dogs_humans``。可以使用 ``.m2m()`` 的 ``m2m_table=`` 参数自定义该表的名称。

如果找到了多张同时指向两张指定表的候选表，它会抛出 ``sqlite_utils.db.NoObviousTable`` 异常。可以通过 ``m2m_table=`` 指定正确的表来避免这个错误。

``.m2m()`` 方法还接受可选的 ``pk=`` 参数，用于指定创建表时应使用的主键；以及可选的 ``alter=True`` 参数，表示在需要时为已有的表添加缺失的列。

.. _python_api_m2m_lookup:

同时使用 m2m 和查找表
---------------------

可以在调用 ``.m2m()`` 时使用 ``lookup=`` 参数操作（或创建）查找表。它接受与 ``table.lookup()`` 相同的参数：一个用于在查找表中查找或创建行的值字典。

下面的例子创建并填充一张 dogs 表，创建并填充一张 characteristics 表，并在两者之间建立多对多关系。它两次链式调用 ``.m2m()``，创建了两个关联的特征：

.. code-block:: python

    db = Database(memory=True)
    dogs = db.table("dogs", pk="id")
    dogs.insert({"id": 1, "name": "Cleo"}).m2m(
        "characteristics", lookup={
            "name": "Playful"
        }
    ).m2m(
        "characteristics", lookup={
            "name": "Opinionated"
        }
    )

可以像这样检查数据库查看结果::

    >>> db.table_names()
    ['dogs', 'characteristics', 'characteristics_dogs']
    >>> list(db.table("dogs").rows)
    [{'id': 1, 'name': 'Cleo'}]
    >>> list(db.table("characteristics").rows)
    [{'id': 1, 'name': 'Playful'}, {'id': 2, 'name': 'Opinionated'}]
    >>> list(db.table("characteristics_dogs").rows)
    [{'characteristics_id': 1, 'dogs_id': 1}, {'characteristics_id': 2, 'dogs_id': 1}]
    >>> print(db.table("characteristics_dogs").schema)
    CREATE TABLE "characteristics_dogs" (
        "characteristics_id" INTEGER REFERENCES "characteristics"("id"),
        "dogs_id" INTEGER REFERENCES "dogs"("id"),
        PRIMARY KEY ("characteristics_id", "dogs_id")
    )

.. _python_api_analyze_column:

分析列
======

:ref:`analyze-tables <cli_analyze_tables>` 命令行命令使用的就是 ``table.analyze_column(column)`` 方法。

它接受以下参数和选项：

``column``：必填
    要分析的列名

``common_limit``
    返回的最常见值的数量。默认为 10。

``value_truncate``
    如果设为整数，长于该长度的值会被截断为该长度。默认为 None。

``most_common``
    如果设为 False，返回的 ``ColumnDetails`` 中 ``most_common`` 字段会被设为 None。默认为 True。

``least_common``
    如果设为 False，返回的 ``ColumnDetails`` 中 ``least_common`` 字段会被设为 None。默认为 True。

它返回一个 ``ColumnDetails`` 命名元组，包含以下字段：

``table``
    表名

``column``
    列名

``total_rows``
    表中的总行数

``num_null``
    该列为 null 的行数

``num_blank``
    该列为空白（空字符串）的行数

``num_distinct``
    该列中不同值的数量

``most_common``
    ``N`` 个最常见的值，为 ``(value, count)`` 元组的列表；如果表中的值全都各不相同，则为 ``None``

``least_common``
    ``N`` 个最不常见的值，为 ``(value, count)`` 元组的列表；如果表中的值全都各不相同，或不同值的数量少于 N（因为它们已经在 ``most_common`` 中返回了），则为 ``None``

.. _python_api_add_column:

添加列
======

可以使用 ``.add_column(col_name, col_type)`` 方法向表中添加新列：

.. code-block:: python

    db.table("dogs").add_column("instagram", str)
    db.table("dogs").add_column("weight", float)
    db.table("dogs").add_column("dob", datetime.date)
    db.table("dogs").add_column("image", "BLOB")
    db.table("dogs").add_column("website") # 默认为 str

``col_type`` 参数既可以用字符串形式的 SQLite 类型指定，也可以直接传入 Python 类型，例如 ``str`` 或 ``float``。

``col_type`` 是可选的，省略时使用 ``TEXT`` 类型。

可以指定的 SQLite 类型有 ``"TEXT"``、``"INTEGER"``、``"FLOAT"``、``"REAL"``、``"BLOB"`` 或 ``"ANY"``。可以用 ``sqlite_utils.ANY`` 标记代替 ``"ANY"`` 字符串。

如果传入 Python 类型，它会按如下方式映射为 SQLite 类型::

    float: "REAL"
    int: "INTEGER"
    bool: "INTEGER"
    str: "TEXT"
    bytes: "BLOB"
    datetime.datetime: "TEXT"
    datetime.date: "TEXT"
    datetime.time: "TEXT"
    datetime.timedelta: "TEXT"
    sqlite_utils.ANY: "ANY"

    # 如果安装了 numpy
    np.int8: "INTEGER"
    np.int16: "INTEGER"
    np.int32: "INTEGER"
    np.int64: "INTEGER"
    np.uint8: "INTEGER"
    np.uint16: "INTEGER"
    np.uint32: "INTEGER"
    np.uint64: "INTEGER"
    np.float16: "REAL"
    np.float32: "REAL"
    np.float64: "REAL"

也可以使用 ``fk`` 参数添加一个引用其他表的外键列：

.. code-block:: python

    db.table("dogs").add_column("species_id", fk="species")

这会自动检测 species 表的主键名称，并把它（及其类型）用于新列。

可以使用 ``fk_col`` 显式指定要引用的列：

.. code-block:: python

    db.table("dogs").add_column("species_id", fk="species", fk_col="ref")

可以使用 ``not_null_default`` 为新列设置 ``NOT NULL DEFAULT 'x'`` 约束：

.. code-block:: python

    db.table("dogs").add_column("friends_count", int, not_null_default=0)

.. note::
    命令行中对应：:ref:`sqlite-utils add-column <cli_add_column>`

.. _python_api_add_column_alter:

插入/更新时自动添加列
=====================

使用 ``alter=True`` 参数，可以插入或更新包含新列的数据，并让表自动修改以适应新结构。``.insert()``、``.upsert()``、``.insert_all()`` 和 ``.upsert_all()`` 这四个方法都可以传入该参数；也可以传给 ``db.table(table_name, alter=True)``，为针对该表实例的所有方法调用默认启用它。

.. code-block:: python

    db.table("new_table").insert({"name": "Gareth"})
    # 这会抛出异常：
    db.table("new_table").insert({"name": "Gareth", "age": 32})
    # 这会成功，并添加一个新的 "age" 整数列：
    db.table("new_table").insert({"name": "Gareth", "age": 32}, alter=True)
    # 可以像这样确认新列：
    print(db.table("new_table").columns_dict)
    # 输出：
    # {'name': <class 'str'>, 'age': <class 'int'>}

    # 这样也可以：
    new_table = db.table("new_table", alter=True)
    new_table.insert({"name": "Gareth", "age": 32, "shoe_size": 11})

.. note::
    命令行中对应：:ref:`sqlite-utils insert --alter <cli_add_column_alter>`

.. _python_api_add_foreign_key:

添加外键约束
============

SQLite 的 ``ALTER TABLE`` 语句不能为已有的列添加外键引用。

这里的 ``add_foreign_key()`` 方法是对 :ref:`table.transform() <python_api_transform>` 的便捷封装。

也可以通过直接更新 `sqlite_master` 表来添加外键。`sqlite-utils-fast-fks <https://github.com/simonw/sqlite-utils-fast-fks>`__ 插件实现了这种做法，使用的是 3.35 版本之前 ``sqlite-utils`` 中包含的代码。

下面是该机制的实际示例：

.. code-block:: python

    db.table("authors").insert_all([
        {"id": 1, "name": "Sally"},
        {"id": 2, "name": "Asheesh"}
    ], pk="id")
    db.table("books").insert_all([
        {"title": "Hedgehogs of the world", "author_id": 1},
        {"title": "How to train your wolf", "author_id": 2},
    ])
    db.table("books").add_foreign_key("author_id", "authors", "id")

``table.add_foreign_key(column, other_table, other_column)`` 方法接受列名、被引用的表以及该表中的键列。如果省略 ``other_column`` 参数，会自动使用该表的主键。如果省略 ``other_table`` 参数，会按照一些简单的规则猜测表：

- 如果列名形如 ``author_id``，查找名为 ``author`` 或 ``authors`` 的表
- 如果列名不以 ``_id`` 结尾，尝试查找与列名完全相同、或在列名后加 ``s`` 的表

该方法会先检查指定的外键所引用的表和列是否存在，以及是否与已有的外键冲突。如果这些检查失败，会抛出 ``sqlite_utils.db.AlterError`` 异常。

要忽略外键已存在的情况，请使用 ``ignore=True``：

.. code-block:: python

    db.table("books").add_foreign_key("author_id", "authors", "id", ignore=True)

要添加复合外键，请传入列的元组：

.. code-block:: python

    db.table("courses").add_foreign_key(
        ("campus_name", "dept_code"), "departments", ("campus_name", "dept_code")
    )

与单列一样，省略另一张表的列会使用另一张表的复合主键。对于复合外键，必须始终指定 ``other_table``。

使用 ``on_delete=`` 和 ``on_update=`` 为外键指定 ``ON DELETE`` 和 ``ON UPDATE`` 动作：

.. code-block:: python

    db.table("books").add_foreign_key(
        "author_id", "authors", "id", on_delete="CASCADE"
    )

这会创建一个带有 ``ON DELETE CASCADE`` 子句的外键，因此删除一位作者也会删除其书籍（前提是通过 ``PRAGMA foreign_keys = ON`` 启用了外键约束检查）。有效的动作有 ``"SET NULL"``、``"SET DEFAULT"``、``"CASCADE"``、``"RESTRICT"`` 以及默认的 ``"NO ACTION"``。

.. note::
    命令行中对应：:ref:`sqlite-utils add-foreign-key <cli_add_foreign_key>`

.. _python_api_add_foreign_keys:

一次添加多个外键约束
--------------------

可以使用 ``db.add_foreign_keys(...)`` 一次性添加多个外键。该方法接受一个四元组列表，每个四元组指定 ``table``、``column``、``other_table`` 和 ``other_column``。

下面是一次添加两个外键的例子：

.. code-block:: python

    db.add_foreign_keys([
        ("dogs", "breed_id", "breeds", "id"),
        ("dogs", "home_town_id", "towns", "id")
    ])

该方法执行与 ``.add_foreign_keys()`` 相同的检查，检查失败时会抛出 ``sqlite_utils.db.AlterError``。

已存在的外键会被静默跳过，因此重复调用是幂等的，但前提是它们完全一致。如果请求的外键已存在但 ``ON DELETE``/``ON UPDATE`` 动作不同，会抛出 ``AlterError``：请使用 ``table.transform()`` 修改已有外键的动作。

.. note::
    命令行中对应：:ref:`sqlite-utils add-foreign-keys <cli_add_foreign_keys>`

.. _python_api_index_foreign_keys:

为所有外键添加索引
------------------

如果想确保数据库中每个外键列都有对应的索引，可以这样：

.. code-block:: python

    db.index_foreign_keys()

复合外键会得到一个覆盖其所有列的组合索引。

.. note::
    命令行中对应：:ref:`sqlite-utils index-foreign-keys <cli_index_foreign_keys>`

.. _python_api_drop:

删除表或视图
============

可以使用 ``.drop()`` 方法删除表或视图：

.. code-block:: python

    db.table("my_table").drop()
    # 视图：
    db.view("my_view").drop()
    # 表或视图均可：
    db["table_or_view_name"].drop()

如果想忽略因表或视图不存在而导致的错误，请传入 ``ignore=True``。

.. code-block:: python

    db.table("my_table").drop(ignore=True)

.. note::
    命令行中对应：:ref:`sqlite-utils drop-table <cli_drop_table>` 和 :ref:`sqlite-utils drop-view <cli_drop_view>`

.. _python_api_transform:

转换表
======

SQLite 的 ``ALTER TABLE`` 语句功能有限。它可以添加和删除列、重命名表，但不能修改列类型、修改 ``NOT NULL`` 状态，也不能修改表的主键。

``table.transform()`` 方法可以完成所有这些事情，它实现了 `SQLite 文档中描述的 <https://www.sqlite.org/lang_altertable.html#otheralter>`__ 多步骤模式：

1. 开启一个事务
2. 按所需的修改执行 ``CREATE TABLE tablename_new_x123``
3. 使用 ``INSERT INTO tablename_new_x123 SELECT * FROM tablename;`` 把旧数据复制到新表中
4. ``DROP TABLE tablename;``
5. ``ALTER TABLE tablename_new_x123 RENAME TO tablename;``
6. 提交事务

``.transform()`` 方法接受许多参数，全部都是可选的。

额外的好处是：调用 ``.transform()`` 会重新格式化存储在 SQLite 中的表结构，使其更易读。即使不带任何参数调用也是如此。

如果想保留原表而不是删除它，请传入 ``keep_table=`` 选项，并指定原表要被重命名为的名称：

.. code-block:: python

    table.transform(types={"age": int}, keep_table="original_table")

如果表无法被转换，该方法会抛出 ``sqlite_utils.db.TransformError`` 异常，这通常是因为已有的约束或索引与对列的修改不兼容。

.. note::
    命令行中对应：:ref:`sqlite-utils transform <cli_transform_table>`

.. _python_api_transform_alter_column_types:

修改列类型
----------

要修改某一列的类型，请使用 ``types=`` 参数：

.. code-block:: python

    # 把 'age' 列转换为整数，'weight' 转换为浮点数
    table.transform(types={"age": int, "weight": float})

当 ``TEXT`` 列被修改为 ``INTEGER``、``FLOAT`` 或 ``REAL`` 时，恰好为空字符串的值会被存储为 ``NULL``。其他值（包括只含空白字符的字符串）会被正常复制。

可用类型的列表请参阅 :ref:`python_api_add_column`。

.. _python_api_transform_strict:

修改严格模式
------------

可选的 ``strict=`` 参数可以修改表是否使用 `SQLite STRICT 模式 <https://www.sqlite.org/stricttables.html>`__。传入 ``strict=True`` 把普通表转换为严格表：

.. code-block:: python

    table.transform(strict=True)

传入 ``strict=False`` 把严格表转换回普通的非严格表：

.. code-block:: python

    table.transform(strict=False)

如果表中有 ``ANY`` 列，把它转换为非严格模式可能会对看起来像数字的文本值进行强制转换。例如，把 ``"000123"`` 复制到普通的 ``ANY`` 列中时，SQLite 会把它转换为整数 ``123``。这是 SQLite 文档中描述的 `STRICT 与普通 ANY 列 <https://www.sqlite.org/stricttables.html#the_any_datatype>`__ 之间的区别。

默认值为 ``strict=None``，会保留表现有的严格模式。

如果当前 SQLite 版本不支持严格表，传入 ``strict=True`` 会抛出 ``sqlite_utils.db.TransformError``。

转换为严格表时，所有已有的行在被复制到替换表时都会经过校验。如果某个值与其声明的列类型不兼容，SQLite 会抛出 ``sqlite3.IntegrityError``，转换会被回滚，原表及其数据保持不变。

.. _python_api_transform_rename_columns:

重命名列
--------

``rename=`` 参数可以重命名列：

.. code-block:: python

    # 把 'age' 重命名为 'initial_age'：
    table.transform(rename={"age": "initial_age"})

.. _python_api_transform_drop_columns:

删除列
------

要删除列，请把它们放入 ``drop=`` 集合中传入：

.. code-block:: python

    # 删除 'age' 列：
    table.transform(drop={"age"})

.. _python_api_transform_change_primary_keys:

修改主键
--------

要修改表的主键，请使用 ``pk=``。对于普通主键可以传入单个列，对于复合主键可以传入列的元组。传入 ``pk=None`` 会移除主键，把表转换为 ``rowid`` 表。

.. code-block:: python

    # 把 `user_id` 设为新的主键
    table.transform(pk="user_id")

.. _python_api_transform_change_not_null:

修改非空状态
------------

可以使用 ``not_null=`` 修改列的 ``NOT NULL`` 状态。可以传入一个列集合，使这些列变为 ``NOT NULL``：

.. code-block:: python

    # 把 'age' 和 'weight' 列设为 NOT NULL
    table.transform(not_null={"age", "weight"})

如果想把已有的 ``NOT NULL`` 列改为允许 null 值，可以改为传入一个 true/false 值的字典：

.. code-block:: python

    # 'age' 是 NOT NULL，但我们想允许 NULL：
    table.transform(not_null={"age": False})

    # 让 age 允许 NULL，同时把 weight 改为 NOT NULL：
    table.transform(not_null={"age": False, "weight": True})

.. _python_api_transform_alter_column_defaults:

修改列默认值
------------

``defaults=`` 参数可以设置或修改各列的默认值：

.. code-block:: python

    # 把 age 的默认值设为 1：
    table.transform(defaults={"age": 1})

    # 再移除该列的默认值：
    table.transform(defaults={"age": None})

.. _python_api_transform_change_column_order:

修改列顺序
----------

``column_order=`` 参数可以修改列的顺序。如果只传入部分列的名称，这些列会排在最前面，省略的列会按原有顺序排在它们之后。

.. code-block:: python

    # 修改列顺序
    table.transform(column_order=("name", "age", "id")

.. _python_api_transform_add_foreign_key_constraints:

添加外键约束
------------

可以使用 ``add_foreign_keys=`` 参数为表添加一个或多个外键约束：

.. code-block:: python

    db.table("places").transform(
        add_foreign_keys=(
            ("country", "country", "id"),
            ("continent", "continent", "id")
        )
    )

它接受与 :ref:`指定外键 <python_api_foreign_keys>` 中描述的相同参数：可以指定为完整的 ``(column, other_table, other_column)`` 元组；如果表名可以从列名自动推导出来，也可以走捷径只传入列名：

.. code-block:: python

    db.table("places").transform(
        add_foreign_keys=(("country", "continent"))
    )

.. _python_api_transform_replace_foreign_key_constraints:

替换外键约束
------------

``foreign_keys=`` 参数与 ``add_foreign_keys=`` 类似，但它用于替换表上的所有外键约束，没有被明确提及的外键都会被删除：

.. code-block:: python

    db.table("places").transform(
        foreign_keys=(
            ("continent", "continent", "id"),
        )
    )

.. _python_api_transform_drop_foreign_key_constraints:

删除外键约束
------------

可以使用 ``.transform()`` 删除表上的外键约束。

下面的例子删除两个外键：从 ``places.country`` 到 ``country.id`` 的外键，以及从 ``places.continent`` 到 ``continent.id`` 的外键：

.. code-block:: python

    db.table("places").transform(
        drop_foreign_keys=("country", "continent")
    )

只写列名会删除该列参与的所有外键，包括复合外键。要精确指定某个复合外键，请传入其列的元组：

.. code-block:: python

    db.table("courses").transform(
        drop_foreign_keys=[("campus_name", "dept_code")]
    )

使用 ``rename=`` 重命名列会更新使用该列的外键；使用 ``drop=`` 删除列也会删除该列参与的外键，对于复合外键会删除整个约束。

.. _python_api_transform_check_constraints:

CHECK 约束
----------

``.transform()`` 会保留列级和表级的 ``CHECK`` 约束。如果某列被重命名，检查表达式中对该列的引用也会被一并重命名。

如果列级检查所属的列被删除，该检查也会被移除。删除一个仍被其他检查引用的列会抛出 ``TransformError``，而不会生成一个无效的或被意外削弱的表结构。

紧挨在列定义之前或之后的注释也会被保留。如果该列被重命名或重新排序，注释会跟着移动；如果该列被删除，注释也会被移除。位于两个列定义之间的注释被视为属于后一列。

``name TEXT COLLATE NOCASE`` 这样的列排序规则同样会被保留。如果该列被重命名，排序规则会跟着移动；如果该列被删除，排序规则也会被移除。

.. _python_api_transform_views:

被视图引用的表
--------------

被视图引用的表可以被安全地转换：视图定义会逐字节保持不变；即使使用 ``keep_table=`` 保留了原表的副本，视图仍然会从当前的表中读取数据。

如果视图引用的列被 transform 重命名或删除，该视图仍然保留定义，但下次查询时会抛出 ``no such column`` 错误。这是 SQLite 视图的固有特性，因为视图的 SQL 是以文本形式存储的：如果你重命名或删除了视图所依赖的列，应当自行更新该视图的定义。

为了做到这一点，``transform_sql()`` 生成的 SQL 会为其 ``ALTER TABLE ... RENAME TO`` 语句开启 ``PRAGMA legacy_alter_table``，然后把该 pragma 恢复为生成 SQL 时的值。否则 SQLite 会尝试重写每个视图定义中对被重命名表的引用，而当某个视图引用了刚刚被删除的表时，这一操作会失败。

.. _python_api_transform_sql:

使用 .transform_sql() 自定义转换
--------------------------------

``.transform()`` 方法可以处理大多数情况，但它不会自动升级与被转换表相关联的索引、视图或触发器。

如果想做更高级的处理，可以使用与 ``table.transform(...)`` 相同的参数调用 ``table.transform_sql(...)`` 方法。

该方法会返回实现该变更需要执行的 SQL 语句列表。你可以在自行执行之前修改这些 SQL，或者添加额外的 SQL 语句。

.. _python_api_transform_foreign_keys_transactions:

外键与事务
----------

由于 ``.transform()`` 会删除旧表，在启用了 ``PRAGMA foreign_keys`` 的情况下运行它，可能会在任何引用它的表上触发 ``ON DELETE`` 动作：一个指向该表的 ``ON DELETE CASCADE`` 外键会悄悄地删除那些引用行。为了防止这种情况，``.transform()`` 会在操作期间关闭 ``PRAGMA foreign_keys``，之后再恢复，并在提交前运行 ``PRAGMA foreign_key_check``。

``PRAGMA foreign_keys`` 不能在事务中修改，因此如果在已有事务打开时调用 ``.transform()`` （例如在 ``with db.atomic():`` 代码块中，或在 ``db.begin()`` 之后），就无法提供这种保护。如果 ``PRAGMA foreign_keys`` 处于开启状态，并且有另一张表以破坏性的 ``ON DELETE`` 动作（``CASCADE``、``SET NULL`` 或 ``SET DEFAULT``）引用被转换的表，该方法会拒绝运行并抛出 ``sqlite_utils.db.TransactionError``：

.. code-block:: python

    from sqlite_utils.db import TransactionError

    try:
        with db.atomic():
            db["authors"].transform(types={"id": str})
    except TransactionError as ex:
        print("Could not transform in transaction:", ex)

要转换这样的表，要么在事务之外调用 ``.transform()``，要么在开启事务之前执行 ``PRAGMA foreign_keys = off``：

.. code-block:: python

    db.execute("PRAGMA foreign_keys = off")
    with db.atomic():
        db["authors"].transform(types={"id": str})
    db.execute("PRAGMA foreign_keys = on")

被不带破坏性动作的外键（默认的 ``NO ACTION`` 或 ``RESTRICT``）引用的表仍然可以在事务中转换：sqlite-utils 会使用 ``PRAGMA defer_foreign_keys`` 把外键检查推迟到事务提交时。

.. _python_api_extract:

把列提取到单独的表中
====================

``table.extract()`` 方法可以把指定的列提取到一张单独的表中。

假设有一张这样的 ``Trees`` 表：

===  ============  =======
 id  TreeAddress   Species
===  ============  =======
  1  52 Vine St    Palm
  2  12 Draft St   Oak
  3  51 Dark Ave   Palm
  4  1252 Left St  Palm
===  ============  =======

``Species`` 列中包含重复的值。可以把这一列提取到一张单独的 ``Species`` 表中，并用外键列指向它，从而改进这个数据库。

上表的结构为：

.. code-block:: sql

    CREATE TABLE "Trees" (
        "id" INTEGER PRIMARY KEY,
        "TreeAddress" TEXT,
        "Species" TEXT
    )

下面演示如何使用 ``.extract()`` 提取 ``Species`` 列：

.. code-block:: python

    db.table("Trees").extract("Species")

运行这段代码后，表结构变为：

.. code-block:: sql

    CREATE TABLE "Trees" (
        "id" INTEGER PRIMARY KEY,
        "TreeAddress" TEXT,
        "Species_id" INTEGER,
        FOREIGN KEY(Species_id) REFERENCES Species(id)
    )

同时会创建一张新的 ``Species`` 表，结构如下：

.. code-block:: sql

    CREATE TABLE "Species" (
        "id" INTEGER PRIMARY KEY,
        "Species" TEXT
    )

``.extract()`` 方法默认创建一张与被提取列同名的表，并添加一个名为 ``tablename_id`` 的外键列。

可以使用 ``table=`` 指定自定义表名，使用 ``fk_column=`` 指定自定义外键名。下面的例子创建一张名为 ``tree_species`` 的表和一个名为 ``tree_species_id`` 的外键列：

.. code-block:: python

    db.table("Trees").extract("Species", table="tree_species", fk_column="tree_species_id")

得到的表结构如下：

.. code-block:: sql

    CREATE TABLE "Trees" (
        "id" INTEGER PRIMARY KEY,
        "TreeAddress" TEXT,
        "tree_species_id" INTEGER,
        FOREIGN KEY(tree_species_id) REFERENCES tree_species(id)
    )

    CREATE TABLE "tree_species" (
        "id" INTEGER PRIMARY KEY,
        "Species" TEXT
    )

也可以把多列提取到同一张外部表中。例如有这样一张表：

===  ============  ==========  =========
 id  TreeAddress   CommonName  LatinName
===  ============  ==========  =========
  1  52 Vine St    Palm        Arecaceae
  2  12 Draft St   Oak         Quercus
  3  51 Dark Ave   Palm        Arecaceae
  4  1252 Left St  Palm        Arecaceae
===  ============  ==========  =========

可以向 ``.extract()`` 传入 ``["CommonName", "LatinName"]`` 来同时提取这两列：

.. code-block:: python

    db.table("Trees").extract(["CommonName", "LatinName"])

这会生成如下表结构：

.. code-block:: sql

    CREATE TABLE "Trees" (
        "id" INTEGER PRIMARY KEY,
        "TreeAddress" TEXT,
        "CommonName_LatinName_id" INTEGER,
        FOREIGN KEY(CommonName_LatinName_id) REFERENCES CommonName_LatinName(id)
    )
    CREATE TABLE "CommonName_LatinName" (
        "id" INTEGER PRIMARY KEY,
        "CommonName" TEXT,
        "LatinName" TEXT
    )

表名 ``CommonName_LatinName`` 是根据被提取的列推导出来的。可以像这样使用 ``table=`` 和 ``fk_column=`` 指定自定义名称：

.. code-block:: python

    db.table("Trees").extract(["CommonName", "LatinName"], table="Species", fk_column="species_id")

这会生成如下表结构：

.. code-block:: sql

    CREATE TABLE "Trees" (
        "id" INTEGER PRIMARY KEY,
        "TreeAddress" TEXT,
        "species_id" INTEGER,
        FOREIGN KEY(species_id) REFERENCES Species(id)
    )
    CREATE TABLE "Species" (
        "id" INTEGER PRIMARY KEY,
        "CommonName" TEXT,
        "LatinName" TEXT
    )

可以使用 ``rename=`` 参数重命名查找表中的列。要创建一张列名为 ``name`` 和 ``latin`` 的 ``Species`` 表，可以这样：

.. code-block:: python

    db.table("Trees").extract(
        ["CommonName", "LatinName"],
        table="Species",
        fk_column="species_id",
        rename={"CommonName": "name", "LatinName": "latin"}
    )

这会生成如下查找表：

.. code-block:: sql

    CREATE TABLE "Species" (
        "id" INTEGER PRIMARY KEY,
        "name" TEXT,
        "latin" TEXT
    )

所有被提取的列都为 ``null`` 的行不会被提取：不会在查找表中为它们创建记录，它们的外键列保留为 ``null``。提取多列时，只要至少有一个被提取的列有值，该行就会照常被提取。

.. note::
    命令行中对应：:ref:`sqlite-utils extract <cli_extract>`

.. _python_api_hash:

基于行内容的哈希设置 ID
=======================

有时你处理的数据集中，行没有现成的明显 ID，但你希望为其分配一个 ID，以便之后 upsert 到该表时不会产生重复记录。

在这种情况下，一个有用的技巧是根据行内容的 sha1 哈希生成 ID。

``sqlite-utils`` 可以通过 ``hash_id=`` 选项帮你做到这一点。例如::

    db = sqlite_utils.Database("dogs.db")
    db.table("dogs").upsert({"name": "Cleo", "twitter": "cleopaws"}, hash_id="id")
    print(list(db["dogs]))

输出::

    [{'id': 'f501265970505d9825d8d9f590bfab3519fb20b1', 'name': 'Cleo', 'twitter': 'cleopaws'}]

如果要立即使用该 ID，可以通过 ``last_pk`` 获取::

    dog_id = db.table("dogs").upsert({
        "name": "Cleo",
        "twitter": "cleopaws"
    }, hash_id="id").last_pk
    # dog_id 现在是 "f501265970505d9825d8d9f590bfab3519fb20b1"

哈希会使用所有列的值生成。要只用部分列生成哈希，请传入 ``hash_id_columns=`` 参数::

    db.table("dogs").upsert(
        {"name": "Cleo", "twitter": "cleopaws", "age": 7},
        hash_id_columns=("name", "twitter")
    )

如果指定了 ``hash_id_columns=``，``hash_id=`` 参数就是可选的：默认会把哈希放在名为 ``id`` 的列中。

可以使用 :ref:`hash_record(record, keys=...) <reference_utils_hash_record>` 工具函数手动计算这些哈希。

.. _python_api_create_view:

创建视图
========

数据库类的 ``.create_view()`` 方法可以创建视图：

.. code-block:: python

    db.create_view("good_dogs", """
        select * from dogs where is_good_dog = 1
    """)

如果同名视图已经存在，会抛出 ``sqlite_utils.utils.OperationalError``。

可以传入 ``ignore=True`` 静默忽略已存在的视图、什么也不做；或者传入 ``replace=True``，在你的 select 语句与当前视图不同时，用新定义替换已有的视图：

.. code-block:: python

    db.create_view("good_dogs", """
        select * from dogs where is_good_dog = 1
    """, replace=True)

.. note::
    命令行中对应：:ref:`sqlite-utils create-view <cli_create_view>`

存储 JSON
=========

SQLite 有 `出色的 JSON 支持 <https://www.sqlite.org/json1.html>`_，``sqlite-utils`` 可以帮你充分利用这一点：如果你尝试插入一个可以表示为 JSON 列表或字典的值，``sqlite-utils`` 会创建 TEXT 列，并把数据以序列化的 JSON 存储。这意味着你可以快速地把即使很复杂的数据结构存入 SQLite，并使用 JSON 功能对其进行查询。

例如：

.. code-block:: python

    db.table("niche_museums").insert({
        "name": "The Bigfoot Discovery Museum",
        "url": "http://bigfootdiscoveryproject.com/",
        "hours": {
            "Monday": [11, 18],
            "Wednesday": [11, 18],
            "Thursday": [11, 18],
            "Friday": [11, 18],
            "Saturday": [11, 18],
            "Sunday": [11, 18]
        },
        "address": {
            "streetAddress": "5497 Highway 9",
            "addressLocality": "Felton, CA",
            "postalCode": "95018"
        }
    })
    db.execute("""
        select json_extract(address, '$.addressLocality')
        from niche_museums
    """).fetchall()
    # 返回 [('Felton, CA',)]

.. _python_api_conversions:

使用 SQL 函数转换列值
=====================

有时在插入值之前先让它经过一个 SQL 函数处理会很有用。一个简单的例子是在插入时把值转换为大写。

``conversions={...}`` 参数可以指定作为 ``INSERT`` 或 ``UPDATE`` SQL 语句一部分使用的自定义 SQL。

可以像这样为某一列指定大写转换：

.. code-block:: python

    db.table("example").insert({
        "name": "The Bigfoot Discovery Museum"
    }, conversions={"name": "upper(?)"})

    # list(db.table("example").rows) 现在返回：
    # [{'name': 'THE BIGFOOT DISCOVERY MUSEUM'}]

字典的键是要转换的列名。值是要使用的 SQL 片段，其中用 ``?`` 占位符表示原始值。

对于 ``upsert()`` 和 ``upsert_all()``，无论行是被插入还是被更新，转换都会对每个传入的非主键值应用一次。旧的 upsert 实现（``use_old_upsert=True``）会忽略主键列上的转换。

一个更实用的例子：如果你在使用 `SpatiaLite <https://www.gaia-gis.it/fossil/libspatialite/index>`__，可能会需要根据 WKT 值创建几何值。代码可能如下：

.. code-block:: python

    import sqlite3
    import sqlite_utils
    from shapely.geometry import shape
    import httpx

    db = sqlite_utils.Database("places.db")
    # 初始化 SpatiaLite
    db.init_spatialite()
    # 使用 sqlite-utils 创建 places 表
    places = db.table("places").create({"id": int, "name": str})

    # 添加 SpatiaLite 'geometry' 列
    places.add_geometry_column("geometry", "MULTIPOLYGON")

    # 从 Who's On First 获取一些 GeoJSON：
    geojson = httpx.get(
        "https://raw.githubusercontent.com/whosonfirst-data/"
        "whosonfirst-data-admin-gb/master/data/404/227/475/404227475.geojson"
    ).json()

    # 使用 shapely 转换为 "Well Known Text" 格式
    wkt = shape(geojson["geometry"]).wkt

    # 插入记录，同时把 WKT 转换为 SpatiaLite 几何值：
    db.table("places").insert(
        {"name": "Wales", "geometry": wkt},
        conversions={"geometry": "GeomFromText(?, 4326)"},
    )

这个例子使用了来自 `Who's On First <https://whosonfirst.org/>`__ 的地理数据，并依赖 `Shapely <https://shapely.readthedocs.io/en/stable/manual.html>`__ 和 `HTTPX <https://www.python-httpx.org/>`__ 这两个 Python 库。

.. _python_api_sqlite_version:

检查 SQLite 版本
================

``db.sqlite_version`` 属性返回一个整数元组，表示该数据库对象所使用的 SQLite 版本::

    >>> db.sqlite_version
    (3, 36, 0)

.. _python_api_itedump:

把数据库导出为 SQL
==================

``db.iterdump()`` 方法返回一个 SQL 字符串序列，构成数据库的完整转储。用法如下：

.. code-block:: python

    full_sql = "".join(db.iterdump())

它使用的是 `sqlite3.Connection.iterdump() <https://docs.python.org/3/library/sqlite3.html#sqlite3.Connection.iterdump>`__ 方法。

如果你在使用 ``pysqlite3``，底层方法可能不存在。如果安装了 `sqlite-dump <https://pypi.org/project/sqlite-dump/>`__ 包，``db.iterdump()`` 方法就会改用该实现：

.. code-block:: bash

    pip install sqlite-dump

.. note::
    命令行中对应：:ref:`sqlite-utils dump <cli_dump>`

.. _python_api_introspection:

内省表和视图
============

加载了已有的表或视图之后，可以通过内省进一步了解它::

    >>> db.table("PlantType")
    <Table PlantType (id, value)>
    ### db.view("NameOfView")
    <View NameOfView (id, value)>

.. _python_api_introspection_exists:

.exists()
---------

``.exists()`` 方法可以判断表是否存在::

    >>> db.table("PlantType").exists()
    True
    >>> db.table("PlantType2").exists()
    False
    >>> db["table_or_view_name"].exists()
    False

.. _python_api_introspection_count:

.count
------

``.count`` 属性显示当前的行数（``select count(*) from table``）::

    >>> db.table("PlantType").count
    3
    >>> db.table("Street_Tree_List").count
    189144

如果在数据库上设置了 ``use_counts_table`` 属性，该属性会利用 :ref:`python_api_cached_table_counts`。如果想完全避免这种优化，可以调用 ``table.count_where()`` 而不是访问该属性。

.. _python_api_introspection_columns:

.columns
--------

``.columns`` 属性显示表或视图中的列。它返回一个由 ``Column(cid, name, type, notnull, default_value, is_pk)`` 命名元组组成的列表。

::

    >>> db.table("PlantType").columns
    [Column(cid=0, name='id', type='INTEGER', notnull=0, default_value=None, is_pk=1),
     Column(cid=1, name='value', type='TEXT', notnull=0, default_value=None, is_pk=0)]

.. _python_api_introspection_columns_dict:

.columns_dict
-------------

``.columns_dict`` 属性返回列的字典形式，只包含列名和 Python 类型::

    >>> db.table("PlantType").columns_dict
    {'id': <class 'int'>, 'value': <class 'str'>}

SQLite 的 ``ANY`` 列用 ``sqlite_utils.ANY`` 标记类型表示::

    >>> db.table("events").columns_dict
    {'id': <class 'int'>, 'payload': <class 'sqlite_utils.utils.ANY'>}

.. _python_api_introspection_default_values:

.default_values
---------------

``.default_values`` 属性返回一个字典，包含每个有默认值的列的默认值::

    >>> db.table("table_with_defaults").default_values
    {'score': 5}

.. _python_api_introspection_pks:

.pks
----

``.pks`` 属性返回一个字符串列表，列出表的主键列名::

    >>> db.table("PlantType").pks
    ['id']

如果表没有主键但它是一张 `rowid 表 <https://www.sqlite.org/rowidtable.html>`__，该属性会返回 ``['rowid']``。

.. _python_api_introspection_use_rowid:

.use_rowid
----------

几乎所有 SQLite 表都有 ``rowid`` 列，但没有显式定义主键的表必须使用该 ``rowid`` 作为标识各行的主键。``.use_rowid`` 属性检查表是否需要以这种方式使用 ``rowid``：如果表没有显式定义的主键，返回 ``True``，否则返回 ``False``。

    >>> db.table("PlantType").use_rowid
    False


.. _python_api_introspection_checks:

.checks
-------

``.checks`` 属性以 ``Check`` 对象列表的形式返回表上定义的列级和表级 ``CHECK`` 约束。每个对象都有 ``check`` （``CHECK (...)`` 中的表达式）、``name``、``column`` 和 ``options`` 属性。对于表级检查，``column`` 为空字符串。只有当列级检查完全由 ``column IN (literal, ...)`` 构成时，``options`` 才包含一个值列表。原始的约束片段可以通过 ``sql`` 获取；``start`` 和 ``end`` 是它在 ``table.schema`` 中的偏移量。

.. code-block:: python

    >>> db["scores"].checks
    [Check(check='score > 0', name='positive', column='score', options=None),
     Check(check='score <= maximum', name='within_maximum', column='', options=None)]

.. _python_api_introspection_column_checks:

.column_checks
--------------

``.column_checks`` 属性返回按列名分组的列级检查：

.. code-block:: python

    >>> db["scores"].column_checks
    {'score': [Check(check='score > 0', name='positive', column='score', options=None)]}

.. _python_api_introspection_table_checks:

.table_checks
-------------

``.table_checks`` 属性只返回表级检查：

.. code-block:: python

    >>> db["scores"].table_checks
    [Check(check='score <= maximum', name='within_maximum', column='', options=None)]

.. _python_api_introspection_foreign_keys:

.foreign_keys
-------------

``.foreign_keys`` 属性以 ``ForeignKey`` 对象列表的形式返回表的所有外键关系。视图上不可用。

每个 ``ForeignKey`` 具有以下属性：

``table``
    定义该外键的表。
``column``
    本表上的列；对于复合外键为 ``None``。
``other_table``
    被引用的表。
``other_column``
    被引用的列；对于复合外键为 ``None``。
``columns``
    本表上的列组成的元组，总是有值（对于单列外键是只含一个元素的元组）。
``other_columns``
    被引用的列组成的元组。
``is_compound``
    如果是复合（多列）外键则为 ``True``。
``on_delete``
    ``ON DELETE`` 动作，例如 ``"CASCADE"``；未设置时为 ``"NO ACTION"``。
``on_update``
    ``ON UPDATE`` 动作；未设置时为 ``"NO ACTION"``。

在 sqlite-utils 4.0 之前，``ForeignKey`` 是一个 ``namedtuple``。现在它是一个 dataclass，不能再像元组那样解包或索引，请改为按名称访问字段。详见 :ref:`upgrading_3_to_4`。

::

    >>> db.table("Street_Tree_List").foreign_keys
    [ForeignKey(table='Street_Tree_List', column='qLegalStatus', other_table='qLegalStatus', other_column='id', columns=('qLegalStatus',), other_columns=('id',), is_compound=False, on_delete='NO ACTION', on_update='NO ACTION'),
     ForeignKey(table='Street_Tree_List', column='qCareAssistant', other_table='qCareAssistant', other_column='id', columns=('qCareAssistant',), other_columns=('id',), is_compound=False, on_delete='NO ACTION', on_update='NO ACTION'),
     ...]

复合外键（用 ``FOREIGN KEY (col_a, col_b) REFERENCES other(col_a, col_b)`` 定义）会作为一个 ``is_compound=True`` 的 ``ForeignKey`` 返回，其 ``column`` 和 ``other_column`` 为 ``None``，参与的列可以在 ``columns`` 和 ``other_columns`` 元组中获取。

.. _python_api_introspection_schema:

.schema
-------

``.schema`` 属性以 SQL 字符串形式输出表的结构::

    >>> print(db.table("Street_Tree_List").schema)
    CREATE TABLE "Street_Tree_List" (
    "TreeID" INTEGER,
      "qLegalStatus" INTEGER,
      "qSpecies" INTEGER,
      "qAddress" TEXT,
      "SiteOrder" INTEGER,
      "qSiteInfo" INTEGER,
      "PlantType" INTEGER,
      "qCaretaker" INTEGER,
      "qCareAssistant" INTEGER,
      "PlantDate" TEXT,
      "DBH" INTEGER,
      "PlotSize" TEXT,
      "PermitNotes" TEXT,
      "XCoord" REAL,
      "YCoord" REAL,
      "Latitude" REAL,
      "Longitude" REAL,
      "Location" TEXT
    ,
    FOREIGN KEY ("PlantType") REFERENCES "PlantType"(id),
        FOREIGN KEY ("qCaretaker") REFERENCES "qCaretaker"(id),
        FOREIGN KEY ("qSpecies") REFERENCES "qSpecies"(id),
        FOREIGN KEY ("qSiteInfo") REFERENCES "qSiteInfo"(id),
        FOREIGN KEY ("qCareAssistant") REFERENCES "qCareAssistant"(id),
        FOREIGN KEY ("qLegalStatus") REFERENCES "qLegalStatus"(id))

.. _python_api_introspection_strict:

.strict
-------

``.strict`` 属性标识表是否为 `SQLite STRICT 表 <https://www.sqlite.org/stricttables.html>`__。

::

    >>> db.table("ny_times_us_counties").strict
    False

.. _python_api_introspection_indexes:

.indexes
--------

``.indexes`` 属性以 ``Index(seq, name, unique, origin, partial, columns)`` 命名元组列表的形式返回为表创建的所有索引。视图上不可用。

::

    >>> db.table("Street_Tree_List").indexes
    [Index(seq=0, name='"Street_Tree_List_qLegalStatus"', unique=0, origin='c', partial=0, columns=['qLegalStatus']),
     Index(seq=1, name='"Street_Tree_List_qCareAssistant"', unique=0, origin='c', partial=0, columns=['qCareAssistant']),
     Index(seq=2, name='"Street_Tree_List_qSiteInfo"', unique=0, origin='c', partial=0, columns=['qSiteInfo']),
     Index(seq=3, name='"Street_Tree_List_qSpecies"', unique=0, origin='c', partial=0, columns=['qSpecies']),
     Index(seq=4, name='"Street_Tree_List_qCaretaker"', unique=0, origin='c', partial=0, columns=['qCaretaker']),
     Index(seq=5, name='"Street_Tree_List_PlantType"', unique=0, origin='c', partial=0, columns=['PlantType'])]

.. note::
    命令行中对应：:ref:`sqlite-utils indexes <cli_indexes>`

.. _python_api_introspection_xindexes:

.xindexes
---------

``.xindexes`` 属性使用 SQLite 的 `PRAGMA index_xinfo() <https://sqlite.org/pragma.html#pragma_index_xinfo>`__ 机制，返回表上索引的更详细信息。它返回一个 ``XIndex(name, columns)`` 命名元组列表，其中 ``columns`` 是 ``XIndexColumn(seqno, cid, name, desc, coll, key)`` 命名元组的列表。

::

    >>> db.table("ny_times_us_counties").xindexes
    [
        XIndex(
            name='idx_ny_times_us_counties_date',
            columns=[
                XIndexColumn(seqno=0, cid=0, name='date', desc=1, coll='BINARY', key=1),
                XIndexColumn(seqno=1, cid=-1, name=None, desc=0, coll='BINARY', key=0)
            ]
        ),
        XIndex(
            name='idx_ny_times_us_counties_fips',
            columns=[
                XIndexColumn(seqno=0, cid=3, name='fips', desc=0, coll='BINARY', key=1),
                XIndexColumn(seqno=1, cid=-1, name=None, desc=0, coll='BINARY', key=0)
            ]
        )
    ]

.. _python_api_introspection_triggers:

.triggers
---------

``.triggers`` 属性列出数据库触发器。它既可以用于数据库对象，也可以用于表对象。它返回一个 ``Trigger(name, table, sql)`` 命名元组列表。

::

    >>> db.table("authors").triggers
    [Trigger(name='authors_ai', table='authors', sql='CREATE TRIGGER [authors_ai] AFTER INSERT...'),
     Trigger(name='authors_ad', table='authors', sql="CREATE TRIGGER [authors_ad] AFTER DELETE..."),
     Trigger(name='authors_au', table='authors', sql="CREATE TRIGGER [authors_au] AFTER UPDATE")]
    >>> db.triggers
    ... 与 db.table("authors").triggers 类似的输出

.. note::
    命令行中对应：:ref:`sqlite-utils triggers <cli_triggers>`

.. _python_api_introspection_triggers_dict:

.triggers_dict
--------------

``.triggers_dict`` 属性以字典形式返回该表的触发器，把触发器名称映射到其 SQL 定义。

::

    >>> db.table("authors").triggers_dict
    {'authors_ai': 'CREATE TRIGGER [authors_ai] AFTER INSERT...',
     'authors_ad': 'CREATE TRIGGER [authors_ad] AFTER DELETE...',
     'authors_au': 'CREATE TRIGGER [authors_au] AFTER UPDATE'}

数据库上也有同样的属性，会返回所有表的全部触发器：

::

    >>> db.triggers_dict
    {'authors_ai': 'CREATE TRIGGER [authors_ai] AFTER INSERT...',
     'authors_ad': 'CREATE TRIGGER [authors_ad] AFTER DELETE...',
     'authors_au': 'CREATE TRIGGER [authors_au] AFTER UPDATE'}

.. _python_api_introspection_detect_fts:

.detect_fts()
-------------

如果该表存在关联的 SQLite FTS 表，``detect_fts()`` 方法会返回其表名。如果该表没有配置全文搜索，则返回 ``None``。

::

    >>> db.table("authors").detect_fts()
    "authors_fts"

.. _python_api_introspection_virtual_table_using:

.virtual_table_using
--------------------

``.virtual_table_using`` 属性揭示表是否为虚拟表。对于普通表返回 ``None``，否则返回虚拟表类型的大写形式。例如::

    >>> db.table("authors").enable_fts(["name"])
    >>> db.table("authors_fts").virtual_table_using
    "FTS5"

.. _python_api_introspection_has_counts_triggers:

.has_counts_triggers
--------------------

``.has_counts_triggers`` 属性显示表是否已经配置了用于更新 ``_counts`` 表的触发器，参见 :ref:`python_api_cached_table_counts`。

::

    >>> db.table("authors").has_counts_triggers
    False
    >>> db.table("authors").enable_counts()
    >>> db.table("authors").has_counts_triggers
    True

.. _python_api_introspection_supports_strict:

db.supports_strict
------------------

如果当前 SQLite 版本支持 `STRICT 模式 <https://www.sqlite.org/stricttables.html>`__（于 SQLite 3.37.0，即 2021-11-27 加入），数据库对象上的这个属性返回 ``True``。

::

    >>> db.supports_strict
    True

.. _python_api_fts:

全文搜索
========

SQLite 自带实现了 `强大全文搜索 <https://www.sqlite.org/fts5.html>`__ 的扩展。

.. _python_api_fts_enable:

为表启用全文搜索
----------------

可以使用 ``.enable_fts(columns)`` 为表启用全文搜索：

.. code-block:: python

    db.table("dogs").enable_fts(["name", "twitter"])

然后可以使用 ``.search()`` 方法进行搜索：

.. code-block:: python

    rows = list(db.table("dogs").search("cleo"))

该方法返回一个生成器，遍历它可以得到每一行对应的字典，与 :ref:`python_api_rows` 类似。

如果向表中插入了更多记录，需要使用 ``populate_fts()`` 刷新搜索索引：

.. code-block:: python

    db.table("dogs").insert({
        "id": 2,
        "name": "Marnie",
        "twitter": "MarnieTheDog",
        "age": 16,
        "is_good_dog": True,
    }, pk="id")
    db.table("dogs").populate_fts(["name", "twitter"])

更好的做法是使用数据库触发器。可以使用 ``create_triggers=True`` 设置自动更新全文索引的数据库触发器：

.. code-block:: python

    db.table("dogs").enable_fts(["name", "twitter"], create_triggers=True)

``.enable_fts()`` 默认使用 `FTS5 <https://www.sqlite.org/fts5.html>`__。如果想改用 `FTS4 <https://www.sqlite.org/fts3.html>`__，请这样：

.. code-block:: python

    db.table("dogs").enable_fts(["name", "twitter"], fts_version="FTS4")

可以使用 ``tokenize=`` 参数自定义为表配置的分词器。例如，要启用 Porter 词干提取（让 "running" 这样的英文单词能匹配 "run" 等词干形式），请使用 ``tokenize="porter"``：

.. code-block:: python

    db.table("articles").enable_fts(["headline", "body"], tokenize="porter")

SQLite 文档中有关于 `FTS5 分词器 <https://www.sqlite.org/fts5.html#tokenizers>`__ 和 `FTS4 分词器 <https://www.sqlite.org/fts3.html#tokenizer>`__ 的更多内容。``porter`` 对两者都是有效选项。

如果尝试在已有 FTS 表的情况下再配置 FTS 表，会抛出 ``sqlite3.OperationalError`` 异常。

可以使用 ``replace=True`` 用新的配置替换已有的表：

.. code-block:: python

    db.table("articles").enable_fts(["headline"], tokenize="porter", replace=True)

如果 FTS 表已存在且配置相同，这不会产生任何效果；否则会删除该表并用新的设置重新创建。比较时会考虑列、分词器、所用的 FTS 版本以及表是否有触发器。

要移除你创建的 FTS 表和触发器，请使用表方法 ``disable_fts()``：

.. code-block:: python

    db.table("dogs").disable_fts()

.. note::
    命令行中对应：:ref:`sqlite-utils enable-fts <cli_fts>`

.. _python_api_quote_fts:

为搜索中使用的字符加引号
------------------------

SQLite 支持 `高级搜索查询语法 <https://www.sqlite.org/fts3.html#full_text_index_queries>`__。在某些情况下你可能希望禁用它，因为 ``.`` 等字符可能具有特殊含义，在搜索用户提供的字符串时会导致错误。

``db.quote_fts(query)`` 方法返回应用了 SQLite 全文搜索引号规则的查询，使该查询可以安全地用于搜索::

    db.quote_fts("Search term.")
    # 返回：'"Search" "term."'

.. _python_api_fts_search:

使用 table.search() 搜索
------------------------

``table.search(q)`` 方法返回一个 Python 字典的生成器，代表与搜索短语 ``q`` 匹配的行，按相关度排序，最相关的结果排在最前。

.. code-block:: python

    for article in db.table("articles").search("jquery"):
        print(article)

``.search()`` 方法还接受以下可选参数：

``order_by`` 字符串
    用于排序的列。默认为相关度得分。可以包含 ``desc``，例如 ``rowid desc``。

``columns`` 字符串数组
    要返回的列。默认为所有列。

``limit`` 整数
    要返回的结果数量。默认为全部结果。

``offset`` 整数
    与 limit 参数配合使用的偏移量。

``where`` 字符串
    WHERE 子句的额外 SQL 片段

``where_args`` 字典
    用于额外 WHERE 子句中 ``:param`` 占位符的参数

``include_rank`` 布尔值
    如果设置，会包含一个带有 BM25 排名得分的 ``rank`` 列，仅适用于 FTS5 表。

``quote`` 布尔值
    对搜索查询应用 :ref:`FTS 引号规则 <python_api_quote_fts>`，以避免意外错误的方式禁用高级查询语法。

要对 ``"dog"`` 返回三条匹配结果，只包含 title 和 published 列，条件是 ``id`` 大于 10，并按 ``published`` 从新到旧排序，可以这样：

.. code-block:: python

    for article in db.table("articles").search(
        "dog",
        order_by="published desc",
        limit=3,
        where="id > :min_id",
        where_args={"min_id": 10},
        columns=["title", "published"]
    ):
        print(article)

.. note::
    命令行中对应：:ref:`sqlite-utils search <cli_search>`

.. _python_api_fts_search_sql:

使用 table.search_sql() 构建 SQL 查询
-------------------------------------

可以使用 ``table.search_sql()`` 方法生成搜索时会使用的 SQL 查询。它接受与 ``table.search()`` 相同的参数，但不包括搜索查询和 ``where_args`` 参数，因为这些应当在执行返回的 SQL 时提供。

.. code-block:: python

    print(db.table("articles").search_sql(columns=["title", "author"]))

输出：

.. code-block:: sql

    with original as (
        select
            rowid,
            [title],
            [author]
        from [articles]
    )
    select
        [original].[title],
        [original].[author]
    from
        [original]
        join [articles_fts] on [original].rowid = [articles_fts].rowid
    where
        [articles_fts] match :query
    order by
        [articles_fts].rank

该方法会检测 SQLite 表使用的是 FTS4 还是 FTS5，并根据搜索类型输出正确的按相关度排序的 SQL。

FTS4 的输出类似这样：

.. code-block:: sql

    with original as (
        select
            rowid,
            [title],
            [author]
        from [articles]
    )
    select
        [original].[title],
        [original].[author]
    from
        [original]
        join [articles_fts] on [original].rowid = [articles_fts].rowid
    where
        [articles_fts] match :query
    order by
        rank_bm25(matchinfo([articles_fts], 'pcnalx'))

这里使用了来自 `sqlite-fts4 <https://github.com/simonw/sqlite-fts4>`__ 的 ``rank_bm25()`` 自定义 SQL 函数。可以使用下面的方法把该自定义函数注册到 ``Database`` 连接上：

.. code-block:: python

    db.register_fts4_bm25()

.. _python_api_fts_rebuild:

重建全文搜索表
==============

可以使用 ``table.rebuild_fts()`` 方法重建表。当表配置发生变化，或被索引的数据以某种方式损坏时，这会很有用。

.. code-block:: python

    db.table("dogs").rebuild_fts()

该方法可以在配置了全文搜索的表上调用（本例中为 ``dogs``），也可以直接在 ``_fts`` 表上调用：

.. code-block:: python

    db.table("dogs_fts").rebuild_fts()

它会执行以下 SQL::

    INSERT INTO dogs_fts (dogs_fts) VALUES ("rebuild");

.. note::
    命令行中对应：:ref:`sqlite-utils rebuild-fts <cli_fts>`

.. _python_api_fts_optimize:

优化全文搜索表
==============

填充好 FTS 表之后，可以像这样优化它，大幅缩小其体积：

.. code-block:: python

    db.table("dogs").optimize()

它会执行以下 SQL::

    INSERT INTO dogs_fts (dogs_fts) VALUES ("optimize");

.. note::
    命令行中对应：:ref:`sqlite-utils optimize <cli_optimize>`

.. _python_api_cached_table_counts:

使用触发器缓存表行数
====================

SQLite 中的 ``select count(*)`` 查询需要对主键索引做全量扫描，表越大耗时越长。

``table.enable_counts()`` 方法可以配置触发器，持续更新 ``_counts`` 表中的一条记录。之后就可以用这个值快速获取关联表的行数。

.. code-block:: python

    db.table("dogs").enable_counts()

如果 ``_counts`` 表不存在，这会创建它，结构如下：

.. code-block:: sql

    CREATE TABLE "_counts" (
       "table" TEXT PRIMARY KEY,
       "count" INTEGER DEFAULT 0
    )

可以使用数据库的 ``enable_counts()`` 方法为数据库中的每张表（虚拟表和 ``_counts`` 表本身除外）启用缓存计数：

.. code-block:: python

    db.enable_counts()

启用后，表的行数会存储在 ``_counts`` 表中。当表中有行被添加或删除时，触发器会自动保持计数记录为最新。

要获取这些计数，可以直接查询 ``_counts`` 表，也可以使用 ``db.cached_counts()`` 方法。该方法返回一个把表映射到其行数的字典::

    >>> db.cached_counts()
    {'global-power-plants': 33643,
     'global-power-plants_fts_data': 136,
     'global-power-plants_fts_idx': 199,
     'global-power-plants_fts_docsize': 33643,
     'global-power-plants_fts_config': 1}

可以向该方法传入表名列表，只获取这些表的计数::

    >>> db.cached_counts(["global-power-plants"])
    {'global-power-plants': 33643}

``table.count`` 属性默认执行 ``select count(*)`` 查询，除非 ``db.use_counts_table`` 属性被设为 ``True``。

可以在实例化数据库对象时把 ``use_counts_table`` 设为 ``True``：

.. code-block:: python

    db = Database("global-power-plants.db", use_counts_table=True)

如果该属性为 ``True``，对 ``table.count`` 属性的任何调用都会先尝试在 ``_counts`` 表中查找缓存的计数；如果该值不可用或该表不存在，则回退到 ``count(*)`` 查询。

在数据库或表对象上调用 ``.enable_counts()`` 方法，会在该数据库对象的生命周期内把 ``use_counts_table`` 设为 ``True``。

如果 ``_counts`` 表与实际的表行数不再同步，可以使用 ``.reset_counts()`` 方法修复：

.. code-block:: python

    db.reset_counts()

.. note::
    命令行中对应：:ref:`sqlite-utils enable-counts <cli_enable_counts>`

.. _python_api_create_index:

创建索引
========

可以使用 ``.create_index(columns)`` 方法在表上创建索引。该方法接受一个列的列表：

.. code-block:: python

    db.table("dogs").create_index(["is_good_dog"])

索引默认命名为 ``idx_{table-name}_{columns}``。如果传入 ``find_unique_name=True`` 并且自动生成的名称已存在，会通过递增后缀数字找到一个可用的名称，例如 ``idx_items_title_2``。

可以通过 ``index_name`` 参数自定义所创建索引的名称：

.. code-block:: python

    db.table("dogs").create_index(
        ["is_good_dog", "age"],
        index_name="good_dogs_by_age"
    )

要为某列创建降序索引，请像这样用 ``db.DescIndex()`` 包裹列名：

.. code-block:: python

    from sqlite_utils.db import DescIndex

    db.table("dogs").create_index(
        ["is_good_dog", DescIndex("age")],
        index_name="good_dogs_by_age"
    )

传入 ``unique=True`` 可以创建唯一索引：

.. code-block:: python

    db.table("dogs").create_index(["name"], unique=True)

使用 ``if_not_exists=True`` 可以在同名索引已存在时什么也不做。

传入 ``analyze=True`` 会在创建新索引后对其执行 ``ANALYZE``。

可以使用 ``.drop_index(index_name)`` 从表上删除索引：

.. code-block:: python

    db.table("dogs").drop_index("idx_dogs_name")

使用 ``ignore=True`` 可以在索引不存在时忽略错误。

.. note::
    命令行中对应：:ref:`sqlite-utils create-index <cli_create_index>` 和 :ref:`sqlite-utils drop-index <cli_drop_index>`

.. _python_api_analyze:

使用 ANALYZE 优化索引使用
=========================

`SQLite ANALYZE 命令 <https://www.sqlite.org/lang_analyze.html>`__ 会构建一张统计表，查询规划器可以据此更好地决定某个查询应当使用哪些索引。

如果你的数据库很大，并且你认为索引没有被高效地使用，就应该运行 ``ANALYZE``。

要对数据库中的每个索引运行 ``ANALYZE``，请使用：

.. code-block:: python

    db.analyze()

要只针对某个指定名称的索引运行，请把索引名传给该方法：

.. code-block:: python

    db.analyze("idx_countries_country_name")

要针对某张表上的所有索引运行，可以把表名传给 ``db.analyze(...)``，也可以直接在表上调用该方法，例如：

.. code-block:: python

    db.table("dogs").analyze()

.. note::
    命令行中对应：:ref:`sqlite-utils analyze <cli_analyze>`

.. _python_api_vacuum:

Vacuum
======

可以像这样对数据库执行 VACUUM 来优化它：

.. code-block:: python

    Database("my_database.db").vacuum()

.. note::
    命令行中对应：:ref:`sqlite-utils vacuum <cli_vacuum>`

.. _python_api_wal:

WAL 模式
========

可以使用 ``.enable_wal()`` 为数据库启用 `预写式日志（Write-Ahead Logging） <https://www.sqlite.org/wal.html>`__：

.. code-block:: python

    Database("my_database.db").enable_wal()

可以使用 ``.disable_wal()`` 禁用 WAL 模式：

.. code-block:: python

    Database("my_database.db").disable_wal()

日志模式只能在事务之外修改。在事务打开期间（例如在 ``db.atomic()`` 代码块中）调用这两个方法中的任何一个都会抛出 ``sqlite_utils.db.TransactionError``，除非数据库已经处于所请求的模式，此时调用不做任何事。

可以使用 ``journal_mode`` 属性查看数据库当前的日志模式：

.. code-block:: python

    journal_mode = Database("my_database.db").journal_mode

它通常是 ``wal`` 或 ``delete`` （表示 WAL 已禁用），但也可能是其他值，参见 `PRAGMA journal_mode <https://www.sqlite.org/pragma.html#pragma_journal_mode>`__ 文档。

.. note::
    命令行中对应：:ref:`sqlite-utils enable-wal 和 disable-wal <cli_wal>`

.. _python_api_suggest_column_types:

推荐列类型
==========

当你为一组要插入或 upsert 的 Python 字典创建新表时，这些方法会根据传入的数据检测数据库列的正确类型。

在某些情况下，你可能需要干预这个过程，以某种方式自定义要创建的列，参见 :ref:`python_api_explicit_create`。

表的 ``.create()`` 方法接受一个把列名映射到其应存储的 Python 类型的字典：

.. code-block:: python

    db.table("cats").create({
        "id": int,
        "name": str,
        "weight": float,
    })

可以使用 ``suggest_column_types()`` 辅助函数，从一组记录中推导出列名和类型的字典，以便传给 ``table.create()``。

例如：

.. code-block:: python

    from sqlite_utils import Database, suggest_column_types

    cats = [{
        "id": 1,
        "name": "Snowflake"
    }, {
        "id": 2,
        "name": "Crabtree",
        "age": 4
    }]
    types = suggest_column_types(cats)
    # types 现在是这样的：
    # {"id": <class 'int'>,
    #  "name": <class 'str'>,
    #  "age": <class 'int'>}

    # 手动添加一个额外字段：
    types["thumbnail"] = bytes
    # types 现在是这样的：
    # {"id": <class 'int'>,
    #  "name": <class 'str'>,
    #  "age": <class 'int'>,
    #  "thumbnail": <class 'bytes'>}

    # 创建表
    db = Database("cats.db")
    db.table("cats").create(types, pk="id")
    # 插入记录
    db.table("cats").insert_all(cats)

    # list(db.table("cats").rows) 现在返回：
    # [{"id": 1, "name": "Snowflake", "age": None, "thumbnail": None}
    #  {"id": 2, "name": "Crabtree", "age": 4, "thumbnail": None}]

    # 表结构如下：
    # print(db.table("cats").schema)
    # CREATE TABLE "cats" (
    #    "id" INTEGER PRIMARY KEY,
    #    "name" TEXT,
    #    "age" INTEGER,
    #    "thumbnail" BLOB
    # )

.. _python_api_register_function:

注册自定义 SQL 函数
===================

SQLite 支持注册用 Python 编写的自定义 SQL 函数。``db.register_function()`` 方法可以注册这些函数，并记录哪些函数已经注册过。

把它当作方法使用时，它会自动检测函数的名称和所需参数的个数：

.. code-block:: python

    from sqlite_utils import Database

    db = Database(memory=True)

    def reverse_string(s):
        return "".join(reversed(list(s)))

    db.register_function(reverse_string)
    print(db.execute('select reverse_string("hello")').fetchone()[0])
    # 这会打印 "olleh"

也可以像这样把该方法用作函数装饰器：

.. code-block:: python

    @db.register_function
    def reverse_string(s):
        return "".join(reversed(list(s)))

    print(db.execute('select reverse_string("hello")').fetchone()[0])

默认情况下，Python 函数的名称会被用作 SQL 函数的名称。可以使用 ``name=`` 关键字参数自定义：

.. code-block:: python

    @db.register_function(name="rev")
    def reverse_string(s):
        return "".join(reversed(list(s)))

    print(db.execute('select rev("hello")').fetchone()[0])

如果一个函数对任意给定输入总是返回完全相同的结果，可以把它注册为 `确定性 SQLite 函数 <https://sqlite.org/deterministic.html>`__，让 SQLite 进行一些性能优化：

.. code-block:: python

    @db.register_function(deterministic=True)
    def reverse_string(s):
        return "".join(reversed(list(s)))

默认情况下，注册一个名称和参数个数都相同的函数不会产生任何效果：``Database`` 实例会记录已经注册过的函数，第二次调用 ``@db.register_function`` 时会跳过注册。

如果确实想用新的实现替换已注册的函数，请使用 ``replace=True`` 参数：

.. code-block:: python

    @db.register_function(deterministic=True, replace=True)
    def reverse_string(s):
        return s[::-1]

用户自定义函数中发生的异常默认会返回以下错误::

    Unexpected error: user-defined function raised exception

在执行自定义函数之前先执行以下代码，可以让 ``sqlite3`` 返回更有用的错误信息，包括自定义函数中的回溯：

.. code-block:: python

    from sqlite_utils.utils import sqlite3

    sqlite3.enable_callback_tracebacks(True)

.. note::
    命令行中对应：:ref:`sqlite-utils query --functions <cli_query_functions>`

.. _python_api_quote:

为 SQL 中使用的字符串加引号
===========================

几乎在所有情况下，都应当按照 :ref:`python_api_parameters` 中的说明，使用 ``db.query()`` 的可选 ``parameters`` 参数向 SQL 查询传值。

如果这种方式不适用于你的场景，可以使用 ``db.quote()`` 方法为字符串加引号以便在 SQLite 中使用，例如：

::

    >>> db = Database(memory=True)
    >>> db.quote("hello")
    "'hello'"
    >>> db.quote("hello'this'has'quotes")
    "'hello''this''has''quotes'"

.. _python_api_rows_from_file:

从文件读取行
============

``sqlite_utils.utils.rows_from_file()`` 辅助函数可以从 CSV、TSV、JSON 或换行分隔的 JSON 文件中读取行（字典序列）。

.. autofunction:: sqlite_utils.utils.rows_from_file
   :noindex:

.. _python_api_maximize_csv_field_size_limit:

设置 CSV 字段大小的最大限制
===========================

处理包含超长字段的 CSV 文件时，有时你可能会看到这样的错误::

    _csv.Error: field larger than field limit (131072)

Python 标准库的 ``csv`` 模块会强制限制字段大小。可以使用 ``csv.field_size_limit(new_limit)`` 方法（`文档见此 <https://docs.python.org/3/library/csv.html#csv.field_size_limit>`__）提高该限制；如果不想自己挑选一个新值，也可以直接把它提高到可能的最大值。

这个最大值没有文档说明，并且因系统而异。

调用 ``sqlite_utils.utils.maximize_csv_field_size_limit()`` 会把该值设为当前系统可能的最大值：

.. code-block:: python

    from sqlite_utils.utils import maximize_csv_field_size_limit

    maximize_csv_field_size_limit()


如果在调用该函数后需要恢复为原始值，可以这样：

.. code-block:: python

    from sqlite_utils.utils import ORIGINAL_CSV_FIELD_SIZE_LIMIT
    import csv

    csv.field_size_limit(ORIGINAL_CSV_FIELD_SIZE_LIMIT)

.. _python_api_typetracker:

使用 TypeTracker 检测列类型
===========================

有时你处理的数据缺少类型信息，例如来自 CSV 文件的数据。

``TypeTracker`` 类可以尝试为最初以字符串表示的数据自动识别最可能的类型。

看这个例子：

.. code-block:: python

    import csv, io

    csv_file = io.StringIO("id,name\n1,Cleo\n2,Cardi")
    rows = list(csv.DictReader(csv_file))

    # rows 现在是这样的：
    # [{'id': '1', 'name': 'Cleo'}, {'id': '2', 'name': 'Cardi'}]

如果直接把这些数据插入表中，得到的表结构全都是 ``TEXT`` 列：

.. code-block:: python

    from sqlite_utils import Database

    db = Database(memory=True)
    db.table("creatures").insert_all(rows)
    print(db.schema)
    # 输出：
    # CREATE TABLE "creatures" (
    #    "id" TEXT,
    #    "name" TEXT
    # );

可以使用 ``TypeTracker`` 实例检测最合适的列类型：

.. code-block:: python

    from sqlite_utils.utils import TypeTracker

    tracker = TypeTracker()
    db.table("creatures2").insert_all(tracker.wrap(rows))
    print(tracker.types)
    # 输出 {'id': 'integer', 'name': 'text'}

然后可以使用 :ref:`table.transform() <python_api_transform>` 方法把这些类型应用到新表上：

.. code-block:: python

    db.table("creatures2").transform(types=tracker.types)
    print(db.table("creatures2").schema)
    # 输出：
    # CREATE TABLE "creatures2" (
    #    "id" INTEGER,
    #    "name" TEXT
    # );

.. _python_api_gis:

SpatiaLite 辅助功能
===================

`SpatiaLite <https://www.gaia-gis.it/fossil/libspatialite/index>`__ 是 SQLite 的地理信息扩展（类似 PostgreSQL + PostGIS）。使用它需要查找、加载并初始化扩展，为已有的表添加几何列，并可选地创建空间索引。这里的工具可以简化这些设置。

.. _python_api_gis_init_spatialite:

初始化 SpatiaLite
-----------------

.. automethod:: sqlite_utils.db.Database.init_spatialite
   :noindex:

.. note::
    命令行中对应：:ref:`sqlite-utils create-database --init-spatialite <cli_create_database>`

.. _python_api_gis_find_spatialite:

查找 SpatiaLite
---------------

.. autofunction:: sqlite_utils.utils.find_spatialite

.. _python_api_gis_add_geometry_column:

添加几何列
----------

.. automethod:: sqlite_utils.db.Table.add_geometry_column
   :noindex:

.. note::
    命令行中对应：:ref:`sqlite-utils add-geometry-column <cli_spatialite>`

.. _python_api_gis_create_spatial_index:

创建空间索引
------------

.. automethod:: sqlite_utils.db.Table.create_spatial_index
   :noindex:

.. note::
    命令行中对应：:ref:`sqlite-utils create-spatial-index <cli_spatialite_indexes>`
