import os

def list_workspace():
    files = [f for f in os.listdir(".") if os.path.isfile(f)]
    return f"Workspace files: {', '.join(files)}"

def read_code_file(filepath):
    if not os.path.exists(filepath):
        return f"Error: {filepath} not found."
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return f.read()[:3000]
    except Exception as e:
        return f"Read error: {e}"

def write_code_file(filepath, content):
    try:
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
        return f"Successfully wrote {len(content)} characters to {filepath}."
    except Exception as e:
        return f"Write error: {e}"


import subprocess
import sys

def run_code_file(filename):
    """Executes a local Python script inside the workspace with a 10s timeout."""
    clean_name = filename.strip()
    if not clean_name.endswith(".py"):
        clean_name += ".py"
    try:
        res = subprocess.run(
            [sys.executable, clean_name],
            capture_output=True,
            text=True,
            timeout=10
        )
        out = res.stdout.strip()
        err = res.stderr.strip()
        report = [f"=== EXECUTION OUTPUT: {clean_name} (Exit Code {res.returncode}) ==="]
        if out:
            report.append(f"[STDOUT]:\n{out[:1200]}")
        if err:
            report.append(f"[STDERR]:\n{err[:1200]}")
        if not out and not err:
            report.append("(Completed with no console output)")
        return "\n".join(report)
    except subprocess.TimeoutExpired:
        return f"Execution stopped: '{clean_name}' exceeded the 10-second safety timeout."
    except Exception as e:
        return f"Execution error: {e}"
    
