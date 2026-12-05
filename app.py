"""타지역서비스 가입 안내 사이트 (taji.jd8.co.kr). 페이지를 파일로 만들지 않고 요청 때 조합기로 그린다.
실행: python app.py (로컬 5088) / 서버: gunicorn app:app
.env: SITE_URL, LAUNCH(오픈일 YYYY-MM-DD — 없으면 전부 열림), ADMIN_PW(가입 상담 신청 내역 보기), SECRET_KEY"""
import datetime
import json
import os
import sqlite3
from email.utils import format_datetime
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote
from xml.sax.saxutils import escape

from flask import Flask, Response, abort, redirect, render_template, request, send_file

import og
from compose import BRAND, KAKAO, SUFFIX, TEL, UPDATED, compose, h, j, load, pick, polite, shuffle, slug_of

HERE = Path(__file__).parent
for line in (HERE / ".env").read_text(encoding="utf-8").splitlines() if (HERE / ".env").exists() else []:
    if "=" in line and not line.startswith("#"):
        os.environ.setdefault(*[x.strip() for x in line.split("=", 1)])
SITE = os.environ.get("SITE_URL", "https://taji.jd8.co.kr").rstrip("/")
LAUNCH = os.environ.get("LAUNCH")
WAVES = (0, 2, 4, 6)  # 오픈일부터 며칠 뒤에 여는지 — 7일 안에 네 번(25→50→75→100%)
PER_MAP = 10000

app = Flask(__name__)
app.config["JSON_AS_ASCII"] = False
app.jinja_env.globals["j"] = j
D = load()
PAGES = {slug_of(a, i): (a, i) for a in D["areas"] for i in D["inds"]}
GROUPS = {}
for _i in D["inds"]:
    GROUPS.setdefault(_i["group"], []).append(_i)
AREA_SLUG = {a["label"].replace(" ", "-"): a for a in D["areas"]}


def today():
    return (datetime.datetime.utcnow() + datetime.timedelta(hours=9)).date()


def is_open(slug):
    if not LAUNCH:
        return True
    return today() >= datetime.date.fromisoformat(LAUNCH) + datetime.timedelta(days=WAVES[h(slug) % 4])


def url(path):
    return SITE + quote(path)


def u_page(a, i):
    return f"/{slug_of(a, i)}/"


def u_ind(i):
    return f'/업종/{i["name"]}/'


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


def page_links(pairs):
    """[(area, ind)] → 열린 페이지만 [(글자, 경로, og)]"""
    out = []
    for a, i in pairs:
        s = slug_of(a, i)
        if is_open(s):
            out.append((f'{a["label"]} {i["name"]} {SUFFIX}', f"/{s}/", og.card_path(s, s.replace("-", " "))))
    return out


@app.context_processor
def common():
    return {"BRAND": BRAND, "TEL": TEL, "KAKAO": KAKAO, "UPDATED": UPDATED, "SITE": SITE, "sidos": D["sidos"]}


# 사용자가 지정한 대표 업종 — 메인 맨 앞에 이 이름 그대로 싣는다
PICKS = ["에어컨설치", "에어컨가스충전", "에어컨수리", "전기수리", "누수탐지", "하수구막힘", "철거", "커텐", "폐기물", "집수리", "중고가전", "화물", "용달", "사다리차", "스카이차", "살수차", "물차", "탄성코트", "이사", "출장광택", "출장세차", "법무사", "비상주사무실", "비상주오피스", "인테리어", "줄눈", "도배", "판넬시공", "퀵서비스", "다마스퀵", "페인트시공", "인터폰", "비디오폰", "열쇠", "도어락", "마루", "대리석보수", "세무사", "컨테이너매매임대", "방수시공", "타일보수"]


