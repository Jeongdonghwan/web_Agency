"""법률·전문직 사무소 홈페이지 제작 안내 사이트 (law.jd8.co.kr). 페이지를 파일로 만들지 않고 요청 때 조합기로 그린다.
실행: python app.py (로컬 5089) / 서버: gunicorn app:app
.env: SITE_URL, LAUNCH(오픈일 YYYY-MM-DD — 없으면 전부 열림), ADMIN_PW(상담 신청 내역 보기)"""
import datetime
import json
import os
import sqlite3
from email.utils import format_datetime
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote
from xml.sax.saxutils import escape

from flask import Flask, Response, abort, redirect, render_template, request, send_file, send_from_directory

import og
from compose import ANGLES, BRAND, KAKAO, LABEL, TEL, UPDATED, compose, h, j, kw_of, load, pick, polite, shuffle, slug_of

HERE = Path(__file__).parent
for line in (HERE / ".env").read_text(encoding="utf-8").splitlines() if (HERE / ".env").exists() else []:
    if "=" in line and not line.startswith("#"):
        os.environ.setdefault(*[x.strip() for x in line.split("=", 1)])
SITE = os.environ.get("SITE_URL", "https://law.jd8.co.kr").rstrip("/")
LAUNCH = os.environ.get("LAUNCH")
WAVES = (0, 2, 4, 6)  # 오픈일부터 며칠 뒤에 여는지 — 7일 안에 네 번(25→50→75→100%)
PER_MAP = 10000
NAME = "전문직 웹페이지 대량제작"
A = [a for a, _ in ANGLES]

app = Flask(__name__)
app.config["JSON_AS_ASCII"] = False
app.jinja_env.globals["j"] = j
D = load()
PAGES = {slug_of(a, i, g): (a, i, g) for a in D["areas"] for i in D["inds"] for g in A}
CATS = {}
for _i in D["inds"]:
    CATS.setdefault(_i["cat"], []).append(_i)
AREA_SLUG = {a["label"].replace(" ", "-"): a for a in D["areas"]}


def today():
    return (datetime.datetime.utcnow() + datetime.timedelta(hours=9)).date()


def is_open(slug):
    if not LAUNCH:
        return True
    return today() >= datetime.date.fromisoformat(LAUNCH) + datetime.timedelta(days=WAVES[h(slug) % 4])


def url(path):
    return SITE + quote(path)


def u_ind(i):
    return f'/분야/{i["name"]}/'


def u_sido(s):
    return f'/지역/{s["name"]}/'


def u_area(a):
    return f'/지역/{a["sido"]["name"]}/{a["label"].replace(" ", "-")}/'


def ld(*blocks):
    return json.dumps(list(blocks), ensure_ascii=False).replace("</", "<\\/")


def crumbs(*items):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": n, "name": name, "item": url(path)} for n, (name, path) in enumerate(items, 1)]}


def faq_ld(faq):
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}


def item_list(name, items):
    """items: [(이름, 경로, og 경로)]"""
    return {"@context": "https://schema.org", "@type": "ItemList", "name": name, "itemListElement": [
        {"@type": "ListItem", "position": n, "name": t, "url": url(p), "image": SITE + img} for n, (t, p, img) in enumerate(items, 1)]}


def meta(title, desc, path, og_kw, og_slug):
    return {"title": title, "desc": desc, "canonical": url(path), "og": SITE + og.card_path(og_slug, og_kw)}


def page_links(triples):
    """[(area, ind, angle)] → 열린 페이지만 [(글자, 경로, og)]"""
    out = []
    for a, i, g in triples:
        s = slug_of(a, i, g)
        if is_open(s):
            out.append((kw_of(a, i, g), f"/{s}/", og.card_path(s, s.replace("-", " "))))
    return out


@app.context_processor
def common():
    return {"BRAND": BRAND, "NAME": NAME, "TEL": TEL, "KAKAO": KAKAO, "UPDATED": UPDATED, "SITE": SITE, "sidos": D["sidos"]}


