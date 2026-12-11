.. _reference:

==========
 API 参考
==========

.. note::

   本页内容由 Sphinx 的 autodoc 根据源代码中的英文 docstring 自动生成，
   类和函数的详细说明请查看英文版文档或 ``sqlite_utils`` 源代码。
   中文的用法讲解请参阅 Python API 中文文档（``python-api-cn.rst``）。

.. contents:: :local:
   :class: this-will-duplicate-information-and-it-is-still-useful-here

.. _reference_db_database:

sqlite_utils.db.Database
========================

数据库连接的封装类，是使用本库的入口。

.. autoclass:: sqlite_utils.db.Database
    :members:
    :undoc-members:
    :special-members: __getitem__
    :exclude-members: use_counts_table, execute_returning_dicts, resolve_foreign_keys

.. _reference_db_queryable:

sqlite_utils.db.Queryable
=========================

:ref:`Table <reference_db_table>` 和 :ref:`View <reference_db_view>` 都是 ``Queryable`` 的子类，提供以下方法：

.. autoclass:: sqlite_utils.db.Queryable
    :members:
    :undoc-members:
    :exclude-members: execute_count

.. _reference_db_table:

sqlite_utils.db.Table
=====================

表示数据库中的一张表。

.. autoclass:: sqlite_utils.db.Table
    :members:
    :undoc-members:
    :show-inheritance:
    :exclude-members: guess_foreign_column, value_or_default, build_insert_queries_and_params, insert_chunk, add_missing_columns

.. _reference_db_view:

sqlite_utils.db.View
====================

表示数据库中的一个视图。

.. autoclass:: sqlite_utils.db.View
    :members:
    :undoc-members:
    :show-inheritance:

.. _reference_db_other:

其他
====

.. _reference_db_other_column:

sqlite_utils.db.Column
----------------------

描述表中一列的基本信息。

.. autoclass:: sqlite_utils.db.Column

.. _reference_db_other_column_details:

sqlite_utils.db.ColumnDetails
-----------------------------

描述某一列的统计分析结果（由 ``table.analyze_column()`` 返回）。

.. autoclass:: sqlite_utils.db.ColumnDetails

.. _reference_db_other_foreign_key:

sqlite_utils.db.ForeignKey
--------------------------

描述一个外键关系。

.. autoclass:: sqlite_utils.db.ForeignKey

sqlite_utils.utils
==================

.. _reference_utils_hash_record:

sqlite_utils.utils.hash_record
------------------------------

计算一条记录的哈希值，可用作主键。

.. autofunction:: sqlite_utils.utils.hash_record

.. _reference_utils_rows_from_file:

sqlite_utils.utils.rows_from_file
---------------------------------

从 CSV、TSV、JSON 或 nl-JSON 文件中读取行。

.. autofunction:: sqlite_utils.utils.rows_from_file

.. _reference_utils_typetracker:

sqlite_utils.utils.TypeTracker
------------------------------

在遍历数据时跟踪并推断每一列的类型。

.. autoclass:: sqlite_utils.utils.TypeTracker
   :members: wrap, types

.. _reference_utils_chunks:

sqlite_utils.utils.chunks
-------------------------

把可迭代对象按指定大小切分成块。

.. autofunction:: sqlite_utils.utils.chunks

.. _reference_utils_flatten:

sqlite_utils.utils.flatten
--------------------------

把嵌套的字典展平为单层字典。

.. autofunction:: sqlite_utils.utils.flatten
