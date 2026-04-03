"""
Flask主应用
提供REST API接口
"""
import os
import sys
from flask import Flask, request, jsonify
from flask_cors import CORS
from datetime import datetime, timedelta

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from models.database import (
    init_db, get_all_stocks, add_stock, get_stock,
    add_daily_prices, get_daily_prices,
    add_financial_data, get_financial_data,
    add_signal, get_signals, deactivate_old_signals,
    add_hot_topic, get_hot_topics, get_related_topics,
    add_to_watchlist, remove_from_watchlist, get_watchlist,
    set_config, get_config
)
from services.data_fetcher import DataFetcher
from services.signal_generator import SignalGenerator
from services.fundamental_analysis import FundamentalAnalyzer
from services.hot_topic_tracker import HotTopicTracker
from indicators.common import calculate_all, get_latest_indicators
from indicators.turtle import TurtleTrader
from indicators.chan_theory import ChanTheory

# 创建Flask应用
app = Flask(__name__)
CORS(app)

# 初始化数据库
init_db()

# 数据采集器 - 使用全局实例，确保每次使用最新代码
data_fetcher = DataFetcher()

# 信号生成器
signal_generator = SignalGenerator()


# ==================== 基础路由 ====================

@app.route('/api/health')
def health_check():
    """健康检查"""
    return jsonify({
        'status': 'ok',
        'timestamp': datetime.now().isoformat(),
        'version': '1.0.0'
    })


# ==================== 股票数据接口 ====================

@app.route('/api/stocks')
def get_stocks():
    """获取股票列表"""
    try:
        stocks = get_all_stocks()
        return jsonify({'code': 0, 'data': stocks})
    except Exception as e:
        return jsonify({'code': 1, 'message': str(e)}), 500


@app.route('/api/stocks/<code>')
def get_stock_info(code):
    """获取股票基本信息"""
    try:
        stock = get_stock(code)
        if not stock:
            # 如果数据库中没有，尝试从API获取
            info = data_fetcher.fetch_stock_info(code)
            add_stock(code, info.get('name', ''), info.get('market'), info.get('industry'))
            stock = get_stock(code)

        return jsonify({'code': 0, 'data': stock})
    except Exception as e:
        return jsonify({'code': 1, 'message': str(e)}), 500


@app.route('/api/stocks/<code>/prices')
def get_stock_prices(code):
    """获取股票行情数据"""
    try:
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        limit = request.args.get('limit', type=int)

        # 尝试从API获取数据
        df = data_fetcher.fetch_stock_daily(code, start_date, end_date)

        if df.empty:
            # 使用缓存数据
            prices = get_daily_prices(code, start_date, end_date, limit)
            return jsonify({'code': 0, 'data': prices})

        # 保存到数据库
        prices_data = df.to_dict('records')
        add_daily_prices(code, prices_data)

        if limit:
            prices_data = prices_data[-limit:]

        return jsonify({'code': 0, 'data': prices_data})
    except Exception as e:
        return jsonify({'code': 1, 'message': str(e)}), 500


@app.route('/api/stocks/search')
def search_stocks():
    """搜索股票"""
    try:
        keyword = request.args.get('keyword', '')
        if not keyword:
            return jsonify({'code': 0, 'data': []})

        # 获取股票列表
        df = data_fetcher.fetch_stock_list()
        if df.empty:
            return jsonify({'code': 0, 'data': []})

        # 过滤
        df = df[df['代码'].str.contains(keyword) | df['名称'].str.contains(keyword)]
        results = df.head(20).to_dict('records')

        return jsonify({'code': 0, 'data': results})
    except Exception as e:
        return jsonify({'code': 1, 'message': str(e)}), 500


# ==================== 技术分析接口 ====================

@app.route('/api/analysis/turtle/<code>')
def get_turtle_analysis(code):
    """海龟交易法则分析"""
    try:
        df = data_fetcher.fetch_stock_daily(code)
        if df.empty:
            return jsonify({'code': 1, 'message': '无法获取数据'}), 400

        # 计算海龟信号
        result = TurtleTrader().analyze(df)

        return jsonify({'code': 0, 'data': result})
    except Exception as e:
        return jsonify({'code': 1, 'message': str(e)}), 500


@app.route('/api/analysis/chan/<code>')
def get_chan_analysis(code):
    """缠论分析"""
    try:
        df = data_fetcher.fetch_stock_daily(code)
        if df.empty:
            return jsonify({'code': 1, 'message': '无法获取数据'}), 400

        # 缠论分析
        result = ChanTheory().analyze(df)

        return jsonify({'code': 0, 'data': result})
    except Exception as e:
        return jsonify({'code': 1, 'message': str(e)}), 500


