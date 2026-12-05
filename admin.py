"""가입 상담 신청 관리자 화면 — web.jd8 (jd8_web_prj/server/inquiry.py) 와 같은 화면·같은 방식을 Flask 로 옮긴 것.

  GET  /admin/login        로그인 창
  GET  /admin/             받은 신청 목록 (?f=new 면 확인 전만)
  GET  /admin/password     비밀번호 변경
  POST /admin/login·logout·password·done·delete

.env 의 ADMIN_PW 는 처음 한 번만 쓴다. 관리자 화면에서 바꾸면 leads.db 에 저장된 값이 우선한다.
비밀번호를 잊었을 때(서버에서):  cd /var/www/taji_prj && ./venv/bin/python admin.py --set-pw
"""
import hashlib, hmac, html, os, secrets, sqlite3, sys, threading, time, urllib.parse
from pathlib import Path

from flask import Blueprint, request, redirect, make_response

DB = Path(__file__).parent / "leads.db"
BRAND = "JD8 타지역서비스"
COOKIE = "taji_admin"
SESSION_HOURS = 12
LOCK = threading.Lock()
HITS = {}  # ponytail: 메모리에만 둔다(재시작하면 초기화) — 워커 하나라 충분
bp = Blueprint("admin", __name__)


def db():
    c = sqlite3.connect(DB, timeout=30)
    c.executescript("""
      CREATE TABLE IF NOT EXISTS leads (id INTEGER PRIMARY KEY, at TEXT, company TEXT, phone TEXT, industry TEXT, areas TEXT, memo TEXT, page TEXT, ip TEXT);
      CREATE TABLE IF NOT EXISTS setting (k TEXT PRIMARY KEY, v TEXT);
      CREATE TABLE IF NOT EXISTS session (token TEXT PRIMARY KEY, exp REAL);""")
    if "done" not in [r[1] for r in c.execute("PRAGMA table_info(leads)")]:
        c.execute("ALTER TABLE leads ADD COLUMN done INTEGER DEFAULT 0")
    return c


def limited(key, per=10, window=600):
    now = time.time()
    with LOCK:
        recent = [t for t in HITS.get(key, []) if now - t < window]
        HITS[key] = recent if len(recent) >= per else recent + [now]
        return len(recent) >= per


def hash_pw(pw, salt=None):
    salt = salt or secrets.token_hex(16)
    return salt + "$" + hashlib.pbkdf2_hmac("sha256", pw.encode(), salt.encode(), 200_000).hex()


def check_pw(pw):
    with db() as c:
        row = c.execute("SELECT v FROM setting WHERE k='pw'").fetchone()
        if not row:
            first = os.environ.get("ADMIN_PW", "")
            if not first:
                return False
            c.execute("INSERT INTO setting VALUES ('pw', ?)", (hash_pw(first),))  # 처음 비밀번호를 해시로 옮겨 둔다
            row = c.execute("SELECT v FROM setting WHERE k='pw'").fetchone()
    return hmac.compare_digest(hash_pw(pw, row[0].split("$")[0]), row[0])


def set_pw(pw):
    with db() as c:
        c.execute("INSERT OR REPLACE INTO setting VALUES ('pw', ?)", (hash_pw(pw),))


def new_session():
    token = secrets.token_urlsafe(32)
    with db() as c:
        c.execute("DELETE FROM session WHERE exp < ?", (time.time(),))
        c.execute("INSERT INTO session VALUES (?, ?)", (token, time.time() + SESSION_HOURS * 3600))
    return token


def valid_session(token):
    if not token:
        return False
    with db() as c:
        row = c.execute("SELECT exp FROM session WHERE token=?", (token,)).fetchone()
    return bool(row and row[0] > time.time())


def end_sessions(token=None, keep=None):
    with db() as c:
        if token:
            c.execute("DELETE FROM session WHERE token=?", (token,))
        else:
            c.execute("DELETE FROM session WHERE token<>?", (keep or "",))


