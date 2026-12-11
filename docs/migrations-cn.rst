.. _migrations:

============
 数据库迁移
============

``sqlite-utils`` 内置了一套迁移系统，用于对 SQLite 数据库文件应用可重复执行的变更。

一个迁移就是一个 Python 函数：它接收一个 :class:`sqlite_utils.Database` 实例，然后执行 Python 代码来修改该数据库，例如创建或转换表、添加索引、插入行，或 SQLite 支持的任何其他操作。

迁移通过 :class:`sqlite_utils.Migrations` 类组织成具名的集合，每个已应用的迁移都会记录在该数据库的 ``_sqlite_migrations`` 表中。

这意味着你可以多次运行迁移操作，它只会应用之前尚未记录过的迁移。

.. _migrations_define:

定义迁移
========

有序的迁移集合需要先创建一个 :class:`sqlite_utils.Migrations` 对象来定义。

每个迁移都是一个 Python 函数，注册到该迁移集合中。每个迁移函数只接收一个参数，即一个 :ref:`sqlite_utils.Database <reference_db_database>` 实例。

传给 ``Migrations("creatures")`` 的名称用于标识这一组迁移。由于同一个数据库可以应用多个迁移集合，请使用在你的项目中唯一的名称。

下面是一个简单的 ``migrations.py`` 文件示例：先创建一张表，然后在第二个迁移中为该表添加一列：

.. code-block:: python

    from sqlite_utils import Migrations

    migrations = Migrations("creatures")

    @migrations()
    def create_table(db):
        db["creatures"].create(
            {"id": int, "name": str, "species": str},
            pk="id",
        )

    @migrations()
    def add_weight(db):
        db["creatures"].add_column("weight", float)

.. _migrations_python:

在 Python 中应用迁移
====================

当你有了一个注册了一个或多个迁移的 ``Migrations(name)`` 集合后，可以像这样在 Python 代码中执行它们：

.. code-block:: python

    from sqlite_utils import Database

    db = Database("creatures.db")
    migrations.apply(db)

重复运行 ``migrations.apply(db)`` 是安全的。在 ``_sqlite_migrations`` 中已经有匹配的 ``migration_set`` 和 ``name`` 记录的迁移会被跳过。

迁移函数按照注册的顺序应用。除非显式传入名称，否则函数名会被用作迁移名：

.. code-block:: python

    @migrations(name="001_create_table")
    def create_table(db):
        db["creatures"].create({"id": int, "name": str}, pk="id")

应用一组迁移时，可以通过指定 ``stop_before=`` 迁移名让它中途停止：

.. code-block:: python

    migrations.apply(db, stop_before="add_weight")

.. _migrations_transactions:

迁移与事务
==========

每个迁移都在一个事务中运行，记录其已应用的 ``_sqlite_migrations`` 条目也在同一事务中写入。如果迁移函数抛出异常，它所做的一切都会被回滚，不会写入任何记录，该迁移仍处于待应用状态。因此修复错误后重新应用，会从干净的状态再次运行该迁移。同一次 ``apply()`` 中较早完成的迁移会保持已应用状态。

有些操作无法在事务中运行，例如 ``VACUUM``，或通过 ``db.enable_wal()`` 修改日志模式。这类迁移请使用 ``transactional=False`` 注册：

.. code-block:: python

    @migrations(transactional=False)
    def compact(db):
        db.execute("VACUUM")

使用 ``transactional=False`` 注册的迁移在运行时没有外层事务包裹，因此如果它中途失败，已经做出的修改不会被回滚，重新应用时会再次运行整个函数。

不要在事务型迁移中调用 ``db.commit()`` 或以其他方式手动管理事务。如果迁移需要自行控制事务，请使用 ``transactional=False`` 注册。在迁移中使用 ``with db.atomic():`` 代码块是没问题的：它们会作为 savepoint 嵌套在迁移的事务中，因此整个迁移仍然作为一个整体提交或回滚。参见 :ref:`python_api_transactions`。

.. _migrations_running:

使用命令行应用迁移
==================

使用 ``sqlite-utils migrate`` 命令运行迁移：

.. code-block:: bash

    sqlite-utils migrate creatures.db path/to/migrations.py

第一个参数是数据库文件。其余参数可以是迁移文件的路径，或包含迁移文件的目录。

如果省略迁移路径，``sqlite-utils`` 会在当前目录及其子目录中查找名为 ``migrations.py`` 的文件：

.. code-block:: bash

    sqlite-utils migrate creatures.db

