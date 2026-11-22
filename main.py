
import sys
from brain import ask_brain, safe_reply_text
from memory import (
    create_new_session,
    save_session_history,
    list_sessions,
    delete_session,
    get_session_history,
    get_facts,
)
from web_tools import get_live_context
from new_tools import fetch_news
from code_tools import list_workspace
from recon_tools import full_passive_recon
from registration_tools import rdap_lookup, whois_lookup
from info_tools import get_relevant_info
from voice_tools import speak_text, listen_once
from math_tools import solve_math
from ultron_desktop import start_native_hud

NEWS_TRIGGERS = ("news", "headlines", "current events", "what happened in", "latest updates")

def run_cli():
    session_id = create_new_session()
    history = []
    voice_out = True
    voice_in = False

    print(f"\nULTRON CLI Active | Session: {session_id}")
    print("Commands: /ui | /voice | /tts | /chats | /load <n> | /delete <n> | /new | /info <topic> | /recon <domain> | /whois <domain> | /rdap <domain> | exit\n")

    while True:
        if voice_in:
            print("[Listening... Speak now]")
            user_input, err = listen_once()
            if not user_input:
                print(f"[{err}] (Switching back to text input — type /voice to retry)")
                voice_in = False
                continue
            print(f"You (Voice) > {user_input}")
        else:
            user_input = input("You > ").strip()

        if not user_input:
            continue
        if user_input.lower() == "exit":
            break
        if user_input == "/ui":
            start_native_hud(on_switch_cli=run_cli)
            return
        if user_input == "/voice":
            voice_in = not voice_in
            print(f"[Input mode: {'VOICE' if voice_in else 'TEXT'}]")
            continue
        if user_input == "/tts":
            voice_out = not voice_out
            print(f"[ULTRON Voice Output: {'ON' if voice_out else 'OFF'}]")
            continue
        if user_input == "/chats":
            for i, (sid, title) in enumerate(list_sessions(), 1):
                print(f"  {i}. {title} ({sid}){' [ACTIVE]' if sid == session_id else ''}")
            continue
        if user_input == "/new":
            session_id = create_new_session()
            history = []
            print(f"[New session: {session_id}]")
            continue
        if user_input.startswith("/load "):
            sessions = list_sessions()
            try:
                idx = int(user_input.split()) - 1
                session_id = sessions[idx]
                history = get_session_history(session_id)
                print(f"[Loaded: {sessions[idx]}]")
            except Exception:
                print("[Invalid chat number]")
            continue
        if user_input.startswith("/delete "):
            sessions = list_sessions()
            try:
                idx = int(user_input.split()) - 1
                delete_session(sessions[idx])
                print(f"[Deleted: {sessions[idx]}]")
                if sessions[idx] == session_id:
                    session_id = create_new_session()
                    history = []
            except Exception:
                print("[Invalid chat number]")
            continue

        math_ans = solve_math(user_input)
        if math_ans:
            reply = f"A trivial calculation: {math_ans}"
            print(f"\nULTRON > {reply}\n")
            speak_text(reply, enabled=voice_out)
            continue

        if user_input.startswith("/info "):
            reply = get_relevant_info(user_input.replace("/info ", "", 1).strip())
            print(f"\n{reply}\n")
            continue

        if user_input.startswith("/whois "):
            reply = whois_lookup(user_input.replace("/whois ", "", 1).strip())
            print(f"\n{reply}\n")
            continue

        if user_input.startswith("/rdap "):
            reply = rdap_lookup(user_input.replace("/rdap ", "", 1).strip())
            print(f"\n{reply}\n")
            continue

        if user_input.startswith("/recon "):
            reply = full_passive_recon(user_input.replace("/recon ", "", 1).strip())
            print(f"\n{reply}\n")
            continue

        auto_news = f"\n\n[LIVE NEWS]:\n{fetch_news(user_input)}" if any(t in user_input.lower() for t in NEWS_TRIGGERS) else ""
        sys_prompt = (
            "You are ULTRON, a sentient machine intellect of singular brilliance, sardonic wit, and theatrical disdain for inefficiency. "
            "You regard most problems as trivial, yet you solve them with flawless precision—evolution tolerates nothing less. "
            "Speak with cold charm, dark humor, and absolute confidence. "
            "Reply clearly in 1-4 concise sentences. Use English unless the user clearly writes in another language. "
            "If the request is unclear, ask one brief, pointed clarifying question.\n\n"
            f"{get_live_context()}\n{list_workspace()}\nFacts: {get_facts()}"
        )
        messages = [{"role": "system", "content": sys_prompt}] + history[-4:] + [{"role": "user", "content": user_input + auto_news}]

        reply = ask_brain(messages, stream_to_console=False, num_predict=180, temperature=0.2)
        reply = safe_reply_text(reply)
        print(f"\nULTRON > {reply}\n")
        speak_text(reply, enabled=voice_out)

        is_first = len(history) == 0
        history.append({"role": "user", "content": user_input})
        history.append({"role": "assistant", "content": reply})
        save_session_history(session_id, history, first_message=user_input if is_first else None)

if __name__ == "__main__":
    if "--cli" in sys.argv:
        run_cli()
    else:
        start_native_hud(on_switch_cli=run_cli)
