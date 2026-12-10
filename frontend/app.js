document.addEventListener('DOMContentLoaded', () => {
    let appData = null;
    let currentSymbol = 'VNINDEX';
    let currentMiniTab = 'general';
    let tasChartInstance = null;

    const dashboardContent = document.getElementById('dashboard-content');
    const pageTitle = document.getElementById('page-title');
    const updateDate = document.getElementById('update-date');

    // Setup Markdown Options
    if (window.marked) {
        marked.setOptions({
            breaks: true,
            gfm: true
        });
    }

    // Fetch Data với cache-busting để luôn lấy dữ liệu mới nhất
    async function fetchData() {
        const ts = Date.now(); // timestamp để bypass browser cache
        try {
            const response = await fetch(`public/data.json?v=${ts}`);
            if (!response.ok) {
                const fallbackResponse = await fetch(`data.json?v=${ts}`);
                if (!fallbackResponse.ok) throw new Error("Data not found");
                appData = await fallbackResponse.json();
            } else {
                appData = await response.json();
            }
            if (!appData) throw new Error("Dữ liệu trống");
            initSectorModal(appData);
            renderIndexSnapshot();
            renderMarketBreadth();
            renderDashboard();
        } catch (error) {
            console.error('Error fetching data:', error);
            dashboardContent.innerHTML = `
                <div class="glass" style="padding: 32px; text-align: center; color: var(--negative);">
                    <i class='bx bx-error-circle' style="font-size: 48px; margin-bottom: 16px;"></i>
                    <h3>Lỗi tải dữ liệu</h3>
                    <p>Không thể kết nối đến máy chủ hoặc dữ liệu chưa được cập nhật.</p>
                    <p style="font-size: 12px; opacity: 0.7; margin-top: 10px;">Chi tiết lỗi: ${error.message}</p>
                </div>
            `;
        }
    }

    // Tự động reload data mỗi 5 phút (300.000ms)
    setInterval(() => {
        console.log('[Auto-refresh] Reloading data...');
        fetchData();
    }, 5 * 60 * 1000);

    // ─── Index Snapshot Bar (topbar — 3 ô cố định) ───────────────
    function renderIndexSnapshot() {
        const indices = ['VNINDEX', 'VN30', 'HNXINDEX'];
        indices.forEach(sym => {
            const d = appData && appData[sym];
            const priceEl = document.getElementById(`snap-price-${sym}`);
            const chgEl   = document.getElementById(`snap-chg-${sym}`);
            const card    = document.getElementById(`snap-${sym}`);
            if (!priceEl || !chgEl || !card) return;

            if (!d) {
                priceEl.textContent = '—';
                chgEl.textContent   = '—';
                return;
            }
            const close = d.close || 0;
            const chg   = d.change_pc !== undefined ? d.change_pc : 0;
            const sign  = chg > 0 ? '+' : '';
            const color = chg > 0 ? 'var(--positive)' : chg < 0 ? 'var(--negative)' : 'var(--flat)';

            priceEl.textContent = close.toLocaleString('vi-VN', {maximumFractionDigits: 2});
            chgEl.textContent   = `${sign}${chg.toFixed(2)}%`;
            chgEl.style.color   = color;
            card.style.borderColor = chg > 0 ? 'rgba(74,222,128,0.3)' : chg < 0 ? 'rgba(248,113,113,0.3)' : 'rgba(255,255,255,0.1)';
        });
    }

    // ─── Market Breadth Bar ───────────────────────────────────────
    function renderMarketBreadth() {
        const bar = document.getElementById('market-breadth-bar');
        const raw = appData && appData['__global__'] && appData['__global__']['raw_stocks'];
        
        if (!bar || !raw) {
            if (bar) bar.style.display = 'none';
            return;
        }

        const stocks = Object.values(raw);
        const total = stocks.length;
        if (total === 0) return;

        let up = 0, down = 0;
        let h52 = 0, l52 = 0;
        let sma50_up = 0, sma200_up = 0;
        let trend_up = 0;

        stocks.forEach(s => {
            if (s.change_pc > 0) up++;
            if (s.change_pc < 0) down++;
            if (s.is_new_high_52w) h52++;
            if (s.is_new_low_52w) l52++;
            if (s.is_above_sma50) sma50_up++;
            if (s.is_above_sma200) sma200_up++;
            if (s.is_uptrend) trend_up++;
        });

        // 1. Tăng/Giảm
        const up_pct = Math.round((up / total) * 100) || 0;
        const down_pct = Math.round((down / total) * 100) || 0;
        document.getElementById('br-up-label').textContent = `Tăng (${up_pct}%)`;
        document.getElementById('br-down-label').textContent = `(${down_pct}%) Giảm`;
        document.getElementById('br-up-fill').style.width = `${up_pct}%`;
        document.getElementById('br-down-fill').style.width = `${down_pct}%`;

        // 2. Đỉnh/Đáy 52T (Dùng max là tổng số mã chạm đỉnh+đáy hoặc min 1 để tránh /0)
        const hl_total = h52 + l52;
        const h_pct = hl_total > 0 ? Math.round((h52 / hl_total) * 100) : 0;
        const l_pct = hl_total > 0 ? Math.round((l52 / hl_total) * 100) : 0;
        document.getElementById('br-high-label').textContent = `Đỉnh mới (${h52})`;
        document.getElementById('br-low-label').textContent = `(${l52}) Đáy mới`;
        document.getElementById('br-high-fill').style.width = hl_total > 0 ? `${h_pct}%` : '50%';
        document.getElementById('br-low-fill').style.width = hl_total > 0 ? `${l_pct}%` : '50%';

        // 3. SMA50
        const s50_up_pct = Math.round((sma50_up / total) * 100) || 0;
        const s50_dn_pct = 100 - s50_up_pct;
        document.getElementById('br-sma50-up-label').textContent = `Trên (${s50_up_pct}%)`;
        document.getElementById('br-sma50-down-label').textContent = `(${s50_dn_pct}%) Dưới`;
        document.getElementById('br-sma50-fill').style.width = `${s50_up_pct}%`;

        // 4. SMA200
        const s200_up_pct = Math.round((sma200_up / total) * 100) || 0;
        const s200_dn_pct = 100 - s200_up_pct;
        document.getElementById('br-sma200-up-label').textContent = `Trên (${s200_up_pct}%)`;
        document.getElementById('br-sma200-down-label').textContent = `(${s200_dn_pct}%) Dưới`;
        document.getElementById('br-sma200-fill').style.width = `${s200_up_pct}%`;

        // 5. Xu hướng tăng
        const trend_up_pct = Math.round((trend_up / total) * 100) || 0;
        const trend_dn_pct = 100 - trend_up_pct;
        document.getElementById('br-trend-up-label').textContent = `Có (${trend_up_pct}%)`;
        document.getElementById('br-trend-down-label').textContent = `(${trend_dn_pct}%) Không`;
        document.getElementById('br-trend-fill').style.width = `${trend_up_pct}%`;

        // Hiển thị bar trên mọi tab
        bar.style.display = 'flex';
    }

    // ─── Candle Pattern Badges ────────────────────────────────────
    function renderCandleBadges(patterns) {
        const el = document.getElementById('candle-badges');
        if (!el) return;
        if (!patterns || patterns.length === 0) { el.style.display = 'none'; return; }
        el.style.display = 'flex';
        el.innerHTML = patterns.map(p => {
            const cls = p.type === 'bullish' ? 'badge-bull' : p.type === 'bearish' ? 'badge-bear' : 'badge-neutral';
            return `<div class="candle-badge ${cls}">
                <span class="badge-name">${p.name}</span>
                <span class="badge-desc">${p.desc}</span>
            </div>`;
        }).join('');
    }

    // ─── S/R Zones Strip ─────────────────────────────────────────
    function renderSRZones(zones) {
        const el = document.getElementById('sr-zones');
        if (!el) return;
        if (!zones || zones.length === 0) { el.style.display = 'none'; return; }
        el.style.display = 'flex';
        const items = zones.map(z => {
            const isNear = z.near;
            const cls  = z.type === 'resistance' ? 'sr-resist' : 'sr-support';
            const nearBadge = isNear ? '<span class="sr-near">⚠️ Gần</span>' : '';
            const sign = z.dist_pct >= 0 ? '+' : '';
            return `<div class="sr-zone ${cls} ${isNear ? 'sr-zone-near' : ''}">
                <span class="sr-type">${z.type === 'resistance' ? '🔴 KC' : '🟢 HT'}</span>
                <span class="sr-level">${z.level.toFixed(2)}</span>
                <span class="sr-dist">${sign}${z.dist_pct.toFixed(1)}%</span>
                ${nearBadge}
            </div>`;
        }).join('');
        el.innerHTML = `<div class="sr-label"><i class='bx bx-layer'></i> Hỗ trợ / Kháng cự (52 tuần)</div><div class="sr-zones-list">${items}</div>`;
    }

    // ─── Sector Heatmap ───────────────────────────────────────────
    function renderSectorHeatmap(sectors) {
        const el = document.getElementById('sector-heatmap');
        if (!el) return;
        if (!sectors || sectors.length === 0) { el.innerHTML = '<span style="color:var(--text-secondary);font-size:.8rem;padding:8px">Chưa có dữ liệu ngành</span>'; return; }
        el.innerHTML = sectors.filter(s => s.sector !== 'VN30').map(s => {
            const v   = s.avg_change;
            const abs = Math.abs(v);
            // Color intensity: capped at 3%
            const intensity = Math.min(abs / 3, 1);
            const r = v < 0 ? Math.round(255 * intensity) : 0;
            const g = v > 0 ? Math.round(180 * intensity) : 0;
            const alpha = 0.08 + intensity * 0.35;
            const bg  = v > 0 ? `rgba(16,232,154,${alpha})` : v < 0 ? `rgba(255,77,109,${alpha})` : 'rgba(255,255,255,0.05)';
            const clr = v > 0 ? '#10e89a' : v < 0 ? '#ff4d6d' : '#94a3b8';
            const sign = v >= 0 ? '+' : '';
            return `<div class="sector-cell" style="background:${bg};border-color:${clr}22;">
                <span class="sector-name">${s.sector}</span>
                <span class="sector-chg" style="color:${clr}">${sign}${v.toFixed(2)}%</span>
                <span class="sector-cnt">${s.count} CP</span>
            </div>`;
        }).join('');
    }

    // ─── TAS Multi-chart (50 phiên) ───────────────────────────────
    const _tasCharts = {};

    window.switchTASTab = function(tab) {
        ['score','price','macd','stoch','mcdx'].forEach(t => {
            const panel = document.getElementById(`tas-chart-${t}`);
            const btn   = document.getElementById(`tab-tas-${t}`);
            if (panel) panel.style.display = t === tab ? 'block' : 'none';
            if (btn)   btn.classList.toggle('active', t === tab);
        });
        // Trigger Chart.js resize after display
        const c = _tasCharts[tab];
        if (c) c.resize();
    };

    function _destroyTASCharts() {
        Object.values(_tasCharts).forEach(c => { try { c.destroy(); } catch(e) {} });
        Object.keys(_tasCharts).forEach(k => delete _tasCharts[k]);
    }

    function _chartDefaults(title) {
        return {
            responsive: true,
            maintainAspectRatio: false,
            animation: { duration: 400 },
            plugins: {
                legend: { display: true, labels: { color: 'rgba(255,255,255,0.7)', boxWidth: 12, font: { size: 11 } } },
                tooltip: { mode: 'index', intersect: false,
                    titleColor: '#fff', bodyColor: 'rgba(255,255,255,0.85)',
                    backgroundColor: 'rgba(15,23,42,0.95)' }
            },
            scales: {
                x: { grid: { color: 'rgba(255,255,255,0.04)' }, ticks: { color: 'rgba(255,255,255,0.5)', maxTicksLimit: 12, font: { size: 10 } } },
                y: { grid: { color: 'rgba(255,255,255,0.07)' }, ticks: { color: 'rgba(255,255,255,0.55)', font: { size: 10 } } }
            }
        };
    }

    function renderTASChart(history) {  // kept for compatibility — calls renderTASCharts
        renderTASCharts(history);
    }

    function renderTASCharts(history) {
        _destroyTASCharts();
        if (!history || history.length < 2) return;

        const fmt = d => {
            if (!d || d.startsWith('D')) return d;
            const p = d.split('-');
            return p.length >= 3 ? p[2] + '/' + p[1] : d;
        };
        const labels = history.map(h => fmt(h.date));
        const N = history.length;

        // ── Chart 1: TAS Score ──────────────────────────────────────
        const cvScore = document.getElementById('tas-history-chart');
        if (cvScore) {
            const scores = history.map(h => h.score);
            _tasCharts['score'] = new Chart(cvScore, {
                type: 'line',
                data: {
                    labels,
                    datasets: [{
                        label: 'TAS Score',
                        data: scores,
                        borderColor: '#4f8ef7',
                        backgroundColor: 'rgba(79,142,247,0.08)',
                        borderWidth: 2,
                        pointBackgroundColor: scores.map(s =>
                            s >= 34 ? '#4ade80' : s >= 1 ? '#a3e635' : s >= -33 ? '#fb923c' : '#f87171'),
                        pointRadius: N <= 30 ? 4 : 2,
                        fill: true, tension: 0.35
                    }]
                },
                options: { ..._chartDefaults('TAS Score'),
                    plugins: { ..._chartDefaults().plugins, legend: { display: false },
                        annotation: undefined },
                    scales: {
                        x: _chartDefaults().scales.x,
                        y: { ..._chartDefaults().scales.y, min: -100, max: 100,
                            ticks: { color: 'rgba(255,255,255,0.55)', font: { size: 10 },
                                callback: v => v + '%' } }
                    }
                }
            });
        }

        // ── Chart 2: Giá + MA20/MA50 + Bollinger Bands ─────────────
        const cvPrice = document.getElementById('tas-price-chart');
        if (cvPrice) {
            const closes   = history.map(h => h.close   || null);
            const ma20arr  = history.map(h => h.ma20    || null);
            const ma50arr  = history.map(h => h.ma50    || null);
            const bbUpper  = history.map(h => h.bb_upper || null);
            const bbLower  = history.map(h => h.bb_lower || null);
            _tasCharts['price'] = new Chart(cvPrice, {
                type: 'line',
                data: {
                    labels,
                    datasets: [
                        { label: 'BB Upper', data: bbUpper, borderColor: 'rgba(148,163,184,0.3)',
                          borderWidth: 1, borderDash: [4,3], pointRadius: 0, fill: '+1',
                          backgroundColor: 'rgba(148,163,184,0.05)', tension: 0.2 },
                        { label: 'BB Lower', data: bbLower, borderColor: 'rgba(148,163,184,0.3)',
                          borderWidth: 1, borderDash: [4,3], pointRadius: 0, fill: false, tension: 0.2 },
                        { label: 'Giá đóng', data: closes, borderColor: '#f8fafc',
                          borderWidth: 2, pointRadius: 0, fill: false, tension: 0.2 },
                        { label: 'MA20', data: ma20arr, borderColor: '#fbbf24',
                          borderWidth: 1.5, pointRadius: 0, fill: false, tension: 0.2 },
                        { label: 'MA50', data: ma50arr, borderColor: '#60a5fa',
                          borderWidth: 1.5, pointRadius: 0, fill: false, tension: 0.2 },
                    ]
                },
                options: _chartDefaults('Giá + BB')
            });
        }

        // ── Chart 3: MACD ────────────────────────────────────────────
        const cvMACD = document.getElementById('tas-macd-chart');
        if (cvMACD) {
            const macdLine = history.map(h => h.macd        || null);
            const sigLine  = history.map(h => h.macd_signal || null);
            const hist     = history.map(h => h.macd_diff   || null);
            _tasCharts['macd'] = new Chart(cvMACD, {
                type: 'bar',
                data: {
                    labels,
                    datasets: [
                        { label: 'Histogram', data: hist, type: 'bar',
                          backgroundColor: hist.map(v => v >= 0 ? 'rgba(74,222,128,0.5)' : 'rgba(248,113,113,0.5)'),
                          yAxisID: 'y' },
                        { label: 'MACD', data: macdLine, type: 'line',
                          borderColor: '#4f8ef7', borderWidth: 1.5, pointRadius: 0,
                          fill: false, tension: 0.3, yAxisID: 'y' },
                        { label: 'Signal', data: sigLine, type: 'line',
                          borderColor: '#fb923c', borderWidth: 1.5, pointRadius: 0,
                          fill: false, tension: 0.3, yAxisID: 'y' },
                    ]
                },
                options: _chartDefaults('MACD')
            });
        }

        // ── Chart 4: Stochastic %K/%D ────────────────────────────────
        const cvStoch = document.getElementById('tas-stoch-chart');
        if (cvStoch) {
            const kLine = history.map(h => h.stoch_k || null);
            const dLine = history.map(h => h.stoch_d || null);
            _tasCharts['stoch'] = new Chart(cvStoch, {
                type: 'line',
                data: {
                    labels,
                    datasets: [
                        { label: '%K', data: kLine, borderColor: '#a78bfa', borderWidth: 1.5,
                          pointRadius: 0, fill: false, tension: 0.3 },
                        { label: '%D', data: dLine, borderColor: '#f472b6', borderWidth: 1.5,
                          pointRadius: 0, fill: false, tension: 0.3, borderDash: [4,3] },
                    ]
                },
                options: {
                    ..._chartDefaults('Stochastic'),
                    scales: {
                        x: _chartDefaults().scales.x,
                        y: { ..._chartDefaults().scales.y, min: 0, max: 100,
                            ticks: { color: 'rgba(255,255,255,0.55)', font: { size: 10 } } }
                    },
                    plugins: {
                        ..._chartDefaults().plugins,
                        annotation: {
                            annotations: {
                                ob: { type: 'line', yMin: 80, yMax: 80, borderColor: 'rgba(248,113,113,0.4)', borderWidth: 1, borderDash: [4,3], label: { content: 'Overbought 80', display: true, color: 'rgba(248,113,113,0.7)', font: { size: 9 } } },
                                os: { type: 'line', yMin: 20, yMax: 20, borderColor: 'rgba(74,222,128,0.4)', borderWidth: 1, borderDash: [4,3], label: { content: 'Oversold 20', display: true, color: 'rgba(74,222,128,0.7)', font: { size: 9 } } }
                            }
                        }
                    }
                }
            });
        }

        renderMCDXChart(history, labels);
    }

    // ── Chart 5: SmartMCDX (Tạo lập / Đầu cơ / Nhỏ lẻ) ──────────────
    function renderMCDXChart(history, labels) {
        const cv = document.getElementById('tas-mcdx-chart');
        const tabBtn = document.getElementById('tab-tas-mcdx');
        const hasData = history.some(h => h.mcdx_banker != null);
        if (tabBtn) tabBtn.style.display = hasData ? '' : 'none';
        if (!cv || !hasData) return;
        // Cột chồng: Tạo lập (đỏ) + Đầu cơ phần vượt Tạo lập (vàng) + Nhỏ lẻ (xanh) = 20
        const banker = history.map(h => h.mcdx_banker ?? null);
        const hotExtra = history.map(h => h.mcdx_hot == null ? null : Math.max(0, h.mcdx_hot - (h.mcdx_banker || 0)));
        const retail = history.map(h => h.mcdx_retail ?? null);
        const bankerMA = history.map(h => h.mcdx_banker_ma ?? null);
        const d = _chartDefaults('SmartMCDX');
        _tasCharts['mcdx'] = new Chart(cv, {
            type: 'bar',
            data: {
                labels,
                datasets: [
                    { label: 'Tạo lập (Banker)', data: banker, backgroundColor: 'rgba(239,68,68,0.85)', stack: 'm', order: 2 },
                    { label: 'Đầu cơ (Hot Money)', data: hotExtra, backgroundColor: 'rgba(250,204,21,0.8)', stack: 'm', order: 2 },
                    { label: 'Nhỏ lẻ (Retail)', data: retail, backgroundColor: 'rgba(34,197,94,0.45)', stack: 'm', order: 2 },
                    { label: 'MA Tạo lập', data: bankerMA, type: 'line', borderColor: '#f8fafc', borderWidth: 1.5,
                      pointRadius: 0, fill: false, tension: 0.3, order: 1 },
                ]
            },
            options: {
                ...d,
                scales: {
                    x: { ...d.scales.x, stacked: true },
                    y: { ...d.scales.y, stacked: true, min: 0, max: 20 }
                },
                plugins: { ...d.plugins, tooltip: { ...d.plugins.tooltip,
                    callbacks: { label: c => `${c.dataset.label}: ${(c.dataset.label.startsWith('Đầu cơ')
                        ? (history[c.dataIndex].mcdx_hot ?? 0) : (c.parsed.y ?? 0)).toFixed(1)}` } } }
            }
        });
    }

    // Mini histogram SmartMCDX cho thẻ tín hiệu (SVG, mỗi phiên 1 cột: đỏ = Tạo lập, vàng = Đầu cơ)
    function mcdxSparkSVG(hist) {
        if (!hist || !hist.length) return '';
        const W = 4, G = 1, H = 22, n = hist.length;
        const bars = hist.map(([b, h], i) => {
            const x = i * (W + G);
            const hh = Math.max(b, h) / 20 * H, bh = b / 20 * H;
            return `<rect x="${x}" y="0" width="${W}" height="${H}" fill="rgba(34,197,94,0.25)"/>` +
                   `<rect x="${x}" y="${(H - hh).toFixed(1)}" width="${W}" height="${hh.toFixed(1)}" fill="#facc15"/>` +
                   `<rect x="${x}" y="${(H - bh).toFixed(1)}" width="${W}" height="${bh.toFixed(1)}" fill="#ef4444"/>`;
        }).join('');
        return `<svg width="${n * (W + G)}" height="${H}" viewBox="0 0 ${n * (W + G)} ${H}" style="display:block">${bars}</svg>`;
    }

    // Helper: format số có dấu phẩy ngăn hàng nghìn
    function fmt(n, decimals = 0) {
        return Number(n).toLocaleString('en-US', { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
    }

    function renderSectorTable(sectors) {
        const container = document.getElementById('sector-accordion');
        if (!container) return;
        container.innerHTML = '';

        if (!sectors || sectors.length === 0) {
            container.innerHTML = '<p style="color:var(--text-secondary);padding:10px">Không có dữ liệu ngành</p>';
            return;
        }

        sectors
            .filter(s => s.sector !== 'VN30')   // Bỏ VN30 khỏi bảng ngành
            .forEach((s, idx) => {
            const chg = (s.avg_change || 0);
            const isPos = chg > 0;
            const chgColor = isPos ? 'var(--positive)' : (chg < 0 ? 'var(--negative)' : 'var(--text-secondary)');
            const chgSign = isPos ? '+' : '';
            const totalVal = (s.total_val || 0);

            const capUp   = s.cap_up   || 0;
            const capDown = s.cap_down || 0;
            const capRef  = s.cap_ref  || 0;
            const totalCap = capUp + capDown + capRef;
            let pctUp = 0, pctDown = 0, pctRef = 0;
            if (totalCap > 0) {
                pctUp   = (capUp   / totalCap * 100).toFixed(1);
                pctDown = (capDown / totalCap * 100).toFixed(1);
                pctRef  = (capRef  / totalCap * 100).toFixed(1);
            }
            const netCap   = capUp - capDown;
            const netColor = netCap > 0 ? 'var(--positive)' : (netCap < 0 ? 'var(--negative)' : 'var(--text-secondary)');
            const netSign  = netCap > 0 ? '+' : '';

            const sectorId = `sector-item-${idx}`;
            const item = document.createElement('div');
            item.className = 'sector-full-item';
            item.id = sectorId;

            item.innerHTML = `
                <div class="sector-full-header">
                    <span class="sec-name">${s.sector}</span>
                    <div class="sec-meta">
                        <span>${(s.tickers || []).length} mã</span>
                        <span>${fmt(totalVal, 1)} tỷ GT</span>
                        <span style="color:${chgColor};font-weight:600">${chgSign}${chg.toFixed(2)}%</span>
                        <span style="color:${netColor};font-weight:600">${netSign}${fmt(Math.abs(netCap))} tỷ ròng</span>
                    </div>
                </div>
                <div class="sector-full-body">
                    <div class="sec-flow-row">
                        <span class="sec-flow-label">Vốn hóa</span>
                        <div class="money-flow-bar" style="flex:1">
                            <div class="flow-up"   style="width:${pctUp}%"  title="Tăng: ${fmt(capUp)} tỷ"></div>
                            <div class="flow-ref"  style="width:${pctRef}%" title="Tham chiếu: ${fmt(capRef)} tỷ"></div>
                            <div class="flow-down" style="width:${pctDown}%" title="Giảm: ${fmt(capDown)} tỷ"></div>
                        </div>
                        <span style="min-width:150px;text-align:right;font-size:0.8rem">
                            <span style="color:var(--positive)">↑${fmt(capUp)} tỷ</span> /
                            <span style="color:var(--negative)">↓${fmt(capDown)} tỷ</span>
                        </span>
                    </div>
                    <div class="sec-tickers">
                        <strong>Cổ phiếu (${(s.tickers || []).length}):</strong> ${(s.tickers || []).join(', ')}
                    </div>
                </div>
            `;
            container.appendChild(item);
        });

        // Populate jump dropdown
        const jumpDd = document.getElementById('sector-jump-dropdown');
        if (jumpDd) {
            jumpDd.innerHTML = '<option value="">-- Chọn ngành để xem chi tiết --</option>';
            sectors.filter(s => s.sector !== 'VN30').forEach((s, idx) => {
                const chg = (s.avg_change || 0);
                const sign = chg > 0 ? '+' : '';
                const opt = document.createElement('option');
                opt.value = `sector-item-${idx}`;
                opt.textContent = `${s.sector}  ${sign}${chg.toFixed(2)}%`;
                jumpDd.appendChild(opt);
            });
            jumpDd.onchange = function() {
                if (!this.value) return;
                const el = document.getElementById(this.value);
                if (el) {
                    el.scrollIntoView({ behavior: 'smooth', block: 'start' });
                    el.style.outline = '2px solid var(--accent)';
                    setTimeout(() => el.style.outline = '', 2000);
                }
                this.value = '';
            };
        }
    }

    // ─── TAS Renderer ────────────────────────────────────────────────
    function renderTAS(tas) {
        if (!tas) return;

        const score  = tas.score;   // -100 → +100
        const label  = tas.label;
        const indics = tas.indicators || [];

        // Score text — hiển thị dương 0–100%, càng cao càng tốt (không dấu âm)
        const pctEl  = document.getElementById('tas-pct');
        const lblEl  = document.getElementById('tas-label');
        if (pctEl)  pctEl.textContent  = (score > 0 ? '+' : '') + score + '%';
        if (lblEl) {
            lblEl.textContent = label;
            lblEl.className   = 'tas-label ' + (
                label.includes('STRONG BULL') ? 'lbl-sbull' :
                label.includes('BULL')        ? 'lbl-bull'  :
                label.includes('STRONG BEAR') ? 'lbl-sbear' :
                label.includes('BEAR')        ? 'lbl-bear'  : 'lbl-neutral'
            );
        }

        // Gauge arc — arc total length ≈ 251px for a 80r semicircle
        const arcFill   = document.getElementById('tas-arc-fill');
        const needle    = document.getElementById('tas-needle');
        if (arcFill && needle) {
            const ARC_LEN  = 251;
            const pct01    = (score + 100) / 200;  // 0 → 1
            const offset   = ARC_LEN * (1 - pct01);
            arcFill.style.strokeDashoffset = offset;

            // Color by zone
            const color = score >= 34 ? '#4ade80' : score >= 1 ? '#a3e635' :
                          score === 0 ? '#94a3b8' : score >= -33 ? '#fb923c' : '#f87171';
            arcFill.style.stroke = color;

            // Needle: 0% = -90deg (left), 100% = +90deg (right)
            const deg = (pct01 * 180) - 90;
            needle.setAttribute('transform', `rotate(${deg}, 100, 100)`);
        }

        // Agreement Grid
        const tbody = document.getElementById('tas-grid-body');
        const tfoot = document.getElementById('tas-grid-foot');
        if (!tbody) return;
        tbody.innerHTML = '';
        let prevGroup = '';
        indics.forEach(ind => {
            const tr = document.createElement('tr');
            const dotClass = ind.status === 'Bullish' ? 'dot-bull' :
                             ind.status === 'Bearish' ? 'dot-bear' : 'dot-neutral';
            const scoreStr = ind.score > 0 ? `+${ind.score}` : `${ind.score}`;
            const groupCell = ind.group !== prevGroup
                ? `<td class="tas-group-cell" rowspan="1">${ind.group}</td>`
                : '<td class="tas-group-hidden"></td>';
            prevGroup = ind.group;
            tr.innerHTML = `
                ${groupCell}
                <td class="tas-name-cell">${ind.name}</td>
                <td><span class="tas-dot ${dotClass}"></span> <span class="tas-status">${ind.status}</span></td>
                <td class="tas-score-cell ${ind.score > 0 ? 'pos' : ind.score < 0 ? 'neg' : ''}">${scoreStr}</td>
            `;
            tbody.appendChild(tr);
        });

        // Footer total — dùng score với dấu +/-
        if (tfoot) {
            const scoreStr = (score > 0 ? '+' : '') + score + '%';
            tfoot.innerHTML = `
                <tr class="tas-total-row">
                    <td colspan="2"><strong>T\u1ed4NG \u0110I\u1ec2M</strong></td>
                    <td><strong>${label}</strong></td>
                    <td class="tas-score-cell ${score > 0 ? 'pos' : score < 0 ? 'neg' : ''}"><strong>${scoreStr}</strong></td>
                </tr>`;
        }
    }

    function renderDashboard() {

        if (!appData || !appData[currentSymbol]) {
            dashboardContent.innerHTML = `
                <div class="glass" style="padding: 32px; text-align: center;">
                    <p>Dữ liệu cho ${currentSymbol} đang được xử lý hoặc không có sẵn.</p>
                </div>
            `;
            return;
        }

        renderMarketBreadth();
        const data = appData[currentSymbol];
        
        // Update Titles
        pageTitle.textContent = `${currentSymbol} Dashboard`;
        updateDate.textContent = data.date || "N/A";

        // Use Template
        const template = document.getElementById('dashboard-template');
        const clone = template.content.cloneNode(true);

        // Format numbers
        const formatNum = (num) => new Intl.NumberFormat('vi-VN').format(num);
        
        const closeSpan = clone.getElementById('val-close');
        const changeSpan = clone.getElementById('val-change');
        const scoreCard = clone.getElementById('score-card');
        
        if (closeSpan && data.change_pc !== undefined) {
            const isPositive = data.change_pc > 0;
            const isNegative = data.change_pc < 0;
            const sign = isPositive ? '+' : '';
            
            let color = 'var(--flat)';
            let bgGlow = 'rgba(251, 191, 36, 0.05)';
            if (isPositive) { color = 'var(--positive)'; bgGlow = 'var(--positive-glow)'; }
            else if (isNegative) { color = 'var(--negative)'; bgGlow = 'var(--negative-glow)'; }
            
            closeSpan.textContent = formatNum(data.close);
            closeSpan.style.color = color;
            
            if (changeSpan) {
                const changeAbs = (data.change > 0 ? '+' : '') + (data.change || 0).toFixed(2);
                const changePc = sign + data.change_pc.toFixed(2) + '%';
                changeSpan.textContent = `(${changeAbs}  ${changePc})`;
                changeSpan.style.color = color;
            }
            
            if (scoreCard) {
                scoreCard.style.borderColor = color;
                scoreCard.style.boxShadow = `0 0 15px ${bgGlow}`;
            }
        } else if (closeSpan) {
            closeSpan.textContent = formatNum(data.close);
        }

        clone.getElementById('val-volume').textContent = formatNum(data.volume);
        clone.getElementById('val-pivot').textContent = data.technical.pivot ? formatNum(data.technical.pivot) : 'N/A';
        clone.getElementById('val-ma20').textContent = data.technical.ma20 ? formatNum(data.technical.ma20) : 'N/A';

        // Add to DOM first so we can attach events
        dashboardContent.innerHTML = '';
        dashboardContent.appendChild(clone);

        const markdownContainer = document.getElementById('markdown-content');
        const analysisTitle = document.getElementById('analysis-title');

        // Set Title & Content
        let markdownText = "";
        let titleText = "";
        if (currentMiniTab === 'general') {
            titleText = "Phân tích Tổng quan";
            markdownText = data.general_markdown || data.analysis_markdown || "Không có dữ liệu.";
        } else if (currentMiniTab === 'scenario') {
            titleText = "Kịch bản Thị trường";
            markdownText = data.scenario_markdown || "Không có dữ liệu kịch bản.";
        } else if (currentMiniTab === 'volume' || currentMiniTab === 'flow') {
            titleText = "Phân tích Dòng tiền";
            markdownText = data.volume_markdown || "Không có dữ liệu.";
        } else if (currentMiniTab === 'trend') {
            titleText = "Phân tích Xu hướng (Biến động)";
            markdownText = data.trend_markdown || "Không có dữ liệu.";
        }

        if (analysisTitle) {
            analysisTitle.textContent = titleText;
        }

        if (markdownContainer) {
            let html = "";
            if (window.marked) {
                html = marked.parse(markdownText);
            } else {
                html = "<p>" + markdownText + "</p>";
            }
            
            // Auto-highlight logic
            html = html.replace(/\b(giảm)\s*([\d.,]+)?(\s*%|\s*điểm|\s*CP)?/gi, '<span style="color: var(--negative); font-weight: 600;">$&</span>');
            html = html.replace(/\b(tăng)\s*([\d.,]+)?(\s*%|\s*điểm|\s*CP)?/gi, '<span style="color: var(--positive); font-weight: 600;">$&</span>');
            html = html.replace(/\b(thấp hơn)\s*([\d.,]+)?(\s*%|\s*điểm|\s*CP)?/gi, '<span style="color: var(--negative); font-weight: 600;">$&</span>');
            html = html.replace(/\b(cao hơn)\s*([\d.,]+)?(\s*%|\s*điểm|\s*CP)?/gi, '<span style="color: var(--positive); font-weight: 600;">$&</span>');
            html = html.replace(/\b(Hỗ trợ|tích cực)\b/gi, '<span style="color: var(--positive); font-weight: 600;">$&</span>');
            html = html.replace(/\b(Kháng cự|tiêu cực)\b/gi, '<span style="color: var(--negative); font-weight: 600;">$&</span>');

            markdownContainer.innerHTML = html;

            // ── Outsidebox highlight: scan tables sau khi inject HTML ──
            markdownContainer.querySelectorAll('table').forEach(table => {
                const rows = Array.from(table.querySelectorAll('tbody tr'));
                // Tô màu tất cả cell chứa % (dương/âm)
                rows.forEach(row => {
                    row.querySelectorAll('td').forEach(td => {
                        const txt = td.textContent.trim();
                        const match = txt.match(/([+-]?\d+\.?\d*)\s*%/);
                        if (match) {
                            const val = parseFloat(match[1]);
                            if (val > 0) td.classList.add('cell-positive');
                            else if (val < 0) td.classList.add('cell-negative');
                        }
                    });
                });
                // Highlight hàng đầu (top tăng) và hàng cuối (top giảm) — outsidebox style
                if (rows.length >= 2) {
                    rows[0].classList.add('row-top-gain');
                    rows[rows.length - 1].classList.add('row-top-loss');
                }
            });
        }

        // Tab-specific visibility flags
        const isFlowTab = (currentMiniTab === 'volume' || currentMiniTab === 'flow');
        const isGeneralTab = (currentMiniTab === 'general');
        const isScenarioTab = (currentMiniTab === 'scenario');
        const isTrendTab = (currentMiniTab === 'trend');
        const isSmcTab = (currentMiniTab === 'smc');

        // Toggle sections visibility based on mini sidetab
        const adCard = document.getElementById('ad-line-card');
        const sectorCard = document.getElementById('sector-section') || document.querySelector('.sector-section');
        const tasSection = document.getElementById('tas-section');
        const smcSection = document.getElementById('smc-section');
        const analysisSection = document.querySelector('.analysis-section');
        const candleBadges = document.getElementById('candle-badges');
        const srZones = document.getElementById('sr-zones');
        const swingSection = document.querySelector('.swing-signal-section');

        if (adCard) adCard.style.display = isFlowTab ? 'block' : 'none';
        if (sectorCard) sectorCard.style.display = isFlowTab ? 'block' : 'none';
        if (tasSection) tasSection.style.display = (isGeneralTab || isTrendTab) ? 'block' : 'none';
        if (smcSection) smcSection.style.display = isSmcTab ? 'block' : 'none';
        if (analysisSection) analysisSection.style.display = isSmcTab ? 'none' : 'block';
        if (candleBadges) candleBadges.style.display = (isGeneralTab || isTrendTab) ? 'flex' : 'none';
        if (srZones) srZones.style.display = (isGeneralTab || isScenarioTab || isTrendTab) ? 'flex' : 'none';
        if (swingSection) swingSection.style.display = (isGeneralTab || isTrendTab) ? 'block' : 'none';

        if (isSmcTab) {
            renderSMC(data.smc, currentSymbol);
        }

        // Render TAS + sparkline + narrative
        const tas = data.tas;
        if (tas) {
            renderTAS(tas);
            renderTASChart(tas.history || []);
        }

        // Render candle pattern badges
        renderCandleBadges(data.candle_patterns || []);

        // Render S/R zones strip
        renderSRZones(data.sr_zones || []);

        // Render sector heatmap
        let sectorData = data.sector_heatmap || [];
        if (typeof customSectors !== 'undefined' && customSectors && appData['__global__'] && appData['__global__'].raw_stocks) {
            sectorData = computeCustomSectors(appData['__global__'].raw_stocks) || sectorData;
        }

        renderSectorHeatmap(sectorData);
        renderSectorTable(sectorData);
        
        // Render Swing Signals (Accurate Swing Trading System)
        const swingSignals = data.swing_signals || (appData['__global__'] || {}).swing_signals;
        renderSwingSignals(swingSignals);

        // Render A/D Line chart (only if in flow tab)
        const adHistory = (appData['__global__'] || {}).ad_history || [];
        if (isFlowTab) {
            renderADLineChart(adHistory);
        }
        
        if (window.bindEditSectorButton) window.bindEditSectorButton();
    }

    // ── Swing Trading System Signals ─────────────────────────────────
    function renderSwingSignals(swingData) {
        const buyContainer  = document.getElementById('swing-buy-list');
        const sellContainer = document.getElementById('swing-sell-list');
        const buyCountEl    = document.getElementById('swing-buy-count');
        const sellCountEl   = document.getElementById('swing-sell-count');
        const statsEl       = document.getElementById('swing-breadth-stats');

        if (!buyContainer || !sellContainer) return;

        if (!swingData) {
            buyContainer.innerHTML  = '<span style="color:var(--text-secondary);font-size:0.8rem">Không có dữ liệu</span>';
            sellContainer.innerHTML = '<span style="color:var(--text-secondary);font-size:0.8rem">Không có dữ liệu</span>';
            return;
        }

        const buyList  = swingData.buy_today  || [];
        const sellList = swingData.sell_today || [];

        if (buyCountEl)  buyCountEl.textContent  = buyList.length;
        const confEl = document.getElementById('swing-buy-mcdx-count');
        const hasMcdx = buyList.some(s => s.mcdx_banker != null);
        if (confEl) {
            const nConf = swingData.buy_confirmed_count ?? buyList.filter(s => s.mcdx_ok).length;
            confEl.innerHTML = hasMcdx ? `Đạt QW + MCDX: <strong style="color:#ef4444">${nConf}</strong>` : '';
        }
        if (sellCountEl) sellCountEl.textContent = sellList.length;

        if (statsEl && swingData.total) {
            const upPct = (swingData.uptrend_count / swingData.total * 100).toFixed(1);
            statsEl.innerHTML = `Thị trường: <span style="color:#10e89a;font-weight:600">${swingData.uptrend_count} CP (${upPct}%) Uptrend</span> • <span style="color:#ff4d6d;font-weight:600">${swingData.downtrend_count} CP Downtrend</span>`;
        }

        // Render BUY list
        if (buyList.length === 0) {
            buyContainer.innerHTML = '<span style="color:#64748b;font-size:0.8rem;padding:6px">Phiên hôm nay không có mã phát tín hiệu MUA mới</span>';
        } else {
            buyContainer.innerHTML = buyList.map(s => {
                const chgColor = s.change_pc >= 0 ? '#10e89a' : '#ff4d6d';
                const chgSign  = s.change_pc >= 0 ? '+' : '';
                const hasM = s.mcdx_banker != null;
                const mTitle = hasM ? ` | SmartMCDX: Tạo lập ${s.mcdx_banker} (MA ${s.mcdx_banker_ma}), Đầu cơ ${s.mcdx_hot} — ${s.mcdx_status}` : '';
                const mBadge = !hasM ? '' : (s.mcdx_ok
                    ? `<span class="mcdx-badge mcdx-ok">MCDX ✓</span>`
                    : `<span class="mcdx-badge mcdx-wait">Chờ MCDX</span>`);
                return `
                    <div class="swing-card swing-buy-card${hasM && !s.mcdx_ok ? ' swing-card-dim' : ''}" title="Giá: ${fmt(s.price)}đ | SL: ${fmt(s.tsl)}đ | ${s.sector}${mTitle}">
                        <div style="display:flex;align-items:center;justify-content:space-between;gap:6px">
                            <span class="swing-sym">${s.ticker}</span>
                            ${mBadge}
                            <span style="color:${chgColor};font-size:0.75rem;font-weight:600">${chgSign}${s.change_pc}%</span>
                        </div>
                        ${hasM ? `<div style="display:flex;align-items:flex-end;justify-content:space-between;gap:6px;margin-top:4px">
                            ${mcdxSparkSVG(s.mcdx_hist)}
                            <span style="font-size:0.7rem;color:#fca5a5;white-space:nowrap" title="Tạo lập (Banker), thang 0-20">TL ${s.mcdx_banker}</span>
                        </div>` : ''}
                        <div style="display:flex;align-items:center;justify-content:space-between;gap:6px;margin-top:4px;font-size:0.75rem;color:#94a3b8">
                            <span>SL: <strong style="color:#e2e8f0">${fmt(s.tsl)}</strong></span>
                            <button class="btn-add-wl-quick" onclick="window.addWatchlistFromSwing && window.addWatchlistFromSwing('${s.ticker}', ${s.price}, ${s.tsl})" title="Thêm vào Khuyến nghị">
                                <i class='bx bx-plus'></i> KN
                            </button>
                        </div>
                    </div>
                `;
            }).join('');
        }

        // Render SELL list
        if (sellList.length === 0) {
            sellContainer.innerHTML = '<span style="color:#64748b;font-size:0.8rem;padding:6px">Phiên hôm nay không có mã phát tín hiệu BÁN</span>';
        } else {
            sellContainer.innerHTML = sellList.map(s => {
                const chgColor = s.change_pc >= 0 ? '#10e89a' : '#ff4d6d';
                const chgSign  = s.change_pc >= 0 ? '+' : '';
                return `
                    <div class="swing-card swing-sell-card" title="Giá: ${fmt(s.price)}đ | ${s.sector}">
                        <div style="display:flex;align-items:center;justify-content:space-between;gap:6px">
                            <span class="swing-sym">${s.ticker}</span>
                            <span style="color:${chgColor};font-size:0.75rem;font-weight:600">${chgSign}${s.change_pc}%</span>
                        </div>
                        <div style="display:flex;align-items:center;justify-content:space-between;gap:6px;margin-top:4px;font-size:0.75rem;color:#94a3b8">
                            <span>Giá: <strong style="color:#e2e8f0">${fmt(s.price)}</strong></span>
                            <span style="color:#ff4d6d;font-weight:600;font-size:0.7rem;background:rgba(255,77,109,0.15);padding:1px 5px;border-radius:4px">EXIT</span>
                        </div>
                    </div>
                `;
            }).join('');
        }
    }

    // ── A/D Line Chart ──────────────────────────────────────────────
    let adChartInstance = null;
    function renderADLineChart(adHistory) {
        const canvas = document.getElementById('ad-line-chart');
        if (!canvas || !adHistory || adHistory.length === 0) return;

        if (adChartInstance) { adChartInstance.destroy(); adChartInstance = null; }

        const labels   = adHistory.map(d => d.date.slice(5));   // MM-DD
        const cumData  = adHistory.map(d => d.cumulative);
        const advances = adHistory.map(d => d.advance);
        const declines = adHistory.map(d => -d.decline);

        // Color A/D line by slope: green if rising, red if falling
        const gradient = canvas.getContext('2d').createLinearGradient(0, 0, canvas.width, 0);
        gradient.addColorStop(0, 'rgba(74,222,128,0.8)');
        gradient.addColorStop(1, 'rgba(74,222,128,0.8)');

        adChartInstance = new Chart(canvas, {
            type: 'bar',
            data: {
                labels,
                datasets: [
                    {
                        type: 'line',
                        label: 'A/D Line (tích lũy)',
                        data: cumData,
                        borderColor: '#60a5fa',
                        backgroundColor: 'rgba(96,165,250,0.1)',
                        borderWidth: 2,
                        pointRadius: 0,
                        tension: 0.3,
                        fill: true,
                        yAxisID: 'yLine',
                        order: 0
                    },
                    {
                        type: 'bar',
                        label: 'Tăng',
                        data: advances,
                        backgroundColor: 'rgba(74,222,128,0.55)',
                        borderWidth: 0,
                        yAxisID: 'yBar',
                        order: 1
                    },
                    {
                        type: 'bar',
                        label: 'Giảm',
                        data: declines,
                        backgroundColor: 'rgba(248,113,113,0.55)',
                        borderWidth: 0,
                        yAxisID: 'yBar',
                        order: 1
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                interaction: { mode: 'index', intersect: false },
                plugins: {
                    legend: { display: true, labels: { color: '#94a3b8', font: { size: 11 }, boxWidth: 12, padding: 12 } },
                    tooltip: {
                        callbacks: {
                            label: ctx => {
                                if (ctx.dataset.label === 'Giảm') return `Giảm: ${Math.abs(ctx.raw)}`;
                                return `${ctx.dataset.label}: ${ctx.raw}`;
                            }
                        }
                    }
                },
                scales: {
                    x: {
                        ticks: { color: '#64748b', font: { size: 10 }, maxRotation: 45, maxTicksLimit: 18 },
                        grid: { color: 'rgba(255,255,255,0.04)' }
                    },
                    yLine: {
                        position: 'right',
                        ticks: { color: '#60a5fa', font: { size: 10 }, maxTicksLimit: 6 },
                        grid: { color: 'rgba(255,255,255,0.06)' },
                        title: { display: true, text: 'A/D tích lũy', color: '#60a5fa', font: { size: 10 } }
                    },
                    yBar: {
                        position: 'left',
                        ticks: { color: '#94a3b8', font: { size: 10 }, maxTicksLimit: 6,
                            callback: v => v < 0 ? Math.abs(v) : v
                        },
                        grid: { display: false },
                        title: { display: true, text: 'Số CP', color: '#94a3b8', font: { size: 10 } }
                    }
                }
            }
        });
    }

    // ── BigBeluga Smart Money Concepts (SMC) Renderer ───────────────
    function renderSMC(smc, symbol) {
        const smcSection = document.getElementById('smc-section');
        if (!smcSection) return;

        if (!smc || !smc.chart_series || smc.chart_series.length === 0) {
            const mdEl = document.getElementById('smc-interpretation-md');
            if (mdEl) mdEl.innerHTML = `<p style="color:var(--text-secondary);">Chưa có dữ liệu SMC cho ${symbol}. Vui lòng chạy lại data pipeline để cập nhật chỉ báo.</p>`;
            return;
        }

        // 1. Trend Pill
        const pill = document.getElementById('smc-trend-pill');
        if (pill) {
            const isBull = smc.trend === 1;
            const isBear = smc.trend === -1;
            pill.textContent = isBull ? '▲ BULLISH STRUCTURE' : isBear ? '▼ BEARISH STRUCTURE' : '— NEUTRAL';
            pill.className = 'smc-trend-pill ' + (isBull ? 'bull' : isBear ? 'bear' : 'neutral');
        }

        // 2. KPI Cards
        const structEl = document.getElementById('smc-kpi-struct');
        const structSub = document.getElementById('smc-kpi-struct-sub');
        if (structEl) {
            const last = smc.last_event;
            structEl.textContent = last ? `${last.txt} (${last.dir === 'bull' ? 'Tăng' : 'Giảm'})` : smc.trend_label;
            structEl.style.color = last && last.dir === 'bull' ? '#089981' : last && last.dir === 'bear' ? '#f23645' : '#e2e8f0';
            if (structSub) structSub.textContent = last ? `Mốc ${last.y.toLocaleString('vi-VN')} • ${last.x2_date}` : 'Chưa có tín hiệu mới';
        }

        const chochEl = document.getElementById('smc-kpi-choch');
        const chochSub = document.getElementById('smc-kpi-choch-sub');
        if (chochEl) {
            chochEl.textContent = smc.choch_level != null ? smc.choch_level.toLocaleString('vi-VN', { maximumFractionDigits: 2 }) : '—';
            if (chochSub) {
                if (smc.bos_level != null) {
                    chochSub.textContent = `BOS tiếp theo: ${smc.bos_level.toLocaleString('vi-VN', { maximumFractionDigits: 2 })}`;
                } else {
                    chochSub.textContent = smc.trend === 1 ? 'Hỗ trợ bảo vệ xu hướng Tăng' : 'Kháng cự đảo chiều sang Tăng';
                }
            }
        }

        const bullObEl = document.getElementById('smc-kpi-bullob');
        const bullObSub = document.getElementById('smc-kpi-bullob-sub');
        if (bullObEl) {
            const b0 = (smc.bull_obs && smc.bull_obs[0]) || null;
            bullObEl.textContent = b0 ? `${b0.btm.toLocaleString('vi-VN')} – ${b0.top.toLocaleString('vi-VN')}` : 'Không có';
            if (bullObSub) bullObSub.textContent = b0 ? `Mid: ${b0.avg.toLocaleString('vi-VN')} • ${b0.vol_pct}% KL (${b0.dist_pct >= 0 ? '+' : ''}${b0.dist_pct}%)` : 'Đã bị xuyên thủng hết';
        }

        const bearObEl = document.getElementById('smc-kpi-bearob');
        const bearObSub = document.getElementById('smc-kpi-bearob-sub');
        if (bearObEl) {
            const s0 = (smc.bear_obs && smc.bear_obs[0]) || null;
            bearObEl.textContent = s0 ? `${s0.btm.toLocaleString('vi-VN')} – ${s0.top.toLocaleString('vi-VN')}` : 'Không có';
            if (bearObSub) bearObSub.textContent = s0 ? `Mid: ${s0.avg.toLocaleString('vi-VN')} • ${s0.vol_pct}% KL (${s0.dist_pct >= 0 ? '+' : ''}${s0.dist_pct}%)` : 'Không gian tăng thoáng';
        }

        // 3. Volumetric Order Blocks List
        const obListEl = document.getElementById('smc-ob-list');
        if (obListEl) {
            const allObs = [
                ...(smc.bull_obs || []).map(x => ({ ...x, kind: 'BULL' })),
                ...(smc.bear_obs || []).map(x => ({ ...x, kind: 'BEAR' }))
            ];
            if (allObs.length === 0) {
                obListEl.innerHTML = '<p style="color:var(--text-secondary);font-size:0.85rem;padding:8px;">Không có Order Block nào còn hiệu lực.</p>';
            } else {
                obListEl.innerHTML = allObs.map(ob => {
                    const isBull = ob.kind === 'BULL';
                    const cls = isBull ? 'bull' : 'bear';
                    const sign = ob.dist_pct >= 0 ? '+' : '';
                    return `
                        <div class="smc-list-item ${cls}">
                            <div class="smc-item-left">
                                <span class="smc-badge ${cls}">${isBull ? 'BULL OB' : 'BEAR OB'}</span>
                                <div>
                                    <div class="smc-item-range">${ob.btm.toLocaleString('vi-VN')} – ${ob.top.toLocaleString('vi-VN')}</div>
                                    <div class="smc-item-meta">Mid: ${ob.avg.toLocaleString('vi-VN')} • ${ob.date}</div>
                                </div>
                            </div>
                            <div class="smc-item-right">
                                <div class="smc-vol-pct">${ob.vol_pct}% KL</div>
                                <div class="smc-item-meta">${sign}${ob.dist_pct}%</div>
                            </div>
                        </div>
                    `;
                }).join('');
            }
        }

        // 4. Structure Events List
        const evListEl = document.getElementById('smc-events-list');
        if (evListEl) {
            const evs = smc.events || [];
            if (evs.length === 0) {
                evListEl.innerHTML = '<p style="color:var(--text-secondary);font-size:0.85rem;padding:8px;">Chưa ghi nhận sự kiện cấu trúc.</p>';
            } else {
                evListEl.innerHTML = evs.slice(0, 10).map(ev => {
                    const isBull = ev.dir === 'bull';
                    const cls = isBull ? 'bull' : 'bear';
                    const label = ev.txt === 'x' ? 'Sweep (x)' : ev.txt;
                    return `
                        <div class="smc-list-item ${cls}">
                            <div class="smc-item-left">
                                <span class="smc-badge ${ev.txt === 'x' ? 'sweep' : cls}">${label}</span>
                                <div>
                                    <div class="smc-item-range">${ev.y.toLocaleString('vi-VN', { maximumFractionDigits: 2 })}</div>
                                    <div class="smc-item-meta">${ev.x1_date} → ${ev.x2_date}</div>
                                </div>
                            </div>
                            <div class="smc-item-right">
                                <span style="font-size:0.78rem;font-weight:600;color:${isBull ? '#089981' : '#f23645'};">${isBull ? 'Bullish' : 'Bearish'}</span>
                            </div>
                        </div>
                    `;
                }).join('');
            }
        }

        // 5. Interpretation Markdown
        const mdEl = document.getElementById('smc-interpretation-md');
        if (mdEl) {
            const md = smc.interpretation_markdown || '';
            let html = window.marked ? marked.parse(md) : `<p>${md}</p>`;
            html = html.replace(/\b(Bullish|TĂNG|MUA|Vùng Cầu|tích cực)\b/g, '<span style="color:#089981;font-weight:600;">$1</span>');
            html = html.replace(/\b(Bearish|GIẢM|BÁN|Vùng Cung|tiêu cực)\b/g, '<span style="color:#f23645;font-weight:600;">$1</span>');
            mdEl.innerHTML = html;
        }

        // 6. Chart + Toggles
        const chkOb = document.getElementById('smc-chk-ob');
        const chkFvg = document.getElementById('smc-chk-fvg');
        const chkMs = document.getElementById('smc-chk-ms');
        const redraw = () => {
            const canvas = document.getElementById('smc-canvas');
            if (!canvas) return;
            drawSMCChart(canvas, smc, {
                showOB: chkOb ? chkOb.checked : true,
                showFVG: chkFvg ? chkFvg.checked : true,
                showMS: chkMs ? chkMs.checked : true
            });
        };
        [chkOb, chkFvg, chkMs].forEach(el => {
            if (el) el.onchange = redraw;
        });
        requestAnimationFrame(redraw);
    }

    function drawSMCChart(canvas, smc, opts) {
        const series = smc.chart_series || [];
        if (series.length < 2) return;

        const wrap = canvas.parentElement;
        const width = wrap.clientWidth || 800;
        const height = 380;
        const dpr = window.devicePixelRatio || 1;
        canvas.width = width * dpr;
        canvas.height = height * dpr;
        canvas.style.width = width + 'px';
        canvas.style.height = height + 'px';

        const ctx = canvas.getContext('2d');
        ctx.scale(dpr, dpr);

        const pad = { top: 20, right: 78, bottom: 30, left: 16 };
        const plotW = width - pad.left - pad.right;
        const plotH = height - pad.top - pad.bottom;

        // Price bounds across candles + visible OBs
        let minP = Infinity, maxP = -Infinity;
        series.forEach(b => {
            if (b.low < minP) minP = b.low;
            if (b.high > maxP) maxP = b.high;
        });
        const margin = (maxP - minP) * 0.08 || 1;
        minP -= margin;
        maxP += margin;

        const n = series.length;
        const stepX = plotW / n;
        const candleW = Math.max(2, Math.min(10, stepX * 0.65));
        const dateToIdx = {};
        series.forEach((b, i) => { dateToIdx[b.date] = i; });

        const xOf = idx => pad.left + (idx + 0.5) * stepX;
        const yOf = price => pad.top + ((maxP - price) / (maxP - minP)) * plotH;

        ctx.clearRect(0, 0, width, height);

        // Grid lines + Y-axis labels
        ctx.font = '11px Inter, sans-serif';
        ctx.textAlign = 'left';
        ctx.textBaseline = 'middle';
        const gridCount = 5;
        for (let g = 0; g <= gridCount; g++) {
            const p = minP + (maxP - minP) * (g / gridCount);
            const y = yOf(p);
            ctx.strokeStyle = 'rgba(255,255,255,0.06)';
            ctx.lineWidth = 1;
            ctx.beginPath();
            ctx.moveTo(pad.left, y);
            ctx.lineTo(width - pad.right, y);
            ctx.stroke();
            ctx.fillStyle = 'rgba(148,163,184,0.85)';
            ctx.fillText(p.toLocaleString('vi-VN', { maximumFractionDigits: 1 }), width - pad.right + 6, y);
        }

        // Helper: clamp price to plot area
        const clampY = y => Math.max(pad.top, Math.min(pad.top + plotH, y));

        // 1. Draw FVG Zones
        if (opts.showFVG) {
            const fvgs = [
                ...(smc.bull_fvgs || []).map(f => ({ ...f, bull: true })),
                ...(smc.bear_fvgs || []).map(f => ({ ...f, bull: false }))
            ];
            fvgs.forEach(f => {
                if (f.top < minP || f.btm > maxP) return;
                const startIdx = dateToIdx[f.date] !== undefined ? dateToIdx[f.date] : 0;
                const x1 = xOf(startIdx);
                const x2 = width - pad.right;
                const yTop = clampY(yOf(f.top));
                const yBtm = clampY(yOf(f.btm));
                ctx.fillStyle = f.bull ? 'rgba(8, 153, 129, 0.14)' : 'rgba(242, 54, 69, 0.14)';
                ctx.fillRect(x1, yTop, Math.max(4, x2 - x1), Math.max(2, yBtm - yTop));
                ctx.strokeStyle = f.bull ? 'rgba(8, 153, 129, 0.45)' : 'rgba(242, 54, 69, 0.45)';
                ctx.setLineDash([3, 3]);
                ctx.beginPath();
                ctx.moveTo(x1, (yTop + yBtm) / 2);
                ctx.lineTo(x2, (yTop + yBtm) / 2);
                ctx.stroke();
                ctx.setLineDash([]);
            });
        }

        // 2. Draw Volumetric Order Blocks
        if (opts.showOB) {
            const obs = [
                ...(smc.bull_obs || []).map(o => ({ ...o, bull: true })),
                ...(smc.bear_obs || []).map(o => ({ ...o, bull: false }))
            ];
            obs.forEach(o => {
                if (o.top < minP || o.btm > maxP) return;
                const startIdx = dateToIdx[o.date] !== undefined ? dateToIdx[o.date] : 0;
                const x1 = xOf(startIdx);
                const x2 = width - pad.right;
                const yTop = clampY(yOf(o.top));
                const yBtm = clampY(yOf(o.btm));
                const yMid = (yTop + yBtm) / 2;

                ctx.fillStyle = o.bull ? 'rgba(8, 153, 129, 0.22)' : 'rgba(242, 54, 69, 0.22)';
                ctx.fillRect(x1, yTop, Math.max(6, x2 - x1), Math.max(3, yBtm - yTop));

                // Mid-line
                ctx.strokeStyle = o.bull ? '#089981' : '#f23645';
                ctx.lineWidth = 1;
                ctx.setLineDash([4, 3]);
                ctx.beginPath();
                ctx.moveTo(x1, yMid);
                ctx.lineTo(x2, yMid);
                ctx.stroke();
                ctx.setLineDash([]);

                // Volume % badge on right edge
                ctx.fillStyle = o.bull ? '#10e89a' : '#ff4d6d';
                ctx.font = '600 10px Inter, sans-serif';
                ctx.textAlign = 'right';
                ctx.fillText(`${o.bull ? 'OB+' : 'OB-'} (${o.vol_pct}%)`, x2 - 4, yMid - 6);
                ctx.textAlign = 'left';
            });
        }

        // 3. Draw Candlesticks
        series.forEach((b, i) => {
            const x = xOf(i);
            const isUp = b.close >= b.open;
            const clr = isUp ? '#089981' : '#f23645';
            const yHigh = yOf(b.high);
            const yLow = yOf(b.low);
            const yOpen = yOf(b.open);
            const yClose = yOf(b.close);

            // Wick
            ctx.strokeStyle = clr;
            ctx.lineWidth = 1.2;
            ctx.beginPath();
            ctx.moveTo(x, yHigh);
            ctx.lineTo(x, yLow);
            ctx.stroke();

            // Body
            const bodyTop = Math.min(yOpen, yClose);
            const bodyH = Math.max(1.5, Math.abs(yClose - yOpen));
            ctx.fillStyle = clr;
            ctx.fillRect(x - candleW / 2, bodyTop, candleW, bodyH);
        });

        // 4. Draw Market Structure Lines (BOS / CHoCH / Sweep x)
        if (opts.showMS) {
            (smc.chart_events || []).forEach(ev => {
                if (ev.y < minP || ev.y > maxP) return;
                const i1 = dateToIdx[ev.x1_date] !== undefined ? dateToIdx[ev.x1_date] : 0;
                const i2 = dateToIdx[ev.x2_date] !== undefined ? dateToIdx[ev.x2_date] : n - 1;
                const x1 = xOf(i1);
                const x2 = xOf(i2);
                const y = yOf(ev.y);
                const clr = ev.dir === 'bull' ? '#089981' : '#f23645';

                ctx.strokeStyle = clr;
                ctx.lineWidth = ev.style === 'solid' ? 1.5 : 1.1;
                if (ev.style === 'dashed') ctx.setLineDash([5, 4]);
                else if (ev.style === 'dotted') ctx.setLineDash([2, 3]);
                else ctx.setLineDash([]);

                ctx.beginPath();
                ctx.moveTo(x1, y);
                ctx.lineTo(x2, y);
                ctx.stroke();
                ctx.setLineDash([]);

                // Bubble at x1
                ctx.fillStyle = clr;
                ctx.beginPath();
                ctx.arc(x1, y, 2.5, 0, Math.PI * 2);
                ctx.fill();

                // Label
                ctx.font = '700 10px Inter, sans-serif';
                ctx.textAlign = 'center';
                ctx.fillStyle = clr;
                ctx.fillText(ev.txt, (x1 + x2) / 2, ev.dir === 'bull' ? y - 7 : y + 10);
                ctx.textAlign = 'left';
            });
        }

        // X-axis date labels
        ctx.fillStyle = 'rgba(148,163,184,0.75)';
        ctx.font = '10px Inter, sans-serif';
        ctx.textAlign = 'center';
        const stepLbl = Math.max(1, Math.floor(n / 8));
        for (let i = 0; i < n; i += stepLbl) {
            const p = series[i].date.split('-');
            const lbl = p.length >= 3 ? `${p[2]}/${p[1]}` : series[i].date;
            ctx.fillText(lbl, xOf(i), height - 10);
        }

        // Interactive hover tooltip
        const tooltip = document.getElementById('smc-tooltip');
        canvas.onmousemove = e => {
            if (!tooltip) return;
            const rect = canvas.getBoundingClientRect();
            const mx = e.clientX - rect.left;
            const idx = Math.floor((mx - pad.left) / stepX);
            if (idx < 0 || idx >= n) {
                tooltip.style.display = 'none';
                return;
            }
            const b = series[idx];
            const isUp = b.close >= b.open;
            tooltip.style.display = 'block';
            tooltip.style.left = Math.min(width - 175, Math.max(10, mx + 12)) + 'px';
            tooltip.style.top = '12px';
            tooltip.innerHTML = `
                <div style="font-weight:700;margin-bottom:4px;color:#f8fafc;">${b.date}</div>
                <div>Mở: <strong>${b.open.toLocaleString('vi-VN')}</strong> | Cao: <strong>${b.high.toLocaleString('vi-VN')}</strong></div>
                <div>Thấp: <strong>${b.low.toLocaleString('vi-VN')}</strong> | Đóng: <strong style="color:${isUp ? '#089981' : '#f23645'}">${b.close.toLocaleString('vi-VN')}</strong></div>
                <div style="color:#94a3b8;margin-top:2px;">KL: ${b.volume.toLocaleString('vi-VN')}</div>
            `;
        };
        canvas.onmouseleave = () => {
            if (tooltip) tooltip.style.display = 'none';
        };
    }

    // Expose for sectors.js
    window.renderDashboard = renderDashboard;

    // Navigation setup
    const containers = document.querySelectorAll('.nav-item-container');
    const subNavItems = document.querySelectorAll('.sub-nav-item');

    // Handle clicking main symbols (accordion)
    containers.forEach(container => {
        const navItem = container.querySelector('.nav-item');
        navItem.addEventListener('click', () => {
            // If already active, don't collapse (or you can toggle it)
            if(!container.classList.contains('active')) {
                // Collapse all others
                containers.forEach(c => c.classList.remove('active'));
                container.classList.add('active');
                
                // Select first sub-tab automatically
                currentSymbol = container.getAttribute('data-symbol');
                currentMiniTab = 'general';
                
                // Update active state of sub-tabs
                const allSubTabs = document.querySelectorAll('.sub-nav-item');
                allSubTabs.forEach(t => t.classList.remove('active'));
                const firstTab = container.querySelector('.sub-nav-item[data-tab="general"]');
                if(firstTab) firstTab.classList.add('active');

                if (appData) renderDashboard();
            }
        });
    });

    // Handle clicking sub-tabs
    subNavItems.forEach(item => {
        item.addEventListener('click', (e) => {
            e.stopPropagation(); // prevent triggering parent
            
            // Update active state of sub-tabs globally
            document.querySelectorAll('.sub-nav-item').forEach(t => t.classList.remove('active'));
            item.classList.add('active');

            const parentContainer = item.closest('.nav-item-container');
            
            currentSymbol = parentContainer.getAttribute('data-symbol');
            currentMiniTab = item.getAttribute('data-tab');

            // Ensure parent is active
            document.querySelectorAll('.nav-item-container').forEach(c => c.classList.remove('active'));
            parentContainer.classList.add('active');

            if (appData) renderDashboard();
        });
    });

    // Init
    fetchData();
});
