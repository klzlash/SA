"""
缠论分析模块
包含笔、线段、中枢识别，买卖点判断
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple


class ChanTheory:
    """缠论分析"""

    def __init__(self, min_bars: int = 5):
        """
        初始化缠论分析

        Args:
            min_bars: 笔的最少K线数，默认5
        """
        self.min_bars = min_bars

    def find_extremum(self, prices: pd.Series, is_high: bool = True) -> List[int]:
        """
        找出极值点（顶分型/底分型）

        Args:
            prices: 价格序列
            is_high: True找高点，False找低点

        Returns:
            极值点索引列表
        """
        if len(prices) < 3:
            return []

        extremums = []

        for i in range(1, len(prices) - 1):
            if is_high:
                # 顶分型：中间高，两边低
                if prices.iloc[i] > prices.iloc[i-1] and prices.iloc[i] > prices.iloc[i+1]:
                    extremums.append(i)
            else:
                # 底分型：中间低，两边高
                if prices.iloc[i] < prices.iloc[i-1] and prices.iloc[i] < prices.iloc[i+1]:
                    extremums.append(i)

        return extremums

    def form_bi(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        笔的形成识别

        Args:
            df: 包含high、low的DataFrame

        Returns:
            添加了笔标记的DataFrame
        """
        result = df.copy()
        result['bi'] = 0  # 笔标记：1=向上笔，-1=向下笔，0=非笔

        highs = result['high']
        lows = result['low']

        # 找顶和底
        top_points = self.find_extremum(highs, is_high=True)
        bottom_points = self.find_extremum(lows, is_high=False)

        # 合并所有极值点并排序
        all_points = sorted(set(top_points + bottom_points))

        # 识别笔（至少min_bars根K线）
        for i in range(len(all_points) - 1):
            start = all_points[i]
            end = all_points[i + 1]

            # 跳过太短的笔
            if end - start < self.min_bars:
                continue

            start_price = highs.iloc[start] if highs.iloc[start] > lows.iloc[start] else lows.iloc[start]
            end_price = highs.iloc[end] if highs.iloc[end] > lows.iloc[end] else lows.iloc[end]

            # 向上笔
            if end_price > start_price:
                result.iloc[start:end+1, result.columns.get_loc('bi')] = 1
            # 向下笔
            else:
                result.iloc[start:end+1, result.columns.get_loc('bi')] = -1

        return result

    def find_zhongshu(self, df: pd.DataFrame, min_bi_count: int = 3) -> List[Dict]:
        """
        寻找中枢

        Args:
            df: 包含笔信息的DataFrame
            min_bi_count: 构成中枢所需的最少笔数，默认3

        Returns:
            中枢列表
        """
        if 'bi' not in df.columns:
            df = self.form_bi(df)

        zhongshu_list = []
        bi_sequence = df['bi'].tolist()
        price_data = df[['high', 'low']].values

        i = 0
        while i < len(bi_sequence) - 1:
            # 找到笔的起始
            if bi_sequence[i] == 0:
                i += 1
                continue

            current_bi = bi_sequence[i]
            bi_start = i
            bi_end = i

            # 找到这一笔的结束位置
            for j in range(i + 1, len(bi_sequence)):
                if bi_sequence[j] != current_bi:
                    bi_end = j - 1
                    break

            # 需要至少3笔才能形成中枢
            if bi_end - bi_start < min_bi_count - 1:
                i = bi_end + 1
                continue

            # 简单中枢识别：重叠区间
            # 取所有笔的高低点区间
            highs = []
            lows = []

            for k in range(bi_start, min(bi_end + 1, len(price_data))):
                highs.append(price_data[k][0])
                lows.append(price_data[k][1])

            if highs and lows:
                zhongshu_high = min(highs)
                zhongshu_low = max(lows)

                zhongshu_list.append({
                    'start_index': bi_start,
                    'end_index': bi_end,
                    'high': zhongshu_high,
                    'low': zhongshu_low,
                    'type': '中枢'
                })

            i = bi_end + 1

        return zhongshu_list

    def identify_buy_points(self, df: pd.DataFrame) -> Dict:
        """
        识别买点和卖点

        Args:
            df: 包含OHLC数据的DataFrame

        Returns:
            买卖点信息
        """
        result = df.copy()
        result = self.form_bi(result)

        buy_points = []
        sell_points = []

        # 获取当前价格状态
        latest = result.iloc[-1]

        # 笔的方向判断
        bi_values = result['bi'].values

        # 一买：下跌笔结束后第一个向上笔的起点
        # 二买：向上笔回调不破前低
        # 三买：向上笔突破前高后回调不破前高

        # 简化版本：基于通道和趋势判断
        if len(result) >= 20:
            ma20 = result['close'].rolling(20).mean()
            current_price = result['close'].iloc[-1]
            current_ma20 = ma20.iloc[-1]

            # 简单的买点判断
            if current_price > current_ma20:
                # 处于上升趋势
                buy_points.append({
                    'type': '二买',
                    'price': current_price,
                    'reason': '价格站上20日均线'
                })
            else:
                # 处于下降趋势
                buy_points.append({
                    'type': '一买',
                    'price': current_price,
                    'reason': '价格处于20日均线下方超卖'
                })

            # 简单的卖点判断
            if current_price < current_ma20:
                sell_points.append({
                    'type': '一卖',
                    'price': current_price,
                    'reason': '价格跌破20日均线'
                })

        return {
            'buy_points': buy_points,
            'sell_points': sell_points,
            'current_trend': 'UP' if latest.get('close', 0) > result['close'].rolling(20).mean().iloc[-1] else 'DOWN'
        }

    def analyze_wave(self, df: pd.DataFrame) -> Dict:
        """
        波浪分析（简化版）

        Args:
            df: OHLC数据

        Returns:
            波浪分析结果
        """
        result = df.copy()
        result = self.form_bi(result)

        # 计算最近的趋势
        bi_values = result['bi'].values
        recent_bi = bi_values[-10:] if len(bi_values) >= 10 else bi_values

        up_count = sum(1 for b in recent_bi if b == 1)
        down_count = sum(1 for b in recent_bi if b == -1)

        wave_count = up_count + down_count

        return {
            'wave_type': '推动浪' if up_count > down_count else '调整浪',
            'wave_count': wave_count,
            'strength': abs(up_count - down_count) / max(wave_count, 1)
        }

    def analyze(self, df: pd.DataFrame) -> Dict:
        """
        完整缠论分析

        Args:
            df: 原始OHLC数据

        Returns:
            分析结果字典
        """
        result = df.copy()

        # 笔分析
        result = self.form_bi(result)

        # 中枢
        zhongshu = self.find_zhongshu(result)

        # 买卖点
        buy_sell = self.identify_buy_points(result)

        # 波浪
        wave = self.analyze_wave(result)

        # 获取最新状态
        latest = result.iloc[-1] if len(result) > 0 else None
        ma20 = result['close'].rolling(20).mean().iloc[-1] if len(result) >= 20 else 0

        return {
            'current_trend': buy_sell.get('current_trend', 'UNKNOWN'),
            'bi_direction': int(latest['bi']) if latest is not None else 0,
            'zhongshu_count': len(zhongshu),
            'zhongshu_list': zhongshu[-3:] if len(zhongshu) > 3 else zhongshu,  # 最近3个中枢
            'buy_points': buy_sell.get('buy_points', []),
            'sell_points': buy_sell.get('sell_points', []),
            'wave_type': wave.get('wave_type', 'UNKNOWN'),
            'wave_strength': wave.get('strength', 0),
            'ma20': float(ma20),
            'support_level': float(ma20 * 0.95),  # 支撑位
            'resistance_level': float(ma20 * 1.05),  # 压力位
            'data': result.to_dict('records')
        }


def analyze_chan(df: pd.DataFrame, min_bars: int = 5) -> Dict:
    """
    快速进行缠论分析

    Args:
        df: 包含OHLC数据的DataFrame
        min_bars: 笔的最少K线数

    Returns:
        缠论分析结果
    """
    chan = ChanTheory(min_bars)
    return chan.analyze(df)


def find_zhongshu(df: pd.DataFrame) -> List[Dict]:
    """
    快速寻找中枢

    Args:
        df: OHLC数据

    Returns:
        中枢列表
    """
    chan = ChanTheory()
    return chan.find_zhongshu(df)


if __name__ == '__main__':
    import sys
    sys.path.append('..')

    from services.data_fetcher import DataFetcher

    fetcher = DataFetcher()
    df = fetcher.fetch_stock_daily('000001')

    # 测试缠论分析
    result = analyze_chan(df)
    print("缠论分析结果:")
    print(f"当前趋势: {result['current_trend']}")
    print(f"笔方向: {result['bi_direction']}")
    print(f"中枢数量: {result['zhongshu_count']}")
    print(f"买点: {result['buy_points']}")
    print(f"卖点: {result['sell_points']}")
    print(f"波浪类型: {result['wave_type']}")