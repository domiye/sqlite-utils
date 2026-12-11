"""
sqlite-utils Python API 进阶案例：
读取文件、表结构转换、抽取字典表、外键、视图、中文全文搜索、
自定义 SQL 函数、批量转换列值以及数据库迁移。

运行方式（在仓库根目录）：
    uv run python demo/python_advanced.py
"""

import sys
from pathlib import Path

from sqlite_utils import Database
from sqlite_utils.utils import Format, rows_from_file

DEMO_DIR = Path(__file__).parent
DATA_DIR = DEMO_DIR / "data"
DB_PATH = DEMO_DIR / "advanced.db"

sys.path.insert(0, str(DEMO_DIR))
from migrations import migrations  # noqa: E402


def title(text):
    print(f"\n==== {text} ====")


def main():
    DB_PATH.unlink(missing_ok=True)
    db = Database(DB_PATH)

    title("1. rows_from_file：自动识别 CSV/TSV/JSON 格式并逐行读取")
    with open(DATA_DIR / "books.csv", "rb") as fp:
        rows, file_format = rows_from_file(fp)
        print("识别到的格式：", file_format.name)
        db["books"].insert_all(rows, pk="id")
    print(db["books"].schema)

    title("2. transform：把中文列名改为英文，并修正 CSV 导入后的文本类型")
    db["books"].transform(
        rename={
            "书名": "title",
            "作者": "author",
            "出版社": "publisher",
            "年份": "year",
            "价格": "price",
            "分类": "category",
            "简介": "summary",
        },
        types={"id": int, "年份": int, "价格": float},
    )
    print(db["books"].schema)

    title("3. extract：把重复的作者名抽取到 authors 表，books 中改为外键 author_id")
    db["books"].extract(
        "author", table="authors", fk_column="author_id", rename={"author": "name"}
    )
    print(db["books"].schema)
    print(list(db["authors"].rows))

    title(
        "4. 用 JSON 中的作者详情补充 authors 表（lookup 按 name 找到主键，再 update 并自动加列）"
    )
    with open(DATA_DIR / "authors.json", "rb") as fp:
        authors, _ = rows_from_file(fp)
        for author in authors:
            author_id = db["authors"].lookup({"name": author["name"]})
            db["authors"].update(
                author_id,
                {
                    "country": author["country"],
                    "born": author["born"],
                    "tags": author["tags"],
                },
                alter=True,
            )
    for row in db.query("select name, country, born, tags from authors"):
        print(row)

    title("5. 外键关联：导入借阅记录，并给 book_id 添加外键约束")
    with open(DATA_DIR / "borrow_log.jsonl", "rb") as fp:
        # 换行分隔的 JSON 以 { 开头，自动识别会误判为普通 JSON，因此显式指定格式
        logs, _ = rows_from_file(fp, format=Format.NL)
        db["borrow_log"].insert_all(logs, pk=None)
    db["borrow_log"].add_foreign_key("book_id", "books", "id")
    print(db["borrow_log"].foreign_keys)

    title("6. 视图：把多表关联查询保存为视图")
    db.create_view(
        "borrow_detail",
        """
        select l.reader, b.title, a.name as author, l.borrowed_at, l.returned_at
        from borrow_log l
        join books b on b.id = l.book_id
        join authors a on a.id = b.author_id
        """,
        replace=True,
    )
    for row in db["borrow_detail"].rows_where("returned_at is null"):
        print(row)

    title("7. 中文全文搜索：trigram 分词器支持中文子串匹配（关键词至少 3 个字）")
    db["books"].enable_fts(
        ["title", "summary"], tokenize="trigram", create_triggers=True
    )
    for keyword in ["面壁计划", "宇宙史", "科学革命"]:
        hits = [row["title"] for row in db["books"].search(keyword, columns=["title"])]
        print(f"搜索“{keyword}”：", hits)

    title("8. 新增数据会通过触发器自动进入全文索引")
    db["books"].insert(
        {
            "id": 11,
            "title": "流浪地球",
            "author_id": db["authors"].lookup({"name": "刘慈欣"}),
            "publisher": "中国华侨出版社",
            "year": 2008,
            "price": 29.8,
            "category": "科幻",
            "summary": "太阳即将膨胀，人类决定推动地球离开太阳系",
        },
    )
    print(
        "搜索“离开太阳系”：", [row["title"] for row in db["books"].search("离开太阳系")]
    )

    title("9. 注册自定义 SQL 函数，在查询中直接调用 Python 代码")

    @db.register_function(deterministic=True)
    def price_level(price):
        if price >= 50:
            return "高价"
        if price >= 25:
            return "中价"
        return "低价"

    for row in db.query(
        "select price_level(price) as 档位, count(*) as 数量 from books group by 档位"
    ):
        print(row)

    title("10. convert：批量转换列值，这里把价格从元换算为分并写入新列")
    db["books"].convert(
        "price",
        lambda value: int(round(value * 100)),
        output="price_cents",
        output_type=int,
    )
    for row in db["books"].rows_where(select="title, price, price_cents", limit=3):
        print(row)

    title("11. 数据库迁移：应用 demo/migrations.py 中定义的迁移，重复执行是安全的")
    migrations.apply(db)
    migrations.apply(db)
    print(db["readers"].schema)
    print(list(db["readers"].rows))
    print(
        list(
            db.query(
                "select migration_set, name, applied_at from _sqlite_migrations order by id"
            )
        )
    )

    title("12. 表结构概览")
    for name in db.table_names():
        if not name.startswith("books_fts"):
            print(f"{name}: {db[name].count} 行")

    print(f"\n完成，数据库文件：{DB_PATH}")


if __name__ == "__main__":
    main()
