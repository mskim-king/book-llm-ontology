"""10-2. 제조 설비 고장 원인 추적 — 알람에서 고장 모드 후보와 영향 범위를 그래프로 찾기

설비·센서·고장 모드 데이터는 code/data/factory.ttl (가상).
"""
from pathlib import Path

from rdflib import Graph, Namespace, RDFS

EX = Namespace("http://example.org/factory#")
g = Graph()
g.parse(Path(__file__).parent / "data" / "factory.ttl", format="turtle")
g.bind("ex", EX)
L = lambda n: str(g.value(n, RDFS.label))  # noqa: E731

print("오늘 알람")
for a in sorted(g.subjects(EX.fromSensor, None)):
    print(f"   {g.value(a, EX.time)}  {L(g.value(a, EX.fromSensor))}: {L(g.value(a, EX.observed))}")

# 1) 알람 → 센서가 감시하는 부품 → 그 부품에 생기는 고장 모드, 증상이 몇 개 맞는지 세기
CANDIDATES = """
SELECT ?fm ?part (COUNT(DISTINCT ?obs) AS ?hit) WHERE {
  ?a ex:fromSensor ?s ; ex:observed ?obs .
  ?s ex:monitors ?part .
  ?fm ex:affects ?part ; ex:symptom ?obs .
} GROUP BY ?fm ?part ORDER BY DESC(?hit)"""
print("\n① 고장 모드 후보 (관찰된 증상 / 그 고장의 전체 증상)")
for fm, part, hit in g.query(CANDIDATES):
    total = len(set(g.objects(fm, EX.symptom)))
    missing = [L(x) for x in g.objects(fm, EX.symptom)
               if (None, EX.observed, x) not in g]
    note = f" · 확인할 증상: {', '.join(missing)}" if missing else ""
    print(f"   {L(fm)} @ {L(part)}  {hit}/{total}{note}")

# 2) 근거 경로: 알람 → 센서 → 부품 ← 고장 모드
print("\n② 1순위 후보의 근거 경로")
top_fm, top_part, _ = next(iter(g.query(CANDIDATES)))
for a, s in g.subject_objects(EX.fromSensor):
    if (s, EX.monitors, top_part) in g and (top_fm, EX.symptom, g.value(a, EX.observed)) in g:
        print(f"   {L(g.value(a, EX.observed))} 알람 → {L(s)} → 감시 → {L(top_part)} ← 영향 ← {L(top_fm)}")

# 3) 영향 범위: 부품이 속한 설비부터 흐름(feeds)을 따라 끝까지
eq = g.value(None, EX.hasPart, top_part)
chain = []
while eq is not None:
    chain.append(L(eq))
    eq = g.value(eq, EX.feeds)
print(f"\n③ {L(top_part)}이 멈추면 영향받는 설비: {' → '.join(chain)}")
