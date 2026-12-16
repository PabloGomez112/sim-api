"""Interfaz de escritorio nativa de SimAPI (Tkinter, biblioteca estandar).

Este modulo sustituye la interfaz web: toda la aplicacion vive en una ventana
de escritorio. Reutiliza el mismo ``Store`` persistente y el mismo
``ServerManager`` que levanta servidores REST simulados reales en localhost.

Temas: Suizo, Industrial y Clasico 95, cada uno en modo claro y oscuro.
"""

from __future__ import annotations

import copy
import json
import re
import socket
import threading
import time
import uuid
import urllib.error
import urllib.request
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from tkinter import font as tkfont
import tkinter as tk
from typing import Any

from sim_api.server import ServerManager

from .export import build_document, document_to_json, document_to_markdown, format_for_path
from .i18n import T, set_language
from .store import (
    FIELD_TYPES,
    HTTP_METHODS,
    STATUS_CODES,
    Store,
    empty_project_payload,
    is_pristine_draft,
    load_example_projects,
    sample_object,
)

APP_NAME = "SimAPI"
VERSION = "2.0.0"

# ---------------------------------------------------------------------------
# Temas visuales
# ---------------------------------------------------------------------------
THEMES: dict[str, dict[str, Any]] = {
    "swiss": {
        "label": "Suizo",
        "tagline": "Reticula editorial limpia, lineas de 1px y acento azul pizarra.",
        "light": {
            "bg": "#f1f1ed", "panel": "#fafaf7", "panel2": "#e9e9e3", "card": "#ffffff",
            "text": "#16181a", "muted": "#5d6266", "faint": "#8b9094",
            "border": "#d2d2ca", "border_strong": "#a7a8a0",
            "accent": "#2e5a78", "accent_text": "#ffffff", "accent_soft": "#dce8ef",
            "entry": "#ffffff", "header": "#1e2a32", "header_text": "#f4f6f7",
            "status": "#e7e7e0", "selection": "#2e5a78", "selection_text": "#ffffff",
            "ok": "#2f6b52", "warn": "#8a5a12",
            "swatch": ("#2e5a78", "#f1f1ed", "#16181a"),
        },
        "dark": {
            "bg": "#17191b", "panel": "#202326", "panel2": "#26292c", "card": "#232629",
            "text": "#e7e7e2", "muted": "#a2a7ab", "faint": "#7b8084",
            "border": "#34383c", "border_strong": "#4a4f54",
            "accent": "#7fa8c4", "accent_text": "#11181d", "accent_soft": "#2a3b47",
            "entry": "#1b1e20", "header": "#0f1417", "header_text": "#e8ecef",
            "status": "#141618", "selection": "#31506a", "selection_text": "#ffffff",
            "ok": "#7fb79c", "warn": "#d0a35c",
            "swatch": ("#7fa8c4", "#17191b", "#e7e7e2"),
        },
    },
    "industrial": {
        "label": "Industrial",
        "tagline": "Superficies metalicas mate con bisel tecnico y acento naranja.",
        "light": {
            "bg": "#e9e5dc", "panel": "#f6f2e9", "panel2": "#ddd7ca", "card": "#faf6ed",
            "text": "#23211c", "muted": "#645f54", "faint": "#8d877a",
            "border": "#c9c1b1", "border_strong": "#9a9282",
            "accent": "#b86b16", "accent_text": "#ffffff", "accent_soft": "#f0ddc2",
            "entry": "#fffdf8", "header": "#2a241c", "header_text": "#f3ecdf",
            "status": "#ddd7ca", "selection": "#b86b16", "selection_text": "#ffffff",
            "ok": "#4f6b3f", "warn": "#8a4d0a",
            "swatch": ("#b86b16", "#e9e5dc", "#23211c"),
        },
        "dark": {
            "bg": "#1c1a16", "panel": "#26231d", "panel2": "#302c24", "card": "#2a261f",
            "text": "#ece5d8", "muted": "#b0a895", "faint": "#857e6e",
            "border": "#3e392f", "border_strong": "#5c5546",
            "accent": "#e0a04a", "accent_text": "#1b150c", "accent_soft": "#46351e",
            "entry": "#221f19", "header": "#120f0b", "header_text": "#f0e8d8",
            "status": "#171511", "selection": "#8a5d24", "selection_text": "#ffffff",
            "ok": "#9dbb7e", "warn": "#e0b060",
            "swatch": ("#e0a04a", "#1c1a16", "#ece5d8"),
        },
    },
    "win95": {
        "label": "Clasico 95",
        "tagline": "Ventanas grises con relieves biselados, barras azul marino y tipografia compacta.",
        "light": {
            "bg": "#c3c3c3", "panel": "#d4d0c8", "panel2": "#bfbfbf", "card": "#d4d0c8",
            "text": "#000000", "muted": "#4a4a4a", "faint": "#6e6e6e",
            "border": "#808080", "border_strong": "#404040",
            "accent": "#000080", "accent_text": "#ffffff", "accent_soft": "#c8d0e8",
            "entry": "#ffffff", "header": "#0a1a6b", "header_text": "#ffffff",
            "status": "#c3c3c3", "selection": "#000080", "selection_text": "#ffffff",
            "ok": "#005a3c", "warn": "#7a4a00",
            "swatch": ("#000080", "#c3c3c3", "#000000"),
        },
        "dark": {
            "bg": "#2b2b2b", "panel": "#363636", "panel2": "#303030", "card": "#3a3a3a",
            "text": "#e8e8e8", "muted": "#b4b4b4", "faint": "#8c8c8c",
            "border": "#5a5a5a", "border_strong": "#7a7a7a",
            "accent": "#6f8fc9", "accent_text": "#0d1526", "accent_soft": "#31415e",
            "entry": "#242424", "header": "#141b2c", "header_text": "#eef1f7",
            "status": "#242424", "selection": "#4a6fa5", "selection_text": "#ffffff",
            "ok": "#86b8a0", "warn": "#d8b06a",
            "swatch": ("#6f8fc9", "#2b2b2b", "#e8e8e8"),
        },
    },
}

METHOD_COLORS = {
    "GET": "#2e5a78",
    "POST": "#2f6b52",
    "PUT": "#8a5a12",
    "DELETE": "#4a4a4a",
}


def pretty_json(value: Any) -> str:
    try:
        return json.dumps(value, ensure_ascii=False, indent=2)
    except (TypeError, ValueError):
        return str(value)


def choose_font(root: tk.Misc) -> tuple[str, str]:
    families = set(tkfont.families(root))
    for candidate in ("Inter", "Segoe UI", "Cantarell", "Liberation Sans", "DejaVu Sans"):
        if candidate in families:
            sans = candidate
            break
    else:
        sans = "TkDefaultFont"
    for candidate in ("JetBrains Mono", "Cascadia Mono", "Liberation Mono", "DejaVu Sans Mono", "Courier New"):
        if candidate in families:
            mono = candidate
            break
    else:
        mono = "TkFixedFont"
    return sans, mono


