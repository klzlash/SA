/**
 * K线图和图表配置 - 简化版
 */
let klineChart = null;
let chartData = null;
let currentCode = null;

// 初始化K线图
function initKLineChart(container) {
    const containerEl = document.getElementById(container);
    if (!containerEl) {
        console.error('Container not found:', container);
        return null;
    }

    console.log('Initializing chart, container size:', containerEl.clientWidth, containerEl.clientHeight);

    klineChart = LightweightCharts.createChart(containerEl, {
        width: containerEl.clientWidth || 800,
        height: 400,
        layout: {
            backgroundColor: '#ffffff',
            textColor: '#333'
        },
        grid: {
            vertLines: { color: '#f0f0f0' },
            horzLines: { color: '#f0f0f0' }
        },
        rightPriceScale: {
            borderColor: '#ddd'
        },
        timeScale: {
            borderColor: '#ddd',
            timeVisible: true,
            secondsVisible: false
        }
    });

    console.log('Chart created:', klineChart);
    return klineChart;
}

// 设置K线数据
function setKLineData(data, options = {}) {
    console.log('setKLineData called with', data.length, 'records');

    if (!klineChart) {
        console.error('klineChart not initialized');
        return;
    }

    // 清空数据 - 不重新创建图表
    try {
        // 获取所有series并移除
        // klineChart.removeSeries() 不存在，直接添加新的
        console.log('Adding new candlestick series');
    } catch(e) {
        console.log('Error:', e);
    }

    // 创建K线系列
    const candleSeries = klineChart.addCandlestickSeries({
        upColor: '#26a69a',
        downColor: '#ef5350',
        borderVisible: false,
        wickUpColor: '#26a69a',
        wickDownColor: '#ef5350'
    });

    // 转换数据格式 - 确保是正确的数据结构
    const candleData = [];
    for (let i = 0; i < data.length; i++) {
        const item = data[i];
        candleData.push({
            time: item.date,
            open: Number(item.open),
            high: Number(item.high),
            low: Number(item.low),
            close: Number(item.close)
        });
    }

    console.log('Candle data sample:', candleData.slice(0, 3));

    // 设置数据
    candleSeries.setData(candleData);

    // 保存数据引用
    chartData = { candleSeries, data };

    // 调整时间刻度
    klineChart.timeScale().fitContent();
}

// 添加技术指标
function addIndicator(indicatorType) {
    if (!klineChart || !chartData) return;

    const data = chartData.data;

    switch (indicatorType) {
        case 'MA':
            addMALines(data);
            break;
        case 'MACD':
            alert('MACD功能开发中');
            break;
        case 'RSI':
            alert('RSI功能开发中');
            break;
        case 'BOLL':
            addBollingerBands(data);
            break;
        case 'KDJ':
            alert('KDJ功能开发中');
            break;
    }
}

// 添加MA均线
function addMALines(data) {
    if (!klineChart) return;

    // 计算MA20
    const ma20 = [];
    for (let i = 0; i < data.length; i++) {
        if (i >= 19) {
            let sum = 0;
            for (let j = i - 19; j <= i; j++) {
                sum += Number(data[j].close);
            }
            ma20.push({ time: data[i].date, value: sum / 20 });
        }
    }

    const lineSeries = klineChart.addLineSeries({
        color: '#2196F3',
        lineWidth: 2
    });
    lineSeries.setData(ma20);
}

// 添加布林带
function addBollingerBands(data) {
    if (!klineChart) return;

    const upper = [];
    const lower = [];
    const middle = [];

    for (let i = 0; i < data.length; i++) {
        if (i >= 19) {
            let sum = 0;
            for (let j = i - 19; j <= i; j++) {
                sum += Number(data[j].close);
            }
            const avg = sum / 20;

            let variance = 0;
            for (let j = i - 19; j <= i; j++) {
                variance += Math.pow(Number(data[j].close) - avg, 2);
            }
            const std = Math.sqrt(variance / 20);

            middle.push({ time: data[i].date, value: avg });
            upper.push({ time: data[i].date, value: avg + 2 * std });
            lower.push({ time: data[i].date, value: avg - 2 * std });
        }
    }

    klineChart.addLineSeries({ color: '#FF9800', lineWidth: 1 }).setData(upper);
    klineChart.addLineSeries({ color: '#FF9800', lineWidth: 1 }).setData(lower);
}

// 调整图表大小
function resizeChart() {
    if (klineChart) {
        const container = document.getElementById('klineChart');
        if (container) {
            klineChart.resize(container.clientWidth, 400);
        }
    }
}

// 导出
window.initKLineChart = initKLineChart;
window.setKLineData = setKLineData;
window.addIndicator = addIndicator;
window.resizeChart = resizeChart;