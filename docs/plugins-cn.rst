.. _plugins:

======
 插件
======

``sqlite-utils`` 支持插件，可以用插件为软件添加额外的功能。

插件可以添加新命令，例如 ``sqlite-utils some-command ...``

可以使用 ``sqlite-utils install`` 命令安装插件：

.. code-block:: bash

    sqlite-utils install sqlite-utils-name-of-plugin

运行以下命令可以查看已安装插件的 JSON 列表：

.. code-block:: bash

    sqlite-utils plugins

:ref:`plugins_hooks_prepare_connection` 这类插件钩子会作用于每一个 ``Database`` 类实例。可以像这样创建实例来禁用这些插件：

.. code-block:: python

    db = Database(memory=True, execute_plugins=False)

.. _plugins_building:

编写插件
--------

插件创建在以插件名命名的目录中。要创建一个 "hello world" 插件，首先创建 ``hello-world`` 目录：

.. code-block:: bash

    mkdir hello-world
    cd hello-world

在该目录中创建两个文件。第一个是描述插件的 ``pyproject.toml`` 文件：

.. code-block:: toml

    [project]
    name = "sqlite-utils-hello-world"
    version = "0.1"

    [project.entry-points.sqlite_utils]
    hello_world = "sqlite_utils_hello_world"

``[project.entry-points.sqlite_utils]`` 部分告诉 ``sqlite-utils`` 执行插件时要加载哪个模块。

然后创建 ``sqlite_utils_hello_world.py``，内容如下：

.. code-block:: python

    import click
    import sqlite_utils

    @sqlite_utils.hookimpl
    def register_commands(cli):
        @cli.command()
        def hello_world():
            "Say hello world"
            click.echo("Hello world!")

以 "可编辑" 模式安装插件（这样修改代码后 ``sqlite-utils`` 会立即生效）：

.. code-block:: bash

    sqlite-utils install -e .

或者传入插件目录的路径：

.. code-block:: bash

    sqlite-utils install -e /dev/sqlite-utils-hello-world

现在运行下面的命令就会执行你的新命令：

.. code-block:: bash

    sqlite-utils hello-world

你的命令也会出现在 ``sqlite-utils --help`` 的输出中。

关于如何分发插件，可以参考 `LLM 插件文档 <https://llm.datasette.io/en/stable/plugins/tutorial-model-plugin.html#distributing-your-plugin>`__ 中的建议。

.. _plugins_hooks:

插件钩子
--------

插件钩子用于定制 ``sqlite-utils``。

.. _plugins_hooks_register_commands:

register_commands(cli)
~~~~~~~~~~~~~~~~~~~~~~

这个钩子用于向 ``sqlite-utils`` 命令行注册额外的命令。调用时会传入 ``cli`` 对象，它是一个 ``click.Group`` 实例。

示例实现：

.. code-block:: python

    import click
    import sqlite_utils

    @sqlite_utils.hookimpl
    def register_commands(cli):
        @cli.command()
        def hello_world():
            "Say hello world"
            click.echo("Hello world!")

插件实现的新命令可以通过 `context.invoke <https://click.palletsprojects.com/en/stable/api/#click.Context.invoke>`__ 机制调用已有的命令。

一个比较小众的特殊功能：如果你的插件需要导入一些文件，然后针对包含这些文件的内存数据库进行操作，可以转发给 :ref:`sqlite-utils memory 命令 <cli_memory>` 并传入 ``return_db=True``：

.. code-block:: python

    @cli.command()
    @click.pass_context
    @click.argument(
        "paths",
        type=click.Path(file_okay=True, dir_okay=False, allow_dash=True),
        required=False,
        nargs=-1,
    )
    def show_schema_for_files(ctx, paths):
        from sqlite_utils.cli import memory
        db = ctx.invoke(memory, paths=paths, return_db=True)
        # 接下来对这个数据库做些处理
        click.echo(db.schema)

.. _plugins_hooks_prepare_connection:

prepare_connection(conn)
~~~~~~~~~~~~~~~~~~~~~~~~

每当创建新的 SQLite 数据库连接时都会调用这个钩子。可以用它来 `注册自定义 SQL 函数 <https://docs.python.org/2/library/sqlite3.html#sqlite3.Connection.create_function>`_、聚合函数和排序规则。例如：

.. code-block:: python

    import sqlite_utils

    @sqlite_utils.hookimpl
    def prepare_connection(conn):
        conn.create_function(
            "hello", 1, lambda name: f"Hello, {name}!"
        )

这会注册一个名为 ``hello`` 的 SQL 函数，它接受一个参数，可以这样调用：

.. code-block:: sql

    select hello("world"); -- "Hello, world!"
