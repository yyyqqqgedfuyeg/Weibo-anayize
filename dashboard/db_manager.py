"""SQLite 数据管理模块。"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Dict, List, Sequence

import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DB_PATH = BASE_DIR / "weibo_data.db"
TABLE_NAME = "public_opinion"

PLACEHOLDER_VALUES = {"", "未标注", "未分类", "未知", "nan", "none", "null"}

COLUMN_ALIASES = {
    "text": ["text", "正文内容", "微博内容", "content"],
    "created_at": ["created_at", "发布时间", "publish_time"],
    "sentiment_label": ["sentiment_label", "情感标签", "sentiment"],
    "topic": ["topic", "主题", "category"],
    "likes": ["likes", "点赞数", "like_count", "up_num"],
    "author": ["author", "发布者", "user_name", "screen_name"],
    "comments": ["comments", "评论数", "comment_count", "comments_count"],
    "reposts": ["reposts", "转发数", "repost_count", "reposts_count"],
    "url": ["url", "微博URL", "weibo_url"],
    "crawl_keyword": ["crawl_keyword", "爬取关键词", "keyword", "关键词"],
    "analysis_method": ["analysis_method", "分析方法"],
    "source_file": ["source_file", "来源文件"],
}

SCHEMA_COLUMNS = {
    "id": "INTEGER PRIMARY KEY AUTOINCREMENT",
    "text": "TEXT NOT NULL",
    "created_at": "TEXT",
    "sentiment_label": "TEXT NOT NULL DEFAULT '未标注'",
    "topic": "TEXT NOT NULL DEFAULT '未分类'",
    "likes": "INTEGER NOT NULL DEFAULT 0",
    "author": "TEXT DEFAULT ''",
    "comments": "INTEGER NOT NULL DEFAULT 0",
    "reposts": "INTEGER NOT NULL DEFAULT 0",
    "url": "TEXT DEFAULT ''",
    "crawl_keyword": "TEXT DEFAULT ''",
    "analysis_method": "TEXT DEFAULT ''",
    "source_file": "TEXT DEFAULT ''",
    "imported_at": "TEXT DEFAULT ''",
}

INSERT_COLUMNS = [
    "text",
    "created_at",
    "sentiment_label",
    "topic",
    "likes",
    "author",
    "comments",
    "reposts",
    "url",
    "crawl_keyword",
    "analysis_method",
    "source_file",
]


def get_connection(db_path: str | Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """创建 SQLite 连接。"""
    connection = sqlite3.connect(str(db_path))
    connection.row_factory = sqlite3.Row
    return connection


def create_table(connection: sqlite3.Connection) -> None:
    """创建主表并补齐缺失列。"""
    columns_sql = ",\n".join(f"{name} {definition}" for name, definition in SCHEMA_COLUMNS.items())
    connection.execute(f"CREATE TABLE IF NOT EXISTS {TABLE_NAME} ({columns_sql})")

    existing_columns = {
        row["name"]
        for row in connection.execute(f"PRAGMA table_info({TABLE_NAME})").fetchall()
    }
    for name, definition in SCHEMA_COLUMNS.items():
        if name not in existing_columns:
            connection.execute(f"ALTER TABLE {TABLE_NAME} ADD COLUMN {name} {definition}")

    connection.execute(
        f"""
        CREATE UNIQUE INDEX IF NOT EXISTS idx_public_opinion_unique
        ON {TABLE_NAME} (text, created_at, author, url)
        """
    )
    connection.commit()


def initialize_database(db_path: str | Path = DEFAULT_DB_PATH) -> Path:
    """初始化数据库文件和数据表。"""
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with get_connection(db_path) as connection:
        create_table(connection)
    return db_path


def clear_table(db_path: str | Path = DEFAULT_DB_PATH) -> None:
    """清空主表。"""
    initialize_database(db_path)
    with get_connection(db_path) as connection:
        connection.execute(f"DELETE FROM {TABLE_NAME}")
        connection.commit()


def resolve_source_columns(dataframe: pd.DataFrame) -> Dict[str, str]:
    """解析 DataFrame 中的列映射。"""
    resolved: Dict[str, str] = {}
    for target_column, aliases in COLUMN_ALIASES.items():
        matched_column = next((name for name in aliases if name in dataframe.columns), None)
        if matched_column:
            resolved[target_column] = matched_column

    missing_columns = [name for name in ("text", "created_at", "likes") if name not in resolved]
    if missing_columns:
        raise ValueError(f"缺少必要列: {missing_columns}")
    return resolved


def normalize_text(value: object) -> str:
    """清洗文本值。"""
    if pd.isna(value):
        return ""
    return str(value).strip()


def normalize_optional_text(value: object, default: str = "") -> str:
    """清洗可选文本值。"""
    cleaned = normalize_text(value)
    return default if cleaned.lower() in PLACEHOLDER_VALUES else cleaned


def normalize_datetime(value: object) -> str | None:
    """统一时间格式。"""
    if pd.isna(value):
        return None
    candidate = str(value).strip()
    if not candidate:
        return None

    parsed = pd.to_datetime(candidate, errors="coerce")
    if pd.isna(parsed):
        return None
    return parsed.strftime("%Y-%m-%d %H:%M:%S")


def normalize_int(value: object) -> int:
    """整数清洗，非法值回落为 0。"""
    if pd.isna(value):
        return 0
    candidate = str(value).strip().replace(",", "")
    if not candidate:
        return 0
    try:
        number = int(float(candidate))
    except (TypeError, ValueError):
        return 0
    return max(number, 0)


def build_rows(dataframe: pd.DataFrame) -> List[dict]:
    """将原始 DataFrame 转换为标准化行数据。"""
    column_map = resolve_source_columns(dataframe)
    rows: List[dict] = []

    for _, row in dataframe.iterrows():
        text = normalize_text(row[column_map["text"]])
        if not text:
            continue

        standard_row = {
            "text": text,
            "created_at": normalize_datetime(row[column_map["created_at"]]),
            "sentiment_label": normalize_optional_text(
                row[column_map["sentiment_label"]], default="未标注"
            )
            if column_map.get("sentiment_label")
            else "未标注",
            "topic": normalize_optional_text(row[column_map["topic"]], default="未分类")
            if column_map.get("topic")
            else "未分类",
            "likes": normalize_int(row[column_map["likes"]]),
            "author": normalize_optional_text(row[column_map["author"]]) if column_map.get("author") else "",
            "comments": normalize_int(row[column_map["comments"]]) if column_map.get("comments") else 0,
            "reposts": normalize_int(row[column_map["reposts"]]) if column_map.get("reposts") else 0,
            "url": normalize_optional_text(row[column_map["url"]]) if column_map.get("url") else "",
            "crawl_keyword": normalize_optional_text(row[column_map["crawl_keyword"]]) if column_map.get("crawl_keyword") else "",
            "analysis_method": normalize_optional_text(row[column_map["analysis_method"]]) if column_map.get("analysis_method") else "",
            "source_file": normalize_optional_text(row[column_map["source_file"]]) if column_map.get("source_file") else "",
        }
        rows.append(standard_row)

    return rows


def insert_dataframe(
    dataframe: pd.DataFrame,
    db_path: str | Path = DEFAULT_DB_PATH,
    clear_existing: bool = False,
) -> Dict[str, int | str]:
    """批量写入 DataFrame，自动去重。"""
    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError("dataframe 参数必须是 pandas.DataFrame")

    initialize_database(db_path)
    if clear_existing:
        clear_table(db_path)

    rows = build_rows(dataframe)
    if not rows:
        return {
            "db_path": str(Path(db_path).resolve()),
            "inserted_rows": 0,
            "skipped_rows": 0,
            "duplicate_rows": 0,
            "total_rows": len(dataframe),
        }

    values = [[row[column] for column in INSERT_COLUMNS] for row in rows]
    placeholders = ", ".join("?" for _ in INSERT_COLUMNS)
    insert_sql = (
        f"INSERT OR IGNORE INTO {TABLE_NAME} ({', '.join(INSERT_COLUMNS)}) "
        f"VALUES ({placeholders})"
    )

    with get_connection(db_path) as connection:
        create_table(connection)
        before_count = connection.execute(f"SELECT COUNT(*) AS total FROM {TABLE_NAME}").fetchone()["total"]
        connection.executemany(insert_sql, values)
        connection.commit()
        after_count = connection.execute(f"SELECT COUNT(*) AS total FROM {TABLE_NAME}").fetchone()["total"]

    inserted_rows = int(after_count - before_count)
    duplicate_rows = len(rows) - inserted_rows
    skipped_rows = len(dataframe) - len(rows)
    return {
        "db_path": str(Path(db_path).resolve()),
        "inserted_rows": inserted_rows,
        "skipped_rows": skipped_rows,
        "duplicate_rows": duplicate_rows,
        "total_rows": len(dataframe),
    }


def load_csv_to_dataframe(csv_path: str | Path) -> pd.DataFrame:
    """读取本地 CSV 文件。"""
    return pd.read_csv(csv_path)


def load_csv_to_db(
    csv_path: str | Path,
    db_path: str | Path = DEFAULT_DB_PATH,
    clear_existing: bool = False,
) -> Dict[str, int | str]:
    """读取 CSV 并写入数据库。"""
    dataframe = load_csv_to_dataframe(csv_path)
    return insert_dataframe(dataframe, db_path=db_path, clear_existing=clear_existing)


def fetch_recent_records(db_path: str | Path = DEFAULT_DB_PATH, limit: int = 20) -> List[dict]:
    """读取最近入库的数据。"""
    initialize_database(db_path)
    sql = f"""
        SELECT id, author, text, created_at, sentiment_label, topic, likes, comments, reposts, crawl_keyword, url
        FROM {TABLE_NAME}
        ORDER BY id DESC
        LIMIT ?
    """
    with get_connection(db_path) as connection:
        rows = connection.execute(sql, [limit]).fetchall()
    return [dict(row) for row in rows]
