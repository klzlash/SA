"""
基本面分析模块
包含财务健康度评估、行业对比、估值分析
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional


class FundamentalAnalyzer:
    """基本面分析"""

    def __init__(self):
        self.industry_data = {}

    def calculate_financial_metrics(self, financial_data: List[Dict]) -> Dict:
        """
        计算财务指标

        Args:
            financial_data: 财务数据列表

        Returns:
            财务指标字典
        """
        if not financial_data:
            return self._default_metrics()

        # 取最新的财务数据
        latest = financial_data[0]

        revenue = latest.get('revenue', 0) or 0
        net_profit = latest.get('net_profit', 0) or 0
        total_assets = latest.get('total_assets', 0) or 0
        total_liabilities = latest.get('total_liabilities', 0) or 0
        roe = latest.get('roe', 0) or 0
        gross_margin = latest.get('gross_margin', 0) or 0

        # 计算额外指标
        # 资产负债率
        debt_ratio = (total_liabilities / total_assets * 100) if total_assets > 0 else 0

        # 净利率
        net_margin = (net_profit / revenue * 100) if revenue > 0 else 0

        # 营收增长率（需要历史数据对比）
        growth_rate = 0
        if len(financial_data) >= 2:
            prev_revenue = financial_data[1].get('revenue', 0) or 0
            if prev_revenue > 0:
                growth_rate = ((revenue - prev_revenue) / prev_revenue) * 100

        return {
            'revenue': revenue,
            'net_profit': net_profit,
            'total_assets': total_assets,
            'total_liabilities': total_liabilities,
            'debt_ratio': round(debt_ratio, 2),
            'roe': round(roe * 100, 2) if roe else 0,
            'gross_margin': round(gross_margin * 100, 2) if gross_margin else 0,
            'net_margin': round(net_margin, 2),
            'revenue_growth': round(growth_rate, 2),
            'report_date': latest.get('report_date', ''),
            'report_type': latest.get('report_type', '')
        }

    def _default_metrics(self) -> Dict:
        """默认财务指标"""
        return {
            'revenue': 0,
            'net_profit': 0,
            'total_assets': 0,
            'total_liabilities': 0,
            'debt_ratio': 0,
            'roe': 0,
            'gross_margin': 0,
            'net_margin': 0,
            'revenue_growth': 0
        }

    def get_valuation(self, price: float, financial_data: Dict, industry: str = None) -> Dict:
        """
        估值分析

        Args:
            price: 当前股价
            financial_data: 财务数据
            industry: 行业

        Returns:
            估值信息字典
        """
        # 使用模拟的PE、PB数据
        pe = financial_data.get('pe', 15) or 15
        pb = financial_data.get('pb', 2) or 2

        # 根据行业调整合理PE
        industry_pe_map = {
            '银行': 8,
            '房地产': 10,
            '医药': 25,
            '科技': 35,
            '消费': 20,
            '能源': 12,
            '制造业': 15
        }

        industry_pe = industry_pe_map.get(industry, 20)

        # 估值判断
        if pe < industry_pe * 0.7:
            pe_valuation = '低估'
        elif pe > industry_pe * 1.3:
            pe_valuation = '高估'
        else:
            pe_valuation = '合理'

        # 计算合理价格
        avg_eps = financial_data.get('net_profit', 0) / 100000000  # 假设股本
        if avg_eps > 0:
            fair_price = avg_eps * industry_pe
        else:
            fair_price = price * 0.9

        # PB估值
        if pb < 1:
            pb_valuation = '低估（破净）'
        elif pb > 5:
            pb_valuation = '高估'
        else:
            pb_valuation = '合理'

        return {
            'current_price': price,
            'pe': round(pe, 2),
            'pb': round(pb, 2),
            'industry_pe': industry_pe,
            'pe_valuation': pe_valuation,
            'pb_valuation': pb_valuation,
            'fair_price': round(fair_price, 2),
            'upside': round((fair_price / price - 1) * 100, 2) if price > 0 else 0
        }

    def calculate_health_score(self, financial_metrics: Dict) -> int:
        """
        计算健康度评分（0-100）

        Args:
            financial_metrics: 财务指标

        Returns:
            健康度评分
        """
        score = 50  # 基础分

        # ROE评分（0-20分）
        roe = financial_metrics.get('roe', 0)
        if roe > 20:
            score += 20
        elif roe > 15:
            score += 15
        elif roe > 10:
            score += 10
        elif roe > 5:
            score += 5

        # 毛利率评分（0-15分）
        gross_margin = financial_metrics.get('gross_margin', 0)
        if gross_margin > 40:
            score += 15
        elif gross_margin > 30:
            score += 10
        elif gross_margin > 20:
            score += 5

        # 资产负债率评分（0-15分）
        debt_ratio = financial_metrics.get('debt_ratio', 100)
        if debt_ratio < 30:
            score += 15
        elif debt_ratio < 50:
            score += 10
        elif debt_ratio < 70:
            score += 5

        # 成长性评分（0-15分）
        growth = financial_metrics.get('revenue_growth', 0)
        if growth > 30:
            score += 15
        elif growth > 15:
            score += 10
        elif growth > 0:
            score += 5

        # 净利率评分（0-10分）
        net_margin = financial_metrics.get('net_margin', 0)
        if net_margin > 20:
            score += 10
        elif net_margin > 10:
            score += 7
        elif net_margin > 5:
            score += 3

        return min(score, 100)

    def get_health_level(self, score: int) -> str:
        """
        获取健康等级

        Args:
            score: 健康评分

        Returns:
            健康等级
        """
        if score >= 80:
            return '优秀'
        elif score >= 60:
            return '良好'
        elif score >= 40:
            return '一般'
        else:
            return '较差'

    def compare_industry(self, code: str, industry: str, industry_stocks: List[Dict]) -> Dict:
        """
        行业对比

        Args:
            code: 股票代码
            industry: 所属行业
            industry_stocks: 同行股票数据

        Returns:
            行业对比结果
        """
        if not industry_stocks:
            return {
                'industry': industry,
                'rank': 0,
                'total': 0,
                'comparison': {}
            }

        # 简化版行业对比
        # 在实际应用中，这里应该获取更多同行数据

        return {
            'industry': industry,
            'rank': 1,
            'total': len(industry_stocks),
            'comparison': {
                'pe': '适中',
                'roe': '中等',
                'growth': '良好'
            }
        }

    def analyze(self, code: str, price: float, financial_data: List[Dict],
                industry: str = None) -> Dict:
        """
        完整基本面分析

        Args:
            code: 股票代码
            price: 当前价格
            financial_data: 财务数据
            industry: 所属行业

        Returns:
            分析结果字典
        """
        # 财务指标
        metrics = self.calculate_financial_metrics(financial_data)

        # 估值分析
        valuation = self.get_valuation(price, metrics, industry)

        # 健康度评分
        health_score = self.calculate_health_score(metrics)
        health_level = self.get_health_level(health_score)

        return {
            'code': code,
            'price': price,
            'financial_metrics': metrics,
            'valuation': valuation,
            'health_score': health_score,
            'health_level': health_level,
            'industry': industry or '未知'
        }


def analyze_fundamental(code: str, price: float, financial_data: List[Dict],
                        industry: str = None) -> Dict:
    """
    快速基本面分析

    Args:
        code: 股票代码
        price: 当前价格
        financial_data: 财务数据
        industry: 所属行业

    Returns:
        基本面分析结果
    """
    analyzer = FundamentalAnalyzer()
    return analyzer.analyze(code, price, financial_data, industry)


def calculate_health_score(financial_metrics: Dict) -> int:
    """
    计算财务健康度评分

    Args:
        financial_metrics: 财务指标

    Returns:
        评分（0-100）
    """
    analyzer = FundamentalAnalyzer()
    return analyzer.calculate_health_score(financial_metrics)


if __name__ == '__main__':
    # 测试
    import sys
    sys.path.append('..')

    from services.data_fetcher import DataFetcher

    fetcher = DataFetcher()

    # 测试基本面分析
    financial_data = fetcher.fetch_stock_financial('000001')
    result = analyze_fundamental('000001', 10.5, financial_data, '银行')

    print("基本面分析结果:")
    print(f"健康评分: {result['health_score']}")
    print(f"健康等级: {result['health_level']}")
    print(f"ROE: {result['financial_metrics']['roe']}%")
    print(f"毛利率: {result['financial_metrics']['gross_margin']}%")
    print(f"估值: {result['valuation']['pe_valuation']}")