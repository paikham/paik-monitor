import os
import re
import json
import time
import requests
from bs4 import BeautifulSoup
import feedparser
from datetime import datetime, timezone, timedelta
from urllib.parse import quote, urlparse, parse_qs
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler

# ==============================================================================
# 🎯 [사용자 직접 관리 구역 1] 뉴스 논조 & 감시 라인 키워드 사전 (V23)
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
        "불똥", "악재", "가중", "무색", "위축", "흔들", "입틀막", "논란"
    ],
    "SHIELD": [
        "최훈민", "최훈민의 심연", "Oh!쎈 이슈", "백종원을 죽이려는 사람들",
        "백종원 까기", "죽을 죄", "조직화된 음모론", "음모론", "피로도",
        "오너 리스크 해소", "리스크 완화", "억지 민원", "과도한 마녀사냥",
        "마녀사냥", "백종원 일냈다", "반등 열쇠", "적자 줄였다", "적자 축소", "손실 줄였다"
    ],
    "PR": [
        "샌드박스", "크리에이터", "파삭", "양념육", "CP그룹", "태국", "동남아", "원맨쇼",
        "흑백요리사3", "심사위원", "녹화 완료", "푸드트럭", "불고기피자", "K피자", "TBK 소스",
        "불티", "1000잔", "우녹스", "맞손", "파트너십", "데이터화", "맛 표준화", "탑재",
        "투트랙", "통했다", "대박", "웨이팅", "출시", "할인", "후원", "기부", "성황",
        "인기", "호평", "소유진", "내조", "응원", "쏜다", "열풍", "돌파", "오픈", "공략",
        "프로모션", "파격딜", "이벤트", "특가", "상생", "협약", "MOU", "선보", "강화",
        "확대", "진출", "개최", "성료", "승부수", "성공", "뚫는다", "유통망", "블루오션",
        "완판", "일일 배달", "라이더 변신", "통영굴짬뽕", "연착륙", "미니언즈"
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
        "푸드트럭", "장사빠가", "최훈민", "OSEN", "흑백요리사3", "흑백요리사", "신공떡볶이", "신공",
        "청구포기", "역전우동", "우녹스", "원산지", "빽보이피자", "정보유출", "개인정보", "가맹해지",
        "KISA", "모욕죄", "펨코", "에펨코리아", "영업손실", "영업적자", "적자수렁", "반토막",
        "종토방", "변호사X", "모욕산업", "국감", "축제", "폐점", "판결", "안성재", "혐의",
        "연돈", "오너", "빽다방", "홍콩반점", "연돈볼카츠", "새마을식당", "골목식당", "오너리스크",
        "소유진", "김재환", "오재나", "탐코", "상하이", "청두", "태국", "예산", "LA",
        "공정위", "대패삼겹살", "원조쌈밥집", "우지커피", "미스터파이크"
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

# --- 2. V23 뉴스 인텔리전스 수집 + 리드문 추출 + 원클릭 본문 리더 엔진 ---
def clean_press_suffix(title, press):
    t = title.strip()
    p = press.strip()
    if p:
        suffix = f" - {p}"
        while t.endswith(suffix):
            t = t[:-len(suffix)].strip()
    t = re.sub(r'\s+-\s+(머니투데이|연합뉴스|뉴시스|뉴스1|한국경제|매일경제|서울경제|이데일리|헤럴드경제|지디넷코리아|OSEN|매일신문)$', '', t).strip()
    return t

def clean_snippet_text(raw_snip, title, press):
    s = re.sub(r'\s+', ' ', str(raw_snip or '')).strip()
    if not s:
        return ""
    if press and s.endswith(press):
        s = s[:-len(press)].strip()
    norm_s = re.sub(r'\W+', '', s)[:24]
    norm_t = re.sub(r'\W+', '', title)[:24]
    if norm_s and norm_s == norm_t and len(s) <= len(title) + 18:
        return ""
    return s[:220]

def fetch_naver_news_query(q_str, sort_mode='1'):
    naver_url = f"https://search.naver.com/search.naver?where=news&query={quote(q_str)}&sort={sort_mode}"
    items = []
    try:
        res = requests.get(naver_url, headers=COMMON_HEADERS, timeout=3.8)
        soup = BeautifulSoup(decode_html(res), 'html.parser')
        for box in soup.select('.news_area, .bx'):
            title_el = (
                box.select_one('.news_tit') or
                box.select_one('a[data-heatmap-target=".tit"]') or
                box.select_one('a[href*="news.naver.com"]')
            )
            if not title_el:
                continue
            raw_t = (title_el.get('title') or title_el.text or '').strip()
            press_el = box.select_one('.info.press') or box.select_one('.press')
            press = press_el.text.replace('언론사 선정', '').strip() if press_el else '언론보도'
            title = clean_press_suffix(raw_t, press)
            if not title or any(sp in title for sp in NEWS_KEYWORDS["SPAM"]):
                continue
            if not any(k in title for k in ['백종원', '더본', '빽다방', '소유진', '홍콩반점', '연돈', '새마을식당', '빽보이', '신공', '역전우동', '흑백요리사']):
                continue

            # 본문 리드문(스니펫) 추출
            dsc_el = (
                box.select_one('.dsc_txt_wrap') or
                box.select_one('.api_txt_lines.dsc_txt') or
                box.select_one('.news_dsc') or
                box.select_one('a[data-heatmap-target=".body"]')
            )
            snippet = clean_snippet_text(dsc_el.get_text(" ", strip=True) if dsc_el else "", title, press)

            # 네이버 뉴스 인링크가 있으면 리더 모드 성공률이 압도적으로 높음
            naver_link_el = box.select_one('a.info[href*="n.news.naver.com"], a[href*="n.news.naver.com/article"]')
            orig_link = title_el.get('href', '#')
            read_url = naver_link_el.get('href') if naver_link_el else orig_link

            info_spans = box.select('span.info')
            date_str = info_spans[-1].text.strip() if info_spans else '최신'
            items.append({
                'pure_title': title, 'title': title, 'press': press,
                'link': orig_link, 'read_url': read_url,
                'date': date_str, 'snippet': snippet, 'source': 'NAVER'
            })
    except Exception:
        pass
    return items

def fetch_google_rss_query(rq):
    rss_url = f"https://news.google.com/rss/search?q={quote(rq)}&hl=ko&gl=KR&ceid=KR:ko"
    items = []
    try:
        res = requests.get(rss_url, headers=COMMON_HEADERS, timeout=4.2)
        feed = feedparser.parse(res.content)
        for entry in feed.entries[:35]:
            full_t = entry.title
            if any(sp in full_t for sp in NEWS_KEYWORDS["SPAM"]):
                continue
            parts = full_t.rsplit(' - ', 1)
            press = parts[1].strip() if len(parts) > 1 else '뉴스'
            pure_t = clean_press_suffix(parts[0], press)
            if not any(k in pure_t for k in ['백종원', '더본', '빽다방', '소유진', '홍콩반점', '연돈', '새마을식당', '빽보이', '신공', '역전우동', '흑백요리사']):
                continue
            raw_desc = BeautifulSoup(getattr(entry, 'summary', ''), 'html.parser').get_text(" ", strip=True)
            snippet = clean_snippet_text(raw_desc, pure_t, press)
            date_str = entry.published[5:16] if hasattr(entry, 'published') else ''
            items.append({
                'pure_title': pure_t, 'title': pure_t, 'press': press,
                'link': entry.link, 'read_url': entry.link,
                'date': date_str, 'snippet': snippet, 'source': 'GOOGLE'
            })
    except Exception:
        pass
    return items

def get_latest_news():
    naver_tasks = [
        ("더본코리아 OR 백종원 OR 빽다방 OR 흑백요리사3", '1'),
        ("더본코리아 OR 백종원 벌금형 OR 과징금 OR 위반 OR 고소 OR 공갈 OR 폐점 OR 적자 OR 순감", '0'),
        ("백종원 최훈민 OR OSEN OR 까기 OR 음모론 OR 모욕죄 OR 칼럼", '0'),
        ("더본코리아 OR 백종원 푸드트럭 OR 샌드박스 OR 태국 OR 우녹스", '0')
    ]
    rss_tasks = [
        "백종원 OR 더본코리아 OR 빽다방 OR 흑백요리사3 when:7d",
        "(백종원 OR 더본코리아) (벌금형 OR 과징금 OR 위반 OR 고소 OR 최훈민 OR OSEN OR 까기) when:14d"
    ]

    pooled = []
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(fetch_naver_news_query, q, s) for q, s in naver_tasks]
        futs += [ex.submit(fetch_google_rss_query, rq) for rq in rss_tasks]
        for f in futs:
            pooled.extend(f.result())

    # 중복 제거 (리드문이 있는 네이버 수집본 우선 채택)
    dedup = {}
    order = []
    for item in pooled:
        key = re.sub(r'\W+', '', item['pure_title'])[:22]
        if not key:
            continue
        if key not in dedup:
            dedup[key] = item
            order.append(key)
        else:
            existing = dedup[key]
            if not existing.get('snippet') and item.get('snippet'):
                existing['snippet'] = item['snippet']
            if 'news.google.com' in existing.get('read_url', '') and 'news.google.com' not in item.get('read_url', ''):
                existing['read_url'] = item['read_url']

    final_list = [dedup[k] for k in order[:55]]
    if not final_list:
        return [{'title': '뉴스 로딩 실패', 'pure_title': '뉴스 로딩 실패', 'press': '-', 'link': '#', 'read_url': '#', 'date': '-', 'snippet': '', 'source': 'ERR'}]
    return final_list

