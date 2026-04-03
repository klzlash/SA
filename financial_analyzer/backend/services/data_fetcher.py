"""
数据采集模块 - 多数据源版本
支持：akshare(优先) → baostock(备用) → 模拟数据
"""
import time
import random
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Optional, List, Dict

# 尝试导入akshare
try:
    import akshare as ak
    AKSHARE_AVAILABLE = True
except ImportError:
    AKSHARE_AVAILABLE = False

# 尝试导入baostock
try:
    import baostock as bs
    BOASTOCK_AVAILABLE = True
except ImportError:
    BOASTOCK_AVAILABLE = False

# User-Agent池
USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
]

# 实时行情缓存 (20分钟TTL)
_realtime_cache = {
    'data': None,
    'timestamp': 0,
    'ttl': 1200
}


class DataFetcher:
    """数据采集器 - 多数据源版本"""

    def __init__(self):
        self.cache = {}
        self.last_request_time = 0
        self.min_request_interval = 2
        self._baostock_logged_in = False

    def _enforce_rate_limit(self):
        """强制请求间隔"""
        current_time = time.time()
        elapsed = current_time - self.last_request_time
        if elapsed < self.min_request_interval:
            sleep_time = self.min_request_interval - elapsed + random.uniform(0, 1)
            time.sleep(sleep_time)
        self.last_request_time = current_time

    def format_symbol(self, symbol: str) -> str:
        """格式化股票代码"""
        symbol = symbol.strip().lower()
        if not symbol.startswith(('sh', 'sz', 'bj')):
            if symbol.startswith('6'):
                return f"sh{symbol}"
            elif symbol.startswith(('0', '3')):
                return f"sz{symbol}"
            elif symbol.startswith(('8', '4')):
                return f"bj{symbol}"
        return symbol

    def _normalize_code(self, symbol: str) -> str:
        """标准化代码 (600519 -> sh.600519)"""
        symbol = symbol.strip().lower()
        # 去掉已有的 sh/sz 前缀
        if symbol.startswith('sh'):
            code = symbol[2:]
            return f"sh.{code}"
        elif symbol.startswith('sz'):
            code = symbol[2:]
            return f"sz.{code}"
        # 6开头是上海，0/3开头是深圳
        elif symbol.startswith('6'):
            return f"sh.{symbol}"
        elif symbol.startswith(('0', '3')):
            return f"sz.{symbol}"
        return symbol

    def fetch_stock_daily(self, symbol: str, start_date: str = None, end_date: str = None,
                          adjust: str = "qfq") -> pd.DataFrame:
        """
        获取A股日线数据 - 多数据源版本
        """
        # 默认日期范围
        if not start_date:
            start_date = (datetime.now() - timedelta(days=365)).strftime("%Y-%m-%d")
        if not end_date:
            end_date = datetime.now().strftime("%Y-%m-%d")

        # 尝试akshare
        if AKSHARE_AVAILABLE:
            try:
                df = self._fetch_from_akshare(symbol, start_date, end_date, adjust)
                if df is not None and not df.empty:
                    print(f"[akshare] 获取 {symbol} 数据成功: {len(df)} 条")
                    return df
            except Exception as e:
                print(f"[akshare] 获取 {symbol} 失败: {e}")

        # 尝试baostock
        if BOASTOCK_AVAILABLE:
            try:
                df = self._fetch_from_baostock(symbol, start_date, end_date)
                if df is not None and not df.empty:
                    print(f"[baostock] 获取 {symbol} 数据成功: {len(df)} 条")
                    return df
            except Exception as e:
                print(f"[baostock] 获取 {symbol} 失败: {e}")

        # 使用模拟数据
        print(f"[模拟数据] 使用模拟数据: {symbol}")
        return self._generate_mock_data(symbol, start_date, end_date)

    def _fetch_from_akshare(self, symbol: str, start_date: str, end_date: str, adjust: str) -> Optional[pd.DataFrame]:
        """从akshare获取数据"""
        self._enforce_rate_limit()

        start_str = start_date.replace('-', '')
        end_str = end_date.replace('-', '')

        df = ak.stock_zh_a_hist(
            symbol=symbol,
            period="daily",
            start_date=start_str,
            end_date=end_str,
            adjust=adjust
        )

        if df is None or df.empty:
            return None

        # 重命名列
        column_map = {
            '日期': 'date', '开盘': 'open', '收盘': 'close',
            '最高': 'high', '最低': 'low', '成交量': 'volume',
            '成交额': 'amount'
        }
        df = df.rename(columns=column_map)
        df['date'] = pd.to_datetime(df['date']).dt.strftime('%Y-%m-%d')

        # 转换数值类型
        for col in ['open', 'high', 'low', 'close', 'volume']:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')

        return df

    def _fetch_from_baostock(self, symbol: str, start_date: str, end_date: str) -> Optional[pd.DataFrame]:
        """从baostock获取数据"""
        self._enforce_rate_limit()

        # 登录baostock
        if not self._baostock_logged_in:
            lg = bs.login()
            if lg.error_code != '0':
                raise Exception(f"baostock登录失败: {lg.error_msg}")
            self._baostock_logged_in = True
            print("[baostock] 登录成功")

        # 转换代码格式
        bs_code = self._normalize_code(symbol)

        # 获取数据
        fields = "date,code,open,high,low,close,volume"
        rs = bs.query_history_k_data_plus(bs_code, fields, start_date, end_date)

        data_list = []
        while rs.next():
            data_list.append(rs.get_row_data())

        if not data_list:
            return None

        df = pd.DataFrame(data_list, columns=fields.split(','))

        # 转换类型
        for col in ['open', 'high', 'low', 'close', 'volume']:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')

        return df

    def _generate_mock_data(self, symbol: str, start_date: str, end_date: str) -> pd.DataFrame:
        """生成模拟数据"""
        start = datetime.strptime(start_date, "%Y-%m-%d")
        end = datetime.strptime(end_date, "%Y-%m-%d")
        dates = pd.date_range(start, end, freq='B')

        # 基于股票代码生成不同价格
        code_num = int(''.join(filter(str.isdigit, symbol))[:4] or '1')
        base_price = 5 + (code_num % 100) * 0.5

        data = {
            'date': dates.strftime('%Y-%m-%d'),
            'open': base_price + np.random.randn(len(dates)) * base_price * 0.02,
            'high': base_price + np.random.randn(len(dates)) * base_price * 0.03 + base_price * 0.02,
            'low': base_price + np.random.randn(len(dates)) * base_price * 0.03 - base_price * 0.02,
            'close': base_price + np.random.randn(len(dates)) * base_price * 0.02,
            'volume': np.random.randint(1000000, 10000000, len(dates)),
            'amount': np.random.randint(10000000, 100000000, len(dates))
        }

        return pd.DataFrame(data)

    def fetch_stock_info(self, symbol: str) -> Dict:
        """获取股票基本信息"""
        if not AKSHARE_AVAILABLE:
            return {'code': symbol, 'name': f'股票{symbol}', 'market': 'SZ', 'industry': '未知'}

        try:
            self._enforce_rate_limit()
            symbol_fmt = self.format_symbol(symbol)
            df = ak.stock_individual_info_em(symbol=symbol_fmt)
            info = {'code': symbol}
            for _, row in df.iterrows():
                info[row['item']] = row['value']

            return {
                'code': symbol,
                'name': info.get('股票名称', ''),
                'market': 'SH' if symbol_fmt.startswith('sh') else 'SZ',
                'industry': info.get('所属行业', ''),
                'list_date': info.get('上市日期', '')
            }
        except Exception as e:
            print(f"获取股票信息失败: {e}")
            return {'code': symbol, 'name': f'股票{symbol}', 'market': 'SZ', 'industry': '未知'}

    def fetch_realtime_quotes(self, symbols: List[str]) -> List[Dict]:
        """获取实时行情"""
        if not AKSHARE_AVAILABLE:
            return []

        try:
            current_time = time.time()

            # 使用缓存
            if (_realtime_cache['data'] is not None and
                current_time - _realtime_cache['timestamp'] < _realtime_cache['ttl']):
                df = _realtime_cache['data']
            else:
                self._enforce_rate_limit()
                df = ak.stock_zh_a_spot_em()
                _realtime_cache['data'] = df
                _realtime_cache['timestamp'] = current_time

            # 过滤股票
            result = []
            for symbol in symbols:
                code = ''.join(filter(str.isdigit, symbol))
                row = df[df['代码'] == code]
                if not row.empty:
                    r = row.iloc[0]
                    result.append({
                        'code': symbol,
                        'name': r.get('名称', ''),
                        'price': float(r.get('最新价', 0) or 0),
                        'change_pct': float(r.get('涨跌幅', 0) or 0),
                        'volume': int(r.get('成交量', 0) or 0),
                    })

            return result
        except Exception as e:
            print(f"获取实时行情失败: {e}")
            return []

    def fetch_stock_financial(self, symbol: str) -> List[Dict]:
        """获取财务数据"""
        if not AKSHARE_AVAILABLE:
            return [{'report_date': '2024-12-31', 'report_type': '年报',
                     'revenue': 1000000000, 'net_profit': 100000000,
                     'roe': 0.15, 'gross_margin': 0.30}]

        try:
            self._enforce_rate_limit()
            symbol_fmt = self.format_symbol(symbol)
            df = ak.stock_financial_abstract_ths(symbol=symbol_fmt)

            results = []
            for _, row in df.iterrows():
                results.append({
                    'report_date': row.get('报告日期', ''),
                    'report_type': row.get('报告类型', ''),
                    'revenue': row.get('营业收入', 0),
                    'net_profit': row.get('净利润', 0),
                    'roe': row.get('净资产收益率', 0),
                    'gross_margin': row.get('毛利率', 0)
                })
            return results
        except Exception as e:
            print(f"获取财务数据失败: {e}")
            return []

    def fetch_stock_list(self, market: str = 'A股') -> pd.DataFrame:
        """获取股票列表"""
        if not AKSHARE_AVAILABLE:
            return pd.DataFrame()

        try:
            self._enforce_rate_limit()
            return ak.stock_info_a_code_name()
        except:
            return pd.DataFrame()


# 便捷函数
def fetch_stock_daily(symbol: str, start_date: str = None, end_date: str = None) -> pd.DataFrame:
    return DataFetcher().fetch_stock_daily(symbol, start_date, end_date)


def fetch_realtime_quotes(symbols: List[str]) -> List[Dict]:
    return DataFetcher().fetch_realtime_quotes(symbols)


if __name__ == '__main__':
    fetcher = DataFetcher()
    df = fetcher.fetch_stock_daily('600519')
    print(df.head())