"""
数据库迁移示例：为图书馆数据库新增“读者”表。

命令行中使用：
    sqlite-utils migrate demo/library.db demo/migrations.py
    sqlite-utils migrate demo/library.db demo/migrations.py --list

Python 中使用：
    from sqlite_utils import Database
    from migrations import migrations
    migrations.apply(Database("library.db"))

每次成功应用的迁移都会记录在 _sqlite_migrations 表中，
因此重复执行只会应用尚未执行过的迁移。
"""

from sqlite_utils import Migrations

migrations = Migrations("library_demo")


@migrations()
def create_readers(db):
    db["readers"].create(
        {"name": str, "phone": str, "joined_at": str},
        pk="name",
    )


@migrations()
def add_reader_level(db):
    db["readers"].add_column("level", str, not_null_default="普通")


@migrations()
def import_readers_from_borrow_log(db):
    if "borrow_log" not in db.table_names():
        return
    readers = db.query("select distinct reader as name from borrow_log")
    db["readers"].insert_all(readers, ignore=True)
