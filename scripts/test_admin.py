"""관리자 화면 점검 — 임시 DB 로 로그인·목록·확인·삭제·비밀번호 변경·다른 사이트 요청 차단을 확인한다.
  python -X utf8 scripts/test_admin.py
"""
import os, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["ADMIN_PW"] = "first-pw-123"
import admin
admin.DB = Path(tempfile.mkdtemp()) / "t.db"
import app as A
c = A.app.test_client()

assert c.get("/admin/").status_code == 303                        # 로그인 전에는 로그인 창으로
assert c.post("/admin/login", data={"pw": "wrong"}).status_code == 401
r = c.post("/admin/login", data={"pw": "first-pw-123"}); assert r.status_code == 303 and "HttpOnly" in r.headers["Set-Cookie"]
with admin.db() as con:
    con.execute("INSERT INTO leads (at, company, phone, industry, areas, memo, page, ip) VALUES ('2026-12-05T10:00:00','○○누수','010-1234-5678','누수탐지','성남','<b>x</b>','/','1')")
h = c.get("/admin/").get_data(as_text=True)
assert "○○누수" in h and "확인 전 1" in h and "&lt;b&gt;x" in h      # 내용은 이스케이프
lid = admin.db().execute("SELECT id FROM leads").fetchone()[0]
c.post("/admin/done", data={"id": lid, "back": "/admin/"}); assert "확인 전 0" in c.get("/admin/").get_data(as_text=True)
assert c.post("/admin/delete", data={"id": lid}, headers={"Origin": "https://evil.example"}).status_code == 403
c.post("/admin/delete", data={"id": lid}); assert "아직 받은 신청이 없습니다" in c.get("/admin/").get_data(as_text=True)
assert c.post("/admin/password", data={"current": "x", "new": "new-pw-4567", "new2": "new-pw-4567"}).status_code == 400
assert c.post("/admin/password", data={"current": "first-pw-123", "new": "new-pw-4567", "new2": "new-pw-4567"}).status_code == 200
c.post("/admin/logout"); assert c.get("/admin/").status_code == 303
assert c.post("/admin/login", data={"pw": "first-pw-123"}).status_code == 401  # 바꾼 뒤 옛 비밀번호는 안 된다
assert c.post("/admin/login", data={"pw": "new-pw-4567"}).status_code == 303
assert c.get("/admin/leads").status_code == 303
print("admin ok")
