"""wordcloud_gen 模块本地测试脚本。"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from db_manager import initialize_database, insert_dataframe
from wordcloud_gen import generate_wordcloud_base64, tokenize_texts


TEST_DB_PATH = Path(__file__).resolve().parent / "test_wordcloud.db"


def reset_test_db() -> None:
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()
    initialize_database(TEST_DB_PATH)


def run_wordcloud_test() -> None:
    print("=== wordcloud_gen 测试开始 ===")
    reset_test_db()

    mock_df = pd.DataFrame(
        [
            {"text": "武汉大学 图书馆 事件 引发 热议 舆论 讨论", "created_at": "2026-05-20 08:00", "sentiment_label": "中性", "topic": "图书馆事件", "likes": 10},
            {"text": "学校 回应 公开 透明 处理 节奏 更快", "created_at": "2026-05-20 09:00", "sentiment_label": "正向", "topic": "高校回应", "likes": 18},
            {"text": "舆情 反复 发酵 争议 仍然 很大", "created_at": "2026-05-20 10:00", "sentiment_label": "负向", "topic": "处理争议", "likes": 20},
        ]
    )
    insert_dataframe(mock_df, db_path=TEST_DB_PATH)

    tokens = tokenize_texts(mock_df["text"].tolist())
    print("分词结果前 15 项:", tokens[:15])

    image_base64 = generate_wordcloud_base64(db_path=TEST_DB_PATH)
    print("全量词云 Base64 前缀:", image_base64[:40])
    print("全量词云 Base64 长度:", len(image_base64))

    positive_image = generate_wordcloud_base64(db_path=TEST_DB_PATH, sentiment_label="正向")
    print("正向词云 Base64 长度:", len(positive_image))

    empty_image = generate_wordcloud_base64(db_path=TEST_DB_PATH, topic="不存在的主题")
    print("无匹配主题占位图 Base64 前缀:", empty_image[:40])
    print("=== wordcloud_gen 测试结束 ===")


if __name__ == "__main__":
    run_wordcloud_test()
