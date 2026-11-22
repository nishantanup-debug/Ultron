import json
import os
import shutil
import subprocess
import time

TRAINING_FILE = "ultron_training.json"


def open_terminal(command=None):
    """Open a terminal, optionally running an initial command."""
    terminal = next((p for p in ("konsole", "gnome-terminal", "xfce4-terminal", "xterm") if shutil.which(p)), None)
    if not terminal:
        return "No supported terminal emulator found."

    try:
        if terminal == "konsole":
            args = [terminal]
            if command:
                args += ["-e", "bash", "-lc", command]
        elif terminal == "gnome-terminal":
            args = [terminal]
            if command:
                args += ["--", "bash", "-lc", command]
        elif terminal == "xfce4-terminal":
            args = [terminal]
            if command:
                args += ["-e", f"bash -lc {command}"]
        else:
            args = [terminal]
            if command:
                args += ["-e", "bash", "-lc", command]
        subprocess.Popen(args, start_new_session=True)
        return f"Opened terminal: {terminal}" if not command else f"Ran in terminal: {command}"
    except Exception as exc:
        return f"Could not open terminal: {exc}"


def run_shell_command(command, timeout=30):
    """Run a shell command without a persistent shell and return bounded output."""
    if not command or not command.strip():
        return "No command provided."
    try:
        result = subprocess.run(
            ["bash", "-lc", command],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        output = (result.stdout or "") + (("\n" + result.stderr) if result.stderr else "")
        output = output.strip()
        if not output:
            output = f"Command exited with status {result.returncode}."
        return output[-4000:] if len(output) > 4000 else output
    except subprocess.TimeoutExpired:
        return f"Command timed out after {timeout} seconds."
    except Exception as exc:
        return f"Command failed: {exc}"


def type_into_active_window(text, delay=2.5):
    """Type text into the active window using available Linux automation tools."""
    if not text:
        return "Nothing to type."
    time.sleep(max(0, float(delay)))

    if shutil.which("ydotool"):
        result = subprocess.run(["ydotool", "type", "--", text], capture_output=True, text=True)
        return "Typed text into active window." if result.returncode == 0 else f"Typing failed: {result.stderr.strip()}"

    if shutil.which("xdotool"):
        result = subprocess.run(["xdotool", "type", "--clearmodifiers", "--delay", "20", "--", text], capture_output=True, text=True)
        return "Typed text into active window." if result.returncode == 0 else f"Typing failed: {result.stderr.strip()}"

    if shutil.which("wtype"):
        result = subprocess.run(["wtype", "-"], input=text, text=True, capture_output=True)
        return "Typed text into active window." if result.returncode == 0 else f"Typing failed: {result.stderr.strip()}"

    return "Typing unavailable: install ydotool, xdotool, or wtype."


def log_training_pair(prompt, reply):
    """Append one prompt/reply training example to local JSON storage."""
    prompt = prompt.strip()
    reply = reply.strip()
    if not prompt or not reply:
        return "Training pair must contain both prompt and reply."

    pairs = []
    if os.path.exists(TRAINING_FILE):
        try:
            with open(TRAINING_FILE, "r", encoding="utf-8") as handle:
                pairs = json.load(handle)
        except Exception:
            pairs = []

    pairs.append({"prompt": prompt, "reply": reply})
    with open(TRAINING_FILE, "w", encoding="utf-8") as handle:
        json.dump(pairs[-500:], handle, indent=2)
    return f"Saved training pair ({len(pairs)} total)."


def get_style_examples(limit=4):
    """Return recent ideal replies as compact prompt context."""
    if not os.path.exists(TRAINING_FILE):
        return ""
    try:
        with open(TRAINING_FILE, "r", encoding="utf-8") as handle:
            pairs = json.load(handle)
        if not isinstance(pairs, list):
            return ""
        examples = pairs[-max(1, limit):]
        return "Style examples:\n" + "\n".join(
            f"User: {item.get('prompt', '')}\nPreferred: {item.get('reply', '')}"
            for item in examples
            if isinstance(item, dict)
        )
    except Exception:
        return ""
