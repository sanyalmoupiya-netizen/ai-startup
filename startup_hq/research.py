"""Live public-web market research via the DDGS search package.

Search results are leads, not verified facts. Preserve URLs and snippets for review.
"""
from dataclasses import asdict, dataclass
from ddgs import DDGS

@dataclass
class Evidence:
    query: str
    title: str
    url: str
    snippet: str

def market_search(problem_space: str, region: str = "global", max_results: int = 5) -> list[dict]:
    queries = [
        f"{problem_space} customer pain points market demand {region}",
        f"{problem_space} competitors pricing alternatives {region}",
        f"{problem_space} market size growth trends {region}",
        f"{problem_space} customer acquisition channels sales challenges",
        f"{problem_space} small business startup opportunities willingness to pay",
    ]
    found, seen = [], set()
    with DDGS() as ddgs:
        for query in queries:
            try:
                rows = ddgs.text(query, max_results=max_results)
                for row in rows:
                    url = row.get("href") or row.get("url") or ""
                    if not url or url in seen:
                        continue
                    seen.add(url)
                    found.append(asdict(Evidence(
                        query=query,
                        title=row.get("title", ""),
                        url=url,
                        snippet=row.get("body", row.get("snippet", "")),
                    )))
            except Exception as exc:
                found.append(asdict(Evidence(query, "SEARCH_ERROR", "", str(exc))))
    return found
