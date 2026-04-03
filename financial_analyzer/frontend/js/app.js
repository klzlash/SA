/**
 * 主应用逻辑
 */

// 全局状态
let currentStock = null;
let watchlistData = [];
let signalsData = [];
let hotTopicsData = [];

// 等待外部库加载完成
function waitForChart(callback, maxAttempts = 50) {
    let attempts = 0;
    const check = () => {
        if (typeof Chart !== 'undefined') {
            callback();
        } else if (attempts < maxAttempts) {
            attempts++;
            setTimeout(check, 100);
        }
    };
    check();
}

// 初始化
document.addEventListener('DOMContentLoaded', function() {
    // 确保Chart.js加载完成
    waitForChart(() => {
        initApp();
    });
});

async function initApp() {
    try {
        // 检查API连接
        const health = await api.health();
        console.log('API状态:', health);

        // 加载数据
        await Promise.all([
            loadWatchlist(),
            loadSignals(),
            loadHotTopics(),
            loadStockList()
        ]);

        // 初始化K线图
        initKLineChart('klineChart');

        // 绑定事件
        bindEvents();

        // 调整窗口大小
        window.addEventListener('resize', resizeChart);
    } catch (error) {
        console.error('初始化失败:', error);
    }
}

// 加载自选股
async function loadWatchlist() {
    const result = await api.getWatchlist();
    if (result.code === 0) {
        watchlistData = result.data;
        renderWatchlist();
    }
}

// 渲染自选股
function renderWatchlist() {
    const container = document.getElementById('watchlist');

    if (watchlistData.length === 0) {
        container.innerHTML = `
            <div class="col-span-full text-center text-gray-500 py-12">
                <p>暂无自选股</p>
                <p class="text-sm mt-2">点击"添加股票"按钮添加自选</p>
            </div>
        `;
        return;
    }

    container.innerHTML = watchlistData.map(stock => `
        <div class="bg-white rounded-lg shadow p-4 hover:shadow-lg transition cursor-pointer"
             onclick="selectStock('${stock.code}')">
            <div class="flex justify-between items-start mb-2">
                <div>
                    <h3 class="font-semibold text-lg">${stock.name || stock.code}</h3>
                    <p class="text-sm text-gray-500">${stock.code}</p>
                </div>
                <button onclick="event.stopPropagation(); removeStock('${stock.code}')"
                        class="text-gray-400 hover:text-red-500">
                    <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path>
                    </svg>
                </button>
            </div>
            <div class="mt-2">
                <span class="text-2xl font-bold">--</span>
                <span class="text-sm ml-2">--</span>
            </div>
            <div class="mt-2 text-xs text-gray-500">
                行业: ${stock.industry || '未知'}
            </div>
        </div>
    `).join('');
}

// 加载信号列表
async function loadSignals() {
    const result = await api.getSignals({ limit: 50 });
    if (result.code === 0) {
        signalsData = result.data;
        renderSignals();
    }
}

// 渲染信号列表
function renderSignals(filter = 'ALL') {
    const container = document.getElementById('signalsTable');

    let filtered = signalsData;
    if (filter !== 'ALL') {
        filtered = signalsData.filter(s => s.signal_type === filter);
    }

    if (filtered.length === 0) {
        container.innerHTML = `<tr><td colspan="7" class="px-6 py-4 text-center text-gray-500">暂无信号</td></tr>`;
        return;
    }

    container.innerHTML = filtered.map(signal => `
        <tr class="hover:bg-gray-50 cursor-pointer" onclick="selectStock('${signal.code}')">
            <td class="px-6 py-4">
                <div class="font-medium">${signal.code}</div>
            </td>
            <td class="px-6 py-4">
                <span class="px-2 py-1 rounded text-sm font-medium signal-${signal.signal_type.toLowerCase()}">
                    ${getSignalLabel(signal.signal_type)}
                </span>
            </td>
            <td class="px-6 py-4">
                <div class="flex items-center">
                    <div class="w-16 bg-gray-200 rounded-full h-2 mr-2">
                        <div class="bg-blue-600 h-2 rounded-full" style="width: ${signal.strength}%"></div>
                    </div>
                    <span class="text-sm">${signal.strength}</span>
                </div>
            </td>
            <td class="px-6 py-4">${signal.entry_price || '--'}</td>
            <td class="px-6 py-4">${signal.stop_loss || '--'}</td>
            <td class="px-6 py-4">${signal.take_profit || '--'}</td>
            <td class="px-6 py-4 text-sm text-gray-500">${signal.source}</td>
        </tr>
    `).join('');
}

