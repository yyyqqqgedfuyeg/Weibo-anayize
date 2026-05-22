# 微博舆情分析项目介绍

## 1. 项目概述
本项目是一个围绕微博舆情数据展开的轻量级分析与展示系统，目标是将“微博数据采集、文本分析、结果存储、可视化展示”串成一条可运行的完整链路。

当前项目已经包含两部分基础能力：
- `weiboSpider-master`：用于微博数据抓取的爬虫模块。
- `llm-anaylze`：用于情感分类、主题分析等文本分析实验脚本。

在此基础上，项目新增了 `dashboard` 展示模块，用于将分析后的微博数据写入 SQLite 数据库，并通过 Flask API 和原生 H5 大屏进行可视化呈现。

## 2. 项目目标
- 采集微博相关舆情数据
- 对微博文本进行情感和主题分析
- 将清洗后的数据统一写入 SQLite
- 提供摘要统计、趋势分析、词云展示接口
- 通过前端大屏直观展示舆情变化

## 3. 技术栈

### 后端与数据处理
- Python 3.11
- Flask
- Flask-CORS
- Pandas
- SQLite3
- Jieba
- WordCloud

### 前端展示
- HTML5
- CSS3
- Vanilla JavaScript
- ECharts

## 4. 项目目录说明
```text
Weibo-Opinion-Analysis/
├─ llm-anaylze/                # 情感分析、主题分析实验脚本
├─ weiboSpider-master/         # 微博爬虫项目
├─ dashboard/                  # 新增的舆情展示系统
│  ├─ db_manager.py            # SQLite 建库、建表、批量入库
│  ├─ wordcloud_gen.py         # 词云生成与 Base64 输出
│  ├─ app.py                   # Flask API 与前端入口
│  ├─ frontend/
│  │  ├─ index.html            # 可视化大屏页面
│  │  ├─ style.css             # 页面样式
│  │  └─ main.js               # 前端请求与图表渲染
│  ├─ stopwords.txt            # 中文停用词
│  ├─ weibo_data.db            # SQLite 数据库文件
│  ├─ test_db_manager.py       # 数据入库测试脚本
│  ├─ test_wordcloud_gen.py    # 词云测试脚本
│  └─ test_app.py              # API 测试脚本
├─ ARCHITECTURE.md             # 架构说明
├─ ROADMAP.md                  # 开发路线
└─ docs/
   └─ module_dashboard.md      # 展示模块需求说明
```

## 5. 核心功能

### 5.1 微博数据采集
项目原有爬虫模块支持微博内容抓取，可生成本地 CSV 数据文件，为后续分析和展示提供数据来源。

### 5.2 文本分析
项目原有分析脚本可用于情感分类、主题挖掘等任务。分析结果可进一步整理为 Pandas DataFrame 或 CSV，并导入展示模块。

### 5.3 数据入库
`dashboard/db_manager.py` 提供以下能力：
- 自动创建 SQLite 数据库 `weibo_data.db`
- 创建 `public_opinion` 数据表
- 支持将 DataFrame 或 CSV 批量写入数据库
- 对空文本、非法时间、非法点赞数等边界情况进行清洗

### 5.4 词云生成
`dashboard/wordcloud_gen.py` 可以：
- 从 SQLite 中读取全部或指定类别的微博文本
- 用 Jieba 进行中文分词
- 过滤停用词
- 生成词云图片并直接返回 Base64 字符串

### 5.5 后端 API
`dashboard/app.py` 当前提供以下接口：
- `GET /api/summary`：返回总条数与情感分布
- `GET /api/trend`：返回按天或按小时统计的舆情趋势
- `GET /api/wordcloud`：返回词云 Base64 图片数据

### 5.6 前端可视化大屏
前端页面采用深色科技风布局，包含三块核心内容：
- 情感占比饼图
- 舆情走势折线图
- 核心词云展示区

页面通过 `fetch` 调用后端接口，并使用 ECharts 完成图表渲染。

## 6. 当前实现情况
目前展示模块已经完成基本闭环：
- 已完成 SQLite 数据层
- 已完成词云生成模块
- 已完成 Flask REST API
- 已完成原生 H5 可视化页面
- 已完成本地测试脚本与边界场景验证

项目已使用现有微博 CSV 数据完成演示入库。若后续补充真实情感分析结果，前端的情感占比与趋势图可以直接展示更有价值的分析信息。

## 7. 适用场景
- 校园热点事件舆情跟踪
- 某一微博话题的传播趋势展示
- 课程设计或毕业设计中的舆情分析系统原型
- 文本分析结果的轻量化可视化落地

## 8. 项目特点
- 模块职责清晰，前后端分离
- 使用 SQLite，部署成本低
- 支持从 CSV 或 DataFrame 快速导入数据
- 词云通过 Base64 直接传输，无需单独管理图片文件
- 前端依赖轻，便于后续二次开发
- 已补充本地测试脚本，便于验证边界场景

## 9. 运行方式

### 9.1 启动测试
```bash
cd dashboard
python test_db_manager.py
python test_wordcloud_gen.py
python test_app.py
```

### 9.2 启动服务
```bash
cd dashboard
python app.py
```

启动后访问：
```text
http://127.0.0.1:5000
```

## 10. 后续可扩展方向
- 接入真实情感分类结果，完善 `sentiment_label`
- 增加主题筛选、关键词筛选、时间筛选接口
- 增加高频评论词、点赞排行、主题聚类等图表
- 支持从前端动态切换词云条件
- 将 Flask 替换为 FastAPI，增强接口文档与异步能力
- 将 SQLite 升级为 MySQL/PostgreSQL，以支持更大规模数据

## 11. 总结
本项目已经具备从微博数据抓取到舆情展示的基本能力，适合作为一个轻量级、低部署成本、便于演示和扩展的微博舆情分析系统。对于课程项目、原型系统和小规模研究型场景，这套结构已经能够支撑完整的数据分析展示流程。
