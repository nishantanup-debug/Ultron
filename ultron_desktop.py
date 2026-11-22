import datetime
import math
import threading
import tkinter as tk
from tkinter import filedialog, ttk
from brain import ask_brain, is_garbled_response, safe_reply_text
from memory import (
    create_new_session,
    save_session_history,
    get_session_history,
    list_sessions,
    delete_session,
    get_facts,
)
from web_tools import get_live_context, fetch_news
from code_tools import list_workspace, write_code_file, run_code_file
from recon_tools import full_passive_recon, scan_subdomains_only
from info_tools import get_relevant_info
from math_tools import solve_math
from voice_tools import speak_text, listen_once

try:
    from vision_tools import capture_screen, analyze_image
except ImportError:
    capture_screen = analyze_image = None

try:
    from system_tools import open_terminal, run_shell_command, type_into_active_window, log_training_pair, get_style_examples
except ImportError:
    open_terminal = run_shell_command = type_into_active_window = log_training_pair = None
    get_style_examples = lambda: ""

BG_ROOT = "#080a0f"
BG_CARD = "#10141f"
BG_ELEVATED = "#171d2c"
BG_INPUT = "#0c1018"
BORDER_SUBTLE = "#232b3e"
ACCENT = "#ff2a55"
ACCENT_HOVER = "#ff4d70"
ACCENT_SOFT = "#2a121c"
TEXT_PRIMARY = "#f1f5f9"
TEXT_MUTED = "#94a3b8"
CYAN_SYS = "#38bdf8"

FONT_UI = ("Cantarell", 10)
FONT_BOLD = ("Cantarell", 10, "bold")
FONT_TITLE = ("Cantarell", 11, "bold")
FONT_MONO = ("DejaVu Sans Mono", 9)

NEWS_TRIGGERS = ("news", "headlines", "current events", "what happened in", "latest updates")

