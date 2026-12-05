import io, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
from compose import compose, load
d = load()
for L, N, g in [("수원", "이혼변호사", "hp"), ("부산 해운대구", "개인회생", "mkt"), ("천안", "세무사", "land")]:
    p = compose(d["area"][L], d["ind"][N], g)
    print("TITLE", p["title"], "\nDESC", p["desc"], "\nLEAD", p["lead"], "\nSUM", p["summary"])
    for h2, t in p["sections"]: print("##", h2, "\n", t)
    for q, a in p["faq"]: print("Q", q, "\nA", a)
    print("=" * 40)