@app.get("/")
def home():
    feat = page_links([(pick(D["areas"], n + "a"), D["ind"][n]) for n in PICKS[:30]])
    faq = [("타지역서비스는 무엇인가요?", "사무실이 없는 지역마다 070 번호를 개통해 그 지역 손님의 전화를 받고, 그 번호로 플레이스 등록까지 진행하는 서비스입니다."),
           ("요금은 얼마인가요?", "회선당 월 1,000원입니다. 약정은 없고 100회선부터 신청합니다."),
           ("가입하면 무엇을 더 해 주나요?", f"{BRAND}이 마케팅 서비스를 함께 진행합니다. 범위는 업종과 신청 지역 수에 따라 달라 상담에서 안내합니다."),
           ("플레이스 등록은 반드시 승인되나요?", "아닙니다. 플랫폼 심사를 거치며 승인 여부와 노출 순위는 약속하지 않습니다.")]
    title = f"타지역서비스 플레이스 등록 070 번호 개통부터 마케팅까지 | {BRAND}"
    desc = "타지역서비스 플레이스 등록 — 070 번호 개통부터 마케팅 서비스까지. 회선당 월 1,000원·무약정·100회선부터, 카톡·전화 상담"
    org = {"@context": "https://schema.org", "@type": "Organization", "name": BRAND, "url": SITE, "telephone": TEL}
    web = {"@context": "https://schema.org", "@type": "WebSite", "name": f"{BRAND} 타지역서비스", "url": SITE}
    demo = [("성남 누수탐지", "누수탐지", "070", "수도누수 · 열화상누수탐지"), ("부산 포장이사", "포장이사", "070", "가정이사 · 사무실이사"),
            ("대전 하수구막힘", "하수구막힘", "070", "변기막힘 · 싱크대막힘"), ("인천 에어컨설치", "에어컨설치", "070", "벽걸이 설치 · 이전 설치"),
            ("대구 사다리차", "사다리차", "070", "이삿짐 · 자재 양중"), ("광주 입주청소", "입주청소", "070", "입주청소 · 이사청소"),
            ("수원 철거", "철거", "070", "상가철거 · 원상복구"), ("청주 법무사", "법무사", "070", "법인등기 · 상속등기"), ("창원 세무사", "세무사", "070", "기장 · 세무신고")]
    return render_template("home.html", demo=demo, picks=PICKS, m=meta(title, desc, "/", "타지역서비스 플레이스 등록", "home"), faq=faq, feat=feat,
                           groups=GROUPS, n_ind=len(D["inds"]), n_area=len(D["areas"]),
                           jsonld=ld(org, web, faq_ld(faq), item_list("타지역서비스 지역·업종 안내", feat)))


@app.get("/<slug>/")
def page(slug):
    if slug not in PAGES or not is_open(slug):
        abort(404)
    area, ind = PAGES[slug]
    p = compose(area, ind)
    sd = area["sido"]
    same = shuffle([i for i in GROUPS[ind["group"]] if i is not ind], slug)[:5]
    other = shuffle([i for i in D["inds"] if i["group"] != ind["group"]], slug)[:5]
    near = shuffle([a for a in sd["areas"] if a["label"] != area["label"]], slug)[:6]
    far = shuffle([a for a in D["areas"] if a["sido"] is not sd], slug)[:4]
    rel_ind = page_links([(area, i) for i in same + other])[:8]
    rel_area = page_links([(dict(a, sido=sd), ind) for a in near] + [(a, ind) for a in far])[:8]
    hubs = [(f'{ind["name"]} {SUFFIX} 전국 지역 보기', u_ind(ind)), (f'{area["label"]} {SUFFIX} 업종 보기', u_area(area)),
            (f'{sd["name"]} {SUFFIX} {sd["unit"]} 보기', u_sido(sd)), ("타지역서비스 자주 묻는 질문", "/qna/")]
    webpage = {"@context": "https://schema.org", "@type": "Service", "name": p["kw"], "description": p["desc"], "url": url(f"/{slug}/"),
               "dateModified": UPDATED, "areaServed": area["label"], "serviceType": f'{ind["name"]} 타지역서비스',
               "provider": {"@type": "Organization", "name": BRAND, "telephone": TEL, "url": SITE}}
    bc = crumbs(("홈", "/"), (sd["name"], u_sido(sd)), (area["label"], u_area(area)), (p["kw"], f"/{slug}/"))
    short = area["label"].split()[-1]
    rest = p["nb"][3:19]
    cells = p["nb"][:3] + rest[:h(slug) % (len(rest) + 1)] + [short] + rest[h(slug) % (len(rest) + 1):]  # 사무실 예시·가까운 두 곳·나머지 사이에 이 지역
    return render_template("page.html", p=p, cells=cells, short=short, m=meta(p["title"], p["desc"], f"/{slug}/", p["kw"], slug), area=area, ind=ind, sd=sd,
                           rel_ind=rel_ind, rel_area=rel_area, hubs=hubs, u_sido=u_sido(sd), u_area=u_area(area),
                           jsonld=ld(webpage, bc, faq_ld(p["faq"]), item_list(f'{p["kw"]} 관련 안내', rel_ind + rel_area)))


def fit80(desc):
    """description 80자: 넘으면 쉼표로 나뉜 마지막 덩어리부터 뺀다."""
    while len(desc) > 80 and ", " in desc:
        desc = desc.rsplit(", ", 1)[0]
    return desc


