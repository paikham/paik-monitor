// =============================================================================
// THEBORN OSINT COMMAND · V34  (TACTICAL LIVE HUD)
// (청원 미션 게이지 · 속보 티커 · 오분류 보정 · 광고/유령 탐지 · 유튜브 정렬)
// =============================================================================
const BOOT_DATA = window.__THEBORN_DATA__ || {};
const PETITION_DATA = BOOT_DATA.petitionData || {
    id: '5CFD0F1B56340A7DE064ECE7A7064E8B',
    title: '모욕죄 폐지 및 표현의 자유 보장을 위한 「형법」 제311조 개정 촉구',
    url: 'https://petitions.assembly.go.kr/proceed/onGoingAll/5CFD0F1B56340A7DE064ECE7A7064E8B',
    startDate: '2026-12-14', endDate: '2027-01-13', goal: 50000,
    count: 27343, live: false, updatedAt: '2026-12-27 13:28'
};
const DC_POSTS = BOOT_DATA.dcPosts || [];
const DC_PAGE2_POSTS = BOOT_DATA.dcPage2Posts || [];
const DC_PAGE2_META = BOOT_DATA.dcPage2Meta || { nos: [], titles: [] };
const NEWS_ITEMS = (BOOT_DATA.newsItems || []).map((item, idx) => ({ ...item, _idx: idx }));
const NEWS_API_META = BOOT_DATA.newsApiMeta || {};
const STATUS_FEEDS = BOOT_DATA.statusFeeds || { movements: [], sightings: [], trend: { ok: false, series: [] } };
const YT_CHANNELS = BOOT_DATA.ytChannels || [];
const YT_SEARCH = BOOT_DATA.ytSearch || [];
const RYD_DATA = BOOT_DATA.rydData || {};
const YT_COMMENTS = {};
const DEFAULT_NEWS_KW = BOOT_DATA.defaultNewsKw || { RISK: [], SHIELD: [], PR: [], SPAM: [] };
const DEFAULT_RADAR_KW = BOOT_DATA.defaultRadarKw || { BOOST: [], STOP: [] };
const RAW_TITLES = BOOT_DATA.rawTitles || [];

// 영구 마스터 저장소 키 (기존 박제·설정 100% 승계)
const NEWS_STORAGE_KEY = 'theborn_news_kw_master';
const RADAR_STORAGE_KEY = 'theborn_radar_kw_master';
const MANUAL_NEWS_CAT_KEY = 'theborn_manual_news_cat_master';
const BODY_SCAN_CACHE_KEY = 'theborn_body_scan_cache_v32';
const STATUS_PINS_KEY = 'theborn_status_pins_v24';
const DC_SNAPSHOT_KEY = 'theborn_dc_snapshot_master';
const DC_DELETED_LOG_KEY = 'theborn_dc_deleted_log_master';
const DC_IGNORED_NOS_KEY = 'theborn_dc_ignored_nos_master';
const LAST_STOCK_PRICE_KEY = 'theborn_last_stock_master';
const AUTO_REFRESH_STATE_KEY = 'theborn_auto_refresh_master';
const ACTIVE_VIEW_KEY = 'theborn_v20_active_view';
const YT_LAYOUT_KEY = 'theborn_yt_layout_v33';
const YT_SUBS_SNAP_KEY = 'theborn_yt_subs_snap_v33';
const PETITION_MANUAL_KEY = 'theborn_petition_manual_v34';

const REPORTER_SHIELD_NAMES = new Set(['황재용', '이지완', '김현정', '엄현식', '최훈민']);

let bodyScanRunning = false;
let bodyScanAbort = false;
let currentScanningKey = '';

let activeNewsTopic = 'ALL';
let activeNewsStance = 'ALL'; // 'ALL' | 'RISK' | 'SHIELD' | 'PR' | 'GEN' | 'LOWCONF'
let activeNewsLayout = 'DESK';
let activeReaderIdx = null;
let activeKeywordFilter = '';
let activeForensicCat = 'ALL';

// 캘린더 · 항공 레이더 상태
const NOW_LOCAL = new Date();
let calYear = NOW_LOCAL.getFullYear();
let calMonth = NOW_LOCAL.getMonth() + 1;
let statusViewMode = 'MONTH'; // 'MONTH' | 'QUARTER' | 'TIMELINE'
let activeCalSource = 'ALL';  // 'ALL' | 'PIN' | 'PRESS' | 'YT'
let activeCalRegion = 'ALL';  // 'ALL' | 'US' | 'KR' | 'CN' | 'JP' | 'SEA' | 'TW' | 'EU' | 'CA'
let selectedCalDate = '';
let activeExtraPanel = '';
let activeTimelineDays = 90;

// 유튜브 V33 전장 · 바둑판 · 구독자 증감 상태
let currentOverviewYtGroup = 'CRITIC';
let ytArenaMode = 'VERSUS';    // 'VERSUS' | 'OFFICIAL_FULL' | 'CRITIC_FULL' | 'SEARCH'
let ytGlobalFormat = 'ALL';    // 'ALL' | 'LONG' | 'SHORT'
let ytLayoutMode = 'GRID';     // 'GRID' | 'LIST'
let ytSortMode = 'LATEST';     // 'LATEST' | 'VIEWS' | 'DISLIKES' | 'GHOST'
let ytSubsDiffMap = {};
let ytSubsPrevTime = '';
let battleScope = 'BAEK_ONLY';
let chartMetric = 'VIEWS';     // 'VIEWS' | 'RYD' | 'COMMENTS'
let mrStoryFormatFilter = 'ALL';
let mrStoryBaekOnly = false;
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

ytLayoutMode = loadStored(YT_LAYOUT_KEY, 'GRID') === 'LIST' ? 'LIST' : 'GRID';

// V33 뉴스·레이더 사전 마이그레이션
let userNewsKw = loadStored(NEWS_STORAGE_KEY, DEFAULT_NEWS_KW);
if (!Array.isArray(userNewsKw.RISK)) userNewsKw.RISK = [...(DEFAULT_NEWS_KW.RISK || [])];
if (!Array.isArray(userNewsKw.SHIELD)) userNewsKw.SHIELD = [...(DEFAULT_NEWS_KW.SHIELD || [])];
if (!Array.isArray(userNewsKw.PR)) userNewsKw.PR = [...(DEFAULT_NEWS_KW.PR || [])];
if (!Array.isArray(userNewsKw.SPAM)) userNewsKw.SPAM = [...(DEFAULT_NEWS_KW.SPAM || [])];

userNewsKw.SHIELD = userNewsKw.SHIELD.filter(w => w !== '억지 민원');
userNewsKw.PR = userNewsKw.PR.filter(w => w !== '소유진');

[
    '벌금형', '과징금', '과태료', '사법 제재', '식품위생법', '농지법', '입틀막', '보복출점',
    '본업 줄', '수익화 시계', '홍보보다', '쪼그라든', '적자 장기화', '폐점 비율',
    '성장 공식 흔들', '3강 체제 균열', '600억 증발', '동시 폐점', '비꼰 댓글',
    '뼈 때리는', '얼굴 쏙 빠진', '증거개시',
    '제발회 불참', '제작발표회 불참', '공식석상', '약점 잡혔', '적절성', '도마에',
    '특혜 논란', '편중 우려', '시험대', '선언적', '명분 흔들', '엇갈린 시선',
    '차액가맹금', '6분기 연속 적자', '제초용 버너', '백마분타', '독두꺼비'
].forEach(k => { if (!userNewsKw.RISK.includes(k)) userNewsKw.RISK.unshift(k); });

[
    '최훈민', '최훈민의 심연', 'Oh!쎈 이슈', '백종원을 죽이려는 사람들',
    '백종원 까기', '죽을 죄', '음모론', '피로도',
    '억까', '묻지마 비방', '묻지마 비난', '노력하는 모습', '박수 필요',
    '피해는 점주', '2차 피해 우려', '황재용', '이지완', '김현정',
    '무분별 비방', '정보왜곡', '2차 피해', '인신공격인가', '엄현식'
].forEach(k => { if (!userNewsKw.SHIELD.includes(k)) userNewsKw.SHIELD.unshift(k); });

[
    '푸드트럭', '불고기피자', 'K피자', 'TBK 소스', '샌드박스', '미니언즈', '들썩',
    '인구소멸', 'K-로컬', 'ESG', '씨앗호떡', '계란빵', '소유진 내조',
    '마데핫리뷰', '노하우 폭발', '서비스·노하우', '윙 투혼', '롤링파스타', '홈파티',
    '우리은행', '상생금융', '데이비드 리', '고기깡패', '열탄불고기피자', '연돈튀김덮밥'
].forEach(k => { if (!userNewsKw.PR.includes(k)) userNewsKw.PR.unshift(k); });

localStorage.setItem(NEWS_STORAGE_KEY, JSON.stringify(userNewsKw));

let userRadarKw = loadStored(RADAR_STORAGE_KEY, DEFAULT_RADAR_KW);
if (!Array.isArray(userRadarKw.BOOST)) userRadarKw.BOOST = [...(DEFAULT_RADAR_KW.BOOST || [])];
if (!Array.isArray(userRadarKw.STOP)) userRadarKw.STOP = [...(DEFAULT_RADAR_KW.STOP || [])];
['인구소멸', '국민청원', '이연복', '목란', '롤링파스타', '커클랜드', '구독자', '우리은행', '제발회', '데이비드리', '열탄불고기피자', '차액가맹금', '제초용버너', '백마분타'].forEach(bw => {
    if (!userRadarKw.BOOST.includes(bw)) userRadarKw.BOOST.unshift(bw);
});
['la서', '현지', '운영', '굽는다', '식품사업', '직접', '도전', '검증', '공략', '활용'].forEach(sw => {
    if (!userRadarKw.STOP.includes(sw)) userRadarKw.STOP.unshift(sw);
});
localStorage.setItem(RADAR_STORAGE_KEY, JSON.stringify(userRadarKw));

let manualNewsCats = loadStored(MANUAL_NEWS_CAT_KEY, {});
let ignoredDeletedNos = new Set(loadStored(DC_IGNORED_NOS_KEY, []));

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

function formatSubsKo(n) {
    n = Number(n) || 0;
    if (n <= 0) return '-';
    const trim = (v) => v.toFixed(2).replace(/\.?0+$/, '');
    if (n >= 100000000) return trim(n / 100000000) + '억명';
    if (n >= 10000) return trim(n / 10000) + '만명';
    if (n >= 1000) return trim(n / 1000) + '천명';
    return n.toLocaleString() + '명';
}

function getTodayIso() {
    const d = new Date();
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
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
    if (['INPUT', 'TEXTAREA', 'SELECT'].includes(document.activeElement.tagName)) {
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
            if (bodyScanRunning) {
                remainSeconds = 30;
                btn.textContent = `⏱️ 스캔 완료 대기 (${formatRemainTime(remainSeconds)})`;
            } else {
                clearInterval(autoRefreshInterval);
                location.reload();
            }
        } else {
            btn.textContent = `⏱️ 자동갱신 ON (${formatRemainTime(remainSeconds)})`;
        }
    }, 1000);
}

function stopAutoRefreshCountdown() {
    const btn = document.getElementById('autoRefreshBtn');
    if (autoRefreshInterval) { clearInterval(autoRefreshInterval); autoRefreshInterval = null; }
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
// 📺 V33 더본뉴스 — 순차 본문 검증 큐 + 문단 가중치/인용감쇠 확신도 엔진
// =============================================================================
let bodyScanCache = loadStored(BODY_SCAN_CACHE_KEY, {});

function persistBodyScanCache() {
    const entries = Object.entries(bodyScanCache)
        .sort((a, b) => ((b[1] && b[1].scannedAt) || 0) - ((a[1] && a[1].scannedAt) || 0))
        .slice(0, 140);
    bodyScanCache = Object.fromEntries(entries);
    try {
        localStorage.setItem(BODY_SCAN_CACHE_KEY, JSON.stringify(bodyScanCache));
    } catch (e) {
        bodyScanCache = Object.fromEntries(entries.slice(0, 70));
        try { localStorage.setItem(BODY_SCAN_CACHE_KEY, JSON.stringify(bodyScanCache)); } catch (_) {}
    }
}

const TOPIC_META = {
    LEGAL:  { label: '⚖️ 사법·고소·제재', reg: /벌금|과징금|과태료|고소|모욕죄|입틀막|송치|공갈|수사|판결|항소|패소|청구포기|농지법|식품위생법|사법|위반|적발|유출|개인정보|KISA|공정위|국감|법원|경찰서|위생|원산지|식약처|변호사|청원|증거개시|제재/ },
    BIZ:    { label: '📉 실적·가맹',      reg: /적자|영업손실|매출|가맹점|가맹|점주|폐업|폐점|순감|해지|주가|시총|실적|반토막|휘청|수렁|상장|공모가|종토방|보복출점|본업\s*줄|수익화\s*시계|쪼그라든|3강\s*체제|600억\s*증발|성장\s*공식/ },
    GLOBAL: { label: '🌎 해외·신사업',    reg: /미국|LA|美|둘루스|애틀랜타|조지아|한신포차|푸드트럭|태국|방콕|동남아|중국|상하이|청두|해외|글로벌|TBK|우녹스|유럽|샌드박스|크리에이터|파삭|MOU|협약|신사업|양념육|진출|수출|K-?피자|K-?푸드|K-?소스|불고기\s*피자|인구소멸|K-로컬|ESG/ },
    MEDIA:  { label: '📺 방송·언론·쉴드', reg: /최훈민|OSEN|Oh!쎈|흑백요리사|흑백3|안성재|심사위원|유튜브|방송|예능|소유진|김재환|오재나|커뮤니티|백종원\s*까기|음모론|칼럼|피로도|골목식당|장사천재|생중계|라방|트리플스타|억까|묻지마\s*(비방|비난)|무분별\s*비방|이연복|윤남노|목란|티저|예고편/ },
    BRAND:  { label: '🍽️ 브랜드·일반',    reg: /.*/ }
};

const DOMESTIC_MENU_TITLE_RE = /(롤링파스타|빽다방|홍콩반점|역전우동|새마을식당).*(출시|선보|신메뉴|신제품|세트|홈파티|간식|씨앗호떡|계란빵|미니언즈|굿즈)/;

const JS_NEUTRAL_OVERRIDE = [
    [/트리플스타|강승원|재혼|결혼식\s*포착|하객\s*포착/, '연예·하객 가십'],
    [/소유진.*(레미콘|교통사고|차량\s*깔리|창문\s*깨|모자\s*쓰니|다리\s*길이|컵라면|결혼지옥|정오의\s*희망곡|세\s*남매)/, '소유진 단순 연예'],
    [/성시경.*깻잎|백종원\s*클라쓰/, '과거 방송 단신']
];

const JS_BALANCED_GEN = [
    [/왜\s*백종원의\s*과거는|끊임없이\s*소환될까/, '이슈 분석·칼럼'],
    [/티저부터\s*난리난\s*이유|설전이\s*벌어지|반응이\s*엇갈|갑론을박/, '이슈·반응 요약']
];

const JS_EXPLICIT_SHIELD = [
    [/최훈민의\s*심연|백종원을\s*죽이려는\s*사람들/, '최훈민 쉴드 칼럼'],
    [/Oh!쎈\s*이슈|백종원\s*죽을\s*죄|커뮤니티\s*놀이\s*된.*까기|백종원\s*까기.*지겹|조직화된\s*음모론/, 'OSEN·음모론 쉴드'],
    [/억까.*(이제\s*그만|멈춰|박수)|노력하는\s*모습.*박수/, '억까 중단 쉴드'],
    [/묻지마\s*(비방|비난)|무분별\s*(한\s*)?(비방|비난)|비판인가.*인신공격|피해는\s*점주가|정보\s*왜곡.*2차\s*피해|2차\s*피해\s*우려/, '비방 중단 쉴드']
];

const JS_SOFT_SHIELD = [
    [/오너\s*리스크\s*해소|리스크[^.!?]{0,12}완화|과도한\s*마녀사냥|백종원\s*일냈다|반등\s*열쇠\s*될까/, '오너리스크 물타기'],
    [/(적자|영업손실|영업적자|손실)[^.!?]{0,16}(줄었다|줄였다|줄여|축소|개선|원가\s*잡았다)/, '적자 축소 물타기'],
    [/(줄었다|줄였다|줄여|축소|개선)[^.!?]{0,16}(적자|영업손실|영업적자|손실)/, '적자 축소 물타기']
];

const JS_HARD_RISK = [
    [/벌금형|벌금\s*\d|벌금\s*확정|또\s*벌금|과징금|과태료|사법\s*제재|올해\s*제재|식품위생법|농지법\s*위반|생고기\s*상온|상온\s*운반|공갈.*송치|550만원\s*뜯어|소비기한/, '사법제재·벌금·위반'],
    [/쪼그라든\s*외형|적자\s*장기화|폐점\s*비율\s*80%|성장\s*공식\s*흔들|3강\s*체제.*균열|수세\s*몰린\s*빽다방|600억\s*증발|동시\s*폐점|계속되는\s*고난/, '실적·가맹 위기'],
    [/목란.{0,12}홍콩반점.{0,8}평가|목란.{0,8}평가.{0,8}홍콩반점|이연복.{0,12}백종원.{0,12}심사|비꼰\s*댓글|뼈\s*때리는|조롱이\s*쏟아지|얼굴\s*쏙\s*빠진|이번에도\s*사고\s*치나|논란에도\s*돌아온다|논란의\s*백종원|숨어\s*살았다/, '흑백3 조롱·오너리스크'],
    [/홍보보다.*먼저|유통망이\s*먼저|보여주기식|한계\s*뚜렷|실효성\s*의문|가맹점엔\s*['‘]?독['’]?/, '비판·한계 지적'],
    [/믿었는데|떠나가자|다\s*떠나|등\s*돌린|곡소리|비명|외면|눈물/, '점주 이탈·원성'],
    [/가맹점\s*\d+곳\s*줄|매출도?\s*동반\s*하락|가맹.*해지|폐업|폐점|문\s*닫|철수|퇴출|순감소|순감|꺾였다|급감|해지.*급증|가맹점\s*이탈|점주\s*이탈|매출\s*위축|가맹사업.*흔들|본업\s*줄었/, '가맹해지·매출 위축'],
    [/적자\s*수렁|반토막|적자\s*전환|무색|3분기도\s*적자|연속\s*적자.*폭락|주가.*폭락|신저가|국내는.*휘청|부진의\s*수렁|신사업은\s*걸음마|수익화\s*시계/, '실적 악화·수익성 우려'],
    [/유출|침해|해킹|KISA|개인정보|계좌정보|보안\s*논란|수탁사/, '보안·유출 사고'],
    [/무더기\s*고소|수백명\s*고소|강공\s*택한|쪼개기|합의금\s*장사|입틀막|종토방.*고소|변호사\s*일침|청구포기|패소|피고소|모욕죄|증거개시|고소당했다|내\s*글도\s*안\s*보고/, '고소 남발·법적 대응'],
    [/제작발표회.{0,12}불참|제발회.{0,12}불참|공식석상.{0,10}피하|약점\s*잡혔|두\s*시즌\s*연속.{0,10}불참|두\s*사람만\s*빠졌|각오\s*한마디는/, '제발회 불참·회피 논란'],
    [/적절성.{0,12}도마|특혜\s*논란|편중\s*우려|시험대\s*오른|실효성.{0,10}지적|선언적\s*업무협약|명분\s*흔들|엇갈린\s*시선|우리은행.*논란/, '우리은행 MOU 비판'],
    [/차액가맹금|6분기\s*연속\s*적자|제초용\s*버너|상표권\s*(없|미등록|허위)|해외\s*4곳.*철수|전면\s*철수/, '가맹·법규 리스크'],
    [/보복출점|방문\s*취소|배달\s*실험\s*논란|원산지.*위반|꼼수|책임\s*회피|갑질|공정위|국감|불똥|경영\s*부담.*가중|또\s*악재/, '경영 논란·오너리스크']
];

const JS_STANDARD_PR = [
    // V33 보정: 마데핫리뷰를 최상단으로 올려 신메뉴 문구에 가려지는 문제 해결
    [/마데핫리뷰|서비스·노하우\s*폭발|노하우\s*폭발|이게\s*장사야|윙\s*투혼|땀\s*뻘뻘.*초심/, 'LA 라방 찬양 리뷰'],
    [/롤링파스타|홈파티|파브리|씨앗호떡|계란빵|미니언즈|통영\s*굴|통영굴짬뽕|팔도\s*짬뽕|닭갈비\s*볶음짬뽕|신제품|신메뉴|출시|선보|프로모션|할인|특가|이벤트|나눔점|기부|일일\s*배달|라이더/, '신메뉴·이벤트 홍보'],
    [/인구소멸.*살린다|K-로컬\s*ESG|백종원표\s*ESG|435억.*상생|전통시장의\s*기적/, 'ESG·지자체 상생 홍보'],
    [/LA.*푸드트럭|푸드트럭.*(운영|출동|소개|예고|도전|라이브)|불고기피자.*판매|피자\s*굽는다|K-?피자.*(경쟁력|실험)|TBK\s*소스.*알리기|빽보이피자.*푸드트럭|LA서\s*통할까|피자로\s*미국\s*간다|빽보이\s*가능성|LA가\s*들썩|빽보이피자.*통할까|LA.*뒷모습|Ready\s*for\s*tomorrow|내일\s*준비됐나.*LA|본업\s*열중/, 'LA 피자·푸드트럭 홍보'],
    [/샌드박스|크리에이터.*(협업|IP|식품|손잡|힘|앞세워|승부수)|파삭|원맨쇼.*벗어날까|먹거리.*크리에이터/, '샌드박스·크리에이터 홍보'],
    [/태국.*(마트|양념육|통할까|식탁|공략|판매)|방콕\s*직접|CP그룹|양념육\s*4종|동남아\s*(유통|공략)|소스\s*해외사업|K-소스로\s*돌파구|세일즈맨.*백종원/, '해외 소스·신사업 홍보'],
    [/흑백요리사3?.*(출격|공개\s*확정|1월\s*5일|팀전\s*예고|식당\s*대결|식당\s*대항전|식당\s*계급|재출격|라인업|녹화\s*완료|화려한\s*귀환)|드디어\s*이연복/, '흑백요리사3 홍보'],
    [/중국.*매장.*확대|상하이|하루\s*1000잔|불티|中\s*진출|영토\s*확장|출점\s*가속|연착륙/, '중국 빽다방 홍보'],
    [/우녹스|이탈리아\s*오븐|맛\s*표준화|파트너십|맞손|업무협약|MOU|협약|협력|공동\s*개발|데이터화|탑재/, '해외·신사업 홍보']
];

const BODY_INDIRECT_RISK_RE = /여론이.{0,14}(회복하지|싸늘|냉랭|악화|돌아서)|보단\s*셰프에\s*집중|사업장\s*관련\s*구설|구설에\s*올랐|법적\s*처분|신뢰\s*문제에?\s*타격|논란을\s*피하기\s*위한|다소\s*비우호적|조롱이\s*쏟아지|자격을\s*놓고\s*설전|비꼰\s*것이다|두\s*사람의\s*모습을\s*볼\s*수\s*없었|지상파\s*예능\s*등에는\s*나오지|다른\s*빈티지의?\s*와인/;
const BODY_LAUDATORY_PR_RE = /현장을\s*진두지휘|높은\s*관심을\s*보였|넉넉한\s*인심|푸짐한\s*인심|변함없는\s*팬\s*서비스|팬\s*서비스를\s*이어|반응도?\s*뜨거웠|응원의?\s*메시지|웃음을\s*자아냈|노련한\s*장사\s*수완|훈훈하게\s*물들|사업가다운\s*면모|긍정적인\s*반응을\s*얻|기대감을\s*표현|두\s*마리\s*토끼|이미지\s*회복\s*기회/;
const BODY_QUOTE_REFUTE_RE = /한\s*언론사\s*기사는|찾는\s*듯하다|라고\s*암시|암시하는\s*것|가능성은\s*높아\s*보이지\s*않|설득력이?\s*(떨어|없)|경쟁자는\s*아무래도\s*떠올리기\s*힘들|주장에\s*대해|라고\s*반박|비판적\s*시각/;
const BODY_CRITIQUE_GEN_RE = /파묘\s*문화|유명인\s*죽이기|신화의?\s*해체|여론의?\s*메커니즘|군중의?\s*(집단|책임|심리)|자기\s*성찰|현상은\s*왜|설전이\s*벌어지|반론이\s*맞섰|의견을\s*냈다|갑론을박|과연\s*다른\s*사람일까/;

function getNewsKey(title, press) {
    const pClean = String(press || '').replace(/[^가-힣a-zA-Z0-9]/g, '').slice(0, 10);
    const tClean = String(title || '').replace(/[^가-힣a-zA-Z0-9]/g, '').slice(0, 26);
    return `${pClean}::${tClean}`;
}

function isSoyujinGossipItem(item) {
    const t = String(item.pure_title || item.title || '');
    return /소유진/.test(t) && JS_NEUTRAL_OVERRIDE.some(([reg]) => reg.test(t));
}

function detectNewsTopic(title, snippet, press) {
    const t = String(title || '');
    if (DOMESTIC_MENU_TITLE_RE.test(t)) return 'BRAND';
    for (const code of ['LEGAL', 'BIZ', 'MEDIA', 'GLOBAL']) {
        if (TOPIC_META[code].reg.test(t)) return code;
    }
    const sub = `${snippet || ''} ${press || ''}`;
    for (const code of ['LEGAL', 'BIZ', 'GLOBAL', 'MEDIA']) {
        if (TOPIC_META[code].reg.test(sub)) return code;
    }
    return 'BRAND';
}

function scoreTitleAndSnippet(rawTitle, snippet, press, useSnippet) {
    const scores = { RISK: 0, SHIELD: 0, PR: 0, GEN: 0 };
    const tReasons = { RISK: [], SHIELD: [], PR: [], GEN: [] };
    const sReasons = { RISK: [], SHIELD: [], PR: [], GEN: [] };
    const sn = useSnippet ? (snippet || '') : '';
    const titleSafe = rawTitle.replace(/이탈리아/g, '이태리');
    const snipSafe = sn.replace(/이탈리아/g, '이태리');
    let hasNeutralOverride = false;

    const add = (cat, pts, r, isTitle = true) => {
        scores[cat] += pts;
        const bag = isTitle ? tReasons[cat] : sReasons[cat];
        if (r && !bag.includes(r)) bag.push(r);
    };

    for (const [reg, r] of JS_NEUTRAL_OVERRIDE) {
        if (reg.test(rawTitle)) { add('GEN', 76, r, true); hasNeutralOverride = true; break; }
    }
    for (const [reg, r] of JS_BALANCED_GEN) {
        if (reg.test(rawTitle)) add('GEN', 44, r, true);
        else if (sn && reg.test(sn)) add('GEN', 22, r, false);
    }
    for (const [reg, r] of JS_EXPLICIT_SHIELD) {
        if (reg.test(rawTitle)) add('SHIELD', 82, r, true);
        else if (sn && reg.test(sn)) add('SHIELD', 60, r, false);
    }
    for (const [reg, r] of JS_SOFT_SHIELD) {
        if (reg.test(rawTitle)) add('SHIELD', 56, r, true);
        else if (sn && reg.test(sn)) add('SHIELD', 38, r, false);
    }

    let rT = 0, rS = 0;
    for (const [reg, r] of JS_HARD_RISK) {
        if (reg.test(rawTitle)) { add('RISK', rT === 0 ? 60 : 16, r, true); rT++; }
        else if (sn && reg.test(sn)) { add('RISK', rS === 0 ? 28 : 9, r, false); rS++; }
    }
    if (BODY_INDIRECT_RISK_RE.test(rawTitle)) add('RISK', 32, '우회·부정 뉘앙스', true);
    else if (sn && BODY_INDIRECT_RISK_RE.test(sn)) add('RISK', 18, '우회·부정 뉘앙스', false);

    let pT = 0, pS = 0;
    for (const [reg, r] of JS_STANDARD_PR) {
        if (reg.test(rawTitle)) { add('PR', pT === 0 ? 52 : 14, r, true); pT++; }
        else if (sn && reg.test(sn)) { add('PR', pS === 0 ? 24 : 8, r, false); pS++; }
    }

    const sKwT = (userNewsKw.SHIELD || []).filter(w => !REPORTER_SHIELD_NAMES.has(w) && rawTitle.includes(w));
    const sKwS = sn ? (userNewsKw.SHIELD || []).filter(w => !REPORTER_SHIELD_NAMES.has(w) && !sKwT.includes(w) && sn.includes(w)) : [];
    if (sKwT.length) add('SHIELD', 46 + Math.min(18, (sKwT.length - 1) * 9), sKwT[0], true);
    if (sKwS.length) add('SHIELD', 24 + Math.min(10, (sKwS.length - 1) * 5), sKwS[0], false);

    const rKwT = (userNewsKw.RISK || []).filter(w => titleSafe.includes(w));
    const rKwS = sn ? (userNewsKw.RISK || []).filter(w => !rKwT.includes(w) && snipSafe.includes(w)) : [];
    if (rKwT.length) add('RISK', (rT ? 10 : 24) + Math.min(16, (rKwT.length - 1) * 7), rKwT[0], true);
    if (rKwS.length) add('RISK', (rS ? 6 : 12) + Math.min(10, (rKwS.length - 1) * 4), rKwS[0], false);

    const pKwT = (userNewsKw.PR || []).filter(w => rawTitle.includes(w));
    const pKwS = sn ? (userNewsKw.PR || []).filter(w => !pKwT.includes(w) && sn.includes(w)) : [];
    if (pKwT.length) add('PR', (pT ? 8 : 22) + Math.min(14, (pKwT.length - 1) * 6), pKwT[0], true);
    if (pKwS.length) add('PR', (pS ? 4 : 10) + Math.min(8, (pKwS.length - 1) * 4), pKwS[0], false);

    // V34 보정: 제목에 명확한 리스크 룰이 적중했으면 단순 소재 단어(상생·협약·흑백3) PR 점수 감쇠
    if (rT >= 1 && scores.RISK >= 55 && scores.PR > 0) {
        scores.PR = Math.round(scores.PR * 0.35);
    }

    // 제목 근거를 리드문 근거보다 항상 우선 표기
    const reasons = {};
    ['RISK', 'SHIELD', 'PR', 'GEN'].forEach(c => {
        reasons[c] = [...tReasons[c], ...sReasons[c].filter(r => !tReasons[c].includes(r))];
    });
    return { scores, reasons, hasNeutralOverride };
}

function analyzeArticleBodyParagraphs(paragraphs, reporter) {
    const scores = { RISK: 0, SHIELD: 0, PR: 0, GEN: 0 };
    const reasons = { RISK: [], SHIELD: [], PR: [], GEN: [] };
    const notes = [];
    const ruleHits = {};
    const kwSeen = { RISK: new Set(), SHIELD: new Set(), PR: new Set() };
    const n = paragraphs.length;
    let inTailBoilerplate = false;
    let tailDampened = false;
    let quoteDampened = false;

    const addRule = (cat, key, basePts, mult, reason) => {
        const cnt = ruleHits[key] || 0;
        if (cnt >= 3) return;
        const decay = cnt === 0 ? 1.0 : (cnt === 1 ? 0.45 : 0.2);
        const pts = basePts * decay * mult;
        if (pts < 0.8) return;
        ruleHits[key] = cnt + 1;
        scores[cat] += pts;
        if (reason && !reasons[cat].includes(reason)) reasons[cat].push(reason);
    };

    const fullBody = paragraphs.join(' ');
    const isRefutationArticle = BODY_QUOTE_REFUTE_RE.test(fullBody);

    paragraphs.forEach((rawP, idx) => {
        const p = String(rawP || '').trim();
        if (p.length < 18) return;
        const pSafe = p.replace(/이탈리아/g, '이태리');

        if (!inTailBoilerplate && idx >= Math.max(2, Math.floor(n * 0.55))) {
            if (/^(한편|이\s*밖에|백종원은\s*1966년생)/.test(p) || /결혼해\s*슬하에|1남\s*2녀|연상의\s*사업가/.test(p)) {
                inTailBoilerplate = true;
            }
        }

        let posW = idx < 2 ? 1.2 : 1.0;
        if (inTailBoilerplate) {
            posW = 0.2;
            tailDampened = true;
        }

        const isQuotePara = BODY_QUOTE_REFUTE_RE.test(p) || /\([^)]*(최훈민|심연|매일신문)[^)]*\)/.test(p);
        const shieldMult = (isQuotePara || isRefutationArticle) ? posW * 0.15 : posW;
        if (isQuotePara) {
            quoteDampened = true;
            addRule('GEN', 'body_quote_refute', 24, 1.0, '인용·반박 비평');
        }
        if (BODY_CRITIQUE_GEN_RE.test(p)) addRule('GEN', 'body_critique_gen', 22, posW, '이슈·문화 비평');
        JS_BALANCED_GEN.forEach(([reg, r], i) => { if (reg.test(p)) addRule('GEN', `bg_${i}`, 22, posW, r); });
        JS_EXPLICIT_SHIELD.forEach(([reg, r], i) => { if (reg.test(p)) addRule('SHIELD', `es_${i}`, 46, shieldMult, r); });
        JS_SOFT_SHIELD.forEach(([reg, r], i) => { if (reg.test(p)) addRule('SHIELD', `ss_${i}`, 30, shieldMult, r); });
        JS_HARD_RISK.forEach(([reg, r], i) => { if (reg.test(p)) addRule('RISK', `hr_${i}`, 32, posW, r); });
        if (BODY_INDIRECT_RISK_RE.test(p)) addRule('RISK', 'body_ind_risk', 22, posW, '우회·부정 뉘앙스');
        JS_STANDARD_PR.forEach(([reg, r], i) => { if (reg.test(p)) addRule('PR', `sp_${i}`, 28, posW, r); });
        if (BODY_LAUDATORY_PR_RE.test(p)) addRule('PR', 'body_laud_pr', 24, posW, '우호·찬양 서술');

        (userNewsKw.SHIELD || []).forEach(w => {
            if (!REPORTER_SHIELD_NAMES.has(w) && !kwSeen.SHIELD.has(w) && p.includes(w) && kwSeen.SHIELD.size < 4) {
                kwSeen.SHIELD.add(w);
                scores.SHIELD += 12 * shieldMult;
                if (!reasons.SHIELD.includes(w)) reasons.SHIELD.push(w);
            }
        });
        (userNewsKw.RISK || []).forEach(w => {
            if (!kwSeen.RISK.has(w) && pSafe.includes(w) && kwSeen.RISK.size < 5) {
                kwSeen.RISK.add(w);
                scores.RISK += 6 * posW;
                if (!reasons.RISK.includes(w)) reasons.RISK.push(w);
            }
        });
        (userNewsKw.PR || []).forEach(w => {
            if (!kwSeen.PR.has(w) && p.includes(w) && kwSeen.PR.size < 5) {
                kwSeen.PR.add(w);
                scores.PR += 5 * posW;
                if (!reasons.PR.includes(w)) reasons.PR.push(w);
            }
        });
    });

    const repStr = String(reporter || '');
    if (scores.SHIELD >= 15 && !isRefutationArticle && Array.from(REPORTER_SHIELD_NAMES).some(rName => repStr.includes(rName))) {
        scores.SHIELD += 14;
        reasons.SHIELD.push('감시 기자명 가점');
    }

    if (tailDampened) notes.push('하단 배경·프로필 꼬리표 0.2x 감쇠');
    if (quoteDampened) notes.push('인용·반박 문맥 쉴드 0.15x 감쇠');

    return {
        scores: {
            RISK: Math.round(scores.RISK),
            SHIELD: Math.round(scores.SHIELD),
            PR: Math.round(scores.PR),
            GEN: Math.round(scores.GEN)
        },
        reasons,
        notes
    };
}

