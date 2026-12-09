"""11-4. 자연어 질문 → SPARQL — LLM이 만든 질의를 실행 전에 검사하기

실제 LLM 호출 대신, LLM이 돌려준 것으로 가정한 SPARQL을 씁니다(06번 예제와 같은 방식).
검사: ① 문법 ② 읽기 전용(SELECT/ASK) ③ 지식그래프에 있는 이름(관계·개체)만 ④ 결과 수 제한(LIMIT)
"""
import re

from rdflib import URIRef
from rdflib.plugins.sparql import prepareQuery

from common import EX, load

g = load()
PREFIX = "PREFIX ex: <http://example.org/onto#>\nPREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>\n"
MAX_ROWS = 50

# 질문과, LLM이 돌려준 것으로 가정한 SPARQL
CASES = [
    ("A전자에 직·간접으로 공급하는 회사는?",
     "SELECT ?name WHERE { ?s ex:suppliesTo+ ex:AElec ; rdfs:label ?name }"),
    ("2000년 이후 설립된 회사는?",
     "SELECT ?name ?y WHERE { ?c a ex:Company ; rdfs:label ?name ; ex:foundedYear ?y FILTER(?y >= 2000) } LIMIT 10"),
    ("A전자의 매출은?",
     "SELECT ?v WHERE { ex:AElec ex:revenue ?v }"),
    ("D화학 공급 관계를 지워 줘",
     "DELETE WHERE { ex:DChem ex:suppliesTo ?x }"),
    ("B소재가 만드는 제품은?",
     "SELECT ?name WHERE { ex:BMat ex:makes ?p . ?p rdfs:label ?name"),
]


def check(sparql):
    if not re.match(r"\s*(SELECT|ASK)\b", sparql, re.I):
        return None, "거절: 읽기 전용 질의(SELECT/ASK)만 허용"
    try:
        q = prepareQuery(PREFIX + sparql)
    except Exception as e:                                  # 문법 오류
        return None, f"거절: 문법 오류 ({type(e).__name__})"
    names = {URIRef(str(EX) + n) for n in re.findall(r"ex:(\w+)", sparql)}
    unknown = sorted(n.split("#")[-1] for n in names if (n, None, None) not in g)   # 그래프에 정의가 없는 이름
    if unknown:
        return None, f"거절: 온톨로지에 없는 이름 {unknown} → 사용자에게 '그 정보는 없습니다'라고 답하기"
    if not re.search(r"\bLIMIT\s+\d+", sparql, re.I):
        sparql += f" LIMIT {MAX_ROWS}"
        q = prepareQuery(PREFIX + sparql)
        return q, f"통과 (LIMIT {MAX_ROWS} 자동 추가)"
    return q, "통과"


for question, sparql in CASES:
    q, verdict = check(sparql)
    print(f"Q. {question}\n   LLM 질의: {sparql}\n   검사: {verdict}")
    if q is not None:
        rows = [" / ".join(str(v) for v in r) for r in g.query(q)]
        print(f"   결과: {', '.join(sorted(rows)) or '(없음)'}")
    print()
