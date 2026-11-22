import base64
import os
import shutil
import subprocess
import tempfile
import requests
from PIL import Image

try:
    import pytesseract
    HAS_OCR = True
except ImportError:
    HAS_OCR = False

OLLAMA_CHAT_URL = "http://localhost:11434/api/chat"

def capture_screen():
    """Captures the current Fedora desktop screen (supports Wayland & X11)."""
    out_path = os.path.join(tempfile.gettempdir(), "ultron_screen.png")
    if os.path.exists(out_path):
        os.remove(out_path)

    # Try Wayland (grim), GNOME Screenshot, or ImageMagick import
    cmds = [
        ("grim", ["grim", out_path]),
        ("gnome-screenshot", ["gnome-screenshot", "-f", out_path]),
        ("import", ["import", "-window", "root", out_path]),
    ]
    for tool, cmd in cmds:
        if shutil.which(tool):
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if os.path.exists(out_path):
                return out_path
    return None

def _has_vision_model():
    try:
        res = requests.get("http://localhost:11434/api/tags", timeout=2)
        models = [m["name"] for m in res.json().get("models", [])]
        for v in ("moondream", "llava-phi3", "minicpm-v"):
            for m in models:
                if v in m:
                    return m
    except Exception:
        pass
    return None

def analyze_image(image_path, user_question="Analyze this image or screen and give helpful suggestions."):
    """Analyzes an attached image or screenshot using local vision (if pulled) + fast OCR."""
    if not image_path or not os.path.exists(image_path):
        return "Image capture failed or file not found."

    # Resize down to max 1024px wide to save 4GB RAM and speed up processing
    resized_path = os.path.join(tempfile.gettempdir(), "ultron_vision_opt.jpg")
    with Image.open(image_path) as img:
        img = img.convert("RGB")
        if img.width > 1024:
            ratio = 1024 / float(img.width)
            img = img.resize((1024, int(img.height * ratio)))
        img.save(resized_path, "JPEG", quality=80)

    # 1. If a lightweight vision model (like moondream) is installed, query it directly
    vision_model = _has_vision_model()
    if vision_model:
        try:
            with open(resized_path, "rb") as f:
                b64_img = base64.b64encode(f.read()).decode("utf-8")
            payload = {
                "model": vision_model,
                "messages": [{"role": "user", "content": user_question, "images": [b64_img]}],
                "stream": False,
                "options": {"num_ctx": 1024, "num_predict": 220}
            }
            res = requests.post(OLLAMA_CHAT_URL, json=payload, timeout=30)
            if res.status_code == 200:
                return res.json().get("message", {}).get("content", "").strip()
        except Exception:
            pass

    # 2. Ultra-fast OCR fallback (~15 MB RAM): extracts visible text/code/errors for your main LLM
    if HAS_OCR:
        extracted = pytesseract.image_to_string(Image.open(resized_path)).strip()
        if extracted:
            return f"[SCREEN / IMAGE TEXT EXTRACTED]:\n{extracted[:1400]}"
    return "No readable text detected in image (tip: run 'ollama pull moondream' for full visual understanding)."
