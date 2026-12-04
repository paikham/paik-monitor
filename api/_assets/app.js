// =============================================================================
// THEBORN OSINT COMMAND · V27 (Monthly Itinerary + Full Route Ribbon + Hybrid News)
// =============================================================================
const BOOT_DATA = window.__THEBORN_DATA__ || {};
const DC_POSTS = BOOT_DATA.dcPosts || [];
const DC_PAGE2_POSTS = BOOT_DATA.dcPage2Posts || [];
const DC_PAGE2_META = BOOT_DATA.dcPage2Meta || { nos: [], titles: [] };
const NEWS_ITEMS = (BOOT_DATA.newsItems || []).map((item, idx) => ({ ...item, _idx: idx }));
const NEWS_API_META = BOOT_DATA.newsApiMeta || {};
const STATUS_FEEDS = BOOT_DATA.statusFeeds || { movements: [], sightings: [], trend: { ok: false, series: [] } };
const YT_CHANNELS = BOOT_DATA.ytChannels || [];
const YT_SEARCH = BOOT_DATA.ytSearch || [];
const RYD_DATA = BOOT_DATA.rydData || {};
const DEFAULT_NEWS_KW = BOOT_DATA.defaultNewsKw || { RISK: [], SHIELD: [], PR: [], SPAM: [] };
const DEFAULT_RADAR_KW = BOOT_DATA.defaultRadarKw || { BOOST: [], STOP: [] };
const RAW_TITLES = BOOT_DATA.rawTitles || [];

// 영구 마스터 저장소 키 (기존 천안문 박제·설정 100% 승계)
const NEWS_STORAGE_KEY = 'theborn_news_kw_master';
const RADAR_STORAGE_KEY = 'theborn_radar_kw_master';
const MANUAL_NEWS_CAT_KEY = 'theborn_manual_news_cat_master';
const STATUS_PINS_KEY = 'theborn_status_pins_v24';
const DC_SNAPSHOT_KEY = 'theborn_dc_snapshot_master';
const DC_DELETED_LOG_KEY = 'theborn_dc_deleted_log_master';
const DC_IGNORED_NOS_KEY = 'theborn_dc_ignored_nos_master';
const LAST_STOCK_PRICE_KEY = 'theborn_last_stock_master';
const AUTO_REFRESH_STATE_KEY = 'theborn_auto_refresh_master';
const ACTIVE_VIEW_KEY = 'theborn_v20_active_view';

let activeNewsTopic = 'ALL';
let activeNewsStance = 'ALL';
let activeNewsLayout = 'DESK';
let activeReaderIdx = null;
let activeKeywordFilter = '';
let activeForensicCat = 'ALL';
let activeStatusWindow = 30;
let activeMovementSource = 'ALL';
let activeMovementRegion = 'ALL';
let currentOverviewYtGroup = 'CRITIC';
let battleScope = 'BAEK_ONLY';
let chartMetric = 'VIEWS';
let expandedChannels = {};
let autoRefreshInterval = null;
let remainSeconds = 300;
let dcNewNosSet = new Set();
let dcUpDiffMap = {};
const articleReaderCache = {};

function loadStored(key, fallbackObj) {
    try {
        const saved = localStorage.getItem(key);
        if (saved) return JSON.parse(saved);
    } catch (e) {}
    return JSON.parse(JSON.stringify(fallbackObj));
}

// V27 뉴스 키워드 사전 마이그레이션
let userNewsKw = loadStored(NEWS_STORAGE_KEY, DEFAULT_NEWS_KW);
if (!Array.isArray(userNewsKw.RISK)) userNewsKw.RISK = [...(DEFAULT_NEWS_KW.RISK || [])];
if (!Array.isArray(userNewsKw.SHIELD)) userNewsKw.SHIELD = [...(DEFAULT_NEWS_KW.SHIELD || [])];
if (!Array.isArray(userNewsKw.PR)) userNewsKw.PR = [...(DEFAULT_NEWS_KW.PR || [])];
if (!Array.isArray(userNewsKw.SPAM)) userNewsKw.SPAM = [...(DEFAULT_NEWS_KW.SPAM || [])];

userNewsKw.SHIELD = userNewsKw.SHIELD.filter(w => w !== '억지 민원');
['벌금형', '과징금', '과태료', '사법 제재', '식품위생법', '농지법', '입틀막', '보복출점', '본업 줄', '수익화 시계', '홍보보다'].forEach(k => {
    if (!userNewsKw.RISK.includes(k)) userNewsKw.RISK.unshift(k);
});
['최훈민', '최훈민의 심연', 'Oh!쎈 이슈', '백종원을 죽이려는 사람들', '백종원 까기', '죽을 죄', '음모론', '피로도'].forEach(k => {
    if (!userNewsKw.SHIELD.includes(k)) userNewsKw.SHIELD.unshift(k);
});
['푸드트럭', '불고기피자', 'K피자', 'TBK 소스', '샌드박스', '미니언즈', '들썩'].forEach(k => {
    if (!userNewsKw.PR.includes(k)) userNewsKw.PR.unshift(k);
});
localStorage.setItem(NEWS_STORAGE_KEY, JSON.stringify(userNewsKw));

// V27 레이더 불용어 자동 동기화 (#la서, #운영, #굽는다 등 잡단어 정리)
let userRadarKw = loadStored(RADAR_STORAGE_KEY, DEFAULT_RADAR_KW);
if (!Array.isArray(userRadarKw.BOOST)) userRadarKw.BOOST = [...(DEFAULT_RADAR_KW.BOOST || [])];
if (!Array.isArray(userRadarKw.STOP)) userRadarKw.STOP = [...(DEFAULT_RADAR_KW.STOP || [])];
['la서', '현지', '운영', '굽는다', '식품사업', '직접', '도전', '검증', '공략', '활용'].forEach(sw => {
    if (!userRadarKw.STOP.includes(sw)) userRadarKw.STOP.unshift(sw);
});
localStorage.setItem(RADAR_STORAGE_KEY, JSON.stringify(userRadarKw));

let manualNewsCats = loadStored(MANUAL_NEWS_CAT_KEY, {});
let ignoredDeletedNos = new Set(loadStored(DC_IGNORED_NOS_KEY, []));

// 깨진 구버전 수동 분류 키 정리
let cleanedManual = false;
Object.keys(manualNewsCats).forEach(k => {
    if (!k.includes('::') || !/[가-힣]/.test(k)) {
        delete manualNewsCats[k];
        cleanedManual = true;
    }
});
if (cleanedManual) localStorage.setItem(MANUAL_NEWS_CAT_KEY, JSON.stringify(manualNewsCats));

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
// 🧭 네비게이션 · 단축키(1~6, /) · 플레이어 · 자동갱신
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
    if (e.key === '6') switchView('status');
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
// 📰 V27 하이브리드 뉴스 인텔리전스 데스크
// =============================================================================
const TOPIC_META = {
    LEGAL:  { label: '⚖️ 사법·고소·제재', reg: /벌금|과징금|과태료|고소|모욕죄|입틀막|송치|공갈|수사|판결|항소|패소|청구포기|농지법|식품위생법|사법|위반|적발|유출|개인정보|KISA|공정위|국감|법원|경찰서|위생|원산지|식약처|변호사/ },
    BIZ:    { label: '📉 실적·가맹',      reg: /적자|영업손실|매출|가맹점|가맹|점주|폐업|폐점|순감|해지|주가|시총|실적|반토막|휘청|수렁|상장|공모가|종토방|보복출점|본업\s*줄|수익화\s*시계/ },
    GLOBAL: { label: '🌎 해외·신사업',    reg: /미국|LA|둘루스|애틀랜타|조지아|한신포차|푸드트럭|태국|방콕|동남아|중국|상하이|청두|해외|글로벌|TBK|우녹스|이탈리아|유럽|샌드박스|크리에이터|파삭|MOU|협약|신사업|양념육|진출|수출|K피자|불고기피자/ },
    MEDIA:  { label: '📺 방송·언론·쉴드', reg: /최훈민|OSEN|Oh!쎈|흑백요리사|안성재|심사위원|유튜브|방송|예능|소유진|김재환|오재나|커뮤니티|백종원\s*까기|음모론|칼럼|피로도|골목식당|장사천재|생중계|라방|트리플스타/ },
    BRAND:  { label: '🍽️ 브랜드·일반',    reg: /.*/ }
};

const JS_NEUTRAL_OVERRIDE = [
    [/트리플스타|강승원|재혼|결혼식\s*포착|하객\s*포착/, '연예·하객 가십']
];

const JS_EXPLICIT_SHIELD = [
    [/최훈민|최훈민의\s*심연|백종원을\s*죽이려는\s*사람들/, '최훈민 쉴드 칼럼'],
    [/Oh!쎈\s*이슈|백종원\s*죽을\s*죄|커뮤니티\s*놀이\s*된.*까기|백종원\s*까기.*지겹|조직화된\s*음모론/, 'OSEN·음모론 쉴드']
];

const JS_SOFT_SHIELD = [
    [/오너\s*리스크\s*해소|리스크.*완화|과도한\s*마녀사냥|백종원\s*일냈다|반등\s*열쇠\s*될까/, '오너리스크 물타기'],
    [/(적자|영업손실|영업적자|손실).*(줄었다|줄였다|줄여|감소|축소|개선|원가\s*잡았다)/, '적자 축소 물타기'],
    [/(줄었다|줄였다|줄여|감소|축소|개선).*(적자|영업손실|영업적자|손실)/, '적자 축소 물타기']
];

const JS_HARD_RISK = [
    [/벌금형|벌금\s*\d|벌금\s*확정|또\s*벌금|과징금|과태료|사법\s*제재|식품위생법|농지법\s*위반|생고기\s*상온|상온\s*운반|공갈.*송치|550만원\s*뜯어|소비기한/, '사법제재·벌금·위반'],
    [/홍보보다.*먼저|유통망이\s*먼저|보여주기식|한계\s*뚜렷|실효성\s*의문/, '비판·한계 지적'],
    [/믿었는데|떠나가자|다\s*떠나|등\s*돌린|곡소리|비명|외면|눈물/, '점주 이탈·원성'],
    [/가맹점\s*\d+곳\s*줄|매출도?\s*동반\s*하락|가맹.*해지|폐업|폐점|문\s*닫|철수|퇴출|순감소|순감|꺾였다|급감|해지.*급증|가맹점\s*이탈|점주\s*이탈|매출\s*위축|가맹사업.*흔들|본업\s*줄었/, '가맹해지·매출 위축'],
    [/적자\s*수렁|반토막|적자\s*전환|무색|3분기도\s*적자|연속\s*적자.*폭락|주가.*폭락|신저가|국내는.*휘청|부진의\s*수렁|신사업은\s*걸음마|수익화\s*시계/, '실적 악화·수익성 우려'],
    [/유출|침해|해킹|KISA|개인정보|계좌정보|보안\s*논란|수탁사/, '보안·유출 사고'],
    [/무더기\s*고소|수백명\s*고소|강공\s*택한|쪼개기|합의금\s*장사|입틀막|종토방.*고소|변호사\s*일침|청구포기|패소|피고소|모욕죄/, '고소 남발·입틀막'],
    [/보복출점|방문\s*취소|배달\s*실험\s*논란|원산지.*위반|꼼수|책임\s*회피|갑질|공정위|국감|불똥|경영\s*부담.*가중|또\s*악재/, '경영 논란·오너리스크']
];

const JS_STANDARD_PR = [
    [/LA.*푸드트럭|푸드트럭.*운영|불고기피자.*판매|피자\s*굽는다|K피자.*경쟁력|TBK\s*소스.*알리기|빽보이피자.*푸드트럭|LA서\s*통할까|피자로\s*미국\s*간다|빽보이\s*가능성|LA가\s*들썩|빽보이피자.*통할까/, 'LA 피자·푸드트럭 홍보'],
    [/샌드박스|크리에이터.*(협업|IP|식품|손잡|힘|앞세워|승부수)|파삭|원맨쇼.*벗어날까|먹거리.*크리에이터/, '샌드박스·크리에이터 홍보'],
    [/태국.*(마트|양념육|통할까|식탁|공략|판매)|방콕\s*직접|CP그룹|양념육\s*4종|동남아\s*(유통|공략)|소스\s*해외사업/, '태국·동남아 소스 홍보'],
    [/흑백요리사3?.*(심사위원|녹화\s*완료|우승자|확정|출격)|안성재.*심사위원/, '흑백요리사·방송 홍보'],
    [/중국.*매장.*확대|상하이|하루\s*1000잔|불티|中\s*진출|영토\s*확장|출점\s*가속|연착륙/, '중국 빽다방 홍보'],
    [/우녹스|이탈리아\s*오븐|맛\s*표준화|파트너십|맞손|업무협약|MOU|협약|협력|공동\s*개발|데이터화|탑재/, '해외·신사업 홍보'],
    [/미니언즈|통영\s*굴|통영굴짬뽕|팔도\s*짬뽕|신제품|신메뉴|출시|선보|프로모션|할인|특가|이벤트|나눔점|기부|일일\s*배달|라이더/, '신메뉴·이벤트 홍보']
];

