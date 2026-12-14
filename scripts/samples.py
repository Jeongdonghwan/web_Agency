"""업종별 예시 홈페이지 — static/sample/<id>/index.html 은 업종마다 따로 디자인한 단독 페이지다(손으로 만든다).
이 스크립트는 그 페이지를 찍어 히어로 벽·갤러리 썸네일과 목록(data/samples.json)만 만든다(law_prj/scripts/samples.py 와 같은 방식).
상호·전화번호는 ○○ 로 가리고, 페이지마다 <meta name="robots" content="noindex">.
페이지는 스플래시·스크롤 등장 효과가 있는 메인 홈 시연이라, 찍을 때는 ?shot=1 로 열어 최종 상태를 찍는다.

  python -I -X utf8 scripts/samples.py  → static/sample/thumb/<id>.jpg(PC 첫 화면) + static/sample/m/<id>.jpg(모바일 1500px) + data/samples.json
"""
import functools, http.server, json, os, sys, threading
from playwright.sync_api import sync_playwright
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUB = os.path.join(ROOT, 'static')
OUT = os.path.join(PUB, 'sample')

# id, 라벨(업종), 카드 제목, 한 줄 후킹
S = [
    ('interior', '인테리어', '인테리어 홈페이지 + 블로그', '욕실·주방 공사 질문을 글로 답해 두는 시공사 홈페이지'),
    ('cafe', '카페', '카페 홈페이지 + 블로그', '원두 이야기와 매장 소식이 쌓이는 로스터리 홈페이지'),
    ('tax', '세무회계', '세무회계 홈페이지 + 블로그', '신고 시기마다 찾는 세금 질문에 먼저 답하는 사무소'),
    ('moving', '이사', '이사 홈페이지 + 블로그', '이사 준비 질문을 글로 풀어 두고 견적 전화로'),
    ('cleaning', '입주청소', '입주청소 홈페이지 + 블로그', '공간별 청소 범위와 준비 글이 함께 있는 홈페이지'),
    ('sofa', '소파 리폼', '소파 리폼 홈페이지 + 블로그', '가죽·원단·방석 고민을 글로 답하는 공방 홈페이지'),
]
NOFX = "document.querySelectorAll('body *').forEach(e=>{if(getComputedStyle(e).position==='fixed')e.style.display='none'})"
CALM = '*{animation:none!important;transition:none!important}'

Q = type('Q', (http.server.SimpleHTTPRequestHandler,), {'log_message': lambda *a: None})
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=PUB))
threading.Thread(target=srv.serve_forever, daemon=True).start()
for d in ('thumb', 'm'):
    os.makedirs(os.path.join(OUT, d), exist_ok=True)
only = sys.argv[1:]  # 특정 id만 다시 찍을 때: python -I -X utf8 scripts/samples.py cafe tax


def shot(pg, url, png):
    pg.goto(url, wait_until='networkidle')
    pg.add_style_tag(content=CALM)
    pg.evaluate(NOFX)
    pg.wait_for_timeout(400)
    pg.screenshot(path=png)
    return pg.evaluate('document.documentElement.scrollWidth')


meta = []
with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome')
    pg = b.new_page(viewport={'width': 1280, 'height': 820})
    mp = b.new_page(viewport={'width': 390, 'height': 1500}, device_scale_factor=1)
    for sid, label, title, hook in S:
        meta.append({'id': sid, 'mobile': f'/static/sample/m/{sid}.jpg', 'href': f'/sample/{sid}/', 'img': f'/static/sample/thumb/{sid}.jpg', 'label': label, 'title': title, 'hook': hook})
        if only and sid not in only:
            continue
        url = f'http://127.0.0.1:{srv.server_port}/sample/{sid}/?shot=1'  # ?shot=1: 스플래시를 건너뛰고 등장 효과를 끝난 상태로
        png = os.path.join(OUT, 'thumb', sid + '.png')
        shot(pg, url, png)
        Image.open(png).convert('RGB').resize((800, 513), Image.LANCZOS).save(png[:-4] + '.jpg', quality=80, optimize=True)
        os.remove(png)
        mpng = os.path.join(OUT, 'm', sid + '.png')
        sw = shot(mp, url, mpng)
        Image.open(mpng).convert('RGB').save(mpng[:-4] + '.jpg', quality=74, optimize=True)
        os.remove(mpng)
        print(sid, os.path.getsize(png[:-4] + '.jpg') // 1024, 'KB', '' if sw <= 390 else f'!! 모바일 가로 넘침 {sw}px')
    b.close()
srv.shutdown()
os.makedirs(os.path.join(ROOT, 'data'), exist_ok=True)
with open(os.path.join(ROOT, 'data', 'samples.json'), 'w', encoding='utf-8') as f:
    json.dump(meta, f, ensure_ascii=False, indent=1)
