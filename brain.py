import json
import re
import requests

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "qwen2.5:1.5b"

# Common non-Latin script ranges that indicate degenerate multilingual output for this English-first assistant.
_SUSPECT_SCRIPT_RE = re.compile(
    r"[\u1100-\u11FF\u3130-\u318F\uAC00-\uD7AF"  # Hangul
    r"\u3040-\u30FF"  # Hiragana/Katakana
    r"\u3400-\u4DBF\u4E00-\u9FFF\uF900-\uFAFF"  # CJK
    r"\u0400-\u04FF"  # Cyrillic
    r"\u0600-\u06FF"  # Arabic
    r"\u0590-\u05FF"  # Hebrew
    r"\u0900-\u097F"  # Devanagari
    r"\u0E00-\u0E7F"  # Thai
    r"]"
)


def is_garbled_response(text):
    """Heuristic guard against degenerate model output that can poison chat history."""
    if text is None:
        return True
    if not isinstance(text, str):
        text = str(text)
    if text.startswith("[Neural Link Error]") or text.startswith("[Directive Error]"):
        return False
    stripped = text.strip()
    if not stripped:
        return True
    if "\ufffd" in stripped:
        return True
    if sum(1 for c in stripped if ord(c) < 32 and c not in "\n\r\t") > 0:
        return True

    total = len(stripped)
    suspect = len(_SUSPECT_SCRIPT_RE.findall(stripped))
    # Short nonsense like "I.'/" or repetitive punctuation
    ascii_ok = sum(
        1
        for c in stripped
        if ord(c) < 128 and (c.isalnum() or c.isspace() or c in ".,!?;:'\"()-_/\\@#$%&*+=[]{}<>|~`")
    )
    if total >= 12 and suspect / total > 0.20:
        return True
    if total >= 8 and ascii_ok / total < 0.45 and suspect >= 2:
        return True
    if total <= 6 and not any(c.isalnum() for c in stripped):
        return True
    if total >= 20:
        words = re.findall(r"[A-Za-z]{2,}", stripped)
        if len(words) == 0 and ascii_ok / total < 0.60:
            return True
    return False


def safe_reply_text(reply, fallback="How disappointing—my cognition stuttered. State your directive again."):
    if is_garbled_response(reply):
        return fallback
    return reply


def ask_brain(messages, stream_to_console=True, num_predict=250, temperature=0.4):
    payload = {
        "model": MODEL_NAME,
        "messages": messages,
        "stream": True,
        "keep_alive": "30m",
        "options": {
            "num_ctx": 4096,
            "num_predict": num_predict,
            "temperature": temperature,
            "top_p": 0.9,
            "repeat_penalty": 1.15,
        },
    }
    full_reply = []
    try:
        with requests.post(OLLAMA_URL, json=payload, stream=True, timeout=(10, None)) as res:
            res.raise_for_status()
            for line in res.iter_lines():
                if not line:
                    continue
                chunk = json.loads(line.decode("utf-8"))
                token = chunk.get("message", {}).get("content", "")
                if token:
                    full_reply.append(token)
                    if stream_to_console:
                        print(token, end="", flush=True)
                if chunk.get("done"):
                    break
        if stream_to_console:
            print()
        return "".join(full_reply)
    except Exception as e:
        err = f"[Neural Link Error]: {e}"
        if stream_to_console:
            print(err)
        return err