def is_safe_public_url(url):
    try:
        p = urlparse(url)
        if p.scheme not in ('http', 'https') or not p.hostname:
            return False
        host = p.hostname.lower()
        if host in ('localhost', '127.0.0.1', '0.0.0.0') or host.startswith(('10.', '192.168.', '169.254.', '172.16.')):
            return False
        return True
    except Exception:
        return False

def find_naver_fallback_url(title):
    if not title:
        return ""
    try:
        q = re.sub(r'\[[^\]]+\]', '', title).strip()[:36]
        res = requests.get(f"https://search.naver.com/search.naver?where=news&query={quote(q)}", headers=COMMON_HEADERS, timeout=3.5)
        soup = BeautifulSoup(decode_html(res), 'html.parser')
        n_link = soup.select_one('a.info[href*="n.news.naver.com"], a[href*="n.news.naver.com/article"]')
        if n_link and n_link.get('href'):
            return n_link.get('href')
        tit = soup.select_one('.news_tit')
        if tit and tit.get('href') and 'news.google.com' not in tit.get('href'):
            return tit.get('href')
    except Exception:
        pass
    return ""

def extract_clean_article_from_html(html_text):
    soup = BeautifulSoup(html_text, 'html.parser')
    for tag in soup.select('script, style, iframe, noscript, svg, form, button, nav, footer, aside, .ad, .ads, .banner, .copyright, .related, .byline_s, .img_desc, em.img_desc, figcaption, .caption, .media_end_linked_more'):
        tag.decompose()

    title_el = soup.select_one('#title_area, .media_end_head_headline, h1, h2.tit')
    extracted_title = title_el.get_text(" ", strip=True) if title_el else ""

    reporter = ""
    rep_el = soup.select_one('.media_end_head_journalist_name, .byline_s, .reporter, .journalist')
    if rep_el:
        reporter = rep_el.get_text(" ", strip=True)[:30]

    body_selectors = [
        '#dic_area', '#articeBody', '#newsct_article', '.newsct_article',
        '#article-view-content-div', '.article_body', '.article-body',
        '.article_txt', '.article_view', '.view_txt', '.news_body',
        '#articleBody', '.story-news', '[itemprop="articleBody"]', 'article'
    ]
    body_node = None
    for sel in body_selectors:
        cand = soup.select_one(sel)
        if cand and len(cand.get_text(" ", strip=True)) >= 120:
            body_node = cand
            break

    paragraphs = []
    if body_node:
        for br in body_node.find_all('br'):
            br.replace_with('\n')
        raw_text = body_node.get_text('\n')
        for line in raw_text.split('\n'):
            cleaned = re.sub(r'\s+', ' ', line).strip()
            if len(cleaned) >= 18 and not cleaned.startswith(('▶', '※', '☞', 'ⓒ', 'Copyright', '무단 전재', '저작권자')):
                paragraphs.append(cleaned)
    else:
        for p in soup.find_all('p'):
            cleaned = re.sub(r'\s+', ' ', p.get_text(" ", strip=True)).strip()
            if len(cleaned) >= 24 and not cleaned.startswith(('▶', '※', 'ⓒ', 'Copyright')):
                paragraphs.append(cleaned)

    full_text = "\n".join(paragraphs)
    if not reporter:
        m_rep = re.search(r'([가-힣]{2,4})\s*기자', full_text[-300:] if len(full_text) > 300 else full_text)
        if m_rep:
            reporter = m_rep.group(0)

    return extracted_title, reporter, paragraphs[:28]