// 加载热点
async function loadHotTopics() {
    const result = await api.getHotTopics();
    if (result.code === 0) {
        hotTopicsData = result.data;
        renderHotTopics();
    }
}

// 渲染热点
function renderHotTopics() {
    // 渲染新闻列表
    const listContainer = document.getElementById('hotTopicsList');
    const news = hotTopicsData.news || [];

    if (news.length === 0) {
        listContainer.innerHTML = '<p class="text-gray-500">暂无热点</p>';
    } else {
        listContainer.innerHTML = news.map(item => `
            <div class="border-b pb-3 hover:bg-gray-50 p-2 rounded">
                <h4 class="font-medium text-sm">${item.title}</h4>
                <div class="flex justify-between mt-1 text-xs text-gray-500">
                    <span>${item.source}</span>
                    <span>${formatTime(item.published_at)}</span>
                </div>
            </div>
        `).join('');
    }

    // 渲染关键词
    const keywordsContainer = document.getElementById('hotKeywords');
    const keywords = hotTopicsData.hot_keywords || [];

    if (keywords.length === 0) {
        keywordsContainer.innerHTML = '<p class="text-gray-500">暂无关键词</p>';
    } else {
        keywordsContainer.innerHTML = keywords.map(kw => `
            <span class="px-3 py-1 bg-blue-100 text-blue-600 rounded-full text-sm">
                ${kw.keyword} (${kw.count})
            </span>
        `).join('');
    }

    // 渲染趋势图
    renderHotTrendChart();
}

