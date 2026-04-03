"""
信号生成模块
将技术信号与基本面信号融合，生成综合交易信号
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional
from datetime import datetime

from indicators.turtle import TurtleTrader
from indicators.chan_theory import ChanTheory
from indicators.common import calculate_all, get_latest_indicators
from services.fundamental_analysis import FundamentalAnalyzer
from services.hot_topic_tracker import HotTopicTracker


class SignalGenerator:
    """信号生成器"""

    def __init__(self):
        self.turtle = TurtleTrader()
        self.chan = ChanTheory()
        self.fundamental = FundamentalAnalyzer()
        self.hot_tracker = HotTopicTracker()

        # 信号权重配置
        self.weights = {
            'turtle': 0.30,        # 海龟信号权重
            'chan': 0.25,          # 缠论信号权重
            'fundamental': 0.30,   # 基本面信号权重
            'hot': 0.15            # 热点信号权重
        }

    def get_technical_signals(self, df: pd.DataFrame) -> Dict:
        """
        获取技术分析信号

        Args:
            df: 行情数据

        Returns:
            技术信号字典
        """
        signals = {
            'turtle': None,
            'chan': None,
            'indicators': {}
        }

        # 海龟交易法则信号
        try:
            turtle_result = self.turtle.analyze(df)
            signals['turtle'] = {
                'position': turtle_result.get('current_position'),
                'signal': 'BUY' if turtle_result.get('current_position') == 'LONG' else 'HOLD',
                'stop_loss': turtle_result.get('stop_loss'),
                'take_profit': turtle_result.get('take_profit'),
                'entry_price': turtle_result.get('current_price'),
                'atr': turtle_result.get('atr')
            }
        except Exception as e:
            print(f"海龟分析失败: {e}")

        # 缠论信号
        try:
            chan_result = self.chan.analyze(df)
            signals['chan'] = {
                'trend': chan_result.get('current_trend'),
                'buy_points': chan_result.get('buy_points', []),
                'sell_points': chan_result.get('sell_points', []),
                'support': chan_result.get('support_level'),
                'resistance': chan_result.get('resistance_level')
            }
        except Exception as e:
            print(f"缠论分析失败: {e}")

        # 技术指标
        try:
            df_with_indicators = calculate_all(df)
            signals['indicators'] = get_latest_indicators(df_with_indicators)
        except Exception as e:
            print(f"指标计算失败: {e}")

        return signals

    def get_fundamental_signal(self, code: str, price: float,
                               financial_data: List[Dict], industry: str = None) -> Dict:
        """
        获取基本面信号

        Args:
            code: 股票代码
            price: 当前价格
            financial_data: 财务数据
            industry: 所属行业

        Returns:
            基本面信号
        """
        try:
            result = self.fundamental.analyze(code, price, financial_data, industry)

            # 生成基本面信号
            health_score = result.get('health_score', 50)
            health_level = result.get('health_level', '一般')
            valuation = result.get('valuation', {})

            signal_type = 'HOLD'
            if health_score >= 70 and valuation.get('upside', 0) > 10:
                signal_type = 'BUY'
            elif health_score < 40:
                signal_type = 'SELL'

            return {
                'signal': signal_type,
                'health_score': health_score,
                'health_level': health_level,
                'roe': result.get('financial_metrics', {}).get('roe', 0),
                'valuation': valuation,
                'analysis': result
            }
        except Exception as e:
            print(f"基本面分析失败: {e}")
            return {'signal': 'HOLD', 'health_score': 50, 'health_level': '一般'}

    def get_hot_signal(self, code: str = None) -> Dict:
        """
        获取热点信号

        Args:
            code: 股票代码

        Returns:
            热点信号
        """
        try:
            result = self.hot_tracker.analyze(code)

            sentiment = result.get('avg_sentiment', 0)
            sentiment_label = result.get('sentiment_label', '中性')

            # 根据情感生成信号
            signal_type = 'HOLD'
            if sentiment > 0.5:
                signal_type = 'BUY'
            elif sentiment < -0.3:
                signal_type = 'SELL'

            return {
                'signal': signal_type,
                'sentiment': sentiment,
                'sentiment_label': sentiment_label,
                'news_count': result.get('news_count', 0),
                'hot_keywords': [k['keyword'] for k in result.get('hot_keywords', [])[:5]],
                'analysis': result
            }
        except Exception as e:
            print(f"热点分析失败: {e}")
            return {'signal': 'HOLD', 'sentiment': 0, 'sentiment_label': '中性'}

    def calculate_strength(self, tech_signal: Dict, fund_signal: Dict,
                           hot_signal: Dict) -> int:
        """
        计算综合信号强度（0-100）

        Args:
            tech_signal: 技术信号
            fund_signal: 基本面信号
            hot_signal: 热点信号

        Returns:
            信号强度
        """
        score = 50  # 基础分

        # 技术信号评分
        if tech_signal.get('turtle', {}).get('signal') == 'BUY':
            score += 20
        elif tech_signal.get('turtle', {}).get('signal') == 'SELL':
            score -= 15

        # 缠论趋势
        if tech_signal.get('chan', {}).get('trend') == 'UP':
            score += 10
        elif tech_signal.get('chan', {}).get('trend') == 'DOWN':
            score -= 10

        # 基本面评分
        fund_health = fund_signal.get('health_score', 50)
        score += (fund_health - 50) * 0.3

        # 热点评分
        hot_sentiment = hot_signal.get('sentiment', 0)
        score += hot_sentiment * 20

        return max(0, min(100, int(score)))

    def generate_signal(self, code: str, df: pd.DataFrame,
                        financial_data: List[Dict] = None,
                        industry: str = None, price: float = None) -> Dict:
        """
        生成综合交易信号

        Args:
            code: 股票代码
            df: 行情数据
            financial_data: 财务数据
            industry: 所属行业
            price: 当前价格

        Returns:
            综合信号字典
        """
        # 获取当前价格
        if price is None:
            price = float(df.iloc[-1]['close']) if len(df) > 0 else 0

        # 获取技术信号
        tech_signals = self.get_technical_signals(df)

        # 获取基本面信号
        fund_signal = self.get_fundamental_signal(code, price, financial_data or [], industry)

        # 获取热点信号
        hot_signal = self.get_hot_signal(code)

        # 计算综合信号强度
        strength = self.calculate_strength(tech_signals, fund_signal, hot_signal)

        # 确定最终信号
        # 技术面、基本面、热点至少两个正面才买入
        buy_votes = 0
        if tech_signals.get('turtle', {}).get('signal') == 'BUY':
            buy_votes += 1
        if tech_signals.get('chan', {}).get('trend') == 'UP':
            buy_votes += 1
        if fund_signal.get('signal') == 'BUY':
            buy_votes += 1
        if hot_signal.get('signal') == 'BUY':
            buy_votes += 1

        if buy_votes >= 2:
            final_signal = 'BUY'
        elif buy_votes <= 1 and (tech_signals.get('turtle', {}).get('signal') == 'SELL' or
                                  fund_signal.get('signal') == 'SELL'):
            final_signal = 'SELL'
        else:
            final_signal = 'HOLD'

        # 计算买入/卖出点位
        entry_price = price
        stop_loss = None
        take_profit = None

        if final_signal == 'BUY':
            # 使用海龟的止损止盈
            turtle = tech_signals.get('turtle', {})
            if turtle.get('stop_loss'):
                stop_loss = turtle.get('stop_loss')
            if turtle.get('take_profit'):
                take_profit = turtle.get('take_profit')

            # 使用缠论的支撑位
            chan = tech_signals.get('chan', {})
            if not stop_loss and chan.get('support'):
                stop_loss = chan.get('support')

        # 整理结果
        result = {
            'code': code,
            'signal': final_signal,
            'strength': strength,
            'signal_label': self._get_signal_label(final_signal, strength),
            'entry_price': entry_price,
            'stop_loss': round(stop_loss, 2) if stop_loss else None,
            'take_profit': round(take_profit, 2) if take_profit else None,
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'sources': {
                'technical': {
                    'turtle': tech_signals.get('turtle'),
                    'chan': tech_signals.get('chan'),
                    'indicators': tech_signals.get('indicators', {})
                },
                'fundamental': fund_signal,
                'hot': hot_signal
            }
        }

        return result

    def _get_signal_label(self, signal: str, strength: int) -> str:
        """获取信号标签"""
        if signal == 'BUY':
            if strength >= 80:
                return '强烈买入'
            elif strength >= 60:
                return '买入'
            else:
                return '关注'
        elif signal == 'SELL':
            if strength >= 80:
                return '强烈卖出'
            elif strength >= 60:
                return '卖出'
            else:
                return '注意风险'
        else:
            return '观望'

    def generate_batch_signals(self, stocks: List[Dict], prices: Dict) -> List[Dict]:
        """
        批量生成信号

        Args:
            stocks: 股票列表
            prices: 股票价格字典 {code: price}

        Returns:
            信号列表
        """
        from services.data_fetcher import DataFetcher

        fetcher = DataFetcher()
        signals = []

        for stock in stocks:
            code = stock.get('code')
            if not code or code in prices.get(code, 0) == 0:
                continue

            try:
                # 获取行情数据
                df = fetcher.fetch_stock_daily(code, start_date=None, end_date=None)
                if len(df) == 0:
                    continue

                price = prices.get(code, float(df.iloc[-1]['close']))

                # 生成信号
                signal = self.generate_signal(
                    code, df,
                    financial_data=stock.get('financial_data'),
                    industry=stock.get('industry'),
                    price=price
                )

                signal['name'] = stock.get('name', code)
                signals.append(signal)

            except Exception as e:
                print(f"处理{code}失败: {e}")
                continue

        # 按信号强度排序
        signals.sort(key=lambda x: x['strength'], reverse=True)

        return signals


def generate_signal(code: str, df: pd.DataFrame, financial_data: List[Dict] = None,
                    industry: str = None) -> Dict:
    """
    快速生成交易信号

    Args:
        code: 股票代码
        df: 行情数据
        financial_data: 财务数据
        industry: 所属行业

    Returns:
        交易信号
    """
    generator = SignalGenerator()
    return generator.generate_signal(code, df, financial_data, industry)


def batch_generate_signals(stocks: List[Dict], prices: Dict) -> List[Dict]:
    """
    批量生成信号

    Args:
        stocks: 股票列表
        prices: 价格字典

    Returns:
        信号列表
    """
    generator = SignalGenerator()
    return generator.generate_batch_signals(stocks, prices)


if __name__ == '__main__':
    import sys
    sys.path.append('..')

    from services.data_fetcher import DataFetcher

    fetcher = DataFetcher()
    df = fetcher.fetch_stock_daily('000001')

    # 测试信号生成
    result = generate_signal('000001', df)
    print("交易信号:")
    print(f"代码: {result['code']}")
    print(f"信号: {result['signal']} ({result['signal_label']})")
    print(f"强度: {result['strength']}")
    print(f"入场价: {result['entry_price']}")
    print(f"止损: {result['stop_loss']}")
    print(f"止盈: {result['take_profit']}")