function commitBodyScanResult(item, data) {
    const key = getNewsKey(item.pure_title || item.title || '', item.press || '');
    if (data && data.ok && Array.isArray(data.paragraphs) && data.paragraphs.length) {
        const bodyRes = analyzeArticleBodyParagraphs(data.paragraphs, data.reporter || '');
        bodyScanCache[key] = {
            ok: true,
            engine: data.engine || '',
            reporter: data.reporter || '',
            cleanTitle: data.title || '',
            resolvedUrl: data.resolved_url || '',
            leadSnippet: data.lead_snippet || '',
            paraCount: data.paragraphs.length,
            bodyScores: bodyRes.scores,
            bodyReasons: bodyRes.reasons,
            notes: bodyRes.notes,
            scannedAt: Date.now()
        };
    } else {
        bodyScanCache[key] = {
            ok: false,
            error: (data && data.error) || '본문 추출 실패',
            scannedAt: Date.now()
        };
    }
    persistBodyScanCache();
}

function classifyNewsItem(item) {
    const rawTitle = item.pure_title || item.title || '';
    const snippet = item.snippet || '';
    const press = item.press || '';
    const key = getNewsKey(rawTitle, press);
    const cached = bodyScanCache[key] || null;
    const effectiveSnippet = snippet || (cached && cached.ok && cached.leadSnippet ? cached.leadSnippet : '');
    const topic = detectNewsTopic(rawTitle, effectiveSnippet, press);

    const manualCat = manualNewsCats[key];
    if (manualCat) {
        const mLabels = { RISK: '🚨 수동: 리스크', SHIELD: '🎭 수동: 쉴드감시', PR: '🎺 수동: 언플', GEN: '📰 수동: 중립' };
        return {
            cat: manualCat, label: mLabels[manualCat] || '📰 수동', isManual: true,
            key, topic, conf: 100, isMixed: false,
            scanState: cached ? (cached.ok ? 'DONE' : 'FAIL') : 'NONE',
            effectiveSnippet, scores: { RISK: 0, SHIELD: 0, PR: 0, GEN: 0 },
            bodyScores: cached && cached.ok ? cached.bodyScores : null,
            notes: cached && cached.ok ? (cached.notes || []) : []
        };
    }

    let scores, reasons, scanState = 'NONE', notes = [], bodyScores = null;

    if (cached && cached.ok && cached.bodyScores) {
        scanState = 'DONE';
        bodyScores = cached.bodyScores;
        notes = cached.notes || [];
        const tOnly = scoreTitleAndSnippet(rawTitle, '', press, false);
        const genTitleMult = tOnly.hasNeutralOverride ? 0.85 : 0.65;
        scores = {
            RISK: Math.round(tOnly.scores.RISK * 0.45 + bodyScores.RISK),
            SHIELD: Math.round(tOnly.scores.SHIELD * 0.55 + bodyScores.SHIELD),
            PR: Math.round(tOnly.scores.PR * 0.45 + bodyScores.PR),
            GEN: Math.round(tOnly.scores.GEN * genTitleMult + bodyScores.GEN)
        };
        reasons = {
            RISK: [...tOnly.reasons.RISK, ...(cached.bodyReasons.RISK || [])],
            SHIELD: [...tOnly.reasons.SHIELD, ...(cached.bodyReasons.SHIELD || [])],
            PR: [...tOnly.reasons.PR, ...(cached.bodyReasons.PR || [])],
            GEN: [...tOnly.reasons.GEN, ...(cached.bodyReasons.GEN || [])]
        };
    } else {
        scanState = (cached && !cached.ok) ? 'FAIL' : 'NONE';
        const tsRes = scoreTitleAndSnippet(rawTitle, snippet, press, true);
        scores = tsRes.scores;
        reasons = tsRes.reasons;
    }

    const totalScore = scores.RISK + scores.SHIELD + scores.PR + scores.GEN;
    let cat = 'GEN', conf = scanState === 'DONE' ? 84 : (snippet ? 78 : 66), isMixed = false;

    if (totalScore > 0) {
        const ordered = ['SHIELD', 'RISK', 'PR', 'GEN'].sort((a, b) => scores[b] - scores[a]);
        cat = ordered[0];
        const win = scores[ordered[0]], runner = scores[ordered[1]];
        if (runner === 0) {
            const strength = Math.min(1, win / (scanState === 'DONE' ? 75 : 65));
            conf = scanState === 'DONE' ? Math.round(78 + strength * 19) : Math.round(68 + strength * 20);
        } else {
            const marginRatio = (win - runner) / totalScore;
            conf = Math.max(50, Math.min(scanState === 'DONE' ? 95 : 86, Math.round(50 + marginRatio * 48)));
            if (runner >= 18 && (runner / totalScore) >= 0.2 && conf < 75) isMixed = true;
        }
    }

    const prefixMap = { RISK: '🚨 리스크', SHIELD: '🎭 쉴드', PR: '🎺 언플', GEN: '📰 중립' };
    const topReason = reasons[cat][0] || (cat === 'GEN' ? '단신' : '');
    const label = topReason ? `${prefixMap[cat]} (${topReason})` : '📰 중립·단신';

    return { cat, label, isManual: false, key, topic, conf, isMixed, scanState, effectiveSnippet, scores, bodyScores, notes };
}

function buildSourcePillHtml(sources) {
    const arr = Array.isArray(sources) ? sources : [];
    if (!arr.length) return '';
    if (arr.length >= 2) return `<span class="src-pill src-cross" title="다중 소스 교차검증됨">${arr.join('+')} 교차</span>`;
    if (arr.includes('N')) return `<span class="src-pill src-n" title="NCP NAVER API 수집">N</span>`;
    return `<span class="src-pill src-ext" title="구글/빙 RSS 수집">${arr.join('')}</span>`;
}

function buildConfidencePillHtml(res) {
    if (res.isManual) return `<span class="conf-pill conf-manual" title="사용자가 직접 판정을 확정했습니다.">100% 확정</span>`;
    const sc = res.scores || { RISK: 0, SHIELD: 0, PR: 0, GEN: 0 };
    const modeTxt = res.scanState === 'DONE' ? '본문 반영' : (res.scanState === 'FAIL' ? '본문차단·제목추정' : '제목·리드문 추정');
    const noteTxt = res.notes && res.notes.length ? ` | ${res.notes.join(', ')}` : '';
    const tip = `[${modeTxt}] 확신도 ${res.conf}% · 리스크 ${sc.RISK} / 쉴드 ${sc.SHIELD} / 언플 ${sc.PR} / 중립 ${sc.GEN}${noteTxt}`;

    if (res.scanState === 'FAIL') return `<span class="conf-pill conf-fail" title="${escHtml(tip)}">차단·${res.conf}%</span>`;
    if (res.isMixed || res.conf < 75) {
        const tag = res.scanState === 'DONE' ? '📄 ' : '제목 ';
        return `<span class="conf-pill conf-low" title="${escHtml(tip)}">${tag}${res.conf}% ${res.isMixed ? '⚠️혼재' : '⚠️확인'}</span>`;
    }
    if (res.scanState !== 'DONE') return `<span class="conf-pill conf-title-est" title="${escHtml(tip)}">제목 ${res.conf}%</span>`;
    return `<span class="conf-pill ${res.conf >= 85 ? 'conf-high' : 'conf-mid'}" title="${escHtml(tip)}">📄 ${res.conf}%</span>`;
}

