"""
常用技术指标计算
包含MA、RSI、MACD、布林带等
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional


def calculate_ma(df: pd.DataFrame, periods: List[int] = [5, 10, 20, 60]) -> pd.DataFrame:
    """
    计算移动平均线

    Args:
        df: 包含收盘价的DataFrame，需有'close'列
        periods: 周期列表

    Returns:
        添加了MA列的DataFrame
    """
    result = df.copy()
    for period in periods:
        result[f'ma{period}'] = result['close'].rolling(window=period).mean()
    return result


def calculate_ema(df: pd.DataFrame, periods: List[int] = [12, 26]) -> pd.DataFrame:
    """
    计算指数移动平均线

    Args:
        df: 包含收盘价的DataFrame
        periods: 周期列表

    Returns:
        添加了EMA列的DataFrame
    """
    result = df.copy()
    for period in periods:
        result[f'ema{period}'] = result['close'].ewm(span=period, adjust=False).mean()
    return result


def calculate_rsi(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
    """
    计算相对强弱指标RSI

    Args:
        df: 包含收盘价的DataFrame
        period: RSI周期，默认14

    Returns:
        添加了'rsi'列的DataFrame
    """
    result = df.copy()

    delta = result['close'].diff()
    gain = delta.where(delta > 0, 0)
    loss = -delta.where(delta < 0, 0)

    avg_gain = gain.rolling(window=period).mean()
    avg_loss = loss.rolling(window=period).mean()

    rs = avg_gain / avg_loss
    result['rsi'] = 100 - (100 / (1 + rs))

    # 使用EMA方式更准确
    result['rsi'] = 100 - (100 / (1 + result['close'].pct_change().apply(
        lambda x: (x > 0) * x).ewm(span=period).mean() /
        (-result['close'].pct_change().apply(lambda x: (x < 0) * x)).ewm(span=period).mean()))

    return result


def calculate_macd(df: pd.DataFrame, fast: int = 12, slow: int = 26, signal: int = 9) -> pd.DataFrame:
    """
    计算MACD指标

    Args:
        df: 包含收盘价的DataFrame
        fast: 快线周期，默认12
        slow: 慢线周期，默认26
        signal: 信号线周期，默认9

    Returns:
        添加了macd, signal, histogram列的DataFrame
    """
    result = df.copy()

    # 计算EMA
    ema_fast = result['close'].ewm(span=fast, adjust=False).mean()
    ema_slow = result['close'].ewm(span=slow, adjust=False).mean()

    # DIF线
    result['macd'] = ema_fast - ema_slow

    # DEA线
    result['macd_signal'] = result['macd'].ewm(span=signal, adjust=False).mean()

    # 柱状图
    result['macd_histogram'] = result['macd'] - result['macd_signal']

    return result


def calculate_bollinger_bands(df: pd.DataFrame, period: int = 20, std_dev: float = 2.0) -> pd.DataFrame:
    """
    计算布林带

    Args:
        df: 包含收盘价的DataFrame
        period: 周期，默认20
        std_dev: 标准差倍数，默认2.0

    Returns:
        添加了bb_upper, bb_middle, bb_lower列的DataFrame
    """
    result = df.copy()

    result['bb_middle'] = result['close'].rolling(window=period).mean()
    std = result['close'].rolling(window=period).std()

    result['bb_upper'] = result['bb_middle'] + (std * std_dev)
    result['bb_lower'] = result['bb_middle'] - (std * std_dev)

    # 计算%B指标
    result['bb_percent'] = (result['close'] - result['bb_lower']) / (result['bb_upper'] - result['bb_lower'])

    # 计算带宽
    result['bb_width'] = (result['bb_upper'] - result['bb_lower']) / result['bb_middle']

    return result


def calculate_kdj(df: pd.DataFrame, period: int = 9, k_period: int = 3, d_period: int = 3) -> pd.DataFrame:
    """
    计算KDJ随机指标

    Args:
        df: 包含最高价、最低价、收盘价的DataFrame
        period: RSV周期，默认9
        k_period: K平滑周期，默认3
        d_period: D平滑周期，默认3

    Returns:
        添加了kdj_k, kdj_d, kdj_j列的DataFrame
    """
    result = df.copy()

    low_n = result['low'].rolling(window=period).min()
    high_n = result['high'].rolling(window=period).max()

    rsv = (result['close'] - low_n) / (high_n - low_n) * 100
    rsv = rsv.fillna(50)

    result['kdj_k'] = rsv.ewm(span=k_period, adjust=False).mean()
    result['kdj_d'] = result['kdj_k'].ewm(span=d_period, adjust=False).mean()
    result['kdj_j'] = 3 * result['kdj_k'] - 2 * result['kdj_d']

    return result


def calculate_atr(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
    """
    计算平均真实波幅ATR

    Args:
        df: 包含最高价、最低价、收盘价的DataFrame
        period: ATR周期，默认14

    Returns:
        添加了'atr'列的DataFrame
    """
    result = df.copy()

    high_low = result['high'] - result['low']
    high_close = np.abs(result['high'] - result['close'].shift(1))
    low_close = np.abs(result['low'] - result['close'].shift(1))

    tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    result['atr'] = tr.rolling(window=period).mean()

    return result


def calculate_obv(df: pd.DataFrame) -> pd.DataFrame:
    """
    计算能量潮OBV

    Args:
        df: 包含收盘价和成交量的DataFrame

    Returns:
        添加了'obv'列的DataFrame
    """
    result = df.copy()

    result['obv'] = (np.sign(result['close'].diff()) * result['volume']).fillna(0).cumsum()

    return result


def calculate_vwap(df: pd.DataFrame) -> pd.DataFrame:
    """
    计算成交量加权平均价VWAP

    Args:
        df: 包含最高价、最低价、收盘价和成交量的DataFrame

    Returns:
        添加了'vwap'列的DataFrame
    """
    result = df.copy()

    typical_price = (result['high'] + result['low'] + result['close']) / 3
    result['vwap'] = (typical_price * result['volume']).cumsum() / result['volume'].cumsum()

    return result


def calculate_all(df: pd.DataFrame) -> pd.DataFrame:
    """
    计算所有常用指标

    Args:
        df: 原始行情数据DataFrame

    Returns:
        添加了所有技术指标的DataFrame
    """
    result = df.copy()

    # MA
    result = calculate_ma(result)

    # EMA
    result = calculate_ema(result)

    # RSI
    result = calculate_rsi(result)

    # MACD
    result = calculate_macd(result)

    # 布林带
    result = calculate_bollinger_bands(result)

    # KDJ
    result = calculate_kdj(result)

    # ATR
    result = calculate_atr(result)

    # OBV
    result = calculate_obv(result)

    # VWAP
    result = calculate_vwap(result)

    return result


def get_latest_indicators(df: pd.DataFrame) -> Dict:
    """
    获取最新的技术指标值

    Args:
        df: 包含技术指标的DataFrame

    Returns:
        最新指标的字典
    """
    latest = df.iloc[-1]

    return {
        'close': float(latest.get('close', 0)),
        'ma5': float(latest.get('ma5', 0)),
        'ma10': float(latest.get('ma10', 0)),
        'ma20': float(latest.get('ma20', 0)),
        'ma60': float(latest.get('ma60', 0)),
        'rsi': float(latest.get('rsi', 50)),
        'macd': float(latest.get('macd', 0)),
        'macd_signal': float(latest.get('macd_signal', 0)),
        'macd_histogram': float(latest.get('macd_histogram', 0)),
        'bb_upper': float(latest.get('bb_upper', 0)),
        'bb_middle': float(latest.get('bb_middle', 0)),
        'bb_lower': float(latest.get('bb_lower', 0)),
        'kdj_k': float(latest.get('kdj_k', 50)),
        'kdj_d': float(latest.get('kdj_d', 50)),
        'kdj_j': float(latest.get('kdj_j', 50)),
        'atr': float(latest.get('atr', 0)),
    }


if __name__ == '__main__':
    # 测试
    import sys
    sys.path.append('..')

    from services.data_fetcher import DataFetcher

    fetcher = DataFetcher()
    df = fetcher.fetch_stock_daily('000001')

    result = calculate_all(df)
    print(result.tail())

    indicators = get_latest_indicators(result)
    print(indicators)