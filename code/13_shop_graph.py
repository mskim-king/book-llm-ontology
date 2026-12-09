"""10-1. 이커머스 상품 지식그래프 — "이 노트북에 맞는 충전기?"를 키워드 검색과 그래프로 비교

상품 데이터는 code/data/shop.ttl (가상). 관계 이름은 schema.org 의
isAccessoryOrSparePartFor(부속품·교체 부품), isSimilarTo(기능이 비슷한 상품)를 씁니다.
"""
from pathlib import Path

from rdflib import Graph, Literal, Namespace

EX = Namespace("http://example.org/shop#")
SCHEMA = Namespace("https://schema.org/")
g = Graph()
g.parse(Path(__file__).parent / "data" / "shop.ttl", format="turtle")
g.bind("ex", EX)
g.bind("schema", SCHEMA)

QUESTION = "가벼운 노트북 N1 충전기"

# 1) 키워드 검색: 질문 단어가 상품 이름에 몇 개 들어 있나
words = QUESTION.split()
print(f"질문: {QUESTION}\n")
print("① 키워드 검색 (이름에 겹치는 단어 수)")
scores = []
for c in g.subjects(None, EX.Charger):
    name = str(g.value(c, SCHEMA.name))
    scores.append((sum(w in name for w in words), name))
for hit, name in sorted(scores, reverse=True)[:3]:
    print(f"   {hit}개 겹침  {name}")

# 2) 규칙으로 '부속품' 관계 만들기: 단자가 같고 출력이 필요 출력 이상
RULE = """
CONSTRUCT { ?c schema:isAccessoryOrSparePartFor ?l }
WHERE {
  ?l a ex:Laptop ; ex:connector ?k ; ex:needWatt ?need .
  ?c a ex:Charger ; ex:connector ?k ; ex:watt ?w .
  FILTER (?w >= ?need)
}"""
new = g.query(RULE).graph
for t in new:
    g.add(t)
print(f"\n② 규칙으로 만든 '부속품' 관계 {len(new)}개")
for c, _, l in sorted(new):
    print(f"   {g.value(c, SCHEMA.name)} → {g.value(l, SCHEMA.name)}")

# 같은 노트북에 맞는 충전기끼리는 '비슷한 상품'
SIMILAR = """
CONSTRUCT { ?a schema:isSimilarTo ?b }
WHERE { ?a schema:isAccessoryOrSparePartFor ?l . ?b schema:isAccessoryOrSparePartFor ?l . FILTER (?a != ?b) }"""
for t in g.query(SIMILAR).graph:
    g.add(t)

# 3) 그래프 질의: N1 부속품 중 재고 있는 것, 없으면 비슷한 상품
ASK = """
SELECT ?name ?w ?stock WHERE {
  ?c schema:isAccessoryOrSparePartFor ex:N1 ; schema:name ?name ; ex:watt ?w ; ex:inStock ?stock .
} ORDER BY ?w"""
print("\n③ 그래프 질의: N1에 맞는 충전기")
for name, w, stock in g.query(ASK):
    print(f"   {name} ({w}W) · {'재고 있음' if stock.toPython() else '품절'}")

out = [c for c in g.subjects(SCHEMA.isAccessoryOrSparePartFor, EX.N1) if g.value(c, EX.inStock) == Literal(False)]
for c in out:
    alts = [g.value(a, SCHEMA.name) for a in g.objects(c, SCHEMA.isSimilarTo) if g.value(a, EX.inStock).toPython()]
    print(f"\n④ 품절 상품 '{g.value(c, SCHEMA.name)}'의 대체 상품: {', '.join(map(str, alts))}")