function buildNewsRowHtml(item, res, compact = false) {
    const badgeMap = { RISK: 'b-risk', SHIELD: 'b-purple', PR: 'b-pr', GEN: 'b-gen' };
    const cardMap = { RISK: 'news-card-risk', SHIELD: 'news-card-shield', PR: 'news-card-pr', GEN: 'news-card-gen' };
    const safeKey = escJsAttr(res.key);
    const topicLabel = TOPIC_META[res.topic] ? TOPIC_META[res.topic].label : '🍽️ 일반';
    const resetBtn = res.isManual ? `<button class="btn btn-cyan" style="padding:1px 6px; font-size:0.71em;" onclick="restoreAutoNewsCat('${safeKey}')">↺</button>` : '';
    const isScanningNow = currentScanningKey && currentScanningKey === res.key;
    const snipTxt = res.effectiveSnippet || '';
    const snipHtml = snipTxt ? `<div class="news-snippet">${!item.snippet && res.scanState === 'DONE' ? '<span style="color:var(--cyan); font-weight:700;">[본문발췌] </span>' : ''}${escHtml(snipTxt)}</div>` : '';

    return `
    <li class="feed-row ${cardMap[res.cat] || 'news-card-gen'} ${activeReaderIdx === item._idx ? 'reading-active' : ''} ${isScanningNow ? 'scanning-active' : ''}" id="news-row-${item._idx}">
        <div class="meta-row">
            <div style="display:flex; align-items:center; gap:5px; flex-wrap:wrap;">
                ${buildSourcePillHtml(item.sources)}
                <span class="badge b-topic">${topicLabel}</span>
                <span class="badge ${badgeMap[res.cat] || 'b-gen'}" style="cursor:pointer;" title="클릭하여 이 기사만 수동 변경" onclick="cycleNewsManualCat('${safeKey}', '${res.cat}')">${escHtml(res.label)}</span>
                ${isScanningNow ? '<span class="badge b-green">🔍 분석중...</span>' : buildConfidencePillHtml(res)}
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

function getEligibleNewsForScan() {
    const hideSoyu = !!(document.getElementById('chkHideSoyujin') && document.getElementById('chkHideSoyujin').checked);
    return NEWS_ITEMS.filter(item => {
        const raw = item.pure_title || item.title || '';
        if (!raw || raw.includes('뉴스 로딩 실패')) return false;
        if (userNewsKw.SPAM.some(sp => raw.includes(sp))) return false;
        if (hideSoyu && isSoyujinGossipItem(item)) return false;
        return true;
    });
}

function updateBodyScanBarUI(customStatusText = null) {
    const eligible = getEligibleNewsForScan();
    let doneCnt = 0, failCnt = 0;
    eligible.forEach(it => {
        const c = bodyScanCache[getNewsKey(it.pure_title || it.title || '', it.press || '')];
        if (c && c.ok) doneCnt++;
        else if (c && !c.ok) failCnt++;
    });
    const total = eligible.length;
    const processed = doneCnt + failCnt;
    const pct = total ? Math.round((processed / total) * 100) : 0;

    const badge = document.getElementById('bodyScanCountBadge');
    const fill = document.getElementById('bodyScanProgressFill');
    const btn = document.getElementById('btnStartBodyScan');
    const st = document.getElementById('bodyScanStatusText');
    if (badge) {
        badge.className = `badge ${doneCnt === total && total > 0 ? 'b-green' : (bodyScanRunning ? 'b-pr' : 'b-gen')}`;
        badge.textContent = `📄 본문 ${doneCnt}/${total}${failCnt ? ` (차단 ${failCnt})` : ''}`;
    }
    if (fill) fill.style.width = pct + '%';
    if (btn) {
        btn.className = `btn ${bodyScanRunning ? 'btn-red' : 'btn-cyan'}`;
        btn.textContent = bodyScanRunning
            ? '⏸️ 순차 분석 중지'
            : (processed > 0 && processed < total ? `▶️ 남은 ${total - processed}건 이어서 분석` : '🔬 본문 순차 분석 시작');
    }
    if (st && customStatusText !== null) st.textContent = customStatusText;
}

function sleepScanDelay(ms) {
    return new Promise(resolve => {
        const end = Date.now() + ms;
        const tick = () => {
            if (bodyScanAbort || Date.now() >= end) return resolve();
            setTimeout(tick, 120);
        };
        tick();
    });
}

function toggleBodyScanQueue() {
    if (bodyScanRunning) {
        bodyScanAbort = true;
        updateBodyScanBarUI('⏸️ 일시정지 요청됨 · 현재 기사 처리 후 멈춥니다.');
    } else {
        runBodyScanQueue();
    }
}

async function runBodyScanQueue() {
    if (window.location.protocol === 'file:') {
        alert('로컬 HTML(file://)에서는 본문 API를 호출할 수 없습니다. 배포된 서버에서 실행해 주세요.');
        return;
    }
    const mode = (document.getElementById('scanModeSelect') || {}).value || 'UNSCANNED';
    const eligible = getEligibleNewsForScan();
    let targets = [];

    if (mode === 'ALL_RESCAN') {
        targets = [...eligible];
    } else if (mode === 'PRIORITY') {
        const unscanned = eligible.filter(it => !bodyScanCache[getNewsKey(it.pure_title || it.title || '', it.press || '')]);
        const priorityScore = (it) => {
            const r = classifyNewsItem(it);
            let s = 0;
            if (!it.snippet) s += 30;
            if (r.isMixed || r.conf < 75) s += 25;
            return s;
        };
        targets = unscanned.sort((a, b) => priorityScore(b) - priorityScore(a));
    } else {
        targets = eligible.filter(it => !bodyScanCache[getNewsKey(it.pure_title || it.title || '', it.press || '')]);
    }

    if (!targets.length) {
        updateBodyScanBarUI('✅ 모든 기사의 본문 분석이 이미 캐시에 저장되어 있습니다. (재분석하려면 모드를 변경하세요)');
        return;
    }

    bodyScanRunning = true;
    bodyScanAbort = false;
    let okRun = 0, failRun = 0, consecutiveNetErr = 0;

    for (let i = 0; i < targets.length; i++) {
        if (bodyScanAbort) break;
        const item = targets[i];
        const key = getNewsKey(item.pure_title || item.title || '', item.press || '');
        currentScanningKey = key;
        renderAllNewsViews();
        updateBodyScanBarUI(`🔍 [${i + 1}/${targets.length}] ${item.press} · ${item.title} 읽는 중...`);

        try {
            const url = `${window.location.pathname}?action=read&url=${encodeURIComponent(item.read_url || item.link)}&title=${encodeURIComponent(item.pure_title || item.title)}`;
            const res = await fetch(url);
            if (!res.ok) throw new Error(`HTTP ${res.status}`);
            const data = await res.json();
            consecutiveNetErr = 0;
            articleReaderCache['news_' + item._idx] = data;
            commitBodyScanResult(item, data);
            if (data && data.ok) okRun++;
            else failRun++;
            if (activeReaderIdx === item._idx) renderReaderPanel(item, data, true);
        } catch (e) {
            consecutiveNetErr++;
            failRun++;
            if (consecutiveNetErr >= 3) {
                bodyScanAbort = true;
                currentScanningKey = '';
                bodyScanRunning = false;
                renderAllNewsViews();
                updateBodyScanBarUI(`⚠️ 연속 네트워크 오류(${e.message})로 안전하게 일시정지되었습니다. 잠시 후 이어서 눌러주세요.`);
                return;
            }
        }

        renderAllNewsViews();
        if (i < targets.length - 1 && !bodyScanAbort) {
            const delayMs = Math.max(500, parseInt((document.getElementById('scanDelaySelect') || {}).value || '1800', 10));
            updateBodyScanBarUI(`⏳ [${i + 1}/${targets.length}] 완료 (성공 ${okRun} · 차단 ${failRun}) · ${(delayMs / 1000).toFixed(1)}초 대기 후 다음 기사 확인...`);
            await sleepScanDelay(delayMs);
        }
    }

    const wasAborted = bodyScanAbort;
    bodyScanRunning = false;
    bodyScanAbort = false;
    currentScanningKey = '';
    renderAllNewsViews();
    updateBodyScanBarUI(
        wasAborted
            ? `⏸️ 중지됨 · 이번 회차 성공 ${okRun}건 / 차단 ${failRun}건 저장 완료 (이어서 가능)`
            : `✅ 순차 본문 분석 완료 · 성공 ${okRun}건 / 차단 ${failRun}건 (새로고침해도 유지됩니다)`
    );
}

function clearBodyScanCache() {
    if (bodyScanRunning) { bodyScanAbort = true; bodyScanRunning = false; currentScanningKey = ''; }
    bodyScanCache = {};
    localStorage.removeItem(BODY_SCAN_CACHE_KEY);
    const chk = document.getElementById('chkVerifiedOnly');
    if (chk) chk.checked = false;
    renderAllNewsViews();
    updateBodyScanBarUI('🗑️ 본문 분석 캐시를 초기화했습니다. 다시 시작하면 1건씩 새로 검증합니다.');
}

function renderAllNewsViews() {
    const qLow = activeKeywordFilter.toLowerCase();
    const verifiedOnly = !!(document.getElementById('chkVerifiedOnly') && document.getElementById('chkVerifiedOnly').checked);
    const hideSoyu = !!(document.getElementById('chkHideSoyujin') && document.getElementById('chkHideSoyujin').checked);

    const baseList = [];
    const counts = { ALL: 0, RISK: 0, SHIELD: 0, PR: 0, GEN: 0, LOWCONF: 0 };
    const topicCounts = { ALL: 0, LEGAL: 0, BIZ: 0, GLOBAL: 0, MEDIA: 0, BRAND: 0 };

    NEWS_ITEMS.forEach(item => {
        const raw = item.pure_title || item.title || '', press = item.press || '';
        if (userNewsKw.SPAM.some(sp => raw.includes(sp))) return;
        if (hideSoyu && isSoyujinGossipItem(item)) return;
        const res = classifyNewsItem(item);
        if (verifiedOnly && res.scanState !== 'DONE' && !res.isManual) return;
        const snip = res.effectiveSnippet || '';
        if (qLow && !raw.toLowerCase().includes(qLow) && !snip.toLowerCase().includes(qLow) && !press.toLowerCase().includes(qLow)) return;

        counts.ALL++;
        counts[res.cat]++;
        if (!res.isManual && (res.conf < 75 || res.isMixed)) counts.LOWCONF++;
        topicCounts.ALL++;
        topicCounts[res.topic]++;
        baseList.push({ item, res });
    });

    const totalAll = counts.ALL || 1;
    let riskPct = counts.ALL ? Math.round((counts.RISK / totalAll) * 100) : 0;
    let shieldPct = counts.ALL ? Math.round((counts.SHIELD / totalAll) * 100) : 0;
    let prPct = counts.ALL ? Math.round((counts.PR / totalAll) * 100) : 0;
    let genPct = counts.ALL ? Math.max(0, 100 - riskPct - shieldPct - prPct) : 0;
    if (counts.ALL && counts.GEN === 0 && (riskPct + shieldPct + prPct) !== 100) {
        prPct = Math.max(0, 100 - riskPct - shieldPct);
        genPct = 0;
    }

    document.getElementById('navNewsCount').textContent = counts.ALL;
    document.getElementById('kpiNewsTotal').textContent = `${counts.ALL}건${verifiedOnly ? ' (본문완료)' : ` (중립 ${genPct}%)`}`;
    document.getElementById('kpiRiskPct').innerHTML = `<span style="color:var(--red)">${riskPct}%</span> <span style="font-size:0.55em; color:var(--muted)">vs</span> <span style="color:var(--amber)">${shieldPct + prPct}%</span>`;
    const setW = (id, pct) => { const el = document.getElementById(id); if (el) el.style.width = pct + '%'; };
    setW('kpiRiskBar', riskPct); setW('kpiShieldBar', shieldPct); setW('kpiPrBar', prPct); setW('kpiGenBar', genPct);
    setW('newsRiskBar', riskPct); setW('newsShieldBar', shieldPct); setW('newsPrBar', prPct); setW('newsGenBar', genPct);

    document.getElementById('ratioRiskText').textContent = `🚨 팩트·리스크 ${riskPct}% (${counts.RISK}건)`;
    document.getElementById('ratioShieldText').textContent = `🎭 쉴드·물타기 ${shieldPct}% (${counts.SHIELD}건)`;
    document.getElementById('ratioPrText').textContent = `🎺 홍보·언플 ${prPct}% (${counts.PR}건)`;
    document.getElementById('ratioGenText').textContent = `📰 중립·단신 ${genPct}% (${counts.GEN}건)`;

    const topicLabels = {
        ALL: `전체 토픽 (${topicCounts.ALL})`, LEGAL: `⚖️ 사법·고소 (${topicCounts.LEGAL})`,
        BIZ: `📉 실적·가맹 (${topicCounts.BIZ})`, GLOBAL: `🌎 해외·신사업 (${topicCounts.GLOBAL})`,
        MEDIA: `📺 방송·쉴드 (${topicCounts.MEDIA})`, BRAND: `🍽️ 일반 (${topicCounts.BRAND})`
    };
    document.querySelectorAll('#newsTopicTabs .tab-pill').forEach(btn => {
        const t = btn.getAttribute('data-topic');
        if (topicLabels[t]) btn.textContent = topicLabels[t];
    });

    const stanceLabels = {
        ALL: `모든 논조 (${counts.ALL})`, RISK: `🚨 리스크 (${counts.RISK})`,
        SHIELD: `🎭 쉴드 (${counts.SHIELD})`, PR: `🎺 언플 (${counts.PR})`,
        GEN: `📰 중립 (${counts.GEN})`, LOWCONF: `⚠️ 혼재·저확신 (${counts.LOWCONF})`
    };
    document.querySelectorAll('#newsStanceTabs .tab-pill').forEach(btn => {
        const s = btn.getAttribute('data-stance');
        if (stanceLabels[s]) btn.textContent = stanceLabels[s];
    });

    const emptyMsg = verifiedOnly
        ? "<li class='feed-row' style='color:var(--cyan); padding:22px; text-align:center;'>아직 본문 분석 완료된 기사가 없습니다.<br>상단 <b>[🔬 본문 순차 분석 시작]</b>을 누르면 검증된 기사부터 하나씩 추가됩니다.</li>"
        : "<li class='feed-row' style='color:var(--muted);'>해당 조건에 맞는 기사가 없습니다.</li>";

    document.getElementById('overviewNewsList').innerHTML = baseList.slice(0, 14).map(x => buildNewsRowHtml(x.item, x.res, true)).join('') || emptyMsg;

    const deskFiltered = baseList.filter(x => {
        const topicOk = (activeNewsTopic === 'ALL' || x.res.topic === activeNewsTopic);
        const stanceOk = (activeNewsStance === 'ALL')
            || (activeNewsStance === 'LOWCONF' ? (!x.res.isManual && (x.res.conf < 75 || x.res.isMixed)) : x.res.cat === activeNewsStance);
        return topicOk && stanceOk;
    });
    document.getElementById('deskCountBadge').textContent = `${deskFiltered.length}건${verifiedOnly ? ' · 본문완료' : ''}`;
    document.getElementById('newsDeskList').innerHTML = deskFiltered.map(x => buildNewsRowHtml(x.item, x.res, false)).join('') || emptyMsg;

    const topicOnly = baseList.filter(x => activeNewsTopic === 'ALL' || x.res.topic === activeNewsTopic);
    const riskRows = topicOnly.filter(x => x.res.cat === 'RISK');
    const incGen = document.getElementById('chkIncludeGenInRight').checked;
    const rightRows = topicOnly.filter(x => x.res.cat === 'SHIELD' || x.res.cat === 'PR' || (incGen && x.res.cat === 'GEN'));
    rightRows.sort((a, b) => (b.res.cat === 'SHIELD' ? 1 : 0) - (a.res.cat === 'SHIELD' ? 1 : 0));

    document.getElementById('splitRiskBadge').textContent = `${riskRows.length}건`;
    document.getElementById('splitPrBadge').textContent = `${rightRows.length}건`;
    document.getElementById('newsColRisk').innerHTML = riskRows.map(x => buildNewsRowHtml(x.item, x.res, false)).join('') || "<li class='feed-row' style='color:var(--muted);'>해당 리스크 기사 없음</li>";
    document.getElementById('newsColPr').innerHTML = rightRows.map(x => buildNewsRowHtml(x.item, x.res, false)).join('') || "<li class='feed-row' style='color:var(--muted);'>해당 쉴드·언플 기사 없음</li>";

    updateBodyScanBarUI();
}

function setNewsLayout(mode) {
    activeNewsLayout = mode;
    document.getElementById('newsDeskBoard').style.display = (mode === 'DESK') ? 'grid' : 'none';
    document.getElementById('newsSplitBoard').style.display = (mode === 'SPLIT') ? 'grid' : 'none';
    document.getElementById('btnNewsModeDesk').classList.toggle('active', mode === 'DESK');
    document.getElementById('btnNewsModeSplit').classList.toggle('active', mode === 'SPLIT');
}
function setNewsTopic(topic, btn) { activeNewsTopic = topic; btn.parentElement.querySelectorAll('.tab-pill').forEach(b => b.classList.remove('active')); btn.classList.add('active'); renderAllNewsViews(); }
function setNewsStance(stance, btn) { activeNewsStance = stance; btn.parentElement.querySelectorAll('.tab-pill').forEach(b => b.classList.remove('active')); btn.classList.add('active'); renderAllNewsViews(); }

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
    const res = classifyNewsItem(item), safeKey = escJsAttr(res.key);
    const box = document.getElementById('readerContentBox');
    document.getElementById('readerEmptyState').style.display = 'none';
    box.style.display = 'block';

    if (!data || !data.ok) {
        box.innerHTML = `<div class="reader-meta-bar"><span><b>${escHtml(item.press)}</b> · ${escHtml(item.date)}</span><a class="btn btn-cyan" href="${escHtml(item.link)}" target="_blank">원문 직접 열기 ↗</a></div><div class="reader-headline">${escHtml(item.title)}</div>${item.snippet ? `<div style="font-size:0.86em; color:var(--sub); line-height:1.6; margin:10px 0; padding:10px; background:#0a0d14; border-radius:8px;">${escHtml(item.snippet)}</div>` : ''}<div style="color:var(--amber); font-size:0.82em; padding:12px; background:var(--amber-dim); border-radius:8px; margin-top:8px;">⚠️ ${escHtml((data && data.error) || '본문을 불러오지 못했습니다.')}</div>`;
        return;
    }
    const ana = data.analysis || { risk_hits: [], shield_hits: [], pr_hits: [] };
    const mkBadges = (arr, cls, emptyTxt) => arr.length ? arr.map(k => `<span class="badge ${cls}">${escHtml(k)}</span>`).join('') : `<span style="color:var(--muted);">${emptyTxt}</span>`;
    const parasHtml = (data.paragraphs || []).map(p => `<p>${highlightArticleParagraph(p, ana)}</p>`).join('');
    const sc = res.scores || { RISK: 0, SHIELD: 0, PR: 0, GEN: 0 };
    const basisTxt = res.scanState === 'DONE' ? '제목(0.45x) + 본문 문단가중 합산' : '제목·리드문 기준';
    const noteHtml = res.notes && res.notes.length ? `<div class="reader-dampen-note">🛡️ 문맥 보정 적용됨: ${escHtml(res.notes.join(' · '))}</div>` : '';

    const scoreGridHtml = `
        <div class="reader-score-grid">
            <div class="reader-score-cell"><span style="color:var(--red);">🚨 리스크</span><b>${sc.RISK}점</b></div>
            <div class="reader-score-cell"><span style="color:var(--purple);">🎭 쉴드</span><b>${sc.SHIELD}점</b></div>
            <div class="reader-score-cell"><span style="color:var(--amber);">🎺 언플</span><b>${sc.PR}점</b></div>
            <div class="reader-score-cell"><span style="color:var(--cyan);">📰 중립</span><b>${sc.GEN}점</b></div>
        </div>${noteHtml}`;

    const verdictHtml = allowVerdict ? `<div class="reader-verdict-bar"><span style="font-size:0.76em; color:var(--muted); font-weight:700;">본문 확인 후 이 기사만 판정 확정:</span><div style="display:flex; gap:5px; flex-wrap:wrap;"><button class="btn btn-red" style="padding:3px 8px; font-size:0.74em;" onclick="setManualNewsCat('${safeKey}', 'RISK', ${item._idx})">🚨 리스크</button><button class="btn btn-purple" style="padding:3px 8px; font-size:0.74em;" onclick="setManualNewsCat('${safeKey}', 'SHIELD', ${item._idx})">🎭 쉴드</button><button class="btn btn-gold" style="padding:3px 8px; font-size:0.74em;" onclick="setManualNewsCat('${safeKey}', 'PR', ${item._idx})">🎺 언플</button><button class="btn" style="padding:3px 8px; font-size:0.74em;" onclick="setManualNewsCat('${safeKey}', 'GEN', ${item._idx})">📰 중립</button><button class="btn btn-cyan" style="padding:3px 8px; font-size:0.74em;" onclick="restoreAutoNewsCat('${safeKey}', ${item._idx})">↺ 자동</button></div></div>` : '';

    box.innerHTML = `<div class="reader-meta-bar"><div style="display:flex; align-items:center; gap:6px; flex-wrap:wrap;">${data.engine ? `<span class="badge b-green" style="font-size:0.7em;">⚡ ${escHtml(data.engine)}</span>` : ''}<b>${escHtml(item.press)}</b>${data.reporter ? `<span class="pill-muted">✍️ ${escHtml(data.reporter)}</span>` : ''}<span style="color:var(--muted);">${escHtml(item.date)}</span></div><div style="display:flex; gap:5px;"><a class="btn btn-cyan" style="padding:3px 8px; font-size:0.75em;" href="${escHtml(data.resolved_url || item.link)}" target="_blank">원문 ↗</a><button class="btn" style="padding:3px 8px; font-size:0.75em;" onclick="closeArticleReader()">✕</button></div></div><div class="reader-headline">${escHtml(data.title || item.title)}</div><div class="reader-scan-box"><div style="display:flex; justify-content:space-between; align-items:center; gap:6px; flex-wrap:wrap; margin-bottom:4px;"><span style="font-weight:700; color:#fff;">🔍 본문 분석 · <span style="color:var(--muted); font-weight:500;">${basisTxt}</span></span><div style="display:flex; align-items:center; gap:5px;"><span class="badge b-topic">${escHtml(res.label)}</span>${buildConfidencePillHtml(res)}</div></div><div class="reader-hit-row"><span style="color:var(--red); font-weight:700; min-width:58px;">🚨 리스크</span>${mkBadges(ana.risk_hits, 'b-risk', '검출 없음')}</div><div class="reader-hit-row"><span style="color:var(--purple); font-weight:700; min-width:58px;">🎭 쉴드</span>${mkBadges(ana.shield_hits, 'b-purple', '검출 없음')}</div><div class="reader-hit-row"><span style="color:var(--amber); font-weight:700; min-width:58px;">🎺 홍보</span>${mkBadges(ana.pr_hits, 'b-pr', '검출 없음')}</div>${scoreGridHtml}</div><div class="reader-body">${parasHtml}</div>${verdictHtml}`;
}

async function openArticleReader(idx) {
    const item = NEWS_ITEMS[idx]; if (!item) return;
    switchView('news'); if (activeNewsLayout !== 'DESK') setNewsLayout('DESK');
    activeReaderIdx = idx; renderAllNewsViews();
    await fetchAndRenderReader('news_' + idx, item, true);
}
async function openExternalReader(url, title, press, date) {
    switchView('news'); if (activeNewsLayout !== 'DESK') setNewsLayout('DESK');
    activeReaderIdx = null; renderAllNewsViews();
    await fetchAndRenderReader('ext_' + url, { _idx: -1, link: url, read_url: url, title, pure_title: title, press, date, snippet: '' }, false);
}
async function fetchAndRenderReader(cacheKey, item, allowVerdict) {
    const pane = document.getElementById('newsReaderPane'), box = document.getElementById('readerContentBox');
    document.getElementById('readerEmptyState').style.display = 'none';
    box.style.display = 'block';
    if (articleReaderCache[cacheKey]) {
        renderReaderPanel(item, articleReaderCache[cacheKey], allowVerdict);
        pane.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
        return;
    }
    if (window.location.protocol === 'file:') {
        renderReaderPanel(item, { ok: false, error: '로컬 HTML(file://)에서는 본문 API를 호출할 수 없습니다.' }, allowVerdict);
        return;
    }
    box.innerHTML = `<div class="reader-empty" style="padding:56px 16px;"><div style="font-size:1.8em; margin-bottom:10px;">⏳</div><div style="font-weight:700; color:var(--cyan);">3단계 원문 돌파 추출 중...</div><div style="font-size:0.78em; color:var(--muted); margin-top:6px;">${escHtml(item.press)} · ${escHtml(item.title)}</div></div>`;
    pane.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    try {
        const res = await fetch(`${window.location.pathname}?action=read&url=${encodeURIComponent(item.read_url || item.link)}&title=${encodeURIComponent(item.pure_title || item.title)}`);
        const data = await res.json();
        articleReaderCache[cacheKey] = data;
        if (allowVerdict && item._idx >= 0) {
            commitBodyScanResult(item, data);
            renderAllNewsViews();
        }
        renderReaderPanel(item, data, allowVerdict);
    } catch (e) {
        renderReaderPanel(item, { ok: false, error: '본문 요청 중 네트워크 오류가 발생했습니다.' }, allowVerdict);
    }
}
function closeArticleReader() { activeReaderIdx = null; document.getElementById('readerContentBox').style.display = 'none'; document.getElementById('readerEmptyState').style.display = 'flex'; renderAllNewsViews(); }
function setManualNewsCat(key, cat, refreshIdx = null) { manualNewsCats[key] = cat; localStorage.setItem(MANUAL_NEWS_CAT_KEY, JSON.stringify(manualNewsCats)); renderAllNewsViews(); if (refreshIdx !== null && articleReaderCache['news_' + refreshIdx]) renderReaderPanel(NEWS_ITEMS[refreshIdx], articleReaderCache['news_' + refreshIdx], true); }
function cycleNewsManualCat(key, curCat) {
    const order = ['RISK', 'SHIELD', 'PR', 'GEN'], curManual = manualNewsCats[key];
    if (!curManual) manualNewsCats[key] = order[(order.indexOf(curCat) + 1) % order.length];
    else { const n = order.indexOf(curManual) + 1; if (n >= order.length) delete manualNewsCats[key]; else manualNewsCats[key] = order[n]; }
    localStorage.setItem(MANUAL_NEWS_CAT_KEY, JSON.stringify(manualNewsCats)); renderAllNewsViews();
}
function restoreAutoNewsCat(key, refreshIdx = null) { delete manualNewsCats[key]; localStorage.setItem(MANUAL_NEWS_CAT_KEY, JSON.stringify(manualNewsCats)); renderAllNewsViews(); if (refreshIdx !== null && articleReaderCache['news_' + refreshIdx]) renderReaderPanel(NEWS_ITEMS[refreshIdx], articleReaderCache['news_' + refreshIdx], true); }
function renderNewsTags() {
    [['RISK', 'tagsRisk', 'b-risk'], ['SHIELD', 'tagsShield', 'b-purple'], ['PR', 'tagsPr', 'b-pr'], ['SPAM', 'tagsSpam', 'b-gen']].forEach(([t, id, cls]) => {
        const el = document.getElementById(id); if (el) el.innerHTML = (userNewsKw[t] || []).map((kw, i) => `<span class="kw-edit-tag ${cls}" onclick="removeNewsKw('${t}', ${i})">${escHtml(kw)} ×</span>`).join('');
    });
}
function addNewsKw(type) {
    const input = document.getElementById({ RISK: 'inputRiskKw', SHIELD: 'inputShieldKw', PR: 'inputPrKw', SPAM: 'inputSpamKw' }[type]);
    if (!input) return;
    input.value.trim().split(',').map(s => s.trim()).filter(Boolean).forEach(w => { if (!userNewsKw[type].includes(w)) userNewsKw[type].unshift(w); });
    input.value = ''; localStorage.setItem(NEWS_STORAGE_KEY, JSON.stringify(userNewsKw)); renderNewsTags(); renderAllNewsViews();
}
function removeNewsKw(type, idx) { userNewsKw[type].splice(idx, 1); localStorage.setItem(NEWS_STORAGE_KEY, JSON.stringify(userNewsKw)); renderNewsTags(); renderAllNewsViews(); }
function resetNewsDefault() { localStorage.removeItem(NEWS_STORAGE_KEY); localStorage.removeItem(MANUAL_NEWS_CAT_KEY); manualNewsCats = {}; userNewsKw = JSON.parse(JSON.stringify(DEFAULT_NEWS_KW)); renderNewsTags(); renderAllNewsViews(); }

// ▼▼▼ 여기서부터 [2/2 · 하단] — [1/2] 맨 아래에 그대로 이어 붙이세요 ▼▼▼

// =============================================================================
// ✈️ V33 글로벌 항공 레이더 + 여권 스탬프 + 비주얼 발자취 캘린더
// =============================================================================
const DEFAULT_STATUS_PINS = [
    {
        id: 'pin-duluth',
        date: '2026-12-05T09:00:00+09:00',
        dateLabel: '12/05(토) 09:00 KST · 현지 12/4 19:00',
        loc: '🇺🇸 둘루스 한신포차',
        region: 'US',
        title: '한신포차 둘루스점 깜짝 방문 (Chef Paik 사인회 · 빽라면 1팩)',
        sub: '10월 원조·보복출점 논란 취소 후 2개월 만에 방문 강행',
        builtIn: true
    },
    {
        id: 'pin-petition',
        date: '2026-12-07T12:30:00+09:00',
        dateLabel: '2026-12-07 (월)',
        loc: '🇰🇷 청원 100명 · 8곳 삭제',
        region: 'KR',
        title: '오재나 국민청원 18분 만에 100명 통과 & 빽보이피자 8곳 일괄 삭제',
        sub: '국회 요건 검토 대기 중 · 같은 날 비즈월드·이코노미스트 억까 쉴드 기사 투하',
        builtIn: true
    },
    {
        id: 'pin-la-d1',
        date: '2026-12-10T04:00:00+09:00',
        dateLabel: '12/10(목) 05:13~07:10 KST · 현지 12/9 UCLA',
        loc: '🇺🇸 LA트럭 1일차(UCLA)',
        region: 'US',
        title: '빽보이피자 LA 푸드트럭 1일차 (AirGarage 주차장 · Mr. Paik 라방)',
        sub: '구독자 ~212명·종료 4명 · 커클랜드 윙 봉투 노출 · 직후 VOD 비공개',
        builtIn: true
    },
    {
        id: 'pin-la-d2',
        date: '2026-12-11T04:00:00+09:00',
        dateLabel: '12/11(금) 04:00~07:00 KST · 현지 12/10 11AM~2PM',
        loc: '🇺🇸 LA트럭 2일차(UCLA)',
        region: 'US',
        title: '빽보이피자 LA 푸드트럭 2일차 (Westwood UCLA · 오븐 고장)',
        sub: '구독자 432명·동시시청 34명 · 피자 주문 중단 · 방종 후 구독자 직선 급증 시작',
        builtIn: true
    },
    {
        id: 'pin-la-d3',
        date: '2026-12-12T10:00:00+09:00',
        dateLabel: '12/12(토) 10:00~15:00 KST · 현지 12/11 5PM~10PM',
        loc: '🇺🇸 LA트럭 3일차(Grubfest)',
        region: 'US',
        title: '빽보이피자 LA 푸드트럭 3일차 (Granada Hills · Grubfest)',
        sub: 'Kyoto Hibachi 철판·튀김 트럭 특정 · 구독자 1만+ 돌파 vs 동시시청 14명',
        builtIn: true
    },
    {
        id: 'pin-la-d4',
        date: '2026-12-13T09:00:00+09:00',
        dateLabel: '12/13(일) 09:00~14:00 KST · 현지 12/12 4PM~9PM',
        loc: '🇺🇸 LA트럭 4일차(마리나)',
        region: 'US',
        title: '빽보이피자 LA 푸드트럭 4일차 (마리나 델 레이 홀리데이 보트 퍼레이드)',
        sub: '4500 Via Marina (로스 펠리즈에서 변경) · 동시시청 17명 · Full Red 캔 내부 포착 · 빽라면 진열',
        builtIn: true
    },
    {
        id: 'pin-petition-open',
        date: '2026-12-14T10:00:00+09:00',
        dateLabel: '2026-12-14 (월) · 국회 국민동의청원',
        loc: '⚖️ 모욕죄 청원 공개',
        region: 'KR',
        title: '모욕죄(형법 제311조) 폐지·개정 국회 국민동의청원 본청원 개시',
        sub: '30일간 5만명 목표 · 4일차 2만명, 11일차 2.5만명(50%) 돌파',
        builtIn: true
    },
    {
        id: 'pin-la-d7',
        date: '2026-12-19T11:45:00+09:00',
        dateLabel: '12/19(토) KST · Los Feliz Night Market',
        loc: '🇺🇸 LA트럭 7일차(동시송출)',
        region: 'US',
        title: '579만 본채널 동시송출(동접 47~60명) & 스케치북 오븐 병목 자백',
        sub: '구독자 10분 제한 채팅 통제 · 중고 트럭 2단 오븐 1대 한계 직접 시인',
        builtIn: true
    },
    {
        id: 'pin-la-d8',
        date: '2026-12-20T06:45:00+09:00',
        dateLabel: '12/20(일) KST · Little Tokyo Galleria',
        loc: '🇺🇸 LA트럭 막날(200명 제한)',
        region: 'US',
        title: 'LA 푸드트럭 8일차 종료 (선착순 200명 · 피자 1인 1조각 배급)',
        sub: '동시시청 11명 · 빽짜장·커피믹스 증정 · 상표 ® 미등록 표기 논란',
        builtIn: true
    },
    {
        id: 'pin-davidlee',
        date: '2026-12-22T10:00:00+09:00',
        dateLabel: '2026-12-22 (화) · 더본 테이스티',
        loc: '🍕 데이비드 리 리뉴얼',
        region: 'KR',
        title: '빽보이피자 X 데이비드 리 열탄불고기피자 광고 공개',
        sub: '유튜브 112.8만 뷰 vs 좋아요 332개(0.03%) · 배민 8천원 선착순 쿠폰 미소진',
        builtIn: true
    },
    {
        id: 'pin-woori',
        date: '2026-12-24T10:00:00+09:00',
        dateLabel: '2026-12-24 (목) · 우리은행 MOU',
        loc: '🏦 우리은행 상생 MOU',
        region: 'KR',
        title: '우리은행-더본코리아 상생협약 체결 & 흑백3 제발회 2년 연속 불참 보도',
        sub: '벌금형 확정 직후 파트너 선정 적절성 및 공적 보증 편중 논란 확산',
        builtIn: true
    },
    {
        id: 'pin-ccw3',
        date: '2027-01-05T17:00:00+09:00',
        dateLabel: '2027-01-05 (화) · 넷플릭스',
        loc: '📺 흑백요리사3 공개',
        region: 'KR',
        title: '넷플릭스 《흑백요리사: 요리 계급 전쟁》 시즌3 공개 (식당 팀전)',
        sub: '백종원·안성재 심사위원 미교체 강행 · 공개 직후 여론 최대 시험대',
        builtIn: true
    },
    {
        id: 'pin-ccw3-press',
        date: '2027-01-06T11:00:00+09:00',
        dateLabel: '2027-01-06 (수) · 제작발표회',
        loc: '🚫 제발회 2년연속 불참',
        region: 'KR',
        title: '《흑백요리사3》 공식 제작발표회 (백종원·안성재 불참 확정)',
        sub: '두 시즌 연속 공식석상 패싱 · 기자회견 질의 회피 비판 집중',
        builtIn: true
    },
    {
        id: 'pin-petition-end',
        date: '2027-01-13T23:59:00+09:00',
        dateLabel: '2027-01-13 (수) 23:59 마감',
        loc: '⚖️ 모욕죄 청원 마감 D-DAY',
        region: 'KR',
        title: '모욕죄 폐지·개정 국회 국민동의청원 최종 마감 (5만명 국회 회부)',
        sub: '흑백3 공개(1/5) 직후 1주일간 막판 여론 결집이 5만 돌파 분수령',
        builtIn: true
    }
];

const REGION_META = {
    US:  { flag: '🇺🇸', code: 'USA', name: '미국',   color: '#60a5fa', x: 632, y: 104 },
    CA:  { flag: '🇨🇦', code: 'CAN', name: '캐나다', color: '#fb923c', x: 690, y: 66  },
    KR:  { flag: '🇰🇷', code: 'KOR', name: '한국',   color: '#34d399', x: 372, y: 92  },
    JP:  { flag: '🇯🇵', code: 'JPN', name: '일본',   color: '#f472b6', x: 416, y: 96  },
    CN:  { flag: '🇨🇳', code: 'CHN', name: '중국',   color: '#fb7185', x: 312, y: 102 },
    TW:  { flag: '🇹🇼', code: 'TWN', name: '대만',   color: '#2dd4bf', x: 356, y: 132 },
    SEA: { flag: '🇹🇭', code: 'THA', name: '동남아', color: '#fbbf24', x: 294, y: 148 },
    EU:  { flag: '🇪🇺', code: 'EUR', name: '유럽',   color: '#c084fc', x: 112, y: 74  }
};

const YT_STUDIO_SKIP_RE = /실시간\s*스트림|당면만둣국|Kimchi\s*Fried\s*Rice|Chapaguri|김치볶음밥|초간단\s*레시피|화보\s*영상|삶은\s*달걀/i;
const STATUS_DC_REGEX = /근황|속보|목격|방문|출국|입국|둘루스|애틀랜타|조지아|미국|LA|엘에이|태국|방콕|상하이|청두|중국|인스타|라방|스트림|라이브|푸드트럭|팝업|미스터\s*파이크|파이크|한신포차|공항|실물|도착|현재|예정|취소|폐점|청원|마리나/;

function inferRegionFromText(txt) {
    const s = String(txt || '');
    if (/미국|LA|둘루스|애틀랜타|조지아|텍사스|마리나|🇺🇸/i.test(s)) return 'US';
    if (/캐나다|토론토|🇨🇦/i.test(s)) return 'CA';
    if (/중국|상하이|청두|칭다오|🇨🇳/i.test(s)) return 'CN';
    if (/일본|오사카|도쿄|토레토레|🇯🇵/i.test(s)) return 'JP';
    if (/태국|방콕|동남아|🇹🇭/i.test(s)) return 'SEA';
    if (/대만|타이베이|🇹🇼/i.test(s)) return 'TW';
    if (/이탈리아|우녹스|유럽|🇪🇺/i.test(s)) return 'EU';
    return 'KR';
}

function getStatusPins() {
    return [...DEFAULT_STATUS_PINS, ...loadStored(STATUS_PINS_KEY, [])];
}

function computeDdayBadge(dateStr) {
    const target = new Date(dateStr);
    if (isNaN(target.getTime())) return { label: '일정', pillCls: 'b-gen' };
    const diffMs = target.getTime() - Date.now();
    const diffHours = Math.ceil(diffMs / 3600000);
    const diffDays = Math.ceil(diffMs / 86400000);
    if (diffMs < -86400000) return { label: `D+${Math.abs(diffDays)}`, pillCls: 'pill-muted' };
    if (diffHours <= 24 && diffMs >= -86400000) return { label: diffHours > 0 ? `🔥 ${diffHours}시간 후` : '🔴 진행/오늘', pillCls: 'b-risk' };
    return { label: `D-${diffDays}`, pillCls: 'b-gen' };
}

function parseYoutubeFootprintLocation(title) {
    if (/피자\s*배달\s*알바|일일\s*배달|라이더/.test(title)) return { region: 'KR', event: '🇰🇷 국내 빽보이피자 일일배달', short_loc: '🇰🇷 국내배달' };
    if (/일본|오사카|Osaka|토레토레|도쿄|Tokyo/i.test(title)) {
        const city = /토레토레/.test(title) ? '토레토레시장' : (/도쿄|Tokyo/i.test(title) ? '도쿄' : '오사카');
        return { region: 'JP', event: `🇯🇵 일본 ${city} 출장`, short_loc: `🇯🇵 ${city}` };
    }
    if (/타이베이|대만|Taipei|Taiwan/i.test(title)) return { region: 'TW', event: '🇹🇼 대만 타이베이 출장', short_loc: '🇹🇼 타이베이' };
    if (/토론토|캐나다|Toronto|Canada/i.test(title)) return { region: 'CA', event: '🇨🇦 캐나다 토론토 출장', short_loc: '🇨🇦 토론토' };
    if (/칭다오|Qingdao|청두|상하이|광저우|중국|Chengdu|Shanghai/i.test(title)) {
        const city = /칭다오|Qingdao/i.test(title) ? '칭다오' : (/상하이|Shanghai/i.test(title) ? '상하이' : '청두');
        return { region: 'CN', event: `🇨🇳 중국 ${city} 출장`, short_loc: `🇨🇳 ${city}` };
    }
    if (/태국|방콕|Bangkok|Thailand/i.test(title)) return { region: 'SEA', event: '🇹🇭 태국 방콕 출장', short_loc: '🇹🇭 방콕' };
    if (/이탈리아|유럽|독일|런던|파리|Italy/i.test(title)) return { region: 'EU', event: '🇪🇺 유럽 현지 출장', short_loc: '🇪🇺 유럽' };
    if (/LA|로스앤젤레스|미국|둘루스|Duluth|BBQ\s*Pizza\s*in\s*LA/i.test(title)) return { region: 'US', event: '🇺🇸 미국 LA 피자·현장', short_loc: '🇺🇸 LA피자' };
    if (/통영|창녕|산토끼|예산|대구/.test(title)) {
        const spot = /통영/.test(title) ? '통영' : (/창녕|산토끼/.test(title) ? '창녕' : (/예산/.test(title) ? '예산' : '대구'));
        return { region: 'KR', event: `🇰🇷 국내 ${spot} 촬영`, short_loc: `🇰🇷 ${spot}` };
    }
    return null;
}

function collectYoutubeFootprints() {
    const out = [], nowMs = Date.now();
    YT_CHANNELS.filter(c => ['PAIK', 'MRPAIK', 'NOW'].includes(c.key)).forEach(ch => {
        (ch.videos || []).forEach(v => {
            const ageMin = Number(v._age_min);
            if (!ageMin || ageMin > 100 * 1440) return;
            const title = (v.title || '').replace(/^\[Shorts\]\s*/i, '').trim();
            if (!title || YT_STUDIO_SKIP_RE.test(title)) return;
            const locInfo = parseYoutubeFootprintLocation(title);
            if (!locInfo) return;
            const ts = Math.floor((nowMs - ageMin * 60000) / 1000);
            const dt = new Date(ts * 1000);
            const isoDate = `${dt.getFullYear()}-${String(dt.getMonth() + 1).padStart(2, '0')}-${String(dt.getDate()).padStart(2, '0')}`;
            out.push({
                kind: 'YT', vid: v.vid, thumb: v.thumb, region: locInfo.region, event: locInfo.event, short_loc: locInfo.short_loc,
                title, snippet: `${ch.name} · ${v.date} 업로드 · 조회수 ${v.views}`,
                press: ch.name, link: v.link, read_url: v.link,
                isoDate, date_short: isoDate.replace(/-/g, '.'), _ts: ts,
                days_ago: Math.max(0, Math.floor(ageMin / 1440)), count: 1, press_list: [ch.name], sources: ['YT']
            });
        });
    });
    return out;
}

function getAllCalendarEvents(ignoreRegion = false) {
    const qLow = activeKeywordFilter.toLowerCase();
    const events = [];

    getStatusPins().forEach(p => {
        const isoDate = String(p.date || '').slice(0, 10);
        if (!/^\d{4}-\d{2}-\d{2}$/.test(isoDate)) return;
        const ts = Math.floor(new Date(p.date).getTime() / 1000) || 0;
        const reg = p.region || inferRegionFromText(`${p.loc} ${p.title}`);
        events.push({
            kind: 'PIN', id: p.id, builtIn: !!p.builtIn, region: reg,
            event: p.loc, short_loc: p.loc, title: p.title, snippet: p.sub || '',
            dateLabel: p.dateLabel || isoDate, rawDate: p.date,
            isoDate, date_short: isoDate.replace(/-/g, '.'), _ts: ts, count: 1
        });
    });

    (STATUS_FEEDS.movements || []).forEach(m => {
        const isoDate = String(m.date_short || '').replace(/\./g, '-').slice(0, 10);
        if (!/^\d{4}-\d{2}-\d{2}$/.test(isoDate)) return;
        events.push({ ...m, kind: 'PRESS', isoDate, short_loc: m.short_loc || m.event });
    });

    collectYoutubeFootprints().forEach(v => events.push(v));

    return events.filter(ev => {
        if (activeCalSource !== 'ALL' && ev.kind !== activeCalSource) return false;
        if (!ignoreRegion && activeCalRegion !== 'ALL' && ev.region !== activeCalRegion) return false;
        if (qLow) {
            const hay = `${ev.event || ''} ${ev.short_loc || ''} ${ev.title || ''} ${ev.snippet || ''} ${ev.press || ''}`.toLowerCase();
            if (!hay.includes(qLow)) return false;
        }
        return true;
    }).sort((a, b) => (b._ts || 0) - (a._ts || 0));
}

function ensureStatusCalendarShell() {
    const sec = document.getElementById('view-status');
    if (!sec || sec.getAttribute('data-v33-ready') === '1') return;
    sec.setAttribute('data-v33-ready', '1');

    sec.innerHTML = `
        <div class="panel" style="border-color:rgba(56,189,248,0.45); padding:16px;">
            <div class="cal-toolbar">
                <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
                    <span class="panel-title">✈️ 백종원 글로벌 발자취 · 미션 캘린더</span>
                    <div class="tab-pills" id="statusModeTabs">
                        <button class="tab-pill active" data-mode="MONTH" onclick="setStatusViewMode('MONTH')">📅 월간 캘린더</button>
                        <button class="tab-pill" data-mode="QUARTER" onclick="setStatusViewMode('QUARTER')">🗓️ 3개월 한눈에</button>
                        <button class="tab-pill" data-mode="TIMELINE" onclick="setStatusViewMode('TIMELINE')">🧭 큰 시간순 연표</button>
                    </div>
                </div>
                <div style="display:flex; align-items:center; gap:6px; flex-wrap:wrap;">
                    <div class="tab-pills" id="calSourceTabs">
                        <button class="tab-pill active" data-src="ALL" onclick="setCalSource('ALL')">전체</button>
                        <button class="tab-pill" data-src="PIN" onclick="setCalSource('PIN')">📌 예정</button>
                        <button class="tab-pill" data-src="PRESS" onclick="setCalSource('PRESS')">📰 언론</button>
                        <button class="tab-pill" data-src="YT" onclick="setCalSource('YT')">🎬 유튜브</button>
                    </div>
                    <button class="btn btn-cyan" style="padding:4px 10px; font-size:0.76em;" onclick="openPinDrawerForDate()">+ 핀 추가</button>
                </div>
            </div>
            <div id="pinAddDrawer" class="drawer-panel" style="margin-bottom:12px;">
                <div class="kw-input-row" style="flex-wrap:wrap;">
                    <input type="date" id="pinDateInput" class="kw-input" style="max-width:165px;">
                    <input type="text" id="pinLocInput" class="kw-input" style="max-width:170px;" placeholder="거점 (예: 🇺🇸 LA / 🇰🇷 예산)">
                    <input type="text" id="pinTitleInput" class="kw-input" placeholder="일정·목격·행적 내용 입력">
                    <button class="btn btn-cyan" onclick="addCustomStatusPin()">+ 캘린더에 저장</button>
                </div>
            </div>
            <div class="mission-hud-top">
                <div class="flight-map-card">
                    <div class="flight-map-head">
                        <span style="font-weight:800; color:var(--cyan);">🛰️ GLOBAL FOOTPRINT RADAR (90D 항로 · 거점 클릭 시 필터)</span>
                        <span id="flightMapStatus" style="color:var(--amber); font-weight:700;"></span>
                    </div>
                    <div id="flightRadarMapWrap"></div>
                </div>
                <div class="next-mission-card" id="nextMissionCard"></div>
            </div>
            <div class="passport-strip" id="passportStampBar"></div>
            <div class="cal-shell">
                <div>
                    <div id="calSubNavBar" class="cal-toolbar" style="margin-bottom:10px;"></div>
                    <div id="calMainStage" class="cal-grid-wrap"></div>
                </div>
                <aside id="calInspectorPane" class="panel cal-inspector" style="padding:14px; background:#0b0f17; border-color:rgba(56,189,248,0.3);"></aside>
            </div>
            <div class="status-extra-bar">
                <div class="status-extra-head">
                    <span style="font-size:0.78em; font-weight:700; color:var(--muted);">🧰 보조 레이더 (클릭해 펼치기/접기)</span>
                    <div style="display:flex; gap:6px; flex-wrap:wrap;" id="statusExtraButtons">
                        <button class="btn" data-extra="DC" onclick="toggleExtraPanel('DC')">🦅 골갤 목격 <b id="extraDcCnt">0</b></button>
                        <button class="btn" data-extra="SNS" onclick="toggleExtraPanel('SNS')">☕ 카페·블로그 <b id="extraSnsCnt">0</b></button>
                        <button class="btn" data-extra="TREND" onclick="toggleExtraPanel('TREND')">📊 네이버 검색 트렌드</button>
                        <button class="btn" data-extra="LAUNCHER" onclick="toggleExtraPanel('LAUNCHER')">🛰️ 해외 SNS·인스타 런처</button>
                    </div>
                </div>
                <div id="statusExtraBody" class="status-extra-body" style="display:none;"></div>
            </div>
        </div>
    `;
}

function renderFlightRadarMap(allEvents) {
    const wrap = document.getElementById('flightRadarMapWrap');
    const statEl = document.getElementById('flightMapStatus');
    if (!wrap) return;
    const regCounts = {}, nowSec = Math.floor(Date.now() / 1000), hopSeq = [];
    allEvents.forEach(ev => { if (REGION_META[ev.region]) regCounts[ev.region] = (regCounts[ev.region] || 0) + 1; });
    [...allEvents].filter(ev => (ev._ts || 0) <= nowSec + 86400).sort((a, b) => (a._ts || 0) - (b._ts || 0)).forEach(ev => {
        if (REGION_META[ev.region] && (!hopSeq.length || hopSeq[hopSeq.length - 1].region !== ev.region)) {
            hopSeq.push({ region: ev.region, date: ev.isoDate.slice(5) });
        }
    });
    const latestReg = hopSeq.length ? hopSeq[hopSeq.length - 1].region : 'US';
    if (statEl) {
        const lm = REGION_META[latestReg];
        statEl.textContent = lm && hopSeq.length ? `최근 신호: ${lm.flag} ${lm.name} (${hopSeq[hopSeq.length - 1].date})` : '신호 대기';
    }
    const recentHops = hopSeq.slice(-10);
    let arcsSvg = '';
    for (let i = 0; i < recentHops.length - 1; i++) {
        const a = REGION_META[recentHops[i].region], b = REGION_META[recentHops[i + 1].region];
        if (!a || !b || a === b) continue;
        const mx = (a.x + b.x) / 2, lift = Math.min(58, Math.max(18, Math.hypot(b.x - a.x, b.y - a.y) * 0.24)), my = Math.min(a.y, b.y) - lift;
        const isLast = (i === recentHops.length - 2);
        arcsSvg += `<path class="flight-arc" d="M ${a.x} ${a.y} Q ${mx.toFixed(1)} ${my.toFixed(1)} ${b.x} ${b.y}" stroke="${isLast ? '#fbbf24' : '#38bdf8'}" stroke-width="${isLast ? 2.2 : 1.3}" opacity="${isLast ? '0.92' : '0.42'}"/>`;
    }
    const continentsSvg = `<g fill="#151f33" stroke="#22314d" stroke-width="1"><path d="M 48,44 L 92,34 L 152,38 L 164,66 L 142,88 L 108,86 L 82,92 L 56,82 Z"/><path d="M 54,104 L 138,100 L 162,138 L 136,196 L 92,190 L 66,144 Z" opacity="0.55"/><path d="M 164,34 L 278,24 L 386,34 L 418,54 L 384,84 L 366,108 L 340,126 L 314,158 L 284,154 L 258,128 L 210,122 L 166,94 Z"/><path d="M 404,76 L 424,78 L 426,108 L 408,112 L 402,94 Z"/><path d="M 380,168 L 448,162 L 474,186 L 452,208 L 392,206 L 372,186 Z" opacity="0.5"/><path d="M 552,34 L 666,22 L 758,40 L 748,84 L 704,116 L 656,128 L 620,136 L 598,114 L 580,82 L 548,58 Z"/><path d="M 624,142 L 668,146 L 716,176 L 696,212 L 660,208 L 638,170 Z" opacity="0.5"/></g>`;
    const gridSvg = `<g stroke="#1b263c" stroke-width="0.7" stroke-dasharray="2 4"><line x1="0" y1="55" x2="800" y2="55"/><line x1="0" y1="110" x2="800" y2="110"/><line x1="0" y1="165" x2="800" y2="165"/><line x1="160" y1="0" x2="160" y2="220"/><line x1="320" y1="0" x2="320" y2="220"/><line x1="480" y1="0" x2="480" y2="220"/><line x1="640" y1="0" x2="640" y2="220"/></g>`;
    let nodesSvg = '';
    Object.entries(REGION_META).forEach(([reg, m]) => {
        const cnt = regCounts[reg] || 0, isLatest = (reg === latestReg && cnt > 0), isActive = (activeCalRegion === reg);
        const r = cnt > 0 ? (isActive ? 6.5 : 5) : 3, op = (activeCalRegion === 'ALL' || isActive) ? (cnt > 0 ? 1 : 0.35) : 0.25;
        const lblY = (reg === 'JP' || reg === 'CA') ? m.y - 10 : m.y + 16;
        nodesSvg += `<g class="map-node-g" opacity="${op}" onclick="toggleCalRegion('${reg}')"><title>${m.flag} ${m.name}: ${cnt}건 포착</title>${isLatest ? `<circle class="radar-ping-circle" cx="${m.x}" cy="${m.y}" r="6" fill="none" stroke="#ff4d6d" stroke-width="2"/>` : ''}${isActive ? `<circle cx="${m.x}" cy="${m.y}" r="11" fill="none" stroke="#fbbf24" stroke-width="1.5" stroke-dasharray="3 2"/>` : ''}<circle class="map-node-dot" cx="${m.x}" cy="${m.y}" r="${r}" fill="${cnt > 0 ? m.color : '#475569'}" stroke="#090b10" stroke-width="1.5"/><text x="${m.x}" y="${lblY}" fill="${isActive ? '#fef08a' : (cnt > 0 ? '#e2e8f0' : '#64748b')}" font-size="10.5" font-weight="800" text-anchor="middle">${m.flag} ${m.code}${cnt > 0 ? ' ·' + cnt : ''}</text></g>`;
    });
    wrap.innerHTML = `<svg class="flight-map-svg" viewBox="0 0 800 220" preserveAspectRatio="xMidYMid meet">${gridSvg}${continentsSvg}${arcsSvg}${nodesSvg}</svg>`;
}

function renderNextMissionCard() {
    const box = document.getElementById('nextMissionCard'); if (!box) return;
    const todayIso = getTodayIso();
    const pins = getStatusPins().sort((a, b) => String(a.date).localeCompare(String(b.date)));
    const displayPins = [...pins.filter(p => String(p.date || '').slice(0, 10) >= todayIso), ...pins.filter(p => String(p.date || '').slice(0, 10) < todayIso).reverse()].slice(0, 4);
    box.innerHTML = `<div style="display:flex; justify-content:space-between; align-items:center;"><span style="font-size:0.8em; font-weight:900; color:var(--red);">🎯 TARGET SCHEDULE · D-DAY</span><span style="font-size:0.72em; color:var(--muted);">총 ${pins.length}건 · 클릭 시 점프</span></div><div class="next-mission-ticker">${displayPins.map(p => { const iso = String(p.date || '').slice(0, 10), d = computeDdayBadge(p.date); return `<div class="upcoming-mini-item" style="${iso >= todayIso ? 'border-left:3px solid var(--red); background:rgba(255,77,109,0.08);' : 'opacity:0.7;'}" onclick="jumpToPinDate('${iso}')"><div style="overflow:hidden;"><div style="font-size:0.78em; font-weight:800; color:#fff; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${escHtml(p.loc)} · <span style="color:var(--sub); font-weight:600;">${escHtml(iso.slice(5))}</span></div><div style="font-size:0.7em; color:var(--muted); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${escHtml(p.title)}</div></div><span class="badge ${d.pillCls}" style="white-space:nowrap;">${d.label}</span></div>`; }).join('')}</div>`;
}

function renderPassportStampBar(allEvents) {
    const bar = document.getElementById('passportStampBar'); if (!bar) return;
    const counts = {};
    allEvents.forEach(ev => { if (ev.region) counts[ev.region] = (counts[ev.region] || 0) + 1; });
    const stamps = Object.entries(REGION_META).filter(([reg]) => (counts[reg] || 0) > 0).sort((a, b) => (counts[b[0]] || 0) - (counts[a[0]] || 0));
    bar.innerHTML = `<span style="font-size:0.73em; font-weight:800; color:var(--amber); margin-right:4px;">🛂 PASSPORT STAMPS</span><span class="passport-stamp ${activeCalRegion === 'ALL' ? 'active' : ''}" onclick="toggleCalRegion('ALL')">🌍 ALL <b>${allEvents.length}</b></span>${stamps.map(([reg, m]) => `<span class="passport-stamp st-${reg} ${activeCalRegion === reg ? 'active' : ''}" onclick="toggleCalRegion('${reg}')">${m.flag} ${m.code} <b>×${counts[reg]}</b></span>`).join('')}`;
}

function toggleCalRegion(reg) { activeCalRegion = (reg === 'ALL' || activeCalRegion === reg) ? 'ALL' : reg; renderStatusRadar(); }
function setStatusViewMode(mode) { statusViewMode = mode; document.querySelectorAll('#statusModeTabs .tab-pill').forEach(b => b.classList.toggle('active', b.getAttribute('data-mode') === mode)); renderStatusRadar(); }
function setCalSource(src) { activeCalSource = src; document.querySelectorAll('#calSourceTabs .tab-pill').forEach(b => b.classList.toggle('active', b.getAttribute('data-src') === src)); renderStatusRadar(); }
function setTimelineDays(days) { activeTimelineDays = days; renderStatusRadar(); }
function shiftCalMonth(delta) { calMonth += delta; if (calMonth < 1) { calMonth = 12; calYear--; } else if (calMonth > 12) { calMonth = 1; calYear++; } renderStatusRadar(); }
function jumpCalMonth(y, m) { calYear = y; calMonth = m; if (statusViewMode !== 'MONTH') setStatusViewMode('MONTH'); else renderStatusRadar(); }
function selectCalDate(isoDate) {
    selectedCalDate = (selectedCalDate === isoDate) ? '' : isoDate;
    if (selectedCalDate && /^\d{4}-\d{2}-\d{2}$/.test(selectedCalDate)) {
        const [yy, mm] = selectedCalDate.split('-').map(Number);
        if (statusViewMode === 'MONTH' && (calYear !== yy || calMonth !== mm)) { calYear = yy; calMonth = mm; }
    }
    renderStatusRadar();
}
function jumpToPinDate(isoDate) {
    if (!isoDate) return;
    const [yy, mm] = isoDate.split('-').map(Number);
    calYear = yy; calMonth = mm; selectedCalDate = isoDate;
    if (statusViewMode === 'TIMELINE') setStatusViewMode('MONTH'); else renderStatusRadar();
}
function openPinDrawerForDate(prefillIso) {
    const dr = document.getElementById('pinAddDrawer'); if (!dr) return;
    dr.style.display = 'block';
    const dIn = document.getElementById('pinDateInput'); if (dIn) dIn.value = prefillIso || selectedCalDate || getTodayIso();
    const tIn = document.getElementById('pinTitleInput'); if (tIn) tIn.focus();
}
function addCustomStatusPin() {
    const dateVal = document.getElementById('pinDateInput').value.trim() || getTodayIso();
    const locVal = document.getElementById('pinLocInput').value.trim() || '📍 동선';
    const titleVal = document.getElementById('pinTitleInput').value.trim();
    if (!titleVal) { alert('일정 또는 목격 내용을 입력해 주세요.'); return; }
    const custom = loadStored(STATUS_PINS_KEY, []);
    custom.unshift({ id: 'pin_' + Date.now(), date: dateVal.includes('T') ? dateVal : dateVal + 'T12:00:00+09:00', dateLabel: dateVal, loc: locVal, region: inferRegionFromText(`${locVal} ${titleVal}`), title: titleVal, sub: '사용자 직접 등록', builtIn: false });
    localStorage.setItem(STATUS_PINS_KEY, JSON.stringify(custom));
    document.getElementById('pinTitleInput').value = '';
    document.getElementById('pinLocInput').value = '';
    document.getElementById('pinAddDrawer').style.display = 'none';
    jumpToPinDate(dateVal.slice(0, 10));
}
function removeCustomStatusPin(id) {
    localStorage.setItem(STATUS_PINS_KEY, JSON.stringify(loadStored(STATUS_PINS_KEY, []).filter(p => p.id !== id)));
    renderStatusRadar();
}

function buildSingleMonthHtml(year, month, eventsByDate, compact) {
    const todayIso = getTodayIso(), firstDay = new Date(year, month - 1, 1).getDay(), daysInMonth = new Date(year, month, 0).getDate(), maxPills = compact ? 2 : 3;
    let monthEventCount = 0;
    const monthStops = [], cells = [];
    for (let i = 0; i < firstDay; i++) cells.push('<div class="cal-cell cal-empty"></div>');
    for (let day = 1; day <= daysInMonth; day++) {
        const iso = `${year}-${String(month).padStart(2, '0')}-${String(day).padStart(2, '0')}`, dow = (firstDay + day - 1) % 7;
        const matchedEvs = (eventsByDate.get(iso) || []).filter(e => activeCalRegion === 'ALL' || e.region === activeCalRegion);
        monthEventCount += matchedEvs.length;
        if (matchedEvs.length) monthStops.push({ day, loc: matchedEvs[0].short_loc, iso });
        const isToday = iso === todayIso, isSel = iso === selectedCalDate, dowCls = dow === 0 ? 'sun' : (dow === 6 ? 'sat' : '');
        const sorted = [...matchedEvs].sort((a, b) => ({ PIN: 0, PRESS: 1, YT: 2 }[a.kind] ?? 3) - ({ PIN: 0, PRESS: 1, YT: 2 }[b.kind] ?? 3));
        const totalBuzz = sorted.reduce((acc, e) => acc + (Number(e.count) || 1), 0);
        const heatCls = sorted.some(e => e.kind === 'PIN') ? 'has-pin' : (totalBuzz >= 10 ? 'heat-high' : (totalBuzz >= 3 ? 'heat-mid' : (sorted.length ? 'has-events' : '')));
        const dimCls = (activeCalRegion !== 'ALL' && !matchedEvs.length) ? 'dimmed' : '';
        const bgFlagHtml = (sorted.length && REGION_META[sorted[0].region]) ? `<span class="cal-bg-flag">${REGION_META[sorted[0].region].flag}</span>` : '';
        const firstYt = (!compact) ? sorted.find(e => e.kind === 'YT' && e.thumb) : null;
        const ytThumbHtml = firstYt ? `<div class="cal-yt-mini-thumb" title="클릭 재생: ${escHtml(firstYt.title)}" onclick="event.stopPropagation(); playInlineVideo('${firstYt.vid}', '${escJsAttr(firstYt.title)}')"><img src="${firstYt.thumb}" alt="yt" loading="lazy"><div class="cal-yt-mini-play">▶</div></div>` : '';
        const pillCap = firstYt ? 2 : maxPills;
        const pillsHtml = sorted.slice(0, pillCap).map(ev => ev.kind === 'PIN' ? `<div class="cal-pill pill-pin" title="${escHtml(ev.title)}">📌 ${escHtml(ev.short_loc)}</div>` : (ev.kind === 'YT' ? `<div class="cal-pill pill-yt" title="${escHtml(ev.title)}">🎬 ${escHtml(ev.short_loc)}</div>` : `<div class="cal-pill pill-press reg-${escHtml(ev.region)}" title="${escHtml(ev.title)}">${escHtml(ev.short_loc)}${ev.count > 1 ? ` +${ev.count - 1}` : ''}</div>`)).join('');
        const moreHtml = sorted.length > pillCap ? `<div class="cal-more">+${sorted.length - pillCap}건 더보기</div>` : '';
        const rightBadge = isToday ? '<span class="cal-today-tag">오늘</span>' : (totalBuzz >= 4 ? `<span class="cal-heat-badge">🔥${totalBuzz}</span>` : (sorted.length ? `<span style="font-size:0.78em; color:var(--muted);">${sorted.length}건</span>` : ''));
        cells.push(`<div class="cal-cell ${compact ? 'compact' : ''} ${heatCls} ${dimCls} ${isToday ? 'cal-today' : ''} ${isSel ? 'cal-selected' : ''}" onclick="selectCalDate('${iso}')">${bgFlagHtml}<div class="cal-cell-top ${dowCls}"><span>${day}</span>${rightBadge}</div>${pillsHtml}${ytThumbHtml}${moreHtml}</div>`);
    }
    const journeyHtml = (!compact && monthStops.length) ? `<div class="cal-month-journey-strip"><span style="color:var(--amber); font-weight:800;">🧭 ${month}월 동선:</span>${monthStops.map((st, idx) => `${idx > 0 ? '<span style="color:var(--muted);">→</span>' : ''}<span style="cursor:pointer; color:#e2e8f0; font-weight:700;" onclick="selectCalDate('${st.iso}')"><b style="color:var(--cyan);">${month}/${st.day}</b> ${escHtml(st.loc)}</span>`).join('')}</div>` : '';
    const headHtml = compact ? `<div class="cal-month-block-head"><span style="font-size:0.98em; font-weight:900; color:#fff;">📅 ${year}년 ${month}월</span><div style="display:flex; align-items:center; gap:6px;"><span class="badge b-gen">${monthEventCount}건 포착</span><button class="btn" style="padding:2px 8px; font-size:0.72em;" onclick="jumpCalMonth(${year}, ${month})">크게 보기 ↗</button></div></div>` : '';
    return `<div class="cal-month-block">${headHtml}${journeyHtml}<div class="cal-weekdays"><span>일</span><span>월</span><span>화</span><span>수</span><span>목</span><span>금</span><span>토</span></div><div class="cal-days-grid">${cells.join('')}</div></div>`;
}

function buildBigTimelineHtml(allEvents) {
    const todayIso = getTodayIso(), cutoffMs = Date.now() - activeTimelineDays * 86400000;
    const filtered = allEvents.filter(ev => ev.kind === 'PIN' || (ev._ts * 1000) >= cutoffMs);
    if (!filtered.length) return `<div style="padding:36px; text-align:center; color:var(--muted);">선택한 기간·국가 조건의 일정·발자취가 없습니다.</div>`;
    const upcoming = filtered.filter(ev => ev.isoDate >= todayIso).sort((a, b) => a.isoDate.localeCompare(b.isoDate));
    const past = filtered.filter(ev => ev.isoDate < todayIso).sort((a, b) => b.isoDate.localeCompare(a.isoDate));
    const renderRow = (ev) => {
        const isPin = ev.kind === 'PIN', isYt = ev.kind === 'YT';
        const badge = isPin ? `<span class="badge ${computeDdayBadge(ev.rawDate || ev.isoDate).pillCls}">${computeDdayBadge(ev.rawDate || ev.isoDate).label}</span>` : (isYt ? `<span class="badge b-green">🎬 유튜브</span>` : (ev.count > 1 ? `<span class="cluster-count-pill">+${ev.count - 1}건 압축</span>` : buildSourcePillHtml(ev.sources)));
        const actionBtn = isPin ? (ev.builtIn ? '' : `<button class="btn" style="padding:2px 7px; font-size:0.74em; color:var(--red);" onclick="removeCustomStatusPin('${escJsAttr(ev.id)}')">삭제</button>`) : (isYt ? `<button class="btn" style="padding:2px 8px; font-size:0.74em; background:var(--green-dim); color:var(--green);" onclick="playInlineVideo('${ev.vid}', '${escJsAttr(ev.title)}')">▶ 바로재생</button>` : `<button class="btn btn-cyan" style="padding:2px 8px; font-size:0.74em;" onclick="openExternalReader('${escJsAttr(ev.read_url || ev.link)}', '${escJsAttr(ev.title)}', '${escJsAttr(ev.press)}', '${escJsAttr(ev.date_short)}')">📖 본문</button>`);
        return `<div class="big-tl-item ${isPin ? 'is-pin' : (isYt ? 'is-yt' : '')}"><div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:6px;"><div style="display:flex; align-items:center; gap:6px; flex-wrap:wrap;"><span style="font-size:0.84em; font-weight:900; color:var(--amber);">${escHtml(ev.date_short)}</span><span class="badge b-topic" style="color:#fff;">${escHtml(ev.event)}</span>${badge}</div>${actionBtn}</div>${ev.link ? `<a class="row-title" style="font-size:0.95em;" href="${escHtml(ev.link)}" target="_blank">${escHtml(ev.title)}</a>` : `<div class="row-title" style="font-size:0.95em;">${escHtml(ev.title)}</div>`}${ev.snippet ? `<div class="news-snippet" style="margin-top:0;">${escHtml(ev.snippet)}</div>` : ''}</div>`;
    };
    return `<div class="big-timeline-list" style="max-height:680px; overflow-y:auto; padding-right:6px;">${upcoming.length ? `<div class="big-tl-divider">🔥 오늘 · 다가오는 예정 일정 (${upcoming.length}건)</div>` + upcoming.map(renderRow).join('') : ''}<div class="big-tl-divider" style="color:var(--cyan); border-color:rgba(56,189,248,0.4); background:rgba(56,189,248,0.08);">📍 과거 발자취 (최근 ${activeTimelineDays}일 · 최신순 ${past.length}건)</div>${past.map(renderRow).join('')}</div>`;
}

