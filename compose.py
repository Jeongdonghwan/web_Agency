"""지역 × 업종 "타지역서비스" 페이지 조합기. 형식은 programmatic-seo composer-patterns §5-1~§5-4 그대로:
분류 줄 → h1(키워드 + 수식어) → 설명 문단 → 핵심 요약 → 번호 절 6개(절마다 한 문단 200~260자) → FAQ 4개 → 관련 링크.
쓸 수 있는 사실은 SITE.md 의 FACTS 뿐이다 (회선당 월 1,000원 · 무약정 · 100회선부터 · 가입하면 마케팅 서비스까지 · 자세한 것은 상담)."""
import hashlib
import json
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).parent / "data"
BRAND = "JD8"
TEL = "1566-3046"
KAKAO = "https://pf.kakao.com/_Izxnxgn/chat"
UPDATED = "2026-12-05"  # 본문·title 을 바꾼 날 올린다 (sitemap lastmod · <time> · dateModified 가 여기서 나온다)
SUFFIX = "타지역서비스 플레이스 등록"  # 사용자 지정 키워드 (2026-12-05)
OFFICE = {"법률·전문직": "의뢰인", "회생·채무": "의뢰인", "대출·금융": "고객"}  # 사무소형 업종군: 손님을 부르는 말


def h(seed):
    return int(hashlib.md5(seed.encode()).hexdigest()[:8], 16)


def pick(arr, seed):
    return arr[h(seed) % len(arr)]


def shuffle(arr, seed):
    return sorted(arr, key=lambda x: h(seed + str(x)))


def batchim(word):
    c = word.strip()[-1]
    if c.isascii():
        return c.lower() in "lmn013678"
    return 0xAC00 <= ord(c) <= 0xD7A3 and (ord(c) - 0xAC00) % 28 != 0


def j(word, a, b):
    """조사: j('수원', '은', '는') → 수원은. 으로/로는 ㄹ 받침도 '로'."""
    if a == "으로" and (not batchim(word) or (0xAC00 <= ord(word[-1]) <= 0xD7A3 and (ord(word[-1]) - 0xAC00) % 28 == 8)):
        return word + b
    return word + (a if batchim(word) else b)


def polite(clause):
    """데이터의 '~다' 문장 → '~습니다/ㅂ니다'"""
    s = clause.strip().rstrip(".")
    if not s.endswith("다"):
        return s + "."
    stem = s[:-1]
    last = stem[-1]
    if not 0xAC00 <= ord(last) <= 0xD7A3:
        return s + "."
    b = (ord(last) - 0xAC00) % 28
    if stem == "는" or stem.endswith(" 는"):
        return stem[:-1] + "늡니다."
    if last == "는":
        return stem[:-1] + "습니다."
    if b in (0, 4):  # 크다 → 큽니다, 몰린다 → 몰립니다
        return stem[:-1] + chr(ord(last) - b + 17) + "니다."
    return stem + "습니다."


@lru_cache(None)
def load():
    inds = json.loads((DATA / "industries.json").read_text(encoding="utf-8"))
    sidos = json.loads((DATA / "regions.json").read_text(encoding="utf-8"))
    areas = [dict(a, sido=s) for s in sidos for a in s["areas"]]
    return {"inds": inds, "sidos": sidos, "areas": areas, "ind": {i["name"]: i for i in inds},
            "area": {a["label"]: a for a in areas}, "sido": {s["name"]: s for s in sidos}}


def kw_of(area, ind):
    return f'{area["label"]} {ind["name"]} {SUFFIX}'


def slug_of(area, ind):
    return kw_of(area, ind).replace(" ", "-")


def nchars(s):
    return len("".join(s.split()))


