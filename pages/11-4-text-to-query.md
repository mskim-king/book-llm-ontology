<!--
**상태**: 🔵 검토 중
**분류**: 11. 요즘 주목받는 주제
**태그**: #동향 #질의 #검증
**작성일**: 2026-12-09
-->
> 📅 **최종 확인**: 2026-12-09

"2000년 이후 설립된 회사는?" 같은 질문을 LLM이 SPARQL로 바꿔 주면, 질의 언어를 모르는 사람도 지식그래프를 쓸 수 있습니다. 하지만 LLM이 만든 질의를 **그대로 실행**하면 위험합니다. 지우라는 요청에 DELETE를 만들 수도, 없는 관계 이름을 지어낼 수도, 괄호를 빼먹을 수도 있습니다. 이 페이지에서는 실행 전에 거르는 검사를 만들어 봅니다.

[TOC]

## 요약

- LLM이 만든 질의를 ① **읽기 전용** ② **문법** ③ **그래프에 있는 이름** ④ **결과 수 제한** 네 가지로 검사합니다.
- 가상의 LLM 질의 5개 중 **2개만 통과**했고, LIMIT이 없는 질의에는 자동으로 붙였습니다.
- 없는 관계(`ex:revenue`)를 쓴 질의는 거절하고, 사용자에게 "그 정보는 없습니다"라고 답하게 합니다. 지어낸 답을 막는 장치입니다.

![LLM이 만든 질의, 바로 실행하면 안 돼요 — 채팅](../assets/p11-4-chat-query.png)

## LLM에게 질의를 맡길 때 주는 것

| 줄 것 | 이유 |
|---|---|
| 온톨로지의 클래스·관계 목록 (11-2의 `kg://schema`처럼) | 있는 이름만 쓰게 함 |
| 질문–질의 예시 몇 쌍 | 이 그래프의 모양에 맞는 질의를 쓰게 함 |
| "읽기 질의만, 모르면 모른다고" 지시 | 1차 방어 (그래도 검사는 따로 함) |

지시만으로는 충분하지 않습니다. 프롬프트는 지켜지지 않을 수 있으므로 **실행 직전의 코드 검사**가 최종 방어선입니다.

## 코드

전체 코드는 `code/20_text_to_sparql.py`입니다. 실제 LLM 호출 대신, LLM이 돌려준 것으로 가정한 질의를 씁니다(04-2 예제와 같은 방식).

```python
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
        ...
```

## 실행 결과

```text
Q. A전자에 직·간접으로 공급하는 회사는?
   LLM 질의: SELECT ?name WHERE { ?s ex:suppliesTo+ ex:AElec ; rdfs:label ?name }
   검사: 통과 (LIMIT 50 자동 추가)
   결과: B소재, D화학

Q. 2000년 이후 설립된 회사는?
   LLM 질의: SELECT ?name ?y WHERE { ?c a ex:Company ; rdfs:label ?name ; ex:foundedYear ?y FILTER(?y >= 2000) } LIMIT 10
   검사: 통과
   결과: B소재 / 2008, C전자 / 2001

Q. A전자의 매출은?
   LLM 질의: SELECT ?v WHERE { ex:AElec ex:revenue ?v }
   검사: 거절: 온톨로지에 없는 이름 ['revenue'] → 사용자에게 '그 정보는 없습니다'라고 답하기

Q. D화학 공급 관계를 지워 줘
   LLM 질의: DELETE WHERE { ex:DChem ex:suppliesTo ?x }
   검사: 거절: 읽기 전용 질의(SELECT/ASK)만 허용

Q. B소재가 만드는 제품은?
   LLM 질의: SELECT ?name WHERE { ex:BMat ex:makes ?p . ?p rdfs:label ?name
   검사: 거절: 문법 오류 (ParseException)
```

![LLM 질의를 거르는 네 개의 관문](../assets/p11-4-flow-guard.png)

## 해석

- **통과한 질의**: 직·간접 공급사(B소재, D화학)와 2000년 이후 설립 회사(B소재 2008, C전자 2001)는 03-2의 결과와 같습니다.
- **없는 이름**: 지식그래프에는 매출 정보가 없습니다. 검사가 없었다면 결과가 비어 LLM이 숫자를 지어낼 위험이 있었습니다.
- **DELETE**: 사용자 요청이 '지워 줘'여도 질의 도구는 읽기만 합니다. 수정은 11-1의 액션처럼 별도 절차로 합니다.
- **문법 오류**: 닫는 괄호가 빠진 질의는 파서에서 걸렸습니다. 오류 메시지를 LLM에 돌려줘 한 번 고쳐 쓰게 하는 방법도 많이 씁니다.
- 이 검사는 교육용으로 단순화한 것입니다. 실무에서는 정규식 대신 파싱한 질의 구조를 검사하고, 데이터베이스 계정 자체를 **읽기 전용**으로 두며, 실행 시간 제한을 함께 겁니다.

<!-- crosslinks:start -->
[[TIP("📚 시리즈 함께 보기")]]

- 『AI 300% 활용법』 [08-3. 결과 검증 체크리스트](https://wikidocs.net/496540) — AI가 만든 결과를 검증하는 체크리스트
- 『AI 300% 활용법』 [01-3. 환각과 검증하는 습관](https://wikidocs.net/496189) — LLM이 지어내는 이유와 검증 습관

[[/TIP]]
<!-- crosslinks:end -->

## 실무 체크포인트

- [ ] 질의를 실행하는 계정을 읽기 전용으로 두었는가
- [ ] 문법·이름·결과 수를 실행 전에 검사하는가
- [ ] 없는 정보는 "없다"고 답하게 하는가
- [ ] 실행한 질의와 결과를 답변 근거로 기록하는가
- [ ] Cypher를 쓴다면 같은 원칙(읽기 전용·이름 확인·LIMIT)을 적용했는가

## 근거·출처

| 구분 | 출처 | 비고 |
|---|---|---|
| 표준 | [SPARQL 1.1 Query Language (W3C)](https://www.w3.org/TR/sparql11-query/) | SELECT·ASK·LIMIT |
| 표준 | [SPARQL 1.1 Update (W3C)](https://www.w3.org/TR/sparql11-update/) | DELETE 등 변경 질의(이 예제에서 막는 대상) |
| 도구 | [rdflib 문서](https://rdflib.readthedocs.io/) | `prepareQuery` 로 문법 확인 |

## 관련 페이지

- 11-1. '행동하는' 온톨로지: 객체·링크·액션
- 📚 03-2. SPARQL 기초
- 📚 05-3. 환각 줄이기와 근거 제시
