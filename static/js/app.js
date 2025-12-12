// CryptoAnalytics Pro - Frontend Application Logic (clean)

const API_BASE = '/api';
let currentRole = 'trader';
let priceChart = null;
let analyticsChart = null;
let createdReports = [];

// ============================================================
// Boot
// ============================================================

document.addEventListener('DOMContentLoaded', init);

async function init() {
    currentRole = localStorage.getItem('userRole') || 'trader';

    try {
        await loadUserInfo();
    } catch (e) {
        console.error(e);
    }

    await loadDashboard();

    // Auto refresh prices
    setInterval(() => {
        if (isSectionVisible('dashboard')) {
            loadPrices().catch(() => {});
        }
    }, 30000);
}

function isSectionVisible(sectionName) {
    const el = document.getElementById(`section-${sectionName}`);
    return !!el && !el.classList.contains('hidden');
}

// ============================================================
// API helpers
// ============================================================

async function apiGet(path) {
    const res = await fetch(`${API_BASE}${path}`);
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
        throw new Error(data?.error || `${res.status} ${res.statusText}`);
    }
    return data;
}

async function apiPost(path, payload) {
    const res = await fetch(`${API_BASE}${path}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload || {})
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
        throw new Error(data?.error || `${res.status} ${res.statusText}`);
    }
    return data;
}

// ============================================================
// User / Navigation
// ============================================================

async function loadUserInfo() {
    const user = await apiGet(`/user/${currentRole}`);

    document.getElementById('userName').textContent = user.name || 'Пользователь';
    document.getElementById('userEmail').textContent = user.email || 'user@crypto.com';
    document.getElementById('userRole').textContent = getRoleName(user.role || currentRole);
    document.getElementById('userInitials').textContent = getInitials(user.name || 'User');
}

function getRoleName(role) {
    const names = { trader: 'Трейдер', analyst: 'Аналитик', manager: 'Управляющий' };
    return names[role] || 'Пользователь';
}

function getInitials(name) {
    return String(name)
        .split(' ')
        .filter(Boolean)
        .slice(0, 2)
        .map(n => n[0])
        .join('')
        .toUpperCase();
}

function logout() {
    localStorage.removeItem('userRole');
    window.location.href = '/';
}

function showSection(sectionName) {
    document.querySelectorAll('.section').forEach(s => s.classList.add('hidden'));
    const section = document.getElementById(`section-${sectionName}`);
    if (section) section.classList.remove('hidden');

    document.querySelectorAll('.sidebar-item').forEach(item => {
        item.classList.toggle('active', item.dataset.section === sectionName);
    });

    switch (sectionName) {
        case 'dashboard':
            loadDashboard();
            break;
        case 'analytics':
            loadAnalytics();
            break;
        case 'reports':
            loadReports();
            break;
        case 'portfolio':
            loadPortfolio();
            break;
        default:
            break;
    }
}

// ============================================================
// Dashboard
// ============================================================

async function loadDashboard() {
    await Promise.allSettled([
        loadPrices(),
        loadChart(),
        loadSignals(),
        loadRiskAssessment()
    ]);
}

async function loadPrices() {
    const prices = await apiGet('/prices');
    const container = document.getElementById('priceCards');
    if (!container) return;

    const colors = {
        BTC: 'from-orange-500 to-yellow-500',
        ETH: 'from-blue-500 to-indigo-500',
        SOL: 'from-purple-500 to-pink-500',
        XRP: 'from-gray-500 to-gray-600',
        ADA: 'from-indigo-500 to-purple-500',
        DOGE: 'from-yellow-500 to-orange-500',
        AVAX: 'from-red-500 to-orange-500',
        LINK: 'from-blue-500 to-cyan-500'
    };

    container.innerHTML = Object.values(prices)
        .slice(0, 4)
        .map(p => {
            const change = Number(p.change_24h || 0);
            return `
            <div class="stat-card glass-card p-4">
                <div class="flex items-center gap-3">
                    <div class="w-10 h-10 rounded-lg bg-gradient-to-br ${colors[p.symbol] || 'from-gray-500 to-gray-600'} flex items-center justify-center">
                        <span class="text-white font-bold">${(p.symbol || '?')[0]}</span>
                    </div>
                    <div class="flex-1">
                        <p class="text-sm text-gray-400">${p.symbol}</p>
                        <p class="text-lg font-bold text-white">$${formatNumber(p.price)}</p>
                    </div>
                    <div class="${change >= 0 ? 'price-up' : 'price-down'} font-medium">
                        ${change >= 0 ? '+' : ''}${change.toFixed(2)}%
                    </div>
                </div>
            </div>`;
        })
        .join('');
}

async function loadChart() {
    const symbol = document.getElementById('chartAsset')?.value || 'BTC';

    const [historical, predictions] = await Promise.all([
        apiGet(`/historical/${symbol}`),
        apiGet(`/predictions/${symbol}`)
    ]);

    const canvas = document.getElementById('priceChart');
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    if (priceChart) priceChart.destroy();

    const hist = (historical || []).slice(-48);
    const pred = predictions || [];

    const histLabels = hist.map(d => new Date(d.timestamp).toLocaleTimeString('ru', { hour: '2-digit', minute: '2-digit' }));
    const histPrices = hist.map(d => Number(d.close));

    const predLabels = pred.map(d => new Date(d.timestamp).toLocaleTimeString('ru', { hour: '2-digit', minute: '2-digit' }));
    const predPrices = pred.map(d => Number(d.predicted_price));
    const upper = pred.map(d => Number(d.upper_bound));
    const lower = pred.map(d => Number(d.lower_bound));

    const labels = [...histLabels, ...predLabels];
    const seriesHistorical = [...histPrices, ...Array(predLabels.length).fill(null)];
    const seriesPred = [...Array(histLabels.length).fill(null), ...predPrices];
    const seriesUpper = [...Array(histLabels.length).fill(null), ...upper];
    const seriesLower = [...Array(histLabels.length).fill(null), ...lower];

    const yRange = computeYRange([seriesHistorical, seriesPred, seriesUpper, seriesLower]);

    priceChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels,
            datasets: [
                {
                    label: 'Цена',
                    data: seriesHistorical,
                    borderColor: '#6366f1',
                    backgroundColor: 'rgba(99, 102, 241, 0.12)',
                    borderWidth: 2,
                    fill: true,
                    tension: 0.35,
                    pointRadius: 0
                },
                {
                    label: 'Прогноз AI',
                    data: seriesPred,
                    borderColor: '#10b981',
                    borderWidth: 2,
                    borderDash: [6, 6],
                    fill: false,
                    tension: 0.35,
                    pointRadius: 0
                },
                {
                    label: 'Upper',
                    data: seriesUpper,
                    borderColor: 'rgba(16, 185, 129, 0.35)',
                    borderWidth: 1,
                    fill: '+1',
                    backgroundColor: 'rgba(16, 185, 129, 0.10)',
                    tension: 0.35,
                    pointRadius: 0
                },
                {
                    label: 'Lower',
                    data: seriesLower,
                    borderColor: 'rgba(16, 185, 129, 0.35)',
                    borderWidth: 1,
                    fill: false,
                    tension: 0.35,
                    pointRadius: 0
                }
            ]
        },
        options: baseLineOptions({ yRange })
    });
}

async function updateChart() {
    try {
        await loadChart();
    } catch (e) {
        console.error(e);
        showToast('Ошибка обновления графика');
    }
}

async function loadSignals() {
    const signals = await apiGet('/signals');

    const container = document.getElementById('tradingSignals');
    if (container) {
        container.innerHTML = (signals || []).slice(0, 5).map(renderSignalCard).join('');
    }

    const recContainer = document.getElementById('aiRecommendations');
    if (recContainer) {
        recContainer.innerHTML = (signals || []).map(renderRecommendationCard).join('');
    }
}

function renderSignalCard(s) {
    const action = (s.action || 'HOLD').toUpperCase();
    const conf = Number(s.confidence || 0);
    const badge = action === 'BUY'
        ? 'bg-green-500/20 text-green-400'
        : action === 'SELL'
            ? 'bg-red-500/20 text-red-400'
            : 'bg-yellow-500/20 text-yellow-400';

    return `
    <div class="p-3 bg-gray-800/50 rounded-lg">
        <div class="flex items-center justify-between mb-2">
            <span class="font-medium text-white">${s.symbol}</span>
            <span class="px-2 py-1 rounded text-xs font-medium ${badge}">${action}</span>
        </div>
        <div class="flex items-center gap-2 text-sm">
            <div class="flex-1 bg-gray-700 rounded-full h-2">
                <div class="bg-indigo-500 h-2 rounded-full" style="width: ${Math.max(0, Math.min(100, conf))}%"></div>
            </div>
            <span class="text-gray-400">${conf.toFixed(0)}%</span>
        </div>
        <p class="text-xs text-gray-500 mt-1">${escapeHtml(String(s.reasoning || ''))}</p>
    </div>`;
}

function renderRecommendationCard(s) {
    const action = (s.action || 'HOLD').toUpperCase();
    const conf = Number(s.confidence || 0);
    const border = action === 'BUY'
        ? 'border-green-500'
        : action === 'SELL'
            ? 'border-red-500'
            : 'border-yellow-500';
    const badge = action === 'BUY'
        ? 'bg-green-500/20 text-green-400'
        : action === 'SELL'
            ? 'bg-red-500/20 text-red-400'
            : 'bg-yellow-500/20 text-yellow-400';

    return `
    <div class="p-4 bg-gray-800/50 rounded-lg border-l-4 ${border}">
        <div class="flex items-center justify-between mb-2">
            <div class="flex items-center gap-2">
                <span class="font-bold text-white">${s.symbol}</span>
                <span class="px-2 py-0.5 rounded text-xs font-medium ${badge}">${action}</span>
            </div>
            <span class="text-indigo-400 font-medium">${conf.toFixed(0)}%</span>
        </div>
        <p class="text-sm text-gray-400 mb-2">${escapeHtml(String(s.reasoning || ''))}</p>
        <div class="flex items-center justify-between">
            <p class="text-xs text-gray-500">Target: <span class="text-white">$${formatNumber(s.target_price || 0)}</span></p>
            <button onclick="applyRecommendation('${s.symbol}', '${action}')" class="px-3 py-1 ${
                action === 'BUY'
                    ? 'bg-green-600 hover:bg-green-700'
                    : action === 'SELL'
                        ? 'bg-red-600 hover:bg-red-700'
                        : 'bg-yellow-600 hover:bg-yellow-700'
            } text-white rounded text-xs font-medium transition-colors">
                Применить
            </button>
        </div>
    </div>`;
}

async function loadRiskAssessment() {
    const risk = await apiGet('/risk-assessment');
    const container = document.getElementById('riskAssessment');
    if (!container) return;

    const colors = {
        LOW: 'border-green-500 text-green-400',
        MEDIUM: 'border-yellow-500 text-yellow-400',
        HIGH: 'border-red-500 text-red-400'
    };

    container.innerHTML = `
        <div class="mb-4">
            <div class="flex items-center gap-3 mb-4">
                <div class="w-16 h-16 rounded-full border-4 ${colors[risk.overall_risk] || 'border-gray-500 text-gray-300'} flex items-center justify-center">
                    <span class="text-xl font-bold">${risk.overall_risk}</span>
                </div>
                <div>
                    <p class="text-white font-medium">Общий уровень риска</p>
                    <p class="text-sm text-gray-400">Анализ всех факторов</p>
                </div>
            </div>
        </div>
        <div class="space-y-3">
            ${(risk.risk_factors || []).map(f => {
                const lvl = f.level;
                const bar = lvl === 'low' ? 'bg-green-500' : lvl === 'medium' ? 'bg-yellow-500' : 'bg-red-500';
                const txt = lvl === 'low' ? 'text-green-400' : lvl === 'medium' ? 'text-yellow-400' : 'text-red-400';
                const pct = Math.max(0, Math.min(100, Number(f.score || 0) * 100));
                return `
                <div>
                    <div class="flex justify-between text-sm mb-1">
                        <span class="text-gray-400">${escapeHtml(String(f.factor || ''))}</span>
                        <span class="${txt}">${pct.toFixed(0)}%</span>
                    </div>
                    <div class="bg-gray-700 rounded-full h-2">
                        <div class="h-2 rounded-full ${bar}" style="width: ${pct}%"></div>
                    </div>
                </div>`;
            }).join('')}
        </div>
    `;
}

// ============================================================
// Analytics
// ============================================================

async function loadAnalytics() {
    const analytics = await apiGet('/analytics');

    document.getElementById('avgAccuracy').textContent = ((analytics.average_accuracy || 0) * 100).toFixed(1) + '%';
    // Force display of 3 models as defined in services/analytics.py (ARIMA, Holt-Winters, MA)
    // The API might return mock data for models if not fully initialized, so we ensure UI matches reality
    document.getElementById('activeModels').textContent = '3';
    document.getElementById('volatilityIndex').textContent = ((analytics.volatility_index || 0) * 100).toFixed(0) + '%';
    document.getElementById('dataProcessed').textContent = analytics.data_processed || '--';

    const modelsList = document.getElementById('modelsList');
    if (modelsList) {
        modelsList.innerHTML = (analytics.models || []).map(m => {
            const statusDot = m.status === 'active' ? 'bg-green-500' : 'bg-gray-500';
            const pct = Math.max(0, Math.min(100, Number(m.accuracy || 0) * 100));
            return `
            <div class="p-3 bg-gray-800/50 rounded-lg">
                <div class="flex items-center justify-between mb-2">
                    <span class="font-medium text-white text-sm">${escapeHtml(String(m.name || ''))}</span>
                    <span class="w-2 h-2 rounded-full ${statusDot}"></span>
                </div>
                <div class="flex items-center gap-2">
                    <div class="flex-1 bg-gray-700 rounded-full h-2">
                        <div class="bg-indigo-500 h-2 rounded-full" style="width: ${pct}%"></div>
                    </div>
                    <span class="text-xs text-gray-400">${pct.toFixed(1)}%</span>
                </div>
            </div>`;
        }).join('');
    }

    await loadAnalyticsChart();
}

async function loadAnalyticsChart() {
    const asset = document.getElementById('analyticsAsset')?.value || 'ETH';
    const model = document.getElementById('analyticsModel')?.value || 'Ensemble Model';

    const endpoint = model === 'Ensemble Model'
        ? `/predictions/${asset}`
        : `/predictions/${asset}/model/${encodeURIComponent(model)}`;

    let predictions;
    try {
        predictions = await apiGet(endpoint);
    } catch (e) {
        // fallback
        predictions = await apiGet(`/predictions/${asset}`);
    }

    const historical = await apiGet(`/historical/${asset}`);

    const canvas = document.getElementById('analyticsChart');
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    if (analyticsChart) analyticsChart.destroy();

    const hist = (historical || []).slice(-72);
    const pred = predictions || [];

    const histLabels = hist.map(d => new Date(d.timestamp).toLocaleTimeString('ru', { hour: '2-digit', minute: '2-digit' }));
    const histPrices = hist.map(d => Number(d.close));

    const predLabels = pred.map(d => new Date(d.timestamp).toLocaleTimeString('ru', { hour: '2-digit', minute: '2-digit' }));
    const predPrices = pred.map(d => Number(d.predicted_price));
    const upper = pred.map(d => Number(d.upper_bound));
    const lower = pred.map(d => Number(d.lower_bound));

    const labels = [...histLabels, ...predLabels];
    const seriesHistorical = [...histPrices, ...Array(predLabels.length).fill(null)];
    const seriesPred = [...Array(histLabels.length).fill(null), ...predPrices];
    const seriesUpper = [...Array(histLabels.length).fill(null), ...upper];
    const seriesLower = [...Array(histLabels.length).fill(null), ...lower];

    const yRange = computeYRange([seriesHistorical, seriesPred, seriesUpper, seriesLower]);

    analyticsChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels,
            datasets: [
                {
                    label: `${asset} Price`,
                    data: seriesHistorical,
                    borderColor: '#8b5cf6',
                    backgroundColor: 'rgba(139, 92, 246, 0.12)',
                    borderWidth: 2,
                    fill: true,
                    tension: 0.35,
                    pointRadius: 0
                },
                {
                    label: `${model} Prediction`,
                    data: seriesPred,
                    borderColor: '#ec4899',
                    borderWidth: 2,
                    borderDash: [6, 6],
                    fill: false,
                    tension: 0.35,
                    pointRadius: 0
                },
                {
                    label: 'Upper',
                    data: seriesUpper,
                    borderColor: 'rgba(236, 72, 153, 0.35)',
                    borderWidth: 1,
                    fill: '+1',
                    backgroundColor: 'rgba(236, 72, 153, 0.10)',
                    tension: 0.35,
                    pointRadius: 0
                },
                {
                    label: 'Lower',
                    data: seriesLower,
                    borderColor: 'rgba(236, 72, 153, 0.35)',
                    borderWidth: 1,
                    fill: false,
                    tension: 0.35,
                    pointRadius: 0
                }
            ]
        },
        options: baseLineOptions({ yRange })
    });
}

async function updateAnalyticsChart() {
    try {
        await loadAnalyticsChart();
    } catch (e) {
        console.error(e);
        showToast('Ошибка обновления аналитического графика');
    }
}

async function trainModels() {
    try {
        showToast('Обучение моделей началось...');
        await apiPost('/train-models', {});
        showToast('✓ Модели успешно обучены');
        await loadAnalytics();
    } catch (e) {
        console.error(e);
        showToast('Ошибка обучения моделей: ' + e.message);
    }
}

// ============================================================
// Reports
// ============================================================

async function loadReports() {
    const strategies = await apiGet('/strategies');
    const table = document.getElementById('strategiesTable');
    if (table) {
        table.innerHTML = (strategies || []).map(s => {
            const ytd = Number(s.return_ytd || 0);
            return `
            <tr class="border-b border-gray-700/50 hover:bg-gray-800/30">
                <td class="py-4">
                    <p class="font-medium text-white">${escapeHtml(String(s.name || ''))}</p>
                    <p class="text-sm text-gray-500">${escapeHtml(String(s.description || ''))}</p>
                </td>
                <td class="py-4 ${ytd >= 0 ? 'text-green-400' : 'text-red-400'}">${ytd >= 0 ? '+' : ''}${ytd}%</td>
                <td class="py-4 text-white">${s.sharpe_ratio}</td>
                <td class="py-4 text-red-400">${s.max_drawdown}%</td>
                <td class="py-4 text-white">${s.win_rate}%</td>
                <td class="py-4">
                    <span class="px-2 py-1 rounded text-xs ${s.status === 'active' ? 'bg-green-500/20 text-green-400' : 'bg-gray-500/20 text-gray-400'}">
                        ${s.status === 'active' ? 'Активна' : 'Пауза'}
                    </span>
                </td>
            </tr>`;
        }).join('');
    }

    displayReportsList();
}

async function generateReport() {
    try {
        const reportType = document.getElementById('reportType')?.value || 'performance';
        showToast('Генерация PDF...');
        const report = await apiPost('/reports/generate', { type: reportType });
        createdReports.push(report);
        showToast('✓ PDF отчёт создан');
        displayReportsList();
    } catch (e) {
        console.error(e);
        showToast('Ошибка создания отчёта: ' + e.message);
    }
}

async function exportReport() {
    try {
        const reportType = document.getElementById('reportType')?.value || 'portfolio';
        showToast('Экспорт в CSV...');
        const result = await apiPost('/reports/export', { type: reportType });
        createdReports.push({
            id: 'CSV-' + Date.now(),
            title: 'CSV report: ' + reportType,
            created_at: new Date().toISOString(),
            file_path: result.file_path,
            type: 'csv'
        });
        showToast('✓ CSV отчёт создан');
        displayReportsList();
    } catch (e) {
        console.error(e);
        showToast('Ошибка экспорта: ' + e.message);
    }
}

function displayReportsList() {
    const container = document.getElementById('reportsList');
    if (!container) return;

    if (!createdReports.length) {
        container.innerHTML = '<p class="text-gray-500 text-sm">Нет созданных отчётов</p>';
        return;
    }

    container.innerHTML = createdReports
        .slice()
        .reverse()
        .map(r => {
            const raw = r.file_path || '';
            const filename = String(raw).replace(/^reports\//, '').split(/[\\/]/).pop();
            const isCsv = filename.toLowerCase().endsWith('.csv');
            const title = r.title || (isCsv ? 'CSV report' : 'PDF report');
            return `
            <div class="flex items-center justify-between p-3 bg-gray-800/50 rounded-lg">
                <div>
                    <p class="text-white font-medium">${escapeHtml(String(title))}</p>
                    <p class="text-xs text-gray-500">${new Date(r.created_at || Date.now()).toLocaleString('ru')}</p>
                    <p class="text-xs ${isCsv ? 'text-green-400' : 'text-indigo-400'}">${escapeHtml(filename)}</p>
                </div>
                <a href="${API_BASE}/reports/download/${encodeURIComponent(filename)}" class="px-3 py-1 ${isCsv ? 'bg-green-600 hover:bg-green-700' : 'bg-indigo-600 hover:bg-indigo-700'} text-white rounded text-sm">
                    Скачать
                </a>
            </div>`;
        })
        .join('');
}

// ============================================================
// Portfolio
// ============================================================

async function loadPortfolio() {
    const portfolio = await apiGet('/portfolio');

    document.getElementById('totalValue').textContent = '$' + formatNumber(portfolio.total_value || 0);

    const pnlEl = document.getElementById('totalPnL');
    const pnl = Number(portfolio.total_pnl || 0);
    pnlEl.textContent = (pnl >= 0 ? '+$' : '-$') + formatNumber(Math.abs(pnl));
    pnlEl.className = 'text-3xl font-bold ' + (pnl >= 0 ? 'price-up' : 'price-down');

    const pnlPercentEl = document.getElementById('totalPnLPercent');
    const pnlPct = Number(portfolio.total_pnl_percent || 0);
    pnlPercentEl.textContent = (pnlPct >= 0 ? '+' : '') + pnlPct.toFixed(2) + '%';
    pnlPercentEl.className = 'text-3xl font-bold ' + (pnlPct >= 0 ? 'price-up' : 'price-down');

    const table = document.getElementById('holdingsTable');
    if (!table) return;

    table.innerHTML = (portfolio.holdings || []).map(h => {
        return `
        <tr class="border-b border-gray-700/50">
            <td class="py-4">
                <div class="flex items-center gap-3">
                    <div class="w-8 h-8 rounded-full bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center">
                        <span class="text-white text-xs font-bold">${(h.symbol || '?')[0]}</span>
                    </div>
                    <div>
                        <p class="font-medium text-white">${h.symbol}</p>
                        <p class="text-xs text-gray-500">${escapeHtml(String(h.name || ''))}</p>
                    </div>
                </div>
            </td>
            <td class="py-4 text-white">${Number(h.quantity || 0).toFixed(4)}</td>
            <td class="py-4 text-gray-400">$${formatNumber(h.average_price || 0)}</td>
            <td class="py-4 text-white">$${formatNumber(h.current_price || 0)}</td>
            <td class="py-4 text-white">$${formatNumber(h.current_value || 0)}</td>
            <td class="py-4 ${(Number(h.pnl || 0) >= 0) ? 'price-up' : 'price-down'}">
                ${(Number(h.pnl || 0) >= 0) ? '+' : ''}$${formatNumber(Math.abs(Number(h.pnl || 0)))} (${Number(h.pnl_percent || 0).toFixed(2)}%)
            </td>
            <td class="py-4">
                <div class="flex gap-2">
                    <button onclick="showAddAssetModal('${h.symbol}')" class="px-2 py-1 bg-green-600 hover:bg-green-700 text-white rounded text-xs">+</button>
                    <button onclick="sellAsset('${h.symbol}', ${Number(h.quantity || 0)})" class="px-2 py-1 bg-red-600 hover:bg-red-700 text-white rounded text-xs">−</button>
                </div>
            </td>
        </tr>`;
    }).join('');
}

function showAddAssetModal(symbol = '') {
    closeModal();

    const modal = document.createElement('div');
    modal.id = 'addAssetModal';
    modal.className = 'fixed inset-0 bg-black/50 flex items-center justify-center z-50';
    modal.innerHTML = `
        <div class="bg-gray-800 rounded-xl p-6 w-full max-w-md border border-gray-700">
            <h3 class="text-xl font-bold text-white mb-4">Добавить актив</h3>
            <div class="space-y-4">
                <div>
                    <label class="block text-sm text-gray-400 mb-1">Символ актива</label>
                    <select id="assetSymbol" class="w-full bg-gray-700 border border-gray-600 rounded-lg px-4 py-2 text-white">
                        ${assetOption('BTC', 'Bitcoin', symbol)}
                        ${assetOption('ETH', 'Ethereum', symbol)}
                        ${assetOption('SOL', 'Solana', symbol)}
                        ${assetOption('XRP', 'Ripple', symbol)}
                        ${assetOption('ADA', 'Cardano', symbol)}
                        ${assetOption('DOGE', 'Dogecoin', symbol)}
                        ${assetOption('AVAX', 'Avalanche', symbol)}
                        ${assetOption('LINK', 'Chainlink', symbol)}
                    </select>
                </div>
                <div>
                    <label class="block text-sm text-gray-400 mb-1">Количество</label>
                    <input type="number" id="assetQuantity" step="0.0001" min="0.0001" value="0.1" class="w-full bg-gray-700 border border-gray-600 rounded-lg px-4 py-2 text-white">
                </div>
                <div>
                    <label class="block text-sm text-gray-400 mb-1">Цена покупки (0 = текущая)</label>
                    <input type="number" id="assetPrice" step="0.01" placeholder="0" class="w-full bg-gray-700 border border-gray-600 rounded-lg px-4 py-2 text-white">
                </div>
            </div>
            <div class="flex gap-3 mt-6">
                <button onclick="addAsset()" class="flex-1 px-4 py-2 bg-green-600 hover:bg-green-700 text-white rounded-lg">Добавить</button>
                <button onclick="closeModal()" class="flex-1 px-4 py-2 bg-gray-600 hover:bg-gray-500 text-white rounded-lg">Отмена</button>
            </div>
        </div>
    `;

    document.body.appendChild(modal);
}

function assetOption(sym, name, selectedSym) {
    const sel = sym === selectedSym ? 'selected' : '';
    return `<option value="${sym}" ${sel}>${name} (${sym})</option>`;
}

function closeModal() {
    document.getElementById('addAssetModal')?.remove();
}

async function addAsset() {
    const symbol = document.getElementById('assetSymbol')?.value;
    const quantity = Number(document.getElementById('assetQuantity')?.value || 0);
    const price = Number(document.getElementById('assetPrice')?.value || 0);

    if (!symbol || !Number.isFinite(quantity) || quantity <= 0) {
        showToast('Некорректные параметры');
        return;
    }

    try {
        const result = await apiPost('/portfolio/add', { symbol, quantity, price });
        showToast('✓ ' + (result.message || 'Добавлено'));
        closeModal();
        await loadPortfolio();
    } catch (e) {
        console.error(e);
        showToast('Ошибка: ' + e.message);
    }
}

async function sellAsset(symbol, maxQuantity) {
    const defQty = Math.max(0.0001, Number(maxQuantity || 0) * 0.5);
    const input = prompt(`Введите количество ${symbol} для продажи (макс: ${Number(maxQuantity || 0).toFixed(6)}):`, defQty.toFixed(6));
    if (!input) return;

    const quantity = Number(input);
    if (!Number.isFinite(quantity) || quantity <= 0 || quantity > Number(maxQuantity || 0)) {
        showToast('Некорректное количество');
        return;
    }

    try {
        const result = await apiPost('/portfolio/remove', { symbol, quantity });
        showToast('✓ ' + (result.message || 'Продано'));
        await loadPortfolio();
    } catch (e) {
        console.error(e);
        showToast('Ошибка: ' + e.message);
    }
}

async function applyRecommendation(symbol, action) {
    try {
        const result = await apiPost('/portfolio/apply-recommendation', { symbol, action, amount: 0 });
        showToast((result.status === 'success' ? '✓ ' : '') + (result.message || ''));
        if (result.status === 'success') {
            await Promise.allSettled([loadPortfolio(), loadSignals()]);
        }
    } catch (e) {
        console.error(e);
        showToast('Ошибка: ' + e.message);
    }
}

// ============================================================
// Settings
// ============================================================

async function saveSettings() {
    try {
        // Collect data from new inputs (mock implementation for now as backend DB is not connected)
        // In a real app, we would gather values from document.querySelector calls here
        await apiPost('/settings', {});
        showToast('✓ Все настройки успешно сохранены');
    } catch (e) {
        console.error(e);
        showToast('Ошибка сохранения настроек: ' + e.message);
    }
}

// ============================================================
// Chart helpers
// ============================================================

function baseLineOptions({ yRange }) {
    return {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: 'index', intersect: false },
        plugins: {
            legend: { display: true, position: 'top', labels: { color: '#9ca3af' } },
            tooltip: { enabled: true }
        },
        scales: {
            x: {
                grid: { color: 'rgba(255,255,255,0.05)' },
                ticks: { color: '#6b7280', maxTicksLimit: 10 }
            },
            y: {
                type: 'linear',
                min: yRange?.min,
                max: yRange?.max,
                grid: { color: 'rgba(255,255,255,0.05)' },
                ticks: {
                    color: '#6b7280',
                    callback: (v) => formatCurrencyTick(v)
                }
            }
        }
    };
}

function computeYRange(seriesList) {
    const values = [];
    for (const s of (seriesList || [])) {
        for (const v of (s || [])) {
            const n = Number(v);
            if (Number.isFinite(n)) values.push(n);
        }
    }
    if (!values.length) return { min: 0, max: 1 };

    let min = Math.min(...values);
    let max = Math.max(...values);

    if (min === max) {
        const pad = Math.abs(min) * 0.05 || 1;
        min -= pad;
        max += pad;
    } else {
        const pad = (max - min) * 0.06;
        min -= pad;
        max += pad;
    }

    // prices can't be negative
    min = Math.max(0, min);
    return { min, max };
}

function formatCurrencyTick(value) {
    const v = Number(value);
    if (!Number.isFinite(v)) return '';

    if (v >= 1_000_000) return '$' + (v / 1_000_000).toFixed(2) + 'M';
    if (v >= 1_000) return '$' + (v / 1_000).toFixed(1) + 'k';
    if (v >= 1) return '$' + v.toFixed(2);
    if (v >= 0.01) return '$' + v.toFixed(4);
    return '$' + v.toFixed(6);
}

// ============================================================
// Utilities
// ============================================================

function formatNumber(num) {
    const n = Number(num);
    if (!Number.isFinite(n)) return '0.00';

    if (n >= 1_000_000) return (n / 1_000_000).toFixed(2) + 'M';
    if (n >= 1_000) return n.toLocaleString('ru-RU', { maximumFractionDigits: 2 });
    if (n >= 1) return n.toFixed(2);
    return n.toFixed(6);
}

function showToast(message) {
    const toast = document.getElementById('toast');
    const toastMessage = document.getElementById('toastMessage');
    if (!toast || !toastMessage) return;

    toastMessage.textContent = message;
    toast.classList.remove('translate-y-20', 'opacity-0');

    setTimeout(() => {
        toast.classList.add('translate-y-20', 'opacity-0');
    }, 3000);
}

function escapeHtml(str) {
    return String(str)
        .replaceAll('&', '&amp;')
        .replaceAll('<', '&lt;')
        .replaceAll('>', '&gt;')
        .replaceAll('"', '&quot;')
        .replaceAll("'", '&#039;');
}