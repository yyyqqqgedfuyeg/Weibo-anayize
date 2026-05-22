# 微博舆情分析展示系统架构

## 1. 目标
在现有微博爬虫和情感分析结果基础上，补充一个轻量级全栈展示系统，完成数据入库、统计分析、词云生成、后端 API 和前端可视化大屏。

## 2. 系统边界
- 数据来源：本地 CSV 文件或 Pandas DataFrame。
- 数据库：SQLite3，单文件部署。
- 后端：Flask 提供 RESTful API，并开启 CORS。
- 前端：原生 HTML/CSS/JavaScript + ECharts。
- 输出能力：统计摘要、趋势分析、词云 Base64 图片。

## 3. 模块划分

### 3.1 数据入库模块
- 文件：`dashboard/db_manager.py`
- 职责：
  - 创建/连接 `weibo_data.db`
  - 创建 `public_opinion` 表
  - 校验并清洗 DataFrame 字段
  - 批量写入 SQLite

### 3.2 词云生成模块
- 文件：`dashboard/wordcloud_gen.py`
- 职责：
  - 从 SQLite 读取微博正文
  - 中文分词与停用词过滤
  - 生成词云
  - 输出 Base64 编码字符串

### 3.3 后端 API 模块
- 文件：`dashboard/app.py`
- 职责：
  - 提供统计摘要接口
  - 提供趋势接口
  - 提供词云接口
  - 统一错误处理与 JSON 响应

### 3.4 前端可视化模块
- 文件：
  - `dashboard/frontend/index.html`
  - `dashboard/frontend/style.css`
  - `dashboard/frontend/main.js`
- 职责：
  - 展示情感占比、时间走势、核心词云
  - 调用后端 API
  - 处理加载失败与空数据场景

### 3.5 测试模块
- 文件：
  - `dashboard/test_db_manager.py`
  - `dashboard/test_wordcloud_gen.py`
  - `dashboard/test_app.py`
- 职责：
  - 覆盖正常数据和边界输入
  - 输出真实控制台结果
  - 验证空值、非法格式、越界数值等场景

## 4. 数据流
1. 读取 CSV 或构造 DataFrame。
2. `db_manager.py` 校验字段并写入 SQLite。
3. `app.py` 查询 SQLite 并聚合结果。
4. `wordcloud_gen.py` 从 SQLite 读取文本并生成 Base64 词云。
5. 前端通过 `fetch` 拉取 JSON 并渲染 ECharts 与图片。

## 5. 数据模型
表名：`public_opinion`

字段：
- `id`：主键，自增
- `text`：微博内容
- `created_at`：发布时间，保留原始时间字符串并尝试标准化
- `sentiment_label`：情感标签
- `topic`：主题/类别
- `likes`：点赞数

## 6. 错误处理原则
- 数据库连接失败：抛出明确异常并在测试脚本中打印。
- 数据字段缺失：拒绝入库并报告缺失字段。
- 非法时间/点赞数：按规则清洗或置为默认值，同时保留可观测日志。
- API 异常：统一返回 `success=false` 的 JSON。
- 空库场景：接口返回空结构，不抛前端不可恢复错误。

## 7. 测试原则
- 每个 Python 模块都附带可直接运行的本地测试脚本。
- 所有测试必须打印真实结果，不允许仅写断言不展示输出。
- 必测边界：
  - 空 DataFrame
  - 缺失列
  - 空文本
  - 非法时间
  - 非数字点赞数
  - 指定类别无数据
  - 空库调用 API
