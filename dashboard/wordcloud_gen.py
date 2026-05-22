"""词云生成模块。"""

from __future__ import annotations

import base64
import io
from pathlib import Path
from typing import Iterable, List, Sequence

import jieba
from PIL import Image, ImageDraw, ImageFont
from wordcloud import WordCloud

from db_manager import DEFAULT_DB_PATH, TABLE_NAME, get_connection


BASE_DIR = Path(__file__).resolve().parent
STOPWORDS_PATH = BASE_DIR / "stopwords.txt"


def load_stopwords(stopwords_path: str | Path = STOPWORDS_PATH) -> set[str]:
    """加载停用词，缺文件时退回到内置最小集合。"""
    fallback_words = {"的", "了", "是", "在", "和", "也", "就", "都", "而", "及", "与", "着", "或", "一个"}
    path = Path(stopwords_path)
    if not path.exists():
        return fallback_words

    words = {
        line.strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    }
    return words or fallback_words


def resolve_font_path() -> str | None:
    """为中文词云选择字体。"""
    candidate_paths = [
        Path("C:/Windows/Fonts/msyh.ttc"),
        Path("C:/Windows/Fonts/simhei.ttf"),
        Path("C:/Windows/Fonts/simsun.ttc"),
    ]
    for path in candidate_paths:
        if path.exists():
            return str(path)
    return None


def fetch_texts(
    db_path: str | Path = DEFAULT_DB_PATH,
    sentiment_label: str | None = None,
    topic: str | None = None,
) -> List[str]:
    """按条件从数据库读取文本。"""
    sql = f"SELECT text FROM {TABLE_NAME} WHERE 1=1"
    params: List[str] = []
    if sentiment_label:
        sql += " AND sentiment_label = ?"
        params.append(sentiment_label)
    if topic:
        sql += " AND topic = ?"
        params.append(topic)

    with get_connection(db_path) as connection:
        rows = connection.execute(sql, params).fetchall()
    return [row["text"] for row in rows if row["text"]]


def tokenize_texts(texts: Sequence[str], stopwords: set[str] | None = None) -> List[str]:
    """中文分词并过滤停用词、单字符和空白。"""
    stopwords = stopwords or load_stopwords()
    tokens: List[str] = []
    for text in texts:
        for token in jieba.cut(text):
            word = token.strip()
            if not word or word in stopwords or len(word) <= 1:
                continue
            tokens.append(word)
    return tokens


def image_to_base64(image: Image.Image) -> str:
    """将 PIL 图片转为 base64 data URL。"""
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    base64_text = base64.b64encode(buffer.getvalue()).decode("utf-8")
    return f"data:image/png;base64,{base64_text}"


def create_placeholder_base64(message: str = "暂无词云数据") -> str:
    """空数据时生成占位图，避免前端展示断裂。"""
    image = Image.new("RGB", (900, 500), color="#0f172a")
    draw = ImageDraw.Draw(image)
    font_path = resolve_font_path()
    font = ImageFont.truetype(font_path, 32) if font_path else ImageFont.load_default()
    text_box = draw.textbbox((0, 0), message, font=font)
    width = text_box[2] - text_box[0]
    height = text_box[3] - text_box[1]
    draw.text(((900 - width) / 2, (500 - height) / 2), message, fill="#cbd5f5", font=font)
    return image_to_base64(image)


def generate_wordcloud_base64(
    db_path: str | Path = DEFAULT_DB_PATH,
    sentiment_label: str | None = None,
    topic: str | None = None,
    width: int = 900,
    height: int = 500,
    background_color: str = "#08111f",
) -> str:
    """读取数据库文本并生成 Base64 词云。"""
    texts = fetch_texts(db_path=db_path, sentiment_label=sentiment_label, topic=topic)
    tokens = tokenize_texts(texts)
    if not tokens:
        return create_placeholder_base64()

    font_path = resolve_font_path()
    cloud = WordCloud(
        width=width,
        height=height,
        background_color=background_color,
        font_path=font_path,
        collocations=False,
        max_words=120,
    )
    image = cloud.generate(" ".join(tokens)).to_image()
    return image_to_base64(image)