@app.get("/")
def home():
    feat = page_links([(pick(D["areas"], i["name"] + g), i, g) for k, i in enumerate(D["inds"]) for g in [A[k % 3]]])
    faq = [("법률·전문직 홈페이지 제작 비용은 얼마인가요?", "홈페이지는 30만원부터입니다. 지역 페이지를 붙이면 지역 수와 분야 수에 따라 따로 견적을 드립니다."),
           ("제작 기간은 얼마나 걸리나요?", "평균 7일입니다. 분야 설명과 상담 방식 자료가 준비돼 있으면 진행이 수월합니다."),
           ("변호사·법무사 광고 기준에 맞춰 만드나요?", "네, 분야별 광고 기준에 맞춰 문구를 씁니다. 결과를 약속하는 문장이나 확인할 수 없는 사례는 넣지 않고, 공개 전에 사무소에서 전체 문구를 확인하시길 권합니다."),
           ("검색 순위를 보장하나요?", "아닙니다. 순위는 검색엔진이 정하므로 보장하지 않습니다. 페이지를 등록하고 수집되는지 확인하는 일까지 맡습니다.")]
    title = f"전문직 웹페이지 대량제작 전국에서 의뢰를 수임하세요 | {BRAND}"
    desc = "변호사·법무사·세무사 사무소를 '지역 + 분야' 검색어마다 페이지로 만들어 전국에서 의뢰를 받게 합니다. 30만원부터·평균 7일"
    org = {"@context": "https://schema.org", "@type": "Organization", "name": BRAND, "url": SITE, "telephone": TEL}
    web = {"@context": "https://schema.org", "@type": "WebSite", "name": f"{BRAND} {NAME}", "url": SITE}
    demo = [(f'{a} {x["searches"][0]}', i["name"], x["name"], polite(x["note"])) for a, n in
            [("수원", "이혼변호사"), ("부산", "개인회생"), ("대전", "형사변호사"), ("인천", "법무사"), ("대구", "세무사"), ("천안", "노무사")]
            for i in [D["ind"][n]] for x in [i["services"][1]]]
    return render_template("home.html", samples=SAMPLES, serp=SERP, demo=demo, m=meta(title, desc, "/", "전문직 웹페이지 대량제작", "home"), faq=faq, feat=feat,
                           cats=CATS, n_ind=len(D["inds"]), n_area=len(D["areas"]), n_page=len(PAGES),
                           tiles=[a["label"].split()[-1] for a in D["sido"]["경기"]["areas"]][:20],
                           jsonld=ld(org, web, faq_ld(faq), item_list("분야·지역별 전문직 웹페이지 대량제작 안내", feat)))


@app.get("/<slug>/")
def page(slug):
    if slug not in PAGES or not is_open(slug):
        abort(404)
    area, ind, g = PAGES[slug]
    p = compose(area, ind, g)
    sd = area["sido"]
    same = shuffle([i for i in CATS[ind["cat"]] if i is not ind], slug)[:4]
    other = shuffle([i for i in D["inds"] if i["cat"] != ind["cat"]], slug)[:3]
    near = shuffle([a for a in sd["areas"] if a["label"] != area["label"]], slug)[:5]
    far = shuffle([a for a in D["areas"] if a["sido"] is not sd], slug)[:2]
    rel_ind = page_links([(area, i, g) for i in same + other])
    rel_area = page_links([(dict(a, sido=sd), ind, g) for a in near] + [(a, ind, g) for a in far])
    rel_ang = page_links([(area, ind, x) for x in A if x != g])
    hubs = [(f'{ind["name"]} 홈페이지 제작 전국 지역 보기', u_ind(ind)), (f'{area["label"]} 전문직 웹페이지 대량제작 분야 보기', u_area(area)),
            (f'{sd["name"]} 전문직 웹페이지 대량제작 {sd["unit"]} 보기', u_sido(sd)), ("전문직 웹페이지 대량제작 자주 묻는 질문", "/qna/")]
    svc = {"@context": "https://schema.org", "@type": "Service", "name": p["kw"], "description": p["desc"], "url": url(f"/{slug}/"),
           "dateModified": UPDATED, "areaServed": area["label"], "serviceType": f'{ind["name"]} {LABEL[g]}',
           "provider": {"@type": "Organization", "name": BRAND, "telephone": TEL, "url": SITE}}
    bc = crumbs(("홈", "/"), (sd["name"], u_sido(sd)), (area["label"], u_area(area)), (p["kw"], f"/{slug}/"))
    by = {x["name"]: x for x in ind["services"]}
    rows = [(x, f'{area["label"]} {by[x]["searches"][0]}', polite(by[x]["note"])) for x in p["S"] if x in by]
    return render_template("page.html", p=p, rows=rows, m=meta(p["title"], p["desc"], f"/{slug}/", p["kw"], slug), area=area, ind=ind, sd=sd,
                           rel_ind=rel_ind, rel_area=rel_area, rel_ang=rel_ang, hubs=hubs, u_sido=u_sido(sd), u_area=u_area(area),
                           jsonld=ld(svc, bc, faq_ld(p["faq"]), item_list(f'{p["kw"]} 관련 안내', rel_ind + rel_area + rel_ang)))


