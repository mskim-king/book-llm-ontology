"""11-2. 지식그래프를 MCP 서버로 — 어떤 MCP 지원 AI 도구에서든 같은 조회 도구를 쓰게 하기

필요: pip install "mcp>=2.3" (Python 3.11 이상). 이 예제만 필요합니다.
python 18_kg_mcp_server.py        → 같은 프로세스 안에서 클라이언트로 도구를 불러 보는 시험
python 18_kg_mcp_server.py serve  → 표준 입출력(stdio) 서버로 실행 (AI 도구 설정에 등록할 때)
"""
import asyncio
import json
import sys

from mcp import Client
from mcp.server import MCPServer
from rdflib import OWL, RDF, RDFS
from rdflib.plugins.sparql import prepareQuery

from common import EX, load, label

g = load()
mcp = MCPServer("company-kg")
BY_LABEL = {str(o): s for s, o in g.subject_objects(RDFS.label)}

SUPPLIERS = prepareQuery("""
SELECT ?s (COUNT(?mid) AS ?step) WHERE {
  ?s ex:suppliesTo+ ?mid . ?mid ex:suppliesTo* ?target .
} GROUP BY ?s""", initNs={"ex": EX})


@mcp.tool()
def find_company(name: str) -> dict:
    """회사 이름으로 지식그래프 ID를 찾습니다."""
    node = BY_LABEL.get(name)
    return {"id": node.n3(g.namespace_manager), "name": name} if node else {"error": f"'{name}' 없음"}


@mcp.tool()
def get_suppliers(company: str) -> list[dict]:
    """회사의 공급사를 단계(1=직접 공급)와 함께 돌려줍니다. 입력은 회사 이름."""
    target = BY_LABEL[company]
    rows = g.query(SUPPLIERS, initBindings={"target": target})
    return sorted(({"name": label(g, s), "step": int(step)} for s, step in rows), key=lambda r: r["step"])


@mcp.tool()
def get_competitors(company: str) -> list[str]:
    """회사의 경쟁사 이름 목록(경쟁 관계는 양방향)."""
    n = BY_LABEL[company]
    return sorted({label(g, x) for x in g.objects(n, EX.competesWith)} | {label(g, x) for x in g.subjects(EX.competesWith, n)})


@mcp.resource("kg://schema")
def schema() -> str:
    """이 지식그래프가 가진 관계 이름 목록 (AI가 무엇을 물을 수 있는지 아는 지도)"""
    props = sorted(f"{label(g, p)}({p.split('#')[-1]})" for p in g.subjects(RDF.type, OWL.ObjectProperty))
    return "관계: " + ", ".join(props)


async def demo():
    async with Client(mcp) as client:                    # 같은 프로세스 안에서 연결 (시험용)
        tools = await client.list_tools()
        print("서버가 알려 준 도구:")
        for t in tools.tools:
            print(f"   {t.name}: {t.description}")
        print("\n자원 kg://schema:")
        res = await client.read_resource("kg://schema")
        print("   " + res.contents[0].text)
        print("\nAI 도구가 하듯 차례로 불러 보기:")
        for name, args in [("find_company", {"name": "A전자"}),
                           ("get_suppliers", {"company": "A전자"}),
                           ("get_competitors", {"company": "A전자"}),
                           ("get_suppliers", {"company": "C전자"})]:
            r = await client.call_tool(name, args)
            out = r.structured_content or json.loads(r.content[0].text)
            print(f"   {name}({json.dumps(args, ensure_ascii=False)}) → {json.dumps(out, ensure_ascii=False)}")


if __name__ == "__main__":
    if sys.argv[1:] == ["serve"]:
        mcp.run()
    else:
        asyncio.run(demo())
