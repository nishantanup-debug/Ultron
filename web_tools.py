
import datetime
import platform
import time
import requests
import bs4
from ddgs import DDGS

_CACHE = {"timestamp": 0, "briefing": ""}
CACHE_TTL = 1800  # Refresh automatic global briefing every 30 minutes

def get_live_context(city="Greater Noida"):
    """Injects real-time clock, OS info, weather, and live India + World headlines."""
    now = datetime.datetime.now().strftime("%A, %B %d, %Y | %I:%M %p")
    sys_info = f"OS: {platform.system()} {platform.release()} | Python: {platform.python_version()}"

    if time.time() - _CACHE["timestamp"] > CACHE_TTL or not _CACHE["briefing"]:
        weather = "Unavailable"
        world_news = "Unavailable"
        india_news = "Unavailable"
        try:
            w_res = requests.get(f"https://wttr.in{city}?format=%C+%t", timeout=3)
            if w_res.status_code == 200:
                weather = w_res.text.strip()
        except Exception:
            pass

        try:
            w_items = DDGS().news("breaking world news today", max_results=2)
            if w_items:
                world_news = " | ".join([f"{n['title']} ({n.get('source', '')})" for n in w_items])
        except Exception:
            pass

        try:
            i_items = DDGS().news("India top news today", max_results=2)
            if i_items:
                india_news = " | ".join([f"{n['title']} ({n.get('source', '')})" for n in i_items])
        except Exception:
            pass

        _CACHE["briefing"] = (
            f"Weather ({city}): {weather}\n"
            f"Live World Headlines: {world_news}\n"
            f"Live India Headlines: {india_news}"
        )
        _CACHE["timestamp"] = time.time()

    return f"System Clock: {now}\n{sys_info}\n{_CACHE['briefing']}"

def fetch_news(query):
    """Fetches actual news articles for any country, topic, or specific year."""
    try:
        results = DDGS().news(query, max_results=4)
        if results:
            formatted = []
            for r in results:
                date_str = r.get("date", "")[:10]
                source = r.get("source", "Unknown")
                formatted.append(f"- [{date_str}] {r['title']} ({source}): {r['body'][:160]}")
            return "\n".join(formatted)

        web_res = DDGS().text(f"{query} news events", max_results=4)
        if web_res:
            return "\n".join([f"- {r['title']}: {r['body'][:180]}" for r in web_res])

        return f"No news found for '{query}'."
    except Exception as e:
        return f"News fetch error: {e}"

def search_web(query):
    """Fetches top 3 public web snippets."""
    try:
        results = DDGS().text(query, max_results=3)
        if not results:
            return "No results found."
        return "\n".join([f"- {r['title']}: {r['body'][:180]} ({r['href']})" for r in results])
    except Exception as e:
        return f"Search error: {e}"

def scrape_page(url):
    """Extracts clean text from a URL without loading scripts or styles."""
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        res = requests.get(url, headers=headers, timeout=6)
        soup = bs4.BeautifulSoup(res.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer"]):
            tag.decompose()
        return soup.get_text(separator=" ", strip=True)[:1500]
    except Exception as e:
        return f"Scrape error: {e}"
