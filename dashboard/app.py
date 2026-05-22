"""Flask 后端与前端入口。"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

from db_manager import (
    DEFAULT_DB_PATH,
    TABLE_NAME,
    fetch_recent_records,
    get_connection,
    initialize_database,
)
from pipeline_service import (
    crawl_analyze_and_import,
    import_and_analyze_csv,
    load_crawler_config,
    save_uploaded_csv,
)
from wordcloud_gen import generate_wordcloud_base64


BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR / "frontend"


def make_response(success: bool, data=None, message: str = ""):
    """统一 JSON 返回结构。"""
    return jsonify({"success": success, "data": data, "message": message})


def query_as_dataframe(sql: str, db_path: str | Path, params: tuple | list | None = None) -> pd.DataFrame:
    """统一执行查询并返回 DataFrame。"""
    with get_connection(db_path) as connection:
        return pd.read_sql_query(sql, connection, params=params)


def build_summary(db_path: str | Path) -> dict:
    """构造总览统计数据。"""
    total_df = query_as_dataframe(f"SELECT COUNT(*) AS total_count FROM {TABLE_NAME}", db_path)
    total_count = int(total_df.iloc[0]["total_count"]) if not total_df.empty else 0

    sentiment_df = query_as_dataframe(
        f"""
        SELECT sentiment_label, COUNT(*) AS count
        FROM {TABLE_NAME}
        GROUP BY sentiment_label
        ORDER BY count DESC, sentiment_label ASC
        """,
        db_path,
    )

    topic_df = query_as_dataframe(
        f"""
        SELECT topic, COUNT(*) AS count
        FROM {TABLE_NAME}
        GROUP BY topic
        ORDER BY count DESC, topic ASC
        LIMIT 6
        """,
        db_path,
    )

    sentiment_counts = {
        row["sentiment_label"]: int(row["count"])
        for _, row in sentiment_df.iterrows()
    }
    pie_data = [
        {"name": row["sentiment_label"], "value": int(row["count"])}
        for _, row in sentiment_df.iterrows()
    ]
    topic_data = [
        {"topic": row["topic"], "count": int(row["count"])}
        for _, row in topic_df.iterrows()
    ]
    return {
        "total_count": total_count,
        "sentiment_counts": sentiment_counts,
        "pie_data": pie_data,
        "top_topics": topic_data,
    }


def build_trend(db_path: str | Path, granularity: str = "day") -> dict:
    """构造 ECharts 折线图所需趋势数据。"""
    raw_df = query_as_dataframe(
        f"SELECT created_at, sentiment_label FROM {TABLE_NAME}",
        db_path,
    )
    if raw_df.empty:
        return {"xAxis": [], "series": []}

    raw_df["created_at"] = pd.to_datetime(raw_df["created_at"], errors="coerce")
    raw_df = raw_df.dropna(subset=["created_at"]).copy()
    if raw_df.empty:
        return {"xAxis": [], "series": []}

    granularity = "hour" if granularity == "hour" else "day"
    raw_df["bucket"] = raw_df["created_at"].dt.strftime("%Y-%m-%d %H:00" if granularity == "hour" else "%Y-%m-%d")

    pivot_df = (
        raw_df.groupby(["bucket", "sentiment_label"])
        .size()
        .reset_index(name="count")
        .pivot(index="bucket", columns="sentiment_label", values="count")
        .fillna(0)
        .sort_index()
    )

    x_axis = pivot_df.index.tolist()
    series = [
        {
            "name": column,
            "type": "line",
            "smooth": True,
            "data": [int(value) for value in pivot_df[column].tolist()],
        }
        for column in pivot_df.columns.tolist()
    ]
    return {"xAxis": x_axis, "series": series}


def build_pipeline_defaults() -> dict:
    """返回前端初始化所需默认配置。"""
    crawler_config = load_crawler_config()
    return {
        "search_pages": crawler_config.get("search_pages", 3),
        "keyword_list": crawler_config.get("keyword_list", []),
        "has_cookie": bool(crawler_config.get("cookie")),
    }


def create_app(db_path: str | Path = DEFAULT_DB_PATH) -> Flask:
    """创建 Flask 应用。"""
    initialize_database(db_path)

    app = Flask(__name__, static_folder=str(FRONTEND_DIR), static_url_path="")
    app.config["DB_PATH"] = str(db_path)
    CORS(app)

    @app.get("/")
    def index():
        return send_from_directory(FRONTEND_DIR, "index.html")

    @app.get("/api/bootstrap")
    def api_bootstrap():
        try:
            data = {
                "defaults": build_pipeline_defaults(),
                "summary": build_summary(app.config["DB_PATH"]),
                "records": fetch_recent_records(app.config["DB_PATH"], limit=12),
            }
            return make_response(True, data=data, message="初始化数据获取成功")
        except Exception as exc:
            return make_response(False, data=None, message=f"初始化数据获取失败: {exc}"), 500

    @app.get("/api/summary")
    def api_summary():
        try:
            data = build_summary(app.config["DB_PATH"])
            return make_response(True, data=data, message="统计数据获取成功")
        except Exception as exc:
            return make_response(False, data=None, message=f"统计数据获取失败: {exc}"), 500

    @app.get("/api/trend")
    def api_trend():
        try:
            granularity = request.args.get("granularity", "day")
            data = build_trend(app.config["DB_PATH"], granularity=granularity)
            return make_response(True, data=data, message="趋势数据获取成功")
        except Exception as exc:
            return make_response(False, data=None, message=f"趋势数据获取失败: {exc}"), 500

    @app.get("/api/wordcloud")
    def api_wordcloud():
        try:
            sentiment_label = request.args.get("sentiment_label") or None
            topic = request.args.get("topic") or None
            image_base64 = generate_wordcloud_base64(
                db_path=app.config["DB_PATH"],
                sentiment_label=sentiment_label,
                topic=topic,
            )
            return make_response(True, data={"image_base64": image_base64}, message="词云生成成功")
        except Exception as exc:
            return make_response(False, data=None, message=f"词云生成失败: {exc}"), 500

    @app.get("/api/records")
    def api_records():
        try:
            limit = max(1, min(int(request.args.get("limit", 20)), 100))
            data = {"records": fetch_recent_records(app.config["DB_PATH"], limit=limit)}
            return make_response(True, data=data, message="最新数据获取成功")
        except Exception as exc:
            return make_response(False, data=None, message=f"最新数据获取失败: {exc}"), 500

    @app.post("/api/pipeline/run")
    def api_pipeline_run():
        try:
            payload = request.get_json(silent=True) or {}
            keyword = str(payload.get("keyword", "")).strip()
            pages = int(payload.get("pages", 3))
            cookie = str(payload.get("cookie", "")).strip()
            clear_existing = bool(payload.get("clear_existing", False))

            result = crawl_analyze_and_import(
                keyword=keyword,
                pages=pages,
                cookie=cookie,
                db_path=app.config["DB_PATH"],
                clear_existing=clear_existing,
            )
            data = {
                "action": result.action,
                "csv_path": result.csv_path,
                "import_result": result.import_result,
                "analysis_preview": result.analysis_preview,
            }
            return make_response(True, data=data, message="抓取、分析、入库成功")
        except Exception as exc:
            return make_response(False, data=None, message=f"抓取、分析、入库失败: {exc}"), 500

    @app.post("/api/pipeline/upload-csv")
    def api_pipeline_upload_csv():
        try:
            file_storage = request.files.get("file")
            if file_storage is None:
                raise ValueError("未接收到上传文件")

            clear_existing = str(request.form.get("clear_existing", "false")).lower() == "true"
            saved_csv = save_uploaded_csv(file_storage)
            result = import_and_analyze_csv(
                csv_path=saved_csv,
                db_path=app.config["DB_PATH"],
                clear_existing=clear_existing,
            )
            data = {
                "action": result.action,
                "csv_path": result.csv_path,
                "import_result": result.import_result,
                "analysis_preview": result.analysis_preview,
            }
            return make_response(True, data=data, message="CSV 导入、分析、入库成功")
        except Exception as exc:
            return make_response(False, data=None, message=f"CSV 导入失败: {exc}"), 500

    return app


if __name__ == "__main__":
    flask_app = create_app()
    flask_app.run(host="127.0.0.1", port=5000, debug=True)