def hub(kw, sub, desc, path, cat, paras, lists, faq, trail):
    head = f"{kw} {sub}"
    title = f"{head} | {BRAND}" if len(f"{head} | {BRAND}") <= 40 else head
    items = [x for _, links in lists for x in links if len(x) == 3][:30]
    blocks = [crumbs(("홈", "/"), *trail), faq_ld(faq)] + ([item_list(kw, items)] if items else [])
    return render_template("hub.html", kw=kw, sub=sub, cat=cat, paras=paras, lists=lists, faq=faq,
                           m=meta(title, desc[:80], path, kw, path.strip("/").replace("/", "-") or "hub"), jsonld=ld(*blocks))


HUB_FAQ = [("비용은 얼마인가요?", "홈페이지는 30만원부터입니다. 지역 페이지는 지역 수와 분야 수에 따라 따로 견적을 드립니다."),
           ("제작 기간은 얼마나 걸리나요?", "평균 7일입니다. 분야 설명과 상담 방식 자료가 준비돼 있으면 진행이 수월합니다."),
           ("검색 순위를 보장하나요?", "아닙니다. 순위는 검색엔진이 정하므로 보장하지 않습니다."),
           ("상담은 어떻게 받나요?", f"세 가지 방법이 있습니다. 상담 신청서, 카카오톡 채널, 전화 {TEL} 가운데 편한 쪽으로 연락하시면 됩니다.")]


@app.get("/분야/")
def ind_index():
    lists = [(c, [(i["name"], u_ind(i)) for i in inds]) for c, inds in CATS.items()]
    paras = [f"법률·전문직 홈페이지 제작 안내를 분야별로 나눠 두었습니다. 변호사, 법무·등기·공증, 세무·회계·노무, 회생·파산 {len(CATS)}개 묶음 {len(D['inds'])}개 분야입니다.",
             "분야를 고르면 그 분야 의뢰인이 쓰는 검색어와 메뉴 구성, 지켜야 할 광고 기준, 지역별 안내를 볼 수 있습니다.",
             "홈페이지는 30만원부터, 평균 7일에 만들고 지역 페이지는 수에 따라 따로 견적을 드립니다."]
    return hub("분야별 전문직 웹페이지 대량제작", f"{len(D['inds'])}개 분야 메뉴와 검색어 안내",
               f"분야별 전문직 웹페이지 대량제작 — 변호사·법무사·세무사·회생 등 {len(D['inds'])}개 분야의 메뉴 구성과 검색어 안내. 30만원부터, 상담 {TEL}",
               "/분야/", "분야", paras, lists, HUB_FAQ, [("분야", "/분야/")])


