import re
import shutil
import subprocess
import threading

try:
    import speech_recognition as sr
    HAS_SR = True
except ImportError:
    HAS_SR = False

def speak_text(text, enabled=True, on_start=None, on_end=None):
    """Speaks text in a cold, measured British Ultron cadence."""
    if not enabled:
        return
    clean = re.sub(r"[#*`=_]", "", text)[:500]
    engine = shutil.which("espeak-ng") or shutil.which("espeak")
    if not engine:
        return

    def _run():
        if on_start:
            on_start()
        try:
            subprocess.run(
                [engine, "-v", "en-gb+m3", "-p", "32", "-s", "150", clean],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        finally:
            if on_end:
                on_end()

    threading.Thread(target=_run, daemon=True).start()

def listen_once(timeout=5, phrase_limit=10):
    """Captures one spoken phrase from the microphone and returns transcribed text."""
    if not HAS_SR:
        return None, "SpeechRecognition/PyAudio not installed."
    recognizer = sr.Recognizer()
    try:
        with sr.Microphone() as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.4)
            audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_limit)
        text = recognizer.recognize_google(audio)
        return text, None
    except sr.WaitTimeoutError:
        return None, "No speech detected."
    except sr.UnknownValueError:
        return None, "Could not understand audio."
    except Exception as e:
        return None, f"Mic error: {e}"