function renderCalInspector(allEvents, eventsByDate) {
    const pane = document.getElementById('calInspectorPane'); if (!pane) return;
    if (selectedCalDate) {
        const dayEvs = (eventsByDate.get(selectedCalDate) || []).filter(e => activeCalRegion === 'ALL' || e.region === activeCalRegion);
        const dt = new Date(selectedCalDate + 'T00:00:00'), dowKor = ['일', '월', '화', '수', '목', '금', '토'][dt.getDay()] || '', [yy, mm, dd] = selectedCalDate.split('-');
        const cardsHtml = dayEvs.length ? dayEvs.map(ev => {
            const isPin = ev.kind === 'PIN', isYt = ev.kind === 'YT';
            const btnHtml = isPin ? (ev.builtIn ? '' : `<button class="btn" style="padding:1px 6px; font-size:0.72em; color:var(--red);" onclick="removeCustomStatusPin('${escJsAttr(ev.id)}')">✕ 삭제</button>`) : (isYt ? `<button class="btn" style="padding:2px 8px; font-size:0.73em; background:var(--green-dim); color:var(--green);" onclick="playInlineVideo('${ev.vid}', '${escJsAttr(ev.title)}')">▶ 바로재생</button>` : `<button class="btn btn-cyan" style="padding:2px 8px; font-size:0.73em;" onclick="openExternalReader('${escJsAttr(ev.read_url || ev.link)}', '${escJsAttr(ev.title)}', '${escJsAttr(ev.press)}', '${escJsAttr(ev.date_short)}')">📖 본문</button>`);
            const pressInfo = isPin ? (ev.dateLabel || selectedCalDate) : (ev.press_list && ev.press_list.length > 1 ? `${ev.press_list.slice(0, 3).join(' · ')} (+${ev.count - 1}건)` : (ev.press || ''));
            return `<div class="cal-detail-card ${isPin ? 'is-pin' : (isYt ? 'is-yt' : '')}"><div style="display:flex; justify-content:space-between; align-items:center; gap:5px;"><span class="badge b-topic" style="color:#fff;">${escHtml(ev.event)}</span>${btnHtml}</div>${ev.thumb ? `<div class="cal-yt-mini-thumb" style="height:86px; cursor:pointer;" onclick="playInlineVideo('${ev.vid}', '${escJsAttr(ev.title)}')"><img src="${ev.thumb}" alt="thumb"><div class="cal-yt-mini-play" style="font-size:1.3em;">▶</div></div>` : ''}${ev.link ? `<a class="row-title" style="font-size:0.86em;" href="${escHtml(ev.link)}" target="_blank">${escHtml(ev.title)}</a>` : `<div class="row-title" style="font-size:0.86em;">${escHtml(ev.title)}</div>`}${ev.snippet ? `<div class="news-snippet" style="margin-top:0;">${escHtml(ev.snippet)}</div>` : ''}<div style="font-size:0.72em; color:var(--muted);">${escHtml(pressInfo)}</div></div>`;
        }).join('') : `<div style="padding:18px 10px; text-align:center; font-size:0.8em; color:var(--muted); background:#0f1420; border-radius:9px;">이 날짜에 기록된 일정·발자취가 없습니다.</div>`;
        pane.innerHTML = `<div><div style="display:flex; justify-content:space-between; align-items:center; gap:6px; margin-bottom:8px;"><b style="color:#fff; font-size:0.95em;">📆 ${yy}.${mm}.${dd} (${dowKor}) · ${dayEvs.length}건</b><button class="btn" style="padding:2px 7px; font-size:0.72em;" onclick="selectCalDate('')">전체요약</button></div><div style="display:flex; flex-direction:column; gap:8px;">${cardsHtml}</div><button class="btn btn-cyan" style="width:100%; justify-content:center; margin-top:8px; padding:6px;" onclick="openPinDrawerForDate('${selectedCalDate}')">+ 이 날짜에 직접 핀 추가</button></div>`;
    } else {
        const recentStops = allEvents.filter(ev => ev.kind !== 'PIN').slice(0, 8);
        pane.innerHTML = `<div><div style="font-size:0.84em; font-weight:800; color:var(--cyan); margin-bottom:6px;">👆 달력 날짜 또는 지도 거점을 클릭하세요</div><div style="font-size:0.73em; color:var(--muted); margin-bottom:10px;">${activeCalRegion !== 'ALL' && REGION_META[activeCalRegion] ? `현재 필터: <b>${REGION_META[activeCalRegion].flag} ${REGION_META[activeCalRegion].name}</b>` : '최근 포착 거점 퀵 점프'}</div><div style="display:flex; flex-direction:column; gap:6px;">${recentStops.map(ev => `<div class="upcoming-mini-item" onclick="jumpToPinDate('${ev.isoDate}')"><div style="overflow:hidden;"><div style="font-size:0.78em; font-weight:700; color:#f1f5f9; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${ev.kind === 'YT' ? '🎬 ' : ''}${escHtml(ev.short_loc)}</div><div style="font-size:0.71em; color:var(--muted); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${escHtml(ev.title)}</div></div><span style="font-size:0.72em; color:var(--amber); font-weight:700; white-space:nowrap;">${escHtml(ev.isoDate.slice(5))}</span></div>`).join('') || '<div style="font-size:0.78em; color:var(--muted);">포착 데이터 없음</div>'}</div></div>`;
    }
}

