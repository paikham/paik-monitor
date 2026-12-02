import os
import re
import json
import time
import requests
from bs4 import BeautifulSoup
import feedparser
from datetime import datetime, timezone, timedelta
from urllib.parse import quote
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler

# ==============================================================================
# 🎯 [사용자 직접 관리 구역 1] 뉴스 분류 키워드 사전
# ==============================================================================
NEWS_KEYWORDS = {
    "RISK": [
        "벌금형", "벌금", "사법 제재", "식품위생법", "농지법", "상온 운반", "공갈", "송치",
        "수렁", "반토막", "떠나가자", "점주 이탈", "가맹점 이탈", "휘청", "유출", "침해", "해킹", "해지",
        "모욕죄", "문닫", "고소", "폐업", "폐점", "공정위", "국감", "소송", "위반", "사과", "갈등",
        "불만", "신고", "적발", "폭락", "정솔", "지혁", "허점", "횡령", "혐의", "무혐의",
        "보완수사", "수사", "과징금", "과태료", "허풍", "위생", "비판", "외면", "철수", "갑질",
        "허위", "과장", "급락", "우지커피", "눈물", "손절", "차단", "발각", "기만", "파묘",
        "태극기", "오류", "지적", "급감", "실태", "문 닫", "틀렸다", "타격", "순감소", "순감", "꺾였다",
        "청구포기", "패소", "원산지", "짬처리", "퇴출", "일침", "불똥", "악재", "가중", "무색", "위축", "흔들"
    ],
    "PR": [
        "샌드박스", "크리에이터", "파삭", "양념육", "CP그룹", "태국", "동남아", "원맨쇼",
        "흑백요리사", "흑백요리사3", "안성재", "심사위원", "녹화 완료", "해외 시장",
        "일냈다", "불티", "1000잔", "우녹스", "맞손", "파트너십", "데이터화", "맛 표준화", "탑재", "투트랙",
        "글로버스", "외식사업가", "송훈", "공짜", "100원", "통했다", "지휘", "대기", "대박",
        "웨이팅", "출시", "할인", "후원", "기부", "성황", "인기", "호평", "소유진", "내조",
        "응원", "쏜다", "쐈다", "러브콜", "열풍", "돌파", "오픈", "공략", "시연", "프로모션",
        "제공", "500원", "파격딜", "당근페이", "이벤트", "특가", "상생", "협약", "MOU",
        "선보", "강화", "확대", "진출", "개최", "성료", "나눔", "승부수", "성공", "뚫는다",
        "유통망", "블루오션", "세일즈", "세일", "외식왕", "파브리", "반전", "풍미", "러시",
        "완판", "일일 배달", "하루 배달", "일일 라이더", "라이더 변신", "한 판 더", "선물", "통영굴짬뽕", "연착륙"
    ],
    "SPAM": [
        "카지노", "토토", "바카라", "첫충", "슬롯", "파워볼", "홀덤", "배팅"
    ]
}

# ==============================================================================
# 🎯 [사용자 직접 관리 구역 2] 실시간 이슈 핵심 명사 (레이더) 설정 사전
# ==============================================================================
RADAR_KEYWORDS = {
    "BOOST": [
        "벌금형", "식품위생법", "농지법", "샌드박스", "크리에이터", "양념육", "파삭", "예산경찰서",
        "흑백요리사3", "흑백요리사", "신공떡볶이", "신공", "요우티아오", "청구포기", "역전우동", "우녹스", "원산지", "빽보이피자",
        "정보유출", "개인정보", "가맹해지", "KISA", "모욕죄", "펨코", "에펨코리아", "군산짬뽕",
        "영업손실", "영업적자", "적자수렁", "반토막", "종토방", "변호사X", "모욕산업", "골목셰프", "쓰리셰프",
        "국감", "축제", "폐점", "판결", "농가", "짬뽕", "안성재", "혐의", "창업", "응서", "연돈", "오너",
        "빽다방", "홍콩반점", "연돈볼카츠", "새마을식당", "골목식당", "오너리스크",
        "정솔", "지혁", "소유진", "김재환", "오재나", "탐코", "상하이", "청두", "태국", "예산", "베네치아",
        "삼국축제", "국정감사", "공정위", "대패삼겹살", "원조쌈밥집", "유정수", "최강록", "정지선",
        "백반집", "국밥집", "우지커피", "컴포즈"
    ],
    "STOP": [
        "단독", "포토", "칼럼", "데스크칼럼", "인터뷰", "기획", "속보", "신고", "직원", "일반",
        "머니투데이", "머니투데", "연합뉴스", "한국경제", "매일경제", "서울경제", "이데일리", "뉴스1", "뉴시스", "헤럴드경제", "지디넷코리아",
        "없어", "없어도", "없어서", "있어", "있어도", "많은", "적은", "빠른", "개인적", "개인", "영업", "분기", "확정", "확대",
        "근데", "아니", "진짜", "이거", "저거", "뭔가", "이제", "와서", "혹시", "니들",
        "알고", "어쩌라고", "백종원", "백종원이", "백종원의", "백종원씨", "더본", "더본코리아",
        "대표", "대표님", "갤주", "종팔이", "근황", "지금", "오늘", "오늘자", "최근", "현재",
        "그냥", "너무", "존나", "새끼", "씨발", "시발", "병신", "싯팔새끼", "이새끼", "사람",
        "솔직히", "진지하게", "경고", "다시보는", "명작", "이유", "한계", "명확한",
        "도와준", "비교", "진행상황", "유튭", "댓글", "민심", "왜이럼", "생각", "이렇게",
        "모습", "보이는", "하는", "있는", "없는", "같음", "있다", "없다", "되다", "하다",
        "이다", "같다", "보다", "오다", "가다", "주다", "알다", "모르다", "하면", "되면",
        "얘기", "정도", "때문", "부분", "문제", "사실", "현황", "진격", "학인된", "어제",
        "내일", "jpg", "jpeg", "png", "gif", "webp", "mp4", "dc", "app", "araboja",
        "aravoja", "feat", "hot", "유래", "음식", "사진", "영상", "최신", "방법", "하나",
        "리스트", "추천", "명언", "수급", "지랄", "레전드", "전문가", "인정하는", "증거자료", "업로드"
    ]
}
# ==============================================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

COMMON_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
    'Accept-Language': 'ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7'
}

def load_asset(filename):
    """_assets/style.css 및 _assets/app.js 로더 (Vercel·로컬 경로 자동 탐색)"""
    candidates = [
        os.path.join(BASE_DIR, "_assets", filename),
        os.path.join(BASE_DIR, filename),
        os.path.join(os.getcwd(), "_assets", filename),
        os.path.join(os.getcwd(), "api", "_assets", filename),
        os.path.join(os.getcwd(), filename)
    ]
    for path in candidates:
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as f:
                return f.read()
    return f"/* ERROR: {filename} 파일을 _assets 폴더에서 찾을 수 없습니다. */"

def decode_html(res):
    try:
        return res.content.decode('utf-8')
    except UnicodeDecodeError:
        return res.content.decode('cp949', 'replace')

# --- 1. 디시인사이드 골목식당 갤러리 개념글 (1·2페이지 동시 수집) ---
def fetch_dc_page(page_num=1):
    url = f"https://gall.dcinside.com/board/lists/?id=bjwstreet&exception_mode=recommend&page={page_num}"
    headers = {
        **COMMON_HEADERS,
        'Referer': 'https://gall.dcinside.com/board/lists/?id=bjwstreet',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8'
    }
    for _ in range(2):
        try:
            response = requests.get(url, headers=headers, timeout=4.5)
            soup = BeautifulSoup(decode_html(response), 'html.parser')
            posts = soup.select('.us-post')
            results = []
            for post in posts[:50]:
                num_el = post.select_one('.gall_num')
                post_no = num_el.text.strip() if num_el else ''
                if not post_no.isdigit():
                    continue
                title_element = post.select_one('.gall_tit a:not(.icon_pic_n)') or post.select_one('.gall_tit a')
                if title_element and not title_element.text.startswith('공지'):
                    title = title_element.text.strip()
                    href = title_element.get('href', '')
                    link = "https://gall.dcinside.com" + href if href.startswith('/') else href
                    upvotes = post.select_one('.gall_recommend').text.strip() if post.select_one('.gall_recommend') else '0'
                    views = post.select_one('.gall_count').text.strip() if post.select_one('.gall_count') else '0'
                    date = post.select_one('.gall_date').text.strip() if post.select_one('.gall_date') else '-'
                    reply_el = post.select_one('.reply_num')
                    comments = reply_el.text.strip() if reply_el else "[0]"
                    results.append({
                        'no': post_no, 'title': title, 'link': link,
                        'upvotes': upvotes, 'views': views,
                        'comments': comments, 'date': date
                    })
            if len(results) >= 10:
                return results
            time.sleep(0.3)
        except Exception:
            time.sleep(0.3)
    return []

def get_dc_best_posts_with_page2():
    with ThreadPoolExecutor(max_workers=2) as ex:
        f1 = ex.submit(fetch_dc_page, 1)
        f2 = ex.submit(fetch_dc_page, 2)
        p1 = f1.result()
        p2 = f2.result()
    if not p1:
        p1 = [{'no': 'ERR', 'title': '갤러리 일시 응답 지연 (새로고침 해주세요)', 'link': '#', 'upvotes': '0', 'views': '0', 'comments': '[0]', 'date': '-'}]
    p2_meta = {'nos': [x['no'] for x in p2], 'titles': [x['title'] for x in p2]}
    return p1, p2_meta

# --- 2. 뉴스 개별 판독 엔진 (클러스터링 완전 해체) ---
def clean_press_suffix(title, press):
    t = title.strip()
    p = press.strip()
    if p:
        suffix = f" - {p}"
        while t.endswith(suffix):
            t = t[:-len(suffix)].strip()
    t = re.sub(r'\s+-\s+(머니투데이|연합뉴스|뉴시스|뉴스1|한국경제|매일경제|서울경제|이데일리|헤럴드경제|지디넷코리아)$', '', t).strip()
    return t

NEUTRAL_OVERRIDE_PATTERNS = [
    (r"(트리플스타|강승원|재혼|하객\s*포착)", "연예·하객 가십")
]

