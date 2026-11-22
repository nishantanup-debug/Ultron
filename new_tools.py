from ddgs import DDGS

def fetch_news(query):
    """Fetches actual news articles for any country, topic, or specific year."""
    try:
        # 1. Try live news index first (includes publication date & outlet)
        results = DDGS().news(query, max_results=4)
        if results:
            formatted = []
            for r in results:
                date_str = r.get("date", "")[:10]
                source = r.get("source", "Unknown")
                formatted.append(f"- [{date_str}] {r['title']} ({source}): {r['body'][:160]}")
            return "\n".join(formatted)

        # 2. Fallback to general web search for past years (e.g., '2024 major events')
        web_res = DDGS().text(f"{query} news events", max_results=4)
        if web_res:
            return "\n".join([f"- {r['title']}: {r['body'][:180]}" for r in web_res])

        return f"No news found for '{query}'."
    except Exception as e:
        return f"News fetch error: {e}"
