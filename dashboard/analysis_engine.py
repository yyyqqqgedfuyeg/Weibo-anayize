"""微博文本分析模块。"""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

import jieba
import jieba.analyse
import pandas as pd

from db_manager import COLUMN_ALIASES, PLACEHOLDER_VALUES, normalize_text


POSITIVE_WORDS = {
    "支持", "理性", "透明", "公开", "正面", "满意", "改善", "平和", "积极", "清楚", "顺利", "稳妥", "合理",
    "点赞", "认可", "客观", "负责", "专业", "冷静", "缓和", "进展", "妥善",
}
NEGATIVE_WORDS = {
    "质疑", "愤怒", "失望", "敷衍", "争议", "不满", "糟糕", "严重", "离谱", "失实", "偏颇", "问题", "谣言",
    "攻击", "偏激", "不公", "拖延", "混乱", "担忧", "愤懑", "反感", "过分", "不端",
}
NEGATIONS = {"不", "没", "没有", "无", "并非", "未"}
SENTIMENT_MAP = {
    "positive": "正向",
    "negative": "负向",
    "neutral": "中性",
    "pos": "正向",
    "neg": "负向",
    "neu": "中性",
    "正向": "正向",
    "负向": "负向",
    "中性": "中性",
}


def normalize_sentiment_label(value: object) -> str:
    """统一情感标签表达。"""
    text = normalize_text(value).lower()
    if not text or text in PLACEHOLDER_VALUES:
        return ""
    return SENTIMENT_MAP.get(text, "")


def score_sentiment(text: str) -> str:
    """基于词典的轻量情感分类。"""
    tokens = [token.strip() for token in jieba.cut(text) if token.strip()]
    positive_score = 0
    negative_score = 0

    for index, token in enumerate(tokens):
        previous = tokens[index - 1] if index > 0 else ""
        negated = previous in NEGATIONS
        if token in POSITIVE_WORDS:
            negative_score += 1 if negated else 0
            positive_score += 0 if negated else 1
        if token in NEGATIVE_WORDS:
            positive_score += 1 if negated else 0
            negative_score += 0 if negated else 1

    if positive_score == negative_score:
        return "中性"
    return "正向" if positive_score > negative_score else "负向"


def extract_topic(text: str, existing_topic: object = "", fallback_keyword: str = "") -> str:
    """提取微博主题。"""
    normalized_topic = normalize_text(existing_topic)
    if normalized_topic and normalized_topic.lower() not in PLACEHOLDER_VALUES:
        return normalized_topic

    keywords = jieba.analyse.extract_tags(text, topK=3)
    if keywords:
        return " / ".join(keywords[:2]) if len(keywords) > 1 else keywords[0]
    return fallback_keyword or "综合舆情"


def analyze_dataframe(dataframe: pd.DataFrame, default_keyword: str = "", source_file: str = "") -> pd.DataFrame:
    """为 DataFrame 补齐情感、主题和来源信息。"""
    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError("dataframe 参数必须是 pandas.DataFrame")

    if dataframe.empty:
        result = dataframe.copy()
        if "analysis_method" not in result.columns:
            result["analysis_method"] = []
        if "source_file" not in result.columns:
            result["source_file"] = []
        return result

    result = dataframe.copy()
    text_column = next((name for name in COLUMN_ALIASES["text"] if name in result.columns), None)
    if text_column is None:
        raise ValueError("分析前缺少正文内容列")

    sentiment_column = next((name for name in COLUMN_ALIASES["sentiment_label"] if name in result.columns), None)
    topic_column = next((name for name in COLUMN_ALIASES["topic"] if name in result.columns), None)
    keyword_column = next((name for name in COLUMN_ALIASES["crawl_keyword"] if name in result.columns), None)

    sentiments = []
    topics = []
    for _, row in result.iterrows():
        text = normalize_text(row[text_column])
        existing_sentiment = normalize_sentiment_label(row[sentiment_column]) if sentiment_column else ""
        crawl_keyword = normalize_text(row[keyword_column]) if keyword_column else default_keyword
        sentiments.append(existing_sentiment or score_sentiment(text))
        topics.append(extract_topic(text, row[topic_column] if topic_column else "", fallback_keyword=crawl_keyword))

    result["sentiment_label"] = sentiments
    result["topic"] = topics
    result["analysis_method"] = "lexicon+jieba"
    result["source_file"] = source_file
    if default_keyword and "crawl_keyword" not in result.columns:
        result["crawl_keyword"] = default_keyword
    return result