# ---------- 화면 (web.jd8 관리 화면과 같은 CSS) ----------
CSS = '''*{box-sizing:border-box}body{font:15px/1.6 'Pretendard Variable',Pretendard,system-ui,-apple-system,'Malgun Gothic',sans-serif;margin:0;background:#f6f4ef;color:#1a1814;word-break:keep-all}
main{max-width:1000px;margin:0 auto;padding:28px 16px 60px}main.narrow{max-width:420px;padding-top:12vh}
h1{font-size:1.35rem;margin:0}.brand{display:inline-block;background:#14110c;color:#e6c462;font-weight:900;letter-spacing:.04em;padding:3px 9px;border-radius:7px;font-size:.85rem;margin-bottom:12px}
.box{background:#fff;border:1px solid #e3dfd6;border-radius:16px;padding:22px;margin-top:18px}
label{display:block;font-weight:700;font-size:.92rem;margin:0 0 14px}input{display:block;width:100%;font:inherit;padding:12px 13px;margin-top:6px;border:1px solid #d9d3c6;border-radius:10px;background:#faf9f6}
input:focus{outline:2px solid #a67c1a;outline-offset:1px;background:#fff}
button,.btn{font:inherit;font-weight:700;padding:7px 14px;border-radius:9px;border:1px solid #cfc9bc;background:#fff;color:#1a1814;cursor:pointer;text-decoration:none;display:inline-block}
button.main{width:100%;padding:13px;background:#14110c;border-color:#14110c;color:#f1d98a;font-size:1rem;margin-top:4px}button.main:hover{background:#7d5c0e;color:#fff}
.msg{padding:11px 14px;border-radius:10px;margin-top:16px;font-weight:600}.err{background:#fbeaea;color:#9b1c1c}.ok{background:#eef6e9;color:#2f6b1e}
.top .brand{margin:0 6px 0 0;vertical-align:3px}.top{display:flex;flex-wrap:wrap;gap:10px;align-items:center;justify-content:space-between}.top div{display:flex;gap:8px;align-items:center}
.tabs{display:flex;gap:6px;margin:18px 0 4px}.tabs a{padding:7px 14px;border-radius:9px;text-decoration:none;color:#5b554a;font-weight:700;border:1px solid transparent}.tabs a.on{background:#fff;border-color:#d9d3c6;color:#1a1814}
article{background:#fff;border:1px solid #e3dfd6;border-radius:14px;padding:16px 18px;margin:10px 0}article.done{opacity:.55}
article header{display:flex;flex-wrap:wrap;gap:4px 14px;align-items:baseline}article header b{font-size:1.06rem}article header a{color:#7d5c0e;font-weight:700}
.badge{font-size:.75rem;font-weight:800;color:#7d5c0e;background:#f3ead2;padding:2px 7px;border-radius:6px}
time,small,.sub{color:#7a746a;font-size:.86rem}article p{margin:8px 0 0;white-space:pre-wrap;word-break:break-word}
form.inline{display:inline}article .act{margin-top:10px;display:flex;gap:6px}button.del{color:#a02c2c}.empty{color:#7a746a;padding:30px 0}
.back{display:inline-block;margin-top:16px;color:#5b554a}'''


