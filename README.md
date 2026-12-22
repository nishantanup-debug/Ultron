

# 🤖 ULTRON

**A Lightweight, Local-First AI Assistant & Reconnaissance Agent**

[![Python](https://shields.io)](https://python.org)
[![Ollama](https://shields.io)](https://ollama.com)
[![RAM](https://shields.io)](#)
[![Platform](https://shields.io)](#)

*Fast, offline daily productivity, live desktop vision, voice interaction, and automated OSINT/reconnaissance—engineered to run smoothly on low-RAM hardware.*

</div>

---

## 📖 Overview

**Ultron** is a modular Python AI agent powered by local LLMs through [Ollama](https://ollama.com). Built specifically for resource-constrained machines (~4 GB RAM), it eliminates cloud latency and API costs while giving you direct control over system tasks, live screen inspection, voice commands, and security reconnaissance tools.

---

## ✨ Features

* **⚡ Ultra-Light Local Inference:** Runs completely offline via Ollama using small, high-speed models (`llama3.2:3b`, `phi3:mini`, `gemma2:2b`) without hogging system memory.
* **🖥️ Dual-Mode Interface (`main.py` & `ultron_desktop.py`):**
  * **Desktop HUD Mode:** Interactive graphical interface featuring live screen sharing (`Screen: LIVE`), image uploads (`+ Img`), and real-time status feedback.
  * **CLI Mode:** Fast, distraction-free terminal mode for quick commands and scripting.
* **🔍 OSINT & Reconnaissance (`recon_tools.py`):** Built-in security enumeration tools including directory scanning (`dirb`), subdomain discovery, and username lookups across platforms.
* **👁️ Live Vision & Screen Analysis (`vision_tools.py`):** Captures your screen or analyzes uploaded images to debug code, explain errors, or inspect UI elements.
* **🎙️ Voice Interaction (`voice_tools.py`):** Speech-to-text input and text-to-speech responses for hands-free operation.
* **🧠 Persistent Memory (`memory.py`):** Remembers user details, preferences, and context across sessions.
* **🧰 Modular Toolset:** Dedicated modules for web scraping (`web_tools.py`), code execution (`code_tools.py`), OS automation (`system_tools.py`), math (`math_tools.py`), and system diagnostics (`info_tools.py`).

---

## 🗂️ Repository Structure

```text
Ultron/
├── main.py                  # Main launcher (CLI & Desktop HUD entry point)
├── brain.py                 # Core LLM reasoning loop, prompt routing, and tool orchestration
├── registration_tools.py    # Central registry mapping Python functions to LLM tool calls
├── memory.py                # Long-term and session-based memory storage
├── ultron_desktop.py        # Native GUI / HUD window with live screen and image controls
├── recon_tools.py           # OSINT, directory brute-forcing, and recon utilities
├── web_tools.py             # Web search, scraping, and live URL fetching
├── vision_tools.py          # Screenshot capture and multimodal image processing
├── voice_tools.py           # Microphone input (STT) and audio output (TTS)
├── code_tools.py            # Code generation, file writing, and execution tools
├── system_tools.py          # Local OS operations, app launching, and file management
├── info_tools.py            # System stats (RAM/CPU), date, time, and environment info
├── math_tools.py            # Accurate mathematical calculations
├── new_tools.py             # Sandbox for testing new custom tools
├── requirements.txt         # Python package dependencies
└── to make it into a app    # Notes and commands for packaging Ultron as a standalone executable
```

---

## ⚙️ Complete Setup Guide

Follow every step below to get Ultron running on your machine.

### Step 1: Install & Configure Ollama (Required)

Ultron relies on **Ollama** as its local AI engine.

1. **Install Ollama:**
   * **Linux:**
     ```bash
     curl -fsSL https://ollama.com | sh
     ```
   * **Windows / macOS:** Download and run the installer from [ollama.com](https://ollama.com).

2. **Pull a lightweight model (optimized for 4 GB RAM):**
   ```bash
   ollama pull llama3.2:3b
   ```
   *(Optional: If you use vision features with local multimodal models, also pull a compact vision model such as `moondream` or `llava-phi3`:)*
   ```bash
   ollama pull moondream
   ```

3. **Start the Ollama background server:**
   ```bash
   ollama serve
   ```
   *(Leave this terminal running, or ensure the Ollama system service is active).*

---

### Step 2: Install System Dependencies (Linux / Windows / macOS)

Some modules (`ultron_desktop.py`, `voice_tools.py`, `vision_tools.py`) require OS-level libraries for GUI windows, audio, and screen capture.

* **Fedora / RHEL:**
  ```bash
  sudo dnf install python3-tkinter portaudio-devel scrot grim wl-clipboard
  ```
* **Ubuntu / Debian / Kali:**
  ```bash
  sudo apt update
  sudo apt install python3-tk portaudio19-dev python3-pyaudio scrot xclip
  ```
* **macOS (Homebrew):**
  ```bash
  brew install python-tk portaudio
  ```
* **Windows:**
  * Ensure **"tcl/tk and IDLE"** is checked during Python installation (enabled by default).

---

### Step 3: Clone the Repository & Install Python Packages

1. **Clone the repository:**
   ```bash
   git clone https://github.com
   cd Ultron
   ```

2. **Create and activate a virtual environment:**
   * **Linux / macOS:**
     ```bash
     python3 -m venv venv
     source venv/bin/activate
     ```
   * **Windows (Command Prompt / PowerShell):**
     ```powershell
     python -m venv venv
     venv\Scripts\activate
     ```

3. **Upgrade `pip` and install requirements:**
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

---

### Step 4: Verify Configuration

Open `brain.py` (and `vision_tools.py` if applicable) to make sure the model name matches the model you pulled in Step 1 (e.g., `llama3.2:3b`):

```python
MODEL_NAME = "llama3.2:3b"
```

---

## 🚀 Running Ultron

Make sure Ollama is running, activate your virtual environment, and launch Ultron:

```bash
python main.py
```

### Modes & Controls
* **Desktop HUD (`ultron_desktop.py`):**
  * Type prompts directly into the HUD command bar and click **Execute** (or press `Enter`).
  * Click **`+ Img`** to attach a local screenshot or image for analysis.
  * Toggle **`Screen: LIVE`** to let Ultron continuously observe and assist with what is currently on your screen.
* **CLI Mode:**
  * Run commands directly in your terminal for fast text responses, file generation, and reconnaissance scans.

---

## 📦 Packaging as a Standalone App

To bundle Ultron into a standalone desktop executable, refer to the build notes in `to make it into a app` or use **PyInstaller**:

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name Ultron main.py
```

---

## 🛡️ Legal & Ethical Disclaimer

**Ultron** includes automated OSINT, directory enumeration, and reconnaissance modules (`recon_tools.py`) intended strictly for **educational use, authorized penetration testing, and personal research**. 

* Never scan, probe, or enumerate systems, domains, or networks without explicit written permission from the owner.
* The developer assumes no liability and is not responsible for any misuse, unauthorized access, or damage caused by this software.