def center_window(win: tk.Misc, width: int, height: int) -> None:
    win.update_idletasks()
    screen_w = win.winfo_screenwidth()
    screen_h = win.winfo_screenheight()
    x = max(0, (screen_w - width) // 2)
    y = max(0, (screen_h - height) // 2 - 12)
    win.geometry(f"{width}x{height}+{x}+{y}")


def port_is_free(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind((host, port))
        except OSError:
            return False
    return True


def _translated_label(label: str) -> str:
    suffix = ""
    if label.endswith("  ✓"):
        suffix = "  ✓"
        label = label[:-3]
    return T(label) + suffix


def translate_widgets(widget: tk.Misc) -> None:
    """Traduce textos estáticos de widgets y menús ya construidos."""
    try:
        children = widget.winfo_children()
    except tk.TclError:
        return
    for child in children:
        try:
            cls = child.winfo_class()
            if cls in ("Label", "Button", "Checkbutton", "Radiobutton", "Menubutton"):
                text = child.cget("text")
                translated = _translated_label(text)
                if translated != text:
                    child.configure(text=translated)
            if cls == "Toplevel":
                title = child.title()
                translated = T(title)
                if translated != title:
                    child.title(translated)
            if isinstance(child, tk.Menubutton):
                menu = child.nametowidget(child.cget("menu"))
                end = menu.index("end")
                if end is not None:
                    for index in range(end + 1):
                        if menu.type(index) in ("command", "checkbutton", "radiobutton", "cascade"):
                            label = menu.entrycget(index, "label")
                            translated = _translated_label(label)
                            if translated != label:
                                menu.entryconfigure(index, label=translated)
        except tk.TclError:
            pass
        translate_widgets(child)


class SimAPIWindow:
    """Ventana principal de la aplicacion de escritorio."""

    def __init__(
        self,
        root: tk.Tk,
        store: Store,
        manager: ServerManager,
        host: str = "127.0.0.1",
        show_welcome: bool = True,
    ) -> None:
        self.root = root
        self.store = store
        self.manager = manager
        self.host = host

        self.state = store.snapshot()
        self.theme_name = self.state.get("theme", "swiss")
        self.mode = self.state.get("mode", "light")
        self.language = self.state.get("language", "es")
        set_language(self.language)
        self.tab = "endpoints"
        self.method_verb = "GET"
        self.method_draft: dict[str, dict] = {}
        self.entity_field_rows: list[tuple[tk.Entry, ttk.Combobox]] = []
        self.sim_visible = True
        self.sim_headers_open = True
        self.last_sim_text = ""
        self.last_sim_meta = T("Tiempo: — ms | Origen: local")
        self.last_sim_status = T("En espera")
        self.last_sim_ok = True
        self.last_sim_elapsed: int | None = None
        self.last_sim_had_error = False
        self._status_message = T("Listo.")
        self._rebuilding = False
        self._poll_job: str | None = None
        self._runtime: dict[str, dict] = manager.status()

        project = self.current_project()
        entities = project.get("entities") or []
        self.selected_entity_id = entities[0]["id"] if entities else ""

        self.sans, self.mono = choose_font(root)
        self.font_base = (self.sans, 10)
        self.font_small = (self.sans, 9)
        self.font_tiny = (self.sans, 8)
        self.font_bold = (self.sans, 10, "bold")
        self.font_title = (self.sans, 12, "bold")
        self.font_h1 = (self.sans, 20, "bold")
        self.font_mono = (self.mono, 9)

        self.root.title(T("SimAPI — Servidor Local Simulado (Escritorio)"))
        self.root.minsize(1100, 700)
        width = min(1440, self.root.winfo_screenwidth() - 60)
        height = min(900, self.root.winfo_screenheight() - 80)
        center_window(self.root, width, height)
        self.root.configure(bg=self.c("bg"))

        self._build_all()
        self._bind_shortcuts()
        self.root.protocol("WM_DELETE_WINDOW", self.close)

        if show_welcome:
            self.root.after(120, self.show_welcome)
        self._poll_runtime()

    # ------------------------------------------------------------------
    # Paleta y estilos
    # ------------------------------------------------------------------
    @property
    def palette(self) -> dict[str, Any]:
        return THEMES[self.theme_name][self.mode]

    def c(self, key: str) -> Any:
        return self.palette[key]

    def is_win95(self) -> bool:
        return self.theme_name == "win95"

    def _configure_styles(self) -> None:
        p = self.palette
        style = ttk.Style(self.root)
        style.theme_use("clam")
        self.root.option_add("*TCombobox*Listbox.background", p["entry"])
        self.root.option_add("*TCombobox*Listbox.foreground", p["text"])
        self.root.option_add("*TCombobox*Listbox.selectBackground", p["accent"])
        self.root.option_add("*TCombobox*Listbox.selectForeground", p["accent_text"])
        self.root.option_add("*TCombobox*Listbox.font", self.font_base)

        style.configure(".", background=p["bg"], foreground=p["text"], font=self.font_base)
        style.configure("TFrame", background=p["bg"])
        style.configure("Panel.TFrame", background=p["panel"])
        style.configure("TLabel", background=p["bg"], foreground=p["text"], font=self.font_base)
        style.configure("Panel.TLabel", background=p["panel"], foreground=p["text"])
        style.configure("Muted.TLabel", background=p["bg"], foreground=p["muted"], font=self.font_small)
        style.configure("TEntry", fieldbackground=p["entry"], foreground=p["text"],
                        insertcolor=p["text"], bordercolor=p["border"], lightcolor=p["border"],
                        darkcolor=p["border"], padding=(7, 5))
        style.map("TEntry", bordercolor=[("focus", p["accent"])],
                  lightcolor=[("focus", p["accent"])], darkcolor=[("focus", p["accent"])])
        style.configure("TCombobox", fieldbackground=p["entry"], background=p["panel2"],
                        foreground=p["text"], arrowcolor=p["text"], bordercolor=p["border"],
                        lightcolor=p["border"], darkcolor=p["border"], padding=(6, 4))
        style.map("TCombobox",
                  fieldbackground=[("readonly", p["entry"]), ("disabled", p["panel2"])],
                  foreground=[("readonly", p["text"]), ("disabled", p["faint"])],
                  selectbackground=[("readonly", p["entry"])],
                  selectforeground=[("readonly", p["text"])],
                  bordercolor=[("focus", p["accent"])])
        style.configure("Treeview", background=p["panel"], fieldbackground=p["panel"],
                        foreground=p["text"], bordercolor=p["border"], lightcolor=p["border"],
                        darkcolor=p["border"], rowheight=30, font=self.font_base)
        style.map("Treeview", background=[("selected", p["selection"])],
                  foreground=[("selected", p["selection_text"])])
        style.configure("Treeview.Heading", background=p["panel2"], foreground=p["text"],
                        relief="flat", font=self.font_bold, padding=(6, 5))
        style.map("Treeview.Heading", background=[("active", p["accent_soft"])])
        for orient in ("Vertical", "Horizontal"):
            style.configure(f"{orient}.TScrollbar", background=p["panel2"], troughcolor=p["bg"],
                            arrowcolor=p["muted"], bordercolor=p["bg"], lightcolor=p["panel2"],
                            darkcolor=p["panel2"], relief="flat")
            style.map(f"{orient}.TScrollbar", background=[("active", p["border_strong"])])
        style.configure("TSeparator", background=p["border"])
        style.configure("TCheckbutton", background=p["card"], foreground=p["text"], font=self.font_base)
        style.map("TCheckbutton", background=[("active", p["card"])],
                  indicatorcolor=[("selected", p["accent"]), ("!selected", p["entry"])])
        style.configure("TRadiobutton", background=p["card"], foreground=p["text"], font=self.font_base)
        style.map("TRadiobutton", background=[("active", p["card"])],
                  indicatorcolor=[("selected", p["accent"]), ("!selected", p["entry"])])

    # ------------------------------------------------------------------
    # Construccion general
    # ------------------------------------------------------------------
    def _build_all(self) -> None:
        self._rebuilding = True
        for child in self.root.winfo_children():
            child.destroy()
        self.root.title(T("SimAPI — Servidor Local Simulado (Escritorio)"))
        set_language(self.language)
        self.root.configure(bg=self.c("bg"))
        self._configure_styles()
        self.root.grid_rowconfigure(0, weight=0)
        self.root.grid_rowconfigure(1, weight=1)
        self.root.grid_rowconfigure(2, weight=0)
        self.root.grid_columnconfigure(0, weight=1)
        self._build_menubar()
        self._build_body()
        self._build_statusbar()
        self._rebuilding = False
        self._refresh_all()
        translate_widgets(self.root)

    def _build_menubar(self) -> None:
        p = self.palette
        bar = tk.Frame(self.root, bg=p["header"], height=38)
        bar.grid(row=0, column=0, sticky="ew")
        bar.grid_propagate(False)
        bar.pack_propagate(False)

        brand = tk.Label(bar, text="SimAPI", bg=p["header"], fg=p["header_text"],
                         font=(self.sans, 12, "bold"), padx=16)
        brand.pack(side="left", fill="y")

        menus = [
            ("Archivo", self._menu_archivo),
            ("Ver", self._menu_ver),
            ("Temas", self._menu_temas),
            ("Configuracion", self._menu_config),
            ("Ayuda", self._menu_ayuda),
        ]
        for text, builder in menus:
            mb = tk.Menubutton(bar, text=text, bg=p["header"], fg=p["header_text"],
                               activebackground=p["accent"], activeforeground=p["accent_text"],
                               relief="flat", bd=0, padx=11, pady=8, font=self.font_base,
                               cursor="hand2")
            menu = tk.Menu(mb, tearoff=0, bg=p["panel"], fg=p["text"],
                           activebackground=p["accent"], activeforeground=p["accent_text"],
                           font=self.font_base, bd=1, relief="solid")
            builder(menu)
            mb.configure(menu=menu)
            mb.pack(side="left", fill="y")

        spacer = tk.Frame(bar, bg=p["header"])
        spacer.pack(side="left", fill="both", expand=True)

        self.recent_button = tk.Menubutton(
            bar, text=T("Abrir recientes"), bg=p["header"], fg=p["header_text"],
            activebackground=p["accent"], activeforeground=p["accent_text"],
            relief="flat", bd=0, padx=11, pady=8, font=self.font_base,
            cursor="hand2",
        )
        self.recent_menu = tk.Menu(
            self.recent_button, tearoff=0, bg=p["panel"], fg=p["text"],
            activebackground=p["accent"], activeforeground=p["accent_text"],
            font=self.font_base, bd=1, relief="solid",
        )
        self.recent_button.configure(menu=self.recent_menu)
        self.recent_button.pack(side="left", padx=(8, 6), pady=6)

        self.port_label = tk.Label(bar, text="", bg=p["panel2"], fg=p["text"],
                                   font=self.font_small, padx=9, pady=5)
        self.port_label.pack(side="left", padx=(0, 6))

        self.server_pill = tk.Label(bar, text="", bg=p["accent_soft"], fg=p["accent"],
                                    font=self.font_small, padx=9, pady=5)
        self.server_pill.pack(side="left", padx=(0, 6))

        self.start_server_button = self.button(
            bar, "Correr servidor", self.start_server, kind="ghost", small=True
        )
        self.start_server_button.configure(
            bg=p["header"], fg=p["header_text"],
            activebackground=p["accent"], activeforeground=p["accent_text"],
        )
        self.start_server_button.pack(side="left", padx=(0, 4), pady=6)

        self.stop_server_button = self.button(
            bar, "Detener servidor", self.stop_server, kind="ghost", small=True
        )
        self.stop_server_button.configure(
            bg=p["header"], fg=p["header_text"],
            activebackground=p["accent"], activeforeground=p["accent_text"],
        )
        self.stop_server_button.pack(side="left", padx=(0, 8), pady=6)

        mode_text = "Modo Oscuro" if self.mode == "dark" else "Modo Claro"
        mode_btn = self.button(bar, mode_text, self.toggle_mode, kind="ghost", small=True)
        mode_btn.configure(bg=p["header"], fg=p["header_text"],
                           activebackground=p["accent"], activeforeground=p["accent_text"])
        mode_btn.pack(side="right", padx=(4, 12), pady=6)

        sim_text = "Ocultar simulador" if self.sim_visible else "Mostrar simulador"
        sim_btn = self.button(bar, sim_text, self.toggle_simulator, kind="ghost", small=True)
        sim_btn.configure(bg=p["header"], fg=p["header_text"],
                          activebackground=p["accent"], activeforeground=p["accent_text"])
        sim_btn.pack(side="right", padx=2, pady=6)

        lang_text = "ES" if self.language == "es" else "EN"
        lang_btn = self.button(bar, lang_text, self.toggle_language, kind="ghost", small=True)
        lang_btn.configure(bg=p["header"], fg=p["header_text"],
                           activebackground=p["accent"], activeforeground=p["accent_text"])
        lang_btn.pack(side="right", padx=2, pady=6)

    def _menu_base(self, menu: tk.Menu) -> tk.Menu:
        return menu

    def _menu_archivo(self, menu: tk.Menu) -> None:
        menu.add_command(label="Nuevo proyecto...", accelerator="Ctrl+N", command=self.new_project)
        menu.add_command(label="Nuevo proyecto vacío", accelerator="Ctrl+Shift+N", command=self.new_empty_project)
        menu.add_command(label="Importar proyecto (.simap)...", accelerator="Ctrl+O", command=self.import_project)
        menu.add_command(label="Cargar proyectos de ejemplo...", command=self.load_examples)
        menu.add_separator()
        menu.add_command(label="Guardar proyecto ahora", accelerator="Ctrl+G", command=self.save_project_now)
        menu.add_command(label="Guardar copia en historial...", command=self.save_project_checkpoint)
        menu.add_command(label="Restaurar version anterior...", command=self.restore_previous_state)
        menu.add_separator()
        menu.add_command(label="Exportar proyecto actual...", command=lambda: self.export_project(False))
        menu.add_command(label="Exportar espacio de trabajo...", accelerator="Ctrl+S", command=lambda: self.export_project(True))
        menu.add_command(label="Exportar documentacion del proyecto (JSON/Markdown)...",
                         accelerator="Ctrl+E", command=self.export_project_document)
        menu.add_separator()
        menu.add_command(label="Eliminar proyecto actual...", command=self.delete_project)
        menu.add_separator()
        menu.add_command(label="Salir", accelerator="Ctrl+Q", command=self.close)

    def _menu_ver(self, menu: tk.Menu) -> None:
        menu.add_command(label="Rutas y endpoints", accelerator="Ctrl+1", command=lambda: self.set_tab("endpoints"))
        menu.add_command(label="Entidades y esquemas", accelerator="Ctrl+2", command=lambda: self.set_tab("entities"))
        menu.add_command(label="Seguridad y cookies", accelerator="Ctrl+3", command=lambda: self.set_tab("security"))
        menu.add_command(label="Memoria en vivo", accelerator="Ctrl+4", command=lambda: self.set_tab("memory"))
        menu.add_separator()
        menu.add_command(label="Mostrar u ocultar simulador", accelerator="Ctrl+B", command=self.toggle_simulator)
        menu.add_command(label="Reiniciar memoria del proyecto", command=self.reset_memory)

    def _menu_temas(self, menu: tk.Menu) -> None:
        for key, spec in THEMES.items():
            label = spec["label"] + ("  ✓" if key == self.theme_name else "")
            menu.add_command(label=label, command=lambda k=key: self.set_theme(k))
        menu.add_separator()
        menu.add_command(label="Modo claro" + ("  ✓" if self.mode == "light" else ""),
                         command=lambda: self.set_mode("light"))
        menu.add_command(label="Modo oscuro" + ("  ✓" if self.mode == "dark" else ""),
                         command=lambda: self.set_mode("dark"))
        menu.add_separator()
        menu.add_command(label="Configuracion visual inicial...", command=self.show_welcome)

    def _menu_config(self, menu: tk.Menu) -> None:
        p = self.palette
        language_menu = tk.Menu(menu, tearoff=0, bg=p["panel"], fg=p["text"],
                                activebackground=p["accent"], activeforeground=p["accent_text"],
                                font=self.font_base, bd=1, relief="solid")
        for code, label in (("es", "Español"), ("en", "English")):
            mark = "  ✓" if self.language == code else ""
            language_menu.add_command(label=label + mark,
                                      command=lambda c=code: self.set_language(c))
        menu.add_cascade(label="Idioma / Language", menu=language_menu)
        menu.add_separator()
        menu.add_command(label="Correr servidor", command=self.start_server)
        menu.add_command(label="Detener servidor", command=self.stop_server)
        menu.add_command(label="Cambiar puerto del proyecto...", command=self.change_port)
        menu.add_separator()
        menu.add_command(label="Restaurar estado de fabrica...", command=self.reset_state)
        menu.add_command(label="Abrir carpeta de datos", command=self.open_data_dir)
        menu.add_separator()
        menu.add_command(label="Reiniciar memoria del proyecto", command=self.reset_memory)

    def _menu_ayuda(self, menu: tk.Menu) -> None:
        menu.add_command(label="Atajos de teclado", command=self.show_shortcuts)
        menu.add_command(label="Acerca de SimAPI", command=self.show_about)

    def _build_body(self) -> None:
        p = self.palette
        self.body = tk.Frame(self.root, bg=p["bg"])
        self.body.grid(row=1, column=0, sticky="nsew")
        self.body.rowconfigure(0, weight=1)
        self.body.columnconfigure(1, weight=1)

        self.left = tk.Frame(self.body, bg=p["panel"], width=296,
                             highlightbackground=p["border"], highlightthickness=1)
        self.left.grid(row=0, column=0, sticky="nsw")
        self.left.grid_propagate(False)
        self.left.columnconfigure(0, weight=1)
        self.left.rowconfigure(2, weight=1)

        self.center = tk.Frame(self.body, bg=p["bg"])
        self.center.grid(row=0, column=1, sticky="nsew")
        self.center.rowconfigure(0, weight=1)
        self.center.columnconfigure(0, weight=1)

        self.right = tk.Frame(self.body, bg=p["panel"], width=360,
                              highlightbackground=p["border"], highlightthickness=1)
        self.right.grid(row=0, column=2, sticky="ns")
        self.right.grid_propagate(False)
        self.right.pack_propagate(False)
        self.right.columnconfigure(0, weight=1)

        self._build_left()
        self._build_center_host()
        self._build_simulator()
        if not self.sim_visible:
            self.right.grid_remove()

    def _build_statusbar(self) -> None:
        p = self.palette
        bar = tk.Frame(self.root, bg=p["status"], height=24,
                       highlightbackground=p["border"], highlightthickness=1)
        bar.grid(row=2, column=0, sticky="ew")
        bar.grid_propagate(False)
        bar.pack_propagate(False)
        self.status_left = tk.Label(bar, text=self._status_message, bg=p["status"], fg=p["muted"],
                                    font=self.font_small, anchor="w", padx=10)
        self.status_left.pack(side="left", fill="y")
        self.status_right = tk.Label(bar, text="", bg=p["status"], fg=p["muted"],
                                     font=self.font_tiny, anchor="e", padx=10)
        self.status_right.pack(side="right", fill="y")

    # ------------------------------------------------------------------
    # Helpers visuales
    # ------------------------------------------------------------------
    def button(self, parent: tk.Misc, text: str, command, kind: str = "default",
               small: bool = False, width: int | None = None) -> tk.Button:
        p = self.palette
        if kind == "accent":
            bg, fg = p["accent"], p["accent_text"]
            active_bg, active_fg = p["border_strong"], p["accent_text"]
        elif kind == "ghost":
            bg, fg = p["panel"], p["text"]
            active_bg, active_fg = p["accent_soft"], p["text"]
        else:
            bg, fg = p["panel2"], p["text"]
            active_bg, active_fg = p["accent_soft"], p["text"]
        if self.is_win95():
            relief, bd = "raised", 2
            bg = p["panel2"] if kind != "accent" else p["accent"]
        else:
            relief, bd = "flat", 0
        font = self.font_small if small else self.font_base
        btn = tk.Button(parent, text=text, command=command, bg=bg, fg=fg,
                        activebackground=active_bg, activeforeground=active_fg,
                        relief=relief, bd=bd, padx=10 if small else 14, pady=4 if small else 6,
                        font=font, cursor="hand2", highlightthickness=0,
                        disabledforeground=p["faint"])
        if width:
            btn.configure(width=width)
        return btn

    def label(self, parent: tk.Misc, text: str, *,
              fg: str | None = None, bg: str | None = None,
              font: tuple | None = None, anchor: str = "w", **kwargs) -> tk.Label:
        return tk.Label(parent, text=text, bg=bg or self.c("bg"),
                        fg=fg or self.c("text"), font=font or self.font_base,
                        anchor=anchor, **kwargs)

    def card(self, parent: tk.Misc, title: str | None = None, subtitle: str | None = None) -> tuple[tk.Frame, tk.Frame]:
        p = self.palette
        if self.is_win95():
            card = tk.Frame(parent, bg=p["card"], relief="raised", bd=2)
        else:
            card = tk.Frame(parent, bg=p["card"], highlightbackground=p["border"],
                            highlightthickness=1)
        outer = tk.Frame(card, bg=p["card"])
        outer.pack(fill="both", expand=True, padx=18, pady=14)
        if title:
            head = tk.Frame(outer, bg=p["card"])
            head.pack(fill="x", pady=(0, 10))
            tk.Frame(head, bg=p["accent"], width=3).pack(side="left", fill="y", padx=(0, 8))
            title_box = tk.Frame(head, bg=p["card"])
            title_box.pack(side="left", fill="x", expand=True)
            tk.Label(title_box, text=T(title).upper(), bg=p["card"], fg=p["text"],
                     font=(self.sans, 10, "bold"), anchor="w").pack(fill="x")
            if subtitle:
                tk.Label(title_box, text=subtitle, bg=p["card"], fg=p["muted"],
                         font=self.font_small, anchor="w", justify="left").pack(fill="x")
        inner = tk.Frame(outer, bg=p["card"])
        inner.pack(fill="both", expand=True)
        return card, inner

    def scroll_area(self, parent: tk.Misc) -> tuple[tk.Canvas, tk.Frame]:
        p = self.palette
        canvas = tk.Canvas(parent, bg=p["bg"], highlightthickness=0, bd=0)
        vbar = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=vbar.set)
        vbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        inner = tk.Frame(canvas, bg=p["bg"])
        window = canvas.create_window((0, 0), window=inner, anchor="nw")
        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(window, width=e.width))

        def on_wheel(event):
            delta = event.delta if getattr(event, "delta", 0) else 0
            canvas.yview_scroll(int(-1 * (delta / 120)), "units")

        def on_button4(_event):
            canvas.yview_scroll(-3, "units")

        def on_button5(_event):
            canvas.yview_scroll(3, "units")

        canvas.bind("<Enter>", lambda e: (canvas.bind_all("<MouseWheel>", on_wheel),
                                          canvas.bind_all("<Button-4>", on_button4),
                                          canvas.bind_all("<Button-5>", on_button5)))
        canvas.bind("<Leave>", lambda e: (canvas.unbind_all("<MouseWheel>"),
                                          canvas.unbind_all("<Button-4>"),
                                          canvas.unbind_all("<Button-5>")))
        return canvas, inner

    def entry(self, parent: tk.Misc, textvariable: tk.StringVar | None = None,
              width: int | None = None, font: tuple | None = None) -> ttk.Entry:
        widget = ttk.Entry(parent, textvariable=textvariable, font=font or self.font_base)
        if width:
            widget.configure(width=width)
        return widget

    def textbox(self, parent: tk.Misc, height: int = 6) -> tk.Text:
        p = self.palette
        widget = tk.Text(parent, height=height, wrap="word", bg=p["entry"], fg=p["text"],
                         insertbackground=p["text"], selectbackground=p["selection"],
                         selectforeground=p["selection_text"], relief="flat", bd=0,
                         highlightbackground=p["border"], highlightcolor=p["accent"],
                         highlightthickness=1, font=self.font_mono, padx=8, pady=6,
                         undo=True, spacing1=1, spacing3=2)
        return widget

    def checkbox(self, parent: tk.Misc, text: str, variable: tk.BooleanVar) -> tk.Checkbutton:
        p = self.palette
        return tk.Checkbutton(parent, text=text, variable=variable, bg=p["card"],
                              fg=p["text"], activebackground=p["card"], activeforeground=p["text"],
                              selectcolor=p["entry"], relief="flat", bd=0,
                              font=self.font_base, anchor="w", highlightthickness=0,
                              padx=0, cursor="hand2")

    def hline(self, parent: tk.Misc, pady: int = 12) -> None:
        tk.Frame(parent, bg=self.c("border"), height=1).pack(fill="x", pady=pady)

    # ------------------------------------------------------------------
    # Barra lateral izquierda
    # ------------------------------------------------------------------
    def _build_left(self) -> None:
        p = self.palette
        header = tk.Frame(self.left, bg=p["panel"])
        header.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 6))
        tk.Label(header, text="ESPACIO DE TRABAJO", bg=p["panel"], fg=p["muted"],
                 font=(self.sans, 8, "bold"), anchor="w").pack(fill="x")

        row = tk.Frame(header, bg=p["panel"])
        row.pack(fill="x", pady=(6, 0))
        self.tab_buttons: dict[str, tk.Button] = {}
        tabs = [("endpoints", "Rutas"), ("entities", "Entidades"),
                ("security", "Seguridad"), ("memory", "Memoria")]
        for key, text in tabs:
            btn = tk.Button(row, text=text, command=lambda k=key: self.set_tab(k),
                            relief="flat", bd=0, font=self.font_small, padx=4, pady=7,
                            cursor="hand2", highlightthickness=0)
            btn.pack(side="left", fill="x", expand=True, padx=1)
            self.tab_buttons[key] = btn

        self.left_subtitle = tk.Label(self.left, text="", bg=p["panel"], fg=p["muted"],
                                      font=self.font_tiny, anchor="w", padx=10)
        self.left_subtitle.grid(row=1, column=0, sticky="ew", pady=(0, 6))

        self.left_content = tk.Frame(self.left, bg=p["panel"])
        self.left_content.grid(row=2, column=0, sticky="nsew")
        self.left_content.columnconfigure(0, weight=1)
        self.left_content.rowconfigure(0, weight=1)
        self._style_tabs()

    def _style_tabs(self) -> None:
        p = self.palette
        for key, btn in self.tab_buttons.items():
            if key == self.tab:
                btn.configure(bg=p["accent"], fg=p["accent_text"],
                              activebackground=p["accent"], activeforeground=p["accent_text"])
            else:
                btn.configure(bg=p["panel2"], fg=p["muted"],
                              activebackground=p["accent_soft"], activeforeground=p["text"])

    def set_tab(self, tab: str) -> None:
        if tab not in ("endpoints", "entities", "security", "memory"):
            return
        self.tab = tab
        self._style_tabs()
        self._refresh_left()
        self._refresh_center()

    def _project_label(self, project: dict) -> str:
        return T(project["name"]) if project.get("isDraft") else project["name"]

    def _refresh_recent_menu(self) -> None:
        if not hasattr(self, "recent_menu"):
            return
        menu = self.recent_menu
        menu.delete(0, "end")
        recents = self.state.get("recentProjects") or []
        if not recents:
            menu.add_command(label=T("No hay proyectos recientes"), state="disabled")
            return
        for project in recents:
            menu.add_command(
                label=self._project_label(project),
                command=lambda pid=project["id"]: self.open_recent(pid),
            )

    def _refresh_all(self) -> None:
        if self._rebuilding:
            return
        project = self.current_project()
        self._refresh_recent_menu()
        self.port_label.configure(text=f"localhost:{project['port']}")
        self._update_server_pill()
        self.status_right.configure(text=f"Python · {self._project_label(project)} · {project['port']}")
        if hasattr(self, "sim_token_var"):
            self.sim_token_var.set(project["security"]["bearerToken"])
        self._refresh_left()
        self._refresh_center()
        self._prefill_simulator(force=True)

    def _refresh_left(self) -> None:
        if self._rebuilding:
            return
        self._rebuilding = True
        for child in self.left_content.winfo_children():
            child.destroy()
        try:
            if self.tab == "endpoints":
                self.left_subtitle.configure(text=T("Rutas agrupadas del proyecto activo"))
                self._build_left_endpoints()
            elif self.tab == "entities":
                self.left_subtitle.configure(text=T("Entidades y esquemas de datos"))
                self._build_left_entities()
            elif self.tab == "security":
                self.left_subtitle.configure(text=T("Tokens, cookies y roles"))
                self._build_left_security()
            else:
                self.left_subtitle.configure(text=T("Registros en memoria del mock"))
                self._build_left_memory()
        finally:
            self._rebuilding = False
        translate_widgets(self.left_content)

    def _build_left_endpoints(self) -> None:
        p = self.palette
        frame = tk.Frame(self.left_content, bg=p["panel"])
        frame.grid(row=0, column=0, sticky="nsew")
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(3, weight=1)

        tools = tk.Frame(frame, bg=p["panel"])
        tools.grid(row=0, column=0, sticky="ew", padx=10, pady=(0, 6))
        self.button(tools, "+ Ruta", self.add_endpoint, kind="accent", small=True).pack(side="left")
        self.button(tools, "+ Grupo", self.add_group, kind="ghost", small=True).pack(side="left", padx=(4, 0))

        tk.Label(frame, text="FILTRAR RUTAS", bg=p["panel"], fg=p["faint"],
                 font=(self.sans, 8, "bold"), anchor="w").grid(
            row=1, column=0, sticky="ew", padx=10, pady=(0, 2))
        self.filter_var = tk.StringVar()
        filter_entry = ttk.Entry(frame, textvariable=self.filter_var, font=self.font_small)
        filter_entry.grid(row=2, column=0, sticky="ew", padx=10, pady=(0, 8))
        self.filter_var.trace_add("write", lambda *_: self._populate_endpoint_tree())
        self._filter_entry = filter_entry

        tree_box = tk.Frame(frame, bg=p["panel"])
        tree_box.grid(row=3, column=0, sticky="nsew", padx=(6, 0), pady=(0, 6))
        tree_box.columnconfigure(0, weight=1)
        tree_box.rowconfigure(0, weight=1)
        tree = ttk.Treeview(tree_box, show="tree", selectmode="browse")
        scroll = ttk.Scrollbar(tree_box, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        tree.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        tree.tag_configure("group", foreground=p["muted"], font=self.font_bold)
        tree.tag_configure("endpoint", foreground=p["text"], font=self.font_base)
        tree.tag_configure("secure", foreground=p["warn"], font=self.font_base)
        tree.bind("<<TreeviewSelect>>", self._on_endpoint_select)
        self.endpoint_tree = tree
        self._populate_endpoint_tree()

    def _populate_endpoint_tree(self) -> None:
        tree = getattr(self, "endpoint_tree", None)
        if tree is None or not tree.winfo_exists():
            return
        selected = self.state.get("selectedEndpointId", "")
        previous = self._rebuilding
        self._rebuilding = True
        try:
            tree.delete(*tree.get_children())
            project = self.current_project()
            needle = (self.filter_var.get() or "").lower().strip()
            endpoints = project["endpoints"]
            by_id = {ep["id"]: ep for ep in endpoints}

            def method_of(ep: dict) -> str:
                for verb in HTTP_METHODS:
                    if ep["methods"].get(verb, {}).get("enabled"):
                        return verb
                return "—"

            def insert_ep(ep: dict, parent: str, seen: set[str]) -> None:
                if ep["id"] in seen:
                    return
                seen.add(ep["id"])
                label = f"{method_of(ep)}   {ep['path']}"
                tags = ("secure",) if ep.get("requireToken") else ("endpoint",)
                tree.insert(parent, "end", iid=ep["id"], text=label, tags=tags, open=True)
                for child in endpoints:
                    if child.get("parentId") == ep["id"]:
                        insert_ep(child, ep["id"], seen)

            for group in project["groups"]:
                group_eps = [ep for ep in endpoints if ep.get("group") == group]
                if needle:
                    group_eps = [ep for ep in group_eps
                                 if needle in ep["path"].lower()
                                 or needle in (ep.get("description") or "").lower()]
                if not group_eps:
                    continue
                gid = f"group::{group}"
                tree.insert("", "end", iid=gid, text=f"{group}   {len(group_eps)}",
                            tags=("group",), open=True)
                roots = [ep for ep in group_eps
                         if not ep.get("parentId") or ep.get("parentId") not in by_id]
                seen: set[str] = set()
                for ep in roots:
                    insert_ep(ep, gid, seen)
                for ep in group_eps:
                    if ep["id"] not in seen:
                        insert_ep(ep, gid, seen)

            if selected and tree.exists(selected):
                tree.selection_set(selected)
                tree.see(selected)
            elif selected:
                project_eps = project["endpoints"]
                if project_eps:
                    first = project_eps[0]["id"]
                    tree.selection_set(first)
                    tree.see(first)
        finally:
            self._rebuilding = previous

    def _on_endpoint_select(self, _event=None) -> None:
        if self._rebuilding:
            return
        tree = getattr(self, "endpoint_tree", None)
        if tree is None:
            return
        selection = tree.selection()
        if not selection:
            return
        iid = selection[0]
        if iid.startswith("group::"):
            return
        project = self.current_project()
        if not any(ep["id"] == iid for ep in project["endpoints"]):
            return
        self.state["selectedEndpointId"] = iid
        self.store.set_active(project["id"], iid)
        self.state = self.store.snapshot()
        self._refresh_center()
        self._prefill_simulator(force=True)

    def _build_left_entities(self) -> None:
        p = self.palette
        frame = tk.Frame(self.left_content, bg=p["panel"])
        frame.grid(row=0, column=0, sticky="nsew")
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(2, weight=1)

        tools = tk.Frame(frame, bg=p["panel"])
        tools.grid(row=0, column=0, sticky="ew", padx=10, pady=(0, 6))
        self.button(tools, "+ Entidad", self.add_entity, kind="accent", small=True).pack(side="left")
        self.button(tools, "Eliminar", self.delete_entity, kind="ghost", small=True).pack(side="left", padx=(4, 0))

        tk.Label(frame, text="Selecciona una entidad para editar sus campos",
                 bg=p["panel"], fg=p["faint"], font=self.font_tiny, anchor="w",
                 padx=10, wraplength=260, justify="left").grid(row=1, column=0, sticky="ew", pady=(0, 6))

        box = tk.Frame(frame, bg=p["panel"])
        box.grid(row=2, column=0, sticky="nsew", padx=(6, 0), pady=(0, 6))
        box.columnconfigure(0, weight=1)
        box.rowconfigure(0, weight=1)
        tree = ttk.Treeview(box, show="tree", selectmode="browse")
        scroll = ttk.Scrollbar(box, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        tree.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        tree.tag_configure("entity", foreground=p["text"], font=self.font_base)
        project = self.current_project()
        for entity in project["entities"]:
            tree.insert("", "end", iid=entity["id"],
                        text=T("{name}   ·   {n} campos", name=entity['name'], n=len(entity['fields'])))
        tree.bind("<<TreeviewSelect>>", self._on_entity_select)
        self.entity_tree = tree
        if self.selected_entity_id and tree.exists(self.selected_entity_id):
            tree.selection_set(self.selected_entity_id)
            tree.see(self.selected_entity_id)
        elif project["entities"]:
            self.selected_entity_id = project["entities"][0]["id"]
            tree.selection_set(self.selected_entity_id)

    def _on_entity_select(self, _event=None) -> None:
        if self._rebuilding:
            return
        tree = getattr(self, "entity_tree", None)
        if tree is None:
            return
        selection = tree.selection()
        if selection:
            self.selected_entity_id = selection[0]
            self._refresh_center()

    def _build_left_security(self) -> None:
        p = self.palette
        frame = tk.Frame(self.left_content, bg=p["panel"])
        frame.pack(fill="both", expand=True, padx=12, pady=4)
        project = self.current_project()
        sec = project["security"]
        rows = [
            ("Token Bearer", sec["bearerToken"] or "—"),
            ("Cookie de rol", sec["cookieName"]),
            ("Invitado", "403 Forbidden" if sec["guestBehavior"] == "forbidden" else "Campos enmascarados"),
            ("Token global", "Obligatorio" if sec["globalTokenEnforce"] else "Opcional"),
            ("Servidor", f"localhost:{project['port']}"),
        ]
        for label, value in rows:
            box = tk.Frame(frame, bg=p["panel2"], highlightbackground=p["border"], highlightthickness=1)
            box.pack(fill="x", pady=3)
            tk.Label(box, text=T(label).upper(), bg=p["panel2"], fg=p["faint"],
                     font=(self.sans, 8, "bold"), anchor="w").pack(fill="x", padx=9, pady=(6, 0))
            tk.Label(box, text=value, bg=p["panel2"], fg=p["text"], font=self.font_small,
                     anchor="w", wraplength=250, justify="left").pack(fill="x", padx=9, pady=(0, 6))
        self.button(frame, "Cambiar puerto...", self.change_port, kind="ghost", small=True).pack(fill="x", pady=(10, 0))
        tk.Label(frame, text="La cookie se simula con X-SimAPI-Cookie para permitir pruebas desde el simulador.",
                 bg=p["panel"], fg=p["faint"], font=self.font_tiny, anchor="w",
                 wraplength=252, justify="left").pack(fill="x", pady=(8, 0))

    def _build_left_memory(self) -> None:
        p = self.palette
        frame = tk.Frame(self.left_content, bg=p["panel"])
        frame.grid(row=0, column=0, sticky="nsew")
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(1, weight=1)
        project = self.current_project()
        tk.Label(frame, text=T("{n} registros en total", n=sum(len(v) for v in project['memory'].values())),
                 bg=p["panel"], fg=p["muted"], font=self.font_small, anchor="w",
                 padx=10).grid(row=0, column=0, sticky="ew", pady=(0, 6))
        box = tk.Frame(frame, bg=p["panel"])
        box.grid(row=1, column=0, sticky="nsew", padx=(6, 0), pady=(0, 6))
        box.columnconfigure(0, weight=1)
        box.rowconfigure(0, weight=1)
        tree = ttk.Treeview(box, show="tree", selectmode="browse")
        scroll = ttk.Scrollbar(box, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        tree.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        for entity in project["entities"]:
            count = len(project["memory"].get(entity["id"], []))
            tree.insert("", "end", iid=entity["id"], text=T("{name}   ·   {n} registros", name=entity['name'], n=count))
        tree.bind("<<TreeviewSelect>>", self._on_memory_entity_select)
        self.memory_tree = tree
        if self.selected_entity_id and tree.exists(self.selected_entity_id):
            tree.selection_set(self.selected_entity_id)
            tree.see(self.selected_entity_id)
        elif project["entities"]:
            self.selected_entity_id = project["entities"][0]["id"]
            tree.selection_set(self.selected_entity_id)

    def _on_memory_entity_select(self, _event=None) -> None:
        if self._rebuilding:
            return
        tree = getattr(self, "memory_tree", None)
        if tree is None:
            return
        selection = tree.selection()
        if selection:
            self.selected_entity_id = selection[0]
            self._refresh_center()

    # ------------------------------------------------------------------
    # Zona central
    # ------------------------------------------------------------------
    def _build_center_host(self) -> None:
        p = self.palette
        self.center_host = tk.Frame(self.center, bg=p["bg"])
        self.center_host.grid(row=0, column=0, sticky="nsew")
        self.center_host.rowconfigure(0, weight=1)
        self.center_host.columnconfigure(0, weight=1)

    def _refresh_center(self) -> None:
        if self._rebuilding or not hasattr(self, "center_host"):
            return
        self._rebuilding = True
        try:
            for child in self.center_host.winfo_children():
                child.destroy()
            if self.tab == "endpoints":
                self._build_endpoint_center()
            elif self.tab == "entities":
                self._build_entity_center()
            elif self.tab == "security":
                self._build_security_center()
            else:
                self._build_memory_center()
        finally:
            self._rebuilding = False
        translate_widgets(self.center_host)

    # ------------------------------------------------------------------
    # Editor de endpoints
    # ------------------------------------------------------------------
    def _build_endpoint_center(self) -> None:
        project = self.current_project()
        endpoint = self.current_endpoint()
        if endpoint is None:
            self._empty_center(T("Este proyecto no tiene rutas"), T("Crea una ruta con el boton + Ruta."))
            return
        self.method_verb = self.method_verb if self.method_verb in endpoint["methods"] else "GET"
        self.method_draft = copy.deepcopy(endpoint["methods"])

        canvas, body = self.scroll_area(self.center_host)
        wrap = tk.Frame(body, bg=self.c("bg"))
        wrap.pack(fill="both", expand=True, padx=26, pady=22)

        p = self.palette
        tk.Label(wrap, text=T("{group}   //   RECURSO PRINCIPAL", group=endpoint['group'].upper()),
                 bg=p["bg"], fg=p["muted"], font=(self.sans, 8, "bold"), anchor="w").pack(fill="x")
        title_row = tk.Frame(wrap, bg=p["bg"])
        title_row.pack(fill="x", pady=(2, 12))
        tk.Label(title_row, text=endpoint["path"], bg=p["bg"], fg=p["text"],
                 font=self.font_h1, anchor="w").pack(side="left")
        actions = tk.Frame(title_row, bg=p["bg"])
        actions.pack(side="right")
        self.button(actions, "Eliminar", self.delete_endpoint, kind="ghost", small=True).pack(side="right", padx=(6, 0))
        self.button(actions, "Guardar cambios", self.save_endpoint, kind="accent", small=True).pack(side="right")

        card, inner = self.card(wrap, "1. Definicion de ruta y metodos",
                                "Ruta, agrupador logico, entidad vinculada y ruta padre.")
        card.pack(fill="x", pady=(0, 12))
        inner.columnconfigure(1, weight=1)
        inner.columnconfigure(3, weight=1)

        self.path_var = tk.StringVar(value=endpoint["path"])
        self.desc_var = tk.StringVar(value=endpoint.get("description") or "")
        self.group_var = tk.StringVar(value=endpoint["group"])
        no_entity = T("Sin entidad")
        entity_names = [no_entity] + [e["name"] for e in project["entities"]]
        self.entity_choice_map = {no_entity: ""}
        for entity in project["entities"]:
            self.entity_choice_map[entity["name"]] = entity["id"]
        selected_entity = next((e["name"] for e in project["entities"] if e["id"] == endpoint.get("entityId")), no_entity)
        self.entity_var = tk.StringVar(value=selected_entity)

        no_parent = T("Sin ruta padre")
        parent_names = [no_parent]
        self.parent_choice_map = {no_parent: None}
        for candidate in project["endpoints"]:
            if candidate["id"] == endpoint["id"]:
                continue
            label = f"{candidate['path']}   ({candidate['group']})"
            parent_names.append(label)
            self.parent_choice_map[label] = candidate["id"]
        selected_parent = next((label for label, pid in self.parent_choice_map.items()
                                if pid == endpoint.get("parentId")), no_parent)
        self.parent_var = tk.StringVar(value=selected_parent)

        self._form_row(inner, 0, "Ruta URL", self.entry(inner, self.path_var, font=self.font_mono))
        group_combo = ttk.Combobox(inner, textvariable=self.group_var, values=project["groups"],
                                   state="readonly", font=self.font_base)
        self._form_row(inner, 0, "Agrupador logico", group_combo, column=2)
        entity_combo = ttk.Combobox(inner, textvariable=self.entity_var, values=entity_names,
                                    state="readonly", font=self.font_base)
        self._form_row(inner, 1, "Entidad vinculada", entity_combo)
        parent_combo = ttk.Combobox(inner, textvariable=self.parent_var, values=parent_names,
                                     state="readonly", font=self.font_base)
        self._form_row(inner, 1, "Ruta padre", parent_combo, column=2)
        desc_entry = self.entry(inner, self.desc_var)
        self._form_row(inner, 2, "Descripcion", desc_entry, column=0, colspan=3)

        card, inner = self.card(wrap, "2. Verbos y respuesta",
                                "Configura cada metodo por separado. Los cambios se aplican al guardar.")
        card.pack(fill="x", pady=(0, 12))
        method_bar = tk.Frame(inner, bg=self.c("card"))
        method_bar.pack(fill="x", pady=(0, 10))
        self.method_buttons: dict[str, tk.Button] = {}
        for verb in HTTP_METHODS:
            enabled = bool(self.method_draft.get(verb, {}).get("enabled"))
            btn = tk.Button(method_bar, text=verb, command=lambda v=verb: self._select_method(v),
                            relief="flat", bd=0, font=(self.sans, 10, "bold"), padx=14, pady=7,
                            cursor="hand2", highlightthickness=0)
            btn.pack(side="left", padx=(0, 4))
            self.method_buttons[verb] = btn
        self._style_method_buttons()
        self.method_form = tk.Frame(inner, bg=self.c("card"))
        self.method_form.pack(fill="x")
        self._render_method_form()

        card, inner = self.card(wrap, "3. Entidad y memoria",
                                "Vista previa de los datos que devolvera la fuente «memoria».")
        card.pack(fill="x", pady=(0, 12))
        entity = next((e for e in project["entities"] if e["id"] == endpoint.get("entityId")), None)
        if entity:
            fields = ", ".join(f"{f['name']}:{f['type']}" for f in entity["fields"])
            self.label(inner, T("{name}  ·  {n} campos", name=entity['name'], n=len(entity['fields'])), fg=self.c("text"),
                       bg=self.c("card"), font=self.font_bold).pack(fill="x")
            self.label(inner, fields, fg=self.c("muted"), bg=self.c("card"),
                       font=self.font_small, wraplength=760, justify="left").pack(fill="x", pady=(2, 8))
            records = project["memory"].get(entity["id"], [])
            preview = self.textbox(inner, height=7)
            preview.insert("1.0", pretty_json(records[:2] if records else sample_object(entity)))
            preview.configure(state="disabled")
            preview.pack(fill="x")
        else:
            self.label(inner, "Esta ruta no tiene una entidad vinculada: la fuente de memoria no esta disponible.",
                       fg=self.c("muted"), bg=self.c("card"), wraplength=760, justify="left").pack(fill="x")

        card, inner = self.card(wrap, "4. Seguridad de la ruta",
                                "Se combina con la configuracion global del proyecto.")
        card.pack(fill="x", pady=(0, 18))
        self.require_token_var = tk.BooleanVar(value=bool(endpoint.get("requireToken")))
        self.cookie_role_var = tk.BooleanVar(value=bool(endpoint.get("checkCookieRole")))
        self.checkbox(inner, "Exigir Bearer Token en esta ruta", self.require_token_var).pack(fill="x", pady=2)
        self.checkbox(inner, "Comprobar cookie de rol (cliente / editor / invitado)", self.cookie_role_var).pack(fill="x", pady=2)
        self.label(inner, "El token global del proyecto se configura en la pestana Seguridad.",
                   fg=self.c("faint"), bg=self.c("card"), font=self.font_tiny).pack(fill="x", pady=(6, 0))

    def _form_row(self, parent: tk.Misc, row: int, label: str, widget: tk.Widget,
                  column: int = 0, colspan: int = 1) -> None:
        col = column
        tk.Label(parent, text=T(label).upper(), bg=self.c("card"), fg=self.c("muted"),
                 font=(self.sans, 8, "bold"), anchor="w").grid(
            row=row, column=col, sticky="w", padx=(0, 8), pady=6)
        widget.grid(row=row, column=col + 1, columnspan=colspan, sticky="ew", padx=(0, 18), pady=6)

    def _style_method_buttons(self) -> None:
        p = self.palette
        for verb, btn in getattr(self, "method_buttons", {}).items():
            enabled = bool(self.method_draft.get(verb, {}).get("enabled"))
            active = verb == self.method_verb
            if active:
                btn.configure(bg=p["accent"], fg=p["accent_text"],
                              activebackground=p["accent"], activeforeground=p["accent_text"],
                              relief="flat")
            elif enabled:
                btn.configure(bg=p["panel2"], fg=p["text"],
                              activebackground=p["accent_soft"], activeforeground=p["text"])
            else:
                btn.configure(bg=p["panel"], fg=p["faint"],
                              activebackground=p["panel2"], activeforeground=p["muted"])
            if self.is_win95():
                btn.configure(relief="sunken" if active else "raised", bd=2)

    def _select_method(self, verb: str) -> None:
        if verb == self.method_verb:
            return
        self._flush_method_form()
        self.method_verb = verb
        self._style_method_buttons()
        self._render_method_form()

    def _render_method_form(self) -> None:
        if not hasattr(self, "method_form") or not self.method_form.winfo_exists():
            return
        for child in self.method_form.winfo_children():
            child.destroy()
        p = self.palette
        cfg = self.method_draft.get(self.method_verb, {})
        top = tk.Frame(self.method_form, bg=p["card"])
        top.pack(fill="x", pady=(0, 8))
        self.method_enabled_var = tk.BooleanVar(value=bool(cfg.get("enabled")))
        self.checkbox(top, T("Habilitar {verb}", verb=self.method_verb), self.method_enabled_var).pack(side="left")

        tk.Label(top, text="ESTADO", bg=p["card"], fg=p["muted"],
                 font=(self.sans, 8, "bold")).pack(side="left", padx=(20, 6))
        self.method_status_var = tk.StringVar(value=str(cfg.get("status", 200)))
        status_combo = ttk.Combobox(top, textvariable=self.method_status_var, state="readonly",
                                    values=[str(code) for code in STATUS_CODES], width=6,
                                    font=self.font_base)
        status_combo.pack(side="left")

        tk.Label(top, text="FUENTE", bg=p["card"], fg=p["muted"],
                 font=(self.sans, 8, "bold")).pack(side="left", padx=(18, 6))
        source_label = T("Memoria") if cfg.get("source", "memory") == "memory" else T("Fijo (hardcoded)")
        self.method_source_var = tk.StringVar(value=source_label)
        source_combo = ttk.Combobox(top, textvariable=self.method_source_var, state="readonly",
                                    values=[T("Memoria"), T("Fijo (hardcoded)")], width=16,
                                    font=self.font_base)
        source_combo.pack(side="left")

        self.method_body_text = self.textbox(self.method_form, height=7)
        self.method_body_text.insert("1.0", cfg.get("body") or "{}")
        self.method_body_text.pack(fill="x", pady=(4, 0))
        tk.Label(self.method_form,
                 text="Cuerpo de respuesta fijo. Si la fuente es «Memoria», el servidor devuelve los registros de la entidad.",
                 bg=p["card"], fg=p["faint"], font=self.font_tiny, anchor="w").pack(fill="x", pady=(4, 0))

    def _flush_method_form(self) -> None:
        if not hasattr(self, "method_body_text") or not self.method_body_text.winfo_exists():
            return
        try:
            status = int(self.method_status_var.get())
        except (TypeError, ValueError):
            status = 200
        if status not in STATUS_CODES:
            status = 200
        self.method_draft[self.method_verb] = {
            "enabled": bool(self.method_enabled_var.get()),
            "status": status,
            "source": "memory" if self.method_source_var.get() == T("Memoria") else "hardcoded",
            "body": self.method_body_text.get("1.0", "end-1c"),
        }

    def save_endpoint(self) -> None:
        project = self.current_project()
        endpoint = self.current_endpoint()
        if endpoint is None:
            return
        self._flush_method_form()
        endpoint["path"] = (self.path_var.get().strip() or "/ruta").replace(" ", "-")
        if not endpoint["path"].startswith("/"):
            endpoint["path"] = "/" + endpoint["path"]
        endpoint["group"] = self.group_var.get() or project["groups"][0]
        endpoint["description"] = self.desc_var.get().strip()
        endpoint["entityId"] = self.entity_choice_map.get(self.entity_var.get(), "")
        endpoint["parentId"] = self.parent_choice_map.get(self.parent_var.get())
        endpoint["requireToken"] = bool(self.require_token_var.get())
        endpoint["checkCookieRole"] = bool(self.cookie_role_var.get())
        endpoint["methods"] = copy.deepcopy(self.method_draft)
        self._commit()
        self.set_status(T("Ruta {path} guardada.", path=endpoint['path']))
        self._refresh_all()

    def add_endpoint(self) -> None:
        project = self.current_project()
        group = project["groups"][0] if project["groups"] else "General"
        base = "/nueva-ruta"
        existing = {ep["path"] for ep in project["endpoints"]}
        path = base
        index = 2
        while path in existing:
            path = f"{base}-{index}"
            index += 1
        endpoint = {
            "id": f"ep-{uuid.uuid4().hex[:8]}",
            "parentId": None,
            "group": group,
            "path": path,
            "description": "Nueva ruta simulada",
            "entityId": "",
            "requireToken": False,
            "checkCookieRole": False,
            "methods": {
                "GET": {"enabled": True, "status": 200, "source": "hardcoded",
                        "body": json.dumps({"estado": "activo"}, ensure_ascii=False, indent=2)},
                "POST": {"enabled": False, "status": 201, "source": "hardcoded", "body": "{}"},
                "PUT": {"enabled": False, "status": 200, "source": "hardcoded", "body": "{}"},
                "DELETE": {"enabled": False, "status": 204, "source": "hardcoded", "body": "{}"},
            },
        }
        project["endpoints"].append(endpoint)
        self.state["selectedEndpointId"] = endpoint["id"]
        self._commit()
        self.set_status(T("Ruta {path} creada.", path=path))
        self._refresh_all()

    def delete_endpoint(self) -> None:
        project = self.current_project()
        endpoint = self.current_endpoint()
        if endpoint is None:
            return
        if not messagebox.askyesno(T("Eliminar ruta"), T("¿Eliminar la ruta {path}?", path=endpoint['path']), parent=self.root):
            return
        project["endpoints"] = [ep for ep in project["endpoints"] if ep["id"] != endpoint["id"]]
        for ep in project["endpoints"]:
            if ep.get("parentId") == endpoint["id"]:
                ep["parentId"] = None
        if project["endpoints"]:
            self.state["selectedEndpointId"] = project["endpoints"][0]["id"]
        self._commit()
        self.set_status(T("Ruta eliminada."))
        self._refresh_all()

    def add_group(self) -> None:
        project = self.current_project()
        name = self.ask_text(T("Nuevo agrupador"), T("Nombre del agrupador logico:"), T("General"))
        if not name:
            return
        name = name.strip()
        if name and name not in project["groups"]:
            project["groups"].append(name)
            self._commit()
            self.set_status(T("Agrupador «{name}» creado.", name=name))
            self._refresh_all()

    # ------------------------------------------------------------------
    # Editor de entidades
    # ------------------------------------------------------------------
    def _build_entity_center(self) -> None:
        project = self.current_project()
        entity = self.current_entity()
        if entity is None:
            self._empty_center(T("Sin entidades"), T("Crea una entidad con el boton + Entidad."))
            return
        canvas, body = self.scroll_area(self.center_host)
        wrap = tk.Frame(body, bg=self.c("bg"))
        wrap.pack(fill="both", expand=True, padx=26, pady=22)
        p = self.palette
        tk.Label(wrap, text="ENTIDADES Y ESQUEMAS   //   MODELO DE DATOS",
                 bg=p["bg"], fg=p["muted"], font=(self.sans, 8, "bold"), anchor="w").pack(fill="x")
        title_row = tk.Frame(wrap, bg=p["bg"])
        title_row.pack(fill="x", pady=(2, 12))
        tk.Label(title_row, text=entity["name"], bg=p["bg"], fg=p["text"],
                 font=self.font_h1, anchor="w").pack(side="left")
        actions = tk.Frame(title_row, bg=p["bg"])
        actions.pack(side="right")
        self.button(actions, "Guardar entidad", self.save_entity, kind="accent", small=True).pack(side="right")

        card, inner = self.card(wrap, "1. Identidad de la entidad",
                                "El nombre se usa para agrupar los registros en memoria.")
        card.pack(fill="x", pady=(0, 12))
        inner.columnconfigure(1, weight=1)
        self.entity_name_var = tk.StringVar(value=entity["name"])
        self._form_row(inner, 0, "Nombre", self.entry(inner, self.entity_name_var))

        card, inner = self.card(wrap, "2. Campos del esquema",
                                "El orden define como se generan los registros de ejemplo.")
        card.pack(fill="x", pady=(0, 12))
        self.entity_field_rows = []
        header = tk.Frame(inner, bg=self.c("card"))
        header.pack(fill="x", pady=(0, 4))
        tk.Label(header, text="NOMBRE DEL CAMPO", bg=self.c("card"), fg=self.c("muted"),
                 font=(self.sans, 8, "bold"), anchor="w", width=34).pack(side="left")
        tk.Label(header, text="TIPO", bg=self.c("card"), fg=self.c("muted"),
                 font=(self.sans, 8, "bold"), anchor="w", width=16).pack(side="left", padx=(8, 0))
        fields_box = tk.Frame(inner, bg=self.c("card"))
        fields_box.pack(fill="x")
        for field in entity["fields"]:
            self._add_field_row(fields_box, field["name"], field["type"])
        bottom = tk.Frame(inner, bg=self.c("card"))
        bottom.pack(fill="x", pady=(10, 0))
        self.button(bottom, "+ Añadir campo", lambda: self._add_field_row(fields_box, "", "String"),
                    kind="ghost", small=True).pack(side="left")

        card, inner = self.card(wrap, "3. Datos de ejemplo",
                                "Vista previa generada a partir del esquema y de la memoria actual.")
        card.pack(fill="x", pady=(0, 18))
        records = project["memory"].get(entity["id"], [])
        preview = self.textbox(inner, height=9)
        preview.insert("1.0", pretty_json(records if records else sample_object(entity)))
        preview.configure(state="disabled")
        preview.pack(fill="x")

    def _add_field_row(self, parent: tk.Misc, name: str, ftype: str) -> None:
        row = tk.Frame(parent, bg=self.c("card"))
        row.pack(fill="x", pady=2)
        name_var = tk.StringVar(value=name)
        type_var = tk.StringVar(value=ftype if ftype in FIELD_TYPES else "String")
        name_entry = ttk.Entry(row, textvariable=name_var, font=self.font_mono)
        name_entry.pack(side="left", fill="x", expand=True)
        type_combo = ttk.Combobox(row, textvariable=type_var, values=list(FIELD_TYPES),
                                  state="readonly", width=14, font=self.font_base)
        type_combo.pack(side="left", padx=(8, 8))
        remove = self.button(row, "Quitar", lambda: self._remove_field_row(row), kind="ghost", small=True)
        remove.pack(side="right")
        self.entity_field_rows.append((name_entry, type_combo))
        row._name_var = name_var  # type: ignore[attr-defined]
        row._type_var = type_var  # type: ignore[attr-defined]

    def _remove_field_row(self, row: tk.Frame) -> None:
        if len(self.entity_field_rows) <= 1:
            self.set_status(T("La entidad necesita al menos un campo."))
            return
        for index, (entry, _combo) in enumerate(self.entity_field_rows):
            if entry.master is row:
                self.entity_field_rows.pop(index)
                break
        row.destroy()

    def save_entity(self) -> None:
        project = self.current_project()
        entity = self.current_entity()
        if entity is None:
            return
        name = self.entity_name_var.get().strip()
        if not name:
            messagebox.showwarning(T("Entidad sin nombre"), T("Escribe un nombre para la entidad."), parent=self.root)
            return
        fields = []
        for entry, combo in self.entity_field_rows:
            field_name = entry.get().strip().replace(" ", "_")
            if not field_name:
                continue
            fields.append({"name": field_name, "type": combo.get()})
        if not fields:
            messagebox.showwarning(T("Esquema vacio"), T("La entidad necesita al menos un campo."), parent=self.root)
            return
        entity["name"] = name
        entity["fields"] = fields
        self._commit()
        self.set_status(T("Entidad {name} guardada.", name=name))
        self._refresh_all()

    def add_entity(self) -> None:
        project = self.current_project()
        name = self.ask_text(T("Nueva entidad"), T("Nombre de la entidad:"), T("Entidad"))
        if not name:
            return
        entity = {
            "id": f"ent-{uuid.uuid4().hex[:8]}",
            "name": name.strip(),
            "fields": [{"name": "id", "type": "Int"}, {"name": "nombre", "type": "String"}],
        }
        project["entities"].append(entity)
        project["memory"][entity["id"]] = [sample_object(entity, 0)]
        self.selected_entity_id = entity["id"]
        self._commit()
        self.set_status(T("Entidad {name} creada.", name=entity['name']))
        self._refresh_all()

    def delete_entity(self) -> None:
        project = self.current_project()
        entity = self.current_entity()
        if entity is None:
            return
        if not messagebox.askyesno(
            T("Eliminar entidad"),
            T("¿Eliminar «{name}» y sus registros en memoria?\nLas rutas vinculadas quedaran sin entidad.",
              name=entity['name']),
            parent=self.root,
        ):
            return
        project["entities"] = [e for e in project["entities"] if e["id"] != entity["id"]]
        project["memory"].pop(entity["id"], None)
        for endpoint in project["endpoints"]:
            if endpoint.get("entityId") == entity["id"]:
                endpoint["entityId"] = ""
        remaining = project["entities"]
        self.selected_entity_id = remaining[0]["id"] if remaining else ""
        self._commit()
        self.set_status(T("Entidad eliminada."))
        self._refresh_all()

    # ------------------------------------------------------------------
    # Editor de seguridad
    # ------------------------------------------------------------------
    def _build_security_center(self) -> None:
        project = self.current_project()
        sec = project["security"]
        canvas, body = self.scroll_area(self.center_host)
        wrap = tk.Frame(body, bg=self.c("bg"))
        wrap.pack(fill="both", expand=True, padx=26, pady=22)
        p = self.palette
        tk.Label(wrap, text="SEGURIDAD Y COOKIES   //   POLITICA DEL PROYECTO",
                 bg=p["bg"], fg=p["muted"], font=(self.sans, 8, "bold"), anchor="w").pack(fill="x")
        title_row = tk.Frame(wrap, bg=p["bg"])
        title_row.pack(fill="x", pady=(2, 12))
        tk.Label(title_row, text="Seguridad del mock", bg=p["bg"], fg=p["text"],
                 font=self.font_h1, anchor="w").pack(side="left")
        self.button(title_row, "Guardar seguridad", self.save_security, kind="accent", small=True).pack(side="right")

        card, inner = self.card(wrap, "1. Bearer Token",
                                "Token que el servidor acepta en la cabecera Authorization.")
        card.pack(fill="x", pady=(0, 12))
        inner.columnconfigure(1, weight=1)
        self.token_var = tk.StringVar(value=sec["bearerToken"])
        self.token_entry = self.entry(inner, self.token_var, font=self.font_mono)
        self._form_row(inner, 0, "Token", self.token_entry)
        self.global_token_var = tk.BooleanVar(value=bool(sec["globalTokenEnforce"]))
        self.checkbox(inner, "Exigir este token en todas las rutas del proyecto",
                      self.global_token_var).grid(row=1, column=0, columnspan=4, sticky="w", pady=(6, 0))

        card, inner = self.card(wrap, "2. Cookie de rol",
                                "Rol simulado para las rutas que activan la comprobacion de cookie.")
        card.pack(fill="x", pady=(0, 12))
        inner.columnconfigure(1, weight=1)
        inner.columnconfigure(3, weight=1)
        self.cookie_name_var = tk.StringVar(value=sec["cookieName"])
        self._form_row(inner, 0, "Nombre de cookie", self.entry(inner, self.cookie_name_var, font=self.font_mono))
        tk.Label(inner, text="ROL DE INVITADO", bg=p["card"], fg=p["muted"],
                 font=(self.sans, 8, "bold"), anchor="w").grid(row=0, column=2, sticky="w", padx=(0, 8), pady=6)
        self.guest_var = tk.StringVar(value=sec["guestBehavior"])
        guest_combo = ttk.Combobox(inner, textvariable=self.guest_var, state="readonly",
                                   values=["forbidden", "masked"], font=self.font_base)
        guest_combo.grid(row=0, column=3, sticky="ew", pady=6)
        self.label(inner, "forbidden = 403 Forbidden   ·   masked = oculta los campos de correo",
                   fg=self.c("faint"), bg=self.c("card"), font=self.font_tiny).grid(
            row=1, column=0, columnspan=4, sticky="w", pady=(4, 0))

        card, inner = self.card(wrap, "3. Como probarlo",
                                "Comandos de ejemplo contra el servidor activo.")
        card.pack(fill="x", pady=(0, 12))
        commands = (
            f"curl http://127.0.0.1:{project['port']}/usuarios\n"
            f"curl http://127.0.0.1:{project['port']}/usuarios \\\n"
            f"  -H \"Authorization: Bearer {sec['bearerToken']}\"\n"
            f"curl http://127.0.0.1:{project['port']}/usuarios \\\n"
            f"  -H \"X-SimAPI-Cookie: {sec['cookieName']}=invitado\""
        )
        box = self.textbox(inner, height=8)
        box.insert("1.0", commands)
        box.configure(state="disabled")
        box.pack(fill="x")

        card, inner = self.card(wrap, "4. Servidor del proyecto",
                                "El puerto se puede cambiar sin reiniciar la aplicacion.")
        card.pack(fill="x", pady=(0, 18))
        row = tk.Frame(inner, bg=self.c("card"))
        row.pack(fill="x")
        self.label(row, T("Escucha en http://{host}:{port}", host=self.host, port=project['port']),
                   fg=self.c("text"), bg=self.c("card"), font=self.font_bold).pack(side="left")
        self.button(row, "Cambiar puerto...", self.change_port, kind="ghost", small=True).pack(side="right")
        self.button(row, "Iniciar / detener", self.toggle_server, kind="ghost", small=True).pack(side="right", padx=(0, 6))

    def save_security(self) -> None:
        project = self.current_project()
        token = self.token_var.get().strip()
        if not token:
            messagebox.showwarning(T("Token vacio"), T("El token Bearer no puede estar vacio."), parent=self.root)
            return
        project["security"]["bearerToken"] = token
        project["security"]["globalTokenEnforce"] = bool(self.global_token_var.get())
        project["security"]["cookieName"] = self.cookie_name_var.get().strip().replace(" ", "_") or "simapi_role"
        project["security"]["guestBehavior"] = self.guest_var.get() if self.guest_var.get() in ("forbidden", "masked") else "forbidden"
        self._commit()
        self.set_status(T("Politica de seguridad guardada."))
        if hasattr(self, "sim_token_var"):
            self.sim_token_var.set(token)
        self._refresh_all()

    # ------------------------------------------------------------------
    # Memoria en vivo
    # ------------------------------------------------------------------
    def _build_memory_center(self) -> None:
        project = self.current_project()
        entity = self.current_entity()
        if entity is None:
            self._empty_center(T("Sin entidades en memoria"), T("Crea una entidad para almacenar registros."))
            return
        canvas, body = self.scroll_area(self.center_host)
        wrap = tk.Frame(body, bg=self.c("bg"))
        wrap.pack(fill="both", expand=True, padx=26, pady=22)
        p = self.palette
        records = project["memory"].get(entity["id"], [])
        tk.Label(wrap, text="MEMORIA EN VIVO   //   DATOS DEL MOCK",
                 bg=p["bg"], fg=p["muted"], font=(self.sans, 8, "bold"), anchor="w").pack(fill="x")
        title_row = tk.Frame(wrap, bg=p["bg"])
        title_row.pack(fill="x", pady=(2, 12))
        tk.Label(title_row, text=entity["name"], bg=p["bg"], fg=p["text"],
                 font=self.font_h1, anchor="w").pack(side="left")
        self.label(title_row, T("{n} registros", n=len(records)), fg=p["muted"], bg=p["bg"],
                   font=self.font_small).pack(side="left", padx=(12, 0), pady=(8, 0))
        actions = tk.Frame(title_row, bg=p["bg"])
        actions.pack(side="right")
        self.button(actions, "Reiniciar", self.reset_memory, kind="ghost", small=True).pack(side="right", padx=(6, 0))
        self.button(actions, "Vaciar", self.clear_memory, kind="ghost", small=True).pack(side="right", padx=(6, 0))
        self.button(actions, "+ Registro", self.add_memory_record, kind="accent", small=True).pack(side="right")

        card, inner = self.card(wrap, "Registros almacenados",
                                "Los cambios se aplican al instante en el servidor simulado.")
        card.pack(fill="x", pady=(0, 12))
        inner.columnconfigure(0, weight=2, minsize=230)
        inner.columnconfigure(1, weight=3)
        inner.rowconfigure(0, weight=1)

        list_box = tk.Frame(inner, bg=self.c("card"))
        list_box.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        list_box.columnconfigure(0, weight=1)
        list_box.rowconfigure(0, weight=1)
        tree = ttk.Treeview(list_box, show="tree", selectmode="browse", height=10)
        scroll = ttk.Scrollbar(list_box, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        tree.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        for index, record in enumerate(records):
            summary = ", ".join(f"{k}={v}" for k, v in list(record.items())[:2])
            tree.insert("", "end", iid=str(index), text=f"#{index + 1}   {summary}")
        tree.bind("<<TreeviewSelect>>", self._on_record_select)
        self.record_tree = tree

        editor_box = tk.Frame(inner, bg=self.c("card"))
        editor_box.grid(row=0, column=1, sticky="nsew")
        editor_box.columnconfigure(0, weight=1)
        editor_box.rowconfigure(0, weight=1)
        self.record_text = self.textbox(editor_box, height=10)
        self.record_text.grid(row=0, column=0, sticky="nsew")
        buttons = tk.Frame(editor_box, bg=self.c("card"))
        buttons.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        self.button(buttons, "Guardar registro", self.save_memory_record, kind="accent", small=True).pack(side="right")
        self.button(buttons, "Eliminar registro", self.delete_memory_record, kind="ghost", small=True).pack(side="right", padx=(0, 6))
        self.record_text.insert("1.0", pretty_json(records[0]) if records else "{\n  \n}")

        card, inner = self.card(wrap, "Esquema de la entidad",
                                "Referencia rapida de los campos disponibles.")
        card.pack(fill="x", pady=(0, 18))
        self.label(inner, ", ".join(f"{f['name']}: {f['type']}" for f in entity["fields"]),
                   fg=self.c("muted"), bg=self.c("card"), font=self.font_small,
                   wraplength=760, justify="left").pack(fill="x")

    def _on_record_select(self, _event=None) -> None:
        if self._rebuilding:
            return
        tree = getattr(self, "record_tree", None)
        if tree is None:
            return
        selection = tree.selection()
        if not selection:
            return
        try:
            index = int(selection[0])
        except ValueError:
            return
        entity = self.current_entity()
        if entity is None:
            return
        records = self.current_project()["memory"].get(entity["id"], [])
        if 0 <= index < len(records):
            self.record_text.delete("1.0", "end")
            self.record_text.insert("1.0", pretty_json(records[index]))

    def _selected_record_index(self) -> int | None:
        tree = getattr(self, "record_tree", None)
        if tree is None:
            return None
        selection = tree.selection()
        if not selection:
            return None
        try:
            return int(selection[0])
        except ValueError:
            return None

    def save_memory_record(self) -> None:
        entity = self.current_entity()
        index = self._selected_record_index()
        if entity is None or index is None:
            self.set_status(T("Selecciona un registro para guardarlo."))
            return
        try:
            record = json.loads(self.record_text.get("1.0", "end-1c"))
        except json.JSONDecodeError as exc:
            messagebox.showwarning(T("JSON invalido"), T("No se pudo interpretar el registro:\n{exc}", exc=str(exc)), parent=self.root)
            return
        if not isinstance(record, dict):
            messagebox.showwarning(T("Registro invalido"), T("El registro debe ser un objeto JSON."), parent=self.root)
            return
        self._save_named_draft()
        project_id = self.current_project()["id"]
        entity_id = entity["id"]

        def mutate(proj: dict) -> None:
            records = proj["memory"].setdefault(entity_id, [])
            if 0 <= index < len(records):
                records[index] = record

        self.store.mutate_project(project_id, mutate)
        self.state = self.store.snapshot()
        self._check_save_error()
        self.set_status(T("Registro actualizado."))
        self._refresh_all()

    def add_memory_record(self) -> None:
        entity = self.current_entity()
        if entity is None:
            return
        self._save_named_draft()
        project_id = self.current_project()["id"]
        entity_id = entity["id"]

        def mutate(proj: dict) -> int:
            records = proj["memory"].setdefault(entity_id, [])
            records.append(sample_object(entity, len(records)))
            return len(records) - 1

        index = self.store.mutate_project(project_id, mutate)
        self.state = self.store.snapshot()
        self._check_save_error()
        self.set_status(T("Registro añadido a la memoria."))
        self._refresh_all()
        tree = getattr(self, "record_tree", None)
        if tree is not None and tree.exists(str(index)):
            tree.selection_set(str(index))
            tree.see(str(index))

    def delete_memory_record(self) -> None:
        entity = self.current_entity()
        index = self._selected_record_index()
        if entity is None or index is None:
            self.set_status(T("Selecciona un registro para eliminarlo."))
            return
        self._save_named_draft()
        project_id = self.current_project()["id"]
        entity_id = entity["id"]

        def mutate(proj: dict) -> None:
            records = proj["memory"].setdefault(entity_id, [])
            if 0 <= index < len(records):
                records.pop(index)

        self.store.mutate_project(project_id, mutate)
        self.state = self.store.snapshot()
        self._check_save_error()
        self.set_status(T("Registro eliminado."))
        self._refresh_all()

    def clear_memory(self) -> None:
        entity = self.current_entity()
        if entity is None:
            return
        if not messagebox.askyesno(T("Vaciar entidad"), T("¿Vaciar todos los registros de «{name}»?", name=entity['name']), parent=self.root):
            return
        self._save_named_draft()
        project_id = self.current_project()["id"]
        entity_id = entity["id"]

        def mutate(proj: dict) -> None:
            proj["memory"][entity_id] = []

        self.store.mutate_project(project_id, mutate)
        self.state = self.store.snapshot()
        self._check_save_error()
        self.set_status(T("Entidad vaciada."))
        self._refresh_all()

    def reset_memory(self) -> None:
        project = self.current_project()
        if not messagebox.askyesno(
            T("Reiniciar memoria"),
            T("¿Restaurar los datos de ejemplo de «{name}»?", name=project['name']),
            parent=self.root,
        ):
            return
        self._save_named_draft()
        self.store.reset_memory(project["id"])
        self.state = self.store.snapshot()
        self._check_save_error()
        self.set_status(T("Memoria restaurada a los valores de ejemplo."))
        self._refresh_all()

    def _empty_center(self, title: str, subtitle: str) -> None:
        frame = tk.Frame(self.center_host, bg=self.c("bg"))
        frame.pack(fill="both", expand=True)
        box = tk.Frame(frame, bg=self.c("bg"))
        box.place(relx=0.5, rely=0.42, anchor="center")
        tk.Label(box, text=title, bg=self.c("bg"), fg=self.c("text"),
                 font=self.font_title).pack()
        tk.Label(box, text=subtitle, bg=self.c("bg"), fg=self.c("muted"),
                 font=self.font_small).pack(pady=(4, 0))

    # ------------------------------------------------------------------
    # Simulador HTTP
    # ------------------------------------------------------------------
    def _build_simulator(self) -> None:
        p = self.palette
        head = tk.Frame(self.right, bg=p["panel"])
        head.pack(fill="x", padx=12, pady=(12, 6))
        tk.Label(head, text="SIMULADOR HTTP EN VIVO", bg=p["panel"], fg=p["text"],
                 font=(self.sans, 10, "bold"), anchor="w").pack(side="left")
        close = tk.Button(head, text="Ocultar", command=self.toggle_simulator, bg=p["panel"],
                          fg=p["muted"], activebackground=p["accent_soft"], activeforeground=p["text"],
                          relief="flat", bd=0, font=self.font_tiny, cursor="hand2",
                          highlightthickness=0)
        close.pack(side="right")

        self.label(self.right, "Peticion de prueba", fg=p["muted"], bg=p["panel"],
                   font=(self.sans, 8, "bold")).pack(fill="x", padx=14, pady=(4, 4))

        request = tk.Frame(self.right, bg=p["panel"])
        request.pack(fill="x", padx=12)
        self.sim_method_var = tk.StringVar(value="GET")
        method_combo = ttk.Combobox(request, textvariable=self.sim_method_var, state="readonly",
                                    values=list(HTTP_METHODS), width=8, font=self.font_base)
        method_combo.pack(side="left")
        self.sim_url_var = tk.StringVar()
        url_entry = ttk.Entry(request, textvariable=self.sim_url_var, font=self.font_mono)
        url_entry.pack(side="left", fill="x", expand=True, padx=(6, 0))

        self.sim_send_btn = self.button(self.right, "Enviar peticion HTTP", self.send_request,
                                        kind="accent")
        self.sim_send_btn.pack(fill="x", padx=12, pady=8)

        self.headers_toggle = tk.Button(self.right, text="Cabeceras y cuerpo JSON  +",
                                        command=self._toggle_sim_headers, bg=p["panel"],
                                        fg=p["text"], activebackground=p["accent_soft"],
                                        activeforeground=p["text"], relief="flat", bd=0,
                                        font=self.font_small, anchor="w", cursor="hand2",
                                        highlightthickness=0)
        self.headers_toggle.pack(fill="x", padx=14, pady=(0, 4))

        p = self.palette
        self.sim_headers = tk.Frame(self.right, bg=p["panel"])
        self.sim_headers.pack(fill="x", padx=12)
        self.sim_token_var = tk.StringVar(value=self.current_project()["security"]["bearerToken"])
        tk.Label(self.sim_headers, text="BEARER TOKEN", bg=p["panel"], fg=p["muted"],
                 font=(self.sans, 8, "bold"), anchor="w").pack(fill="x", pady=(4, 2))
        ttk.Entry(self.sim_headers, textvariable=self.sim_token_var, font=self.font_mono).pack(fill="x")
        tk.Label(self.sim_headers, text="COOKIE DE ROL", bg=p["panel"], fg=p["muted"],
                 font=(self.sans, 8, "bold"), anchor="w").pack(fill="x", pady=(8, 2))
        self.sim_role_var = tk.StringVar(value=T("Sin cookie"))
        ttk.Combobox(self.sim_headers, textvariable=self.sim_role_var, state="readonly",
                     values=[T("Sin cookie"), T("cliente"), T("editor"), T("invitado")],
                     font=self.font_base).pack(fill="x")
        tk.Label(self.sim_headers, text="CUERPO (POST / PUT)", bg=p["panel"], fg=p["muted"],
                 font=(self.sans, 8, "bold"), anchor="w").pack(fill="x", pady=(8, 2))
        self.sim_body_text = self.textbox(self.sim_headers, height=6)
        self.sim_body_text.insert("1.0", "{\n  \"nombre\": \"Ana Torres\",\n  \"correo\": \"ana@dominio.com\"\n}")
        self.sim_body_text.pack(fill="x")
        if self.sim_headers_open:
            self.sim_headers.pack(fill="x", padx=12)
        else:
            self.sim_headers.pack_forget()

        self.label(self.right, "RESPUESTA DEL SERVIDOR", fg=p["muted"], bg=p["panel"],
                   font=(self.sans, 8, "bold")).pack(fill="x", padx=14, pady=(12, 3))
        if self.last_sim_elapsed is None:
            self.last_sim_meta = T("Tiempo: — ms | Origen: local")
        else:
            self.last_sim_meta = T("Tiempo: {ms} ms | Origen: mock-python", ms=self.last_sim_elapsed)
        if self.last_sim_had_error:
            self.last_sim_status = T("Sin conexion")
        self.sim_status_label = tk.Label(self.right, text=self.last_sim_status, bg=p["panel"],
                                         fg=p["accent"], font=self.font_bold, anchor="w", padx=14)
        self.sim_status_label.pack(fill="x")
        self.sim_meta_label = tk.Label(self.right, text=self.last_sim_meta, bg=p["panel"],
                                       fg=p["faint"], font=self.font_tiny, anchor="w", padx=14)
        self.sim_meta_label.pack(fill="x", pady=(0, 4))

        response_box = tk.Frame(self.right, bg=p["panel"])
        response_box.pack(fill="both", expand=True, padx=12, pady=(0, 4))
        self.sim_output = self.textbox(response_box, height=14)
        self.sim_output.pack(fill="both", expand=True)
        self.sim_output.insert("1.0", self.last_sim_text or T("// Pulsa «Enviar peticion HTTP» para probar el endpoint activo."))
        self.sim_output.configure(state="disabled")

        bottom = tk.Frame(self.right, bg=p["panel"])
        bottom.pack(fill="x", padx=12, pady=(0, 12))
        self.button(bottom, "Formatear", self.format_sim_response, kind="ghost", small=True).pack(side="right")
        self.button(bottom, "Copiar", self.copy_sim_response, kind="ghost", small=True).pack(side="right", padx=(0, 6))

        self._prefill_simulator(force=True)
        self._toggle_sim_headers(force_draw=True)

    def _toggle_sim_headers(self, force_draw: bool = False) -> None:
        if not hasattr(self, "sim_headers"):
            return
        if not force_draw:
            self.sim_headers_open = not self.sim_headers_open
        if self.sim_headers_open:
            self.sim_headers.pack(fill="x", padx=12, after=self.headers_toggle)
            # Reordena: el panel debe ir despues del boton y antes de la respuesta.
            self.headers_toggle.configure(text="Cabeceras y cuerpo JSON  −")
        else:
            self.sim_headers.pack_forget()
            self.headers_toggle.configure(text="Cabeceras y cuerpo JSON  +")

    def _prefill_simulator(self, force: bool = False) -> None:
        if not hasattr(self, "sim_url_var"):
            return
        project = self.current_project()
        endpoint = self.current_endpoint()
        path = endpoint["path"] if endpoint else "/"
        url = f"http://{self.host}:{project['port']}{path}"
        self.sim_url_var.set(url)
        self.sim_method_var.set(self.method_verb if endpoint else "GET")

    def send_request(self) -> None:
        url = self.sim_url_var.get().strip()
        if not url:
            self.set_status(T("Escribe una URL antes de enviar la peticion."))
            return
        method = self.sim_method_var.get() or "GET"
        token = self.sim_token_var.get().strip() if hasattr(self, "sim_token_var") else ""
        role_display = self.sim_role_var.get() if hasattr(self, "sim_role_var") else T("Sin cookie")
        role_map = {T("Sin cookie"): "", T("cliente"): "cliente",
                    T("editor"): "editor", T("invitado"): "invitado"}
        role = role_map.get(role_display, "")
        body = self.sim_body_text.get("1.0", "end-1c") if hasattr(self, "sim_body_text") else ""
        cookie_name = self.current_project()["security"]["cookieName"]

        headers: dict[str, str] = {"Accept": "application/json", "User-Agent": "SimAPI-Desktop/2.0"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        if role:
            headers["X-SimAPI-Cookie"] = f"{cookie_name}={role}"
        data: bytes | None = None
        if method in ("POST", "PUT") and body.strip():
            data = body.encode("utf-8")
            headers.setdefault("Content-Type", "application/json")

        self.sim_send_btn.configure(state="disabled", text="Enviando...")
        self.sim_status_label.configure(text="Consultando el servidor...", fg=self.c("muted"))
        self.sim_meta_label.configure(text="Tiempo: — ms | Origen: local")
        self.set_status(T("{method} {url} → enviando...", method=method, url=url))

        def worker() -> None:
            started = time.perf_counter()
            status = 0
            raw = ""
            error: str | None = None
            try:
                request = urllib.request.Request(url, data=data, headers=headers, method=method)
                with urllib.request.urlopen(request, timeout=8) as response:
                    status = int(response.status)
                    raw = response.read().decode("utf-8", errors="replace")
            except urllib.error.HTTPError as exc:
                status = int(exc.code)
                try:
                    raw = exc.read().decode("utf-8", errors="replace")
                except Exception:
                    raw = ""
            except Exception as exc:  # noqa: BLE001
                error = f"{type(exc).__name__}: {exc}"
            elapsed = int((time.perf_counter() - started) * 1000)
            self.root.after(0, lambda: self._finish_request(status, raw, error, elapsed, method, url))

        threading.Thread(target=worker, name="simapi-simulator", daemon=True).start()

    def _finish_request(self, status: int, raw: str, error: str | None,
                        elapsed: int, method: str, url: str) -> None:
        if not self.root.winfo_exists():
            return
        self.sim_send_btn.configure(state="normal", text=T("Enviar peticion HTTP"))
        if error:
            text = T("// Error de conexion\n{error}", error=error)
            self.last_sim_status = T("Sin conexion")
            self.last_sim_ok = False
        else:
            try:
                parsed = json.loads(raw) if raw.strip() else None
                text = pretty_json(parsed) if parsed is not None else (raw or T("(respuesta vacia)"))
            except json.JSONDecodeError:
                text = raw or T("(respuesta vacia)")
            self.last_sim_status = f"{status} {self._status_label(status)}"
            self.last_sim_ok = 200 <= status < 300
        self.last_sim_text = text
        self.last_sim_elapsed = elapsed
        self.last_sim_had_error = bool(error)
        self.last_sim_meta = T("Tiempo: {ms} ms | Origen: mock-python", ms=elapsed)
        self.sim_status_label.configure(text=self.last_sim_status,
                                        fg=self.c("ok") if self.last_sim_ok and not error else self.c("warn"))
        self.sim_meta_label.configure(text=self.last_sim_meta)
        self.sim_output.configure(state="normal")
        self.sim_output.delete("1.0", "end")
        self.sim_output.insert("1.0", text)
        self.sim_output.configure(state="disabled")
        outcome = self.last_sim_status if not error else T("error de conexion")
        self.set_status(T("{method} {url} → {outcome}", method=method, url=url, outcome=outcome))

    @staticmethod
    def _status_label(status: int) -> str:
        labels = {
            200: "OK", 201: "Created", 204: "No Content", 400: "Bad Request",
            401: "Unauthorized", 403: "Forbidden", 404: "Not Found",
            405: "Method Not Allowed", 500: "Internal Server Error",
        }
        return labels.get(status, "")

    def format_sim_response(self) -> None:
        if not hasattr(self, "sim_output"):
            return
        raw = self.sim_output.get("1.0", "end-1c")
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            self.set_status(T("La respuesta no contiene JSON valido."))
            return
        self.sim_output.configure(state="normal")
        self.sim_output.delete("1.0", "end")
        self.sim_output.insert("1.0", pretty_json(parsed))
        self.sim_output.configure(state="disabled")
        self.set_status(T("Respuesta formateada."))

    def copy_sim_response(self) -> None:
        if not hasattr(self, "sim_output"):
            return
        text = self.sim_output.get("1.0", "end-1c")
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.set_status(T("Respuesta copiada al portapapeles."))

    def toggle_simulator(self) -> None:
        self.sim_visible = not self.sim_visible
        if self.sim_visible:
            self.right.grid()
        else:
            self.right.grid_remove()
        self._build_all()
        self.set_status(T("Simulador visible.") if self.sim_visible else T("Simulador oculto."))

    # ------------------------------------------------------------------
    # Estado, proyectos y servidores
    # ------------------------------------------------------------------
    def current_project(self) -> dict:
        for project in self.state["projects"]:
            if project["id"] == self.state.get("activeProjectId"):
                return project
        return self.state["projects"][0]

    def current_endpoint(self) -> dict | None:
        project = self.current_project()
        selected = self.state.get("selectedEndpointId")
        for endpoint in project["endpoints"]:
            if endpoint["id"] == selected:
                return endpoint
        return project["endpoints"][0] if project["endpoints"] else None

    def current_entity(self) -> dict | None:
        project = self.current_project()
        for entity in project["entities"]:
            if entity["id"] == self.selected_entity_id:
                return entity
        if project["entities"]:
            self.selected_entity_id = project["entities"][0]["id"]
            return project["entities"][0]
        return None

    def _ensure_draft_named(self) -> bool:
        """Pide un nombre cuando se guarda por primera vez el proyecto vacio."""
        project = self.current_project()
        if not project.get("isDraft"):
            return False
        name = self.ask_text(
            T("Guardar proyecto"),
            T("El proyecto vacío necesita un nombre para guardarse:"),
            "",
        )
        if name is None:
            return False
        name = name.strip()
        if not name:
            messagebox.showwarning(T("Nombre vacio"), T("El proyecto necesita un nombre."), parent=self.root)
            return False
        existing = {
            p["name"].strip().casefold()
            for p in list(self.state["projects"]) + list(self.state.get("recentProjects") or [])
            if p["id"] != project["id"]
        }
        if name.casefold() in existing:
            messagebox.showwarning(
                T("Nombre duplicado"),
                T("Ya existe un proyecto con ese nombre."),
                parent=self.root,
            )
            return False
        project["name"] = name
        project["isDraft"] = False
        return True

    def _save_named_draft(self) -> None:
        if self._ensure_draft_named():
            self.state = self.store.replace(self.state)
            self._check_save_error()

    def _commit(self, ensure_named: bool = True) -> None:
        if ensure_named:
            self._ensure_draft_named()
        self.state = self.store.replace(self.state)
        self.manager.reconcile()
        self._runtime = self.manager.status()
        self._check_save_error()
        self.last_saved = time.strftime("%H:%M:%S")

    def _check_save_error(self) -> bool:
        if not self.store.last_error:
            return False
        messagebox.showerror(
            T("No se pudo guardar el proyecto"),
            T("El cambio se aplico en memoria, pero no se pudo escribir en disco:\n{error}",
              error=self.store.last_error),
            parent=self.root,
        )
        self.set_status(T("Error al guardar: {error}", error=self.store.last_error))
        return True

    def save_project_now(self) -> None:
        self._ensure_draft_named()
        self.state["theme"] = self.theme_name
        self.state["mode"] = self.mode
        self.state["language"] = self.language
        self.state = self.store.replace(self.state)
        self.manager.reconcile()
        if self.store.last_error:
            messagebox.showerror(
                T("No se pudo guardar el proyecto"),
                T("No se pudo escribir en disco:\n{error}", error=self.store.last_error),
                parent=self.root,
            )
            self.set_status(T("Error al guardar: {error}", error=self.store.last_error))
            return
        self._refresh_all()
        self.set_status(T("Proyecto guardado en {path}", path=self.store.data_file))
        messagebox.showinfo(
            T("Proyecto guardado"),
            T("El proyecto se guardo correctamente en:\n{path}\n\nTambien se conservo la version anterior.",
              path=self.store.data_file),
            parent=self.root,
        )

    def save_project_checkpoint(self) -> None:
        target = self.store.save_checkpoint(self.current_project()["name"])
        if target is None:
            messagebox.showerror(
                T("No se pudo guardar la copia"),
                T("No se pudo crear la copia en el historial:\n{error}",
                  error=self.store.last_error or ""),
                parent=self.root,
            )
            return
        self.set_status(T("Copia guardada en {path}", path=target))
        messagebox.showinfo(
            T("Copia guardada"),
            T("Se creo una copia del proyecto en:\n{path}", path=target),
            parent=self.root,
        )

    def restore_previous_state(self) -> None:
        if not self.store.backup_file.exists():
            messagebox.showinfo(
                T("Sin version anterior"),
                T("Todavia no hay una version anterior guardada."),
                parent=self.root,
            )
            return
        if not messagebox.askyesno(
            T("Restaurar version anterior"),
            T("Se reemplazara el estado actual por la ultima version guardada.\n"
              "El estado actual se conservara en la carpeta de historial.\n\n¿Continuar?"),
            parent=self.root,
        ):
            return
        snapshot, error = self.store.restore_previous()
        if error or snapshot is None:
            messagebox.showerror(
                T("No se pudo restaurar"),
                error or T("No se pudo leer la version anterior."),
                parent=self.root,
            )
            return
        self.state = self.store.snapshot()
        self.theme_name = self.state.get("theme", "swiss")
        self.mode = self.state.get("mode", "light")
        self.language = self.state.get("language", "es")
        set_language(self.language)
        self.selected_entity_id = ""
        self.manager.reconcile()
        self._refresh_all()
        self.set_status(T("Version anterior restaurada."))

    def set_status(self, message: str) -> None:
        self._status_message = message
        if hasattr(self, "status_left") and self.status_left.winfo_exists():
            self.status_left.configure(text=message)

    def set_theme(self, name: str) -> None:
        if name not in THEMES:
            return
        self.theme_name = name
        self._persist_theme()
        self._build_all()
        self.set_status(T("Tema {name} aplicado.", name=T(THEMES[name]['label'])))

    def set_mode(self, mode: str) -> None:
        if mode not in ("light", "dark"):
            return
        self.mode = mode
        self._persist_theme()
        self._build_all()
        self.set_status(T("Modo oscuro activado.") if mode == "dark" else T("Modo claro activado."))

    def toggle_mode(self) -> None:
        self.set_mode("dark" if self.mode == "light" else "light")

    def set_language(self, language: str) -> None:
        if language not in ("es", "en"):
            return
        self.language = language
        set_language(language)
        self.state["language"] = language
        self.state = self.store.replace(self.state)
        self._check_save_error()
        self._build_all()
        self.set_status(T("Idioma de la interfaz: {name}.", name="Español" if language == "es" else "English"))

    def toggle_language(self) -> None:
        self.set_language("en" if self.language == "es" else "es")

    def _persist_theme(self) -> None:
        self.state["theme"] = self.theme_name
        self.state["mode"] = self.mode
        self.state["language"] = self.language
        self.state = self.store.replace(self.state)
        self._check_save_error()

    def open_recent(self, project_id: str) -> None:
        if not any(
            p["id"] == project_id for p in self.state.get("recentProjects") or []
        ):
            return
        self.state = self.store.open_recent(project_id)
        self.manager.reconcile()
        self._runtime = self.manager.status()
        self._check_save_error()
        self.selected_entity_id = (self.current_project()["entities"][0]["id"]
                                    if self.current_project()["entities"] else "")
        self.method_verb = "GET"
        self._refresh_all()
        self.set_status(T("Proyecto abierto: {name}.", name=self.current_project()["name"]))

    def new_project(self) -> None:
        default_port = self._next_free_port()
        real_projects = [p for p in self.state["projects"] if not is_pristine_draft(p)]
        all_projects = real_projects + list(self.state.get("recentProjects") or [])
        data = self.form_dialog(
            T("Nuevo proyecto"),
            T("Crea un espacio de trabajo con su propio puerto y servidor simulado."),
            [(T("Nombre del proyecto"), T("Proyecto") + " " + str(len(all_projects) + 1)),
             (T("Puerto del mock"), str(default_port))],
        )
        if not data:
            return
        name = data[0].strip()
        if not name:
            messagebox.showwarning(T("Nombre vacio"), T("El proyecto necesita un nombre."), parent=self.root)
            return
        used_projects = [p for p in self.state["projects"] if not is_pristine_draft(p)]
        if any(p["name"].strip().casefold() == name.casefold() for p in all_projects):
            messagebox.showwarning(
                T("Nombre duplicado"),
                T("Ya existe un proyecto con ese nombre."),
                parent=self.root,
            )
            return
        try:
            port = int(data[1])
        except ValueError:
            messagebox.showwarning(T("Puerto invalido"), T("El puerto debe ser un numero entero."), parent=self.root)
            return
        if not 1024 <= port <= 65535:
            messagebox.showwarning(T("Puerto invalido"), T("Usa un puerto entre 1024 y 65535."), parent=self.root)
            return
        if any(p["port"] == port for p in all_projects):
            messagebox.showwarning(T("Puerto ocupado"), T("El puerto {port} ya lo usa otro proyecto.", port=port), parent=self.root)
            return
        if not port_is_free(self.host, port):
            messagebox.showwarning(T("Puerto ocupado"), T("El puerto {port} no esta libre en {host}.", port=port, host=self.host), parent=self.root)
            return
        project = empty_project_payload(
            port,
            project_id=f"proj-{uuid.uuid4().hex[:8]}",
            name=name,
            is_draft=False,
        )
        # El estado normaliza la lista: el proyecto anterior pasa a recientes
        # y solo el nuevo queda cargado en la sesion.
        self.state["projects"] = used_projects + [project]
        self.state["activeProjectId"] = project["id"]
        self.state["selectedEndpointId"] = ""
        self._commit()
        self.state = self.store.snapshot()
        self.selected_entity_id = ""
        self._refresh_all()
        self.set_status(T("Proyecto «{name}» creado en el puerto {port}.", name=name, port=port))

    def new_empty_project(self) -> None:
        """Crea (o reutiliza) un proyecto vacio sin nombre, listo para editar."""
        existing_draft = next(
            (p for p in self.state["projects"] if is_pristine_draft(p)),
            None,
        )
        if existing_draft is not None:
            self.state = self.store.set_active(existing_draft["id"])
            self.state = self.store.snapshot()
            self.selected_entity_id = ""
            self.method_verb = "GET"
            self._refresh_all()
            self.set_status(T("Proyecto vacío creado en el puerto {port}.", port=existing_draft["port"]))
            return
        used_projects = [p for p in self.state["projects"] if not is_pristine_draft(p)]
        port = self._next_free_port()
        project = empty_project_payload(
            port,
            project_id=f"proj-{uuid.uuid4().hex[:8]}",
            is_draft=True,
        )
        existing_names = {
            p["name"].strip().casefold()
            for p in used_projects + list(self.state.get("recentProjects") or [])
        }
        if project["name"].strip().casefold() in existing_names:
            base_name = project["name"]
            suffix = 2
            while f"{base_name} {suffix}".casefold() in existing_names:
                suffix += 1
            project["name"] = f"{base_name} {suffix}"
        self.state["projects"] = used_projects + [project]
        self.state["activeProjectId"] = project["id"]
        self.state["selectedEndpointId"] = ""
        self._commit(ensure_named=False)
        self.state = self.store.snapshot()
        self.selected_entity_id = ""
        self._refresh_all()
        self.set_status(T("Proyecto vacío creado en el puerto {port}.", port=port))

    def delete_project(self) -> None:
        project = self.current_project()
        if not self.state.get("recentProjects") and is_pristine_draft(project):
            messagebox.showinfo(T("Proyecto unico"), T("No se puede eliminar el unico proyecto del espacio."), parent=self.root)
            return
        if not messagebox.askyesno(T("Eliminar proyecto"), T("¿Eliminar «{name}» y todas sus rutas?", name=project['name']), parent=self.root):
            return
        self.state = self.store.delete_project(project["id"])
        self.manager.reconcile()
        self._runtime = self.manager.status()
        self._check_save_error()
        self.selected_entity_id = ""
        self._refresh_all()
        self.set_status(T("Proyecto eliminado."))

    def import_project(self) -> None:
        path = filedialog.askopenfilename(
            title=T("Importar proyecto SimAPI"),
            parent=self.root,
            filetypes=[(T("Proyecto SimAPI"), "*.simap"), ("JSON", "*.json"), (T("Todos"), "*.*")],
        )
        if not path:
            return
        try:
            payload = json.loads(Path(path).read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror(T("No se pudo importar"), f"{type(exc).__name__}: {exc}", parent=self.root)
            return
        if isinstance(payload, dict):
            incoming = payload.get("projects") if isinstance(payload.get("projects"), list) else [payload]
        elif isinstance(payload, list):
            incoming = payload
        else:
            messagebox.showerror(T("Formato invalido"), T("El archivo no contiene un proyecto SimAPI."), parent=self.root)
            return
        if not incoming:
            messagebox.showwarning(T("Sin proyectos"), T("El archivo no contiene proyectos."), parent=self.root)
            return
        snapshot, added, skipped = self.store.import_projects(incoming)
        self.state = snapshot
        self.manager.reconcile()
        self._runtime = self.manager.status()
        self._check_save_error()
        if not added:
            messagebox.showinfo(
                T("Sin cambios"),
                T("Los proyectos importados ya existen en el espacio de trabajo."),
                parent=self.root,
            )
            self._refresh_all()
            return
        self.selected_entity_id = ""
        self.method_verb = "GET"
        self._refresh_all()
        if skipped:
            self.set_status(T("Proyectos importados: {n}. Duplicados omitidos: {m}.",
                              n=len(added), m=len(skipped)))
        elif len(added) == 1:
            self.set_status(T("Proyecto importado: {name}.", name=added[0]['name']))
        else:
            self.set_status(T("Proyectos importados: {n}.", n=len(added)))

    def load_examples(self) -> None:
        """Carga los proyectos de ejemplo ubicados en la carpeta /examples."""
        directory = self.store.examples_dir
        incoming = load_example_projects(directory)
        if not incoming:
            messagebox.showwarning(
                T("Sin ejemplos"),
                T("No se encontraron proyectos de ejemplo en {path}.", path=directory),
                parent=self.root,
            )
            return
        snapshot, added, skipped = self.store.import_projects(incoming)
        self.state = snapshot
        self.manager.reconcile()
        self._runtime = self.manager.status()
        self._check_save_error()
        if not added:
            messagebox.showinfo(
                T("Sin cambios"),
                T("Los proyectos de ejemplo ya estan cargados en el espacio de trabajo."),
                parent=self.root,
            )
            self._refresh_all()
            return
        self.selected_entity_id = ""
        self.method_verb = "GET"
        self._refresh_all()
        if skipped:
            self.set_status(T("Ejemplos cargados: {n}. Duplicados omitidos: {m}.",
                              n=len(added), m=len(skipped)))
        else:
            self.set_status(T("Ejemplos cargados: {n}.", n=len(added)))

    def export_project(self, all_projects: bool) -> None:
        if all_projects:
            payload = {
                "app": "SimAPI",
                "version": VERSION,
                "saved_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
                "projects": list(self.state["projects"])
                + list(self.state.get("recentProjects") or []),
            }
            default_name = "simapi_espacio.simap"
        else:
            payload = {
                "app": "SimAPI",
                "version": VERSION,
                "saved_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
                "projects": [self.current_project()],
            }
            default_name = f"{self.current_project()['name'].lower().replace(' ', '_')}.simap"
        path = filedialog.asksaveasfilename(
            title=T("Exportar proyecto SimAPI"),
            parent=self.root,
            defaultextension=".simap",
            initialfile=default_name,
            filetypes=[(T("Proyecto SimAPI"), "*.simap"), ("JSON", "*.json")],
        )
        if not path:
            return
        try:
            Path(path).write_text(pretty_json(payload), encoding="utf-8")
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror(T("No se pudo exportar"), f"{type(exc).__name__}: {exc}", parent=self.root)
            return
        self.set_status(T("Exportado en {path}", path=path))

    def export_project_document(self) -> None:
        """Exporta solo el proyecto activo como documento JSON o Markdown."""
        project = self.current_project()
        document = build_document(
            project,
            host=self.host,
            language=self.language,
            app_version=VERSION,
        )
        slug = re.sub(r"[^A-Za-z0-9_.-]+", "-", project["name"].strip().lower()).strip("-")
        path = filedialog.asksaveasfilename(
            title=T("Exportar documentacion del proyecto"),
            parent=self.root,
            defaultextension=".json",
            initialfile=f"{slug or 'proyecto'}.documentacion.json",
            filetypes=[
                (T("Documento JSON"), "*.json"),
                (T("Documento Markdown"), "*.md"),
                (T("Todos"), "*.*"),
            ],
        )
        if not path:
            return
        try:
            fmt = format_for_path(path)
            text = document_to_markdown(document) if fmt == "markdown" else document_to_json(document)
            Path(path).write_text(text, encoding="utf-8")
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror(T("No se pudo exportar"), f"{type(exc).__name__}: {exc}", parent=self.root)
            return
        self.set_status(T("Documentacion exportada en {path}", path=path))

    def _next_free_port(self) -> int:
        all_projects = [p for p in self.state["projects"] if not is_pristine_draft(p)]
        all_projects += list(self.state.get("recentProjects") or [])
        used = {p["port"] for p in all_projects}
        candidate = max(used) + 10 if used else 8080
        while candidate <= 65535:
            if candidate not in used and port_is_free(self.host, candidate):
                return candidate
            candidate += 1
        return 8080

    def start_server(self) -> None:
        project = self.current_project()
        if self.manager.is_running(project["id"]):
            self._refresh_all()
            return
        self.state = self.store.set_server_active(project["id"], True)
        self.manager.reconcile()
        runtime = self.manager.status().get(project["id"], {})
        if runtime.get("error"):
            self.state = self.store.set_server_active(project["id"], False)
            self.manager.reconcile()
            messagebox.showerror(T("No se pudo iniciar el servidor"), runtime["error"], parent=self.root)
            self.set_status(runtime["error"])
        else:
            self.set_status(
                T("Servidor {state} en el puerto {port}.",
                  state=T("iniciado"), port=project["port"])
            )
        self._refresh_all()

    def run_server(self) -> None:
        """Alias de ``start_server`` para el boton «Correr servidor»."""
        self.start_server()

    def stop_server(self) -> None:
        project = self.current_project()
        if not self.manager.is_running(project["id"]):
            if project.get("serverActive"):
                self.state = self.store.set_server_active(project["id"], False)
            self.set_status(T("El servidor ya esta detenido."))
            self._refresh_all()
            return
        self.state = self.store.set_server_active(project["id"], False)
        self.manager.reconcile()
        self.set_status(
            T("Servidor {state} en el puerto {port}.",
              state=T("detenido"), port=project["port"])
        )
        self._refresh_all()

    def toggle_server(self) -> None:
        project = self.current_project()
        running = bool(self.manager.status().get(project["id"], {}).get("running"))
        if running:
            self.stop_server()
        else:
            self.start_server()

    def change_port(self) -> None:
        project = self.current_project()
        current = str(project["port"])
        data = self.form_dialog(
            T("Puerto del servidor simulado"),
            T("El mock de «{name}» escucha en {host}. Elige un puerto libre.", name=project['name'], host=self.host),
            [(T("Nuevo puerto"), current)],
            validate=self._validate_port_change,
        )
        if not data:
            return
        try:
            port = int(data[0])
        except ValueError:
            return
        other_projects = [
            p for p in list(self.state["projects"]) + list(self.state.get("recentProjects") or [])
            if p["id"] != project["id"]
        ]
        if any(p["port"] == port for p in other_projects):
            messagebox.showwarning(T("Puerto ocupado"), T("El puerto {port} ya lo usa otro proyecto.", port=port), parent=self.root)
            return
        if not port_is_free(self.host, port):
            messagebox.showwarning(T("Puerto ocupado"), T("El puerto {port} no esta libre.", port=port), parent=self.root)
            return
        self._save_named_draft()
        self.state, error = self.store.set_port(project["id"], port)
        if error:
            messagebox.showerror(T("Puerto invalido"), error, parent=self.root)
            return
        self.manager.reconcile()
        runtime = self.manager.status().get(project["id"], {})
        if runtime.get("error"):
            messagebox.showerror(T("No se pudo abrir el puerto"), runtime["error"], parent=self.root)
        self.set_status(T("Puerto actualizado a {port}.", port=port))
        self._refresh_all()

    def _validate_port_change(self, value: str) -> str | None:
        try:
            port = int(value)
        except ValueError:
            return T("Escribe un numero entero.")
        if not 1024 <= port <= 65535:
            return T("El puerto debe estar entre 1024 y 65535.")
        project = self.current_project()
        other_projects = [
            p for p in list(self.state["projects"]) + list(self.state.get("recentProjects") or [])
            if p["id"] != project["id"]
        ]
        if any(p["port"] == port for p in other_projects):
            return T("Ese puerto ya lo usa otro proyecto.")
        if not port_is_free(self.host, port):
            return T("Ese puerto no esta libre en este equipo.")
        return None

    def reset_state(self) -> None:
        if not messagebox.askyesno(
            T("Restaurar estado de fabrica"),
            T("Se reemplazaran todos los proyectos actuales por un proyecto vacio.\nEsta accion no se puede deshacer."),
            parent=self.root,
        ):
            return
        defaults = self.store.defaults_snapshot()
        self.store.replace(defaults)
        self.state = self.store.snapshot()
        self.manager.reconcile()
        self.selected_entity_id = ""
        self._refresh_all()
        self.set_status(T("Estado de fabrica restaurado."))

    def open_data_dir(self) -> None:
        path = self.store.data_file.parent
        try:
            import subprocess
            import sys
            if sys.platform.startswith("win"):
                import os
                os.startfile(path)  # type: ignore[attr-defined]
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(path)])
            else:
                subprocess.Popen(["xdg-open", str(path)])
            self.set_status(T("Carpeta de datos: {path}", path=path))
        except Exception as exc:  # noqa: BLE001
            messagebox.showinfo(T("Carpeta de datos"), f"{path}\n\n{exc}", parent=self.root)

    def _update_server_pill(self) -> None:
        if not hasattr(self, "server_pill"):
            return
        project = self.current_project()
        runtime = self.manager.status().get(project["id"], {})
        self._runtime = self.manager.status()
        p = self.palette
        if runtime.get("error"):
            self.server_pill.configure(text=T("● Error de puerto"), bg=p["accent_soft"], fg=p["warn"])
        elif runtime.get("running"):
            self.server_pill.configure(text=T("● Servidor:{port}", port=runtime.get('port', project['port'])),
                                       bg=p["accent_soft"], fg=p["ok"])
        else:
            self.server_pill.configure(text=T("● Servidor detenido"), bg=p["panel2"], fg=p["muted"])
        self.port_label.configure(text=f"localhost:{project['port']}")
        running = bool(runtime.get("running"))
        if hasattr(self, "start_server_button"):
            self.start_server_button.configure(state="disabled" if running else "normal")
        if hasattr(self, "stop_server_button"):
            self.stop_server_button.configure(state="normal" if running else "disabled")

    def _poll_runtime(self) -> None:
        if not self.root.winfo_exists():
            return
        try:
            runtime = self.manager.status()
            changed = runtime != self._runtime
            self._runtime = runtime
            if changed:
                self._update_server_pill()
                project = self.current_project()
                info = runtime.get(project["id"], {})
                if info.get("error"):
                    self.set_status(info["error"])
        except Exception:
            pass
        self._poll_job = self.root.after(1500, self._poll_runtime)

    # ------------------------------------------------------------------
    # Diálogos
    # ------------------------------------------------------------------
    def _bind_shortcuts(self) -> None:
        self.root.bind("<Control-n>", lambda e: self.new_project())
        self.root.bind("<Control-Shift-N>", lambda e: self.new_empty_project())
        self.root.bind("<Control-o>", lambda e: self.import_project())
        self.root.bind("<Control-g>", lambda e: self.save_project_now())
        self.root.bind("<Control-s>", lambda e: self.export_project(True))
        self.root.bind("<Control-e>", lambda e: self.export_project_document())
        self.root.bind("<Control-q>", lambda e: self.close())
        self.root.bind("<Control-b>", lambda e: self.toggle_simulator())
        self.root.bind("<F5>", lambda e: self.send_request())
        for index, tab in enumerate(("endpoints", "entities", "security", "memory"), start=1):
            self.root.bind(f"<Control-Key-{index}>", lambda e, t=tab: self.set_tab(t))
        self.root.bind("<Escape>", lambda e: self.set_status(T("Listo.")))

    def close(self) -> None:
        try:
            # El servidor es de sesion: al cerrar queda detenido por defecto.
            project = self.current_project()
            if project.get("serverActive"):
                self.state = self.store.set_server_active(project["id"], False)
            # Conserva siempre el proyecto activo como ultimo proyecto abierto.
            self.store.persist()
        except Exception:
            pass
        try:
            self.manager.shutdown()
        except Exception:
            pass
        if self._poll_job:
            try:
                self.root.after_cancel(self._poll_job)
            except Exception:
                pass
        self.root.destroy()

    def ask_text(self, title: str, prompt: str, initial: str = "") -> str | None:
        data = self.form_dialog(title, prompt, [("Valor", initial)])
        return data[0] if data else None

    def form_dialog(self, title: str, subtitle: str, fields: list[tuple[str, str]],
                    validate=None) -> list[str] | None:
        p = self.palette
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.configure(bg=p["bg"])
        dialog.transient(self.root)
        dialog.resizable(False, False)
        center_window(dialog, 520, 260 + 44 * len(fields))

        head = tk.Frame(dialog, bg=p["header"], height=42)
        head.pack(fill="x")
        head.pack_propagate(False)
        tk.Label(head, text="SIMAPI", bg=p["header"], fg=p["header_text"],
                 font=(self.sans, 10, "bold"), padx=16).pack(side="left", fill="y")
        tk.Label(head, text=T(title).upper(), bg=p["header"], fg=p["header_text"],
                 font=self.font_small, padx=12).pack(side="left", fill="y")

        body = tk.Frame(dialog, bg=p["bg"], padx=24, pady=18)
        body.pack(fill="both", expand=True)
        tk.Label(body, text=title, bg=p["bg"], fg=p["text"], font=self.font_title,
                 anchor="w").pack(fill="x")
        tk.Label(body, text=subtitle, bg=p["bg"], fg=p["muted"], font=self.font_small,
                 anchor="w", justify="left", wraplength=460).pack(fill="x", pady=(3, 12))

        values: list[tk.StringVar] = []
        entries: list[ttk.Entry] = []
        for label, initial in fields:
            tk.Label(body, text=T(label).upper(), bg=p["bg"], fg=p["muted"],
                     font=(self.sans, 8, "bold"), anchor="w").pack(fill="x", pady=(6, 2))
            var = tk.StringVar(value=initial)
            field = self.entry(body, var)
            field.pack(fill="x")
            values.append(var)
            entries.append(field)
        error_label = tk.Label(body, text="", bg=p["bg"], fg=p["warn"], font=self.font_small,
                               anchor="w", wraplength=460)
        error_label.pack(fill="x", pady=(8, 0))

        result: list[str] | None = None

        def accept() -> None:
            nonlocal result
            if validate:
                for var in values:
                    message = validate(var.get())
                    if message:
                        error_label.configure(text=message)
                        return
            result = [var.get() for var in values]
            dialog.destroy()

        buttons = tk.Frame(body, bg=p["bg"])
        buttons.pack(fill="x", pady=(12, 0))
        self.button(buttons, "Cancelar", dialog.destroy, kind="ghost").pack(side="right", padx=(6, 0))
        self.button(buttons, "Aceptar", accept, kind="accent").pack(side="right")
        dialog.bind("<Return>", lambda e: accept())
        dialog.bind("<Escape>", lambda e: dialog.destroy())
        if entries:
            entries[0].focus_set()
            entries[0].selection_range(0, "end")
        dialog.grab_set()
        dialog.wait_window()
        return result

    def show_welcome(self) -> None:
        if hasattr(self, "welcome") and self.welcome is not None and self.welcome.winfo_exists():
            return
        dialog = tk.Toplevel(self.root)
        self.welcome = dialog
        dialog.title(T("Configuracion visual inicial"))
        dialog.configure(bg=self.c("bg"))
        dialog.transient(self.root)
        dialog.resizable(False, False)
        center_window(dialog, 780, 610)
        selected_theme = self.theme_name
        selected_mode = self.mode
        selected_language = self.language

        head = tk.Frame(dialog, bg=self.c("header"), height=40)
        head.pack(fill="x")
        head.pack_propagate(False)
        tk.Label(head, text="SIMAPI — CONFIGURACION VISUAL INICIAL", bg=self.c("header"),
                 fg=self.c("header_text"), font=(self.sans, 9, "bold"), padx=14).pack(side="left", fill="y")
        tk.Label(head, text="PASO 1 DE 1", bg=self.c("header"), fg=self.c("header_text"),
                 font=self.font_tiny, padx=14).pack(side="right", fill="y")

        body = tk.Frame(dialog, bg=self.c("bg"), padx=24, pady=18)
        body.pack(fill="both", expand=True)

        content = tk.Frame(body, bg=self.c("bg"))
        content.pack(fill="both", expand=True)

        def render() -> None:
            set_language(selected_language)
            dialog.title(T("Configuracion visual inicial"))
            palette = THEMES[selected_theme][selected_mode]
            for child in content.winfo_children():
                child.destroy()
            tk.Label(content, text=T("Elige el estilo de interfaz para trabajar"),
                     bg=palette["bg"], fg=palette["text"], font=self.font_title,
                     anchor="w").pack(fill="x")
            tk.Label(content, text=T("Puedes cambiar de estilo, idioma o alternar claro/oscuro en el menu Temas."),
                     bg=palette["bg"], fg=palette["muted"], font=self.font_small,
                     anchor="w").pack(fill="x", pady=(2, 12))

            top_row = tk.Frame(content, bg=palette["bg"])
            top_row.pack(fill="x", pady=(0, 12))
            tk.Label(top_row, text="ILUMINACION", bg=palette["bg"], fg=palette["muted"],
                     font=(self.sans, 8, "bold")).pack(side="left", padx=(0, 8))
            for mode_key, label in (("light", "Claro"), ("dark", "Oscuro")):
                btn = tk.Button(top_row, text=T(label),
                                command=lambda m=mode_key: select_mode(m),
                                bg=palette["accent"] if selected_mode == mode_key else palette["panel2"],
                                fg=palette["accent_text"] if selected_mode == mode_key else palette["text"],
                                activebackground=palette["accent_soft"],
                                activeforeground=palette["text"],
                                relief="flat", bd=0, padx=14, pady=5, font=self.font_small,
                                cursor="hand2", highlightthickness=0)
                btn.pack(side="left", padx=2)

            tk.Label(top_row, text="IDIOMA", bg=palette["bg"], fg=palette["muted"],
                     font=(self.sans, 8, "bold")).pack(side="left", padx=(24, 8))
            for lang_key, label in (("es", "Español"), ("en", "English")):
                btn = tk.Button(top_row, text=label,
                                command=lambda c=lang_key: select_language(c),
                                bg=palette["accent"] if selected_language == lang_key else palette["panel2"],
                                fg=palette["accent_text"] if selected_language == lang_key else palette["text"],
                                activebackground=palette["accent_soft"],
                                activeforeground=palette["text"],
                                relief="flat", bd=0, padx=14, pady=5, font=self.font_small,
                                cursor="hand2", highlightthickness=0)
                btn.pack(side="left", padx=2)

            cards = tk.Frame(content, bg=palette["bg"])
            cards.pack(fill="both", expand=True)
            for index, (key, spec) in enumerate(THEMES.items()):
                theme_palette = spec[selected_mode]
                selected = key == selected_theme
                border = palette["accent"] if selected else palette["border"]
                card = tk.Frame(cards, bg=theme_palette["card"], highlightbackground=border,
                                highlightthickness=2 if selected else 1)
                card.grid(row=0, column=index, sticky="nsew", padx=5, pady=2)
                cards.columnconfigure(index, weight=1)
                swatch = tk.Canvas(card, width=210, height=68, bg=theme_palette["card"],
                                    highlightthickness=0)
                swatch.pack(fill="x", padx=12, pady=(12, 8))
                swatch.create_rectangle(0, 0, 230, 68, fill=theme_palette["bg"], outline="")
                swatch.create_rectangle(0, 0, 230, 16, fill=theme_palette["header"], outline="")
                swatch.create_text(8, 8, text="SimAPI", anchor="w", fill=theme_palette["header_text"],
                                   font=(self.sans, 7, "bold"))
                swatch.create_rectangle(10, 24, 100, 30, fill=theme_palette["accent"], outline="")
                swatch.create_rectangle(10, 36, 190, 40, fill=theme_palette["border"], outline="")
                swatch.create_rectangle(10, 46, 160, 50, fill=theme_palette["border"], outline="")
                swatch.create_rectangle(198, 42, 214, 58, fill=theme_palette["accent"], outline="")
                tk.Label(card, text=T(spec["label"]).upper(), bg=theme_palette["card"],
                         fg=theme_palette["text"], font=(self.sans, 9, "bold"),
                         anchor="w").pack(fill="x", padx=12)
                tk.Label(card, text=T(spec["tagline"]), bg=theme_palette["card"],
                         fg=theme_palette["muted"], font=self.font_tiny, anchor="w",
                         justify="left", wraplength=196).pack(fill="x", padx=12, pady=(3, 8))
                btn = tk.Button(card, text=T("Seleccionado") if selected else T("Seleccionar"),
                                command=lambda k=key: select_theme(k),
                                bg=theme_palette["accent"] if selected else theme_palette["panel2"],
                                fg=theme_palette["accent_text"] if selected else theme_palette["text"],
                                activebackground=theme_palette["accent_soft"],
                                activeforeground=theme_palette["text"],
                                relief="raised" if key == "win95" else "flat", bd=2 if key == "win95" else 0,
                                padx=10, pady=5, font=self.font_small, cursor="hand2",
                                highlightthickness=0)
                btn.pack(fill="x", padx=12, pady=(0, 12))

            tk.Label(content, text=T("Puedes cambiar esto en: Menu > Temas"),
                     bg=palette["bg"], fg=palette["faint"], font=self.font_tiny,
                     anchor="w").pack(fill="x", pady=(10, 0))
            start_btn = tk.Button(content, text=T("Iniciar espacio de trabajo"), command=start,
                                  bg=palette["accent"], fg=palette["accent_text"],
                                  activebackground=palette["border_strong"],
                                  activeforeground=palette["accent_text"], relief="flat", bd=0,
                                  padx=18, pady=8, font=self.font_bold, cursor="hand2",
                                  highlightthickness=0)
            start_btn.pack(side="right", pady=(14, 0))
            tk.Label(content, text=T("El espacio de trabajo comienza con un proyecto vacio."),
                     bg=palette["bg"], fg=palette["muted"], font=self.font_tiny,
                     anchor="w").pack(side="left", pady=(14, 0))

        def select_theme(name: str) -> None:
            nonlocal selected_theme
            selected_theme = name
            render()

        def select_mode(mode: str) -> None:
            nonlocal selected_mode
            selected_mode = mode
            render()

        def select_language(language: str) -> None:
            nonlocal selected_language
            selected_language = language
            render()

        def start() -> None:
            self.theme_name = selected_theme
            self.mode = selected_mode
            self.language = selected_language
            set_language(self.language)
            self._persist_theme()
            dialog.grab_release()
            dialog.destroy()
            self.welcome = None
            self._build_all()
            mode_label = "oscuro" if self.mode == "dark" else "claro"
            self.set_status(T("Tema {name} · modo {mode}.",
                              name=T(THEMES[self.theme_name]["label"]), mode=T(mode_label)))

        dialog.protocol("WM_DELETE_WINDOW", start)
        dialog.bind("<Escape>", lambda e: start())
        render()
        dialog.grab_set()

    def show_shortcuts(self) -> None:
        messagebox.showinfo(
            T("Atajos de teclado"),
            T("Ctrl+N   Nuevo proyecto\n"
              "Ctrl+Shift+N   Nuevo proyecto vacío\n"
              "Ctrl+O   Importar proyecto\n"
              "Ctrl+S   Exportar espacio de trabajo\n"
              "Ctrl+E   Exportar documentacion del proyecto\n"
              "Ctrl+1   Rutas y endpoints\n"
              "Ctrl+2   Entidades y esquemas\n"
              "Ctrl+3   Seguridad y cookies\n"
              "Ctrl+4   Memoria en vivo\n"
              "Ctrl+B   Mostrar u ocultar simulador\n"
              "F5       Enviar peticion HTTP\n"
              "Ctrl+Q   Salir"),
            parent=self.root,
        )

    def show_about(self) -> None:
        messagebox.showinfo(
            T("Acerca de SimAPI"),
            T("SimAPI {version}\n"
              "Entorno local de simulacion REST para escritorio.\n\n"
              "Interfaz nativa con Tkinter y backend Python de biblioteca estandar.\n"
              "Temas: Suizo, Industrial y Clasico 95, en claro y oscuro.\n\n"
              "Estado: {path}",
              version=VERSION, path=self.store.data_file),
            parent=self.root,
        )


def run_desktop(store: Store, manager: ServerManager, host: str = "127.0.0.1",
                show_welcome: bool = True) -> int:
    root = tk.Tk()
    app = SimAPIWindow(root, store, manager, host=host, show_welcome=show_welcome)
    try:
        root.mainloop()
    finally:
        try:
            manager.shutdown()
        except Exception:
            pass
    return 0