@app.route('/api/analysis/indicators/<code>')
def get_indicators(code):
    """技术指标计算"""
    try:
        indicators = request.args.get('indicators', 'MA,RSI,MACD').split(',')

        df = data_fetcher.fetch_stock_daily(code)
        if df.empty:
            return jsonify({'code': 1, 'message': '无法获取数据'}), 400

        # 计算指标
        df_with_indicators = calculate_all(df)
        latest = get_latest_indicators(df_with_indicators)

        # 返回时间序列数据
        data = df_with_indicators.tail(60).to_dict('records')

        return jsonify({
            'code': 0,
            'data': {
                'latest': latest,
                'history': data
            }
        })
    except Exception as e:
        return jsonify({'code': 1, 'message': str(e)}), 500


# ==================== 基本面分析接口 ====================

@app.route('/api/fundamental/<code>')
def get_fundamental(code):
    """基本面分析"""
    try:
        # 获取股票信息
        stock_info = data_fetcher.fetch_stock_info(code)

        # 获取财务数据
        financial_data = data_fetcher.fetch_stock_financial(code)

        # 基本面分析
        result = FundamentalAnalyzer().analyze(
            code,
            0,  # 价格稍后获取
            financial_data,
            stock_info.get('industry')
        )

        # 获取当前价格
        df = data_fetcher.fetch_stock_daily(code)
        if not df.empty:
            price = float(df.iloc[-1]['close'])
            result['price'] = price
            # 重新计算估值
            result['valuation'] = FundamentalAnalyzer().get_valuation(
                price, result['financial_metrics'], stock_info.get('industry')
            )

        return jsonify({'code': 0, 'data': result})
    except Exception as e:
        return jsonify({'code': 1, 'message': str(e)}), 500


@app.route('/api/fundamental/<code>/compare')
def compare_with_industry(code):
    """行业对比"""
    try:
        stock_info = data_fetcher.fetch_stock_info(code)
        industry = stock_info.get('industry')

        if not industry:
            return jsonify({'code': 1, 'message': '无法获取行业信息'}), 400

        # 获取同行股票
        industry_stocks = data_fetcher.fetch_industry_stocks(industry)

        # 对比
        result = FundamentalAnalyzer().compare_industry(code, industry, industry_stocks)

        return jsonify({'code': 0, 'data': result})
    except Exception as e:
        return jsonify({'code': 1, 'message': str(e)}), 500


# ==================== 热点追踪接口 ====================

@app.route('/api/hot-topics')
def get_hot_topics_api():
    """获取热点话题"""
    try:
        limit = request.args.get('limit', 20, type=int)
        tracker = HotTopicTracker()
        result = tracker.analyze()

        return jsonify({'code': 0, 'data': result})
    except Exception as e:
        return jsonify({'code': 1, 'message': str(e)}), 500


@app.route('/api/hot-topics/related/<code>')
def get_related_topics_api(code):
    """获取股票相关的热点"""
    try:
        tracker = HotTopicTracker()
        result = tracker.analyze(code)

        return jsonify({'code': 0, 'data': result})
    except Exception as e:
        return jsonify({'code': 1, 'message': str(e)}), 500


@app.route('/api/hot-topics/keywords')
def get_hot_keywords_api():
    """获取热点关键词"""
    try:
        tracker = HotTopicTracker()
        keywords = tracker.get_hot_keywords()

        return jsonify({'code': 0, 'data': keywords})
    except Exception as e:
        return jsonify({'code': 1, 'message': str(e)}), 500


# ==================== 信号生成接口 ====================

@app.route('/api/signals')
def get_signals_api():
    """获取交易信号列表"""
    try:
        code = request.args.get('code')
        signal_type = request.args.get('signal_type')
        limit = request.args.get('limit', 50, type=int)

        signals = get_signals(code, signal_type, limit)

        return jsonify({'code': 0, 'data': signals})
    except Exception as e:
        return jsonify({'code': 1, 'message': str(e)}), 500


@app.route('/api/signals/<code>')
def get_stock_signal(code):
    """获取股票信号"""
    try:
        # 获取行情数据
        df = data_fetcher.fetch_stock_daily(code)
        if df.empty:
            return jsonify({'code': 1, 'message': '无法获取数据'}), 400

        # 获取财务数据
        financial_data = data_fetcher.fetch_stock_financial(code)

        # 获取股票信息
        stock_info = data_fetcher.fetch_stock_info(code)

        # 生成信号
        result = signal_generator.generate_signal(
            code, df, financial_data, stock_info.get('industry')
        )

        # 保存信号到数据库
        deactivate_old_signals(code)
        if result['signal'] != 'HOLD':
            add_signal(
                code,
                result['signal'],
                'FUSION',
                result['entry_price'],
                result.get('stop_loss'),
                result.get('take_profit'),
                result['strength']
            )

        return jsonify({'code': 0, 'data': result})
    except Exception as e:
        return jsonify({'code': 1, 'message': str(e)}), 500


