"""10-4. 규정 준수 점검 — 사내 규정 조항을 SHACL로 옮겨 데이터 목록을 자동 점검하고, 위반마다 조항을 함께 보여 주기

데이터: code/data/compliance.ttl, 규칙: code/data/compliance_shapes.ttl (모두 가상)
"""
from collections import defaultdict
from pathlib import Path

from pyshacl import validate
from rdflib import Graph, Namespace, RDFS
from rdflib.namespace import SH

EX = Namespace("http://example.org/comp#")
D = Path(__file__).parent / "data"
data = Graph().parse(D / "compliance.ttl", format="turtle")
shapes = Graph().parse(D / "compliance_shapes.ttl", format="turtle")

conforms, report, _ = validate(data, shacl_graph=shapes, advanced=True)
print(f"데이터 {len(set(data.subjects(None, EX.Dataset)))}건 점검 · 규칙(조항) {len(set(shapes.subjects(EX.clause, None)))}개 · 모두 지킴: {conforms}\n")


def shape_of(r):
    """결과를 만든 형태(shape). 속성 형태라면 그것을 가진 노드 형태로 올라감"""
    s = report.value(r, SH.sourceShape)
    parent = shapes.value(None, SH.property, s)
    return parent if parent is not None else s


by_data = defaultdict(list)
for r in report.subjects(SH.resultSeverity, None):
    clause = shapes.value(shape_of(r), EX.clause)
    by_data[report.value(r, SH.focusNode)].append((str(data.value(clause, RDFS.label)), str(report.value(r, SH.resultMessage))))

for ds in sorted(data.subjects(None, EX.Dataset)):
    items = sorted(by_data.get(ds, []))
    mark = "✓" if not items else "✗"
    print(f"{mark} {data.value(ds, RDFS.label)}")
    for clause, msg in items:
        print(f"    - [{clause}] {msg}")

print("\n조항별 위반 수")
count = defaultdict(int)
for items in by_data.values():
    for clause, _ in items:
        count[clause] += 1
for clause, n in sorted(count.items()):
    print(f"   {clause}: {n}건")
