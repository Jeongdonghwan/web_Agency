import io, sys, re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
import app as A
c = A.app.test_client()
paths = ["/", "/성남-누수탐지-타지역서비스-플레이스-등록/", "/부산-해운대구-법무사-타지역서비스-플레이스-등록/", "/업종/", "/업종/누수탐지/", "/지역/", "/지역/경기/", "/지역/경기/성남/",
         "/지역/부산/부산-해운대구/", "/qna/", "/qna/타지역서비스-요금/", "/sitemap.xml", "/sitemap-hubs.xml", "/sitemap-1.xml", "/sitemap-9.xml", "/robots.txt", "/rss.xml",
         "/og/성남-누수탐지-타지역서비스-플레이스-등록.webp", "/og/home.webp", "/og/아무거나.webp", "/없는-주소/", "/신청완료/"]
for p in paths:
    r = c.get(p)
    body = r.get_data(as_text=True) if "image" not in r.mimetype else ""
    main = re.search(r"<main>(.*)</main>", body, re.S)
    txt = re.sub(r"<[^>]+>", "", main.group(1)) if main else ""
    links = len(re.findall(r'<a href="/', main.group(1))) if main else 0
    t = re.search(r"<title>(.*?)</title>", body)
    print(r.status_code, p, "| main", len("".join(txt.split())), "자 · 내부링크", links, "· h1", body.count("<h1"), "· h2", body.count("<h2"), "|", t.group(1) if t else r.mimetype, len(r.data))
r = c.post("/apply", data={"company": "t-e-s-t", "phone": "010-1234-5678", "agree": "1", "industry": "누수탐지"}); print("apply", r.status_code, r.headers.get("Location"))
print("apply no agree", c.post("/apply", data={"company": "x", "phone": "01012345678"}).status_code)
con = A.db(); print("leads", con.execute("SELECT COUNT(*) FROM leads WHERE company='t-e-s-t'").fetchone()[0]); con.execute("DELETE FROM leads WHERE company='t-e-s-t'"); con.commit()
print("admin", c.get("/admin/").status_code, "(303 = 로그인 창으로)")
