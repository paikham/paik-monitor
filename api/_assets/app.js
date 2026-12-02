// =============================================================================
// THEBORN OSINT COMMAND · V22 (12-Round Fight Night Edition)
// =============================================================================
const BOOT_DATA = window.__THEBORN_DATA__ || {};
const DC_POSTS = BOOT_DATA.dcPosts || [];
const NEWS_ITEMS = BOOT_DATA.newsItems || [];
const YT_CHANNELS = BOOT_DATA.ytChannels || [];
const YT_SEARCH = BOOT_DATA.ytSearch || [];
const RYD_DATA = BOOT_DATA.rydData || {};
const DEFAULT_NEWS_KW = BOOT_DATA.defaultNewsKw || { RISK: [], PR: [], SPAM: [] };
const DEFAULT_RADAR_KW = BOOT_DATA.defaultRadarKw || { BOOST: [], STOP: [] };
const RAW_TITLES = BOOT_DATA.rawTitles || [];
const DC_PAGE2_META = BOOT_DATA.dcPage2Meta || { nos: [], titles: [] };

// 영구 마스터 저장소 키 (기존 V15~V21 천안문 박제·설정 100% 승계)
const NEWS_STORAGE_KEY = 'theborn_news_kw_master';
const RADAR_STORAGE_KEY = 'theborn_radar_kw_master';
const MANUAL_NEWS_CAT_KEY = 'theborn_manual_news_cat_master';
const LEARNED_TOKENS_KEY = 'theborn_learned_tokens_master';
const DC_SNAPSHOT_KEY = 'theborn_dc_snapshot_master';
const DC_DELETED_LOG_KEY = 'theborn_dc_deleted_log_master';
const DC_IGNORED_NOS_KEY = 'theborn_dc_ignored_nos_master';
const LAST_STOCK_PRICE_KEY = 'theborn_last_stock_master';
const AUTO_REFRESH_STATE_KEY = 'theborn_auto_refresh_master';
const ACTIVE_VIEW_KEY = 'theborn_v20_active_view';

let currentFilter = 'ALL';
let activeKeywordFilter = '';
let activeForensicCat = 'ALL';
let currentOverviewYtGroup = 'CRITIC';
let battleScope = 'BAEK_ONLY';
let chartMetric = 'VIEWS';
let expandedChannels = {};
let autoRefreshInterval = null;
let remainSeconds = 300;
let dcNewNosSet = new Set();
let dcUpDiffMap = {};

function loadStored(key, fallbackObj) {
    try {
        const saved = localStorage.getItem(key);
        if (saved) return JSON.parse(saved);
    } catch (e) {}
    return JSON.parse(JSON.stringify(fallbackObj));
}

// 신규 키워드 자동 병합
let userNewsKw = loadStored(NEWS_STORAGE_KEY, DEFAULT_NEWS_KW);
['벌금형', '벌금', '사법 제재', '식품위생법', '농지법', '상온 운반', '공갈', '송치'].forEach(k => {
    if (!userNewsKw.RISK.includes(k)) userNewsKw.RISK.unshift(k);
});
['샌드박스', '크리에이터', '파삭', '양념육', 'CP그룹', '태국', '동남아'].forEach(k => {
    if (!userNewsKw.PR.includes(k)) userNewsKw.PR.unshift(k);
});
localStorage.setItem(NEWS_STORAGE_KEY, JSON.stringify(userNewsKw));

let userRadarKw = loadStored(RADAR_STORAGE_KEY, DEFAULT_RADAR_KW);
let manualNewsCats = loadStored(MANUAL_NEWS_CAT_KEY, {});
let learnedTokens = loadStored(LEARNED_TOKENS_KEY, {});
let ignoredDeletedNos = new Set(loadStored(DC_IGNORED_NOS_KEY, []));

// 오학습 일반 단어 자동 청소
['분기', '연속', '억원', '만원', '매출', '적자', '영업손실', '적자폭', '결국', '직접', '해외사업', '사람들', '판매'].forEach(badTk => {
    if (learnedTokens[badTk]) delete learnedTokens[badTk];
});
localStorage.setItem(LEARNED_TOKENS_KEY, JSON.stringify(learnedTokens));

function escHtml(s) {
    return String(s || '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;');
}

