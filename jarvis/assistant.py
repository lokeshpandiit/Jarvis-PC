import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from pathlib import Path
from .commands import CommandEngine
from .voice import VoiceEngine, SpeechOutput
from .cloud_ai import CloudBrain
from .app_paths import env_file, resource_path, user_data_dir
import os, threading


def load_local_env():
    """Load simple KEY=VALUE settings from the project .env without extra tooling."""
    env_path = env_file()
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


class JarvisAssistant:
    def __init__(self, root):
        load_local_env()
        self.root = root
        self.root.title("JARVIS PRO — Desktop Assistant")
        self.root.geometry("760x650")
        self.root.minsize(620, 540)
        self.root.configure(bg="#0b1220")
        self.engine = CommandEngine(self.log, self.confirm_action)
        self.voice = VoiceEngine(self.on_voice_text, self.log, self.on_voice_finished)
        self.speech = SpeechOutput(self.log)
        self.ai = CloudBrain(self.log)
        self.listening = False
        self.action_running = False
        self.cloud_cancelled = False
        self.voice_consent = False

        header = tk.Frame(root, bg="#101d30", padx=18, pady=15)
        header.pack(fill="x")
        tk.Label(header, text="JARVIS PRO", fg="#7dd3fc", bg="#101d30",
                 font=("Segoe UI", 20, "bold")).pack(side="left")
        tk.Button(header, text="⚙ SETTINGS", command=self.open_settings, bg="#1e293b", fg="white", relief="flat", padx=12, pady=7).pack(side="right", padx=(8, 0))
        tk.Label(header, text="CLOUD AI • LOCAL PRIVATE FILES", fg="#a8b8cc",
                 bg="#101d30", font=("Segoe UI", 9)).pack(side="right", pady=8)

        center = tk.Frame(root, bg="#0b1220", pady=18)
        center.pack(fill="x")
        self.robot_image = None
        avatar_path = resource_path("assets/robot.png")
        if avatar_path.exists():
            try:
                from PIL import Image, ImageTk
                avatar = Image.open(avatar_path).convert("RGBA")
                avatar.thumbnail((150, 150))
                self.robot_image = ImageTk.PhotoImage(avatar)
                self.robot = tk.Label(center, image=self.robot_image, bg="#0b1220")
            except Exception:
                self.robot = tk.Label(center, text="◉", fg="#67e8f9", bg="#0b1220",
                                      font=("Segoe UI", 62, "bold"))
        else:
            self.robot = tk.Label(center, text="◉", fg="#67e8f9", bg="#0b1220",
                                  font=("Segoe UI", 62, "bold"))
        self.robot.pack()
        tk.Label(center, text="Ready when you are.", fg="#dbeafe", bg="#0b1220",
                 font=("Segoe UI", 13)).pack()
        self.status = tk.StringVar(value="READY")
        tk.Label(center, textvariable=self.status, fg="#34d399", bg="#0b1220",
                 font=("Segoe UI", 9, "bold")).pack(pady=5)

        command_frame = tk.Frame(root, bg="#0b1220", padx=18)
        command_frame.pack(fill="x")
        self.command = tk.StringVar()
        entry = tk.Entry(command_frame, textvariable=self.command, font=("Segoe UI", 12),
                         bg="#172337", fg="white", insertbackground="white",
                         relief="flat")
        entry.pack(side="left", fill="x", expand=True, ipady=12, padx=(0, 8))
        entry.bind("<Return>", lambda _e: self.run_command())
        tk.Button(command_frame, text="RUN", command=self.run_command,
                  bg="#0e7490", fg="white", relief="flat", padx=18, pady=10).pack(side="left")
        self.mic_button = tk.Button(command_frame, text="🎙 LISTEN",
                  command=self.toggle_voice, bg="#1e293b", fg="white",
                  relief="flat", padx=14, pady=10)
        self.mic_button.pack(side="left", padx=(8, 0))
        self.speech_button = tk.Button(command_frame, text="🔊 VOICE ON",
                  command=self.toggle_speech, bg="#1e293b", fg="white",
                  relief="flat", padx=12, pady=10)
        self.speech_button.pack(side="left", padx=(8, 0))
        self.stop_button = tk.Button(command_frame, text="■ STOP", command=self.stop_assistant,
                  bg="#7f1d1d", fg="white", activebackground="#991b1b",
                  relief="flat", padx=14, pady=10)
        self.stop_button.pack(side="left", padx=(8, 0))

        actions = tk.Frame(root, bg="#0b1220", padx=18, pady=14)
        actions.pack(fill="x")
        tk.Label(actions, text="TRY COMMANDS", fg="#93c5fd", bg="#0b1220",
                 font=("Segoe UI", 9, "bold")).pack(anchor="w")
        examples = [
            "Open Notepad", "Open Calculator", "Open File Explorer", "Open YouTube", "Scroll down",
            "Scroll up", "Volume up", "Volume down",
            "Video 10 seconds forward", "Video 10 seconds back",
            "YouTube fullscreen", "Read screen",
            "Click at 500, 300", "Click text Sign in",
            "Open WhatsApp", "Search WhatsApp contact Sister",
            "Prepare WhatsApp message to Sister: I will call you later",
            "Type WhatsApp draft", "Search my documents for my name"
        ]
        for cmd in examples:
            tk.Button(actions, text=cmd, command=lambda c=cmd: self.execute(c),
                      bg="#172337", fg="#dbeafe", activebackground="#24415f",
                      activeforeground="white", relief="flat", padx=10, pady=6
                      ).pack(side="left", padx=(0, 6), pady=6)

        tk.Label(root, text="ACTIVITY", fg="#93c5fd", bg="#0b1220",
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=18)
        self.output = tk.Text(root, height=11, bg="#08101c", fg="#cbd5e1",
                              insertbackground="white", relief="flat",
                              font=("Consolas", 10), padx=12, pady=10)
        self.output.pack(fill="both", expand=True, padx=18, pady=(6, 18))
        self.log("JARVIS PRO started. Commands run only when you ask.")
        self.log("Cloud AI: " + ("connected" if self.ai.available else "not configured — open Settings"))
        self.log("Speech profile: " + ("custom clone selected" if self.speech.voice_mode == "custom_clone" else "JARVIS-style local voice (default)"))
        self.log("Sensitive actions (sending messages, deleting files, payments) require confirmation.")

    def confirm_action(self, message):
        """Show confirmations on the Tk main thread, even for worker-thread commands."""
        if threading.current_thread() is threading.main_thread():
            return messagebox.askyesno("Confirm JARVIS action", message, parent=self.root)

        completed = threading.Event()
        decision = {"approved": False}

        def show_dialog():
            if self.engine.is_cancelled():
                completed.set()
                return
            try:
                decision["approved"] = messagebox.askyesno(
                    "Confirm JARVIS action", message, parent=self.root
                )
            finally:
                completed.set()

        try:
            self.root.after(0, show_dialog)
        except Exception:
            return False
        while not completed.wait(0.1):
            if self.engine.is_cancelled():
                return False
        return bool(decision["approved"])

    def log(self, message):
        import threading
        if threading.current_thread() is not threading.main_thread():
            self.root.after(0, lambda m=message: self.log(m))
            return
        stamp = datetime.now().strftime("%H:%M:%S")
        if hasattr(self, "output"):
            self.output.insert("end", f"[{stamp}] {message}\n")
            self.output.see("end")

    def execute(self, text):
        self.command.set(text)
        self.run_command()

    def run_command(self):
        text = self.command.get().strip()
        if not text:
            return
        if text.casefold() in {"stop", "stop jarvis", "cancel", "cancel action", "रुको", "रोक दो", "बंद करो", "जार्विस रुको"}:
            self.stop_assistant()
            return
        if self.action_running:
            self.log("JARVIS is already carrying out your last command. Press STOP before starting another one.")
            return

        self.log(f"You: {text}")
        self.engine.reset_cancel()
        self.action_running = True
        self.status.set("WORKING…")

        def worker():
            try:
                result = self.engine.run(text)
                private = self.engine.last_result_private
                cancelled = self.engine.is_cancelled()
                self.root.after(0, lambda: self._finish_command(text, result, private, cancelled))
            except Exception as exc:
                self.root.after(0, lambda e=exc: self._finish_command_error(e))

        threading.Thread(target=worker, daemon=True, name="JarvisCommandWorker").start()

    def _finish_command(self, original_text, result, is_private, cancelled):
        self.action_running = False
        if cancelled and "stopped" not in result.casefold():
            result = "Stopped. No further steps will be started. An action already completed cannot be undone."
        if result.startswith("I don't have an action for that command yet."):
            self.status.set("READY")
            self.ask_cloud(original_text)
            return
        self.log("JARVIS: " + result)
        self.status.set("STOPPED" if cancelled else "READY")
        if not cancelled and is_private:
            self.speech.speak_local(result)
        elif not cancelled:
            self.speech.speak(result)

    def _finish_command_error(self, error):
        self.action_running = False
        self.status.set("READY")
        self.log(f"Error: {type(error).__name__}: {error}")

    def stop_assistant(self):
        """Emergency stop for cancellable local work, listening and speech playback."""
        self.engine.cancel()
        self.voice.stop()
        self.speech.stop()
        self.cloud_cancelled = True
        self.listening = False
        if hasattr(self, "mic_button"):
            self.mic_button.config(text="🎙 LISTEN")
        self.status.set("STOPPED")
        self.log("STOP requested: cancellable local work and speech were stopped; any staged WhatsApp draft was cleared. Completed actions cannot be undone.")

    def ask_cloud(self, question):
        self.cloud_cancelled = False
        if not self.ai.available:
            self.log("JARVIS: Cloud AI is not configured. Open Settings and add your OpenAI API key.")
            return
        self.status.set("THINKING…")
        self.log("JARVIS: Thinking (cloud AI). No local files are attached.")
        def worker():
            try:
                answer = self.ai.ask(question)
                self.root.after(0, lambda a=answer: self._cloud_answer(a))
            except Exception as exc:
                self.root.after(0, lambda e=exc: self._cloud_error(e))
        threading.Thread(target=worker, daemon=True).start()

    def _cloud_answer(self, answer):
        if self.cloud_cancelled:
            self.log("Cloud answer arrived after STOP and was discarded without speech.")
            self.status.set("STOPPED")
            return
        self.log("JARVIS: " + answer)
        self.status.set("READY")
        self.speech.speak(answer)

    def _cloud_error(self, error):
        self.log(f"Cloud AI error: {error}")
        self.status.set("READY")

    def open_settings(self):
        from tkinter import filedialog
        win = tk.Toplevel(self.root)
        win.title("JARVIS PRO Settings")
        win.configure(bg="#0b1220")
        win.geometry("650x680")
        win.minsize(540, 460)
        win.transient(self.root)

        # Keep every setting reachable on compact laptop displays.
        canvas = tk.Canvas(win, bg="#0b1220", highlightthickness=0)
        scrollbar = ttk.Scrollbar(win, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        frame = tk.Frame(canvas, bg="#0b1220", padx=20, pady=18)
        frame_window = canvas.create_window((0, 0), window=frame, anchor="nw")

        def update_scroll_region(_event=None):
            canvas.configure(scrollregion=canvas.bbox("all"))

        def resize_settings_content(event):
            canvas.itemconfigure(frame_window, width=event.width)

        def scroll_settings(event):
            if getattr(event, "num", None) == 4:
                canvas.yview_scroll(-3, "units")
            elif getattr(event, "num", None) == 5:
                canvas.yview_scroll(3, "units")
            elif getattr(event, "delta", 0):
                canvas.yview_scroll(int(-event.delta / 120) or (-1 if event.delta > 0 else 1), "units")
            return "break"

        frame.bind("<Configure>", update_scroll_region)
        canvas.bind("<Configure>", resize_settings_content)
        win.bind("<MouseWheel>", scroll_settings)
        win.bind("<Button-4>", scroll_settings)
        win.bind("<Button-5>", scroll_settings)
        tk.Label(frame, text="LOCAL DOCUMENT SEARCH", fg="#7dd3fc", bg="#0b1220", font=("Segoe UI", 12, "bold")).pack(anchor="w")
        default_roots = [Path.home() / "Documents", Path.home() / "Desktop", Path.home() / "Downloads"]
        search_paths = tk.StringVar(value=os.getenv("JARVIS_SEARCH_PATHS", ";".join(str(p) for p in default_roots)))
        tk.Label(frame, text="Approved folders (semicolon-separated). Searched only when you ask.", fg="#cbd5e1", bg="#0b1220").pack(anchor="w", pady=(8, 3))
        search_row = tk.Frame(frame, bg="#0b1220")
        search_row.pack(fill="x")
        search_entry = tk.Entry(search_row, textvariable=search_paths, bg="#172337", fg="white", insertbackground="white", relief="flat")
        search_entry.pack(side="left", fill="x", expand=True, ipady=7)

        def add_search_folder():
            folder = filedialog.askdirectory(parent=win, title="Choose a local folder for on-demand document search")
            if not folder:
                return
            chosen = [item.strip().strip('"') for item in search_paths.get().split(";") if item.strip()]
            resolved = {str(Path(item).expanduser().resolve(strict=False)).casefold() for item in chosen}
            candidate = str(Path(folder).resolve(strict=False))
            if candidate.casefold() not in resolved:
                chosen.append(candidate)
            search_paths.set(";".join(chosen))

        tk.Button(search_row, text="ADD FOLDER", command=add_search_folder, bg="#1e293b", fg="white", relief="flat", padx=9, pady=7).pack(side="left", padx=(8, 0))
        tk.Label(frame, text="CLOUD AI BRAIN", fg="#7dd3fc", bg="#0b1220", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(16, 0))
        tk.Label(frame, text="OpenAI API key (stored locally in .env)", fg="#cbd5e1", bg="#0b1220").pack(anchor="w", pady=(10, 3))
        openai_key = tk.Entry(frame, show="•", bg="#172337", fg="white", insertbackground="white", relief="flat")
        openai_key.pack(fill="x", ipady=7)
        openai_key.insert(0, os.getenv("OPENAI_API_KEY", ""))
        tk.Label(frame, text="Model", fg="#cbd5e1", bg="#0b1220").pack(anchor="w", pady=(8, 3))
        model = tk.Entry(frame, bg="#172337", fg="white", insertbackground="white", relief="flat")
        model.pack(fill="x", ipady=7)
        model.insert(0, os.getenv("OPENAI_MODEL", "gpt-6.1-sol"))
        tk.Label(frame, text="VOICE CLONE — ElevenLabs", fg="#7dd3fc", bg="#0b1220", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(16, 0))
        tk.Label(frame, text="ElevenLabs API key (stored locally in .env)", fg="#cbd5e1", bg="#0b1220").pack(anchor="w", pady=(8, 3))
        eleven_key = tk.Entry(frame, show="•", bg="#172337", fg="white", insertbackground="white", relief="flat")
        eleven_key.pack(fill="x", ipady=7)
        eleven_key.insert(0, os.getenv("ELEVENLABS_API_KEY", ""))
        tk.Label(frame, text="Voice output (default: JARVIS-style local voice)", fg="#cbd5e1", bg="#0b1220").pack(anchor="w", pady=(8, 3))
        voice_mode = tk.StringVar(value=("custom_clone" if os.getenv("JARVIS_VOICE_MODE", "local_jarvis").strip().casefold() == "custom_clone" else "local_jarvis"))
        ttk.Combobox(frame, textvariable=voice_mode, values=["local_jarvis", "custom_clone"], state="readonly").pack(fill="x")
        tk.Label(frame, text="local_jarvis is offline and default. custom_clone sends ordinary reply text to ElevenLabs; private document results always stay local.", fg="#94a3b8", bg="#0b1220", wraplength=570, justify="left").pack(anchor="w", pady=(3, 6))
        tk.Button(frame, text="TEST JARVIS VOICE", command=lambda: self.speech.speak("Hello. I am JARVIS. Your desktop assistant is ready."), bg="#1e293b", fg="white", relief="flat", padx=10, pady=6).pack(anchor="w")
        tk.Label(frame, text="Speech recognition locale", fg="#cbd5e1", bg="#0b1220").pack(anchor="w", pady=(8, 3))
        locale = tk.StringVar(value=os.getenv("JARVIS_SPEECH_LOCALE", "auto"))
        ttk.Combobox(frame, textvariable=locale, values=["hi-IN", "en-IN", "auto"], state="readonly").pack(fill="x")
        tk.Label(frame, text="Auto tries both local Hindi and English Vosk models; install both for best results.", fg="#94a3b8", bg="#0b1220", wraplength=570, justify="left").pack(anchor="w", pady=(3, 0))
        tk.Label(frame, text="Offline Vosk model folders (keep these on this PC)", fg="#7dd3fc", bg="#0b1220", font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(14, 4))
        hi_model = tk.Entry(frame, bg="#172337", fg="white", insertbackground="white", relief="flat")
        hi_model.pack(fill="x", ipady=6)
        hi_model.insert(0, os.getenv("VOSK_MODEL_PATH_HI", os.getenv("VOSK_MODEL_PATH", "models/vosk-model-small-hi-0.22")))
        tk.Label(frame, text="Hindi model path", fg="#cbd5e1", bg="#0b1220").pack(anchor="w")
        en_model = tk.Entry(frame, bg="#172337", fg="white", insertbackground="white", relief="flat")
        en_model.pack(fill="x", ipady=6, pady=(4, 0))
        en_model.insert(0, os.getenv("VOSK_MODEL_PATH_EN", "models/vosk-model-small-en-us-0.15"))
        tk.Label(frame, text="English model path", fg="#cbd5e1", bg="#0b1220").pack(anchor="w")
        status = tk.Label(frame, text=("Cloned voice ID saved" if os.getenv("ELEVENLABS_VOICE_ID") else "No cloned voice uploaded yet"), fg="#94a3b8", bg="#0b1220")
        status.pack(anchor="w", pady=(8, 0))

        def write_env(extra=None):
            values = {
                "JARVIS_SEARCH_PATHS": search_paths.get().strip(),
                "OPENAI_API_KEY": openai_key.get().strip(),
                "OPENAI_MODEL": model.get().strip() or "gpt-6.1-sol",
                "ELEVENLABS_API_KEY": eleven_key.get().strip(),
                "JARVIS_VOICE_MODE": voice_mode.get(),
                "JARVIS_SPEECH_LOCALE": locale.get(),
                "VOSK_MODEL_PATH_HI": hi_model.get().strip(),
                "VOSK_MODEL_PATH_EN": en_model.get().strip(),
            }
            if extra:
                values.update(extra)
            env_path = env_file()
            existing = {}
            if env_path.exists():
                for line in env_path.read_text(encoding="utf-8").splitlines():
                    if "=" in line and not line.lstrip().startswith("#"):
                        k, v = line.split("=", 1)
                        existing[k.strip()] = v.strip()
            existing.update(values)
            env_path.write_text("# Local JARVIS settings. This file is excluded from Git.\n" + "".join(f"{k}={v}\n" for k, v in existing.items()), encoding="utf-8")
            for key, value in values.items():
                os.environ[key] = value
            self.ai.reload()
            self.speech.reload_settings()
            self.log("Settings saved locally. API keys were not sent to GitHub.")

        def save_settings():
            write_env()
            messagebox.showinfo("Settings saved", "Cloud AI and local folder settings saved on this PC.", parent=win)

        def manage_contact_aliases():
            from .contact_aliases import load_contact_aliases, save_contact_aliases

            dialog = tk.Toplevel(win)
            dialog.title("Local WhatsApp Contact Aliases")
            dialog.configure(bg="#0b1220")
            dialog.geometry("540x430")
            dialog.transient(win)
            dialog.grab_set()
            tk.Label(
                dialog,
                text="ONE ALIAS PER LINE: alias = exact WhatsApp contact name",
                fg="#7dd3fc", bg="#0b1220", font=("Segoe UI", 10, "bold"),
            ).pack(anchor="w", padx=16, pady=(16, 6))
            tk.Label(
                dialog,
                text="Example: my sister = Asha Sharma\\nJARVIS uses exact alias matches only. It will still ask you to find and verify the chat.",
                fg="#cbd5e1", bg="#0b1220", justify="left",
            ).pack(anchor="w", padx=16, pady=(0, 8))
            editor = tk.Text(
                dialog, height=12, bg="#172337", fg="white", insertbackground="white",
                relief="flat", wrap="word", font=("Consolas", 10),
            )
            editor.pack(fill="both", expand=True, padx=16, pady=4)
            current = load_contact_aliases()
            if current:
                editor.insert("1.0", "\\n".join(f"{alias} = {name}" for alias, name in sorted(current.items())))

            def save_aliases():
                entries = {}
                for line_number, line in enumerate(editor.get("1.0", "end-1c").splitlines(), start=1):
                    stripped = line.strip()
                    if not stripped or stripped.startswith("#"):
                        continue
                    if "=" not in stripped:
                        messagebox.showwarning("Alias format", f"Line {line_number} must use: alias = exact contact name", parent=dialog)
                        return
                    alias, exact_name = stripped.split("=", 1)
                    alias, exact_name = alias.strip(), exact_name.strip()
                    key = " ".join(alias.casefold().split())
                    if not key or not exact_name or key in entries:
                        messagebox.showwarning("Alias format", f"Line {line_number} is blank or duplicates an alias.", parent=dialog)
                        return
                    entries[key] = exact_name
                try:
                    saved_path = save_contact_aliases(entries)
                except (OSError, ValueError) as exc:
                    messagebox.showerror("Could not save aliases", str(exc), parent=dialog)
                    return
                self.log(f"Saved {len(entries)} WhatsApp contact alias(es) locally. No contacts were uploaded.")
                messagebox.showinfo("Aliases saved", f"Saved locally on this PC:\\n{saved_path}\\n\\nNo contact list or alias data was uploaded.", parent=dialog)
                dialog.destroy()

            controls = tk.Frame(dialog, bg="#0b1220")
            controls.pack(fill="x", padx=16, pady=12)
            tk.Button(controls, text="SAVE ALIASES", command=save_aliases, bg="#0e7490", fg="white", relief="flat", padx=14, pady=8).pack(side="left")
            tk.Button(controls, text="CANCEL", command=dialog.destroy, bg="#334155", fg="white", relief="flat", padx=14, pady=8).pack(side="left", padx=8)

        def upload_voice():
            sample = filedialog.askopenfilename(parent=win, title="Choose a voice sample", filetypes=[("Audio files", "*.wav *.mp3 *.m4a *.ogg *.flac"), ("All files", "*.*")])
            if not sample:
                return
            if not eleven_key.get().strip():
                messagebox.showwarning("API key required", "Enter your ElevenLabs API key and click Save first.", parent=win)
                return
            if not messagebox.askyesno("Voice upload consent", "This will upload the selected audio to ElevenLabs to create a voice clone. Continue only if this is your voice or you have explicit permission from the speaker. Continue?", parent=win):
                return
            write_env()
            status.config(text="Uploading sample and creating voice clone…")
            def worker():
                try:
                    from .voice_clone import VoiceClone
                    voice_id = VoiceClone(self.log).create_clone(sample, "JARVIS PRO Custom Voice")
                    self.root.after(0, lambda vid=voice_id: finish_clone(vid))
                except Exception as exc:
                    self.root.after(0, lambda e=exc: status.config(text=f"Voice clone failed: {e}"))
            def finish_clone(voice_id):
                write_env({"ELEVENLABS_VOICE_ID": voice_id})
                status.config(text="Custom cloned voice is ready.")
                self.log("Custom voice clone created and saved. It remains optional; choose custom_clone in Voice output to use it.")
                messagebox.showinfo("Voice ready", "Custom voice clone created. JARVIS local voice remains the default. Select custom_clone in Voice output and save settings to use the uploaded voice.", parent=win)
            threading.Thread(target=worker, daemon=True).start()

        buttons = tk.Frame(frame, bg="#0b1220")
        buttons.pack(fill="x", pady=(14, 0))
        tk.Button(buttons, text="SAVE SETTINGS", command=save_settings, bg="#0e7490", fg="white", relief="flat", padx=14, pady=8).pack(side="left")
        tk.Button(buttons, text="UPLOAD VOICE & CLONE", command=upload_voice, bg="#334155", fg="white", relief="flat", padx=14, pady=8).pack(side="left", padx=8)
        tk.Button(buttons, text="CONTACT ALIASES", command=manage_contact_aliases, bg="#475569", fg="white", relief="flat", padx=12, pady=8).pack(side="left")

    def toggle_speech(self):
        enabled = self.speech.toggle()
        self.speech_button.config(text="🔊 VOICE ON" if enabled else "🔇 VOICE OFF")

    def toggle_voice(self):
        if self.listening:
            self.voice.stop()
            self.listening = False
            self.mic_button.config(text="🎙 LISTEN")
            self.status.set("READY")
        else:
            if not self.voice.available:
                messagebox.showinfo("Voice setup", "Install requirements and check your microphone. See README.")
                return
            self.listening = True
            self.mic_button.config(text="STOP LISTENING")
            self.status.set("LISTENING")
            self.voice.listen_once()

    def on_voice_finished(self):
        self.root.after(0, lambda: self.status.set("READY"))
        self.root.after(0, lambda: self.mic_button.config(text="🎙 LISTEN"))
        self.listening = False

    def on_voice_text(self, text):
        self.root.after(0, lambda: self.command.set(text))
        self.root.after(0, self.run_command)
        self.root.after(0, lambda: self.status.set("READY"))
        self.root.after(0, lambda: self.mic_button.config(text="🎙 LISTEN"))
        self.listening = False