function toggleExtraPanel(panelName) { activeExtraPanel = (activeExtraPanel === panelName) ? '' : panelName; renderStatusExtras(); }

function renderStatusExtras() {
    const qLow = activeKeywordFilter.toLowerCase(), seenNo = new Set(), statusDc = [];
    [...DC_POSTS, ...DC_PAGE2_POSTS].forEach(p => {
        if (!p || !p.title || seenNo.has(p.no) || p.no === 'ERR' || !STATUS_DC_REGEX.test(p.title)) return;
        if (qLow && !p.title.toLowerCase().includes(qLow)) return;
        seenNo.add(p.no); statusDc.push(p);
    });
    const sightings = (STATUS_FEEDS.sightings || []).filter(it => !qLow || (it.title || '').toLowerCase().includes(qLow) || (it.snippet || '').toLowerCase().includes(qLow));
    const dcCntEl = document.getElementById('extraDcCnt'), snsCntEl = document.getElementById('extraSnsCnt');
    if (dcCntEl) dcCntEl.textContent = statusDc.length;
    if (snsCntEl) snsCntEl.textContent = sightings.length;
    document.querySelectorAll('#statusExtraButtons .btn').forEach(b => b.classList.toggle('btn-cyan', b.getAttribute('data-extra') === activeExtraPanel));
    const body = document.getElementById('statusExtraBody'); if (!body) return;
    if (!activeExtraPanel) { body.style.display = 'none'; body.innerHTML = ''; return; }
    body.style.display = 'block';
    if (activeExtraPanel === 'DC') {
        body.innerHTML = `<ul class="feed-list" style="max-height:320px;">${statusDc.map(p => `<li class="feed-row"><div class="meta-row"><span>${escHtml(p.date)} · 조회 ${escHtml(p.views)} · <b style="color:var(--red);">추천 ${escHtml(p.upvotes)}</b></span><button class="btn" style="padding:1px 6px; font-size:0.71em;" onclick="manualArchiveDcPost('${escJsAttr(p.no)}')">+박제</button></div><a class="row-title" href="${escHtml(p.link)}" target="_blank">📍 ${escHtml(p.title)} <span style="color:var(--cyan);">${escHtml(p.comments)}</span></a></li>`).join('') || "<li class='feed-row' style='color:var(--muted);'>목격 글 없음</li>"}</ul>`;
    } else if (activeExtraPanel === 'SNS') {
        body.innerHTML = `<ul class="feed-list" style="max-height:320px;">${sightings.map(it => { const bCls = it.type === '카페' ? 'b-green' : (it.type === '인스타/SNS' ? 'b-purple' : (it.type === '블로그' ? 'b-pr' : 'b-gen')); return `<li class="feed-row"><div class="meta-row"><span class="badge ${bCls}">${escHtml(it.type)}</span><span><b>${escHtml(it.author)}</b> · ${escHtml(it.date)}</span></div><a class="row-title" href="${escHtml(it.link)}" target="_blank">${escHtml(it.title)}</a>${it.snippet ? `<div class="news-snippet">${escHtml(it.snippet)}</div>` : ''}</li>`; }).join('') || "<li class='feed-row' style='color:var(--muted);'>카페·블로그 글 없음</li>"}</ul>`;
    } else if (activeExtraPanel === 'TREND') {
        body.innerHTML = `<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px; flex-wrap:wrap; gap:6px;"><span class="badge b-gen" id="trendStatusBadge">연동 확인 중</span><div class="trend-legend"><span><i style="background:var(--cyan);"></i>백종원</span><span><i style="background:var(--amber);"></i>더본코리아</span><span><i style="background:var(--red);"></i>논란·고소·벌금</span></div></div><div id="naverTrendChartWrap"></div>`;
        renderNaverTrendChart();
    } else if (activeExtraPanel === 'LAUNCHER') {
        body.innerHTML = `<div style="display:flex; gap:8px; flex-wrap:wrap;"><button class="btn btn-gold" onclick="openSidePopup('https://www.instagram.com/paikscuisine_official/', 'ig_paik')">📸 @paikscuisine_official</button><button class="btn btn-gold" onclick="openSidePopup('https://www.instagram.com/mrpaik_/', 'ig_mrpaik')">📸 @mrpaik_ (LA트럭)</button><button class="btn btn-red" onclick="openSidePopup('https://www.youtube.com/@mr.paik_us_official/streams', 'yt_mrpaik')">🔴 Mr. Paik 라이브</button><button class="btn" onclick="openSidePopup('https://www.instagram.com/tbk.us/', 'ig_tbkus')">📸 @tbk.us</button><button class="btn" onclick="openSidePopup('https://www.instagram.com/hanshinpocha.duluth/', 'ig_duluth')">📸 둘루스 한신포차</button><button class="btn btn-cyan" onclick="openSidePopup('https://www.google.com/search?q=site:instagram.com+%22Paik+Jong+Won%22+OR+%22%EB%B0%B1%EC%A2%85%EC%9B%90%22&tbs=qdr:m', 'g_insta')">🔎 구글 인스타 1개월</button><button class="btn btn-cyan" onclick="openSidePopup('https://x.com/search?q=%EB%B0%B1%EC%A2%85%EC%9B%90%20(%EB%AF%B8%EA%B5%AD%20OR%20LA%20OR%20%EB%91%98%EB%A3%A8%EC%8A%A4%20OR%20%EB%AA%A9%EA%B2%A9)&f=live', 'x_live')">𝕏 실시간 목격</button></div>`;
    }
}

