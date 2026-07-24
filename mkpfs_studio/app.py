"""Lightweight Tk/ttk desktop interface for PFS-M-MEDIA TOOLS."""

from __future__ import annotations

from copy import copy
import os
import queue
import shutil
import subprocess
import sys
import time
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Any, Callable

from . import __version__
from .commands import CommandError, build_analyze, build_extract, build_pack, build_verify
from .i18n import LANGUAGE_NAMES, language_code_from_name, normalize_language, translate
from .models import Job, JobStatus
from .runner import JobRunner
from .storage import app_data_dir, load_history, load_settings, save_history, save_settings
from .workflow import PRESETS, apply_preset, detect_source, suggested_output, unique_output_path


APP_NAME = "PFS-M-MEDIA TOOLS"
APP_EXE_NAME = "PFS-M-MEDIA-TOOLS.exe"


class PFSStudioApp(tk.Tk):
    """Main desktop window."""

    def __init__(self) -> None:
        super().__init__()
        self.title(f"{APP_NAME} {__version__}")
        self._set_window_icon()
        self.geometry("1280x820")
        self.minsize(1024, 700)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self.settings = load_settings()
        self.language = normalize_language(str(self.settings.get("language", "en")))
        self.settings["language"] = self.language
        self.current_page = str(self.settings.get("last_page", "create"))
        if self.current_page not in {"home", "create", "extract", "verify", "queue", "settings", "analyze"}:
            self.current_page = "create"
        self.advanced_visible = False
        self.jobs: dict[str, Job] = {}
        self.logs: dict[str, list[str]] = {}
        self._completion_shown: set[str] = set()
        self._last_suggested_output = ""
        self._events: queue.SimpleQueue[tuple[str, Any]] = queue.SimpleQueue()
        self.runner = JobRunner(
            on_update=lambda job: self._events.put(("update", copy(job))),
            on_log=lambda job, line: self._events.put(("log", (job, line))),
        )

        self._configure_style()
        self._build_ui()
        self._restore_history()
        self._show_page(self.current_page)
        self.after(100, self._drain_events)
    def _set_window_icon(self) -> None:
        try:
            if getattr(sys, "frozen", False):
                icon_path = Path(sys._MEIPASS) / "mkpfs_studio" / "assets" / "icon.png"
            else:
                icon_path = Path(__file__).resolve().parent / "assets" / "icon.png"
            self._window_icon = tk.PhotoImage(file=str(icon_path))
            self.iconphoto(True, self._window_icon)
        except (OSError, tk.TclError):
            self._window_icon = None

    def _(self, key: str, **values: Any) -> str:
        return translate(key, self.language, **values)

    def _image_types(self) -> list[tuple[str, str]]:
        return [
            (self._("common.image_files"), "*.ffpfs *.ffpfsc *.pfs *.dat *.exfat *.bin *.ffpkg"),
            (self._("common.all_files"), "*.*"),
        ]

    def _pack_mode_labels(self) -> dict[str, str]:
        return {
            "folder": self._("create.mode.folder"),
            "file": self._("create.mode.file"),
            "exfat": self._("create.mode.exfat"),
            "raw": self._("create.mode.raw"),
        }

    def _preset_labels(self) -> dict[str, str]:
        return {key: self._(f"preset.{key}") for key in PRESETS}

    def _preset_key(self) -> str:
        current = self.pack_preset.get() if hasattr(self, "pack_preset") else ""
        return next((key for key, label in self._preset_labels().items() if label == current), "balanced")

    def _job_status_text(self, status: JobStatus) -> str:
        return self._(f"status.{status.value}")

    # ---------- visual shell ----------
    def _configure_style(self) -> None:
        # Flat colors and native ttk widgets keep the interface responsive even
        # on older Windows PCs. No transparency, animation, or heavy effects.
        self.configure(background="#0b1220")
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(".", font=("Segoe UI", 10), borderwidth=0)
        style.configure("TFrame", background="#0b1220")
        style.configure("Top.TFrame", background="#0a101b")
        style.configure("Sidebar.TFrame", background="#0d1726")
        style.configure("Page.TFrame", background="#0f1928")
        style.configure("Card.TFrame", background="#131f30", relief="flat")
        style.configure("TLabel", background="#0b1220", foreground="#e7edf6")
        style.configure("Top.TLabel", background="#0a101b", foreground="#f4f7fb")
        style.configure("Sidebar.TLabel", background="#0d1726", foreground="#c7d1df")
        style.configure("Page.TLabel", background="#0f1928", foreground="#e7edf6")
        style.configure("Card.TLabel", background="#131f30", foreground="#e7edf6")
        style.configure("Title.TLabel", background="#0f1928", foreground="#f7f9fc", font=("Segoe UI Semibold", 20))
        style.configure("Brand.TLabel", background="#0a101b", foreground="#f7f9fc", font=("Segoe UI Semibold", 16))
        style.configure("Sub.TLabel", background="#0f1928", foreground="#9aa8bb")
        style.configure("CardSub.TLabel", background="#131f30", foreground="#9aa8bb")
        style.configure("Section.TLabel", background="#131f30", foreground="#f4f7fb", font=("Segoe UI Semibold", 11))
        style.configure("TLabelframe", background="#0f1928", foreground="#dce5f2", bordercolor="#2a384b", relief="solid")
        style.configure("TLabelframe.Label", background="#0f1928", foreground="#dce5f2", font=("Segoe UI Semibold", 10))
        style.configure("TButton", padding=(12, 7), background="#172437", foreground="#e7edf6", bordercolor="#34445a")
        style.map("TButton", background=[("active", "#203047"), ("disabled", "#101925")])
        style.configure("Accent.TButton", padding=(18, 9), background="#1677e8", foreground="white", bordercolor="#1677e8", font=("Segoe UI Semibold", 10))
        style.map("Accent.TButton", background=[("active", "#0f67cb"), ("disabled", "#27435e")])
        style.configure("Danger.TButton", background="#8f2d2d", foreground="white", bordercolor="#8f2d2d")
        style.map("Danger.TButton", background=[("active", "#742323")])
        style.configure("Nav.TButton", anchor="w", padding=(22, 12), background="#0d1726", foreground="#c7d1df", borderwidth=0)
        style.map("Nav.TButton", background=[("active", "#14243a")], foreground=[("active", "#ffffff")])
        style.configure("NavActive.TButton", anchor="w", padding=(22, 12), background="#17365d", foreground="#ffffff", borderwidth=0)
        style.map("NavActive.TButton", background=[("active", "#1b477d")])
        style.configure("Drop.TButton", padding=(18, 14), background="#131f30", foreground="#dce5f2", bordercolor="#41516a", font=("Segoe UI Semibold", 11))
        style.map("Drop.TButton", background=[("active", "#18283d")])
        style.configure("Treeview", background="#101a29", fieldbackground="#101a29", foreground="#dfe7f2", rowheight=27, bordercolor="#2a384b")
        style.configure("Treeview.Heading", background="#172437", foreground="#f2f5f9", font=("Segoe UI Semibold", 9))
        style.map("Treeview", background=[("selected", "#245b9b")])
        style.configure("TEntry", fieldbackground="#0b1422", foreground="#f2f5f9", insertcolor="#f2f5f9", bordercolor="#34445a", padding=7)
        style.configure("TCombobox", fieldbackground="#0b1422", foreground="#f2f5f9", arrowcolor="#dce5f2", bordercolor="#34445a", padding=6)
        style.map("TCombobox", fieldbackground=[("readonly", "#0b1422")], selectbackground=[("readonly", "#0b1422")], selectforeground=[("readonly", "#f2f5f9")])
        style.configure("TSpinbox", fieldbackground="#0b1422", foreground="#f2f5f9", arrowcolor="#dce5f2", bordercolor="#34445a")
        style.configure("Horizontal.TProgressbar", troughcolor="#172437", background="#1677e8", bordercolor="#172437")
    def _build_ui(self) -> None:
        self.rowconfigure(1, weight=1)
        self.columnconfigure(0, weight=1)

        top = ttk.Frame(self, style="Top.TFrame", padding=(18, 10))
        top.grid(row=0, column=0, sticky="ew")
        top.columnconfigure(1, weight=1)
        self._load_brand_logo()
        ttk.Label(top, image=self._brand_logo, style="Top.TLabel").grid(row=0, column=0, rowspan=2, padx=(0, 12))
        ttk.Label(top, text=APP_NAME, style="Brand.TLabel").grid(row=0, column=1, sticky="w")
        ttk.Label(top, text=self._("app.subtitle"), style="Top.TLabel", foreground="#8fa2b8").grid(row=1, column=1, sticky="w")

        self.top_language = tk.StringVar(value=LANGUAGE_NAMES.get(self.language, LANGUAGE_NAMES["en"]))
        language_box = ttk.Combobox(
            top,
            textvariable=self.top_language,
            state="readonly",
            values=tuple(LANGUAGE_NAMES.values()),
            width=25,
        )
        language_box.grid(row=0, column=2, rowspan=2, padx=(12, 8), sticky="e")
        language_box.bind("<<ComboboxSelected>>", self._top_language_changed)
        ttk.Button(top, text=self._("common.help"), command=self._show_help).grid(row=0, column=3, rowspan=2, padx=4)
        ttk.Button(top, text=self._("tab.settings"), command=lambda: self._show_page("settings")).grid(row=0, column=4, rowspan=2, padx=(4, 0))

        shell = ttk.Frame(self)
        shell.grid(row=1, column=0, sticky="nsew")
        shell.rowconfigure(0, weight=1)
        shell.columnconfigure(1, weight=1)

        sidebar = ttk.Frame(shell, style="Sidebar.TFrame", padding=(0, 14))
        sidebar.grid(row=0, column=0, sticky="nsw")
        sidebar.configure(width=205)
        sidebar.grid_propagate(False)
        self.nav_buttons: dict[str, ttk.Button] = {}
        nav_items = [
            ("home", self._("nav.home")),
            ("create", self._("tab.create")),
            ("extract", self._("tab.extract")),
            ("verify", self._("tab.verify")),
            ("queue", self._("nav.queue")),
            ("settings", self._("tab.settings")),
        ]
        for row, (key, label) in enumerate(nav_items):
            button = ttk.Button(sidebar, text=label, style="Nav.TButton", command=lambda item=key: self._show_page(item))
            button.grid(row=row, column=0, sticky="ew", pady=1)
            self.nav_buttons[key] = button
        sidebar.columnconfigure(0, weight=1)

        self.page_host = ttk.Frame(shell, style="Page.TFrame")
        self.page_host.grid(row=0, column=1, sticky="nsew")
        self.page_host.rowconfigure(0, weight=1)
        self.page_host.columnconfigure(0, weight=1)

        self.pages: dict[str, ttk.Frame] = {}
        for name in ("home", "create", "extract", "verify", "queue", "settings", "analyze"):
            page = ttk.Frame(self.page_host, style="Page.TFrame", padding=(26, 22))
            page.grid(row=0, column=0, sticky="nsew")
            self.pages[name] = page

        self.home_tab = self.pages["home"]
        self.pack_tab = self.pages["create"]
        self.extract_tab = self.pages["extract"]
        self.verify_tab = self.pages["verify"]
        self.queue_tab = self.pages["queue"]
        self.settings_tab = self.pages["settings"]
        self.analyze_tab = self.pages["analyze"]

        self._build_home_page()
        self._build_pack_tab()
        self._build_extract_tab()
        self._build_verify_tab()
        self._build_queue_tab()
        self._build_settings_tab()
        self._build_analyze_tab()

        status = ttk.Frame(self, style="Top.TFrame", padding=(18, 7))
        status.grid(row=2, column=0, sticky="ew")
        status.columnconfigure(1, weight=1)
        ttk.Label(status, text="●", style="Top.TLabel", foreground="#39c873").grid(row=0, column=0, padx=(0, 7))
        self.status_var = tk.StringVar(value=self._("status.ready"))
        ttk.Label(status, textvariable=self.status_var, style="Top.TLabel").grid(row=0, column=1, sticky="w")
        self.main_progress = ttk.Progressbar(status, length=230, mode="determinate", value=0)
        self.main_progress.grid(row=0, column=2, sticky="e")

    def _load_brand_logo(self) -> None:
        try:
            if getattr(sys, "frozen", False):
                logo_path = Path(sys._MEIPASS) / "mkpfs_studio" / "assets" / "logo.png"
            else:
                logo_path = Path(__file__).resolve().parent / "assets" / "logo.png"
            image = tk.PhotoImage(file=str(logo_path))
            self._brand_logo = image.subsample(2, 2) if image.width() >= 90 else image
        except (OSError, tk.TclError):
            self._brand_logo = tk.PhotoImage(width=1, height=1)

    def _top_language_changed(self, _event: object | None = None) -> None:
        language = language_code_from_name(self.top_language.get())
        if language != self.language:
            self.settings["language"] = language
            save_settings(self.settings)
            self._switch_language(language)

    def _show_page(self, name: str) -> None:
        if name not in self.pages:
            name = "create"
        self.current_page = name
        self.pages[name].tkraise()
        active = name if name in self.nav_buttons else "home"
        for key, button in self.nav_buttons.items():
            button.configure(style="NavActive.TButton" if key == active else "Nav.TButton")
        if name == "queue":
            self._show_selected_log()
        if name in {"home", "create"}:
            self._refresh_recent_jobs()
            self._refresh_mini_log()

    def _show_help(self) -> None:
        messagebox.showinfo(
            self._("dialog.help_title"),
            self._("dialog.help_text", app=APP_NAME),
            parent=self,
        )

    def _build_home_page(self) -> None:
        self._section_title(self.home_tab, self._("home.title"), self._("home.subtitle"))
        cards = ttk.Frame(self.home_tab, style="Page.TFrame")
        cards.pack(fill="x")
        actions = [
            (self._("home.create"), self._("create.subtitle"), "create"),
            (self._("home.extract"), self._("extract.subtitle"), "extract"),
            (self._("home.verify"), self._("verify.subtitle"), "verify"),
            (self._("home.inspect"), self._("analyze.subtitle"), "analyze"),
        ]
        for column, (title, subtitle, page) in enumerate(actions):
            card = ttk.Frame(cards, style="Card.TFrame", padding=16)
            card.grid(row=0, column=column, sticky="nsew", padx=(0 if column == 0 else 6, 0 if column == 3 else 6))
            ttk.Label(card, text=title, style="Section.TLabel").pack(anchor="w")
            ttk.Label(card, text=subtitle, style="CardSub.TLabel", wraplength=210, justify="left").pack(anchor="w", pady=(6, 14))
            ttk.Button(card, text=self._("common.open"), command=lambda target=page: self._show_page(target)).pack(anchor="w")
            cards.columnconfigure(column, weight=1)

        guide = ttk.Frame(self.home_tab, style="Card.TFrame", padding=18)
        guide.pack(fill="x", pady=(18, 0))
        ttk.Label(guide, text=self._("home.guide_title"), style="Section.TLabel").pack(anchor="w")
        ttk.Label(guide, text=self._("home.guide_text"), style="CardSub.TLabel", justify="left", wraplength=900).pack(anchor="w", pady=(7, 0))

        recent = ttk.Frame(self.home_tab, style="Card.TFrame", padding=14)
        recent.pack(fill="both", expand=True, pady=(18, 0))
        ttk.Label(recent, text=self._("common.recent_jobs"), style="Section.TLabel").pack(anchor="w", pady=(0, 8))
        self.home_recent_tree = ttk.Treeview(recent, columns=("operation", "status", "time"), show="headings", height=7)
        for column, label, width in (
            ("operation", self._("queue.operation"), 420),
            ("status", self._("queue.status"), 130),
            ("time", self._("queue.time"), 120),
        ):
            self.home_recent_tree.heading(column, text=label)
            self.home_recent_tree.column(column, width=width, anchor="w")
        self.home_recent_tree.pack(fill="both", expand=True)

    def _pack_format_text(self) -> str:
        mode, raw = self._pack_mode_value()
        if mode == "exfat":
            return ".exfat"
        if raw:
            return ".ffpfs"
        return ".ffpfsc"

    def _update_create_summary(self, *_args: object) -> None:
        if not hasattr(self, "summary_format_var"):
            return
        self.summary_operation_var.set(self._("home.create"))
        self.summary_format_var.set(self._pack_format_text())
        self.summary_destination_var.set(self.pack_output.get().strip() or self._("common.not_selected"))
        current = self.runner.current
        self.summary_status_var.set(self._job_status_text(current.status) if current else self._("status.ready"))

    def _refresh_recent_jobs(self) -> None:
        recent = sorted(self.jobs.values(), key=lambda item: item.created_at, reverse=True)[:7]
        for tree_name in ("home_recent_tree", "create_recent_tree"):
            tree = getattr(self, tree_name, None)
            if tree is None:
                continue
            for item in tree.get_children():
                tree.delete(item)
            for job in recent[: (7 if tree_name == "home_recent_tree" else 3)]:
                when = time.strftime("%Y-%m-%d %H:%M", time.localtime(job.created_at))
                tree.insert("", "end", iid=f"{tree_name}-{job.id}", values=(job.title, self._job_status_text(job.status), when))

    def _refresh_mini_log(self) -> None:
        widget = getattr(self, "mini_log_text", None)
        if widget is None:
            return
        current = self.runner.current
        if current:
            lines = self.logs.get(current.id, [])[-5:]
        else:
            latest = max(self.jobs.values(), key=lambda item: item.created_at, default=None)
            lines = self.logs.get(latest.id, [])[-5:] if latest else []
        if not lines:
            lines = [self._("status.ready")]
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        widget.insert("end", "\n".join(lines))
        widget.configure(state="disabled")

    def _toggle_advanced(self) -> None:
        self.advanced_visible = not self.advanced_visible
        if self.advanced_visible:
            self.pack_advanced_frame.pack(fill="x", pady=(8, 0), before=self.pack_action_frame)
            self.pack_advanced_button.configure(text=f"▾ {self._('common.advanced_options')}")
            if hasattr(self, "pack_bottom_frame"):
                self.pack_bottom_frame.grid_remove()
        else:
            self.pack_advanced_frame.pack_forget()
            self.pack_advanced_button.configure(text=f"› {self._('common.advanced_options')}")
            if hasattr(self, "pack_bottom_frame"):
                self.pack_bottom_frame.grid()
    def _section_title(self, parent: ttk.Frame, title: str, subtitle: str) -> None:
        ttk.Label(parent, text=title, style="Title.TLabel").pack(anchor="w")
        ttk.Label(parent, text=subtitle, style="Sub.TLabel").pack(anchor="w", pady=(2, 14))

    def _path_row(
        self,
        parent: ttk.Frame | ttk.LabelFrame,
        label: str,
        variable: tk.StringVar,
        command: Callable[[], None],
        row: int,
    ) -> None:
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", padx=(0, 10), pady=6)
        ttk.Entry(parent, textvariable=variable).grid(row=row, column=1, sticky="ew", pady=6)
        ttk.Button(parent, text=self._("common.browse"), command=command).grid(row=row, column=2, padx=(8, 0), pady=6)
        parent.columnconfigure(1, weight=1)

    # ---------- create ----------
    def _build_pack_tab(self) -> None:
        self.pack_tab.columnconfigure(0, weight=3)
        self.pack_tab.columnconfigure(1, weight=1)
        self.pack_tab.rowconfigure(1, weight=1)
        header = ttk.Frame(self.pack_tab, style="Page.TFrame")
        header.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 14))
        ttk.Label(header, text=self._("create.title"), style="Title.TLabel").pack(anchor="w")
        ttk.Label(header, text=self._("create.steps"), style="Sub.TLabel").pack(anchor="w", pady=(3, 0))

        left = ttk.Frame(self.pack_tab, style="Page.TFrame")
        left.grid(row=1, column=0, sticky="nsew", padx=(0, 16))
        right = ttk.Frame(self.pack_tab, style="Card.TFrame", padding=18)
        right.grid(row=1, column=1, sticky="nsew")

        self.pack_mode = tk.StringVar(value=self._pack_mode_labels()["folder"])
        self.pack_source = tk.StringVar()
        self.pack_output = tk.StringVar()

        chooser = ttk.Frame(left, style="Card.TFrame", padding=14)
        chooser.pack(fill="x")
        ttk.Label(chooser, text=self._("common.choose_source"), style="Section.TLabel").pack(anchor="w")
        ttk.Label(chooser, text=self._("create.choose_source_note"), style="CardSub.TLabel").pack(anchor="w", pady=(4, 10))
        source_buttons = ttk.Frame(chooser, style="Card.TFrame")
        source_buttons.pack(fill="x")
        ttk.Button(source_buttons, text=self._("create.browse_file"), style="Drop.TButton", command=lambda: self._browse_pack_source_kind("file")).pack(side="left", fill="x", expand=True, padx=(0, 5))
        ttk.Button(source_buttons, text=self._("create.browse_folder"), style="Drop.TButton", command=lambda: self._browse_pack_source_kind("folder")).pack(side="left", fill="x", expand=True, padx=(5, 0))
        self.smart_detection_var = tk.StringVar(value=self._("smart.waiting"))
        ttk.Label(chooser, textvariable=self.smart_detection_var, style="CardSub.TLabel").pack(anchor="w", pady=(9, 0))

        form = ttk.Frame(left, style="Card.TFrame", padding=12)
        form.pack(fill="x", pady=(12, 0))
        self._path_row(form, self._("common.source"), self.pack_source, self._browse_pack_source, 0)
        self._path_row(form, self._("common.destination"), self.pack_output, self._browse_pack_output, 1)
        ttk.Label(form, text=self._("create.package_type"), style="Card.TLabel").grid(row=2, column=0, sticky="w", padx=(0, 10), pady=7)
        mode = ttk.Combobox(form, textvariable=self.pack_mode, state="readonly", values=tuple(self._pack_mode_labels().values()))
        mode.grid(row=2, column=1, columnspan=2, sticky="ew", pady=7)
        mode.bind("<<ComboboxSelected>>", lambda _event: self._pack_mode_changed())
        form.columnconfigure(1, weight=1)

        self.pack_advanced_button = ttk.Button(left, text=f"› {self._('common.advanced_options')}", command=self._toggle_advanced)
        self.pack_advanced_button.pack(fill="x", pady=(10, 0))

        default_preset = str(self.settings.get("default_preset", "ps5_recommended"))
        self.pack_preset = tk.StringVar(value=self._preset_labels().get(default_preset, self._preset_labels()["ps5_recommended"]))
        self.pack_version = tk.StringVar(value=str(self.settings["default_version"]))
        self.pack_block = tk.StringVar(value=str(self.settings["default_block_size"]))
        self.pack_level = tk.IntVar(value=int(self.settings["default_compression_level"]))
        self.pack_cpu = tk.IntVar(value=int(self.settings["default_cpu_count"]))
        self.pack_inode = tk.IntVar(value=32)
        self.pack_cluster = tk.StringVar(value="auto")
        self.pack_threshold = tk.IntVar(value=0)
        self.pack_ratio = tk.IntVar(value=100)
        self.pack_min_size = tk.IntVar(value=0)
        self.pack_compress = tk.BooleanVar(value=True)
        self.pack_verify = tk.BooleanVar(value=bool(self.settings["verify_after_pack"]))
        self.pack_require = tk.BooleanVar(value=False)
        self.pack_case = tk.BooleanVar(value=False)
        self.pack_signed = tk.BooleanVar(value=False)
        self.pack_encrypted = tk.BooleanVar(value=False)
        self.pack_verbose = tk.BooleanVar(value=False)
        self.pack_overwrite = tk.BooleanVar(value=False)
        self.pack_ampr = tk.BooleanVar(value=True)
        self.pack_sha256 = tk.BooleanVar(value=bool(self.settings.get("generate_sha256", False)))
        self.pack_key = tk.StringVar()

        self.pack_advanced_frame = ttk.Frame(left, style="Card.TFrame", padding=16)
        options = ttk.LabelFrame(self.pack_advanced_frame, text=self._("create.profile_section"), padding=12)
        options.pack(fill="x")
        for col in range(6):
            options.columnconfigure(col, weight=1 if col in (1, 3, 5) else 0)
        ttk.Label(options, text=self._("create.profile")).grid(row=0, column=0, sticky="w", padx=(0, 8), pady=6)
        preset_box = ttk.Combobox(options, textvariable=self.pack_preset, state="readonly", values=tuple(self._preset_labels().values()), width=18)
        preset_box.grid(row=0, column=1, sticky="ew", padx=(0, 18), pady=6)
        preset_box.bind("<<ComboboxSelected>>", lambda _event: self._apply_pack_preset())
        self._combo_field(options, self._("create.version"), self.pack_version, ("PS5", "PS4"), 0, 2)
        self._combo_field(options, self._("create.pfs_block"), self.pack_block, ("auto", "auto-fit", "16384", "32768", "65536"), 0, 4)
        self._spin_field(options, self._("create.compression"), self.pack_level, 0, 9, 1, 0)
        self._spin_field(options, self._("create.cpu"), self.pack_cpu, 0, max(1, os.cpu_count() or 1), 1, 2)
        self._combo_field(options, self._("create.inode"), self.pack_inode, (32, 64), 1, 4)
        self._combo_field(options, self._("create.exfat_cluster"), self.pack_cluster, ("auto", "32768", "65536", "131072"), 2, 0)
        self._spin_field(options, self._("create.min_gain"), self.pack_threshold, 0, 100, 2, 2)
        self._spin_field(options, self._("create.max_ratio"), self.pack_ratio, 0, 100, 2, 4)
        self._spin_field(options, self._("create.min_compress"), self.pack_min_size, 0, 2**31 - 1, 3, 0)

        flags = ttk.LabelFrame(self.pack_advanced_frame, text=self._("common.options"), padding=12)
        flags.pack(fill="x", pady=(10, 0))
        checks = [
            (self._("create.pfsc_compression"), self.pack_compress),
            (self._("create.verify_after"), self.pack_verify),
            (self._("create.require_game_files"), self.pack_require),
            (self._("create.case_sensitive"), self.pack_case),
            (self._("create.signed"), self.pack_signed),
            (self._("create.encrypted"), self.pack_encrypted),
            (self._("create.verbose"), self.pack_verbose),
            (self._("create.overwrite_exfat"), self.pack_overwrite),
            (self._("create.ampr"), self.pack_ampr),
            (self._("create.sha256"), self.pack_sha256),
        ]
        for index, (label, variable) in enumerate(checks):
            ttk.Checkbutton(flags, text=label, variable=variable).grid(row=index // 3, column=index % 3, sticky="w", padx=(0, 18), pady=4)
        for column in range(3):
            flags.columnconfigure(column, weight=1)
        key_row = ttk.Frame(self.pack_advanced_frame, style="Card.TFrame")
        key_row.pack(fill="x", pady=(10, 0))
        ttk.Label(key_row, text=self._("create.key_optional"), style="Card.TLabel").pack(side="left")
        ttk.Entry(key_row, textvariable=self.pack_key, show="•").pack(side="left", fill="x", expand=True, padx=(12, 0))

        self.pack_action_frame = ttk.Frame(left, style="Page.TFrame")
        self.pack_action_frame.pack(fill="x", pady=(12, 0))
        ttk.Button(self.pack_action_frame, text=self._("common.start"), style="Accent.TButton", command=lambda: self._enqueue_pack(navigate=True)).pack(side="left")
        ttk.Button(self.pack_action_frame, text=self._("create.add_queue"), command=lambda: self._enqueue_pack(navigate=False)).pack(side="left", padx=(10, 0))

        ttk.Label(right, text=self._("common.summary"), style="Section.TLabel").pack(anchor="w", pady=(0, 12))
        self.summary_operation_var = tk.StringVar()
        self.summary_format_var = tk.StringVar()
        self.summary_destination_var = tk.StringVar()
        self.summary_status_var = tk.StringVar()
        for label_key, variable in (
            ("queue.operation", self.summary_operation_var),
            ("common.format", self.summary_format_var),
            ("common.destination", self.summary_destination_var),
            ("common.status", self.summary_status_var),
        ):
            row = ttk.Frame(right, style="Card.TFrame")
            row.pack(fill="x", pady=7)
            ttk.Label(row, text=self._(label_key), style="CardSub.TLabel").pack(side="left")
            ttk.Label(row, textvariable=variable, style="Card.TLabel", wraplength=230, justify="right").pack(side="right")

        bottom = ttk.Frame(self.pack_tab, style="Page.TFrame")
        self.pack_bottom_frame = bottom
        bottom.grid(row=2, column=0, columnspan=2, sticky="nsew", pady=(12, 0))
        bottom.columnconfigure(0, weight=3)
        bottom.columnconfigure(1, weight=2)
        recent = ttk.Frame(bottom, style="Card.TFrame", padding=12)
        recent.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        ttk.Label(recent, text=self._("common.recent_jobs"), style="Section.TLabel").pack(anchor="w", pady=(0, 6))
        self.create_recent_tree = ttk.Treeview(recent, columns=("operation", "status", "time"), show="headings", height=2)
        for column, label, width in (
            ("operation", self._("queue.operation"), 300),
            ("status", self._("queue.status"), 110),
            ("time", self._("queue.time"), 125),
        ):
            self.create_recent_tree.heading(column, text=label)
            self.create_recent_tree.column(column, width=width, anchor="w")
        self.create_recent_tree.pack(fill="both", expand=True)
        log = ttk.Frame(bottom, style="Card.TFrame", padding=12)
        log.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        ttk.Label(log, text=self._("common.log"), style="Section.TLabel").pack(anchor="w", pady=(0, 6))
        self.mini_log_text = tk.Text(log, height=3, background="#0b1422", foreground="#aebbd0", borderwidth=0, padx=8, pady=6, font=("Cascadia Mono", 8))
        self.mini_log_text.pack(fill="both", expand=True)
        self.mini_log_text.configure(state="disabled")

        self.pack_mode.trace_add("write", self._update_create_summary)
        self.pack_output.trace_add("write", self._update_create_summary)
        self._apply_pack_preset()
        self._update_create_summary()
    def _combo_field(self, parent: ttk.LabelFrame, text: str, variable: tk.Variable, values: tuple[Any, ...], row: int, col: int) -> None:
        ttk.Label(parent, text=text).grid(row=row, column=col, sticky="w", padx=(0, 8), pady=6)
        ttk.Combobox(parent, textvariable=variable, state="readonly", values=values, width=15).grid(
            row=row, column=col + 1, sticky="ew", padx=(0, 18), pady=6
        )

    def _spin_field(self, parent: ttk.LabelFrame, text: str, variable: tk.Variable, start: int, end: int, row: int, col: int) -> None:
        ttk.Label(parent, text=text).grid(row=row, column=col, sticky="w", padx=(0, 8), pady=6)
        ttk.Spinbox(parent, textvariable=variable, from_=start, to=end, width=15).grid(
            row=row, column=col + 1, sticky="ew", padx=(0, 18), pady=6
        )

    def _pack_mode_value(self) -> tuple[str, bool]:
        label = self.pack_mode.get()
        labels = self._pack_mode_labels()
        if label == labels["file"]:
            return "file", False
        if label == labels["exfat"]:
            return "exfat", False
        if label == labels["raw"]:
            return "folder", True
        return "folder", False

    def _pack_mode_changed(self) -> None:
        source = self.pack_source.get().strip()
        if source and (not self.pack_output.get().strip() or self.pack_output.get() == self._last_suggested_output):
            self._suggest_pack_output(Path(source))

    def _apply_pack_preset(self) -> None:
        preset = apply_preset(self._preset_key())
        self.pack_version.set(str(preset["version"]))
        self.pack_block.set(str(preset["block_size"]))
        self.pack_level.set(int(preset["compression_level"]))
        self.pack_cpu.set(int(preset["cpu_count"]))
        self.pack_compress.set(bool(preset["compress"]))
        self.pack_verify.set(bool(preset["verify"]))

    def _browse_pack_source_kind(self, kind: str) -> None:
        if kind == "file":
            value = filedialog.askopenfilename(title=self._("create.select_source_file"), filetypes=[(self._("common.all_files"), "*.*")])
        else:
            value = filedialog.askdirectory(title=self._("create.select_source_folder"))
        if not value:
            return
        self._apply_source_detection(Path(value))

    def _browse_pack_source(self) -> None:
        mode, _raw = self._pack_mode_value()
        self._browse_pack_source_kind("file" if mode == "file" else "folder")

    def _apply_source_detection(self, source: Path) -> None:
        detection = detect_source(source)
        labels = self._pack_mode_labels()
        if detection.pack_mode == "file":
            self.pack_mode.set(labels["file"])
        elif self.pack_mode.get() not in {labels["exfat"], labels["raw"]}:
            self.pack_mode.set(labels["folder"])
        self.pack_source.set(str(source))
        self.smart_detection_var.set(self._(detection.description_key))
        current_output = self.pack_output.get().strip()
        if not current_output or current_output == self._last_suggested_output:
            self._suggest_pack_output(source)

    def _suggest_pack_output(self, source: Path) -> None:
        mode, raw = self._pack_mode_value()
        value = str(suggested_output(source, mode, raw))
        self._last_suggested_output = value
        self.pack_output.set(value)

    def _browse_pack_output(self) -> None:
        mode, raw = self._pack_mode_value()
        extension = ".exfat" if mode == "exfat" else (".ffpfs" if raw else ".ffpfsc")
        value = filedialog.asksaveasfilename(
            title=self._("create.image_destination"),
            initialfile=Path(self.pack_output.get()).name if self.pack_output.get() else f"image{extension}",
            defaultextension=extension,
            filetypes=[(self._("common.image_type"), f"*{extension}"), (self._("common.all_files"), "*.*")],
        )
        if value:
            self.pack_output.set(value)

    def _prepare_pack_output(self) -> bool:
        text = self.pack_output.get().strip()
        if not text:
            return True
        output = Path(text)
        if not output.exists():
            return True
        choice = messagebox.askyesnocancel(
            self._("output.exists_title"),
            self._("output.exists_message", path=output),
            parent=self,
        )
        if choice is None:
            return False
        if choice:
            renamed = unique_output_path(output)
            self.pack_output.set(str(renamed))
            self._last_suggested_output = str(renamed)
            return True
        backup = unique_output_path(output.with_name(output.name + ".bak"))
        try:
            shutil.move(str(output), str(backup))
        except OSError as exc:
            messagebox.showerror(self._("common.invalid_data"), str(exc), parent=self)
            return False
        return True

    def _enqueue_pack(self, *, navigate: bool = True) -> None:
        mode, raw = self._pack_mode_value()
        if not self._prepare_pack_output():
            return
        if raw and self.pack_compress.get():
            proceed = messagebox.askyesno(
                self._("create.raw_warning_title"),
                self._("create.raw_warning"),
                parent=self,
            )
            if not proceed:
                return
        values = {
            "mode": mode,
            "raw": raw,
            "source": self.pack_source.get(),
            "output": self.pack_output.get(),
            "compress": self.pack_compress.get(),
            "verify": self.pack_verify.get(),
            "require_game_files": self.pack_require.get(),
            "case_sensitive": self.pack_case.get(),
            "signed": self.pack_signed.get(),
            "encrypted": self.pack_encrypted.get(),
            "verbose": self.pack_verbose.get(),
            "overwrite": self.pack_overwrite.get(),
            "ampr_index": self.pack_ampr.get(),
            "version": self.pack_version.get(),
            "block_size": self.pack_block.get(),
            "compression_level": self.pack_level.get(),
            "cpu_count": self.pack_cpu.get(),
            "inode_bits": self.pack_inode.get(),
            "cluster_size": self.pack_cluster.get(),
            "threshold_gain": self.pack_threshold.get(),
            "max_compressed_ratio": self.pack_ratio.get(),
            "min_compress_size": self.pack_min_size.get(),
            "ekpfs_key": self.pack_key.get(),
            "temp_folder": self.settings.get("temp_folder", ""),
            "_operation": "create",
            "_preset": self._preset_key(),
            "_generate_sha256": self.pack_sha256.get(),
            "_cleanup_partial_output": True,
            "_notify_on_complete": navigate,
        }
        self._create_job(build_pack, values, navigate=navigate)
    def _build_verify_tab(self) -> None:
        self._section_title(self.verify_tab, self._("verify.title"), self._("verify.subtitle"))
        form = ttk.LabelFrame(self.verify_tab, text=self._("verify.input"), padding=14)
        form.pack(fill="x")
        self.verify_image = tk.StringVar()
        self.verify_source_dir = tk.StringVar()
        self.verify_source_file = tk.StringVar()
        self._path_row(form, self._("common.image"), self.verify_image, lambda: self._browse_file(self.verify_image, self._image_types()), 0)
        self._path_row(form, self._("verify.source_folder"), self.verify_source_dir, lambda: self._browse_dir(self.verify_source_dir), 1)
        self._path_row(form, self._("verify.source_file"), self.verify_source_file, lambda: self._browse_file(self.verify_source_file), 2)

        flags = ttk.LabelFrame(self.verify_tab, text=self._("common.options"), padding=14)
        flags.pack(fill="x", pady=(14, 0))
        self.verify_format = tk.StringVar(value="auto")
        self.verify_require = tk.BooleanVar(value=False)
        self.verify_key = tk.StringVar()
        ttk.Label(flags, text=self._("common.format")).grid(row=0, column=0, sticky="w")
        ttk.Combobox(flags, textvariable=self.verify_format, state="readonly", values=("auto", "pfs", "exfat"), width=12).grid(row=0, column=1, padx=(8, 24))
        ttk.Checkbutton(flags, text=self._("verify.game_checklist"), variable=self.verify_require).grid(row=0, column=2, sticky="w")
        ttk.Label(flags, text=self._("common.ekpfs_key")).grid(row=1, column=0, sticky="w", pady=(12, 0))
        ttk.Entry(flags, textvariable=self.verify_key, show="•").grid(row=1, column=1, columnspan=2, sticky="ew", padx=(8, 0), pady=(12, 0))
        flags.columnconfigure(2, weight=1)
        ttk.Button(self.verify_tab, text=self._("verify.add_queue"), style="Accent.TButton", command=self._enqueue_verify).pack(anchor="e", pady=(16, 0))

    def _enqueue_verify(self) -> None:
        values = {
            "image": self.verify_image.get(),
            "source_dir": self.verify_source_dir.get(),
            "source_file": self.verify_source_file.get(),
            "format": self.verify_format.get(),
            "require_game_files": self.verify_require.get(),
            "ekpfs_key": self.verify_key.get(),
        }
        self._create_job(build_verify, values)

    # ---------- analyze ----------
    def _build_analyze_tab(self) -> None:
        self._section_title(self.analyze_tab, self._("analyze.title"), self._("analyze.subtitle"))
        form = ttk.LabelFrame(self.analyze_tab, text=self._("common.image"), padding=14)
        form.pack(fill="x")
        self.analyze_image = tk.StringVar()
        self._path_row(form, self._("common.file"), self.analyze_image, lambda: self._browse_file(self.analyze_image, self._image_types()), 0)

        options = ttk.LabelFrame(self.analyze_tab, text=self._("common.options"), padding=14)
        options.pack(fill="x", pady=(14, 0))
        self.analyze_format = tk.StringVar(value="auto")
        self.analyze_deep = tk.BooleanVar(value=True)
        self.analyze_key = tk.StringVar()
        ttk.Label(options, text=self._("analyze.image_format")).grid(row=0, column=0, sticky="w")
        ttk.Combobox(options, textvariable=self.analyze_format, state="readonly", values=("auto", "pfs", "exfat"), width=12).grid(row=0, column=1, padx=(8, 24))
        ttk.Checkbutton(options, text=self._("analyze.deep_exfat"), variable=self.analyze_deep).grid(row=0, column=2, sticky="w")
        ttk.Label(options, text=self._("common.ekpfs_key")).grid(row=1, column=0, sticky="w", pady=(12, 0))
        ttk.Entry(options, textvariable=self.analyze_key, show="•").grid(row=1, column=1, columnspan=2, sticky="ew", padx=(8, 0), pady=(12, 0))
        options.columnconfigure(2, weight=1)
        buttons = ttk.Frame(self.analyze_tab)
        buttons.pack(fill="x", pady=(16, 0))
        ttk.Button(buttons, text=self._("analyze.inspect_metadata"), command=lambda: self._enqueue_analyze("inspect")).pack(side="right")
        ttk.Button(buttons, text=self._("analyze.show_tree"), style="Accent.TButton", command=lambda: self._enqueue_analyze("tree")).pack(side="right", padx=(0, 10))

    def _enqueue_analyze(self, operation: str) -> None:
        values = {
            "image": self.analyze_image.get(),
            "format": self.analyze_format.get(),
            "deep": self.analyze_deep.get(),
            "ekpfs_key": self.analyze_key.get(),
            "output_format": "text",
            "language": self.language,
        }
        try:
            title, argv, source, output = build_analyze(values, operation)
        except CommandError as exc:
            messagebox.showerror(self._("common.invalid_data"), str(exc), parent=self)
            return
        self._submit(Job(title=title, argv=argv, source=source, output=output, language=self.language))

    # ---------- extract ----------
    def _build_extract_tab(self) -> None:
        self._section_title(self.extract_tab, self._("extract.title"), self._("extract.subtitle"))
        form = ttk.LabelFrame(self.extract_tab, text=self._("extract.paths"), padding=14)
        form.pack(fill="x")
        self.extract_image = tk.StringVar()
        self.extract_output = tk.StringVar()
        self._path_row(form, self._("common.image"), self.extract_image, lambda: self._browse_file(self.extract_image, self._image_types()), 0)
        self._path_row(form, self._("common.destination"), self.extract_output, lambda: self._browse_dir(self.extract_output), 1)

        options = ttk.LabelFrame(self.extract_tab, text=self._("common.options"), padding=14)
        options.pack(fill="x", pady=(14, 0))
        self.extract_format = tk.StringVar(value="auto")
        self.extract_deep = tk.BooleanVar(value=True)
        self.extract_overwrite = tk.BooleanVar(value=False)
        self.extract_only = tk.StringVar()
        self.extract_key = tk.StringVar()
        ttk.Label(options, text=self._("common.format")).grid(row=0, column=0, sticky="w")
        ttk.Combobox(options, textvariable=self.extract_format, state="readonly", values=("auto", "pfs", "exfat"), width=12).grid(row=0, column=1, padx=(8, 24))
        ttk.Checkbutton(options, text=self._("extract.deep"), variable=self.extract_deep).grid(row=0, column=2, sticky="w")
        ttk.Checkbutton(options, text=self._("common.overwrite"), variable=self.extract_overwrite).grid(row=0, column=3, sticky="w", padx=(20, 0))
        ttk.Label(options, text=self._("extract.only")).grid(row=1, column=0, sticky="w", pady=(12, 0))
        ttk.Entry(options, textvariable=self.extract_only).grid(row=1, column=1, columnspan=3, sticky="ew", padx=(8, 0), pady=(12, 0))
        ttk.Label(options, text=self._("common.ekpfs_key")).grid(row=2, column=0, sticky="w", pady=(12, 0))
        ttk.Entry(options, textvariable=self.extract_key, show="•").grid(row=2, column=1, columnspan=3, sticky="ew", padx=(8, 0), pady=(12, 0))
        options.columnconfigure(3, weight=1)
        ttk.Button(self.extract_tab, text=self._("extract.add_queue"), style="Accent.TButton", command=self._enqueue_extract).pack(anchor="e", pady=(16, 0))

    def _enqueue_extract(self) -> None:
        values = {
            "image": self.extract_image.get(),
            "output": self.extract_output.get(),
            "format": self.extract_format.get(),
            "deep": self.extract_deep.get(),
            "overwrite": self.extract_overwrite.get(),
            "only": self.extract_only.get(),
            "ekpfs_key": self.extract_key.get(),
        }
        self._create_job(build_extract, values)

    # ---------- queue and history ----------
    def _build_queue_tab(self) -> None:
        self._section_title(self.queue_tab, self._("queue.title"), self._("queue.subtitle"))
        split = ttk.Panedwindow(self.queue_tab, orient="vertical")
        split.pack(fill="both", expand=True)
        upper = ttk.Frame(split)
        lower = ttk.Frame(split)
        split.add(upper, weight=3)
        split.add(lower, weight=2)

        columns = ("status", "title", "created", "progress", "duration", "output")
        self.job_tree = ttk.Treeview(upper, columns=columns, show="headings", selectmode="browse")
        headings = {"status": self._("queue.status"), "title": self._("queue.operation"), "created": self._("queue.time"), "progress": "%", "duration": self._("queue.duration"), "output": self._("queue.output")}
        widths = {"status": 110, "title": 200, "created": 85, "progress": 55, "duration": 80, "output": 390}
        for col in columns:
            self.job_tree.heading(col, text=headings[col])
            self.job_tree.column(col, width=widths[col], anchor="w")
        self.job_tree.pack(side="left", fill="both", expand=True)
        scroll = ttk.Scrollbar(upper, orient="vertical", command=self.job_tree.yview)
        scroll.pack(side="right", fill="y")
        self.job_tree.configure(yscrollcommand=scroll.set)
        self.job_tree.bind("<<TreeviewSelect>>", lambda _event: self._show_selected_log())

        toolbar = ttk.Frame(lower)
        toolbar.pack(fill="x", pady=(8, 6))
        self.queue_pause_button = ttk.Button(toolbar, text=self._("queue.resume") if self.runner.queue_paused else self._("queue.pause"), command=self._toggle_queue_pause)
        self.queue_pause_button.pack(side="left")
        ttk.Button(toolbar, text=self._("queue.cancel"), style="Danger.TButton", command=self._cancel_job).pack(side="left", padx=(8, 0))
        ttk.Button(toolbar, text=self._("queue.open_output"), command=self._open_selected_output).pack(side="left", padx=(8, 0))
        ttk.Button(toolbar, text=self._("queue.copy_path"), command=self._copy_selected_output).pack(side="left", padx=(8, 0))
        ttk.Button(toolbar, text=self._("queue.retry"), command=self._retry_selected).pack(side="left", padx=(8, 0))
        ttk.Button(toolbar, text=self._("queue.save_log"), command=self._save_selected_log).pack(side="left", padx=(8, 0))
        ttk.Button(toolbar, text=self._("queue.clear"), command=self._clear_completed).pack(side="right")

        log_frame = ttk.Frame(lower)
        log_frame.pack(fill="both", expand=True)
        self.log_text = tk.Text(
            log_frame,
            wrap="none",
            background="#020617",
            foreground="#d1fae5",
            insertbackground="#f9fafb",
            font=("Cascadia Mono", 9),
            borderwidth=0,
            padx=10,
            pady=8,
        )
        self.log_text.pack(side="left", fill="both", expand=True)
        log_scroll = ttk.Scrollbar(log_frame, orient="vertical", command=self.log_text.yview)
        log_scroll.pack(side="right", fill="y")
        self.log_text.configure(yscrollcommand=log_scroll.set, state="disabled")

    def _submit(self, job: Job, *, navigate: bool = True) -> None:
        self.jobs[job.id] = job
        self.logs[job.id] = []
        self._upsert_job(job)
        self.runner.submit(job)
        if navigate:
            self._show_page("queue")
        self.status_var.set(self._("status.added", title=job.title))
        self._update_create_summary()
    def _create_job(
        self,
        builder: Callable[[dict[str, Any]], tuple[str, list[str], str, str]],
        values: dict[str, Any],
        *,
        navigate: bool = True,
    ) -> None:
        values = dict(values)
        values["language"] = self.language
        try:
            title, argv, source, output = builder(values)
        except (CommandError, ValueError) as exc:
            messagebox.showerror(self._("common.invalid_data"), str(exc), parent=self)
            return
        self._submit(
            Job(
                title=title,
                argv=argv,
                source=source,
                output=output,
                language=self.language,
                operation=str(values.get("_operation", title)),
                preset=str(values.get("_preset", "")),
                notify_on_complete=bool(values.get("_notify_on_complete", navigate)) and bool(self.settings.get("show_completion_dialog", True)),
                generate_sha256=bool(values.get("_generate_sha256", False)),
                cleanup_partial_output=bool(values.get("_cleanup_partial_output", False)),
            ),
            navigate=navigate,
        )
    def _upsert_job(self, job: Job) -> None:
        created = time.strftime("%H:%M:%S", time.localtime(job.created_at))
        progress = "—" if job.progress is None else str(job.progress)
        if job.started_at:
            end_time = job.finished_at or time.time()
            elapsed = max(0, int(end_time - job.started_at))
            duration = f"{elapsed // 60:02d}:{elapsed % 60:02d}"
        else:
            duration = "—"
        values = (self._job_status_text(job.status), job.title, created, progress, duration, job.output)
        if hasattr(self, "job_tree"):
            if self.job_tree.exists(job.id):
                self.job_tree.item(job.id, values=values)
            else:
                self.job_tree.insert("", "end", iid=job.id, values=values)
        self._refresh_recent_jobs()
        self._update_create_summary()
    def _drain_events(self) -> None:
        try:
            while True:
                event, payload = self._events.get_nowait()
                if event == "update":
                    job: Job = payload
                    self.jobs[job.id] = job
                    self._upsert_job(job)
                    if job.status in (JobStatus.PREFLIGHT, JobStatus.RUNNING, JobStatus.FINALIZING):
                        self.status_var.set(f"{self._job_status_text(job.status)}: {job.title}")
                        if job.progress is None:
                            self.main_progress.configure(mode="indeterminate")
                            self.main_progress.start(12)
                        else:
                            self.main_progress.stop()
                            self.main_progress.configure(mode="determinate", value=job.progress)
                    elif job.status in (JobStatus.SUCCEEDED, JobStatus.FAILED, JobStatus.CANCELLED):
                        self.main_progress.stop()
                        self.main_progress.configure(value=0)
                        self.status_var.set(f"{self._job_status_text(job.status)}: {job.title}")
                        self._persist_history()
                        if job.status is JobStatus.SUCCEEDED and job.notify_on_complete and job.id not in self._completion_shown:
                            self._completion_shown.add(job.id)
                            self.after(50, lambda completed=job: self._show_completion_dialog(completed))
                elif event == "log":
                    job, line = payload
                    self.logs.setdefault(job.id, []).append(line)
                    selected = self.job_tree.selection()
                    if selected and selected[0] == job.id:
                        self._append_log(line)
                    self._refresh_mini_log()
        except queue.Empty:
            pass
        self.after(100, self._drain_events)

    def _show_selected_log(self) -> None:
        selected = self.job_tree.selection()
        if not selected:
            return
        lines = self.logs.get(selected[0], [])
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        if lines:
            self.log_text.insert("end", "\n".join(lines) + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def _append_log(self, line: str) -> None:
        self.log_text.configure(state="normal")
        self.log_text.insert("end", line + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def _toggle_queue_pause(self) -> None:
        if self.runner.queue_paused:
            self.runner.resume_queue()
            self.queue_pause_button.configure(text=self._("queue.pause"))
            self.status_var.set(self._("status.queue_resumed"))
        else:
            self.runner.pause_queue()
            self.queue_pause_button.configure(text=self._("queue.resume"))
            self.status_var.set(self._("status.queue_paused"))

    def _cancel_job(self) -> None:
        if not self.runner.cancel_current():
            messagebox.showinfo(self._("queue.none_running_title"), self._("queue.none_running"), parent=self)

    def _selected_job(self) -> Job | None:
        selected = self.job_tree.selection()
        return self.jobs.get(selected[0]) if selected else None

    def _open_selected_output(self) -> None:
        job = self._selected_job()
        if job:
            self._open_job_output(job)

    def _open_job_output(self, job: Job) -> None:
        if not job.output:
            return
        path = Path(job.output)
        target = path if path.is_dir() else path.parent
        if not target.exists():
            messagebox.showwarning(self._("queue.path_unavailable"), str(target), parent=self)
            return
        try:
            if os.name == "nt":
                os.startfile(target)  # type: ignore[attr-defined]
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(target)])
            else:
                subprocess.Popen(["xdg-open", str(target)])
        except OSError as exc:
            messagebox.showerror(self._("common.open_failed"), str(exc), parent=self)

    def _copy_job_output(self, job: Job) -> None:
        if not job.output:
            return
        self.clipboard_clear()
        self.clipboard_append(job.output)
        self.status_var.set(self._("status.path_copied"))

    def _copy_selected_output(self) -> None:
        job = self._selected_job()
        if job:
            self._copy_job_output(job)

    def _retry_selected(self) -> None:
        job = self._selected_job()
        if not job or job.status in {JobStatus.QUEUED, JobStatus.PREFLIGHT, JobStatus.RUNNING, JobStatus.FINALIZING}:
            return
        argv = list(job.argv)
        output = job.output
        is_create = job.operation == "create" or (argv and argv[0] == "pack")
        if output and Path(output).exists() and is_create:
            replacement = str(unique_output_path(output))
            argv = [replacement if item == output else item for item in argv]
            output = replacement
        retry = Job(
            title=job.title,
            argv=argv,
            source=job.source,
            output=output,
            language=self.language,
            operation="create" if is_create else job.operation,
            preset=job.preset,
            notify_on_complete=True,
            generate_sha256=job.generate_sha256,
            cleanup_partial_output=job.cleanup_partial_output,
        )
        self._submit(retry, navigate=True)

    def _verify_job_output(self, job: Job) -> None:
        if not job.output or not Path(job.output).is_file():
            return
        values = {
            "image": job.output,
            "format": "auto",
            "source_file": job.source if job.operation == "create" and Path(job.source).is_file() else "",
            "source_dir": job.source if job.operation == "create" and Path(job.source).is_dir() else "",
            "_operation": "verify",
            "_notify_on_complete": True,
        }
        self._create_job(build_verify, values, navigate=True)

    def _view_job_log(self, job: Job) -> None:
        self._show_page("queue")
        if self.job_tree.exists(job.id):
            self.job_tree.selection_set(job.id)
            self.job_tree.focus(job.id)
            self.job_tree.see(job.id)
            self._show_selected_log()

    def _show_completion_dialog(self, job: Job) -> None:
        dialog = tk.Toplevel(self)
        dialog.title(self._("complete.title"))
        dialog.transient(self)
        dialog.resizable(False, False)
        dialog.configure(background="#0f1928")
        body = ttk.Frame(dialog, style="Card.TFrame", padding=22)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text=self._("complete.heading"), style="Section.TLabel").pack(anchor="w")
        ttk.Label(body, text=job.title, style="CardSub.TLabel").pack(anchor="w", pady=(4, 14))

        details = ttk.Frame(body, style="Card.TFrame")
        details.pack(fill="x")
        output_text = job.output or self._("common.not_selected")
        size_text = "—"
        if job.output_size is not None:
            value = float(job.output_size)
            unit = "B"
            for candidate in ("B", "KiB", "MiB", "GiB", "TiB"):
                unit = candidate
                if value < 1024 or candidate == "TiB":
                    break
                value /= 1024
            size_text = f"{value:.2f} {unit}"
        verified = self._("complete.passed") if "--verify" in job.argv or job.operation == "verify" else self._("complete.not_requested")
        rows = [
            (self._("common.destination"), output_text),
            (self._("complete.size"), size_text),
            (self._("complete.verification"), verified),
        ]
        if job.sha256_file:
            rows.append(("SHA-256", job.sha256_file))
        if job.warning:
            rows.append((self._("complete.warning"), job.warning))
        for label, value_text in rows:
            row = ttk.Frame(details, style="Card.TFrame")
            row.pack(fill="x", pady=4)
            ttk.Label(row, text=label, style="CardSub.TLabel").pack(side="left")
            ttk.Label(row, text=value_text, style="Card.TLabel", wraplength=430, justify="right").pack(side="right")

        buttons = ttk.Frame(body, style="Card.TFrame")
        buttons.pack(fill="x", pady=(18, 0))
        if job.output:
            ttk.Button(buttons, text=self._("complete.open_folder"), command=lambda: self._open_job_output(job)).pack(side="left")
            ttk.Button(buttons, text=self._("complete.copy_path"), command=lambda: self._copy_job_output(job)).pack(side="left", padx=(8, 0))
        if job.output and Path(job.output).is_file() and job.operation != "verify":
            ttk.Button(buttons, text=self._("complete.verify_again"), command=lambda: (dialog.destroy(), self._verify_job_output(job))).pack(side="left", padx=(8, 0))
        ttk.Button(buttons, text=self._("complete.view_log"), command=lambda: (dialog.destroy(), self._view_job_log(job))).pack(side="left", padx=(8, 0))
        ttk.Button(buttons, text=self._("common.close"), style="Accent.TButton", command=dialog.destroy).pack(side="right")
        dialog.update_idletasks()
        x = self.winfo_rootx() + max(0, (self.winfo_width() - dialog.winfo_width()) // 2)
        y = self.winfo_rooty() + max(0, (self.winfo_height() - dialog.winfo_height()) // 2)
        dialog.geometry(f"+{x}+{y}")
        dialog.grab_set()

    def _save_selected_log(self) -> None:
        job = self._selected_job()
        if not job:
            return
        filename = filedialog.asksaveasfilename(
            title=self._("queue.save_log_title"),
            defaultextension=".log",
            initialfile=f"{job.id}-{job.title.replace(' ', '_')}.log",
            filetypes=[(self._("common.log_file"), "*.log"), (self._("common.text"), "*.txt")],
        )
        if filename:
            Path(filename).write_text("\n".join(self.logs.get(job.id, [])) + "\n", encoding="utf-8")

    def _clear_completed(self) -> None:
        active = {JobStatus.QUEUED, JobStatus.PREFLIGHT, JobStatus.RUNNING, JobStatus.FINALIZING}
        for job_id, job in list(self.jobs.items()):
            if job.status not in active:
                if self.job_tree.exists(job_id):
                    self.job_tree.delete(job_id)
                self.jobs.pop(job_id, None)
                self.logs.pop(job_id, None)
        self._persist_history()
        self._refresh_recent_jobs()
        self._refresh_mini_log()

    # ---------- settings ----------
    def _build_settings_tab(self) -> None:
        self._section_title(self.settings_tab, self._("settings.title"), self._("settings.subtitle"))
        form = ttk.LabelFrame(self.settings_tab, text=self._("settings.preferences"), padding=14)
        form.pack(fill="x")
        self.setting_temp = tk.StringVar(value=str(self.settings.get("temp_folder", "")))
        stored_preset = str(self.settings.get("default_preset", "ps5_recommended"))
        self.setting_preset = tk.StringVar(value=self._preset_labels().get(stored_preset, self._preset_labels()["ps5_recommended"]))
        self.setting_version = tk.StringVar(value=str(self.settings.get("default_version", "PS5")))
        self.setting_block = tk.StringVar(value=str(self.settings.get("default_block_size", "auto")))
        self.setting_level = tk.IntVar(value=int(self.settings.get("default_compression_level", 9)))
        self.setting_cpu = tk.IntVar(value=int(self.settings.get("default_cpu_count", 0)))
        self.setting_verify = tk.BooleanVar(value=bool(self.settings.get("verify_after_pack", True)))
        self.setting_sha256 = tk.BooleanVar(value=bool(self.settings.get("generate_sha256", False)))
        self.setting_completion = tk.BooleanVar(value=bool(self.settings.get("show_completion_dialog", True)))
        self.setting_history = tk.IntVar(value=int(self.settings.get("history_limit", 100)))
        self.setting_language = tk.StringVar(value=LANGUAGE_NAMES.get(self.language, LANGUAGE_NAMES["en"]))
        ttk.Label(form, text=self._("settings.language")).grid(row=0, column=0, sticky="w", pady=6)
        ttk.Combobox(
            form,
            textvariable=self.setting_language,
            state="readonly",
            values=tuple(LANGUAGE_NAMES.values()),
            width=34,
        ).grid(row=0, column=1, sticky="w", pady=6)
        ttk.Label(form, text=self._("settings.language_note"), style="Sub.TLabel").grid(
            row=0, column=2, sticky="w", padx=(12, 0), pady=6
        )
        self._path_row(form, self._("settings.temp_folder"), self.setting_temp, lambda: self._browse_dir(self.setting_temp), 1)
        ttk.Label(form, text=self._("settings.default_profile")).grid(row=2, column=0, sticky="w", pady=6)
        ttk.Combobox(form, textvariable=self.setting_preset, state="readonly", values=tuple(self._preset_labels().values()), width=28).grid(row=2, column=1, sticky="w", pady=6)
        ttk.Label(form, text=self._("settings.default_version")).grid(row=3, column=0, sticky="w", pady=6)
        ttk.Combobox(form, textvariable=self.setting_version, state="readonly", values=("PS5", "PS4"), width=12).grid(row=3, column=1, sticky="w", pady=6)
        ttk.Label(form, text=self._("settings.default_block")).grid(row=4, column=0, sticky="w", pady=6)
        ttk.Combobox(form, textvariable=self.setting_block, state="readonly", values=("auto", "auto-fit", "16384", "32768", "65536"), width=12).grid(row=4, column=1, sticky="w", pady=6)
        ttk.Label(form, text=self._("settings.default_compression")).grid(row=5, column=0, sticky="w", pady=6)
        ttk.Spinbox(form, textvariable=self.setting_level, from_=0, to=9, width=12).grid(row=5, column=1, sticky="w", pady=6)
        ttk.Label(form, text=self._("settings.default_cpu")).grid(row=6, column=0, sticky="w", pady=6)
        ttk.Spinbox(form, textvariable=self.setting_cpu, from_=0, to=max(1, os.cpu_count() or 1), width=12).grid(row=6, column=1, sticky="w", pady=6)
        ttk.Label(form, text=self._("settings.history_limit")).grid(row=7, column=0, sticky="w", pady=6)
        ttk.Spinbox(form, textvariable=self.setting_history, from_=10, to=1000, width=12).grid(row=7, column=1, sticky="w", pady=6)
        ttk.Checkbutton(form, text=self._("settings.verify_after"), variable=self.setting_verify).grid(row=8, column=1, sticky="w", pady=6)
        ttk.Checkbutton(form, text=self._("settings.generate_sha256"), variable=self.setting_sha256).grid(row=9, column=1, sticky="w", pady=6)
        ttk.Checkbutton(form, text=self._("settings.show_completion"), variable=self.setting_completion).grid(row=10, column=1, sticky="w", pady=6)

        buttons = ttk.Frame(self.settings_tab)
        buttons.pack(fill="x", pady=(16, 0))
        ttk.Button(buttons, text=self._("settings.open_data"), command=self._open_data_folder).pack(side="left")
        ttk.Button(buttons, text=self._("settings.save"), style="Accent.TButton", command=self._save_settings_from_ui).pack(side="right")

        info = ttk.LabelFrame(self.settings_tab, text=self._("settings.information"), padding=14)
        info.pack(fill="x", pady=(18, 0))
        ttk.Label(
            info,
            text=self._("settings.info_text"),
            wraplength=920,
            justify="left",
        ).pack(anchor="w")

    def _save_settings_from_ui(self, *, apply_language: bool = True) -> None:
        selected_name = self.setting_language.get() if hasattr(self, "setting_language") else LANGUAGE_NAMES[self.language]
        selected_language = language_code_from_name(selected_name)
        language_changed = selected_language != self.language
        self.settings.update(
            {
                "language": selected_language,
                "temp_folder": self.setting_temp.get().strip(),
                "default_preset": next((key for key, label in self._preset_labels().items() if label == self.setting_preset.get()), "ps5_recommended"),
                "default_version": self.setting_version.get(),
                "default_block_size": self.setting_block.get(),
                "default_compression_level": self.setting_level.get(),
                "default_cpu_count": self.setting_cpu.get(),
                "verify_after_pack": self.setting_verify.get(),
                "generate_sha256": self.setting_sha256.get(),
                "show_completion_dialog": self.setting_completion.get(),
                "history_limit": self.setting_history.get(),
                "last_page": self.current_page,
            }
        )
        save_settings(self.settings)
        if language_changed and apply_language:
            self._switch_language(selected_language)
        else:
            self.status_var.set(self._("status.settings_saved"))

    def _switch_language(self, language: str) -> None:
        """Rebuild the interface in another language without losing form data."""

        mode, raw = self._pack_mode_value()
        pack_mode_key = "raw" if raw else mode
        preset_key = self._preset_key()
        state: dict[str, Any] = {}
        for name, value in self.__dict__.items():
            if isinstance(value, tk.Variable) and name not in {"status_var", "setting_language", "setting_preset", "pack_mode", "pack_preset", "top_language"}:
                try:
                    state[name] = value.get()
                except tk.TclError:
                    pass
        current_page = self.current_page
        selected_job = self.job_tree.selection()[0] if hasattr(self, "job_tree") and self.job_tree.selection() else ""
        advanced_visible = self.advanced_visible

        self.language = normalize_language(language)
        self.settings["language"] = self.language
        for child in self.winfo_children():
            child.destroy()
        self.advanced_visible = False
        self._configure_style()
        self._build_ui()

        for name, saved_value in state.items():
            variable = getattr(self, name, None)
            if isinstance(variable, tk.Variable):
                try:
                    variable.set(saved_value)
                except tk.TclError:
                    pass
        self.pack_mode.set(self._pack_mode_labels().get(pack_mode_key, self._pack_mode_labels()["folder"]))
        self.pack_preset.set(self._preset_labels().get(preset_key, self._preset_labels()["balanced"]))
        self.setting_preset.set(self._preset_labels().get(preset_key, self._preset_labels()["balanced"]))

        for job in sorted(self.jobs.values(), key=lambda item: item.created_at):
            self._upsert_job(job)
        if selected_job and self.job_tree.exists(selected_job):
            self.job_tree.selection_set(selected_job)
            self.job_tree.focus(selected_job)
            self._show_selected_log()
        self._show_page(current_page)
        if advanced_visible:
            self._toggle_advanced()

        current = self.runner.current
        if current and current.status in (JobStatus.PREFLIGHT, JobStatus.RUNNING, JobStatus.FINALIZING):
            self.status_var.set(f"{self._job_status_text(current.status)}: {current.title}")
            if current.progress is None:
                self.main_progress.start(12)
            else:
                self.main_progress.configure(mode="determinate", value=current.progress)
        else:
            self.status_var.set(self._("status.settings_saved"))
        self._update_create_summary()
        self._refresh_recent_jobs()
        self._refresh_mini_log()
    def _open_data_folder(self) -> None:
        path = app_data_dir()
        try:
            if os.name == "nt":
                os.startfile(path)  # type: ignore[attr-defined]
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(path)])
            else:
                subprocess.Popen(["xdg-open", str(path)])
        except OSError as exc:
            messagebox.showerror(self._("common.open_failed"), str(exc), parent=self)

    # ---------- generic helpers ----------
    def _browse_file(self, variable: tk.StringVar, filetypes: list[tuple[str, str]] | None = None) -> None:
        value = filedialog.askopenfilename(title=self._("dialog.select_file"), filetypes=filetypes or [(self._("common.all_files"), "*.*")])
        if value:
            variable.set(value)

    def _browse_dir(self, variable: tk.StringVar) -> None:
        value = filedialog.askdirectory(title=self._("dialog.select_folder"))
        if value:
            variable.set(value)

    def _restore_history(self) -> None:
        for raw in load_history():
            try:
                job = Job.from_dict(raw)
            except (TypeError, ValueError):
                continue
            if job.status in (JobStatus.QUEUED, JobStatus.PREFLIGHT, JobStatus.RUNNING, JobStatus.FINALIZING):
                job.status = JobStatus.CANCELLED
                job.error = self._("history.interrupted")
            self.jobs[job.id] = job
            self.logs[job.id] = []
            self._upsert_job(job)

    def _persist_history(self) -> None:
        ordered = sorted(self.jobs.values(), key=lambda item: item.created_at)
        save_history([job.to_dict() for job in ordered], int(self.settings.get("history_limit", 100)))

    def _on_close(self) -> None:
        current = self.runner.current
        if current and current.status in (JobStatus.PREFLIGHT, JobStatus.RUNNING, JobStatus.FINALIZING):
            if not messagebox.askyesno(self._("dialog.exit_title"), self._("dialog.exit_running"), parent=self):
                return
        self._save_settings_from_ui(apply_language=False)
        self._persist_history()
        self.runner.shutdown()
        self.destroy()


def launch() -> None:
    app = PFSStudioApp()
    app.mainloop()