function getNewsKey(title, press) {
    const pClean = String(press || '').replace(/[^가-힣a-zA-Z0-9]/g, '').slice(0, 10);
    const tClean = String(title || '').replace(/[^가-힣a-zA-Z0-9]/g, '').slice(0, 26);
    return `${pClean}::${tClean}`;
}

function detectNewsTopic(title, snippet, press) {
    const combined = `${title || ''} ${snippet || ''} ${press || ''}`;
    for (const code of ['LEGAL', 'BIZ', 'GLOBAL', 'MEDIA']) {
        if (TOPIC_META[code].reg.test(combined)) return code;
    }
    return 'BRAND';
}

function classifyNewsItem(item) {
    const rawTitle = item.pure_title || item.title || '';
    const snippet = item.snippet || '';
    const press = item.press || '';
    const combined = `${rawTitle} ${snippet} ${press}`;
    const key = getNewsKey(rawTitle, press);
    const topic = detectNewsTopic(rawTitle, snippet, press);

    const manualCat = manualNewsCats[key];
    if (manualCat) {
        const mLabels = { RISK: '🚨 수동: 리스크', SHIELD: '🎭 수동: 쉴드감시', PR: '🎺 수동: 언플', GEN: '📰 수동: 중립' };
        return { cat: manualCat, label: mLabels[manualCat] || '📰 수동', isManual: true, key, topic };
    }

    for (const [reg, reason] of JS_NEUTRAL_OVERRIDE) {
        if (reg.test(rawTitle)) return { cat: 'GEN', label: `📰 중립 (${reason})`, isManual: false, key, topic };
    }
    for (const [reg, reason] of JS_EXPLICIT_SHIELD) {
        if (reg.test(combined)) return { cat: 'SHIELD', label: `🎭 쉴드 (${reason})`, isManual: false, key, topic };
    }
    for (const [reg, reason] of JS_HARD_RISK) {
        if (reg.test(rawTitle)) return { cat: 'RISK', label: `🚨 리스크 (${reason})`, isManual: false, key, topic };
    }
    for (const [reg, reason] of JS_SOFT_SHIELD) {
        if (reg.test(combined)) return { cat: 'SHIELD', label: `🎭 쉴드 (${reason})`, isManual: false, key, topic };
    }
    const sk = userNewsKw.SHIELD.find(w => combined.includes(w));
    if (sk) return { cat: 'SHIELD', label: `🎭 쉴드감시 (${sk})`, isManual: false, key, topic };

    for (const [reg, reason] of JS_STANDARD_PR) {
        if (reg.test(rawTitle)) return { cat: 'PR', label: `🎺 언플 (${reason})`, isManual: false, key, topic };
    }
    for (const [reg, reason] of JS_HARD_RISK) {
        if (reg.test(snippet)) return { cat: 'RISK', label: `🚨 리스크·요약 (${reason})`, isManual: false, key, topic };
    }
    for (const [reg, reason] of JS_STANDARD_PR) {
        if (reg.test(snippet)) return { cat: 'PR', label: `🎺 언플·요약 (${reason})`, isManual: false, key, topic };
    }

    const safeTitle = rawTitle.replace(/이탈리아/g, '이태리');
    const rkTitle = userNewsKw.RISK.find(w => safeTitle.includes(w));
    if (rkTitle) return { cat: 'RISK', label: `🚨 리스크 (${rkTitle})`, isManual: false, key, topic };
    const pkTitle = userNewsKw.PR.find(w => safeTitle.includes(w));
    if (pkTitle) return { cat: 'PR', label: `🎺 언플 (${pkTitle})`, isManual: false, key, topic };

    const safeSnip = snippet.replace(/이탈리아/g, '이태리');
    const rkSnip = userNewsKw.RISK.find(w => safeSnip.includes(w));
    if (rkSnip) return { cat: 'RISK', label: `🚨 리스크·요약 (${rkSnip})`, isManual: false, key, topic };
    const pkSnip = userNewsKw.PR.find(w => safeSnip.includes(w));
    if (pkSnip) return { cat: 'PR', label: `🎺 언플·요약 (${pkSnip})`, isManual: false, key, topic };

    return { cat: 'GEN', label: '📰 중립·단신', isManual: false, key, topic };
}

function buildSourcePillHtml(sources) {
    const arr = Array.isArray(sources) ? sources : [];
    if (!arr.length) return '';
    if (arr.length >= 2) return `<span class="src-pill src-cross" title="다중 소스 교차검증됨">${arr.join('+')} 교차</span>`;
    if (arr.includes('N')) return `<span class="src-pill src-n" title="NCP NAVER API 수집">N</span>`;
    return `<span class="src-pill src-ext" title="구글/빙 RSS 수집">${arr.join('')}</span>`;
}

function buildNewsRowHtml(item, res, compact = false) {
    const badgeMap = { RISK: 'b-risk', SHIELD: 'b-purple', PR: 'b-pr', GEN: 'b-gen' };
    const cardMap = { RISK: 'news-card-risk', SHIELD: 'news-card-shield', PR: 'news-card-pr', GEN: 'news-card-gen' };
    const bCls = badgeMap[res.cat] || 'b-gen';
    const cCls = cardMap[res.cat] || 'news-card-gen';
    const isReading = (activeReaderIdx === item._idx) ? 'reading-active' : '';
    const safeKey = escJsAttr(res.key);
    const topicLabel = TOPIC_META[res.topic] ? TOPIC_META[res.topic].label : '🍽️ 일반';

    const resetBtn = res.isManual
        ? `<button class="btn btn-cyan" style="padding:1px 6px; font-size:0.71em;" onclick="restoreAutoNewsCat('${safeKey}')">↺</button>`
        : '';
    const snipHtml = item.snippet ? `<div class="news-snippet">${escHtml(item.snippet)}</div>` : '';

    return `
    <li class="feed-row ${cCls} ${isReading}" id="news-row-${item._idx}">
        <div class="meta-row">
            <div style="display:flex; align-items:center; gap:5px; flex-wrap:wrap;">
                ${buildSourcePillHtml(item.sources)}
                <span class="badge b-topic">${topicLabel}</span>
                <span class="badge ${bCls}" style="cursor:pointer;" title="클릭하여 이 기사만 수동 변경" onclick="cycleNewsManualCat('${safeKey}', '${res.cat}')">${escHtml(res.label)}</span>
                ${resetBtn}
            </div>
            <div style="display:flex; align-items:center; gap:6px;">
                <span><b>${escHtml(item.press)}</b> · ${escHtml(item.date)}</span>
                <button class="btn btn-cyan" style="padding:2px 7px; font-size:0.72em;" onclick="openArticleReader(${item._idx})">📖 ${compact ? '본문' : '본문 훑기'}</button>
            </div>
        </div>
        <a class="row-title" href="${escHtml(item.link)}" target="_blank">${escHtml(item.title)}</a>
        ${snipHtml}
    </li>`;
}

function renderAllNewsViews() {
    const qLow = activeKeywordFilter.toLowerCase();
    const baseList = [];
    const counts = { ALL: 0, RISK: 0, SHIELD: 0, PR: 0, GEN: 0 };
    const topicCounts = { ALL: 0, LEGAL: 0, BIZ: 0, GLOBAL: 0, MEDIA: 0, BRAND: 0 };

    NEWS_ITEMS.forEach(item => {
        const raw = item.pure_title || item.title || '';
        const snip = item.snippet || '';
        const press = item.press || '';
        if (userNewsKw.SPAM.some(sp => raw.includes(sp))) return;
        if (qLow && !raw.toLowerCase().includes(qLow) && !snip.toLowerCase().includes(qLow) && !press.toLowerCase().includes(qLow)) return;

        const res = classifyNewsItem(item);
        counts.ALL++;
        counts[res.cat]++;
        topicCounts.ALL++;
        topicCounts[res.topic]++;
        baseList.push({ item, res });
    });

    const activeTotal = (counts.RISK + counts.SHIELD + counts.PR) || 1;
    const riskPct = counts.ALL ? Math.round((counts.RISK / activeTotal) * 100) : 0;
    const shieldPct = counts.ALL ? Math.round((counts.SHIELD / activeTotal) * 100) : 0;
    const prPct = counts.ALL ? Math.max(0, 100 - riskPct - shieldPct) : 0;

    document.getElementById('navNewsCount').textContent = counts.ALL;
    document.getElementById('kpiNewsTotal').textContent = `${counts.ALL}건 (쉴드 ${counts.SHIELD})`;
    document.getElementById('kpiRiskPct').innerHTML =
        `<span style="color:var(--red)">${riskPct}%</span> <span style="font-size:0.55em; color:var(--muted)">vs</span> <span style="color:var(--amber)">${shieldPct + prPct}%</span>`;
    document.getElementById('kpiRiskBar').style.width = riskPct + '%';
    document.getElementById('kpiShieldBar').style.width = shieldPct + '%';
    document.getElementById('kpiPrBar').style.width = prPct + '%';

    document.getElementById('newsRiskBar').style.width = riskPct + '%';
    document.getElementById('newsShieldBar').style.width = shieldPct + '%';
    document.getElementById('newsPrBar').style.width = prPct + '%';
    document.getElementById('ratioRiskText').textContent = `🚨 팩트·리스크 ${riskPct}% (${counts.RISK}건)`;
    document.getElementById('ratioShieldText').textContent = `🎭 쉴드·물타기 ${shieldPct}% (${counts.SHIELD}건)`;
    document.getElementById('ratioPrText').textContent = `🎺 홍보·언플 ${prPct}% (${counts.PR}건)`;
    document.getElementById('ratioGenText').textContent = `📰 중립·단신 ${counts.GEN}건`;

    const topicLabels = {
        ALL: `전체 토픽 (${topicCounts.ALL})`,
        LEGAL: `⚖️ 사법·고소 (${topicCounts.LEGAL})`,
        BIZ: `📉 실적·가맹 (${topicCounts.BIZ})`,
        GLOBAL: `🌎 해외·신사업 (${topicCounts.GLOBAL})`,
        MEDIA: `📺 방송·쉴드 (${topicCounts.MEDIA})`,
        BRAND: `🍽️ 일반 (${topicCounts.BRAND})`
    };
    document.querySelectorAll('#newsTopicTabs .tab-pill').forEach(btn => {
        const t = btn.getAttribute('data-topic');
        if (topicLabels[t]) btn.textContent = topicLabels[t];
    });

    const stanceLabels = {
        ALL: `모든 논조 (${counts.ALL})`,
        RISK: `🚨 리스크 (${counts.RISK})`,
        SHIELD: `🎭 쉴드 (${counts.SHIELD})`,
        PR: `🎺 언플 (${counts.PR})`,
        GEN: `📰 중립 (${counts.GEN})`
    };
    document.querySelectorAll('#newsStanceTabs .tab-pill').forEach(btn => {
        const s = btn.getAttribute('data-stance');
        if (stanceLabels[s]) btn.textContent = stanceLabels[s];
    });

    document.getElementById('overviewNewsList').innerHTML =
        baseList.slice(0, 14).map(x => buildNewsRowHtml(x.item, x.res, true)).join('') ||
        "<li class='feed-row' style='color:var(--muted);'>검색 결과 없음</li>";

    const deskFiltered = baseList.filter(x => {
        if (activeNewsTopic !== 'ALL' && x.res.topic !== activeNewsTopic) return false;
        if (activeNewsStance !== 'ALL' && x.res.cat !== activeNewsStance) return false;
        return true;
    });
    document.getElementById('deskCountBadge').textContent = `${deskFiltered.length}건`;
    document.getElementById('newsDeskList').innerHTML =
        deskFiltered.map(x => buildNewsRowHtml(x.item, x.res, false)).join('') ||
        "<li class='feed-row' style='color:var(--muted);'>해당 조건에 맞는 기사가 없습니다.</li>";

    const topicOnly = baseList.filter(x => activeNewsTopic === 'ALL' || x.res.topic === activeNewsTopic);
    const riskRows = topicOnly.filter(x => x.res.cat === 'RISK');
    const incGen = document.getElementById('chkIncludeGenInRight').checked;
    const rightRows = topicOnly.filter(x => x.res.cat === 'SHIELD' || x.res.cat === 'PR' || (incGen && x.res.cat === 'GEN'));
    rightRows.sort((a, b) => (b.res.cat === 'SHIELD' ? 1 : 0) - (a.res.cat === 'SHIELD' ? 1 : 0));

    document.getElementById('splitRiskBadge').textContent = `${riskRows.length}건`;
    document.getElementById('splitPrBadge').textContent = `${rightRows.length}건`;
    document.getElementById('newsColRisk').innerHTML =
        riskRows.map(x => buildNewsRowHtml(x.item, x.res, false)).join('') ||
        "<li class='feed-row' style='color:var(--muted);'>해당 리스크 기사 없음</li>";
    document.getElementById('newsColPr').innerHTML =
        rightRows.map(x => buildNewsRowHtml(x.item, x.res, false)).join('') ||
        "<li class='feed-row' style='color:var(--muted);'>해당 쉴드·언플 기사 없음</li>";
}

function setNewsLayout(mode) {
    activeNewsLayout = mode;
    document.getElementById('newsDeskBoard').style.display = (mode === 'DESK') ? 'grid' : 'none';
    document.getElementById('newsSplitBoard').style.display = (mode === 'SPLIT') ? 'grid' : 'none';
    document.getElementById('btnNewsModeDesk').classList.toggle('active', mode === 'DESK');
    document.getElementById('btnNewsModeSplit').classList.toggle('active', mode === 'SPLIT');
}

