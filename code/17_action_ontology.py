"""11-1. '행동하는' 온톨로지 — 객체·링크(의미)에 액션(변경 규칙)을 더하기

Palantir 문서가 말하는 의미 요소(객체·속성·링크)와 실행 요소(액션) 구분을 흉내 낸 교육용 예제입니다.
실제 제품의 API와는 관계없고, 데이터(창고·주문)는 가상입니다.
"""
from rdflib import Graph, Literal, Namespace, RDF, RDFS

EX = Namespace("http://example.org/ops#")
g = Graph()
g.bind("ex", EX)

# ---------- 의미 요소: 객체 유형·속성·링크 ----------
for wh, name, stock in [(EX.WH_Seoul, "서울 창고", 120), (EX.WH_Busan, "부산 창고", 15)]:
    g.add((wh, RDF.type, EX.Warehouse)); g.add((wh, RDFS.label, Literal(name)))
    g.add((wh, EX.stock, Literal(stock)))
g.add((EX.O1, RDF.type, EX.Order)); g.add((EX.O1, RDFS.label, Literal("주문 O1 (부산 고객 40개)")))
g.add((EX.O1, EX.quantity, Literal(40))); g.add((EX.O1, EX.shipsFrom, EX.WH_Busan))
g.add((EX.O1, EX.status, Literal("대기")))

USERS = {"민준": {"물류담당"}, "AI 비서": {"제안자"}}
AUDIT = []


# ---------- 실행 요소: 액션 유형 ----------
def transfer_stock(user, src, dst, qty, reason):
    """액션 '재고 이동': 매개변수 → 제출 조건 확인 → 한 번에 변경 → 기록"""
    checks = [
        ("권한: 물류담당만 실행", "물류담당" in USERS.get(user, set())),
        ("수량은 1 이상", qty >= 1),
        (f"출발 창고 재고({g.value(src, EX.stock)}) ≥ 수량({qty})", g.value(src, EX.stock).toPython() >= qty),
        ("출발·도착 창고가 다름", src != dst),
    ]
    failed = [name for name, ok in checks if not ok]
    AUDIT.append((user, "재고 이동", f"{g.value(src, RDFS.label)}→{g.value(dst, RDFS.label)} {qty}개", "거절" if failed else "실행", reason))
    if failed:
        return "거절(통과 못 한 조건): " + "; ".join(failed)
    g.set((src, EX.stock, Literal(g.value(src, EX.stock).toPython() - qty)))
    g.set((dst, EX.stock, Literal(g.value(dst, EX.stock).toPython() + qty)))
    return "실행 완료"


def assign_order(user, order, wh):
    """액션 '주문 출고 확정': 출고 창고 재고가 충분할 때만 상태를 바꾸고 재고를 줄임"""
    qty = g.value(order, EX.quantity).toPython()
    ok = "물류담당" in USERS.get(user, set()) and g.value(wh, EX.stock).toPython() >= qty
    AUDIT.append((user, "출고 확정", str(g.value(order, RDFS.label)), "실행" if ok else "거절", ""))
    if not ok:
        return "거절: 권한 또는 재고 부족"
    g.set((wh, EX.stock, Literal(g.value(wh, EX.stock).toPython() - qty)))
    g.set((order, EX.status, Literal("출고 확정")))
    return "실행 완료"


def show(title):
    print(title)
    for wh in sorted(g.subjects(RDF.type, EX.Warehouse)):
        print(f"   {g.value(wh, RDFS.label)} 재고 {g.value(wh, EX.stock)}")
    print(f"   {g.value(EX.O1, RDFS.label)}: {g.value(EX.O1, EX.status)}")


show("처음 상태")
print("\n① AI 비서가 바로 출고 확정을 시도 →", assign_order("AI 비서", EX.O1, EX.WH_Busan))
print("② AI 비서가 재고 이동을 시도 →", transfer_stock("AI 비서", EX.WH_Seoul, EX.WH_Busan, 30, "부산 재고 부족 예상"))
print("③ 민준이 200개 이동을 시도 →", transfer_stock("민준", EX.WH_Seoul, EX.WH_Busan, 200, "실수 입력"))
print("④ 민준이 AI 제안대로 30개 이동 →", transfer_stock("민준", EX.WH_Seoul, EX.WH_Busan, 30, "AI 비서 제안 승인"))
print("⑤ 민준이 출고 확정 →", assign_order("민준", EX.O1, EX.WH_Busan))
print()
show("마지막 상태")
print("\n변경 기록")
for row in AUDIT:
    print("   " + " | ".join(x for x in row if x))