def hub(kw, sub, desc, path, cat, paras, lists, faq, trail):
    desc = fit80(desc)
    if isinstance(sub, list):  # 수식어 후보: 키워드와 합쳐 40자 안에 드는 첫 후보, 없으면 마지막(가장 짧은) 후보
        sub = next((x for x in sub if len(f"{kw} {x}") <= 40), sub[-1])
    head = f"{kw} {sub}"
    title = f"{head} | {BRAND}" if len(f"{head} | {BRAND}") <= 40 else head
    items = [x for _, links in lists for x in links if len(x) == 3][:30]
    blocks = [crumbs(("홈", "/"), *trail), faq_ld(faq)] + ([item_list(kw, items)] if items else [])
    return render_template("hub.html", kw=kw, sub=sub, cat=cat, paras=paras, lists=lists, faq=faq,
                           m=meta(title, desc, path, kw, path.strip("/").replace("/", "-") or "hub"), jsonld=ld(*blocks))


HUB_FAQ = [("요금은 얼마인가요?", "회선당 월 1,000원입니다. 약정은 없고 100회선부터 신청합니다."),
           ("사무실이 없는 지역도 신청할 수 있나요?", "네, 가능합니다. 다만 실제로 출장이나 상담을 갈 수 있는 지역만 신청합니다."),
           ("플레이스 등록은 반드시 승인되나요?", "아닙니다. 플랫폼 심사를 거치며 승인 여부와 노출 순위는 약속하지 않습니다."),
           ("상담은 어떻게 받나요?", f"세 가지 방법이 있습니다. 가입 상담 신청서, 카카오톡 채널, 전화 {TEL} 가운데 편한 쪽으로 연락하시면 됩니다.")]


@app.get("/업종/")
def ind_index():
    lists = [(g, [(i["name"], u_ind(i)) for i in inds]) for g, inds in GROUPS.items()]
    paras = [f"타지역서비스 플레이스 등록은 찾아가는 일을 하는 업종이 사무실 없는 지역의 번호를 열고 플레이스에 등록하는 서비스입니다. "
             f"{len(GROUPS)}개 업종군 {len(D['inds'])}개 업종의 안내를 업종별로 나눠 두었습니다.",
             "업종을 고르면 그 업종의 손님이 쓰는 검색어와 등록할 서비스 항목, 지역별 안내를 볼 수 있습니다. 요금은 회선당 월 1,000원, 무약정, 100회선부터입니다."]
    return hub("업종별 타지역서비스", f"{len(D['inds'])}개 업종 플레이스 등록 안내",
               f"업종별 타지역서비스 — 누수탐지·이사·에어컨설치 등 {len(D['inds'])}개 업종의 070 번호 개통과 플레이스 등록 안내. 회선당 월 1,000원, 상담 {TEL}",
               "/업종/", "업종", paras, lists, HUB_FAQ, [("업종", "/업종/")])


@app.get("/업종/<name>/")
def ind_hub(name):
    ind = D["ind"].get(name) or abort(404)
    S = [x["name"] for x in ind["services"] if x["name"] != name][:3]
    kw = f"{name} {SUFFIX}"
    paras = [f"{j(kw, '은', '는')} {name} 일을 하는 곳이 사무실 없는 지역마다 070 번호를 개통하고 플레이스에 등록해 그 지역 문의를 받는 서비스입니다. "
             f"{BRAND}에서 가입하면 마케팅 서비스까지 함께 진행합니다.",
             f"{name} 일의 범위는 이렇습니다 — {polite(ind['radius'])} 문의가 느는 때도 있습니다 — {polite(ind['season'])} "
             f"그래서 {'·'.join(S)}처럼 실제로 하는 일을 서비스 항목으로 적고, 갈 수 있는 지역마다 번호를 엽니다.",
             "요금은 회선당 월 1,000원이고 약정이 없으며 100회선부터 신청합니다. 아래에서 지역을 고르면 그 지역 검색어 기준으로 정리한 안내를 볼 수 있습니다."]
    lists = [(f'{s["name"]} {name} {SUFFIX}', page_links([(dict(a, sido=s), ind) for a in s["areas"]])) for s in D["sidos"]]
    lists = [(t, links) for t, links in lists if links]
    return hub(kw, [pick([f"{S[0]}·{S[1]} 문의를 070 번호로", "070 번호 개통부터 마케팅까지"], name), f"{S[0]} 문의를 070 번호로", "070 번호 개통", "월 1,000원"],
               f"{kw} — {S[0]}·{S[1]} 문의를 070 번호로 받는 방법과 플레이스 등록. 회선당 월 1,000원·무약정, 상담 {TEL}"[:80],
               u_ind(ind), ind["group"], paras, lists, HUB_FAQ, [("업종", "/업종/"), (kw, u_ind(ind))])


