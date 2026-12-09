"""10-3. 의약품 성분 중복·주의 조합 확인 — 분류 계층(하위 클래스)으로 규칙을 한 번만 적기

※ 제품·성분·규칙은 모두 교육용 가상 데이터이며 실제 복약 정보가 아닙니다.
데이터: code/data/drug.ttl
"""
from itertools import combinations
from pathlib import Path

from rdflib import Graph, Namespace, RDFS

EX = Namespace("http://example.org/drug#")
g = Graph()
g.parse(Path(__file__).parent / "data" / "drug.ttl", format="turtle")
L = lambda n: str(g.value(n, RDFS.label))  # noqa: E731


def ancestors(x):
    """성분 자신과 모든 상위 분류 (rdfs:subClassOf 를 끝까지 따라감)"""
    return set(g.transitive_objects(x, RDFS.subClassOf))


def check(products):
    print("확인할 제품: " + ", ".join(L(p) for p in products))
    found = False
    items = [(p, i) for p in products for i in g.objects(p, EX.contains)]
    for (p1, i1), (p2, i2) in combinations(items, 2):
        if p1 == p2:
            continue
        if i1 == i2:
            print(f"   ⚠ 같은 성분 중복: {L(i1)} ({L(p1)} + {L(p2)})")
            found = True
            continue
        parent = g.value(i1, RDFS.subClassOf)            # 바로 위 분류만 비교
        if parent == g.value(i2, RDFS.subClassOf):
            print(f"   ⚠ 같은 계열: {L(i1)}·{L(i2)} 모두 '{L(parent)}' ({L(p1)} + {L(p2)})")
            found = True
        for a, b in ((i1, i2), (i2, i1)):
            for ga in ancestors(a):
                for gb in g.objects(ga, EX.cautionWith):
                    if gb in ancestors(b):
                        print(f"   ⚠ 주의 조합: {L(a)}({L(ga)}) × {L(b)}({L(gb)}) ({L(p1)} + {L(p2)})")
                        found = True
    if not found:
        print("   ✓ 등록된 규칙에 걸리는 조합 없음")
    print()


check([EX.P1, EX.P2])   # 같은 성분이 두 제품에
check([EX.P2, EX.P4])   # 성분은 다르지만 같은 계열 + 계열 규칙
check([EX.P1, EX.P3])   # 걸리는 규칙 없음
n = sum(1 for _ in g.subjects(RDFS.subClassOf, EX.GroupAlpha)) * sum(1 for _ in g.subjects(RDFS.subClassOf, EX.Sedating))
print(f"계열 단위 주의 규칙 1줄이 성분 조합 {n}개(알파놀·알파민 × 솜닐)에 적용됩니다.")