HARD_RISK_PATTERNS = [
    (r"(벌금형|벌금\s*\d|사법\s*제재|식품위생법|농지법\s*위반|생고기\s*상온|상온\s*운반|공갈.*송치|550만원\s*뜯어)", "사법제재·벌금형·법 위반"),
    (r"(믿었는데|떠나가자|다\s*떠나|등\s*돌린|곡소리|비명|외면|눈물)", "가맹점주 이탈·원성"),
    (r"(가맹점\s*\d+곳\s*줄|매출도?\s*동반\s*하락|가맹.*해지|폐업|폐점|문\s*닫|철수|퇴출|순감소|50곳\s*순감|꺾였다|급감|해지.*급증|가맹점\s*이탈|점주\s*이탈|매출\s*위축|가맹사업.*흔들)", "가맹해지·매출 위축"),
    (r"(적자\s*수렁|반토막|적자\s*전환|무색|3분기도\s*적자|연속\s*적자.*폭락|주가.*폭락|신저가|국내는.*휘청|국내.*휘청|부진의\s*수렁)", "실적 악화·적자 수렁"),
    (r"(유출|침해|해킹|KISA|개인정보|계좌정보|보안\s*논란|수탁사)", "개인정보·보안 사고"),
    (r"(무더기\s*고소|수백명\s*고소|쪼개기|합의금\s*장사|입틀막|종토방.*고소|변호사\s*일침|처벌\s*우려|처벌대상|소송\s*위험|청구포기|패소|피고소)", "고소 남발·법적 분쟁"),
    (r"(위생|원산지|꼼수|책임\s*회피|외주\s*탓|갑질|공정위|국감|불똥|경영\s*부담.*가중|끊이지\s*않는\s*악재|또\s*악재|0원\s*쿠폰.*논란)", "경영 논란·오너리스크")
]

SPIN_PR_PATTERNS = [
    (r"(오너\s*리스크\s*해소|리스크.*완화|백종원\s*일냈다|반등\s*열쇠\s*될까|백종원을\s*죽이려는\s*사람들)", "오너리스크 물타기·옹호"),
    (r"((적자|영업손실|영업적자|손실).*(줄었다|줄였다|줄여|감소|축소|개선|원가\s*잡았다))", "적자 축소 물타기"),
    (r"((줄었다|줄였다|줄여|감소|축소|개선).*(적자|영업손실|영업적자|손실))", "적자 축소 물타기")
]

STANDARD_PR_PATTERNS = [
    (r"(샌드박스|크리에이터.*(협업|IP|식품|손잡|힘|앞세워|승부수)|파삭|원맨쇼.*벗어날까|먹거리.*크리에이터)", "샌드박스·크리에이터 홍보"),
    (r"(태국.*(마트|양념육|통할까|식탁|공략|판매)|방콕\s*직접|CP그룹|양념육\s*4종|동남아\s*(유통|공략)|소스\s*해외사업)", "태국·동남아 소스 홍보"),
    (r"(흑백요리사|흑백요리사3|안성재.*심사위원|심사위원.*계속|녹화\s*완료|우승자.*확정|해외\s*시장.*노린다)", "흑백요리사·방송 홍보"),
    (r"(중국.*매장.*확대|상하이|하루\s*1000잔|불티|무섭게\s*팔린다|中\s*진출|영토\s*확장|아망추.*인기|출점\s*가속|대박\s*조짐|추가\s*출점|더\s*낸다|연착륙)", "중국 빽다방 홍보"),
    (r"(우녹스|이탈리아\s*오븐|맛\s*표준화|파트너십|맞손|업무협약|MOU|협약|협력|공동\s*개발|데이터화|탑재|오븐\s*시장|유럽.*투트랙|꺼낸\s*승부수|배달전문점\s*실험)", "해외·신사업 홍보"),
    (r"(피자.*(배달|알바|라이더|오토바이|직접|시켰더니|시키셨|선물|홍보|나서|변신)|일일\s*배달|하루\s*배달|일일\s*라이더|치즈킥|소방서)", "유튜브 배달쇼 홍보"),
    (r"(소유진|아트하우스|대저택|미술관|내조|애셋맘)", "오너 일가 화제성 언플"),
    (r"(통영\s*굴|통영굴짬뽕|팔도\s*짬뽕|신제품|신메뉴|출시|선보|프로모션|할인|특가|이벤트|나눔점|기부|체험행사)", "신메뉴·이벤트 홍보"),
    (r"(\[똑똑한|\[유통가|\[푸드|브리핑|단신|꽂힌\s*소스시장|성장동력\s*확보)", "보도자료·업계 홍보")
]

def classify_news_v22(text):
    for pattern, reason in NEUTRAL_OVERRIDE_PATTERNS:
        if re.search(pattern, text):
            return "GEN", f"📰 일반 ({reason})", reason
    for pattern, reason in HARD_RISK_PATTERNS:
        if re.search(pattern, text):
            return "RISK", f"🚨 리스크 ({reason})", reason
    for pattern, reason in SPIN_PR_PATTERNS:
        if re.search(pattern, text):
            return "PR", f"🎺 물타기언플 ({reason})", reason
    for pattern, reason in STANDARD_PR_PATTERNS:
        if re.search(pattern, text):
            return "PR", f"🎺 자본언플 ({reason})", reason
    safe_text = text.replace("이탈리아", "이태리")
    for rk in NEWS_KEYWORDS["RISK"]:
        if rk in safe_text:
            return "RISK", f"🚨 리스크 ({rk})", rk
    for pk in NEWS_KEYWORDS["PR"]:
        if pk in safe_text:
            return "PR", f"🎺 자본언플 ({pk})", pk
    return "GEN", "📰 일반동향", "일반동향"

def get_latest_news():
    raw_list = []
    seen_titles = set()

    naver_queries = [
        ("더본코리아 OR 백종원 OR 빽다방 OR 흑백요리사3", '1'),
        ("더본코리아 OR 백종원 벌금형 OR 위반 OR 고소 OR 공갈 OR 폐점 OR 적자 OR 순감", '0'),
        ("더본코리아 OR 백종원 OR 빽다방", '0')
    ]
    for q_str, sort_mode in naver_queries:
        naver_url = f"https://search.naver.com/search.naver?where=news&query={quote(q_str)}&sort={sort_mode}"
        try:
            res = requests.get(naver_url, headers=COMMON_HEADERS, timeout=4.0)
            soup = BeautifulSoup(decode_html(res), 'html.parser')
            for item in soup.select('.news_area, .bx'):
                title_el = item.select_one('.news_tit') or item.select_one('a[href*="news.naver.com"]')
                if not title_el:
                    continue
                raw_t = (title_el.get('title') or title_el.text or '').strip()
                press_el = item.select_one('.info.press') or item.select_one('.press')
                press = press_el.text.replace('언론사 선정', '').strip() if press_el else '언론보도'
                title = clean_press_suffix(raw_t, press)
                if not title or any(sp in title for sp in NEWS_KEYWORDS["SPAM"]):
                    continue
                if not any(k in title for k in ['백종원', '더본', '빽다방', '소유진', '홍콩반점', '연돈', '새마을식당', '빽보이', '신공', '역전우동', '흑백요리사']):
                    continue
                key = re.sub(r'\W+', '', title)[:22]
                if key in seen_titles:
                    continue
                seen_titles.add(key)

                link = title_el.get('href', '#')
                info_spans = item.select('span.info')
                date_str = info_spans[-1].text.strip() if info_spans else '최신'
                raw_list.append({'pure_title': title, 'press': press, 'link': link, 'date': date_str})
        except Exception:
            pass

    rss_queries = [
        "백종원 OR 더본코리아 OR 빽다방 OR 흑백요리사3 when:7d",
        "(백종원 OR 더본코리아) (벌금형 OR 위반 OR 고소 OR 해지 OR 공갈 OR 폐점 OR 순감) when:14d"
    ]
    for rq in rss_queries:
        rss_url = f"https://news.google.com/rss/search?q={quote(rq)}&hl=ko&gl=KR&ceid=KR:ko"
        try:
            res = requests.get(rss_url, headers=COMMON_HEADERS, timeout=4.5)
            feed = feedparser.parse(res.content)
            for entry in feed.entries[:45]:
                full_t = entry.title
                if any(sp in full_t for sp in NEWS_KEYWORDS["SPAM"]):
                    continue
                parts = full_t.rsplit(' - ', 1)
                press = parts[1].strip() if len(parts) > 1 else '뉴스'
                pure_t = clean_press_suffix(parts[0], press)
                if not any(k in pure_t for k in ['백종원', '더본', '빽다방', '소유진', '홍콩반점', '연돈', '새마을식당', '빽보이', '신공', '역전우동', '흑백요리사']):
                    continue
                key = re.sub(r'\W+', '', pure_t)[:22]
                if key in seen_titles:
                    continue
                seen_titles.add(key)
                date_str = entry.published[5:16] if hasattr(entry, 'published') else ''
                raw_list.append({'pure_title': pure_t, 'press': press, 'link': entry.link, 'date': date_str})
        except Exception:
            pass

    if not raw_list:
        return [{'title': '뉴스 로딩 실패', 'pure_title': '뉴스 로딩 실패', 'press': '-', 'link': '#', 'date': '-', 'cat_code': 'GEN', 'cat_label': '오류', 'ai_reason': ''}]

    scored_items = []
    for item in raw_list:
        cat_code, cat_label, ai_reason = classify_news_v22(item['pure_title'])
        scored_items.append({
            'title': item['pure_title'],
            'press': item['press'],
            'pure_title': item['pure_title'],
            'link': item['link'],
            'date': item['date'],
            'cat_code': cat_code,
            'cat_label': cat_label,
            'ai_reason': ai_reason
        })

    risk_items = [c for c in scored_items if c['cat_code'] == 'RISK']
    other_items = [c for c in scored_items if c['cat_code'] != 'RISK']
    return (risk_items[:18] + other_items)[:38]

