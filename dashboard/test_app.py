"""Flask API 本地测试脚本。"""

from __future__ import annotations

import io
from pathlib import Path

import pandas as pd

from app import create_app
from analysis_engine import analyze_dataframe
from db_manager import initialize_database, insert_dataframe


TEST_DB_PATH = Path(__file__).resolve().parent / "test_app.db"


def reset_test_db() -> None:
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()
    initialize_database(TEST_DB_PATH)


def seed_data() -> None:
    mock_df = pd.DataFrame(
        [
            {"text": "学校说明发布后，部分质疑开始缓和。", "created_at": "2026-05-20 08:00", "sentiment_label": "正向", "topic": "官方回应", "likes": 80, "author": "账号A", "comments": 5, "reposts": 2, "url": "https://weibo.com/a"},
            {"text": "仍有不少网友认为处理依据不充分。", "created_at": "2026-05-20 08:30", "sentiment_label": "负向", "topic": "处理争议", "likes": 120, "author": "账号B", "comments": 10, "reposts": 6, "url": "https://weibo.com/b"},
            {"text": "大家继续等待更多细节公开。", "created_at": "2026-05-21 09:00", "sentiment_label": "中性", "topic": "后续进展", "likes": 30, "author": "账号C", "comments": 2, "reposts": 0, "url": "https://weibo.com/c"},
            {"text": "这条时间格式无效，但不该影响接口稳定性。", "created_at": "invalid-date", "sentiment_label": "中性", "topic": "异常样本", "likes": 3, "author": "账号D", "comments": 1, "reposts": 0, "url": "https://weibo.com/d"},
        ]
    )
    insert_dataframe(mock_df, db_path=TEST_DB_PATH)


def run_api_test() -> None:
    print("=== app API 测试开始 ===")

    reset_test_db()
    empty_app = create_app(db_path=TEST_DB_PATH)
    empty_client = empty_app.test_client()
    print("空库 /api/bootstrap:", empty_client.get("/api/bootstrap").get_json())
    print("空库 /api/records:", empty_client.get("/api/records").get_json())
    print("空库 /api/wordcloud 返回长度:", len(empty_client.get("/api/wordcloud").get_json()["data"]["image_base64"]))

    reset_test_db()
    seed_data()
    app = create_app(db_path=TEST_DB_PATH)
    client = app.test_client()

    print("有数据 /api/summary:", client.get("/api/summary").get_json())
    print("有数据 /api/trend?granularity=day:", client.get("/api/trend?granularity=day").get_json())
    print("有数据 /api/records?limit=2:", client.get("/api/records?limit=2").get_json())

    upload_df = pd.DataFrame(
        [
            {"关键词": "高校回应", "发布者": "上传账号", "正文内容": "公开回应后，网友支持明显增加。", "发布时间": "2026-05-22 08:00", "点赞数": 40, "评论数": 5, "转发数": 1, "微博URL": "https://weibo.com/upload1"},
            {"关键词": "处理争议", "发布者": "上传账号2", "正文内容": "处理方式仍然引发部分不满。", "发布时间": "2026-05-22 09:00", "点赞数": 15, "评论数": 4, "转发数": 0, "微博URL": "https://weibo.com/upload2"},
        ]
    )
    csv_bytes = upload_df.to_csv(index=False).encode("utf-8-sig")
    upload_response = client.post(
        "/api/pipeline/upload-csv",
        data={"file": (io.BytesIO(csv_bytes), "upload.csv"), "clear_existing": "false"},
        content_type="multipart/form-data",
    )
    print("上传 CSV /api/pipeline/upload-csv:", upload_response.get_json())

    failed_crawl_response = client.post(
        "/api/pipeline/run",
        json={"keyword": "", "pages": 1, "cookie": "", "clear_existing": False},
    )
    print("缺少关键词 /api/pipeline/run:", failed_crawl_response.get_json())
    print("=== app API 测试结束 ===")


if __name__ == "__main__":
    run_api_test()
