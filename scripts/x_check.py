"""python -I scripts/x_check.py [표본 수] — 빌드 없이 조합기를 직접 돌려 형식 규칙을 잰다 (검수 1단계).
전 페이지: h1·title·description 중복 0, title 40자, description 45~80자. 표본: 절 문단 200~260자, 본문 1,800~3,000자,
키워드 8~20회, 조사 오류, 같은 업종·같은 지역 페이지끼리 같은 문장 비율(40% 이하)."""
import random
import io
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from compose import ANGLES, batchim, compose, load, nchars  # noqa: E402

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
d = load()
n_sample = int(sys.argv[1]) if len(sys.argv) > 1 else 400
bad = Counter()
seen = {"h1": Counter(), "title": Counter(), "desc": Counter()}
show = {}


def flag(key, page, detail=""):
    bad[key] += 1
    show.setdefault(key, f'{page["kw"]} {detail}')


def body(p):
    return [p["lead"], p["summary"]] + [x for _, x in p["sections"]] + [a for _, a in p["faq"]]


def sentences(p):
    return {s.strip() for t in body(p) for s in re.split(r"(?<=[.?!])\s+", t) if len(s.strip()) > 12}


A = [a for a, _ in ANGLES]
for area in d["areas"]:
    for ind in d["inds"]:
      for ang in A:
        p = compose(area, ind, ang)
        h1 = f'{p["kw"]} {p["h1sub"]}'.strip()
        seen["h1"][h1] += 1
        seen["title"][p["title"]] += 1
        seen["desc"][p["desc"]] += 1
        if len(p["title"]) > 40:
            flag("title 40자 초과", p, p["title"])
        if not p["title"].startswith(h1):
            flag("title 앞 != h1", p)
        if not p["h1sub"]:
            flag("h1 수식어 없음", p)
        if not 45 <= len(p["desc"]) <= 80:
            flag("description 45~80 밖", p, f'{len(p["desc"])}자 {p["desc"]}')
for k, c in seen.items():
    dup = sum(v - 1 for v in c.values() if v > 1)
    if dup:
        bad[f"{k} 중복"] = dup

random.seed(7)
pairs = [(random.choice(d["areas"]), random.choice(d["inds"]), random.choice(A)) for _ in range(n_sample)]
lens = []
for area, ind, ang in pairs:
    p = compose(area, ind, ang)
    for i, (h2, t) in enumerate(p["sections"], 1):
        if not 200 <= nchars(t) <= 260:
            flag(f"절 {i} 문단 200~260 밖", p, f"{nchars(t)}자")
    total = sum(nchars(t) for t in body(p)) + sum(nchars(h) for h, _ in p["sections"]) + sum(nchars(q) for q, _ in p["faq"])
    lens.append(total)
    text = " ".join(body(p) + [h for h, _ in p["sections"]] + [q for q, _ in p["faq"]])
    k = text.count(p["kw"]) + 2  # 핵심 요약·FAQ h2 에 한 번씩 더 들어간다
    if not 8 <= k <= 20:
        flag("키워드 8~20회 밖", p, f"{k}회")
    if sum(p["kw"] in h for h, _ in p["sections"]) + 2 < 4:
        flag("키워드 h2 4개 미만", p)
    if m := re.search(r"[가-힣]\((이|가|을|를|은|는)\)|은는|을를|  |\{|\}|None|\[\]|' ?'", text):
        flag("조사·치환 오류", p, m.group(0))
    for tok in (p["L"], p["N"], p["kw"]):  # 받침에 안 맞는 조사
        for a, b in (("을", "를"), ("은", "는"), ("이나", "나"), ("과", "와")):
            wrong = b if batchim(tok) else a
            if f"{tok}{wrong} " in text:
                flag("조사·치환 오류", p, f"{tok}{wrong}")
    if len({q for q, _ in p["faq"]}) != 4:
        flag("FAQ 4개 아님", p)

# 같은 문장 비율: 같은 업종·다른 지역, 같은 지역·다른 업종
rates = {"같은 업종": [], "같은 지역": [], "같은 지역·분야": []}
for _ in range(150):
    a1, a2 = random.sample(d["areas"], 2)
    i1, i2 = random.sample(d["inds"], 2)
    g = random.choice(A)
    for key, x, y in (("같은 업종", compose(a1, i1, g), compose(a2, i1, g)), ("같은 지역", compose(a1, i1, g), compose(a1, i2, g)), ("같은 지역·분야", compose(a1, i1, A[0]), compose(a1, i1, A[1]))):
        sx, sy = sentences(x), sentences(y)
        rates[key].append(len(sx & sy) / min(len(sx), len(sy)))
for key, r in rates.items():
    avg, mx = sum(r) / len(r), max(r)
    print(f"같은 문장 비율({key} 150쌍): 평균 {avg:.0%} · 최대 {mx:.0%}")
    if avg > 0.40:
        bad[f"같은 문장 40% 초과({key})"] = 1

print(f"전체 {len(d['areas']) * len(d['inds']) * len(A):,}쪽 · 표본 {n_sample}쪽 본문 {min(lens):,}~{max(lens):,}자 (평균 {sum(lens) // len(lens):,}, 머리글·링크 제외)")
for k, v in bad.items():
    print(f"미달 {k}: {v}건  예) {show.get(k, '')}")
print("통과" if not bad else "미달 있음")
sys.exit(1 if bad else 0)
