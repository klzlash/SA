"""
海龟交易法则实现
包含唐奇安通道、ATR计算、入出场信号
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple


class TurtleTrader:
    """海龟交易法则"""

    def __init__(self, entry_period: int = 20, exit_period: int = 10,
                 atr_period: int = 14, risk_level: float = 2.0):
        """
        初始化海龟交易法则

        Args:
            entry_period: 入场周期（唐奇安通道上轨），默认20
            exit_period: 出场周期（唐奇安通道下轨），默认10
            atr_period: ATR周期，默认14
            risk_level: 风险倍数（用于止损），默认2.0
        """
        self.entry_period = entry_period
        self.exit_period = exit_period
        self.atr_period = atr_period
        self.risk_level = risk_level

    def calculate_donchian_channels(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        计算唐奇安通道

        Args:
            df: 包含high、low列的DataFrame

        Returns:
            添加了通道数据的DataFrame
        """
        result = df.copy()

        # 上轨：entry_period周期的最高价
        result['upper_channel'] = result['high'].rolling(window=self.entry_period).max()

        # 下轨：exit_period周期的最低价
        result['lower_channel'] = result['low'].rolling(window=self.exit_period).min()

        # 中轨
        result['middle_channel'] = (result['upper_channel'] + result['lower_channel']) / 2

        return result

    def calculate_atr(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        计算真实波幅ATR

        Args:
            df: 包含high、low、close列的DataFrame

        Returns:
            添加了ATR列的DataFrame
        """
        result = df.copy()

        high_low = result['high'] - result['low']
        high_close = np.abs(result['high'] - result['close'].shift(1))
        low_close = np.abs(result['low'] - result['close'].shift(1))

        # True Range
        tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)

        # ATR
        result['atr'] = tr.rolling(window=self.atr_period).mean()

        # ATR倍数用于仓位计算
        result['atr_multiplier'] = result['atr'] * self.risk_level

        return result

    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        生成交易信号

        Args:
            df: 包含OHLC数据的DataFrame

        Returns:
            添加了交易信号的DataFrame
        """
        result = df.copy()
        result = self.calculate_donchian_channels(result)
        result = self.calculate_atr(result)

        # 初始化信号列
        result['turtle_signal'] = 0  # 1=买入, -1=卖出, 0=无信号
        result['signal_type'] = 'HOLD'

        # 生成信号
        for i in range(1, len(result)):
            # 获取前一周期的上轨和下轨
            prev_upper = result.iloc[i-1].get('upper_channel', 0)
            prev_lower = result.iloc[i-1].get('lower_channel', 0)
            current_close = result.iloc[i]['close']
            prev_close = result.iloc[i-1]['close']

            # 入场信号：价格突破唐奇安通道上轨
            if pd.notna(prev_upper) and current_close > prev_upper and prev_close <= prev_upper:
                result.iloc[i, result.columns.get_loc('turtle_signal')] = 1
                result.iloc[i, result.columns.get_loc('signal_type')] = 'BUY'

            # 出场信号：价格跌破唐奇安通道下轨
            elif pd.notna(prev_lower) and current_close < prev_lower and prev_close >= prev_lower:
                result.iloc[i, result.columns.get_loc('turtle_signal')] = -1
                result.iloc[i, result.columns.get_loc('signal_type')] = 'SELL'

        return result

    def calculate_position_size(self, price: float, atr: float,
                                account_value: float = 100000,
                                risk_percent: float = 0.02) -> int:
        """
        计算仓位大小

        Args:
            price: 当前价格
            atr: ATR值
            account_value: 账户总值
            risk_percent: 风险百分比，默认2%

        Returns:
            仓位股数
        """
        risk_amount = account_value * risk_percent
        risk_per_share = atr * self.risk_level

        if risk_per_share > 0:
            position_size = int(risk_amount / risk_per_share)
        else:
            position_size = 0

        return position_size

    def calculate_stop_loss(self, entry_price: float, atr: float, is_long: bool = True) -> float:
        """
        计算止损价格

        Args:
            entry_price: 入场价格
            atr: ATR值
            is_long: 是否做多

        Returns:
            止损价格
        """
        stop_distance = atr * self.risk_level

        if is_long:
            return entry_price - stop_distance
        else:
            return entry_price + stop_distance

    def calculate_take_profit(self, entry_price: float, atr: float,
                              is_long: bool = True, reward_risk: float = 2.0) -> float:
        """
        计算止盈价格

        Args:
            entry_price: 入场价格
            atr: ATR值
            is_long: 是否做多
            reward_risk: 盈亏比，默认2.0

        Returns:
            止盈价格
        """
        profit_distance = atr * self.risk_level * reward_risk

        if is_long:
            return entry_price + profit_distance
        else:
            return entry_price - profit_distance

    def analyze(self, df: pd.DataFrame) -> Dict:
        """
        完整分析

        Args:
            df: 原始行情数据

        Returns:
            分析结果字典
        """
        result = self.generate_signals(df.copy())

        # 获取最新数据
        latest = result.iloc[-1] if len(result) > 0 else None

        # 获取最近的买入信号
        buy_signals = result[result['turtle_signal'] == 1]
        last_buy = buy_signals.iloc[-1] if len(buy_signals) > 0 else None

        # 获取最近的卖出信号
        sell_signals = result[result['turtle_signal'] == -1]
        last_sell = sell_signals.iloc[-1] if len(sell_signals) > 0 else None

        # 当前持仓状态判断
        current_position = 'OUT'
        if last_buy is not None and last_sell is not None:
            current_position = 'LONG' if last_buy.name > last_sell.name else 'OUT'
        elif last_buy is not None:
            current_position = 'LONG'

        return {
            'current_position': current_position,
            'entry_period': self.entry_period,
            'exit_period': self.exit_period,
            'atr_period': self.atr_period,
            'current_price': float(latest['close']) if latest is not None else 0,
            'upper_channel': float(latest['upper_channel']) if latest is not None else 0,
            'lower_channel': float(latest['lower_channel']) if latest is not None else 0,
            'atr': float(latest['atr']) if latest is not None else 0,
            'stop_loss': float(self.calculate_stop_loss(
                latest['close'], latest['atr'], True
            )) if latest is not None else 0,
            'take_profit': float(self.calculate_take_profit(
                latest['close'], latest['atr'], True
            )) if latest is not None else 0,
            'last_buy_date': latest['date'] if last_buy is not None else None,
            'last_sell_date': latest['date'] if last_sell is not None else None,
            'signals_count': len(buy_signals) + len(sell_signals),
            'data': result.to_dict('records')
        }


def calculate_turtle_signals(df: pd.DataFrame, entry_period: int = 20,
                              exit_period: int = 10, atr_period: int = 14) -> Dict:
    """
    快速计算海龟交易信号

    Args:
        df: 包含OHLC数据的DataFrame
        entry_period: 入场周期
        exit_period: 出场周期
        atr_period: ATR周期

    Returns:
        信号结果字典
    """
    turtle = TurtleTrader(entry_period, exit_period, atr_period)
    return turtle.analyze(df)


def calculate_donchian_channels(df: pd.DataFrame, entry_period: int = 20,
                                 exit_period: int = 10) -> pd.DataFrame:
    """
    快速计算唐奇安通道

    Args:
        df: 包含high、low列的DataFrame
        entry_period: 入场周期
        exit_period: 出场周期

    Returns:
        包含通道数据的DataFrame
    """
    turtle = TurtleTrader(entry_period, exit_period)
    return turtle.calculate_donchian_channels(df)


if __name__ == '__main__':
    import sys
    sys.path.append('..')

    from services.data_fetcher import DataFetcher

    fetcher = DataFetcher()
    df = fetcher.fetch_stock_daily('000001')

    # 测试海龟交易法则
    result = calculate_turtle_signals(df)
    print("分析结果:")
    print(f"当前持仓: {result['current_position']}")
    print(f"当前价格: {result['current_price']:.2f}")
    print(f"唐奇安上轨: {result['upper_channel']:.2f}")
    print(f"唐奇安下轨: {result['lower_channel']:.2f}")
    print(f"ATR: {result['atr']:.4f}")
    print(f"止损价: {result['stop_loss']:.2f}")
    print(f"止盈价: {result['take_profit']:.2f}")