def para(seed, slots, extras=(), tail=False):
    """slots: [[문장 변형...], ...] 에서 하나씩 고르고, 200자에 못 미치면 extras 를 붙인다 (260자를 넘기지 않는다)."""
    out = [pick(v, f"{seed}{i}") for i, v in enumerate(slots)]
    for i, v in enumerate(extras):
        if nchars(" ".join(out)) >= 205:
            break
        s = pick(v, f"{seed}x{i}")
        if nchars(" ".join(out)) + nchars(s) <= 258:
            out.insert(len(out) if tail else len(out) - 1, s)
    while nchars(" ".join(out)) > 260 and len(out) > 3:
        out.pop(-1 if tail else -2)
    return " ".join(out)


def compose(area, ind):
    sd = area["sido"]
    L, N, code, U = area["label"], ind["name"], "070", sd["unit"]
    kw, s = kw_of(area, ind), slug_of(area, ind)
    cust = OFFICE.get(ind["group"], "손님")
    who = "사무소" if ind["group"] in ("법률·전문직", "회생·채무") else "업체"
    go = "상담하러 갈" if ind["group"] in OFFICE else "출장 갈"
    work = "업무" if ind["group"] in OFFICE else "작업"
    pain = ind["pain"] if not any(w in ind["pain"] for w in ("페이지", "웹문서", "홈페이지")) else f"{cust}은 자기 지역 이름으로 검색해 사무실에서 먼 지역의 문의는 놓친다"
    nbs = [a["label"].split()[-1] for a in shuffle([a for a in sd["areas"] if a["label"] != L], s)] or [sd["name"]]
    nb = (nbs * 3)[:3]
    svcs = shuffle(ind["services"], s)
    S = [x["name"] for x in svcs if x["name"] != N][:3] or [N]
    S = (S * 3)[:3]
    q = [x["searches"][0] for x in svcs]
    q = (q * 2)[:2]
    # 서비스 설명이 비어 있는 업종(브랜드·프랜차이즈 본사 50개)은 업종의 고르는 기준·본사 문장으로 채운다
    alt = [ind[k] for k in ("decide", "hq", "radius") if (ind.get(k) or "").strip()]
    note = [polite(x["note"]) if (x.get("note") or "").strip() else polite(alt[i % len(alt)]) for i, x in enumerate(svcs)]
    cust_i, cust_n, who_g = j(cust, "이", "가"), j(cust, "은", "는"), j(who, "이", "가")
    L_n, N_l = j(L, "은", "는"), j(N, "을", "를")

    # h1 수식어: 키워드에 '플레이스 등록'이 이미 있어 수식어는 번호·요금·서비스 쪽으로. 40자 안에 드는 것 중 해시로 고른다(짧은 것은 긴 키워드용 대비).
    subs = [f"{code} 번호 개통부터 마케팅까지", f"{S[0]} 문의를 {code} 번호로", f"{nb[0]}·{nb[1]}까지 넓히기", f"{code} 번호로 {S[0]} 문의 받기",
            "회선당 월 1,000원·무약정", f"{code} 번호 개통", "월 1,000원", "무약정"]
    fit = [x for x in subs[:5] if len(f"{kw} {x}") <= 40] or [x for x in subs[5:] if len(f"{kw} {x}") <= 40][:1]
    h1sub = pick(fit, s + "h1") if fit else ""
    head = f"{kw} {h1sub}".strip()
    title = f"{head} | {BRAND}" if len(f"{head} | {BRAND}") <= 40 else head

    desc = f"{kw} — {code} 번호 개통과 플레이스 등록, {S[0]}·{S[1]} 마케팅까지. 회선당 월 1,000원·무약정, 카톡·전화 상담"
    if len(desc) > 80:
        desc = f"{kw} — {code} 번호 개통과 플레이스 등록, {S[0]} 마케팅까지. 회선당 월 1,000원·무약정 상담"
    if len(desc) > 80:
        desc = f"{kw} — {code} 번호 개통과 플레이스 등록. 회선당 월 1,000원·무약정 상담"

    lead = pick([
        f"{j(kw, '은', '는')} {L}에 사무실이 없는 {N} {who_g} {code} 번호를 개통하고 플레이스에 등록해, {L} {cust}의 전화를 받는 서비스입니다. {BRAND}에서 가입하면 마케팅 서비스까지 함께 진행합니다.",
        f"{j(kw, '은', '는')} {code} 번호를 회선으로 개통해 {L} {cust}의 {N} 문의 전화를 받고, 그 번호로 플레이스 등록까지 진행하는 서비스입니다. {BRAND}은 가입한 {who}에 마케팅 서비스를 함께 진행합니다.",
        f"{j(kw, '은', '는')} {L}까지 {go} 수 있는 {N} {who_g} {L} 문의를 받을 {code} 번호와 플레이스 등록으로 그 지역 검색에 이름을 올리는 서비스입니다. 가입하면 {BRAND}이 마케팅 서비스까지 함께 진행합니다.",
    ], s + "lead")

    summary = " ".join([
        pick([f"{L} {cust_n} {L} 이름을 붙여 {N_l} 검색하고, 지도는 가까운 {who}부터 보여 줍니다.",
              f"{L}에서 {N_l} 찾는 {cust}에게는 {L} 안에 등록된 {who}부터 보입니다."], s + "s0"),
        pick([f"타지역서비스는 {code} 번호를 개통하고 그 번호로 플레이스 등록을 진행해 이 거리를 좁힙니다.",
              f"{code} 번호를 개통하고 플레이스에 등록하면 {L} 검색에도 {who} 정보를 올릴 수 있습니다."], s + "s1"),
        f"{kw} 요금은 회선당 월 1,000원이고 약정이 없으며 100회선부터 신청합니다.",
        pick([f"가입한 {who}에는 {BRAND}이 마케팅 서비스를 함께 진행하고, 자세한 내용은 상담에서 안내합니다.",
              f"{BRAND}은 가입한 {who}의 마케팅 서비스까지 맡으며, 범위는 상담에서 정합니다."], s + "s3"),
    ])
    facts = [("대상 지역", f"{L} ({sd['full']})"), ("대상 업종", f"{N} — {S[0]}·{S[1]} 등"),
             ("요금·약정", "회선당 월 1,000원 · 무약정"), ("신청 단위", "100회선부터, 지역별로 나눠 신청")]

    p1 = para(s + "p1", [
        [f"'{L} {q[0]}'처럼 검색하는 {cust}에게는 {L} 가까이에 등록된 {who}부터 보입니다.",
         f"{cust_i} {L}에서 {N_l} 찾을 때 지도는 {L} 주소와 번호를 가진 {who}부터 보여 줍니다.",
         f"지도 검색은 거리를 기준으로 삼아, {L} {cust}에게는 {L} 안에 등록된 {N} {who_g} 앞에 나옵니다."],
        [f"{N} {who}의 사정은 {L}에서도 같습니다 — {polite(pain)}",
         f"{j(L, '을', '를')} 오가는 {N} {who}라면 익숙한 이야기입니다 — {polite(pain)}"],
        [f"{j(nb[0], '이나', '나')} {nb[1]}에 사무실이 있어도 {L}까지 {go} 수 있다면, {L} 검색에도 이름이 있어야 전화가 옵니다.",
         f"사무실이 {nb[0]} 쪽에 있고 {L}까지 {go} 수 있는 {who}라면 {L} 검색에 보이지 않는 만큼 문의를 놓칩니다."],
        [f"{j(kw, '은', '는')} 이 빈자리를 {code} 번호와 플레이스 등록으로 메우는 방법입니다.",
         f"이 빈자리를 {code} 번호와 플레이스 등록으로 메우는 것이 {kw}입니다."],
    ], [[f"{N} 일은 사무실 주변에서만 나오지 않아 {L}도 범위에 들어옵니다 — {polite(ind['radius'])}"], [pick(sd["traits"], s + "tr")],
        [f"{L} {cust}의 전화는 {L} 검색에 보이는 {N} {who}로 먼저 갑니다."]])

    p2 = para(s + "p2", [
        [f"타지역서비스는 사무실이 없는 지역마다 070 번호를 개통해, 그 번호로 걸려 온 {N} 문의 전화를 쓰던 전화로 받는 통신 서비스입니다.",
         f"타지역서비스의 첫 단계는 {L} 문의를 받을 070 번호를 회선으로 개통하는 일입니다."],
        [f"{L} {N} 문의를 받을 번호는 070으로 시작합니다.", f"{L}용으로 여는 번호는 070으로 시작하는 번호입니다."],
        [f"개통한 {code} 번호로 {N} 문의 전화가 오면 사장님 휴대폰이나 사무실 전화로 바로 연결됩니다.",
         f"{L} {cust_i} 이 번호로 전화하면 지금 쓰시는 휴대폰이나 사무실 전화가 울립니다."],
        [f"그다음 {code} 번호와 {S[0]}·{S[1]} 같은 서비스 내용을 담아 플레이스 등록을 신청합니다.",
         f"이어서 이 번호와 {N} {who} 정보로 플레이스 등록을 진행합니다."],
        [f"등록 승인과 노출 위치는 플랫폼 심사 기준에 따르며, {BRAND}은 신청과 정보 구성을 맡습니다.",
         f"승인 여부는 플랫폼 심사에 따르고, {BRAND}은 신청 서류와 등록 정보 구성을 맡습니다."],
    ], [[f"전화기를 새로 놓거나 {L}에 사무실을 얻을 필요는 없습니다."],
        [f"번호는 {L}처럼 신청한 지역마다 따로 엽니다."],
        [f"{nb[0]}·{nb[1]}처럼 함께 신청하는 지역도 같은 순서로 번호를 열고 등록을 신청합니다."]])

    p3 = para(s + "p3", [
        [f"{L} {cust_n} '{L} {q[0]}', '{L} {q[1]}'처럼 지역 이름에 필요한 일을 붙여 검색합니다.",
         f"검색창에는 '{L} {q[0]}', '{L} {q[1]}'처럼 지역 이름과 필요한 일이 함께 들어옵니다."],
        [f"{L}의 {S[0]} 문의는 대개 이럴 때 들어옵니다 — {note[0]}", f"{L}에서 먼저 볼 것은 {S[0]}입니다 — {note[0]}"],
        [f"{L} {cust_n} {S[1]}도 따로 검색합니다 — {note[1 % len(note)]}", f"{L}에서는 {S[1]} 문의도 이어집니다 — {note[1 % len(note)]}"],
        [f"그래서 플레이스에 등록할 때 {S[0]}·{S[1]}·{S[2]}처럼 실제로 하는 일을 서비스 항목으로 빠짐없이 적습니다.",
         f"등록 정보의 서비스 항목에는 {S[0]}, {S[1]}, {S[2]}처럼 실제로 하는 일만 골라 넣습니다."],
    ], [[f"{L} 등록은 문의가 느는 때보다 먼저 마쳐 두는 편이 좋습니다 — {polite(ind['season'])}"],
        [f"{nb[0]}·{nb[2]}에서도 같은 검색이 생기므로 지역마다 번호를 따로 둡니다."],
        [f"{L} 문의도 같은 070 번호로 받습니다."]])

    p4 = para(s + "p4", [
        [f"{kw} 요금은 070 번호 1회선에 월 1,000원입니다.", f"요금은 {code} 번호 1회선에 월 1,000원입니다."],
        [f"{N} {who}도 약정 기간 없이 이용합니다.", f"약정 기간은 없어 {N} 일이 있는 동안만 써도 됩니다."],
        [f"신청은 {j(L, '을', '를')} 포함해 100회선부터 받습니다.", f"신청 단위는 {L} 회선을 포함해 100회선부터입니다."],
        [f"{sd['name']}에는 {len(sd['areas'])}개 {j(U, '이', '가')} 있어, {L} 한 곳이 아니라 {nb[0]}·{nb[1]}·{nb[2]}처럼 실제로 {go} 수 있는 지역을 묶어 회선을 나눕니다.",
         f"회선은 {L} 한 곳에 몰지 않고 {nb[0]}·{nb[1]}·{nb[2]}처럼 실제로 {go} 수 있는 지역에 나눠 둡니다."],
        [f"어느 지역에 몇 회선을 둘지는 {N} 일의 범위를 듣고 상담에서 정합니다.",
         f"지역별 회선 수는 {N} {who}의 영업 범위를 듣고 상담에서 함께 정합니다."],
        [f"결제 방식과 그 밖의 자세한 내용도 {N} 상담에서 안내합니다.", f"그 밖의 조건과 {L} 진행 일정은 상담에서 자세히 안내합니다."],
    ], [[f"상담 때 {go} 수 있는 {U} 목록을 알려 주시면 회선 배분을 바로 잡을 수 있습니다."],
        [f"{j(L, '과', '와')} 시·도가 다른 지역을 함께 신청해도 됩니다."]])

    p5 = para(s + "p5", [
        [f"{BRAND}은 타지역서비스에 가입한 {who}에 마케팅 서비스까지 함께 진행합니다.",
         f"타지역서비스에 가입하면 {BRAND}이 마케팅 서비스를 함께 진행합니다."],
        [f"번호와 등록만 있으면 {L} {cust_i} 무엇을 보고 전화할지가 비어 있기 때문입니다.",
         f"번호를 열고 등록을 마쳐도, {L} {cust_i} 고를 근거가 없으면 전화로 이어지지 않기 때문입니다."],
        [f"{L}에서 {N_l} 찾는 {cust_n} 보통 이렇게 고릅니다 — {polite(ind['decide'])}",
         f"{L} {cust}의 기준은 업종마다 다르고, {N} 쪽은 이렇습니다 — {polite(ind['decide'])}"],
        [f"그래서 {S[0]}, {S[1]} 같은 실제 {work} 내용을 그 기준에 맞춰 정리해 보여 줍니다.",
         f"그 기준에 맞춰 {S[0]}·{S[1]} 같은 실제 내용을 정리하는 일이 마케팅 서비스의 출발입니다."],
        [f"마케팅 서비스의 범위와 순서는 {N} 업종과 {L} 등 신청 지역 수에 따라 달라 상담에서 정합니다.",
         f"무엇을 어디까지 진행할지는 {N} 업종과 신청 지역 수를 듣고 상담에서 안내합니다."],
    ], [[f"{BRAND}은 jd8.co.kr에서 업종별 홈페이지와 지역 검색 페이지를 만들어 온 회사입니다."]])

    hurry = (f"{N} 문의는 급한 경우가 많아 걸려 온 전화를 바로 받는 것이 중요합니다." if ind.get("urgent")
             else f"{N} 문의는 여러 곳을 비교하는 경우가 많아, 놓친 전화에 다시 거는 것부터 챙깁니다.")
    p6 = para(s + "p6", [
        [f"첫째, 실제로 {go} 수 있는 지역만 신청합니다. {L} 문의를 받고도 갈 수 없다면 {cust}의 신뢰만 잃습니다.",
         f"첫째, {L}까지 실제로 {go} 수 있는지부터 봅니다. 갈 수 없는 지역의 번호는 열지 않는 것이 맞습니다."],
        [f"둘째, {L} 플레이스 등록은 플랫폼 심사를 거치므로 승인과 순위는 약속할 수 없습니다.",
         f"둘째, {L} 플레이스 등록에는 플랫폼 심사가 있어 승인 여부와 노출 순위를 미리 약속하지 않습니다."],
        [f"셋째, {code} 번호로 오는 전화를 누가 언제 받을지 정해 둡니다. {hurry}"],
        [f"넷째, {N} {who} 이름과 소개는 실제 사업자 정보와 같게 적습니다.",
         f"넷째, 등록하는 {N} {who} 이름과 소개는 사업자 정보와 다르지 않게 씁니다."],
    ], [[f"확인이 끝나면 {L}부터 열고 {nb[1]}·{nb[2]} 순서로 넓혀 갈 수 있습니다."],
        [f"{S[0]}·{S[1]} 자료와 {work} 내용을 미리 모아 두면 {L} 등록 정보를 구성하기 수월합니다."]], tail=True)

    sections = [
        (pick([f"{kw}: {L} 검색에 보이지 않는 이유", f"{kw}: {L} 문의를 놓치는 까닭"], s + "h2a"), p1),
        (pick([f"{kw} — {code} 번호 개통에서 플레이스 등록까지", f"{kw} — 번호 개통과 플레이스 등록 순서"], s + "h2b"), p2),
        (pick([f"{L} {cust_i} {N_l} 찾을 때 쓰는 검색어", f"{L}에서 들어오는 {N} 검색어와 서비스 항목"], s + "h2c"), p3),
        (pick([f"{kw}: 요금과 가입 조건", f"{kw}: 회선 요금·약정·신청 단위"], s + "h2d"), p4),
        (pick([f"가입하면 함께 진행하는 {N} 마케팅 서비스", f"번호 개통 뒤 이어지는 {N} 마케팅 서비스"], s + "h2e"), p5),
        (pick([f"{kw} — 가입 전에 확인할 것", f"{kw} — 신청 전 확인할 네 가지"], s + "h2f"), p6),
    ]

    pool = [
        (f"{L}에 사무실이 없어도 가입할 수 있나요?", f"네, 가능합니다. 타지역서비스는 사무실이 없는 지역마다 070 번호를 개통하는 서비스입니다. 다만 {L}까지 실제로 {go} 수 있어야 합니다."),
        (f"{kw} 요금은 얼마인가요?", f"회선당 월 1,000원입니다. 약정은 없고 100회선부터 신청합니다. {L} 밖의 지역을 함께 넣는 조건은 상담에서 안내합니다."),
        ("약정 기간이 있나요?", f"없습니다. {N} {who}도 타지역서비스를 약정 없이 이용합니다."),
        (f"{code} 번호로 온 전화는 어디로 받나요?", f"쓰시던 전화로 받습니다. 개통한 {code} 번호로 걸려 온 전화가 사장님 휴대폰이나 사무실 전화로 연결됩니다."),
        ("플레이스 등록은 신청하면 바로 되나요?", f"아닙니다. {L} 등록도 플랫폼 심사를 거치며 승인 여부와 걸리는 기간은 심사 기준에 따릅니다."),
        ("마케팅 서비스는 무엇을 해 주나요?", f"가입한 {who}에 {BRAND}이 함께 진행하는 서비스입니다. 범위는 {N} 업종과 신청 지역 수에 따라 달라 상담에서 정합니다."),
        (f"{L} 말고 {nb[0]}·{nb[1]}도 같이 신청할 수 있나요?", f"네, 가능합니다. 100회선 안에서 실제로 {go} 수 있는 지역에 회선을 나눠 신청합니다."),
        (f"{S[0]}만 하는데도 신청할 수 있나요?", f"네, 가능합니다. 등록 정보에는 {S[0]}처럼 실제로 하시는 일만 서비스 항목으로 넣습니다."),
        ("상담은 어떻게 받나요?", f"세 가지 방법이 있습니다. 이 페이지의 가입 상담 신청서, 카카오톡 채널, 전화 {TEL} 가운데 편한 쪽으로 {L} {N} 상담이라고 알려 주시면 됩니다."),
        (f"{go} 수 없는 지역까지 넣어도 되나요?", f"권하지 않습니다. {L} 밖이라도 갈 수 없는 지역은 문의가 와도 받을 수 없고, 실제 영업과 다른 등록은 심사에서도 문제가 됩니다."),
    ]
    faq = shuffle(pool[2:], s + "faq")[:2]
    faq = [pool[0], pool[1]] + faq if h(s + "f") % 2 else [pool[1], pool[0]] + faq

    return {"slug": s, "kw": kw, "h1sub": h1sub, "title": title, "desc": desc, "cat": f"{sd['name']} · {ind['group']}",
            "lead": lead, "summary": summary, "facts": facts, "sections": sections, "faq": faq,
            "L": L, "N": N, "code": code, "cust": cust, "who": who, "nb": nbs, "q": q, "S": S}
