// Nhận định: danh sách bài nhận định + poster (public/reports/index.json)
(function () {
    let cache = null;
    const esc = s => String(s || "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

    async function loadIndex() {
        if (cache) return cache;
        const r = await fetch("public/reports/index.json?t=" + Date.now());
        cache = r.ok ? await r.json() : [];
        return cache;
    }

    async function renderList() {
        const box = document.getElementById("rpt-body");
        if (!box) return;
        box.innerHTML = '<p class="rpt-muted">Đang tải...</p>';
        let list = [];
        try { list = await loadIndex(); } catch (e) { list = []; }
        if (!list.length) { box.innerHTML = '<p class="rpt-muted">Chưa có bài nhận định.</p>'; return; }
        box.innerHTML = list.map(r => `
            <div class="rpt-card" data-id="${esc(r.id)}">
                <img class="rpt-thumb" src="${esc(r.poster)}" alt="${esc(r.title)}" loading="lazy">
                <div class="rpt-meta">
                    <div class="rpt-date">${esc(r.date)}${(r.tags || []).map(t => ` <span class="rpt-tag">${esc(t)}</span>`).join("")}</div>
                    <div class="rpt-title">${esc(r.title)}</div>
                    <div class="rpt-sum">${esc(r.summary)}</div>
                </div>
            </div>`).join("");
        box.querySelectorAll(".rpt-card").forEach(el => el.addEventListener("click", () => openReport(el.dataset.id)));
    }

    async function openReport(id) {
        const box = document.getElementById("rpt-body");
        const r = (await loadIndex()).find(x => x.id === id);
        if (!box || !r) return;
        let md = "";
        try { const res = await fetch(r.body + "?t=" + Date.now()); md = res.ok ? await res.text() : ""; } catch (e) {}
        const html = window.marked ? (marked.parse ? marked.parse(md) : marked(md)) : "<pre>" + esc(md) + "</pre>";
        box.innerHTML = `
            <button class="rpt-back" id="rpt-back"><i class='bx bx-arrow-back'></i> Tất cả nhận định</button>
            <div class="rpt-date">${esc(r.date)}</div>
            <h2 class="rpt-h">${esc(r.title)}</h2>
            <a href="${esc(r.poster)}" target="_blank" rel="noopener"><img class="rpt-poster" src="${esc(r.poster)}" alt="${esc(r.title)}"></a>
            <div class="rpt-article markdown-body">${html}</div>`;
        document.getElementById("rpt-back")?.addEventListener("click", renderList);
        box.scrollTop = 0;
        if (location.hash !== "#nhan-dinh/" + id) history.replaceState(null, "", "#nhan-dinh/" + id);
    }

    function openPanel(id) {
        const p = document.getElementById("reports-panel"), ov = document.getElementById("reports-overlay");
        if (p) { p.style.display = "flex"; p.classList.add("open"); }
        if (ov) ov.style.display = "block";
        if (id) openReport(id); else renderList();
    }
    function closePanel() {
        const p = document.getElementById("reports-panel"), ov = document.getElementById("reports-overlay");
        if (p) { p.classList.remove("open"); p.style.display = "none"; }
        if (ov) ov.style.display = "none";
        if (location.hash.startsWith("#nhan-dinh")) history.replaceState(null, "", location.pathname + location.search);
    }

    function init() {
        document.getElementById("btn-open-reports")?.addEventListener("click", () => openPanel());
        document.getElementById("btn-close-reports")?.addEventListener("click", closePanel);
        document.getElementById("reports-overlay")?.addEventListener("click", closePanel);
        const m = location.hash.match(/^#nhan-dinh(?:\/(.+))?$/);
        if (m) openPanel(m[1]);
    }
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