def fetch_article_reader_json(target_url, fallback_title=""):
    if not is_safe_public_url(target_url):
        return {'ok': False, 'error': '허용되지 않는 URL 형식입니다.'}

    tried_urls = []
    # 구글 뉴스 우회 링크는 바로 네이버 원문 탐색을 병행
    if 'news.google.com' in target_url and fallback_title:
        fb = find_naver_fallback_url(fallback_title)
        if fb and is_safe_public_url(fb):
            tried_urls.append(fb)
    tried_urls.append(target_url)

    best_paragraphs = []
    best_title = fallback_title
    best_reporter = ""
    resolved_url = target_url

    for u in tried_urls:
        try:
            res = requests.get(u, headers=COMMON_HEADERS, timeout=5.0, allow_redirects=True)
            if res.status_code != 200:
                continue
            ext_title, rep, paras = extract_clean_article_from_html(decode_html(res))
            if len("".join(paras)) > len("".join(best_paragraphs)):
                best_paragraphs = paras
                best_title = ext_title or fallback_title
                best_reporter = rep
                resolved_url = res.url
            if len("".join(best_paragraphs)) >= 250:
                break
        except Exception:
            pass

    if not best_paragraphs and fallback_title and len(tried_urls) == 1:
        fb = find_naver_fallback_url(fallback_title)
        if fb and is_safe_public_url(fb):
            try:
                res = requests.get(fb, headers=COMMON_HEADERS, timeout=4.5, allow_redirects=True)
                if res.status_code == 200:
                    ext_title, rep, paras = extract_clean_article_from_html(decode_html(res))
                    if paras:
                        best_paragraphs = paras
                        best_title = ext_title or fallback_title
                        best_reporter = rep
                        resolved_url = res.url
            except Exception:
                pass

    if not best_paragraphs:
        return {'ok': False, 'error': '언론사 차단 또는 동적 로딩 페이지입니다. 우측 상단 [원문 열기 ↗]로 확인해 주세요.', 'resolved_url': resolved_url}

    full_text = " ".join(best_paragraphs)
    risk_hits = [k for k in NEWS_KEYWORDS["RISK"] if k in full_text][:8]
    shield_hits = [k for k in NEWS_KEYWORDS["SHIELD"] if k in full_text or k in best_title or k in best_reporter][:6]
    pr_hits = [k for k in NEWS_KEYWORDS["PR"] if k in full_text][:8]

    return {
        'ok': True,
        'title': best_title,
        'reporter': best_reporter,
        'resolved_url': resolved_url,
        'paragraphs': best_paragraphs,
        'analysis': {
            'risk_hits': risk_hits,
            'shield_hits': shield_hits,
            'pr_hits': pr_hits
        }
    }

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

