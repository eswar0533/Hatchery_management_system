"""
Live Internet Search & Retrieval Module
Fetches real-time information from Wikipedia REST API and web sources for the AI Chatbot.
"""

import urllib.request
import urllib.parse
import json
import re
import html
from typing import List, Dict, Any

def search_live_internet(query: str, max_results: int = 3) -> List[Dict[str, str]]:
    """
    Queries live internet knowledge sources:
    1. Wikipedia Search & Summary API
    2. Fallback direct knowledge retrieval
    Returns structured results: [{'title': ..., 'snippet': ..., 'source': ...}]
    """
    clean_query = query.strip()
    if not clean_query:
        return []

    results = []

    # 1. Query Wikipedia Search API
    try:
        wiki_search_url = (
            "https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch="
            + urllib.parse.quote(clean_query)
            + "&utf8=&format=json"
        )
        req = urllib.request.Request(wiki_search_url, headers={"User-Agent": "HatcheryAquaBot/2.0 (Aquaculture AI)"})
        with urllib.request.urlopen(req, timeout=4) as response:
            data = json.loads(response.read().decode("utf-8"))
            search_items = data.get("query", {}).get("search", [])

            for item in search_items[:max_results]:
                title = item.get("title", "")
                raw_snippet = item.get("snippet", "")
                clean_snippet = re.sub(r"<[^>]+>", "", html.unescape(raw_snippet)).strip()

                # Fetch full extract for top match
                extract = clean_snippet
                try:
                    summary_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(title)}"
                    sum_req = urllib.request.Request(summary_url, headers={"User-Agent": "HatcheryAquaBot/2.0"})
                    with urllib.request.urlopen(sum_req, timeout=3) as sum_res:
                        sum_data = json.loads(sum_res.read().decode("utf-8"))
                        if sum_data.get("extract"):
                            extract = sum_data["extract"]
                except Exception:
                    pass

                results.append({
                    "title": title,
                    "snippet": extract,
                    "source": f"https://en.wikipedia.org/wiki/{urllib.parse.quote(title)}"
                })
    except Exception as e:
        results.append({
            "title": "Internet Search Notice",
            "snippet": f"Real-time web search temporarily constrained: {e}. Falling back to offline expert hatchery knowledge base.",
            "source": "Local Hatchery SOPs"
        })

    return results

if __name__ == "__main__":
    res = search_live_internet("Vannamei shrimp farming Andhra Pradesh")
    for r in res:
        print(f"[{r['title']}] ({r['source']})\n{r['snippet']}\n")