function setNewsTopic(topic, btn) {
    activeNewsTopic = topic;
    btn.parentElement.querySelectorAll('.tab-pill').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    renderAllNewsViews();
}

function setNewsStance(stance, btn) {
    activeNewsStance = stance;
    btn.parentElement.querySelectorAll('.tab-pill').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    renderAllNewsViews();
}

// 📖 3단계 원클릭 본문 리더
function highlightArticleParagraph(text, analysis) {
    const safe = escHtml(text);
    const terms = [];
    (analysis.shield_hits || []).forEach(k => terms.push({ k, cls: 'hl-shield' }));
    (analysis.risk_hits || []).forEach(k => terms.push({ k, cls: 'hl-risk' }));
    (analysis.pr_hits || []).forEach(k => terms.push({ k, cls: 'hl-pr' }));
    if (!terms.length) return safe;

    const uniqueMap = new Map();
    terms.forEach(t => { if (t.k && !uniqueMap.has(t.k)) uniqueMap.set(t.k, t.cls); });
    const sortedKeys = Array.from(uniqueMap.keys()).sort((a, b) => b.length - a.length);
    const pattern = new RegExp(sortedKeys.map(k => k.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|'), 'g');
    return safe.replace(pattern, (m) => `<span class="${uniqueMap.get(m)}">${m}</span>`);
}

function renderReaderPanel(item, data, allowVerdict = true) {
    const res = classifyNewsItem(item);
    const safeKey = escJsAttr(res.key);
    const box = document.getElementById('readerContentBox');
    document.getElementById('readerEmptyState').style.display = 'none';
    box.style.display = 'block';

    if (!data || !data.ok) {
        const errMsg = (data && data.error) ? data.error : '본문을 불러오지 못했습니다.';
        box.innerHTML = `
            <div class="reader-meta-bar">
                <span><b>${escHtml(item.press)}</b> · ${escHtml(item.date)}</span>
                <a class="btn btn-cyan" href="${escHtml(item.link)}" target="_blank">원문 직접 열기 ↗</a>
            </div>
            <div class="reader-headline">${escHtml(item.title)}</div>
            ${item.snippet ? `<div style="font-size:0.86em; color:var(--sub); line-height:1.6; margin:10px 0; padding:10px; background:#0a0d14; border-radius:8px;">${escHtml(item.snippet)}</div>` : ''}
            <div style="color:var(--amber); font-size:0.82em; padding:12px; background:var(--amber-dim); border-radius:8px; margin-top:8px;">
                ⚠️ ${escHtml(errMsg)}
            </div>`;
        return;
    }

    const ana = data.analysis || { risk_hits: [], shield_hits: [], pr_hits: [] };
    const mkBadges = (arr, cls, emptyTxt) => arr.length
        ? arr.map(k => `<span class="badge ${cls}">${escHtml(k)}</span>`).join('')
        : `<span style="color:var(--muted);">${emptyTxt}</span>`;

    const parasHtml = (data.paragraphs || []).map(p => `<p>${highlightArticleParagraph(p, ana)}</p>`).join('');
    const repTag = data.reporter ? `<span class="pill-muted">✍️ ${escHtml(data.reporter)}</span>` : '';
    const engTag = data.engine ? `<span class="badge b-green" style="font-size:0.7em;">⚡ ${escHtml(data.engine)}</span>` : '';

    const verdictHtml = allowVerdict ? `
        <div class="reader-verdict-bar">
            <span style="font-size:0.76em; color:var(--muted); font-weight:700;">본문 확인 후 이 기사만 판정 확정:</span>
            <div style="display:flex; gap:5px; flex-wrap:wrap;">
                <button class="btn btn-red" style="padding:3px 8px; font-size:0.74em;" onclick="setManualNewsCat('${safeKey}', 'RISK', ${item._idx})">🚨 리스크</button>
                <button class="btn btn-purple" style="padding:3px 8px; font-size:0.74em;" onclick="setManualNewsCat('${safeKey}', 'SHIELD', ${item._idx})">🎭 쉴드</button>
                <button class="btn btn-gold" style="padding:3px 8px; font-size:0.74em;" onclick="setManualNewsCat('${safeKey}', 'PR', ${item._idx})">🎺 언플</button>
                <button class="btn" style="padding:3px 8px; font-size:0.74em;" onclick="setManualNewsCat('${safeKey}', 'GEN', ${item._idx})">📰 중립</button>
                <button class="btn btn-cyan" style="padding:3px 8px; font-size:0.74em;" onclick="restoreAutoNewsCat('${safeKey}', ${item._idx})">↺ 자동</button>
            </div>
        </div>` : '';

    box.innerHTML = `
        <div class="reader-meta-bar">
            <div style="display:flex; align-items:center; gap:6px; flex-wrap:wrap;">
                ${engTag}
                <b>${escHtml(item.press)}</b>
                ${repTag}
                <span style="color:var(--muted);">${escHtml(item.date)}</span>
            </div>
            <div style="display:flex; gap:5px;">
                <a class="btn btn-cyan" style="padding:3px 8px; font-size:0.75em;" href="${escHtml(data.resolved_url || item.link)}" target="_blank">원문 ↗</a>
                <button class="btn" style="padding:3px 8px; font-size:0.75em;" onclick="closeArticleReader()">✕</button>
            </div>
        </div>
        <div class="reader-headline">${escHtml(data.title || item.title)}</div>
        <div class="reader-scan-box">
            <div style="font-weight:700; color:#fff; margin-bottom:2px;">🔍 본문 논조 키워드 스캔 결과</div>
            <div class="reader-hit-row"><span style="color:var(--red); font-weight:700; min-width:58px;">🚨 리스크</span>${mkBadges(ana.risk_hits, 'b-risk', '검출 없음')}</div>
            <div class="reader-hit-row"><span style="color:var(--purple); font-weight:700; min-width:58px;">🎭 쉴드</span>${mkBadges(ana.shield_hits, 'b-purple', '검출 없음')}</div>
            <div class="reader-hit-row"><span style="color:var(--amber); font-weight:700; min-width:58px;">🎺 홍보</span>${mkBadges(ana.pr_hits, 'b-pr', '검출 없음')}</div>
        </div>
        <div class="reader-body">${parasHtml}</div>
        ${verdictHtml}
    `;
}

async function openArticleReader(idx) {
    const item = NEWS_ITEMS[idx];
    if (!item) return;
    switchView('news');
    if (activeNewsLayout !== 'DESK') setNewsLayout('DESK');
    activeReaderIdx = idx;
    renderAllNewsViews();
    await fetchAndRenderReader('news_' + idx, item, true);
}

async function openExternalReader(url, title, press, date) {
    switchView('news');
    if (activeNewsLayout !== 'DESK') setNewsLayout('DESK');
    activeReaderIdx = null;
    renderAllNewsViews();
    const tempItem = { _idx: -1, link: url, read_url: url, title, pure_title: title, press, date, snippet: '' };
    await fetchAndRenderReader('ext_' + url, tempItem, false);
}

async function fetchAndRenderReader(cacheKey, item, allowVerdict) {
    const pane = document.getElementById('newsReaderPane');
    const box = document.getElementById('readerContentBox');
    document.getElementById('readerEmptyState').style.display = 'none';
    box.style.display = 'block';

    if (articleReaderCache[cacheKey]) {
        renderReaderPanel(item, articleReaderCache[cacheKey], allowVerdict);
        pane.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
        return;
    }

    if (window.location.protocol === 'file:') {
        renderReaderPanel(item, { ok: false, error: '로컬 HTML 파일(file://)에서는 본문 API를 호출할 수 없습니다. Vercel 주소에서 사용해 주세요.' }, allowVerdict);
        return;
    }

    box.innerHTML = `
        <div class="reader-empty" style="padding:56px 16px;">
            <div style="font-size:1.8em; margin-bottom:10px;">⏳</div>
            <div style="font-weight:700; color:var(--cyan);">3단계 원문 돌파 추출 중...</div>
            <div style="font-size:0.78em; color:var(--muted); margin-top:6px;">${escHtml(item.press)} · ${escHtml(item.title)}</div>
        </div>`;
    pane.scrollIntoView({ behavior: 'smooth', block: 'nearest' });

    try {
        const readTarget = item.read_url || item.link;
        const apiUrl = `${window.location.pathname}?action=read&url=${encodeURIComponent(readTarget)}&title=${encodeURIComponent(item.pure_title || item.title)}`;
        const res = await fetch(apiUrl);
        const data = await res.json();
        articleReaderCache[cacheKey] = data;
        renderReaderPanel(item, data, allowVerdict);
    } catch (e) {
        renderReaderPanel(item, { ok: false, error: '본문 요청 중 네트워크 오류가 발생했습니다.' }, allowVerdict);
    }
}

function closeArticleReader() {
    activeReaderIdx = null;
    document.getElementById('readerContentBox').style.display = 'none';
    document.getElementById('readerEmptyState').style.display = 'flex';
    renderAllNewsViews();
}

function setManualNewsCat(key, cat, refreshIdx = null) {
    manualNewsCats[key] = cat;
    localStorage.setItem(MANUAL_NEWS_CAT_KEY, JSON.stringify(manualNewsCats));
    renderAllNewsViews();
    if (refreshIdx !== null && articleReaderCache['news_' + refreshIdx]) {
        renderReaderPanel(NEWS_ITEMS[refreshIdx], articleReaderCache['news_' + refreshIdx], true);
    }
}

function cycleNewsManualCat(key, curCat) {
    const order = ['RISK', 'SHIELD', 'PR', 'GEN'];
    const curManual = manualNewsCats[key];
    if (!curManual) manualNewsCats[key] = order[(order.indexOf(curCat) + 1) % order.length];
    else {
        const nextIdx = order.indexOf(curManual) + 1;
        if (nextIdx >= order.length) delete manualNewsCats[key];
        else manualNewsCats[key] = order[nextIdx];
    }
    localStorage.setItem(MANUAL_NEWS_CAT_KEY, JSON.stringify(manualNewsCats));
    renderAllNewsViews();
}

function restoreAutoNewsCat(key, refreshIdx = null) {
    delete manualNewsCats[key];
    localStorage.setItem(MANUAL_NEWS_CAT_KEY, JSON.stringify(manualNewsCats));
    renderAllNewsViews();
    if (refreshIdx !== null && articleReaderCache['news_' + refreshIdx]) {
        renderReaderPanel(NEWS_ITEMS[refreshIdx], articleReaderCache['news_' + refreshIdx], true);
    }
}

function renderNewsTags() {
    const renderGrp = (type, elId, cls) => {
        const el = document.getElementById(elId);
        if (!el) return;
        el.innerHTML = (userNewsKw[type] || []).map((kw, idx) =>
            `<span class="kw-edit-tag ${cls}" onclick="removeNewsKw('${type}', ${idx})">${escHtml(kw)} ×</span>`
        ).join('');
    };
    renderGrp('RISK', 'tagsRisk', 'b-risk');
    renderGrp('SHIELD', 'tagsShield', 'b-purple');
    renderGrp('PR', 'tagsPr', 'b-pr');
    renderGrp('SPAM', 'tagsSpam', 'b-gen');
}

function addNewsKw(type) {
    const idMap = { RISK: 'inputRiskKw', SHIELD: 'inputShieldKw', PR: 'inputPrKw', SPAM: 'inputSpamKw' };
    const input = document.getElementById(idMap[type]);
    if (!input) return;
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

function resetNewsDefault() {
    localStorage.removeItem(NEWS_STORAGE_KEY);
    localStorage.removeItem(MANUAL_NEWS_CAT_KEY);
    manualNewsCats = {};
    userNewsKw = JSON.parse(JSON.stringify(DEFAULT_NEWS_KW));
    renderNewsTags();
    renderAllNewsViews();
}

// =============================================================================
// 📍 V27 백종원 1·3개월 기간별 발자취 연표 (전체 경로 리본 + 월별 그룹)
// =============================================================================
const DEFAULT_STATUS_PINS = [
    {
        id: 'pin-duluth',
        date: '2026-12-05T09:00:00+09:00',
        dateLabel: '12/05(토) 09:00 KST · 현지 12/4 19:00',
        loc: '🇺🇸 조지아 둘루스',
        title: '한신포차 둘루스점 깜짝 방문 (사은품 빽라면 1팩)',
        sub: '10월 원조·0.1마일 맞은편 출점 논란으로 취소했던 방문 일정 재추진',
        builtIn: true
    },
    {
        id: 'pin-petition',
        date: '2026-12-07T09:00:00+09:00',
        dateLabel: '2026-12-07 (월)',
        loc: '🇰🇷 국회 국민동의청원',
        title: '오재나 김재환 PD 모욕죄 고소 남용 방지 청원 개시',
        sub: '목표 5만 명 · 예산경찰서 32개 댓글 공개 후속 입법 청원',
        builtIn: true
    },
    {
        id: 'pin-la-live',
        date: '2026-12-09T12:00:00+09:00',
        dateLabel: '2026-12-09 (수)',
        loc: '🇺🇸 미국 LA · 유튜브',
        title: '빽보이피자 LA 푸드트럭 유튜브 생중계 예고',
        sub: 'Mr. Paik 채널 스트림 테스트 포착 · 실시간 채팅창 개방 여부 주목',
        builtIn: true
    }
];

function getStatusPins() {
    return [...DEFAULT_STATUS_PINS, ...loadStored(STATUS_PINS_KEY, [])];
}

function computeDdayBadge(dateStr) {
    const target = new Date(dateStr);
    if (isNaN(target.getTime())) return { label: '일정', cls: 't-upcoming', pillCls: 'b-gen' };
    const diffMs = target.getTime() - Date.now();
    const diffHours = Math.ceil(diffMs / 3600000);
    const diffDays = Math.ceil(diffMs / 86400000);

    if (diffMs < -86400000) return { label: `D+${Math.abs(diffDays)} 경과`, cls: 't-done', pillCls: 'pill-muted' };
    if (diffHours <= 24 && diffMs >= -86400000) {
        if (diffHours > 0) return { label: `🔥 ${diffHours}시간 후`, cls: 't-urgent', pillCls: 'b-risk' };
        return { label: '🔴 진행 중/당일', cls: 't-urgent', pillCls: 'b-risk' };
    }
    return { label: `D-${diffDays}`, cls: 't-upcoming', pillCls: 'b-gen' };
}

function renderStatusTimeline() {
    document.getElementById('statusTimelineGrid').innerHTML = getStatusPins().map(p => {
        const d = computeDdayBadge(p.date);
        const delBtn = p.builtIn ? '' : `<button class="btn" style="padding:1px 6px; font-size:0.72em; color:var(--red);" onclick="removeCustomStatusPin('${escJsAttr(p.id)}')">✕</button>`;
        return `
        <div class="timeline-card ${d.cls}">
            <div class="timeline-top">
                <span style="color:var(--cyan); font-weight:700;">${escHtml(p.loc)}</span>
                <div style="display:flex; align-items:center; gap:5px;">
                    <span class="dday-pill ${d.pillCls}">${d.label}</span>
                    ${delBtn}
                </div>
            </div>
            <div class="timeline-title">${escHtml(p.title)}</div>
            <div class="timeline-sub">${escHtml(p.dateLabel)} · ${escHtml(p.sub || '')}</div>
        </div>`;
    }).join('');
}

function addCustomStatusPin() {
    const dateVal = document.getElementById('pinDateInput').value.trim();
    const locVal = document.getElementById('pinLocInput').value.trim() || '📍 동선';
    const titleVal = document.getElementById('pinTitleInput').value.trim();
    if (!titleVal) { alert('일정 또는 목격 내용을 입력해 주세요.'); return; }

    const custom = loadStored(STATUS_PINS_KEY, []);
    custom.unshift({
        id: 'pin_' + Date.now(),
        date: dateVal ? (dateVal.includes('T') ? dateVal : dateVal + 'T12:00:00+09:00') : new Date().toISOString(),
        dateLabel: dateVal || '수동 등록',
        loc: locVal, title: titleVal, sub: '사용자 직접 핀', builtIn: false
    });
    localStorage.setItem(STATUS_PINS_KEY, JSON.stringify(custom));
    document.getElementById('pinDateInput').value = '';
    document.getElementById('pinLocInput').value = '';
    document.getElementById('pinTitleInput').value = '';
    renderStatusTimeline();
}

function removeCustomStatusPin(id) {
    localStorage.setItem(STATUS_PINS_KEY, JSON.stringify(loadStored(STATUS_PINS_KEY, []).filter(p => p.id !== id)));
    renderStatusTimeline();
}

function setStatusWindow(days) {
    activeStatusWindow = days;
    document.getElementById('btnStatus30d').classList.toggle('active', days === 30);
    document.getElementById('btnStatus90d').classList.toggle('active', days === 90);
    renderStatusRadar();
}

function setMovementSource(src, btn) {
    activeMovementSource = src;
    document.querySelectorAll('#movementSourceTabs .tab-pill').forEach(b => {
        b.classList.toggle('active', b.getAttribute('data-src') === src);
    });
    renderStatusMovements();
}

function setMovementRegion(reg, btn) {
    activeMovementRegion = reg;
    document.querySelectorAll('#movementRegionTabs .tab-pill').forEach(b => {
        b.classList.toggle('active', b.getAttribute('data-reg') === reg);
    });
    renderStatusMovements();
}

function jumpToMonthOrRegion(monthKey, region) {
    if (activeMovementRegion !== 'ALL' && activeMovementRegion !== region) {
        setMovementRegion('ALL');
    }
    const el = document.getElementById('month-block-' + monthKey);
    if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

// 🎬 V27: 유튜브 출장·현장 영상 도시명 정밀 추출 (스튜디오 요리·빈 테스트 스트림 제외)
const YT_STUDIO_SKIP_RE = /실시간\s*스트림|당면만둣국|Kimchi\s*Fried\s*Rice|Chapaguri|김치볶음밥|초간단\s*레시피|화보\s*영상/i;

function parseYoutubeFootprintLocation(title, chKey) {
    // 1) 국내 일일 피자 배달 (미국 피자 오분류 방지 최우선)
    if (/피자\s*배달\s*알바|일일\s*배달|라이더/.test(title)) {
        return { region: 'KR', event: '🇰🇷 국내 빽보이피자 일일배달', short_loc: '🇰🇷 국내배달' };
    }
    // 2) [출장 중 배고파_도시] 또는 [Global Street Food_도시] 패턴 정밀 추출
    if (/일본|오사카|Osaka|토레토레|도쿄|Tokyo/i.test(title)) {
        const city = /토레토레/.test(title) ? '토레토레시장' : (/도쿄|Tokyo/i.test(title) ? '도쿄' : '오사카');
        return { region: 'JP', event: `🇯🇵 일본 ${city} 출장`, short_loc: `🇯🇵 ${city}` };
    }
    if (/타이베이|대만|Taipei|Taiwan/i.test(title)) {
        return { region: 'TW', event: '🇹🇼 대만 타이베이 출장', short_loc: '🇹🇼 타이베이' };
    }
    if (/토론토|캐나다|Toronto|Canada/i.test(title)) {
        return { region: 'CA', event: '🇨🇦 캐나다 토론토 출장', short_loc: '🇨🇦 토론토' };
    }
    if (/청두|상하이|광저우|중국|Chengdu|Shanghai/i.test(title)) {
        const city = /상하이|Shanghai/i.test(title) ? '상하이' : '청두';
        return { region: 'CN', event: `🇨🇳 중국 ${city} 출장`, short_loc: `🇨🇳 ${city}` };
    }
    if (/태국|방콕|Bangkok|Thailand/i.test(title)) {
        return { region: 'SEA', event: '🇹🇭 태국 방콕 출장', short_loc: '🇹🇭 방콕' };
    }
    if (/이탈리아|유럽|독일|런던|파리|Italy/i.test(title)) {
        return { region: 'EU', event: '🇪🇺 유럽 현지 출장', short_loc: '🇪🇺 유럽' };
    }
    if (/LA|로스앤젤레스|미국|둘루스|Duluth|BBQ\s*Pizza\s*in\s*LA/i.test(title)) {
        return { region: 'US', event: '🇺🇸 미국 LA 피자·현장', short_loc: '🇺🇸 LA피자' };
    }
    if (/통영|창녕|산토끼|예산|대구/.test(title)) {
        const spot = /통영/.test(title) ? '통영' : (/창녕|산토끼/.test(title) ? '창녕' : (/예산/.test(title) ? '예산' : '대구'));
        return { region: 'KR', event: `🇰🇷 국내 ${spot} 촬영`, short_loc: `🇰🇷 ${spot}` };
    }
    return null;
}

function collectYoutubeFootprints() {
    const out = [];
    const nowMs = Date.now();
    const targetKeys = ['PAIK', 'MRPAIK', 'NOW'];

    YT_CHANNELS.filter(c => targetKeys.includes(c.key)).forEach(ch => {
        (ch.videos || []).forEach(v => {
            const ageMin = Number(v._age_min);
            if (!ageMin || ageMin > 95 * 1440) return;
            const title = (v.title || '').replace(/^\[Shorts\]\s*/i, '').trim();
            if (!title || YT_STUDIO_SKIP_RE.test(title)) return;

            const locInfo = parseYoutubeFootprintLocation(title, ch.key);
            if (!locInfo) return;

            const daysAgo = Math.max(0, Math.floor(ageMin / 1440));
            const ts = Math.floor((nowMs - ageMin * 60000) / 1000);
            const dt = new Date(ts * 1000);
            const yyyy = dt.getFullYear();
            const mm = String(dt.getMonth() + 1).padStart(2, '0');
            const dd = String(dt.getDate()).padStart(2, '0');

            out.push({
                kind: 'YT',
                vid: v.vid,
                region: locInfo.region,
                event: locInfo.event,
                short_loc: locInfo.short_loc,
                title,
                snippet: `${ch.name} · ${v.date} 업로드 · 조회수 ${v.views}`,
                press: ch.name,
                link: v.link,
                read_url: v.link,
                date_short: `${yyyy}.${mm}.${dd}`,
                month_key: `${yyyy}-${mm}`,
                _ts: ts,
                days_ago: daysAgo,
                count: 1,
                press_list: [ch.name],
                sources: ['YT']
            });
        });
    });
    return out;
}

// 🗺️ V27 기간 전체 발자취 경로 리본 + 월별 그룹 연표 렌더링
function renderStatusMovements() {
    const qLow = activeKeywordFilter.toLowerCase();
    const pressItems = (STATUS_FEEDS.movements || []).map(m => ({
        ...m,
        month_key: m.month_key || (m.date_short || '').slice(0, 7).replace('.', '-'),
        short_loc: m.short_loc || m.event
    }));
    const ytItems = collectYoutubeFootprints();
    const allItems = [...pressItems, ...ytItems].sort((a, b) => (b._ts || 0) - (a._ts || 0));

    // 1) 기간 + 검색어 + 출처 필터
    const inWindowBySrc = allItems.filter(m => {
        if (m.days_ago > activeStatusWindow) return false;
        if (activeMovementSource !== 'ALL' && m.kind !== activeMovementSource) return false;
        if (qLow) {
            const hay = `${m.event || ''} ${m.short_loc || ''} ${m.title || ''} ${m.snippet || ''} ${m.press || ''}`.toLowerCase();
            if (!hay.includes(qLow)) return false;
        }
        return true;
    });

    // 출처 탭 카운트 갱신 (기간 내 전체 기준)
    const inWindowAll = allItems.filter(m => m.days_ago <= activeStatusWindow);
    const pressCnt = inWindowAll.filter(m => m.kind === 'PRESS').length;
    const ytCnt = inWindowAll.filter(m => m.kind === 'YT').length;
    const srcLabels = {
        ALL: `전체 발자취 (${inWindowAll.length})`,
        PRESS: `📰 실제 보도·포착 (${pressCnt})`,
        YT: `🎬 유튜브 출장 (${ytCnt})`
    };
    document.querySelectorAll('#movementSourceTabs .tab-pill').forEach(btn => {
        const s = btn.getAttribute('data-src');
        if (srcLabels[s]) btn.textContent = srcLabels[s];
    });

    // 지역 탭 카운트 갱신
    const regCounts = { ALL: inWindowBySrc.length, US: 0, JP: 0, CN: 0, SEA: 0, TW: 0, EU: 0, CA: 0, KR: 0 };
    inWindowBySrc.forEach(m => { if (regCounts[m.region] !== undefined) regCounts[m.region]++; });
    const regLabels = {
        ALL: `전체 (${regCounts.ALL})`,
        US: `🇺🇸미국 (${regCounts.US})`,
        JP: `🇯🇵일본 (${regCounts.JP})`,
        CN: `🇨🇳중국 (${regCounts.CN})`,
        SEA: `🇹🇭동남아 (${regCounts.SEA})`,
        TW: `🇹🇼대만 (${regCounts.TW})`,
        EU: `🇪🇺유럽 (${regCounts.EU})`,
        CA: `🇨🇦캐나다 (${regCounts.CA})`,
        KR: `🇰🇷국내 (${regCounts.KR})`
    };
    document.querySelectorAll('#movementRegionTabs .tab-pill').forEach(btn => {
        const r = btn.getAttribute('data-reg');
        if (regLabels[r]) btn.textContent = regLabels[r];
    });

    // 2) 🧭 기간 전체 발자취 경로 리본 (컷오프 해제 · 연속 동일 거점만 압축해 30일/90일 전체 흐름 표시)
    const routeNodes = [];
    inWindowBySrc.forEach(m => {
        const lbl = m.short_loc || m.event;
        const prev = routeNodes[routeNodes.length - 1];
        // 바로 직전 거점과 같고 4일 이내면 합침 (단, 며칠 뒤 다시 방문했으면 별도 발자취로 표시!)
        if (prev && prev.short_loc === lbl && Math.abs(prev.days_ago - m.days_ago) <= 4) {
            return;
        }
        routeNodes.push({
            short_loc: lbl,
            date: (m.date_short || '').slice(5),
            month_key: m.month_key,
            region: m.region,
            days_ago: m.days_ago,
            isYt: m.kind === 'YT'
        });
    });

    const periodLabel = activeStatusWindow === 30 ? '최근 1개월 (30일)' : '최근 3개월 (90일)';
    const firstDate = routeNodes.length ? routeNodes[routeNodes.length - 1].date : '-';
    const lastDate = routeNodes.length ? routeNodes[0].date : '-';
    document.getElementById('routeRibbonTitle').textContent =
        `🧭 ${periodLabel} 전체 발자취 경로 · ${routeNodes.length}개 거점 (${firstDate} ~ ${lastDate} · 최신 → 과거순)`;

    document.getElementById('statusRouteRibbon').innerHTML = routeNodes.length
        ? routeNodes.map((n, i) => `
            ${i > 0 ? '<span class="route-arrow">◀</span>' : ''}
            <span class="route-node ${n.isYt ? 'node-yt' : ''}" title="${n.isYt ? '유튜브 출장 영상' : '언론 포착'} · 클릭 시 해당 월로 이동" onclick="jumpToMonthOrRegion('${escJsAttr(n.month_key)}', '${n.region}')">
                <span>${escHtml(n.short_loc)}</span>
                <span style="color:var(--muted); font-weight:500;">${escHtml(n.date)}</span>
            </span>`).join('')
        : `<span style="font-size:0.75em; color:var(--muted);">최근 ${activeStatusWindow}일 내 포착된 이동 경로가 없습니다.</span>`;

    // 3) 지역 필터 적용 후 월별(YYYY-MM) 그룹핑 연표 렌더링
    const visible = inWindowBySrc.filter(m => activeMovementRegion === 'ALL' || m.region === activeMovementRegion);
    document.getElementById('statusMovementBadge').textContent = `포착 ${visible.length}건 (${activeStatusWindow}일)`;

    const container = document.getElementById('statusMonthlyTimeline');
    if (!visible.length) {
        container.innerHTML = `<div style="text-align:center; padding:36px; color:var(--muted);">최근 ${activeStatusWindow}일 내 해당 조건의 발자취가 없습니다.</div>`;
        return inWindowAll.length;
    }

    const monthMap = new Map();
    visible.forEach(m => {
        const mk = m.month_key || '기타';
        if (!monthMap.has(mk)) monthMap.set(mk, []);
        monthMap.get(mk).push(m);
    });

    const monthKeys = Array.from(monthMap.keys()).sort((a, b) => b.localeCompare(a));
    container.innerHTML = monthKeys.map(mk => {
        const items = monthMap.get(mk);
        const [yy, mm] = mk.split('-');
        const monthTitle = (yy && mm) ? `📅 ${yy}년 ${parseInt(mm, 10)}월 (${items.length}건)` : `📅 ${mk} (${items.length}건)`;
        const uniqueStops = Array.from(new Set(items.map(x => x.short_loc || x.event))).slice(0, 7).join(' · ');

        const cardsHtml = items.map(m => {
            const isYt = m.kind === 'YT';
            const dayStr = m.days_ago === 0 ? '오늘' : `${m.days_ago}일 전`;
            const extraTag = isYt
                ? `<span class="badge b-green" style="font-size:0.72em;">🎬 유튜브</span>`
                : (m.count > 1 ? `<span class="cluster-count-pill" title="${escHtml((m.press_list || []).join(', '))}">+${m.count - 1}건 압축</span>` : buildSourcePillHtml(m.sources));

            const pressTail = isYt
                ? `📺 ${m.press}`
                : ((m.press_list && m.press_list.length > 1) ? `📰 ${m.press_list.slice(0, 3).join(' · ')}` : `📰 ${m.press}`);

            const actionBtn = isYt
                ? `<button class="btn" style="padding:2px 8px; font-size:0.74em; background:var(--green-dim); color:var(--green); border-color:rgba(16,185,129,0.45);" onclick="playInlineVideo('${m.vid}', '${escJsAttr(m.title)}')">▶ 바로재생</button>`
                : `<button class="btn btn-cyan" style="padding:2px 8px; font-size:0.74em;" onclick="openExternalReader('${escJsAttr(m.read_url || m.link)}', '${escJsAttr(m.title)}', '${escJsAttr(m.press)}', '${escJsAttr(m.date_short)}')">📖 본문</button>`;

            return `
            <div class="fp-card reg-${escHtml(m.region)} ${isYt ? 'fp-yt' : ''}">
                <div class="fp-top">
                    <div style="display:flex; align-items:center; gap:5px; flex-wrap:wrap;">
                        <span class="badge b-topic" style="color:#f1f5f9;">${escHtml(m.event)}</span>
                        ${extraTag}
                    </div>
                    <span style="color:var(--amber); font-weight:700;">${escHtml(m.date_short)} · ${dayStr}</span>
                </div>
                <a class="fp-title" href="${escHtml(m.link)}" target="_blank">${escHtml(m.title)}</a>
                ${m.snippet ? `<div class="news-snippet" style="margin-top:0;">${escHtml(m.snippet)}</div>` : ''}
                <div class="fp-foot">
                    <span style="overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">${escHtml(pressTail)}</span>
                    ${actionBtn}
                </div>
            </div>`;
        }).join('');

        return `
        <div class="month-block" id="month-block-${escHtml(mk)}">
            <div class="month-header-bar">
                <span class="month-header-title">${monthTitle}</span>
                <span class="month-header-stops">${escHtml(uniqueStops)}</span>
            </div>
            <div class="footprint-card-grid" style="max-height:none; overflow:visible; padding-right:0;">${cardsHtml}</div>
        </div>`;
    }).join('');

    return inWindowAll.length;
}

// 📊 네이버 DataLab 검색어 트렌드 SVG 그래프 (30일 / 90일 토글 연동)
function renderNaverTrendChart() {
    const trend = STATUS_FEEDS.trend || { ok: false, series: [] };
    const badge = document.getElementById('trendStatusBadge');
    const wrap = document.getElementById('naverTrendChartWrap');

    if (!trend.ok || !Array.isArray(trend.series) || !trend.series.length) {
        badge.className = 'badge b-pr';
        badge.textContent = trend.reason === 'no_key' ? 'NCP 키 미설정' : `미연동 (${trend.reason || '권한확인'})`;
        wrap.innerHTML = `<div style="font-size:0.8em; color:var(--muted); padding:10px 4px;">
            💡 NCP NAVER API HUB 앱 설정에서 <b>검색어트렌드(DataLab Search Trend API)</b>가 체크되어 있으면 최근 30일·90일 검색량 추이 그래프가 자동 표시됩니다.
        </div>`;
        return;
    }

    const baseDates = (trend.series[0].data || []).map(d => d.period);
    const totalLen = baseDates.length;
    if (totalLen < 2) {
        wrap.innerHTML = `<div style="font-size:0.8em; color:var(--muted); padding:10px;">트렌드 데이터가 부족합니다.</div>`;
        return;
    }

    const sliceCount = Math.min(activeStatusWindow, totalLen);
    const dates = baseDates.slice(-sliceCount);
    const dateIdxMap = new Map(dates.map((d, i) => [d, i]));

    const colors = ['#38bdf8', '#fbbf24', '#ff4d6d'];
    const seriesValues = trend.series.slice(0, 3).map((s) => {
        const vals = new Array(dates.length).fill(0);
        (s.data || []).forEach(pt => {
            const idx = dateIdxMap.get(pt.period);
            if (idx !== undefined) vals[idx] = Number(pt.ratio) || 0;
        });
        let maxV = -1, maxIdx = 0;
        vals.forEach((v, i) => { if (v > maxV) { maxV = v; maxIdx = i; } });
        return { title: s.title, vals, maxV: Math.max(0, maxV), peakDate: dates[maxIdx] || '' };
    });

    const W = 820, H = 150, padL = 30, padR = 14, padT = 14, padB = 24;
    const plotW = W - padL - padR, plotH = H - padT - padB;
    const xAt = (i) => padL + (i / Math.max(1, dates.length - 1)) * plotW;
    const yAt = (v) => padT + plotH - (Math.min(100, Math.max(0, v)) / 100) * plotH;

    let gridSvg = '';
    [0, 25, 50, 75, 100].forEach(val => {
        const y = yAt(val).toFixed(1);
        gridSvg += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="#1f2738" stroke-dasharray="3,3" stroke-width="1"/>`;
        gridSvg += `<text x="${padL - 5}" y="${Number(y) + 3}" fill="#64748b" font-size="9" text-anchor="end">${val}</text>`;
    });

    const tickIdxs = Array.from(new Set([0, Math.floor((dates.length - 1) / 3), Math.floor(((dates.length - 1) * 2) / 3), dates.length - 1]));
    let xAxisSvg = '';
    tickIdxs.forEach(i => {
        const x = xAt(i).toFixed(1);
        xAxisSvg += `<text x="${x}" y="${H - 6}" fill="#94a3b8" font-size="10" text-anchor="middle">${(dates[i] || '').slice(5)}</text>`;
    });

    let linesSvg = '';
    seriesValues.forEach((sv, sIdx) => {
        const pts = sv.vals.map((v, i) => `${xAt(i).toFixed(1)},${yAt(v).toFixed(1)}`).join(' ');
        linesSvg += `<polyline fill="none" stroke="${colors[sIdx]}" stroke-width="${sIdx === 0 ? 2.2 : 1.7}" stroke-linejoin="round" points="${pts}"/>`;
    });

    let hitSvg = '';
    const step = dates.length > 45 ? 2 : 1;
    for (let i = 0; i < dates.length; i += step) {
        const x = xAt(i).toFixed(1);
        const tipLines = seriesValues.map(sv => `${sv.title}: ${sv.vals[i].toFixed(1)}`).join(' | ');
        hitSvg += `<circle cx="${x}" cy="${yAt(seriesValues[0].vals[i]).toFixed(1)}" r="4" fill="transparent"><title>${dates[i]} — ${escHtml(tipLines)}</title></circle>`;
    }

    badge.className = 'badge b-green';
    badge.textContent = `🟢 최근 ${dates.length}일 (${dates[0].slice(5)} ~ ${dates[dates.length - 1].slice(5)})`;

    const s0 = seriesValues[0], s2 = seriesValues[2];
    wrap.innerHTML = `
        <div class="trend-svg-box">
            <svg viewBox="0 0 ${W} ${H}" style="width:100%; height:150px; display:block;">
                ${gridSvg}${linesSvg}${hitSvg}${xAxisSvg}
            </svg>
        </div>
        <div class="trend-summary-row">
            <span>🔥 <b>백종원</b> 최고 피크: <b style="color:var(--cyan);">${s0.peakDate}</b> (지수 ${s0.maxV.toFixed(1)})</span>
            ${s2 ? `<span>🚨 <b>논란·고소·벌금</b> 피크: <b style="color:var(--red);">${s2.peakDate}</b> (지수 ${s2.maxV.toFixed(1)})</span>` : ''}
            <span>최대 검색일 = 100 기준 상대지수</span>
        </div>`;
}

const STATUS_DC_REGEX = /근황|속보|목격|방문|출국|입국|둘루스|애틀랜타|조지아|미국|LA|엘에이|태국|방콕|상하이|청두|중국|인스타|라방|스트림|라이브|푸드트럭|팝업|미스터\s*파이크|파이크|한신포차|공항|실물|도착|현재|예정|취소/;

function renderStatusRadar() {
    renderStatusTimeline();
    renderNaverTrendChart();
    const movCount = renderStatusMovements();
    const qLow = activeKeywordFilter.toLowerCase();

    const allDc = [...DC_POSTS, ...DC_PAGE2_POSTS];
    const seenNo = new Set();
    const statusDc = [];
    allDc.forEach(p => {
        if (!p || !p.title || seenNo.has(p.no) || p.no === 'ERR') return;
        if (!STATUS_DC_REGEX.test(p.title)) return;
        if (qLow && !p.title.toLowerCase().includes(qLow)) return;
        seenNo.add(p.no);
        statusDc.push(p);
    });

    document.getElementById('statusDcBadge').textContent = `${statusDc.length}건`;
    document.getElementById('statusDcList').innerHTML = statusDc.length
        ? statusDc.map(p => `
            <li class="feed-row">
                <div class="meta-row">
                    <span>${escHtml(p.date)} · 조회 ${escHtml(p.views)} · <b style="color:var(--red);">추천 ${escHtml(p.upvotes)}</b></span>
                    <button class="btn" style="padding:1px 6px; font-size:0.71em;" onclick="manualArchiveDcPost('${escJsAttr(p.no)}')">+박제</button>
                </div>
                <a class="row-title" href="${escHtml(p.link)}" target="_blank">📍 ${escHtml(p.title)} <span style="color:var(--cyan);">${escHtml(p.comments)}</span></a>
            </li>`).join('')
        : "<li class='feed-row' style='color:var(--muted);'>해당 키워드의 골갤 근황·목격 글 없음</li>";

    const sightings = (STATUS_FEEDS.sightings || []).filter(it => {
        if (it.days_ago !== null && it.days_ago !== undefined && it.days_ago > activeStatusWindow) return false;
        if (qLow && !(it.title || '').toLowerCase().includes(qLow) && !(it.snippet || '').toLowerCase().includes(qLow)) return false;
        return true;
    });
    document.getElementById('statusSnsBadge').textContent = `${sightings.length}건`;
    document.getElementById('statusSnsList').innerHTML = sightings.length
        ? sightings.map(it => {
            const bCls = it.type === '카페' ? 'b-green' : (it.type === '인스타/SNS' ? 'b-purple' : (it.type === '블로그' ? 'b-pr' : 'b-gen'));
            return `
            <li class="feed-row">
                <div class="meta-row">
                    <span class="badge ${bCls}">${escHtml(it.type)}</span>
                    <span><b>${escHtml(it.author)}</b> · ${escHtml(it.date)}</span>
                </div>
                <a class="row-title" href="${escHtml(it.link)}" target="_blank">${escHtml(it.title)}</a>
                ${it.snippet ? `<div class="news-snippet">${escHtml(it.snippet)}</div>` : ''}
            </li>`;
        }).join('')
        : `<li class="feed-row" style="color:var(--muted); line-height:1.6;">
            최근 ${activeStatusWindow}일 내 수집된 카페·블로그 목격 글이 없습니다. 상단 기간을 <b>90일</b>로 전환해 보세요.
           </li>`;

    document.getElementById('navStatusCount').textContent = `${movCount}건`;
}

// =============================================================================
// 🥊 12-ROUND FIGHT NIGHT: RYD 민심 & 화력 배틀 엔진
// =============================================================================
function isOznBaekVideo(v) {
    return /백종원|더본|쌈밥|대패|모욕죄|변호사|정솔|연돈|볼카츠|고소|빽다방|홍콩반점|예산|흑백|국감|점주|가맹|프랜차이즈|골목|빽햄|원산지|위생|농지|신공|종토방|펨코/.test(v.title || '');
}

function getVideoViewsNum(v) {
    const r = RYD_DATA[v.vid];
    return Math.max(Number(v.views_num) || 0, (r && r.ok) ? (Number(r.viewCount) || 0) : 0);
}

function calcVideoRydSummary(vid) {
    const r = RYD_DATA[vid];
    if (!r || !r.ok) return null;
    const rawL = Number(r.rawLikes) || 0, rawD = Number(r.rawDislikes) || 0;
    const estL = Number(r.likes) || 0, estD = Number(r.dislikes) || 0;
    const rawTot = rawL + rawD, estTot = estL + estD;
    let pct = null;
    if (rawTot > 0) pct = (rawL / rawTot) * 100;
    else if (estTot > 0) pct = (estL / estTot) * 100;
    return { rawL, rawD, rawTot, estL, estD, estTot, pct, likesHidden: (estL === 0 && rawTot > 0) };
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
        let totalViews = 0, rawL = 0, rawD = 0, rydOkCnt = 0, aceVid = null, aceViews = -1;
        vids.forEach(v => {
            const vw = getVideoViewsNum(v);
            totalViews += vw;
            if (vw > aceViews) { aceViews = vw; aceVid = v; }
            const s = calcVideoRydSummary(v.vid);
            if (s) { rydOkCnt++; rawL += s.rawL; rawD += s.rawD; }
        });
        const avgViews = vids.length ? Math.round(totalViews / vids.length) : 0;
        const rawTot = rawL + rawD;
        return {
            count: vids.length, totalViews, avgViews, rawL, rawD, rawTot,
            approvalPct: rawTot > 0 ? (rawL / rawTot) * 100 : null,
            likesPer10k: totalViews > 0 ? (rawL / (totalViews / 10000)) : 0,
            rydOkCnt, aceVid, aceViews: Math.max(0, aceViews)
        };
    };

    const O = agg(oznVids), P = agg(paikVids);
    const totalOk = O.rydOkCnt + P.rydOkCnt, totalExpected = O.count + P.count;
    const statusBadge = document.getElementById('rydStatusBadge');
    if (totalOk === totalExpected && totalExpected > 0) {
        statusBadge.className = 'badge b-green';
        statusBadge.textContent = `🟢 RYD 표본 ${(O.rawTot + P.rawTot).toLocaleString()}명 완료`;
    } else {
        statusBadge.className = 'badge b-pr';
        statusBadge.textContent = `⏳ RYD 보충 중 (${totalOk}/${totalExpected})`;
    }

    const oAppNum = O.approvalPct !== null ? O.approvalPct : 0;
    const pAppNum = P.approvalPct !== null ? P.approvalPct : 0;
    const oAppStr = O.approvalPct !== null ? oAppNum.toFixed(1) + '%' : '-';
    const pAppStr = P.approvalPct !== null ? pAppNum.toFixed(1) + '%' : '-';

    document.getElementById('oznHudPct').textContent = oAppStr;
    document.getElementById('paikHudPct').textContent = pAppStr;
    document.getElementById('oznHpBar').style.width = Math.max(4, oAppNum) + '%';
    document.getElementById('paikHpBar').style.width = Math.max(4, pAppNum) + '%';
    document.getElementById('oznHudStats').innerHTML = `<span>비교 <b>${O.count}편</b> · 평균 <b>${fmtNumKo(O.avgViews)}</b></span><span>표본 👍<b>${O.rawL.toLocaleString()}</b> / 👎<b>${O.rawD.toLocaleString()}</b></span>`;
    document.getElementById('paikHudStats').innerHTML = `<span>비교 <b>${P.count}편</b> · 평균 <b>${fmtNumKo(P.avgViews)}</b></span><span>표본 👍<b>${P.rawL.toLocaleString()}</b> / 👎<b>${P.rawD.toLocaleString()}</b></span>`;

    let oScore = 0, pScore = 0;
    const judge = (oWin, pWin) => {
        if (oWin) { oScore++; return ['🟢 오재나 WIN', 'rw-ozn']; }
        if (pWin) { pScore++; return ['🔴 백종원 WIN', 'rw-paik']; }
        return ['🟡 무승부', 'rw-draw'];
    };

    const [r1Lbl, r1Cls] = judge(O.avgViews > P.avgViews, P.avgViews > O.avgViews);
    const r1Share = Math.round((O.avgViews / ((O.avgViews + P.avgViews) || 1)) * 100);
    const r1Gap = (O.avgViews && P.avgViews) ? (O.avgViews >= P.avgViews ? `오재나 ${(O.avgViews / P.avgViews).toFixed(1)}배 우세` : `백종원 ${(P.avgViews / O.avgViews).toFixed(1)}배 (스폰서)`) : '-';

    const [r2Lbl, r2Cls] = judge(oAppNum > pAppNum, pAppNum > oAppNum);
    const r2Share = Math.round((oAppNum / ((oAppNum + pAppNum) || 1)) * 100);
    const r2Gap = (oAppNum && pAppNum) ? `${Math.abs(oAppNum - pAppNum).toFixed(1)}%p 격차` : '-';

    const [r3Lbl, r3Cls] = judge(O.likesPer10k > P.likesPer10k, P.likesPer10k > O.likesPer10k);
    const r3Share = Math.round((O.likesPer10k / ((O.likesPer10k + P.likesPer10k) || 1)) * 100);
    const r3Ratio = (P.likesPer10k > 0 && O.likesPer10k > 0) ? `오재나 순도 ${(O.likesPer10k / P.likesPer10k).toFixed(1)}배` : '광고 뻥튀기 판독';

    const [r4Lbl, r4Cls] = judge(O.rawD < P.rawD, P.rawD < O.rawD);
    const r4Share = Math.round((O.rawD / ((O.rawD + P.rawD) || 1)) * 100);
    const r4Ratio = (O.rawD > 0 && P.rawD > 0) ? `백종원 피격 ${(P.rawD / O.rawD).toFixed(1)}배` : '피격 집계';

    const [r5Lbl, r5Cls] = judge(O.aceViews > P.aceViews, P.aceViews > O.aceViews);
    const r5Share = Math.round((O.aceViews / ((O.aceViews + P.aceViews) || 1)) * 100);
    const oAceTitle = O.aceVid ? O.aceVid.title.slice(0, 14) + '..' : '-';
    const pAceTitle = P.aceVid ? P.aceVid.title.slice(0, 14) + '..' : '-';

    document.getElementById('roundScorePill').innerHTML = `<span style="color:var(--green);">${oScore}</span> : <span style="color:var(--red);">${pScore}</span>`;
    document.getElementById('navBattleScore').textContent = `${oScore}:${pScore}`;
    document.getElementById('kpiBattleScoreTag').textContent = `스코어 ${oScore}:${pScore} ↗`;

    const verdictEl = document.getElementById('battleVerdictChip');
    if (oScore >= 4) { verdictEl.className = 'verdict-chip b-green'; verdictEl.textContent = '🏆 오재나 압도적 KO'; }
    else if (oScore > pScore) { verdictEl.className = 'verdict-chip b-green'; verdictEl.textContent = '🥊 오재나 판정 우세'; }
    else if (pScore > oScore) { verdictEl.className = 'verdict-chip b-risk'; verdictEl.textContent = '💸 백종원 스폰서 우세'; }
    else { verdictEl.className = 'verdict-chip b-pr'; verdictEl.textContent = '🔥 팽팽한 접전'; }

    document.getElementById('roundsGrid').innerHTML = `
        <div class="round-card"><div class="round-head"><span>R1. 편당 평균 화력</span><span class="round-win-pill ${r1Cls}">${r1Lbl}</span></div><div class="round-vals"><span style="color:var(--green);">${fmtNumKo(O.avgViews)}</span><span style="color:var(--red);">${fmtNumKo(P.avgViews)}</span></div><div class="tug-bar"><span class="tug-mid-mark"></span><div style="width:${r1Share}%; background:var(--green);"></div><div style="width:${100 - r1Share}%; background:var(--red);"></div></div><div class="round-foot"><span>총 ${fmtNumKo(O.totalViews)}</span><span>${r1Gap}</span></div></div>
        <div class="round-card"><div class="round-head"><span>R2. RYD 민심 긍정률</span><span class="round-win-pill ${r2Cls}">${r2Lbl}</span></div><div class="round-vals"><span style="color:var(--green);">${oAppStr}</span><span style="color:var(--red);">${pAppStr}</span></div><div class="tug-bar"><span class="tug-mid-mark"></span><div style="width:${r2Share}%; background:var(--green);"></div><div style="width:${100 - r2Share}%; background:var(--red);"></div></div><div class="round-foot"><span>${r2Gap}</span><span>표본 ${(O.rawTot + P.rawTot).toLocaleString()}명</span></div></div>
        <div class="round-card"><div class="round-head"><span>R3. 화력 순도 (1만뷰당 👍)</span><span class="round-win-pill ${r3Cls}">${r3Lbl}</span></div><div class="round-vals"><span style="color:var(--green);">${O.likesPer10k.toFixed(1)}표</span><span style="color:var(--red);">${P.likesPer10k.toFixed(1)}표</span></div><div class="tug-bar"><span class="tug-mid-mark"></span><div style="width:${r3Share}%; background:var(--green);"></div><div style="width:${100 - r3Share}%; background:var(--red);"></div></div><div class="round-foot"><span>${r3Ratio}</span><span>광고 뻥튀기 판독</span></div></div>
        <div class="round-card"><div class="round-head"><span>R4. 👎 싫어요 피격전</span><span class="round-win-pill ${r4Cls}">${r4Lbl}</span></div><div class="round-vals"><span style="color:var(--green);">👎 ${O.rawD.toLocaleString()}</span><span style="color:var(--red);">👎 ${P.rawD.toLocaleString()}</span></div><div class="tug-bar"><span class="tug-mid-mark"></span><div style="width:${r4Share}%; background:var(--green);"></div><div style="width:${100 - r4Share}%; background:var(--red);"></div></div><div class="round-foot"><span>적을수록 승리</span><span>${r4Ratio}</span></div></div>
        <div class="round-card"><div class="round-head"><span>R5. 에이스 1:1 매치</span><span class="round-win-pill ${r5Cls}">${r5Lbl}</span></div><div class="round-vals"><span style="color:var(--green);">${fmtNumKo(O.aceViews)}</span><span style="color:var(--red);">${fmtNumKo(P.aceViews)}</span></div><div class="tug-bar"><span class="tug-mid-mark"></span><div style="width:${r5Share}%; background:var(--green);"></div><div style="width:${100 - r5Share}%; background:var(--red);"></div></div><div class="round-foot" title="오재나: ${escHtml(O.aceVid ? O.aceVid.title : '')} vs 백종원: ${escHtml(P.aceVid ? P.aceVid.title : '')}"><span>${escHtml(oAceTitle)}</span><span>${escHtml(pAceTitle)}</span></div></div>`;

    renderMomentumChart(oznVids, paikVids);
    document.getElementById('kpiRydMain').innerHTML = `<span style="color:var(--green)">${oAppStr}</span> <span style="font-size:0.55em; color:var(--muted)">vs</span> <span style="color:var(--red)">${pAppStr}</span>`;
    document.getElementById('kpiRydSub').textContent = `👎${O.rawD.toLocaleString()} vs 👎${P.rawD.toLocaleString()} (${O.count} vs ${P.count}편)`;
    document.getElementById('kpiRydViewsSub').textContent = `평균 ${fmtNumKo(O.avgViews)} vs ${fmtNumKo(P.avgViews)}`;
}

function renderMomentumChart(oznVids, paikVids) {
    const maxViews = Math.max(1, ...oznVids.map(v => getVideoViewsNum(v)), ...paikVids.map(v => getVideoViewsNum(v)));
    const buildSide = (vids, label, colorVar, isGreen) => {
        const barsHtml = vids.map((v, idx) => {
            const vw = getVideoViewsNum(v);
            const s = calcVideoRydSummary(v.vid);
            const rydPct = (s && s.pct !== null) ? s.pct : null;
            let hPct = 10, topVal = '-', barColor = isGreen ? 'linear-gradient(180deg, #34d399, #059669)' : 'linear-gradient(180deg, #ff6b81, #be123c)';
            if (chartMetric === 'VIEWS') { hPct = Math.max(6, Math.round((vw / maxViews) * 100)); topVal = fmtNumKo(vw); }
            else if (rydPct !== null) {
                hPct = Math.max(6, Math.round(rydPct)); topVal = Math.round(rydPct) + '%';
                barColor = rydPct >= 70 ? 'linear-gradient(180deg, #34d399, #059669)' : (rydPct >= 40 ? 'linear-gradient(180deg, #fbbf24, #d97706)' : 'linear-gradient(180deg, #ff4d6d, #9f1239)');
            } else { hPct = 8; topVal = '…'; barColor = '#334155'; }
            const tip = `#${idx + 1}: ${v.title} | ${v.date} | 조회 ${v.views}` + (s ? ` | 긍정 ${rydPct !== null ? rydPct.toFixed(1) + '%' : '-'} (👍${s.rawL}/👎${s.rawD})` : '');
            return `<div class="m-bar-col" title="${escHtml(tip)}" onclick="playInlineVideo('${v.vid}', '${escJsAttr(v.title)}')"><span class="m-bar-val">${topVal}</span><div class="m-bar-fill" style="height:${hPct}%; background:${barColor};"></div><span class="m-bar-idx">#${idx + 1}</span></div>`;
        }).join('');
        return `<div class="bar-chart-side"><div style="display:flex; justify-content:space-between; font-size:0.74em; font-weight:700;"><span style="color:${colorVar};">${label} (${vids.length}편)</span><span style="color:var(--muted);">${chartMetric === 'VIEWS' ? '최대치 기준 상대높이' : '0~100% 긍정률'}</span></div><div class="bar-chart-bars">${barsHtml || "<span style='color:var(--muted); font-size:0.8em;'>영상 없음</span>"}</div></div>`;
    };
    document.getElementById('momentumDualChart').innerHTML = buildSide(oznVids, '🎬 김재환 PD (오재나)', 'var(--green)', true) + buildSide(paikVids, '💸 백종원 본채널', 'var(--red)', false);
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
    if (!s) return showPlaceholder ? `<div class="ryd-box" style="color:var(--muted);">⏳ RYD 표본 수집 대기 중...</div>` : '';
    if (s.pct === null) return `<div class="ryd-box" style="color:var(--muted);">⚪ RYD 표본 없음</div>`;
    const pctStr = s.pct.toFixed(1), disPct = (100 - s.pct).toFixed(1);
    const pctColor = s.pct >= 75 ? 'var(--green)' : (s.pct >= 45 ? 'var(--amber)' : 'var(--red)');
    const estText = s.likesHidden ? `<span style="color:var(--amber);">🔒좋아요비공개</span>` : (s.estTot > 0 ? `<span style="color:var(--muted);">추정 👍${fmtNumKo(s.estL)} / 👎${fmtNumKo(s.estD)}</span>` : '');
    return `<div class="ryd-box"><div class="ryd-top"><span><b style="color:${pctColor};">긍정 ${pctStr}%</b> · 표본 <b style="color:var(--green);">👍${s.rawL.toLocaleString()}</b> / <b style="color:var(--red);">👎${s.rawD.toLocaleString()}</b></span>${estText}</div><div class="ryd-bar"><div class="ryd-like-fill" style="width:${pctStr}%;"></div><div class="ryd-dislike-fill" style="width:${disPct}%;"></div></div></div>`;
}

function buildCompactYtRowHtml(v, channelLabel, showRydPlaceholder, rankIdx) {
    const isShort = (v.title || '').includes('[Shorts]');
    const displayT = (v.title || '').replace('[Shorts]', '').trim();
    const sBadge = isShort ? `<span class="badge b-risk" style="padding:1px 5px; font-size:0.7em; margin-right:4px;">SHORTS</span>` : '';
    const chPrefix = channelLabel ? `<span style="color:var(--amber); font-weight:700;">[${escHtml(channelLabel)}]</span> ` : '';
    const rankTag = (rankIdx !== undefined && rankIdx !== null) ? `<span class="yt-rank-num">#${rankIdx + 1}</span>` : '';
    return `<div class="yt-compact-row"><div class="yt-thumb-sm" onclick="playInlineVideo('${v.vid}', '${escJsAttr(v.title)}')"><img src="${v.thumb}" alt="thumb" loading="lazy"><div class="yt-thumb-play">▶</div></div><div class="yt-row-body"><a class="yt-row-title" href="${v.link}" target="_blank">${rankTag}${sBadge}${chPrefix}${escHtml(displayT)}</a><div class="yt-row-meta"><span>${escHtml(v.date)}</span><span>·</span><span>조회수 <b style="color:var(--sub);">${escHtml(v.views)}</b></span></div>${buildRydMicroBarHtml(v.vid, showRydPlaceholder)}</div></div>`;
}

function toggleExpandChannel(chKey) {
    expandedChannels[chKey] = !expandedChannels[chKey];
    renderYtArena();
}

function renderYtArena() {
    const buildGroup = (grp) => YT_CHANNELS.filter(c => c.group === grp).map(ch => {
        const isMain = (ch.key === 'OZN' || ch.key === 'PAIK');
        const isExp = !!expandedChannels[ch.key];
        const status = ch.is_live ? `<span style="color:var(--green); font-size:0.74em; font-weight:700;">● LIVE (${ch.videos.length}편)</span>` : `<span style="color:var(--muted); font-size:0.74em;">○ 스냅샷 (${ch.videos.length}편)</span>`;
        const badge = ch.key === 'PAIK' ? `<span class="badge b-risk" style="font-size:0.7em;">스폰서 추정 · 12R</span>` : (ch.key === 'OZN' ? `<span class="badge b-green" style="font-size:0.7em;">오가닉 · 12R</span>` : '');
        const expBtn = isMain ? `<button class="btn" style="padding:2px 7px; font-size:0.72em;" onclick="toggleExpandChannel('${ch.key}')">${isExp ? '▲ 접기' : `▼ ${ch.videos.length}편 모두 펼치기`}</button>` : '';
        return `<div><div class="ch-header-bar"><div style="display:flex; align-items:center; gap:7px; flex-wrap:wrap;"><a href="${ch.handle}" target="_blank">${escHtml(ch.name)} ↗</a>${badge}</div><div style="display:flex; align-items:center; gap:7px;">${expBtn}${status}</div></div><div class="${isMain ? ('ch-scroll-wrap' + (isExp ? ' expanded' : '')) : ''}">${ch.videos.map((v, i) => buildCompactYtRowHtml(v, '', isMain, isMain ? i : null)).join('')}</div></div>`;
    }).join('');
    document.getElementById('ytCriticArena').innerHTML = buildGroup('CRITIC');
    document.getElementById('ytOfficialArena').innerHTML = buildGroup('OFFICIAL');
    document.getElementById('ytSearchArena').innerHTML = YT_SEARCH.map(v => buildCompactYtRowHtml(v, v.channel, false, null)).join('') || "<div style='color:var(--muted); padding:12px;'>검색 결과 없음</div>";
}

function renderOverviewYt(group, btn) {
    currentOverviewYtGroup = group;
    if (btn) { btn.parentElement.querySelectorAll('.tab-pill').forEach(b => b.classList.remove('active')); btn.classList.add('active'); }
    let list = [];
    if (group === 'SEARCH') list = YT_SEARCH.map(v => ({ ...v, _ch: v.channel }));
    else {
        YT_CHANNELS.filter(c => c.group === group).forEach(ch => ch.videos.slice(0, 4).forEach(v => list.push({ ...v, _ch: ch.name })));
        list.sort((a, b) => (a._age_min || 999999) - (b._age_min || 999999));
    }
    document.getElementById('overviewYtList').innerHTML = list.slice(0, 10).map(v => buildCompactYtRowHtml(v, v._ch, false, null)).join('');
}

function switchYtArenaMode(mode, btn) {
    btn.parentElement.querySelectorAll('.tab-pill').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById('ytVersusContainer').style.display = (mode === 'VERSUS') ? 'grid' : 'none';
    document.getElementById('ytSearchContainer').style.display = (mode === 'SEARCH') ? 'block' : 'none';
}

async function refreshRydFromBrowser(forceAll = false) {
    const targetVids = [], seen = new Set();
    YT_CHANNELS.forEach(ch => {
        if (['OZN', 'PAIK', 'TAMKO', 'SILLOK'].includes(ch.key)) {
            ch.videos.forEach(v => {
                if (v.vid && !seen.has(v.vid) && (forceAll || !RYD_DATA[v.vid] || !RYD_DATA[v.vid].ok)) {
                    seen.add(v.vid); targetVids.push(v.vid);
                }
            });
        }
    });
    if (!targetVids.length) return;
    const badge = document.getElementById('rydStatusBadge');
    for (let i = 0; i < targetVids.length; i += 4) {
        const chunk = targetVids.slice(i, i + 4);
        badge.className = 'badge b-pr';
        badge.textContent = `⏳ RYD 실시간 조회중 (${Math.min(i + chunk.length, targetVids.length)}/${targetVids.length})...`;
        await Promise.all(chunk.map(async (vid) => {
            try {
                const res = await fetch(`https://returnyoutubedislikeapi.com/votes?videoId=${vid}`);
                if (res.ok) {
                    const d = await res.json();
                    RYD_DATA[vid] = { ok: true, likes: Number(d.likes) || 0, dislikes: Number(d.dislikes) || 0, rawLikes: Number(d.rawLikes) || 0, rawDislikes: Number(d.rawDislikes) || 0, rating: Number(d.rating) || 0, viewCount: Number(d.viewCount) || 0 };
                }
            } catch (e) {}
        }));
        renderBattleScoreboard(); renderYtArena(); renderOverviewYt(currentOverviewYtGroup);
        if (i + 4 < targetVids.length) await new Promise(r => setTimeout(r, 220));
    }
}

// =============================================================================
// 🦅 골갤 개념글 + 천안문 포렌식 아카이브
// =============================================================================
function classifyForensicCat(title) {
    const t = String(title || '');
    if (/소유진|비위|실물|인격|애미|개병신|연대|한마디/.test(t)) return 'OWNER';
    if (/고소|횡령|오재나|법무법인|식약처|예산|영양사|주작|점주|데스노트|청주|로펌|벌금|과징금/.test(t)) return 'LEGAL';
    if (/호텔|리뷰|후기|카레|족발|우지커피|텍갈이|커피믹스|새마을|피자배달|미니/.test(t)) return 'REVIEW';
    return 'BIZ';
}

function getDeletedLog() {
    return loadStored(DC_DELETED_LOG_KEY, []).filter(d => d && d.title && !d.title.includes('비어있습니다') && !d.title.includes('일시 응답 지연'));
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
    if (validPosts.length < 15) { renderDcLists(); renderDeletedDcLog(deletedLog); return; }

    const page1Nos = new Set(), page1Titles = new Set();
    const page2Nos = new Set((DC_PAGE2_META.nos || []).map(String)), page2Titles = new Set(DC_PAGE2_META.titles || []);
    const currentMap = {}, prevKeys = Object.keys(prevMap);
    let newCount = 0;

    validPosts.forEach((p, idx) => {
        const no = String(p.no), up = parseInt(String(p.upvotes || '0').replace(/,/g, ''), 10);
        page1Nos.add(no); page1Titles.add(p.title);
        currentMap[no] = { no, title: p.title, up, views: p.views, date: p.date, link: p.link, rank: idx };
        if (prevKeys.length >= 15) {
            if (!prevMap[no]) { dcNewNosSet.add(no); newCount++; }
            else if (up - (prevMap[no].up || 0) >= 5) dcUpDiffMap[no] = up - (prevMap[no].up || 0);
        }
    });

    if (prevKeys.length >= 15) {
        Object.values(prevMap).forEach(oldPost => {
            const sNo = String(oldPost.no);
            if (!(page1Nos.has(sNo) || page1Titles.has(oldPost.title) || page2Nos.has(sNo) || page2Titles.has(oldPost.title)) && !ignoredDeletedNos.has(sNo)) {
                if (!deletedLog.some(d => String(d.no) === sNo)) {
                    deletedLog.unshift({ ...oldPost, confirmed: false, detectedAt: new Date().toLocaleTimeString('ko-KR', { hour: '2-digit', minute: '2-digit' }) });
                }
            }
        });
    }

    deletedLog = deletedLog.filter(d => d.confirmed || !(page1Nos.has(String(d.no)) || page1Titles.has(d.title) || page2Nos.has(String(d.no)) || page2Titles.has(d.title)));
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
    document.getElementById('dcHeaderTitle').textContent = qLow ? `🦅 골갤 개념글 (🔍 '${activeKeywordFilter}' ${filtered.length}건 / ${DC_POSTS.length})` : `🦅 골목식당 갤러리 개념글 (실시간 ${DC_POSTS.length}선)`;
    const buildDcRow = (p, compact) => {
        const sNo = String(p.no);
        const newTag = dcNewNosSet.has(sNo) ? `<span class="b-new">NEW</span>` : '';
        const diffTag = dcUpDiffMap[sNo] ? `<span style="color:var(--green); font-weight:700;">▲+${dcUpDiffMap[sNo]}</span>` : '';
        const archBtn = compact ? '' : `<button class="btn" style="padding:1px 7px; font-size:0.72em;" onclick="manualArchiveDcPost('${sNo}')">+박제</button>`;
        return `<li class="feed-row"><div class="meta-row"><div style="display:flex; align-items:center; gap:5px;">${newTag}<span>${escHtml(p.date)} · 조회 ${escHtml(p.views)} · <b style="color:var(--red);">추천 ${escHtml(p.upvotes)}</b></span>${diffTag}</div>${archBtn}</div><a class="row-title" href="${escHtml(p.link)}" target="_blank">${escHtml(p.title)} <span style="color:var(--cyan);">${escHtml(p.comments)}</span></a></li>`;
    };
    document.getElementById('dcFullList').innerHTML = filtered.map(p => buildDcRow(p, false)).join('') || "<li class='feed-row' style='color:var(--muted);'>검색 결과 없음</li>";
    document.getElementById('overviewDcList').innerHTML = filtered.slice(0, 16).map(p => buildDcRow(p, true)).join('') || "<li class='feed-row' style='color:var(--muted);'>검색 결과 없음</li>";
}

function renderDeletedDcLog(deletedLog) {
    const confirmedCnt = deletedLog.filter(d => d.confirmed).length, unconfirmedCnt = deletedLog.length - confirmedCnt;
    document.getElementById('navDelCount').textContent = deletedLog.length;
    document.getElementById('kpiDeletedMain').textContent = `${confirmedCnt}건 확정`;
    document.getElementById('kpiDeletedSub').textContent = unconfirmedCnt > 0 ? `미확인 감지 ${unconfirmedCnt}건 대기` : `누적 박제 ${deletedLog.length}건 보관`;
    document.getElementById('dcDeletedHeadTitle').textContent = `🚨 천안문 박제소 (${deletedLog.length}건 · 📌확정 ${confirmedCnt})`;

    const catCounts = { BIZ: 0, LEGAL: 0, REVIEW: 0, OWNER: 0 };
    let pmOfficeCount = 0, datedCount = 0;
    deletedLog.forEach(d => {
        catCounts[classifyForensicCat(d.title)]++;
        if (d.detectedAt && d.detectedAt.includes('오후')) { pmOfficeCount++; datedCount++; }
        else if (d.detectedAt && d.detectedAt.includes('오전')) datedCount++;
    });
    document.getElementById('forensicTimeHint').textContent = datedCount > 0 ? `오후 일괄삭제 비중: ${Math.round((pmOfficeCount / datedCount) * 100)}% (${pmOfficeCount}/${datedCount})` : '감지 시각 집계 중';

    document.getElementById('forensicStatsGrid').innerHTML = [
        ['BIZ', '해외·사업파묘', catCounts.BIZ], ['LEGAL', '고소·법적·제재', catCounts.LEGAL],
        ['REVIEW', '품질·후기·우지', catCounts.REVIEW], ['OWNER', '오너·가족·인신', catCounts.OWNER]
    ].map(([code, lbl, num]) => `<div class="f-stat ${activeForensicCat === code ? 'active' : ''}" onclick="setForensicCat('${code}')"><div class="f-stat-lbl">${lbl}</div><div class="f-stat-num">${num}</div></div>`).join('');

    const qLow = activeKeywordFilter.toLowerCase();
    const visible = deletedLog.filter(d => (!qLow || (d.title || '').toLowerCase().includes(qLow)) && (activeForensicCat === 'ALL' || classifyForensicCat(d.title) === activeForensicCat));
    const catBadgeMap = { BIZ: ['사업·파묘', 'b-pr'], LEGAL: ['법적·고소', 'b-risk'], REVIEW: ['품질·후기', 'b-gen'], OWNER: ['오너·가족', 'b-risk'] };

    document.getElementById('dcDeletedList').innerHTML = visible.length ? visible.map(d => {
        const sNo = String(d.no), [cName, cCls] = catBadgeMap[classifyForensicCat(d.title)];
        const statusB = d.confirmed ? `<span class="badge" style="background:#be123c; color:#fff;">📌 확정</span>` : `<span class="badge b-risk">❓ 확인대기</span>`;
        const link = d.link || `https://gall.dcinside.com/board/view/?id=bjwstreet&no=${sNo}`;
        return `<li class="feed-row" style="${d.confirmed ? 'border-left:3px solid var(--red); background:rgba(255,77,109,0.05); margin-bottom:4px;' : ''}"><div class="meta-row"><div style="display:flex; align-items:center; gap:5px; flex-wrap:wrap;">${statusB}<span class="badge ${cCls}">${cName}</span><span>#${sNo} · 감지 ${escHtml(d.detectedAt || '-')} · 추천 <b style="color:var(--red);">${escHtml(d.up)}</b></span></div><div style="display:flex; gap:4px;"><button class="btn btn-cyan" style="padding:1px 6px; font-size:0.72em;" onclick="openSidePopup('${escJsAttr(link)}', 'dc_verify')">🔍 확인</button><button class="btn ${d.confirmed ? '' : 'btn-red'}" style="padding:1px 6px; font-size:0.72em;" onclick="toggleConfirmDeletedPost('${sNo}')">${d.confirmed ? '해제' : '📌확정'}</button><button class="btn" style="padding:1px 6px; font-size:0.72em; color:var(--red);" onclick="removeSingleDeletedPost('${sNo}')">✕</button></div></div><a class="row-title" href="${escHtml(link)}" target="_blank">🗑️ ${escHtml(d.title)}</a></li>`;
    }).join('') : "<li class='feed-row' style='color:var(--muted);'>표시할 박제 항목이 없습니다.</li>";
}

function setForensicCat(code) { activeForensicCat = (activeForensicCat === code) ? 'ALL' : code; renderDeletedDcLog(getDeletedLog()); }
function toggleConfirmDeletedPost(no) { const l = getDeletedLog(); const t = l.find(d => String(d.no) === String(no)); if (t) { t.confirmed = !t.confirmed; saveDeletedLog(l); } }
function removeSingleDeletedPost(no) { ignoredDeletedNos.add(String(no)); localStorage.setItem(DC_IGNORED_NOS_KEY, JSON.stringify(Array.from(ignoredDeletedNos).slice(-300))); saveDeletedLog(getDeletedLog().filter(d => String(d.no) !== String(no))); }
function manualArchiveDcPost(no) {
    const p = [...DC_POSTS, ...DC_PAGE2_POSTS].find(x => String(x.no) === String(no));
    if (!p) return;
    ignoredDeletedNos.delete(String(no));
    localStorage.setItem(DC_IGNORED_NOS_KEY, JSON.stringify(Array.from(ignoredDeletedNos)));
    const list = getDeletedLog(), existing = list.find(d => String(d.no) === String(no));
    if (existing) existing.confirmed = true;
    else list.unshift({ no: String(p.no), title: p.title, up: p.upvotes, views: p.views, date: p.date, link: p.link, confirmed: true, detectedAt: '수동보관' });
    saveDeletedLog(list);
}
function pruneAliveFromDeletedLog() {
    const p1N = new Set(DC_POSTS.map(p => String(p.no))), p1T = new Set(DC_POSTS.map(p => p.title));
    const p2N = new Set((DC_PAGE2_META.nos || []).map(String)), p2T = new Set(DC_PAGE2_META.titles || []);
    saveDeletedLog(getDeletedLog().filter(d => d.confirmed || !(p1N.has(String(d.no)) || p1T.has(d.title) || p2N.has(String(d.no)) || p2T.has(d.title))));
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
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([JSON.stringify(getDeletedLog(), null, 2)], { type: 'application/json' }));
    a.download = `theborn_tiananmen_archive_${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
}
function importDeletedJson(e) {
    const file = e.target.files[0]; if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
        try {
            const imported = JSON.parse(reader.result); if (!Array.isArray(imported)) throw new Error('Invalid');
            const current = getDeletedLog();
            imported.forEach(item => { if (item && item.no && !current.some(c => String(c.no) === String(item.no))) current.push(item); });
            saveDeletedLog(current); alert(`✅ 총 ${current.length}건으로 병합 복원되었습니다!`);
        } catch (err) { alert('❌ 올바른 JSON 백업 파일이 아닙니다.'); }
    };
    reader.readAsText(file);
}

// =============================================================================
// 🔥 실시간 이슈 명사 레이더 & 통합 검색
// =============================================================================
const JOSA_REGEX = /(에서부터|으로부터|에서|으로|이랑|하고|부터|까지|마저|조차|에게|한테|처럼|보다|라고|이라|다는|라는|은|는|이|가|을|를|의|에|로|과|와|도|만|한|할|함|임)$/;
const PRED_REGEX = /(없어|없어도|없어서|있어|있어도|있어서|같아|같아서|있다|없다|같다|되다|하다|이다|봤다|왔다|갔다|했다|됐다|난다|준다|본다|한다|된다|하면|되면|오면|가면|보면|치면|쓰면|알면|나면|주면|받으면|먹으면|겠냐|겠노|겠네|하노|하냐|하나|할까|볼까|하자|해라|마라|거임|건가|인듯|인가|구만|구나|던데|는데|길래|잖아|더라|봐유|애유|네유|햇네|했네)$/;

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
    return (stopSet.has(w) || PRED_REGEX.test(w)) ? '' : w;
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
        const isB = boostSet.has(kw.toLowerCase()), isA = activeKeywordFilter.toLowerCase() === kw.toLowerCase();
        return `<span class="kw-chip ${isB ? 'boosted' : ''} ${isA ? 'active' : ''}" onclick="toggleRadarFilter('${escJsAttr(kw)}')">#${escHtml(kw)} <b>${cnt}</b><span class="x-ban" title="제외" onclick="event.stopPropagation(); banRadarWord('${escJsAttr(kw)}')">×</span></span>`;
    }).join('') : "<span class='kw-chip'>#집계된명사없음</span>";
}

