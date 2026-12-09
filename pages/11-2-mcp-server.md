<!--
**상태**: 🔵 검토 중
**분류**: 11. 요즘 주목받는 주제
**태그**: #동향 #MCP #에이전트
**작성일**: 2026-12-09
-->
> 📅 **최종 확인**: 2026-12-09

05-4에서 지식그래프를 에이전트의 조회 도구로 주는 방법을 봤습니다. 문제는 사내 챗봇, 코딩 도우미, 분석 에이전트마다 **연결 방식이 달라** 같은 도구를 여러 번 만들어야 한다는 점입니다. **MCP(Model Context Protocol)**는 AI 애플리케이션과 외부 도구·데이터를 잇는 방식을 표준화한 프로토콜입니다. 이 페이지에서는 지식그래프 조회 기능을 실제로 동작하는 MCP 서버로 만들어 봅니다.

[TOC]

## 요약

- MCP 서버는 **도구(tools)·자원(resources)·프롬프트(prompts)**를 내보내고, MCP를 지원하는 AI 도구는 같은 서버에 연결해 씁니다.
- 공식 Python SDK(`mcp` 2.3)로 회사 찾기·공급사 조회·경쟁사 조회 **도구 3개**와 관계 목록 **자원 1개**를 만들었습니다.
- 같은 프로세스 안에서 클라이언트로 불러 보는 시험까지 실행했고, AI가 보는 **도구 설명은 함수의 설명 문자열**에서 나왔습니다.

![도구마다 따로 연결하지 말고 MCP 서버 하나로 — 채팅](../assets/p11-2-chat-mcp.png)

## MCP 서버가 내보내는 것

MCP 명세(2026-12-09 확인, 최신 판 경로 `2026-07-28`)는 서버 기능을 다음 세 가지로 설명합니다.

| 기능 | 명세의 설명 (요약) | 이 예제에서 |
|---|---|---|
| 도구 (tools) | AI 모델이 실행하는 함수 | `find_company`, `get_suppliers`, `get_competitors` |
| 자원 (resources) | 사용자나 AI 모델이 쓰는 맥락과 데이터 | `kg://schema` (관계 이름 목록) |
| 프롬프트 (prompts) | 사용자를 위한 틀이 있는 메시지와 작업 흐름 | (이 예제에서는 쓰지 않음) |

온톨로지의 관계 목록을 **자원**으로 내보내면, AI가 "이 지식그래프에서 무엇을 물을 수 있는지"를 먼저 알 수 있습니다. 05-4에서 말한 '지도' 역할입니다.

## 코드

전체 코드는 `code/18_kg_mcp_server.py`입니다. 이 예제만 `pip install "mcp>=2.3"`(Python 3.11 이상)가 필요합니다. SDK 2.x는 서버 클래스로 `MCPServer`를 씁니다.

```python
from mcp import Client
from mcp.server import MCPServer

mcp = MCPServer("company-kg")


@mcp.tool()
def get_suppliers(company: str) -> list[dict]:
    """회사의 공급사를 단계(1=직접 공급)와 함께 돌려줍니다. 입력은 회사 이름."""
    target = BY_LABEL[company]
    rows = g.query(SUPPLIERS, initBindings={"target": target})
    return sorted(({"name": label(g, s), "step": int(step)} for s, step in rows), key=lambda r: r["step"])


@mcp.resource("kg://schema")
def schema() -> str:
    """이 지식그래프가 가진 관계 이름 목록"""
    props = sorted(f"{label(g, p)}({p.split('#')[-1]})" for p in g.subjects(RDF.type, OWL.ObjectProperty))
    return "관계: " + ", ".join(props)


async def demo():
    async with Client(mcp) as client:                    # 같은 프로세스 안에서 연결 (시험용)
        tools = await client.list_tools()
        r = await client.call_tool("get_suppliers", {"company": "A전자"})
```

