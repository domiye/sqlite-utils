.. _contributing:

==========
 参与贡献
==========

``sqlite-utils`` 的开发在 `sqlite-utils GitHub 仓库 <https://github.com/simonw/sqlite-utils>`__ 中进行。

对软件的所有改进都应该从一个 issue 开始。关于构建 bug 修复或功能增强的推荐流程，请阅读 `How I build a feature <https://simonwillison.net/2022/Jan/12/how-i-build-a-feature/>`__ 中的详细说明。

.. _contributing_checkout:

获取代码
========

要在本地开发本库，首先检出代码::

    git clone git@github.com:simonw/sqlite-utils
    cd sqlite-utils

使用 ``uv run`` 运行开发版本的工具::

    uv run sqlite-utils --help

.. _contributing_tests:

运行测试
========

使用 ``uv run`` 运行测试::

    uv run pytest

.. _contributing_docs:

构建文档
========

运行以下命令构建文档::

    uv run make livehtml --directory docs

这会在 8000 端口启动一个服务器来提供文档，每当你编辑 ``.rst`` 文件时都会自动实时刷新。

文档的部分内容使用 `cog <https://github.com/nedbat/cog>`__ 工具维护。可以这样运行它::

    uv run cog -r docs/*.rst

.. _contributing_linting:

代码检查与格式化
================

``sqlite-utils`` 使用 `Black <https://black.readthedocs.io/>`__ 格式化代码，使用 `flake8 <https://flake8.pycqa.org/>`__ 和 `mypy <https://mypy.readthedocs.io/>`__ 进行代码检查和类型检查::

    uv run black .

代码检查工具可以这样运行::

    uv run flake8
    uv run mypy sqlite_utils

我们的 CI 机制会针对每一次提交和 pull request 运行这三个工具。

.. _contributing_just:

使用 Just
=========

如果安装了 `Just <https://github.com/casey/just>`__，可以用它来管理本地开发环境。

运行全部测试和代码检查::

    just

运行测试，或按名称运行指定的测试模块、测试用例::

    just test # 全部测试
    just test tests/test_cli_memory.py # 仅运行这个模块
    just test -k test_memory_no_detect_types # 仅运行这个测试

只运行代码检查::

    just lint

对代码应用 Black::

    just black

使用 Cog 更新文档::

    just cog

运行实时文档服务器（会先运行 Cog）::

    just docs

列出所有可用命令::

    just -l

.. _release_process:

发布流程
========

发布通过 tag 进行。当在 GitHub 上发布新版本时，一个 `GitHub Actions 工作流 <https://github.com/simonw/sqlite-utils/blob/main/.github/workflows/publish.yml>`__ 会执行以下操作：

* 在所有支持的 Python 版本上运行单元测试。如果测试通过……
* 为底层 Python 源代码构建 wheel 包
* 把新的 wheel 包推送到 PyPI：https://pypi.org/project/sqlite-utils/

发布新版本需要拥有该 GitHub 仓库的推送权限。

``sqlite-utils`` 遵循 `语义化版本 <https://semver.org/>`__::

    major.minor.patch

不向后兼容的发布会增加 ``major``。

新功能会增加 ``minor``。

bug 修复版本会增加 ``patch``。

发布新版本时，首先创建一个提交，更新 ``pyproject.toml`` 中的版本号，并在 :ref:`更新日志 <changelog>` 中写明新版本的要点。示例 `提交可以在这里查看 <https://github.com/simonw/sqlite-utils/commit/b491f22d817836829965516983a3f4c3c72c05fc>`__::

    # 更新 changelog
    git commit -m " Release 3.29

    Refs #423, #458, #467, #469, #470, #471, #472, #475" -a
    git push

在提交信息中引用本次发布涉及的 issue，可以确保发布名称出现在这些 issue 页面上，例如 `这里 <https://github.com/simonw/sqlite-utils/issues/458#ref-commit-b491f22>`__。

可以把发布说明或 GitHub "自上次发布以来的变更" 页面中的文本复制粘贴到 `Extract issue numbers from pasted text <https://observablehq.com/@simonw/extract-issue-numbers-from-pasted-text>`__ 工具中，生成某次发布对应的 issue 引用列表。

要为发布创建 tag，请在 GitHub 上创建一个与新版本号相同的 `新 release <https://github.com/simonw/sqlite-utils/releases/new>`__。可以把渲染后的 HTML 复制粘贴到 `Paste to Markdown 工具 <https://euangoddard.github.io/clipboard2markdown/>`__ 中，把发布说明转换为 Markdown。
