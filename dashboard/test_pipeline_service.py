"""pipeline_service 模块本地测试脚本。"""

from __future__ import annotations

import time
from pathlib import Path

import pandas as pd

from db_manager import fetch_recent_records
from pipeline_service import import_and_analyze_csv


TEST_DB_PATH = Path(__file__).resolve().parent / "test_pipeline.db"
TEST_CSV_PATH = Path(__file__).resolve().parent / "test_pipeline_input.csv"


def prepare_csv() -> None:
    dataframe = pd.DataFrame(
        [
            {"关键词": "高校回应", "发布者": "账号A", "正文内容": "学校回应公开透明，不少网友表示支持。", "发布时间": "2026-05-21 08:00", "点赞数": 18, "评论数": 2, "转发数": 1, "微博URL": "https://weibo.com/a"},
            {"关键词": "处理争议", "发布者": "账号B", "正文内容": "处理方式太敷衍，引发更多质疑。", "发布时间": "2026-05-21 09:10", "点赞数": 30, "评论数": 6, "转发数": 2, "微博URL": "https://weibo.com/b"},
            {"关键词": "后续进展", "发布者": "账号C", "正文内容": "更多细节仍待进一步通报。", "发布时间": "2026-05-21 10:20", "点赞数": 5, "评论数": 1, "转发数": 0, "微博URL": "https://weibo.com/c"},
        ]
    )
    dataframe.to_csv(TEST_CSV_PATH, index=False, encoding="utf-8-sig")


def cleanup() -> None:
    if TEST_DB_PATH.exists():
        for _ in range(5):
            try:
                TEST_DB_PATH.unlink()
                break
            except PermissionError:
                time.sleep(0.2)
    if TEST_CSV_PATH.exists():
        TEST_CSV_PATH.unlink()


def run_pipeline_test() -> None:
    print("=== pipeline_service 测试开始 ===")
    cleanup()
    prepare_csv()

    result = import_and_analyze_csv(TEST_CSV_PATH, db_path=TEST_DB_PATH, clear_existing=True)
    print("流水线执行结果:", result)
    print("数据库最新记录:", fetch_recent_records(TEST_DB_PATH, limit=5))

    try:
        import_and_analyze_csv(Path("not_exists.csv"), db_path=TEST_DB_PATH)
    except Exception as exc:
        print("不存在文件测试捕获到预期异常:", exc)

    cleanup()
    print("=== pipeline_service 测试结束 ===")


if __name__ == "__main__":
    run_pipeline_test()
