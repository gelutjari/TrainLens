/**
 * KAI Schedule Explorer — Frontend Logic
 *
 * Handles mode switching, API calls, progress display, and rendering.
 * No framework dependencies — vanilla JS + Tailwind CDN.
 */
(function () {
    "use strict";

    // ── Route Lookup ─────────────────────────────────────────────────
    const ROUTES = {
        YK: [
            { c: "GMR", n: "GAMBIR (Jakarta)", a: "barat" },
            { c: "PSE", n: "PASAR SENEN (Jakarta)", a: "barat" },
            { c: "BD", n: "BANDUNG", a: "barat" },
            { c: "KAC", n: "KIARACONDONG", a: "barat" },
            { c: "CP", n: "CILACAP", a: "barat" },
            { c: "SBI", n: "SURABAYA PASAR TURI", a: "timur" },
            { c: "ML", n: "MALANG", a: "timur" },
            { c: "BWI", n: "BANYUWANGI", a: "timur" },
            { c: "SMC", n: "SEMARANG PONCOL", a: "utara" },
            { c: "TG", n: "TEGAL", a: "utara" },
            { c: "PML", n: "PEMALANG", a: "utara" },
            { c: "KTA", n: "KUTOARJO", a: "lokal" },
            { c: "WT", n: "WATES", a: "lokal" },
            { c: "KT", n: "KLATEN", a: "lokal" },
        ],
        GMR: [
            { c: "BD", n: "BANDUNG", a: "selatan" },
            { c: "YK", n: "YOGYAKARTA", a: "timur" },
            { c: "SBI", n: "SURABAYA PASAR TURI", a: "timur" },
            { c: "ML", n: "MALANG", a: "timur" },
            { c: "KAC", n: "KIARACONDONG", a: "selatan" },
            { c: "CN", n: "CIREBON", a: "timur" },
            { c: "KTA", n: "KUTOARJO", a: "timur" },
        ],
        BD: [
            { c: "GMR", n: "GAMBIR (Jakarta)", a: "barat" },
            { c: "YK", n: "YOGYAKARTA", a: "timur" },
            { c: "SBI", n: "SURABAYA PASAR TURI", a: "timur" },
            { c: "ML", n: "MALANG", a: "timur" },
            { c: "KAC", n: "KIARACONDONG", a: "lokal" },
        ],
        PSE: [
            { c: "YK", n: "YOGYAKARTA", a: "timur" },
            { c: "BD", n: "BANDUNG", a: "selatan" },
            { c: "KTA", n: "KUTOARJO", a: "timur" },
        ],
        SBI: [
            { c: "YK", n: "YOGYAKARTA", a: "barat" },
            { c: "ML", n: "MALANG", a: "selatan" },
            { c: "BD", n: "BANDUNG", a: "barat" },
            { c: "GMR", n: "GAMBIR", a: "barat" },
        ],
        ML: [
            { c: "YK", n: "YOGYAKARTA", a: "barat" },
            { c: "SBI", n: "SURABAYA PASAR TURI", a: "utara" },
            { c: "BD", n: "BANDUNG", a: "barat" },
            { c: "GMR", n: "GAMBIR", a: "barat" },
        ],
    };

    // ── DOM Ref ─────────────────────────────────────────────────────
    const $ = (id) => document.getElementById(id);
    const el = {
        origin: $("origin"),
        mode: $("mode"),
        date: $("date"),
        dateStart: $("date-start"),
        dateEnd: $("date-end"),
        singleGroup: $("single-group"),
        rangeGroup: $("range-group"),
        searchBtn: $("search-btn"),
        progressArea: $("progress-area"),
        progressText: $("progress-text"),
        progressSub: $("progress-sub"),
        progressBar: $("progress-bar"),
        results: $("results"),
        statsRow: $("stats-row"),
        statRoutes: $("stat-routes"),
        statTrains: $("stat-trains"),
        statUnique: $("stat-unique"),
        statAvailable: $("stat-available"),
    };

    // ── State ───────────────────────────────────────────────────────
    let rangeMode = false;
    let currentData = null;
    let lastFetchTime = null;

    // ── Mode Toggle ─────────────────────────────────────────────────
    el.mode.onchange = () => {
        rangeMode = el.mode.value === "range";
        el.singleGroup.style.display = rangeMode ? "none" : "";
        el.rangeGroup.style.display = rangeMode ? "" : "none";
    };

    // ── Date Navigation ─────────────────────────────────────────────
    const shiftDay = (offset) => {
        const d = new Date(el.date.value + "T00:00:00");
        d.setDate(d.getDate() + offset);
        el.date.value = d.toISOString().slice(0, 10);
    };
    $("prev-day").onclick = () => shiftDay(-1);
    $("next-day").onclick = () => shiftDay(1);

    // ── Helpers ─────────────────────────────────────────────────────
    const toApiDate = (inp) => {
        const p = inp.value.split("-");
        return `${p[2]}-${p[1]}-${p[0]}`;
    };

    const fmtPrice = (harga) =>
        harga ? "Rp " + parseInt(harga).toLocaleString("id-ID") : "-";

    const showProgress = (show, pct, text, sub) => {
        if (!show) { el.progressArea.classList.add("hidden"); return; }
        el.progressArea.classList.remove("hidden");
        el.progressBar.style.width = pct + "%";
        if (text) el.progressText.textContent = text;
        if (sub) el.progressSub.textContent = sub;
    };

    const badge = (arah) =>
        arah === "barat"
            ? "bg-blue-100 text-blue-800"
            : arah === "timur"
                ? "bg-green-100 text-green-800"
                : arah === "utara"
                    ? "bg-purple-100 text-purple-800"
                    : "bg-orange-100 text-orange-800";

    const destInfo = (code) => {
        for (const key of Object.keys(ROUTES)) {
            for (const d of ROUTES[key]) {
                if (d.c === code) return d;
            }
        }
        return { n: code, a: "" };
    };

    // ── API Calls ───────────────────────────────────────────────────
    const api = async (path) => {
        const resp = await fetch(path);
        if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
        return resp.json();
    };

    // ── Search ──────────────────────────────────────────────────────
    el.searchBtn.onclick = async () => {
        const origin = el.origin.value;
        el.results.innerHTML = "";
        el.statsRow.classList.add("hidden");

        if (rangeMode) {
            await rangeSearch(origin);
        } else {
            await singleSearch(origin);
        }
    };

    async function singleSearch(origin) {
        const dateParam = toApiDate(el.date);
        showProgress(true, 5, `Mencari semua rute dari ${origin} pada ${dateParam}...`, "~15 detik");

        try {
            const data = await api(`/api/routes?origin=${origin}&date=${encodeURIComponent(dateParam)}`);
            showProgress(false);

            if (!data.success) {
                el.results.innerHTML = `<div class="bg-red-50 p-6 rounded-lg text-center"><p class="text-red-600">${data.error || "Unknown error"}</p></div>`;
                return;
            }

            currentData = data;
            lastFetchTime = new Date();
            let tTrains = 0, tAvail = 0, uniq = new Set();
            for (const k of Object.keys(data.results)) {
                const r = data.results[k];
                if (r.success) {
                    tTrains += r.total;
                    tAvail += r.tersedia;
                    (r.trains || []).forEach((t) => uniq.add(t.name));
                }
            }

            el.statRoutes.textContent = Object.keys(data.results).length;
            el.statTrains.textContent = tTrains;
            el.statUnique.textContent = uniq.size;
            el.statAvailable.textContent = tAvail;
            lastFetchTime = new Date();
            el.statsRow.classList.remove("hidden");
            renderRoutes(data);
        } catch (e) {
            showProgress(false);
            el.results.innerHTML = `<div class="bg-red-50 p-6 rounded-lg text-center"><p class="text-red-600">${e.message}</p></div>`;
        }
    }

    async function rangeSearch(origin) {
        const start = el.dateStart.value;
        const end = el.dateEnd.value;
        const days = getDates(start, end);
        const total = days.length;

        showProgress(true, 2, `Mencari ${total} hari...`, "Batch 3 paralel");
        const results = {};
        let done = 0;

        for (let i = 0; i < total; i += 3) {
            const batch = days.slice(i, i + 3);
            const promises = batch.map(async (entry) => {
                const [htmlDate, apiDate] = entry.split("|");
                try {
                    return { date: htmlDate, data: await api(`/api/search?origin=${origin}&dest=GMR&date=${encodeURIComponent(apiDate)}`) };
                } catch {
                    return { date: htmlDate, data: { success: false } };
                }
            });
            const batchRes = await Promise.all(promises);
            batchRes.forEach((r) => (results[r.date] = r.data));
            done += batch.length;
            showProgress(true, 5 + Math.round((done / total) * 85), `Hari ${done}/${total}...`, "");
        }

        showProgress(true, 95, "Menampilkan kalender...", "");
        renderCalendar(origin, "GMR", "GAMBIR", days, results);
        showProgress(false);
    }

    function getDates(start, end) {
        const dates = [];
        const cur = new Date(start + "T00:00:00");
        const last = new Date(end + "T00:00:00");
        while (cur <= last) {
            const y = cur.getFullYear();
            const m = String(cur.getMonth() + 1).padStart(2, "0");
            const d = String(cur.getDate()).padStart(2, "0");
            dates.push(`${y}-${m}-${d}|${d}-${m}-${y}`);
            cur.setDate(cur.getDate() + 1);
        }
        return dates;
    }

    function loadSingleDate(dateStr) {
        el.date.value = dateStr;
        el.mode.value = "single";
        rangeMode = false;
        el.singleGroup.style.display = "";
        el.rangeGroup.style.display = "none";
        el.searchBtn.click();
    }

    // ── Render: Route List ──────────────────────────────────────────
    function renderRoutes(data) {
        const sorted = Object.entries(data.results).sort();
        let html = "";

        // Tampilkan timestamp & sumber data
        var sourceInfo = data.refreshed === 0 ? 'CACHED (5 menit)' : 'LIVE';
        var timeStr = lastFetchTime ? lastFetchTime.toLocaleTimeString('id-ID') : '-';
        html += '<div class="text-xs text-gray-400 mb-3 flex gap-4">';
        html += '<span><i class="fas fa-clock mr-1"></i>Diperbarui: ' + timeStr + '</span>';
        html += '<span><i class="fas fa-database mr-1"></i>Sumber: <strong>' + sourceInfo + '</strong></span>';
        html += '<span><i class="fas fa-redo-alt mr-1"></i>Klik <strong>CARI</strong> untuk refresh data terbaru</span></div>';

        for (const [code, res] of sorted) {
            const trains = res.trains || [];
            if (!trains.length) continue;
            const info = destInfo(code);
            const tersedia = trains.filter((t) => t.avail).length;

            html += `<div class="bg-white rounded-xl shadow-sm border border-gray-200 mb-4 overflow-hidden">
                <div class="bg-gray-50 px-5 py-3 border-b flex items-center justify-between">
                    <div>
                        <h3 class="font-bold"><i class="fas fa-arrow-right text-blue-500 mr-2"></i>${info.n} (${code})</h3>
                        <span class="inline-block px-2 py-0.5 rounded text-xs font-medium mt-1 ${badge(info.a)}">${info.a.toUpperCase()}</span>
                    </div>
                    <span class="text-sm text-gray-500">${trains.length} jadwal <span class="text-green-600 font-medium">(${tersedia} tersedia)</span></span>
                </div>
                <div class="overflow-x-auto"><table class="w-full text-sm">
                <thead><tr class="bg-gray-50 text-gray-500 text-xs uppercase tracking-wider">
                    <th class="px-4 py-3 text-left">Kereta</th><th class="px-4 py-3 text-center">Brkt</th><th class="px-4 py-3 text-center">Tiba</th>
                    <th class="px-4 py-3 text-center">Durasi</th><th class="px-4 py-3 text-center">Kelas</th><th class="px-4 py-3 text-right">Harga</th><th class="px-4 py-3 text-center">Status</th>
                </tr></thead><tbody>`;

            for (const t of trains) {
                const stCls = t.avail ? "bg-green-100 text-green-800" : "bg-red-100 text-red-800";
                const stTxt = t.avail ? "Tersedia" : "Habis";
                const clsCls = t.gerbong === "EKS" ? "bg-yellow-100 text-yellow-800" : "bg-green-100 text-green-800";
                html += `<tr class="hover:bg-blue-50 ${t.avail ? "" : "opacity-60"}">
                    <td class="px-4 py-3 font-medium">${t.name}</td>
                    <td class="px-4 py-3 text-center font-medium">${t.brkt || "-"}</td>
                    <td class="px-4 py-3 text-center font-medium">${t.tiba || "-"}</td>
                    <td class="px-4 py-3 text-center text-gray-500">${t.dur || "-"}</td>
                    <td class="px-4 py-3 text-center"><span class="px-2 py-0.5 rounded text-xs font-medium ${clsCls}">${t.gerbong || "-"}</span></td>
                    <td class="px-4 py-3 text-right font-semibold">${fmtPrice(t.harga)}</td>
                    <td class="px-4 py-3 text-center"><span class="px-2 py-0.5 rounded-full text-xs font-medium ${stCls}">${stTxt}</span></td>
                </tr>`;
            }
            html += "</tbody></table></div></div>";
        }

        el.results.innerHTML = html || '<div class="text-center py-12 text-gray-400"><p>Tidak ada jadwal</p></div>';
    }

    // ── Render: Calendar ────────────────────────────────────────────
    function renderCalendar(origin, destCode, destName, days, results) {
        const monthNames = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"];
        const dayNames = ["Min", "Sen", "Sel", "Rab", "Kam", "Jum", "Sab"];

        let html = `<div class="bg-white rounded-xl shadow-sm border p-6 mb-4">
            <h3 class="font-bold text-lg mb-4"><i class="fas fa-calendar-alt text-blue-500 mr-2"></i>Kalender Harga ${destName}</h3>
            <div class="grid grid-cols-7 gap-1 mb-1">`;
        for (let i = 0; i < 7; i++) html += `<div class="text-center text-xs font-medium text-gray-500 py-1">${dayNames[i]}</div>`;
        html += "</div><div class='grid grid-cols-7 gap-1'>";

        // offset for first day of week (Monday-based)
        const firstDate = new Date(days[0].split("|")[0] + "T00:00:00");
        let offset = firstDate.getDay() - 1;
        if (offset < 0) offset = 6;
        for (let i = 0; i < offset; i++) html += "<div></div>";

        for (const entry of days) {
            const [htmlDate] = entry.split("|");
            const d = new Date(htmlDate + "T00:00:00");
            const dayNum = d.getDate();
            const isWeekend = d.getDay() === 0 || d.getDay() === 6;
            const res = results[htmlDate];

            let cellClass = "bg-gray-50";
            let priceText = "-";
            let availCount = 0, totalCount = 0, minPrice = Infinity;

            if (res && res.success && res.trains) {
                totalCount = res.total;
                const avail = res.trains.filter((t) => t.avail);
                availCount = avail.length;
                avail.forEach((t) => {
                    const p = parseInt(t.harga);
                    if (p && p > 0 && p < minPrice) minPrice = p;
                });
                if (availCount > 0) {
                    cellClass = "bg-green-50 border border-green-200";
                    priceText = minPrice < Infinity ? "Rp" + Math.round(minPrice / 1000) + "rb" : "?";
                } else if (totalCount > 0) {
                    cellClass = "bg-red-50 border border-red-100";
                    priceText = "Habis";
                }
            } else if (res && !res.success) {
                cellClass = "bg-yellow-50";
                priceText = "Err";
            }

            html += `<div class="${cellClass} rounded-lg p-2 text-center min-h-[65px] cursor-pointer hover:shadow-md transition-all"
                data-date="${htmlDate}">
                <div class="text-xs font-bold ${isWeekend ? "text-red-500" : "text-gray-700"}">${dayNum}</div>
                <div class="text-xs font-semibold mt-1 ${availCount > 0 ? "text-green-700" : "text-gray-400"}">${priceText}</div>
                ${totalCount > 0 ? `<div class="text-xs text-gray-400 mt-0.5">${availCount}/${totalCount}</div>` : ""}
            </div>`;
        }

        html += `</div>
            <div class="flex gap-4 mt-4 text-xs text-gray-500">
                <span><span class="inline-block w-3 h-3 bg-green-50 border border-green-200 rounded mr-1"></span>Tersedia</span>
                <span><span class="inline-block w-3 h-3 bg-red-50 border border-red-100 rounded mr-1"></span>Habis</span>
                <span><span class="inline-block w-3 h-3 bg-gray-100 rounded mr-1"></span>Tidak ada</span>
            </div></div>`;

        el.results.innerHTML = html;
        rangeResultsCache = results;
        rangeOriginCache = origin;
    }

    // Simpan hasil range search untuk klik cepat tanpa API call
    var rangeResultsCache = null;
    var rangeOriginCache = null;

    // Event delegation for calendar clicks
    el.results.addEventListener("click", function(e) {
        var target = e.target.closest("[data-date]");
        if (target) {
            var dateStr = target.getAttribute("data-date");
            if (rangeResultsCache && rangeResultsCache[dateStr]) {
                // Tampilkan detail dari data yang sudah ada
                var data = rangeResultsCache[dateStr];
                if (data.success && data.trains && data.trains.length > 0) {
                    showDayDetail(dateStr, data);
                } else {
                    loadSingleDate(dateStr);
                }
            } else {
                loadSingleDate(dateStr);
            }
        }
    });

    function showDayDetail(dateStr, data) {
        var bulan = ['Jan','Feb','Mar','Apr','Mei','Jun','Jul','Agu','Sep','Okt','Nov','Des'];
        var parts = dateStr.split('-');
        var displayDate = parseInt(parts[2]) + ' ' + bulan[parseInt(parts[1])-1] + ' ' + parts[0];

        var html = '<div class="mb-4 flex items-center gap-2">';
        html += '<button onclick="location.reload()" class="px-3 py-2 border border-gray-300 rounded-lg hover:bg-gray-100 text-sm"><i class="fas fa-arrow-left mr-1"></i>Kembali ke Kalender</button>';
        html += '<span class="text-gray-500">Detail jadwal <strong>' + displayDate + '</strong></span></div>';

        html += '<div class="bg-white rounded-xl shadow-sm border overflow-hidden"><div class="overflow-x-auto"><table class="w-full text-sm">';
        html += '<thead><tr class="bg-gray-50 text-gray-500 text-xs uppercase tracking-wider">';
        html += '<th class="px-4 py-3 text-left">Kereta</th><th class="px-4 py-3 text-center">Brkt</th><th class="px-4 py-3 text-center">Tiba</th>';
        html += '<th class="px-4 py-3 text-center">Durasi</th><th class="px-4 py-3 text-center">Kelas</th><th class="px-4 py-3 text-right">Harga</th><th class="px-4 py-3 text-center">Status</th>';
        html += '</tr></thead><tbody>';

        data.trains.forEach(function(t) {
            var stCls = t.avail ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800';
            var stTxt = t.avail ? 'Tersedia' : 'Habis';
            var clsCls = t.gerbong === 'EKS' ? 'bg-yellow-100 text-yellow-800' : 'bg-green-100 text-green-800';
            var price = t.harga ? 'Rp ' + parseInt(t.harga).toLocaleString('id-ID') : '-';
            html += '<tr class="hover:bg-blue-50 ' + (t.avail ? '' : 'opacity-60') + '">';
            html += '<td class="px-4 py-3 font-medium">' + t.name + '</td>';
            html += '<td class="px-4 py-3 text-center font-medium">' + (t.brkt || '-') + '</td>';
            html += '<td class="px-4 py-3 text-center font-medium">' + (t.tiba || '-') + '</td>';
            html += '<td class="px-4 py-3 text-center text-gray-500">' + (t.dur || '-') + '</td>';
            html += '<td class="px-4 py-3 text-center"><span class="px-2 py-0.5 rounded text-xs font-medium ' + clsCls + '">' + (t.gerbong || '-') + '</span></td>';
            html += '<td class="px-4 py-3 text-right font-semibold">' + price + '</td>';
            html += '<td class="px-4 py-3 text-center"><span class="px-2 py-0.5 rounded-full text-xs font-medium ' + stCls + '">' + stTxt + '</span></td>';
            html += '</tr>';
        });

        html += '</tbody></table></div></div>';
        el.results.innerHTML = html;
    }

})();