@app.get("/지역/")
def sido_index():
    lists = [(s["name"], [(a["label"], u_area(dict(a, sido=s))) for a in s["areas"]]) for s in D["sidos"]]
    paras = [f"타지역서비스는 출장 가는 지역마다 070 번호를 엽니다. "
             f"전국 {len(D['areas'])}개 지역의 안내를 시·도별로 나눠 두었습니다.",
             "지역을 고르면 그 지역에서 신청할 수 있는 업종별 안내를 볼 수 있습니다. 실제로 출장이나 상담을 갈 수 있는 지역만 신청합니다."]
    return hub("지역별 타지역서비스", f"전국 {len(D['areas'])}개 지역 070 번호 안내",
               f"지역별 타지역서비스 — 서울·경기·부산 등 전국 {len(D['areas'])}개 지역의 070 번호 개통과 플레이스 등록. 상담 {TEL}",
               "/지역/", "지역", paras, lists, HUB_FAQ, [("지역", "/지역/")])


@app.get("/지역/<sido>/")
def sido_hub(sido):
    s = D["sido"].get(sido) or abort(404)
    kw = f"{sido} {SUFFIX}"
    areas = [dict(a, sido=s) for a in s["areas"]]
    feat = page_links([(pick(areas, i["name"]), i) for i in shuffle(D["inds"], sido)[:24]])
    paras = [f"{j(kw, '은', '는')} {s['full']}에 사무실이 없어도 070 번호를 개통하고 플레이스에 등록해 {sido} 손님의 전화를 받는 서비스입니다.",
             " ".join(s["traits"]),
             f"{sido}에는 {len(areas)}개 {j(s['unit'], '이', '가')} 있습니다. 요금은 회선당 월 1,000원, 무약정, 100회선부터이고 갈 수 있는 {s['unit']}에 회선을 나눠 신청합니다."]
    lists = [(f'{sido} {s["unit"]}별 안내', [(a["label"], u_area(a)) for a in areas]), (f"{sido} 업종별 안내", feat)]
    return hub(kw, f"{len(areas)}개 {s['unit']} 070 번호 안내",
               f"{kw} — 070 번호 개통과 플레이스 등록, {len(areas)}개 {s['unit']} 업종별 안내. 회선당 월 1,000원, 상담 {TEL}",
               u_sido(s), "지역", paras, lists, HUB_FAQ, [("지역", "/지역/"), (kw, u_sido(s))])


@app.get("/지역/<sido>/<area>/")
def area_hub(sido, area):
    a = AREA_SLUG.get(area)
    if not a or a["sido"]["name"] != sido:
        abort(404)
    s, L = a["sido"], a["label"]
    kw = f"{L} {SUFFIX}"
    nb = [x["label"].split()[-1] for x in shuffle([x for x in s["areas"] if x["label"] != L], L)][:3]
    paras = [f"{j(kw, '은', '는')} {L}에 사무실이 없는 업체가 070 번호를 개통하고 플레이스에 등록해 {L} 손님의 전화를 받는 서비스입니다. "
             f"{BRAND}에서 가입하면 마케팅 서비스까지 함께 진행합니다.",
             f"{j(L, '은', '는')} {s['full']}에 속하고 {'·'.join(nb)} 등과 이웃합니다. {pick(s['traits'], L)}",
             f"요금은 회선당 월 1,000원이고 약정이 없으며 100회선부터 신청합니다. 아래에서 업종을 고르면 {L} 손님이 쓰는 검색어 기준으로 정리한 안내를 볼 수 있습니다."]
    lists = [(f"{L} {g}", page_links([(a, i) for i in inds])) for g, inds in GROUPS.items()]
    lists = [(t, links) for t, links in lists if links]
    return hub(kw, ["업종별 070 번호 개통 안내", "업종별 070 번호 안내", "업종별 안내"],
               f"{kw} — 070 번호 개통과 플레이스 등록을 업종별로 안내. 회선당 월 1,000원·무약정, 상담 {TEL}",
               u_area(a), s["name"], paras, lists, HUB_FAQ, [(s["name"], u_sido(s)), (kw, u_area(a))])