function escJsAttr(s) {
    return escHtml(String(s || '').replace(/\\/g, '\\\\').replace(/'/g, "\\'").replace(/\r?\n/g, ' '));
}

function fmtNumKo(n) {
    n = Number(n) || 0;
    if (n >= 100000000) return (n / 100000000).toFixed(1) + '억';
    if (n >= 10000) return (n / 10000).toFixed(1) + '만';
    if (n >= 1000) return (n / 1000).toFixed(1) + '천';
    return n.toLocaleString();
}

// =============================================================================
// 🧭 네비게이션 · 단축키 · 플레이어 · 자동갱신
// =============================================================================
function switchView(viewName) {
    document.querySelectorAll('.view-section').forEach(sec => sec.classList.remove('active'));
    document.querySelectorAll('.nav-btn').forEach(btn => btn.classList.remove('active'));
    const target = document.getElementById('view-' + viewName);
    if (target) target.classList.add('active');
    const navBtn = document.querySelector(`.nav-btn[data-view="${viewName}"]`);
    if (navBtn) navBtn.classList.add('active');
    localStorage.setItem(ACTIVE_VIEW_KEY, viewName);
}

document.addEventListener('keydown', (e) => {
    if (['INPUT', 'TEXTAREA'].includes(document.activeElement.tagName)) {
        if (e.key === 'Escape') document.activeElement.blur();
        return;
    }
    if (e.key === '/') { e.preventDefault(); document.getElementById('quickSearchInput').focus(); }
    if (e.key === '1') switchView('overview');
    if (e.key === '2') switchView('news');
    if (e.key === '3') switchView('youtube');
    if (e.key === '4') switchView('dc');
    if (e.key === '5') switchView('finance');
});

function toggleDrawer(id) {
    const el = document.getElementById(id);
    if (!el) return;
    el.style.display = (el.style.display === 'block') ? 'none' : 'block';
}

function openSidePopup(url, name) {
    const w = 520;
    const h = Math.min(window.screen.availHeight - 60, 920);
    const left = window.screen.availWidth - w - 20;
    window.open(url, name, `width=${w},height=${h},left=${left},top=30,resizable=yes,scrollbars=yes`);
}

function playInlineVideo(vid, title) {
    const box = document.getElementById('inlinePlayerBox');
    const frame = document.getElementById('inlinePlayerFrame');
    const popBtn = document.getElementById('popupPlayerBtn');
    const watchUrl = `https://www.youtube.com/watch?v=${vid}`;
    document.getElementById('inlinePlayerTitle').textContent = '▶ ' + title;
    popBtn.onclick = () => openSidePopup(watchUrl, 'yt_popup_player');

    if (window.location.protocol === 'file:') {
        openSidePopup(watchUrl, 'yt_popup_player');
        return;
    }
    frame.src = `https://www.youtube.com/embed/${vid}?autoplay=1&rel=0`;
    box.style.display = 'block';
    box.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

function closeInlineVideo() {
    document.getElementById('inlinePlayerFrame').src = '';
    document.getElementById('inlinePlayerBox').style.display = 'none';
}

function formatRemainTime(sec) {
    const m = Math.floor(sec / 60);
    const s = sec % 60;
    return `${m}:${s < 10 ? '0' + s : s}`;
}

function startAutoRefreshCountdown() {
    const btn = document.getElementById('autoRefreshBtn');
    if (autoRefreshInterval) clearInterval(autoRefreshInterval);
    remainSeconds = 300;
    btn.style.color = '#10b981';
    btn.style.borderColor = '#10b981';
    btn.textContent = `⏱️ 자동갱신 ON (${formatRemainTime(remainSeconds)})`;
    autoRefreshInterval = setInterval(() => {
        remainSeconds--;
        if (remainSeconds <= 0) {
            clearInterval(autoRefreshInterval);
            location.reload();
        } else {
            btn.textContent = `⏱️ 자동갱신 ON (${formatRemainTime(remainSeconds)})`;
        }
    }, 1000);
}

function stopAutoRefreshCountdown() {
    const btn = document.getElementById('autoRefreshBtn');
    if (autoRefreshInterval) {
        clearInterval(autoRefreshInterval);
        autoRefreshInterval = null;
    }
    btn.textContent = '⏱️ 5분 자동갱신: OFF';
    btn.style.color = '';
    btn.style.borderColor = '';
}

function toggleAutoRefresh() {
    if (localStorage.getItem(AUTO_REFRESH_STATE_KEY) === 'ON') {
        localStorage.setItem(AUTO_REFRESH_STATE_KEY, 'OFF');
        stopAutoRefreshCountdown();
    } else {
        localStorage.setItem(AUTO_REFRESH_STATE_KEY, 'ON');
        startAutoRefreshCountdown();
    }
}

function initAutoRefreshState() {
    if (localStorage.getItem(AUTO_REFRESH_STATE_KEY) === 'ON') startAutoRefreshCountdown();
    else stopAutoRefreshCountdown();
}

function checkLastVisitStock() {
    const el = document.getElementById('currentStockPrice');
    if (!el) return;
    const curPrice = parseInt(el.getAttribute('data-raw') || '0', 10);
    const prevPrice = parseInt(localStorage.getItem(LAST_STOCK_PRICE_KEY) || '0', 10);
    const diffEl = document.getElementById('railStockDiff');
    if (prevPrice && prevPrice !== curPrice) {
        const diff = curPrice - prevPrice;
        diffEl.textContent = `직전 ${diff > 0 ? '+' : ''}${diff.toLocaleString()}`;
        diffEl.style.color = diff > 0 ? '#fb7185' : '#38bdf8';
    }
    if (curPrice > 0) localStorage.setItem(LAST_STOCK_PRICE_KEY, String(curPrice));
}

// =============================================================================
// 🥊 V22 12-ROUND FIGHT NIGHT: RYD 민심 & 화력 배틀 엔진
// =============================================================================
function isOznBaekVideo(v) {
    return /백종원|더본|쌈밥|대패|모욕죄|변호사|정솔|연돈|볼카츠|고소|빽다방|홍콩반점|예산|흑백|국감|점주|가맹|프랜차이즈|골목|빽햄|원산지|위생|농지|신공|종토방|펨코/.test(v.title || '');
}

function getVideoViewsNum(v) {
    const r = RYD_DATA[v.vid];
    const liveV = Number(v.views_num) || 0;
    const rydV = (r && r.ok) ? (Number(r.viewCount) || 0) : 0;
    return Math.max(liveV, rydV);
}

function calcVideoRydSummary(vid) {
    const r = RYD_DATA[vid];
    if (!r || !r.ok) return null;
    const rawL = Number(r.rawLikes) || 0;
    const rawD = Number(r.rawDislikes) || 0;
    const estL = Number(r.likes) || 0;
    const estD = Number(r.dislikes) || 0;
    const rawTot = rawL + rawD;
    const estTot = estL + estD;

    let pct = null;
    if (rawTot > 0) pct = (rawL / rawTot) * 100;
    else if (estTot > 0) pct = (estL / estTot) * 100;
    const likesHidden = (estL === 0 && rawTot > 0);
    return { rawL, rawD, rawTot, estL, estD, estTot, pct, likesHidden };
}

function getBattleVideoSlices() {
    const oznCh = YT_CHANNELS.find(c => c.key === 'OZN');
    const paikCh = YT_CHANNELS.find(c => c.key === 'PAIK');
    let oznVids = (oznCh && oznCh.videos) ? [...oznCh.videos] : [];
    let paikVids = (paikCh && paikCh.videos) ? [...paikCh.videos] : [];

    if (battleScope === 'BAEK_ONLY') {
        const onlyBaek = oznVids.filter(isOznBaekVideo);
        if (onlyBaek.length > 0) oznVids = onlyBaek;
    } else if (battleScope === 'SHORT4') {
        oznVids = oznVids.slice(0, 4);
        paikVids = paikVids.slice(0, 4);
    }
    return { oznVids, paikVids };
}

function renderBattleScoreboard() {
    const { oznVids, paikVids } = getBattleVideoSlices();

    const agg = (vids) => {
        let totalViews = 0, rawL = 0, rawD = 0, rydOkCnt = 0;
        let aceVid = null, aceViews = -1;
        vids.forEach(v => {
            const vw = getVideoViewsNum(v);
            totalViews += vw;
            if (vw > aceViews) { aceViews = vw; aceVid = v; }
            const s = calcVideoRydSummary(v.vid);
            if (s) {
                rydOkCnt++;
                rawL += s.rawL;
                rawD += s.rawD;
            }
        });
        const avgViews = vids.length ? Math.round(totalViews / vids.length) : 0;
        const rawTot = rawL + rawD;
        const approvalPct = rawTot > 0 ? (rawL / rawTot) * 100 : null;
        const likesPer10k = totalViews > 0 ? (rawL / (totalViews / 10000)) : 0;
        const dislikesPer10k = totalViews > 0 ? (rawD / (totalViews / 10000)) : 0;
        return {
            count: vids.length, totalViews, avgViews, rawL, rawD, rawTot,
            approvalPct, likesPer10k, dislikesPer10k, rydOkCnt,
            aceVid, aceViews: Math.max(0, aceViews)
        };
    };

    const O = agg(oznVids);
    const P = agg(paikVids);

    // RYD 상태 배지
    const totalOk = O.rydOkCnt + P.rydOkCnt;
    const totalExpected = O.count + P.count;
    const statusBadge = document.getElementById('rydStatusBadge');
    if (totalOk === totalExpected && totalExpected > 0) {
        statusBadge.className = 'badge b-green';
        statusBadge.textContent = `🟢 RYD 표본 ${(O.rawTot + P.rawTot).toLocaleString()}명 완료`;
    } else {
        statusBadge.className = 'badge b-pr';
        statusBadge.textContent = `⏳ RYD 보충 중 (${totalOk}/${totalExpected})`;
    }

    // 파이터 HP HUD
    const oAppNum = O.approvalPct !== null ? O.approvalPct : 0;
    const pAppNum = P.approvalPct !== null ? P.approvalPct : 0;
    const oAppStr = O.approvalPct !== null ? oAppNum.toFixed(1) + '%' : '-';
    const pAppStr = P.approvalPct !== null ? pAppNum.toFixed(1) + '%' : '-';

    document.getElementById('oznHudPct').textContent = oAppStr;
    document.getElementById('paikHudPct').textContent = pAppStr;
    document.getElementById('oznHpBar').style.width = Math.max(4, oAppNum) + '%';
    document.getElementById('paikHpBar').style.width = Math.max(4, pAppNum) + '%';
    document.getElementById('oznHudStats').innerHTML =
        `<span>비교 <b>${O.count}편</b> · 평균 <b>${fmtNumKo(O.avgViews)}</b></span>` +
        `<span>표본 👍<b>${O.rawL.toLocaleString()}</b> / 👎<b>${O.rawD.toLocaleString()}</b></span>`;
    document.getElementById('paikHudStats').innerHTML =
        `<span>비교 <b>${P.count}편</b> · 평균 <b>${fmtNumKo(P.avgViews)}</b></span>` +
        `<span>표본 👍<b>${P.rawL.toLocaleString()}</b> / 👎<b>${P.rawD.toLocaleString()}</b></span>`;

    // 5라운드 항목별 채점
    let oScore = 0, pScore = 0;
    const judge = (oWin, pWin) => {
        if (oWin) { oScore++; return ['🟢 오재나 WIN', 'rw-ozn']; }
        if (pWin) { pScore++; return ['🔴 백종원 WIN', 'rw-paik']; }
        return ['🟡 무승부', 'rw-draw'];
    };

    // R1: 편당 평균 조회수
    const [r1Lbl, r1Cls] = judge(O.avgViews > P.avgViews, P.avgViews > O.avgViews);
    const r1Share = Math.round((O.avgViews / ((O.avgViews + P.avgViews) || 1)) * 100);
    const r1Gap = (O.avgViews && P.avgViews)
        ? (O.avgViews >= P.avgViews ? `오재나 ${(O.avgViews / P.avgViews).toFixed(1)}배 우세` : `백종원 ${(P.avgViews / O.avgViews).toFixed(1)}배 (스폰서)`)
        : '-';

    // R2: RYD 표본 긍정률
    const [r2Lbl, r2Cls] = judge(oAppNum > pAppNum, pAppNum > oAppNum);
    const r2Share = Math.round((oAppNum / ((oAppNum + pAppNum) || 1)) * 100);
    const r2Gap = (oAppNum && pAppNum) ? `${Math.abs(oAppNum - pAppNum).toFixed(1)}%p 격차` : '-';

    // R3: 화력 순도 (1만뷰당 👍 표본 밀도)
    const [r3Lbl, r3Cls] = judge(O.likesPer10k > P.likesPer10k, P.likesPer10k > O.likesPer10k);
    const r3Share = Math.round((O.likesPer10k / ((O.likesPer10k + P.likesPer10k) || 1)) * 100);
    const r3Ratio = (P.likesPer10k > 0 && O.likesPer10k > 0)
        ? `오재나 순도 ${(O.likesPer10k / P.likesPer10k).toFixed(1)}배`
        : '광고 뻥튀기 판독';

    // R4: 👎 싫어요 피격전 (적을수록 승리)
    const [r4Lbl, r4Cls] = judge(O.rawD < P.rawD, P.rawD < O.rawD);
    const r4Share = Math.round((O.rawD / ((O.rawD + P.rawD) || 1)) * 100);
    const r4Ratio = (O.rawD > 0 && P.rawD > 0)
        ? `백종원 피격 ${(P.rawD / O.rawD).toFixed(1)}배`
        : '피격 집계';

    // R5: 최다 조회수 에이스 1:1 매치
    const [r5Lbl, r5Cls] = judge(O.aceViews > P.aceViews, P.aceViews > O.aceViews);
    const r5Share = Math.round((O.aceViews / ((O.aceViews + P.aceViews) || 1)) * 100);
    const oAceTitle = O.aceVid ? O.aceVid.title.slice(0, 14) + '..' : '-';
    const pAceTitle = P.aceVid ? P.aceVid.title.slice(0, 14) + '..' : '-';

    document.getElementById('roundScorePill').innerHTML =
        `<span style="color:var(--green);">${oScore}</span> : <span style="color:var(--red);">${pScore}</span>`;
    document.getElementById('navBattleScore').textContent = `${oScore}:${pScore}`;
    document.getElementById('kpiBattleScoreTag').textContent = `스코어 ${oScore}:${pScore} ↗`;

    const verdictEl = document.getElementById('battleVerdictChip');
    if (oScore >= 4) {
        verdictEl.className = 'verdict-chip b-green';
        verdictEl.textContent = '🏆 오재나 압도적 KO';
    } else if (oScore > pScore) {
        verdictEl.className = 'verdict-chip b-green';
        verdictEl.textContent = '🥊 오재나 판정 우세';
    } else if (pScore > oScore) {
        verdictEl.className = 'verdict-chip b-risk';
        verdictEl.textContent = '💸 백종원 스폰서 우세';
    } else {
        verdictEl.className = 'verdict-chip b-pr';
        verdictEl.textContent = '🔥 팽팽한 접전';
    }

    document.getElementById('roundsGrid').innerHTML = `
        <div class="round-card">
            <div class="round-head"><span>R1. 편당 평균 화력</span><span class="round-win-pill ${r1Cls}">${r1Lbl}</span></div>
            <div class="round-vals"><span style="color:var(--green);">${fmtNumKo(O.avgViews)}</span><span style="color:var(--red);">${fmtNumKo(P.avgViews)}</span></div>
            <div class="tug-bar"><span class="tug-mid-mark"></span><div style="width:${r1Share}%; background:var(--green);"></div><div style="width:${100 - r1Share}%; background:var(--red);"></div></div>
            <div class="round-foot"><span>총 ${fmtNumKo(O.totalViews)}</span><span>${r1Gap}</span></div>
        </div>

        <div class="round-card">
            <div class="round-head"><span>R2. RYD 민심 긍정률</span><span class="round-win-pill ${r2Cls}">${r2Lbl}</span></div>
            <div class="round-vals"><span style="color:var(--green);">${oAppStr}</span><span style="color:var(--red);">${pAppStr}</span></div>
            <div class="tug-bar"><span class="tug-mid-mark"></span><div style="width:${r2Share}%; background:var(--green);"></div><div style="width:${100 - r2Share}%; background:var(--red);"></div></div>
            <div class="round-foot"><span>${r2Gap}</span><span>표본 ${(O.rawTot + P.rawTot).toLocaleString()}명</span></div>
        </div>

        <div class="round-card">
            <div class="round-head"><span>R3. 화력 순도 (1만뷰당 👍)</span><span class="round-win-pill ${r3Cls}">${r3Lbl}</span></div>
            <div class="round-vals"><span style="color:var(--green);">${O.likesPer10k.toFixed(1)}표</span><span style="color:var(--red);">${P.likesPer10k.toFixed(1)}표</span></div>
            <div class="tug-bar"><span class="tug-mid-mark"></span><div style="width:${r3Share}%; background:var(--green);"></div><div style="width:${100 - r3Share}%; background:var(--red);"></div></div>
            <div class="round-foot"><span>${r3Ratio}</span><span>광고 뻥튀기 판독</span></div>
        </div>

        <div class="round-card">
            <div class="round-head"><span>R4. 👎 싫어요 피격전</span><span class="round-win-pill ${r4Cls}">${r4Lbl}</span></div>
            <div class="round-vals"><span style="color:var(--green);">👎 ${O.rawD.toLocaleString()}</span><span style="color:var(--red);">👎 ${P.rawD.toLocaleString()}</span></div>
            <div class="tug-bar"><span class="tug-mid-mark"></span><div style="width:${r4Share}%; background:var(--green);"></div><div style="width:${100 - r4Share}%; background:var(--red);"></div></div>
            <div class="round-foot"><span>적을수록 승리</span><span>${r4Ratio}</span></div>
        </div>

        <div class="round-card">
            <div class="round-head"><span>R5. 에이스 1:1 매치</span><span class="round-win-pill ${r5Cls}">${r5Lbl}</span></div>
            <div class="round-vals"><span style="color:var(--green);">${fmtNumKo(O.aceViews)}</span><span style="color:var(--red);">${fmtNumKo(P.aceViews)}</span></div>
            <div class="tug-bar"><span class="tug-mid-mark"></span><div style="width:${r5Share}%; background:var(--green);"></div><div style="width:${100 - r5Share}%; background:var(--red);"></div></div>
            <div class="round-foot" title="오재나: ${escHtml(O.aceVid ? O.aceVid.title : '')} vs 백종원: ${escHtml(P.aceVid ? P.aceVid.title : '')}">
                <span>${escHtml(oAceTitle)}</span><span>${escHtml(pAceTitle)}</span>
            </div>
        </div>
    `;

    renderMomentumChart(oznVids, paikVids);

    // 통합 상황실 KPI 동기화
    document.getElementById('kpiRydMain').innerHTML =
        `<span style="color:var(--green)">${oAppStr}</span> <span style="font-size:0.55em; color:var(--muted)">vs</span> <span style="color:var(--red)">${pAppStr}</span>`;
    document.getElementById('kpiRydSub').textContent = `👎${O.rawD.toLocaleString()} vs 👎${P.rawD.toLocaleString()} (${O.count} vs ${P.count}편)`;
    document.getElementById('kpiRydViewsSub').textContent = `평균 ${fmtNumKo(O.avgViews)} vs ${fmtNumKo(P.avgViews)}`;
}

function renderMomentumChart(oznVids, paikVids) {
    const maxViews = Math.max(
        1,
        ...oznVids.map(v => getVideoViewsNum(v)),
        ...paikVids.map(v => getVideoViewsNum(v))
    );

    const buildSide = (vids, label, colorVar, isGreen) => {
        const barsHtml = vids.map((v, idx) => {
            const vw = getVideoViewsNum(v);
            const s = calcVideoRydSummary(v.vid);
            const rydPct = (s && s.pct !== null) ? s.pct : null;
            let hPct = 10;
            let topVal = '-';
            let barColor = isGreen
                ? 'linear-gradient(180deg, #34d399, #059669)'
                : 'linear-gradient(180deg, #ff6b81, #be123c)';

            if (chartMetric === 'VIEWS') {
                hPct = Math.max(6, Math.round((vw / maxViews) * 100));
                topVal = fmtNumKo(vw);
            } else {
                if (rydPct !== null) {
                    hPct = Math.max(6, Math.round(rydPct));
                    topVal = Math.round(rydPct) + '%';
                    barColor = rydPct >= 70
                        ? 'linear-gradient(180deg, #34d399, #059669)'
                        : (rydPct >= 40 ? 'linear-gradient(180deg, #fbbf24, #d97706)' : 'linear-gradient(180deg, #ff4d6d, #9f1239)');
                } else {
                    hPct = 8;
                    topVal = '…';
                    barColor = '#334155';
                }
            }

            const rydTip = s ? ` | 긍정 ${rydPct !== null ? rydPct.toFixed(1) + '%' : '-'} (👍${s.rawL}/👎${s.rawD})` : '';
            const tip = `#${idx + 1}: ${v.title} | ${v.date} | 조회 ${v.views}${rydTip}`;
            return `
            <div class="m-bar-col" title="${escHtml(tip)}" onclick="playInlineVideo('${v.vid}', '${escJsAttr(v.title)}')">
                <span class="m-bar-val">${topVal}</span>
                <div class="m-bar-fill" style="height:${hPct}%; background:${barColor};"></div>
                <span class="m-bar-idx">#${idx + 1}</span>
            </div>`;
        }).join('');

        return `
        <div class="bar-chart-side">
            <div style="display:flex; justify-content:space-between; font-size:0.74em; font-weight:700;">
                <span style="color:${colorVar};">${label} (${vids.length}편 · 최신순 #1→#${vids.length})</span>
                <span style="color:var(--muted);">${chartMetric === 'VIEWS' ? '최대치 기준 상대높이' : '0~100% 긍정률'}</span>
            </div>
            <div class="bar-chart-bars">${barsHtml || "<span style='color:var(--muted); font-size:0.8em;'>영상 없음</span>"}</div>
        </div>`;
    };

    document.getElementById('momentumDualChart').innerHTML =
        buildSide(oznVids, '🎬 김재환 PD (오재나)', 'var(--green)', true) +
        buildSide(paikVids, '💸 백종원 본채널', 'var(--red)', false);
}

function setBattleScope(scope) {
    battleScope = scope;
    document.getElementById('btnBattleBaekOnly').classList.toggle('active', scope === 'BAEK_ONLY');
    document.getElementById('btnBattleAll12').classList.toggle('active', scope === 'ALL12');
    document.getElementById('btnBattleShort4').classList.toggle('active', scope === 'SHORT4');
    renderBattleScoreboard();
}

function setChartMetric(metric) {
    chartMetric = metric;
    document.getElementById('btnChartViews').classList.toggle('active', metric === 'VIEWS');
    document.getElementById('btnChartRyd').classList.toggle('active', metric === 'RYD');
    renderBattleScoreboard();
}

function buildRydMicroBarHtml(vid, showPlaceholder) {
    const s = calcVideoRydSummary(vid);
    if (!s) {
        return showPlaceholder
            ? `<div class="ryd-box" style="color:var(--muted);">⏳ RYD 표본 수집 대기 중...</div>`
            : '';
    }
    if (s.pct === null) {
        return `<div class="ryd-box" style="color:var(--muted);">⚪ RYD 표본 없음 (신규 업로드 직후)</div>`;
    }
    const pctStr = s.pct.toFixed(1);
    const disPct = (100 - s.pct).toFixed(1);
    const pctColor = s.pct >= 75 ? 'var(--green)' : (s.pct >= 45 ? 'var(--amber)' : 'var(--red)');
    const estText = s.likesHidden
        ? `<span style="color:var(--amber);">🔒좋아요비공개</span>`
        : (s.estTot > 0 ? `<span style="color:var(--muted);">추정 👍${fmtNumKo(s.estL)} / 👎${fmtNumKo(s.estD)}</span>` : '');
    return `
    <div class="ryd-box">
        <div class="ryd-top">
            <span><b style="color:${pctColor};">긍정 ${pctStr}%</b> · 표본 <b style="color:var(--green);">👍${s.rawL.toLocaleString()}</b> / <b style="color:var(--red);">👎${s.rawD.toLocaleString()}</b></span>
            ${estText}
        </div>
        <div class="ryd-bar">
            <div class="ryd-like-fill" style="width:${pctStr}%;"></div>
            <div class="ryd-dislike-fill" style="width:${disPct}%;"></div>
        </div>
    </div>`;
}

function buildCompactYtRowHtml(v, channelLabel, showRydPlaceholder, rankIdx) {
    const isShort = (v.title || '').includes('[Shorts]');
    const displayT = (v.title || '').replace('[Shorts]', '').trim();
    const sBadge = isShort ? `<span class="badge b-risk" style="padding:1px 5px; font-size:0.7em; margin-right:4px;">SHORTS</span>` : '';
    const chPrefix = channelLabel ? `<span style="color:var(--amber); font-weight:700;">[${escHtml(channelLabel)}]</span> ` : '';
    const rankTag = (rankIdx !== undefined && rankIdx !== null) ? `<span class="yt-rank-num">#${rankIdx + 1}</span>` : '';
    const rydHtml = buildRydMicroBarHtml(v.vid, showRydPlaceholder);
    return `
    <div class="yt-compact-row">
        <div class="yt-thumb-sm" onclick="playInlineVideo('${v.vid}', '${escJsAttr(v.title)}')" title="미니 플레이어로 바로 재생">
            <img src="${v.thumb}" alt="thumb" loading="lazy">
            <div class="yt-thumb-play">▶</div>
        </div>
        <div class="yt-row-body">
            <a class="yt-row-title" href="${v.link}" target="_blank">${rankTag}${sBadge}${chPrefix}${escHtml(displayT)}</a>
            <div class="yt-row-meta">
                <span>${escHtml(v.date)}</span>
                <span>·</span>
                <span>조회수 <b style="color:var(--sub);">${escHtml(v.views)}</b></span>
            </div>
            ${rydHtml}
        </div>
    </div>`;
}

function toggleExpandChannel(chKey) {
    expandedChannels[chKey] = !expandedChannels[chKey];
    renderYtArena();
}

function renderYtArena() {
    const buildGroup = (grp) => YT_CHANNELS.filter(c => c.group === grp).map(ch => {
        const isMain = (ch.key === 'OZN' || ch.key === 'PAIK');
        const isExp = !!expandedChannels[ch.key];
        const status = ch.is_live
            ? `<span style="color:var(--green); font-size:0.74em; font-weight:700;">● LIVE (${ch.videos.length}편)</span>`
            : `<span style="color:var(--muted); font-size:0.74em;">○ 스냅샷 (${ch.videos.length}편)</span>`;
        const badge = ch.key === 'PAIK'
            ? `<span class="badge b-risk" style="font-size:0.7em;">스폰서 추정 · 12R</span>`
            : (ch.key === 'OZN' ? `<span class="badge b-green" style="font-size:0.7em;">오가닉 · 12R</span>` : '');
        const expBtn = isMain
            ? `<button class="btn" style="padding:2px 7px; font-size:0.72em;" onclick="toggleExpandChannel('${ch.key}')">${isExp ? '▲ 접기' : `▼ ${ch.videos.length}편 모두 펼치기`}</button>`
            : '';
        return `
        <div>
            <div class="ch-header-bar">
                <div style="display:flex; align-items:center; gap:7px; flex-wrap:wrap;">
                    <a href="${ch.handle}" target="_blank">${escHtml(ch.name)} ↗</a>
                    ${badge}
                </div>
                <div style="display:flex; align-items:center; gap:7px;">
                    ${expBtn}
                    ${status}
                </div>
            </div>
            <div class="${isMain ? ('ch-scroll-wrap' + (isExp ? ' expanded' : '')) : ''}">
                ${ch.videos.map((v, i) => buildCompactYtRowHtml(v, '', isMain, isMain ? i : null)).join('')}
            </div>
        </div>`;
    }).join('');

    document.getElementById('ytCriticArena').innerHTML = buildGroup('CRITIC');
    document.getElementById('ytOfficialArena').innerHTML = buildGroup('OFFICIAL');
    document.getElementById('ytSearchArena').innerHTML =
        YT_SEARCH.map(v => buildCompactYtRowHtml(v, v.channel, false, null)).join('') ||
        "<div style='color:var(--muted); padding:12px;'>검색 결과 없음</div>";
}

function renderOverviewYt(group, btn) {
    currentOverviewYtGroup = group;
    if (btn) {
        btn.parentElement.querySelectorAll('.tab-pill').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
    }
    let list = [];
    if (group === 'SEARCH') {
        list = YT_SEARCH.map(v => ({ ...v, _ch: v.channel }));
    } else {
        YT_CHANNELS.filter(c => c.group === group).forEach(ch => {
            ch.videos.slice(0, 4).forEach(v => list.push({ ...v, _ch: ch.name }));
        });
        list.sort((a, b) => (a._age_min || 999999) - (b._age_min || 999999));
    }
    document.getElementById('overviewYtList').innerHTML =
        list.slice(0, 10).map(v => buildCompactYtRowHtml(v, v._ch, false, null)).join('');
}

function switchYtArenaMode(mode, btn) {
    btn.parentElement.querySelectorAll('.tab-pill').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById('ytVersusContainer').style.display = (mode === 'VERSUS') ? 'grid' : 'none';
    document.getElementById('ytSearchContainer').style.display = (mode === 'SEARCH') ? 'block' : 'none';
}

// 브라우저측 RYD 4편씩 청크 보충 조회 (API 429 제한 회피 + 실시간 반영)
async function refreshRydFromBrowser(forceAll = false) {
    const targetVids = [];
    const seen = new Set();
    YT_CHANNELS.forEach(ch => {
        if (ch.key === 'OZN' || ch.key === 'PAIK' || ch.key === 'TAMKO' || ch.key === 'SILLOK') {
            ch.videos.forEach(v => {
                if (v.vid && !seen.has(v.vid) && (forceAll || !RYD_DATA[v.vid] || !RYD_DATA[v.vid].ok)) {
                    seen.add(v.vid);
                    targetVids.push(v.vid);
                }
            });
        }
    });
    if (!targetVids.length) return;

    const badge = document.getElementById('rydStatusBadge');
    const CHUNK_SIZE = 4;
    for (let i = 0; i < targetVids.length; i += CHUNK_SIZE) {
        const chunk = targetVids.slice(i, i + CHUNK_SIZE);
        badge.className = 'badge b-pr';
        badge.textContent = `⏳ RYD 실시간 조회중 (${Math.min(i + chunk.length, targetVids.length)}/${targetVids.length})...`;

        await Promise.all(chunk.map(async (vid) => {
            try {
                const res = await fetch(`https://returnyoutubedislikeapi.com/votes?videoId=${vid}`);
                if (res.ok) {
                    const d = await res.json();
                    RYD_DATA[vid] = {
                        ok: true,
                        likes: Number(d.likes) || 0,
                        dislikes: Number(d.dislikes) || 0,
                        rawLikes: Number(d.rawLikes) || 0,
                        rawDislikes: Number(d.rawDislikes) || 0,
                        rating: Number(d.rating) || 0,
                        viewCount: Number(d.viewCount) || 0
                    };
                }
            } catch (e) {}
        }));

        renderBattleScoreboard();
        renderYtArena();
        renderOverviewYt(currentOverviewYtGroup);

        if (i + CHUNK_SIZE < targetVids.length) {
            await new Promise(r => setTimeout(r, 220));
        }
    }
}

// =============================================================================
// 📰 뉴스 분류 + 양면 대결 보드
// =============================================================================
const JOSA_REGEX = /(에서부터|으로부터|에서|으로|이랑|하고|부터|까지|마저|조차|에게|한테|처럼|보다|라고|이라|다는|라는|은|는|이|가|을|를|의|에|로|과|와|도|만|한|할|함|임)$/;
const PRED_REGEX = /(없어|없어도|없어서|있어|있어도|있어서|같아|같아서|있다|없다|같다|되다|하다|이다|봤다|왔다|갔다|했다|됐다|난다|준다|본다|한다|된다|하면|되면|오면|가면|보면|치면|쓰면|알면|나면|주면|받으면|먹으면|겠냐|겠노|겠네|하노|하냐|하나|할까|볼까|하자|해라|마라|거임|건가|인듯|인가|구만|구나|던데|는데|길래|잖아|더라|봐유|애유|네유|햇네|했네)$/;

const JS_NEUTRAL_OVERRIDE = [[/트리플스타|강승원|재혼|하객\s*포착/, '연예·하객 가십']];
const JS_HARD_RISK = [
    [/벌금형|벌금\s*\d|사법\s*제재|식품위생법|농지법\s*위반|생고기\s*상온|상온\s*운반|공갈.*송치|550만원\s*뜯어/, '사법제재·벌금형'],
    [/믿었는데|떠나가자|다\s*떠나|등\s*돌린|곡소리|비명|외면|눈물/, '점주 이탈·원성'],
    [/가맹점\s*\d+곳\s*줄|매출도?\s*동반\s*하락|가맹.*해지|폐업|폐점|문\s*닫|철수|퇴출|순감소|50곳\s*순감|꺾였다|급감|해지.*급증|가맹점\s*이탈|점주\s*이탈|매출\s*위축|가맹사업.*흔들/, '가맹해지·매출 위축'],
    [/적자\s*수렁|반토막|적자\s*전환|무색|3분기도\s*적자|연속\s*적자.*폭락|주가.*폭락|신저가|국내는.*휘청|국내.*휘청|부진의\s*수렁/, '실적 악화·적자 수렁'],
    [/유출|침해|해킹|KISA|개인정보|계좌정보|보안\s*논란|수탁사/, '보안·유출 사고'],
    [/무더기\s*고소|수백명\s*고소|쪼개기|합의금\s*장사|입틀막|종토방.*고소|변호사\s*일침|처벌\s*우려|처벌대상|소송\s*위험|청구포기|패소|피고소/, '고소 남발·법적 분쟁'],
    [/위생|원산지|꼼수|책임\s*회피|외주\s*탓|갑질|공정위|국감|불똥|경영\s*부담.*가중|끊이지\s*않는\s*악재|또\s*악재|0원\s*쿠폰.*논란/, '경영 논란·오너리스크']
];
const JS_SPIN_PR = [
    [/오너\s*리스크\s*해소|리스크.*완화|백종원\s*일냈다|반등\s*열쇠\s*될까|백종원을\s*죽이려는\s*사람들/, '오너리스크 물타기·옹호'],
    [/(적자|영업손실|영업적자|손실).*(줄었다|줄였다|줄여|감소|축소|개선|원가\s*잡았다)/, '적자 축소 물타기'],
    [/(줄었다|줄였다|줄여|감소|축소|개선).*(적자|영업손실|영업적자|손실)/, '적자 축소 물타기']
];
const JS_STANDARD_PR = [
    [/샌드박스|크리에이터.*(협업|IP|식품|손잡|힘|앞세워|승부수)|파삭|원맨쇼.*벗어날까|먹거리.*크리에이터/, '샌드박스·크리에이터 홍보'],
    [/태국.*(마트|양념육|통할까|식탁|공략|판매)|방콕\s*직접|CP그룹|양념육\s*4종|동남아\s*(유통|공략)|소스\s*해외사업/, '태국·동남아 소스 홍보'],
    [/흑백요리사|흑백요리사3|안성재.*심사위원|심사위원.*계속|녹화\s*완료|우승자.*확정|해외\s*시장.*노린다/, '흑백요리사·방송 홍보'],
    [/중국.*매장.*확대|상하이|하루\s*1000잔|불티|무섭게\s*팔린다|中\s*진출|영토\s*확장|아망추.*인기|출점\s*가속|대박\s*조짐|추가\s*출점|더\s*낸다|연착륙/, '중국 빽다방 홍보'],
    [/우녹스|이탈리아\s*오븐|맛\s*표준화|파트너십|맞손|업무협약|MOU|협약|협력|공동\s*개발|데이터화|탑재|오븐\s*시장|유럽.*투트랙|꺼낸\s*승부수|배달전문점\s*실험/, '해외·신사업 홍보'],
    [/피자.*(배달|알바|라이더|오토바이|직접|시켰더니|시키셨|선물|홍보|나서|변신)|일일\s*배달|하루\s*배달|일일\s*라이더|치즈킥|소방서/, '유튜브 배달쇼 홍보'],
    [/소유진|아트하우스|대저택|미술관|내조|애셋맘/, '오너 일가 언플'],
    [/통영\s*굴|통영굴짬뽕|팔도\s*짬뽕|신제품|신메뉴|출시|선보|프로모션|할인|특가|이벤트|나눔점|기부|체험행사/, '신메뉴·이벤트 홍보'],
    [/\[똑똑한|\[유통가|\[푸드|브리핑|단신|꽂힌\s*소스시장|성장동력\s*확보/, '보도자료 홍보']
];

function getNewsKey(title) {
    return String(title || '').replace(/\W+/g, '').slice(0, 16);
}

function classifyNewsItem(item) {
    const rawTitle = item.pure_title || item.title || '';
    const key = getNewsKey(item.title + ' - ' + item.press);
    const altKey = getNewsKey(rawTitle);
    const manualCat = manualNewsCats[key] || manualNewsCats[altKey];
    if (manualCat) {
        const mLabels = { RISK: '🚨 수동: 리스크', PR: '🎺 수동: 언플', GEN: '📰 수동: 일반' };
        return { cat: manualCat, label: mLabels[manualCat], isManual: true, key: manualNewsCats[key] ? key : altKey };
    }
    for (const [reg, reason] of JS_NEUTRAL_OVERRIDE) {
        if (reg.test(rawTitle)) return { cat: 'GEN', label: `📰 일반 (${reason})`, isManual: false, key };
    }
    for (const [reg, reason] of JS_HARD_RISK) {
        if (reg.test(rawTitle)) return { cat: 'RISK', label: `🚨 리스크 (${reason})`, isManual: false, key };
    }
    for (const [reg, reason] of JS_SPIN_PR) {
        if (reg.test(rawTitle)) return { cat: 'PR', label: `🎺 물타기 (${reason})`, isManual: false, key };
    }
    for (const [reg, reason] of JS_STANDARD_PR) {
        if (reg.test(rawTitle)) return { cat: 'PR', label: `🎺 언플 (${reason})`, isManual: false, key };
    }
    for (const [tk, info] of Object.entries(learnedTokens)) {
        if (rawTitle.includes(tk)) {
            const prefix = info.cat === 'RISK' ? '🚨 학습: 리스크' : (info.cat === 'PR' ? '🎺 학습: 언플' : '📰 학습: 일반');
            return { cat: info.cat, label: `${prefix} (${tk})`, isManual: false, key };
        }
    }
    const safeT = rawTitle.replace(/이탈리아/g, '이태리');
    const rk = userNewsKw.RISK.find(w => safeT.includes(w));
    if (rk) return { cat: 'RISK', label: `🚨 리스크 (${rk})`, isManual: false, key };
    const pk = userNewsKw.PR.find(w => safeT.includes(w));
    if (pk) return { cat: 'PR', label: `🎺 언플 (${pk})`, isManual: false, key };
    return { cat: 'GEN', label: '📰 일반동향', isManual: false, key };
}

function buildNewsRowHtml(item, res) {
    const bCls = res.cat === 'RISK' ? 'b-risk' : (res.cat === 'PR' ? 'b-pr' : 'b-gen');
    const cCls = res.cat === 'RISK' ? 'news-card-risk' : (res.cat === 'PR' ? 'news-card-pr' : 'news-card-gen');
    const safeKey = escJsAttr(res.key);
    const safeRaw = escJsAttr(item.pure_title);
    const resetBtn = res.isManual
        ? `<button class="btn btn-cyan" style="padding:1px 6px; font-size:0.72em;" onclick="restoreAutoNewsCat('${safeKey}', '${safeRaw}')">↺ 복구</button>`
        : '';
    return `
    <li class="feed-row ${cCls}">
        <div class="meta-row">
            <div style="display:flex; align-items:center; gap:5px; flex-wrap:wrap;">
                <span class="badge ${bCls}" style="cursor:pointer;" title="클릭하여 카테고리 전환 + 자가학습" onclick="cycleNewsManualCat('${safeKey}', '${res.cat}', '${safeRaw}')">${escHtml(res.label)}</span>
                ${resetBtn}
            </div>
            <span><b>${escHtml(item.press)}</b> · ${escHtml(item.date)}</span>
        </div>
        <a class="row-title" href="${escHtml(item.link)}" target="_blank">${escHtml(item.title)}</a>
    </li>`;
}

function renderAllNewsViews() {
    const qLow = activeKeywordFilter.toLowerCase();
    const filtered = [];
    const counts = { ALL: 0, RISK: 0, PR: 0, GEN: 0 };

    NEWS_ITEMS.forEach(item => {
        const raw = item.pure_title || item.title || '';
        if (userNewsKw.SPAM.some(sp => raw.includes(sp))) return;
        if (qLow && !raw.toLowerCase().includes(qLow) && !(item.press || '').toLowerCase().includes(qLow)) return;
        const res = classifyNewsItem(item);
        counts.ALL++;
        counts[res.cat]++;
        filtered.push({ item, res });
    });

    const totalRP = (counts.RISK + counts.PR) || 1;
    const riskPct = (counts.RISK + counts.PR === 0) ? 0 : Math.round((counts.RISK / totalRP) * 100);
    const prPct = (counts.RISK + counts.PR === 0) ? 0 : (100 - riskPct);

    document.getElementById('navNewsCount').textContent = counts.ALL;
    document.getElementById('kpiNewsTotal').textContent = `${counts.ALL}건`;
    document.getElementById('kpiRiskPct').innerHTML =
        `<span style="color:var(--red)">${riskPct}%</span> <span style="font-size:0.55em; color:var(--muted)">vs</span> <span style="color:var(--amber)">${prPct}%</span>`;
    document.getElementById('kpiRiskBar').style.width = riskPct + '%';
    document.getElementById('kpiPrBar').style.width = prPct + '%';

    document.getElementById('newsRiskBar').style.width = riskPct + '%';
    document.getElementById('newsPrBar').style.width = prPct + '%';
    document.getElementById('ratioRiskText').textContent = `🚨 리스크 ${riskPct}% (${counts.RISK}건)`;
    document.getElementById('ratioGenText').textContent = `📰 일반동향 ${counts.GEN}건`;
    document.getElementById('ratioPrText').textContent = `🎺 언플·물타기 ${prPct}% (${counts.PR}건)`;

    document.getElementById('overviewNewsList').innerHTML =
        filtered.slice(0, 14).map(x => buildNewsRowHtml(x.item, x.res)).join('') ||
        "<li class='feed-row' style='color:var(--muted);'>검색 결과 없음</li>";

    const riskRows = filtered.filter(x => x.res.cat === 'RISK');
    const incGen = document.getElementById('chkIncludeGenInRight').checked;
    const rightRows = filtered.filter(x => x.res.cat === 'PR' || (incGen && x.res.cat === 'GEN'));
    document.getElementById('splitRiskBadge').textContent = `${riskRows.length}건`;
    document.getElementById('splitPrBadge').textContent = `${rightRows.length}건`;
    document.getElementById('newsColRisk').innerHTML =
        riskRows.map(x => buildNewsRowHtml(x.item, x.res)).join('') ||
        "<li class='feed-row' style='color:var(--muted);'>해당 리스크 기사 없음</li>";
    document.getElementById('newsColPr').innerHTML =
        rightRows.map(x => buildNewsRowHtml(x.item, x.res)).join('') ||
        "<li class='feed-row' style='color:var(--muted);'>해당 언플·일반 기사 없음</li>";

    const tabLabels = {
        ALL: `전체 (${counts.ALL})`,
        RISK: `🚨 리스크 (${counts.RISK})`,
        PR: `🎺 언플·물타기 (${counts.PR})`,
        GEN: `📰 일반 (${counts.GEN})`
    };
    document.querySelectorAll('#newsFilterTabs .tab-pill').forEach(btn => {
        const f = btn.getAttribute('data-filter');
        if (tabLabels[f]) btn.textContent = tabLabels[f];
    });
    const listRows = filtered.filter(x => currentFilter === 'ALL' || x.res.cat === currentFilter);
    document.getElementById('newsUnifiedList').innerHTML =
        listRows.map(x => buildNewsRowHtml(x.item, x.res)).join('') ||
        "<li class='feed-row' style='color:var(--muted);'>기사 없음</li>";
}

function setNewsLayout(mode) {
    document.getElementById('newsSplitBoard').style.display = (mode === 'SPLIT') ? 'grid' : 'none';
    document.getElementById('newsListBoard').style.display = (mode === 'LIST') ? 'block' : 'none';
    document.getElementById('btnNewsModeSplit').classList.toggle('active', mode === 'SPLIT');
    document.getElementById('btnNewsModeList').classList.toggle('active', mode === 'LIST');
}

function filterNews(cat, btn) {
    currentFilter = cat;
    btn.parentElement.querySelectorAll('.tab-pill').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    renderAllNewsViews();
}

const LEARN_STOP_WORDS = new Set([
    '백종원', '백종원의', '백종원이', '더본코리아', '더본', '대표', '빽다방', '홍콩반점',
    '3분기', '2분기', '1분기', '4분기', '분기', '연속', '억원', '만원', '매출', '적자', '영업손실', '적자폭',
    '올해', '내년', '하루', '오늘', '최근', '단독', '종합', '해외', '중국', '글로벌', '사업',
    '결국', '직접', '해외사업', '사람들', '판매', '앞세워', '진출', '추진', '협력', '확대'
]);

function extractLearnableTokens(titleText) {
    const words = String(titleText || '').match(/[가-힣A-Za-z]{2,}/g) || [];
    const out = [];
    words.forEach(w => {
        const clean = w.replace(JOSA_REGEX, '');
        if (clean.length >= 2 && !LEARN_STOP_WORDS.has(clean) && !PRED_REGEX.test(clean)) out.push(clean);
    });
    return out.slice(0, 3);
}

function cycleNewsManualCat(key, curCat, titleText) {
    const curManual = manualNewsCats[key];
    let nextCat = null;
    if (!curManual) nextCat = (curCat === 'RISK') ? 'PR' : 'RISK';
    else if (curManual === 'RISK') nextCat = 'PR';
    else if (curManual === 'PR') nextCat = 'GEN';
    else nextCat = null;

    if (nextCat) {
        manualNewsCats[key] = nextCat;
        extractLearnableTokens(titleText).forEach(tk => {
            learnedTokens[tk] = { cat: nextCat, updated: Date.now() };
        });
    } else {
        delete manualNewsCats[key];
        extractLearnableTokens(titleText).forEach(tk => { delete learnedTokens[tk]; });
    }
    localStorage.setItem(MANUAL_NEWS_CAT_KEY, JSON.stringify(manualNewsCats));
    localStorage.setItem(LEARNED_TOKENS_KEY, JSON.stringify(learnedTokens));
    renderNewsTags();
    renderAllNewsViews();
}

function restoreAutoNewsCat(key, titleText) {
    delete manualNewsCats[key];
    extractLearnableTokens(titleText).forEach(tk => { delete learnedTokens[tk]; });
    localStorage.setItem(MANUAL_NEWS_CAT_KEY, JSON.stringify(manualNewsCats));
    localStorage.setItem(LEARNED_TOKENS_KEY, JSON.stringify(learnedTokens));
    renderNewsTags();
    renderAllNewsViews();
}

function renderNewsTags() {
    const renderGrp = (type, elId, cls) => {
        document.getElementById(elId).innerHTML = userNewsKw[type].map((kw, idx) =>
            `<span class="kw-edit-tag ${cls}" onclick="removeNewsKw('${type}', ${idx})">${escHtml(kw)} ×</span>`
        ).join('');
    };
    renderGrp('RISK', 'tagsRisk', 'b-risk');
    renderGrp('PR', 'tagsPr', 'b-pr');
    renderGrp('SPAM', 'tagsSpam', 'b-gen');

    const entries = Object.entries(learnedTokens);
    document.getElementById('tagsLearned').innerHTML = entries.length
        ? entries.map(([tk, info]) => {
            const cls = info.cat === 'RISK' ? 'b-risk' : (info.cat === 'PR' ? 'b-pr' : 'b-gen');
            return `<span class="kw-edit-tag ${cls}" onclick="removeLearnedToken('${escJsAttr(tk)}')">${escHtml(tk)} ×</span>`;
        }).join('')
        : "<span style='font-size:0.76em; color:var(--muted);'>학습된 단어 없음 (기사 배지 클릭 시 자동 학습)</span>";
}

function addNewsKw(type) {
    const id = type === 'RISK' ? 'inputRiskKw' : (type === 'PR' ? 'inputPrKw' : 'inputSpamKw');
    const input = document.getElementById(id);
    input.value.trim().split(',').map(s => s.trim()).filter(Boolean).forEach(w => {
        if (!userNewsKw[type].includes(w)) userNewsKw[type].unshift(w);
    });
    input.value = '';
    localStorage.setItem(NEWS_STORAGE_KEY, JSON.stringify(userNewsKw));
    renderNewsTags();
    renderAllNewsViews();
}

function removeNewsKw(type, idx) {
    userNewsKw[type].splice(idx, 1);
    localStorage.setItem(NEWS_STORAGE_KEY, JSON.stringify(userNewsKw));
    renderNewsTags();
    renderAllNewsViews();
}

function removeLearnedToken(tk) {
    delete learnedTokens[tk];
    localStorage.setItem(LEARNED_TOKENS_KEY, JSON.stringify(learnedTokens));
    renderNewsTags();
    renderAllNewsViews();
}

function clearLearnedMemory() {
    learnedTokens = {};
    manualNewsCats = {};
    localStorage.removeItem(LEARNED_TOKENS_KEY);
    localStorage.removeItem(MANUAL_NEWS_CAT_KEY);
    renderNewsTags();
    renderAllNewsViews();
}

function resetNewsDefault() {
    localStorage.removeItem(NEWS_STORAGE_KEY);
    clearLearnedMemory();
    userNewsKw = JSON.parse(JSON.stringify(DEFAULT_NEWS_KW));
    renderNewsTags();
    renderAllNewsViews();
}

// =============================================================================
// 🦅 골갤 개념글 + 천안문 포렌식 아카이브
// =============================================================================
function classifyForensicCat(title) {
    const t = String(title || '');
    if (/소유진|비위|실물|인격|애미|개병신|연대|한마디/.test(t)) return 'OWNER';
    if (/고소|횡령|오재나|법무법인|식약처|예산|영양사|주작|점주|데스노트|청주|로펌/.test(t)) return 'LEGAL';
    if (/호텔|리뷰|후기|카레|족발|우지커피|텍갈이|커피믹스|새마을|피자배달|미니/.test(t)) return 'REVIEW';
    return 'BIZ';
}

function getDeletedLog() {
    const raw = loadStored(DC_DELETED_LOG_KEY, []);
    return raw.filter(d => d && d.title && !d.title.includes('비어있습니다') && !d.title.includes('일시 응답 지연'));
}

function saveDeletedLog(list) {
    list.sort((a, b) => (b.confirmed ? 1 : 0) - (a.confirmed ? 1 : 0));
    localStorage.setItem(DC_DELETED_LOG_KEY, JSON.stringify(list.slice(0, 150)));
    renderDeletedDcLog(list);
}

function trackDcPostsAndDeletions() {
    const prevMap = loadStored(DC_SNAPSHOT_KEY, {});
    let deletedLog = getDeletedLog();
    const validPosts = DC_POSTS.filter(p => /^\d+$/.test(String(p.no)) && String(p.no) !== '0');
    if (validPosts.length < 15) {
        renderDcLists();
        renderDeletedDcLog(deletedLog);
        return;
    }

    const page1Nos = new Set();
    const page1Titles = new Set();
    const page2Nos = new Set((DC_PAGE2_META.nos || []).map(String));
    const page2Titles = new Set(DC_PAGE2_META.titles || []);
    const currentMap = {};
    const prevKeys = Object.keys(prevMap);
    let newCount = 0;

    validPosts.forEach((p, idx) => {
        const no = String(p.no);
        const up = parseInt(String(p.upvotes || '0').replace(/,/g, ''), 10);
        page1Nos.add(no);
        page1Titles.add(p.title);
        currentMap[no] = { no, title: p.title, up, views: p.views, date: p.date, link: p.link, rank: idx };

        if (prevKeys.length >= 15) {
            if (!prevMap[no]) {
                dcNewNosSet.add(no);
                newCount++;
            } else {
                const upDiff = up - (prevMap[no].up || 0);
                if (upDiff >= 5) dcUpDiffMap[no] = upDiff;
            }
        }
    });

    if (prevKeys.length >= 15) {
        Object.values(prevMap).forEach(oldPost => {
            const sNo = String(oldPost.no);
            const inP1 = page1Nos.has(sNo) || page1Titles.has(oldPost.title);
            const inP2 = page2Nos.has(sNo) || page2Titles.has(oldPost.title);
            if (!inP1 && !inP2 && !ignoredDeletedNos.has(sNo)) {
                if (!deletedLog.some(d => String(d.no) === sNo)) {
                    deletedLog.unshift({
                        ...oldPost,
                        confirmed: false,
                        detectedAt: new Date().toLocaleTimeString('ko-KR', { hour: '2-digit', minute: '2-digit' })
                    });
                }
            }
        });
    }

    deletedLog = deletedLog.filter(d => {
        if (d.confirmed) return true;
        const sNo = String(d.no);
        const alive = page1Nos.has(sNo) || page1Titles.has(d.title) || page2Nos.has(sNo) || page2Titles.has(d.title);
        return !alive;
    });

    localStorage.setItem(DC_SNAPSHOT_KEY, JSON.stringify(currentMap));
    if (newCount > 0 && newCount < 45) {
        document.getElementById('dcNewCountBadge').textContent = `🆕 신규 ${newCount}건`;
        document.getElementById('kpiDcNewSub').textContent = `신규 념글 +${newCount}`;
    }
    renderDcLists();
    saveDeletedLog(deletedLog);
}

function renderDcLists() {
    const qLow = activeKeywordFilter.toLowerCase();
    const filtered = DC_POSTS.filter(p => !qLow || (p.title || '').toLowerCase().includes(qLow));

    document.getElementById('dcHeaderTitle').textContent = qLow
        ? `🦅 골갤 개념글 (🔍 '${activeKeywordFilter}' ${filtered.length}건 / ${DC_POSTS.length})`
        : `🦅 골목식당 갤러리 개념글 (실시간 ${DC_POSTS.length}선)`;

    const buildDcRow = (p, compact) => {
        const sNo = String(p.no);
        const newTag = dcNewNosSet.has(sNo) ? `<span class="b-new">NEW</span>` : '';
        const diffTag = dcUpDiffMap[sNo] ? `<span style="color:var(--green); font-weight:700;">▲+${dcUpDiffMap[sNo]}</span>` : '';
        const archBtn = compact ? '' : `<button class="btn" style="padding:1px 7px; font-size:0.72em;" onclick="manualArchiveDcPost('${sNo}')">+박제</button>`;
        return `
        <li class="feed-row">
            <div class="meta-row">
                <div style="display:flex; align-items:center; gap:5px;">
                    ${newTag}
                    <span>${escHtml(p.date)} · 조회 ${escHtml(p.views)} · <b style="color:var(--red);">추천 ${escHtml(p.upvotes)}</b></span>
                    ${diffTag}
                </div>
                ${archBtn}
            </div>
            <a class="row-title" href="${escHtml(p.link)}" target="_blank">${escHtml(p.title)} <span style="color:var(--cyan);">${escHtml(p.comments)}</span></a>
        </li>`;
    };

    document.getElementById('dcFullList').innerHTML =
        filtered.map(p => buildDcRow(p, false)).join('') ||
        "<li class='feed-row' style='color:var(--muted);'>검색 결과 없음</li>";
    document.getElementById('overviewDcList').innerHTML =
        filtered.slice(0, 16).map(p => buildDcRow(p, true)).join('') ||
        "<li class='feed-row' style='color:var(--muted);'>검색 결과 없음</li>";
}

function renderDeletedDcLog(deletedLog) {
    const confirmedCnt = deletedLog.filter(d => d.confirmed).length;
    const unconfirmedCnt = deletedLog.length - confirmedCnt;
    document.getElementById('navDelCount').textContent = deletedLog.length;
    document.getElementById('kpiDeletedMain').textContent = `${confirmedCnt}건 확정`;
    document.getElementById('kpiDeletedSub').textContent = unconfirmedCnt > 0 ? `미확인 감지 ${unconfirmedCnt}건 대기` : `누적 박제 ${deletedLog.length}건 보관`;
    document.getElementById('dcDeletedHeadTitle').textContent = `🚨 천안문 박제소 (${deletedLog.length}건 · 📌확정 ${confirmedCnt})`;

    const catCounts = { BIZ: 0, LEGAL: 0, REVIEW: 0, OWNER: 0 };
    let pmOfficeCount = 0;
    let datedCount = 0;
    deletedLog.forEach(d => {
        const c = classifyForensicCat(d.title);
        catCounts[c]++;
        if (d.detectedAt && d.detectedAt.includes('오후')) { pmOfficeCount++; datedCount++; }
        else if (d.detectedAt && d.detectedAt.includes('오전')) { datedCount++; }
    });
    const pmPct = datedCount > 0 ? Math.round((pmOfficeCount / datedCount) * 100) : 0;
    document.getElementById('forensicTimeHint').textContent = datedCount > 0
        ? `오후 일괄삭제 비중: ${pmPct}% (${pmOfficeCount}/${datedCount})`
        : '감지 시각 집계 중';

    const catMeta = [
        ['BIZ', '해외·사업파묘', catCounts.BIZ],
        ['LEGAL', '고소·법적·식약처', catCounts.LEGAL],
        ['REVIEW', '품질·후기·우지', catCounts.REVIEW],
        ['OWNER', '오너·가족·인신', catCounts.OWNER]
    ];
    document.getElementById('forensicStatsGrid').innerHTML = catMeta.map(([code, lbl, num]) => `
        <div class="f-stat ${activeForensicCat === code ? 'active' : ''}" title="클릭하여 필터 (재클릭 시 전체보기)" onclick="setForensicCat('${code}')">
            <div class="f-stat-lbl">${lbl}</div>
            <div class="f-stat-num">${num}</div>
        </div>
    `).join('');

    const qLow = activeKeywordFilter.toLowerCase();
    const visible = deletedLog.filter(d => {
        if (qLow && !(d.title || '').toLowerCase().includes(qLow)) return false;
        if (activeForensicCat !== 'ALL' && classifyForensicCat(d.title) !== activeForensicCat) return false;
        return true;
    });

    const catBadgeMap = {
        BIZ: ['사업·파묘', 'b-pr'],
        LEGAL: ['법적·고소', 'b-risk'],
        REVIEW: ['품질·후기', 'b-gen'],
        OWNER: ['오너·가족', 'b-risk']
    };

    document.getElementById('dcDeletedList').innerHTML = visible.length ? visible.map(d => {
        const sNo = String(d.no);
        const fCat = classifyForensicCat(d.title);
        const [cName, cCls] = catBadgeMap[fCat];
        const statusB = d.confirmed
            ? `<span class="badge" style="background:#be123c; color:#fff;">📌 확정</span>`
            : `<span class="badge b-risk">❓ 확인대기</span>`;
        const link = d.link || `https://gall.dcinside.com/board/view/?id=bjwstreet&no=${sNo}`;
        return `
        <li class="feed-row" style="${d.confirmed ? 'border-left:3px solid var(--red); background:rgba(255,77,109,0.05); margin-bottom:4px;' : ''}">
            <div class="meta-row">
                <div style="display:flex; align-items:center; gap:5px; flex-wrap:wrap;">
                    ${statusB}
                    <span class="badge ${cCls}">${cName}</span>
                    <span>#${sNo} · 감지 ${escHtml(d.detectedAt || '-')} · 추천 <b style="color:var(--red);">${escHtml(d.up)}</b></span>
                </div>
                <div style="display:flex; gap:4px;">
                    <button class="btn btn-cyan" style="padding:1px 6px; font-size:0.72em;" onclick="openSidePopup('${escJsAttr(link)}', 'dc_verify')">🔍 확인</button>
                    <button class="btn ${d.confirmed ? '' : 'btn-red'}" style="padding:1px 6px; font-size:0.72em;" onclick="toggleConfirmDeletedPost('${sNo}')">${d.confirmed ? '해제' : '📌확정'}</button>
                    <button class="btn" style="padding:1px 6px; font-size:0.72em; color:var(--red);" onclick="removeSingleDeletedPost('${sNo}')">✕</button>
                </div>
            </div>
            <a class="row-title" href="${escHtml(link)}" target="_blank">🗑️ ${escHtml(d.title)}</a>
        </li>`;
    }).join('') : "<li class='feed-row' style='color:var(--muted);'>표시할 박제 항목이 없습니다.</li>";
}

function setForensicCat(code) {
    activeForensicCat = (activeForensicCat === code) ? 'ALL' : code;
    renderDeletedDcLog(getDeletedLog());
}

function toggleConfirmDeletedPost(no) {
    const list = getDeletedLog();
    const t = list.find(d => String(d.no) === String(no));
    if (t) {
        t.confirmed = !t.confirmed;
        saveDeletedLog(list);
    }
}

function removeSingleDeletedPost(no) {
    ignoredDeletedNos.add(String(no));
    localStorage.setItem(DC_IGNORED_NOS_KEY, JSON.stringify(Array.from(ignoredDeletedNos).slice(-300)));
    saveDeletedLog(getDeletedLog().filter(d => String(d.no) !== String(no)));
}

function manualArchiveDcPost(no) {
    const p = DC_POSTS.find(x => String(x.no) === String(no));
    if (!p) return;
    ignoredDeletedNos.delete(String(no));
    localStorage.setItem(DC_IGNORED_NOS_KEY, JSON.stringify(Array.from(ignoredDeletedNos)));
    const list = getDeletedLog();
    const existing = list.find(d => String(d.no) === String(no));
    if (existing) {
        existing.confirmed = true;
    } else {
        list.unshift({
            no: String(p.no), title: p.title, up: p.upvotes,
            views: p.views, date: p.date, link: p.link,
            confirmed: true, detectedAt: '수동보관'
        });
    }
    saveDeletedLog(list);
}

function pruneAliveFromDeletedLog() {
    const p1Nos = new Set(DC_POSTS.map(p => String(p.no)));
    const p1Titles = new Set(DC_POSTS.map(p => p.title));
    const p2Nos = new Set((DC_PAGE2_META.nos || []).map(String));
    const p2Titles = new Set(DC_PAGE2_META.titles || []);
    saveDeletedLog(getDeletedLog().filter(d =>
        d.confirmed || !(p1Nos.has(String(d.no)) || p1Titles.has(d.title) || p2Nos.has(String(d.no)) || p2Titles.has(d.title))
    ));
}

function clearUnconfirmedDeleted() {
    const list = getDeletedLog();
    list.forEach(d => { if (!d.confirmed) ignoredDeletedNos.add(String(d.no)); });
    localStorage.setItem(DC_IGNORED_NOS_KEY, JSON.stringify(Array.from(ignoredDeletedNos).slice(-300)));
    saveDeletedLog(list.filter(d => d.confirmed));
}

function clearDeletedHistory() {
    if (!confirm('박제 확정된 항목을 포함해 전체 기록을 초기화하시겠습니까?')) return;
    getDeletedLog().forEach(d => ignoredDeletedNos.add(String(d.no)));
    localStorage.setItem(DC_IGNORED_NOS_KEY, JSON.stringify(Array.from(ignoredDeletedNos).slice(-300)));
    localStorage.setItem(DC_DELETED_LOG_KEY, JSON.stringify([]));
    renderDeletedDcLog([]);
}

function exportDeletedJson() {
    const data = JSON.stringify(getDeletedLog(), null, 2);
    const blob = new Blob([data], { type: 'application/json' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = `theborn_tiananmen_archive_${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
}

function importDeletedJson(e) {
    const file = e.target.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
        try {
            const imported = JSON.parse(reader.result);
            if (!Array.isArray(imported)) throw new Error('Invalid');
            const current = getDeletedLog();
            imported.forEach(item => {
                if (item && item.no && !current.some(c => String(c.no) === String(item.no))) current.push(item);
            });
            saveDeletedLog(current);
            alert(`✅ 총 ${current.length}건으로 병합 복원되었습니다!`);
        } catch (err) {
            alert('❌ 올바른 JSON 백업 파일이 아닙니다.');
        }
    };
    reader.readAsText(file);
}

// =============================================================================
// 🔥 실시간 이슈 명사 레이더 & 통합 검색
// =============================================================================
function normalizeNoun(word, stopSet, boostList) {
    let w = word.toLowerCase().replace(/[ㄱ-ㅎㅏ-ㅣ]+/g, '');
    if (w.length < 2 || /^\d+$/.test(w) || /^\d+[월일편명개년배위곳잔만원호%시분초분기]+$/.test(w)) return '';
    if (stopSet.has(w) || PRED_REGEX.test(w)) return '';
    for (const bw of boostList) {
        const bLow = bw.toLowerCase();
        if (w === bLow || (w.startsWith(bLow) && w.length <= bLow.length + 2)) return bw;
    }
    const stemmed = w.replace(JOSA_REGEX, '');
    if (stemmed.length >= 2) w = stemmed;
    if (stopSet.has(w) || PRED_REGEX.test(w)) return '';
    return stopSet.has(w) ? '' : w;
}

function recomputeRadarKeywords() {
    const stopSet = new Set(userRadarKw.STOP.map(s => s.toLowerCase()));
    const boostList = [...(userRadarKw.BOOST || [])].sort((a, b) => b.length - a.length);
    const boostSet = new Set(boostList.map(b => b.toLowerCase()));
    const freq = {};

    RAW_TITLES.forEach(title => {
        const perTitleSet = new Set();
        let rem = title;
        boostList.forEach(bw => {
            const bLow = bw.toLowerCase();
            if (rem.toLowerCase().includes(bLow) && !stopSet.has(bLow)) {
                perTitleSet.add(bw);
                rem = rem.replace(new RegExp(bw.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'gi'), ' ');
            }
        });
        (rem.match(/[가-힣A-Za-z0-9]{2,}/g) || []).forEach(rawW => {
            const norm = normalizeNoun(rawW, stopSet, boostList);
            if (norm && norm.length >= 2) perTitleSet.add(norm);
        });
        perTitleSet.forEach(tk => { freq[tk] = (freq[tk] || 0) + 1; });
    });

    const sorted = Object.entries(freq).filter(([_, c]) => c >= 2).sort((a, b) => b[1] - a[1]).slice(0, 14);
    document.getElementById('radarBadgesContainer').innerHTML = sorted.length ? sorted.map(([kw, cnt]) => {
        const isB = boostSet.has(kw.toLowerCase());
        const isA = activeKeywordFilter.toLowerCase() === kw.toLowerCase();
        return `<span class="kw-chip ${isB ? 'boosted' : ''} ${isA ? 'active' : ''}" onclick="toggleRadarFilter('${escJsAttr(kw)}')">
            #${escHtml(kw)} <b>${cnt}</b>
            <span class="x-ban" title="제외" onclick="event.stopPropagation(); banRadarWord('${escJsAttr(kw)}')">×</span>
        </span>`;
    }).join('') : "<span class='kw-chip'>#집계된명사없음</span>";
}

function toggleRadarFilter(kw) {
    applyQuickSearch(activeKeywordFilter.toLowerCase() === kw.toLowerCase() ? '' : kw);
}

function applyQuickSearch(q) {
    const input = document.getElementById('quickSearchInput');
    if (input.value !== q) input.value = q;
    activeKeywordFilter = q.trim();
    document.getElementById('clearSearchBtn').style.display = activeKeywordFilter ? 'inline-flex' : 'none';
    recomputeRadarKeywords();
    renderAllNewsViews();
    renderDcLists();
    renderDeletedDcLog(getDeletedLog());
}

function banRadarWord(w) {
    if (!userRadarKw.STOP.includes(w)) {
        userRadarKw.STOP.unshift(w);
        localStorage.setItem(RADAR_STORAGE_KEY, JSON.stringify(userRadarKw));
        renderRadarTags();
        recomputeRadarKeywords();
    }
}

function renderRadarTags() {
    document.getElementById('tagsRadarBoost').innerHTML = userRadarKw.BOOST.map((kw, i) =>
        `<span class="kw-edit-tag b-pr" onclick="removeRadarKw('BOOST', ${i})">${escHtml(kw)} ×</span>`
    ).join('');
    document.getElementById('tagsRadarStop').innerHTML = userRadarKw.STOP.map((kw, i) =>
        `<span class="kw-edit-tag b-risk" onclick="removeRadarKw('STOP', ${i})">${escHtml(kw)} ×</span>`
    ).join('');
}

function addRadarKw(type) {
    const input = document.getElementById(type === 'BOOST' ? 'inputRadarBoost' : 'inputRadarStop');
    input.value.trim().split(',').map(s => s.trim()).filter(Boolean).forEach(w => {
        if (!userRadarKw[type].includes(w)) userRadarKw[type].unshift(w);
    });
    input.value = '';
    localStorage.setItem(RADAR_STORAGE_KEY, JSON.stringify(userRadarKw));
    renderRadarTags();
    recomputeRadarKeywords();
}

function removeRadarKw(type, idx) {
    userRadarKw[type].splice(idx, 1);
    localStorage.setItem(RADAR_STORAGE_KEY, JSON.stringify(userRadarKw));
    renderRadarTags();
    recomputeRadarKeywords();
}

function resetRadarDefault() {
    localStorage.removeItem(RADAR_STORAGE_KEY);
    userRadarKw = JSON.parse(JSON.stringify(DEFAULT_RADAR_KW));
    renderRadarTags();
    recomputeRadarKeywords();
}

function copyAllPythonConfig() {
    const mergedKw = JSON.parse(JSON.stringify(userNewsKw));
    Object.entries(learnedTokens).forEach(([tk, info]) => {
        if ((info.cat === 'RISK' || info.cat === 'PR') && !mergedKw[info.cat].includes(tk)) {
            mergedKw[info.cat].unshift(tk);
        }
    });
    const pyCode = "NEWS_KEYWORDS = " + JSON.stringify(mergedKw, null, 4) +
        "\n\nRADAR_KEYWORDS = " + JSON.stringify(userRadarKw, null, 4);
    navigator.clipboard.writeText(pyCode).then(() => {
        alert("✅ 파이썬 설정 코드가 클립보드에 복사되었습니다!");
    });
}

function switchChart(url, btn) {
    document.getElementById('stockChartImg').src = url;
    btn.parentElement.querySelectorAll('.tab-pill').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
}

// =============================================================================
// 🚀 초기 부팅 시퀀스
// =============================================================================
initAutoRefreshState();
checkLastVisitStock();
renderRadarTags();
recomputeRadarKeywords();
renderNewsTags();
renderAllNewsViews();
renderBattleScoreboard();
renderYtArena();
renderOverviewYt('CRITIC');
trackDcPostsAndDeletions();
refreshRydFromBrowser(false);

const savedView = localStorage.getItem(ACTIVE_VIEW_KEY);
if (savedView && document.getElementById('view-' + savedView)) {
    switchView(savedView);
}
