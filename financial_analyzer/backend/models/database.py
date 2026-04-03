"""
SQLite数据库连接与初始化模块
"""
import os
import sqlite3
from datetime import datetime
from contextlib import contextmanager
from typing import Optional, List, Dict, Any

# 数据库路径
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, 'data', 'stocks.db')

def get_db_path():
    """获取数据库路径"""
    db_dir = os.path.dirname(DB_PATH)
    if not os.path.exists(db_dir):
        os.makedirs(db_dir)
    return DB_PATH

@contextmanager
def get_connection():
    """获取数据库连接（上下文管理器）"""
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def init_db():
    """初始化数据库表"""
    with get_connection() as conn:
        cursor = conn.cursor()

        # 股票基本信息
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS stocks (
                code VARCHAR(10) PRIMARY KEY,
                name VARCHAR(50),
                market VARCHAR(10),
                industry VARCHAR(50),
                list_date DATE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # 日线行情数据
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS daily_prices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code VARCHAR(10),
                date DATE,
                open DECIMAL(10,2),
                high DECIMAL(10,2),
                low DECIMAL(10,2),
                close DECIMAL(10,2),
                volume BIGINT,
                amount DECIMAL(20,2),
                UNIQUE(code, date)
            )
        ''')

        # 财务数据
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS financial_data (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code VARCHAR(10),
                report_date DATE,
                report_type VARCHAR(20),
                revenue DECIMAL(20,2),
                net_profit DECIMAL(20,2),
                total_assets DECIMAL(20,2),
                total_liabilities DECIMAL(20,2),
                roe DECIMAL(10,4),
                gross_margin DECIMAL(10,4),
                pe DECIMAL(10,2),
                pb DECIMAL(10,2),
                UNIQUE(code, report_date, report_type)
            )
        ''')

        # 交易信号
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS signals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code VARCHAR(10),
                signal_type VARCHAR(20),
                source VARCHAR(30),
                entry_price DECIMAL(10,2),
                stop_loss DECIMAL(10,2),
                take_profit DECIMAL(10,2),
                strength INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_active BOOLEAN DEFAULT TRUE
            )
        ''')

        # 热点新闻
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS hot_topics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title VARCHAR(200),
                content TEXT,
                source VARCHAR(50),
                published_at DATETIME,
                sentiment_score DECIMAL(5,4),
                related_codes TEXT,
                keywords TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # 用户自选股
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS watchlist (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id VARCHAR(50),
                code VARCHAR(10),
                added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, code)
            )
        ''')

        # 系统配置
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS config (
                key VARCHAR(50) PRIMARY KEY,
                value TEXT,
                updated_at TIMESTAMP
            )
        ''')

        # 创建索引
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_daily_prices_code_date ON daily_prices(code, date)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_signals_code_created ON signals(code, created_at)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_financial_code_date ON financial_data(code, report_date)')

        conn.commit()

# ==================== 股票操作 ====================

def get_all_stocks() -> List[Dict]:
    """获取所有股票"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM stocks ORDER BY code')
        return [dict(row) for row in cursor.fetchall()]

def add_stock(code: str, name: str, market: str = None, industry: str = None) -> bool:
    """添加股票"""
    with get_connection() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute(
                'INSERT OR REPLACE INTO stocks (code, name, market, industry) VALUES (?, ?, ?, ?)',
                (code, name, market, industry)
            )
            return True
        except Exception:
            return False

def get_stock(code: str) -> Optional[Dict]:
    """获取单个股票信息"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM stocks WHERE code = ?', (code,))
        row = cursor.fetchone()
        return dict(row) if row else None

# ==================== 行情数据操作 ====================

def add_daily_prices(code: str, prices: List[Dict]) -> bool:
    """批量添加日线数据"""
    with get_connection() as conn:
        cursor = conn.cursor()
        for p in prices:
            cursor.execute('''
                INSERT OR REPLACE INTO daily_prices
                (code, date, open, high, low, close, volume, amount)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (code, p['date'], p['open'], p['high'], p['low'], p['close'], p['volume'], p.get('amount', 0)))
        return True

def get_daily_prices(code: str, start_date: str = None, end_date: str = None, limit: int = None) -> List[Dict]:
    """获取日线数据"""
    with get_connection() as conn:
        cursor = conn.cursor()
        query = 'SELECT * FROM daily_prices WHERE code = ?'
        params = [code]

        if start_date:
            query += ' AND date >= ?'
            params.append(start_date)
        if end_date:
            query += ' AND date <= ?'
            params.append(end_date)

        query += ' ORDER BY date ASC'

        if limit:
            query += f' LIMIT {limit}'

        cursor.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]