QNA = json.loads((HERE / "data" / "qna.json").read_text(encoding="utf-8"))
QNA_BY = {q["slug"]: q for q in QNA}


@app.get("/qna/")
def qna_index():
    lists = [(g, [(q["q"], f'/qna/{q["slug"]}/') for q in QNA if q["group"] == g]) for g in dict.fromkeys(q["group"] for q in QNA)]
    paras = ["타지역서비스 플레이스 등록을 알아보는 사장님이 자주 묻는 질문을 모았습니다. 질문을 누르면 답과 이유, 확인할 것을 볼 수 있습니다."]
    return hub("타지역서비스 자주 묻는 질문", "요금·가입 조건·플레이스 등록",
               f"타지역서비스 자주 묻는 질문 — 요금, 약정, 신청 단위, 플레이스 등록 심사, 마케팅 서비스까지 질문별로 답합니다. 상담 {TEL}",
               "/qna/", "Q&A", paras, lists, [(q["q"], q["a"][0]) for q in QNA[:4]], [("Q&A", "/qna/")])


@app.get("/qna/<slug>/")
def qna_page(slug):
    q = QNA_BY.get(slug) or abort(404)
    path = f"/qna/{slug}/"
    desc = q["a"][0]
    for more_s in q["a"][1:] + [f"카톡·전화 {TEL} 상담."]:  # 45자에 못 미치면 다음 문장을 붙인다(80자 안에서)
        if len(desc) >= 45:
            break
        if len(f"{desc} {more_s}") <= 80:
            desc = f"{desc} {more_s}"
    if len(desc) < 45:
        desc = f"{q['q']} {desc}"[:80]
    more = [(x["q"], f'/qna/{x["slug"]}/') for x in QNA if x is not q][:6]
    feat = page_links([(pick(D["areas"], slug + i["name"]), i) for i in shuffle(D["inds"], slug)[:6]])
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
    return render_template("thanks.html", m={"title": f"가입 상담 신청 완료 | {BRAND}", "desc": "", "canonical": url("/신청완료/"), "og": "", "noindex": True})


@app.get("/admin/leads")
def leads():
    a = request.authorization
    pw = os.environ.get("ADMIN_PW")
    if not pw or not a or a.password != pw:
        return Response("로그인이 필요합니다", 401, {"WWW-Authenticate": 'Basic realm="leads"'})
    rows = db().execute("SELECT at, company, phone, industry, areas, memo, page FROM leads ORDER BY id DESC LIMIT 500").fetchall()
    return render_template("leads.html", rows=rows, m={"title": "가입 상담 신청 내역", "desc": "", "canonical": "", "og": "", "noindex": True})


@lru_cache(4)
def open_slugs(day):
    return [s for s in PAGES if is_open(s)]


def hub_paths():
    return (["/", "/업종/", "/지역/", "/qna/"] + [u_ind(i) for i in D["inds"]] + [u_sido(s) for s in D["sidos"]]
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


@app.get("/robots.txt")
def robots():
    return Response(f"User-agent: *\nAllow: /\nDisallow: /admin/\nDisallow: /apply\n\nSitemap: {SITE}/sitemap.xml\n", mimetype="text/plain")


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
    return xml(f'<rss version="2.0"><channel><title>{BRAND} 타지역서비스</title><link>{SITE}/</link>'
               f"<description>타지역서비스 플레이스 등록 안내</description>{body}</channel></rss>")


@app.get("/og/<slug>.webp")
def og_image(slug):
    if slug in PAGES:
        kw, tag = slug.replace("-", " "), PAGES[slug][0]["sido"]["name"] + " · " + PAGES[slug][1]["group"]
    elif slug.startswith("qna-") and slug[4:] in QNA_BY:
        kw, tag = QNA_BY[slug[4:]]["q"], "Q&A"
    elif slug == "home" or slug in {p.strip("/").replace("/", "-") for p in hub_paths()}:  # 아는 주소만 그린다
        kw, tag = {"home": "타지역서비스 플레이스 등록"}.get(slug, slug.replace("-", " ")), "JD8 타지역서비스"
    else:
        abort(404)
    resp = send_file(og.card_file(slug, kw, tag), mimetype="image/webp")
    resp.headers["Cache-Control"] = "public, max-age=2592000"
    return resp


@app.errorhandler(404)
def not_found(e):
    return render_template("thanks.html", missing=True, m={"title": f"페이지를 찾을 수 없습니다 | {BRAND}", "desc": "", "canonical": "", "og": "", "noindex": True}), 404


if __name__ == "__main__":
    app.run(port=5088, debug=True)
