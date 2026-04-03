"""
热点追踪模块
包含新闻采集、关键词提取、情感分析、热点与标的关联
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional
from datetime import datetime, timedelta
import json
import re

# 尝试导入jieba进行中文分词
try:
    import jieba
    import jieba.analyse
    JIEBA_AVAILABLE = True
except ImportError:
    JIEBA_AVAILABLE = False


class HotTopicTracker:
    """热点追踪器"""

    def __init__(self, keywords: List[str] = None):
        """
        初始化热点追踪器

        Args:
            keywords: 自定义关键词列表
        """
        self.keywords = keywords or []
        self.default_keywords = [
            'A股', '股市', '涨停', '跌停', '牛市', '熊市',
            'IPO', '科创板', '创业板', '北交所',
            '新能源', '人工智能', '芯片', '医药', '白酒'
        ]

    def fetch_news(self, symbol: str = None, limit: int = 20) -> List[Dict]:
        """
        获取财经新闻

        Args:
            symbol: 股票代码（可选）
            limit: 返回条数

        Returns:
            新闻列表
        """
        # 模拟新闻数据（实际应用中可接入财经新闻API）
        news_list = self._generate_mock_news()

        if symbol:
            # 过滤相关股票
            news_list = [n for n in news_list if symbol in n.get('related_codes', [])]

        return news_list[:limit]

    def _generate_mock_news(self) -> List[Dict]:
        """生成模拟新闻数据"""
        mock_news = [
            {
                'title': 'A股市场今日走势强劲，多板块轮动上涨',
                'content': '今日A股市场表现强势，沪指收盘上涨1.5%，深成指上涨2.0%。板块方面，新能源、半导体、医药等热门板块轮动上涨，市场情绪明显回暖。',
                'source': '财经网',
                'published_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'sentiment_score': 0.7,
                'related_codes': ['000001', '600519'],
                'keywords': ['A股', '上涨', '新能源', '半导体']
            },
            {
                'title': '央行降准释放流动性，利好股市',
                'content': '中国人民银行宣布降准25个基点，释放长期流动性约5000亿元。此举有望为股市提供增量资金，对券商、银行等板块形成直接利好。',
                'source': '证券时报',
                'published_at': (datetime.now() - timedelta(hours=2)).strftime('%Y-%m-%d %H:%M:%S'),
                'sentiment_score': 0.8,
                'related_codes': ['601398', '600030'],
                'keywords': ['央行', '降准', '流动性', '银行']
            },
            {
                'title': '新能源车销量创新高，产业链迎来机遇',
                'content': '最新数据显示，上月新能源汽车销量同比增长80%，创历史新高。分析师认为，随着技术进步和成本下降，新能源汽车渗透率将继续提升。',
                'source': '中国证券报',
                'published_at': (datetime.now() - timedelta(hours=4)).strftime('%Y-%m-%d %H:%M:%S'),
                'sentiment_score': 0.9,
                'related_codes': ['300750', '002594'],
                'keywords': ['新能源', '汽车', '销量', '增长']
            },
            {
                'title': '半导体行业景气度回升，国产替代加速',
                'content': '受下游需求回暖带动，半导体行业景气度持续回升。国产替代进程加速，龙头公司订单饱满，业绩有望持续改善。',
                'source': '上海证券报',
                'published_at': (datetime.now() - timedelta(hours=6)).strftime('%Y-%m-%d %H:%M:%S'),
                'sentiment_score': 0.6,
                'related_codes': ['688981', '603986'],
                'keywords': ['半导体', '国产替代', '景气', '订单']
            },
            {
                'title': '医药板块估值处于低位，投资价值显现',
                'content': '经过前期调整，医药板块估值已处于历史低位。随着人口老龄化加剧和医疗需求增长，医药行业长期投资价值显现。',
                'source': '第一财经',
                'published_at': (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d %H:%M:%S'),
                'sentiment_score': 0.5,
                'related_codes': ['600276', '300003'],
                'keywords': ['医药', '估值', '低位', '投资']
            },
            {
                'title': '白酒消费复苏，高端品牌表现亮眼',
                'content': '春节临近，白酒消费需求明显复苏。高端白酒品牌销售表现亮眼，经销商库存处于低位，行业景气度有望延续。',
                'source': '界面新闻',
                'published_at': (datetime.now() - timedelta(days=1, hours=3)).strftime('%Y-%m-%d %H:%M:%S'),
                'sentiment_score': 0.7,
                'related_codes': ['600519', '000858'],
                'keywords': ['白酒', '消费', '春节', '高端']
            },
            {
                'title': '人工智能应用加速落地，相关概念股活跃',
                'content': '随着大模型技术成熟，AI应用正在加速落地。智能客服、图像生成、自动驾驶等领域商业化进程提速，相关概念股持续活跃。',
                'source': '科创板日报',
                'published_at': (datetime.now() - timedelta(days=1, hours=6)).strftime('%Y-%m-%d %H:%M:%S'),
                'sentiment_score': 0.8,
                'related_codes': ['688256', '300750'],
                'keywords': ['人工智能', 'AI', '大模型', '应用']
            },
            {
                'title': '房地产市场政策持续优化，行业有望企稳',
                'content': '多地出台房地产优化政策，包括限购松绑、房贷利率下调等。分析师认为，政策持续发力有助于房地产市场企稳回暖。',
                'source': '经济参考报',
                'published_at': (datetime.now() - timedelta(days=2)).strftime('%Y-%m-%d %H:%M:%S'),
                'sentiment_score': 0.4,
                'related_codes': ['000002', '600048'],
                'keywords': ['房地产', '政策', '松绑', '利率']
            },
            {
                'title': '券商板块估值修复，关注结构性机会',
                'content': '市场交投活跃带动券商业绩改善，板块估值处于历史低位。分析师建议关注财富管理转型领先的头部券商。',
                'source': '证券日报',
                'published_at': (datetime.now() - timedelta(days=2, hours=3)).strftime('%Y-%m-%d %H:%M:%S'),
                'sentiment_score': 0.6,
                'related_codes': ['600030', '601688'],
                'keywords': ['券商', '估值', '业绩', '财富管理']
            },
            {
                'title': '芯片短缺缓解，汽车行业产能恢复',
                'content': '随着芯片供应逐步缓解，汽车行业产能持续恢复。数据显示，上月汽车销量同比增长15%，行业景气度回升。',
                'source': '汽车之家',
                'published_at': (datetime.now() - timedelta(days=2, hours=6)).strftime('%Y-%m-%d %H:%M:%S'),
                'sentiment_score': 0.5,
                'related_codes': ['600104', '601238'],
                'keywords': ['芯片', '汽车', '产能', '销量']
            }
        ]
        return mock_news

    def extract_keywords(self, text: str, top_k: int = 10) -> List[str]:
        """
        提取关键词

        Args:
            text: 文本内容
            top_k: 返回前k个关键词

        Returns:
            关键词列表
        """
        if not JIEBA_AVAILABLE:
            # 简单的关键词匹配
            keywords = []
            all_keywords = self.default_keywords + self.keywords
            for kw in all_keywords:
                if kw in text:
                    keywords.append(kw)
            return keywords[:top_k]

        # 使用jieba提取关键词
        keywords = jieba.analyse.extract_tags(text, topK=top_k, withWeight=False)
        return keywords

    def analyze_sentiment(self, text: str) -> float:
        """
        情感分析

        Args:
            text: 文本内容

        Returns:
            情感分数（-1到1）
        """
        # 简化版情感分析（基于关键词）
        positive_words = ['上涨', '利好', '增长', '突破', '创新', '景气', '复苏', '回暖', '强势', '亮眼']
        negative_words = ['下跌', '利空', '风险', '亏损', '减持', '大跌', '崩盘', '危机', '萎缩']

        score = 0
        for word in positive_words:
            if word in text:
                score += 0.1

        for word in negative_words:
            if word in text:
                score -= 0.1

        # 归一化到-1到1
        return max(-1, min(1, score))

    def get_hot_keywords(self, limit: int = 10) -> List[Dict]:
        """
        获取热点关键词统计

        Args:
            limit: 返回数量

        Returns:
            关键词统计列表
        """
        news = self.fetch_news(limit=50)

        keyword_count = {}
        for n in news:
            for kw in n.get('keywords', []):
                keyword_count[kw] = keyword_count.get(kw, 0) + 1

        # 排序
        sorted_keywords = sorted(keyword_count.items(), key=lambda x: x[1], reverse=True)

        return [
            {'keyword': kw, 'count': count, 'trend': 'up' if count > 3 else 'stable'}
            for kw, count in sorted_keywords[:limit]
        ]

    def get_hot_trend(self, days: int = 7) -> List[Dict]:
        """
        获取热点趋势数据

        Args:
            days: 天数

        Returns:
            趋势数据列表
        """
        # 生成模拟趋势数据
        trends = []
        base_date = datetime.now()

        for i in range(days):
            date = (base_date - timedelta(days=days-i-1)).strftime('%Y-%m-%d')
            trends.append({
                'date': date,
                'hot_index': 50 + np.random.randint(-20, 30),
                'main_keywords': ['新能源', 'AI', '医药']
            })

        return trends

    def relate_stock(self, news: List[Dict]) -> Dict[str, int]:
        """
        新闻与股票关联分析

        Args:
            news: 新闻列表

        Returns:
            股票关联度字典
        """
        stock_relations = {}

        for n in news:
            codes = n.get('related_codes', [])
            sentiment = n.get('sentiment_score', 0)

            for code in codes:
                if code in stock_relations:
                    stock_relations[code] += sentiment
                else:
                    stock_relations[code] = sentiment

        return stock_relations

    def analyze(self, code: str = None) -> Dict:
        """
        完整热点分析

        Args:
            code: 股票代码（可选）

        Returns:
            分析结果字典
        """
        # 获取新闻
        news = self.fetch_news(code)

        # 热点关键词
        hot_keywords = self.get_hot_keywords()

        # 热点趋势
        hot_trend = self.get_hot_trend()

        # 关联股票
        stock_relations = self.relate_stock(news)

        # 筛选该股票相关的新闻
        related_news = news
        if code:
            related_news = [n for n in news if code in n.get('related_codes', [])]

        # 计算平均情感
        avg_sentiment = np.mean([n.get('sentiment_score', 0) for n in news]) if news else 0

        return {
            'news_count': len(news),
            'related_news_count': len(related_news),
            'avg_sentiment': round(avg_sentiment, 2),
            'sentiment_label': '正面' if avg_sentiment > 0.3 else ('负面' if avg_sentiment < -0.3 else '中性'),
            'hot_keywords': hot_keywords,
            'hot_trend': hot_trend,
            'stock_relations': dict(sorted(stock_relations.items(), key=lambda x: x[1], reverse=True)[:10]),
            'news': related_news[:10]
        }


def get_hot_topics(code: str = None, limit: int = 20) -> List[Dict]:
    """
    快速获取热点话题

    Args:
        code: 股票代码
        limit: 返回条数

    Returns:
        热点话题列表
    """
    tracker = HotTopicTracker()
    return tracker.fetch_news(code, limit)


def analyze_stock_sentiment(code: str) -> Dict:
    """
    分析股票相关舆情

    Args:
        code: 股票代码

    Returns:
        舆情分析结果
    """
    tracker = HotTopicTracker()
    return tracker.analyze(code)


if __name__ == '__main__':
    tracker = HotTopicTracker()

    # 测试获取热点
    result = tracker.analyze()
    print(f"新闻数量: {result['news_count']}")
    print(f"平均情感: {result['avg_sentiment']} ({result['sentiment_label']})")
    print(f"热点关键词: {result['hot_keywords'][:5]}")