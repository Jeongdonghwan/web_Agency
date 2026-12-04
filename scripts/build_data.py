"""python -I scripts/build_data.py — jd8.co.kr(web_Agency) 업종·시도 데이터 + 추가 업종 → data/industries.json, data/regions.json
브랜드 본사·프랜차이즈 본사 업종군은 뺀다(찾아가는 업종이 아니라 대상이 아니다)."""
import collections
import json
from pathlib import Path

SRC = Path("C:/side_Prj/web_Agency/data/webdoc")
DATA = Path(__file__).parent.parent / "data"
BRAND = {"화장품 브랜드", "건강기능식품 브랜드", "식품 브랜드", "생활·펫 브랜드", "프랜차이즈 본사"}
CODE = {"서울": "02", "경기": "031", "인천": "032", "강원": "033", "충남": "041", "대전": "042", "충북": "043", "세종": "044",
        "부산": "051", "울산": "052", "대구": "053", "경북": "054", "경남": "055", "전남": "061", "광주": "062", "전북": "063",
        "제주": "064"}
METRO = {"서울", "부산", "대구", "인천", "광주", "대전", "울산", "세종", "제주"}  # 지역 이름 앞에 시도를 붙인다 (부산 해운대구)

inds = [i for i in json.loads((SRC / "industries.json").read_text(encoding="utf-8")) if i["group"] not in BRAND]
RENAME = {"커튼": "커텐", "폐기물처리": "폐기물", "중고가전매입": "중고가전", "화물운송": "화물", "줄눈시공": "줄눈", "페인트": "페인트시공", "방수": "방수시공"}  # 사용자가 준 업종 이름 그대로
for i in inds:
    i["name"] = RENAME.get(i["name"], i["name"])
have = {i["name"] for i in inds}
inds += [i for i in json.loads((DATA / "extra_industries.json").read_text(encoding="utf-8")) if i["name"] not in have]
assert len({i["name"] for i in inds}) == len(inds)
(DATA / "industries.json").write_text(json.dumps(inds, ensure_ascii=False), encoding="utf-8")

sidos = json.loads((SRC / "sido.json").read_text(encoding="utf-8"))
short = lambda a: (a[:-1] if len(a) > 2 and a[-1] == "시" else a).replace(" 동지역", "")  # 수원시 → 수원, 군·구는 그대로
count = collections.Counter(short(a) for s in sidos if s["name"] not in METRO for a in s["areas"])
out = []
for s in sidos:
    areas = []
    for a in s["areas"]:
        label = f'{s["name"]} {short(a)}' if s["name"] in METRO or count[short(a)] > 1 else short(a)
        areas.append({"name": a, "label": label})
    out.append({"name": s["name"], "full": s["full"], "unit": s["unit"], "code": CODE[s["name"]], "traits": s["traits"], "areas": areas})
labels = [a["label"] for s in out for a in s["areas"]]
assert len(set(labels)) == len(labels), [k for k, v in collections.Counter(labels).items() if v > 1]
(DATA / "regions.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
print(f"업종 {len(inds)}개 · 시도 {len(out)}곳 · 지역 {len(labels)}곳 · 지역×업종 {len(inds) * len(labels):,}쪽")