# --- 3. 네이버 금융 주가 + 펀더멘털/시총 증발 계산 + 전자공시 ---
def get_stock_and_disclosures(ticker_code="475560"):
    api_url = f"https://polling.finance.naver.com/api/realtime?query=SERVICE_ITEM:{ticker_code}"
    total_shares = 14740746
    paik_shares = 8792850
    ipo_price = 34000
    peak_price = 64500
    low_52w = 12130
    margin_call_price = 6875

    stock_info = {
        'price': '오류', 'raw_price': 14100, 'change_str': '-', 'change_plain': '0.00%', 'change_color': '#94a3b8',
        'vol': '-', 'ipo_drop': '-', 'peak_drop': '-', 'margin_safety': 50,
        'mcap_str': '2,078억 원', 'mcap_lost_str': '-7,429억 원',
        'paik_val_str': '1,239억 원', 'from_52w_low': '+16.2%',
        'chart_day': '', 'chart_c_day': '', 'chart_c_week': '', 'chart_c_month': '',
        'disclosures': []
    }
    try:
        res = requests.get(api_url, headers=COMMON_HEADERS, timeout=4)
        data = res.json()
        item = data['result']['areas'][0]['datas'][0]
        nv = int(item['nv'])
        stock_info['raw_price'] = nv
        stock_info['price'] = f"{nv:,}"
        stock_info['vol'] = f"{item.get('aq', 0):,}"
        cv = item['cv']
        cr = item['cr']
        rf = str(item['rf'])
        
        if rf in ['1', '2']:
            stock_info['change_color'] = '#fb7185'
            stock_info['change_plain'] = f"▲ {cv:,} (+{cr}%)"
            stock_info['change_str'] = f"<span style='color:#fb7185; font-weight:700;'>▲ {cv:,} (+{cr}%)</span>"
        elif rf in ['4', '5']:
            stock_info['change_color'] = '#38bdf8'
            stock_info['change_plain'] = f"▼ {cv:,} (-{cr}%)"
            stock_info['change_str'] = f"<span style='color:#38bdf8; font-weight:700;'>▼ {cv:,} (-{cr}%)</span>"
        else:
            stock_info['change_color'] = '#94a3b8'
            stock_info['change_plain'] = f"- {cv:,} (0.00%)"
            stock_info['change_str'] = f"<span style='color:#94a3b8; font-weight:700;'>- {cv:,} (0.00%)</span>"

        stock_info['ipo_drop'] = f"{((nv - ipo_price) / ipo_price) * 100:.1f}%"
        stock_info['peak_drop'] = f"{((nv - peak_price) / peak_price) * 100:.1f}%"
        
        mcap_eok = int((nv * total_shares) / 100000000)
        peak_mcap_eok = int((peak_price * total_shares) / 100000000)
        paik_eok = int((nv * paik_shares) / 100000000)
        stock_info['mcap_str'] = f"{mcap_eok:,}억 원"
        stock_info['mcap_lost_str'] = f"-{peak_mcap_eok - mcap_eok:,}억 원"
        stock_info['paik_val_str'] = f"{paik_eok:,}억 원"
        stock_info['from_52w_low'] = f"+{((nv - low_52w) / low_52w) * 100:.1f}%"

        gauge = int(((nv - margin_call_price) / (ipo_price - margin_call_price)) * 100)
        stock_info['margin_safety'] = max(5, min(100, gauge))

        cb = int(datetime.now().timestamp())
        stock_info['chart_day'] = f"https://ssl.pstatic.net/imgfinance/chart/item/area/day/{ticker_code}.png?sidcode={cb}"
        stock_info['chart_c_day'] = f"https://ssl.pstatic.net/imgfinance/chart/item/candle/day/{ticker_code}.png?sidcode={cb}"
        stock_info['chart_c_week'] = f"https://ssl.pstatic.net/imgfinance/chart/item/candle/week/{ticker_code}.png?sidcode={cb}"
        stock_info['chart_c_month'] = f"https://ssl.pstatic.net/imgfinance/chart/item/candle/month/{ticker_code}.png?sidcode={cb}"
    except Exception:
        pass

    disclosures = []
    try:
        notice_url = f"https://finance.naver.com/item/news_notice.naver?code={ticker_code}&page=1"
        n_headers = {**COMMON_HEADERS, 'Referer': f"https://finance.naver.com/item/news.naver?code={ticker_code}"}
        n_res = requests.get(notice_url, headers=n_headers, timeout=4)
        n_soup = BeautifulSoup(decode_html(n_res), 'html.parser')
        for r in n_soup.select('table.type5 tr'):
            a_el = r.select_one('td.title a')
            if not a_el:
                continue
            d_title = a_el.text.strip()
            if not d_title:
                continue
            href = a_el.get('href', '')
            d_link = "https://finance.naver.com" + href if href.startswith('/') else href
            tds = r.select('td')
            d_info = tds[1].text.strip() if len(tds) > 1 else '공시'
            d_date = tds[2].text.strip() if len(tds) > 2 else ''
            disclosures.append({'title': d_title, 'link': d_link, 'info': d_info, 'date': d_date})
            if len(disclosures) >= 6:
                break
    except Exception:
        pass

    stock_info['disclosures'] = disclosures
    return stock_info

# --- 4. 📺 유튜브 V22 수집 엔진 (오재나·백종원 본채널 최근 12편 수집 + RYD 배틀) ---
YOUTUBE_CHANNELS = [
    {
        "key": "OZN",
        "name": "김재환의 오재나", "group": "CRITIC",
        "handle": "https://www.youtube.com/@studio_OZN",
        "id": "", "sample_vid": "Jp8CJ67Qa2A",
        "mode": "LONG_ONLY", "max_videos": 12,
        "owner_keywords": ["오재나", "studio_OZN"],
        "search_query": "김재환의 오재나 백종원",
        "fallback": [
            {"vid": "Jp8CJ67Qa2A", "title": "백종원의 쌈밥 점주가 대패삼겹살 1심 판결에 항소한 이유?", "date": "2026-11-30", "views": "486,653회", "is_short": False},
            {"vid": "ZwHixkCDwaQ", "title": "백종원과 변호사X는 몇 명이나 고소했을까? #오재나 #김재환PD", "date": "2026-11-16", "views": "637,617회", "is_short": False},
            {"vid": "INoddmJf6dE", "title": "모욕죄는 백종원을 위한 법인가? #에펨코리아 #모욕죄", "date": "2026-11-04", "views": "731,925회", "is_short": False}
        ]
    },
    {
        "key": "TAMKO",
        "name": "탐코 : 탐욕의 코리아", "group": "CRITIC",
        "handle": "https://www.youtube.com/@tamkorea",
        "id": "UC1rn5BnUdP1OGI6vnxh0IbQ", "sample_vid": "LbNF4wQJ9sk",
        "mode": "LONG_ONLY", "max_videos": 4,
        "owner_keywords": ["탐코", "탐욕의 코리아", "tamkorea"],
        "search_query": "탐코 탐욕의 코리아 백종원",
        "fallback": [
            {"vid": "LbNF4wQJ9sk", "title": "숫자가 가리키는 백종원의 종말", "date": "2026-11-03", "views": "19,153회", "is_short": False},
            {"vid": "RkFbcgPNofs", "title": "무너진 백종원 대기업의 꿈", "date": "2026-11-01", "views": "21,712회", "is_short": False}
        ]
    },
    {
        "key": "SILLOK",
        "name": "조선연예실록", "group": "CRITIC",
        "handle": "https://www.youtube.com/@tvsillok",
        "id": "", "sample_vid": "k5djjpipVbE",
        "mode": "LONG_ONLY", "max_videos": 4,
        "owner_keywords": ["조선연예실록", "tvsillok"],
        "search_query": "조선연예실록 백종원",
        "fallback": [
            {"vid": "k5djjpipVbE", "title": "믿었던 빽다방마저 배신하려나?", "date": "2026-11-16", "views": "57,916회", "is_short": False},
            {"vid": "HBakbY09OtM", "title": "백종원 날개가 없다", "date": "2026-11-15", "views": "52,538회", "is_short": False}
        ]
    },
    {
        "key": "PAIK",
        "name": "백종원 본채널", "group": "OFFICIAL",
        "handle": "https://www.youtube.com/@paik_jongwon",
        "id": "UCyn-K7rZLXjGl7VXGweIlcA", "sample_vid": "6NnIoQ1mOKY",
        "mode": "LONG_ONLY", "max_videos": 12,
        "owner_keywords": ["백종원", "PAIK JONG WON"],
        "search_query": "백종원 PAIK JONG WON",
        "fallback": [
            {"vid": "6NnIoQ1mOKY", "title": "겨울 바다의 맛을 제대로 담은 통영굴짬뽕 먹으러 왔습니다", "date": "2026-11-13", "views": "1,916,440회", "is_short": False},
            {"vid": "fGPEmOd53BY", "title": "피자 배달 알바합니다! 그런데 사람들이 못 알아봅니다ㅋㅋ", "date": "2026-11-06", "views": "1,364,758회", "is_short": False}
        ]
    },
    {
        "key": "MRPAIK",
        "name": "Mr. Paik (미국채널)", "group": "OFFICIAL",
        "handle": "https://www.youtube.com/@mr.paik_us_official",
        "id": "", "sample_vid": "IMKlMFCdT5M",
        "mode": "ALL_LATEST", "max_videos": 4,
        "owner_keywords": ["Mr. Paik", "Mr.Paik_US_Official"],
        "search_query": "\"Mr. Paik\" Tteokbokki Bulgogi Chapaguri",
        "fallback": [
            {"vid": "IMKlMFCdT5M", "title": "[Shorts] Chapaguri with Steak! Ultimate Korean Ramen", "date": "2026-11-18", "views": "923회", "is_short": True},
            {"vid": "uOcrFY6aC-g", "title": "[Shorts] The Easiest Korean Bulgogi Recipe!", "date": "2026-11-17", "views": "790회", "is_short": True},
            {"vid": "j0Q9wDBwdK8", "title": "[Shorts] Crispy Spicy Garlic Korean Fried Chicken Recipe!", "date": "2026-11-16", "views": "1,798회", "is_short": True},
            {"vid": "fCFJbPI-U00", "title": "[Shorts] The Easiest Tteokbokki Recipe! Chewy Korean Rice Cakes", "date": "2026-11-16", "views": "888회", "is_short": True}
        ]
    },
    {
        "key": "TBK",
        "name": "TBK (글로벌소스)", "group": "OFFICIAL",
        "handle": "https://www.youtube.com/@TBK_theborn",
        "id": "UCbgdcVitzVvWdngVx3OYTmA", "sample_vid": "joHpz7hNmEM",
        "mode": "ALL_LATEST", "max_videos": 4,
        "owner_keywords": ["TBK"],
        "search_query": "TBK 더본코리아 소스",
        "fallback": [
            {"vid": "joHpz7hNmEM", "title": "미국에서도 그 맛 그대로, K-부대찌개 초간단 레시피", "date": "2026-06-25", "views": "14,363회", "is_short": False}
        ]
    },
    {
        "key": "TASTY",
        "name": "더본 테이스티", "group": "OFFICIAL",
        "handle": "https://www.youtube.com/@theborn_tasty",
        "id": "", "sample_vid": "gazC1wTYt3k",
        "mode": "ALL_LATEST", "max_videos": 4,
        "owner_keywords": ["더본 테이스티", "더본테이스티", "theborn_tasty"],
        "search_query": "\"더본 테이스티\"",
        "fallback": [
            {"vid": "gazC1wTYt3k", "title": "침샘 폭발 주의! 대구의 맛, 막창짬뽕 화보 영상 🎬", "date": "2026-10-20", "views": "111,798회", "is_short": False}
        ]
    },
    {
        "key": "NOW",
        "name": "더본 NOW", "group": "OFFICIAL",
        "handle": "https://www.youtube.com/@theborn_now",
        "id": "", "sample_vid": "nY3ibLP2xbo",
        "mode": "ALL_LATEST", "max_videos": 4,
        "owner_keywords": ["더본NOW", "더본 NOW", "theborn_now"],
        "search_query": "\"더본NOW\"",
        "fallback": [
            {"vid": "nY3ibLP2xbo", "title": "바비큐부터 아이스크림까지 무료?!🔥 창녕 산토끼밥상의 특별한 여름", "date": "2026-10-05", "views": "617회", "is_short": False}
        ]
    }
]