# --- 4. 📺 유튜브 12R 수집 엔진 (오재나·백종원 본채널 12편 + RYD 배틀) ---
YOUTUBE_CHANNELS = [
    {
        "key": "OZN", "name": "김재환의 오재나", "group": "CRITIC",
        "handle": "https://www.youtube.com/@studio_OZN", "id": "", "sample_vid": "dpln5c2j7Q4",
        "mode": "LONG_ONLY", "max_videos": 12,
        "owner_keywords": ["오재나", "studio_OZN"], "search_query": "김재환의 오재나 백종원",
        "fallback": [
            {"vid": "dpln5c2j7Q4", "title": "백종원이 예산경찰서에 고소한 32개 댓글을 공개합니다", "date": "2026-12-04", "views": "50,000회", "is_short": False},
            {"vid": "Jp8CJ67Qa2A", "title": "백종원의 쌈밥 점주가 대패삼겹살 1심 판결에 항소한 이유?", "date": "2026-11-30", "views": "532,091회", "is_short": False}
        ]
    },
    {
        "key": "TAMKO", "name": "탐코 : 탐욕의 코리아", "group": "CRITIC",
        "handle": "https://www.youtube.com/@tamkorea", "id": "UC1rn5BnUdP1OGI6vnxh0IbQ", "sample_vid": "LbNF4wQJ9sk",
        "mode": "LONG_ONLY", "max_videos": 4,
        "owner_keywords": ["탐코", "탐욕의 코리아", "tamkorea"], "search_query": "탐코 탐욕의 코리아 백종원",
        "fallback": [{"vid": "LbNF4wQJ9sk", "title": "숫자가 가리키는 백종원의 종말", "date": "2026-11-03", "views": "19,201회", "is_short": False}]
    },
    {
        "key": "SILLOK", "name": "조선연예실록", "group": "CRITIC",
        "handle": "https://www.youtube.com/@tvsillok", "id": "", "sample_vid": "k5djjpipVbE",
        "mode": "LONG_ONLY", "max_videos": 4,
        "owner_keywords": ["조선연예실록", "tvsillok"], "search_query": "조선연예실록 백종원",
        "fallback": [{"vid": "k5djjpipVbE", "title": "믿었던 빽다방마저 배신하려나?", "date": "2026-11-16", "views": "71,970회", "is_short": False}]
    },
    {
        "key": "PAIK", "name": "백종원 본채널", "group": "OFFICIAL",
        "handle": "https://www.youtube.com/@paik_jongwon", "id": "UCyn-K7rZLXjGl7VXGweIlcA", "sample_vid": "HYoWo_YLJgU",
        "mode": "LONG_ONLY", "max_videos": 12,
        "owner_keywords": ["백종원", "PAIK JONG WON"], "search_query": "백종원 PAIK JONG WON",
        "fallback": [
            {"vid": "HYoWo_YLJgU", "title": "미국에서 피자를 팔아봤는데 일이 커졌습니다", "date": "2026-12-03", "views": "76,696회", "is_short": False},
            {"vid": "6NnIoQ1mOKY", "title": "겨울 바다의 맛을 제대로 담은 통영굴짬뽕 먹으러 왔습니다", "date": "2026-11-13", "views": "1,919,192회", "is_short": False}
        ]
    },
    {
        "key": "MRPAIK", "name": "Mr. Paik (미국채널)", "group": "OFFICIAL",
        "handle": "https://www.youtube.com/@mr.paik_us_official", "id": "", "sample_vid": "IMKlMFCdT5M",
        "mode": "ALL_LATEST", "max_videos": 4,
        "owner_keywords": ["Mr. Paik", "Mr.Paik_US_Official"], "search_query": "\"Mr. Paik\" Pizza Bulgogi",
        "fallback": [{"vid": "IMKlMFCdT5M", "title": "[Shorts] Chapaguri with Steak! Ultimate Korean Ramen", "date": "2026-11-18", "views": "923회", "is_short": True}]
    },
    {
        "key": "TBK", "name": "TBK (글로벌소스)", "group": "OFFICIAL",
        "handle": "https://www.youtube.com/@TBK_theborn", "id": "UCbgdcVitzVvWdngVx3OYTmA", "sample_vid": "joHpz7hNmEM",
        "mode": "ALL_LATEST", "max_videos": 4,
        "owner_keywords": ["TBK"], "search_query": "TBK 더본코리아 소스",
        "fallback": [{"vid": "joHpz7hNmEM", "title": "미국에서도 그 맛 그대로, K-부대찌개 초간단 레시피", "date": "2026-06-25", "views": "14,363회", "is_short": False}]
    },
    {
        "key": "TASTY", "name": "더본 테이스티", "group": "OFFICIAL",
        "handle": "https://www.youtube.com/@theborn_tasty", "id": "", "sample_vid": "gazC1wTYt3k",
        "mode": "ALL_LATEST", "max_videos": 4,
        "owner_keywords": ["더본 테이스티", "더본테이스티", "theborn_tasty"], "search_query": "\"더본 테이스티\"",
        "fallback": [{"vid": "gazC1wTYt3k", "title": "침샘 폭발 주의! 대구의 맛, 막창짬뽕 화보 영상 🎬", "date": "2026-10-20", "views": "111,825회", "is_short": False}]
    },
    {
        "key": "NOW", "name": "더본 NOW", "group": "OFFICIAL",
        "handle": "https://www.youtube.com/@theborn_now", "id": "", "sample_vid": "nY3ibLP2xbo",
        "mode": "ALL_LATEST", "max_videos": 4,
        "owner_keywords": ["더본NOW", "더본 NOW", "theborn_now"], "search_query": "\"더본NOW\"",
        "fallback": [{"vid": "nY3ibLP2xbo", "title": "바비큐부터 아이스크림까지 무료?!🔥 창녕 산토끼밥상의 특별한 여름", "date": "2026-10-05", "views": "650회", "is_short": False}]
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
            return max(1, int((now - dt).total_seconds() // 60))
        except Exception:
            pass
    return 999999

def deduplicate_and_sort_videos(videos, max_count=4, reject_older_than_months=18):
    if not videos:
        return []
    max_age_min = reject_older_than_months * 43200
    unique_vids, seen_vids, seen_titles = [], set(), set()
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
        res = requests.post("https://www.youtube.com/youtubei/v1/navigation/resolve_url?prettyPrint=false", json={"context": INNERTUBE_CONTEXT, "url": ch['handle']}, headers=COMMON_HEADERS, timeout=3)
        if res.status_code == 200:
            cid = res.json().get('endpoint', {}).get('browseEndpoint', {}).get('browseId', '')
            if cid.startswith('UC'):
                ch['id'] = cid
                return cid
    except Exception:
        pass
    if ch.get('sample_vid'):
        try:
            res = requests.post("https://www.youtube.com/youtubei/v1/search?prettyPrint=false", json={"context": INNERTUBE_CONTEXT, "query": ch['sample_vid']}, headers=COMMON_HEADERS, timeout=3)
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
    out = []
    try:
        res = requests.get(f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}", headers=COMMON_HEADERS, timeout=3.5)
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
            age_min, date_str = 60, "최신"
            pub_raw = getattr(entry, 'published', '')
            if pub_raw:
                try:
                    dt = datetime.fromisoformat(pub_raw.replace('Z', '+00:00'))
                    age_min = max(1, int((now_utc - dt).total_seconds() // 60))
                    date_str = format_minutes_to_ko_date(age_min)
                except Exception:
                    pass
            views_str, views_num = "집계중", 0
            media_stats = getattr(entry, 'media_statistics', None)
            if isinstance(media_stats, dict) and media_stats.get('views'):
                views_num = int(media_stats['views'])
                views_str = format_view_text(views_num)
            out.append({
                'vid': vid, 'title': f"[Shorts] {title}" if (is_short and not title.startswith('[Shorts]')) else title,
                'link': f"https://www.youtube.com/watch?v={vid}", 'thumb': f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg",
                'date': date_str, 'views': views_str, 'views_num': views_num, 'is_short': is_short, '_age_min': age_min
            })
    except Exception:
        pass
    return out

def extract_videos_from_innertube(data_node, max_scan=30, owner_keywords=None, target_cid=None, force_long_only=True):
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
                    nav_url = vr.get('navigationEndpoint', {}).get('commandMetadata', {}).get('webCommandMetadata', {}).get('url', '')
                    is_short = '/shorts/' in nav_url
                    if is_short and force_long_only:
                        return
                    if owner_keywords or target_cid:
                        owner_runs = vr.get('ownerText', {}).get('runs', []) or vr.get('longBylineText', {}).get('runs', []) or vr.get('shortBylineText', {}).get('runs', [])
                        owner_name = "".join(r.get('text', '') for r in owner_runs)
                        owner_id = owner_runs[0].get('navigationEndpoint', {}).get('browseEndpoint', {}).get('browseId', '') if owner_runs else ""
                        if (owner_name or owner_id) and not ((target_cid and owner_id == target_cid) or (owner_keywords and any(k.lower() in owner_name.lower() for k in owner_keywords))):
                            return
                    t_runs = vr.get('title', {}).get('runs', [])
                    title = "".join(r.get('text', '') for r in t_runs) if t_runs else vr.get('title', {}).get('simpleText', '')
                    pub = (vr.get('publishedTimeText', {}).get('simpleText', '') or "".join(r.get('text', '') for r in vr.get('publishedTimeText', {}).get('runs', []))).replace('스트리밍 시간:', '').replace('최초 공개:', '').strip()
                    v_raw = vr.get('viewCountText', {}).get('simpleText', '') or "".join(r.get('text', '') for r in vr.get('viewCountText', {}).get('runs', []))
                    if '시청 중' in v_raw or '예정' in pub or not pub:
                        return
                    if title:
                        seen_vids.add(vid)
                        v_fmt = format_view_text(v_raw)
                        videos.append({
                            'vid': vid, 'title': f"[Shorts] {title}" if (is_short and not title.startswith('[Shorts]')) else title,
                            'link': f"https://www.youtube.com/watch?v={vid}", 'thumb': f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg",
                            'date': pub, 'views': v_fmt, 'views_num': parse_view_count_int(v_fmt), 'is_short': is_short, '_age_min': parse_ko_age_to_minutes(pub)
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
    rss_all, tab_long_vids, is_live = [], [], False
    b_url = "https://www.youtube.com/youtubei/v1/browse?prettyPrint=false"

    if cid.startswith('UC'):
        rss_all = fetch_channel_rss_videos(cid)
        if rss_all:
            is_live = True
        try:
            res = requests.post(b_url, json={"context": INNERTUBE_CONTEXT, "browseId": cid, "params": "EgZ2aWRlb3M="}, headers=COMMON_HEADERS, timeout=3.8)
            if res.status_code == 200:
                tabs = res.json().get('contents', {}).get('twoColumnBrowseResultsRenderer', {}).get('tabs', [])
                v_content, v_params = None, None
                for t in tabs:
                    tr = t.get('tabRenderer', {})
                    if tr.get('title', '') in ('동영상', 'Videos') or tr.get('endpoint', {}).get('commandMetadata', {}).get('webCommandMetadata', {}).get('url', '').endswith('/videos'):
                        v_content = tr.get('content')
                        v_params = tr.get('endpoint', {}).get('browseEndpoint', {}).get('params')
                        break
                scan_limit = max(24, max_vids + 12)
                if v_content:
                    tab_long_vids = extract_videos_from_innertube(v_content, scan_limit, force_long_only=True)
                elif v_params:
                    res2 = requests.post(b_url, json={"context": INNERTUBE_CONTEXT, "browseId": cid, "params": v_params}, headers=COMMON_HEADERS, timeout=3.8)
                    if res2.status_code == 200:
                        for t2 in res2.json().get('contents', {}).get('twoColumnBrowseResultsRenderer', {}).get('tabs', []):
                            if t2.get('tabRenderer', {}).get('content'):
                                tab_long_vids.extend(extract_videos_from_innertube(t2['tabRenderer']['content'], scan_limit, force_long_only=True))
                if tab_long_vids:
                    is_live = True
        except Exception:
            pass

    pool = (rss_all + tab_long_vids) if mode == 'ALL_LATEST' else ([v for v in rss_all if not v.get('is_short')] + tab_long_vids)
    vids = deduplicate_and_sort_videos(pool, max_count=max_vids, reject_older_than_months=max_months)

    if mode != 'ALL_LATEST' and len(vids) < max_vids and ch.get('search_query'):
        try:
            res_s = requests.post("https://www.youtube.com/youtubei/v1/search?prettyPrint=false", json={"context": INNERTUBE_CONTEXT, "query": ch['search_query'], "params": "CAI="}, headers=COMMON_HEADERS, timeout=3.5)
            if res_s.status_code == 200:
                found_s = extract_videos_from_innertube(res_s.json(), 25, owner_keywords=ch.get('owner_keywords'), target_cid=cid, force_long_only=True)
                if found_s:
                    is_live = True
                pool.extend(found_s)
                vids = deduplicate_and_sort_videos(pool, max_count=max_vids, reject_older_than_months=max_months)
        except Exception:
            pass

    if len(vids) < min(4, max_vids):
        for fb in ch.get('fallback', []):
            age_m = parse_ko_age_to_minutes(fb['date'])
            pool.append({
                'vid': fb['vid'], 'title': fb['title'], 'link': f"https://www.youtube.com/watch?v={fb['vid']}",
                'thumb': f"https://i.ytimg.com/vi/{fb['vid']}/mqdefault.jpg", 'date': format_minutes_to_ko_date(age_m),
                'views': fb['views'], 'views_num': parse_view_count_int(fb['views']), 'is_short': fb.get('is_short', False), '_age_min': age_m
            })
        vids = deduplicate_and_sort_videos(pool, max_count=max_vids, reject_older_than_months=max_months)

    return {'key': ch['key'], 'name': ch['name'], 'group': ch['group'], 'handle': ch['handle'], 'videos': vids[:max_vids], 'is_live': is_live, 'mode': mode, 'max_videos': max_vids}

def fetch_ryd_stats(vid):
    try:
        res = requests.get(f"https://returnyoutubedislikeapi.com/votes?videoId={vid}", headers={'User-Agent': COMMON_HEADERS['User-Agent'], 'Accept': 'application/json'}, timeout=2.5)
        if res.status_code == 200:
            d = res.json()
            return vid, {
                'ok': True, 'likes': int(d.get('likes') or 0), 'dislikes': int(d.get('dislikes') or 0),
                'rawLikes': int(d.get('rawLikes') or 0), 'rawDislikes': int(d.get('rawDislikes') or 0),
                'rating': round(float(d.get('rating') or 0), 2), 'viewCount': int(d.get('viewCount') or 0)
            }
    except Exception:
        pass
    return vid, {'ok': False, 'likes': 0, 'dislikes': 0, 'rawLikes': 0, 'rawDislikes': 0, 'rating': 0, 'viewCount': 0}

def fetch_youtube_hot_search():
    videos, seen_vids = [], set()
    try:
        res = requests.post("https://www.youtube.com/youtubei/v1/search?prettyPrint=false", json={"context": INNERTUBE_CONTEXT, "query": "백종원 더본코리아 벌금형 모욕죄", "params": "CAI="}, headers=COMMON_HEADERS, timeout=3.5)
        if res.status_code == 200:
            def walk(obj):
                if len(videos) >= 24: return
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
                            ch_name = owner_runs[0].get('text', '유튜브') if owner_runs else '유튜브'
                            pub = (vr.get('publishedTimeText', {}).get('simpleText', '') or "".join(r.get('text', '') for r in vr.get('publishedTimeText', {}).get('runs', []))).replace('스트리밍 시간:', '').replace('최초 공개:', '').strip()
                            v_raw = vr.get('viewCountText', {}).get('simpleText', '') or "".join(r.get('text', '') for r in vr.get('viewCountText', {}).get('runs', []))
                            if '시청 중' in v_raw or '예정' in pub or not pub:
                                return
                            seen_vids.add(vid)
                            v_fmt = format_view_text(v_raw)
                            videos.append({
                                'vid': vid, 'title': title, 'channel': ch_name, 'link': f"https://www.youtube.com/watch?v={vid}",
                                'thumb': f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg", 'date': pub, 'views': v_fmt,
                                'views_num': parse_view_count_int(v_fmt), '_age_min': parse_ko_age_to_minutes(pub)
                            })
                    else:
                        for v in obj.values(): walk(v)
                elif isinstance(obj, list):
                    for it in obj: walk(it)
            walk(res.json())
    except Exception:
        pass
    return deduplicate_and_sort_videos(videos, max_count=10, reject_older_than_months=3)

# --- 5. V23 HTML 조립 ---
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
            </li>"""
    else:
        disc_html = "<li class='feed-row'><a href='https://dart.fss.or.kr/' target='_blank' style='color:#64748b;'>최근 신규 공시 없음 (DART 바로가기 ↗)</a></li>"

    css_code = load_asset("style.css")
    js_code = load_asset("app.js")

    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="referrer" content="strict-origin-when-cross-origin">
    <title>THEBORN OSINT COMMAND · V23</title>
    <style>{css_code}</style>
</head>
<body>
<div class="app-shell">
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
            <div class="brand-ver">OSINT PRO V23 · NEWS DESK</div>
        </div>

        <nav class="nav-menu">
            <button class="nav-btn active" data-view="overview" onclick="switchView('overview')">
                <span>🏛️ 통합 상황실</span><span class="nav-count">1</span>
            </button>
            <button class="nav-btn" data-view="news" onclick="switchView('news')">
                <span>📰 뉴스 인텔 데스크</span><span class="nav-count" id="navNewsCount">0</span>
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

    <div class="main-stage">
        <header class="command-header">
            <div class="search-shell">
                <span style="color:var(--muted);">🔍</span>
                <input type="text" id="quickSearchInput" placeholder="뉴스 제목·리드문 + 골갤 + 천안문 통합 즉시 검색..." oninput="applyQuickSearch(this.value)">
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
                        <div class="kpi-top"><span>🥊 12R RYD 배틀 (오재나 vs 백종원)</span><span id="kpiBattleScoreTag" style="color:var(--amber);">전장 ↗</span></div>
                        <div class="kpi-main" id="kpiRydMain">집계중...</div>
                        <div class="kpi-sub"><span id="kpiRydSub">RYD 표본 긍정률 대결</span><span id="kpiRydViewsSub" style="color:var(--amber);"></span></div>
                    </div>
                    <div class="kpi-card k-red" style="cursor:pointer;" onclick="switchView('news')">
                        <div class="kpi-top"><span>⚖️ 뉴스 여론 (리스크 · 쉴드 · 언플)</span><span id="kpiNewsTotal">0건</span></div>
                        <div class="kpi-main" id="kpiRiskPct">0% : 0%</div>
                        <div class="mini-bar">
                            <div id="kpiRiskBar" style="background:var(--red); width:40%; transition:0.3s;"></div>
                            <div id="kpiShieldBar" style="background:var(--purple); width:20%; transition:0.3s;"></div>
                            <div id="kpiPrBar" style="background:var(--amber); width:40%; transition:0.3s;"></div>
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
                            <span class="panel-title">📰 최신 뉴스 (리드문 · 원문리더)</span>
                            <button class="btn" style="padding:3px 8px; font-size:0.75em;" onclick="switchView('news')">인텔데스크 ↗</button>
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

            <!-- VIEW 2: 📰 V23 뉴스 인텔리전스 데스크 (이중 분류 + 리드문 + 본문 리더) -->
            <section id="view-news" class="view-section">
                <div class="panel" style="margin-bottom:14px;">
                    <div class="panel-head" style="margin-bottom:10px;">
                        <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
                            <span class="panel-title">📰 V23 뉴스 인텔리전스 데스크</span>
                            <span style="font-size:0.76em; color:var(--muted);">제목+리드문 통합 판독 · [📖 본문 훑기]로 원문 논조 즉시 검증</span>
                        </div>
                        <div style="display:flex; gap:6px; flex-wrap:wrap;">
                            <div class="tab-pills">
                                <button id="btnNewsModeDesk" class="tab-pill active" onclick="setNewsLayout('DESK')">📖 리더 분할 데스크</button>
                                <button id="btnNewsModeSplit" class="tab-pill" onclick="setNewsLayout('SPLIT')">⚔️ 팩트 vs 쉴드·언플</button>
                            </div>
                            <button class="btn btn-gold" onclick="toggleDrawer('newsKwDrawer')">⚙️ 감시라인·키워드</button>
                        </div>
                    </div>

                    <!-- 논조 3단 미터 -->
                    <div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:8px; font-size:0.8em; font-weight:700; margin-bottom:5px;">
                        <span id="ratioRiskText" style="color:var(--red);">🚨 팩트·리스크 0%</span>
                        <span id="ratioShieldText" style="color:var(--purple);">🎭 쉴드·물타기 0%</span>
                        <span id="ratioPrText" style="color:var(--amber);">🎺 홍보·언플 0%</span>
                        <span id="ratioGenText" style="color:var(--cyan);">📰 중립·단신 0건</span>
                    </div>
                    <div class="mini-bar" style="height:8px; margin-bottom:12px;">
                        <div id="newsRiskBar" style="background:var(--red); width:40%; transition:0.3s;"></div>
                        <div id="newsShieldBar" style="background:var(--purple); width:20%; transition:0.3s;"></div>
                        <div id="newsPrBar" style="background:var(--amber); width:40%; transition:0.3s;"></div>
                    </div>

                    <!-- 2단 필터 바: 이슈 토픽 + 논조 -->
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
                        </div>
                    </div>

                    <!-- 키워드·감시 기자 관리 드로어 -->
                    <div id="newsKwDrawer" class="drawer-panel" style="margin-top:12px; margin-bottom:0;">
                        <div style="font-size:0.78em; color:var(--sub); margin-bottom:10px;">
                            💡 V23부터는 오분류를 일으키던 자동 단어 학습을 끄고, <b>개별 기사 수동 판정 + 아래 4종 키워드 사전</b>으로만 정확하게 판독합니다.
                        </div>
                        <div class="grid-2" style="gap:12px;">
                            <div>
                                <div style="font-size:0.78em; color:var(--red); font-weight:700; margin-bottom:5px;">🚨 팩트·리스크 키워드</div>
                                <div class="kw-input-row">
                                    <input type="text" id="inputRiskKw" class="kw-input" placeholder="리스크 단어 추가 (쉼표 구분)" onkeydown="if(event.key==='Enter') addNewsKw('RISK')">
                                    <button class="btn btn-red" onclick="addNewsKw('RISK')">+</button>
                                </div>
                                <div id="tagsRisk" class="kw-tag-wrap"></div>
                            </div>
                            <div>
                                <div style="font-size:0.78em; color:var(--purple); font-weight:700; margin-bottom:5px;">🎭 쉴드·물타기 감시 라인 (기자·코너·프레임)</div>
                                <div class="kw-input-row">
                                    <input type="text" id="inputShieldKw" class="kw-input" placeholder="예: 최훈민, Oh!쎈 이슈, 음모론" onkeydown="if(event.key==='Enter') addNewsKw('SHIELD')">
                                    <button class="btn btn-purple" onclick="addNewsKw('SHIELD')">+</button>
                                </div>
                                <div id="tagsShield" class="kw-tag-wrap"></div>
                            </div>
                            <div>
                                <div style="font-size:0.78em; color:var(--amber); font-weight:700; margin-bottom:5px;">🎺 홍보·언플 키워드</div>
                                <div class="kw-input-row">
                                    <input type="text" id="inputPrKw" class="kw-input" placeholder="홍보·보도자료 단어 추가" onkeydown="if(event.key==='Enter') addNewsKw('PR')">
                                    <button class="btn btn-gold" onclick="addNewsKw('PR')">+</button>
                                </div>
                                <div id="tagsPr" class="kw-tag-wrap"></div>
                            </div>
                            <div>
                                <div style="font-size:0.78em; color:var(--muted); font-weight:700; margin-bottom:5px;">🚫 스팸 제외 단어</div>
                                <div class="kw-input-row">
                                    <input type="text" id="inputSpamKw" class="kw-input" placeholder="제외 단어" onkeydown="if(event.key==='Enter') addNewsKw('SPAM')">
                                    <button class="btn" onclick="addNewsKw('SPAM')">+</button>
                                </div>
                                <div id="tagsSpam" class="kw-tag-wrap"></div>
                            </div>
                        </div>
                        <div style="display:flex; justify-content:space-between; margin-top:8px; padding-top:8px; border-top:1px dashed var(--line);">
                            <button class="btn" onclick="resetNewsDefault()">↺ 뉴스 사전·수동판정 초기화</button>
                            <button class="btn btn-cyan" onclick="copyAllPythonConfig()">📋 파이썬 설정 코드 복사</button>
                        </div>
                    </div>
                </div>

                <!-- 모드 1: 📖 리더 분할 데스크 (좌: 리드문 기사 피드 / 우: 본문 리더 & 논조 분석기) -->
                <div id="newsDeskBoard" class="news-desk-grid">
                    <div class="panel">
                        <div class="panel-head">
                            <span class="panel-title">📋 수집 기사 피드 (제목 + 본문 리드문)</span>
                            <span class="badge b-gen" id="deskCountBadge">0건</span>
                        </div>
                        <ul id="newsDeskList" class="feed-list" style="max-height:740px;"></ul>
                    </div>

                    <div class="panel reader-pane" id="newsReaderPane">
                        <div id="readerEmptyState" class="reader-empty">
                            <div style="font-size:2.1em; margin-bottom:10px;">📖</div>
                            <div style="font-weight:700; color:#fff; margin-bottom:6px;">원클릭 본문 리더 대기 중</div>
                            <div style="font-size:0.82em; color:var(--muted); line-height:1.6;">
                                왼쪽 기사 목록에서 <b>[📖 본문 훑기]</b> 버튼을 누르면<br>
                                광고·팝업 없이 원문 텍스트와 기자명,<br>
                                본문 내 <b>리스크·쉴드·언플 키워드 밀도</b>를 즉시 분석해 띄워줍니다.
                            </div>
                        </div>
                        <div id="readerContentBox" style="display:none;"></div>
                    </div>
                </div>

                <!-- 모드 2: ⚔️ 팩트 vs 쉴드·언플 양면 대결 -->
                <div id="newsSplitBoard" class="grid-2" style="display:none;">
                    <div class="panel" style="border-color:rgba(255,77,109,0.35);">
                        <div class="panel-head">
                            <span class="panel-title" style="color:var(--red);">🚨 팩트 · 사법제재 · 리스크</span>
                            <span class="badge b-risk" id="splitRiskBadge">0건</span>
                        </div>
                        <ul id="newsColRisk" class="feed-list" style="max-height:700px;"></ul>
                    </div>
                    <div class="panel" style="border-color:rgba(192,132,252,0.4);">
                        <div class="panel-head">
                            <span class="panel-title" style="color:var(--purple);">🎭 쉴드·물타기 · 🎺 자본언플</span>
                            <div style="display:flex; gap:6px; align-items:center;">
                                <label style="font-size:0.76em; color:var(--muted); cursor:pointer; display:flex; align-items:center; gap:4px;">
                                    <input type="checkbox" id="chkIncludeGenInRight" onchange="renderAllNewsViews()"> 중립 포함
                                </label>
                                <span class="badge b-purple" id="splitPrBadge">0건</span>
                            </div>
                        </div>
                        <ul id="newsColPr" class="feed-list" style="max-height:700px;"></ul>
                    </div>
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

class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        qs = parse_qs(parsed.query)

        # 📖 V23 원클릭 본문 리더 API 엔드포인트
        if qs.get('action', [''])[0] == 'read':
            target_url = qs.get('url', [''])[0]
            fallback_title = qs.get('title', [''])[0]
            result = fetch_article_reader_json(target_url, fallback_title)
            self.send_response(200)
            self.send_header('Content-type', 'application/json; charset=utf-8')
            self.end_headers()
            self.wfile.write(json.dumps(result, ensure_ascii=False).encode('utf-8'))
            return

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
    print("✅ theborn_dashboard.html V23 (뉴스 인텔 데스크) 생성 완료!")
