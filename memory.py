
import datetime
import json
import os
import re

MEMORY_FILE = "ultron_memory.json"
MAX_SESSIONS = 10

# Keep in sync with brain.is_garbled_response safeguards for persisted history.
_SUSPECT_SCRIPT_RE = re.compile(
    r"[\u1100-\u11FF\u3130-\u318F\uAC00-\uD7AF\u3040-\u30FF"
    r"\u3400-\u4DBF\u4E00-\u9FFF\uF900-\uFAFF\u0400-\u04FF"
    r"\u0600-\u06FF\u0590-\u05FF\u0900-\u097F\u0E00-\u0E7F]"
)


def _looks_garbled_text(text):
    if not isinstance(text, str):
        return True
    if text.startswith("[Neural Link Error]") or text.startswith("[Directive Error]"):
        return False
    stripped = text.strip()
    if not stripped:
        return True
    if "\ufffd" in stripped or any(ord(c) < 32 and c not in "\n\r\t" for c in stripped):
        return True
    total = len(stripped)
    suspect = len(_SUSPECT_SCRIPT_RE.findall(stripped))
    ascii_ok = sum(
        1 for c in stripped
        if ord(c) < 128 and (c.isalnum() or c.isspace() or c in ".,!?;:'\"()-_/\\@#$%&*+=[]{}<>|~`")
    )
    if total >= 12 and suspect / total > 0.20:
        return True
    if total >= 8 and ascii_ok / total < 0.45 and suspect >= 2:
        return True
    if total <= 6 and not any(c.isalnum() for c in stripped):
        return True
    if total >= 20 and not re.findall(r"[A-Za-z]{2,}", stripped) and ascii_ok / total < 0.60:
        return True
    return False


def _sanitize_history(history):
    cleaned = []
    for msg in history or []:
        role = msg.get("role")
        content = msg.get("content", "")
        if role == "assistant" and _looks_garbled_text(content):
            continue
        cleaned.append({"role": role, "content": content})
    return cleaned

def load_store():
    if os.path.exists(MEMORY_FILE):
        try:
            with open(MEMORY_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if "sessions" in data and "facts" in data:
                    return data
        except Exception:
            pass
    return {"facts": [], "sessions": {}}

def save_store(store):
    with open(MEMORY_FILE, "w", encoding="utf-8") as f:
        json.dump(store, f, indent=2)

def create_new_session():
    store = load_store()
    session_id = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    store["sessions"][session_id] = {
        "title": "New Chat",
        "history": []
    }
    # Keep at most 10 chats; delete the oldest if over limit
    while len(store["sessions"]) > MAX_SESSIONS:
        oldest_key = next(iter(store["sessions"]))
        del store["sessions"][oldest_key]
    save_store(store)
    return session_id

def save_session_history(session_id, history, first_message=None):
    store = load_store()
    if session_id not in store["sessions"]:
        store["sessions"][session_id] = {"title": "New Chat", "history": []}
    if first_message and store["sessions"][session_id]["title"] == "New Chat":
        store["sessions"][session_id]["title"] = first_message[:35]
    # Drop corrupted assistant replies and keep last 8 messages so 4GB RAM never overflows
    store["sessions"][session_id]["history"] = _sanitize_history(history)[-8:]
    save_store(store)

def get_session_history(session_id):
    store = load_store()
    history = store["sessions"].get(session_id, {}).get("history", [])
    return _sanitize_history(history)

def list_sessions():
    store = load_store()
    return [(sid, data["title"]) for sid, data in store["sessions"].items()]

def delete_session(session_id):
    store = load_store()
    if session_id in store["sessions"]:
        del store["sessions"][session_id]
        save_store(store)
        return True
    return False

def get_facts():
    return load_store().get("facts", [])

def add_fact(fact):
    store = load_store()
    if fact not in store["facts"]:
        store["facts"].append(fact)
        save_store(store)
