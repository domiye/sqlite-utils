#!/usr/bin/env bash
# sqlite-utils 命令行使用案例：用一个小型“图书馆”数据库演示常用命令。
#
# 运行方式（在仓库根目录）：
#   uv run bash demo/cli_demo.sh
# 或者在已安装 sqlite-utils 的环境中：
#   bash demo/cli_demo.sh
set -euo pipefail

cd "$(dirname "$0")"
DB=library.db
rm -f "$DB"

step() {
    echo
    echo "==== $1 ===="
}

step "1. 从 CSV 导入图书数据（默认自动识别数字列的类型，并以 id 为主键）"
sqlite-utils insert "$DB" books data/books.csv --csv --pk id

step "2. 查看数据库中的表、行数和表结构"
sqlite-utils tables "$DB" --counts -t
sqlite-utils schema "$DB" books

step "3. 以表格形式查看前 3 行"
sqlite-utils rows "$DB" books -c id -c 书名 -c 作者 -c 价格 --limit 3 -t

step "4. 执行 SQL 查询：按分类统计图书数量和平均价格（中文列名需要用双引号包裹）"
sqlite-utils "$DB" '
    select "分类", count(*) as 数量, round(avg("价格"), 2) as 平均价格
    from books group by "分类" order by 数量 desc' -t

step "5. 使用命名参数查询，避免 SQL 注入"
sqlite-utils "$DB" 'select "书名", "年份" from books where "作者" = :author' \
    -p author 刘慈欣 -t

step "6. 导入 JSON 数组（作者），列表类型的 tags 列会以 JSON 形式保存"
sqlite-utils insert "$DB" authors data/authors.json --pk name
sqlite-utils "$DB" "select name, tags from authors" --json-cols

step "7. 用 SQLite 的 json_each 展开 JSON 列：统计每个标签对应的作者"
sqlite-utils "$DB" "
    select value as 标签, group_concat(name, '、') as 作者
    from authors, json_each(authors.tags)
    group by value" -t

step "8. 导入换行分隔的 JSON（借阅记录），并添加外键"
sqlite-utils insert "$DB" borrow_log data/borrow_log.jsonl --nl
sqlite-utils add-foreign-key "$DB" borrow_log book_id books id
sqlite-utils "$DB" '
    select b."书名", l.reader as 读者, l.borrowed_at as 借出日期
    from borrow_log l join books b on b.id = l.book_id
    where l.returned_at is null' -t

step "9. upsert：存在则更新、不存在则插入（调整《三体》价格并新增一本书）"
echo '[
  {"id": 1, "价格": 25.5},
  {"id": 11, "书名": "流浪地球", "作者": "刘慈欣", "出版社": "中国华侨出版社", "年份": 2008, "价格": 29.8, "分类": "科幻", "简介": "太阳即将膨胀，人类推动地球离开太阳系"}
]' | sqlite-utils upsert "$DB" books - --pk id
sqlite-utils "$DB" 'select id, "书名", "价格" from books where id in (1, 11)' -t

step "10. 把重复的“出版社”文本抽取到单独的 publishers 表，原表改为外键引用"
sqlite-utils extract "$DB" books 出版社 --table publishers --fk-column publisher_id
sqlite-utils rows "$DB" publishers -t
sqlite-utils schema "$DB" books

step "11. transform：重命名列并调整列顺序（会安全地重建表）"
sqlite-utils transform "$DB" books --rename 简介 summary -o id -o 书名 -o 作者
sqlite-utils "$DB" "select * from books limit 2" -t

step "12. convert：用 Python 表达式生成新列（书名长度）"
sqlite-utils convert "$DB" books 书名 'len(value)' --output 书名长度 --output-type integer
sqlite-utils "$DB" 'select "书名", "书名长度" from books order by "书名长度" desc limit 3' -t

step "13. 创建索引，并查看列的取值分布"
sqlite-utils create-index "$DB" books 作者
sqlite-utils indexes "$DB" -t
sqlite-utils analyze-tables "$DB" books -c 分类

step "14. 中文全文搜索：使用 trigram 分词器（关键词至少 3 个字）"
# 默认的 unicode61 分词器按空格和标点切词，中文句子会被当成一个整词，
# 因此中文内容推荐使用 SQLite 3.34+ 自带的 trigram 分词器。
sqlite-utils enable-fts "$DB" books 书名 summary --tokenize trigram --create-triggers
sqlite-utils search "$DB" books 面壁计划 -c 书名 -c summary -t
sqlite-utils search "$DB" books 宇宙史 -c 书名 -t

step "15. 创建视图，像查询普通表一样使用它"
sqlite-utils create-view "$DB" sci_fi "select id, 书名, 作者, 价格 from books where 分类 = '科幻'"
sqlite-utils rows "$DB" sci_fi -t

step "16. 无需建库：直接对 CSV 文件执行 SQL（memory 命令）"
sqlite-utils memory data/books.csv '
    select "作者", count(*) as 作品数 from books group by "作者" order by 作品数 desc' -t

step "17. 应用数据库迁移（迁移定义见 demo/migrations.py），重复执行是安全的"
sqlite-utils migrate "$DB" migrations.py
sqlite-utils migrate "$DB" migrations.py
sqlite-utils migrate "$DB" migrations.py --list
sqlite-utils schema "$DB" readers

step "18. 导出为 CSV"
sqlite-utils rows "$DB" sci_fi --csv

echo
echo "全部完成，生成的数据库文件：demo/$DB"