function renderNaverTrendChart() {
    const trend = STATUS_FEEDS.trend || { ok: false, series: [] };
    const badge = document.getElementById('trendStatusBadge'), wrap = document.getElementById('naverTrendChartWrap');
    if (!badge || !wrap) return;
    if (!trend.ok || !Array.isArray(trend.series) || !trend.series.length) {
        badge.className = 'badge b-pr'; badge.textContent = `미연동 (${trend.reason || '권한확인'})`;
        wrap.innerHTML = `<div style="font-size:0.8em; color:var(--muted); padding:8px;">DataLab 검색어트렌드 API 데이터를 불러오지 못했습니다.</div>`;
        return;
    }
    const dates = (trend.series[0].data || []).map(d => d.period); if (dates.length < 2) return;
    const dateIdxMap = new Map(dates.map((d, i) => [d, i])), colors = ['#38bdf8', '#fbbf24', '#ff4d6d'];
    const seriesValues = trend.series.slice(0, 3).map(s => {
        const vals = new Array(dates.length).fill(0);
        (s.data || []).forEach(pt => { const i = dateIdxMap.get(pt.period); if (i !== undefined) vals[i] = Number(pt.ratio) || 0; });
        let maxV = -1, maxI = 0; vals.forEach((v, i) => { if (v > maxV) { maxV = v; maxI = i; } });
        return { title: s.title, vals, peakDate: dates[maxI] || '' };
    });
    const W = 820, H = 140, padL = 30, padR = 14, padT = 12, padB = 22, plotW = W - padL - padR, plotH = H - padT - padB;
    const xAt = (i) => padL + (i / Math.max(1, dates.length - 1)) * plotW, yAt = (v) => padT + plotH - (Math.min(100, Math.max(0, v)) / 100) * plotH;
    let gridSvg = '', xAxisSvg = '', linesSvg = '';
    [0, 50, 100].forEach(val => { const y = yAt(val).toFixed(1); gridSvg += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="#1f2738" stroke-dasharray="3,3"/><text x="${padL - 5}" y="${Number(y) + 3}" fill="#64748b" font-size="9" text-anchor="end">${val}</text>`; });
    Array.from(new Set([0, Math.floor(dates.length / 2), dates.length - 1])).forEach(i => { xAxisSvg += `<text x="${xAt(i).toFixed(1)}" y="${H - 5}" fill="#94a3b8" font-size="10" text-anchor="middle">${dates[i].slice(5)}</text>`; });
    seriesValues.forEach((sv, idx) => { linesSvg += `<polyline fill="none" stroke="${colors[idx]}" stroke-width="${idx === 0 ? 2.1 : 1.6}" points="${sv.vals.map((v, i) => `${xAt(i).toFixed(1)},${yAt(v).toFixed(1)}`).join(' ')}"/>`; });
    badge.className = 'badge b-green'; badge.textContent = `🟢 최근 ${dates.length}일 (${dates[0].slice(5)} ~ ${dates[dates.length - 1].slice(5)})`;
    wrap.innerHTML = `<div class="trend-svg-box"><svg viewBox="0 0 ${W} ${H}" style="width:100%; height:140px; display:block;">${gridSvg}${linesSvg}${xAxisSvg}</svg></div><div class="trend-summary-row"><span>🔥 백종원 피크: <b style="color:var(--cyan);">${seriesValues[0].peakDate}</b></span><span>🚨 논란·고소 피크: <b style="color:var(--red);">${seriesValues[2] ? seriesValues[2].peakDate : '-'}</b></span></div>`;
}

function renderStatusRadar() {
    ensureStatusCalendarShell();
    const allUnfiltered = getAllCalendarEvents(true), filteredEvents = getAllCalendarEvents(false);
    renderFlightRadarMap(allUnfiltered);
    renderNextMissionCard();
    renderPassportStampBar(allUnfiltered);
    const eventsByDate = new Map();
    allUnfiltered.forEach(ev => { if (!eventsByDate.has(ev.isoDate)) eventsByDate.set(ev.isoDate, []); eventsByDate.get(ev.isoDate).push(ev); });
    const subNav = document.getElementById('calSubNavBar'), stage = document.getElementById('calMainStage');
    const quickMonths = [];
    for (let offset = 1; offset >= -3; offset--) {
        const d = new Date(NOW_LOCAL.getFullYear(), NOW_LOCAL.getMonth() + offset, 1);
        quickMonths.push({ y: d.getFullYear(), m: d.getMonth() + 1 });
    }
    if (statusViewMode === 'MONTH') {
        subNav.innerHTML = `<div class="cal-month-nav"><button class="btn" onclick="shiftCalMonth(-1)">◀ 이전달</button><span class="cal-month-title">${calYear}년 ${calMonth}월</span><button class="btn" onclick="shiftCalMonth(1)">다음달 ▶</button><button class="btn btn-gold" style="padding:3px 9px; font-size:0.75em;" onclick="jumpCalMonth(${NOW_LOCAL.getFullYear()}, ${NOW_LOCAL.getMonth() + 1})">오늘</button></div><div class="tab-pills">${quickMonths.map(qm => `<button class="tab-pill ${qm.y === calYear && qm.m === calMonth ? 'active' : ''}" onclick="jumpCalMonth(${qm.y}, ${qm.m})">${qm.y !== NOW_LOCAL.getFullYear() ? `${String(qm.y).slice(2)}.` : ''}${qm.m}월</button>`).join('')}</div>`;
        stage.innerHTML = buildSingleMonthHtml(calYear, calMonth, eventsByDate, false);
    } else if (statusViewMode === 'QUARTER') {
        subNav.innerHTML = `<span style="font-size:0.82em; color:var(--sub); font-weight:700;">🗓️ 다음달 예정 ~ 최근 3개월 비주얼 캘린더 연속 보기</span><span class="badge b-green">필터 결과 ${filteredEvents.length}건</span>`;
        stage.innerHTML = quickMonths.slice(0, 4).map(qm => buildSingleMonthHtml(qm.y, qm.m, eventsByDate, true)).join('');
    } else {
        subNav.innerHTML = `<div class="tab-pills"><button class="tab-pill ${activeTimelineDays === 30 ? 'active' : ''}" onclick="setTimelineDays(30)">📅 최근 1개월 (30일)</button><button class="tab-pill ${activeTimelineDays === 90 ? 'active' : ''}" onclick="setTimelineDays(90)">🗓️ 최근 3개월 (90일)</button></div><span style="font-size:0.78em; color:var(--muted);">예정 일정 + 과거 발자취 수직 연표</span>`;
        stage.innerHTML = buildBigTimelineHtml(filteredEvents);
    }
    renderCalInspector(filteredEvents, eventsByDate);
    renderStatusExtras();
    const navCnt = document.getElementById('navStatusCount');
    if (navCnt) navCnt.textContent = `${filteredEvents.length}건`;
}


// =============================================================================
// 🏛️ V34 모욕죄 국회청원 LIVE 미션 게이지 & 📡 상단 라이브 속보 티커
// =============================================================================
let livePetitionState = { ...PETITION_DATA };

function getEffectivePetitionState() {
    const manual = loadStored(PETITION_MANUAL_KEY, null);
    let count = Number(livePetitionState.count) || 27343;
    let sourceLabel = livePetitionState.live ? '🟢 국회 LIVE' : '📌 기준 스냅샷';
    let updatedAt = livePetitionState.updatedAt || '2026-12-27';
    if (manual && Number(manual.count) > 0) {
        if (!livePetitionState.live || Number(manual.count) >= count) {
            count = Number(manual.count);
            sourceLabel = '✏️ 수동 최신화';
            updatedAt = manual.updatedAt || updatedAt;
        }
    }
    const goal = Number(livePetitionState.goal) || 50000;
    const pct = Math.min(100, (count / goal) * 100);
    const remain = Math.max(0, goal - count);

    const nowMs = Date.now();
    const startMs = new Date((livePetitionState.startDate || '2026-12-14') + 'T00:00:00+09:00').getTime();
    const endMs = new Date((livePetitionState.endDate || '2027-01-13') + 'T23:59:59+09:00').getTime();
    const remainDays = Math.max(0.1, (endMs - nowMs) / 86400000);
    const remainDaysInt = Math.max(0, Math.ceil((endMs - nowMs) / 86400000));
    const elapsedDays = Math.max(1, (nowMs - startMs) / 86400000);

    const needPerDay = remain > 0 ? Math.ceil(remain / remainDays) : 0;
    // 최근 중반 페이스 추정: 12/24 20:32 (25,245명) 대비 증가율 우선 사용
    const midRefMs = new Date('2026-12-24T20:32:00+09:00').getTime();
    let recentPace = Math.round(count / elapsedDays);
    if (nowMs > midRefMs + 43200000 && count > 25245) {
        recentPace = Math.round((count - 25245) / ((nowMs - midRefMs) / 86400000));
    }
    const projected = Math.min(99999, Math.round(count + recentPace * remainDays));
    return {
        ...livePetitionState,
        count, goal, pct, remain, remainDaysInt, needPerDay, recentPace, projected, sourceLabel, updatedAt
    };
}

function togglePetitionManualEdit() {
    const box = document.getElementById('petitionEditBox');
    if (!box) return;
    box.classList.toggle('open');
    const inp = document.getElementById('petitionManualInput');
    if (box.classList.contains('open') && inp) {
        inp.value = String(getEffectivePetitionState().count);
        inp.focus();
    }
}

function saveManualPetitionCount() {
    const inp = document.getElementById('petitionManualInput');
    if (!inp) return;
    const val = parseInt(String(inp.value).replace(/[^0-9]/g, ''), 10);
    if (!val || val < 100 || val > 500000) {
        alert('올바른 청원 동의자 수(숫자)를 입력해 주세요.');
        return;
    }
    localStorage.setItem(PETITION_MANUAL_KEY, JSON.stringify({ count: val, updatedAt: nowShortStamp() }));
    renderPetitionWidget();
    renderSignalTicker();
}

async function refreshPetitionLive() {
    if (window.location.protocol === 'file:') {
        togglePetitionManualEdit();
        return;
    }
    const btn = document.getElementById('btnRefreshPetition');
    if (btn) btn.textContent = '⏳ 조회중...';
    try {
        const res = await fetch(`${window.location.pathname}?action=petition`);
        if (res.ok) {
            const d = await res.json();
            if (d && d.count) livePetitionState = d;
            if (!d.live) {
                alert('국회 서버 응답이 차단/지연되어 자동 갱신에 실패했습니다. [✏️ 수치 갱신]으로 즉시 반영할 수 있습니다.');
            }
        }
    } catch (e) {}
    renderPetitionWidget();
    renderSignalTicker();
}

function renderPetitionWidget() {
    const p = getEffectivePetitionState();
    const ddayTxt = p.remainDaysInt > 0 ? `D-${p.remainDaysInt}` : '마감';
    const pctFixed = p.pct.toFixed(1);

    // 1) 사이드바 미니 위젯 갱신
    const rCnt = document.getElementById('railPetitionCount');
    const rPct = document.getElementById('railPetitionPct');
    const rBar = document.getElementById('railPetitionBar');
    const rDday = document.getElementById('railPetitionDday');
    if (rCnt) rCnt.textContent = `${p.count.toLocaleString()}명`;
    if (rPct) rPct.textContent = `${pctFixed}%`;
    if (rBar) rBar.style.width = `${p.pct}%`;
    if (rDday) rDday.textContent = ddayTxt;

    // 2) 통합 상황실 전용 미션 카드 갱신
    const card = document.getElementById('petitionMissionCard');
    if (!card) return;
    const verdictBadge = p.count >= p.goal
        ? '<span class="badge b-green">🎉 5만명 돌파 · 국회 회부 확정!</span>'
        : (p.projected >= p.goal
            ? '<span class="badge b-green">🔥 현 페이스 달성 가능권</span>'
            : (p.projected >= 40000
                ? '<span class="badge b-pr">⚡ 외부 화력(+1만) 시 돌파권</span>'
                : '<span class="badge b-risk">🚨 대형 커뮤니티·언론 결집 필수</span>'));

    card.innerHTML = `
        <div class="petition-top">
            <div class="petition-title-row">
                <span style="font-size:0.95em; font-weight:900; color:#fff;">🏛️ 형법 제311조 모욕죄 폐지·개정 국회청원</span>
                <span class="badge b-risk">${ddayTxt} (${escHtml(p.endDate)} 마감)</span>
                ${verdictBadge}
                <span class="badge b-topic" style="font-size:0.71em;">${escHtml(p.sourceLabel)} · ${escHtml(p.updatedAt)}</span>
            </div>
            <div style="display:flex; gap:5px; flex-wrap:wrap;">
                <button id="btnRefreshPetition" class="btn" style="padding:3px 8px; font-size:0.74em;" onclick="refreshPetitionLive()">🔄 LIVE 조회</button>
                <button class="btn btn-gold" style="padding:3px 8px; font-size:0.74em;" onclick="togglePetitionManualEdit()">✏️ 수치 갱신</button>
                <a class="btn btn-cyan" style="padding:3px 9px; font-size:0.74em;" href="${escHtml(p.url)}" target="_blank">청원 바로가기 ↗</a>
            </div>
        </div>
        <div class="petition-edit-box" id="petitionEditBox">
            <span style="font-size:0.76em; color:var(--cyan); font-weight:700;">현재 동의자 수 직접 입력:</span>
            <input type="number" id="petitionManualInput" class="kw-input" style="max-width:150px;" placeholder="예: 28500" onkeydown="if(event.key==='Enter') saveManualPetitionCount()">
            <button class="btn btn-cyan" style="padding:4px 10px; font-size:0.76em;" onclick="saveManualPetitionCount()">저장</button>
            <button class="btn" style="padding:4px 8px; font-size:0.74em;" onclick="togglePetitionManualEdit()">닫기</button>
        </div>
        <div class="petition-gauge-wrap">
            <div class="petition-milestone" style="left:50%;" title="50% (25,000명)"></div>
            <div class="petition-milestone" style="left:80%;" title="80% (40,000명 · 막판 결집선)"></div>
            <div class="petition-gauge-fill" style="width:${Math.max(2, p.pct)}%;"></div>
            <div class="petition-gauge-label">${p.count.toLocaleString()} / ${p.goal.toLocaleString()}명 (${pctFixed}%)</div>
        </div>
        <div class="petition-metrics">
            <div class="pet-stat-box"><span class="pet-stat-lbl">목표까지 잔여</span><span class="pet-stat-val" style="color:var(--amber);">-${p.remain.toLocaleString()}명</span></div>
            <div class="pet-stat-box"><span class="pet-stat-lbl">달성 필요 속도</span><span class="pet-stat-val" style="color:var(--cyan);">+${p.needPerDay.toLocaleString()}명/일</span></div>
            <div class="pet-stat-box"><span class="pet-stat-lbl">최근 추정 페이스</span><span class="pet-stat-val" style="color:${p.recentPace >= p.needPerDay ? 'var(--green)' : 'var(--red)'};">약 +${p.recentPace.toLocaleString()}명/일</span></div>
            <div class="pet-stat-box"><span class="pet-stat-lbl">현 페이스 마감 예상</span><span class="pet-stat-val" style="color:${p.projected >= p.goal ? 'var(--green)' : '#f8fafc'};">약 ${p.projected.toLocaleString()}명 (${Math.min(100, Math.round((p.projected / p.goal) * 100))}%)</span></div>
        </div>
    `;
}

function renderSignalTicker() {
    const track = document.getElementById('signalTickerTrack');
    if (!track) return;
    const p = getEffectivePetitionState();
    const stockEl = document.getElementById('currentStockPrice');
    const stockTxt = stockEl ? stockEl.textContent : '-';
    const battleTxt = (document.getElementById('navBattleScore') || {}).textContent || 'VS';
    const verdictTxt = (document.getElementById('battleVerdictChip') || {}).textContent || '집계중';
    const mrPaik = YT_CHANNELS.find(c => c.key === 'MRPAIK');
    const mrSubs = mrPaik ? (mrPaik.subs_text || formatSubsKo(mrPaik.subs_num)) : '-';

    const topRisk = [];
    for (const item of NEWS_ITEMS) {
        const res = classifyNewsItem(item);
        if (res.cat === 'RISK') {
            topRisk.push(item);
            if (topRisk.length >= 2) break;
        }
    }

    const parts = [
        `<span class="ticker-item" onclick="switchView('finance')">📉 더본코리아 <b style="color:var(--cyan);">${escHtml(stockTxt)}</b></span>`,
        `<span class="ticker-item" onclick="switchView('overview')">🏛️ 모욕죄 청원 <b style="color:var(--green);">${p.count.toLocaleString()}명 (${p.pct.toFixed(1)}%)</b> · <b style="color:var(--red);">D-${p.remainDaysInt}</b></span>`,
        `<span class="ticker-item" onclick="switchView('youtube')">🥊 12R 배틀 <b style="color:var(--amber);">${escHtml(battleTxt)}</b> (${escHtml(verdictTxt)})</span>`,
        `<span class="ticker-item" onclick="scrollToYtChannel('MRPAIK','OFFICIAL')">👻 Mr. Paik 구독 <b style="color:var(--red);">${escHtml(mrSubs)}</b></span>`
    ];
    topRisk.forEach(r => {
        parts.push(`<span class="ticker-item" onclick="openArticleReader(${r._idx})">🚨 <b style="color:#fda4af;">[${escHtml(r.press)}]</b> ${escHtml(r.title.slice(0, 44))}${r.title.length > 44 ? '…' : ''}</span>`);
    });

    const joined = parts.join('<span class="ticker-sep">│</span>');
    track.innerHTML = joined + '<span class="ticker-sep">│</span>' + joined;
}

// =============================================================================
// 🥊 V34 유튜브 12R 전장 · 전 채널 구독자 전광판 · 썸네일 바둑판 · 전 채널 RYD
// =============================================================================
let rydRunSeq = 0;
let rydIsFetching = false;
let commentRunSeq = 0;

function nowShortStamp() {
    const d = new Date();
    const p = (n) => String(n).padStart(2, '0');
    return `${p(d.getMonth() + 1)}/${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`;
}

// 기준점 대비 구독자 증감 추적 (새로고침 반복으로 0 초기화되지 않도록 기준 유지 + 수동 리셋)
function initYoutubeSubsTracker() {
    const stored = loadStored(YT_SUBS_SNAP_KEY, null);
    const baseCounts = (stored && stored.counts && typeof stored.counts === 'object') ? { ...stored.counts } : {};
    let changed = !(stored && stored.savedAt);
    ytSubsPrevTime = (stored && stored.savedAt) ? stored.savedAt : nowShortStamp();
    ytSubsDiffMap = {};

    YT_CHANNELS.forEach(ch => {
        const cur = Number(ch.subs_num) || 0;
        if (cur <= 0) return;
        if (typeof baseCounts[ch.key] === 'number' && baseCounts[ch.key] > 0) {
            ytSubsDiffMap[ch.key] = cur - baseCounts[ch.key];
        } else {
            baseCounts[ch.key] = cur;
            ytSubsDiffMap[ch.key] = null;
            changed = true;
        }
    });

    if (changed && Object.keys(baseCounts).length > 0) {
        localStorage.setItem(YT_SUBS_SNAP_KEY, JSON.stringify({ savedAt: ytSubsPrevTime, counts: baseCounts }));
    }
}

function resetYoutubeSubsBaseline() {
    const counts = {};
    YT_CHANNELS.forEach(ch => {
        const cur = Number(ch.subs_num) || 0;
        if (cur > 0) counts[ch.key] = cur;
    });
    ytSubsPrevTime = nowShortStamp();
    localStorage.setItem(YT_SUBS_SNAP_KEY, JSON.stringify({ savedAt: ytSubsPrevTime, counts }));
    ytSubsDiffMap = {};
    YT_CHANNELS.forEach(ch => { if (counts[ch.key]) ytSubsDiffMap[ch.key] = 0; });
    renderYoutubeSubsStrip();
    renderYtArena();
}

function buildSubsDeltaHtml(delta, isCritic) {
    if (delta === null || delta === undefined) return `<span class="yt-sub-delta flat">기준저장</span>`;
    if (delta === 0) return `<span class="yt-sub-delta flat">변동 0</span>`;
    const absTxt = formatSubsKo(Math.abs(delta)).replace('명', '');
    if (delta > 0) return `<span class="yt-sub-delta ${isCritic ? 'up-good' : 'up'}" title="기준 시점 대비 +${delta.toLocaleString()}명">▲+${absTxt}</span>`;
    return `<span class="yt-sub-delta down" title="기준 시점 대비 ${delta.toLocaleString()}명 (이탈/회수)">▼-${absTxt}</span>`;
}

function scrollToYtChannel(chKey, group) {
    if (ytArenaMode === 'SEARCH' || (ytArenaMode === 'OFFICIAL_FULL' && group !== 'OFFICIAL') || (ytArenaMode === 'CRITIC_FULL' && group !== 'CRITIC')) {
        switchYtArenaMode('VERSUS');
    }
    const el = document.getElementById('yt-ch-' + chKey);
    if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

function buildChannelHealthChip(ch) {
    const vids = ch.videos || [];
    if (!vids.length) return '';
    const liveCnt = vids.filter(v => v.is_live_now).length;
    if (liveCnt > 0) return '<span class="ch-health-chip ch-health-ghost">🔴 실시간 송출중</span>';

    const longVids = vids.filter(v => !v.is_short).slice(0, 5);
    const sample = longVids.length ? longVids : vids.slice(0, 5);
    let sumVw = 0, rawL = 0, rawD = 0, adSusCnt = 0;
    sample.forEach(v => {
        const vw = getVideoViewsNum(v);
        sumVw += vw;
        const s = calcVideoRydSummary(v.vid);
        if (s) {
            rawL += s.rawL; rawD += s.rawD;
            if (vw >= 100000 && !s.likesHidden && s.estL > 0 && (s.estL / vw) < 0.002) adSusCnt++;
        }
    });
    const avgVw = sumVw / sample.length;
    const subs = Number(ch.subs_num) || 0;
    const rawTot = rawL + rawD;
    const pct = rawTot > 0 ? (rawL / rawTot) * 100 : null;

    if (adSusCnt >= 1) return '<span class="ch-health-chip ch-health-ad" title="조회수 10만+ 대비 좋아요 0.2% 미만 영상 포착">💸 인스트림 광고의심</span>';
    if (pct !== null && pct < 20 && rawTot >= 20) return `<span class="ch-health-chip ch-health-ghost" title="표본 긍정률 ${pct.toFixed(1)}%">👎 민심 붕괴 (${pct.toFixed(0)}%)</span>`;
    if (subs >= 10000 && avgVw < subs * 0.12 && sample.some(v => (v._age_min || 999999) < 20160 && getVideoViewsNum(v) < 3000)) {
        return '<span class="ch-health-chip ch-health-ghost" title="구독자 대비 최신 조회수 극저">👻 유령구독 의심</span>';
    }
    if (pct !== null && pct >= 85 && avgVw >= 30000) return `<span class="ch-health-chip ch-health-hot">🔥 오가닉 강세 (${pct.toFixed(0)}%)</span>`;
    return `<span class="ch-health-chip ch-health-idle">평균 ${fmtNumKo(Math.round(avgVw))}뷰</span>`;
}

function isAdSuspectVideo(v) {
    const vw = getVideoViewsNum(v);
    const s = calcVideoRydSummary(v.vid);
    if (!s || vw < 100000 || s.likesHidden || s.estL <= 0) return null;
    const ratioPct = (s.estL / vw) * 100;
    return ratioPct < 0.2 ? ratioPct : null;
}

function setYtSortMode(mode) {
    ytSortMode = mode || 'LATEST';
    renderYtArena();
}

function sortChannelVideos(vids) {
    const arr = [...vids];
    if (ytSortMode === 'VIEWS') {
        arr.sort((a, b) => getVideoViewsNum(b) - getVideoViewsNum(a));
    } else if (ytSortMode === 'DISLIKES') {
        arr.sort((a, b) => {
            const sa = calcVideoRydSummary(a.vid), sb = calcVideoRydSummary(b.vid);
            const da = sa ? (sa.rawD * 10 + sa.estD) : 0;
            const db = sb ? (sb.rawD * 10 + sb.estD) : 0;
            return db - da;
        });
    } else if (ytSortMode === 'GHOST') {
        const ghostScore = (v) => {
            const vw = getVideoViewsNum(v);
            const c = calcCommentDensity(v);
            const s = calcVideoRydSummary(v.vid);
            let sc = 0;
            if (isAdSuspectVideo(v) !== null) sc += 500;
            if (c && c.disabled) sc += 300;
            else if (c && vw >= 15000 && c.per10k < 4.5) sc += 250 + (5 - c.per10k) * 30;
            if (s && s.pct !== null && s.pct < 30) sc += (100 - s.pct);
            return sc;
        };
        arr.sort((a, b) => ghostScore(b) - ghostScore(a));
    }
    return arr;
}

function renderYoutubeSubsStrip() {
    const box = document.getElementById('ytSubsStrip'); if (!box) return;
    const ordered = [...YT_CHANNELS.filter(c => c.group === 'OFFICIAL'), ...YT_CHANNELS.filter(c => c.group === 'CRITIC')];
    const cardsHtml = ordered.map(ch => {
        const isCritic = ch.group === 'CRITIC';
        const curNum = Number(ch.subs_num) || 0;
        const valTxt = ch.subs_text || (curNum > 0 ? formatSubsKo(curNum) : '조회실패');
        const delta = ytSubsDiffMap[ch.key];
        const isHighlight = ch.key === 'MRPAIK' || (typeof delta === 'number' && Math.abs(delta) >= 100);
        const liveCnt = (ch.videos || []).filter(v => v.is_live_now).length;
        return `
        <div class="yt-sub-card ${isCritic ? 'is-critic' : 'is-official'} ${isHighlight ? 'is-highlight' : ''}" onclick="scrollToYtChannel('${ch.key}', '${ch.group}')" title="클릭 시 해당 채널 영역으로 이동">
            <div class="yt-sub-name">${isCritic ? '⚡' : '🛡️'} ${escHtml(ch.name)}</div>
            <div class="yt-sub-val-row">
                <span class="yt-sub-val">${escHtml(valTxt)}</span>
                ${curNum > 0 ? buildSubsDeltaHtml(delta, isCritic) : '<span class="yt-sub-delta flat">-</span>'}
            </div>
            <div class="yt-sub-meta">
                <span>${liveCnt ? '<b style="color:var(--red);">🔴 LIVE 중</b>' : (ch.video_count_text ? `영상 ${escHtml(ch.video_count_text)}` : `수집 ${(ch.videos || []).length}편`)}</span>
                <span>${(ch.videos || []).filter(v => !v.is_short).length}롱/${(ch.videos || []).filter(v => v.is_short).length}숏</span>
            </div>
            ${buildChannelHealthChip(ch)}
        </div>`;
    }).join('');

    box.innerHTML = `
        <div class="yt-subs-head">
            <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
                <b style="color:#fff;">📊 전 채널 구독자 추적기</b>
                <span class="badge b-gen">기준: ${escHtml(ytSubsPrevTime || '방금')} 대비</span>
                <span style="font-size:0.86em; color:var(--muted);">카드 클릭 시 채널 점프 · Mr. Paik 급등/회수 감시</span>
            </div>
            <button class="btn" style="padding:2px 8px; font-size:0.88em;" onclick="resetYoutubeSubsBaseline()">↺ 기준점을 현재로 재설정</button>
        </div>
        <div class="yt-subs-grid">${cardsHtml}</div>`;
}

function isOznBaekVideo(v) { return /백종원|더본|쌈밥|대패|모욕죄|변호사|정솔|연돈|볼카츠|고소|빽다방|홍콩반점|예산|흑백|국감|점주|가맹|프랜차이즈|골목|빽햄|원산지|위생|농지|신공|종토방|펨코|청원/.test(v.title || ''); }
function isMrStoryThebornVideo(v) { return /백종원|더본|홍콩반점|빽다방|빽햄|빽라면|빽짜장|빽보이|연돈|역전우동|새마을|한신포차|tbk|인생\s*목뼈|스페셜\s*한판/i.test(v.title || ''); }
function getVideoViewsNum(v) { const r = RYD_DATA[v.vid]; return Math.max(Number(v.views_num) || 0, (r && r.ok) ? (Number(r.viewCount) || 0) : 0); }

function calcVideoRydSummary(vid) {
    const r = RYD_DATA[vid]; if (!r || !r.ok) return null;
    const rawL = Number(r.rawLikes) || 0, rawD = Number(r.rawDislikes) || 0;
    const estL = Number(r.likes) || 0, estD = Number(r.dislikes) || 0;
    const rawTot = rawL + rawD, estTot = estL + estD;
    const rawPct = rawTot > 0 ? (rawL / rawTot) * 100 : null;
    const estPct = estTot > 0 ? (estL / estTot) * 100 : null;
    const pct = rawPct !== null ? rawPct : estPct;
    return { rawL, rawD, rawTot, estL, estD, estTot, rawPct, estPct, pct, likesHidden: (estL === 0 && rawTot > 0) };
}

function calcCommentDensity(v) {
    const c = YT_COMMENTS[v.vid]; if (!c || !c.ok || v.is_live_now) return null;
    const vw = getVideoViewsNum(v);
    return { comments: c.comments, raw: c.raw, disabled: !!c.disabled, per10k: vw > 0 ? (c.comments / (vw / 10000)) : 0 };
}

function getAllTrackedYoutubeVideos() {
    const map = new Map();
    YT_CHANNELS.forEach(ch => (ch.videos || []).forEach(v => { if (v.vid && !map.has(v.vid)) map.set(v.vid, v); }));
    YT_SEARCH.forEach(v => { if (v.vid && !map.has(v.vid)) map.set(v.vid, v); });
    return Array.from(map.values());
}

function getBattleVideoSlices() {
    const oznCh = YT_CHANNELS.find(c => c.key === 'OZN'), paikCh = YT_CHANNELS.find(c => c.key === 'PAIK');
    let oznVids = (oznCh && oznCh.videos) ? [...oznCh.videos] : [], paikVids = (paikCh && paikCh.videos) ? [...paikCh.videos] : [];
    if (battleScope === 'BAEK_ONLY') { const onlyBaek = oznVids.filter(isOznBaekVideo); if (onlyBaek.length > 0) oznVids = onlyBaek; }
    else if (battleScope === 'SHORT4') { oznVids = oznVids.slice(0, 4); paikVids = paikVids.slice(0, 4); }
    return { oznVids, paikVids };
}

function renderBattleScoreboard() {
    const { oznVids, paikVids } = getBattleVideoSlices();
    const agg = (vids) => {
        let totalViews = 0, rawL = 0, rawD = 0, rydOkCnt = 0, aceVid = null, aceViews = -1;
        let totalComments = 0, commentViewsSum = 0;
        vids.forEach(v => {
            const vw = getVideoViewsNum(v); totalViews += vw;
            if (vw > aceViews) { aceViews = vw; aceVid = v; }
            const s = calcVideoRydSummary(v.vid); if (s) { rydOkCnt++; rawL += s.rawL; rawD += s.rawD; }
            const c = calcCommentDensity(v); if (c) { totalComments += c.comments; commentViewsSum += vw; }
        });
        const avgViews = vids.length ? Math.round(totalViews / vids.length) : 0, rawTot = rawL + rawD;
        return {
            count: vids.length, totalViews, avgViews, rawL, rawD, rawTot,
            approvalPct: rawTot > 0 ? (rawL / rawTot) * 100 : null,
            likesPer10k: totalViews > 0 ? (rawL / (totalViews / 10000)) : 0,
            commentsPer10k: commentViewsSum > 0 ? (totalComments / (commentViewsSum / 10000)) : null,
            totalComments, rydOkCnt, aceVid, aceViews: Math.max(0, aceViews)
        };
    };

    const O = agg(oznVids), P = agg(paikVids);
    if (!rydIsFetching) {
        const allTracked = getAllTrackedYoutubeVideos();
        const allOk = allTracked.filter(v => RYD_DATA[v.vid] && RYD_DATA[v.vid].ok).length;
        const statusBadge = document.getElementById('rydStatusBadge');
        if (statusBadge) {
            statusBadge.className = `badge ${allOk === allTracked.length && allTracked.length > 0 ? 'b-green' : 'b-pr'}`;
            statusBadge.textContent = allOk === allTracked.length ? `🟢 전 채널 RYD ${allOk}편 완료` : `RYD ${allOk}/${allTracked.length}편 (12R 표본 ${(O.rawTot + P.rawTot).toLocaleString()}명)`;
        }
    }

    const oAppNum = O.approvalPct !== null ? O.approvalPct : 0, pAppNum = P.approvalPct !== null ? P.approvalPct : 0;
    const oAppStr = O.approvalPct !== null ? oAppNum.toFixed(1) + '%' : '-', pAppStr = P.approvalPct !== null ? pAppNum.toFixed(1) + '%' : '-';
    document.getElementById('oznHudPct').textContent = oAppStr; document.getElementById('paikHudPct').textContent = pAppStr;
    document.getElementById('oznHpBar').style.width = Math.max(4, oAppNum) + '%'; document.getElementById('paikHpBar').style.width = Math.max(4, pAppNum) + '%';
    document.getElementById('oznHudStats').innerHTML = `<span>비교 <b>${O.count}편</b> · 평균 <b>${fmtNumKo(O.avgViews)}</b></span><span>표본 👍<b>${O.rawL.toLocaleString()}</b> / 👎<b>${O.rawD.toLocaleString()}</b></span>`;
    document.getElementById('paikHudStats').innerHTML = `<span>비교 <b>${P.count}편</b> · 평균 <b>${fmtNumKo(P.avgViews)}</b></span><span>표본 👍<b>${P.rawL.toLocaleString()}</b> / 👎<b>${P.rawD.toLocaleString()}</b></span>`;

    let oScore = 0, pScore = 0;
    const judge = (oW, pW) => oW ? (oScore++, ['🟢 오재나 WIN', 'rw-ozn']) : (pW ? (pScore++, ['🔴 백종원 WIN', 'rw-paik']) : ['🟡 집계중', 'rw-draw']);
    const [r1L, r1C] = judge(O.avgViews > P.avgViews, P.avgViews > O.avgViews), r1S = Math.round((O.avgViews / ((O.avgViews + P.avgViews) || 1)) * 100);
    const [r2L, r2C] = judge(oAppNum > pAppNum, pAppNum > oAppNum), r2S = Math.round((oAppNum / ((oAppNum + pAppNum) || 1)) * 100);
    const [r3L, r3C] = judge(O.likesPer10k > P.likesPer10k, P.likesPer10k > O.likesPer10k), r3S = Math.round((O.likesPer10k / ((O.likesPer10k + P.likesPer10k) || 1)) * 100);
    const [r4L, r4C] = judge(O.rawD < P.rawD, P.rawD < O.rawD), r4S = Math.round((O.rawD / ((O.rawD + P.rawD) || 1)) * 100);
    const [r5L, r5C] = judge(O.aceViews > P.aceViews, P.aceViews > O.aceViews), r5S = Math.round((O.aceViews / ((O.aceViews + P.aceViews) || 1)) * 100);
    const oC = O.commentsPer10k, pC = P.commentsPer10k;
    const [r6L, r6C] = (oC !== null && pC !== null) ? judge(oC > pC, pC > oC) : ['⏳ 스캔중', 'rw-draw'];
    const r6S = (oC !== null && pC !== null) ? Math.round((oC / ((oC + pC) || 1)) * 100) : 50;
    const r6Ratio = (oC !== null && pC !== null && pC > 0) ? `오재나 밀도 ${(oC / pC).toFixed(1)}배` : '유령 조회수 판독';

    document.getElementById('roundScorePill').innerHTML = `<span style="color:var(--green);">${oScore}</span> : <span style="color:var(--red);">${pScore}</span>`;
    document.getElementById('navBattleScore').textContent = `${oScore}:${pScore}`;
    document.getElementById('kpiBattleScoreTag').textContent = `스코어 ${oScore}:${pScore} ↗`;
    const vEl = document.getElementById('battleVerdictChip');
    if (oScore >= 5) { vEl.className = 'verdict-chip b-green'; vEl.textContent = '🏆 오재나 압도적 KO'; }
    else if (oScore > pScore) { vEl.className = 'verdict-chip b-green'; vEl.textContent = '🥊 오재나 판정 우세'; }
    else if (pScore > oScore) { vEl.className = 'verdict-chip b-risk'; vEl.textContent = '💸 백종원 스폰서 우세'; }
    else { vEl.className = 'verdict-chip b-pr'; vEl.textContent = '🔥 팽팽한 접전'; }

    document.getElementById('roundsGrid').innerHTML = `
        <div class="round-card"><div class="round-head"><span>R1. 편당 평균 화력</span><span class="round-win-pill ${r1C}">${r1L}</span></div><div class="round-vals"><span style="color:var(--green);">${fmtNumKo(O.avgViews)}</span><span style="color:var(--red);">${fmtNumKo(P.avgViews)}</span></div><div class="tug-bar"><span class="tug-mid-mark"></span><div style="width:${r1S}%; background:var(--green);"></div><div style="width:${100 - r1S}%; background:var(--red);"></div></div><div class="round-foot"><span>총 ${fmtNumKo(O.totalViews)}</span><span>${(O.avgViews && P.avgViews) ? (O.avgViews >= P.avgViews ? `오재나 ${(O.avgViews / P.avgViews).toFixed(1)}배` : `백종원 ${(P.avgViews / O.avgViews).toFixed(1)}배`) : '-'}</span></div></div>
        <div class="round-card"><div class="round-head"><span>R2. RYD 민심 긍정률</span><span class="round-win-pill ${r2C}">${r2L}</span></div><div class="round-vals"><span style="color:var(--green);">${oAppStr}</span><span style="color:var(--red);">${pAppStr}</span></div><div class="tug-bar"><span class="tug-mid-mark"></span><div style="width:${r2S}%; background:var(--green);"></div><div style="width:${100 - r2S}%; background:var(--red);"></div></div><div class="round-foot"><span>${(oAppNum && pAppNum) ? `${Math.abs(oAppNum - pAppNum).toFixed(1)}%p 격차` : '-'}</span><span>표본 ${(O.rawTot + P.rawTot).toLocaleString()}명</span></div></div>
        <div class="round-card"><div class="round-head"><span>R3. 화력 순도 (1만뷰당 👍)</span><span class="round-win-pill ${r3C}">${r3L}</span></div><div class="round-vals"><span style="color:var(--green);">${O.likesPer10k.toFixed(1)}표</span><span style="color:var(--red);">${P.likesPer10k.toFixed(1)}표</span></div><div class="tug-bar"><span class="tug-mid-mark"></span><div style="width:${r3S}%; background:var(--green);"></div><div style="width:${100 - r3S}%; background:var(--red);"></div></div><div class="round-foot"><span>${(P.likesPer10k > 0 && O.likesPer10k > 0) ? `오재나 순도 ${(O.likesPer10k / P.likesPer10k).toFixed(1)}배` : '순도 비교'}</span><span>프로모션 판독</span></div></div>
        <div class="round-card"><div class="round-head"><span>R4. 👎 싫어요 피격전</span><span class="round-win-pill ${r4C}">${r4L}</span></div><div class="round-vals"><span style="color:var(--green);">👎 ${O.rawD.toLocaleString()}</span><span style="color:var(--red);">👎 ${P.rawD.toLocaleString()}</span></div><div class="tug-bar"><span class="tug-mid-mark"></span><div style="width:${r4S}%; background:var(--green);"></div><div style="width:${100 - r4S}%; background:var(--red);"></div></div><div class="round-foot"><span>적을수록 승리</span><span>${(O.rawD > 0 && P.rawD > 0) ? `백종원 피격 ${(P.rawD / O.rawD).toFixed(1)}배` : '집계'}</span></div></div>
        <div class="round-card"><div class="round-head"><span>R5. 에이스 1:1 매치</span><span class="round-win-pill ${r5C}">${r5L}</span></div><div class="round-vals"><span style="color:var(--green);">${fmtNumKo(O.aceViews)}</span><span style="color:var(--red);">${fmtNumKo(P.aceViews)}</span></div><div class="tug-bar"><span class="tug-mid-mark"></span><div style="width:${r5S}%; background:var(--green);"></div><div style="width:${100 - r5S}%; background:var(--red);"></div></div><div class="round-foot"><span>${escHtml(O.aceVid ? O.aceVid.title.slice(0, 14) + '..' : '-')}</span><span>${escHtml(P.aceVid ? P.aceVid.title.slice(0, 14) + '..' : '-')}</span></div></div>
        <div class="round-card" style="border-color:rgba(251,191,36,0.38);"><div class="round-head"><span>R6. 💬 댓글 밀도 (👻유령판독)</span><span class="round-win-pill ${r6C}">${r6L}</span></div><div class="round-vals"><span style="color:var(--green);">${oC !== null ? oC.toFixed(1) + '/만' : '…'}</span><span style="color:var(--red);">${pC !== null ? pC.toFixed(1) + '/만' : '…'}</span></div><div class="tug-bar"><span class="tug-mid-mark"></span><div style="width:${r6S}%; background:var(--green);"></div><div style="width:${100 - r6S}%; background:var(--red);"></div></div><div class="round-foot"><span>총 ${O.totalComments.toLocaleString()} vs ${P.totalComments.toLocaleString()}</span><span>${r6Ratio}</span></div></div>`;

    renderMomentumChart(oznVids, paikVids);
    document.getElementById('kpiRydMain').innerHTML = `<span style="color:var(--green)">${oAppStr}</span> <span style="font-size:0.55em; color:var(--muted)">vs</span> <span style="color:var(--red)">${pAppStr}</span>`;
    document.getElementById('kpiRydSub').textContent = (oC !== null && pC !== null) ? `💬 ${oC.toFixed(1)} vs ${pC.toFixed(1)}/만뷰` : `👎${O.rawD.toLocaleString()} vs 👎${P.rawD.toLocaleString()}`;
    document.getElementById('kpiRydViewsSub').textContent = `평균 ${fmtNumKo(O.avgViews)} vs ${fmtNumKo(P.avgViews)}`;

    // 🎙️ V34 12R 매치 캐스터 한줄 브리핑
    const bText = document.getElementById('matchBriefingText');
    const bPill = document.getElementById('matchBriefingPill');
    if (bText && bPill) {
        const gapTxt = (oAppNum && pAppNum) ? `민심 ${Math.abs(oAppNum - pAppNum).toFixed(1)}%p 격차` : '민심 집계중';
        const purityX = (P.likesPer10k > 0 && O.likesPer10k > 0) ? `화력 순도 ${(O.likesPer10k / P.likesPer10k).toFixed(1)}배` : '';
        const commX = (oC !== null && pC !== null && pC > 0) ? `댓글 밀도 ${(oC / pC).toFixed(1)}배` : '';
        const statsSummary = [gapTxt, purityX, commX].filter(Boolean).join(' · ');
        if (oScore >= 4 && P.avgViews > O.avgViews) {
            bText.innerHTML = `${statsSummary} — <b style="color:var(--amber);">스폰서 조회수 우위에도 실질 민심·참여도는 오재나 압승</b>`;
            bPill.className = 'badge b-green'; bPill.textContent = '오가닉 판정승';
        } else if (oScore >= 5) {
            bText.innerHTML = `${statsSummary} — <b style="color:var(--green);">조회수부터 댓글 밀도까지 전 라운드 압도적 KO 흐름</b>`;
            bPill.className = 'badge b-green'; bPill.textContent = 'KO 우세';
        } else {
            bText.innerHTML = `${statsSummary} — <b style="color:var(--cyan);">라운드별 치열한 화력 공방 진행 중</b>`;
            bPill.className = 'badge b-pr'; bPill.textContent = `SCORE ${oScore}:${pScore}`;
        }
    }
    renderSignalTicker();
}

function renderMomentumChart(oznVids, paikVids) {
    const maxViews = Math.max(1, ...oznVids.map(v => getVideoViewsNum(v)), ...paikVids.map(v => getVideoViewsNum(v)));
    const maxCpm = Math.max(10, ...[...oznVids, ...paikVids].map(v => { const c = calcCommentDensity(v); return c ? c.per10k : 0; }));
    const buildSide = (vids, label, colorVar, isGreen) => {
        const barsHtml = vids.map((v, idx) => {
            const vw = getVideoViewsNum(v), s = calcVideoRydSummary(v.vid), c = calcCommentDensity(v), rydPct = (s && s.pct !== null) ? s.pct : null;
            let hPct = 10, topVal = '-', barColor = isGreen ? 'linear-gradient(180deg, #34d399, #059669)' : 'linear-gradient(180deg, #ff6b81, #be123c)';
            if (chartMetric === 'VIEWS') { hPct = Math.max(6, Math.round((vw / maxViews) * 100)); topVal = fmtNumKo(vw); }
            else if (chartMetric === 'RYD') {
                if (rydPct !== null) { hPct = Math.max(6, Math.round(rydPct)); topVal = Math.round(rydPct) + '%'; barColor = rydPct >= 70 ? 'linear-gradient(180deg, #34d399, #059669)' : (rydPct >= 40 ? 'linear-gradient(180deg, #fbbf24, #d97706)' : 'linear-gradient(180deg, #ff4d6d, #9f1239)'); }
                else { hPct = 8; topVal = '…'; barColor = '#334155'; }
            } else {
                if (c) { hPct = Math.max(6, Math.round((c.per10k / maxCpm) * 100)); topVal = c.per10k.toFixed(1); barColor = c.per10k >= 15 ? 'linear-gradient(180deg, #34d399, #059669)' : (c.per10k >= 5 ? 'linear-gradient(180deg, #fbbf24, #d97706)' : 'linear-gradient(180deg, #ff4d6d, #9f1239)'); }
                else { hPct = 8; topVal = '…'; barColor = '#334155'; }
            }
            const cTip = c ? ` | 댓글 ${c.comments.toLocaleString()}개 (${c.per10k.toFixed(1)}/만뷰)` : '';
            return `<div class="m-bar-col" title="${escHtml(`#${idx + 1}: ${v.title} | ${v.date} | 조회 ${v.views}${cTip}`)}" onclick="playInlineVideo('${v.vid}', '${escJsAttr(v.title)}')"><span class="m-bar-val">${topVal}</span><div class="m-bar-fill" style="height:${hPct}%; background:${barColor};"></div><span class="m-bar-idx">#${idx + 1}</span></div>`;
        }).join('');
        const subHint = chartMetric === 'VIEWS' ? '최대치 기준' : (chartMetric === 'RYD' ? '0~100% 긍정률' : '1만뷰당 댓글 수 (낮을수록 👻의심)');
        return `<div class="bar-chart-side"><div style="display:flex; justify-content:space-between; font-size:0.74em; font-weight:700;"><span style="color:${colorVar};">${label} (${vids.length}편)</span><span style="color:var(--muted);">${subHint}</span></div><div class="bar-chart-bars">${barsHtml || "<span style='color:var(--muted); font-size:0.8em;'>영상 없음</span>"}</div></div>`;
    };
    document.getElementById('momentumDualChart').innerHTML = buildSide(oznVids, '🎬 김재환 PD (오재나)', 'var(--green)', true) + buildSide(paikVids, '💸 백종원 본채널', 'var(--red)', false);
}