@app.get("/분야/<name>/")
def ind_hub(name):
    ind = D["ind"].get(name) or abort(404)
    S = [x["name"] for x in ind["services"] if x["name"] != name][:3]
    kw = f"{name} 홈페이지 제작"
    paras = [f"{j(kw, '은', '는')} {name} 의뢰인이 검색했을 때 도착할 사무소 홈페이지를 {S[0]}·{S[1]} 같은 분야 메뉴로 짜는 일입니다. 홈페이지는 30만원부터, 평균 7일에 만듭니다.",
             f"{name} 의뢰인이 사무소를 고르는 기준은 이렇습니다 — {polite(ind['decide'])} 문의가 느는 때도 있습니다 — {polite(ind['season'])}",
             f"{name} 분야에는 지켜야 할 표시 기준이 있습니다. {polite(ind['regulated'])} {BRAND}은 이 기준에 맞춰 문구를 씁니다."]
    lists = [(f'{s["name"]} {name} 홈페이지 제작', page_links([(dict(a, sido=s), ind, "hp") for a in s["areas"]])) for s in D["sidos"]]
    lists = [(t, links) for t, links in lists if links]
    return hub(kw, pick([f"{S[0]}·{S[1]} 메뉴와 지역 안내", "분야 메뉴 구성과 전국 지역 안내"], name),
               f"{kw} — {S[0]}·{S[1]} 분야 메뉴 구성과 전국 지역별 안내, 광고 기준에 맞춘 문구. 30만원부터·평균 7일, 상담 {TEL}",
               u_ind(ind), ind["cat"], paras, lists, HUB_FAQ, [("분야", "/분야/"), (kw, u_ind(ind))])


@app.get("/지역/")
def sido_index():
    lists = [(s["name"], [(a["label"], u_area(dict(a, sido=s))) for a in s["areas"]]) for s in D["sidos"]]
    paras = [f"법률·전문직 홈페이지 제작 안내를 전국 {len(D['areas'])}개 지역으로 나눠 두었습니다. 의뢰인은 지역 이름을 붙여 검색하므로 지역마다 검색어가 따로 생깁니다.",
             "지역을 고르면 그 지역 이름이 들어간 분야별 안내를 볼 수 있습니다."]
    return hub("지역별 전문직 웹페이지 대량제작", f"전국 {len(D['areas'])}개 지역 안내",
               f"지역별 전문직 웹페이지 대량제작 — 서울·경기·부산 등 전국 {len(D['areas'])}개 지역의 변호사·법무사·세무사 홈페이지 제작 안내. 상담 {TEL}",
               "/지역/", "지역", paras, lists, HUB_FAQ, [("지역", "/지역/")])


@app.get("/지역/<sido>/")
def sido_hub(sido):
    s = D["sido"].get(sido) or abort(404)
    kw = f"{sido} 전문직 웹페이지 대량제작"
    areas = [dict(a, sido=s) for a in s["areas"]]
    feat = page_links([(pick(areas, i["name"]), i, A[k % 3]) for k, i in enumerate(D["inds"])])
    paras = [f"{j(kw, '은', '는')} {s['full']}의 변호사·법무사·세무사 사무소가 지역 검색을 받도록 홈페이지와 지역 페이지를 만드는 일입니다.",
             f"{sido}에는 {len(areas)}개 {j(s['unit'], '이', '가')} 있고, 의뢰인은 {areas[0]['label']}·{areas[-1]['label']}처럼 {s['unit']} 이름을 붙여 검색합니다.",
             "홈페이지는 30만원부터, 평균 7일에 만들고 지역 페이지는 수에 따라 따로 견적을 드립니다."]
    lists = [(f'{sido} {s["unit"]}별 안내', [(a["label"], u_area(a)) for a in areas]), (f"{sido} 분야별 안내", feat)]
    return hub(kw, f"{len(areas)}개 {s['unit']} 분야별 안내",
               f"{kw} — {len(areas)}개 {s['unit']} 변호사·법무사·세무사·회생 분야별 홈페이지 제작 안내. 30만원부터·평균 7일, 상담 {TEL}",
               u_sido(s), "지역", paras, lists, HUB_FAQ, [("지역", "/지역/"), (kw, u_sido(s))])


