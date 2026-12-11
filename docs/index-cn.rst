=======================
 sqlite-utils |version|
=======================

|PyPI| |Changelog| |CI| |License| |discord|

.. |PyPI| image:: https://img.shields.io/pypi/v/sqlite-utils.svg
   :target: https://pypi.org/project/sqlite-utils/
.. |Changelog| image:: https://img.shields.io/github/v/release/simonw/sqlite-utils?include_prereleases&label=changelog
   :target: https://sqlite-utils.datasette.io/en/stable/changelog.html
.. |CI| image:: https://github.com/simonw/sqlite-utils/workflows/Test/badge.svg
   :target: https://github.com/simonw/sqlite-utils/actions
.. |License| image:: https://img.shields.io/badge/license-Apache%202.0-blue.svg
   :target: https://github.com/simonw/sqlite-utils/blob/main/LICENSE
.. |discord| image:: https://img.shields.io/discord/823971286308356157?label=discord
   :target: https://discord.gg/Ass7bCAMDw

*用于操作 SQLite 数据库的命令行工具和 Python 库*

本库及其命令行工具可以帮助你基于已有的数据集合创建 SQLite 数据库。

大部分功能既可以通过 Python API 使用，也可以通过 ``sqlite-utils`` 命令行工具使用。

sqlite-utils 并不打算成为一个完整的 ORM：它专注于提供实用的辅助功能，让创建初始数据库并向其中填充数据的过程尽可能高效。

它被设计为 `Datasette <https://datasette.io/>`_ 的有益补充。

`Cleaning data with sqlite-utils and Datasette <https://datasette.io/tutorials/clean-data>`_ 提供了使用本工具的入门教程（附带一段十分钟的视频）。

目录
----

以下为中文文档（英文原版为去掉 ``-cn`` 后缀的同名文件）：

- `安装 <installation-cn.rst>`__
- `命令行工具 <cli-cn.rst>`__
- `Python API <python-api-cn.rst>`__
- `数据库迁移 <migrations-cn.rst>`__
- `插件 <plugins-cn.rst>`__
- `API 参考 <reference-cn.rst>`__
- `升级指南 <upgrading-cn.rst>`__
- `参与贡献 <contributing-cn.rst>`__

以下文档暂未翻译，请阅读英文原版：

- `命令行参考（各命令的 --help 输出） <cli-reference.rst>`__
- `更新日志 <changelog.rst>`__

中文使用案例请参阅仓库根目录下的 ``demo/`` 文件夹。