function setBattleScope(scope) { battleScope = scope; ['btnBattleBaekOnly', 'btnBattleAll12', 'btnBattleShort4'].forEach((id, i) => document.getElementById(id).classList.toggle('active', ['BAEK_ONLY', 'ALL12', 'SHORT4'][i] === scope)); renderBattleScoreboard(); }
function setChartMetric(metric) { chartMetric = metric; ['btnChartViews', 'btnChartRyd', 'btnChartComments'].forEach((id, i) => { const el = document.getElementById(id); if (el) el.classList.toggle('active', ['VIEWS', 'RYD', 'COMMENTS'][i] === metric); }); renderBattleScoreboard(); }
function setMrStoryFormat(fmt) { mrStoryFormatFilter = fmt; renderYtArena(); }
function toggleMrStoryBaekOnly() { mrStoryBaekOnly = !mrStoryBaekOnly; renderYtArena(); }
function toggleExpandChannel(chKey) { expandedChannels[chKey] = !expandedChannels[chKey]; renderYtArena(); }

function setYtLayout(mode) {
    ytLayoutMode = mode === 'LIST' ? 'LIST' : 'GRID';
    localStorage.setItem(YT_LAYOUT_KEY, JSON.stringify(ytLayoutMode));
    const gBtn = document.getElementById('btnYtLayoutGrid'), lBtn = document.getElementById('btnYtLayoutList');
    if (gBtn) gBtn.classList.toggle('active', ytLayoutMode === 'GRID');
    if (lBtn) lBtn.classList.toggle('active', ytLayoutMode === 'LIST');
    renderYtArena();
}

function setYtGlobalFormat(fmt) {
    ytGlobalFormat = fmt;
    document.querySelectorAll('#ytGlobalFmtTabs .tab-pill').forEach(b => b.classList.toggle('active', b.getAttribute('data-fmt') === fmt));
    renderYtArena();
}

function switchYtArenaMode(mode) {
    ytArenaMode = mode;
    document.querySelectorAll('#ytArenaModeTabs .tab-pill').forEach(b => b.classList.toggle('active', b.getAttribute('data-mode') === mode));
    document.getElementById('ytVersusContainer').style.display = (mode === 'VERSUS') ? 'grid' : 'none';
    document.getElementById('ytFullContainer').style.display = (mode === 'OFFICIAL_FULL' || mode === 'CRITIC_FULL') ? 'block' : 'none';
    document.getElementById('ytSearchContainer').style.display = (mode === 'SEARCH') ? 'block' : 'none';
    renderYtArena();
}

function formatEstRatioChip(s) {
    if (s.likesHidden) return `<span class="ryd-ratio-chip warn" title="업로더가 좋아요 수를 비공개 설정함">🔒좋아요숨김</span>`;
    if (s.estTot <= 0) return '';
    const pctInt = Math.round(s.estPct);
    let ratioTxt = '', cls = 'warn';
    if (s.estD === 0) { ratioTxt = '👍단독'; cls = 'good'; }
    else if (s.estL === 0) { ratioTxt = '👎단독'; cls = 'bad'; }
    else if (s.estL >= s.estD) {
        const r = s.estL / s.estD;
        ratioTxt = `${r >= 10 ? Math.round(r) : r.toFixed(1)}:1`;
        cls = s.estPct >= 75 ? 'good' : 'warn';
    } else {
        const r = s.estD / s.estL;
        ratioTxt = `1:${r >= 10 ? Math.round(r) : r.toFixed(1)}`;
        cls = 'bad';
    }
    return `<span class="ryd-ratio-chip ${cls}" title="추정 좋아요:싫어요 비율">추정 ${pctInt}% · ${ratioTxt}</span>`;
}

function buildRydMicroBarHtml(vid, showPlaceholder) {
    const rawEntry = RYD_DATA[vid];
    if (!rawEntry) return showPlaceholder ? `<div class="ryd-box-v33" style="color:var(--muted);">⏳ RYD 조회 대기...</div>` : '';
    if (!rawEntry.ok) return showPlaceholder ? `<div class="ryd-box-v33" style="color:var(--muted);">⚪ RYD 응답 없음</div>` : '';
    const s = calcVideoRydSummary(vid);
    if (!s || s.pct === null) return `<div class="ryd-box-v33" style="color:var(--muted);">⚪ RYD 표본 없음</div>`;

    const pctStr = s.pct.toFixed(1), disPct = (100 - s.pct).toFixed(1);
    const pctColor = s.pct >= 75 ? 'var(--green)' : (s.pct >= 45 ? 'var(--amber)' : 'var(--red)');
    const estPair = s.likesHidden
        ? `<span style="color:var(--amber);">추정 👎<b>${fmtNumKo(s.estD)}</b></span>`
        : `<span style="color:var(--muted);">추정 👍${fmtNumKo(s.estL)} / 👎${fmtNumKo(s.estD)}</span>`;
    return `
    <div class="ryd-box-v33" title="RYD 원시 표본 👍${s.rawL.toLocaleString()} / 👎${s.rawD.toLocaleString()} | 전체 추정 👍${s.estL.toLocaleString()} / 👎${s.estD.toLocaleString()}">
        <div class="ryd-row-line">
            <b style="color:${pctColor};">표본 긍정 ${pctStr}%</b>
            ${formatEstRatioChip(s)}
        </div>
        <div class="ryd-bar"><div class="ryd-like-fill" style="width:${pctStr}%;"></div><div class="ryd-dislike-fill" style="width:${disPct}%;"></div></div>
        <div class="ryd-row-line" style="font-size:0.94em;">
            <span>표본 <b style="color:var(--green);">👍${s.rawL.toLocaleString()}</b> / <b style="color:var(--red);">👎${s.rawD.toLocaleString()}</b></span>
            ${estPair}
        </div>
    </div>`;
}

function buildCommentBadgeHtml(v) {
    const c = calcCommentDensity(v); if (!c) return '';
    if (c.disabled) return `<span class="ghost-badge ghost-sus">🔇 댓글중지</span>`;
    const vw = getVideoViewsNum(v);
    if (vw >= 15000 && c.per10k < 4.5) return `<span class="ghost-badge ghost-sus" title="조회수 대비 댓글 밀도 극저 (프로모션·검열 의심)">💬 ${c.comments.toLocaleString()} (${c.per10k.toFixed(1)}/만 👻)</span>`;
    if (c.per10k >= 15) return `<span class="ghost-badge ghost-org" title="높은 실유저 댓글 참여도">💬 ${c.comments.toLocaleString()} (${c.per10k.toFixed(1)}/만 🔥)</span>`;
    return `<span class="ghost-badge" style="background:#1a2233; color:var(--sub);">💬 ${c.comments.toLocaleString()} (${c.per10k.toFixed(1)}/만)</span>`;
}

function buildGridYtCardHtml(v, channelLabel, showRydPlaceholder, rankIdx) {
    const isShort = Boolean(v.is_short) || (v.title || '').includes('[Shorts]');
    const isLiveNow = Boolean(v.is_live_now);
    const displayT = (v.title || '').replace(/^\[Shorts\]\s*/i, '').trim();
    const viewDisp = getVideoViewsNum(v) > (Number(v.views_num) || 0) && !isLiveNow ? fmtNumKo(getVideoViewsNum(v)) + '회' : v.views;
    const chTag = channelLabel ? `<span style="color:var(--amber); font-weight:700;">[${escHtml(channelLabel)}]</span> ` : '';
    return `
    <article class="yt-v-card ${isLiveNow ? 'is-live-card' : ''}">
        <div class="yt-v-thumb" onclick="playInlineVideo('${v.vid}', '${escJsAttr(displayT)}')">
            <img src="${v.thumb}" alt="thumb" loading="lazy">
            <div class="yt-v-play">▶</div>
            <div class="yt-tl-badges">
                ${(rankIdx !== undefined && rankIdx !== null) ? `<span class="yt-pill-over">#${rankIdx + 1}</span>` : ''}
                ${isLiveNow ? `<span class="yt-pill-over live">🔴 LIVE</span>` : ''}
                ${isShort ? `<span class="yt-pill-over shorts">SHORTS</span>` : ''}
            </div>
            ${v.duration && !isLiveNow ? `<span class="yt-dur-pill">${escHtml(v.duration)}</span>` : ''}
        </div>
        <div class="yt-v-body">
            <a class="yt-v-title" href="${v.link}" target="_blank" title="${escHtml(displayT)}">${chTag}${escHtml(displayT)}</a>
            <div class="yt-v-meta">
                <span>${escHtml(v.date)}</span>
                <span>·</span>
                <b style="color:var(--sub);">${escHtml(viewDisp)}</b>
                ${buildCommentBadgeHtml(v)}
                ${(() => { const ar = isAdSuspectVideo(v); return ar !== null ? `<span class="ad-sus-badge" title="조회수 10만 이상 대비 좋아요 비율 0.2% 미만 (인스트림 광고 물량 의심)">💸 광고의심 (👍${ar.toFixed(2)}%)</span>` : ''; })()}
            </div>
            ${buildRydMicroBarHtml(v.vid, showRydPlaceholder)}
        </div>
    </article>`;
}

function buildCompactYtRowHtml(v, channelLabel, showRydPlaceholder, rankIdx) {
    const isShort = Boolean(v.is_short) || (v.title || '').includes('[Shorts]');
    const isLiveNow = Boolean(v.is_live_now);
    const displayT = (v.title || '').replace(/^\[Shorts\]\s*/i, '').trim();
    const viewDisp = getVideoViewsNum(v) > (Number(v.views_num) || 0) && !isLiveNow ? fmtNumKo(getVideoViewsNum(v)) + '회' : v.views;
    const lBadge = isLiveNow ? `<span class="badge b-risk" style="padding:1px 5px; font-size:0.7em; margin-right:4px; background:#dc2626; color:#fff;">LIVE</span>` : '';
    const sBadge = isShort ? `<span class="badge b-risk" style="padding:1px 5px; font-size:0.7em; margin-right:4px;">SHORTS</span>` : '';
    const dTag = v.duration && !isLiveNow ? `<span style="color:var(--muted);">(${escHtml(v.duration)})</span>` : '';
    const chPrefix = channelLabel ? `<span style="color:var(--amber); font-weight:700;">[${escHtml(channelLabel)}]</span> ` : '';
    const rankTag = (rankIdx !== undefined && rankIdx !== null) ? `<span class="yt-rank-num">#${rankIdx + 1}</span>` : '';
    return `<div class="yt-compact-row"><div class="yt-thumb-sm" onclick="playInlineVideo('${v.vid}', '${escJsAttr(displayT)}')"><img src="${v.thumb}" alt="thumb" loading="lazy"><div class="yt-thumb-play">▶</div></div><div class="yt-row-body"><a class="yt-row-title" href="${v.link}" target="_blank">${rankTag}${lBadge}${sBadge}${chPrefix}${escHtml(displayT)}</a><div class="yt-row-meta" style="flex-wrap:wrap;"><span>${escHtml(v.date)}</span><span>·</span><span>조회 <b style="color:var(--sub);">${escHtml(viewDisp)}</b></span>${dTag}${buildCommentBadgeHtml(v)}${(() => { const ar = isAdSuspectVideo(v); return ar !== null ? `<span class="ad-sus-badge">💸 광고의심(👍${ar.toFixed(2)}%)</span>` : ''; })()}</div>${buildRydMicroBarHtml(v.vid, showRydPlaceholder)}</div></div>`;
}

function getChannelAvgRydBadge(vids) {
    let rawL = 0, rawD = 0;
    vids.forEach(v => { const s = calcVideoRydSummary(v.vid); if (s) { rawL += s.rawL; rawD += s.rawD; } });
    const tot = rawL + rawD;
    if (tot <= 0) return '';
    const pct = (rawL / tot) * 100;
    const cls = pct >= 70 ? 'b-green' : (pct >= 40 ? 'b-pr' : 'b-risk');
    return `<span class="badge ${cls}" style="font-size:0.7em;" title="현재 표시 영상 합산 표본 👍${rawL.toLocaleString()} / 👎${rawD.toLocaleString()}">평균 👍${pct.toFixed(0)}%</span>`;
}

function buildChannelSectionHtml(ch, isFullWidth) {
    const isMain = (ch.key === 'OZN' || ch.key === 'PAIK'), isMrStory = (ch.key === 'MRSTORY');
    const isCritic = ch.group === 'CRITIC', isExp = isFullWidth || !!expandedChannels[ch.key];
    let vids = (ch.videos || []).filter(v => {
        const isSh = Boolean(v.is_short) || (v.title || '').includes('[Shorts]');
        if (ytGlobalFormat === 'LONG' && isSh) return false;
        if (ytGlobalFormat === 'SHORT' && !isSh) return false;
        if (isMrStory) {
            if (mrStoryFormatFilter === 'LONG' && isSh) return false;
            if (mrStoryFormatFilter === 'SHORT' && !isSh) return false;
            if (mrStoryBaekOnly && !isMrStoryThebornVideo(v)) return false;
        }
        return true;
    });
    vids = sortChannelVideos(vids);

    const subsLabel = ch.subs_text || (ch.subs_num > 0 ? formatSubsKo(ch.subs_num) : '');
    const subsPill = subsLabel ? `<span class="ch-subs-pill">구독 ${escHtml(subsLabel)}</span>` : '';
    const delta = ytSubsDiffMap[ch.key];
    const deltaPill = (ch.subs_num > 0 && typeof delta === 'number' && delta !== 0) ? buildSubsDeltaHtml(delta, isCritic) : '';
    const avgRydPill = getChannelAvgRydBadge(vids);
    const status = ch.is_live ? `<span style="color:var(--green); font-size:0.73em; font-weight:700;">● ${vids.length}편${ch.video_count_text ? ` / 총 ${escHtml(ch.video_count_text)}` : ''}</span>` : `<span style="color:var(--muted); font-size:0.73em;">○ 스냅샷 (${vids.length}편)</span>`;
    const expBtn = (!isFullWidth && vids.length > 4) ? `<button class="btn" style="padding:2px 7px; font-size:0.71em;" onclick="toggleExpandChannel('${ch.key}')">${isExp ? '▲ 접기' : '▼ 펼치기'}</button>` : '';
    const mrBar = isMrStory ? `<div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:6px; margin-bottom:8px; padding:6px 8px; background:#0b0f18; border-radius:8px; border:1px solid #1f293d;"><div class="tab-pills"><button class="tab-pill ${mrStoryFormatFilter === 'ALL' ? 'active' : ''}" onclick="setMrStoryFormat('ALL')">전체</button><button class="tab-pill ${mrStoryFormatFilter === 'LONG' ? 'active' : ''}" onclick="setMrStoryFormat('LONG')">🎬 롱폼</button><button class="tab-pill ${mrStoryFormatFilter === 'SHORT' ? 'active' : ''}" onclick="setMrStoryFormat('SHORT')">⚡ 쇼츠</button></div><button class="btn ${mrStoryBaekOnly ? 'btn-gold' : ''}" style="padding:2px 8px; font-size:0.72em;" onclick="toggleMrStoryBaekOnly()">🎯 더본·백종원만: ${mrStoryBaekOnly ? 'ON' : 'OFF'}</button></div>` : '';

    const itemsHtml = vids.length
        ? (ytLayoutMode === 'GRID'
            ? `<div class="yt-card-grid">${vids.map((v, i) => buildGridYtCardHtml(v, '', true, isMain ? i : null)).join('')}</div>`
            : vids.map((v, i) => buildCompactYtRowHtml(v, '', true, isMain ? i : null)).join(''))
        : '<div style="padding:14px; font-size:0.8em; color:var(--muted);">해당 필터 조건(롱폼/쇼츠)의 영상이 없습니다.</div>';

    const wrapCls = !isFullWidth && vids.length > 4 ? `ch-scroll-wrap ${ytLayoutMode === 'GRID' ? 'grid-mode' : ''} ${isExp ? 'expanded' : ''}` : '';
    return `<div id="yt-ch-${ch.key}" class="yt-ch-block"><div class="ch-header-bar"><div style="display:flex; align-items:center; gap:6px; flex-wrap:wrap;"><a href="${ch.handle}" target="_blank">${escHtml(ch.name)} ↗</a>${subsPill}${deltaPill}${avgRydPill}</div><div style="display:flex; align-items:center; gap:6px;">${expBtn}${status}</div></div>${mrBar}<div class="${wrapCls}">${itemsHtml}</div></div>`;
}