也可以传入一个目录。该目录树中的每个 ``migrations.py`` 文件都会被考虑：

.. code-block:: bash

    sqlite-utils migrate creatures.db path/to/project/

查找时会跳过一些子目录，以免把已安装包中的 ``migrations.py`` 文件也收进来：

- 名称以 ``.`` 开头的目录，例如 ``.venv`` 和 ``.git``
- ``node_modules`` 目录
- 其他名称的 Python 虚拟环境，通过其中的 ``pyvenv.cfg`` 文件识别

显式传入的目录总会被搜索，即使其名称原本会被跳过。

重复运行该命令是安全的。在 ``_sqlite_migrations`` 中已经有匹配的 ``migration_set`` 和 ``name`` 记录的迁移会被跳过。

列出迁移
========

使用 ``--list`` 显示已应用和待应用的迁移，而不实际运行它们。这是一个只读操作，不会创建数据库文件，也不会创建 ``_sqlite_migrations`` 表：

.. code-block:: bash

    sqlite-utils migrate creatures.db --list

示例输出：

.. code-block:: output

    Migrations for: creatures

      Applied:
        create_table - 2026-06-09 17:23:12.048092+00:00
        add_weight - 2026-06-09 17:23:12.051249+00:00

      Pending:
        add_age

在某个迁移之前停止
==================

使用命令行应用迁移时，可以在指定名称的迁移之前停止：

.. code-block:: bash

    sqlite-utils migrate creatures.db path/to/migrations.py --stop-before add_weight

这会应用 ``add_weight`` 之前所有待应用的迁移，而 ``add_weight`` 及之后的迁移保持待应用状态。不带限定的迁移名会在任意迁移集合中匹配。

也可以使用 ``migration_set:migration_name`` 指定某个迁移集合中的迁移。当一个迁移文件包含多个迁移集合，或多个集合中使用了相同的迁移名时，这很有用：

.. code-block:: bash

    sqlite-utils migrate creatures.db path/to/migrations.py \
      --stop-before creatures:add_weight \
      --stop-before sales:drop_index

``--stop-before`` 选项可以传入多次。

如果某个 ``--stop-before`` 值没有匹配到任何已知迁移，命令会报错退出，而不是悄悄地应用全部迁移。指定一个已经应用过的迁移同样是错误（不可能在它之前停止），此时不会应用任何待应用的迁移。

详细输出
========

使用 ``--verbose`` 或 ``-v`` 显示应用迁移前后的表结构，以及表结构发生变化时的统一 diff：

.. code-block:: bash

    sqlite-utils migrate creatures.db --verbose

.. _migrations_dry_run:

试运行
======

使用 ``--dry-run`` 检查待应用的迁移能否顺利应用，而不改动数据库：

.. code-block:: bash

    sqlite-utils migrate creatures.db --dry-run

待应用的迁移会在单个事务中执行，随后该事务被回滚。如果数据库文件不存在，迁移会被应用到一个内存数据库上，不会创建任何文件。示例输出：

.. code-block:: output

    Would apply:
      creatures: add_weight
    Skipped (non-transactional):
      creatures: compact
    Dry run complete - no changes were made to creatures.db

使用 ``transactional=False`` 注册的迁移无法回滚，因此会被跳过并列出。加上 ``-v`` 可以查看真实运行时会产生的前后表结构及其 diff。

如果有任何迁移失败，命令会报错退出，因此很适合作为持续集成中的检查步骤。

试运行期间，迁移中任何 ``BEGIN``、``COMMIT`` 或 ``ROLLBACK`` 的尝试（包括调用 ``db.conn.commit()``）都会被 SQLite authorizer 拦截，试运行会失败，并提示该迁移应当使用 ``transactional=False`` 注册。savepoint 以及嵌套的 ``with db.atomic():`` 代码块可以正常工作。

试运行存在一些局限：

- 迁移在 SQLite 之外做的任何事情，例如写文件或调用 Web 服务，都会真实发生。
- 迁移如果自行打开到数据库文件的另一个连接，这部分不在保护范围内。
- 试运行期间会一直持有数据库的写锁，并且会完整执行每个迁移的工作（例如用 ``transform()`` 重写一张大表），然后再回滚。
- 之前通过 ``db.conn.set_authorizer()`` 安装在该连接上的 authorizer 会被替换，并在试运行结束时被移除。