// 渲染热点趋势图
function renderHotTrendChart() {
    const canvas = document.getElementById('hotTrendChart');
    if (!canvas) return;

    // 检查Chart是否可用
    if (typeof Chart === 'undefined') {
        console.log('Chart.js not loaded yet, skipping chart render');
        return;
    }

    const ctx = canvas.getContext('2d');
    const trend = hotTopicsData.hot_trend || [];

    if (trend.length === 0) return;

    new Chart(ctx, {
        type: 'line',
        data: {
            labels: trend.map(t => t.date),
            datasets: [{
                label: '热点指数',
                data: trend.map(t => t.hot_index),
                borderColor: '#2563eb',
                backgroundColor: 'rgba(37, 99, 235, 0.1)',
                fill: true,
                tension: 0.4
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: { display: false }
            },
            scales: {
                y: { beginAtZero: false }
            }
        }
    });
}

// 加载股票列表（搜索用）
async function loadStockList() {
    // 初始可以加载一些热门股票
    const defaultStocks = [
        { code: '000001', name: '平安银行' },
        { code: '600519', name: '贵州茅台' },
        { code: '000858', name: '五粮液' },
        { code: '601318', name: '中国平安' },
        { code: '600036', name: '招商银行' },
        { code: '300750', name: '宁德时代' },
        { code: '002594', name: '比亚迪' },
        { code: '600276', name: '恒瑞医药' }
    ];

    const container = document.getElementById('stockList');
    container.innerHTML = defaultStocks.map(stock => `
        <div class="p-2 hover:bg-gray-100 cursor-pointer rounded"
             onclick="selectStock('${stock.code}')">
            <div class="font-medium">${stock.name}</div>
            <div class="text-sm text-gray-500">${stock.code}</div>
        </div>
    `).join('');
}

// 选择股票
async function selectStock(code) {
    currentStock = code;

    // 更新标题
    document.querySelector('#stockTitle h3').textContent = '加载中...';
    document.querySelector('#stockTitle p').textContent = code;

    // 加载行情数据
    const pricesResult = await api.getStockPrices(code, { limit: 100 });
    if (pricesResult.code === 0 && pricesResult.data.length > 0) {
        setKLineData(pricesResult.data);
        document.querySelector('#stockTitle h3').textContent = code;
    }

    // 加载技术指标
    const indicatorsResult = await api.getIndicators(code);
    if (indicatorsResult.code === 0) {
        renderIndicators(indicatorsResult.data.latest);
    }

    // 加载交易信号
    const signalResult = await api.getStockSignal(code);
    if (signalResult.code === 0) {
        renderSignalDetail(signalResult.data);
    }
}

// 渲染技术指标
function renderIndicators(indicators) {
    const container = document.getElementById('indicatorsPanel');

    if (!indicators) {
        container.innerHTML = '<p class="text-gray-500">暂无指标数据</p>';
        return;
    }

    container.innerHTML = `
        <div class="p-3 bg-gray-50 rounded">
            <div class="text-sm text-gray-500">收盘价</div>
            <div class="text-lg font-semibold">${indicators.close?.toFixed(2) || '--'}</div>
        </div>
        <div class="p-3 bg-gray-50 rounded">
            <div class="text-sm text-gray-500">MA20</div>
            <div class="text-lg font-semibold">${indicators.ma20?.toFixed(2) || '--'}</div>
        </div>
        <div class="p-3 bg-gray-50 rounded">
            <div class="text-sm text-gray-500">RSI(14)</div>
            <div class="text-lg font-semibold">${indicators.rsi?.toFixed(2) || '--'}</div>
        </div>
        <div class="p-3 bg-gray-50 rounded">
            <div class="text-sm text-gray-500">MACD</div>
            <div class="text-lg font-semibold">${indicators.macd?.toFixed(4) || '--'}</div>
        </div>
    `;
}

// 渲染信号详情
function renderSignalDetail(signal) {
    const container = document.getElementById('signalDetail');

    if (!signal) {
        container.innerHTML = '<p class="text-gray-500">暂无信号</p>';
        return;
    }

    const signalClass = signal.signal === 'BUY' ? 'signal-buy' : (signal.signal === 'SELL' ? 'signal-sell' : 'signal-hold');
    const sources = signal.sources || {};

    container.innerHTML = `
        <div class="flex items-center justify-between p-4 ${signalClass} rounded">
            <div>
                <span class="text-lg font-bold">${signal.signal}</span>
                <span class="ml-2">(${signal.signal_label})</span>
            </div>
            <div class="text-right">
                <div class="text-sm">信号强度: ${signal.strength}</div>
            </div>
        </div>
        <div class="grid grid-cols-3 gap-4 mt-3">
            <div class="text-center">
                <div class="text-sm text-gray-500">入场价</div>
                <div class="font-semibold">${signal.entry_price?.toFixed(2) || '--'}</div>
            </div>
            <div class="text-center">
                <div class="text-sm text-gray-500">止损</div>
                <div class="font-semibold text-red-600">${signal.stop_loss?.toFixed(2) || '--'}</div>
            </div>
            <div class="text-center">
                <div class="text-sm text-gray-500">止盈</div>
                <div class="font-semibold text-green-600">${signal.take_profit?.toFixed(2) || '--'}</div>
            </div>
        </div>
        <div class="mt-3 text-sm text-gray-500">
            <p>技术面: ${sources.technical?.turtle?.position || '未知'}</p>
            <p>基本面: ${sources.fundamental?.health_level || '未知'}</p>
            <p>热点: ${sources.hot?.sentiment_label || '未知'}</p>
        </div>
    `;
}

// 刷新信号
async function refreshSignals() {
    // 获取所有自选股
    const codes = watchlistData.map(s => s.code);
    if (codes.length === 0) {
        alert('请先添加自选股');
        return;
    }

    const result = await api.generateSignalsBatch(codes);
    if (result.code === 0) {
        signalsData = result.data;
        renderSignals();
        alert(`成功生成 ${result.data.length} 个信号`);
    }
}

// 过滤信号
function filterSignals(type) {
    // 更新按钮状态
    document.querySelectorAll('.signal-filter').forEach(btn => {
        btn.classList.remove('text-blue-600', 'font-medium');
        btn.classList.add('text-gray-500');
    });
    event.target.classList.remove('text-gray-500');
    event.target.classList.add('text-blue-600', 'font-medium');

    renderSignals(type);
}

// 添加股票
function showAddStockModal() {
    document.getElementById('addStockModal').classList.remove('hidden');
}

function closeAddStockModal() {
    document.getElementById('addStockModal').classList.add('hidden');
    document.getElementById('addStockCode').value = '';
}

async function addStock() {
    const code = document.getElementById('addStockCode').value.trim();
    if (!code) {
        alert('请输入股票代码');
        return;
    }

    const result = await api.addToWatchlist(code);
    if (result.code === 0) {
        closeAddStockModal();
        await loadWatchlist();
        alert('添加成功');
    } else {
        alert(result.message || '添加失败');
    }
}

// 删除股票
async function removeStock(code) {
    const result = await api.removeFromWatchlist(code);
    if (result.code === 0) {
        await loadWatchlist();
    } else {
        alert('删除失败');
    }
}

// 切换周期
function switchPeriod(period) {
    // 更新按钮状态
    document.querySelectorAll('.period-btn').forEach(btn => {
        btn.classList.remove('bg-blue-100', 'text-blue-600');
        btn.classList.add('bg-gray-100', 'text-gray-600');
    });
    event.target.classList.remove('bg-gray-100', 'text-gray-600');
    event.target.classList.add('bg-blue-100', 'text-blue-600');

    // 重新加载数据
    if (currentStock) {
        selectStock(currentStock);
    }
}

// 绑定事件
function bindEvents() {
    // 搜索股票
    const searchInput = document.getElementById('stockSearch');
    let searchTimeout;
    searchInput.addEventListener('input', function() {
        clearTimeout(searchTimeout);
        searchTimeout = setTimeout(async () => {
            const keyword = this.value.trim();
            if (keyword.length < 2) return;

            const result = await api.searchStocks(keyword);
            if (result.code === 0 && result.data.length > 0) {
                const container = document.getElementById('stockList');
                container.innerHTML = result.data.map(stock => `
                    <div class="p-2 hover:bg-gray-100 cursor-pointer rounded"
                         onclick="selectStock('${stock.代码}')">
                        <div class="font-medium">${stock.名称}</div>
                        <div class="text-sm text-gray-500">${stock.代码}</div>
                    </div>
                `).join('');
            }
        }, 300);
    });

    // 技术指标按钮
    document.querySelectorAll('.indicator-btn').forEach(btn => {
        btn.addEventListener('click', function() {
            const ind = this.dataset.ind;
            addIndicator(ind);

            // 更新按钮状态
            document.querySelectorAll('.indicator-btn').forEach(b => {
                b.classList.remove('bg-blue-100', 'text-blue-600');
            });
            this.classList.add('bg-blue-100', 'text-blue-600');
        });
    });

    // 配置表单
    document.getElementById('configForm').addEventListener('submit', async function(e) {
        e.preventDefault();
        const formData = new FormData(this);

        // 保存配置
        for (const [key, value] of formData.entries()) {
            await api.setConfig(key, value);
        }

        alert('配置保存成功');
    });
}

// 工具函数
function getSignalLabel(signal) {
    const labels = {
        'BUY': '买入',
        'SELL': '卖出',
        'HOLD': '观望'
    };
    return labels[signal] || signal;
}

function formatTime(timeStr) {
    if (!timeStr) return '';
    const date = new Date(timeStr);
    return date.toLocaleDateString('zh-CN');
}

// 导出
window.selectStock = selectStock;
window.removeStock = removeStock;
window.refreshSignals = refreshSignals;
window.filterSignals = filterSignals;
window.showAddStockModal = showAddStockModal;
window.closeAddStockModal = closeAddStockModal;
window.addStock = addStock;
window.switchPeriod = switchPeriod;
window.addIndicator = addIndicator;