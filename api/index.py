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

COMMON_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
    'Accept-Language': 'ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7'
}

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

# --- 2. 뉴스 개별 판독 엔진 ---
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

def classify_news_v21(text):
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
        cat_code, cat_label, ai_reason = classify_news_v21(item['pure_title'])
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
        'price': '오류', 'raw_price': 14000, 'change_str': '-', 'change_plain': '0.00%', 'change_color': '#94a3b8',
        'vol': '-', 'ipo_drop': '-', 'peak_drop': '-', 'margin_safety': 50,
        'mcap_str': '2,063억 원', 'mcap_lost_str': '-7,444억 원',
        'paik_val_str': '1,231억 원', 'from_52w_low': '+15.4%',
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

# --- 4. 📺 유튜브 + Return YouTube Dislike (RYD) 배틀 데이터 수집 엔진 ---
YOUTUBE_CHANNELS = [
    {
        "key": "OZN",
        "name": "김재환의 오재나", "group": "CRITIC",
        "handle": "https://www.youtube.com/@studio_OZN",
        "id": "", "sample_vid": "Jp8CJ67Qa2A",
        "mode": "LONG_ONLY",
        "owner_keywords": ["오재나", "studio_OZN"],
        "search_query": "김재환의 오재나 백종원",
        "fallback": [
            {"vid": "Jp8CJ67Qa2A", "title": "백종원의 쌈밥 점주가 대패삼겹살 1심 판결에 항소한 이유?", "date": "2026-11-30", "views": "485,133회", "is_short": False},
            {"vid": "ZwHixkCDwaQ", "title": "백종원과 변호사X는 몇 명이나 고소했을까? #오재나 #김재환PD", "date": "2026-11-16", "views": "537,072회", "is_short": False},
            {"vid": "INoddmJf6dE", "title": "모욕죄는 백종원을 위한 법인가? #에펨코리아 #모욕죄", "date": "2026-11-04", "views": "731,925회", "is_short": False}
        ]
    },
    {
        "key": "TAMKO",
        "name": "탐코 : 탐욕의 코리아", "group": "CRITIC",
        "handle": "https://www.youtube.com/@tamkorea",
        "id": "UC1rn5BnUdP1OGI6vnxh0IbQ", "sample_vid": "LbNF4wQJ9sk",
        "mode": "LONG_ONLY",
        "owner_keywords": ["탐코", "탐욕의 코리아", "tamkorea"],
        "search_query": "탐코 탐욕의 코리아 백종원",
        "fallback": [
            {"vid": "LbNF4wQJ9sk", "title": "숫자가 가리키는 백종원의 종말", "date": "2026-11-03", "views": "18,555회", "is_short": False},
            {"vid": "RkFbcgPNofs", "title": "무너진 백종원 대기업의 꿈", "date": "2026-11-01", "views": "21,712회", "is_short": False}
        ]
    },
    {
        "key": "SILLOK",
        "name": "조선연예실록", "group": "CRITIC",
        "handle": "https://www.youtube.com/@tvsillok",
        "id": "", "sample_vid": "k5djjpipVbE",
        "mode": "LONG_ONLY",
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
        "mode": "LONG_ONLY",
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
        "mode": "ALL_LATEST",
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
        "mode": "ALL_LATEST",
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
        "mode": "ALL_LATEST",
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
        "mode": "ALL_LATEST",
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

def deduplicate_and_sort_videos(videos, max_count=4, reject_older_than_months=10):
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

def extract_videos_from_innertube(data_node, max_scan=20, owner_keywords=None, target_cid=None, force_long_only=True):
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
            res = requests.post(b_url, json=payload, headers=COMMON_HEADERS, timeout=3.5)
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

                if videos_tab_content:
                    tab_long_vids = extract_videos_from_innertube(videos_tab_content, 18, force_long_only=True)
                elif videos_tab_params:
                    res2 = requests.post(b_url, json={"context": INNERTUBE_CONTEXT, "browseId": cid, "params": videos_tab_params}, headers=COMMON_HEADERS, timeout=3.5)
                    if res2.status_code == 200:
                        tabs2 = res2.json().get('contents', {}).get('twoColumnBrowseResultsRenderer', {}).get('tabs', [])
                        for t2 in tabs2:
                            tr2 = t2.get('tabRenderer', {})
                            if tr2.get('content'):
                                tab_long_vids.extend(extract_videos_from_innertube(tr2.get('content'), 18, force_long_only=True))
                if tab_long_vids:
                    is_live = True
        except Exception:
            pass

    if mode == 'ALL_LATEST':
        all_pool = rss_all + tab_long_vids
        vids = deduplicate_and_sort_videos(all_pool, max_count=4, reject_older_than_months=10)
        if len(vids) < 4:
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
            vids = deduplicate_and_sort_videos(all_pool, max_count=4, reject_older_than_months=10)
        return {'key': ch['key'], 'name': ch['name'], 'group': ch['group'], 'handle': ch['handle'], 'videos': vids[:4], 'is_live': is_live, 'mode': mode}

    long_candidates = [v for v in rss_all if not v.get('is_short')] + tab_long_vids
    vids = deduplicate_and_sort_videos(long_candidates, max_count=4, reject_older_than_months=6)

    if len(vids) < 4 and ch.get('search_query'):
        try:
            s_url = "https://www.youtube.com/youtubei/v1/search?prettyPrint=false"
            res_s = requests.post(s_url, json={"context": INNERTUBE_CONTEXT, "query": ch['search_query'], "params": "CAI="}, headers=COMMON_HEADERS, timeout=3.5)
            if res_s.status_code == 200:
                found_s = extract_videos_from_innertube(
                    res_s.json(), 20,
                    owner_keywords=ch.get('owner_keywords'),
                    target_cid=cid,
                    force_long_only=True
                )
                if found_s:
                    is_live = True
                long_candidates.extend(found_s)
                vids = deduplicate_and_sort_videos(long_candidates, max_count=4, reject_older_than_months=6)
        except Exception:
            pass

    if len(vids) < 4:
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
        vids = deduplicate_and_sort_videos(long_candidates, max_count=4, reject_older_than_months=6)

    return {'key': ch['key'], 'name': ch['name'], 'group': ch['group'], 'handle': ch['handle'], 'videos': vids[:4], 'is_live': is_live, 'mode': mode}

def fetch_ryd_stats(vid):
    """Return YouTube Dislike (RYD) 공개 API로 좋아요/싫어요 추정치 + 확장프로그램 실측 표본(rawLikes/rawDislikes) 수집"""
    url = f"https://returnyoutubedislikeapi.com/votes?videoId={vid}"
    try:
        res = requests.get(url, headers={'User-Agent': COMMON_HEADERS['User-Agent'], 'Accept': 'application/json'}, timeout=2.8)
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

# --- 5. V21 HTML 인텔리전스 상황실 (로고 2단 정비 + 컴팩트 유튜브 + 김재환PD vs 백종원 RYD 배틀) ---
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

    # 핵심 대결 채널(오재나 4편 + 백종원 본채널 4편 + 탐코/실록 최신 2편) RYD 표본 병렬 수집
    ryd_target_vids = []
    for ch in youtube_data:
        if ch['key'] in ('OZN', 'PAIK'):
            ryd_target_vids.extend([v['vid'] for v in ch['videos'] if v.get('vid')])
        elif ch['key'] in ('TAMKO', 'SILLOK'):
            ryd_target_vids.extend([v['vid'] for v in ch['videos'][:2] if v.get('vid')])

    ryd_map = {}
    if ryd_target_vids:
        with ThreadPoolExecutor(max_workers=8) as ryd_ex:
            for vid, stats in ryd_ex.map(fetch_ryd_stats, list(dict.fromkeys(ryd_target_vids))):
                ryd_map[vid] = stats

    kst = timezone(timedelta(hours=9))
    current_time = datetime.now(kst).strftime("%Y-%m-%d %H:%M:%S")

    all_titles_for_radar = (
        [p['title'] for p in dc_posts if p.get('no') != 'ERR'] +
        [n['pure_title'] for n in news if '실패' not in n['title']]
    )

    dc_posts_json = json.dumps(dc_posts, ensure_ascii=False)
    news_items_json = json.dumps(news, ensure_ascii=False)
    yt_channels_json = json.dumps(youtube_data, ensure_ascii=False)
    yt_search_json = json.dumps(yt_hot_search, ensure_ascii=False)
    ryd_map_json = json.dumps(ryd_map, ensure_ascii=False)
    default_news_kw_json = json.dumps(NEWS_KEYWORDS, ensure_ascii=False)
    default_radar_kw_json = json.dumps(RADAR_KEYWORDS, ensure_ascii=False)
    raw_titles_json = json.dumps(all_titles_for_radar, ensure_ascii=False)
    dc_page2_json = json.dumps(dc_page2_meta, ensure_ascii=False)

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

    html = f"""<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="referrer" content="strict-origin-when-cross-origin">
    <title>THEBORN OSINT COMMAND · V21</title>
    <style>
        :root {{
            --bg-app: #090b10;
            --bg-rail: #0e1118;
            --bg-panel: #121620;
            --bg-card: #161b27;
            --bg-hover: #1d2434;
            --line: #232a3b;
            --line-strong: #323c54;
            --red: #ff4d6d;
            --red-dim: rgba(255, 77, 109, 0.14);
            --amber: #fbbf24;
            --amber-dim: rgba(251, 191, 36, 0.12);
            --cyan: #38bdf8;
            --cyan-dim: rgba(56, 189, 248, 0.13);
            --green: #10b981;
            --green-dim: rgba(16, 185, 129, 0.14);
            --text: #f1f5f9;
            --sub: #cbd5e1;
            --muted: #7c8aa5;
        }}
        * {{ box-sizing: border-box; }}
        html, body {{
            margin: 0; padding: 0; height: 100%;
            background: var(--bg-app);
            color: var(--text);
            font-family: 'Pretendard', -apple-system, BlinkMacSystemFont, 'Malgun Gothic', sans-serif;
            font-variant-numeric: tabular-nums;
        }}
        a {{ color: var(--text); text-decoration: none; transition: color 0.15s; }}
        a:hover {{ color: var(--cyan); }}
        button {{ font-family: inherit; }}

        .app-shell {{ display: grid; grid-template-columns: 236px 1fr; min-height: 100vh; }}
        @media (max-width: 1024px) {{ .app-shell {{ grid-template-columns: 1fr; }} }}

        /* 좌측 커맨드 사이드바 */
        .sidebar {{
            background: var(--bg-rail);
            border-right: 1px solid var(--line);
            padding: 16px 14px;
            display: flex;
            flex-direction: column;
            gap: 14px;
            position: sticky;
            top: 0;
            height: 100vh;
            overflow-y: auto;
        }}
        @media (max-width: 1024px) {{
            .sidebar {{ position: static; height: auto; border-right: none; border-bottom: 1px solid var(--line); }}
        }}

        /* V21 수정: 겹침·잘림 없는 2단 브랜드 로고 박스 */
        .brand-box {{
            display: flex; flex-direction: column; gap: 9px;
            padding-bottom: 14px; border-bottom: 1px solid var(--line);
        }}
        .brand-logos {{
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 6px;
            background: #ffffff;
            padding: 9px 10px;
            border-radius: 10px;
            width: 100%;
            overflow: hidden;
            box-shadow: 0 3px 10px rgba(0,0,0,0.35);
        }}
        .brand-logos-top {{
            display: flex;
            justify-content: center;
            align-items: center;
            width: 100%;
        }}
        .brand-logos-top img {{
            height: 20px;
            max-width: 155px;
            width: auto;
            object-fit: contain;
            display: block;
        }}
        .brand-logos-sub {{
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 12px;
            width: 100%;
            padding-top: 6px;
            border-top: 1px solid #e2e8f0;
        }}
        .brand-logos-sub img {{
            height: 16px;
            max-width: 78px;
            width: auto;
            object-fit: contain;
            display: block;
        }}
        .brand-name {{ font-size: 1.05em; font-weight: 800; letter-spacing: -0.4px; text-align: center; }}
        .brand-name span {{ color: var(--red); }}
        .brand-ver {{ font-size: 0.72em; color: var(--muted); text-align: center; letter-spacing: 0.5px; }}

        .nav-menu {{ display: flex; flex-direction: column; gap: 5px; }}
        @media (max-width: 1024px) {{ .nav-menu {{ flex-direction: row; flex-wrap: wrap; }} }}
        .nav-btn {{
            width: 100%;
            background: transparent;
            color: var(--sub);
            border: 1px solid transparent;
            border-radius: 10px;
            padding: 10px 12px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            cursor: pointer;
            font-size: 0.88em;
            font-weight: 600;
            transition: all 0.15s;
            text-align: left;
        }}
        @media (max-width: 1024px) {{ .nav-btn {{ width: auto; flex: 1; }} }}
        .nav-btn:hover {{ background: var(--bg-card); color: #fff; }}
        .nav-btn.active {{
            background: linear-gradient(135deg, rgba(56,189,248,0.16), rgba(255,77,109,0.08));
            border-color: rgba(56,189,248,0.45);
            color: #fff;
            box-shadow: 0 2px 12px rgba(56,189,248,0.12);
        }}
        .nav-count {{
            font-size: 0.78em; padding: 2px 7px; border-radius: 999px;
            background: #1e2536; color: var(--muted); font-weight: 700;
        }}
        .nav-btn.active .nav-count {{ background: var(--cyan); color: #090b10; }}
        .nav-count.alert {{ background: var(--red-dim); color: var(--red); border: 1px solid rgba(255,77,109,0.35); }}

        .rail-widget {{
            background: var(--bg-panel);
            border: 1px solid var(--line);
            border-radius: 10px;
            padding: 12px;
            font-size: 0.8em;
        }}
        .rail-ticker-price {{ font-size: 1.55em; font-weight: 800; color: #fff; margin: 4px 0; }}
        .rail-shortcut {{
            margin-top: auto;
            display: flex; flex-direction: column; gap: 6px;
            padding-top: 12px; border-top: 1px solid var(--line);
        }}
        .rail-link-btn {{
            background: #151b28; color: var(--sub); border: 1px solid var(--line);
            border-radius: 8px; padding: 8px 10px; font-size: 0.78em; font-weight: 600;
            cursor: pointer; display: flex; justify-content: space-between; align-items: center;
        }}
        .rail-link-btn:hover {{ border-color: var(--cyan); color: #fff; background: #1c2436; }}

        /* 우측 메인 영역 */
        .main-stage {{ display: flex; flex-direction: column; min-width: 0; }}
        .command-header {{
            position: sticky; top: 0; z-index: 40;
            background: rgba(9, 11, 16, 0.88);
            backdrop-filter: blur(12px);
            border-bottom: 1px solid var(--line);
            padding: 11px 22px;
            display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
        }}
        .search-shell {{
            display: flex; align-items: center; gap: 6px; flex: 1; max-width: 480px;
            background: var(--bg-panel); border: 1px solid var(--line-strong);
            border-radius: 9px; padding: 4px 10px;
        }}
        .search-shell:focus-within {{ border-color: var(--cyan); box-shadow: 0 0 0 2px rgba(56,189,248,0.15); }}
        .search-shell input {{
            flex: 1; background: transparent; border: none; color: #fff;
            font-size: 0.86em; outline: none; padding: 4px;
        }}
        .kbd-hint {{ font-size: 0.7em; color: var(--muted); border: 1px solid var(--line-strong); padding: 1px 5px; border-radius: 4px; }}
        .header-actions {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; font-size: 0.8em; color: var(--muted); }}

        .btn {{
            background: var(--bg-card); color: var(--sub); border: 1px solid var(--line-strong);
            border-radius: 8px; padding: 6px 11px; font-size: 0.8em; font-weight: 600;
            cursor: pointer; transition: 0.15s; display: inline-flex; align-items: center; gap: 5px;
        }}
        .btn:hover {{ background: var(--bg-hover); color: #fff; border-color: var(--cyan); }}
        .btn-red {{ background: var(--red-dim); color: var(--red); border-color: rgba(255,77,109,0.4); }}
        .btn-red:hover {{ background: var(--red); color: #fff; }}
        .btn-cyan {{ background: var(--cyan-dim); color: var(--cyan); border-color: rgba(56,189,248,0.4); }}
        .btn-cyan:hover {{ background: var(--cyan); color: #090b10; }}
        .btn-gold {{ background: var(--amber-dim); color: var(--amber); border-color: rgba(251,191,36,0.4); }}

        .radar-strip {{
            background: var(--bg-rail);
            border-bottom: 1px solid var(--line);
            padding: 8px 22px;
            display: flex; align-items: center; gap: 7px; flex-wrap: wrap;
        }}
        .radar-label {{ font-size: 0.78em; font-weight: 700; color: var(--amber); margin-right: 4px; }}
        .kw-chip {{
            background: #171d2b; color: var(--sub); border: 1px solid var(--line);
            padding: 3px 9px; border-radius: 999px; font-size: 0.78em;
            cursor: pointer; display: inline-flex; align-items: center; gap: 4px; transition: 0.12s;
        }}
        .kw-chip:hover {{ border-color: var(--cyan); color: #fff; }}
        .kw-chip.active {{ background: var(--cyan); color: #090b10; border-color: var(--cyan); font-weight: 700; }}
        .kw-chip.active b {{ color: #090b10; }}
        .kw-chip.boosted {{ border-color: rgba(251,191,36,0.4); }}
        .kw-chip b {{ color: var(--red); }}
        .kw-chip .x-ban {{ color: var(--muted); padding-left: 2px; font-size: 1.05em; }}
        .kw-chip .x-ban:hover {{ color: var(--red); }}

        .workspace-body {{ padding: 18px 22px 36px 22px; flex: 1; }}
        .view-section {{ display: none; animation: fadeIn 0.18s ease; }}
        .view-section.active {{ display: block; }}
        @keyframes fadeIn {{ from {{ opacity: 0; transform: translateY(4px); }} to {{ opacity: 1; transform: translateY(0); }} }}

        .kpi-ribbon {{
            display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-bottom: 18px;
        }}
        @media (max-width: 1100px) {{ .kpi-ribbon {{ grid-template-columns: repeat(2, 1fr); }} }}
        @media (max-width: 600px) {{ .kpi-ribbon {{ grid-template-columns: 1fr; }} }}
        .kpi-card {{
            background: var(--bg-panel);
            border: 1px solid var(--line);
            border-radius: 12px;
            padding: 14px 16px;
            display: flex; flex-direction: column; gap: 6px;
            position: relative; overflow: hidden;
        }}
        .kpi-card::before {{
            content: ''; position: absolute; top: 0; left: 0; right: 0; height: 2px;
            background: var(--line-strong);
        }}
        .kpi-card.k-red::before {{ background: linear-gradient(90deg, var(--red), transparent); }}
        .kpi-card.k-amber::before {{ background: linear-gradient(90deg, var(--amber), transparent); }}
        .kpi-card.k-cyan::before {{ background: linear-gradient(90deg, var(--cyan), transparent); }}
        .kpi-card.k-green::before {{ background: linear-gradient(90deg, var(--green), transparent); }}
        .kpi-top {{ display: flex; justify-content: space-between; align-items: center; font-size: 0.76em; color: var(--muted); font-weight: 600; }}
        .kpi-main {{ font-size: 1.55em; font-weight: 800; color: #fff; letter-spacing: -0.5px; }}
        .kpi-sub {{ font-size: 0.77em; color: var(--sub); display: flex; justify-content: space-between; gap: 6px; }}
        .mini-bar {{ height: 6px; width: 100%; background: #1e2536; border-radius: 99px; overflow: hidden; display: flex; margin-top: 2px; }}

        .grid-3 {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; }}
        .grid-2 {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 16px; }}
        .grid-dc {{ display: grid; grid-template-columns: 1.25fr 1fr; gap: 16px; }}
        @media (max-width: 1200px) {{ .grid-3 {{ grid-template-columns: 1fr 1fr; }} .grid-dc {{ grid-template-columns: 1fr; }} }}
        @media (max-width: 820px) {{ .grid-3, .grid-2 {{ grid-template-columns: 1fr; }} }}

        .panel {{
            background: var(--bg-panel);
            border: 1px solid var(--line);
            border-radius: 13px;
            padding: 16px 18px;
            display: flex; flex-direction: column;
            min-width: 0;
        }}
        .panel-head {{
            display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap;
            padding-bottom: 11px; margin-bottom: 12px; border-bottom: 1px solid var(--line);
        }}
        .panel-title {{ font-size: 0.98em; font-weight: 700; color: #fff; display: flex; align-items: center; gap: 6px; }}

        .feed-list {{ list-style: none; padding: 0; margin: 0; overflow-y: auto; max-height: 620px; padding-right: 4px; }}
        .feed-list::-webkit-scrollbar {{ width: 5px; }}
        .feed-list::-webkit-scrollbar-thumb {{ background: #2b354a; border-radius: 99px; }}
        .feed-row {{
            padding: 10px 10px;
            border-bottom: 1px solid #1b2130;
            border-radius: 7px;
            transition: background 0.12s;
        }}
        .feed-row:hover {{ background: rgba(255,255,255,0.03); }}
        .feed-row:last-child {{ border-bottom: none; }}
        .meta-row {{ font-size: 0.75em; color: var(--muted); display: flex; align-items: center; justify-content: space-between; gap: 6px; flex-wrap: wrap; margin-bottom: 4px; }}
        .row-title {{ font-size: 0.9em; font-weight: 600; line-height: 1.42; display: block; word-break: keep-all; }}

        .badge {{ padding: 2px 7px; border-radius: 5px; font-size: 0.74em; font-weight: 700; display: inline-flex; align-items: center; gap: 4px; }}
        .b-risk {{ background: var(--red-dim); color: #ff6b81; border: 1px solid rgba(255,77,109,0.35); }}
        .b-pr {{ background: var(--amber-dim); color: var(--amber); border: 1px solid rgba(251,191,36,0.35); }}
        .b-gen {{ background: var(--cyan-dim); color: var(--cyan); border: 1px solid rgba(56,189,248,0.35); }}
        .b-green {{ background: var(--green-dim); color: #34d399; border: 1px solid rgba(16,185,129,0.35); }}
        .b-new {{ background: var(--green); color: #052e16; font-weight: 800; padding: 1px 5px; border-radius: 4px; font-size: 0.72em; }}
        .pill-muted {{ background: #1d2434; color: var(--sub); padding: 1px 6px; border-radius: 4px; font-size: 0.9em; }}

        .news-card-risk {{ border-left: 3px solid var(--red); margin-bottom: 4px; }}
        .news-card-pr {{ border-left: 3px solid var(--amber); margin-bottom: 4px; }}
        .news-card-gen {{ border-left: 3px solid var(--cyan); margin-bottom: 4px; }}

        /* ⚔️ V21 신규: 김재환 PD vs 백종원 RYD 배틀 스코어보드 */
        .battle-arena {{
            background: linear-gradient(135deg, rgba(16,185,129,0.06) 0%, #121620 48%, rgba(255,77,109,0.07) 100%);
            border: 1px solid var(--line-strong);
            border-radius: 14px;
            padding: 16px 18px;
            margin-bottom: 16px;
        }}
        .battle-fighters {{
            display: grid;
            grid-template-columns: 1fr auto 1fr;
            align-items: center;
            gap: 14px;
            margin-bottom: 14px;
        }}
        @media (max-width: 720px) {{ .battle-fighters {{ grid-template-columns: 1fr; text-align: center; }} }}
        .fighter-box {{
            background: rgba(14, 17, 24, 0.85);
            border: 1px solid var(--line);
            border-radius: 11px;
            padding: 12px 14px;
        }}
        .fighter-box.left {{ border-left: 4px solid var(--green); }}
        .fighter-box.right {{ border-right: 4px solid var(--red); text-align: right; }}
        @media (max-width: 720px) {{ .fighter-box.right {{ text-align: left; border-right: 1px solid var(--line); border-left: 4px solid var(--red); }} }}
        .fighter-title {{ font-size: 1.02em; font-weight: 800; color: #fff; margin-bottom: 3px; }}
        .fighter-tag {{ font-size: 0.74em; color: var(--muted); }}
        .vs-emblem {{
            font-size: 1.35em; font-weight: 900; color: var(--amber);
            background: #0d1018; border: 1px solid rgba(251,191,36,0.4);
            width: 46px; height: 46px; border-radius: 50%;
            display: flex; align-items: center; justify-content: center;
            margin: 0 auto;
        }}
        .battle-metrics-grid {{
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 12px;
        }}
        @media (max-width: 960px) {{ .battle-metrics-grid {{ grid-template-columns: 1fr; }} }}
        .b-metric-card {{
            background: #0d1018;
            border: 1px solid var(--line);
            border-radius: 10px;
            padding: 11px 13px;
        }}
        .b-metric-label {{ font-size: 0.75em; color: var(--muted); font-weight: 700; text-align: center; margin-bottom: 7px; }}
        .b-metric-vals {{ display: flex; justify-content: space-between; align-items: baseline; font-size: 0.92em; font-weight: 800; margin-bottom: 6px; gap: 8px; }}
        .tug-bar {{ height: 9px; border-radius: 99px; background: #1e2536; overflow: hidden; display: flex; }}
        .b-metric-foot {{ display: flex; justify-content: space-between; font-size: 0.72em; color: var(--muted); margin-top: 6px; }}

        /* V21 수정: 소형 썸네일 컴팩트 유튜브 리스트 (대형 썸네일 폐기) */
        .yt-compact-row {{
            display: flex;
            gap: 12px;
            padding: 10px 8px;
            border-bottom: 1px solid #1b2130;
            align-items: flex-start;
            border-radius: 8px;
            transition: background 0.12s;
        }}
        .yt-compact-row:hover {{ background: rgba(255,255,255,0.03); }}
        .yt-compact-row:last-child {{ border-bottom: none; }}
        .yt-thumb-sm {{
            width: 118px;
            height: 66px;
            border-radius: 7px;
            overflow: hidden;
            flex-shrink: 0;
            position: relative;
            cursor: pointer;
            background: #000;
            border: 1px solid var(--line);
        }}
        .yt-thumb-sm img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
        .yt-thumb-play {{
            position: absolute; inset: 0;
            background: rgba(0,0,0,0.42); color: #fff;
            display: flex; align-items: center; justify-content: center;
            font-size: 1.05em; opacity: 0; transition: opacity 0.15s;
        }}
        .yt-thumb-sm:hover .yt-thumb-play {{ opacity: 1; }}
        .yt-row-body {{ flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 4px; }}
        .yt-row-title {{
            font-size: 0.88em; font-weight: 600; line-height: 1.38;
            display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;
            word-break: keep-all;
        }}
        .yt-row-meta {{ font-size: 0.75em; color: var(--muted); display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }}

        /* 개별 영상 RYD 좋/싫 마이크로 바 */
        .ryd-box {{
            margin-top: 3px;
            background: #0d1018;
            border: 1px solid #1f2636;
            border-radius: 6px;
            padding: 5px 8px;
            font-size: 0.73em;
        }}
        .ryd-top {{ display: flex; justify-content: space-between; align-items: center; gap: 6px; flex-wrap: wrap; margin-bottom: 4px; }}
        .ryd-bar {{ height: 5px; width: 100%; background: #262e40; border-radius: 99px; overflow: hidden; display: flex; }}
        .ryd-like-fill {{ background: var(--green); height: 100%; }}
        .ryd-dislike-fill {{ background: var(--red); height: 100%; }}

        .ch-header-bar {{
            display: flex; justify-content: space-between; align-items: center;
            padding: 7px 11px; margin: 14px 0 6px 0;
            background: #0d1018; border: 1px solid var(--line); border-radius: 8px;
        }}
        .ch-header-bar:first-child {{ margin-top: 0; }}
        .ch-header-bar a {{ font-weight: 700; font-size: 0.9em; color: #e2e8f0; }}

        .cinema-box {{
            display: none; background: #000; border: 1px solid var(--cyan);
            border-radius: 12px; padding: 10px; margin-bottom: 16px;
        }}
        .cinema-head {{ display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 8px; font-size: 0.85em; font-weight: 700; color: var(--cyan); }}
        .cinema-frame-wrap {{ position: relative; padding-bottom: 42%; height: 0; overflow: hidden; border-radius: 8px; max-height: 460px; }}
        @media (max-width: 820px) {{ .cinema-frame-wrap {{ padding-bottom: 56.25%; }} }}
        .cinema-frame-wrap iframe {{ position: absolute; inset: 0; width: 100%; height: 100%; border: 0; }}

        .forensic-box {{
            background: #0d1018; border: 1px solid rgba(255,77,109,0.3);
            border-radius: 10px; padding: 12px 14px; margin-bottom: 12px;
        }}
        .forensic-cats {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin-top: 8px; }}
        @media (max-width: 640px) {{ .forensic-cats {{ grid-template-columns: repeat(2, 1fr); }} }}
        .f-stat {{
            background: var(--bg-card); border: 1px solid var(--line); border-radius: 8px;
            padding: 8px; text-align: center; cursor: pointer; transition: 0.12s;
        }}
        .f-stat:hover, .f-stat.active {{ border-color: var(--red); background: var(--red-dim); }}
        .f-stat-lbl {{ font-size: 0.72em; color: var(--muted); }}
        .f-stat-num {{ font-size: 1.15em; font-weight: 800; color: #fff; margin-top: 2px; }}

        .drawer-panel {{
            display: none; background: #0e121b; border: 1px solid var(--line-strong);
            border-radius: 10px; padding: 14px; margin-bottom: 14px;
        }}
        .kw-input-row {{ display: flex; gap: 6px; margin-bottom: 8px; }}
        .kw-input {{ flex: 1; background: #161c2a; border: 1px solid var(--line-strong); color: #fff; padding: 6px 10px; border-radius: 7px; font-size: 0.8em; }}
        .kw-tag-wrap {{ display: flex; flex-wrap: wrap; gap: 5px; max-height: 95px; overflow-y: auto; margin-bottom: 10px; }}
        .kw-edit-tag {{ padding: 2px 7px; border-radius: 5px; font-size: 0.75em; cursor: pointer; }}
        .kw-edit-tag:hover {{ text-decoration: line-through; opacity: 0.8; }}

        .tab-pills {{ display: flex; gap: 5px; flex-wrap: wrap; }}
        .tab-pill {{
            background: var(--bg-card); color: var(--muted); border: 1px solid var(--line);
            padding: 4px 10px; border-radius: 7px; font-size: 0.78em; font-weight: 700; cursor: pointer;
        }}
        .tab-pill.active {{ background: var(--cyan); color: #090b10; border-color: var(--cyan); }}
        .chart-img {{ width: 100%; border-radius: 10px; filter: invert(0.92) hue-rotate(180deg) contrast(1.05); border: 1px solid var(--line); }}
    </style>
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
            <div class="brand-ver">OSINT PRO V21 · 단축키 1~5</div>
        </div>

        <nav class="nav-menu">
            <button class="nav-btn active" data-view="overview" onclick="switchView('overview')">
                <span>🏛️ 통합 상황실</span><span class="nav-count">1</span>
            </button>
            <button class="nav-btn" data-view="news" onclick="switchView('news')">
                <span>📰 뉴스 대결 보드</span><span class="nav-count" id="navNewsCount">0</span>
            </button>
            <button class="nav-btn" data-view="youtube" onclick="switchView('youtube')">
                <span>⚔️ 유튜브 RYD 전장</span><span class="nav-count">VS</span>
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

            <!-- ============================================================ -->
            <!-- VIEW 1: 🏛️ 통합 상황실 (Overview) -->
            <!-- ============================================================ -->
            <section id="view-overview" class="view-section active">
                <div class="kpi-ribbon">
                    <div class="kpi-card k-cyan">
                        <div class="kpi-top"><span>📉 현재 주가 (고점 {stock['peak_drop']})</span><span>거래량 {stock['vol']}</span></div>
                        <div class="kpi-main">{stock['price']}원</div>
                        <div class="kpi-sub"><span>{stock['change_str']}</span><span>증발 {stock['mcap_lost_str']}</span></div>
                    </div>
                    <div class="kpi-card k-green" style="cursor:pointer;" onclick="switchView('youtube')">
                        <div class="kpi-top"><span>⚔️ RYD 민심 (오재나 vs 백종원)</span><span>전장 보기 ↗</span></div>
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

            <!-- ============================================================ -->
            <!-- VIEW 2: 📰 뉴스 대결 보드 -->
            <!-- ============================================================ -->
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

            <!-- ============================================================ -->
            <!-- VIEW 3: ⚔️ 유튜브 RYD 민심 배틀 전장 (컴팩트 썸네일) -->
            <!-- ============================================================ -->
            <section id="view-youtube" class="view-section">
                <!-- 메인 이벤트: 김재환 PD vs 백종원(스폰서 자본 투여) RYD 대결 스코어보드 -->
                <div class="battle-arena">
                    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:12px;">
                        <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
                            <span style="font-size:1.05em; font-weight:800; color:#fff;">⚔️ MAIN EVENT: 김재환 PD vs 백종원(스폰서 자본 투여)</span>
                            <span class="badge b-pr" id="rydStatusBadge">RYD 표본 집계중</span>
                        </div>
                        <div style="display:flex; gap:6px; flex-wrap:wrap; align-items:center;">
                            <div class="tab-pills">
                                <button id="btnBattleBaekOnly" class="tab-pill active" onclick="setBattleScope('BAEK_ONLY')">🎯 오재나 '백종원 이슈'만</button>
                                <button id="btnBattleAll4" class="tab-pill" onclick="setBattleScope('ALL4')">📊 양측 최근 4편 전체</button>
                            </div>
                            <button class="btn btn-cyan" style="padding:4px 9px; font-size:0.76em;" onclick="refreshRydFromBrowser(true)">🔄 RYD 실시간 재조회</button>
                        </div>
                    </div>

                    <div class="battle-fighters">
                        <div class="fighter-box left">
                            <div class="fighter-title">🎬 김재환 PD <span style="color:var(--green); font-size:0.78em;">(오재나 · 오가닉)</span></div>
                            <div class="fighter-tag" id="oznFighterSub">분석 대상 영상 집계중...</div>
                        </div>
                        <div class="vs-emblem">VS</div>
                        <div class="fighter-box right">
                            <div class="fighter-title"><span style="color:var(--red); font-size:0.78em;">(스폰서 자본 투여 · 좋아요 비공개)</span> 백종원 본채널 💸</div>
                            <div class="fighter-tag" id="paikFighterSub">분석 대상 영상 집계중...</div>
                        </div>
                    </div>

                    <div class="battle-metrics-grid" id="battleMetricsGrid"></div>

                    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:6px; margin-top:10px; font-size:0.72em; color:var(--muted);">
                        <span>💡 백종원 채널은 좋아요 수 비공개 상태이므로, <b>RYD 확장프로그램 실측 표본(rawLikes/rawDislikes)</b>을 최우선 비교 지표로 산출합니다.</span>
                        <span>Data: <a href="https://returnyoutubedislike.com" target="_blank" style="color:var(--cyan); text-decoration:underline;">Return YouTube Dislike API</a></span>
                    </div>
                </div>

                <!-- 탭 전환: 비판 vs 공식 리스트 / 전체 최신 검색 -->
                <div class="panel" style="margin-bottom:14px; padding:10px 16px;">
                    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
                        <span style="font-size:0.88em; font-weight:700; color:var(--sub);">📺 채널별 컴팩트 라이브 피드 (소형 썸네일 + 영상별 RYD 좋/싫 바)</span>
                        <div class="tab-pills">
                            <button class="tab-pill active" onclick="switchYtArenaMode('VERSUS', this)">⚔️ 비판 vs 공식 2분할</button>
                            <button class="tab-pill" onclick="switchYtArenaMode('SEARCH', this)">🔥 전체 유튜브 최신 검색</button>
                        </div>
                    </div>
                </div>

                <div id="ytVersusContainer" class="grid-2">
                    <div class="panel" style="border-color:rgba(16,185,129,0.35);">
                        <div class="panel-head">
                            <span class="panel-title" style="color:var(--green);">⚡ 비판 진영 (오재나 · 탐코 · 조선연예실록)</span>
                            <span class="badge b-green">롱폼 4선 + RYD</span>
                        </div>
                        <div id="ytCriticArena"></div>
                    </div>
                    <div class="panel" style="border-color:rgba(255,77,109,0.35);">
                        <div class="panel-head">
                            <span class="panel-title" style="color:var(--red);">🛡️ 백종원 · 더본 공식 (+미국채널 Mr. Paik)</span>
                            <span class="badge b-risk">본채널 롱폼 / 서브 통합</span>
                        </div>
                        <div id="ytOfficialArena"></div>
                    </div>
                </div>

                <div id="ytSearchContainer" class="panel" style="display:none;">
                    <div class="panel-head">
                        <span class="panel-title">🔥 전체 유튜브 최신 이슈 검색 결과</span>
                    </div>
                    <div id="ytSearchArena"></div>
                </div>
            </section>

            <!-- ============================================================ -->
            <!-- VIEW 4: 🦅 골갤 & 천안문 포렌식 아카이브 -->
            <!-- ============================================================ -->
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

            <!-- ============================================================ -->
            <!-- VIEW 5: 📉 주가 · DART 공시 · 커뮤니티 허브 -->
            <!-- ============================================================ -->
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

<script>
    const DC_POSTS = {dc_posts_json};
    const NEWS_ITEMS = {news_items_json};
    const YT_CHANNELS = {yt_channels_json};
    const YT_SEARCH = {yt_search_json};
    const RYD_DATA = {ryd_map_json};
    const DEFAULT_NEWS_KW = {default_news_kw_json};
    const DEFAULT_RADAR_KW = {default_radar_kw_json};
    const RAW_TITLES = {raw_titles_json};
    const DC_PAGE2_META = {dc_page2_json};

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
    let autoRefreshInterval = null;
    let remainSeconds = 300;
    let dcNewNosSet = new Set();
    let dcUpDiffMap = {{}};

    function loadStored(key, fallbackObj) {{
        try {{
            const saved = localStorage.getItem(key);
            if (saved) return JSON.parse(saved);
        }} catch (e) {{}}
        return JSON.parse(JSON.stringify(fallbackObj));
    }}

    let userNewsKw = loadStored(NEWS_STORAGE_KEY, DEFAULT_NEWS_KW);
    ['벌금형', '벌금', '사법 제재', '식품위생법', '농지법', '상온 운반', '공갈', '송치'].forEach(k => {{
        if (!userNewsKw.RISK.includes(k)) userNewsKw.RISK.unshift(k);
    }});
    ['샌드박스', '크리에이터', '파삭', '양념육', 'CP그룹', '태국', '동남아'].forEach(k => {{
        if (!userNewsKw.PR.includes(k)) userNewsKw.PR.unshift(k);
    }});
    localStorage.setItem(NEWS_STORAGE_KEY, JSON.stringify(userNewsKw));

    let userRadarKw = loadStored(RADAR_STORAGE_KEY, DEFAULT_RADAR_KW);
    let manualNewsCats = loadStored(MANUAL_NEWS_CAT_KEY, {{}});
    let learnedTokens = loadStored(LEARNED_TOKENS_KEY, {{}});
    let ignoredDeletedNos = new Set(loadStored(DC_IGNORED_NOS_KEY, []));

    ['분기', '연속', '억원', '만원', '매출', '적자', '영업손실', '적자폭', '결국', '직접', '해외사업', '사람들', '판매'].forEach(badTk => {{
        if (learnedTokens[badTk]) delete learnedTokens[badTk];
    }});
    localStorage.setItem(LEARNED_TOKENS_KEY, JSON.stringify(learnedTokens));

    function escHtml(s) {{
        return String(s || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
    }}

    function fmtNumKo(n) {{
        n = Number(n) || 0;
        if (n >= 100000000) return (n / 100000000).toFixed(1) + '억';
        if (n >= 10000) return (n / 10000).toFixed(1) + '만';
        return n.toLocaleString();
    }}

    function switchView(viewName) {{
        document.querySelectorAll('.view-section').forEach(sec => sec.classList.remove('active'));
        document.querySelectorAll('.nav-btn').forEach(btn => btn.classList.remove('active'));
        const target = document.getElementById('view-' + viewName);
        if (target) target.classList.add('active');
        const navBtn = document.querySelector(`.nav-btn[data-view="${{viewName}}"]`);
        if (navBtn) navBtn.classList.add('active');
        localStorage.setItem(ACTIVE_VIEW_KEY, viewName);
    }}

    document.addEventListener('keydown', (e) => {{
        if (['INPUT', 'TEXTAREA'].includes(document.activeElement.tagName)) {{
            if (e.key === 'Escape') document.activeElement.blur();
            return;
        }}
        if (e.key === '/') {{ e.preventDefault(); document.getElementById('quickSearchInput').focus(); }}
        if (e.key === '1') switchView('overview');
        if (e.key === '2') switchView('news');
        if (e.key === '3') switchView('youtube');
        if (e.key === '4') switchView('dc');
        if (e.key === '5') switchView('finance');
    }});

    function toggleDrawer(id) {{
        const el = document.getElementById(id);
        el.style.display = (el.style.display === 'block') ? 'none' : 'block';
    }}

    function openSidePopup(url, name) {{
        const w = 520;
        const h = Math.min(window.screen.availHeight - 60, 920);
        const left = window.screen.availWidth - w - 20;
        window.open(url, name, `width=${{w}},height=${{h}},left=${{left}},top=30,resizable=yes,scrollbars=yes`);
    }}

    function playInlineVideo(vid, title) {{
        const box = document.getElementById('inlinePlayerBox');
        const frame = document.getElementById('inlinePlayerFrame');
        const popBtn = document.getElementById('popupPlayerBtn');
        const watchUrl = `https://www.youtube.com/watch?v=${{vid}}`;
        document.getElementById('inlinePlayerTitle').textContent = '▶ ' + title;
        popBtn.onclick = () => openSidePopup(watchUrl, 'yt_popup_player');

        if (window.location.protocol === 'file:') {{
            openSidePopup(watchUrl, 'yt_popup_player');
            return;
        }}
        frame.src = `https://www.youtube.com/embed/${{vid}}?autoplay=1&rel=0`;
        box.style.display = 'block';
        box.scrollIntoView({{ behavior: 'smooth', block: 'nearest' }});
    }}

    function closeInlineVideo() {{
        document.getElementById('inlinePlayerFrame').src = '';
        document.getElementById('inlinePlayerBox').style.display = 'none';
    }}

    function formatRemainTime(sec) {{
        const m = Math.floor(sec / 60);
        const s = sec % 60;
        return `${{m}}:${{s < 10 ? '0' + s : s}}`;
    }}
    function startAutoRefreshCountdown() {{
        const btn = document.getElementById('autoRefreshBtn');
        if (autoRefreshInterval) clearInterval(autoRefreshInterval);
        remainSeconds = 300;
        btn.style.color = '#10b981';
        btn.style.borderColor = '#10b981';
        btn.textContent = `⏱️ 자동갱신 ON (${{formatRemainTime(remainSeconds)}})`;
        autoRefreshInterval = setInterval(() => {{
            remainSeconds--;
            if (remainSeconds <= 0) {{ clearInterval(autoRefreshInterval); location.reload(); }}
            else btn.textContent = `⏱️ 자동갱신 ON (${{formatRemainTime(remainSeconds)}})`;
        }}, 1000);
    }}
    function stopAutoRefreshCountdown() {{
        const btn = document.getElementById('autoRefreshBtn');
        if (autoRefreshInterval) {{ clearInterval(autoRefreshInterval); autoRefreshInterval = null; }}
        btn.textContent = '⏱️ 5분 자동갱신: OFF';
        btn.style.color = '';
        btn.style.borderColor = '';
    }}
    function toggleAutoRefresh() {{
        if (localStorage.getItem(AUTO_REFRESH_STATE_KEY) === 'ON') {{
            localStorage.setItem(AUTO_REFRESH_STATE_KEY, 'OFF');
            stopAutoRefreshCountdown();
        }} else {{
            localStorage.setItem(AUTO_REFRESH_STATE_KEY, 'ON');
            startAutoRefreshCountdown();
        }}
    }}
    function initAutoRefreshState() {{
        if (localStorage.getItem(AUTO_REFRESH_STATE_KEY) === 'ON') startAutoRefreshCountdown();
        else stopAutoRefreshCountdown();
    }}

    function checkLastVisitStock() {{
        const el = document.getElementById('currentStockPrice');
        const curPrice = parseInt(el.getAttribute('data-raw') || '0', 10);
        const prevPrice = parseInt(localStorage.getItem(LAST_STOCK_PRICE_KEY) || '0', 10);
        const diffEl = document.getElementById('railStockDiff');
        if (prevPrice && prevPrice !== curPrice) {{
            const diff = curPrice - prevPrice;
            diffEl.textContent = `직전 ${{diff > 0 ? '+' : ''}}${{diff.toLocaleString()}}`;
            diffEl.style.color = diff > 0 ? '#fb7185' : '#38bdf8';
        }}
        if (curPrice > 0) localStorage.setItem(LAST_STOCK_PRICE_KEY, String(curPrice));
    }}

    // =========================================================================
    // ⚔️ V21 김재환 PD vs 백종원 RYD 표본 배틀 엔진 + 컴팩트 유튜브 렌더러
    // =========================================================================
    function isOznBaekVideo(v) {{
        return /백종원|더본|쌈밥|대패|모욕죄|변호사|정솔|연돈|볼카츠|고소|빽다방|홍콩반점/.test(v.title || '');
    }}

    function getVideoViewsNum(v) {{
        const r = RYD_DATA[v.vid];
        const liveV = Number(v.views_num) || 0;
        const rydV = (r && r.ok) ? (Number(r.viewCount) || 0) : 0;
        return Math.max(liveV, rydV);
    }}

    function calcVideoRydSummary(vid) {{
        const r = RYD_DATA[vid];
        if (!r || !r.ok) return null;
        const rawL = Number(r.rawLikes) || 0;
        const rawD = Number(r.rawDislikes) || 0;
        const estL = Number(r.likes) || 0;
        const estD = Number(r.dislikes) || 0;
        const rawTot = rawL + rawD;
        const estTot = estL + estD;

        let pct = null;
        let source = 'NONE';
        if (rawTot > 0) {{
            pct = (rawL / rawTot) * 100;
            source = 'RAW';
        }} else if (estTot > 0) {{
            pct = (estL / estTot) * 100;
            source = 'EST';
        }}
        const likesHidden = (estL === 0 && rawTot > 0);
        return {{ rawL, rawD, rawTot, estL, estD, estTot, pct, source, likesHidden }};
    }}

    function renderBattleScoreboard() {{
        const oznCh = YT_CHANNELS.find(c => c.key === 'OZN');
        const paikCh = YT_CHANNELS.find(c => c.key === 'PAIK');
        if (!oznCh || !paikCh) return;

        let oznVids = oznCh.videos || [];
        if (battleScope === 'BAEK_ONLY') {{
            const filtered = oznVids.filter(isOznBaekVideo);
            if (filtered.length > 0) oznVids = filtered;
        }}
        const paikVids = paikCh.videos || [];

        const agg = (vids) => {{
            let totalViews = 0, rawL = 0, rawD = 0, estL = 0, estD = 0, rydOkCnt = 0;
            vids.forEach(v => {{
                totalViews += getVideoViewsNum(v);
                const s = calcVideoRydSummary(v.vid);
                if (s) {{
                    rydOkCnt++;
                    rawL += s.rawL; rawD += s.rawD;
                    estL += s.estL; estD += s.estD;
                }}
            }});
            const avgViews = vids.length ? Math.round(totalViews / vids.length) : 0;
            const rawTot = rawL + rawD;
            const estTot = estL + estD;
            const approvalPct = rawTot > 0 ? (rawL / rawTot) * 100 : (estTot > 0 ? (estL / estTot) * 100 : null);
            const dislikePct = approvalPct !== null ? (100 - approvalPct) : null;
            // 1만 조회수당 RYD 실측 좋아요 / 싫어요 표본 수 (스폰서 뻥튀기 판독 지표)
            const rawLikesPer10k = totalViews > 0 ? (rawL / (totalViews / 10000)) : 0;
            const rawDislikesPer10k = totalViews > 0 ? (rawD / (totalViews / 10000)) : 0;
            return {{ count: vids.length, totalViews, avgViews, rawL, rawD, rawTot, estL, estD, approvalPct, dislikePct, rawLikesPer10k, rawDislikesPer10k, rydOkCnt }};
        }};

        const O = agg(oznVids);
        const P = agg(paikVids);

        document.getElementById('oznFighterSub').textContent = `비교 영상 ${{O.count}}편 · 평균 ${{fmtNumKo(O.avgViews)}}회 · RYD 표본 ${{O.rawTot.toLocaleString()}}명`;
        document.getElementById('paikFighterSub').textContent = `비교 영상 ${{P.count}}편 · 평균 ${{fmtNumKo(P.avgViews)}}회 · RYD 표본 ${{P.rawTot.toLocaleString()}}명`;

        const totalOk = O.rydOkCnt + P.rydOkCnt;
        const totalExpected = O.count + P.count;
        const statusBadge = document.getElementById('rydStatusBadge');
        if (totalOk === totalExpected && totalExpected > 0) {{
            statusBadge.className = 'badge b-green';
            statusBadge.textContent = `🟢 RYD 표본 ${{O.rawTot + P.rawTot}}명 실시간 연동 완료`;
        }} else {{
            statusBadge.className = 'badge b-pr';
            statusBadge.textContent = `⏳ RYD 표본 수집 중 (${{totalOk}}/${{totalExpected}})`;
        }}

        // 1. 평균 조회수 비율
        const viewSum = (O.avgViews + P.avgViews) || 1;
        const oViewShare = Math.round((O.avgViews / viewSum) * 100);
        const pViewShare = 100 - oViewShare;

        // 2. RYD 표본 긍정률 대결
        const oApp = O.approvalPct !== null ? O.approvalPct.toFixed(1) + '%' : '-';
        const pApp = P.approvalPct !== null ? P.approvalPct.toFixed(1) + '%' : '-';
        const appSum = ((O.approvalPct || 0) + (P.approvalPct || 0)) || 1;
        const oAppShare = (O.approvalPct !== null && P.approvalPct !== null) ? Math.round((O.approvalPct / appSum) * 100) : 50;
        const pAppShare = 100 - oAppShare;

        // 3. RYD 표본 싫어요 폭탄 비교
        const disSum = (O.rawD + P.rawD) || 1;
        const oDisShare = Math.round((O.rawD / disSum) * 100);
        const pDisShare = 100 - oDisShare;

        document.getElementById('battleMetricsGrid').innerHTML = `
            <div class="b-metric-card">
                <div class="b-metric-label">👁️ 편당 평균 조회수 (오가닉 vs 스폰서 합산)</div>
                <div class="b-metric-vals">
                    <span style="color:var(--green);">${{fmtNumKo(O.avgViews)}}회</span>
                    <span style="color:var(--red);">${{fmtNumKo(P.avgViews)}}회</span>
                </div>
                <div class="tug-bar">
                    <div style="width:${{oViewShare}}%; background:var(--green); transition:0.3s;"></div>
                    <div style="width:${{pViewShare}}%; background:var(--red); transition:0.3s;"></div>
                </div>
                <div class="b-metric-foot">
                    <span>총 ${{fmtNumKo(O.totalViews)}}회 (${{O.count}}편)</span>
                    <span>총 ${{fmtNumKo(P.totalViews)}}회 (${{P.count}}편)</span>
                </div>
            </div>

            <div class="b-metric-card">
                <div class="b-metric-label">👍 RYD 실측 표본 긍정률 (좋아요 비율)</div>
                <div class="b-metric-vals">
                    <span style="color:var(--green);">${{oApp}}</span>
                    <span style="color:var(--red);">${{pApp}}</span>
                </div>
                <div class="tug-bar">
                    <div style="width:${{oAppShare}}%; background:var(--green); transition:0.3s;"></div>
                    <div style="width:${{pAppShare}}%; background:var(--red); transition:0.3s;"></div>
                </div>
                <div class="b-metric-foot">
                    <span>표본 👍${{O.rawL.toLocaleString()}} / 👎${{O.rawD.toLocaleString()}}</span>
                    <span>표본 👍${{P.rawL.toLocaleString()}} / 👎${{P.rawD.toLocaleString()}}</span>
                </div>
            </div>

            <div class="b-metric-card">
                <div class="b-metric-label">👎 RYD 실측 싫어요 표본 & 1만뷰당 좋아요 밀도</div>
                <div class="b-metric-vals">
                    <span style="color:var(--green);">👎 ${{O.rawD.toLocaleString()}}</span>
                    <span style="color:var(--red);">👎 ${{P.rawD.toLocaleString()}}</span>
                </div>
                <div class="tug-bar">
                    <div style="width:${{oDisShare}}%; background:var(--green); transition:0.3s;"></div>
                    <div style="width:${{pDisShare}}%; background:var(--red); transition:0.3s;"></div>
                </div>
                <div class="b-metric-foot">
                    <span>1만뷰당 👍${{O.rawLikesPer10k.toFixed(1)}}표</span>
                    <span>1만뷰당 👍${{P.rawLikesPer10k.toFixed(1)}}표</span>
                </div>
            </div>
        `;

        // 통합 상황실 KPI 카드 동기화
        document.getElementById('kpiRydMain').innerHTML = `<span style="color:var(--green)">${{oApp}}</span> <span style="font-size:0.55em; color:var(--muted)">vs</span> <span style="color:var(--red)">${{pApp}}</span>`;
        document.getElementById('kpiRydSub').textContent = `오재나 👎${{O.rawD.toLocaleString()}} vs 백종원 👎${{P.rawD.toLocaleString()}}`;
        document.getElementById('kpiRydViewsSub').textContent = `평균 ${{fmtNumKo(O.avgViews)}} vs ${{fmtNumKo(P.avgViews)}}`;
    }}

    function setBattleScope(scope) {{
        battleScope = scope;
        document.getElementById('btnBattleBaekOnly').classList.toggle('active', scope === 'BAEK_ONLY');
        document.getElementById('btnBattleAll4').classList.toggle('active', scope === 'ALL4');
        renderBattleScoreboard();
    }}

    function buildRydMicroBarHtml(vid, showPlaceholder) {{
        const s = calcVideoRydSummary(vid);
        if (!s) {{
            return showPlaceholder
                ? `<div class="ryd-box" style="color:var(--muted);">⏳ RYD 표본 불러오는 중...</div>`
                : '';
        }}
        if (s.pct === null) {{
            return `<div class="ryd-box" style="color:var(--muted);">⚪ RYD 표본 수집 대기 (신규 업로드 직후)</div>`;
        }}
        const pctStr = s.pct.toFixed(1);
        const disPct = (100 - s.pct).toFixed(1);
        const pctColor = s.pct >= 75 ? 'var(--green)' : (s.pct >= 45 ? 'var(--amber)' : 'var(--red)');
        const estText = s.likesHidden
            ? `<span style="color:var(--amber);">🔒좋아요비공개</span>`
            : (s.estTot > 0 ? `<span style="color:var(--muted);">추정 👍${{fmtNumKo(s.estL)}} / 👎${{fmtNumKo(s.estD)}}</span>` : '');
        return `
        <div class="ryd-box">
            <div class="ryd-top">
                <span><b style="color:${{pctColor}};">긍정 ${{pctStr}}%</b> · 표본 <b style="color:var(--green);">👍${{s.rawL.toLocaleString()}}</b> / <b style="color:var(--red);">👎${{s.rawD.toLocaleString()}}</b></span>
                ${{estText}}
            </div>
            <div class="ryd-bar">
                <div class="ryd-like-fill" style="width:${{pctStr}}%;"></div>
                <div class="ryd-dislike-fill" style="width:${{disPct}}%;"></div>
            </div>
        </div>`;
    }}

    function buildCompactYtRowHtml(v, channelLabel, showRydPlaceholder) {{
        const safeT = escHtml(v.title).replace(/'/g, '');
        const isShort = v.title.includes('[Shorts]');
        const displayT = v.title.replace('[Shorts]', '').trim();
        const sBadge = isShort ? `<span class="badge b-risk" style="padding:1px 5px; font-size:0.7em; margin-right:4px;">SHORTS</span>` : '';
        const chPrefix = channelLabel ? `<span style="color:var(--amber); font-weight:700;">[${{escHtml(channelLabel)}}]</span> ` : '';
        const rydHtml = buildRydMicroBarHtml(v.vid, showRydPlaceholder);
        return `
        <div class="yt-compact-row">
            <div class="yt-thumb-sm" onclick="playInlineVideo('${{v.vid}}', '${{safeT}}')" title="미니 플레이어로 바로 재생">
                <img src="${{v.thumb}}" alt="thumb" loading="lazy">
                <div class="yt-thumb-play">▶</div>
            </div>
            <div class="yt-row-body">
                <a class="yt-row-title" href="${{v.link}}" target="_blank">${{sBadge}}${{chPrefix}}${{escHtml(displayT)}}</a>
                <div class="yt-row-meta">
                    <span>${{escHtml(v.date)}}</span>
                    <span>·</span>
                    <span>조회수 <b style="color:var(--sub);">${{escHtml(v.views)}}</b></span>
                </div>
                ${{rydHtml}}
            </div>
        </div>`;
    }}

    function renderYtArena() {{
        const buildGroup = (grp) => YT_CHANNELS.filter(c => c.group === grp).map(ch => {{
            const isMain = (ch.key === 'OZN' || ch.key === 'PAIK');
            const status = ch.is_live
                ? `<span style="color:var(--green); font-size:0.74em; font-weight:700;">● LIVE</span>`
                : `<span style="color:var(--muted); font-size:0.74em;">○ 스냅샷</span>`;
            const badge = ch.key === 'PAIK'
                ? `<span class="badge b-risk" style="font-size:0.7em;">스폰서 추정 · RYD</span>`
                : (ch.key === 'OZN' ? `<span class="badge b-green" style="font-size:0.7em;">오가닉 · RYD</span>` : '');
            return `
            <div>
                <div class="ch-header-bar">
                    <div style="display:flex; align-items:center; gap:7px;">
                        <a href="${{ch.handle}}" target="_blank">${{escHtml(ch.name)}} ↗</a>
                        ${{badge}}
                    </div>
                    ${{status}}
                </div>
                <div>${{ch.videos.map(v => buildCompactYtRowHtml(v, '', isMain)).join('')}}</div>
            </div>`;
        }}).join('');

        document.getElementById('ytCriticArena').innerHTML = buildGroup('CRITIC');
        document.getElementById('ytOfficialArena').innerHTML = buildGroup('OFFICIAL');
        document.getElementById('ytSearchArena').innerHTML = YT_SEARCH.map(v => buildCompactYtRowHtml(v, v.channel, false)).join('') || "<div style='color:var(--muted); padding:12px;'>검색 결과 없음</div>";
    }}

    function renderOverviewYt(group, btn) {{
        currentOverviewYtGroup = group;
        if (btn) {{
            btn.parentElement.querySelectorAll('.tab-pill').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
        }}
        let list = [];
        if (group === 'SEARCH') {{
            list = YT_SEARCH.map(v => ({{ ...v, _ch: v.channel }}));
        }} else {{
            YT_CHANNELS.filter(c => c.group === group).forEach(ch => {{
                ch.videos.slice(0, 3).forEach(v => list.push({{ ...v, _ch: ch.name }}));
            }});
            list.sort((a, b) => (a._age_min || 999999) - (b._age_min || 999999));
        }}
        document.getElementById('overviewYtList').innerHTML = list.slice(0, 10).map(v => buildCompactYtRowHtml(v, v._ch, false)).join('');
    }}

    function switchYtArenaMode(mode, btn) {{
        btn.parentElement.querySelectorAll('.tab-pill').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        document.getElementById('ytVersusContainer').style.display = (mode === 'VERSUS') ? 'grid' : 'none';
        document.getElementById('ytSearchContainer').style.display = (mode === 'SEARCH') ? 'block' : 'none';
    }}

    // 서버에서 RYD를 못 가져온 영상이 있거나 사용자가 [🔄 RYD 실시간 재조회] 클릭 시 브라우저에서 직접 보충
    async function refreshRydFromBrowser(forceAll = false) {{
        const targetVids = [];
        YT_CHANNELS.forEach(ch => {{
            if (ch.key === 'OZN' || ch.key === 'PAIK' || ch.key === 'TAMKO' || ch.key === 'SILLOK') {{
                ch.videos.forEach(v => {{
                    if (v.vid && (forceAll || !RYD_DATA[v.vid] || !RYD_DATA[v.vid].ok)) {{
                        targetVids.push(v.vid);
                    }}
                }});
            }}
        }});
        if (!targetVids.length) return;

        const badge = document.getElementById('rydStatusBadge');
        badge.className = 'badge b-pr';
        badge.textContent = `⏳ 브라우저 RYD 실시간 조회중 (${{targetVids.length}}편)...`;

        await Promise.all(targetVids.map(async (vid) => {{
            try {{
                const res = await fetch(`https://returnyoutubedislikeapi.com/votes?videoId=${{vid}}`);
                if (res.ok) {{
                    const d = await res.json();
                    RYD_DATA[vid] = {{
                        ok: true,
                        likes: Number(d.likes) || 0,
                        dislikes: Number(d.dislikes) || 0,
                        rawLikes: Number(d.rawLikes) || 0,
                        rawDislikes: Number(d.rawDislikes) || 0,
                        rating: Number(d.rating) || 0,
                        viewCount: Number(d.viewCount) || 0
                    }};
                }}
            }} catch (e) {{}}
        }}));

        renderBattleScoreboard();
        renderYtArena();
        renderOverviewYt(currentOverviewYtGroup);
    }}

    // =========================================================================
    // 📰 뉴스 분류 + 양면 대결 보드
    // =========================================================================
    const JOSA_REGEX = /(에서부터|으로부터|에서|으로|이랑|하고|부터|까지|마저|조차|에게|한테|처럼|보다|라고|이라|다는|라는|은|는|이|가|을|를|의|에|로|과|와|도|만|한|할|함|임)$/;
    const PRED_REGEX = /(없어|없어도|없어서|있어|있어도|있어서|같아|같아서|있다|없다|같다|되다|하다|이다|봤다|왔다|갔다|했다|됐다|난다|준다|본다|한다|된다|하면|되면|오면|가면|보면|치면|쓰면|알면|나면|주면|받으면|먹으면|겠냐|겠노|겠네|하노|하냐|하나|할까|볼까|하자|해라|마라|거임|건가|인듯|인가|구만|구나|던데|는데|길래|잖아|더라|봐유|애유|네유|햇네|했네)$/;

    const JS_NEUTRAL_OVERRIDE = [[/트리플스타|강승원|재혼|하객\\s*포착/, '연예·하객 가십']];
    const JS_HARD_RISK = [
        [/벌금형|벌금\\s*\\d|사법\\s*제재|식품위생법|농지법\\s*위반|생고기\\s*상온|상온\\s*운반|공갈.*송치|550만원\\s*뜯어/, '사법제재·벌금형'],
        [/믿었는데|떠나가자|다\\s*떠나|등\\s*돌린|곡소리|비명|외면|눈물/, '점주 이탈·원성'],
        [/가맹점\\s*\\d+곳\\s*줄|매출도?\\s*동반\\s*하락|가맹.*해지|폐업|폐점|문\\s*닫|철수|퇴출|순감소|50곳\\s*순감|꺾였다|급감|해지.*급증|가맹점\\s*이탈|점주\\s*이탈|매출\\s*위축|가맹사업.*흔들/, '가맹해지·매출 위축'],
        [/적자\\s*수렁|반토막|적자\\s*전환|무색|3분기도\\s*적자|연속\\s*적자.*폭락|주가.*폭락|신저가|국내는.*휘청|국내.*휘청|부진의\\s*수렁/, '실적 악화·적자 수렁'],
        [/유출|침해|해킹|KISA|개인정보|계좌정보|보안\\s*논란|수탁사/, '보안·유출 사고'],
        [/무더기\\s*고소|수백명\\s*고소|쪼개기|합의금\\s*장사|입틀막|종토방.*고소|변호사\\s*일침|처벌\\s*우려|처벌대상|소송\\s*위험|청구포기|패소|피고소/, '고소 남발·법적 분쟁'],
        [/위생|원산지|꼼수|책임\\s*회피|외주\\s*탓|갑질|공정위|국감|불똥|경영\\s*부담.*가중|끊이지\\s*않는\\s*악재|또\\s*악재|0원\\s*쿠폰.*논란/, '경영 논란·오너리스크']
    ];
    const JS_SPIN_PR = [
        [/오너\\s*리스크\\s*해소|리스크.*완화|백종원\\s*일냈다|반등\\s*열쇠\\s*될까|백종원을\\s*죽이려는\\s*사람들/, '오너리스크 물타기·옹호'],
        [/(적자|영업손실|영업적자|손실).*(줄었다|줄였다|줄여|감소|축소|개선|원가\\s*잡았다)/, '적자 축소 물타기'],
        [/(줄었다|줄였다|줄여|감소|축소|개선).*(적자|영업손실|영업적자|손실)/, '적자 축소 물타기']
    ];
    const JS_STANDARD_PR = [
        [/샌드박스|크리에이터.*(협업|IP|식품|손잡|힘|앞세워|승부수)|파삭|원맨쇼.*벗어날까|먹거리.*크리에이터/, '샌드박스·크리에이터 홍보'],
        [/태국.*(마트|양념육|통할까|식탁|공략|판매)|방콕\\s*직접|CP그룹|양념육\\s*4종|동남아\\s*(유통|공략)|소스\\s*해외사업/, '태국·동남아 소스 홍보'],
        [/흑백요리사|흑백요리사3|안성재.*심사위원|심사위원.*계속|녹화\\s*완료|우승자.*확정|해외\\s*시장.*노린다/, '흑백요리사·방송 홍보'],
        [/중국.*매장.*확대|상하이|하루\\s*1000잔|불티|무섭게\\s*팔린다|中\\s*진출|영토\\s*확장|아망추.*인기|출점\\s*가속|대박\\s*조짐|추가\\s*출점|더\\s*낸다|연착륙/, '중국 빽다방 홍보'],
        [/우녹스|이탈리아\\s*오븐|맛\\s*표준화|파트너십|맞손|업무협약|MOU|협약|협력|공동\\s*개발|데이터화|탑재|오븐\\s*시장|유럽.*투트랙|꺼낸\\s*승부수|배달전문점\\s*실험/, '해외·신사업 홍보'],
        [/피자.*(배달|알바|라이더|오토바이|직접|시켰더니|시키셨|선물|홍보|나서|변신)|일일\\s*배달|하루\\s*배달|일일\\s*라이더|치즈킥|소방서/, '유튜브 배달쇼 홍보'],
        [/소유진|아트하우스|대저택|미술관|내조|애셋맘/, '오너 일가 언플'],
        [/통영\\s*굴|통영굴짬뽕|팔도\\s*짬뽕|신제품|신메뉴|출시|선보|프로모션|할인|특가|이벤트|나눔점|기부|체험행사/, '신메뉴·이벤트 홍보'],
        [/\\[똑똑한|\\[유통가|\\[푸드|브리핑|단신|꽂힌\\s*소스시장|성장동력\\s*확보/, '보도자료 홍보']
    ];

    function getNewsKey(title) {{
        return String(title || '').replace(/\\W+/g, '').slice(0, 16);
    }}

    function classifyNewsItem(item) {{
        const rawTitle = item.pure_title || item.title || '';
        const key = getNewsKey(item.title + ' - ' + item.press);
        const altKey = getNewsKey(rawTitle);
        const manualCat = manualNewsCats[key] || manualNewsCats[altKey];
        if (manualCat) {{
            const mLabels = {{ 'RISK': '🚨 수동: 리스크', 'PR': '🎺 수동: 언플', 'GEN': '📰 수동: 일반' }};
            return {{ cat: manualCat, label: mLabels[manualCat], isManual: true, key: manualNewsCats[key] ? key : altKey }};
        }}
        for (const [reg, reason] of JS_NEUTRAL_OVERRIDE) {{
            if (reg.test(rawTitle)) return {{ cat: 'GEN', label: `📰 일반 (${{reason}})`, isManual: false, key }};
        }}
        for (const [reg, reason] of JS_HARD_RISK) {{
            if (reg.test(rawTitle)) return {{ cat: 'RISK', label: `🚨 리스크 (${{reason}})`, isManual: false, key }};
        }}
        for (const [reg, reason] of JS_SPIN_PR) {{
            if (reg.test(rawTitle)) return {{ cat: 'PR', label: `🎺 물타기 (${{reason}})`, isManual: false, key }};
        }}
        for (const [reg, reason] of JS_STANDARD_PR) {{
            if (reg.test(rawTitle)) return {{ cat: 'PR', label: `🎺 언플 (${{reason}})`, isManual: false, key }};
        }}
        for (const [tk, info] of Object.entries(learnedTokens)) {{
            if (rawTitle.includes(tk)) {{
                const prefix = info.cat === 'RISK' ? '🚨 학습: 리스크' : (info.cat === 'PR' ? '🎺 학습: 언플' : '📰 학습: 일반');
                return {{ cat: info.cat, label: `${{prefix}} (${{tk}})`, isManual: false, key }};
            }}
        }}
        const safeT = rawTitle.replace(/이탈리아/g, '이태리');
        const rk = userNewsKw.RISK.find(w => safeT.includes(w));
        if (rk) return {{ cat: 'RISK', label: `🚨 리스크 (${{rk}})`, isManual: false, key }};
        const pk = userNewsKw.PR.find(w => safeT.includes(w));
        if (pk) return {{ cat: 'PR', label: `🎺 언플 (${{pk}})`, isManual: false, key }};
        return {{ cat: 'GEN', label: '📰 일반동향', isManual: false, key }};
    }}

    function buildNewsRowHtml(item, res) {{
        const bCls = res.cat === 'RISK' ? 'b-risk' : (res.cat === 'PR' ? 'b-pr' : 'b-gen');
        const cCls = res.cat === 'RISK' ? 'news-card-risk' : (res.cat === 'PR' ? 'news-card-pr' : 'news-card-gen');
        const safeKey = escHtml(res.key);
        const safeRaw = escHtml(item.pure_title);
        const resetBtn = res.isManual
            ? `<button class="btn btn-cyan" style="padding:1px 6px; font-size:0.72em;" onclick="restoreAutoNewsCat('${{safeKey}}', '${{safeRaw.replace(/'/g, '')}}')">↺ 복구</button>`
            : '';
        return `
        <li class="feed-row ${{cCls}}">
            <div class="meta-row">
                <div style="display:flex; align-items:center; gap:5px; flex-wrap:wrap;">
                    <span class="badge ${{bCls}}" style="cursor:pointer;" title="클릭하여 카테고리 전환 + 자가학습" onclick="cycleNewsManualCat('${{safeKey}}', '${{res.cat}}', '${{safeRaw.replace(/'/g, '')}}')">${{escHtml(res.label)}}</span>
                    ${{resetBtn}}
                </div>
                <span><b>${{escHtml(item.press)}}</b> · ${{escHtml(item.date)}}</span>
            </div>
            <a class="row-title" href="${{escHtml(item.link)}}" target="_blank">${{escHtml(item.title)}}</a>
        </li>`;
    }}

    function renderAllNewsViews() {{
        const qLow = activeKeywordFilter.toLowerCase();
        const filtered = [];
        const counts = {{ ALL: 0, RISK: 0, PR: 0, GEN: 0 }};

        NEWS_ITEMS.forEach(item => {{
            const raw = item.pure_title || item.title || '';
            if (userNewsKw.SPAM.some(sp => raw.includes(sp))) return;
            if (qLow && !raw.toLowerCase().includes(qLow) && !(item.press || '').toLowerCase().includes(qLow)) return;
            const res = classifyNewsItem(item);
            counts.ALL++;
            counts[res.cat]++;
            filtered.push({{ item, res }});
        }});

        const totalRP = (counts.RISK + counts.PR) || 1;
        const riskPct = (counts.RISK + counts.PR === 0) ? 0 : Math.round((counts.RISK / totalRP) * 100);
        const prPct = (counts.RISK + counts.PR === 0) ? 0 : (100 - riskPct);

        document.getElementById('navNewsCount').textContent = counts.ALL;
        document.getElementById('kpiNewsTotal').textContent = `${{counts.ALL}}건`;
        document.getElementById('kpiRiskPct').innerHTML = `<span style="color:var(--red)">${{riskPct}}%</span> <span style="font-size:0.55em; color:var(--muted)">vs</span> <span style="color:var(--amber)">${{prPct}}%</span>`;
        document.getElementById('kpiRiskBar').style.width = riskPct + '%';
        document.getElementById('kpiPrBar').style.width = prPct + '%';

        document.getElementById('newsRiskBar').style.width = riskPct + '%';
        document.getElementById('newsPrBar').style.width = prPct + '%';
        document.getElementById('ratioRiskText').textContent = `🚨 리스크 ${{riskPct}}% (${{counts.RISK}}건)`;
        document.getElementById('ratioGenText').textContent = `📰 일반동향 ${{counts.GEN}}건`;
        document.getElementById('ratioPrText').textContent = `🎺 언플·물타기 ${{prPct}}% (${{counts.PR}}건)`;

        document.getElementById('overviewNewsList').innerHTML = filtered.slice(0, 14).map(x => buildNewsRowHtml(x.item, x.res)).join('') || "<li class='feed-row' style='color:var(--muted);'>검색 결과 없음</li>";

        const riskRows = filtered.filter(x => x.res.cat === 'RISK');
        const incGen = document.getElementById('chkIncludeGenInRight').checked;
        const rightRows = filtered.filter(x => x.res.cat === 'PR' || (incGen && x.res.cat === 'GEN'));
        document.getElementById('splitRiskBadge').textContent = `${{riskRows.length}}건`;
        document.getElementById('splitPrBadge').textContent = `${{rightRows.length}}건`;
        document.getElementById('newsColRisk').innerHTML = riskRows.map(x => buildNewsRowHtml(x.item, x.res)).join('') || "<li class='feed-row' style='color:var(--muted);'>해당 리스크 기사 없음</li>";
        document.getElementById('newsColPr').innerHTML = rightRows.map(x => buildNewsRowHtml(x.item, x.res)).join('') || "<li class='feed-row' style='color:var(--muted);'>해당 언플·일반 기사 없음</li>";

        const tabLabels = {{
            ALL: `전체 (${{counts.ALL}})`,
            RISK: `🚨 리스크 (${{counts.RISK}})`,
            PR: `🎺 언플·물타기 (${{counts.PR}})`,
            GEN: `📰 일반 (${{counts.GEN}})`
        }};
        document.querySelectorAll('#newsFilterTabs .tab-pill').forEach(btn => {{
            const f = btn.getAttribute('data-filter');
            if (tabLabels[f]) btn.textContent = tabLabels[f];
        }});
        const listRows = filtered.filter(x => currentFilter === 'ALL' || x.res.cat === currentFilter);
        document.getElementById('newsUnifiedList').innerHTML = listRows.map(x => buildNewsRowHtml(x.item, x.res)).join('') || "<li class='feed-row' style='color:var(--muted);'>기사 없음</li>";
    }}

    function setNewsLayout(mode) {{
        document.getElementById('newsSplitBoard').style.display = (mode === 'SPLIT') ? 'grid' : 'none';
        document.getElementById('newsListBoard').style.display = (mode === 'LIST') ? 'block' : 'none';
        document.getElementById('btnNewsModeSplit').classList.toggle('active', mode === 'SPLIT');
        document.getElementById('btnNewsModeList').classList.toggle('active', mode === 'LIST');
    }}

    function filterNews(cat, btn) {{
        currentFilter = cat;
        btn.parentElement.querySelectorAll('.tab-pill').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        renderAllNewsViews();
    }}

    const LEARN_STOP_WORDS = new Set([
        '백종원', '백종원의', '백종원이', '더본코리아', '더본', '대표', '빽다방', '홍콩반점',
        '3분기', '2분기', '1분기', '4분기', '분기', '연속', '억원', '만원', '매출', '적자', '영업손실', '적자폭',
        '올해', '내년', '하루', '오늘', '최근', '단독', '종합', '해외', '중국', '글로벌', '사업',
        '결국', '직접', '해외사업', '사람들', '판매', '앞세워', '진출', '추진', '협력', '확대'
    ]);

    function extractLearnableTokens(titleText) {{
        const words = titleText.match(/[가-힣A-Za-z]{{2,}}/g) || [];
        const out = [];
        words.forEach(w => {{
            let clean = w.replace(JOSA_REGEX, '');
            if (clean.length >= 2 && !LEARN_STOP_WORDS.has(clean) && !PRED_REGEX.test(clean)) out.push(clean);
        }});
        return out.slice(0, 3);
    }}

    function cycleNewsManualCat(key, curCat, titleText) {{
        const curManual = manualNewsCats[key];
        let nextCat = null;
        if (!curManual) nextCat = (curCat === 'RISK') ? 'PR' : 'RISK';
        else if (curManual === 'RISK') nextCat = 'PR';
        else if (curManual === 'PR') nextCat = 'GEN';
        else nextCat = null;

        if (nextCat) {{
            manualNewsCats[key] = nextCat;
            extractLearnableTokens(titleText).forEach(tk => {{ learnedTokens[tk] = {{ cat: nextCat, updated: Date.now() }}; }});
        }} else {{
            delete manualNewsCats[key];
            extractLearnableTokens(titleText).forEach(tk => {{ delete learnedTokens[tk]; }});
        }}
        localStorage.setItem(MANUAL_NEWS_CAT_KEY, JSON.stringify(manualNewsCats));
        localStorage.setItem(LEARNED_TOKENS_KEY, JSON.stringify(learnedTokens));
        renderNewsTags();
        renderAllNewsViews();
    }}

    function restoreAutoNewsCat(key, titleText) {{
        delete manualNewsCats[key];
        extractLearnableTokens(titleText).forEach(tk => {{ delete learnedTokens[tk]; }});
        localStorage.setItem(MANUAL_NEWS_CAT_KEY, JSON.stringify(manualNewsCats));
        localStorage.setItem(LEARNED_TOKENS_KEY, JSON.stringify(learnedTokens));
        renderNewsTags();
        renderAllNewsViews();
    }}

    function renderNewsTags() {{
        const renderGrp = (type, elId, cls) => {{
            document.getElementById(elId).innerHTML = userNewsKw[type].map((kw, idx) =>
                `<span class="kw-edit-tag ${{cls}}" onclick="removeNewsKw('${{type}}', ${{idx}})">${{escHtml(kw)}} ×</span>`
            ).join('');
        }};
        renderGrp('RISK', 'tagsRisk', 'b-risk');
        renderGrp('PR', 'tagsPr', 'b-pr');
        renderGrp('SPAM', 'tagsSpam', 'b-gen');

        const entries = Object.entries(learnedTokens);
        document.getElementById('tagsLearned').innerHTML = entries.length
            ? entries.map(([tk, info]) => {{
                const cls = info.cat === 'RISK' ? 'b-risk' : (info.cat === 'PR' ? 'b-pr' : 'b-gen');
                return `<span class="kw-edit-tag ${{cls}}" onclick="removeLearnedToken('${{escHtml(tk)}}')">${{escHtml(tk)}} ×</span>`;
            }}).join('')
            : "<span style='font-size:0.76em; color:var(--muted);'>학습된 단어 없음 (기사 배지 클릭 시 자동 학습)</span>";
    }}
    function addNewsKw(type) {{
        const id = type === 'RISK' ? 'inputRiskKw' : (type === 'PR' ? 'inputPrKw' : 'inputSpamKw');
        const input = document.getElementById(id);
        input.value.trim().split(',').map(s => s.trim()).filter(Boolean).forEach(w => {{
            if (!userNewsKw[type].includes(w)) userNewsKw[type].unshift(w);
        }});
        input.value = '';
        localStorage.setItem(NEWS_STORAGE_KEY, JSON.stringify(userNewsKw));
        renderNewsTags(); renderAllNewsViews();
    }}
    function removeNewsKw(type, idx) {{
        userNewsKw[type].splice(idx, 1);
        localStorage.setItem(NEWS_STORAGE_KEY, JSON.stringify(userNewsKw));
        renderNewsTags(); renderAllNewsViews();
    }}
    function removeLearnedToken(tk) {{
        delete learnedTokens[tk];
        localStorage.setItem(LEARNED_TOKENS_KEY, JSON.stringify(learnedTokens));
        renderNewsTags(); renderAllNewsViews();
    }}
    function clearLearnedMemory() {{
        learnedTokens = {{}}; manualNewsCats = {{}};
        localStorage.removeItem(LEARNED_TOKENS_KEY); localStorage.removeItem(MANUAL_NEWS_CAT_KEY);
        renderNewsTags(); renderAllNewsViews();
    }}
    function resetNewsDefault() {{
        localStorage.removeItem(NEWS_STORAGE_KEY);
        clearLearnedMemory();
        userNewsKw = JSON.parse(JSON.stringify(DEFAULT_NEWS_KW));
        renderNewsTags(); renderAllNewsViews();
    }}

    // =========================================================================
    // 🦅 골갤 개념글 + 천안문 포렌식 아카이브
    // =========================================================================
    function classifyForensicCat(title) {{
        const t = String(title || '');
        if (/소유진|비위|실물|인격|애미|개병신|연대|한마디/.test(t)) return 'OWNER';
        if (/고소|횡령|오재나|법무법인|식약처|예산|영양사|주작|점주|데스노트|청주|로펌/.test(t)) return 'LEGAL';
        if (/호텔|리뷰|후기|카레|족발|우지커피|텍갈이|커피믹스|새마을|피자배달|미니/.test(t)) return 'REVIEW';
        return 'BIZ';
    }}

    function getDeletedLog() {{
        const raw = loadStored(DC_DELETED_LOG_KEY, []);
        return raw.filter(d => d && d.title && !d.title.includes('비어있습니다') && !d.title.includes('일시 응답 지연'));
    }}

    function saveDeletedLog(list) {{
        list.sort((a, b) => (b.confirmed ? 1 : 0) - (a.confirmed ? 1 : 0));
        localStorage.setItem(DC_DELETED_LOG_KEY, JSON.stringify(list.slice(0, 150)));
        renderDeletedDcLog(list);
    }}

    function trackDcPostsAndDeletions() {{
        const prevMap = loadStored(DC_SNAPSHOT_KEY, {{}});
        let deletedLog = getDeletedLog();
        const validPosts = DC_POSTS.filter(p => /^\\d+$/.test(String(p.no)) && String(p.no) !== '0');
        if (validPosts.length < 15) {{
            renderDcLists();
            renderDeletedDcLog(deletedLog);
            return;
        }}

        const page1Nos = new Set();
        const page1Titles = new Set();
        const page2Nos = new Set((DC_PAGE2_META.nos || []).map(String));
        const page2Titles = new Set(DC_PAGE2_META.titles || []);
        const currentMap = {{}};
        const prevKeys = Object.keys(prevMap);
        let newCount = 0;

        validPosts.forEach((p, idx) => {{
            const no = String(p.no);
            const up = parseInt(String(p.upvotes || '0').replace(/,/g, ''), 10);
            page1Nos.add(no);
            page1Titles.add(p.title);
            currentMap[no] = {{ no, title: p.title, up, views: p.views, date: p.date, link: p.link, rank: idx }};

            if (prevKeys.length >= 15) {{
                if (!prevMap[no]) {{
                    dcNewNosSet.add(no);
                    newCount++;
                }} else {{
                    const upDiff = up - (prevMap[no].up || 0);
                    if (upDiff >= 5) dcUpDiffMap[no] = upDiff;
                }}
            }}
        }});

        if (prevKeys.length >= 15) {{
            Object.values(prevMap).forEach(oldPost => {{
                const sNo = String(oldPost.no);
                const inP1 = page1Nos.has(sNo) || page1Titles.has(oldPost.title);
                const inP2 = page2Nos.has(sNo) || page2Titles.has(oldPost.title);
                if (!inP1 && !inP2 && !ignoredDeletedNos.has(sNo)) {{
                    if (!deletedLog.some(d => String(d.no) === sNo)) {{
                        deletedLog.unshift({{
                            ...oldPost,
                            confirmed: false,
                            detectedAt: new Date().toLocaleTimeString('ko-KR', {{ hour: '2-digit', minute: '2-digit' }})
                        }});
                    }}
                }}
            }});
        }}

        deletedLog = deletedLog.filter(d => {{
            if (d.confirmed) return true;
            const sNo = String(d.no);
            const alive = page1Nos.has(sNo) || page1Titles.has(d.title) || page2Nos.has(sNo) || page2Titles.has(d.title);
            return !alive;
        }});

        localStorage.setItem(DC_SNAPSHOT_KEY, JSON.stringify(currentMap));
        if (newCount > 0 && newCount < 45) {{
            document.getElementById('dcNewCountBadge').textContent = `🆕 신규 ${{newCount}}건`;
            document.getElementById('kpiDcNewSub').textContent = `신규 념글 +${{newCount}}`;
        }}
        renderDcLists();
        saveDeletedLog(deletedLog);
    }}

    function renderDcLists() {{
        const qLow = activeKeywordFilter.toLowerCase();
        const filtered = DC_POSTS.filter(p => !qLow || (p.title || '').toLowerCase().includes(qLow));

        document.getElementById('dcHeaderTitle').textContent = qLow
            ? `🦅 골갤 개념글 (🔍 '${{activeKeywordFilter}}' ${{filtered.length}}건 / ${{DC_POSTS.length}})`
            : `🦅 골목식당 갤러리 개념글 (실시간 ${{DC_POSTS.length}}선)`;

        const buildDcRow = (p, compact) => {{
            const sNo = String(p.no);
            const newTag = dcNewNosSet.has(sNo) ? `<span class="b-new">NEW</span>` : '';
            const diffTag = dcUpDiffMap[sNo] ? `<span style="color:var(--green); font-weight:700;">▲+${{dcUpDiffMap[sNo]}}</span>` : '';
            const archBtn = compact ? '' : `<button class="btn" style="padding:1px 7px; font-size:0.72em;" onclick="manualArchiveDcPost('${{sNo}}')">+박제</button>`;
            return `
            <li class="feed-row">
                <div class="meta-row">
                    <div style="display:flex; align-items:center; gap:5px;">
                        ${{newTag}}
                        <span>${{escHtml(p.date)}} · 조회 ${{escHtml(p.views)}} · <b style="color:var(--red);">추천 ${{escHtml(p.upvotes)}}</b></span>
                        ${{diffTag}}
                    </div>
                    ${{archBtn}}
                </div>
                <a class="row-title" href="${{escHtml(p.link)}}" target="_blank">${{escHtml(p.title)}} <span style="color:var(--cyan);">${{escHtml(p.comments)}}</span></a>
            </li>`;
        }};

        document.getElementById('dcFullList').innerHTML = filtered.map(p => buildDcRow(p, false)).join('') || "<li class='feed-row' style='color:var(--muted);'>검색 결과 없음</li>";
        document.getElementById('overviewDcList').innerHTML = filtered.slice(0, 16).map(p => buildDcRow(p, true)).join('') || "<li class='feed-row' style='color:var(--muted);'>검색 결과 없음</li>";
    }}

    function renderDeletedDcLog(deletedLog) {{
        const confirmedCnt = deletedLog.filter(d => d.confirmed).length;
        const unconfirmedCnt = deletedLog.length - confirmedCnt;
        document.getElementById('navDelCount').textContent = deletedLog.length;
        document.getElementById('kpiDeletedMain').textContent = `${{confirmedCnt}}건 확정`;
        document.getElementById('kpiDeletedSub').textContent = unconfirmedCnt > 0 ? `미확인 감지 ${{unconfirmedCnt}}건 대기` : `누적 박제 ${{deletedLog.length}}건 보관`;
        document.getElementById('dcDeletedHeadTitle').textContent = `🚨 천안문 박제소 (${{deletedLog.length}}건 · 📌확정 ${{confirmedCnt}})`;

        const catCounts = {{ ALL: deletedLog.length, BIZ: 0, LEGAL: 0, REVIEW: 0, OWNER: 0 }};
        let pmOfficeCount = 0;
        let datedCount = 0;
        deletedLog.forEach(d => {{
            const c = classifyForensicCat(d.title);
            catCounts[c]++;
            if (d.detectedAt && d.detectedAt.includes('오후')) {{ pmOfficeCount++; datedCount++; }}
            else if (d.detectedAt && d.detectedAt.includes('오전')) {{ datedCount++; }}
        }});
        const pmPct = datedCount > 0 ? Math.round((pmOfficeCount / datedCount) * 100) : 0;
        document.getElementById('forensicTimeHint').textContent = datedCount > 0 ? `오후 일괄삭제 비중: ${{pmPct}}% (${{pmOfficeCount}}/${{datedCount}})` : '감지 시각 집계 중';

        const catMeta = [
            ['ALL', '전체 박제', catCounts.ALL],
            ['BIZ', '해외·사업파묘', catCounts.BIZ],
            ['LEGAL', '고소·법적·식약처', catCounts.LEGAL],
            ['REVIEW', '품질·후기·우지', catCounts.REVIEW]
        ];
        document.getElementById('forensicStatsGrid').innerHTML = catMeta.map(([code, lbl, num]) => `
            <div class="f-stat ${{activeForensicCat === code ? 'active' : ''}}" onclick="setForensicCat('${{code}}')">
                <div class="f-stat-lbl">${{lbl}}</div>
                <div class="f-stat-num">${{num}}</div>
            </div>
        `).join('');

        const qLow = activeKeywordFilter.toLowerCase();
        const visible = deletedLog.filter(d => {{
            if (qLow && !(d.title || '').toLowerCase().includes(qLow)) return false;
            if (activeForensicCat !== 'ALL' && classifyForensicCat(d.title) !== activeForensicCat) return false;
            return true;
        }});

        const catBadgeMap = {{
            BIZ: ['사업·파묘', 'b-pr'],
            LEGAL: ['법적·고소', 'b-risk'],
            REVIEW: ['품질·후기', 'b-gen'],
            OWNER: ['오너·가족', 'b-risk']
        }};

        document.getElementById('dcDeletedList').innerHTML = visible.length ? visible.map(d => {{
            const sNo = String(d.no);
            const fCat = classifyForensicCat(d.title);
            const [cName, cCls] = catBadgeMap[fCat];
            const statusB = d.confirmed
                ? `<span class="badge" style="background:#be123c; color:#fff;">📌 확정</span>`
                : `<span class="badge b-risk">❓ 확인대기</span>`;
            const link = d.link || `https://gall.dcinside.com/board/view/?id=bjwstreet&no=${{sNo}}`;
            return `
            <li class="feed-row" style="${{d.confirmed ? 'border-left:3px solid var(--red); background:rgba(255,77,109,0.05); margin-bottom:4px;' : ''}}">
                <div class="meta-row">
                    <div style="display:flex; align-items:center; gap:5px; flex-wrap:wrap;">
                        ${{statusB}}
                        <span class="badge ${{cCls}}">${{cName}}</span>
                        <span>#${{sNo}} · 감지 ${{escHtml(d.detectedAt || '-')}} · 추천 <b style="color:var(--red);">${{escHtml(d.up)}}</b></span>
                    </div>
                    <div style="display:flex; gap:4px;">
                        <button class="btn btn-cyan" style="padding:1px 6px; font-size:0.72em;" onclick="openSidePopup('${{escHtml(link)}}', 'dc_verify')">🔍 확인</button>
                        <button class="btn ${{d.confirmed ? '' : 'btn-red'}}" style="padding:1px 6px; font-size:0.72em;" onclick="toggleConfirmDeletedPost('${{sNo}}')">${{d.confirmed ? '해제' : '📌확정'}}</button>
                        <button class="btn" style="padding:1px 6px; font-size:0.72em; color:var(--red);" onclick="removeSingleDeletedPost('${{sNo}}')">✕</button>
                    </div>
                </div>
                <a class="row-title" href="${{escHtml(link)}}" target="_blank">🗑️ ${{escHtml(d.title)}}</a>
            </li>`;
        }}).join('') : "<li class='feed-row' style='color:var(--muted);'>표시할 박제 항목이 없습니다.</li>";
    }}

    function setForensicCat(code) {{
        activeForensicCat = (activeForensicCat === code) ? 'ALL' : code;
        renderDeletedDcLog(getDeletedLog());
    }}
    function toggleConfirmDeletedPost(no) {{
        const list = getDeletedLog();
        const t = list.find(d => String(d.no) === String(no));
        if (t) {{ t.confirmed = !t.confirmed; saveDeletedLog(list); }}
    }}
    function removeSingleDeletedPost(no) {{
        ignoredDeletedNos.add(String(no));
        localStorage.setItem(DC_IGNORED_NOS_KEY, JSON.stringify(Array.from(ignoredDeletedNos).slice(-300)));
        saveDeletedLog(getDeletedLog().filter(d => String(d.no) !== String(no)));
    }}
    function manualArchiveDcPost(no) {{
        const p = DC_POSTS.find(x => String(x.no) === String(no));
        if (!p) return;
        ignoredDeletedNos.delete(String(no));
        localStorage.setItem(DC_IGNORED_NOS_KEY, JSON.stringify(Array.from(ignoredDeletedNos)));
        const list = getDeletedLog();
        const existing = list.find(d => String(d.no) === String(no));
        if (existing) existing.confirmed = true;
        else list.unshift({{ no: String(p.no), title: p.title, up: p.upvotes, views: p.views, date: p.date, link: p.link, confirmed: true, detectedAt: '수동보관' }});
        saveDeletedLog(list);
    }}
    function pruneAliveFromDeletedLog() {{
        const p1Nos = new Set(DC_POSTS.map(p => String(p.no)));
        const p1Titles = new Set(DC_POSTS.map(p => p.title));
        const p2Nos = new Set((DC_PAGE2_META.nos || []).map(String));
        const p2Titles = new Set(DC_PAGE2_META.titles || []);
        saveDeletedLog(getDeletedLog().filter(d => d.confirmed || !(p1Nos.has(String(d.no)) || p1Titles.has(d.title) || p2Nos.has(String(d.no)) || p2Titles.has(d.title))));
    }}
    function clearUnconfirmedDeleted() {{
        const list = getDeletedLog();
        list.forEach(d => {{ if (!d.confirmed) ignoredDeletedNos.add(String(d.no)); }});
        localStorage.setItem(DC_IGNORED_NOS_KEY, JSON.stringify(Array.from(ignoredDeletedNos).slice(-300)));
        saveDeletedLog(list.filter(d => d.confirmed));
    }}
    function clearDeletedHistory() {{
        if (!confirm('박제 확정된 항목을 포함해 전체 기록을 초기화하시겠습니까?')) return;
        getDeletedLog().forEach(d => ignoredDeletedNos.add(String(d.no)));
        localStorage.setItem(DC_IGNORED_NOS_KEY, JSON.stringify(Array.from(ignoredDeletedNos).slice(-300)));
        localStorage.setItem(DC_DELETED_LOG_KEY, JSON.stringify([]));
        renderDeletedDcLog([]);
    }}

    function exportDeletedJson() {{
        const data = JSON.stringify(getDeletedLog(), null, 2);
        const blob = new Blob([data], {{ type: 'application/json' }});
        const a = document.createElement('a');
        a.href = URL.createObjectURL(blob);
        a.download = `theborn_tiananmen_archive_${{new Date().toISOString().slice(0,10)}}.json`;
        a.click();
    }}
    function importDeletedJson(e) {{
        const file = e.target.files[0];
        if (!file) return;
        const reader = new FileReader();
        reader.onload = () => {{
            try {{
                const imported = JSON.parse(reader.result);
                if (!Array.isArray(imported)) throw new Error('Invalid');
                const current = getDeletedLog();
                imported.forEach(item => {{
                    if (item && item.no && !current.some(c => String(c.no) === String(item.no))) current.push(item);
                }});
                saveDeletedLog(current);
                alert(`✅ 총 ${{current.length}}건으로 병합 복원되었습니다!`);
            }} catch (err) {{
                alert('❌ 올바른 JSON 백업 파일이 아닙니다.');
            }}
        }};
        reader.readAsText(file);
    }}

    // =========================================================================
    // 🔥 실시간 이슈 명사 레이더 & 통합 검색
    // =========================================================================
    function normalizeNoun(word, stopSet, boostList) {{
        let w = word.toLowerCase().replace(/[ㄱ-ㅎㅏ-ㅣ]+/g, '');
        if (w.length < 2 || /^\\d+$/.test(w) || /^\\d+[월일편명개년배위곳잔만원호%시분초분기]+$/.test(w)) return '';
        if (stopSet.has(w) || PRED_REGEX.test(w)) return '';
        for (const bw of boostList) {{
            const bLow = bw.toLowerCase();
            if (w === bLow || (w.startsWith(bLow) && w.length <= bLow.length + 2)) return bw;
        }}
        let stemmed = w.replace(JOSA_REGEX, '');
        if (stemmed.length >= 2) w = stemmed;
        if (stopSet.has(w) || PRED_REGEX.test(w)) return '';
        return stopSet.has(w) ? '' : w;
    }}

    function recomputeRadarKeywords() {{
        const stopSet = new Set(userRadarKw.STOP.map(s => s.toLowerCase()));
        const boostList = [...(userRadarKw.BOOST || [])].sort((a, b) => b.length - a.length);
        const boostSet = new Set(boostList.map(b => b.toLowerCase()));
        const freq = {{}};

        RAW_TITLES.forEach(title => {{
            const perTitleSet = new Set();
            let rem = title;
            boostList.forEach(bw => {{
                const bLow = bw.toLowerCase();
                if (rem.toLowerCase().includes(bLow) && !stopSet.has(bLow)) {{
                    perTitleSet.add(bw);
                    rem = rem.replace(new RegExp(bw, 'gi'), ' ');
                }}
            }});
            (rem.match(/[가-힣A-Za-z0-9]{{2,}}/g) || []).forEach(rawW => {{
                const norm = normalizeNoun(rawW, stopSet, boostList);
                if (norm && norm.length >= 2) perTitleSet.add(norm);
            }});
            perTitleSet.forEach(tk => {{ freq[tk] = (freq[tk] || 0) + 1; }});
        }});

        const sorted = Object.entries(freq).filter(([_, c]) => c >= 2).sort((a, b) => b[1] - a[1]).slice(0, 14);
        document.getElementById('radarBadgesContainer').innerHTML = sorted.length ? sorted.map(([kw, cnt]) => {{
            const isB = boostSet.has(kw.toLowerCase());
            const isA = activeKeywordFilter.toLowerCase() === kw.toLowerCase();
            return `<span class="kw-chip ${{isB ? 'boosted' : ''}} ${{isA ? 'active' : ''}}" onclick="toggleRadarFilter('${{escHtml(kw)}}')">
                #${{escHtml(kw)}} <b>${{cnt}}</b>
                <span class="x-ban" title="제외" onclick="event.stopPropagation(); banRadarWord('${{escHtml(kw)}}')">×</span>
            </span>`;
        }}).join('') : "<span class='kw-chip'>#집계된명사없음</span>";
    }}

    function toggleRadarFilter(kw) {{
        applyQuickSearch(activeKeywordFilter.toLowerCase() === kw.toLowerCase() ? '' : kw);
    }}
    function applyQuickSearch(q) {{
        const input = document.getElementById('quickSearchInput');
        if (input.value !== q) input.value = q;
        activeKeywordFilter = q.trim();
        document.getElementById('clearSearchBtn').style.display = activeKeywordFilter ? 'inline-flex' : 'none';
        recomputeRadarKeywords();
        renderAllNewsViews();
        renderDcLists();
        renderDeletedDcLog(getDeletedLog());
    }}
    function banRadarWord(w) {{
        if (!userRadarKw.STOP.includes(w)) {{
            userRadarKw.STOP.unshift(w);
            localStorage.setItem(RADAR_STORAGE_KEY, JSON.stringify(userRadarKw));
            renderRadarTags(); recomputeRadarKeywords();
        }}
    }}
    function renderRadarTags() {{
        document.getElementById('tagsRadarBoost').innerHTML = userRadarKw.BOOST.map((kw, i) => `<span class="kw-edit-tag b-pr" onclick="removeRadarKw('BOOST',${{i}})">${{escHtml(kw)}} ×</span>`).join('');
        document.getElementById('tagsRadarStop').innerHTML = userRadarKw.STOP.map((kw, i) => `<span class="kw-edit-tag b-risk" onclick="removeRadarKw('STOP',${{i}})">${{escHtml(kw)}} ×</span>`).join('');
    }}
    function addRadarKw(type) {{
        const input = document.getElementById(type === 'BOOST' ? 'inputRadarBoost' : 'inputRadarStop');
        input.value.trim().split(',').map(s => s.trim()).filter(Boolean).forEach(w => {{
            if (!userRadarKw[type].includes(w)) userRadarKw[type].unshift(w);
        }});
        input.value = '';
        localStorage.setItem(RADAR_STORAGE_KEY, JSON.stringify(userRadarKw));
        renderRadarTags(); recomputeRadarKeywords();
    }}
    function removeRadarKw(type, idx) {{
        userRadarKw[type].splice(idx, 1);
        localStorage.setItem(RADAR_STORAGE_KEY, JSON.stringify(userRadarKw));
        renderRadarTags(); recomputeRadarKeywords();
    }}
    function resetRadarDefault() {{
        localStorage.removeItem(RADAR_STORAGE_KEY);
        userRadarKw = JSON.parse(JSON.stringify(DEFAULT_RADAR_KW));
        renderRadarTags(); recomputeRadarKeywords();
    }}

    function copyAllPythonConfig() {{
        const mergedKw = JSON.parse(JSON.stringify(userNewsKw));
        Object.entries(learnedTokens).forEach(([tk, info]) => {{
            if ((info.cat === 'RISK' || info.cat === 'PR') && !mergedKw[info.cat].includes(tk)) mergedKw[info.cat].unshift(tk);
        }});
        const pyCode = "NEWS_KEYWORDS = " + JSON.stringify(mergedKw, null, 4) + "\\n\\nRADAR_KEYWORDS = " + JSON.stringify(userRadarKw, null, 4);
        navigator.clipboard.writeText(pyCode).then(() => alert("✅ 파이썬 설정 코드가 클립보드에 복사되었습니다!"));
    }}

    function switchChart(url, btn) {{
        document.getElementById('stockChartImg').src = url;
        btn.parentElement.querySelectorAll('.tab-pill').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
    }}

    // === 초기 부팅 ===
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
    if (savedView && document.getElementById('view-' + savedView)) switchView(savedView);
</script>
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
    print("✅ theborn_dashboard.html V21 (RYD Battle Edition) 업데이트 완료!")
