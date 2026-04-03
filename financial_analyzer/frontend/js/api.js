/**
 * API调用封装
 */
const API_BASE = 'http://127.0.0.1:5000/api';

const api = {
    // 通用请求方法
    async request(url, options = {}) {
        try {
            const response = await fetch(`${API_BASE}${url}`, {
                ...options,
                headers: {
                    'Content-Type': 'application/json',
                    ...options.headers
                }
            });
            const data = await response.json();
            return data;
        } catch (error) {
            console.error('API请求失败:', error);
            return { code: 1, message: error.message };
        }
    },

    // 健康检查
    async health() {
        return this.request('/health');
    },

    // 股票数据
    async getStocks() {
        return this.request('/stocks');
    },

    async getStockInfo(code) {
        return this.request(`/stocks/${code}`);
    },

    async getStockPrices(code, params = {}) {
        const query = new URLSearchParams(params).toString();
        return this.request(`/stocks/${code}/prices${query ? '?' + query : ''}`);
    },

    async searchStocks(keyword) {
        return this.request(`/stocks/search?keyword=${encodeURIComponent(keyword)}`);
    },

    // 技术分析
    async getTurtleAnalysis(code) {
        return this.request(`/analysis/turtle/${code}`);
    },

    async getChanAnalysis(code) {
        return this.request(`/analysis/chan/${code}`);
    },

    async getIndicators(code, indicators = 'MA,RSI,MACD') {
        return this.request(`/analysis/indicators/${code}?indicators=${indicators}`);
    },

    // 基本面分析
    async getFundamental(code) {
        return this.request(`/fundamental/${code}`);
    },

    async compareIndustry(code) {
        return this.request(`/fundamental/${code}/compare`);
    },

    // 热点追踪
    async getHotTopics(limit = 20) {
        return this.request(`/hot-topics?limit=${limit}`);
    },

    async getRelatedTopics(code) {
        return this.request(`/hot-topics/related/${code}`);
    },

    async getHotKeywords() {
        return this.request('/hot-topics/keywords');
    },

    // 交易信号
    async getSignals(params = {}) {
        const query = new URLSearchParams(params).toString();
        return this.request(`/signals${query ? '?' + query : ''}`);
    },

    async getStockSignal(code) {
        return this.request(`/signals/${code}`);
    },

    async generateSignalsBatch(codes) {
        return this.request('/signals/generate', {
            method: 'POST',
            body: JSON.stringify({ codes })
        });
    },

    // 自选股
    async getWatchlist(userId = 'default') {
        return this.request(`/watchlist?user_id=${userId}`);
    },

    async addToWatchlist(code, userId = 'default') {
        return this.request('/watchlist', {
            method: 'POST',
            body: JSON.stringify({ code, user_id: userId })
        });
    },

    async removeFromWatchlist(code, userId = 'default') {
        return this.request('/watchlist', {
            method: 'DELETE',
            body: JSON.stringify({ code, user_id: userId })
        });
    },

    // 配置
    async getConfig(key) {
        return this.request(`/config?key=${key}`);
    },

    async setConfig(key, value) {
        return this.request('/config', {
            method: 'POST',
            body: JSON.stringify({ key, value })
        });
    },

    // 实时行情
    async getRealtimeQuotes(codes) {
        return this.request(`/realtime/quotes?codes=${codes.join(',')}`);
    }
};

// 导出
window.api = api;