在 Python 中，向 ``apply()`` 传入 ``dry_run=True``。它会返回一个 :class:`~sqlite_utils.migrations.DryRunResult`，列出被应用后回滚的迁移以及被跳过的迁移：

.. code-block:: python

    result = migrations.apply(db, dry_run=True)
    print(result.applied, result.skipped)

失败的迁移会抛出 :class:`~sqlite_utils.migrations.MigrationDryRunError`。

如果想在一个总会被回滚、且具有同样保护的事务中运行你自己的代码，可以使用 :func:`~sqlite_utils.migrations.dry_run` 上下文管理器：

.. code-block:: python

    from sqlite_utils.migrations import dry_run

    with dry_run(db):
        db["creatures"].transform(drop={"species"})
        print(db.schema)
    # 这次 transform 已经被回滚

.. _migrations_create:

通过命令行创建迁移
==================

``sqlite-utils create-migration`` 命令会向 ``migrations.py`` 文件添加一个空迁移，供你编辑：

.. code-block:: bash

    sqlite-utils create-migration add_weight

这会向 ``migrations.py`` 追加以下内容：

.. code-block:: python

    @migrations()
    def add_weight(db):
        pass

该命令查找 ``migrations.py`` 文件的方式与 ``sqlite-utils migrate`` 相同：在当前目录或其任意子目录中。如果没有找到，它会在当前目录创建 ``migrations.py``，并以该目录名命名迁移集合。使用 ``--migration-set name`` 可以指定其他名称。

如果找到多个 ``migrations.py`` 文件，命令会报错并列出这些文件。使用 ``-f path/to/migrations.py`` 指定具体文件，如果该文件不存在会被创建。如果文件中定义了多个迁移集合，则必须传入 ``--migration-set``。

传入 ``--no-transactional`` 会以 ``transactional=False`` 注册新的迁移。

如果名称不是合法的 Python 函数名，迁移会被写成在名为 ``m_001_create`` 的函数上方加上 ``@migrations(name="001_create")``。

.. _migrations_record:

把命令记录为迁移
----------------

修改数据库结构的命令可以不直接执行，而是写出一个迁移。为 ``create-table``、``add-column``、``transform``、``create-index`` 或 ``drop-table`` 加上 ``--record`` （或 ``-R``）：

.. code-block:: bash

    sqlite-utils create-table creatures.db creatures id integer name text --pk id -R
    sqlite-utils add-column creatures.db creatures weight float -R
    sqlite-utils migrate creatures.db

``--record`` 查找 ``migrations.py`` 文件的方式与 :ref:`create-migration <migrations_create>` 相同：在当前目录或其任意子目录中查找，如果没有则在当前目录创建 ``migrations.py``。如果找到多个，会报错并列出它们。

也可以改用 ``--record-to path/to/migrations.py`` 写入指定文件，如果该文件不存在会被创建。

使用 ``--record`` 或 ``--record-to`` 时数据库不会被修改。每条命令都会添加一个新的迁移函数，其中包含等价的 Python API 调用：

.. code-block:: python

    from sqlite_utils import Migrations

    migrations = Migrations("creatures")


    @migrations()
    def create_table_creatures(db):
        db.table("creatures").create({"id": "INTEGER", "name": "TEXT"}, pk="id")


    @migrations()
    def add_column_creatures_weight(db):
        db.table("creatures").add_column("weight", "float")

迁移名由命令及其参数生成，如果名称已被占用，会追加 ``_2``、``_3`` 等后缀。使用 ``--migration-name`` 可以自行设置名称。

在写入文件之前，新的迁移会针对命令中指定的数据库进行校验：文件中所有待应用的迁移（包括新迁移）都会以 :ref:`试运行 <migrations_dry_run>` 的方式应用。如果有任何失败，命令会报错退出，文件保持不变。如果数据库文件不存在，试运行会使用内存数据库，不会创建任何文件。使用 ``--no-validate`` 可以跳过这一步，此时根本不会打开数据库。

如果某个迁移名在数据库中已经被记录为已应用，那么同名的新迁移在该数据库上永远不会运行，因此用这个名称记录新迁移会报错。

``--load-extension`` 和 ``transform --sql`` 不能与 ``--record`` 或 ``--record-to`` 一起使用。

.. _migrations_record_append:

向同一个迁移添加多个步骤
------------------------

使用 ``--append`` 可以把一个步骤追加到文件中最后一个迁移的末尾，而不是创建新迁移。一个好的做法是先创建一个空迁移，然后向其中追加：