@app.get("/지역/<sido>/<area>/")
def area_hub(sido, area):
    a = AREA_SLUG.get(area)
    if not a or a["sido"]["name"] != sido:
        abort(404)
    s, L = a["sido"], a["label"]
    kw = f"{L} 전문직 웹페이지 대량제작"
    nb = [x["label"].split()[-1] for x in shuffle([x for x in s["areas"] if x["label"] != L], L)][:3]
    paras = [f"{j(kw, '은', '는')} {L}의 변호사·법무사·세무사 사무소가 '{L} + 분야' 검색을 받도록 홈페이지와 지역 페이지를 만드는 일입니다.",
             f"{j(L, '은', '는')} {s['full']}에 속하고 {'·'.join(nb)} 등과 이웃합니다. 상담이 가능한 곳이라면 이웃 지역 페이지도 함께 붙일 수 있습니다.",
             f"홈페이지는 30만원부터, 평균 7일에 만듭니다. 아래에서 분야와 키워드를 고르면 {L} 의뢰인이 쓰는 검색어 기준으로 정리한 안내를 볼 수 있습니다."]
    lists = [(f"{L} {c} {LABEL[g]}", page_links([(a, i, g) for i in inds])) for g in A for c, inds in CATS.items()]
    lists = [(t, links) for t, links in lists if links]
    return hub(kw, "분야별 메뉴와 검색어 안내",
               f"{kw} — 변호사·법무사·세무사·회생 분야별 홈페이지 제작·마케팅·랜딩페이지 안내. 30만원부터·평균 7일, 상담 {TEL}",
               u_area(a), s["name"], paras, lists, HUB_FAQ, [(s["name"], u_sido(s)), (kw, u_area(a))])


QNA = json.loads((HERE / "data" / "qna.json").read_text(encoding="utf-8"))
SERP = [("이혼", "수원 이혼변호사", ["용인 양육권 상담", "화성 재산분할 변호사"]), ("형사", "대전 형사변호사", ["유성 음주운전 변호사", "세종 고소 대리"]),
        ("교통사고", "창원 교통사고 변호사", ["마산 보험사 합의 상담", "김해 교통사고 형사"]), ("상속", "강남 상속변호사", ["서초 유류분 상담", "송파 상속포기 기한"]),
        ("개인회생", "부산 개인회생", ["해운대 개인회생 비용", "김해 개인파산 절차"]), ("법무사", "인천 법무사", ["송도 부동산 등기", "부평 법인 설립 등기"]),
        ("행정사", "청주 행정사", ["청주 영업허가 대행", "충북 체류 비자 연장"]), ("세무사", "대구 세무사", ["수성구 종합소득세 신고", "대구 법인 기장"]),
        ("노무사", "천안 노무사", ["아산 산재 신청", "천안 부당해고 구제"])]  # 메인 '검색 결과 예시' 그림이 돌아가며 보여 주는 검색어
SAMPLES = json.loads((HERE / "data" / "samples.json").read_text(encoding="utf-8"))  # scripts/samples.py 가 만든다
QNA_BY = {q["slug"]: q for q in QNA}


@app.get("/qna/")
def qna_index():
    lists = [(g, [(q["q"], f'/qna/{q["slug"]}/') for q in QNA if q["group"] == g]) for g in dict.fromkeys(q["group"] for q in QNA)]
    paras = ["법률·전문직 사무소 홈페이지 제작을 알아보는 분이 자주 묻는 질문을 모았습니다. 질문을 누르면 답과 이유, 확인할 것을 볼 수 있습니다."]
    return hub("전문직 웹페이지 대량제작 자주 묻는 질문", "비용·기간·광고 기준",
               f"전문직 웹페이지 대량제작 자주 묻는 질문 — 비용, 기간, 광고 기준, 지역 페이지, 검색 등록까지 질문별로 답합니다. 상담 {TEL}",
               "/qna/", "Q&A", paras, lists, [(q["q"], q["a"][0]) for q in QNA[:4]], [("Q&A", "/qna/")])