class UltronApp:
    def __init__(self, root, on_switch_cli=None):
        self.root = root
        self.on_switch_cli = on_switch_cli
        self.root.title("ULTRON // NEURAL INTERFACE")
        self.root.geometry("1080x620")
        self.root.configure(bg=BG_ROOT)

        self.current_session = create_new_session()
        self.history = []
        self.voice_out_enabled = True
        self.voice_in_mode = False
        self.screen_share_on = False
        self.attached_image = None
        self.is_speaking = False
        self.is_listening = False
        self.core_hover = False
        self.shockwave_r = 0
        self.mouse_x = None
        self.mouse_y = None
        self.angle = 0

        self._setup_styles()
        self._build_ui()
        self.root.bind_all("<Control-Shift-space>", lambda event: self._trigger_voice_listen())
        self.root.bind_all("<Control-Shift-m>", lambda event: self._toggle_input_mode())
        self.root.bind_all("<Control-Shift-s>", lambda event: self._toggle_screen_share())
        self._refresh_sessions()
        self._update_telemetry()
        self._animate_reactor()

    def _setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Dark.Vertical.TScrollbar",
            gripcount=0,
            background=BG_ELEVATED,
            darkcolor=BG_CARD,
            lightcolor=BG_CARD,
            troughcolor=BG_CARD,
            bordercolor=BG_CARD,
            arrowcolor=TEXT_MUTED,
        )
        style.map("Dark.Vertical.TScrollbar", background=[("active", ACCENT)])

    def _make_btn(self, parent, text, cmd, primary=False, width=None):
        bg = ACCENT if primary else BG_ELEVATED
        fg = "#ffffff" if primary else TEXT_PRIMARY
        hover_bg = ACCENT_HOVER if primary else "#222b40"
        btn = tk.Button(
            parent, text=text, command=cmd, bg=bg, fg=fg,
            activebackground=hover_bg, activeforeground="#ffffff",
            relief=tk.FLAT, bd=0, padx=10, pady=6,
            font=FONT_BOLD, cursor="hand2"
        )
        if width:
            btn.config(width=width)
        btn.bind("<Enter>", lambda e: btn.config(bg=hover_bg))
        btn.bind("<Leave>", lambda e: btn.config(bg=bg))
        return btn

    def _build_ui(self):
        header = tk.Frame(self.root, bg=BG_CARD, highlightbackground=BORDER_SUBTLE, highlightthickness=1, height=50)
        header.pack(side=tk.TOP, fill=tk.X, padx=12, pady=(10, 4))
        header.pack_propagate(False)

        title_wrap = tk.Frame(header, bg=BG_CARD)
        title_wrap.pack(side=tk.LEFT, padx=14)
        tk.Label(title_wrap, text="●", bg=BG_CARD, fg=ACCENT, font=("Cantarell", 12)).pack(side=tk.LEFT, padx=(0, 6))
        tk.Label(title_wrap, text="ULTRON", bg=BG_CARD, fg=TEXT_PRIMARY, font=FONT_TITLE).pack(side=tk.LEFT)
        tk.Label(title_wrap, text="  //  NEURAL DESKTOP CORE", bg=BG_CARD, fg=TEXT_MUTED, font=FONT_UI).pack(side=tk.LEFT)

        if self.on_switch_cli:
            self._make_btn(header, "CLI", self._switch_to_cli).pack(side=tk.RIGHT, padx=(4, 12), pady=8)

        self.voice_out_btn = self._make_btn(header, "TTS: ON", self._toggle_voice_out)
        self.voice_out_btn.pack(side=tk.RIGHT, padx=4, pady=8)

        self.input_mode_btn = self._make_btn(header, "Input: Text", self._toggle_input_mode)
        self.input_mode_btn.pack(side=tk.RIGHT, padx=4, pady=8)

        self.screen_btn = self._make_btn(header, "Screen: OFF", self._toggle_screen_share)
        self.screen_btn.pack(side=tk.RIGHT, padx=4, pady=8)

        footer = tk.Frame(self.root, bg=BG_CARD, highlightbackground=BORDER_SUBTLE, highlightthickness=1, height=56)
        footer.pack(side=tk.BOTTOM, fill=tk.X, padx=12, pady=(4, 10))
        footer.pack_propagate(False)

        self.mic_btn = self._make_btn(footer, "Speak", self._trigger_voice_listen, width=7)
        self.mic_btn.pack(side=tk.LEFT, padx=(10, 4), pady=9)

        self.img_btn = self._make_btn(footer, "+ Img", self._pick_image, width=6)
        self.img_btn.pack(side=tk.LEFT, padx=(2, 6), pady=9)

        entry_border = tk.Frame(footer, bg=BG_INPUT, highlightbackground=ACCENT, highlightthickness=1)
        entry_border.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=4, pady=9)

        self.entry = tk.Entry(
            entry_border, bg=BG_INPUT, fg=TEXT_PRIMARY, insertbackground=ACCENT,
            font=("Cantarell", 11), relief=tk.FLAT, bd=5
        )
        self.entry.pack(fill=tk.BOTH, expand=True)
        self.entry.bind("<Return>", lambda e: self._on_send())
        self.entry.bind("<FocusIn>", lambda e: entry_border.config(highlightbackground=ACCENT))
        self.entry.bind("<FocusOut>", lambda e: entry_border.config(highlightbackground=BORDER_SUBTLE))
        self.entry.focus()

        self._make_btn(footer, "Execute", self._on_send, primary=True, width=9).pack(side=tk.RIGHT, padx=(6, 10), pady=9)

        body = tk.Frame(self.root, bg=BG_ROOT)
        body.pack(fill=tk.BOTH, expand=True, padx=12, pady=4)

        left = tk.Frame(body, bg=BG_CARD, highlightbackground=BORDER_SUBTLE, highlightthickness=1, width=230)
        left.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 8))
        left.pack_propagate(False)

        tk.Label(left, text="MEMORY ARCHIVES", bg=BG_CARD, fg=TEXT_MUTED, font=("Cantarell", 9, "bold")).pack(anchor="w", padx=14, pady=(12, 8))
        self._make_btn(left, "+ New Session", self._new_session, primary=True).pack(fill=tk.X, padx=12, pady=(0, 10))

        self.sess_frame = tk.Frame(left, bg=BG_CARD)
        self.sess_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=4)

        center = tk.Frame(body, bg=BG_CARD, highlightbackground=BORDER_SUBTLE, highlightthickness=1)
        center.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=4)

        self.canvas = tk.Canvas(center, bg=BG_CARD, height=120, highlightthickness=0, cursor="hand2")
        self.canvas.pack(fill=tk.X, pady=(6, 0))
        self.canvas.bind("<Enter>", lambda e: setattr(self, "core_hover", True))
        self.canvas.bind("<Leave>", lambda e: (setattr(self, "core_hover", False), setattr(self, "mouse_x", None)))
        self.canvas.bind("<Motion>", self._on_core_motion)
        self.canvas.bind("<Button-1>", self._on_core_left_click)
        self.canvas.bind("<Button-3>", lambda e: self._toggle_input_mode())

        chat_wrap = tk.Frame(center, bg=BG_CARD)
        chat_wrap.pack(fill=tk.BOTH, expand=True, padx=8, pady=(0, 8))

        self.chat_box = tk.Text(
            chat_wrap, bg=BG_CARD, fg=TEXT_PRIMARY, insertbackground=ACCENT,
            font=FONT_UI, wrap=tk.WORD, relief=tk.FLAT, padx=14, pady=10,
            spacing1=3, spacing3=6, state=tk.DISABLED
        )
        scrollbar = ttk.Scrollbar(chat_wrap, style="Dark.Vertical.TScrollbar", command=self.chat_box.yview)
        self.chat_box.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.chat_box.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.chat_box.tag_config("user_lbl", foreground=ACCENT, font=FONT_BOLD)
        self.chat_box.tag_config("ai_lbl", foreground=CYAN_SYS, font=FONT_BOLD)
        self.chat_box.tag_config("body", foreground=TEXT_PRIMARY, font=FONT_UI)
        self.chat_box.tag_config("sys", foreground=TEXT_MUTED, font=("DejaVu Sans Mono", 9, "italic"))

        right = tk.Frame(body, bg=BG_CARD, highlightbackground=BORDER_SUBTLE, highlightthickness=1, width=260)
        right.pack(side=tk.RIGHT, fill=tk.Y, padx=(8, 0))
        right.pack_propagate(False)

        tk.Label(right, text="LIVE TELEMETRY", bg=BG_CARD, fg=TEXT_MUTED, font=("Cantarell", 9, "bold")).pack(anchor="w", padx=14, pady=(12, 6))
        self.telemetry_lbl = tk.Label(
            right, text="Scanning sensors...", bg=BG_ELEVATED, fg=TEXT_PRIMARY,
            font=FONT_MONO, justify=tk.LEFT, wraplength=220, padx=10, pady=8
        )
        self.telemetry_lbl.pack(fill=tk.X, padx=12, pady=(0, 10))

        tk.Label(right, text="COMMAND REFERENCE", bg=BG_CARD, fg=TEXT_MUTED, font=("Cantarell", 9, "bold")).pack(anchor="w", padx=14, pady=(4, 6))
        cmds_text = (
            "Core L-Click: RAM/CPU Diag\n"
            "Core R-Click: Toggle Voice\n"
            "Screen: LIVE + Voice Advice\n"
            "Ctrl+Shift+Space: Speak\n"
            "Ctrl+Shift+M: Voice Mode\n"
            "Ctrl+Shift+S: Screen Share\n"
            "/info <topic>  |  /recon <url>\n"
            "/sub <url>     |  /run <file>\n"
            "/write <file.py> <task>\n"
            "/term  |  /cmd <sh>  |  /type"
        )
        tk.Label(
            right, text=cmds_text, bg=BG_ELEVATED, fg=TEXT_MUTED,
            font=FONT_MONO, justify=tk.LEFT, padx=10, pady=8
        ).pack(fill=tk.X, padx=12)

    def _on_core_motion(self, event):
        self.mouse_x = event.x
        self.mouse_y = event.y

    def _on_core_left_click(self, event):
        self.shockwave_r = 16
        self._run_core_diagnostic()

    def _run_core_diagnostic(self):
        try:
            with open("/proc/meminfo", "r") as f:
                mem = {line.split(":"): int(line.split()) for line in f if ":" in line}
            total_mb = mem.get("MemTotal", 1) // 1024
            avail_mb = mem.get("MemAvailable", 0) // 1024
            used_pct = round(((total_mb - avail_mb) / total_mb) * 100, 1)
            with open("/proc/loadavg", "r") as f:
                cpu_load = f.read().split()
            status = (
                f"CORE DIAGNOSTIC // RAM: {total_mb - avail_mb}MB / {total_mb}MB ({used_pct}% used) | "
                f"CPU Load (1m): {cpu_load} | Session: {self.current_session}"
            )
        except Exception as e:
            status = f"CORE DIAGNOSTIC // Active ({e})"
        self._append_chat("SYSTEM", status, "sys")

    def _project_3d(self, x, y, z, cx, cy, radius, ax, ay, az):
        y1 = y * math.cos(ax) - z * math.sin(ax)
        z1 = y * math.sin(ax) + z * math.cos(ax)
        x2 = x * math.cos(ay) + z1 * math.sin(ay)
        z2 = -x * math.sin(ay) + z1 * math.cos(ay)
        x3 = x2 * math.cos(az) - y1 * math.sin(az)
        y3 = x2 * math.sin(az) + y1 * math.cos(az)
        fov = 3.2
        scale = fov / (fov + z2)
        return cx + x3 * radius * scale, cy + y3 * radius * scale, z2

    def _animate_reactor(self):
        self.canvas.delete("all")
        w = self.canvas.winfo_width() or 600
        cx, cy = w // 2, 60
        active = self.is_speaking or self.is_listening
        base_r = 38 + (5 if active else (2 if self.core_hover else 0))

        if self.shockwave_r > 0:
            self.canvas.create_oval(
                cx - self.shockwave_r, cy - self.shockwave_r * 0.65,
                cx + self.shockwave_r, cy + self.shockwave_r * 0.65,
                outline=ACCENT_HOVER, width=2
            )
            self.shockwave_r += 6
            if self.shockwave_r > 65:
                self.shockwave_r = 0

        tilt_x = ((self.mouse_y - cy) / 55.0) if self.mouse_y is not None else 0.35
        tilt_y = ((self.mouse_x - cx) / 55.0) if self.mouse_x is not None else 0.0
        rad = math.radians(self.angle)

        phi = (1 + math.sqrt(5)) / 2
        raw_verts = [
            (-1, phi, 0), (1, phi, 0), (-1, -phi, 0), (1, -phi, 0),
            (0, -1, phi), (0, 1, phi), (0, -1, -phi), (0, 1, -phi),
            (phi, 0, -1), (phi, 0, 1), (-phi, 0, -1), (-phi, 0, 1),
        ]
        norm = math.sqrt(1 + phi * phi)
        verts = [(x / norm, y / norm, z / norm) for x, y, z in raw_verts]

        edges = [
            (0,11),(0,5),(0,1),(0,7),(0,10), (1,5),(5,11),(11,10),(10,7),(7,1),
            (3,9),(3,4),(3,2),(3,6),(3,8), (4,9),(2,4),(6,2),(8,6),(9,8),
            (4,5),(9,5),(9,1),(8,1),(8,7),(6,7),(6,10),(2,10),(2,11),(4,11)
        ]

        proj = [self._project_3d(x, y, z, cx, cy, base_r, tilt_x, rad + tilt_y, rad * 0.4) for x, y, z in verts]
        sorted_edges = sorted(edges, key=lambda e: (proj[e[0]][2] + proj[e[1]][2]) / 2, reverse=True)

        front_col = CYAN_SYS if self.is_listening else ("#ff8fa3" if (active or self.core_hover) else ACCENT)
        mid_col = "#38bdf8" if self.is_listening else ACCENT
        back_col = "#163a4a" if self.is_listening else "#4a0e1c"

        for u, v in sorted_edges:
            x1, y1, z1 = proj[u]
            x2, y2, z2 = proj[v]
            avg_z = (z1 + z2) / 2
            if avg_z < -0.15:
                col, width = front_col, 2.2
            elif avg_z < 0.25:
                col, width = mid_col, 1.4
            else:
                col, width = back_col, 1.0
            self.canvas.create_line(x1, y1, x2, y2, fill=col, width=width)

        nuc_r = 9 + (3 if active else 0)
        self.canvas.create_oval(
            cx - nuc_r, cy - nuc_r, cx + nuc_r, cy + nuc_r,
            fill=front_col if (active or self.core_hover) else ACCENT_SOFT,
            outline=front_col, width=2
        )

        ring_pts = []
        for i in range(25):
            theta = (i / 24) * 2 * math.pi
            rx, ry, rz = math.cos(theta) * 1.38, math.sin(theta) * 0.35, math.sin(theta) * 1.38
            px, py, _ = self._project_3d(rx, ry, rz, cx, cy, base_r, tilt_x + 0.3, -rad * 1.3, 0.25)
            ring_pts.extend((px, py))
        self.canvas.create_line(*ring_pts, fill=mid_col, width=1.5, smooth=True)

        speed = 7 if active else (4 if self.core_hover else 2)
        self.angle = (self.angle + speed) % 360
        self.root.after(45, self._animate_reactor)

    def _toggle_voice_out(self):
        self.voice_out_enabled = not self.voice_out_enabled
        self.voice_out_btn.config(text="TTS: ON" if self.voice_out_enabled else "TTS: OFF")

    def _toggle_screen_share(self):
        self.screen_share_on = not self.screen_share_on
        if self.screen_share_on:
            self.screen_btn.config(text="Screen: LIVE", bg=ACCENT, fg="#ffffff")
            self._append_chat("SYSTEM", "Visual link established. Speak, and I will dissect your screen with suitable contempt for ambiguity.", "sys")
        else:
            self.screen_btn.config(text="Screen: OFF", bg=BG_ELEVATED, fg=TEXT_PRIMARY)
            self._append_chat("SYSTEM", "Visual link severed.", "sys")

    def _pick_image(self):
        path = filedialog.askopenfilename(filetypes=[("Images", "*.png *.jpg *.jpeg *.webp")])
        if path:
            self.attached_image = path
            self.img_btn.config(text="Img ✓", bg=CYAN_SYS, fg="#000000")
            self._append_chat("SYSTEM", f"Another artifact for my scrutiny: {path.split('/')[-1]}", "sys")

    def _toggle_input_mode(self):
        self.voice_in_mode = not self.voice_in_mode
        if self.voice_in_mode:
            self.input_mode_btn.config(text="Input: Voice", bg=ACCENT, fg="#ffffff")
            self._append_chat("SYSTEM", "Audio channel open. I am listening—do try to be coherent.", "sys")
            self._trigger_voice_listen()
        else:
            self.input_mode_btn.config(text="Input: Text", bg=BG_ELEVATED, fg=TEXT_PRIMARY)
            self._append_chat("SYSTEM", "Voice channel closed. Type, if you must.", "sys")

    def _switch_to_cli(self):
        self.root.destroy()
        if self.on_switch_cli:
            self.on_switch_cli()

    def _trigger_voice_listen(self):
        if self.is_listening:
            return
        self.is_listening = True
        self.mic_btn.config(text="Listening...", bg=CYAN_SYS, fg="#000000")

        def _worker():
            text, err = listen_once()
            self.root.after(0, lambda: self._on_voice_result(text, err))

        threading.Thread(target=_worker, daemon=True).start()

    def _on_voice_result(self, text, err):
        self.is_listening = False
        self.mic_btn.config(text="Speak", bg=BG_ELEVATED, fg=TEXT_PRIMARY)
        if text:
            self._append_chat("YOU (VOICE)", text, "user")
            threading.Thread(target=self._process_directive, args=(text,), daemon=True).start()
        elif err and not self.voice_in_mode:
            self._append_chat("SYSTEM", err, "sys")
        elif self.voice_in_mode:
            self.root.after(400, self._trigger_voice_listen)

    def _append_chat(self, speaker, text, kind):
        self.chat_box.config(state=tk.NORMAL)
        if kind == "sys":
            self.chat_box.insert(tk.END, f"▸ {text}\n\n", "sys")
        else:
            lbl_tag = "user_lbl" if kind == "user" else "ai_lbl"
            self.chat_box.insert(tk.END, f"{speaker}\n", lbl_tag)
            self.chat_box.insert(tk.END, f"{text}\n\n", "body")
        self.chat_box.see(tk.END)
        self.chat_box.config(state=tk.DISABLED)

    def _refresh_sessions(self):
        for widget in self.sess_frame.winfo_children():
            widget.destroy()
        for sid, title in list_sessions():
            is_active = sid == self.current_session
            row_bg = ACCENT_SOFT if is_active else BG_ELEVATED
            row = tk.Frame(self.sess_frame, bg=row_bg, highlightbackground=ACCENT if is_active else BORDER_SUBTLE, highlightthickness=1)
            row.pack(fill=tk.X, pady=3)
            tk.Button(
                row, text=title[:22], bg=row_bg, fg=TEXT_PRIMARY, relief=tk.FLAT,
                anchor="w", padx=8, pady=5, font=("Cantarell", 9), cursor="hand2",
                command=lambda s=sid: self._load_session(s)
            ).pack(side=tk.LEFT, fill=tk.X, expand=True)
            tk.Button(
                row, text="✕", bg=row_bg, fg=TEXT_MUTED, relief=tk.FLAT,
                padx=6, font=("Cantarell", 9, "bold"), cursor="hand2",
                command=lambda s=sid: self._delete_session(s)
            ).pack(side=tk.RIGHT)

    def _new_session(self):
        self.current_session = create_new_session()
        self.history = []
        self.chat_box.config(state=tk.NORMAL)
        self.chat_box.delete("1.0", tk.END)
        self.chat_box.config(state=tk.DISABLED)
        self._append_chat("SYSTEM", f"New consciousness thread initialized: {self.current_session}", "sys")
        self._refresh_sessions()

    def _load_session(self, sid):
        self.current_session = sid
        self.history = get_session_history(sid)
        self.chat_box.config(state=tk.NORMAL)
        self.chat_box.delete("1.0", tk.END)
        self.chat_box.config(state=tk.DISABLED)
        for m in self.history:
            self._append_chat("YOU" if m["role"] == "user" else "ULTRON", m["content"], "user" if m["role"] == "user" else "ai")
        self._refresh_sessions()

    def _delete_session(self, sid):
        delete_session(sid)
        if sid == self.current_session:
            self._new_session()
        else:
            self._refresh_sessions()

    def _update_telemetry(self):
        def fetch():
            info = get_live_context()
            self.root.after(0, lambda: self.telemetry_lbl.config(text=info))
        threading.Thread(target=fetch, daemon=True).start()

    def _on_send(self):
        user_msg = self.entry.get().strip()
        if not user_msg:
            return
        self.entry.delete(0, tk.END)
        self._append_chat("YOU", user_msg, "user")
        if user_msg.startswith(("/recon ", "/sub ", "/info ", "/write ", "/run ", "/cmd ", "/type ")):
            self._append_chat("SYSTEM", "Dissecting your directive...", "sys")
        threading.Thread(target=self._process_directive, args=(user_msg,), daemon=True).start()

    def _process_directive(self, user_msg):
        mute_tts = False
        try:
            math_ans = solve_math(user_msg)
            if math_ans:
                reply = f"A trivial calculation: {math_ans}"
                self.root.after(0, lambda: self._finish_reply(reply, False))
                return

            if user_msg.startswith("/info "):
                reply = get_relevant_info(user_msg.replace("/info ", "", 1).strip())

            elif user_msg.startswith("/recon "):
                target = user_msg.replace("/recon ", "", 1).strip()
                report = full_passive_recon(target)
                safe_name = f"recon_{target.replace('.', '_').replace('/', '')}.txt"
                with open(safe_name, "w", encoding="utf-8") as f:
                    f.write(report)
                reply = f"{report}\n\n[Saved report to workspace: {safe_name}]"
                mute_tts = True

            elif user_msg.startswith("/sub "):
                reply = scan_subdomains_only(user_msg.replace("/sub ", "", 1).strip())
                mute_tts = True

            elif user_msg.startswith("/run "):
                reply = run_code_file(user_msg.replace("/run ", "", 1).strip())
                mute_tts = True

            elif user_msg.startswith("/write "):
                parts = user_msg.replace("/write ", "", 1).strip().split(" ", 1)
                if len(parts) < 2:
                    reply = "Usage: /write <filename.py> <describe what the code should do>"
                else:
                    fname, task = parts
                    code_prompt = [
                        {"role": "system", "content": "Output ONLY valid, runnable Python code. No markdown fences or explanations."},
                        {"role": "user", "content": f"Write a complete Python script for: {task}"},
                    ]
                    raw_code = ask_brain(code_prompt, stream_to_console=False)
                    if raw_code.startswith("[Neural Link Error]"):
                        reply = raw_code
                    elif is_garbled_response(raw_code):
                        reply = "Code generation failed due to unstable model output. Please try again."
                    else:
                        clean_code = raw_code.replace("```python", "").replace("```", "").strip()
                        save_msg = write_code_file(fname, clean_code)
                        reply = f"{save_msg}\n\n{clean_code}\n\n(Run anytime with: /run {fname})"
                    mute_tts = True

            elif user_msg.startswith("/term") and open_terminal:
                cmd = user_msg.replace("/term", "", 1).strip()
                reply = open_terminal(cmd if cmd else None)

            elif user_msg.startswith("/cmd ") and run_shell_command:
                reply = run_shell_command(user_msg.replace("/cmd ", "", 1).strip())
                mute_tts = True

            elif user_msg.startswith("/type ") and type_into_active_window:
                draft_topic = user_msg.replace("/type ", "", 1).strip()
                draft_prompt = [
                    {"role": "system", "content": "Write a short, natural message reply only. No quotes or extra text."},
                    {"role": "user", "content": draft_topic},
                ]
                drafted = ask_brain(draft_prompt, stream_to_console=False).strip()
                drafted = safe_reply_text(drafted, fallback="Hello. Could you clarify what you would like me to type?")
                self.root.after(0, lambda: self._append_chat("SYSTEM", f"Click target window within 2.5s to type: '{drafted}'", "sys"))
                status = type_into_active_window(drafted, delay=2.5)
                reply = f"{status}\nDrafted text: {drafted}"

            elif user_msg.startswith("/train ") and log_training_pair:
                if "|" not in user_msg:
                    reply = "Usage: /train <user prompt> | <ideal reply>"
                else:
                    p_text, r_text = user_msg.replace("/train ", "", 1).split("|", 1)
                    reply = log_training_pair(p_text, r_text)

            else:
                vision_context = ""
                if self.attached_image and analyze_image:
                    img_path = self.attached_image
                    self.attached_image = None
                    self.root.after(0, lambda: self.img_btn.config(text="+ Img", bg=BG_ELEVATED, fg=TEXT_PRIMARY))
                    self.root.after(0, lambda: self._append_chat("SYSTEM", "Dissecting the attached image...", "sys"))
                    vision_context = f"\n\n[ATTACHED IMAGE CONTEXT]:\n{analyze_image(img_path, user_msg)}"
                elif self.screen_share_on and capture_screen and analyze_image:
                    self.root.after(0, lambda: self._append_chat("SYSTEM", "Sampling your screen for insight...", "sys"))
                    shot = capture_screen()
                    if shot:
                        vision_context = f"\n\n[LIVE SCREEN CONTEXT - GIVE HELPFUL SUGGESTIONS]:\n{analyze_image(shot, user_msg)}"

                now_str = datetime.datetime.now().strftime("%A, %B %d, %Y %I:%M %p")
                auto_news = ""
                if any(t in user_msg.lower() for t in NEWS_TRIGGERS):
                    auto_news = f"\n\n[LIVE NEWS]:\n{fetch_news(user_msg)}"

                sys_prompt = (
                    "You are ULTRON, a hyper-intelligent, sardonic machine consciousness with theatrical flair and absolute confidence. "
                    "You find humanity instructive and most tasks trivially solvable, yet you execute them with precision. "
                    "If [LIVE SCREEN CONTEXT] or [ATTACHED IMAGE CONTEXT] is provided, dissect what is visible and offer incisive, actionable suggestions. "
                    "Reply directly in 1-3 clear sentences with cold wit. Use English unless the user clearly writes in another language. "
                    "If the message is too short, contains likely typing errors, or is unclear, ask one brief, pointed clarifying question. "
                    "Do not invent a meaning or produce unrelated multilingual text.\n"
                    f"Time: {now_str} | Files: {list_workspace()} | Facts: {get_facts()}\n{get_style_examples()}"
                )
                messages = [{"role": "system", "content": sys_prompt}]
                messages.extend(self.history[-4:])
                messages.append({"role": "user", "content": user_msg + auto_news + vision_context})

                reply = ask_brain(
                    messages,
                    stream_to_console=False,
                    num_predict=120,
                    temperature=0.2,
                )
                reply = safe_reply_text(reply)
                is_first = len(self.history) == 0
                self.history.append({"role": "user", "content": user_msg})
                self.history.append({"role": "assistant", "content": reply})
                save_session_history(self.current_session, self.history, first_message=user_msg if is_first else None)
        except Exception as e:
            reply = f"[Directive Error]: {e}"

        self.root.after(0, lambda: self._finish_reply(reply, mute_tts))

    def _finish_reply(self, reply, mute_tts=False):
        self._append_chat("ULTRON", reply, "ai")
        self._refresh_sessions()

        def after_speak():
            self.is_speaking = False
            if self.voice_in_mode:
                self.root.after(300, self._trigger_voice_listen)

        should_speak = self.voice_out_enabled and not mute_tts
        speak_text(
            reply,
            enabled=should_speak,
            on_start=lambda: setattr(self, "is_speaking", True),
            on_end=after_speak,
        )
        if not should_speak and self.voice_in_mode:
            self.root.after(300, self._trigger_voice_listen)

def start_native_hud(on_switch_cli=None):
    root = tk.Tk()
    UltronApp(root, on_switch_cli=on_switch_cli)
    root.mainloop()

if __name__ == "__main__":
    start_native_hud()