@app.route('/api/signals/generate', methods=['POST'])
def generate_signals_batch():
    """批量生成信号"""
    try:
        data = request.json
        codes = data.get('codes', [])

        if not codes:
            return jsonify({'code': 1, 'message': '请提供股票代码列表'}), 400

        results = []
        for code in codes:
            try:
                df = data_fetcher.fetch_stock_daily(code)
                if df.empty:
                    continue

                financial_data = data_fetcher.fetch_stock_financial(code)
                stock_info = data_fetcher.fetch_stock_info(code)

                signal = signal_generator.generate_signal(
                    code, df, financial_data, stock_info.get('industry')
                )

                signal['name'] = stock_info.get('name', code)
                results.append(signal)
            except Exception as e:
                print(f"处理{code}失败: {e}")
                continue

        # 按强度排序
        results.sort(key=lambda x: x['strength'], reverse=True)

        return jsonify({'code': 0, 'data': results})
    except Exception as e:
        return jsonify({'code': 1, 'message': str(e)}), 500


# ==================== 自选股接口 ====================

@app.route('/api/watchlist', methods=['GET'])
def get_watchlist_api():
    """获取自选股列表"""
    try:
        user_id = request.args.get('user_id', 'default')
        watchlist = get_watchlist(user_id)

        return jsonify({'code': 0, 'data': watchlist})
    except Exception as e:
        return jsonify({'code': 1, 'message': str(e)}), 500


@app.route('/api/watchlist', methods=['POST'])
def add_to_watchlist_api():
    """添加自选股"""
    try:
        data = request.json
        user_id = data.get('user_id', 'default')
        code = data.get('code')

        if not code:
            return jsonify({'code': 1, 'message': '请提供股票代码'}), 400

        # 获取股票信息
        stock_info = data_fetcher.fetch_stock_info(code)
        add_stock(code, stock_info.get('name'), stock_info.get('market'), stock_info.get('industry'))

        success = add_to_watchlist(user_id, code)

        return jsonify({'code': 0 if success else 1, 'message': '添加成功' if success else '已存在'})
    except Exception as e:
        return jsonify({'code': 1, 'message': str(e)}), 500


@app.route('/api/watchlist', methods=['DELETE'])
def remove_from_watchlist_api():
    """删除自选股"""
    try:
        data = request.json
        user_id = data.get('user_id', 'default')
        code = data.get('code')

        if not code:
            return jsonify({'code': 1, 'message': '请提供股票代码'}), 400

        success = remove_from_watchlist(user_id, code)

        return jsonify({'code': 0 if success else 1, 'message': '删除成功' if success else '不存在'})
    except Exception as e:
        return jsonify({'code': 1, 'message': str(e)}), 500


# ==================== 配置接口 ====================

@app.route('/api/config', methods=['GET'])
def get_config_api():
    """获取配置"""
    try:
        key = request.args.get('key')
        if key:
            value = get_config(key)
            return jsonify({'code': 0, 'data': value})
        else:
            return jsonify({'code': 1, 'message': '请提供配置键'}), 400
    except Exception as e:
        return jsonify({'code': 1, 'message': str(e)}), 500


@app.route('/api/config', methods=['POST'])
def set_config_api():
    """设置配置"""
    try:
        data = request.json
        key = data.get('key')
        value = data.get('value')

        if not key:
            return jsonify({'code': 1, 'message': '请提供配置键'}), 400

        set_config(key, str(value))

        return jsonify({'code': 0, 'message': '设置成功'})
    except Exception as e:
        return jsonify({'code': 1, 'message': str(e)}), 500


# ==================== 实时行情接口 ====================

@app.route('/api/realtime/quotes')
def get_realtime_quotes():
    """获取实时行情"""
    try:
        codes = request.args.get('codes', '').split(',')
        if not codes or codes[0] == '':
            return jsonify({'code': 0, 'data': []})

        quotes = data_fetcher.fetch_realtime_quotes(codes)

        return jsonify({'code': 0, 'data': quotes})
    except Exception as e:
        return jsonify({'code': 1, 'message': str(e)}), 500


# ==================== 错误处理 ====================

@app.errorhandler(404)
def not_found(error):
    return jsonify({'code': 404, 'message': '接口不存在'}), 404


@app.errorhandler(500)
def internal_error(error):
    return jsonify({'code': 500, 'message': '服务器内部错误'}), 500


# ==================== 启动 ====================

if __name__ == '__main__':
    print("=" * 50)
    print("金融分析系统 API 服务")
    print("=" * 50)
    print("服务地址: http://localhost:5000")
    print("健康检查: http://localhost:5000/api/health")
    print("=" * 50)

    app.run(host='0.0.0.0', port=5000, debug=True)