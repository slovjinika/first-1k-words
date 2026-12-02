import asyncio
import hashlib
import io
import json
import os
import random
import re
import threading
import time
import urllib.parse
import urllib.request
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

try:
    import pygame
    pygame.mixer.init()
    HAS_PYGAME = True
except Exception:
    HAS_PYGAME = False

try:
    from gtts import gTTS
    HAS_GTTS = True
except Exception:
    HAS_GTTS = False

try:
    import edge_tts
    HAS_EDGE_TTS = True
except Exception:
    HAS_EDGE_TTS = False

try:
    import pyttsx3
    HAS_OFFLINE_TTS = True
except Exception:
    HAS_OFFLINE_TTS = False


class LrnApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("lrn — Тренажер слів")
        self.geometry("760x820")
        self.minsize(640, 680)
        self.configure(bg="#f4f6f9")
        self.resizable(True, True)

        self.is_fullscreen = False
        self.bind("<F11>", self.toggle_fullscreen)
        self.bind("<Escape>", self.exit_fullscreen)

        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.cache_dir = os.path.join(self.base_dir, "tts_cache")
        self.auto_progress_file = os.path.join(self.base_dir, "lrn_progress_auto.json")
        os.makedirs(self.cache_dir, exist_ok=True)

        self.words = []
        self.selected_indices = set()
        self.current_word = None
        self.current_index = None
        self.circle_queue = []
        self.progress = {}
        self.stats = {"correct": 0, "errors": 0}
        self.saved_selections_by_vocab = {}
        self.current_vocab_id = "Демо-словник"
        self.examples_visible = True
        self.answered_current = False
        self.option_buttons = []
        self.current_options = []
        self.current_example_sentences = []

        self._speech_session_id = 0
        self._auto_advance_job = None

        self.var_mode = tk.StringVar(value="Інтелектуальний")
        self.var_direction = tk.StringVar(value="Переклад ➔ EN")
        self.var_lang = tk.StringVar(value="Українська (UA)")
        self.var_tts = tk.StringVar(value="Edge Neural: Jenny (US)")
        self.var_speed = tk.StringVar(value="1.0x")
        self.var_reps_goal = tk.IntVar(value=10)
        self.var_circle_size = tk.IntVar(value=10)
        self.var_vocab_file = tk.StringVar(value="Демо-словник")

        self.var_auto_speak = tk.BooleanVar(value=True)
        self.var_auto_speak_ex = tk.BooleanVar(value=False)
        self.var_show_examples = tk.BooleanVar(value=True)
        self.var_show_options = tk.BooleanVar(value=True)
        self.var_spaced_rep = tk.BooleanVar(value=True)
        self.var_auto_advance = tk.BooleanVar(value=False)

        self.tts_voices = [
            "Edge Neural: Jenny (US)",
            "Edge Neural: Guy (US)",
            "Edge Neural: Aria (US)",
            "Edge Neural: Andrew (US)",
            "Edge Neural: Sonia (UK)",
            "Edge Neural: Ryan (UK)",
            "Edge Neural: Natasha (AU)",
            "Google Translate (US)",
            "Google Translate (UK)",
            "Google Translate (AU)",
            "Google Dictionary (US)",
            "Cambridge Dictionary (UK)",
            "Cambridge Dictionary (US)",
            "Youdao Dictionary (US)",
            "Youdao Dictionary (UK)",
            "StreamElements: Brian (UK)",
            "StreamElements: Amy (UK)",
            "StreamElements: Joanna (US)",
            "Офлайн (Системний)",
        ]

        self._load_auto_progress()
        self._build_ui()
        self._scan_vocab_files()
        self._load_initial_vocab()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _on_close(self):
        self._cancel_speech_and_advance()
        self._save_auto_progress()
        self.destroy()

    def _cancel_speech_and_advance(self):
        self._speech_session_id += 1
        if self._auto_advance_job is not None:
            try:
                self.after_cancel(self._auto_advance_job)
            except Exception:
                pass
            self._auto_advance_job = None
        if HAS_PYGAME:
            try:
                pygame.mixer.music.stop()
            except Exception:
                pass

    def _load_auto_progress(self):
        if not os.path.exists(self.auto_progress_file):
            return
        try:
            with open(self.auto_progress_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data.get("stats"), dict):
                self.stats["correct"] = int(data["stats"].get("correct", 0))
                self.stats["errors"] = int(data["stats"].get("errors", 0))
            if isinstance(data.get("progress"), dict):
                self.progress.update(data["progress"])
            if isinstance(data.get("selections_by_vocab"), dict):
                self.saved_selections_by_vocab = data["selections_by_vocab"]
            elif isinstance(data.get("selected_words"), list):
                self.saved_selections_by_vocab["default"] = data["selected_words"]
        except Exception:
            pass

    def _save_auto_progress(self):
        try:
            if self.words:
                self.saved_selections_by_vocab[self.current_vocab_id] = [
                    self.words[i]["en"] for i in sorted(self.selected_indices) if 0 <= i < len(self.words)
                ]
            data = {
                "stats": self.stats,
                "progress": self.progress,
                "selected_words": self.saved_selections_by_vocab.get(self.current_vocab_id, []),
                "selections_by_vocab": self.saved_selections_by_vocab,
            }
            tmp_path = self.auto_progress_file + ".tmp"
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            os.replace(tmp_path, self.auto_progress_file)
        except Exception:
            pass

    def _restore_selection_for_vocab(self, vocab_id):
        saved = self.saved_selections_by_vocab.get(vocab_id) or self.saved_selections_by_vocab.get("default")
        if saved:
            saved_set = set(saved)
            matched = {i for i, w in enumerate(self.words) if w["en"] in saved_set}
            if matched:
                self.selected_indices = matched
                return
        self.selected_indices = set(range(len(self.words)))

    def toggle_fullscreen(self, event=None):
        self.is_fullscreen = not self.is_fullscreen
        self.attributes("-fullscreen", self.is_fullscreen)
        self.btn_fullscreen.config(text="🗗 Вікно" if self.is_fullscreen else "⛶ На весь екран")

    def exit_fullscreen(self, event=None):
        if self.is_fullscreen:
            self.is_fullscreen = False
            self.attributes("-fullscreen", False)
            self.btn_fullscreen.config(text="⛶ На весь екран")

    def _build_ui(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background="#f4f6f9")
        style.configure("Card.TFrame", background="#ffffff", relief="flat")
        style.configure("TLabel", background="#f4f6f9", font=("Segoe UI", 10))
        style.configure("Card.TLabel", background="#ffffff", font=("Segoe UI", 10))
        style.configure("Header.TLabel", background="#f4f6f9", font=("Segoe UI", 16, "bold"), foreground="#2c3e50")
        style.configure("TButton", font=("Segoe UI", 9), padding=5)

        header = ttk.Frame(self)
        header.pack(fill="x", padx=15, pady=(10, 5))

        ttk.Label(header, text="lrn", style="Header.TLabel").pack(side="left")

        self.btn_fullscreen = ttk.Button(header, text="⛶ На весь екран", command=self.toggle_fullscreen)
        self.btn_fullscreen.pack(side="right", padx=3)

        self.btn_toggle_settings = ttk.Button(header, text="⚙ Налаштування", command=self.toggle_settings)
        self.btn_toggle_settings.pack(side="right", padx=3)

        ttk.Button(header, text="📋 Список слів", command=self.open_word_selector).pack(side="right", padx=3)
        ttk.Button(header, text="📂 JSON", command=self.load_json_dialog).pack(side="right", padx=3)
        ttk.Button(header, text="🔊 Тест", command=lambda: self.speak("Hello! Audio system is ready.")).pack(side="right", padx=3)

        self.settings_frame = ttk.Frame(self, style="Card.TFrame", padding=10)
        self.settings_frame.pack(fill="x", padx=15, pady=5)
        self.settings_frame.columnconfigure((0, 1, 2), weight=1)

        grid_opts = {"padx": 5, "pady": 4, "sticky": "ew"}

        ttk.Combobox(self.settings_frame, textvariable=self.var_mode, state="readonly",
                     values=["Інтелектуальний", "Ручний"]).grid(row=0, column=0, **grid_opts)

        cb_dir = ttk.Combobox(self.settings_frame, textvariable=self.var_direction, state="readonly",
                              values=["Переклад ➔ EN", "EN ➔ Переклад"])
        cb_dir.grid(row=0, column=1, **grid_opts)
        cb_dir.bind("<<ComboboxSelected>>", lambda e: self.next_word(force_same=True))

        cb_lang = ttk.Combobox(self.settings_frame, textvariable=self.var_lang, state="readonly",
                               values=["Українська (UA)", "Русский (RU)"])
        cb_lang.grid(row=0, column=2, **grid_opts)
        cb_lang.bind("<<ComboboxSelected>>", lambda e: self.next_word(force_same=True))

        ttk.Combobox(self.settings_frame, textvariable=self.var_tts, state="readonly",
                     values=self.tts_voices).grid(row=1, column=0, **grid_opts)

        ttk.Combobox(self.settings_frame, textvariable=self.var_speed, state="readonly",
                     values=["1.0x", "0.85x", "0.65x"]).grid(row=1, column=1, **grid_opts)

        sub_row = ttk.Frame(self.settings_frame, style="Card.TFrame")
        sub_row.grid(row=1, column=2, **grid_opts)
        ttk.Label(sub_row, text="Повторів:", style="Card.TLabel").pack(side="left")
        cb_goal = ttk.Combobox(sub_row, textvariable=self.var_reps_goal, width=3, state="readonly",
                               values=[1, 2, 3, 5, 7, 10, 15, 20])
        cb_goal.pack(side="left", padx=(2, 6))
        cb_goal.bind("<<ComboboxSelected>>", lambda e: self.update_stats_label())

        ttk.Label(sub_row, text="Коло:", style="Card.TLabel").pack(side="left")
        ttk.Combobox(sub_row, textvariable=self.var_circle_size, width=3, state="readonly",
                     values=[5, 10, 15, 20, 30, 50]).pack(side="left", padx=2)

        vocab_row = ttk.Frame(self.settings_frame, style="Card.TFrame")
        vocab_row.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(4, 2), padx=5)
        ttk.Label(vocab_row, text="Словник:", style="Card.TLabel").pack(side="left")
        self.cb_vocab = ttk.Combobox(vocab_row, textvariable=self.var_vocab_file, state="readonly", width=32)
        self.cb_vocab.pack(side="left", padx=5, fill="x", expand=True)
        self.cb_vocab.bind("<<ComboboxSelected>>", self._on_vocab_selected)
        ttk.Button(vocab_row, text="📋 Обрати слова", command=self.open_word_selector).pack(side="left", padx=3)

        chk_frame = ttk.Frame(self.settings_frame, style="Card.TFrame")
        chk_frame.grid(row=3, column=0, columnspan=3, sticky="w", pady=(4, 2))

        tk.Checkbutton(chk_frame, text="Автоозвучення слова", variable=self.var_auto_speak, bg="#ffffff").grid(row=0, column=0, sticky="w", padx=5)
        tk.Checkbutton(chk_frame, text="Озвучувати приклади після відповіді", variable=self.var_auto_speak_ex, bg="#ffffff").grid(row=0, column=1, sticky="w", padx=5)
        tk.Checkbutton(chk_frame, text="8 варіантів вибору", variable=self.var_show_options, bg="#ffffff", command=self.update_options_visibility).grid(row=1, column=0, sticky="w", padx=5)
        tk.Checkbutton(chk_frame, text="Блок прикладів", variable=self.var_show_examples, bg="#ffffff", command=self.update_examples_visibility).grid(row=1, column=1, sticky="w", padx=5)
        tk.Checkbutton(chk_frame, text="Spaced repetition", variable=self.var_spaced_rep, bg="#ffffff").grid(row=2, column=0, sticky="w", padx=5)
        tk.Checkbutton(chk_frame, text="Автоперехід після відповіді", variable=self.var_auto_advance, bg="#ffffff").grid(row=2, column=1, sticky="w", padx=5)

        prog_btns = ttk.Frame(self.settings_frame, style="Card.TFrame")
        prog_btns.grid(row=4, column=0, columnspan=3, sticky="w", pady=(6, 0))
        ttk.Button(prog_btns, text="⬇ Завантажити MP3 для обраних", command=self.batch_download_audio).pack(side="left", padx=4)
        ttk.Button(prog_btns, text="🗑 Очистити кеш", command=self.clear_cache).pack(side="left", padx=4)
        ttk.Button(prog_btns, text="📤 Експорт", command=self.export_progress).pack(side="left", padx=4)
        ttk.Button(prog_btns, text="📥 Імпорт", command=self.import_progress).pack(side="left", padx=4)

        stats_frame = ttk.Frame(self)
        stats_frame.pack(fill="x", padx=15, pady=4)

        self.lbl_stats = ttk.Label(stats_frame, text="Вивчено: 0 / 0   Правильно: 0 | Помилок: 0", font=("Segoe UI", 10, "bold"))
        self.lbl_stats.pack(side="left")

        ttk.Button(stats_frame, text="Скинути прогрес", command=self.reset_progress).pack(side="right")

        self.card = ttk.Frame(self, style="Card.TFrame", padding=18)
        self.card.pack(fill="both", expand=True, padx=15, pady=(2, 12))

        top_card = ttk.Frame(self.card, style="Card.TFrame")
        top_card.pack(fill="x")
        self.lbl_word_reps = ttk.Label(top_card, text="Повторень: 0 / 10", style="Card.TLabel", foreground="#7f8c8d")
        self.lbl_word_reps.pack(side="left")

        self.lbl_active_count = ttk.Label(top_card, text="Обрано слів: 0", style="Card.TLabel", foreground="#7f8c8d")
        self.lbl_active_count.pack(side="right")

        self.lbl_prompt = tk.Label(self.card, text="Завантаження...", font=("Segoe UI", 22, "bold"),
                                   bg="#ffffff", fg="#2c3e50", wraplength=660, justify="center")
        self.lbl_prompt.pack(pady=(12, 4))

        self.lbl_transcription = tk.Label(self.card, text="", font=("Segoe UI", 11), bg="#ffffff", fg="#7f8c8d")
        self.lbl_transcription.pack(pady=(0, 6))

        audio_btns = ttk.Frame(self.card, style="Card.TFrame")
        audio_btns.pack(pady=4)
        ttk.Button(audio_btns, text="🔊 Озвучити слово", command=lambda: self.speak_current(slow=False)).pack(side="left", padx=5)
        ttk.Button(audio_btns, text="🐢 Повільно", command=lambda: self.speak_current(slow=True)).pack(side="left", padx=5)

        self.options_frame = ttk.Frame(self.card, style="Card.TFrame")
        self.options_frame.pack(fill="x", padx=20, pady=(10, 6))
        self.options_frame.columnconfigure((0, 1, 2, 3), weight=1)

        for idx in range(8):
            r, c = divmod(idx, 4)
            btn = tk.Button(
                self.options_frame,
                text="",
                font=("Segoe UI", 10),
                bg="#eef2f7",
                fg="#2c3e50",
                activebackground="#dce4ec",
                relief="flat",
                bd=1,
                cursor="hand2",
                wraplength=145,
                height=2,
                command=lambda i=idx: self.select_option(i),
            )
            btn.grid(row=r, column=c, padx=4, pady=4, sticky="nsew")
            self.option_buttons.append(btn)

        input_row = ttk.Frame(self.card, style="Card.TFrame")
        input_row.pack(fill="x", padx=24, pady=(8, 4))

        self.entry_answer = tk.Entry(input_row, font=("Segoe UI", 14), justify="center", bd=2, relief="groove")
        self.entry_answer.pack(side="left", fill="x", expand=True, ipady=6)
        self.entry_answer.bind("<KeyRelease>", self._on_entry_change)
        self.entry_answer.bind("<Return>", self.on_enter_pressed)

        self.btn_action = tk.Button(
            input_row,
            text="Перевірити",
            font=("Segoe UI", 11, "bold"),
            bg="#bdc3c7",
            fg="#ffffff",
            activebackground="#95a5a6",
            activeforeground="#ffffff",
            width=14,
            relief="flat",
            cursor="hand2",
            command=self.on_action_button_click,
        )
        self.btn_action.pack(side="left", padx=(8, 0), ipady=6)

        self.lbl_feedback = tk.Label(self.card, text="", font=("Segoe UI", 11, "bold"), bg="#ffffff", wraplength=640)
        self.lbl_feedback.pack(pady=(4, 2))

        self.examples_container = ttk.Frame(self.card, style="Card.TFrame")
        self.examples_container.pack(fill="both", expand=True, pady=(8, 0))

        ex_header = ttk.Frame(self.examples_container, style="Card.TFrame")
        ex_header.pack(fill="x")
        ttk.Label(ex_header, text="Приклади вживання (подвійний клік — озвучити рядок):", style="Card.TLabel", font=("Segoe UI", 10, "bold")).pack(side="left")

        ttk.Button(ex_header, text="🔊 Озвучити всі", command=self.speak_all_examples).pack(side="right", padx=3)
        self.btn_toggle_ex = ttk.Button(ex_header, text="🙈 Сховати", command=self.toggle_examples_text)
        self.btn_toggle_ex.pack(side="right", padx=3)

        self.txt_examples = tk.Text(
            self.examples_container,
            height=5,
            font=("Segoe UI", 10),
            bg="#f8f9fa",
            fg="#2c3e50",
            relief="flat",
            padx=10,
            pady=8,
            wrap="word",
            state="disabled",
            cursor="hand2",
        )
        self.txt_examples.pack(fill="both", expand=True, pady=4)
        self.txt_examples.bind("<Double-Button-1>", self._on_example_double_click)

    def _scan_vocab_files(self):
        self.vocab_paths = {}
        search_dirs = [os.path.join(self.base_dir, "vocabulary"), self.base_dir]
        found = []
        for d in search_dirs:
            if os.path.isdir(d):
                for fname in sorted(os.listdir(d)):
                    if fname.endswith(".json") and "progress" not in fname.lower():
                        label = f"{os.path.basename(d)}/{fname}" if d != self.base_dir else fname
                        self.vocab_paths[label] = os.path.join(d, fname)
                        found.append(label)
        found.append("Демо-словник")
        self.cb_vocab["values"] = found
        if found:
            self.var_vocab_file.set(found[0])

    def _load_initial_vocab(self):
        choice = self.var_vocab_file.get()
        if choice in self.vocab_paths:
            self._load_json_from_path(self.vocab_paths[choice])
        else:
            self._load_sample_data()

    def _on_vocab_selected(self, event=None):
        choice = self.var_vocab_file.get()
        if choice in self.vocab_paths:
            self._load_json_from_path(self.vocab_paths[choice])
        else:
            self._load_sample_data()

    def _load_sample_data(self):
        self.words = [
            {
                "en": "about",
                "ua": "про",
                "ru": "о",
                "transcription": "[əˈbaʊt]",
                "examples": [
                    {"en": "He told me about his trip.", "tr": ""},
                    {"en": "I know nothing about it.", "tr": ""},
                    {"en": "What is this movie about?", "tr": ""},
                ],
            },
            {
                "en": "achieve",
                "ua": "досягати",
                "ru": "достигать",
                "transcription": "[əˈtʃiːv]",
                "examples": [
                    {"en": "She worked hard to achieve her goals.", "tr": "Вона наполегливо працювала, щоб досягти своїх цілей."},
                    {"en": "Nothing great was ever achieved without enthusiasm.", "tr": ""},
                ],
            },
            {
                "en": "reliable",
                "ua": "надійний",
                "ru": "надёжный",
                "transcription": "[rɪˈlaɪəbl]",
                "examples": [
                    {"en": "We need a reliable car for the trip.", "tr": "Нам потрібне надійне авто для подорожі."},
                ],
            },
            {
                "en": "opportunity",
                "ua": "можливість",
                "ru": "возможность",
                "transcription": "[ˌɒpəˈtjuːnəti]",
                "examples": [
                    {"en": "This job is a great opportunity for you.", "tr": "Ця робота — чудова можливість для тебе."},
                ],
            },
            {
                "en": "decision",
                "ua": "рішення",
                "ru": "решение",
                "transcription": "[dɪˈsɪʒn]",
                "examples": [
                    {"en": "It was a difficult decision to make.", "tr": ""},
                ],
            },
            {
                "en": "improve",
                "ua": "покращувати",
                "ru": "улучшать",
                "transcription": "[ɪmˈpruːv]",
                "examples": [
                    {"en": "Reading every day will improve your vocabulary.", "tr": ""},
                ],
            },
            {
                "en": "environment",
                "ua": "довкілля",
                "ru": "окружающая среда",
                "transcription": "[ɪnˈvaɪrənmənt]",
                "examples": [
                    {"en": "We must protect the environment.", "tr": ""},
                ],
            },
            {
                "en": "suddenly",
                "ua": "раптом",
                "ru": "вдруг",
                "transcription": "[ˈsʌdənli]",
                "examples": [
                    {"en": "Suddenly, the lights went out.", "tr": ""},
                ],
            },
        ]
        self.current_vocab_id = "Демо-словник"
        self._restore_selection_for_vocab(self.current_vocab_id)
        self.circle_queue.clear()
        self._init_progress()
        self._save_auto_progress()
        self.next_word()

    def load_json_dialog(self):
        filepath = filedialog.askopenfilename(
            title="Оберіть файл словника (.json)",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
        )
        if filepath:
            self._load_json_from_path(filepath)

    def _parse_examples(self, item):
        parsed_ex = []
        raw_examples = item.get("examples")
        if isinstance(raw_examples, list):
            for ex in raw_examples:
                if isinstance(ex, str) and ex.strip():
                    parsed_ex.append({"en": ex.strip(), "tr": ""})
                elif isinstance(ex, dict):
                    en_s = (ex.get("en") or ex.get("sentence") or "").strip()
                    tr_s = (ex.get("ua") or ex.get("uk") or ex.get("ru") or ex.get("tr") or "").strip()
                    if en_s:
                        parsed_ex.append({"en": en_s, "tr": tr_s})

        raw_single = item.get("example")
        if isinstance(raw_single, str) and raw_single.strip():
            parts = [p.strip() for p in raw_single.split("/") if p.strip()]
            for p in parts:
                parsed_ex.append({"en": p, "tr": ""})
        return parsed_ex

    def _load_json_from_path(self, filepath):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)

            raw_list = data if isinstance(data, list) else data.get("words", [])
            parsed = []
            for item in raw_list:
                if not isinstance(item, dict):
                    continue
                en = (item.get("en") or item.get("word") or item.get("english") or "").strip()
                ua = (item.get("ua") or item.get("uk") or item.get("translation") or item.get("translate") or "").strip()
                ru = (item.get("ru") or ua).strip()
                tr = (item.get("transcription") or item.get("ipa") or "").strip()
                ex = self._parse_examples(item)
                if en:
                    parsed.append({"en": en, "ua": ua, "ru": ru, "transcription": tr, "examples": ex})

            if not parsed:
                messagebox.showwarning("Помилка", "Не вдалося знайти слова у вибраному JSON файлі.")
                return

            self.words = parsed
            self.current_vocab_id = os.path.abspath(filepath)
            self._restore_selection_for_vocab(self.current_vocab_id)
            self.var_vocab_file.set(os.path.basename(filepath))
            self.circle_queue.clear()
            self._init_progress()
            self._save_auto_progress()
            self.next_word()
        except Exception as e:
            messagebox.showerror("Помилка читання JSON", str(e))

    def _init_progress(self):
        for w in self.words:
            key = w["en"]
            if key not in self.progress:
                self.progress[key] = {"reps": 0, "errors": 0}
        self.update_stats_label()

    def get_translation(self, word_obj):
        if "RU" in self.var_lang.get():
            return word_obj.get("ru") or word_obj.get("ua", "")
        return word_obj.get("ua") or word_obj.get("ru", "")

    def open_word_selector(self):
        if not self.words:
            return

        win = tk.Toplevel(self)
        win.title("Вибір слів для вивчення")
        win.geometry("680x540")
        win.configure(bg="#f4f6f9")
        win.transient(self)
        win.grab_set()

        top = ttk.Frame(win, padding=10)
        top.pack(fill="x")

        ttk.Label(top, text="Пошук:").pack(side="left")
        var_search = tk.StringVar()
        ent_search = ttk.Entry(top, textvariable=var_search, width=28)
        ent_search.pack(side="left", padx=6)

        lbl_sel_info = ttk.Label(top, text="", font=("Segoe UI", 9, "bold"))
        lbl_sel_info.pack(side="right")

        btns = ttk.Frame(win, padding=(10, 0, 10, 6))
        btns.pack(fill="x")

        tree_frame = ttk.Frame(win, padding=(10, 0, 10, 10))
        tree_frame.pack(fill="both", expand=True)

        cols = ("chk", "en", "tr", "reps", "cached")
        tree = ttk.Treeview(tree_frame, columns=cols, show="headings", selectmode="browse")
        tree.heading("chk", text="✓")
        tree.heading("en", text="Англійське слово")
        tree.heading("tr", text="Переклад")
        tree.heading("reps", text="Повторень")
        tree.heading("cached", text="MP3")

        tree.column("chk", width=40, anchor="center")
        tree.column("en", width=190)
        tree.column("tr", width=250)
        tree.column("reps", width=85, anchor="center")
        tree.column("cached", width=55, anchor="center")

        sb = ttk.Scrollbar(tree_frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        temp_selected = set(self.selected_indices)
        goal = self.var_reps_goal.get()

        def refresh_tree(*args):
            q = var_search.get().strip().lower()
            tree.delete(*tree.get_children())
            for idx, w in enumerate(self.words):
                trans = self.get_translation(w)
                if q and q not in w["en"].lower() and q not in trans.lower():
                    continue
                mark = "☑" if idx in temp_selected else "☐"
                reps = self.progress.get(w["en"], {}).get("reps", 0)
                has_mp3 = "🔊" if self._is_cached(w["en"]) else "—"
                tree.insert("", "end", iid=str(idx), values=(mark, w["en"], trans, f"{reps}/{goal}", has_mp3))
            lbl_sel_info.config(text=f"Обрано: {len(temp_selected)} з {len(self.words)}")

        def on_click(event):
            region = tree.identify("region", event.x, event.y)
            if region != "cell":
                return
            col = tree.identify_column(event.x)
            row_id = tree.identify_row(event.y)
            if row_id and col == "#1":
                idx = int(row_id)
                if idx in temp_selected:
                    temp_selected.remove(idx)
                else:
                    temp_selected.add(idx)
                refresh_tree()

        def on_double_click(event):
            row_id = tree.identify_row(event.y)
            if row_id:
                idx = int(row_id)
                temp_selected.add(idx)
                self.selected_indices = set(temp_selected)
                self._save_auto_progress()
                self.circle_queue.clear()
                self.current_index = idx
                self.current_word = self.words[idx]
                win.destroy()
                self.next_word(force_same=True)

        def select_all():
            temp_selected.update(range(len(self.words)))
            refresh_tree()

        def deselect_all():
            temp_selected.clear()
            refresh_tree()

        def select_unlearned():
            temp_selected.clear()
            for idx, w in enumerate(self.words):
                if self.progress.get(w["en"], {}).get("reps", 0) < goal:
                    temp_selected.add(idx)
            refresh_tree()

        def select_first_20():
            temp_selected.clear()
            temp_selected.update(range(min(20, len(self.words))))
            refresh_tree()

        def apply_selection():
            if not temp_selected:
                messagebox.showwarning("Увага", "Оберіть хоча б одне слово для тренування.", parent=win)
                return
            self.selected_indices = set(temp_selected)
            self._save_auto_progress()
            self.circle_queue.clear()
            self.update_stats_label()
            win.destroy()
            self.next_word()

        ttk.Button(btns, text="Обрати всі", command=select_all).pack(side="left", padx=3)
        ttk.Button(btns, text="Зняти всі", command=deselect_all).pack(side="left", padx=3)
        ttk.Button(btns, text="Тільки невивчені", command=select_unlearned).pack(side="left", padx=3)
        ttk.Button(btns, text="Перші 20", command=select_first_20).pack(side="left", padx=3)
        ttk.Button(btns, text="✅ Застосувати", command=apply_selection).pack(side="right", padx=3)

        var_search.trace_add("write", refresh_tree)
        tree.bind("<Button-1>", on_click)
        tree.bind("<Double-1>", on_double_click)
        refresh_tree()

    def _populate_options(self):
        if not self.current_word:
            return
        direction = self.var_direction.get()
        correct_text = (
            self.current_word["en"]
            if direction == "Переклад ➔ EN"
            else self.get_translation(self.current_word)
        )

        pool = []
        for idx, w in enumerate(self.words):
            if idx == self.current_index:
                continue
            cand = w["en"] if direction == "Переклад ➔ EN" else self.get_translation(w)
            if cand and cand.lower() != correct_text.lower() and cand not in pool:
                pool.append(cand)

        distractors = random.sample(pool, min(7, len(pool)))
        options = [correct_text] + distractors
        random.shuffle(options)
        self.current_options = options

        for idx, btn in enumerate(self.option_buttons):
            if idx < len(options):
                btn.config(text=options[idx], state="normal", bg="#eef2f7", fg="#2c3e50")
            else:
                btn.config(text="", state="disabled", bg="#f4f6f9")

    def select_option(self, idx):
        if self.answered_current or idx >= len(self.current_options):
            return
        chosen = self.current_options[idx]
        self.entry_answer.delete(0, tk.END)
        self.entry_answer.insert(0, chosen)
        self.check_answer(clicked_option_idx=idx)

    def _on_entry_change(self, event=None):
        if self.answered_current:
            return
        text = self.entry_answer.get().strip()
        if text:
            self.btn_action.config(text="Перевірити", bg="#3498db", activebackground="#2980b9")
        else:
            self.btn_action.config(text="Перевірити", bg="#bdc3c7", activebackground="#95a5a6")

    def on_action_button_click(self):
        if not self.answered_current:
            if not self.entry_answer.get().strip():
                return
            self.check_answer()
        else:
            self.next_word()

    def on_enter_pressed(self, event=None):
        if not self.answered_current:
            if not self.entry_answer.get().strip():
                return
            self.check_answer()
        else:
            self.next_word()

    def next_word(self, force_same=False):
        if not self.words:
            return

        self._cancel_speech_and_advance()

        goal = self.var_reps_goal.get()
        circle_size = self.var_circle_size.get()
        active_indices = [i for i in self.selected_indices if 0 <= i < len(self.words)]
        if not active_indices:
            active_indices = list(range(len(self.words)))
            self.selected_indices = set(active_indices)

        if not force_same:
            unlearned = [
                i for i in active_indices
                if self.progress.get(self.words[i]["en"], {}).get("reps", 0) < goal
            ]
            if not unlearned:
                messagebox.showinfo(
                    "Вітаємо!",
                    "Усі обрані слова досягли цільової кількості повторень! Натисніть 'Скинути прогрес' або оберіть інші слова."
                )
                return

            self.circle_queue = [
                i for i in self.circle_queue
                if i in unlearned and self.progress[self.words[i]["en"]]["reps"] < goal
            ]
            while len(self.circle_queue) < min(circle_size, len(unlearned)):
                candidates = [i for i in unlearned if i not in self.circle_queue]
                if not candidates:
                    break
                self.circle_queue.append(random.choice(candidates))

            if self.var_spaced_rep.get() and len(self.circle_queue) > 1 and self.current_index is not None:
                choices = [i for i in self.circle_queue if i != self.current_index]
                weights = [1 + self.progress[self.words[i]["en"]].get("errors", 0) for i in choices]
                self.current_index = random.choices(choices, weights=weights, k=1)[0]
            else:
                self.current_index = random.choice(self.circle_queue)

            self.current_word = self.words[self.current_index]

        self.answered_current = False
        self.entry_answer.delete(0, tk.END)
        self.entry_answer.config(bg="#ffffff")
        self.lbl_feedback.config(text="")
        self.btn_action.config(text="Перевірити", bg="#bdc3c7", activebackground="#95a5a6")
        self.entry_answer.focus_set()

        reps = self.progress[self.current_word["en"]]["reps"]
        self.lbl_word_reps.config(text=f"Повторень: {reps} / {goal}")

        direction = self.var_direction.get()
        if direction == "Переклад ➔ EN":
            self.lbl_prompt.config(text=self.get_translation(self.current_word))
            self.lbl_transcription.config(text="")
        else:
            self.lbl_prompt.config(text=self.current_word["en"])
            self.lbl_transcription.config(text=self.current_word.get("transcription", ""))
            if self.var_auto_speak.get():
                self.speak_current()

        self._populate_options()
        self._render_examples(hide_en=(direction == "Переклад ➔ EN"))
        self.update_stats_label()

    def check_answer(self, clicked_option_idx=None):
        if not self.current_word or self.answered_current:
            return

        user_input = self.entry_answer.get().strip().lower()
        if not user_input:
            return

        direction = self.var_direction.get()
        goal = self.var_reps_goal.get()
        key = self.current_word["en"]

        if direction == "Переклад ➔ EN":
            correct_val = self.current_word["en"].strip().lower()
            is_correct = user_input == correct_val
            display_correct = f"{self.current_word['en']} {self.current_word.get('transcription', '')}".strip()
            target_option_text = self.current_word["en"].strip().lower()
        else:
            raw_trans = self.get_translation(self.current_word).lower()
            variants = [v.strip() for v in raw_trans.replace(";", ",").split(",") if v.strip()]
            is_correct = user_input in variants or user_input == raw_trans.strip()
            display_correct = self.get_translation(self.current_word)
            target_option_text = raw_trans.strip()

        self.answered_current = True
        self._render_examples(hide_en=False)

        for idx, opt_text in enumerate(self.current_options):
            btn = self.option_buttons[idx]
            if opt_text.strip().lower() == target_option_text:
                btn.config(bg="#2ecc71", fg="white")
            elif clicked_option_idx is not None and idx == clicked_option_idx and not is_correct:
                btn.config(bg="#e74c3c", fg="white")

        if is_correct:
            self.stats["correct"] += 1
            self.progress[key]["reps"] += 1
            self.entry_answer.config(bg="#d4efdf")
            self.btn_action.config(text="OK ➔", bg="#27ae60", activebackground="#219a52")
            self.lbl_feedback.config(text=f"Правильно! {display_correct}", fg="#27ae60")
        else:
            self.stats["errors"] += 1
            self.progress[key]["errors"] = self.progress[key].get("errors", 0) + 1
            if self.var_mode.get() == "Інтелектуальний" and self.progress[key]["reps"] > 0:
                self.progress[key]["reps"] -= 1
            self.entry_answer.config(bg="#fadbd8")
            self.btn_action.config(text="ERROR ➔", bg="#e74c3c", activebackground="#c0392b")
            self.lbl_feedback.config(text=f"Правильно: {display_correct}", fg="#c0392b")

        self._save_auto_progress()

        reps = self.progress[key]["reps"]
        self.lbl_word_reps.config(text=f"Повторень: {reps} / {goal}")
        self.update_stats_label()

        speech_items = []
        if direction == "Переклад ➔ EN" and self.var_auto_speak.get():
            speech_items.append(self.current_word["en"])
        if is_correct and self.var_auto_speak_ex.get() and self.current_example_sentences:
            speech_items.extend([s for s in self.current_example_sentences if s.strip()])

        should_advance = is_correct and self.var_auto_advance.get()

        if speech_items:
            def _on_speech_done():
                if should_advance and self.answered_current:
                    self._auto_advance_job = self.after(500, self.next_word)

            self.speak_sequence(speech_items, on_complete=_on_speech_done)
        elif should_advance:
            self._auto_advance_job = self.after(1400, self.next_word)

    def _mask_target_word(self, sentence, target_word):
        if not target_word:
            return sentence
        pattern = re.compile(r"\b" + re.escape(target_word.strip()) + r"\b", re.IGNORECASE)
        return pattern.sub("______", sentence)

    def _render_examples(self, hide_en=False):
        self.txt_examples.config(state="normal")
        self.txt_examples.delete("1.0", tk.END)
        self.current_example_sentences = []
        examples = self.current_word.get("examples", []) if self.current_word else []
        target_en = self.current_word.get("en", "") if self.current_word else ""

        if not examples:
            self.txt_examples.insert(tk.END, "Немає прикладів для цього слова.")
        else:
            for i, ex in enumerate(examples, 1):
                en_raw = ex if isinstance(ex, str) else ex.get("en", "")
                tr_raw = "" if isinstance(ex, str) else ex.get("tr", "")
                self.current_example_sentences.append(en_raw)
                en_txt = self._mask_target_word(en_raw, target_en) if hide_en else en_raw
                line = f"{i}. {en_txt}" + (f" — {tr_raw}" if tr_raw else "") + "\n"
                self.txt_examples.insert(tk.END, line)

        self.txt_examples.config(state="disabled")

    def _on_example_double_click(self, event=None):
        if not self.current_example_sentences:
            return
        index = self.txt_examples.index(f"@{event.x},{event.y}")
        line_num = int(index.split(".")[0]) - 1
        if 0 <= line_num < len(self.current_example_sentences):
            sentence = self.current_example_sentences[line_num]
            if sentence:
                self.speak(sentence)

    def _cache_key_path(self, text, voice_label, slow):
        raw_key = f"{voice_label}|{slow}|{text.strip().lower()}".encode("utf-8")
        digest = hashlib.md5(raw_key).hexdigest()
        return os.path.join(self.cache_dir, f"{digest}.mp3")

    def _is_cached(self, text):
        p1 = self._cache_key_path(text, self.var_tts.get(), False)
        return os.path.exists(p1) and os.path.getsize(p1) > 100

    def _play_mp3_file(self, filepath):
        if not HAS_PYGAME or not os.path.exists(filepath):
            return False
        try:
            pygame.mixer.music.load(filepath)
            pygame.mixer.music.play()
            return True
        except Exception:
            return False

    def _play_mp3_blocking(self, filepath, session_id):
        if session_id != self._speech_session_id:
            return False
        if not self._play_mp3_file(filepath):
            return False
        time.sleep(0.08)
        while HAS_PYGAME and pygame.mixer.music.get_busy():
            if session_id != self._speech_session_id:
                try:
                    pygame.mixer.music.stop()
                except Exception:
                    pass
                return False
            time.sleep(0.05)
        return True

    def _download_url(self, url, filepath):
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/122.0 Safari/537.36"
            },
        )
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = resp.read()
            if data and len(data) > 150:
                with open(filepath, "wb") as f:
                    f.write(data)
                return True
        return False

    def _synthesize_to_cache(self, text, voice_label, slow=False, speed_str="1.0x"):
        filepath = self._cache_key_path(text, voice_label, slow)
        if os.path.exists(filepath) and os.path.getsize(filepath) > 150:
            return filepath

        clean_word = text.strip().lower()
        is_single_word = len(clean_word.split()) == 1 and clean_word.isalpha()

        if voice_label.startswith("Edge Neural:") and HAS_EDGE_TTS:
            voice_map = {
                "Edge Neural: Jenny (US)": "en-US-JennyNeural",
                "Edge Neural: Guy (US)": "en-US-GuyNeural",
                "Edge Neural: Aria (US)": "en-US-AriaNeural",
                "Edge Neural: Andrew (US)": "en-US-AndrewNeural",
                "Edge Neural: Sonia (UK)": "en-GB-SoniaNeural",
                "Edge Neural: Ryan (UK)": "en-GB-RyanNeural",
                "Edge Neural: Natasha (AU)": "en-AU-NatashaNeural",
            }
            voice_id = voice_map.get(voice_label, "en-US-JennyNeural")
            rate = "-30%" if slow else ("-15%" if speed_str == "0.85x" else "+0%")

            async def _edge_save():
                communicate = edge_tts.Communicate(text, voice_id, rate=rate)
                chunks = bytearray()
                async for chunk in communicate.stream():
                    if chunk["type"] == "audio":
                        chunks.extend(chunk["data"])
                if len(chunks) > 150:
                    with open(filepath, "wb") as f:
                        f.write(chunks)

            try:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                loop.run_until_complete(_edge_save())
                loop.close()
                if os.path.exists(filepath) and os.path.getsize(filepath) > 150:
                    return filepath
            except Exception:
                pass

        if "Google Dictionary" in voice_label and is_single_word:
            url = f"https://ssl.gstatic.com/dictionary/static/sounds/oxford/{clean_word}--_us_1.mp3"
            try:
                if self._download_url(url, filepath):
                    return filepath
            except Exception:
                pass

        if "Cambridge Dictionary" in voice_label and is_single_word:
            region = "uk" if "UK" in voice_label else "us"
            first = clean_word[0]
            three = clean_word[:3].ljust(3, "_")
            five = clean_word[:5].ljust(5, "_")
            url = f"https://dictionary.cambridge.org/media/english/{region}_pron/{first}/{three}/{five}/{clean_word}.mp3"
            try:
                if self._download_url(url, filepath):
                    return filepath
            except Exception:
                pass

        if "Youdao Dictionary" in voice_label:
            t_type = "1" if "UK" in voice_label else "2"
            q = urllib.parse.quote(text)
            url = f"https://dict.youdao.com/dictvoice?audio={q}&type={t_type}"
            try:
                if self._download_url(url, filepath):
                    return filepath
            except Exception:
                pass

        if voice_label.startswith("StreamElements:"):
            se_voice = voice_label.split(":")[1].strip().split()[0]
            q = urllib.parse.quote(text)
            url = f"https://api.streamelements.com/kappa/v2/speech?voice={se_voice}&text={q}"
            try:
                if self._download_url(url, filepath):
                    return filepath
            except Exception:
                pass

        tld = "co.uk" if "UK" in voice_label else ("com.au" if "AU" in voice_label else "com")
        if HAS_GTTS:
            try:
                tts = gTTS(text=text, lang="en", tld=tld, slow=slow)
                tts.save(filepath)
                if os.path.exists(filepath) and os.path.getsize(filepath) > 150:
                    return filepath
            except Exception:
                pass

        try:
            q = urllib.parse.quote(text)
            url = f"https://translate.google.com/translate_tts?ie=UTF-8&client=tw-ob&tl=en&q={q}"
            if self._download_url(url, filepath):
                return filepath
        except Exception:
            pass

        return None

    def speak_current(self, slow=False):
        if self.current_word:
            self.speak(self.current_word["en"], slow=slow)

    def speak_all_examples(self):
        if not self.current_example_sentences:
            return
        self.speak_sequence([s for s in self.current_example_sentences if s.strip()])

    def speak(self, text, slow=False):
        if not text:
            return
        self.speak_sequence([text], slow=slow)

    def speak_sequence(self, items, slow=False, on_complete=None):
        clean_items = [t.strip() for t in items if t and t.strip()]
        if not clean_items:
            if on_complete:
                self.after(0, on_complete)
            return

        self._speech_session_id += 1
        session_id = self._speech_session_id
        voice_label = self.var_tts.get()
        speed_str = self.var_speed.get()
        is_slow = slow or (speed_str == "0.65x")

        def _worker():
            for idx, text in enumerate(clean_items):
                if session_id != self._speech_session_id:
                    return

                played = False
                if voice_label != "Офлайн (Системний)":
                    mp3_path = self._synthesize_to_cache(text, voice_label, slow=is_slow, speed_str=speed_str)
                    if session_id != self._speech_session_id:
                        return
                    if mp3_path:
                        played = self._play_mp3_blocking(mp3_path, session_id)

                if not played and session_id == self._speech_session_id and HAS_OFFLINE_TTS:
                    try:
                        engine = pyttsx3.init()
                        rate = engine.getProperty("rate")
                        mult = 0.65 if is_slow else (0.85 if speed_str == "0.85x" else 1.0)
                        engine.setProperty("rate", int(rate * mult))
                        engine.say(text)
                        engine.runAndWait()
                    except Exception:
                        pass

                if idx < len(clean_items) - 1:
                    for _ in range(7):
                        if session_id != self._speech_session_id:
                            return
                        time.sleep(0.05)

            if session_id == self._speech_session_id and on_complete:
                self.after(0, on_complete)

        threading.Thread(target=_worker, daemon=True).start()

    def batch_download_audio(self):
        indices = sorted(self.selected_indices) if self.selected_indices else list(range(len(self.words)))
        if not indices:
            return
        voice_label = self.var_tts.get()
        if voice_label == "Офлайн (Системний)":
            messagebox.showinfo("Інфо", "Оберіть онлайн-голос (Edge Neural або Google), щоб завантажити MP3 у кеш.")
            return

        def _dl_worker():
            downloaded = 0
            for idx in indices:
                w = self.words[idx]["en"]
                if not self._is_cached(w):
                    res = self._synthesize_to_cache(w, voice_label, slow=False)
                    if res:
                        downloaded += 1
            self.after(
                0,
                lambda: messagebox.showinfo(
                    "Готово",
                    f"Завантажено нових MP3-файлів: {downloaded}. Усі файли збережено у папці tts_cache/."
                ),
            )

        threading.Thread(target=_dl_worker, daemon=True).start()

    def clear_cache(self):
        if not messagebox.askyesno("Очищення кешу", "Видалити всі завантажені MP3-файли з папки tts_cache/?"):
            return
        removed = 0
        for fname in os.listdir(self.cache_dir):
            if fname.endswith(".mp3"):
                try:
                    os.remove(os.path.join(self.cache_dir, fname))
                    removed += 1
                except Exception:
                    pass
        messagebox.showinfo("Кеш очищено", f"Видалено файлів: {removed}")

    def toggle_settings(self):
        if self.settings_frame.winfo_ismapped():
            self.settings_frame.pack_forget()
        else:
            self.settings_frame.pack(fill="x", padx=15, pady=5, after=self.children["!frame"])

    def update_options_visibility(self):
        if self.var_show_options.get():
            self.options_frame.pack(fill="x", padx=20, pady=(10, 6), before=self.entry_answer.master)
        else:
            self.options_frame.pack_forget()

    def update_examples_visibility(self):
        if self.var_show_examples.get():
            self.examples_container.pack(fill="both", expand=True, pady=(8, 0))
        else:
            self.examples_container.pack_forget()

    def toggle_examples_text(self):
        self.examples_visible = not self.examples_visible
        if self.examples_visible:
            self.txt_examples.pack(fill="both", expand=True, pady=4)
            self.btn_toggle_ex.config(text="🙈 Сховати")
        else:
            self.txt_examples.pack_forget()
            self.btn_toggle_ex.config(text="👁 Показати")

    def update_stats_label(self):
        goal = self.var_reps_goal.get()
        active = [self.words[i] for i in self.selected_indices if 0 <= i < len(self.words)] or self.words
        learned = sum(1 for w in active if self.progress.get(w["en"], {}).get("reps", 0) >= goal)
        total = len(active)
        self.lbl_stats.config(
            text=f"Вивчено: {learned} / {total}   Правильно: {self.stats['correct']} | Помилок: {self.stats['errors']}"
        )
        self.lbl_active_count.config(text=f"Обрано слів: {total} з {len(self.words)}")

    def reset_progress(self):
        if messagebox.askyesno("Скидання", "Ви впевнені, що хочете скинути весь прогрес?"):
            self.stats = {"correct": 0, "errors": 0}
            for k in self.progress:
                self.progress[k] = {"reps": 0, "errors": 0}
            self.circle_queue.clear()
            self._save_auto_progress()
            self.next_word()

    def export_progress(self):
        filepath = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json")],
            initialfile="lrn_progress.json",
        )
        if filepath:
            data = {
                "stats": self.stats,
                "progress": self.progress,
                "selected_words": [self.words[i]["en"] for i in self.selected_indices if 0 <= i < len(self.words)],
                "selections_by_vocab": self.saved_selections_by_vocab,
            }
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            messagebox.showinfo("Експорт", "Прогрес успішно збережено!")

    def import_progress(self):
        filepath = filedialog.askopenfilename(filetypes=[("JSON files", "*.json")])
        if filepath:
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self.stats = data.get("stats", self.stats)
                self.progress.update(data.get("progress", {}))
                if isinstance(data.get("selections_by_vocab"), dict):
                    self.saved_selections_by_vocab.update(data["selections_by_vocab"])
                saved_words = set(data.get("selected_words", []))
                if saved_words:
                    matched = {i for i, w in enumerate(self.words) if w["en"] in saved_words}
                    if matched:
                        self.selected_indices = matched
                self.circle_queue.clear()
                self._save_auto_progress()
                self.update_stats_label()
                self.next_word()
                messagebox.showinfo("Імпорт", "Прогрес успішно відновлено!")
            except Exception as e:
                messagebox.showerror("Помилка імпорту", str(e))


if __name__ == "__main__":
    app = LrnApp()
    app.mainloop()