@app.get("/qna/<slug>/")
def qna_page(slug):
    q = QNA_BY.get(slug) or abort(404)
    path = f"/qna/{slug}/"
    desc = q["a"][0] if 45 <= len(q["a"][0]) <= 80 else (q["a"][0] + f" 상담 {TEL}")[:80]
    more = [(x["q"], f'/qna/{x["slug"]}/') for x in QNA if x is not q][:6]
    feat = page_links([(pick(D["areas"], slug + i["name"]), i, A[k % 3]) for k, i in enumerate(shuffle(D["inds"], slug)[:6])])
    title = q["q"] if len(q["q"]) + len(BRAND) + 3 > 40 else f'{q["q"]} | {BRAND}'
    art = {"@context": "https://schema.org", "@type": "Article", "headline": q["q"], "datePublished": q["date"], "dateModified": UPDATED,
           "author": {"@type": "Organization", "name": BRAND}, "mainEntityOfPage": url(path)}
    return render_template("qna.html", q=q, more=more, feat=feat, m=meta(title, desc, path, q["q"], "qna-" + slug),
                           jsonld=ld(crumbs(("홈", "/"), ("Q&A", "/qna/"), (q["q"], path)), faq_ld([(q["q"], " ".join(q["a"]))]), art))


def db():
    con = sqlite3.connect(HERE / "leads.db", timeout=30)
    con.execute("""CREATE TABLE IF NOT EXISTS leads (id INTEGER PRIMARY KEY, at TEXT, company TEXT, phone TEXT, industry TEXT,
                   areas TEXT, memo TEXT, page TEXT, ip TEXT)""")
    return con


@app.post("/apply")
def apply():
    f = request.form
    company, phone = f.get("company", "").strip()[:80], f.get("phone", "").strip()[:40]
    if f.get("website"):  # 사람에게는 안 보이는 칸 — 채워져 있으면 자동 프로그램
        return redirect("/신청완료/")
    if not company or sum(c.isdigit() for c in phone) < 8 or f.get("agree") != "1":
        abort(400)
    ip = request.headers.get("X-Forwarded-For", request.remote_addr or "").split(",")[0].strip()
    con = db()
    now = datetime.datetime.utcnow() + datetime.timedelta(hours=9)
    recent = con.execute("SELECT COUNT(*) FROM leads WHERE ip = ? AND at > ?", (ip, (now - datetime.timedelta(minutes=10)).isoformat())).fetchone()[0]
    if recent < 5:  # 같은 곳에서 10분에 5건까지만 받는다
        con.execute("INSERT INTO leads (at, company, phone, industry, areas, memo, page, ip) VALUES (?,?,?,?,?,?,?,?)",
                    (now.isoformat(timespec="seconds"), company, phone, f.get("industry", "").strip()[:80], f.get("areas", "").strip()[:300],
                     f.get("memo", "").strip()[:2000], f.get("page", "")[:300], ip))
        con.commit()
    return redirect("/신청완료/")


@app.get("/신청완료/")
def thanks():
    return render_template("thanks.html", m={"title": f"상담 신청 완료 | {BRAND}", "desc": "", "canonical": url("/신청완료/"), "og": "", "noindex": True})


@app.get("/admin/leads")
def leads():
    a = request.authorization
    pw = os.environ.get("ADMIN_PW")
    if not pw or not a or a.password != pw:
        return Response("로그인이 필요합니다", 401, {"WWW-Authenticate": 'Basic realm="leads"'})
    rows = db().execute("SELECT at, company, phone, industry, areas, memo, page FROM leads ORDER BY id DESC LIMIT 500").fetchall()
    return render_template("leads.html", rows=rows, m={"title": "상담 신청 내역", "desc": "", "canonical": "", "og": "", "noindex": True})


@lru_cache(4)
def open_slugs(day):
    return [s for s in PAGES if is_open(s)]


def hub_paths():
    return (["/", "/분야/", "/지역/", "/qna/"] + [u_ind(i) for i in D["inds"]] + [u_sido(s) for s in D["sidos"]]
            + [u_area(a) for a in D["areas"]] + [f'/qna/{q["slug"]}/' for q in QNA])


def xml(body):
    return Response('<?xml version="1.0" encoding="UTF-8"?>\n' + body, mimetype="application/xml")