INNERTUBE_CONTEXT = {
    "client": {"hl": "ko", "gl": "KR", "clientName": "WEB", "clientVersion": "2.20251020.01.00"}
}

def format_view_text(v_str):
    v_str = str(v_str).replace('조회수', '').strip()
    if not v_str:
        return '집계중'
    if v_str.isdigit():
        return f"{int(v_str):,}회"
    if not v_str.endswith('회') and not v_str.endswith('중'):
        return v_str + '회'
    return v_str

def parse_view_count_int(v_str):
    if isinstance(v_str, (int, float)):
        return int(v_str)
    s = str(v_str or '').replace('조회수', '').replace('회', '').replace(',', '').strip()
    if not s:
        return 0
    m = re.match(r'^([\d.]+)\s*(억|만|천)?', s)
    if not m:
        digits = re.sub(r'\D+', '', s)
        return int(digits) if digits else 0
    val = float(m.group(1))
    unit = m.group(2)
    mult = {'억': 100000000, '만': 10000, '천': 1000}.get(unit, 1)
    return int(val * mult)

def format_minutes_to_ko_date(diff_min):
    if diff_min < 60:
        return f"{max(1, diff_min)}분 전"
    hours = diff_min // 60
    if hours < 24:
        return f"{hours}시간 전"
    days = hours // 24
    if days < 7:
        return f"{days}일 전"
    weeks = days // 7
    if days < 30:
        return f"{weeks}주 전"
    months = days // 30
    if months < 12:
        return f"{months}개월 전"
    return f"{days // 365}년 전"