def page(title, body, code=200, narrow=False, cookie=None):
    cls = ' class="narrow"' if narrow else ""
    r = make_response(f'<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                      f'<meta name="robots" content="noindex"><title>{title} · {BRAND} 관리</title><style>{CSS}</style><main{cls}>{body}</main></html>', code)
    r.headers.update({"Cache-Control": "no-store", "X-Frame-Options": "DENY", "X-Robots-Tag": "noindex"})
    return r


def msg_html(err="", ok=""):
    if err:
        return f'<p class="msg err" role="alert">{html.escape(err)}</p>'
    return f'<p class="msg ok" role="status">{html.escape(ok)}</p>' if ok else ""


def login_page(err="", code=200):
    return page("로그인", f'''<span class="brand">{BRAND}</span><h1>가입 상담 신청 관리</h1><p class="sub">관리자 로그인</p>{msg_html(err)}
<form class="box" method="post" action="/admin/login"><label>비밀번호<input type="password" name="pw" required autofocus autocomplete="current-password"></label>
<button class="main">로그인</button></form>''', code, narrow=True)


def password_page(err="", ok="", code=200):
    return page("비밀번호 변경", f'''<span class="brand">{BRAND}</span><h1>비밀번호 변경</h1>{msg_html(err, ok)}
<form class="box" method="post" action="/admin/password">
<label>현재 비밀번호<input type="password" name="current" required autocomplete="current-password"></label>
<label>새 비밀번호 <small>8자 이상</small><input type="password" name="new" required minlength="8" maxlength="100" autocomplete="new-password"></label>
<label>새 비밀번호 확인<input type="password" name="new2" required minlength="8" maxlength="100" autocomplete="new-password"></label>
<button class="main">비밀번호 바꾸기</button></form><a class="back" href="/admin/">← 신청 목록으로</a>''', code, narrow=True)


def list_page(rows, only_new):
    e = html.escape
    total, waiting = len(rows), sum(1 for r in rows if not r[-1])
    back = "/admin/?f=new" if only_new else "/admin/"
    items = []
    for i, at, company, phone, industry, areas, memo, pg, done in rows:
        if only_new and done:
            continue
        tel = "".join(ch for ch in phone if ch.isdigit() or ch == "+")
        where = " · ".join(x for x in (industry, areas) if x)
        badge = "" if done else '<span class="badge">확인 전</span>'
        src = f'<small>신청한 페이지 <a href="{e(pg)}" target="_blank" rel="noopener">{e(urllib.parse.unquote(pg))}</a></small>' if pg.startswith("/") else ""
        items.append(
            f'<article class="{"done" if done else ""}"><header>{badge}<b>{e(company)}</b><a href="tel:{e(tel)}">{e(phone)}</a>'
            f'<span>{e(where)}</span><time>{e(at.replace("T", " ")[:16])}</time></header><p>{e(memo) or "(내용 없음)"}</p>{src}<div class="act">'
            f'<form class="inline" method="post" action="/admin/done"><input type="hidden" name="id" value="{i}"><input type="hidden" name="back" value="{back}"><button>{"확인 취소" if done else "확인함"}</button></form>'
            f'<form class="inline" method="post" action="/admin/delete" onsubmit="return confirm(\'이 신청을 삭제할까요? 되돌릴 수 없습니다.\')"><input type="hidden" name="id" value="{i}"><input type="hidden" name="back" value="{back}"><button class="del">삭제</button></form>'
            f"</div></article>")
    on_all, on_new = ("", ' class="on"') if only_new else (' class="on"', "")
    body = (f'<header class="top"><h1><span class="brand">{BRAND}</span> 가입 상담 신청</h1><div><a class="btn" href="/admin/password">비밀번호 변경</a>'
            f'<form class="inline" method="post" action="/admin/logout"><button>로그아웃</button></form></div></header>'
            f'<nav class="tabs"><a href="/admin/"{on_all}>전체 {total}</a><a href="/admin/?f=new"{on_new}>확인 전 {waiting}</a></nav>'
            + ("".join(items) or '<p class="empty">아직 받은 신청이 없습니다.</p>'))
    return page("상담 신청", body)


# ---------- 경로 ----------
def ip():
    return (request.headers.get("X-Forwarded-For") or request.remote_addr or "").split(",")[0].strip()


def token():
    return request.cookies.get(COOKIE, "")


def set_cookie(r, value, max_age):
    r.set_cookie(COOKIE, value, max_age=max_age, path="/admin", httponly=True, samesite="Strict",
                 secure=request.headers.get("X-Forwarded-Proto") == "https")
    return r


@bp.before_request
def guard():
    if request.method == "POST":  # 다른 사이트에서 몰래 보내는 요청은 받지 않는다 (쿠키도 SameSite=Strict)
        origin = request.headers.get("Origin")
        if origin and urllib.parse.urlparse(origin).netloc != request.host:
            return page("거부", "허용되지 않은 요청입니다.", 403)
        if request.path != "/admin/login" and not valid_session(token()):
            return redirect("/admin/login", 303)
    elif request.path not in ("/admin/login",) and not valid_session(token()):
        return redirect("/admin/login", 303)


@bp.get("/admin")
@bp.get("/admin/leads")  # 예전 주소
def old():
    return redirect("/admin/", 303)


@bp.get("/admin/")
def index():
    with db() as c:
        rows = c.execute("SELECT id, at, company, phone, industry, areas, memo, page, done FROM leads ORDER BY id DESC").fetchall()
    return list_page(rows, request.args.get("f") == "new")


@bp.get("/admin/login")
def login_form():
    return redirect("/admin/", 303) if valid_session(token()) else login_page()


@bp.post("/admin/login")
def login():
    if limited("login:" + ip()):
        return login_page("로그인을 너무 여러 번 시도했습니다. 10분 뒤 다시 시도해 주세요.", 429)
    if not check_pw(request.form.get("pw", "")):
        return login_page("비밀번호가 맞지 않습니다.", 401)
    return set_cookie(redirect("/admin/", 303), new_session(), SESSION_HOURS * 3600)


@bp.post("/admin/logout")
def logout():
    end_sessions(token=token())
    return set_cookie(redirect("/admin/login", 303), "", 0)


@bp.get("/admin/password")
def password_form():
    return password_page()


@bp.post("/admin/password")
def password():
    f = request.form
    cur, new, new2 = f.get("current", ""), f.get("new", ""), f.get("new2", "")
    if limited("pw:" + ip()):
        err = "너무 여러 번 시도했습니다. 10분 뒤 다시 시도해 주세요."
    elif not check_pw(cur):
        err = "현재 비밀번호가 맞지 않습니다."
    elif not 8 <= len(new) <= 100:
        err = "새 비밀번호는 8자 이상으로 정해 주세요."
    elif new != new2:
        err = "새 비밀번호 두 칸이 서로 다릅니다."
    elif new == cur:
        err = "지금과 다른 비밀번호로 정해 주세요."
    else:
        set_pw(new)
        end_sessions(keep=token())  # 다른 기기의 로그인은 끊는다
        return password_page(ok="비밀번호를 바꿨습니다. 다른 기기에서 로그인된 곳은 모두 로그아웃됐습니다.")
    return password_page(err=err, code=400)


@bp.post("/admin/done")
@bp.post("/admin/delete")
def mark():
    f = request.form
    if f.get("id", "").isdigit():
        sql = "DELETE FROM leads WHERE id=?" if request.path.endswith("delete") else "UPDATE leads SET done=1-COALESCE(done,0) WHERE id=?"
        with db() as c:
            c.execute(sql, (int(f["id"]),))
    return redirect(f.get("back") if f.get("back") in ("/admin/", "/admin/?f=new") else "/admin/", 303)


if __name__ == "__main__" and sys.argv[1:2] == ["--set-pw"]:  # 비밀번호를 잊었을 때: 로그인된 기기는 모두 끊긴다
    import getpass
    new = getpass.getpass("새 비밀번호(8자 이상): ")
    if len(new) < 8 or new != getpass.getpass("한 번 더: "):
        sys.exit("8자 이상, 두 번 똑같이 입력해 주세요.")
    set_pw(new)
    end_sessions()
    sys.exit(f"바꿨습니다 ({DB})")
