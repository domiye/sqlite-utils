"""
sqlite-utils Python API 基础案例：增、删、改、查。

运行方式（在仓库根目录）：
    uv run python demo/python_basic.py
"""

from pathlib import Path

from sqlite_utils import Database
from sqlite_utils.db import NotFoundError

DB_PATH = Path(__file__).parent / "basic.db"


def title(text):
    print(f"\n==== {text} ====")


def main():
    DB_PATH.unlink(missing_ok=True)
    db = Database(DB_PATH)

    title("1. 插入单行：表不存在时会根据数据自动建表")
    db["employees"].insert(
        {"id": 1, "name": "张伟", "department": "研发部", "salary": 18000.0},
        pk="id",
    )
    print(db["employees"].schema)

    title("2. 批量插入：insert_all 接受任意可迭代对象，按批次写入")
    db["employees"].insert_all(
        [
            {"id": 2, "name": "王芳", "department": "市场部", "salary": 15000.0},
            {"id": 3, "name": "李娜", "department": "研发部", "salary": 21000.0},
            {"id": 4, "name": "刘洋", "department": "财务部", "salary": 13000.0},
            {"id": 5, "name": "陈静", "department": "研发部", "salary": 16500.0},
        ]
    )
    print("当前行数：", db["employees"].count)

    title("3. 新数据带有未知列时，用 alter=True 自动加列")
    db["employees"].insert(
        {
            "id": 6,
            "name": "杨帆",
            "department": "市场部",
            "salary": 14000.0,
            "city": "上海",
        },
        alter=True,
    )
    print("列：", [column.name for column in db["employees"].columns])

    title("4. 按主键获取一行，不存在时抛出 NotFoundError")
    print(db["employees"].get(3))
    try:
        db["employees"].get(999)
    except NotFoundError:
        print("id=999 不存在")

    title("5. 条件查询：rows_where 支持参数、排序和指定返回列")
    for row in db["employees"].rows_where(
        "department = ? and salary > ?",
        ["研发部", 16000],
        order_by="salary desc",
        select="name, salary",
    ):
        print(row)

    title("6. 任意 SQL 查询：db.query 以字典形式逐行返回结果")
    sql = """
        select department as 部门, count(*) as 人数, avg(salary) as 平均薪资
        from employees group by department order by 人数 desc
    """
    for row in db.query(sql):
        print(row)

    title("7. 更新：update 按主键修改指定字段")
    db["employees"].update(4, {"salary": 14500.0, "city": "北京"})
    print(db["employees"].get(4))

    title("8. upsert：主键存在则更新，不存在则插入")
    db["employees"].upsert_all(
        [
            {"id": 2, "salary": 16000.0},
            {"id": 7, "name": "赵磊", "department": "研发部", "salary": 19000.0},
        ],
        pk="id",
    )
    for row in db["employees"].rows_where("id in (2, 7)", select="id, name, salary"):
        print(row)

    title("9. lookup：按值查找一行，不存在就创建，返回其主键（适合维护字典表）")
    for name in ["研发部", "市场部", "研发部"]:
        print(name, "->", db["departments"].lookup({"name": name}))
    print(list(db["departments"].rows))

    title("10. 删除：delete 按主键删除，delete_where 按条件删除")
    db["employees"].delete(6)
    db["employees"].delete_where("salary < ?", [15000])
    print("剩余员工：", [row["name"] for row in db["employees"].rows])

    title("11. 事务：with db.atomic() 中出错会整体回滚")
    try:
        with db.atomic():
            db["employees"].update(1, {"salary": 0})
            raise RuntimeError("模拟业务异常")
    except RuntimeError as ex:
        print("捕获异常：", ex)
    print("张伟的薪资未被修改：", db["employees"].get(1)["salary"])

    title("12. 查看数据库信息")
    print("表：", db.table_names())
    print("各表行数：", {name: db[name].count for name in db.table_names()})

    print(f"\n完成，数据库文件：{DB_PATH}")


if __name__ == "__main__":
    main()
