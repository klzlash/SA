# 金融分析系统

基于spec.md需求开发的综合性金融分析系统，支持国内股票市场的投资分析。

## 项目结构

```
financial_analyzer/
├── backend/                 # 后端服务
│   ├── app.py              # Flask主应用（API服务）
│   ├── models/             # 数据模型
│   │   └── database.py     # SQLite数据库层
│   ├── services/           # 核心业务逻辑
│   │   ├── data_fetcher.py       # 数据采集模块（AKshare）
│   │   ├── fundamental_analysis.py  # 基本面分析
│   │   ├── hot_topic_tracker.py  # 热点追踪
│   │   └── signal_generator.py  # 信号生成
│   └── indicators/         # 技术指标库
│       ├── turtle.py       # 海龟交易法则
│       ├── chan_theory.py  # 缠论分析
│       └── common.py       # 常用指标（MA/RSI/MACD等）
├── frontend/               # 前端页面
│   ├── index.html         # 主页面
│   └── js/
│       ├── api.js         # API调用封装
│       ├── charts.js      # K线图配置
│       └── app.js         # 主应用逻辑
└── data/                   # 数据存储
    └── stocks.db          # SQLite数据库
```

## 快速开始

### 1. 安装依赖

```bash
cd financial_analyzer/backend
pip install -r requirements.txt
```

### 2. 启动后端服务

```bash
python app.py
```

服务启动后访问: http://localhost:5000

### 3. 启动前端

直接用浏览器打开 `frontend/index.html`，或者使用HTTP服务器：

```bash
# Python 3
python -m http.server 8080 --directory frontend

# 然后访问 http://localhost:8080
```

## 核心功能

### 数据采集
- 使用AKshare获取股票日线数据
- 支持多种周期（日线、周线、月线）
- 实时行情数据

### 技术分析
- **海龟交易法则**: 唐奇安通道、ATR计算、入出场信号
- **缠论分析**: 笔、线段、中枢识别，买卖点判断
- **常用指标**: MA、RSI、MACD、布林带、KDJ等

### 基本面分析
- 财务健康度评估（ROE、毛利率、负债率等）
- 估值分析（PE、PB）
- 行业对比

### 热点追踪
- 财经新闻采集
- 关键词提取
- 情感分析

### 信号生成
- 技术信号与基本面信号融合
- 信号强度评分（0-100）
- 买入/止损/止盈点计算

## API接口

| 接口 | 说明 |
|------|------|
| GET /api/health | 健康检查 |
| GET /api/stocks | 股票列表 |
| GET /api/stocks/&lt;code&gt;/prices | 行情数据 |
| GET /api/analysis/turtle/&lt;code&gt; | 海龟分析 |
| GET /api/analysis/chan/&lt;code&gt; | 缠论分析 |
| GET /api/fundamental/&lt;code&gt; | 基本面分析 |
| GET /api/hot-topics | 热点话题 |
| GET /api/signals/&lt;code&gt; | 交易信号 |
| GET/POST/DELETE /api/watchlist | 自选股管理 |

## 技术栈

- **后端**: Python + Flask + Pandas + SQLite
- **前端**: HTML5 + TailwindCSS + Chart.js + Lightweight Charts
- **数据源**: AKshare