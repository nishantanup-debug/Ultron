import requests
from ddgs import DDGS
HEADERS = {"User-Agent": "AETHER-Info-Engine/1.0"}

def _fetch_wiki_summary(topic):
    """Fetches a concise factual summary from Wikipedia's official REST API."""
    try:
        slug = topic.strip().replace(" ", "_")
        res = requests.get(f"https://wikipedia.org{slug}", headers=HEADERS, timeout=5)
        if res.status_code == 200:
            data = res.json()
            extract = data.get("extract", "")
            if extract:
                return f"[Encyclopedia]: {extract[:600]}"
    except Exception:
        pass
    return ""

def get_relevant_info(topic):
    """Combines encyclopedic background with the latest live web & news context."""
    sections = [f"=== RELEVANT INFO: {topic.upper()} ==="]

    wiki = _fetch_wiki_summary(topic)
    if wiki:
        sections.append(wiki)

    try:
        news = DDGS().news(topic, max_results=3)
        if news:
            sections.append("[Latest Developments]:")
            for n in news:
                date_str = n.get("date", "")[:10]
                sections.append(f"  - ({date_str}) {n['title']} — {n['body'][:140]}")
    except Exception:
        pass

    if len(sections) == 1:
        try:
            web = DDGS().text(topic, max_results=3)
            if web:
                sections.append("[Web Overview]:")
                for w in web:
                    sections.append(f"  - {w['title']}: {w['body'][:150]}")
        except Exception as e:
            sections.append(f"Lookup error: {e}")

    return "\n".join(sections) if len(sections) > 1 else f"No relevant info found for '{topic}'."