`python 18_kg_mcp_server.py serve`로 실행하면 표준 입출력(stdio) 서버가 되어, MCP를 지원하는 AI 도구의 설정에 등록해 쓸 수 있습니다. 등록 방법은 도구마다 다르므로 각 도구의 문서를 따릅니다.

## 실행 결과

```text
서버가 알려 준 도구:
   find_company: 회사 이름으로 지식그래프 ID를 찾습니다.
   get_suppliers: 회사의 공급사를 단계(1=직접 공급)와 함께 돌려줍니다. 입력은 회사 이름.
   get_competitors: 회사의 경쟁사 이름 목록(경쟁 관계는 양방향).

자원 kg://schema:
   관계: 경쟁한다(competesWith), 공급한다(suppliesTo), 근무한다(worksFor), 만든다(makes), 속한 산업(inIndustry)

AI 도구가 하듯 차례로 불러 보기:
   find_company({"name": "A전자"}) → {"id": "ex:AElec", "name": "A전자"}
   get_suppliers({"company": "A전자"}) → {"result": [{"name": "B소재", "step": 1}, {"name": "D화학", "step": 2}]}
   get_competitors({"company": "A전자"}) → {"result": ["C전자"]}
   get_suppliers({"company": "C전자"}) → {"result": [{"name": "D화학", "step": 1}]}
```

![질문이 지식그래프까지 가는 길](../assets/p11-2-flow-mcp.png)

## 해석

- **도구 설명이 곧 사용 설명서**: 클라이언트가 받은 도구 설명은 함수에 적은 설명 문자열 그대로입니다. AI는 이 설명을 보고 도구를 고르므로, 입력이 무엇인지까지 분명하게 씁니다.
- **자원으로 지도를 줍니다**: `kg://schema`가 온톨로지에서 관계 이름을 읽어 돌려줬습니다. 온톨로지를 고치면 자원도 자동으로 바뀝니다.
- **결과는 05-4의 예시와 같습니다**: A전자의 공급사는 B소재(1단계)·D화학(2단계), 경쟁사 C전자의 공급사는 D화학이어서, D화학이 양쪽 공급망에 모두 있다는 결론을 이 도구들로 낼 수 있습니다.
- **조회 도구만 내보냈습니다**: 수정이 필요하면 11-1의 액션처럼 조건과 승인을 갖춘 도구로 따로 설계합니다.

<!-- crosslinks:start -->
[[TIP("📚 시리즈 함께 보기")]]

- 『AI 300% 활용법』 [07-2. MCP: AI와 도구를 잇는 표준](https://wikidocs.net/496535) — MCP가 무엇이고 어떻게 연결하는지
- 『AI 300% 활용법』 [07-1. AI 에이전트란](https://wikidocs.net/496534) — AI 에이전트의 기본 개념

[[/TIP]]
<!-- crosslinks:end -->

## 실무 체크포인트

- [ ] 목적이 분명한 작은 도구로 나누고 설명 문자열을 구체적으로 썼는가
- [ ] 온톨로지(관계 목록)를 자원으로 내보냈는가
- [ ] 수정 기능은 빼거나, 조건·승인을 갖춘 액션으로 분리했는가
- [ ] 서버마다 접근할 수 있는 데이터 범위와 사용자 권한을 정했는가
- [ ] SDK 버전을 고정하고, 명세가 바뀌면 09-1에 기록하는가

## 근거·출처

| 구분 | 출처 | 비고 |
|---|---|---|
| 명세 | [Model Context Protocol Specification](https://modelcontextprotocol.io/specification/latest) | 도구·자원·프롬프트 (2026-12-09 확인) |
| SDK | [MCP Python SDK (GitHub)](https://github.com/modelcontextprotocol/python-sdk) | `MCPServer`, `Client` — 예제는 `mcp` 2.3.0 으로 실행 |

## 관련 페이지

- 11-1. '행동하는' 온톨로지: 객체·링크·액션
- 11-3. 에이전트 기억을 위한 시간 지식그래프
- 📚 05-4. 온톨로지 기반 AI 에이전트