.. code-block:: bash

    sqlite-utils create-migration add_measurements
    sqlite-utils add-column creatures.db creatures weight float -R --append
    sqlite-utils add-column creatures.db creatures height float -R --append

第一个追加的步骤会替换空迁移中的 ``pass``：

.. code-block:: python

    @migrations()
    def add_measurements(db):
        db.table("creatures").add_column("weight", "float")
        db.table("creatures").add_column("height", "float")

把 ``--migration-name`` 与 ``--append`` 一起传入，可以确认你追加的是预期的那个迁移：如果最后一个迁移的名称不同，命令会失败。

``--append`` 只看文件内容。不要向已经发布并在其他地方应用过的迁移追加内容：已经应用过它的数据库永远不会收到新步骤。这种情况请新建一个迁移。如果你用于校验的数据库已经应用过你正在追加的迁移，新步骤仍会被校验，但会显示一条警告。

你可以手动编辑记录下来的迁移。如果这样做了，请使用 ``create-migration`` 开始一个新迁移，而不要继续向你编辑过的迁移 ``--append``。

.. _migrations_bootstrap:

从已有数据库起步
----------------

要对一个已经存在的数据库开始使用迁移，可以创建一个重建其表结构的初始迁移：

.. code-block:: bash

    sqlite-utils create-migration initial --from-schema creatures.db

这会写出一个迁移，按照创建顺序执行数据库中每个表、索引、视图和触发器的 SQL，并为每条语句加上 ``IF NOT EXISTS``：

.. code-block:: python

    @migrations()
    def initial(db):
        db.execute("""
    CREATE TABLE IF NOT EXISTS "creatures" (
       "id" INTEGER PRIMARY KEY,
       "name" TEXT
    );
    """)
        db.execute("""
    CREATE INDEX IF NOT EXISTS "idx_creatures_name"
        ON "creatures" ("name");
    """)

这些 SQL 是从数据库的 ``sqlite_master`` 表中原样复制的，所以没有缩进。该迁移在原数据库上不做任何事，在空数据库上则会构建完整的表结构。只复制表结构，不复制数据行：以这种方式创建的全文搜索索引起初是空的。

内部的 ``sqlite_`` 表、``_sqlite_migrations`` 表，以及 SQLite 为 FTS 索引等虚拟表创建的影子表都会被跳过。

生成的迁移会经过两种检查：对源数据库进行试运行，此时它不能改变表结构；应用到一个空的内存数据库，此时它必须完全重建表结构。需要 SpatiaLite 这类扩展的数据库会无法通过第二项检查，此时请使用 ``--no-validate`` 跳过校验。

对应的 Python 函数是 :func:`~sqlite_utils.migrations.schema_migration_source`，它返回迁移函数的函数体。

.. _migrations_file:

在 Python 中编辑迁移文件
------------------------

这些命令使用的 :class:`~sqlite_utils.migrations.MigrationsFile` 类也可以直接使用。它会向迁移文件添加代码，而不改动任何已有的行：

.. code-block:: python

    from sqlite_utils.migrations import MigrationsFile

    file = MigrationsFile("migrations.py")
    file.add_migration(
        "add_weight",
        ['db["creatures"].add_column("weight", float)'],
        migration_set="creatures",  # 如果文件还不存在则需要指定
    )
    file.write()

从 sqlite-migrate 迁移过来
==========================

本系统使用的迁移表格式与较早的 `sqlite-migrate <https://github.com/simonw/sqlite-migrate>`__ 包相同。要在 ``sqlite-utils`` 中直接使用已有的迁移文件，把其中的导入从 ``sqlite_migrate`` 改为 ``sqlite_utils`` 即可：

.. code-block:: python

    from sqlite_utils import Migrations

    migration = Migrations("creatures")

    @migration()
    def create_table(db):
        db["creatures"].create({"id": int, "name": str}, pk="id")

Python API
==========

.. autoclass:: sqlite_utils.migrations.Migrations
   :members:
   :undoc-members:
   :exclude-members: _Migration, _AppliedMigration

.. autoclass:: sqlite_utils.migrations.DryRunResult
   :members:

.. autofunction:: sqlite_utils.migrations.dry_run

.. autoclass:: sqlite_utils.migrations.DryRun
   :members:

.. autoclass:: sqlite_utils.migrations.MigrationDryRunError

.. autofunction:: sqlite_utils.migrations.schema_migration_source

.. autoclass:: sqlite_utils.migrations.MigrationsFile
   :members: add_migration, append_to_last, source, write, sets, migrations, is_new
