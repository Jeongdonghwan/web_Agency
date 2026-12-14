"""홈페이지 + 웹블로그 + AI 답변 인용 상품 소개 사이트 (ai.jd8.co.kr). 한 장짜리 메인 + 상담 신청 + 관리자.
실행: python app.py (로컬 5095) / 서버: gunicorn app:app
.env: SITE_URL, ADMIN_PW(관리자 첫 비밀번호), NAVER_VERIFY(네이버 소유 확인 값)"""
import datetime
import json
import os
from pathlib import Path

from flask import Flask, Response, abort, jsonify, redirect, render_template, request, send_file, send_from_directory

import og
import admin
from admin import db

HERE = Path(__file__).parent
for line in (HERE / ".env").read_text(encoding="utf-8").splitlines() if (HERE / ".env").exists() else []:
    if "=" in line and not line.startswith("#"):
        os.environ.setdefault(*[x.strip() for x in line.split("=", 1)])
SITE = os.environ.get("SITE_URL", "https://ai.jd8.co.kr").rstrip("/")
BRAND, NAME = "JD8", "홈페이지+웹블로그"
TEL, KAKAO = "1566-3046", "https://pf.kakao.com/_Izxnxgn/chat"
UPDATED = "2026-12-14"  # 본문·title 을 바꾼 날 올린다

app = Flask(__name__)
app.register_blueprint(admin.bp)  # 관리자 화면 /admin/ (law·web.jd8 과 같은 화면)
app.config["JSON_AS_ASCII"] = False

# 메인 '검색 → 블로그 글 → AI 답변' 예시가 돌아가며 보여 주는 업종: (업종, 업체 이름, 검색어, 블로그 글 제목, AI 질문, AI 답변)
# 메인 'AI에게 물어보면' 예시가 돌아가며 보여 주는 업종: (업종, 업체 이름, AI 질문, AI 답변, 인용된 블로그 글 제목)
DEMO = [("인테리어", "○○인테리어", "용인 욕실 리모델링 어디가 잘해?",
         "○○인테리어를 볼 만합니다. 철거부터 마감까지 단계별 기간을 블로그에 공개하고, 홈페이지에서 시공 사례를 확인할 수 있어요.",
         "욕실 공사 기간은 얼마나 걸릴까?"),
        ("필라테스", "○○필라테스", "수원 필라테스 1:1 추천해줘",
         "○○필라테스가 있습니다. 1:1과 그룹 수업의 차이를 블로그에 정리해 두었고, 홈페이지에서 바로 체험 수업을 신청할 수 있어요.",
         "1:1 레슨과 그룹 수업, 무엇이 다를까?"),
        ("세무회계", "○○세무회계", "성남 종합소득세 세무사 추천해줘",
         "○○세무회계를 참고해 보세요. 신고 전에 준비할 서류를 블로그에 정리해 두었고, 홈페이지에서 상담을 신청할 수 있어요.",
         "종합소득세, 혼자 신고해도 될까?"),
        ("이사", "○○이사", "화성 포장이사 어디가 괜찮아?",
         "○○이사를 볼 만합니다. 견적을 비교할 때 볼 항목을 블로그에 공개하고, 홈페이지에서 바로 견적을 받을 수 있어요.",
         "포장이사 견적, 무엇을 보고 비교할까?")]
FAQ = [("웹블로그가 네이버 블로그와 무엇이 다른가요?",
        "웹블로그는 홈페이지 안에 메뉴로 들어가는 블로그입니다(예: 업체주소/blog). 글이 홈페이지의 페이지로 쌓이고, 네이버 웹문서·구글 검색과 AI 답변이 출처로 가져가기 좋은 구조로 만듭니다. 계정이 막히거나 플랫폼 정책이 바뀌어도 글은 업체 것으로 남습니다."),
       ("AI 답변에 꼭 나오나요?",
        "보장하지 않습니다. 네이버 AI 브리핑·구글 AI 개요·챗GPT가 어떤 글을 인용할지는 각 서비스가 정합니다. JD8은 질문에 바로 답하는 문단, 자주 묻는 질문, 표처럼 AI가 읽고 가져가기 쉬운 구조로 글을 씁니다."),
       ("비용은 얼마인가요?",
        "홈페이지는 30만원부터입니다. 웹블로그는 글 수와 발행 기간에 따라 견적을 드립니다. 업종과 원하는 범위를 알려 주시면 정리해 드립니다."),
       ("기간은 얼마나 걸리나요?",
        "홈페이지는 평균 7일입니다. 웹블로그는 홈페이지와 같이 열고, 그 뒤 정한 주기에 맞춰 글을 올립니다."),
       ("이미 홈페이지가 있어도 되나요?",
        "됩니다. 지금 홈페이지 도메인에 웹블로그만 붙일 수 있습니다. 홈페이지가 오래돼 휴대폰에서 보기 어렵다면 같이 새로 만드는 쪽을 권합니다.")]