@app.get("/sitemap.xml")
def sitemap_index():
    n = -(-len(open_slugs(today())) // PER_MAP)
    maps = ["/sitemap-hubs.xml"] + [f"/sitemap-{i}.xml" for i in range(1, n + 1)]
    return xml('<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
               + "".join(f"<sitemap><loc>{SITE}{m}</loc><lastmod>{UPDATED}</lastmod></sitemap>" for m in maps) + "</sitemapindex>")


def urlset(paths):
    return xml('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
               + "".join(f"<url><loc>{url(p)}</loc><lastmod>{UPDATED}</lastmod></url>" for p in paths) + "</urlset>")


@app.get("/sitemap-hubs.xml")
def sitemap_hubs():
    return urlset(hub_paths())


@app.get("/sitemap-<int:n>.xml")
def sitemap_part(n):
    part = open_slugs(today())[(n - 1) * PER_MAP:n * PER_MAP]
    return urlset(f"/{s}/" for s in part) if part and n > 0 else abort(404)


SAMPLE = HERE / "static" / "sample"


@app.get("/sample/<sid>/")
@app.get("/sample/<sid>/<path:f>")
def sample(sid, f="index.html"):
    """분야별 예시 페이지(손으로 만든 단독 HTML). 검색엔진에는 내보내지 않는다(페이지 noindex + robots Disallow)."""
    if not (SAMPLE / sid / "index.html").exists():
        abort(404)
    r = send_from_directory(SAMPLE / sid, f)
    r.headers["X-Robots-Tag"] = "noindex"
    return r


@app.get("/robots.txt")
def robots():
    return Response(f"User-agent: *\nAllow: /\nDisallow: /admin/\nDisallow: /apply\nDisallow: /sample/\n\nSitemap: {SITE}/sitemap.xml\n", mimetype="text/plain")


@app.get("/rss.xml")
def rss():
    """글(블로그)이 없는 사이트라 Q&A 전부 + 페이지 일부를 본문 전체로 싣는다 (50개까지)."""
    when = format_datetime(datetime.datetime.fromisoformat(UPDATED + "T09:00:00+09:00"))
    items = [(q["q"], f'/qna/{q["slug"]}/', " ".join(q["a"])) for q in QNA]
    for s in open_slugs(today())[:50 - len(items)]:
        p = compose(*PAGES[s])
        items.append((p["kw"], f"/{s}/", " ".join([p["lead"], p["summary"]] + [f"{h2}. {t}" for h2, t in p["sections"]])))
    body = "".join(f"<item><title>{escape(t)}</title><link>{url(p)}</link><guid>{url(p)}</guid><pubDate>{when}</pubDate>"
                   f"<description>{escape(d)}</description></item>" for t, p, d in items)
    return xml(f'<rss version="2.0"><channel><title>{BRAND} {NAME}</title><link>{SITE}/</link>'
               f"<description>법률·전문직 사무소 홈페이지 제작 안내</description>{body}</channel></rss>")


@app.get("/og/<slug>.webp")
def og_image(slug):
    if slug in PAGES:
        kw, tag = slug.replace("-", " "), PAGES[slug][0]["sido"]["name"] + " · " + PAGES[slug][1]["cat"]
    elif slug.startswith("qna-") and slug[4:] in QNA_BY:
        kw, tag = QNA_BY[slug[4:]]["q"], "Q&A"
    elif slug == "home" or slug in {p.strip("/").replace("/", "-") for p in hub_paths()}:  # 아는 주소만 그린다
        kw, tag = {"home": "전문직 웹페이지 대량제작"}.get(slug, slug.replace("-", " ")), f"{BRAND} {NAME}"
    else:
        abort(404)
    resp = send_file(og.card_file(slug, kw, tag), mimetype="image/webp")
    resp.headers["Cache-Control"] = "public, max-age=2592000"
    return resp


@app.errorhandler(404)
def not_found(e):
    return render_template("thanks.html", missing=True, m={"title": f"페이지를 찾을 수 없습니다 | {BRAND}", "desc": "", "canonical": "", "og": "", "noindex": True}), 404


if __name__ == "__main__":
    app.run(port=5089, debug=True)