function toggleRadarFilter(kw) { applyQuickSearch(activeKeywordFilter.toLowerCase() === kw.toLowerCase() ? '' : kw); }
function applyQuickSearch(q) {
    const input = document.getElementById('quickSearchInput');
    if (input.value !== q) input.value = q;
    activeKeywordFilter = q.trim();
    document.getElementById('clearSearchBtn').style.display = activeKeywordFilter ? 'inline-flex' : 'none';
    recomputeRadarKeywords();
    renderAllNewsViews();
    renderDcLists();
    renderDeletedDcLog(getDeletedLog());
    renderStatusRadar();
}
function banRadarWord(w) {
    if (!userRadarKw.STOP.includes(w)) {
        userRadarKw.STOP.unshift(w);
        localStorage.setItem(RADAR_STORAGE_KEY, JSON.stringify(userRadarKw));
        renderRadarTags(); recomputeRadarKeywords();
    }
}
function renderRadarTags() {
    document.getElementById('tagsRadarBoost').innerHTML = userRadarKw.BOOST.map((kw, i) => `<span class="kw-edit-tag b-pr" onclick="removeRadarKw('BOOST', ${i})">${escHtml(kw)} ×</span>`).join('');
    document.getElementById('tagsRadarStop').innerHTML = userRadarKw.STOP.map((kw, i) => `<span class="kw-edit-tag b-risk" onclick="removeRadarKw('STOP', ${i})">${escHtml(kw)} ×</span>`).join('');
}
function addRadarKw(type) {
    const input = document.getElementById(type === 'BOOST' ? 'inputRadarBoost' : 'inputRadarStop');
    input.value.trim().split(',').map(s => s.trim()).filter(Boolean).forEach(w => { if (!userRadarKw[type].includes(w)) userRadarKw[type].unshift(w); });
    input.value = ''; localStorage.setItem(RADAR_STORAGE_KEY, JSON.stringify(userRadarKw));
    renderRadarTags(); recomputeRadarKeywords();
}
function removeRadarKw(type, idx) { userRadarKw[type].splice(idx, 1); localStorage.setItem(RADAR_STORAGE_KEY, JSON.stringify(userRadarKw)); renderRadarTags(); recomputeRadarKeywords(); }
function resetRadarDefault() { localStorage.removeItem(RADAR_STORAGE_KEY); userRadarKw = JSON.parse(JSON.stringify(DEFAULT_RADAR_KW)); renderRadarTags(); recomputeRadarKeywords(); }
function copyAllPythonConfig() {
    const pyCode = "NEWS_KEYWORDS = " + JSON.stringify(userNewsKw, null, 4) + "\n\nRADAR_KEYWORDS = " + JSON.stringify(userRadarKw, null, 4);
    navigator.clipboard.writeText(pyCode).then(() => alert("✅ V27 파이썬 설정 코드가 클립보드에 복사되었습니다!"));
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
renderStatusRadar();
refreshRydFromBrowser(false);

const savedView = localStorage.getItem(ACTIVE_VIEW_KEY);
if (savedView && document.getElementById('view-' + savedView)) {
    switchView(savedView);
}
