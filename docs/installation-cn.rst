.. _installation:

======
 安装
======

``sqlite-utils`` 已在 Linux、macOS 和 Windows 上经过测试。

.. _installation_homebrew:

使用 Homebrew
=============

:ref:`sqlite-utils 命令行工具 <cli>` 可以在 macOS 上通过 Homebrew 安装::

    brew install sqlite-utils

如果已经安装，想升级到最新版本，可以运行::

    brew upgrade sqlite-utils

然后运行 ``sqlite-utils --version`` 确认已安装的版本。

.. _installation_pip:

使用 pip
========

PyPI 上的 `sqlite-utils 包 <https://pypi.org/project/sqlite-utils/>`__ 同时包含 :ref:`sqlite_utils Python 库 <python_api>` 和 ``sqlite-utils`` 命令行工具。可以像这样用 ``pip`` 安装::

    pip install sqlite-utils

国内用户可以指定镜像源加速安装，例如清华大学镜像::

    pip install sqlite-utils -i https://pypi.tuna.tsinghua.edu.cn/simple

.. _installation_pipx:

使用 pipx
=========

`pipx <https://pypi.org/project/pipx/>`__ 是一个把 Python 命令行应用安装到各自独立环境中的工具。可以像这样用 ``pipx`` 安装 ``sqlite-utils`` 命令行工具::

    pipx install sqlite-utils

.. _installation_sqlite3_alternatives:

sqlite3 的替代方案
==================

默认情况下，``sqlite-utils`` 使用 Python 标准库自带的 ``sqlite3`` 包。

取决于你的操作系统，它可能存在一些限制。

在某些平台上，加载额外扩展的能力（通过 ``conn.load_extension(...)`` 或 ``--load-extension=/path/to/extension``）可能被禁用。

在尝试修改已有表时，你也可能会遇到 ``sqlite3.OperationalError: table sqlite_master may not be modified`` 错误。

可以通过安装 `pysqlite3 <https://pypi.org/project/pysqlite3/>`__ 包来绕过这些限制。它可以直接替换标准库中的 ``sqlite3`` 模块，并且自带较新版本的 SQLite，完整支持加载扩展。

运行以下命令安装 ``pysqlite3``：

.. code-block:: bash

    sqlite-utils install pysqlite3

``pysqlite3`` 没有实现 ``.iterdump()`` 方法。如果要使用该方法（参见 :ref:`python_api_itedump`）或 ``sqlite-utils dump`` 命令，还需要安装 ``sqlite-dump`` 包：

.. code-block:: bash

    sqlite-utils install sqlite-dump

.. _installation_completion:

配置 Shell 自动补全
===================

可以用下面的命令为 ``sqlite-utils`` 配置 Shell 的 Tab 键自动补全。

``bash``：

.. code-block:: bash

    eval "$(_SQLITE_UTILS_COMPLETE=bash_source sqlite-utils)"

``zsh``：

.. code-block:: zsh

    eval "$(_SQLITE_UTILS_COMPLETE=zsh_source sqlite-utils)"

把这段代码加入 ``~/.zshrc`` 或 ``~/.bashrc``，即可在每次启动新 Shell 时自动执行。

更多细节请参阅 `Click 文档 <https://click.palletsprojects.com/en/8.1.x/shell-completion/>`__。