def parse_ko_age_to_minutes(date_str):
    if not date_str:
        return 999999
    s = str(date_str).strip()
    if s in ('방금', '오늘', '최신'):
        return 5
    if s == '쇼츠':
        return 50000
    m = re.search(r'(\d+)\s*(초|분|시간|일|주|개월|달|년)', s)
    if m:
        val = int(m.group(1))
        unit = m.group(2)
        mult = {'초': 0.02, '분': 1, '시간': 60, '일': 1440, '주': 10080, '개월': 43200, '달': 43200, '년': 525600}
        return int(val * mult.get(unit, 1440))
    m_iso = re.match(r'(\d{4})-(\d{2})-(\d{2})', s)
    if m_iso:
        try:
            dt = datetime(int(m_iso.group(1)), int(m_iso.group(2)), int(m_iso.group(3)), tzinfo=timezone(timedelta(hours=9)))
            now = datetime.now(timezone(timedelta(hours=9)))
            diff_min = int((now - dt).total_seconds() // 60)
            return max(1, diff_min)
        except Exception:
            pass
    return 999999

def deduplicate_and_sort_videos(videos, max_count=4, reject_older_than_months=18):
    if not videos:
        return []
    max_age_min = reject_older_than_months * 43200
    unique_vids = []
    seen_vids = set()
    seen_titles = set()

    for v in videos:
        if '_age_min' not in v:
            v['_age_min'] = parse_ko_age_to_minutes(v.get('date', ''))
        if 'views_num' not in v:
            v['views_num'] = parse_view_count_int(v.get('views', ''))

    for v in sorted(videos, key=lambda x: x['_age_min']):
        vid = v.get('vid') or v.get('link', '').split('v=')[-1].split('/')[-1]
        clean_t = re.sub(r'^(\[Shorts\]|\[본영상\])\s*', '', v.get('title', ''), flags=re.IGNORECASE)
        norm_t = re.sub(r'\W+', '', clean_t).lower()[:24]
        if not vid or not norm_t or vid in seen_vids or norm_t in seen_titles:
            continue
        if v['_age_min'] <= max_age_min:
            seen_vids.add(vid)
            seen_titles.add(norm_t)
            unique_vids.append(v)

    return unique_vids[:max_count]

def resolve_exact_channel_id(ch):
    if ch.get('id') and ch['id'].startswith('UC'):
        return ch['id']
    try:
        r_url = "https://www.youtube.com/youtubei/v1/navigation/resolve_url?prettyPrint=false"
        payload = {"context": INNERTUBE_CONTEXT, "url": ch['handle']}
        res = requests.post(r_url, json=payload, headers=COMMON_HEADERS, timeout=3)
        if res.status_code == 200:
            cid = res.json().get('endpoint', {}).get('browseEndpoint', {}).get('browseId', '')
            if cid.startswith('UC'):
                ch['id'] = cid
                return cid
    except Exception:
        pass
    if ch.get('sample_vid'):
        try:
            s_url = "https://www.youtube.com/youtubei/v1/search?prettyPrint=false"
            res = requests.post(s_url, json={"context": INNERTUBE_CONTEXT, "query": ch['sample_vid']}, headers=COMMON_HEADERS, timeout=3)
            if res.status_code == 200:
                m_cid = re.search(r'"browseId"\s*:\s*"(UC[a-zA-Z0-9_-]{22})"', res.text)
                if m_cid:
                    ch['id'] = m_cid.group(1)
                    return m_cid.group(1)
        except Exception:
            pass
    return ""

def fetch_channel_rss_videos(cid):
    if not cid or not cid.startswith('UC'):
        return []
    rss_url = f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}"
    out = []
    try:
        res = requests.get(rss_url, headers=COMMON_HEADERS, timeout=3.5)
        if res.status_code != 200:
            return []
        feed = feedparser.parse(res.content)
        now_utc = datetime.now(timezone.utc)
        for entry in feed.entries[:15]:
            vid = getattr(entry, 'yt_videoid', '')
            link = getattr(entry, 'link', f"https://www.youtube.com/watch?v={vid}")
            title = getattr(entry, 'title', '').strip()
            if not vid or not title:
                continue

            is_short = '/shorts/' in link
            age_min = 60
            date_str = "최신"
            pub_raw = getattr(entry, 'published', '')
            if pub_raw:
                try:
                    dt = datetime.fromisoformat(pub_raw.replace('Z', '+00:00'))
                    age_min = max(1, int((now_utc - dt).total_seconds() // 60))
                    date_str = format_minutes_to_ko_date(age_min)
                except Exception:
                    pass

            views_str = "집계중"
            views_num = 0
            media_stats = getattr(entry, 'media_statistics', None)
            if isinstance(media_stats, dict) and media_stats.get('views'):
                views_num = int(media_stats['views'])
                views_str = format_view_text(views_num)

            out.append({
                'vid': vid,
                'title': f"[Shorts] {title}" if (is_short and not title.startswith('[Shorts]')) else title,
                'link': f"https://www.youtube.com/watch?v={vid}",
                'thumb': f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg",
                'date': date_str,
                'views': views_str,
                'views_num': views_num,
                'is_short': is_short,
                '_age_min': age_min
            })
    except Exception:
        pass
    return out

def extract_videos_from_innertube(data_node, max_scan=30, owner_keywords=None, target_cid=None, force_long_only=True):
    videos = []
    seen_vids = set()

    def walk(obj):
        if len(videos) >= max_scan:
            return
        if isinstance(obj, dict):
            if 'channelFeaturedContentRenderer' in obj or 'channelVideoPlayerRenderer' in obj:
                return
            if 'videoRenderer' in obj:
                vr = obj['videoRenderer']
                vid = vr.get('videoId', '')
                if vid and vid not in seen_vids:
                    nav_url = vr.get('navigationEndpoint', {}).get('commandMetadata', {}).get('webCommandMetadata', {}).get('url', '')
                    is_short = '/shorts/' in nav_url
                    if is_short and force_long_only:
                        return

                    if owner_keywords or target_cid:
                        owner_runs = (
                            vr.get('ownerText', {}).get('runs', []) or
                            vr.get('longBylineText', {}).get('runs', []) or
                            vr.get('shortBylineText', {}).get('runs', [])
                        )
                        owner_name = "".join(r.get('text', '') for r in owner_runs)
                        owner_id = owner_runs[0].get('navigationEndpoint', {}).get('browseEndpoint', {}).get('browseId', '') if owner_runs else ""
                        id_ok = bool(target_cid and owner_id == target_cid)
                        name_ok = bool(owner_keywords and any(k.lower() in owner_name.lower() for k in owner_keywords))
                        if (owner_name or owner_id) and not (id_ok or name_ok):
                            return

                    t_runs = vr.get('title', {}).get('runs', [])
                    title = "".join(r.get('text', '') for r in t_runs) if t_runs else vr.get('title', {}).get('simpleText', '')
                    pub = (
                        vr.get('publishedTimeText', {}).get('simpleText', '') or
                        "".join(r.get('text', '') for r in vr.get('publishedTimeText', {}).get('runs', []))
                    ).replace('스트리밍 시간:', '').replace('최초 공개:', '').strip()
                    v_raw = vr.get('viewCountText', {}).get('simpleText', '') or "".join(r.get('text', '') for r in vr.get('viewCountText', {}).get('runs', []))
                    if '시청 중' in v_raw or '예정' in pub or not pub:
                        return
                    if title:
                        seen_vids.add(vid)
                        v_fmt = format_view_text(v_raw)
                        videos.append({
                            'vid': vid,
                            'title': f"[Shorts] {title}" if (is_short and not title.startswith('[Shorts]')) else title,
                            'link': f"https://www.youtube.com/watch?v={vid}",
                            'thumb': f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg",
                            'date': pub,
                            'views': v_fmt,
                            'views_num': parse_view_count_int(v_fmt),
                            'is_short': is_short,
                            '_age_min': parse_ko_age_to_minutes(pub)
                        })
            else:
                for v in obj.values():
                    walk(v)
        elif isinstance(obj, list):
            for item in obj:
                walk(item)

    walk(data_node)
    return videos

def fetch_single_channel(ch):
    cid = resolve_exact_channel_id(ch)
    mode = ch.get('mode', 'LONG_ONLY')
    max_vids = int(ch.get('max_videos', 4))
    max_months = 18 if max_vids >= 10 else 10
    rss_all = []
    tab_long_vids = []
    is_live = False
    b_url = "https://www.youtube.com/youtubei/v1/browse?prettyPrint=false"

    if cid.startswith('UC'):
        rss_all = fetch_channel_rss_videos(cid)
        if rss_all:
            is_live = True

    if cid.startswith('UC'):
        try:
            payload = {"context": INNERTUBE_CONTEXT, "browseId": cid, "params": "EgZ2aWRlb3M="}
            res = requests.post(b_url, json=payload, headers=COMMON_HEADERS, timeout=3.8)
            if res.status_code == 200:
                r_json = res.json()
                tabs = r_json.get('contents', {}).get('twoColumnBrowseResultsRenderer', {}).get('tabs', [])
                videos_tab_content = None
                videos_tab_params = None
                for t in tabs:
                    tr = t.get('tabRenderer', {})
                    t_title = tr.get('title', '')
                    t_url = tr.get('endpoint', {}).get('commandMetadata', {}).get('webCommandMetadata', {}).get('url', '')
                    if t_title in ('동영상', 'Videos') or t_url.endswith('/videos'):
                        if tr.get('content'):
                            videos_tab_content = tr.get('content')
                        else:
                            videos_tab_params = tr.get('endpoint', {}).get('browseEndpoint', {}).get('params')
                        break

                scan_limit = max(24, max_vids + 12)
                if videos_tab_content:
                    tab_long_vids = extract_videos_from_innertube(videos_tab_content, scan_limit, force_long_only=True)
                elif videos_tab_params:
                    res2 = requests.post(b_url, json={"context": INNERTUBE_CONTEXT, "browseId": cid, "params": videos_tab_params}, headers=COMMON_HEADERS, timeout=3.8)
                    if res2.status_code == 200:
                        tabs2 = res2.json().get('contents', {}).get('twoColumnBrowseResultsRenderer', {}).get('tabs', [])
                        for t2 in tabs2:
                            tr2 = t2.get('tabRenderer', {})
                            if tr2.get('content'):
                                tab_long_vids.extend(extract_videos_from_innertube(tr2.get('content'), scan_limit, force_long_only=True))
                if tab_long_vids:
                    is_live = True
        except Exception:
            pass

    if mode == 'ALL_LATEST':
        all_pool = rss_all + tab_long_vids
        vids = deduplicate_and_sort_videos(all_pool, max_count=max_vids, reject_older_than_months=max_months)
        if len(vids) < max_vids:
            for fb in ch.get('fallback', []):
                age_m = parse_ko_age_to_minutes(fb['date'])
                all_pool.append({
                    'vid': fb['vid'], 'title': fb['title'],
                    'link': f"https://www.youtube.com/watch?v={fb['vid']}",
                    'thumb': f"https://i.ytimg.com/vi/{fb['vid']}/mqdefault.jpg",
                    'date': format_minutes_to_ko_date(age_m), 'views': fb['views'],
                    'views_num': parse_view_count_int(fb['views']),
                    'is_short': fb.get('is_short', False), '_age_min': age_m
                })
            vids = deduplicate_and_sort_videos(all_pool, max_count=max_vids, reject_older_than_months=max_months)
        return {'key': ch['key'], 'name': ch['name'], 'group': ch['group'], 'handle': ch['handle'], 'videos': vids[:max_vids], 'is_live': is_live, 'mode': mode, 'max_videos': max_vids}

    long_candidates = [v for v in rss_all if not v.get('is_short')] + tab_long_vids
    vids = deduplicate_and_sort_videos(long_candidates, max_count=max_vids, reject_older_than_months=max_months)

    if len(vids) < max_vids and ch.get('search_query'):
        try:
            s_url = "https://www.youtube.com/youtubei/v1/search?prettyPrint=false"
            res_s = requests.post(s_url, json={"context": INNERTUBE_CONTEXT, "query": ch['search_query'], "params": "CAI="}, headers=COMMON_HEADERS, timeout=3.5)
            if res_s.status_code == 200:
                found_s = extract_videos_from_innertube(
                    res_s.json(), 25,
                    owner_keywords=ch.get('owner_keywords'),
                    target_cid=cid,
                    force_long_only=True
                )
                if found_s:
                    is_live = True
                long_candidates.extend(found_s)
                vids = deduplicate_and_sort_videos(long_candidates, max_count=max_vids, reject_older_than_months=max_months)
        except Exception:
            pass

    if len(vids) < min(4, max_vids):
        for item in ch.get('fallback', []):
            age_m = parse_ko_age_to_minutes(item['date'])
            long_candidates.append({
                'vid': item['vid'], 'title': item['title'],
                'link': f"https://www.youtube.com/watch?v={item['vid']}",
                'thumb': f"https://i.ytimg.com/vi/{item['vid']}/mqdefault.jpg",
                'date': format_minutes_to_ko_date(age_m), 'views': item['views'],
                'views_num': parse_view_count_int(item['views']),
                'is_short': False, '_age_min': age_m
            })
        vids = deduplicate_and_sort_videos(long_candidates, max_count=max_vids, reject_older_than_months=max_months)

    return {'key': ch['key'], 'name': ch['name'], 'group': ch['group'], 'handle': ch['handle'], 'videos': vids[:max_vids], 'is_live': is_live, 'mode': mode, 'max_videos': max_vids}

def fetch_ryd_stats(vid):
    url = f"https://returnyoutubedislikeapi.com/votes?videoId={vid}"
    try:
        res = requests.get(url, headers={'User-Agent': COMMON_HEADERS['User-Agent'], 'Accept': 'application/json'}, timeout=2.5)
        if res.status_code == 200:
            d = res.json()
            return vid, {
                'ok': True,
                'likes': int(d.get('likes') or 0),
                'dislikes': int(d.get('dislikes') or 0),
                'rawLikes': int(d.get('rawLikes') or 0),
                'rawDislikes': int(d.get('rawDislikes') or 0),
                'rating': round(float(d.get('rating') or 0), 2),
                'viewCount': int(d.get('viewCount') or 0)
            }
    except Exception:
        pass
    return vid, {'ok': False, 'likes': 0, 'dislikes': 0, 'rawLikes': 0, 'rawDislikes': 0, 'rating': 0, 'viewCount': 0}

def fetch_youtube_hot_search():
    s_url = "https://www.youtube.com/youtubei/v1/search?prettyPrint=false"
    payload = {"context": INNERTUBE_CONTEXT, "query": "백종원 더본코리아 벌금형", "params": "CAI="}
    videos = []
    seen_vids = set()
    try:
        res = requests.post(s_url, json=payload, headers=COMMON_HEADERS, timeout=3.5)
        if res.status_code == 200:
            data = res.json()
            def walk(obj):
                if len(videos) >= 24:
                    return
                if isinstance(obj, dict):
                    if 'videoRenderer' in obj:
                        vr = obj['videoRenderer']
                        vid = vr.get('videoId', '')
                        if vid and vid not in seen_vids:
                            t_runs = vr.get('title', {}).get('runs', [])
                            title = "".join(r.get('text', '') for r in t_runs) if t_runs else vr.get('title', {}).get('simpleText', '')
                            if not any(k in title for k in ['백종원', '더본', '빽다방', '홍콩반점', '연돈', '오재나', '빽보이', '신공', '조선연예실록', '흑백요리사']):
                                return
                            owner_runs = vr.get('ownerText', {}).get('runs', []) or vr.get('longBylineText', {}).get('runs', [])
                            channel_name = owner_runs[0].get('text', '유튜브') if owner_runs else '유튜브'
                            pub = (
                                vr.get('publishedTimeText', {}).get('simpleText', '') or
                                "".join(r.get('text', '') for r in vr.get('publishedTimeText', {}).get('runs', []))
                            ).replace('스트리밍 시간:', '').replace('최초 공개:', '').strip()
                            v_raw = vr.get('viewCountText', {}).get('simpleText', '') or "".join(r.get('text', '') for r in vr.get('viewCountText', {}).get('runs', []))
                            if '시청 중' in v_raw or '예정' in pub or not pub:
                                return
                            seen_vids.add(vid)
                            v_fmt = format_view_text(v_raw)
                            videos.append({
                                'vid': vid,
                                'title': title,
                                'channel': channel_name,
                                'link': f"https://www.youtube.com/watch?v={vid}",
                                'thumb': f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg",
                                'date': pub,
                                'views': v_fmt,
                                'views_num': parse_view_count_int(v_fmt),
                                '_age_min': parse_ko_age_to_minutes(pub)
                            })
                    else:
                        for v in obj.values(): walk(v)
                elif isinstance(obj, list):
                    for it in obj: walk(it)
            walk(data)
    except Exception:
        pass
    return deduplicate_and_sort_videos(videos, max_count=10, reject_older_than_months=3)

# --- 5. HTML 조립 (style.css / app.js 외부 파일 로드 결합) ---
def generate_html_string():
    with ThreadPoolExecutor(max_workers=10) as executor:
        f_dc = executor.submit(get_dc_best_posts_with_page2)
        f_news = executor.submit(get_latest_news)
        f_stock = executor.submit(get_stock_and_disclosures)
        f_yt = [executor.submit(fetch_single_channel, ch) for ch in YOUTUBE_CHANNELS]
        f_yt_search = executor.submit(fetch_youtube_hot_search)

        dc_posts, dc_page2_meta = f_dc.result()
        news = f_news.result()
        stock = f_stock.result()
        youtube_data = [f.result() for f in f_yt]
        yt_hot_search = f_yt_search.result()

    # 서버에서 오재나·백종원 상위 8편씩 + 탐코/실록 2편 RYD 선제 수집 (잔여 4+4편은 브라우저에서 즉시 보충)
    ryd_target_vids = []
    for ch in youtube_data:
        if ch['key'] in ('OZN', 'PAIK'):
            ryd_target_vids.extend([v['vid'] for v in ch['videos'][:8] if v.get('vid')])
        elif ch['key'] in ('TAMKO', 'SILLOK'):
            ryd_target_vids.extend([v['vid'] for v in ch['videos'][:2] if v.get('vid')])

    ryd_map = {}
    if ryd_target_vids:
        with ThreadPoolExecutor(max_workers=10) as ryd_ex:
            for vid, stats in ryd_ex.map(fetch_ryd_stats, list(dict.fromkeys(ryd_target_vids))):
                ryd_map[vid] = stats

    kst = timezone(timedelta(hours=9))
    current_time = datetime.now(kst).strftime("%Y-%m-%d %H:%M:%S")

    all_titles_for_radar = (
        [p['title'] for p in dc_posts if p.get('no') != 'ERR'] +
        [n['pure_title'] for n in news if '실패' not in n['title']]
    )

    payload_json = json.dumps({
        "dcPosts": dc_posts,
        "newsItems": news,
        "ytChannels": youtube_data,
        "ytSearch": yt_hot_search,
        "rydData": ryd_map,
        "defaultNewsKw": NEWS_KEYWORDS,
        "defaultRadarKw": RADAR_KEYWORDS,
        "rawTitles": all_titles_for_radar,
        "dcPage2Meta": dc_page2_meta
    }, ensure_ascii=False).replace("</", "<\\/")

    disc_html = ""
    if stock['disclosures']:
        for d in stock['disclosures']:
            disc_html += f"""
            <li class="feed-row">
                <div class="meta-row"><span>{d['date']}</span><span class="pill-muted">{d['info']}</span></div>
                <a class="row-title" href="{d['link']}" target="_blank">📑 {d['title']}</a>
            </li>
            """
    else:
        disc_html = "<li class='feed-row'><a href='https://dart.fss.or.kr/' target='_blank' style='color:#64748b;'>최근 신규 공시 없음 (DART 바로가기 ↗)</a></li>"

    css_code = load_asset("style.css")
    js_code = load_asset("app.js")

    html = f"""<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="referrer" content="strict-origin-when-cross-origin">
    <title>THEBORN OSINT COMMAND · V22</title>
    <style>{css_code}</style>
</head>
<body>
<div class="app-shell">
    <!-- 좌측 고정 커맨드 사이드바 -->
    <aside class="sidebar">
        <div class="brand-box">
            <div class="brand-logos">
                <div class="brand-logos-top">
                    <img src="https://clogo.saramin.co.kr/company/logo/201904/01/pp9q4h_a2oy-2rxibo_logo.png" referrerpolicy="no-referrer" alt="더본코리아">
                </div>
                <div class="brand-logos-sub">
                    <img src="https://paikdabang.com/wp-content/themes/paikdabang/assets/images/logo.png" referrerpolicy="no-referrer" alt="빽다방">
                    <img src="https://start.theborn.co.kr/images/brand/hongkong/common/logo.png" referrerpolicy="no-referrer" alt="홍콩반점">
                </div>
            </div>
            <div class="brand-name">빽모니터링 <span>COMMAND</span></div>
            <div class="brand-ver">OSINT PRO V22 · 12R BATTLE</div>
        </div>

        <nav class="nav-menu">
            <button class="nav-btn active" data-view="overview" onclick="switchView('overview')">
                <span>🏛️ 통합 상황실</span><span class="nav-count">1</span>
            </button>
            <button class="nav-btn" data-view="news" onclick="switchView('news')">
                <span>📰 뉴스 대결 보드</span><span class="nav-count" id="navNewsCount">0</span>
            </button>
            <button class="nav-btn" data-view="youtube" onclick="switchView('youtube')">
                <span>🥊 유튜브 12R 전장</span><span class="nav-count" id="navBattleScore">VS</span>
            </button>
            <button class="nav-btn" data-view="dc" onclick="switchView('dc')">
                <span>🦅 골갤 · 천안문</span><span class="nav-count alert" id="navDelCount">0</span>
            </button>
            <button class="nav-btn" data-view="finance" onclick="switchView('finance')">
                <span>📉 주가 · DART</span><span class="nav-count">5</span>
            </button>
        </nav>

        <div class="rail-widget">
            <div style="display:flex; justify-content:space-between; color:var(--muted);">
                <span>475560 더본코리아</span>
                <span id="railStockDiff" style="color:var(--amber);"></span>
            </div>
            <div class="rail-ticker-price" id="currentStockPrice" data-raw="{stock['raw_price']}">{stock['price']}원</div>
            <div style="font-size:0.95em;">{stock['change_str']}</div>
            <div style="margin-top:8px; font-size:0.85em; color:var(--muted); display:flex; justify-content:space-between;">
                <span>마진콜(~6,875)</span><span>공모가 {stock['ipo_drop']}</span>
            </div>
            <div class="mini-bar">
                <div style="width:{stock['margin_safety']}%; background:linear-gradient(90deg, var(--red), var(--amber), var(--green));"></div>
            </div>
        </div>

        <div class="rail-shortcut">
            <div style="font-size:0.72em; color:var(--muted); font-weight:700; padding:0 4px;">원클릭 외부 미니창</div>
            <button class="rail-link-btn" onclick="openSidePopup('https://m.stock.naver.com/domestic/stock/475560/discussion', 'naver_jt')"><span>🪟 네이버 종토방</span><span>↗</span></button>
            <button class="rail-link-btn" onclick="openSidePopup('https://www.fmkorea.com/search.php?mid=best&search_keyword=%EB%B0%B1%EC%A2%85%EC%9B%90&search_target=title_content', 'fmkorea_baek')"><span>🪟 펨코 백종원 포텐</span><span>↗</span></button>
            <button class="rail-link-btn" onclick="openSidePopup('https://gall.dcinside.com/board/lists/?id=bjwstreet', 'dc_all')"><span>🪟 골갤 전체글</span><span>↗</span></button>
        </div>
    </aside>

    <!-- 우측 메인 워크스페이스 -->
    <div class="main-stage">
        <header class="command-header">
            <div class="search-shell">
                <span style="color:var(--muted);">🔍</span>
                <input type="text" id="quickSearchInput" placeholder="뉴스 + 골갤 + 천안문 박제함 통합 즉시 검색..." oninput="applyQuickSearch(this.value)">
                <button id="clearSearchBtn" class="btn btn-red" style="display:none; padding:2px 7px; font-size:0.75em;" onclick="applyQuickSearch('')">✕</button>
                <span class="kbd-hint">/</span>
            </div>
            <div class="header-actions">
                <span>갱신: {current_time}</span>
                <button class="btn" onclick="location.reload()">🔄 새로고침</button>
                <button id="autoRefreshBtn" class="btn" onclick="toggleAutoRefresh()">⏱️ 5분 자동갱신: OFF</button>
                <button class="btn btn-gold" onclick="toggleDrawer('radarDrawer')">⚙️ 명사관리</button>
            </div>
        </header>

        <div class="radar-strip">
            <span class="radar-label">🔥 실시간 레이더</span>
            <span id="radarBadgesContainer" style="display:contents;"></span>
        </div>

        <div class="workspace-body">
            <!-- 핵심명사 설정 드로어 -->
            <div id="radarDrawer" class="drawer-panel">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
                    <b style="color:var(--amber); font-size:0.86em;">⚙️ 실시간 이슈 핵심 명사 관리</b>
                    <button class="btn" style="padding:3px 8px;" onclick="toggleDrawer('radarDrawer')">닫기</button>
                </div>
                <div class="kw-input-row">
                    <input type="text" id="inputRadarBoost" class="kw-input" placeholder="우선 추출 명사 추가 (쉼표 구분)" onkeydown="if(event.key==='Enter') addRadarKw('BOOST')">
                    <button class="btn btn-gold" onclick="addRadarKw('BOOST')">+ 우선추가</button>
                </div>
                <div id="tagsRadarBoost" class="kw-tag-wrap"></div>
                <div class="kw-input-row">
                    <input type="text" id="inputRadarStop" class="kw-input" placeholder="랭킹 제외 불용어 추가" onkeydown="if(event.key==='Enter') addRadarKw('STOP')">
                    <button class="btn btn-red" onclick="addRadarKw('STOP')">+ 제외추가</button>
                </div>
                <div id="tagsRadarStop" class="kw-tag-wrap"></div>
                <div style="display:flex; justify-content:space-between; margin-top:8px;">
                    <button class="btn" onclick="resetRadarDefault()">↺ 초기화</button>
                    <button class="btn btn-cyan" onclick="copyAllPythonConfig()">📋 파이썬 설정 코드 복사</button>
                </div>
            </div>

            <!-- 글로벌 미니 시네마 플레이어 -->
            <div id="inlinePlayerBox" class="cinema-box">
                <div class="cinema-head">
                    <span id="inlinePlayerTitle" style="overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">▶ 재생 중</span>
                    <div style="display:flex; gap:6px; flex-shrink:0;">
                        <button id="popupPlayerBtn" class="btn btn-cyan" style="padding:3px 9px;">🪟 팝업창</button>
                        <button class="btn btn-red" style="padding:3px 9px;" onclick="closeInlineVideo()">✕ 닫기</button>
                    </div>
                </div>
                <div class="cinema-frame-wrap">
                    <iframe id="inlinePlayerFrame" referrerpolicy="strict-origin-when-cross-origin" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" allowfullscreen></iframe>
                </div>
            </div>

            <!-- VIEW 1: 🏛️ 통합 상황실 -->
            <section id="view-overview" class="view-section active">
                <div class="kpi-ribbon">
                    <div class="kpi-card k-cyan">
                        <div class="kpi-top"><span>📉 현재 주가 (고점 {stock['peak_drop']})</span><span>거래량 {stock['vol']}</span></div>
                        <div class="kpi-main">{stock['price']}원</div>
                        <div class="kpi-sub"><span>{stock['change_str']}</span><span>증발 {stock['mcap_lost_str']}</span></div>
                    </div>
                    <div class="kpi-card k-green" style="cursor:pointer;" onclick="switchView('youtube')">
                        <div class="kpi-top"><span>🥊 12R RYD 배틀 (오재나 vs 백종원)</span><span id="kpiBattleScoreTag" style="color:var(--amber);">전장 ↗</span></div>
                        <div class="kpi-main" id="kpiRydMain">집계중...</div>
                        <div class="kpi-sub"><span id="kpiRydSub">RYD 표본 긍정률 대결</span><span id="kpiRydViewsSub" style="color:var(--amber);"></span></div>
                    </div>
                    <div class="kpi-card k-red" style="cursor:pointer;" onclick="switchView('news')">
                        <div class="kpi-top"><span>⚖️ 뉴스 여론 (리스크 vs 언플)</span><span id="kpiNewsTotal">0건</span></div>
                        <div class="kpi-main" id="kpiRiskPct">0% : 0%</div>
                        <div class="mini-bar">
                            <div id="kpiRiskBar" style="background:var(--red); width:50%; transition:0.3s;"></div>
                            <div id="kpiPrBar" style="background:var(--amber); width:50%; transition:0.3s;"></div>
                        </div>
                    </div>
                    <div class="kpi-card k-amber" style="cursor:pointer;" onclick="switchView('dc')">
                        <div class="kpi-top"><span>🚨 골갤 천안문 누적 박제</span><span>포렌식 ↗</span></div>
                        <div class="kpi-main" id="kpiDeletedMain">0건</div>
                        <div class="kpi-sub"><span id="kpiDeletedSub">1·2P 동시 감시 중</span><span id="kpiDcNewSub" style="color:var(--green);"></span></div>
                    </div>
                </div>

                <div class="grid-3">
                    <div class="panel">
                        <div class="panel-head">
                            <span class="panel-title">📰 최신 뉴스 브리핑</span>
                            <button class="btn" style="padding:3px 8px; font-size:0.75em;" onclick="switchView('news')">대결보드 ↗</button>
                        </div>
                        <ul id="overviewNewsList" class="feed-list" style="max-height:560px;"></ul>
                    </div>
                    <div class="panel">
                        <div class="panel-head">
                            <span class="panel-title">📺 유튜브 라이브 + RYD</span>
                            <div class="tab-pills">
                                <button class="tab-pill active" onclick="renderOverviewYt('CRITIC', this)">⚡비판</button>
                                <button class="tab-pill" onclick="renderOverviewYt('OFFICIAL', this)">🛡️공식</button>
                                <button class="tab-pill" onclick="renderOverviewYt('SEARCH', this)">🔥검색</button>
                            </div>
                        </div>
                        <div id="overviewYtList" class="feed-list" style="max-height:560px;"></div>
                    </div>
                    <div class="panel">
                        <div class="panel-head">
                            <span class="panel-title">🦅 골갤 개념글 TOP</span>
                            <button class="btn btn-red" style="padding:3px 8px; font-size:0.75em;" onclick="switchView('dc')">천안문 포렌식 ↗</button>
                        </div>
                        <ul id="overviewDcList" class="feed-list" style="max-height:560px;"></ul>
                    </div>
                </div>
            </section>

            <!-- VIEW 2: 📰 뉴스 대결 보드 -->
            <section id="view-news" class="view-section">
                <div class="panel" style="margin-bottom:14px;">
                    <div class="panel-head" style="margin-bottom:8px;">
                        <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
                            <span class="panel-title">📰 실시간 뉴스 대결 보드</span>
                            <span style="font-size:0.78em; color:var(--muted);">배지 클릭 시 [리스크 ➔ 언플 ➔ 일반 ➔ 자동복구] 순환 + 자가학습</span>
                        </div>
                        <div style="display:flex; gap:6px; flex-wrap:wrap;">
                            <div class="tab-pills">
                                <button id="btnNewsModeSplit" class="tab-pill active" onclick="setNewsLayout('SPLIT')">⚔️ 양면 대결</button>
                                <button id="btnNewsModeList" class="tab-pill" onclick="setNewsLayout('LIST')">📋 통합 리스트</button>
                            </div>
                            <button class="btn btn-gold" onclick="toggleDrawer('newsKwDrawer')">⚙️ 키워드·학습 관리</button>
                        </div>
                    </div>

                    <div style="display:flex; justify-content:space-between; font-size:0.82em; font-weight:700; margin-bottom:5px;">
                        <span id="ratioRiskText" style="color:var(--red);">🚨 리스크 0%</span>
                        <span id="ratioGenText" style="color:var(--cyan);">📰 일반동향 0건</span>
                        <span id="ratioPrText" style="color:var(--amber);">🎺 언플·물타기 0%</span>
                    </div>
                    <div class="mini-bar" style="height:9px;">
                        <div id="newsRiskBar" style="background:var(--red); width:50%; transition:0.3s;"></div>
                        <div id="newsPrBar" style="background:var(--amber); width:50%; transition:0.3s;"></div>
                    </div>

                    <div id="newsKwDrawer" class="drawer-panel" style="margin-top:12px; margin-bottom:0;">
                        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
                            <b style="color:var(--green); font-size:0.82em;">🧠 수동 분류 자가학습 메모리 (클릭 시 삭제)</b>
                            <button class="btn" style="padding:2px 8px; font-size:0.75em;" onclick="clearLearnedMemory()">학습 초기화</button>
                        </div>
                        <div id="tagsLearned" class="kw-tag-wrap"></div>

                        <div class="grid-3" style="margin-top:8px;">
                            <div>
                                <div style="font-size:0.78em; color:var(--red); font-weight:700; margin-bottom:5px;">🚨 리스크 키워드</div>
                                <div class="kw-input-row">
                                    <input type="text" id="inputRiskKw" class="kw-input" placeholder="단어 추가" onkeydown="if(event.key==='Enter') addNewsKw('RISK')">
                                    <button class="btn btn-red" onclick="addNewsKw('RISK')">+</button>
                                </div>
                                <div id="tagsRisk" class="kw-tag-wrap"></div>
                            </div>
                            <div>
                                <div style="font-size:0.78em; color:var(--amber); font-weight:700; margin-bottom:5px;">🎺 언플 키워드</div>
                                <div class="kw-input-row">
                                    <input type="text" id="inputPrKw" class="kw-input" placeholder="단어 추가" onkeydown="if(event.key==='Enter') addNewsKw('PR')">
                                    <button class="btn btn-gold" onclick="addNewsKw('PR')">+</button>
                                </div>
                                <div id="tagsPr" class="kw-tag-wrap"></div>
                            </div>
                            <div>
                                <div style="font-size:0.78em; color:var(--muted); font-weight:700; margin-bottom:5px;">🚫 스팸 제외</div>
                                <div class="kw-input-row">
                                    <input type="text" id="inputSpamKw" class="kw-input" placeholder="제외 단어" onkeydown="if(event.key==='Enter') addNewsKw('SPAM')">
                                    <button class="btn" onclick="addNewsKw('SPAM')">+</button>
                                </div>
                                <div id="tagsSpam" class="kw-tag-wrap"></div>
                            </div>
                        </div>
                        <div style="display:flex; justify-content:space-between; margin-top:8px; padding-top:8px; border-top:1px dashed var(--line);">
                            <button class="btn" onclick="resetNewsDefault()">↺ 뉴스 설정 초기화</button>
                            <button class="btn btn-cyan" onclick="copyAllPythonConfig()">📋 학습 단어 포함 파이썬 코드 복사</button>
                        </div>
                    </div>
                </div>

                <div id="newsSplitBoard" class="grid-2">
                    <div class="panel" style="border-color:rgba(255,77,109,0.35);">
                        <div class="panel-head">
                            <span class="panel-title" style="color:var(--red);">🚨 쟁점 · 사법제재 · 리스크</span>
                            <span class="badge b-risk" id="splitRiskBadge">0건</span>
                        </div>
                        <ul id="newsColRisk" class="feed-list" style="max-height:680px;"></ul>
                    </div>
                    <div class="panel" style="border-color:rgba(251,191,36,0.35);">
                        <div class="panel-head">
                            <span class="panel-title" style="color:var(--amber);">🎺 자본언플 · 물타기 · 신사업 홍보</span>
                            <div style="display:flex; gap:6px; align-items:center;">
                                <label style="font-size:0.76em; color:var(--muted); cursor:pointer; display:flex; align-items:center; gap:4px;">
                                    <input type="checkbox" id="chkIncludeGenInRight" checked onchange="renderAllNewsViews()"> 일반동향 포함
                                </label>
                                <span class="badge b-pr" id="splitPrBadge">0건</span>
                            </div>
                        </div>
                        <ul id="newsColPr" class="feed-list" style="max-height:680px;"></ul>
                    </div>
                </div>

                <div id="newsListBoard" class="panel" style="display:none;">
                    <div class="panel-head">
                        <div class="tab-pills" id="newsFilterTabs">
                            <button class="tab-pill active" data-filter="ALL" onclick="filterNews('ALL', this)">전체</button>
                            <button class="tab-pill" data-filter="RISK" onclick="filterNews('RISK', this)">🚨 리스크</button>
                            <button class="tab-pill" data-filter="PR" onclick="filterNews('PR', this)">🎺 언플·물타기</button>
                            <button class="tab-pill" data-filter="GEN" onclick="filterNews('GEN', this)">📰 일반</button>
                        </div>
                    </div>
                    <ul id="newsUnifiedList" class="feed-list" style="max-height:680px;"></ul>
                </div>
            </section>

            <!-- VIEW 3: 🥊 유튜브 12-ROUND FIGHT NIGHT 전장 -->
            <section id="view-youtube" class="view-section">
                <div class="fight-arena">
                    <div class="fight-topbar">
                        <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
                            <span class="live-pulse-tag"><span class="live-pulse-dot"></span>LIVE 12R MATCH</span>
                            <span style="font-size:1.08em; font-weight:900; color:#fff; letter-spacing:-0.3px;">🥊 김재환 PD <span style="color:var(--amber);">VS</span> 백종원 <span style="color:var(--red); font-size:0.86em;">(스폰서 자본 투여)</span></span>
                            <span class="badge b-pr" id="rydStatusBadge">RYD 표본 수집중...</span>
                        </div>
                        <div style="display:flex; gap:6px; flex-wrap:wrap; align-items:center;">
                            <div class="tab-pills">
                                <button id="btnBattleBaekOnly" class="tab-pill active" onclick="setBattleScope('BAEK_ONLY')">🎯 오재나 '백종원 이슈' vs 12편</button>
                                <button id="btnBattleAll12" class="tab-pill" onclick="setBattleScope('ALL12')">🥊 최근 12편 풀매치</button>
                                <button id="btnBattleShort4" class="tab-pill" onclick="setBattleScope('SHORT4')">⚡ 최근 4편 단기전</button>
                            </div>
                            <button class="btn btn-cyan" style="padding:4px 9px; font-size:0.75em;" onclick="refreshRydFromBrowser(true)">🔄 RYD 재조회</button>
                        </div>
                    </div>

                    <div class="hud-stage">
                        <div class="fighter-hud left">
                            <div class="hud-name-row">
                                <span class="hud-fighter-name">🎬 김재환 PD <span style="font-size:0.72em; color:var(--green); font-weight:700;">ORGANIC</span></span>
                                <span class="hud-big-pct" id="oznHudPct" style="color:var(--green);">-</span>
                            </div>
                            <div class="hp-track"><div class="hp-fill-green" id="oznHpBar" style="width:50%;"></div></div>
                            <div class="hud-sub-stats" id="oznHudStats">데이터 로딩 중...</div>
                        </div>

                        <div class="vs-center-box">
                            <div class="vs-core">VS</div>
                            <div class="round-score-pill" id="roundScorePill">0 : 0</div>
                            <span class="verdict-chip b-pr" id="battleVerdictChip">판정 대기중</span>
                        </div>

                        <div class="fighter-hud right">
                            <div class="hud-name-row">
                                <span class="hud-fighter-name"><span style="font-size:0.72em; color:var(--red); font-weight:700;">SPONSORED</span> 백종원 본채널 💸</span>
                                <span class="hud-big-pct" id="paikHudPct" style="color:var(--red);">-</span>
                            </div>
                            <div class="hp-track"><div class="hp-fill-red" id="paikHpBar" style="width:50%;"></div></div>
                            <div class="hud-sub-stats" id="paikHudStats">데이터 로딩 중...</div>
                        </div>
                    </div>

                    <div class="rounds-grid" id="roundsGrid"></div>

                    <div class="momentum-panel">
                        <div class="momentum-head">
                            <span style="font-weight:800; color:#fff;">📈 최근 12편 라운드별 추이 (막대 클릭 시 즉시 재생)</span>
                            <div class="tab-pills">
                                <button id="btnChartViews" class="tab-pill active" onclick="setChartMetric('VIEWS')">👁️ 조회수 화력 추이</button>
                                <button id="btnChartRyd" class="tab-pill" onclick="setChartMetric('RYD')">👍 RYD 긍정률 추이</button>
                            </div>
                        </div>
                        <div class="momentum-dual" id="momentumDualChart"></div>
                    </div>

                    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:6px; margin-top:9px; font-size:0.71em; color:var(--muted);">
                        <span>💡 백종원 채널은 좋아요 수 비공개 상태이므로 <b>RYD 확장프로그램 실측 표본(rawLikes/rawDislikes)</b>을 직접 비교합니다.</span>
                        <span>Data: <a href="https://returnyoutubedislike.com" target="_blank" style="color:var(--cyan); text-decoration:underline;">Return YouTube Dislike API</a></span>
                    </div>
                </div>

                <div class="panel" style="margin-bottom:14px; padding:10px 16px;">
                    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
                        <span style="font-size:0.88em; font-weight:700; color:var(--sub);">📺 채널별 컴팩트 라이브 피드 (오재나·백종원 최근 12편 / 서브 채널 4편)</span>
                        <div class="tab-pills">
                            <button class="tab-pill active" onclick="switchYtArenaMode('VERSUS', this)">⚔️ 비판 vs 공식 2분할</button>
                            <button class="tab-pill" onclick="switchYtArenaMode('SEARCH', this)">🔥 전체 유튜브 최신 검색</button>
                        </div>
                    </div>
                </div>

                <div id="ytVersusContainer" class="grid-2">
                    <div class="panel" style="border-color:rgba(16,185,129,0.35);">
                        <div class="panel-head">
                            <span class="panel-title" style="color:var(--green);">⚡ 비판 진영 (오재나 12편 · 탐코 · 조선연예실록)</span>
                            <span class="badge b-green">오가닉 + RYD</span>
                        </div>
                        <div id="ytCriticArena"></div>
                    </div>
                    <div class="panel" style="border-color:rgba(255,77,109,0.35);">
                        <div class="panel-head">
                            <span class="panel-title" style="color:var(--red);">🛡️ 백종원 본채널 12편 · 더본 공식 (+미국채널)</span>
                            <span class="badge b-risk">본채널 12편 / 서브 통합</span>
                        </div>
                        <div id="ytOfficialArena"></div>
                    </div>
                </div>

                <div id="ytSearchContainer" class="panel" style="display:none;">
                    <div class="panel-head"><span class="panel-title">🔥 전체 유튜브 최신 이슈 검색 결과</span></div>
                    <div id="ytSearchArena"></div>
                </div>
            </section>

            <!-- VIEW 4: 🦅 골갤 & 천안문 포렌식 아카이브 -->
            <section id="view-dc" class="view-section">
                <div class="grid-dc">
                    <div class="panel">
                        <div class="panel-head">
                            <span class="panel-title" id="dcHeaderTitle">🦅 골목식당 갤러리 개념글 (실시간 50선)</span>
                            <span id="dcNewCountBadge" style="font-size:0.78em; color:var(--green); font-weight:700;"></span>
                        </div>
                        <ul id="dcFullList" class="feed-list" style="max-height:740px;"></ul>
                    </div>

                    <div class="panel" style="border-color:rgba(255,77,109,0.4);">
                        <div class="panel-head">
                            <span class="panel-title" style="color:var(--red);" id="dcDeletedHeadTitle">🚨 천안문 박제소 · 포렌식</span>
                            <div style="display:flex; gap:5px; flex-wrap:wrap;">
                                <button class="btn btn-cyan" style="padding:3px 8px; font-size:0.74em;" onclick="exportDeletedJson()">💾 JSON 백업</button>
                                <button class="btn" style="padding:3px 8px; font-size:0.74em;" onclick="document.getElementById('importJsonFile').click()">📂 복원</button>
                                <input type="file" id="importJsonFile" accept=".json" style="display:none;" onchange="importDeletedJson(event)">
                            </div>
                        </div>

                        <div class="forensic-box">
                            <div style="display:flex; justify-content:space-between; align-items:center; font-size:0.78em;">
                                <span style="color:var(--amber); font-weight:700;">📊 삭제 유형 자동 분류 (클릭해 필터)</span>
                                <span id="forensicTimeHint" style="color:var(--muted);"></span>
                            </div>
                            <div class="forensic-cats" id="forensicStatsGrid"></div>
                        </div>

                        <div style="display:flex; gap:5px; flex-wrap:wrap; margin-bottom:10px;">
                            <button class="btn btn-cyan" style="padding:3px 8px; font-size:0.74em;" onclick="pruneAliveFromDeletedLog()">🧹 1·2P 생존글 정리</button>
                            <button class="btn" style="padding:3px 8px; font-size:0.74em;" onclick="clearUnconfirmedDeleted()">🧹 미확정 비우기</button>
                            <button class="btn btn-red" style="padding:3px 8px; font-size:0.74em;" onclick="clearDeletedHistory()">🗑️ 전체 초기화</button>
                        </div>

                        <ul id="dcDeletedList" class="feed-list" style="max-height:560px;"></ul>
                    </div>
                </div>
            </section>

            <!-- VIEW 5: 📉 주가 · DART 공시 · 커뮤니티 허브 -->
            <section id="view-finance" class="view-section">
                <div class="grid-dc">
                    <div class="panel">
                        <div class="panel-head">
                            <span class="panel-title">📉 더본코리아 (475560) 실시간 차트</span>
                            <div class="tab-pills">
                                <button class="tab-pill active" onclick="switchChart('{stock['chart_day']}', this)">실시간선</button>
                                <button class="tab-pill" onclick="switchChart('{stock['chart_c_day']}', this)">일봉</button>
                                <button class="tab-pill" onclick="switchChart('{stock['chart_c_week']}', this)">주봉</button>
                                <button class="tab-pill" onclick="switchChart('{stock['chart_c_month']}', this)">월봉</button>
                            </div>
                        </div>
                        <img id="stockChartImg" src="{stock['chart_day']}" referrerpolicy="no-referrer" class="chart-img" alt="주가 차트">
                        <div class="kpi-ribbon" style="margin-top:14px; margin-bottom:0;">
                            <div class="kpi-card"><div class="kpi-top"><span>현재 시총</span></div><div class="kpi-main" style="font-size:1.25em;">{stock['mcap_str']}</div></div>
                            <div class="kpi-card k-red"><div class="kpi-top"><span>고점 대비 증발</span></div><div class="kpi-main" style="font-size:1.25em; color:var(--red);">{stock['mcap_lost_str']}</div></div>
                            <div class="kpi-card k-amber"><div class="kpi-top"><span>백종원 지분(59.65%)</span></div><div class="kpi-main" style="font-size:1.25em; color:var(--amber);">{stock['paik_val_str']}</div></div>
                            <div class="kpi-card"><div class="kpi-top"><span>EPS (적자전환)</span></div><div class="kpi-main" style="font-size:1.25em; color:var(--red);">-441원</div></div>
                        </div>
                    </div>

                    <div style="display:flex; flex-direction:column; gap:16px;">
                        <div class="panel">
                            <div class="panel-head"><span class="panel-title">📑 최근 전자공시 (DART 연동)</span></div>
                            <ul class="feed-list" style="max-height:260px;">{disc_html}</ul>
                        </div>
                        <div class="panel">
                            <div class="panel-head"><span class="panel-title">🤬 실시간 종토방 · 커뮤니티 런처</span></div>
                            <div style="display:flex; flex-direction:column; gap:8px;">
                                <button class="rail-link-btn" style="padding:12px;" onclick="openSidePopup('https://m.stock.naver.com/domestic/stock/475560/discussion', 'naver_jt')"><span>🪟 네이버 Npay 종목토론방 & 주주오픈톡</span><span>↗</span></button>
                                <button class="rail-link-btn" style="padding:12px;" onclick="openSidePopup('https://www.fmkorea.com/search.php?mid=best&search_keyword=%EB%B0%B1%EC%A2%85%EC%9B%90&search_target=title_content', 'fmkorea_baek')"><span>🪟 에펨코리아 '백종원' 포텐 검색</span><span>↗</span></button>
                                <button class="rail-link-btn" style="padding:12px;" onclick="openSidePopup('https://gall.dcinside.com/board/lists/?id=bjwstreet', 'dc_all')"><span>🪟 골목식당 갤러리 전체글 실시간</span><span>↗</span></button>
                                <button class="rail-link-btn" style="padding:12px;" onclick="openSidePopup('https://dart.fss.or.kr/', 'dart_fss')"><span>🪟 금융감독원 전자공시시스템 (DART)</span><span>↗</span></button>
                            </div>
                        </div>
                    </div>
                </div>
            </section>
        </div>
    </div>
</div>
<script>window.__THEBORN_DATA__ = {payload_json};</script>
<script>{js_code}</script>
</body>
</html>
"""
    return html

class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-type', 'text/html; charset=utf-8')
        self.end_headers()
        try:
            html_content = generate_html_string()
            self.wfile.write(html_content.encode('utf-8'))
        except Exception as e:
            error_msg = f"<html><body style='background:#090b10;color:#fff;padding:24px;'><h1>로딩 중 에러 발생</h1><p>{e}</p></body></html>"
            self.wfile.write(error_msg.encode('utf-8'))

if __name__ == "__main__":
    html_out = generate_html_string()
    with open("theborn_dashboard.html", "w", encoding="utf-8") as f:
        f.write(html_out)
    print("✅ theborn_dashboard.html V22 (모듈 분리형) 생성 완료!")