function renderYtArena() {
    const gBtn = document.getElementById('btnYtLayoutGrid'), lBtn = document.getElementById('btnYtLayoutList');
    if (gBtn) gBtn.classList.toggle('active', ytLayoutMode === 'GRID');
    if (lBtn) lBtn.classList.toggle('active', ytLayoutMode === 'LIST');

    if (ytArenaMode === 'VERSUS') {
        document.getElementById('ytCriticArena').innerHTML = YT_CHANNELS.filter(c => c.group === 'CRITIC').map(ch => buildChannelSectionHtml(ch, false)).join('');
        document.getElementById('ytOfficialArena').innerHTML = YT_CHANNELS.filter(c => c.group === 'OFFICIAL').map(ch => buildChannelSectionHtml(ch, false)).join('');
    } else if (ytArenaMode === 'OFFICIAL_FULL' || ytArenaMode === 'CRITIC_FULL') {
        const isOff = ytArenaMode === 'OFFICIAL_FULL';
        document.getElementById('ytFullArenaTitle').innerHTML = isOff
            ? '<span style="color:var(--red);">🛡️ 더본 공식 전 채널 크게 보기 (본채널 · Mr. Paik · TBK · 테이스티 · NOW)</span>'
            : '<span style="color:var(--green);">⚡ 비판 진영 전 채널 크게 보기 (오재나 · Mr. Story · 탐코 · 조선연예실록)</span>';
        const b = document.getElementById('ytFullArenaBadge');
        b.className = `badge ${isOff ? 'b-risk' : 'b-green'}`;
        b.textContent = ytLayoutMode === 'GRID' ? '바둑판 풀폭 · RYD 추정비' : '리스트 풀폭 · RYD 추정비';
        document.getElementById('ytFullArena').innerHTML = YT_CHANNELS.filter(c => c.group === (isOff ? 'OFFICIAL' : 'CRITIC')).map(ch => buildChannelSectionHtml(ch, true)).join('');
    } else {
        const sList = YT_SEARCH.filter(v => {
            const isSh = Boolean(v.is_short) || (v.title || '').includes('[Shorts]');
            return !((ytGlobalFormat === 'LONG' && isSh) || (ytGlobalFormat === 'SHORT' && !isSh));
        });
        document.getElementById('ytSearchArena').innerHTML = sList.length
            ? (ytLayoutMode === 'GRID'
                ? `<div class="yt-card-grid">${sList.map(v => buildGridYtCardHtml(v, v.channel, true, null)).join('')}</div>`
                : sList.map(v => buildCompactYtRowHtml(v, v.channel, true, null)).join(''))
            : "<div style='color:var(--muted); padding:12px;'>검색 결과 없음</div>";
    }
}

function renderOverviewYt(group, btn) {
    currentOverviewYtGroup = group;
    if (btn) { btn.parentElement.querySelectorAll('.tab-pill').forEach(b => b.classList.remove('active')); btn.classList.add('active'); }
    let list = [];
    if (group === 'SEARCH') list = YT_SEARCH.map(v => ({ ...v, _ch: v.channel }));
    else { YT_CHANNELS.filter(c => c.group === group).forEach(ch => ch.videos.slice(0, 4).forEach(v => list.push({ ...v, _ch: ch.name }))); list.sort((a, b) => (a._age_min ?? 999999) - (b._age_min ?? 999999)); }
    document.getElementById('overviewYtList').innerHTML = list.slice(0, 10).map(v => buildCompactYtRowHtml(v, v._ch, false, null)).join('');
}

// V33: 9개 전 채널 + 검색 결과까지 브라우저에서 순차 RYD 보충 (롱폼 우선)
async function refreshRydFromBrowser(forceAll = false) {
    const myRun = ++rydRunSeq;
    const queue = [], seen = new Set();
    const pushVid = (v) => {
        if (!v || !v.vid || seen.has(v.vid)) return;
        const cur = RYD_DATA[v.vid];
        if (!forceAll && cur && (cur.ok || cur.tried)) return;
        seen.add(v.vid);
        queue.push(v.vid);
    };
    const mainKeys = new Set(['OZN', 'PAIK', 'MRPAIK']);
    YT_CHANNELS.filter(c => mainKeys.has(c.key)).forEach(ch => (ch.videos || []).filter(v => !v.is_short).forEach(pushVid));
    YT_CHANNELS.filter(c => !mainKeys.has(c.key)).forEach(ch => (ch.videos || []).filter(v => !v.is_short).forEach(pushVid));
    YT_CHANNELS.forEach(ch => (ch.videos || []).filter(v => v.is_short).forEach(pushVid));
    YT_SEARCH.forEach(pushVid);

    if (!queue.length) {
        rydIsFetching = false;
        renderBattleScoreboard();
        return;
    }

    rydIsFetching = true;
    const badge = document.getElementById('rydStatusBadge');
    for (let i = 0; i < queue.length; i += 4) {
        if (myRun !== rydRunSeq) return;
        const chunk = queue.slice(i, i + 4);
        let hitRateLimit = false;
        if (badge) { badge.className = 'badge b-pr'; badge.textContent = `⏳ 전 채널 RYD (${Math.min(i + chunk.length, queue.length)}/${queue.length})...`; }
        await Promise.all(chunk.map(async (vid) => {
            try {
                const res = await fetch(`https://returnyoutubedislikeapi.com/votes?videoId=${vid}`);
                if (res.ok) {
                    const d = await res.json();
                    RYD_DATA[vid] = { ok: true, tried: true, likes: Number(d.likes) || 0, dislikes: Number(d.dislikes) || 0, rawLikes: Number(d.rawLikes) || 0, rawDislikes: Number(d.rawDislikes) || 0, rating: Number(d.rating) || 0, viewCount: Number(d.viewCount) || 0 };
                } else if (res.status === 429) {
                    hitRateLimit = true;
                } else {
                    RYD_DATA[vid] = { ok: false, tried: true };
                }
            } catch (e) {
                RYD_DATA[vid] = { ok: false, tried: true };
            }
        }));
        if (myRun !== rydRunSeq) return;
        renderBattleScoreboard();
        renderYoutubeSubsStrip();
        renderYtArena();
        renderOverviewYt(currentOverviewYtGroup);
        if (i + 4 < queue.length) await new Promise(r => setTimeout(r, hitRateLimit ? 1500 : 280));
    }
    if (myRun === rydRunSeq) {
        rydIsFetching = false;
        renderBattleScoreboard();
    }
}

async function refreshCommentsFromServer(forceAll = false) {
    const badge = document.getElementById('commentStatusBadge');
    if (window.location.protocol === 'file:') { if (badge) badge.textContent = '💬 로컬모드 미지원'; return; }
    const myRun = ++commentRunSeq, targetVids = [], seen = new Set();
    const capMap = { OZN: 12, PAIK: 12, MRPAIK: 6, MRSTORY: 6, TAMKO: 3, TBK: 3, TASTY: 2 };
    YT_CHANNELS.forEach(ch => {
        const cap = capMap[ch.key] || 0;
        if (!cap) return;
        const ordered = [...(ch.videos || []).filter(v => !v.is_short), ...(ch.videos || []).filter(v => v.is_short)];
        ordered.slice(0, cap).forEach(v => {
            if (v.vid && !seen.has(v.vid) && (forceAll || !YT_COMMENTS[v.vid] || !YT_COMMENTS[v.vid].ok)) {
                seen.add(v.vid); targetVids.push(v.vid);
            }
        });
    });
    if (!targetVids.length) return;
    let doneCnt = 0;
    for (let i = 0; i < targetVids.length; i += 10) {
        if (myRun !== commentRunSeq) return;
        const chunk = targetVids.slice(i, i + 10);
        if (badge) { badge.className = 'badge b-pr'; badge.textContent = `💬 댓글 스캔중 (${Math.min(i + chunk.length, targetVids.length)}/${targetVids.length})...`; }
        try {
            const res = await fetch(`${window.location.pathname}?action=yt_comments&vids=${encodeURIComponent(chunk.join(','))}`);
            if (res.ok) {
                const map = await res.json();
                Object.entries(map).forEach(([vid, info]) => { if (info && info.ok) { YT_COMMENTS[vid] = info; doneCnt++; } });
            }
        } catch (e) {}
        if (myRun !== commentRunSeq) return;
        renderBattleScoreboard(); renderYtArena(); renderOverviewYt(currentOverviewYtGroup);
    }
    if (myRun === commentRunSeq && badge) {
        badge.className = doneCnt > 0 ? 'badge b-green' : 'badge b-gen';
        badge.textContent = doneCnt > 0 ? `💬 댓글 밀도 ${doneCnt}편 판독 완료` : '💬 댓글 수집 대기';
    }
}

// =============================================================================
// 🦅 골갤 개념글 + 천안문 포렌식 아카이브
// =============================================================================
function classifyForensicCat(title) {
    const t = String(title || '');
    // 필요 시 강한 비속어/인신공격 필터 단어를 | 뒤에 직접 추가하세요
    if (/소유진|비위|실물|인격|가족|연대|한마디|관상|가발|외모/.test(t)) return 'OWNER';
    if (/고소|횡령|오재나|법무법인|식약처|예산|영양사|주작|점주|데스노트|청주|로펌|벌금|과징금|청원|악성댓글|모욕|반말|저작권|신고/.test(t)) return 'LEGAL';
    if (/호텔|리뷰|후기|카레|족발|우지커피|텍갈이|택갈이|커피믹스|새마을|피자배달|미니|위생|미조리|커클랜드|소스/.test(t)) return 'REVIEW';
    return 'BIZ';
}
function getDeletedLog() { return loadStored(DC_DELETED_LOG_KEY, []).filter(d => d && d.title && !d.title.includes('비어있습니다') && !d.title.includes('일시 응답 지연')); }
function saveDeletedLog(list) { list.sort((a, b) => (b.confirmed ? 1 : 0) - (a.confirmed ? 1 : 0)); localStorage.setItem(DC_DELETED_LOG_KEY, JSON.stringify(list.slice(0, 150))); renderDeletedDcLog(list); }
function trackDcPostsAndDeletions() {
    const prevMap = loadStored(DC_SNAPSHOT_KEY, {}); let deletedLog = getDeletedLog();
    const validPosts = DC_POSTS.filter(p => /^\d+$/.test(String(p.no)) && String(p.no) !== '0');
    if (validPosts.length < 15) { renderDcLists(); renderDeletedDcLog(deletedLog); return; }
    const page1Nos = new Set(), page1Titles = new Set(), page2Nos = new Set((DC_PAGE2_META.nos || []).map(String)), page2Titles = new Set(DC_PAGE2_META.titles || []);
    const currentMap = {}, prevKeys = Object.keys(prevMap); let newCount = 0;
    validPosts.forEach((p, idx) => {
        const no = String(p.no), up = parseInt(String(p.upvotes || '0').replace(/,/g, ''), 10);
        page1Nos.add(no); page1Titles.add(p.title); currentMap[no] = { no, title: p.title, up, views: p.views, date: p.date, link: p.link, rank: idx };
        if (prevKeys.length >= 15) { if (!prevMap[no]) { dcNewNosSet.add(no); newCount++; } else if (up - (prevMap[no].up || 0) >= 5) dcUpDiffMap[no] = up - (prevMap[no].up || 0); }
    });
    if (prevKeys.length >= 15) {
        Object.values(prevMap).forEach(oldPost => {
            const sNo = String(oldPost.no);
            if (!(page1Nos.has(sNo) || page1Titles.has(oldPost.title) || page2Nos.has(sNo) || page2Titles.has(oldPost.title)) && !ignoredDeletedNos.has(sNo)) {
                if (!deletedLog.some(d => String(d.no) === sNo)) deletedLog.unshift({ ...oldPost, confirmed: false, detectedAt: new Date().toLocaleTimeString('ko-KR', { hour: '2-digit', minute: '2-digit' }) });
            }
        });
    }
    deletedLog = deletedLog.filter(d => d.confirmed || !(page1Nos.has(String(d.no)) || page1Titles.has(d.title) || page2Nos.has(String(d.no)) || page2Titles.has(d.title)));
    localStorage.setItem(DC_SNAPSHOT_KEY, JSON.stringify(currentMap));
    if (newCount > 0 && newCount < 45) { document.getElementById('dcNewCountBadge').textContent = `🆕 신규 ${newCount}건`; document.getElementById('kpiDcNewSub').textContent = `신규 념글 +${newCount}`; }
    renderDcLists(); saveDeletedLog(deletedLog);
}
function renderDcLists() {
    const qLow = activeKeywordFilter.toLowerCase(), filtered = DC_POSTS.filter(p => !qLow || (p.title || '').toLowerCase().includes(qLow));
    document.getElementById('dcHeaderTitle').textContent = qLow ? `🦅 골갤 개념글 (🔍 '${activeKeywordFilter}' ${filtered.length}건 / ${DC_POSTS.length})` : `🦅 골목식당 갤러리 개념글 (실시간 ${DC_POSTS.length}선)`;
    const buildDcRow = (p, compact) => `<li class="feed-row"><div class="meta-row"><div style="display:flex; align-items:center; gap:5px;">${dcNewNosSet.has(String(p.no)) ? '<span class="b-new">NEW</span>' : ''}<span>${escHtml(p.date)} · 조회 ${escHtml(p.views)} · <b style="color:var(--red);">추천 ${escHtml(p.upvotes)}</b></span>${dcUpDiffMap[String(p.no)] ? `<span style="color:var(--green); font-weight:700;">▲+${dcUpDiffMap[String(p.no)]}</span>` : ''}</div>${compact ? '' : `<button class="btn" style="padding:1px 7px; font-size:0.72em;" onclick="manualArchiveDcPost('${String(p.no)}')">+박제</button>`}</div><a class="row-title" href="${escHtml(p.link)}" target="_blank">${escHtml(p.title)} <span style="color:var(--cyan);">${escHtml(p.comments)}</span></a></li>`;
    document.getElementById('dcFullList').innerHTML = filtered.map(p => buildDcRow(p, false)).join('') || "<li class='feed-row' style='color:var(--muted);'>검색 결과 없음</li>";
    document.getElementById('overviewDcList').innerHTML = filtered.slice(0, 16).map(p => buildDcRow(p, true)).join('') || "<li class='feed-row' style='color:var(--muted);'>검색 결과 없음</li>";
}
function renderDeletedDcLog(deletedLog) {
    const confirmedCnt = deletedLog.filter(d => d.confirmed).length, unconfirmedCnt = deletedLog.length - confirmedCnt;
    document.getElementById('navDelCount').textContent = deletedLog.length;
    document.getElementById('kpiDeletedMain').textContent = `${confirmedCnt}건 확정`;
    document.getElementById('kpiDeletedSub').textContent = unconfirmedCnt > 0 ? `미확인 감지 ${unconfirmedCnt}건 대기` : `누적 박제 ${deletedLog.length}건 보관`;
    document.getElementById('dcDeletedHeadTitle').textContent = `🚨 천안문 박제소 (${deletedLog.length}건 · 📌확정 ${confirmedCnt})`;
    const catCounts = { BIZ: 0, LEGAL: 0, REVIEW: 0, OWNER: 0 }; let pmOfficeCount = 0, datedCount = 0;
    deletedLog.forEach(d => { catCounts[classifyForensicCat(d.title)]++; if (d.detectedAt && d.detectedAt.includes('오후')) { pmOfficeCount++; datedCount++; } else if (d.detectedAt && d.detectedAt.includes('오전')) datedCount++; });
    document.getElementById('forensicTimeHint').textContent = datedCount > 0 ? `오후 일괄삭제 비중: ${Math.round((pmOfficeCount / datedCount) * 100)}% (${pmOfficeCount}/${datedCount})` : '감지 시각 집계 중';
    document.getElementById('forensicStatsGrid').innerHTML = [['BIZ', '해외·사업파묘', catCounts.BIZ], ['LEGAL', '고소·법적·제재', catCounts.LEGAL], ['REVIEW', '품질·후기·위생', catCounts.REVIEW], ['OWNER', '오너·가족·인신', catCounts.OWNER]].map(([c, l, n]) => `<div class="f-stat ${activeForensicCat === c ? 'active' : ''}" onclick="setForensicCat('${c}')"><div class="f-stat-lbl">${l}</div><div class="f-stat-num">${n}</div></div>`).join('');
    const qLow = activeKeywordFilter.toLowerCase(), visible = deletedLog.filter(d => (!qLow || (d.title || '').toLowerCase().includes(qLow)) && (activeForensicCat === 'ALL' || classifyForensicCat(d.title) === activeForensicCat));
    const catBadgeMap = { BIZ: ['사업·파묘', 'b-pr'], LEGAL: ['법적·고소', 'b-risk'], REVIEW: ['품질·후기', 'b-gen'], OWNER: ['오너·가족', 'b-risk'] };
    document.getElementById('dcDeletedList').innerHTML = visible.length ? visible.map(d => {
        const sNo = String(d.no), [cName, cCls] = catBadgeMap[classifyForensicCat(d.title)], link = d.link || `https://gall.dcinside.com/board/view/?id=bjwstreet&no=${sNo}`;
        return `<li class="feed-row" style="${d.confirmed ? 'border-left:3px solid var(--red); background:rgba(255,77,109,0.05); margin-bottom:4px;' : ''}"><div class="meta-row"><div style="display:flex; align-items:center; gap:5px; flex-wrap:wrap;">${d.confirmed ? '<span class="badge" style="background:#be123c; color:#fff;">📌 확정</span>' : '<span class="badge b-risk">❓ 확인대기</span>'}<span class="badge ${cCls}">${cName}</span><span>#${sNo} · 감지 ${escHtml(d.detectedAt || '-')} · 추천 <b style="color:var(--red);">${escHtml(d.up)}</b></span></div><div style="display:flex; gap:4px;"><button class="btn btn-cyan" style="padding:1px 6px; font-size:0.72em;" onclick="openSidePopup('${escJsAttr(link)}', 'dc_verify')">🔍 확인</button><button class="btn ${d.confirmed ? '' : 'btn-red'}" style="padding:1px 6px; font-size:0.72em;" onclick="toggleConfirmDeletedPost('${sNo}')">${d.confirmed ? '해제' : '📌확정'}</button><button class="btn" style="padding:1px 6px; font-size:0.72em; color:var(--red);" onclick="removeSingleDeletedPost('${sNo}')">✕</button></div></div><a class="row-title" href="${escHtml(link)}" target="_blank">🗑️ ${escHtml(d.title)}</a></li>`;
    }).join('') : "<li class='feed-row' style='color:var(--muted);'>표시할 박제 항목이 없습니다.</li>";
}
function setForensicCat(code) { activeForensicCat = (activeForensicCat === code) ? 'ALL' : code; renderDeletedDcLog(getDeletedLog()); }
function toggleConfirmDeletedPost(no) { const l = getDeletedLog(); const t = l.find(d => String(d.no) === String(no)); if (t) { t.confirmed = !t.confirmed; saveDeletedLog(l); } }
function removeSingleDeletedPost(no) { ignoredDeletedNos.add(String(no)); localStorage.setItem(DC_IGNORED_NOS_KEY, JSON.stringify(Array.from(ignoredDeletedNos).slice(-300))); saveDeletedLog(getDeletedLog().filter(d => String(d.no) !== String(no))); }
function manualArchiveDcPost(no) {
    const p = [...DC_POSTS, ...DC_PAGE2_POSTS].find(x => String(x.no) === String(no)); if (!p) return;
    ignoredDeletedNos.delete(String(no)); localStorage.setItem(DC_IGNORED_NOS_KEY, JSON.stringify(Array.from(ignoredDeletedNos)));
    const list = getDeletedLog(), ex = list.find(d => String(d.no) === String(no));
    if (ex) ex.confirmed = true; else list.unshift({ no: String(p.no), title: p.title, up: p.upvotes, views: p.views, date: p.date, link: p.link, confirmed: true, detectedAt: '수동보관' });
    saveDeletedLog(list);
}
function pruneAliveFromDeletedLog() {
    const p1N = new Set(DC_POSTS.map(p => String(p.no))), p1T = new Set(DC_POSTS.map(p => p.title)), p2N = new Set((DC_PAGE2_META.nos || []).map(String)), p2T = new Set(DC_PAGE2_META.titles || []);
    saveDeletedLog(getDeletedLog().filter(d => d.confirmed || !(p1N.has(String(d.no)) || p1T.has(d.title) || p2N.has(String(d.no)) || p2T.has(d.title))));
}
function clearUnconfirmedDeleted() { const l = getDeletedLog(); l.forEach(d => { if (!d.confirmed) ignoredDeletedNos.add(String(d.no)); }); localStorage.setItem(DC_IGNORED_NOS_KEY, JSON.stringify(Array.from(ignoredDeletedNos).slice(-300))); saveDeletedLog(l.filter(d => d.confirmed)); }
function clearDeletedHistory() { if (!confirm('박제 확정된 항목을 포함해 전체 기록을 초기화하시겠습니까?')) return; getDeletedLog().forEach(d => ignoredDeletedNos.add(String(d.no))); localStorage.setItem(DC_IGNORED_NOS_KEY, JSON.stringify(Array.from(ignoredDeletedNos).slice(-300))); localStorage.setItem(DC_DELETED_LOG_KEY, JSON.stringify([])); renderDeletedDcLog([]); }
function exportDeletedJson() { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([JSON.stringify(getDeletedLog(), null, 2)], { type: 'application/json' })); a.download = `theborn_tiananmen_archive_${new Date().toISOString().slice(0, 10)}.json`; a.click(); }
function importDeletedJson(e) {
    const file = e.target.files[0]; if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
        try { const imp = JSON.parse(reader.result); if (!Array.isArray(imp)) throw new Error(); const cur = getDeletedLog(); imp.forEach(it => { if (it && it.no && !cur.some(c => String(c.no) === String(it.no))) cur.push(it); }); saveDeletedLog(cur); alert(`✅ 총 ${cur.length}건으로 병합 복원되었습니다!`); }
        catch (err) { alert('❌ 올바른 JSON 백업 파일이 아닙니다.'); }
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
    for (const bw of boostList) { const bLow = bw.toLowerCase(); if (w === bLow || (w.startsWith(bLow) && w.length <= bLow.length + 2)) return bw; }
    const stemmed = w.replace(JOSA_REGEX, '');
    if (stemmed.length >= 2) w = stemmed;
    return (stopSet.has(w) || PRED_REGEX.test(w)) ? '' : w;
}
function recomputeRadarKeywords() {
    const stopSet = new Set(userRadarKw.STOP.map(s => s.toLowerCase())), boostList = [...(userRadarKw.BOOST || [])].sort((a, b) => b.length - a.length), boostSet = new Set(boostList.map(b => b.toLowerCase())), freq = {};
    RAW_TITLES.forEach(title => {
        const perTitleSet = new Set(); let rem = title;
        boostList.forEach(bw => { const bLow = bw.toLowerCase(); if (rem.toLowerCase().includes(bLow) && !stopSet.has(bLow)) { perTitleSet.add(bw); rem = rem.replace(new RegExp(bw.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'gi'), ' '); } });
        (rem.match(/[가-힣A-Za-z0-9]{2,}/g) || []).forEach(rawW => { const norm = normalizeNoun(rawW, stopSet, boostList); if (norm && norm.length >= 2) perTitleSet.add(norm); });
        perTitleSet.forEach(tk => { freq[tk] = (freq[tk] || 0) + 1; });
    });
    const sorted = Object.entries(freq).filter(([_, c]) => c >= 2).sort((a, b) => b[1] - a[1]).slice(0, 14);
    document.getElementById('radarBadgesContainer').innerHTML = sorted.length ? sorted.map(([kw, cnt]) => `<span class="kw-chip ${boostSet.has(kw.toLowerCase()) ? 'boosted' : ''} ${activeKeywordFilter.toLowerCase() === kw.toLowerCase() ? 'active' : ''}" onclick="toggleRadarFilter('${escJsAttr(kw)}')">#${escHtml(kw)} <b>${cnt}</b><span class="x-ban" title="제외" onclick="event.stopPropagation(); banRadarWord('${escJsAttr(kw)}')">×</span></span>`).join('') : "<span class='kw-chip'>#집계된명사없음</span>";
}
function toggleRadarFilter(kw) { applyQuickSearch(activeKeywordFilter.toLowerCase() === kw.toLowerCase() ? '' : kw); }
function applyQuickSearch(q) {
    const input = document.getElementById('quickSearchInput'); if (input.value !== q) input.value = q;
    activeKeywordFilter = q.trim(); document.getElementById('clearSearchBtn').style.display = activeKeywordFilter ? 'inline-flex' : 'none';
    recomputeRadarKeywords(); renderAllNewsViews(); renderDcLists(); renderDeletedDcLog(getDeletedLog()); renderStatusRadar();
}
function banRadarWord(w) { if (!userRadarKw.STOP.includes(w)) { userRadarKw.STOP.unshift(w); localStorage.setItem(RADAR_STORAGE_KEY, JSON.stringify(userRadarKw)); renderRadarTags(); recomputeRadarKeywords(); } }
function renderRadarTags() {
    document.getElementById('tagsRadarBoost').innerHTML = userRadarKw.BOOST.map((kw, i) => `<span class="kw-edit-tag b-pr" onclick="removeRadarKw('BOOST', ${i})">${escHtml(kw)} ×</span>`).join('');
    document.getElementById('tagsRadarStop').innerHTML = userRadarKw.STOP.map((kw, i) => `<span class="kw-edit-tag b-risk" onclick="removeRadarKw('STOP', ${i})">${escHtml(kw)} ×</span>`).join('');
}
function addRadarKw(type) {
    const input = document.getElementById(type === 'BOOST' ? 'inputRadarBoost' : 'inputRadarStop');
    input.value.trim().split(',').map(s => s.trim()).filter(Boolean).forEach(w => { if (!userRadarKw[type].includes(w)) userRadarKw[type].unshift(w); });
    input.value = ''; localStorage.setItem(RADAR_STORAGE_KEY, JSON.stringify(userRadarKw)); renderRadarTags(); recomputeRadarKeywords();
}
function removeRadarKw(type, idx) { userRadarKw[type].splice(idx, 1); localStorage.setItem(RADAR_STORAGE_KEY, JSON.stringify(userRadarKw)); renderRadarTags(); recomputeRadarKeywords(); }
function resetRadarDefault() { localStorage.removeItem(RADAR_STORAGE_KEY); userRadarKw = JSON.parse(JSON.stringify(DEFAULT_RADAR_KW)); renderRadarTags(); recomputeRadarKeywords(); }
function copyAllPythonConfig() { navigator.clipboard.writeText("NEWS_KEYWORDS = " + JSON.stringify(userNewsKw, null, 4) + "\n\nRADAR_KEYWORDS = " + JSON.stringify(userRadarKw, null, 4)).then(() => alert("✅ V34 파이썬 설정 코드가 클립보드에 복사되었습니다!")); }
function switchChart(url, btn) { document.getElementById('stockChartImg').src = url; btn.parentElement.querySelectorAll('.tab-pill').forEach(b => b.classList.remove('active')); btn.classList.add('active'); }

// =============================================================================
// 🚀 초기 부팅 시퀀스 (V33)
// =============================================================================
initAutoRefreshState();
checkLastVisitStock();
initYoutubeSubsTracker();
renderPetitionWidget();
renderRadarTags();
recomputeRadarKeywords();
renderNewsTags();
renderAllNewsViews();
renderYoutubeSubsStrip();
renderBattleScoreboard();
renderYtArena();
renderOverviewYt('CRITIC');
trackDcPostsAndDeletions();
renderStatusRadar();
renderSignalTicker();
refreshRydFromBrowser(false);
refreshCommentsFromServer(false);

const savedView = localStorage.getItem(ACTIVE_VIEW_KEY);
if (savedView && document.getElementById('view-' + savedView)) {
    switchView(savedView);
}