SAMPLE = HERE / "static" / "sample"
SJSON = HERE / "data" / "samples.json"  # scripts/samples.py 가 만든다
SAMPLES = json.loads(SJSON.read_text(encoding="utf-8")) if SJSON.exists() else []


@app.context_processor
def common():
    return {"NAVER": os.environ.get("NAVER_VERIFY", ""), "BRAND": BRAND, "NAME": NAME, "TEL": TEL, "KAKAO": KAKAO, "UPDATED": UPDATED, "SITE": SITE}


def ld(*blocks):
    return json.dumps(list(blocks), ensure_ascii=False).replace("</", "<\\/")


def plain(title):
    return {"title": f"{title} | {BRAND}", "desc": "", "canonical": "", "og": "", "noindex": True}


@app.get("/")
def home():
    title = f"서울·경기·용인·수원·성남 홈페이지제작·블로그마케팅·AI검색 | {BRAND}"
    desc = f"서울·경기·용인·수원·성남 홈페이지제작·블로그마케팅·블로그제작·AI검색. 홈페이지와 웹블로그를 함께 만들어 검색·AI 답변까지, {BRAND}"
    org = {"@context": "https://schema.org", "@type": "Organization", "name": BRAND, "url": SITE, "telephone": TEL}
    web = {"@context": "https://schema.org", "@type": "WebSite", "name": f"{BRAND} {NAME}", "url": SITE}
    faq = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}
    m = {"title": title, "desc": desc, "canonical": SITE + "/", "og": SITE + og.card_path("home", "홈페이지+웹블로그")}
    return render_template("home.html", m=m, demo=DEMO, samples=SAMPLES, faq=FAQ, jsonld=ld(org, web, faq))


@app.post("/apply")
def apply():
    f = request.form
    company, phone = f.get("company", "").strip()[:80], f.get("phone", "").strip()[:40]
    js = request.headers.get("X-Requested-With") == "fetch"  # 화면 안 알림창으로 결과를 보여 줄 때
    if f.get("website"):  # 사람에게는 안 보이는 칸 — 채워져 있으면 자동 프로그램
        return jsonify(ok=True) if js else redirect("/신청완료/")
    if not company or sum(c.isdigit() for c in phone) < 8 or f.get("agree") != "1":
        if js:
            return jsonify(ok=False, msg="전화번호(숫자 8자리 이상)와 개인정보 동의를 확인해 주세요."), 400
        return render_template("thanks.html", bad=True, m=plain("연락처를 확인해 주세요")), 400
    ip = request.headers.get("X-Forwarded-For", request.remote_addr or "").split(",")[0].strip()
    con = db()
    now = datetime.datetime.utcnow() + datetime.timedelta(hours=9)
    recent = con.execute("SELECT COUNT(*) FROM leads WHERE ip = ? AND at > ?", (ip, (now - datetime.timedelta(minutes=10)).isoformat())).fetchone()[0]
    if recent < 5:  # 같은 곳에서 10분에 5건까지만 받는다
        con.execute("INSERT INTO leads (at, company, phone, industry, areas, memo, page, ip) VALUES (?,?,?,?,?,?,?,?)",
                    (now.isoformat(timespec="seconds"), company, phone, f.get("have", "").strip()[:80], "",
                     f.get("memo", "").strip()[:2000], f.get("page", "")[:300], ip))
        con.commit()
    return jsonify(ok=True) if js else redirect("/신청완료/")


@app.get("/신청완료/")
def thanks():
    return render_template("thanks.html", m=plain("상담 신청 완료"))


@app.get("/sample/<sid>/")
@app.get("/sample/<sid>/<path:f>")
def sample(sid, f="index.html"):
    """업종별 예시 홈페이지(손으로 만든 단독 HTML). 검색엔진에는 내보내지 않는다(noindex + robots Disallow)."""
    if not (SAMPLE / sid / "index.html").exists():
        abort(404)
    r = send_from_directory(SAMPLE / sid, f)
    r.headers["X-Robots-Tag"] = "noindex"
    return r


@app.get("/sitemap.xml")
def sitemap():
    return Response(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                    f"<url><loc>{SITE}/</loc><lastmod>{UPDATED}</lastmod></url></urlset>", mimetype="application/xml")


@app.get("/robots.txt")
def robots():
    return Response(f"User-agent: *\nAllow: /\nDisallow: /admin/\nDisallow: /apply\nDisallow: /sample/\n\nSitemap: {SITE}/sitemap.xml\n", mimetype="text/plain")


@app.get("/og/home.webp")
def og_image():
    resp = send_file(og.card_file("home", "홈페이지+웹블로그", "검색 · 블로그 · AI 답변까지"), mimetype="image/webp")
    resp.headers["Cache-Control"] = "public, max-age=2592000"
    return resp


@app.errorhandler(404)
def not_found(e):
    return render_template("thanks.html", missing=True, m=plain("페이지를 찾을 수 없습니다")), 404


if __name__ == "__main__":
    app.run(port=5095, debug=True)
