"""11-3. 에이전트 기억을 위한 시간 지식그래프 — 사실이 바뀌면 지우지 말고 '유효 기간'을 닫기

두 가지 시간을 함께 기록합니다(이중 시간, bi-temporal).
  valid_from/valid_to : 그 사실이 현실에서 참이었던 기간
  recorded            : 에이전트가 그 사실을 알게 된(기록한) 날
대화 내용과 인물은 가상입니다.
"""
from dataclasses import dataclass
from datetime import date


@dataclass
class Fact:
    s: str
    p: str
    o: str
    valid_from: date
    recorded: date
    valid_to: date | None = None
    closed_on: date | None = None        # 유효 기간을 닫은(알게 된) 날
    source: str = ""


class OverwriteMemory:
    """비교용 ①: 키(주어, 관계)마다 값 하나만 — 바뀌면 덮어씀"""
    def __init__(self):
        self.m = {}

    def add(self, s, p, o, **_):
        self.m[(s, p)] = o

    def ask(self, s, p, **_):
        return self.m.get((s, p))


class AppendMemory:
    """비교용 ②: 들은 말을 전부 쌓기만 함"""
    def __init__(self):
        self.m = []

    def add(self, s, p, o, **_):
        self.m.append((s, p, o))

    def ask(self, s, p, **_):
        return [o for a, b, o in self.m if (a, b) == (s, p)]


class TemporalMemory:
    """시간 지식그래프: 같은 (주어, 관계)에 값이 하나뿐인 관계는 새 사실이 오면 옛 사실의 유효 기간을 닫음"""
    SINGLE = {"소속팀", "담당 고객"}

    def __init__(self):
        self.facts: list[Fact] = []

    def add(self, s, p, o, valid_from, recorded, source=""):
        if p in self.SINGLE:
            for f in self.facts:
                if (f.s, f.p) == (s, p) and f.valid_to is None and f.valid_from < valid_from:
                    f.valid_to, f.closed_on = valid_from, recorded   # 지우지 않고 닫기(무효화)
        self.facts.append(Fact(s, p, o, valid_from, recorded, source=source))

    def ask(self, s, p, as_of, known_at=None):
        """as_of 시점에 참이던 값. known_at 을 주면 '그때까지 알고 있던 것'만 사용"""
        out = []
        for f in self.facts:
            if (f.s, f.p) != (s, p) or (known_at and f.recorded > known_at):
                continue                                   # 그때는 아직 몰랐던 사실
            end = f.valid_to if (known_at is None or (f.closed_on and f.closed_on <= known_at)) else None
            if f.valid_from <= as_of and (end is None or as_of < end):
                out.append(f.o)
        return out


# 대화에서 뽑은 사실들 (기록한 날 순서)
EVENTS = [
    ("서윤", "소속팀", "데이터팀", date(2026, 1, 2), date(2026, 1, 5), "1월 5일 대화: '저 데이터팀이에요'"),
    ("서윤", "담당 고객", "가람상사", date(2026, 3, 1), date(2026, 3, 3), "3월 3일 대화"),
    ("서윤", "소속팀", "AI플랫폼팀", date(2026, 7, 1), date(2026, 7, 10), "7월 10일 대화: '7월부터 AI플랫폼팀으로 옮겼어요'"),
    ("서윤", "담당 고객", "누리은행", date(2026, 9, 1), date(2026, 9, 2), "9월 2일 대화"),
]
mems = {"① 덮어쓰기": OverwriteMemory(), "② 쌓기만": AppendMemory(), "③ 시간 지식그래프": TemporalMemory()}
for s, p, o, vf, rec, src in EVENTS:
    for m in mems.values():
        m.add(s, p, o, valid_from=vf, recorded=rec, source=src)

QUESTIONS = [("지금 서윤의 소속팀은?", "소속팀", date(2026, 12, 9)),
             ("5월에 서윤은 어느 팀이었나?", "소속팀", date(2026, 5, 15)),
             ("8월에 서윤이 맡던 고객은?", "담당 고객", date(2026, 8, 15))]
for q, p, when in QUESTIONS:
    print(q)
    for name, m in mems.items():
        print(f"   {name:<10} → {m.ask('서윤', p, as_of=when)}")
    print()

tm = mems["③ 시간 지식그래프"]
print("7월 5일에 '서윤 소속팀'을 물었다면? (현실은 이미 바뀌었지만 아직 듣기 전)")
print(f"   그날 알던 것 기준 → {tm.ask('서윤', '소속팀', as_of=date(2026, 7, 5), known_at=date(2026, 7, 5))}")
print(f"   지금 아는 것 기준 → {tm.ask('서윤', '소속팀', as_of=date(2026, 7, 5))}")

print("\n시간 지식그래프에 남아 있는 사실 (지운 것 없음)")
for f in tm.facts:
    print(f"   ({f.s}, {f.p}, {f.o}) 유효 {f.valid_from} ~ {f.valid_to or '현재'} · 기록 {f.recorded}{f' · 닫은 날 {f.closed_on}' if f.closed_on else ''} · 근거 {f.source}")
