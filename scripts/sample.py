import io, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
from compose import compose, load, nchars
d = load()
for a, i in ((sys.argv[1], sys.argv[2]),) if len(sys.argv) > 2 else (("성남", "누수탐지"), ("부산 해운대구", "법무사")):
    p = compose(d["area"][a], d["ind"][i])
    print(p["title"], len(p["title"])); print(p["desc"], len(p["desc"])); print(p["cat"]); print(p["lead"]); print(p["summary"]); print(p["facts"])
    for h2, t in p["sections"]:
        print("##", h2); print(t, nchars(t))
    for q, ans in p["faq"]:
        print("Q", q); print("A", ans)
    print("=" * 40)
