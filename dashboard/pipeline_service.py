"""采集、分析、入库流水线服务。"""

from __future__ import annotations

import asyncio
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

from analysis_engine import analyze_dataframe
from db_manager import DEFAULT_DB_PATH, clear_table, insert_dataframe, load_csv_to_dataframe


BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
CRAWLER_ROOT = PROJECT_ROOT / "weiboSpider-master"
SEARCH_RESULTS_DIR = CRAWLER_ROOT / "weibo" / "search_results"
CRAWLER_CONFIG_PATH = CRAWLER_ROOT / "weibo_spider" / "config.json"
UPLOAD_DIR = BASE_DIR / "uploads"


@dataclass
class PipelineResult:
    action: str
    csv_path: str
    import_result: dict[str, Any]
    analysis_preview: dict[str, Any]


def load_crawler_config() -> dict:
    """读取现有爬虫配置。"""
    if not CRAWLER_CONFIG_PATH.exists():
        return {}
    return json.loads(CRAWLER_CONFIG_PATH.read_text(encoding="utf-8"))


def build_analysis_preview(dataframe: pd.DataFrame) -> dict[str, Any]:
    """构造分析摘要。"""
    if dataframe.empty:
        return {"sentiment_counts": {}, "topic_samples": []}

    sentiment_counts = (
        dataframe["sentiment_label"].value_counts().to_dict()
        if "sentiment_label" in dataframe.columns
        else {}
    )
    topic_samples = dataframe["topic"].dropna().astype(str).head(5).tolist() if "topic" in dataframe.columns else []
    return {"sentiment_counts": sentiment_counts, "topic_samples": topic_samples}


def import_and_analyze_csv(
    csv_path: str | Path,
    db_path: str | Path = DEFAULT_DB_PATH,
    clear_existing: bool = False,
    keyword_override: str = "",
) -> PipelineResult:
    """导入 CSV，执行分析并写库。"""
    csv_path = Path(csv_path)
    dataframe = load_csv_to_dataframe(csv_path)
    analyzed_df = analyze_dataframe(
        dataframe,
        default_keyword=keyword_override or csv_path.stem,
        source_file=str(csv_path.resolve()),
    )
    import_result = insert_dataframe(analyzed_df, db_path=db_path, clear_existing=clear_existing)
    return PipelineResult(
        action="csv_import",
        csv_path=str(csv_path.resolve()),
        import_result=import_result,
        analysis_preview=build_analysis_preview(analyzed_df),
    )


def run_search_crawler(
    keyword: str,
    pages: int = 3,
    cookie: str = "",
    wait_seconds: tuple[int, int] = (1, 2),
) -> Path:
    """调用现有关键字搜索爬虫，并返回生成的 CSV 路径。"""
    keyword = keyword.strip()
    if not keyword:
        raise ValueError("keyword 不能为空")

    config = load_crawler_config()
    cookie = cookie.strip() or config.get("cookie", "")
    if not cookie:
        raise ValueError("缺少微博 cookie，无法执行在线抓取")

    SEARCH_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    csv_path = SEARCH_RESULTS_DIR / f"{keyword}.csv"
    if csv_path.exists():
        csv_path.unlink()

    if str(CRAWLER_ROOT) not in sys.path:
        sys.path.insert(0, str(CRAWLER_ROOT))

    from weibo_spider.search_spider import SearchSpider

    spider_config = {
        "keyword_list": [keyword],
        "search_pages": max(1, int(pages)),
        "cookie": cookie,
        "random_wait_seconds": [max(0, int(wait_seconds[0])), max(0, int(wait_seconds[1]))],
        "output_dir": str(SEARCH_RESULTS_DIR),
    }
    asyncio.run(SearchSpider(spider_config).start())

    if not csv_path.exists():
        raise RuntimeError("爬虫执行完成，但未生成结果文件；请检查微博 Cookie 是否有效，或当前环境是否允许访问 m.weibo.cn")
    return csv_path


def crawl_analyze_and_import(
    keyword: str,
    pages: int = 3,
    cookie: str = "",
    db_path: str | Path = DEFAULT_DB_PATH,
    clear_existing: bool = False,
) -> PipelineResult:
    """抓取、分析并写入数据库。"""
    csv_path = run_search_crawler(keyword=keyword, pages=pages, cookie=cookie)
    result = import_and_analyze_csv(
        csv_path=csv_path,
        db_path=db_path,
        clear_existing=clear_existing,
        keyword_override=keyword,
    )
    result.action = "search_crawl"
    return result


def save_uploaded_csv(file_storage) -> Path:
    """保存前端上传的 CSV 文件。"""
    filename = Path(file_storage.filename or "").name
    if not filename.lower().endswith(".csv"):
        raise ValueError("仅支持上传 CSV 文件")

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    destination = UPLOAD_DIR / filename
    file_storage.save(destination)
    return destination
