"""analysis_engine 模块本地测试脚本。"""

from __future__ import annotations

import pandas as pd

from analysis_engine import analyze_dataframe, score_sentiment


def run_analysis_test() -> None:
    print("=== analysis_engine 测试开始 ===")

    sample_texts = [
        "学校公开回应后，很多人表示支持和认可。",
        "这个处理方式太敷衍，引发很多质疑和不满。",
        "目前信息有限，大家还在等待更多通报。",
    ]
    for text in sample_texts:
        print(f"文本: {text}")
        print("情感判定:", score_sentiment(text))

    mock_df = pd.DataFrame(
        [
            {"正文内容": "学校公开回应后，很多人表示支持和认可。", "发布时间": "2026-05-21 08:00", "点赞数": 22, "关键词": "高校回应"},
            {"正文内容": "这个处理方式太敷衍，引发很多质疑和不满。", "发布时间": "2026-05-21 09:00", "点赞数": 13, "关键词": "处理争议"},
            {"正文内容": "目前信息有限，大家还在等待更多通报。", "发布时间": "2026-05-21 10:00", "点赞数": 8, "关键词": "通报进展"},
            {"正文内容": "", "发布时间": "2026-05-21 11:00", "点赞数": 0, "关键词": "空文本"},
        ]
    )
    analyzed = analyze_dataframe(mock_df, default_keyword="默认主题", source_file="mock.csv")
    print(analyzed[["正文内容", "sentiment_label", "topic", "analysis_method", "source_file"]].to_dict(orient="records"))

    empty_df = pd.DataFrame(columns=["正文内容", "发布时间", "点赞数"])
    empty_result = analyze_dataframe(empty_df, default_keyword="空数据")
    print("空 DataFrame 结果列:", empty_result.columns.tolist())
    print("=== analysis_engine 测试结束 ===")


if __name__ == "__main__":
    run_analysis_test()
