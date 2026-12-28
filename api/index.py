import os
import re
import json
import time
import html as html_lib
import requests
from bs4 import BeautifulSoup
import feedparser
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from urllib.parse import quote, urlparse, parse_qs
from concurrent.futures import ThreadPoolExecutor, wait as futures_wait
from http.server import BaseHTTPRequestHandler

# ==============================================================================
# 🎯 [사용자 직접 관리 구역 1] 더본뉴스 논조 & 감시 라인 키워드 사전 (V33)
# ==============================================================================
NEWS_KEYWORDS = {
    "RISK": [
        "벌금형", "벌금", "과징금", "과태료", "사법 제재", "식품위생법", "농지법", "상온 운반",
        "공갈", "송치", "수렁", "반토막", "떠나가자", "점주 이탈", "가맹점 이탈", "휘청",
        "유출", "침해", "해킹", "해지", "모욕죄", "문닫", "고소", "폐업", "폐점", "공정위",
        "국감", "소송", "위반", "사과", "갈등", "불만", "신고", "적발", "폭락", "횡령",
        "혐의", "수사", "위생", "비판", "외면", "철수", "갑질", "허위", "과장", "급락",
        "눈물", "손절", "차단", "발각", "기만", "파묘", "지적", "급감", "실태", "문 닫",
        "타격", "순감소", "순감", "꺾였다", "청구포기", "패소", "원산지", "퇴출", "일침",
        "불똥", "악재", "가중", "무색", "위축", "흔들", "입틀막", "논란", "보복출점",
        "본업 줄", "수익화 시계", "홍보보다", "쪼그라든", "적자 장기화", "폐점 비율",
        "성장 공식 흔들", "3강 체제 균열", "600억 증발", "동시 폐점", "비꼰 댓글",
        "뼈 때리는", "얼굴 쏙 빠진", "증거개시",
        "제발회 불참", "제작발표회 불참", "공식석상", "약점 잡혔", "적절성", "도마에",
        "특혜 논란", "편중 우려", "시험대", "선언적", "명분 흔들", "엇갈린 시선",
        "차액가맹금", "6분기 연속 적자", "제초용 버너", "상표권", "백마분타", "독두꺼비"
    ],
    "SHIELD": [
        "최훈민", "최훈민의 심연", "Oh!쎈 이슈", "백종원을 죽이려는 사람들",
        "백종원 까기", "죽을 죄", "조직화된 음모론", "음모론", "피로도",
        "오너 리스크 해소", "리스크 완화", "과도한 마녀사냥", "마녀사냥",
        "백종원 일냈다", "반등 열쇠", "적자 줄였다", "적자 축소", "손실 줄였다",
        "억까", "묻지마 비방", "묻지마 비난", "노력하는 모습", "박수 필요",
        "피해는 점주", "2차 피해 우려", "황재용", "이지완", "김현정",
        "무분별 비방", "정보왜곡", "2차 피해", "인신공격인가", "엄현식"
    ],
    "PR": [
        "샌드박스", "크리에이터", "파삭", "양념육", "CP그룹", "태국", "동남아", "원맨쇼",
        "흑백요리사3", "심사위원", "녹화 완료", "푸드트럭", "불고기피자", "K피자", "TBK 소스",
        "불티", "1000잔", "우녹스", "맞손", "파트너십", "데이터화", "맛 표준화", "탑재",
        "투트랙", "통했다", "대박", "웨이팅", "출시", "할인", "후원", "기부", "성황",
        "인기", "호평", "소유진 내조", "내조", "응원", "쏜다", "열풍", "돌파", "오픈", "공략",
        "프로모션", "파격딜", "이벤트", "특가", "상생", "협약", "MOU", "선보", "강화",
        "확대", "진출", "개최", "성료", "승부수", "성공", "뚫는다", "유통망", "블루오션",
        "완판", "일일 배달", "라이더 변신", "통영굴짬뽕", "연착륙", "미니언즈", "들썩",
        "인구소멸", "K-로컬", "ESG", "씨앗호떡", "계란빵", "마데핫리뷰", "노하우 폭발",
        "서비스·노하우", "윙 투혼", "롤링파스타", "홈파티",
        "우리은행", "상생금융", "데이비드 리", "고기깡패", "열탄불고기피자", "연돈튀김덮밥",
        "새마을식당 리브랜딩", "캡슐커피"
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
        "벌금형", "과징금", "식품위생법", "농지법", "샌드박스", "크리에이터", "양념육", "파삭", "예산경찰서",
        "푸드트럭", "둘루스", "한신포차", "장사빠가", "최훈민", "OSEN", "흑백요리사3", "흑백요리사",
        "신공떡볶이", "신공", "청구포기", "역전우동", "우녹스", "원산지", "빽보이피자", "정보유출",
        "개인정보", "가맹해지", "KISA", "모욕죄", "펨코", "에펨코리아", "영업손실", "영업적자",
        "적자수렁", "반토막", "종토방", "변호사X", "모욕산업", "국감", "축제", "폐점", "판결",
        "안성재", "혐의", "연돈", "오너", "빽다방", "홍콩반점", "연돈볼카츠", "새마을식당",
        "골목식당", "오너리스크", "소유진", "김재환", "오재나", "탐코", "상하이", "청두",
        "태국", "예산", "LA", "공정위", "대패삼겹살", "원조쌈밥집", "우지커피", "미스터파이크",
        "인구소멸", "국민청원", "이연복", "목란", "롤링파스타", "커클랜드", "구독자",
        "우리은행", "제발회", "제작발표회", "데이비드리", "고기깡패", "열탄불고기피자",
        "차액가맹금", "제초용버너", "백마분타", "독두꺼비", "파쿠리", "연돈튀김덮밥"
    ],
    "STOP": [
        "단독", "포토", "칼럼", "데스크칼럼", "인터뷰", "기획", "속보", "신고", "직원", "일반",
        "la서", "현지", "운영", "굽는다", "식품사업", "직접", "도전", "검증", "공략", "활용",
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
NAVER_CLIENT_ID = os.environ.get("NAVER_CLIENT_ID", "").strip()
NAVER_CLIENT_SECRET = os.environ.get("NAVER_CLIENT_SECRET", "").strip()
NAVER_API_HUB_BASE = "https://naverapihub.apigw.ntruss.com/search/v1"
NAVER_TREND_URL = "https://naverapihub.apigw.ntruss.com/search-trend/v1/search"

COMMON_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
    'Accept-Language': 'ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7'
}

DOMAIN_PRESS_MAP = {
    'yna.co.kr': '연합뉴스', 'mt.co.kr': '머니투데이', 'hankyung.com': '한국경제',
    'mk.co.kr': '매일경제', 'sedaily.com': '서울경제', 'sentv.co.kr': '서울경제TV',
    'edaily.co.kr': '이데일리', 'newsis.com': '뉴시스', 'news1.kr': '뉴스1',
    'chosun.com': '조선일보', 'biz.chosun.com': '조선비즈', 'weekly.chosun.com': '주간조선',
    'osen.co.kr': 'OSEN', 'imaeil.com': '매일신문', 'hani.co.kr': '한겨레',
    'khan.co.kr': '경향신문', 'sports.khan.co.kr': '스포츠경향', 'heraldcorp.com': '헤럴드경제',
    'heraldmuse.com': '헤럴드뮤즈', 'zdnet.co.kr': '지디넷코리아', 'munhwa.com': '문화일보',
    'kyeonggi.com': '경기일보', 'sbs.co.kr': 'SBS', 'news.sbs.co.kr': 'SBS',
    'imbc.com': 'MBC', 'kbs.co.kr': 'KBS', 'jtbc.co.kr': 'JTBC', 'ytn.co.kr': 'YTN',
    'donga.com': '동아일보', 'weekly.donga.com': '주간동아', 'joongang.co.kr': '중앙일보',
    'fnnews.com': '파이낸셜뉴스', 'asiae.co.kr': '아시아경제', 'etoday.co.kr': '이투데이',
    'newspim.com': '뉴스핌', 'dealsite.co.kr': '딜사이트', 'topstarnews.net': '톱스타뉴스',
    'xportsnews.com': '엑스포츠뉴스', 'tvreport.co.kr': 'TV리포트', 'sportschosun.com': '스포츠조선',
    'newdaily.co.kr': '뉴데일리', 'econovill.com': '이코노믹리뷰', 'greened.kr': '녹색경제신문',
    'm-i.kr': '매일일보', 'shinailbo.co.kr': '신아일보', 'businesspost.co.kr': '비즈니스포스트',
    'bbsi.co.kr': 'BBS불교방송', 'kpinews.kr': 'KPI뉴스', 'dt.co.kr': '디지털타임스',
    'etnews.com': '전자신문', 'nocutnews.co.kr': '노컷뉴스', 'ohmynews.com': '오마이뉴스',
    'sisajournal.com': '시사저널', 'mediatoday.co.kr': '미디어오늘', 'mhnse.com': 'MHN스포츠',
    'newsworker.co.kr': '뉴스워커', 'primeeconomy.co.kr': '프라임경제', 'newsprime.co.kr': '프라임경제',
    'dhnews.co.kr': '동행일보', 'tvdaily.co.kr': '티브이데일리', 'speconomy.com': '스페셜타임스',
    'bntnews.co.kr': 'bnt뉴스', 'tjb.co.kr': 'TJB', 'pointdaily.co.kr': '포인트데일리',
    'autodaily.co.kr': '엠투데이', 'm-today.co.kr': '엠투데이', 'finomy.com': '현대경제신문',
    'businessplus.kr': '비즈니스플러스', 'sidae.com': '시대일보', 'econoco.kr': '이코노코',
    'econonews.co.kr': '이코노뉴스', 'insight.co.kr': '인사이트', 'insightkorea.co.kr': '인사이트코리아',
    'dailian.co.kr': '데일리안', 'cstimes.com': '컨슈머타임스', 'discoverynews.kr': '디스커버리뉴스',
    'gokorea.kr': '공감신문', 'weeklytoday.com': '위클리오늘', 'weekly.cnbnews.com': 'CNB저널',
    'weekly.hankooki.com': '주간한국', 'ppss.kr': 'ㅍㅍㅅㅅ', 'inews24.com': '아이뉴스24',
    'maxmovie.com': '맥스무비', 'newstap.co.kr': '뉴스탭', 'mydaily.co.kr': '마이데일리',
    'ddaily.co.kr': '디지털데일리', 'youthdaily.co.kr': '청년일보', 'spotvnews.co.kr': 'SPOTV NEWS',
    'lawissue.co.kr': '로이슈', 'daily.hankooki.com': '데일리한국', 'jnilbo.com': '전남일보',
    'biztribune.co.kr': '비즈트리뷴', 'newsworks.co.kr': '뉴스웍스', 'joongdo.co.kr': '중도일보',
    'segye.com': '세계일보', 'seoul.co.kr': '서울신문', 'sportsseoul.com': '스포츠서울',
    'bizwatch.co.kr': '비즈워치', 'famtimes.co.kr': '팸타임스', 'starnewskorea.com': '스타뉴스',
    'koreadaily.com': '미주중앙일보', 'koreatimes.com': '미주한국일보', 'atlantachosun.com': '애틀랜타조선',
    'bizwnews.com': '비즈월드', 'newsway.co.kr': '뉴스웨이', 'tf.co.kr': '더팩트',
    'economist.co.kr': '이코노미스트', 'kdfnews.com': '한국면세뉴스', 'ekn.kr': '에너지경제',
    'beyondpost.co.kr': '비욘드포스트', 'srtimes.kr': 'SR타임스', 'joongangenews.com': '중앙이코노미뉴스',
    'gpkorea.com': '지피코리아', 'sisafocus.co.kr': '시사포커스', 'megaeconomy.co.kr': '메가경제',
    'mediawatch.kr': '미디어워치', 'tenasia.co.kr': '텐아시아', 'tenasia.hankyung.com': '텐아시아',
    'mediaus.co.kr': '미디어스', 'tvchosun.com': 'TV조선', 'ifm.kr': '경인방송',
    'smartbizn.com': '스마트비즈', 'the-biz.kr': '더비즈', 'the-biz.co.kr': '더비즈',
    'the-biz.com': '더비즈', 'thebiz.co.kr': '더비즈', 'radiokorea.com': '라디오코리아',
    'socialvalue.kr': '소셜밸류', 'newsspace.kr': '뉴스스페이스', 'mildeconomy.com': '마일드경제',
    'realfood.co.kr': '리얼푸드', 'realfoods.co.kr': '리얼푸드', 'goodkyung.com': '굿모닝경제',
    'newsen.com': '뉴스엔', 'isplus.com': '일간스포츠', 'ajunews.com': '아주경제',
    'ggilbo.com': '금강일보', 'pinpointnews.co.kr': '핀포인트뉴스',
    'kmib.co.kr': '국민일보', 'kbmaeil.com': '경북매일', 'lcnews.co.kr': '라이센스뉴스',
    'asiaa.co.kr': '아시아에이', 'theggnews.com': '더지지뉴스', 'thepublic.kr': '더퍼블릭',
    'chungnamilbo.co.kr': '충남일보', 'enewstoday.co.kr': '이뉴스투데이', 'hg-times.com': '한강타임즈',
    'asiatime.co.kr': '아시아타임즈', 'thebigdata.co.kr': '빅데이터뉴스', 'todayeconomic.com': '투데이e코노믹',
    'thefirstmedia.net': '더퍼스트', 'foodbank.co.kr': '식품외식경제', 'techholic.co.kr': '테크홀릭',
    'widedaily.com': '와이드데일리', 'wolyo.co.kr': '월요신문', 'newswatch.kr': '뉴스워치',
    'dhilbo.com': '동행일보', 'delighti.co.kr': '딜라이트닷넷', 'newslock.co.kr': '뉴스락',
    'hansbiz.co.kr': '한스경제', 'g-enews.com': '글로벌이코노믹', 'dailysmart.co.kr': '스마트경제',
    'handmk.com': '핸드메이커', 'press9.kr': '프레스나인', 'fntimes.com': '한국금융신문',
    'fntoday.co.kr': '파이낸스투데이', 'meconomynews.com': '시장경제신문', 'thereport.co.kr': '더리포트',
    '1conomynews.co.kr': '1코노미뉴스', 'financialpost.co.kr': '파이낸셜포스트', 'ksdaily.co.kr': '한국증권신문',
    'thetracker.kr': '더트래커', 'bizwork.co.kr': '비즈워크', 'newsquest.co.kr': '뉴스퀘스트',
    'bikorea.net': '비아이코리아', 'celuvmedia.com': '셀럽미디어', 'gukjenews.com': '국제뉴스',
    'dongponews.net': '재외동포신문', 'huffingtonpost.kr': '허프포스트코리아', 'e-science.co.kr': '이사이언스',
    'ntoday.co.kr': '투데이신문', 'v.daum.net': '다음뉴스', 'naver.com': '네이버뉴스'
}

NEWS_TITLE_WHITELIST = [
    '백종원', '더본', '빽다방', '소유진', '홍콩반점', '연돈', '새마을식당',
    '빽보이', '신공', '역전우동', '흑백요리사', '한신포차', '롤링파스타'
]

def is_relevant_news_title(title):
    t = str(title or '')
    if not any(k in t for k in NEWS_TITLE_WHITELIST):
        return False
    if '흑백요리사' in t and not any(k in t for k in ['백종원', '더본', '안성재', '심사위원', '흑백요리사3', '흑백3', '시즌3', '목란', '이연복']):
        return False
    return True

def load_asset(filename):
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

def strip_html_tags(text):
    s = html_lib.unescape(str(text or ''))
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', s)).strip()

def guess_press_from_url(url):
    try:
        raw_host = (urlparse(url).hostname or '').lower()
        host = re.sub(r'^(www\.|m\.|news\.|n\.news\.)', '', raw_host)
        for dom, name in DOMAIN_PRESS_MAP.items():
            if raw_host == dom or raw_host.endswith('.' + dom) or host == dom or host.endswith('.' + dom):
                return name
        return host.split('.')[0].upper() if host else '언론보도'
    except Exception:
        return '언론보도'

def normalize_press_name(press_raw):
    p = str(press_raw or '').strip()
    if not p or p.upper() in ('HTTPS', 'HTTP', 'NEWS', 'WWW'):
        return '언론보도'
    if p.startswith(('http://', 'https://')):
        return guess_press_from_url(p)
    if '.' in p and ' ' not in p:
        return guess_press_from_url('https://' + p)
    return p

def parse_pubdate_to_kst(pub_str):
    if not pub_str:
        return '최신', 0
    try:
        dt = parsedate_to_datetime(pub_str)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        kst_dt = dt.astimezone(timezone(timedelta(hours=9)))
        return kst_dt.strftime("%m/%d %H:%M"), int(kst_dt.timestamp())
    except Exception:
        return str(pub_str)[:16], 0

def normalize_dedup_title(title):
    t = re.sub(r'^(\[[^\]]+\]|영상|포토|속보|단독)\s*', '', str(title or '').strip())
    return re.sub(r'[^가-힣a-zA-Z0-9]', '', t).lower()[:20]

# --- 1. 디시인사이드 골목식당 갤러리 개념글 (1·2페이지 전체 수집) ---
def fetch_dc_page(page_num=1):
    url = f"https://gall.dcinside.com/board/lists/?id=bjwstreet&exception_mode=recommend&page={page_num}"
    headers = {
        **COMMON_HEADERS,
        'Referer': 'https://gall.dcinside.com/board/lists/?id=bjwstreet',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8'
    }
    for _ in range(2):
        try:
            response = requests.get(url, headers=headers, timeout=4.2)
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
            time.sleep(0.25)
        except Exception:
            time.sleep(0.25)
    return []

def get_dc_best_posts_with_page2():
    with ThreadPoolExecutor(max_workers=2) as ex:
        f1 = ex.submit(fetch_dc_page, 1)
        f2 = ex.submit(fetch_dc_page, 2)
        p1, p2 = f1.result(), f2.result()
    if not p1:
        p1 = [{'no': 'ERR', 'title': '갤러리 일시 응답 지연 (새로고침 해주세요)', 'link': '#', 'upvotes': '0', 'views': '0', 'comments': '[0]', 'date': '-'}]
    p2_meta = {'nos': [x['no'] for x in p2], 'titles': [x['title'] for x in p2]}
    return p1, p2_meta, p2

# --- 2. 하이브리드 더본뉴스 수집 ---
def naver_api_hub_get(endpoint, params):
    if not (NAVER_CLIENT_ID and NAVER_CLIENT_SECRET):
        return None
    headers = {
        "X-NCP-APIGW-API-KEY-ID": NAVER_CLIENT_ID,
        "X-NCP-APIGW-API-KEY": NAVER_CLIENT_SECRET,
        "Accept": "application/json"
    }
    try:
        res = requests.get(f"{NAVER_API_HUB_BASE}/{endpoint}", headers=headers, params=params, timeout=3.0)
        if res.status_code == 200:
            return res.json()
    except Exception:
        pass
    return None

def clean_press_suffix(title, press):
    t, p = title.strip(), press.strip()
    if p:
        suffix = f" - {p}"
        while t.endswith(suffix):
            t = t[:-len(suffix)].strip()
    return re.sub(r'\s+-\s+(머니투데이|연합뉴스|뉴시스|뉴스1|한국경제|매일경제|서울경제|이데일리|헤럴드경제|지디넷코리아|OSEN|매일신문|비즈월드|더팩트|이코노미스트|뉴스웨이)$', '', t).strip()

def clean_snippet_text(raw_snip, title, press):
    s = strip_html_tags(raw_snip)
    if not s:
        return ""
    s = re.sub(r'\s+[a-z0-9.-]+\.(co\.kr|kr|com|net|org)$', '', s, flags=re.IGNORECASE).strip()
    if press and s.endswith(press):
        s = s[:-len(press)].strip()
    norm_s = re.sub(r'[^가-힣a-zA-Z0-9]', '', s)[:24]
    norm_t = re.sub(r'[^가-힣a-zA-Z0-9]', '', title)[:24]
    if norm_s and norm_s == norm_t and len(s) <= len(title) + 18:
        return ""
    return s[:220]

def fetch_naver_hub_news_query(q_str, display=25, sort='date'):
    data = naver_api_hub_get("news", {"query": q_str, "display": display, "sort": sort})
    if not data or not data.get('items'):
        return []
    items = []
    for it in data['items']:
        title = strip_html_tags(it.get('title', ''))
        if not title or any(sp in title for sp in NEWS_KEYWORDS["SPAM"]):
            continue
        if not is_relevant_news_title(title):
            continue
        orig_link = it.get('originallink') or it.get('link') or '#'
        naver_link = it.get('link') or orig_link
        press = guess_press_from_url(orig_link)
        snippet = clean_snippet_text(it.get('description', ''), title, press)
        date_str, ts = parse_pubdate_to_kst(it.get('pubDate', ''))
        items.append({'pure_title': title, 'title': title, 'press': press, 'link': naver_link, 'read_url': naver_link, 'orig_link': orig_link, 'date': date_str, '_ts': ts, 'snippet': snippet, 'sources': ['N']})
    return items

def fetch_bing_rss_query(q_str, mkt='ko-KR'):
    rss_url = f"https://www.bing.com/news/search?q={quote(q_str)}&format=rss&mkt={mkt}"
    items = []
    try:
        res = requests.get(rss_url, headers=COMMON_HEADERS, timeout=3.5)
        feed = feedparser.parse(res.content)
        for entry in feed.entries[:25]:
            title = re.sub(r'^영상(?=[가-힣\'\"\[])', '', strip_html_tags(getattr(entry, 'title', '')))
            if not title or any(sp in title for sp in NEWS_KEYWORDS["SPAM"]):
                continue
            press = re.sub(r'\s+on\s+MSN$', '', strip_html_tags(getattr(entry, 'news_source', '')) or 'Bing뉴스', flags=re.IGNORECASE).strip()
            raw_link = getattr(entry, 'link', '#')
            real_url = raw_link
            try:
                qs = parse_qs(urlparse(raw_link).query)
                if qs.get('url'):
                    real_url = qs['url'][0]
            except Exception:
                pass
            press = guess_press_from_url(real_url) if press == 'Bing뉴스' else normalize_press_name(press)
            snippet = clean_snippet_text(getattr(entry, 'summary', ''), title, press)
            date_str, ts = parse_pubdate_to_kst(getattr(entry, 'published', ''))
            items.append({'pure_title': title, 'title': title, 'press': press, 'link': real_url, 'read_url': real_url, 'orig_link': real_url, 'date': date_str, '_ts': ts, 'snippet': snippet, 'sources': ['B']})
    except Exception:
        pass
    return items

def fetch_google_rss_query(rq, hl='ko', gl='KR', ceid='KR:ko', limit=32):
    rss_url = f"https://news.google.com/rss/search?q={quote(rq)}&hl={hl}&gl={gl}&ceid={ceid}"
    items = []
    try:
        res = requests.get(rss_url, headers=COMMON_HEADERS, timeout=3.8)
        feed = feedparser.parse(res.content)
        for entry in feed.entries[:limit]:
            full_t = strip_html_tags(getattr(entry, 'title', ''))
            if not full_t or any(sp in full_t for sp in NEWS_KEYWORDS["SPAM"]):
                continue
            parts = full_t.rsplit(' - ', 1)
            raw_press = parts[1].strip() if len(parts) > 1 else '뉴스'
            press = normalize_press_name(raw_press)
            pure_t = clean_press_suffix(parts[0], raw_press)
            snippet = clean_snippet_text(getattr(entry, 'summary', ''), pure_t, press)
            date_str, ts = parse_pubdate_to_kst(getattr(entry, 'published', ''))
            items.append({'pure_title': pure_t, 'title': pure_t, 'press': press, 'link': entry.link, 'read_url': entry.link, 'orig_link': entry.link, 'date': date_str, '_ts': ts, 'snippet': snippet, 'sources': ['G']})
    except Exception:
        pass
    return items

def get_latest_news():
    has_naver_key = bool(NAVER_CLIENT_ID and NAVER_CLIENT_SECRET)
    pooled, naver_ok_count = [], 0
    with ThreadPoolExecutor(max_workers=12) as ex:
        futs = []
        if has_naver_key:
            futs.append(('N', ex.submit(fetch_naver_hub_news_query, "백종원 더본코리아", 30, 'date')))
            futs.append(('N', ex.submit(fetch_naver_hub_news_query, "더본코리아", 30, 'date')))
            futs.append(('N', ex.submit(fetch_naver_hub_news_query, "흑백요리사3", 25, 'date')))
            futs.append(('N', ex.submit(fetch_naver_hub_news_query, "더본코리아 벌금", 20, 'date')))
            futs.append(('N', ex.submit(fetch_naver_hub_news_query, "백종원 고소", 20, 'date')))
            futs.append(('N', ex.submit(fetch_naver_hub_news_query, "백종원 억까 비방", 15, 'date')))
            futs.append(('N', ex.submit(fetch_naver_hub_news_query, "빽다방 폐점 가맹점", 20, 'date')))
            futs.append(('N', ex.submit(fetch_naver_hub_news_query, "우리은행 더본코리아", 15, 'date')))
            futs.append(('N', ex.submit(fetch_naver_hub_news_query, "흑백요리사3 제작발표회 백종원", 15, 'date')))
        futs.append(('B', ex.submit(fetch_bing_rss_query, "백종원 더본코리아")))
        futs.append(('B', ex.submit(fetch_bing_rss_query, "더본코리아 ESG 상생 폐점")))
        futs.append(('G', ex.submit(fetch_google_rss_query, "백종원 OR 더본코리아 OR 빽다방 OR 흑백요리사3 when:7d")))
        futs.append(('G', ex.submit(fetch_google_rss_query, "더본코리아 (ESG OR 상생 OR 인구소멸 OR 지역개발 OR 빽다방 OR 폐점 OR 적자) when:7d")))
        futs.append(('G', ex.submit(fetch_google_rss_query, "(백종원 OR 더본코리아) (벌금형 OR 과징금 OR 위반 OR 고소 OR 억까 OR 묻지마 OR 최훈민 OR OSEN OR 청원) when:14d")))
        for src_tag, f in futs:
            res_list = f.result()
            if src_tag == 'N':
                naver_ok_count += len(res_list)
            pooled.extend(res_list)

    dedup = {}
    for item in pooled:
        if not is_relevant_news_title(item['pure_title']):
            continue
        key = normalize_dedup_title(item['pure_title'])
        if not key:
            continue
        if key not in dedup:
            dedup[key] = item
        else:
            ex_item = dedup[key]
            for s in item['sources']:
                if s not in ex_item['sources']:
                    ex_item['sources'].append(s)
            if len(item.get('snippet', '')) > len(ex_item.get('snippet', '')):
                ex_item['snippet'] = item['snippet']
            if 'n.news.naver.com' in item.get('read_url', '') and 'n.news.naver.com' not in ex_item.get('read_url', ''):
                ex_item['read_url'], ex_item['link'] = item['read_url'], item['link']
            elif 'news.google.com' in ex_item.get('read_url', '') and 'news.google.com' not in item.get('read_url', ''):
                ex_item['read_url'], ex_item['link'] = item['read_url'], item['link']
            if re.match(r'^[A-Z0-9_.-]+$', ex_item.get('press', '')) and not re.match(r'^[A-Z0-9_.-]+$', item.get('press', '')):
                ex_item['press'] = item['press']
            if item.get('_ts', 0) > ex_item.get('_ts', 0):
                ex_item['_ts'], ex_item['date'] = item['_ts'], item['date']

    merged = sorted(dedup.values(), key=lambda x: x.get('_ts', 0), reverse=True)[:70]
    if not merged:
        merged = [{'title': '뉴스 로딩 실패', 'pure_title': '뉴스 로딩 실패', 'press': '-', 'link': '#', 'read_url': '#', 'date': '-', 'snippet': '', 'sources': []}]
    return merged, {'has_key': has_naver_key, 'naver_active': naver_ok_count > 0, 'naver_count': naver_ok_count}

# --- 2-B. 📍 백종원 1·3개월 발자취 정밀 분류기 ---
MOVEMENT_EVENT_RULES = [
    ('KR',  '🇰🇷 국내 빽보이피자 일일배달', '🇰🇷 국내배달',   r'일일\s*배달|일일\s*라이더|라이더\s*변신|직접\s*피자\s*배달|피자\s*배달\s*알바|가맹점\s*배달\s*지원'),
    ('KR',  '🇰🇷 샌드박스 MOU 체결',        '🇰🇷 샌드박스',   r'샌드박스|파삭|먹거리×크리에이터|크리에이터.*(MOU|협약|협업|맞손|식품)'),
    ('US',  '🇺🇸 조지아 둘루스 한신포차',   '🇺🇸 둘루스',     r'둘루스|애틀랜타|조지아|한신포차.*(미국|방문|취소|보복)|Hanshin\s*Pocha'),
    ('US',  '🇺🇸 미국 LA 푸드트럭·피자',    '🇺🇸 LA피자',     r'(미국|LA|美|로스앤젤레스).*(푸드트럭|피자|빽보이)|푸드트럭.*(LA|미국|불고기|피자)|Bulgogi\s*Pizza|Food\s*Truck|K피자|K-피자'),
    ('SEA', '🇹🇭 태국 방콕 CP그룹·시연',    '🇹🇭 방콕',       r'태국|방콕|CP그룹|엑스트라\s*클럽|동남아.*(공략|진출|유통|식탁)|싱가포르'),
    ('CN',  '🇨🇳 중국 상하이·청두 매장',    '🇨🇳 상하이·청두', r'상하이|청두|광저우|중국.*(매장|빽다방|1000잔|진출|출점|방문|출장)|中\s*진출'),
    ('TW',  '🇹🇼 대만 포착·빽다방 진출',    '🇹🇼 대만',       r'대만|타이베이'),
    ('JP',  '🇯🇵 일본 오사카·현지 출장',    '🇯🇵 일본',       r'일본|오사카|도쿄|토레토레|신오쿠보'),
    ('EU',  '🇪🇺 이탈리아 우녹스·유럽',     '🇪🇺 이탈리아',   r'이탈리아|우녹스|유럽|독일|런던|파리'),
    ('CA',  '🇨🇦 캐나다 토론토 출장',       '🇨🇦 토론토',     r'캐나다|토론토'),
    ('US',  '🇺🇸 미국 LA·텍사스 시연/매장', '🇺🇸 미국시연',   r'(미국|LA|로스앤젤레스|텍사스|북미|美).*(소스|TBK|시연|팝업|오시계|JFC|위즈메탁|식당|새마을식당|출장|줄\s*서|대박)'),
    ('KR',  '🇰🇷 트리플스타 결혼식 포착',   '🇰🇷 결혼식포착', r'트리플스타|결혼식|하객\s*포착'),
    ('KR',  '🇰🇷 흑백요리사3 녹화·복귀',    '🇰🇷 흑백3녹화',  r'흑백요리사3|녹화\s*완료|심사위원\s*복귀'),
    ('KR',  '🇰🇷 경남 통영·창녕 현장',      '🇰🇷 통영·창녕',  r'통영|통영굴짬뽕|창녕|산토끼'),
    ('KR',  '🇰🇷 충남 예산·지역축제',       '🇰🇷 예산',       r'예산시장|예산\s*방문|지역축제|바비큐\s*축제')
]

MOVEMENT_NOISE_RE = re.compile(
    r'Bashing|Online\s*Community\s*Meme|죽이려는\s*사람들|백종원\s*까기|죽을\s*죄|음모론|모욕죄|무더기\s*고소|'
    r'벌금\s*1400|벌금형\s*확정|개인정보\s*유출|적자\s*수렁|가맹점\s*\d+곳|허위광고|불기소|재판행|송치|'
    r'원산지.*위반|국내.*휘청|베트남산.*새우|자연산\s*새우|중국산\s*메주|홍보보다\s*식자재|본업\s*줄었|억까|묻지마|파브리|롤링파스타',
    re.IGNORECASE
)

SIGHTING_SPAM_WORDS = [
    '주가', '재무제표', '배당', '차트분석', '목표가', '공모가', '종목분석', '주식',
    '투자 아이디어', '변동성', '매수', '매도', '코스피', '상장 후', '시총', '실적 분석', '증시',
    '토토', '프로토', '결장자', '라인업', '비트코인', '가상화폐', '채용 공고', '면접',
    '신라면', '체험단', '치아 교정', '샤갈', '국비지원', '내일배움'
]

def fetch_naver_search_trend_90d():
    if not (NAVER_CLIENT_ID and NAVER_CLIENT_SECRET):
        return {'ok': False, 'reason': 'no_key', 'series': []}
    kst = timezone(timedelta(hours=9))
    now_dt = datetime.now(kst)
    end_date, start_date = now_dt.strftime("%Y-%m-%d"), (now_dt - timedelta(days=90)).strftime("%Y-%m-%d")
    headers = {"X-NCP-APIGW-API-KEY-ID": NAVER_CLIENT_ID, "X-NCP-APIGW-API-KEY": NAVER_CLIENT_SECRET, "Content-Type": "application/json"}
    payload = {
        "startDate": start_date, "endDate": end_date, "timeUnit": "date",
        "keywordGroups": [
            {"groupName": "백종원", "keywords": ["백종원", "백종원 근황"]},
            {"groupName": "더본코리아", "keywords": ["더본코리아", "빽다방", "빽보이피자"]},
            {"groupName": "논란·고소·벌금", "keywords": ["백종원 고소", "백종원 벌금", "백종원 논란", "오재나"]}
        ]
    }
    try:
        res = requests.post(NAVER_TREND_URL, headers=headers, json=payload, timeout=3.5)
        if res.status_code == 200:
            data = res.json()
            return {'ok': True, 'startDate': data.get('startDate', start_date), 'endDate': data.get('endDate', end_date), 'series': data.get('results', [])}
        return {'ok': False, 'reason': f'HTTP {res.status_code}', 'series': []}
    except Exception:
        return {'ok': False, 'reason': 'timeout', 'series': []}

def classify_movement_item(item):
    title = item.get('pure_title', '') or item.get('title', '')
    if MOVEMENT_NOISE_RE.search(title):
        return None, None, None
    for region, ev_label, short_lbl, pattern in MOVEMENT_EVENT_RULES:
        if re.search(pattern, title, re.IGNORECASE):
            return region, ev_label, short_lbl
    if re.search(r'(미국|LA|로스앤젤레스|뉴욕|하와이|시애틀).*(방문|포착|출국|식당|매장|팝업)', title):
        return 'US', '🇺🇸 미국 기타 행적', '🇺🇸 미국'
    if re.search(r'깜짝\s*근황|현장\s*방문|출국|입국|포착', title):
        return 'KR', '🇰🇷 국내·기타 포착', '🇰🇷 포착'
    return None, None, None

def cluster_movements_90d(raw_items):
    now_ts = int(datetime.now(timezone(timedelta(hours=9))).timestamp())
    buckets = {}
    for it in raw_items:
        ts = int(it.get('_ts') or 0)
        if ts <= 0:
            continue
        days_ago = max(0, int((now_ts - ts) // 86400))
        if days_ago > 95:
            continue
        region, ev_label, short_lbl = classify_movement_item(it)
        if not region:
            continue

        b_key = f"{ev_label}::{days_ago // 6}"
        dt_kst = datetime.fromtimestamp(ts, tz=timezone(timedelta(hours=9)))
        date_short = dt_kst.strftime("%Y.%m.%d")
        month_key = dt_kst.strftime("%Y-%m")

        if b_key not in buckets:
            buckets[b_key] = {
                'kind': 'PRESS', 'region': region, 'event': ev_label, 'short_loc': short_lbl,
                'title': it['pure_title'], 'snippet': it.get('snippet', ''),
                'press': it.get('press', '언론'), 'link': it.get('link', '#'),
                'read_url': it.get('read_url', it.get('link', '#')),
                'date': it.get('date', date_short), 'date_short': date_short, 'month_key': month_key,
                '_ts': ts, 'days_ago': days_ago, 'count': 1,
                'press_list': [it.get('press', '')], 'sources': list(it.get('sources', []))
            }
        else:
            b = buckets[b_key]
            b['count'] += 1
            p_name = it.get('press', '')
            if p_name and p_name not in b['press_list'] and len(b['press_list']) < 4:
                b['press_list'].append(p_name)
            for s in it.get('sources', []):
                if s not in b['sources']:
                    b['sources'].append(s)
            if 'n.news.naver.com' in it.get('read_url', '') and 'n.news.naver.com' not in b['read_url']:
                b['read_url'], b['link'] = it['read_url'], it['link']
                if it.get('snippet'):
                    b['snippet'] = it['snippet']
            elif not b['snippet'] and it.get('snippet'):
                b['snippet'] = it['snippet']
            if ts > b['_ts']:
                b['_ts'], b['days_ago'], b['date'], b['date_short'], b['month_key'] = ts, days_ago, it.get('date', date_short), date_short, month_key

    return sorted(buckets.values(), key=lambda x: x['_ts'], reverse=True)[:60]

def parse_yyyymmdd_days_ago(yyyymmdd):
    s = str(yyyymmdd or '').strip()
    if len(s) == 8 and s.isdigit():
        try:
            dt = datetime(int(s[:4]), int(s[4:6]), int(s[6:8]), tzinfo=timezone(timedelta(hours=9)))
            return max(0, (datetime.now(timezone(timedelta(hours=9))) - dt).days), f"{s[:4]}.{s[4:6]}.{s[6:8]}"
        except Exception:
            pass
    return None, s or '최신'

def fetch_status_radar_feeds():
    has_key = bool(NAVER_CLIENT_ID and NAVER_CLIENT_SECRET)
    now_kst = datetime.now(timezone(timedelta(hours=9)))

    with ThreadPoolExecutor(max_workers=14) as ex:
        f_g_us = ex.submit(fetch_google_rss_query, '백종원 (둘루스 OR 애틀랜타 OR LA OR 텍사스 OR 미국) (방문 OR 푸드트럭 OR 팝업 OR 한신포차 OR 시연 OR 출국 OR 포착 OR 취소) when:90d', 'ko', 'KR', 'KR:ko', 28)
        f_g_asia = ex.submit(fetch_google_rss_query, '백종원 (태국 OR 방콕 OR CP그룹 OR 대만 OR 타이베이 OR 일본 OR 오사카 OR 캐나다 OR 토론토) when:90d', 'ko', 'KR', 'KR:ko', 26)
        f_g_cneu = ex.submit(fetch_google_rss_query, '백종원 (상하이 OR 청두 OR 중국 OR 이탈리아 OR 우녹스 OR 유럽 OR 독일) when:90d', 'ko', 'KR', 'KR:ko', 24)
        f_g_kr = ex.submit(fetch_google_rss_query, '백종원 (결혼식 OR 통영 OR 창녕 OR 일일 배달 OR 라이더 OR 녹화 OR 포착 OR 출국 OR 방문 OR 샌드박스) when:90d', 'ko', 'KR', 'KR:ko', 28)
        f_g_en = ex.submit(fetch_google_rss_query, '"Hanshin Pocha" OR ("Paik Jong Won" (Los Angeles OR Duluth OR food truck OR Bangkok OR Shanghai OR Taiwan)) when:90d', 'en-US', 'US', 'US:en', 18)

        f_n_mv1 = ex.submit(fetch_naver_hub_news_query, "백종원 방콕 태국", 18, 'date') if has_key else None
        f_n_mv2 = ex.submit(fetch_naver_hub_news_query, "백종원 둘루스 한신포차", 15, 'date') if has_key else None
        f_n_mv3 = ex.submit(fetch_naver_hub_news_query, "백종원 상하이 대만", 18, 'date') if has_key else None
        f_n_mv4 = ex.submit(fetch_naver_hub_news_query, "백종원 시연 배달 통영", 20, 'date') if has_key else None

        f_cafe1 = ex.submit(naver_api_hub_get, "cafearticle", {"query": "백종원 근황", "display": 18, "sort": "date"}) if has_key else None
        f_cafe2 = ex.submit(naver_api_hub_get, "cafearticle", {"query": "백종원 목격", "display": 18, "sort": "date"}) if has_key else None
        f_cafe3 = ex.submit(naver_api_hub_get, "cafearticle", {"query": "백종원 미국", "display": 18, "sort": "date"}) if has_key else None
        f_blog1 = ex.submit(naver_api_hub_get, "blog", {"query": "백종원 목격", "display": 18, "sort": "date"}) if has_key else None
        f_blog2 = ex.submit(naver_api_hub_get, "blog", {"query": "백종원 푸드트럭", "display": 18, "sort": "date"}) if has_key else None
        f_blog3 = ex.submit(naver_api_hub_get, "blog", {"query": "한신포차 둘루스", "display": 12, "sort": "date"}) if has_key else None
        f_web1 = ex.submit(naver_api_hub_get, "webkr", {"query": "백종원 인스타", "display": 10}) if has_key else None
        f_trend = ex.submit(fetch_naver_search_trend_90d) if has_key else None

        mv_pool = f_g_us.result() + f_g_asia.result() + f_g_cneu.result() + f_g_kr.result() + f_g_en.result()
        for fn in (f_n_mv1, f_n_mv2, f_n_mv3, f_n_mv4):
            if fn:
                mv_pool.extend(fn.result())

        movements = cluster_movements_90d(mv_pool)
        sightings, seen_s = [], set()

        def push_sighting(stype, title, desc, author, date_label, days_ago, link):
            t_clean = strip_html_tags(title)
            d_clean = strip_html_tags(desc)
            if not t_clean or not any(w in t_clean for w in ['백종원', '더본', '한신포차', '빽보이', '빽다방', '둘루스', 'Paik']):
                return
            combined = f"{t_clean} {d_clean}"
            if any(sp in combined for sp in SIGHTING_SPAM_WORDS) or any(sp in combined for sp in NEWS_KEYWORDS["SPAM"]):
                return
            if days_ago is not None and days_ago > 95:
                return
            k = normalize_dedup_title(t_clean)
            if not k or k in seen_s:
                return
            seen_s.add(k)
            sightings.append({'type': stype, 'title': t_clean, 'snippet': d_clean[:150], 'author': strip_html_tags(author) or stype, 'date': date_label, 'days_ago': days_ago, 'link': link})

        for f_c in (f_cafe1, f_cafe2, f_cafe3):
            if not f_c:
                continue
            for it in (f_c.result() or {}).get('items', []):
                push_sighting('카페', it.get('title', ''), it.get('description', ''), it.get('cafename', '네이버 카페'), '카페글', None, it.get('link', '#'))
        for f_b in (f_blog1, f_blog2, f_blog3):
            if not f_b:
                continue
            for it in (f_b.result() or {}).get('items', []):
                d_ago, d_fmt = parse_yyyymmdd_days_ago(it.get('postdate', ''))
                push_sighting('블로그', it.get('title', ''), it.get('description', ''), it.get('bloggername', '네이버 블로그'), d_fmt, d_ago, it.get('link', '#'))
        if f_web1:
            for it in (f_web1.result() or {}).get('items', []):
                lnk = it.get('link', '#')
                tag = '인스타/SNS' if any(d in lnk for d in ['instagram.com', 'threads.net', 'x.com', 'twitter.com', 'tiktok.com']) else '웹문서'
                push_sighting(tag, it.get('title', ''), it.get('description', ''), guess_press_from_url(lnk), '웹인덱스', None, lnk)

        trend_data = f_trend.result() if f_trend else {'ok': False, 'reason': 'no_key', 'series': []}

    return {'movements': movements, 'sightings': sightings[:35], 'trend': trend_data, 'generatedAt': now_kst.strftime("%Y-%m-%d")}

# --- 2-C. 📖 3단계 본문 리더 ---
def is_safe_public_url(url):
    try:
        p = urlparse(url)
        if p.scheme not in ('http', 'https') or not p.hostname:
            return False
        host = p.hostname.lower()
        return not (host in ('localhost', '127.0.0.1', '0.0.0.0') or host.startswith(('10.', '192.168.', '169.254.', '172.16.')))
    except Exception:
        return False

def find_naver_api_url_by_title(title):
    if not title:
        return ""
    q = re.sub(r'\[[^\]]+\]', '', title).strip()[:36]
    if NAVER_CLIENT_ID and NAVER_CLIENT_SECRET:
        data = naver_api_hub_get("news", {"query": q, "display": 5, "sort": "sim"})
        if data and data.get('items'):
            for it in data['items']:
                if 'n.news.naver.com' in it.get('link', ''):
                    return it['link']
            return data['items'][0].get('originallink') or data['items'][0].get('link') or ""
    return ""

UI_BUTTON_NOISE = {
    '닫기', '더보기', '공유', '공유하기', '구독', '구독하기', '댓글', '댓글보기',
    '원본', '요약', '번역', '글자', '인쇄', '추천', '좋아요', '본문', '스크랩',
    '신고', '이전', '다음', '재생', '확대', '복사', '응원', '언론사 구독'
}
BAD_GENERIC_TITLES = ('NAVER 엔터', 'NAVER', '네이버 엔터', '네이버 뉴스', '뉴스')
SKIP_LINE_PREFIXES = (
    '▶', '※', '☞', 'ⓒ', '▲', '△', 'Copyright', '무단 전재', '저작권자',
    '사진=', '[사진', 'OpenAI의 기술을 활용해', '전체 기사를 읽지 않아도 요약만으로'
)

def is_bad_extracted_title(t):
    s = str(t or '').strip()
    if len(s) < 6 or s in BAD_GENERIC_TITLES:
        return True
    if re.search(r'^\S+\s+\d{4}년\s*\d{1,2}월\s*\d{1,2}일', s):
        return True
    return False

def clean_reporter_name(raw_text):
    s = re.sub(r'\s+', ' ', str(raw_text or '')).strip()
    s = re.split(r'(구독|응원|이메일|기자\s*페이지)', s)[0].strip()
    m = re.search(r'([가-힣]{2,4})\s*(선임|수습|객원|인턴|전문)?\s*기자', s)
    if m:
        return m.group(0)
    return s[:16] if len(s) <= 16 else ""

def extract_clean_article_from_html(html_text):
    soup = BeautifulSoup(html_text, 'html.parser')
    og_el = soup.select_one('meta[property="og:title"]')
    og_title = strip_html_tags(og_el.get('content', '')) if og_el else ""
    og_title = re.sub(r'\s*(?:-|::|\|)\s*(OSEN|네이버\s*엔터|네이버\s*뉴스|머니투데이|텐아시아|헤럴드뮤즈|마이데일리|MHN스포츠).*$', '', og_title).strip()

    for tag in list(soup.select('script, style, iframe, noscript, svg, form, nav, footer, aside, .ad, .ads, .banner, .copyright, .related, .byline_s, .img_desc, em.img_desc, figcaption, .caption, .media_end_linked_more')):
        if tag.parent is not None:
            tag.decompose()

    extracted_title = ""
    for t_sel in [
        '[class*="ArticleHead_article_title"]', '#title_area', '.media_end_head_headline',
        'h2.end_tit', 'h1.article_title', 'h1.view_tit'
    ]:
        t_el = soup.select_one(t_sel)
        if t_el:
            cand_t = t_el.get_text(" ", strip=True)
            if not is_bad_extracted_title(cand_t):
                extracted_title = cand_t
                break
    if not extracted_title and not is_bad_extracted_title(og_title):
        extracted_title = og_title
    if not extracted_title:
        for t_sel in ['h2.tit', 'h1']:
            t_el = soup.select_one(t_sel)
            if t_el:
                cand_t = t_el.get_text(" ", strip=True)
                if not is_bad_extracted_title(cand_t):
                    extracted_title = cand_t
                    break

    reporter = ""
    for r_sel in [
        '.media_end_head_journalist_name', '[class*="JournalistCard_name"]',
        '[class*="journalist_name"]', '.reporter', '.journalist', '.byline_s'
    ]:
        r_el = soup.select_one(r_sel)
        if r_el:
            reporter = clean_reporter_name(r_el.get_text(" ", strip=True))
            if reporter:
                break

    body_node = None
    for sel in [
        '#dic_area', '#articeBody', '#newsct_article', '.newsct_article', '._article_content',
        '[class*="ArticleContent_article_body"]', '[class*="article_body"]',
        '#article-view-content-div', '.article_body', '.article-body', '.article_txt',
        '.article_view', '.view_txt', '.news_body', '#articleBody', '.story-news',
        '[itemprop="articleBody"]', 'article'
    ]:
        cand = soup.select_one(sel)
        if cand and len(cand.get_text(" ", strip=True)) >= 120:
            body_node = cand
            break

    paragraphs = []
    if body_node:
        for junk in list(body_node.select('.blind, [class*="blind"], [class*="tooltip"], [class*="Tooltip"], [class*="Layer"], [class*="Popup"], [aria-hidden="true"]')):
            if junk.parent is not None:
                junk.decompose()
        for btn in list(body_node.find_all('button')):
            if btn.parent is None:
                continue
            bt = re.sub(r'\s+', ' ', btn.get_text(" ", strip=True)).strip()
            bt = re.sub(r'\s*(프로필|인물정보|더보기|바로가기)$', '', bt).strip()
            is_ui = (
                (not bt) or len(bt) > 24 or bt in UI_BUTTON_NOISE
                or any(bt.startswith(u + ' ') for u in UI_BUTTON_NOISE)
                or bool(re.match(r'^(구독|공유|추천|좋아요|댓글|응원)\s*\d*$', bt))
            )
            if not is_ui:
                btn.replace_with(soup.new_string(bt))
            else:
                btn.decompose()
        for inl in list(body_node.find_all(['span', 'a', 'strong', 'b', 'em', 'i', 'font', 'mark', 'u'])):
            if inl.parent is not None:
                inl.unwrap()
        for br in list(body_node.find_all('br')):
            if br.parent is not None:
                br.replace_with('\n')
        for blk in list(body_node.find_all(['p', 'div', 'h1', 'h2', 'h3', 'h4', 'li', 'blockquote'])):
            if blk.parent is not None:
                blk.insert_before('\n')
                blk.append('\n')
        if hasattr(body_node, 'smooth'):
            body_node.smooth()
        for line in re.split(r'\n+', body_node.get_text('')):
            cleaned = re.sub(r'[ \t\r\f\v]+', ' ', line).strip()
            if len(cleaned) >= 18 and not cleaned.startswith(SKIP_LINE_PREFIXES):
                paragraphs.append(cleaned)
    else:
        for btn in list(soup.find_all('button')):
            if btn.parent is not None:
                btn.decompose()
        for p in soup.find_all('p'):
            cleaned = re.sub(r'\s+', ' ', p.get_text(" ", strip=True)).strip()
            if len(cleaned) >= 24 and not cleaned.startswith(SKIP_LINE_PREFIXES):
                paragraphs.append(cleaned)

    full_text = "\n".join(paragraphs)
    if not reporter:
        reporter = clean_reporter_name(full_text[-300:] if len(full_text) > 300 else full_text)
    return extracted_title, reporter, paragraphs[:28]

def fetch_via_jina_reader(target_url):
    try:
        res = requests.get(f"https://r.jina.ai/{target_url}", headers={'User-Agent': COMMON_HEADERS['User-Agent'], 'X-Return-Format': 'markdown'}, timeout=5.5)
        if res.status_code != 200:
            return "", []
        body_part = res.text.split("Markdown Content:", 1)[-1] if "Markdown Content:" in res.text else res.text
        paragraphs, reporter = [], ""
        for raw_line in body_part.splitlines():
            line = raw_line.strip()
            if not line or line.startswith(('![', '[!', '---', '===', '*', '-', '|', 'http', 'URL Source:', 'Published Time:', '▲', '△')):
                continue
            line = re.sub(r'!\[[^\]]*\]\([^)]+\)', '', line)
            line = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', line)
            line = re.sub(r'^#+\s*', '', line).strip()
            if len(line) >= 26 and not any(bad in line for bad in ['무단 전재', '재배포 금지', 'Copyright', '로그인', '회원가입', '구독하기', '개인정보처리방침']):
                paragraphs.append(line)
        full_t = " ".join(paragraphs)
        m_rep = re.search(r'([가-힣]{2,4})\s*기자', full_t[-350:] if len(full_t) > 350 else full_t)
        if m_rep:
            reporter = m_rep.group(0)
        return reporter, paragraphs[:24]
    except Exception:
        return "", []

def fetch_article_reader_json(target_url, fallback_title=""):
    if not is_safe_public_url(target_url):
        return {'ok': False, 'error': '허용되지 않는 URL 형식입니다.'}
    tried_urls = []
    if 'news.google.com' in target_url and fallback_title:
        nav_u = find_naver_api_url_by_title(fallback_title)
        if nav_u and is_safe_public_url(nav_u):
            tried_urls.append(('네이버 원문', nav_u))
    tried_urls.append(('네이버 원문' if 'naver.com' in target_url else '언론사 직결', target_url))
    best_paragraphs, best_title, best_reporter, resolved_url, engine_used = [], fallback_title, "", target_url, ""
    for eng, u in tried_urls:
        try:
            res = requests.get(u, headers=COMMON_HEADERS, timeout=4.2, allow_redirects=True)
            if res.status_code != 200:
                continue
            ext_title, rep, paras = extract_clean_article_from_html(decode_html(res))
            if len("".join(paras)) > len("".join(best_paragraphs)):
                best_paragraphs, best_title, best_reporter, resolved_url, engine_used = paras, (ext_title or fallback_title), rep, res.url, eng
            if len("".join(best_paragraphs)) >= 240:
                break
        except Exception:
            pass
    if len("".join(best_paragraphs)) < 160 and fallback_title and 'n.news.naver.com' not in target_url:
        nav_u = find_naver_api_url_by_title(fallback_title)
        if nav_u and is_safe_public_url(nav_u) and nav_u != target_url:
            try:
                res = requests.get(nav_u, headers=COMMON_HEADERS, timeout=4.0, allow_redirects=True)
                if res.status_code == 200:
                    ext_title, rep, paras = extract_clean_article_from_html(decode_html(res))
                    if len("".join(paras)) > len("".join(best_paragraphs)):
                        best_paragraphs, best_title, best_reporter, resolved_url, engine_used = paras, (ext_title or fallback_title), rep, res.url, '네이버 API 원문'
            except Exception:
                pass
    if len("".join(best_paragraphs)) < 140:
        rep_j, paras_j = fetch_via_jina_reader(resolved_url if 'news.google.com' not in resolved_url else target_url)
        if len("".join(paras_j)) > len("".join(best_paragraphs)):
            best_paragraphs, best_reporter, engine_used = paras_j, (best_reporter or rep_j), 'Jina 우회 리더'
    if not best_paragraphs:
        return {'ok': False, 'error': '언론사 차단 또는 동적 페이지입니다. [원문 직접 열기 ↗]로 확인해 주세요.', 'resolved_url': resolved_url}
    full_text = " ".join(best_paragraphs)
    lead_parts = []
    for p in best_paragraphs:
        if len(p) >= 24:
            lead_parts.append(p)
        if len(" ".join(lead_parts)) >= 190:
            break
    lead_snippet = " ".join(lead_parts)[:220]
    return {
        'ok': True, 'title': best_title, 'reporter': best_reporter,
        'resolved_url': resolved_url, 'engine': engine_used,
        'lead_snippet': lead_snippet, 'paragraphs': best_paragraphs,
        'analysis': {
            'risk_hits': [k for k in NEWS_KEYWORDS["RISK"] if k in full_text][:8],
            'shield_hits': [k for k in NEWS_KEYWORDS["SHIELD"] if k in full_text or k in best_title or k in best_reporter][:6],
            'pr_hits': [k for k in NEWS_KEYWORDS["PR"] if k in full_text][:8]
        }
    }

# --- 3. 네이버 금융 주가 + 전자공시 ---
def get_stock_and_disclosures(ticker_code="475560"):
    api_url = f"https://polling.finance.naver.com/api/realtime?query=SERVICE_ITEM:{ticker_code}"
    total_shares, paik_shares, ipo_price, peak_price, low_52w, margin_call_price = 14740746, 8792850, 34000, 64500, 12130, 6875
    stock_info = {
        'price': '오류', 'raw_price': 14100, 'change_str': '-', 'change_plain': '0.00%', 'change_color': '#94a3b8',
        'vol': '-', 'ipo_drop': '-', 'peak_drop': '-', 'margin_safety': 50,
        'mcap_str': '2,078억 원', 'mcap_lost_str': '-7,429억 원', 'paik_val_str': '1,239억 원', 'from_52w_low': '+16.2%',
        'chart_day': '', 'chart_c_day': '', 'chart_c_week': '', 'chart_c_month': '', 'disclosures': []
    }
    try:
        res = requests.get(api_url, headers=COMMON_HEADERS, timeout=3.8)
        item = res.json()['result']['areas'][0]['datas'][0]
        nv, cv, cr, rf = int(item['nv']), item['cv'], item['cr'], str(item['rf'])
        stock_info['raw_price'], stock_info['price'], stock_info['vol'] = nv, f"{nv:,}", f"{item.get('aq', 0):,}"
        if rf in ['1', '2']:
            stock_info['change_color'], stock_info['change_str'] = '#fb7185', f"<span style='color:#fb7185; font-weight:700;'>▲ {cv:,} (+{cr}%)</span>"
        elif rf in ['4', '5']:
            stock_info['change_color'], stock_info['change_str'] = '#38bdf8', f"<span style='color:#38bdf8; font-weight:700;'>▼ {cv:,} (-{cr}%)</span>"
        else:
            stock_info['change_color'], stock_info['change_str'] = '#94a3b8', f"<span style='color:#94a3b8; font-weight:700;'>- {cv:,} (0.00%)</span>"
        stock_info['ipo_drop'] = f"{((nv - ipo_price) / ipo_price) * 100:.1f}%"
        stock_info['peak_drop'] = f"{((nv - peak_price) / peak_price) * 100:.1f}%"
        mcap_eok, peak_mcap_eok, paik_eok = int((nv * total_shares) / 100000000), int((peak_price * total_shares) / 100000000), int((nv * paik_shares) / 100000000)
        stock_info['mcap_str'], stock_info['mcap_lost_str'], stock_info['paik_val_str'] = f"{mcap_eok:,}억 원", f"-{peak_mcap_eok - mcap_eok:,}억 원", f"{paik_eok:,}억 원"
        stock_info['from_52w_low'] = f"+{((nv - low_52w) / low_52w) * 100:.1f}%"
        stock_info['margin_safety'] = max(5, min(100, int(((nv - margin_call_price) / (ipo_price - margin_call_price)) * 100)))
        cb = int(datetime.now().timestamp())
        stock_info['chart_day'] = f"https://ssl.pstatic.net/imgfinance/chart/item/area/day/{ticker_code}.png?sidcode={cb}"
        stock_info['chart_c_day'] = f"https://ssl.pstatic.net/imgfinance/chart/item/candle/day/{ticker_code}.png?sidcode={cb}"
        stock_info['chart_c_week'] = f"https://ssl.pstatic.net/imgfinance/chart/item/candle/week/{ticker_code}.png?sidcode={cb}"
        stock_info['chart_c_month'] = f"https://ssl.pstatic.net/imgfinance/chart/item/candle/month/{ticker_code}.png?sidcode={cb}"
    except Exception:
        pass

    disclosures = []
    try:
        n_res = requests.get(f"https://finance.naver.com/item/news_notice.naver?code={ticker_code}&page=1", headers={**COMMON_HEADERS, 'Referer': f"https://finance.naver.com/item/news.naver?code={ticker_code}"}, timeout=3.8)
        n_soup = BeautifulSoup(decode_html(n_res), 'html.parser')
        for r in n_soup.select('table.type5 tr'):
            a_el = r.select_one('td.title a')
            if not a_el or not a_el.text.strip():
                continue
            href, tds = a_el.get('href', ''), r.select('td')
            disclosures.append({'title': a_el.text.strip(), 'link': ("https://finance.naver.com" + href) if href.startswith('/') else href, 'info': tds[1].text.strip() if len(tds) > 1 else '공시', 'date': tds[2].text.strip() if len(tds) > 2 else ''})
            if len(disclosures) >= 6:
                break
    except Exception:
        pass
    stock_info['disclosures'] = disclosures
    return stock_info


# --- 3-B. 🏛️ 모욕죄 폐지 국회 국민동의청원 LIVE 추적기 (V34) ---
PETITION_META = {
    "id": "5CFD0F1B56340A7DE064ECE7A7064E8B",
    "title": "모욕죄 폐지 및 표현의 자유 보장을 위한 「형법」 제311조 개정 촉구",
    "url": "https://petitions.assembly.go.kr/proceed/onGoingAll/5CFD0F1B56340A7DE064ECE7A7064E8B",
    "startDate": "2026-12-14",
    "endDate": "2027-01-13",
    "goal": 50000,
    "fallbackCount": 27343,
    "fallbackUpdated": "2026-12-27 13:28"
}

def fetch_petition_status():
    pid = PETITION_META["id"]
    base = {
        **PETITION_META,
        "count": PETITION_META["fallbackCount"],
        "live": False,
        "updatedAt": PETITION_META["fallbackUpdated"]
    }
    headers = {
        **COMMON_HEADERS,
        "Referer": PETITION_META["url"],
        "Accept": "application/json, text/html, */*"
    }
    # 1) 국회 국민동의청원 내부 JSON API 시도
    api_candidates = [
        f"https://petitions.assembly.go.kr/api/petits/{pid}",
        f"https://petitions.assembly.go.kr/api/petits/{pid}?petitId={pid}"
    ]
    for api_u in api_candidates:
        try:
            r = requests.get(api_u, headers=headers, timeout=2.4)
            if r.status_code == 200 and r.text.strip().startswith('{'):
                d = r.json()
                for key_path in ('agreCo', 'agreCnt', 'agreeCount', 'petitAgreCo'):
                    val = d.get(key_path) or (d.get('data', {}) or {}).get(key_path)
                    if val is not None and str(val).replace(',', '').isdigit():
                        cnt = int(str(val).replace(',', ''))
                        if cnt >= 100:
                            base["count"] = cnt
                            base["live"] = True
                            base["updatedAt"] = datetime.now(timezone(timedelta(hours=9))).strftime("%m/%d %H:%M")
                            return base
        except Exception:
            pass
    # 2) HTML 상세 페이지 파싱 백업
    try:
        r = requests.get(PETITION_META["url"], headers=headers, timeout=2.4)
        if r.status_code == 200:
            m = re.search(r'"agreCo"\s*:\s*"?(\d{3,6})"?', r.text) or re.search(r'동의자수[^0-9]{0,40}([\d,]{4,7})\s*명', r.text)
            if m:
                cnt = int(m.group(1).replace(',', ''))
                if cnt >= 100:
                    base["count"] = cnt
                    base["live"] = True
                    base["updatedAt"] = datetime.now(timezone(timedelta(hours=9))).strftime("%m/%d %H:%M")
                    return base
    except Exception:
        pass
    return base

# --- 4. 📺 V33 유튜브 수집 엔진 (전 채널 구독자·UULF 롱폼백업·누락방지 vid병합·영문날짜·LIVE) ---
YOUTUBE_CHANNELS = [
    {"key": "OZN", "name": "김재환의 오재나", "group": "CRITIC", "handle": "https://www.youtube.com/@studio_OZN", "id": "", "sample_vid": "dpln5c2j7Q4", "mode": "LONG_ONLY", "max_videos": 24, "owner_keywords": ["오재나", "studio_OZN"], "fallback": [{"vid": "dpln5c2j7Q4", "title": "백종원이 예산경찰서에 고소한 32개 댓글을 공개합니다", "date": "2026-12-04", "views": "500,000회", "is_short": False}]},
    {"key": "MRSTORY", "name": "Mr. Story (더본 실물리뷰)", "group": "CRITIC", "handle": "https://www.youtube.com/watch?v=VxPzx3w7q_0", "id": "", "sample_vid": "VxPzx3w7q_0", "mode": "ALL_LATEST", "max_videos": 16, "owner_keywords": ["Mr. Story"], "fallback": [
        {"vid": "VxPzx3w7q_0", "title": "백종원의 더본코리아 신상 홍콩반점 고기짬뽕 밀키트 충격 후기 Part 1", "date": "2026-11-22", "views": "28,100회", "is_short": False},
        {"vid": "sFWZrw0HAGA", "title": "아직도 나오는 CU편의점 백종원 도시락을 보며... (백종원의 스페셜 한판)", "date": "2026-11-16", "views": "51,784회", "is_short": False}
    ]},
    {"key": "TAMKO", "name": "탐코 : 탐욕의 코리아", "group": "CRITIC", "handle": "https://www.youtube.com/@tamkorea", "id": "", "sample_vid": "fGdYNdZJYq8", "mode": "LONG_ONLY", "max_videos": 16, "reject_older_than_months": 18, "owner_keywords": ["탐코", "탐욕의 코리아"], "fallback": [
        {"vid": "fGdYNdZJYq8", "title": "저작권 신고로 백종원 비판 영상이 또 날라갔네요", "date": "2026-12-13", "views": "9,285회", "is_short": False},
        {"vid": "LbNF4wQJ9sk", "title": "숫자가 가리키는 백종원의 종말", "date": "2026-11-03", "views": "19,201회", "is_short": False}
    ]},
    {"key": "SILLOK", "name": "조선연예실록", "group": "CRITIC", "handle": "https://www.youtube.com/@tvsillok", "id": "", "sample_vid": "k5djjpipVbE", "mode": "LONG_ONLY", "max_videos": 16, "owner_keywords": ["조선연예실록", "tvsillok"], "fallback": [{"vid": "k5djjpipVbE", "title": "믿었던 빽다방마저 배신하려나?", "date": "2026-11-16", "views": "71,970회", "is_short": False}]},
    {"key": "PAIK", "name": "백종원 본채널", "group": "OFFICIAL", "handle": "https://www.youtube.com/@paik_jongwon", "id": "UCyn-K7rZLXjGl7VXGweIlcA", "sample_vid": "HYoWo_YLJgU", "mode": "LONG_ONLY", "max_videos": 24, "owner_keywords": ["백종원", "PAIK JONG WON"], "fallback": [{"vid": "HYoWo_YLJgU", "title": "미국에서 피자를 팔아봤는데 일이 커졌습니다", "date": "2026-12-03", "views": "119,004회", "is_short": False}]},
    {"key": "MRPAIK", "name": "Mr. Paik (미국채널)", "group": "OFFICIAL", "handle": "https://www.youtube.com/@mr.paik_us_official", "id": "", "sample_vid": "IMKlMFCdT5M", "mode": "ALL_LATEST", "max_videos": 16, "owner_keywords": ["Mr. Paik", "Mr.Paik_US_Official"], "fallback": [{"vid": "IMKlMFCdT5M", "title": "[Shorts] Chapaguri with Steak! Ultimate Korean Ramen", "date": "2026-11-18", "views": "1,400회", "is_short": True}]},
    {"key": "TBK", "name": "TBK (글로벌소스)", "group": "OFFICIAL", "handle": "https://www.youtube.com/@TBK_theborn", "id": "UCbgdcVitzVvWdngVx3OYTmA", "sample_vid": "joHpz7hNmEM", "mode": "ALL_LATEST", "max_videos": 16, "owner_keywords": ["TBK"], "fallback": [{"vid": "joHpz7hNmEM", "title": "미국에서도 그 맛 그대로, K-부대찌개 초간단 레시피", "date": "2026-06-25", "views": "14,363회", "is_short": False}]},
    {"key": "TASTY", "name": "더본 테이스티", "group": "OFFICIAL", "handle": "https://www.youtube.com/@theborn_tasty", "id": "", "sample_vid": "gazC1wTYt3k", "mode": "ALL_LATEST", "max_videos": 16, "owner_keywords": ["더본 테이스티", "더본테이스티", "theborn_tasty"], "fallback": [{"vid": "gazC1wTYt3k", "title": "침샘 폭발 주의! 대구의 맛, 막창짬뽕 화보 영상 🎬", "date": "2026-10-20", "views": "111,825회", "is_short": False}]},
    {"key": "NOW", "name": "더본 NOW", "group": "OFFICIAL", "handle": "https://www.youtube.com/@theborn_now", "id": "", "sample_vid": "nY3ibLP2xbo", "mode": "ALL_LATEST", "max_videos": 16, "owner_keywords": ["더본NOW", "더본 NOW", "theborn_now"], "fallback": [{"vid": "nY3ibLP2xbo", "title": "바비큐부터 아이스크림까지 무료?!🔥 창녕 산토끼밥상의 특별한 여름", "date": "2026-10-05", "views": "650회", "is_short": False}]}
]

INNERTUBE_CONTEXT = {"client": {"hl": "ko", "gl": "KR", "clientName": "WEB", "clientVersion": "2.20251020.01.00"}}

def format_subs_ko(num):
    n = int(num or 0)
    if n <= 0:
        return ''
    if n >= 100000000:
        return f"{n / 100000000:.2f}".rstrip('0').rstrip('.') + '억명'
    if n >= 10000:
        return f"{n / 10000:.2f}".rstrip('0').rstrip('.') + '만명'
    if n >= 1000:
        return f"{n / 1000:.2f}".rstrip('0').rstrip('.') + '천명'
    return f"{n:,}명"

def format_view_text(v_str):
    raw = str(v_str or '').strip()
    if not raw or raw == '집계중':
        return '집계중'
    if '시청 중' in raw or 'watching' in raw.lower():
        cnt = parse_view_count_int(raw)
        return f"{cnt:,}명 시청중" if cnt > 0 else '실시간 방송중'
    s = re.sub(r'(조회수|views?)', '', raw, flags=re.IGNORECASE).strip()
    if not s:
        return '집계중'
    if re.search(r'[KMB]$', s, re.IGNORECASE):
        cnt = parse_view_count_int(s)
        return format_subs_ko(cnt).replace('명', '회') if cnt > 0 else s
    if s.isdigit():
        return f"{int(s):,}회"
    return s if s.endswith(('회', '중')) else s + '회'

def parse_view_count_int(v_str):
    if isinstance(v_str, (int, float)):
        return int(v_str)
    s = str(v_str or '')
    s = re.sub(r'(조회수|구독자|동영상|회|명|개|views?|subscribers?|videos?|watching|now|,)', '', s, flags=re.IGNORECASE).strip()
    m = re.search(r'(\d+(?:\.\d+)?)\s*(억|만|천|B|M|K)?', s, flags=re.IGNORECASE)
    if not m:
        digits = re.sub(r'\D+', '', s)
        return int(digits) if digits else 0
    unit = (m.group(2) or '').upper()
    mult = {'억': 100000000, '만': 10000, '천': 1000, 'K': 1000, 'M': 1000000, 'B': 1000000000}.get(unit, 1)
    try:
        return int(round(float(m.group(1)) * mult))
    except Exception:
        return 0

def duration_to_seconds(dur_str):
    parts = [p for p in str(dur_str or '').strip().split(':') if p.isdigit()]
    if not parts:
        return 0
    sec = 0
    for p in parts:
        sec = sec * 60 + int(p)
    return sec

def format_minutes_to_ko_date(diff_min):
    if diff_min <= 0:
        return "🔴 LIVE"
    if diff_min < 60:
        return f"{max(1, diff_min)}분 전"
    h = diff_min // 60
    if h < 24:
        return f"{h}시간 전"
    d = h // 24
    if d < 7:
        return f"{d}일 전"
    if d < 30:
        return f"{d // 7}주 전"
    if d < 365:
        return f"{d // 30}개월 전"
    return f"{d // 365}년 전"

def parse_ko_age_to_minutes(date_str):
    if not date_str:
        return 999999
    s = str(date_str).strip()
    if s.startswith('🔴') or '실시간' in s or s.upper() == 'LIVE':
        return 0
    if s.lower() in ('방금', '방금 전', '오늘', '최신', 'just now', 'today'):
        return 5
    m = re.search(r'(\d+)\s*(초|분|시간|일|주|개월|달|년)', s)
    if m:
        mult = {'초': 0.02, '분': 1, '시간': 60, '일': 1440, '주': 10080, '개월': 43200, '달': 43200, '년': 525600}.get(m.group(2), 1440)
        return max(1, int(int(m.group(1)) * mult))
    m_en = re.search(r'(\d+)\s*(second|sec|minute|min|hour|hr|day|week|wk|month|mo|year|yr)s?\s*ago', s, re.IGNORECASE)
    if m_en:
        u = m_en.group(2).lower()
        if u.startswith('sec'):
            mult = 0.02
        elif u.startswith('min'):
            mult = 1
        elif u.startswith(('hour', 'hr')):
            mult = 60
        elif u.startswith('day'):
            mult = 1440
        elif u.startswith(('week', 'wk')):
            mult = 10080
        elif u.startswith('mo'):
            mult = 43200
        else:
            mult = 525600
        return max(1, int(int(m_en.group(1)) * mult))
    m_iso = re.match(r'(\d{4})-(\d{2})-(\d{2})', s)
    if m_iso:
        try:
            dt = datetime(int(m_iso.group(1)), int(m_iso.group(2)), int(m_iso.group(3)), tzinfo=timezone(timedelta(hours=9)))
            return max(1, int((datetime.now(timezone(timedelta(hours=9))) - dt).total_seconds() // 60))
        except Exception:
            pass
    return 999999

def extract_channel_header_stats(browse_json):
    subs_text, subs_num, video_count_text = '', 0, ''
    header = browse_json.get('header') if isinstance(browse_json, dict) else None
    if not header:
        return subs_text, subs_num, video_count_text

    texts = []
    def walk_txt(obj):
        if isinstance(obj, dict):
            if isinstance(obj.get('simpleText'), str):
                texts.append(obj['simpleText'])
            if isinstance(obj.get('content'), str):
                texts.append(obj['content'])
            if isinstance(obj.get('runs'), list):
                joined = "".join(r.get('text', '') for r in obj['runs'] if isinstance(r, dict))
                if joined:
                    texts.append(joined)
            for v in obj.values():
                if isinstance(v, (dict, list)):
                    walk_txt(v)
        elif isinstance(obj, list):
            for it in obj:
                if isinstance(it, (dict, list)):
                    walk_txt(it)

    walk_txt(header)
    for t in texts:
        s = re.sub(r'\s+', ' ', t).strip()
        if not s or len(s) > 48:
            continue
        if not subs_num:
            mk = re.search(r'구독자\s*([\d,]+(?:\.\d+)?\s*[억만천]?명?)', s)
            me = re.search(r'([\d,]+(?:\.\d+)?\s*[KMBkmb]?)\s*subscribers?', s, re.IGNORECASE)
            if mk:
                raw_s = mk.group(1).strip()
                subs_num = parse_view_count_int(raw_s)
                subs_text = raw_s if raw_s.endswith('명') else (format_subs_ko(subs_num) or raw_s)
            elif me:
                subs_num = parse_view_count_int(me.group(1))
                subs_text = format_subs_ko(subs_num) or me.group(1)
        if not video_count_text:
            vk = re.search(r'동영상\s*([\d,]+(?:\.\d+)?\s*[억만천]?개)', s)
            ve = re.search(r'([\d,]+(?:\.\d+)?\s*[KMBkmb]?)\s*videos?', s, re.IGNORECASE)
            if vk:
                video_count_text = vk.group(1).strip()
            elif ve:
                vc_n = parse_view_count_int(ve.group(1))
                video_count_text = f"{vc_n:,}개" if vc_n > 0 else ve.group(1)
    return subs_text, subs_num, video_count_text

def fetch_channel_subs_html_fallback(cid):
    try:
        res = requests.get(f"https://www.youtube.com/channel/{cid}", headers=COMMON_HEADERS, timeout=2.8)
        if res.status_code != 200:
            return '', 0, ''
        txt = res.text
        subs_text, subs_num, video_count_text = '', 0, ''
        mk = re.search(r'구독자\s*([\d,]+(?:\.\d+)?\s*[억만천]?명)', txt)
        me = re.search(r'"([\d,]+(?:\.\d+)?\s*[KMBkmb]?)\s*subscribers?"', txt, re.IGNORECASE)
        if mk:
            subs_text = mk.group(1).strip()
            subs_num = parse_view_count_int(subs_text)
        elif me:
            subs_num = parse_view_count_int(me.group(1))
            subs_text = format_subs_ko(subs_num)
        vk = re.search(r'동영상\s*([\d,]+(?:\.\d+)?\s*[억만천]?개)', txt)
        if vk:
            video_count_text = vk.group(1).strip()
        return subs_text, subs_num, video_count_text
    except Exception:
        return '', 0, ''

# V33: vid 기준 병합(시리즈 앞제목 오삭제 차단) + 롱폼 최소 보존 + 저빈도 채널 보호
def deduplicate_and_sort_videos(videos, max_count=8, reject_older_than_months=36, min_long_keep=0):
    by_vid = {}
    for raw in videos:
        v = dict(raw)
        vid = (v.get('vid') or v.get('link', '').split('v=')[-1].split('&')[0].split('/')[-1]).strip()
        title_clean = re.sub(r'^(\[Shorts\]|\[본영상\])\s*', '', str(v.get('title', '')), flags=re.IGNORECASE).strip()
        if not vid or len(vid) < 8 or not title_clean:
            continue
        is_live_now = bool(v.get('is_live_now'))
        age_min = 0 if is_live_now else int(v.get('_age_min') if v.get('_age_min') is not None else parse_ko_age_to_minutes(v.get('date', '')))
        views_num = int(v.get('views_num') or parse_view_count_int(v.get('views', '')))
        dur = str(v.get('duration', '') or '').strip()
        force_long = bool(v.get('_force_long')) or (duration_to_seconds(dur) > 185)
        is_short = False if (force_long or is_live_now) else bool(v.get('is_short'))
        date_str = '🔴 LIVE' if is_live_now else (str(v.get('date', '') or '').strip() or (format_minutes_to_ko_date(age_min) if age_min < 999999 else '최신'))
        if not is_live_now and re.search(r'\bago\b', date_str, re.IGNORECASE) and age_min < 999999:
            date_str = format_minutes_to_ko_date(age_min)

        cand = {
            'vid': vid,
            '_raw_title': title_clean,
            'link': f"https://www.youtube.com/watch?v={vid}",
            'thumb': f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg",
            'date': date_str,
            'views': format_view_text(v.get('views', '') or views_num),
            'views_num': views_num,
            'duration': dur,
            'is_short': is_short,
            'is_live_now': is_live_now,
            '_force_long': force_long,
            '_exact_ts': bool(v.get('_exact_ts')),
            '_age_min': age_min
        }

        if vid not in by_vid:
            by_vid[vid] = cand
        else:
            ex = by_vid[vid]
            if len(cand['_raw_title']) > len(ex['_raw_title']):
                ex['_raw_title'] = cand['_raw_title']
            if cand['views_num'] > ex['views_num'] or (ex['views'] == '집계중' and cand['views'] != '집계중'):
                ex['views_num'] = max(ex['views_num'], cand['views_num'])
                ex['views'] = cand['views']
            if cand['duration'] and not ex['duration']:
                ex['duration'] = cand['duration']
            if cand['is_live_now']:
                ex['is_live_now'] = True
                ex['is_short'] = False
                ex['date'] = '🔴 LIVE'
                ex['_age_min'] = 0
                if '시청중' in cand['views']:
                    ex['views'] = cand['views']
            else:
                if cand['_exact_ts'] and not ex['_exact_ts'] and cand['_age_min'] < 999999:
                    ex['_exact_ts'] = True
                    ex['_age_min'] = cand['_age_min']
                    ex['date'] = cand['date']
                elif ex['_exact_ts'] == cand['_exact_ts'] and cand['_age_min'] < ex['_age_min']:
                    ex['_age_min'] = cand['_age_min']
                    ex['date'] = cand['date']
                if cand['_force_long'] or ex['_force_long']:
                    ex['_force_long'] = True
                    ex['is_short'] = False
                elif cand['is_short']:
                    ex['is_short'] = True

    merged = []
    for v in by_vid.values():
        rt = v.pop('_raw_title')
        v.pop('_force_long', None)
        v.pop('_exact_ts', None)
        v['title'] = f"[Shorts] {rt}" if v['is_short'] else rt
        merged.append(v)

    merged.sort(key=lambda x: (0 if x.get('is_live_now') else 1, x['_age_min']))
    max_age_min = reject_older_than_months * 43200
    fresh = [v for v in merged if v['_age_min'] <= max_age_min or v['_age_min'] == 999999]
    base = fresh if len(fresh) >= min(4, len(merged)) else merged

    if min_long_keep > 0 and len(base) > max_count:
        picked = list(base[:max_count])
        picked_ids = {v['vid'] for v in picked}
        long_in_picked = sum(1 for v in picked if not v.get('is_short'))
        extra_longs = [v for v in base[max_count:] if not v.get('is_short') and v['vid'] not in picked_ids]
        need = max(0, min_long_keep - long_in_picked)
        for lg in extra_longs[:need]:
            for ri in range(len(picked) - 1, -1, -1):
                if picked[ri].get('is_short'):
                    picked[ri] = lg
                    break
        picked.sort(key=lambda x: (0 if x.get('is_live_now') else 1, x['_age_min']))
        return picked[:max_count]

    return base[:max_count]

def _owner_matches(title_str, owner_keywords):
    if not owner_keywords or not title_str:
        return True
    tl = str(title_str).lower()
    return any(str(k).lower() in tl for k in owner_keywords if k)

def _extract_cid_and_title_from_handle_html(handle_url):
    try:
        base_u = handle_url.rstrip('/')
        target_u = base_u if base_u.endswith('/videos') else (base_u + '/videos')
        hdrs = {**COMMON_HEADERS, 'Cookie': 'CONSENT=YES+cb; SOCS=CAI'}
        res = requests.get(target_u, headers=hdrs, timeout=3.4)
        if res.status_code != 200:
            return '', ''
        txt = res.text
        m_cid = (
            re.search(r'"channelMetadataRenderer"\s*:\s*\{[^}]*?"externalId"\s*:\s*"(UC[A-Za-z0-9_-]{20,26})"', txt)
            or re.search(r'"externalId"\s*:\s*"(UC[A-Za-z0-9_-]{20,26})"', txt)
            or re.search(r'<link[^>]+rel="canonical"[^>]+href="https://www\.youtube\.com/channel/(UC[A-Za-z0-9_-]{20,26})"', txt)
        )
        m_title = (
            re.search(r'"channelMetadataRenderer"\s*:\s*\{\s*"title"\s*:\s*"([^"]+)"', txt)
            or re.search(r'<meta\s+property="og:title"\s+content="([^"]+)"', txt)
        )
        cid = m_cid.group(1) if m_cid else ''
        title = html_lib.unescape(m_title.group(1)) if m_title else ''
        return cid, title
    except Exception:
        return '', ''

def _search_channel_id_by_keywords(ch):
    kws = ch.get('owner_keywords') or []
    q = " ".join(kws[:2]) if kws else ch.get('name', '')
    if not q:
        return ''
    try:
        res = requests.post(
            "https://www.youtube.com/youtubei/v1/search?prettyPrint=false",
            json={"context": INNERTUBE_CONTEXT, "query": q, "params": "EgIQAg%3D%3D"},
            headers=COMMON_HEADERS,
            timeout=3.4
        )
        if res.status_code != 200:
            return ''
        found = []
        def walk_ch(obj):
            if isinstance(obj, dict):
                if 'channelRenderer' in obj:
                    cr = obj['channelRenderer']
                    cid = cr.get('channelId', '')
                    t_el = cr.get('title', {})
                    t_str = t_el.get('simpleText', '') or "".join(r.get('text', '') for r in t_el.get('runs', []))
                    c_url = cr.get('navigationEndpoint', {}).get('commandMetadata', {}).get('webCommandMetadata', {}).get('url', '')
                    if cid.startswith('UC'):
                        found.append((cid, t_str, c_url))
                    return
                for v in obj.values():
                    walk_ch(v)
            elif isinstance(obj, list):
                for it in obj:
                    walk_ch(it)
        walk_ch(res.json())
        handle_slug = ch.get('handle', '').split('/@')[-1].split('/')[0].lower() if '/@' in ch.get('handle', '') else ''
        for cid, t_str, c_url in found:
            if (handle_slug and ('@' + handle_slug) in c_url.lower()) or _owner_matches(t_str, kws):
                return cid
    except Exception:
        pass
    return ''

def resolve_exact_channel_id(ch):
    if ch.get('id') and ch['id'].startswith('UC'):
        return ch['id']
    kws = ch.get('owner_keywords') or []
    handle = ch.get('handle', '')

    # 1단계: /@handle/videos 직접 HTML 파싱 + 채널명 교차검증 (TAMKO 등 오매칭 방지)
    if '/@' in handle or '/channel/' in handle:
        h_cid, h_title = _extract_cid_and_title_from_handle_html(handle)
        if h_cid.startswith('UC') and (not h_title or _owner_matches(h_title, kws)):
            ch['id'] = h_cid
            return h_cid
        try:
            clean_h = handle.rstrip('/')
            for try_u in (clean_h + '/videos', clean_h):
                res = requests.post("https://www.youtube.com/youtubei/v1/navigation/resolve_url?prettyPrint=false", json={"context": INNERTUBE_CONTEXT, "url": try_u}, headers=COMMON_HEADERS, timeout=3.2)
                if res.status_code == 200:
                    cid = res.json().get('endpoint', {}).get('browseEndpoint', {}).get('browseId', '')
                    if cid.startswith('UC'):
                        # 다른 채널로 잘못 풀렸는지 제목 교차확인
                        if not h_cid or cid != h_cid or _owner_matches(h_title, kws):
                            ch['id'] = cid
                            return cid
        except Exception:
            pass

    # 2단계: sample_vid 기반 oEmbed / player 역추적 (소유자명 검증)
    sv = ch.get('sample_vid', '')
    if sv:
        try:
            oe = requests.get(f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={sv}&format=json", headers=COMMON_HEADERS, timeout=3.0)
            if oe.status_code == 200:
                oj = oe.json()
                au = oj.get('author_url', '')
                aname = oj.get('author_name', '')
                if au and _owner_matches(aname, kws):
                    ch['handle'] = au
                    h_cid, _ = _extract_cid_and_title_from_handle_html(au)
                    if h_cid.startswith('UC'):
                        ch['id'] = h_cid
                        return h_cid
                    res = requests.post("https://www.youtube.com/youtubei/v1/navigation/resolve_url?prettyPrint=false", json={"context": INNERTUBE_CONTEXT, "url": au}, headers=COMMON_HEADERS, timeout=3.0)
                    if res.status_code == 200:
                        cid = res.json().get('endpoint', {}).get('browseEndpoint', {}).get('browseId', '')
                        if cid.startswith('UC'):
                            ch['id'] = cid
                            return cid
        except Exception:
            pass
        try:
            pr = requests.post("https://www.youtube.com/youtubei/v1/player?prettyPrint=false", json={"context": INNERTUBE_CONTEXT, "videoId": sv}, headers=COMMON_HEADERS, timeout=3.0)
            if pr.status_code == 200:
                vd = pr.json().get('videoDetails', {})
                cid = vd.get('channelId', '')
                author = vd.get('author', '')
                if cid.startswith('UC') and _owner_matches(author, kws):
                    ch['id'] = cid
                    if 'watch?v=' in ch.get('handle', ''):
                        ch['handle'] = f"https://www.youtube.com/channel/{cid}"
                    return cid
        except Exception:
            pass

    # 3단계: InnerTube 채널 직접 검색 자가복구
    s_cid = _search_channel_id_by_keywords(ch)
    if s_cid.startswith('UC'):
        ch['id'] = s_cid
        return s_cid
    return ""

def fetch_channel_rss_videos(cid, playlist_id=None, force_long=False):
    if not playlist_id and (not cid or not cid.startswith('UC')):
        return []
    feed_url = f"https://www.youtube.com/feeds/videos.xml?playlist_id={playlist_id}" if playlist_id else f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}"
    out = []
    try:
        res = requests.get(feed_url, headers=COMMON_HEADERS, timeout=3.4)
        if res.status_code != 200:
            return []
        feed = feedparser.parse(res.content)
        now_utc = datetime.now(timezone.utc)
        for entry in feed.entries[:15]:
            vid = getattr(entry, 'yt_videoid', '').strip()
            title = getattr(entry, 'title', '').strip()
            if not vid or not title:
                continue
            link = getattr(entry, 'link', f"https://www.youtube.com/watch?v={vid}")
            is_short = False if force_long else ('/shorts/' in link)
            age_min, date_str, exact_ts = 60, "최신", False
            if getattr(entry, 'published', ''):
                try:
                    dt = datetime.fromisoformat(entry.published.replace('Z', '+00:00'))
                    age_min = max(1, int((now_utc - dt).total_seconds() // 60))
                    date_str = format_minutes_to_ko_date(age_min)
                    exact_ts = True
                except Exception:
                    pass
            ms = getattr(entry, 'media_statistics', None)
            views_num = int(ms['views']) if isinstance(ms, dict) and str(ms.get('views', '')).isdigit() else 0
            out.append({
                'vid': vid, 'title': title,
                'link': f"https://www.youtube.com/watch?v={vid}",
                'thumb': f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg",
                'date': date_str, 'views': format_view_text(views_num) if views_num else '집계중',
                'views_num': views_num, 'duration': '', 'is_short': is_short,
                'is_live_now': False, '_force_long': force_long, '_exact_ts': exact_ts, '_age_min': age_min
            })
    except Exception:
        pass
    return out

def extract_videos_from_innertube(data_node, max_scan=36, owner_keywords=None, target_cid=None, force_long_only=True):
    videos, seen_vids = [], set()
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
                    if 'upcomingEventData' in vr:
                        return
                    nav = vr.get('navigationEndpoint', {})
                    nav_url = nav.get('commandMetadata', {}).get('webCommandMetadata', {}).get('url', '')
                    is_short = ('/shorts/' in nav_url) or ('reelWatchEndpoint' in nav)
                    if is_short and force_long_only:
                        return
                    if owner_keywords or target_cid:
                        runs = vr.get('ownerText', {}).get('runs', []) or vr.get('longBylineText', {}).get('runs', []) or vr.get('shortBylineText', {}).get('runs', [])
                        oname = "".join(r.get('text', '') for r in runs)
                        oid = runs[0].get('navigationEndpoint', {}).get('browseEndpoint', {}).get('browseId', '') if runs else ""
                        if (oname or oid) and not ((target_cid and oid == target_cid) or (owner_keywords and any(k.lower() in oname.lower() for k in owner_keywords))):
                            return
                    t_runs = vr.get('title', {}).get('runs', [])
                    title = "".join(r.get('text', '') for r in t_runs) if t_runs else vr.get('title', {}).get('simpleText', '')
                    pub = (vr.get('publishedTimeText', {}).get('simpleText', '') or "".join(r.get('text', '') for r in vr.get('publishedTimeText', {}).get('runs', [])))
                    pub = re.sub(r'^(스트리밍 시간:|최초 공개:|Streamed|Premiered)\s*', '', pub, flags=re.IGNORECASE).strip()
                    v_raw = vr.get('viewCountText', {}).get('simpleText', '') or "".join(r.get('text', '') for r in vr.get('viewCountText', {}).get('runs', []))
                    dur = vr.get('lengthText', {}).get('simpleText', '') or "".join(r.get('text', '') for r in vr.get('lengthText', {}).get('runs', []))
                    badges = vr.get('badges', []) or []
                    is_live_now = ('시청 중' in v_raw) or ('watching' in v_raw.lower()) or any(b.get('metadataBadgeRenderer', {}).get('style') == 'BADGE_STYLE_TYPE_LIVE_NOW' for b in badges if isinstance(b, dict))
                    if not title or ('예정' in pub and not is_live_now):
                        return
                    if not pub and not is_live_now:
                        return
                    seen_vids.add(vid)
                    v_fmt = format_view_text(v_raw)
                    videos.append({
                        'vid': vid, 'title': title,
                        'link': f"https://www.youtube.com/watch?v={vid}",
                        'thumb': f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg",
                        'date': '🔴 LIVE' if is_live_now else pub,
                        'views': v_fmt, 'views_num': parse_view_count_int(v_raw),
                        'duration': '' if is_live_now else dur.strip(),
                        'is_short': False if (force_long_only or is_live_now) else is_short,
                        'is_live_now': is_live_now,
                        '_force_long': bool(force_long_only and not is_short),
                        '_exact_ts': False,
                        '_age_min': 0 if is_live_now else parse_ko_age_to_minutes(pub)
                    })
                return
            if not force_long_only and 'shortsLockupViewModel' in obj:
                sl = obj['shortsLockupViewModel']
                vid = sl.get('onTap', {}).get('innertubeCommand', {}).get('reelWatchEndpoint', {}).get('videoId', '')
                om = sl.get('overlayMetadata', {})
                title = om.get('primaryText', {}).get('content', '').strip()
                v_raw = om.get('secondaryText', {}).get('content', '').strip()
                if vid and title and vid not in seen_vids:
                    seen_vids.add(vid)
                    videos.append({
                        'vid': vid, 'title': title,
                        'link': f"https://www.youtube.com/watch?v={vid}",
                        'thumb': f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg",
                        'date': '쇼츠', 'views': format_view_text(v_raw),
                        'views_num': parse_view_count_int(v_raw),
                        'duration': '', 'is_short': True, 'is_live_now': False,
                        '_force_long': False, '_exact_ts': False, '_age_min': 50000
                    })
                return
            for v in obj.values():
                walk(v)
        elif isinstance(obj, list):
            for it in obj:
                walk(it)
    walk(data_node)
    return videos

def fetch_single_channel(ch):
    cid = resolve_exact_channel_id(ch)
    mode, max_vids = ch.get('mode', 'LONG_ONLY'), int(ch.get('max_videos', 8))
    rss_all, rss_long, tab_long_vids, is_live = [], [], [], False
    subs_text, subs_num, video_count_text = '', 0, ''
    b_url = "https://www.youtube.com/youtubei/v1/browse?prettyPrint=false"

    if cid.startswith('UC'):
        rss_all = fetch_channel_rss_videos(cid)
        if rss_all:
            is_live = True
        try:
            res = requests.post(b_url, json={"context": INNERTUBE_CONTEXT, "browseId": cid, "params": "EgZ2aWRlb3M="}, headers=COMMON_HEADERS, timeout=3.8)
            if res.status_code == 200:
                b_json = res.json()
                subs_text, subs_num, video_count_text = extract_channel_header_stats(b_json)
                tabs = b_json.get('contents', {}).get('twoColumnBrowseResultsRenderer', {}).get('tabs', [])
                v_content, v_params = None, None
                for t in tabs:
                    tr = t.get('tabRenderer', {})
                    if tr.get('title', '') in ('동영상', 'Videos') or tr.get('endpoint', {}).get('commandMetadata', {}).get('webCommandMetadata', {}).get('url', '').endswith('/videos'):
                        v_content = tr.get('content')
                        v_params = tr.get('endpoint', {}).get('browseEndpoint', {}).get('params')
                        break
                scan_limit = max(28, max_vids + 14)
                if v_content:
                    tab_long_vids = extract_videos_from_innertube(v_content, scan_limit, force_long_only=True)
                elif v_params:
                    res2 = requests.post(b_url, json={"context": INNERTUBE_CONTEXT, "browseId": cid, "params": v_params}, headers=COMMON_HEADERS, timeout=3.5)
                    if res2.status_code == 200:
                        b2_json = res2.json()
                        if not subs_num:
                            subs_text, subs_num, video_count_text = extract_channel_header_stats(b2_json)
                        for t2 in b2_json.get('contents', {}).get('twoColumnBrowseResultsRenderer', {}).get('tabs', []):
                            if t2.get('tabRenderer', {}).get('content'):
                                tab_long_vids.extend(extract_videos_from_innertube(t2['tabRenderer']['content'], scan_limit, force_long_only=True))
                if tab_long_vids:
                    is_live = True
        except Exception:
            pass

        # /videos 탭 롱폼이 적게 잡히면 YouTube UULF(롱폼 전용) RSS로 2차 보강
        if len(tab_long_vids) < 4:
            rss_long = fetch_channel_rss_videos(cid, playlist_id="UULF" + cid[2:], force_long=True)
            if rss_long:
                is_live = True

        # 헤더에서 구독자 수 못 잡혔을 때만 HTML 백업
        if not subs_num:
            fb_st, fb_sn, fb_vc = fetch_channel_subs_html_fallback(cid)
            if fb_sn:
                subs_text, subs_num = fb_st, fb_sn
            if fb_vc and not video_count_text:
                video_count_text = fb_vc

    pool = (rss_all + rss_long + tab_long_vids) if mode == 'ALL_LATEST' else ([v for v in rss_all if not v.get('is_short')] + rss_long + tab_long_vids)
    min_long_keep = min(6, max_vids) if mode == 'ALL_LATEST' else 0
    rej_m = int(ch.get('reject_older_than_months', 36))
    vids = deduplicate_and_sort_videos(pool, max_count=max_vids, reject_older_than_months=rej_m, min_long_keep=min_long_keep)

    if len(vids) < 2:
        for fb in ch.get('fallback', []):
            age_m = parse_ko_age_to_minutes(fb['date'])
            pool.append({
                'vid': fb['vid'], 'title': fb['title'],
                'link': f"https://www.youtube.com/watch?v={fb['vid']}",
                'thumb': f"https://i.ytimg.com/vi/{fb['vid']}/mqdefault.jpg",
                'date': format_minutes_to_ko_date(age_m), 'views': fb['views'],
                'views_num': parse_view_count_int(fb['views']), 'duration': '',
                'is_short': fb.get('is_short', False), 'is_live_now': False,
                '_force_long': not fb.get('is_short', False), '_exact_ts': False, '_age_min': age_m
            })
        vids = deduplicate_and_sort_videos(pool, max_count=max_vids, reject_older_than_months=rej_m, min_long_keep=min_long_keep)

    return {
        'key': ch['key'], 'name': ch['name'], 'group': ch['group'], 'id': cid,
        'handle': ch['handle'], 'videos': vids[:max_vids], 'is_live': is_live,
        'mode': mode, 'max_videos': max_vids,
        'subs_text': subs_text, 'subs_num': subs_num, 'video_count_text': video_count_text
    }

def fetch_ryd_stats(vid):
    try:
        res = requests.get(f"https://returnyoutubedislikeapi.com/votes?videoId={vid}", headers={'User-Agent': COMMON_HEADERS['User-Agent'], 'Accept': 'application/json'}, timeout=2.0)
        if res.status_code == 200:
            d = res.json()
            return vid, {'ok': True, 'likes': int(d.get('likes') or 0), 'dislikes': int(d.get('dislikes') or 0), 'rawLikes': int(d.get('rawLikes') or 0), 'rawDislikes': int(d.get('rawDislikes') or 0), 'rating': round(float(d.get('rating') or 0), 2), 'viewCount': int(d.get('viewCount') or 0)}
    except Exception:
        pass
    return vid, {'ok': False, 'likes': 0, 'dislikes': 0, 'rawLikes': 0, 'rawDislikes': 0, 'rating': 0, 'viewCount': 0}

def fetch_single_video_comment_count(vid):
    try:
        res = requests.post("https://www.youtube.com/youtubei/v1/next?prettyPrint=false", json={"context": INNERTUBE_CONTEXT, "videoId": vid}, headers=COMMON_HEADERS, timeout=3.0)
        if res.status_code != 200:
            return vid, {'ok': False, 'comments': 0, 'raw': ''}
        data = res.json()
        found_raw, disabled = "", False
        def walk(obj):
            nonlocal found_raw, disabled
            if found_raw:
                return
            if isinstance(obj, dict):
                if 'commentsEntryPointHeaderRenderer' in obj:
                    cc = obj['commentsEntryPointHeaderRenderer'].get('commentCount', {})
                    txt = cc.get('simpleText', '') or "".join(r.get('text', '') for r in cc.get('runs', []))
                    if txt:
                        found_raw = txt.strip()
                        return
                if 'engagementPanelSectionListRenderer' in obj:
                    ep = obj['engagementPanelSectionListRenderer']
                    if ep.get('panelIdentifier') == 'engagement-panel-comments-section' or ep.get('targetId') == 'engagement-panel-comments-section':
                        ci = ep.get('header', {}).get('engagementPanelTitleHeaderRenderer', {}).get('contextualInfo', {})
                        txt = ci.get('simpleText', '') or "".join(r.get('text', '') for r in ci.get('runs', []))
                        if txt:
                            found_raw = txt.strip()
                            return
                if 'messageRenderer' in obj:
                    mr = obj['messageRenderer'].get('text', {})
                    mt = mr.get('simpleText', '') or "".join(r.get('text', '') for r in mr.get('runs', []))
                    if '사용 중지' in mt or 'turned off' in mt.lower():
                        disabled = True
                for v in obj.values():
                    walk(v)
            elif isinstance(obj, list):
                for it in obj:
                    walk(it)
        walk(data)
        if found_raw:
            return vid, {'ok': True, 'comments': parse_view_count_int(found_raw), 'raw': found_raw, 'disabled': False}
        if disabled:
            return vid, {'ok': True, 'comments': 0, 'raw': '댓글중지', 'disabled': True}
    except Exception:
        pass
    return vid, {'ok': False, 'comments': 0, 'raw': '', 'disabled': False}

def fetch_youtube_hot_search():
    videos, seen_vids = [], set()
    try:
        res = requests.post("https://www.youtube.com/youtubei/v1/search?prettyPrint=false", json={"context": INNERTUBE_CONTEXT, "query": "백종원 더본코리아 푸드트럭 흑백요리사3", "params": "CAI="}, headers=COMMON_HEADERS, timeout=3.2)
        if res.status_code == 200:
            def walk(obj):
                if len(videos) >= 26:
                    return
                if isinstance(obj, dict):
                    if 'videoRenderer' in obj:
                        vr = obj['videoRenderer']
                        vid = vr.get('videoId', '')
                        if vid and vid not in seen_vids and 'upcomingEventData' not in vr:
                            t_runs = vr.get('title', {}).get('runs', [])
                            title = "".join(r.get('text', '') for r in t_runs) if t_runs else vr.get('title', {}).get('simpleText', '')
                            if not any(k in title for k in ['백종원', '더본', '빽다방', '홍콩반점', '연돈', '오재나', '빽보이', '신공', '조선연예실록', '흑백요리사', 'Paik', '탐코', '커클랜드']):
                                return
                            runs = vr.get('ownerText', {}).get('runs', []) or vr.get('longBylineText', {}).get('runs', [])
                            pub = (vr.get('publishedTimeText', {}).get('simpleText', '') or "".join(r.get('text', '') for r in vr.get('publishedTimeText', {}).get('runs', [])))
                            pub = re.sub(r'^(스트리밍 시간:|최초 공개:|Streamed|Premiered)\s*', '', pub, flags=re.IGNORECASE).strip()
                            v_raw = vr.get('viewCountText', {}).get('simpleText', '') or "".join(r.get('text', '') for r in vr.get('viewCountText', {}).get('runs', []))
                            dur = vr.get('lengthText', {}).get('simpleText', '') or "".join(r.get('text', '') for r in vr.get('lengthText', {}).get('runs', []))
                            if '시청 중' in v_raw or 'watching' in v_raw.lower() or '예정' in pub or not pub:
                                return
                            seen_vids.add(vid)
                            v_fmt = format_view_text(v_raw)
                            nav_url = vr.get('navigationEndpoint', {}).get('commandMetadata', {}).get('webCommandMetadata', {}).get('url', '')
                            videos.append({
                                'vid': vid, 'title': title,
                                'channel': runs[0].get('text', '유튜브') if runs else '유튜브',
                                'link': f"https://www.youtube.com/watch?v={vid}",
                                'thumb': f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg",
                                'date': pub, 'views': v_fmt, 'views_num': parse_view_count_int(v_raw),
                                'duration': dur.strip(), 'is_short': '/shorts/' in nav_url,
                                '_age_min': parse_ko_age_to_minutes(pub)
                            })
                    else:
                        for v in obj.values():
                            walk(v)
                elif isinstance(obj, list):
                    for it in obj:
                        walk(it)
            walk(res.json())
    except Exception:
        pass
    return deduplicate_and_sort_videos(videos, max_count=12, reject_older_than_months=3)

# --- 5. V33 HTML 조립 ---
def generate_html_string():
    with ThreadPoolExecutor(max_workers=15) as executor:
        f_dc = executor.submit(get_dc_best_posts_with_page2)
        f_news = executor.submit(get_latest_news)
        f_status = executor.submit(fetch_status_radar_feeds)
        f_stock = executor.submit(get_stock_and_disclosures)
        f_petition = executor.submit(fetch_petition_status)
        f_yt = [executor.submit(fetch_single_channel, ch) for ch in YOUTUBE_CHANNELS]
        f_yt_search = executor.submit(fetch_youtube_hot_search)

        dc_posts, dc_page2_meta, dc_page2_posts = f_dc.result()
        news, news_api_meta = f_news.result()
        status_feeds = f_status.result()
        stock = f_stock.result()
        petition_data = f_petition.result()
        youtube_data = [f.result() for f in f_yt]
        yt_hot_search = f_yt_search.result()

    # 전 채널 1차 RYD 선로딩 (2.2초 상한 가드로 타임아웃 차단 · 나머지는 브라우저 자동 보충)
    ryd_target_vids, ryd_seen = [], set()
    for ch in youtube_data:
        vids = ch.get('videos') or []
        ordered = [v for v in vids if not v.get('is_short')] + [v for v in vids if v.get('is_short')]
        limit = 4 if ch['key'] in ('OZN', 'PAIK', 'MRPAIK') else 2
        added = 0
        for v in ordered:
            vid = v.get('vid')
            if vid and vid not in ryd_seen:
                ryd_seen.add(vid)
                ryd_target_vids.append(vid)
                added += 1
                if added >= limit:
                    break

    ryd_map = {}
    if ryd_target_vids:
        ryd_ex = ThreadPoolExecutor(max_workers=16)
        try:
            futs = [ryd_ex.submit(fetch_ryd_stats, vid) for vid in ryd_target_vids[:24]]
            done, _ = futures_wait(futs, timeout=2.2)
            for f in done:
                try:
                    vid, stats = f.result()
                    if stats.get('ok'):
                        ryd_map[vid] = stats
                except Exception:
                    pass
        finally:
            ryd_ex.shutdown(wait=False)

    kst = timezone(timedelta(hours=9))
    current_time = datetime.now(kst).strftime("%Y-%m-%d %H:%M:%S")
    all_titles_for_radar = [p['title'] for p in dc_posts if p.get('no') != 'ERR'] + [n['pure_title'] for n in news if '실패' not in n['title']]

    payload_json = json.dumps({
        "dcPosts": dc_posts, "dcPage2Posts": dc_page2_posts, "dcPage2Meta": dc_page2_meta,
        "newsItems": news, "newsApiMeta": news_api_meta, "statusFeeds": status_feeds,
        "ytChannels": youtube_data, "ytSearch": yt_hot_search, "rydData": ryd_map, "petitionData": petition_data,
        "defaultNewsKw": NEWS_KEYWORDS, "defaultRadarKw": RADAR_KEYWORDS, "rawTitles": all_titles_for_radar
    }, ensure_ascii=False).replace("</", "<\\/")

    disc_html = "".join([
        f'<li class="feed-row"><div class="meta-row"><span>{d["date"]}</span><span class="pill-muted">{d["info"]}</span></div><a class="row-title" href="{d["link"]}" target="_blank">📑 {d["title"]}</a></li>'
        for d in stock['disclosures']
    ]) or "<li class='feed-row'><a href='https://dart.fss.or.kr/' target='_blank' style='color:#64748b;'>최근 신규 공시 없음 (DART 바로가기 ↗)</a></li>"

    api_badge_html = (
        f'<span class="badge b-green">🟢 NCP API ({news_api_meta["naver_count"]}건) + 구글·빙 교차검증 ON</span>'
        if news_api_meta['naver_active']
        else ('<span class="badge b-risk">⚠️ NCP API 키 응답 없음</span>' if news_api_meta['has_key'] else '<span class="badge b-pr">🟡 구글·빙 우회 수집</span>')
    )

    css_code = load_asset("style.css")
    js_code = load_asset("app.js")

    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="referrer" content="strict-origin-when-cross-origin">
    <title>THEBORN OSINT COMMAND · V34</title>
    <style>{css_code}</style>
</head>
<body>
<div class="app-shell">
    <aside class="sidebar">
        <div class="brand-box">
            <div class="brand-logos">
                <div class="brand-logos-top"><img src="https://clogo.saramin.co.kr/company/logo/201904/01/pp9q4h_a2oy-2rxibo_logo.png" referrerpolicy="no-referrer" alt="더본코리아"></div>
                <div class="brand-logos-sub">
                    <img src="https://paikdabang.com/wp-content/themes/paikdabang/assets/images/logo.png" referrerpolicy="no-referrer" alt="빽다방">
                    <img src="https://start.theborn.co.kr/images/brand/hongkong/common/logo.png" referrerpolicy="no-referrer" alt="홍콩반점">
                </div>
            </div>
            <div class="brand-name">빽모니터링 <span>COMMAND</span></div>
            <div class="brand-ver">OSINT PRO V34 · LIVE HUD</div>
        </div>

        <nav class="nav-menu">
            <button class="nav-btn active" data-view="overview" onclick="switchView('overview')"><span>🏛️ 통합 상황실</span><span class="nav-count">1</span></button>
            <button class="nav-btn" data-view="news" onclick="switchView('news')"><span>📺 더본뉴스</span><span class="nav-count" id="navNewsCount">0</span></button>
            <button class="nav-btn" data-view="youtube" onclick="switchView('youtube')"><span>🥊 유튜브 12R 전장</span><span class="nav-count" id="navBattleScore">VS</span></button>
            <button class="nav-btn" data-view="dc" onclick="switchView('dc')"><span>🦅 골갤 · 천안문</span><span class="nav-count alert" id="navDelCount">0</span></button>
            <button class="nav-btn" data-view="finance" onclick="switchView('finance')"><span>📉 주가 · DART</span><span class="nav-count">5</span></button>
            <button class="nav-btn" data-view="status" onclick="switchView('status')"><span>✈️ 백종원 발자취</span><span class="nav-count" id="navStatusCount">MAP</span></button>
        </nav>

        <div class="rail-widget">
            <div style="display:flex; justify-content:space-between; color:var(--muted);"><span>475560 더본코리아</span><span id="railStockDiff" style="color:var(--amber);"></span></div>
            <div class="rail-ticker-price" id="currentStockPrice" data-raw="{stock['raw_price']}">{stock['price']}원</div>
            <div style="font-size:0.95em;">{stock['change_str']}</div>
            <div style="margin-top:8px; font-size:0.85em; color:var(--muted); display:flex; justify-content:space-between;"><span>마진콜(~6,875)</span><span>공모가 {stock['ipo_drop']}</span></div>
            <div class="mini-bar"><div style="width:{stock['margin_safety']}%; background:linear-gradient(90deg, var(--red), var(--amber), var(--green));"></div></div>
        </div>

        <div class="rail-petition-widget" id="railPetitionWidget" onclick="switchView('overview')" title="클릭 시 청원 미션 카드 확인">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
                <span style="font-weight:800; color:var(--green);">🏛️ 모욕죄 청원</span>
                <span id="railPetitionDday" class="badge b-risk" style="padding:1px 5px; font-size:0.82em;">D-?</span>
            </div>
            <div style="display:flex; justify-content:space-between; align-items:baseline;">
                <b id="railPetitionCount" style="font-size:1.18em; color:#fff;">-</b>
                <span id="railPetitionPct" style="color:var(--amber); font-weight:800;">0%</span>
            </div>
            <div class="mini-bar" style="margin-top:5px;"><div id="railPetitionBar" style="width:0%; background:linear-gradient(90deg, var(--green), var(--cyan)); transition:width 0.4s;"></div></div>
        </div>

        <div class="rail-shortcut">
            <div style="font-size:0.72em; color:var(--muted); font-weight:700; padding:0 4px;">원클릭 외부 미니창</div>
            <button class="rail-link-btn" onclick="openSidePopup('https://m.stock.naver.com/domestic/stock/475560/discussion', 'naver_jt')"><span>🪟 네이버 종토방</span><span>↗</span></button>
            <button class="rail-link-btn" onclick="openSidePopup('https://www.fmkorea.com/search.php?mid=best&search_keyword=%EB%B0%B1%EC%A2%85%EC%9B%90&search_target=title_content', 'fmkorea_baek')"><span>🪟 펨코 백종원 포텐</span><span>↗</span></button>
            <button class="rail-link-btn" onclick="openSidePopup('https://gall.dcinside.com/board/lists/?id=bjwstreet', 'dc_all')"><span>🪟 골갤 전체글</span><span>↗</span></button>
        </div>
    </aside>

    <div class="main-stage">
        <header class="command-header">
            <div class="search-shell">
                <span style="color:var(--muted);">🔍</span>
                <input type="text" id="quickSearchInput" placeholder="더본뉴스 + 골갤 + 발자취·목격 + 천안문 통합 즉시 검색..." oninput="applyQuickSearch(this.value)">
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

        <div class="signal-ticker-bar" id="signalTickerBar">
            <span class="signal-ticker-tag"><span class="live-pulse-dot"></span>LIVE SIGNAL</span>
            <div class="signal-ticker-viewport">
                <div class="signal-ticker-track" id="signalTickerTrack">데이터 동기화 중...</div>
            </div>
        </div>

        <div class="radar-strip">
            <span class="radar-label">🔥 실시간 레이더</span>
            <span id="radarBadgesContainer" style="display:contents;"></span>
        </div>

        <div class="workspace-body">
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
                        <div class="kpi-top"><span>🥊 12R RYD·댓글 배틀 (오재나 vs 백종원)</span><span id="kpiBattleScoreTag" style="color:var(--amber);">전장 ↗</span></div>
                        <div class="kpi-main" id="kpiRydMain">집계중...</div>
                        <div class="kpi-sub"><span id="kpiRydSub">RYD 표본 긍정률 대결</span><span id="kpiRydViewsSub" style="color:var(--amber);"></span></div>
                    </div>
                    <div class="kpi-card k-red" style="cursor:pointer;" onclick="switchView('news')">
                        <div class="kpi-top"><span>📺 더본뉴스 논조 (리스크 · 쉴드 · 언플 · 중립)</span><span id="kpiNewsTotal">0건</span></div>
                        <div class="kpi-main" id="kpiRiskPct">0% : 0%</div>
                        <div class="mini-bar">
                            <div id="kpiRiskBar" style="background:var(--red); width:25%; transition:0.3s;"></div>
                            <div id="kpiShieldBar" style="background:var(--purple); width:10%; transition:0.3s;"></div>
                            <div id="kpiPrBar" style="background:var(--amber); width:50%; transition:0.3s;"></div>
                            <div id="kpiGenBar" style="background:var(--cyan); width:15%; transition:0.3s;"></div>
                        </div>
                    </div>
                    <div class="kpi-card k-amber" style="cursor:pointer;" onclick="switchView('dc')">
                        <div class="kpi-top"><span>🚨 골갤 천안문 누적 박제</span><span>포렌식 ↗</span></div>
                        <div class="kpi-main" id="kpiDeletedMain">0건</div>
                        <div class="kpi-sub"><span id="kpiDeletedSub">1·2P 동시 감시 중</span><span id="kpiDcNewSub" style="color:var(--green);"></span></div>
                    </div>
                </div>
                <div class="petition-mission-card" id="petitionMissionCard"></div>
                <div class="grid-3">
                    <div class="panel">
                        <div class="panel-head"><span class="panel-title">📺 더본뉴스 최신 피드 (확신도 · 리더)</span><button class="btn" style="padding:3px 8px; font-size:0.75em;" onclick="switchView('news')">더본뉴스 ↗</button></div>
                        <ul id="overviewNewsList" class="feed-list" style="max-height:560px;"></ul>
                    </div>
                    <div class="panel">
                        <div class="panel-head">
                            <span class="panel-title">🎬 유튜브 라이브 + RYD</span>
                            <div class="tab-pills">
                                <button class="tab-pill active" onclick="renderOverviewYt('CRITIC', this)">⚡비판</button>
                                <button class="tab-pill" onclick="renderOverviewYt('OFFICIAL', this)">🛡️공식</button>
                                <button class="tab-pill" onclick="renderOverviewYt('SEARCH', this)">🔥검색</button>
                            </div>
                        </div>
                        <div id="overviewYtList" class="feed-list" style="max-height:560px;"></div>
                    </div>
                    <div class="panel">
                        <div class="panel-head"><span class="panel-title">🦅 골갤 개념글 TOP</span><button class="btn btn-red" style="padding:3px 8px; font-size:0.75em;" onclick="switchView('dc')">천안문 포렌식 ↗</button></div>
                        <ul id="overviewDcList" class="feed-list" style="max-height:560px;"></ul>
                    </div>
                </div>
            </section>

            <!-- VIEW 2: 📺 더본뉴스 (순차 본문 검증 큐 + 문맥 가중치 확신도%) -->
            <section id="view-news" class="view-section">
                <div class="panel" style="margin-bottom:14px;">
                    <div class="panel-head" style="margin-bottom:10px;">
                        <div style="display:flex; align-items:center; gap:9px; flex-wrap:wrap;">
                            <span class="panel-title">📺 더본뉴스 (V34 · 문맥가중 분석)</span>
                            {api_badge_html}
                        </div>
                        <div style="display:flex; gap:6px; flex-wrap:wrap;">
                            <div class="tab-pills">
                                <button id="btnNewsModeDesk" class="tab-pill active" onclick="setNewsLayout('DESK')">📖 리더 분할 데스크</button>
                                <button id="btnNewsModeSplit" class="tab-pill" onclick="setNewsLayout('SPLIT')">⚔️ 팩트 vs 쉴드·언플</button>
                            </div>
                            <button class="btn btn-gold" onclick="toggleDrawer('newsKwDrawer')">⚙️ 감시라인·키워드</button>
                        </div>
                    </div>
                    <div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:8px; font-size:0.8em; font-weight:700; margin-bottom:5px;">
                        <span id="ratioRiskText" style="color:var(--red);">🚨 팩트·리스크 0% (0건)</span>
                        <span id="ratioShieldText" style="color:var(--purple);">🎭 쉴드·물타기 0% (0건)</span>
                        <span id="ratioPrText" style="color:var(--amber);">🎺 홍보·언플 0% (0건)</span>
                        <span id="ratioGenText" style="color:var(--cyan);">📰 중립·단신 0% (0건)</span>
                    </div>
                    <div class="mini-bar" style="height:8px; margin-bottom:12px;">
                        <div id="newsRiskBar" style="background:var(--red); width:25%; transition:0.3s;"></div>
                        <div id="newsShieldBar" style="background:var(--purple); width:10%; transition:0.3s;"></div>
                        <div id="newsPrBar" style="background:var(--amber); width:50%; transition:0.3s;"></div>
                        <div id="newsGenBar" style="background:var(--cyan); width:15%; transition:0.3s;"></div>
                    </div>
                    <div class="scan-queue-bar" id="bodyScanBar">
                        <div class="scan-queue-top">
                            <div style="display:flex; align-items:center; gap:6px; flex-wrap:wrap;">
                                <button id="btnStartBodyScan" class="btn btn-cyan" style="padding:4px 11px; font-size:0.78em;" onclick="toggleBodyScanQueue()">🔬 본문 순차 분석 시작</button>
                                <select id="scanModeSelect" class="scan-select" title="분석 대상 우선순위">
                                    <option value="UNSCANNED">미분석 전체 (최신순)</option>
                                    <option value="PRIORITY">혼재·미리보기없음 우선</option>
                                    <option value="ALL_RESCAN">처음부터 전체 재분석</option>
                                </select>
                                <select id="scanDelaySelect" class="scan-select" title="기사 1건당 요청 딜레이">
                                    <option value="1000">1.0초 간격</option>
                                    <option value="1800" selected>1.8초 간격 (권장)</option>
                                    <option value="3000">3.0초 간격 (저부하)</option>
                                </select>
                                <button class="btn" style="padding:3px 8px; font-size:0.73em;" onclick="clearBodyScanCache()">🗑️ 캐시 비우기</button>
                            </div>
                            <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap; font-size:0.76em;">
                                <label style="color:var(--green); cursor:pointer; display:flex; align-items:center; gap:4px; font-weight:700;" title="체크하면 본문 검증이 끝난 기사만 하나씩 피드와 4색 비율에 추가됩니다">
                                    <input type="checkbox" id="chkVerifiedOnly" onchange="renderAllNewsViews()"> ✅ 본문완료만 표시·집계
                                </label>
                                <label style="color:var(--sub); cursor:pointer; display:flex; align-items:center; gap:4px;" title="단순 인스타·예능 받아쓰기 소유진 단신 숨기기">
                                    <input type="checkbox" id="chkHideSoyujin" onchange="renderAllNewsViews()"> 🚫 소유진 단순연예 숨김
                                </label>
                                <span id="bodyScanCountBadge" class="badge b-gen">📄 본문 0/0</span>
                            </div>
                        </div>
                        <div class="scan-progress-track"><div id="bodyScanProgressFill" class="scan-progress-fill" style="width:0%;"></div></div>
                        <div id="bodyScanStatusText" class="scan-status-text">대기 중 · 버튼을 누르면 기사를 1건씩 딜레이를 두고 천천히 읽어 본문 논조·확신도·미리보기를 캐시에 누적합니다. (새로고침 유지)</div>
                    </div>
                    <div class="news-filter-bar">
                        <div class="tab-pills" id="newsTopicTabs">
                            <button class="tab-pill active" data-topic="ALL" onclick="setNewsTopic('ALL', this)">전체 토픽</button>
                            <button class="tab-pill" data-topic="LEGAL" onclick="setNewsTopic('LEGAL', this)">⚖️ 사법·고소·제재</button>
                            <button class="tab-pill" data-topic="BIZ" onclick="setNewsTopic('BIZ', this)">📉 실적·가맹</button>
                            <button class="tab-pill" data-topic="GLOBAL" onclick="setNewsTopic('GLOBAL', this)">🌎 해외·신사업</button>
                            <button class="tab-pill" data-topic="MEDIA" onclick="setNewsTopic('MEDIA', this)">📺 방송·언론·쉴드</button>
                            <button class="tab-pill" data-topic="BRAND" onclick="setNewsTopic('BRAND', this)">🍽️ 브랜드·일반</button>
                        </div>
                        <div class="tab-pills" id="newsStanceTabs">
                            <button class="tab-pill active" data-stance="ALL" onclick="setNewsStance('ALL', this)">모든 논조</button>
                            <button class="tab-pill" data-stance="RISK" onclick="setNewsStance('RISK', this)">🚨 리스크</button>
                            <button class="tab-pill" data-stance="SHIELD" onclick="setNewsStance('SHIELD', this)">🎭 쉴드감시</button>
                            <button class="tab-pill" data-stance="PR" onclick="setNewsStance('PR', this)">🎺 언플</button>
                            <button class="tab-pill" data-stance="GEN" onclick="setNewsStance('GEN', this)">📰 중립</button>
                            <button class="tab-pill" data-stance="LOWCONF" onclick="setNewsStance('LOWCONF', this)" title="확신도 75% 미만·혼재 기사만 모아 검증">⚠️ 혼재·저확신</button>
                        </div>
                    </div>
                    <div id="newsKwDrawer" class="drawer-panel" style="margin-top:12px; margin-bottom:0;">
                        <div class="grid-2" style="gap:12px;">
                            <div>
                                <div style="font-size:0.78em; color:var(--red); font-weight:700; margin-bottom:5px;">🚨 팩트·리스크 키워드</div>
                                <div class="kw-input-row"><input type="text" id="inputRiskKw" class="kw-input" placeholder="리스크 단어 추가" onkeydown="if(event.key==='Enter') addNewsKw('RISK')"><button class="btn btn-red" onclick="addNewsKw('RISK')">+</button></div>
                                <div id="tagsRisk" class="kw-tag-wrap"></div>
                            </div>
                            <div>
                                <div style="font-size:0.78em; color:var(--purple); font-weight:700; margin-bottom:5px;">🎭 쉴드·물타기 감시 라인</div>
                                <div class="kw-input-row"><input type="text" id="inputShieldKw" class="kw-input" placeholder="예: 억까, 묻지마 비방, 최훈민" onkeydown="if(event.key==='Enter') addNewsKw('SHIELD')"><button class="btn btn-purple" onclick="addNewsKw('SHIELD')">+</button></div>
                                <div id="tagsShield" class="kw-tag-wrap"></div>
                            </div>
                            <div>
                                <div style="font-size:0.78em; color:var(--amber); font-weight:700; margin-bottom:5px;">🎺 홍보·언플 키워드</div>
                                <div class="kw-input-row"><input type="text" id="inputPrKw" class="kw-input" placeholder="홍보 단어 추가" onkeydown="if(event.key==='Enter') addNewsKw('PR')"><button class="btn btn-gold" onclick="addNewsKw('PR')">+</button></div>
                                <div id="tagsPr" class="kw-tag-wrap"></div>
                            </div>
                            <div>
                                <div style="font-size:0.78em; color:var(--muted); font-weight:700; margin-bottom:5px;">🚫 스팸 제외 단어</div>
                                <div class="kw-input-row"><input type="text" id="inputSpamKw" class="kw-input" placeholder="제외 단어" onkeydown="if(event.key==='Enter') addNewsKw('SPAM')"><button class="btn" onclick="addNewsKw('SPAM')">+</button></div>
                                <div id="tagsSpam" class="kw-tag-wrap"></div>
                            </div>
                        </div>
                        <div style="display:flex; justify-content:space-between; margin-top:8px; padding-top:8px; border-top:1px dashed var(--line);">
                            <button class="btn" onclick="resetNewsDefault()">↺ 뉴스 사전·수동판정 초기화</button>
                            <button class="btn btn-cyan" onclick="copyAllPythonConfig()">📋 파이썬 설정 코드 복사</button>
                        </div>
                    </div>
                </div>
                <div id="newsDeskBoard" class="news-desk-grid">
                    <div class="panel">
                        <div class="panel-head"><span class="panel-title">📋 더본뉴스 피드 (N:네이버API · B:빙 · G:구글)</span><span class="badge b-gen" id="deskCountBadge">0건</span></div>
                        <ul id="newsDeskList" class="feed-list" style="max-height:740px;"></ul>
                    </div>
                    <div class="panel reader-pane" id="newsReaderPane">
                        <div id="readerEmptyState" class="reader-empty">
                            <div style="font-size:2.1em; margin-bottom:10px;">📖</div>
                            <div style="font-weight:700; color:#fff; margin-bottom:6px;">3단계 본문 돌파 리더 대기 중</div>
                            <div style="font-size:0.82em; color:var(--muted); line-height:1.6;">
                                왼쪽 기사에서 <b>[📖 본문 훑기]</b>를 누르거나<br>
                                상단 <b>[🔬 본문 순차 분석 시작]</b>을 실행하면<br>
                                <b>① 네이버 원문 ➔ ② 언론사 직결 ➔ ③ Jina 우회 프록시</b> 순으로<br>
                                본문·기자명·문맥 가중 점수(확신도 근거)를 자동 분석합니다.
                            </div>
                        </div>
                        <div id="readerContentBox" style="display:none;"></div>
                    </div>
                </div>
                <div id="newsSplitBoard" class="grid-2" style="display:none;">
                    <div class="panel" style="border-color:rgba(255,77,109,0.35);">
                        <div class="panel-head"><span class="panel-title" style="color:var(--red);">🚨 팩트 · 사법제재 · 리스크</span><span class="badge b-risk" id="splitRiskBadge">0건</span></div>
                        <ul id="newsColRisk" class="feed-list" style="max-height:700px;"></ul>
                    </div>
                    <div class="panel" style="border-color:rgba(192,132,252,0.4);">
                        <div class="panel-head">
                            <span class="panel-title" style="color:var(--purple);">🎭 쉴드·물타기 · 🎺 자본언플</span>
                            <div style="display:flex; gap:6px; align-items:center;">
                                <label style="font-size:0.76em; color:var(--muted); cursor:pointer; display:flex; align-items:center; gap:4px;"><input type="checkbox" id="chkIncludeGenInRight" onchange="renderAllNewsViews()"> 중립 포함</label>
                                <span class="badge b-purple" id="splitPrBadge">0건</span>
                            </div>
                        </div>
                        <ul id="newsColPr" class="feed-list" style="max-height:700px;"></ul>
                    </div>
                </div>
            </section>

            <!-- VIEW 3: 🥊 유튜브 12-ROUND FIGHT NIGHT (V33 · 전채널 RYD·구독자 추적·바둑판 뷰) -->
            <section id="view-youtube" class="view-section">
                <div class="fight-arena">
                    <div class="fight-topbar">
                        <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
                            <span class="live-pulse-tag"><span class="live-pulse-dot"></span>LIVE 12R MATCH</span>
                            <span style="font-size:1.08em; font-weight:900; color:#fff;">🥊 김재환 PD <span style="color:var(--amber);">VS</span> 백종원 <span style="color:var(--red); font-size:0.86em;">(스폰서 · 댓글통제)</span></span>
                            <span class="badge b-pr" id="rydStatusBadge">전 채널 RYD 수집중...</span>
                            <span class="badge b-gen" id="commentStatusBadge">💬 댓글 밀도 스캔 대기</span>
                        </div>
                        <div style="display:flex; gap:6px; flex-wrap:wrap; align-items:center;">
                            <div class="tab-pills">
                                <button id="btnBattleBaekOnly" class="tab-pill active" onclick="setBattleScope('BAEK_ONLY')">🎯 오재나 '백종원 이슈' vs 12편</button>
                                <button id="btnBattleAll12" class="tab-pill" onclick="setBattleScope('ALL12')">🥊 최근 12편 풀매치</button>
                                <button id="btnBattleShort4" class="tab-pill" onclick="setBattleScope('SHORT4')">⚡ 최근 4편 단기전</button>
                            </div>
                            <button class="btn btn-cyan" style="padding:4px 9px; font-size:0.75em;" onclick="refreshRydFromBrowser(true); refreshCommentsFromServer(true);">🔄 전 채널 RYD·댓글 재조회</button>
                        </div>
                    </div>
                    <div class="hud-stage">
                        <div class="fighter-hud left">
                            <div class="hud-name-row"><span class="hud-fighter-name">🎬 김재환 PD <span style="font-size:0.72em; color:var(--green);">ORGANIC</span></span><span class="hud-big-pct" id="oznHudPct" style="color:var(--green);">-</span></div>
                            <div class="hp-track"><div class="hp-fill-green" id="oznHpBar" style="width:50%;"></div></div>
                            <div class="hud-sub-stats" id="oznHudStats">데이터 로딩 중...</div>
                        </div>
                        <div class="vs-center-box"><div class="vs-core">VS</div><div class="round-score-pill" id="roundScorePill">0 : 0</div><span class="verdict-chip b-pr" id="battleVerdictChip">판정 대기중</span></div>
                        <div class="fighter-hud right">
                            <div class="hud-name-row"><span class="hud-fighter-name"><span style="font-size:0.72em; color:var(--red);">SPONSORED</span> 백종원 본채널 💸</span><span class="hud-big-pct" id="paikHudPct" style="color:var(--red);">-</span></div>
                            <div class="hp-track"><div class="hp-fill-red" id="paikHpBar" style="width:50%;"></div></div>
                            <div class="hud-sub-stats" id="paikHudStats">데이터 로딩 중...</div>
                        </div>
                    </div>
                    <div class="match-briefing-bar" id="matchBriefingBar">
                        <div><span class="match-briefing-tag">🎙️ MATCH BRIEFING</span><span id="matchBriefingText">12R 데이터 집계 중...</span></div>
                        <span id="matchBriefingPill" class="badge b-gen">LIVE</span>
                    </div>
                    <div class="rounds-grid r6" id="roundsGrid"></div>
                    <div class="momentum-panel">
                        <div class="momentum-head">
                            <span style="font-weight:800; color:#fff;">📈 최근 12편 라운드별 추이 (막대 클릭 시 즉시 재생)</span>
                            <div class="tab-pills">
                                <button id="btnChartViews" class="tab-pill active" onclick="setChartMetric('VIEWS')">👁️ 조회수 화력</button>
                                <button id="btnChartRyd" class="tab-pill" onclick="setChartMetric('RYD')">👍 RYD 긍정률</button>
                                <button id="btnChartComments" class="tab-pill" onclick="setChartMetric('COMMENTS')">💬 1만뷰당 댓글(유령판독)</button>
                            </div>
                        </div>
                        <div class="momentum-dual" id="momentumDualChart"></div>
                    </div>
                    <div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:6px; margin-top:9px; font-size:0.71em; color:var(--muted);">
                        <span>💡 <b>👻 유령 조회수 판독:</b> 1만 뷰당 댓글이 5개 미만이면서 싫어요 비율이 높으면 프로모션 유입 + 댓글 검열 의심 구간으로 표시됩니다.</span>
                        <span>Data: <a href="https://returnyoutubedislike.com" target="_blank" style="color:var(--cyan); text-decoration:underline;">RYD API</a> + YouTube Live</span>
                    </div>
                </div>

                <!-- V33 신규: 전 채널 구독자 실시간 전광판 (직전 방문 대비 증감 자동 기록) -->
                <div class="panel yt-subs-panel" id="ytSubsStrip"></div>

                <!-- V33 유튜브 컨트롤 바: 진영/풀폭 + 바둑판/리스트 + 롱폼/쇼츠 필터 -->
                <div class="panel" style="margin-bottom:14px; padding:10px 14px;">
                    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
                        <div class="tab-pills" id="ytArenaModeTabs">
                            <button class="tab-pill active" data-mode="VERSUS" onclick="switchYtArenaMode('VERSUS', this)">⚔️ 비판 vs 공식 2분할</button>
                            <button class="tab-pill" data-mode="OFFICIAL_FULL" onclick="switchYtArenaMode('OFFICIAL_FULL', this)">🛡️ 더본 공식 크게</button>
                            <button class="tab-pill" data-mode="CRITIC_FULL" onclick="switchYtArenaMode('CRITIC_FULL', this)">⚡ 비판 진영 크게</button>
                            <button class="tab-pill" data-mode="SEARCH" onclick="switchYtArenaMode('SEARCH', this)">🔥 전체 최신 검색</button>
                        </div>
                        <div style="display:flex; align-items:center; gap:6px; flex-wrap:wrap;">
                            <div class="tab-pills" id="ytGlobalFmtTabs">
                                <button class="tab-pill active" data-fmt="ALL" onclick="setYtGlobalFormat('ALL', this)">전체</button>
                                <button class="tab-pill" data-fmt="LONG" onclick="setYtGlobalFormat('LONG', this)">🎬 롱폼만</button>
                                <button class="tab-pill" data-fmt="SHORT" onclick="setYtGlobalFormat('SHORT', this)">⚡ 쇼츠만</button>
                            </div>
                            <select id="ytSortSelect" class="yt-sort-select" onchange="setYtSortMode(this.value)" title="채널 내 영상 정렬 기준">
                                <option value="LATEST">🕒 최신순</option>
                                <option value="VIEWS">👁️ 조회수 높은순</option>
                                <option value="DISLIKES">👎 싫어요 피격순</option>
                                <option value="GHOST">👻 유령·광고의심순</option>
                            </select>
                            <div class="tab-pills" id="ytLayoutTabs">
                                <button id="btnYtLayoutGrid" class="tab-pill active" onclick="setYtLayout('GRID')">🍱 바둑판</button>
                                <button id="btnYtLayoutList" class="tab-pill" onclick="setYtLayout('LIST')">📋 리스트</button>
                            </div>
                        </div>
                    </div>
                </div>

                <div id="ytVersusContainer" class="grid-2">
                    <div class="panel" style="border-color:rgba(16,185,129,0.35);">
                        <div class="panel-head"><span class="panel-title" style="color:var(--green);">⚡ 비판 진영 (오재나 · Mr. Story · 탐코 · 조선연예실록)</span><span class="badge b-green">전 채널 RYD</span></div>
                        <div id="ytCriticArena"></div>
                    </div>
                    <div class="panel" style="border-color:rgba(255,77,109,0.35);">
                        <div class="panel-head"><span class="panel-title" style="color:var(--red);">🛡️ 더본 공식 (본채널 · Mr. Paik · TBK · 테이스티 · NOW)</span><span class="badge b-risk">전 채널 RYD · 추정비</span></div>
                        <div id="ytOfficialArena"></div>
                    </div>
                </div>
                <div id="ytFullContainer" class="panel" style="display:none;">
                    <div class="panel-head"><span class="panel-title" id="ytFullArenaTitle">🛡️ 더본 공식 전체 보기</span><span class="badge b-risk" id="ytFullArenaBadge">바둑판 풀폭</span></div>
                    <div id="ytFullArena" class="yt-full-wall"></div>
                </div>
                <div id="ytSearchContainer" class="panel" style="display:none;">
                    <div class="panel-head"><span class="panel-title">🔥 전체 유튜브 최신 이슈 검색 결과</span><span class="badge b-pr">RYD 포함</span></div>
                    <div id="ytSearchArena" class="yt-full-wall"></div>
                </div>
            </section>

            <!-- VIEW 4: 🦅 골갤 & 천안문 포렌식 아카이브 -->
            <section id="view-dc" class="view-section">
                <div class="grid-dc">
                    <div class="panel">
                        <div class="panel-head"><span class="panel-title" id="dcHeaderTitle">🦅 골목식당 갤러리 개념글 (실시간 50선)</span><span id="dcNewCountBadge" style="font-size:0.78em; color:var(--green); font-weight:700;"></span></div>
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
                            <div style="display:flex; justify-content:space-between; align-items:center; font-size:0.78em;"><span style="color:var(--amber); font-weight:700;">📊 삭제 유형 자동 분류 (클릭해 필터)</span><span id="forensicTimeHint" style="color:var(--muted);"></span></div>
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

            <!-- VIEW 5: 📉 주가 · DART 공시 -->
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
                        <div class="panel"><div class="panel-head"><span class="panel-title">📑 최근 전자공시 (DART 연동)</span></div><ul class="feed-list" style="max-height:260px;">{disc_html}</ul></div>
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

            <!-- VIEW 6: ✈️ 글로벌 항공 레이더 & 미션 캘린더 -->
            <section id="view-status" class="view-section"></section>
        </div>
    </div>
</div>
<script>window.__THEBORN_DATA__ = {payload_json};</script>
<script>{js_code}</script>
</body>
</html>
"""

class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        qs = parse_qs(parsed.query)
        action = qs.get('action', [''])[0]

        if action == 'read':
            target_url = qs.get('url', [''])[0]
            fallback_title = qs.get('title', [''])[0]
            result = fetch_article_reader_json(target_url, fallback_title)
            self.send_response(200)
            self.send_header('Content-type', 'application/json; charset=utf-8')
            self.end_headers()
            self.wfile.write(json.dumps(result, ensure_ascii=False).encode('utf-8'))
            return

        if action == 'petition':
            result = fetch_petition_status()
            self.send_response(200)
            self.send_header('Content-type', 'application/json; charset=utf-8')
            self.end_headers()
            self.wfile.write(json.dumps(result, ensure_ascii=False).encode('utf-8'))
            return

        if action == 'yt_comments':
            raw_vids = qs.get('vids', [''])[0]
            vids = [v.strip() for v in raw_vids.split(',') if re.match(r'^[A-Za-z0-9_-]{8,16}$', v.strip())][:20]
            out = {}
            if vids:
                with ThreadPoolExecutor(max_workers=10) as ex:
                    for vid, res in ex.map(fetch_single_video_comment_count, vids):
                        out[vid] = res
            self.send_response(200)
            self.send_header('Content-type', 'application/json; charset=utf-8')
            self.end_headers()
            self.wfile.write(json.dumps(out, ensure_ascii=False).encode('utf-8'))
            return

        self.send_response(200)
        self.send_header('Content-type', 'text/html; charset=utf-8')
        self.end_headers()
        try:
            html_content = generate_html_string()
            self.wfile.write(html_content.encode('utf-8'))
        except Exception as e:
            self.wfile.write(f"<html><body style='background:#090b10;color:#fff;padding:24px;'><h1>로딩 중 에러 발생</h1><p>{e}</p></body></html>".encode('utf-8'))

if __name__ == "__main__":
    with open("theborn_dashboard.html", "w", encoding="utf-8") as f:
        f.write(generate_html_string())
    print("✅ theborn_dashboard.html V34 생성 완료!")
