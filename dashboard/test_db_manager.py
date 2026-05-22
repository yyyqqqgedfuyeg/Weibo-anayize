"""db_manager 模块本地测试脚本。"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from db_manager import TABLE_NAME, fetch_recent_records, get_connection, initialize_database, insert_dataframe


TEST_DB_PATH = Path(__file__).resolve().parent / "test_weibo_data.db"


def reset_test_db() -> None:
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()
    initialize_database(TEST_DB_PATH)


def print_table_snapshot() -> None:
    with get_connection(TEST_DB_PATH) as connection:
        rows = connection.execute(
            f"""
            SELECT id, author, text, created_at, sentiment_label, topic, likes, comments, reposts, url, crawl_keyword
            FROM {TABLE_NAME}
            ORDER BY id
            """
        ).fetchall()
    print("当前数据库记录:")
    for row in rows:
        print(dict(row))


def run_db_manager_test() -> None:
    print("=== db_manager 测试开始 ===")
    reset_test_db()

    mock_df = pd.DataFrame(
        [
            {
                "正文内容": "学校回应速度明显加快，舆论有所缓和。",
                "发布时间": "2026-05-20 08:15",
                "情感标签": "正向",
                "关键词": "高校回应",
                "点赞数": "120",
                "发布者": "校园观察",
                "评论数": "20",
                "转发数": "9",
                "微博URL": "https://weibo.com/demo/1",
            },
            {
                "正文内容": "这个处理方式太敷衍，很多问题没有解释清楚。",
                "发布时间": "2026-05-20 10:30",
                "情感标签": "负向",
                "关键词": "处理争议",
                "点赞数": "not_a_number",
                "发布者": "热搜搬运号",
                "评论数": None,
                "转发数": -3,
                "微博URL": "https://weibo.com/demo/2",
            },
            {
                "正文内容": None,
                "发布时间": "2026-05-20 11:00",
                "情感标签": "中性",
                "关键词": "空文本",
                "点赞数": 12,
            },
            {
                "正文内容": "事件还需要更多公开信息支持判断。",
                "发布时间": "bad-date",
                "情感标签": "",
                "关键词": "",
                "点赞数": -9,
                "微博URL": "https://weibo.com/demo/4",
            },
        ]
    )

    result = insert_dataframe(mock_df, db_path=TEST_DB_PATH)
    print("入库结果:", result)
    print_table_snapshot()
    print("最近记录:", fetch_recent_records(TEST_DB_PATH, limit=2))

    duplicate_result = insert_dataframe(mock_df.iloc[:1], db_path=TEST_DB_PATH)
    print("重复数据入库结果:", duplicate_result)

    empty_df = pd.DataFrame(columns=["正文内容", "发布时间", "情感标签", "关键词", "点赞数"])
    empty_result = insert_dataframe(empty_df, db_path=TEST_DB_PATH)
    print("空 DataFrame 入库结果:", empty_result)

    bad_df = pd.DataFrame([{"正文内容": "缺失必要列"}])
    try:
        insert_dataframe(bad_df, db_path=TEST_DB_PATH)
    except Exception as exc:
        print("缺失列测试捕获到预期异常:", exc)

    print("=== db_manager 测试结束 ===")


if __name__ == "__main__":
    run_db_manager_test()