# ==================== 财务数据操作 ====================

def add_financial_data(code: str, data: List[Dict]) -> bool:
    """添加财务数据"""
    with get_connection() as conn:
        cursor = conn.cursor()
        for d in data:
            cursor.execute('''
                INSERT OR REPLACE INTO financial_data
                (code, report_date, report_type, revenue, net_profit, total_assets,
                 total_liabilities, roe, gross_margin, pe, pb)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (code, d.get('report_date'), d.get('report_type'), d.get('revenue'),
                  d.get('net_profit'), d.get('total_assets'), d.get('total_liabilities'),
                  d.get('roe'), d.get('gross_margin'), d.get('pe'), d.get('pb')))
        return True

def get_financial_data(code: str, limit: int = 10) -> List[Dict]:
    """获取财务数据"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            'SELECT * FROM financial_data WHERE code = ? ORDER BY report_date DESC LIMIT ?',
            (code, limit)
        )
        return [dict(row) for row in cursor.fetchall()]

# ==================== 信号操作 ====================

def add_signal(code: str, signal_type: str, source: str, entry_price: float,
               stop_loss: float = None, take_profit: float = None, strength: int = 50) -> bool:
    """添加交易信号"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO signals (code, signal_type, source, entry_price, stop_loss, take_profit, strength)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (code, signal_type, source, entry_price, stop_loss, take_profit, strength))
        return True

def get_signals(code: str = None, signal_type: str = None, limit: int = 50) -> List[Dict]:
    """获取交易信号"""
    with get_connection() as conn:
        cursor = conn.cursor()
        query = 'SELECT * FROM signals WHERE is_active = 1'
        params = []

        if code:
            query += ' AND code = ?'
            params.append(code)
        if signal_type:
            query += ' AND signal_type = ?'
            params.append(signal_type)

        query += ' ORDER BY created_at DESC LIMIT ?'
        params.append(limit)

        cursor.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]

def deactivate_old_signals(code: str):
    """停用旧信号"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('UPDATE signals SET is_active = 0 WHERE code = ? AND is_active = 1', (code,))

# ==================== 热点话题操作 ====================

def add_hot_topic(topic: Dict) -> bool:
    """添加热点话题"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO hot_topics (title, content, source, published_at, sentiment_score, related_codes, keywords)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (topic.get('title'), topic.get('content'), topic.get('source'),
              topic.get('published_at'), topic.get('sentiment_score'),
              topic.get('related_codes'), topic.get('keywords')))
        return True

def get_hot_topics(limit: int = 20) -> List[Dict]:
    """获取热点话题"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM hot_topics ORDER BY published_at DESC LIMIT ?', (limit,))
        return [dict(row) for row in cursor.fetchall()]

def get_related_topics(code: str, limit: int = 10) -> List[Dict]:
    """获取股票相关的热点"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            'SELECT * FROM hot_topics WHERE related_codes LIKE ? ORDER BY published_at DESC LIMIT ?',
            (f'%{code}%', limit)
        )
        return [dict(row) for row in cursor.fetchall()]

# ==================== 自选股操作 ====================

def add_to_watchlist(user_id: str, code: str) -> bool:
    """添加自选股"""
    with get_connection() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute('INSERT INTO watchlist (user_id, code) VALUES (?, ?)', (user_id, code))
            return True
        except sqlite3.IntegrityError:
            return False

def remove_from_watchlist(user_id: str, code: str) -> bool:
    """删除自选股"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('DELETE FROM watchlist WHERE user_id = ? AND code = ?', (user_id, code))
        return cursor.rowcount > 0

def get_watchlist(user_id: str = 'default') -> List[Dict]:
    """获取自选股列表"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT s.* FROM stocks s
            JOIN watchlist w ON s.code = w.code
            WHERE w.user_id = ?
            ORDER BY w.added_at DESC
        ''', (user_id,))
        return [dict(row) for row in cursor.fetchall()]

# ==================== 配置操作 ====================

def set_config(key: str, value: str) -> bool:
    """设置配置"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            'INSERT OR REPLACE INTO config (key, value, updated_at) VALUES (?, ?, ?)',
            (key, value, datetime.now())
        )
        return True

def get_config(key: str) -> Optional[str]:
    """获取配置"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT value FROM config WHERE key = ?', (key,))
        row = cursor.fetchone()
        return row['value'] if row else None


if __name__ == '__main__':
    init_db()
    print(f"数据库初始化完成: {get_db_path()}")