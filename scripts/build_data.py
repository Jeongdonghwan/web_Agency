"""python -I scripts/build_data.py — web.jd8.co.kr(jd8_web_prj) 업종 데이터에서 법률·전문직·회생 28개만 → data/industries.json
지역(data/regions.json)은 taji_prj 에서 만든 것을 그대로 쓴다 (17 시·도, 252 시·군·구)."""
import json
from pathlib import Path

SRC = Path("C:/side_Prj/jd8_web_prj/data/industries-all.json")
OUT = Path(__file__).parent.parent / "data" / "industries.json"
CAT = {"변호사": ["법률사무소", "변호사", "이혼변호사", "형사변호사", "교통사고변호사", "상속변호사", "부동산변호사", "행정소송변호사", "학교폭력변호사"],
       "법무·등기·공증": ["법무사", "공증사무소", "행정사"],
       "세무·회계·노무": ["세무사", "회계사", "노무사", "감정평가사", "손해사정", "특허사무소"]}
cat = {n: c for c, names in CAT.items() for n in names}
inds = [i for i in json.loads(SRC.read_text(encoding="utf-8")) if i["group"] in ("법률·전문직", "회생·채무")]
for i in inds:
    i["cat"] = cat.get(i["name"], "회생·파산")
    assert i.get("regulated"), i["name"]
order = list(CAT) + ["회생·파산"]
inds.sort(key=lambda i: order.index(i["cat"]))
OUT.write_text(json.dumps(inds, ensure_ascii=False), encoding="utf-8")
print(len(inds), "개 분야")
