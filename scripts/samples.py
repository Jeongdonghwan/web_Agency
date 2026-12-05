"""분야별 예시 페이지 — static/sample/<id>/index.html 은 분야마다 따로 디자인한 단독 페이지다(손으로 만든다).
이 스크립트는 그 페이지를 찍어 메인 갤러리 썸네일과 목록(data/samples.json)만 만든다(jd8_web_prj/scripts/samples.py 와 같은 방식).
사무소명·전화번호는 ○○ 로 가리고, 검색엔진에는 내보내지 않는다(X-Robots-Tag noindex + robots Disallow /sample/).

  python -I -X utf8 scripts/samples.py  → static/sample/thumb/<id>.jpg(PC 첫 화면) + static/sample/m/<id>.jpg(모바일 1500px) + data/samples.json
"""
import functools, http.server, json, os, threading
from playwright.sync_api import sync_playwright
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUB = os.path.join(ROOT, 'static')
OUT = os.path.join(PUB, 'sample')

# id, 라벨(분야), 카드 제목, 한 줄 후킹
S = [
    ('divorce', '이혼', '이혼변호사 전국 상담 페이지', "'지역 + 이혼변호사' 검색마다 상담 예약으로"),
    ('criminal', '형사', '형사변호사 전국 상담 페이지', '조사 통보를 받고 검색한 의뢰인이 바로 전화'),
    ('traffic', '교통사고', '교통사고 전국 상담 페이지', '합의 전에 알아보는 의뢰인을 먼저 만납니다'),
    ('inherit', '상속', '상속 전국 상담 페이지', '기한을 검색한 유족이 읽고 바로 상담 신청'),
    ('hoesaeng', '개인회생', '개인회생 전국 상담 페이지', "'지역 + 개인회생' 검색어마다 이런 페이지가 하나씩"),
    ('beopmusa', '법무사', '법무사 등기 전국 안내 페이지', '등기·내용증명을 찾는 의뢰인이 서류부터 확인'),
    ('haengjeongsa', '행정사', '행정사 전국 상담 페이지', '비자·인허가를 검색한 의뢰인이 사무소까지'),
    ('semusa', '세무사', '세무사 전국 상담 페이지', '신고 시기마다 검색하는 사장님을 만납니다'),
    ('nomusa', '노무사', '노무사 전국 상담 페이지', '산재·해고를 검색한 근로자가 바로 상담'),
]

Q = type('Q', (http.server.SimpleHTTPRequestHandler,), {'log_message': lambda *a: None})
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=PUB))
threading.Thread(target=srv.serve_forever, daemon=True).start()
for d in ('thumb', 'm'):
    os.makedirs(os.path.join(OUT, d), exist_ok=True)
meta = []
with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome')
    pg = b.new_page(viewport={'width': 1280, 'height': 820})
    for sid, label, title, hook in S:
        url = f'http://127.0.0.1:{srv.server_port}/sample/{sid}/'
        pg.goto(url, wait_until='networkidle')
        pg.add_style_tag(content='*{animation:none!important;transition:none!important}')
        pg.evaluate("document.querySelectorAll('body *').forEach(e=>{if(getComputedStyle(e).position==='fixed')e.style.display='none'})")
        pg.wait_for_timeout(400)
        png = os.path.join(OUT, 'thumb', sid + '.png')
        pg.screenshot(path=png)
        Image.open(png).convert('RGB').resize((800, 513), Image.LANCZOS).save(png[:-4] + '.jpg', quality=78, optimize=True)
        os.remove(png)
        mp = b.new_page(viewport={'width': 390, 'height': 1500}, device_scale_factor=1)
        mp.goto(url, wait_until='networkidle')
        mp.add_style_tag(content='*{animation:none!important;transition:none!important}')
        mp.evaluate("document.querySelectorAll('body *').forEach(e=>{if(getComputedStyle(e).position==='fixed')e.style.display='none'})")
        mp.wait_for_timeout(400)
        mpng = os.path.join(OUT, 'm', sid + '.png')
        mp.screenshot(path=mpng)
        Image.open(mpng).convert('RGB').save(mpng[:-4] + '.jpg', quality=72, optimize=True)
        os.remove(mpng); mp.close()
        meta.append({'id': sid, 'mobile': f'/static/sample/m/{sid}.jpg', 'href': f'/sample/{sid}/', 'img': f'/static/sample/thumb/{sid}.jpg', 'label': label, 'title': title, 'hook': hook})
        print(sid, os.path.getsize(png[:-4] + '.jpg') // 1024, 'KB')
    b.close()
srv.shutdown()
json.dump(meta, open(os.path.join(ROOT, 'data', 'samples.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
