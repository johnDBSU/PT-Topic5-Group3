"""Banker's Algorithm -- native desktop GUI (tkinter) with light and dark themes.

Run with a Python interpreter that ships tkinter:

    python bankers_gui.py
    python bankers_gui.py --theme dark
"""
from __future__ import annotations

import argparse
import ctypes
import os
import sys
from typing import Callable, Sequence

# Make sibling imports work when Python runs in isolated mode.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    import tkinter as tk
    from tkinter import ttk
except ImportError as exc:
    raise SystemExit(
        f'tkinter is not available in {sys.executable}.\n'
        f'Use a Python interpreter that includes tkinter to run bankers_gui.py.\n'
        f'({exc})'
    ) from exc

from bankers_algo import (
    ERROR,
    EXAMPLE_STATES,
    GRANT,
    SafetyResult,
    check_request,
    derive,
    release,
    safety,
)


def fmt(vec: Sequence[int]) -> str:
    return '(' + ' '.join(str(x) for x in vec) + ')'

THEMES: dict[str, dict[str, str]] = {
    'dark': {
        'bg': '#0b1015',
        'panel': '#121a23',
        'panel_alt': '#0e161e',
        'field': '#0a1118',
        'field_total': '#0c1b26',
        'field_total_fg': '#cdefff',
        'field_bad': '#241016',
        'field_bad_fg': '#ffb3be',
        'line': '#22303e',
        'line_soft': '#1a2632',
        'line_total': '#2a4b62',
        'text': '#e6edf3',
        'text_head': '#c3d2e1',
        'muted': '#8b9aab',
        'dim': '#5c6c7d',
        'accent': '#4cc2ff',
        'accent_fg': '#04151f',
        'accent_active': '#7bd6ff',
        'accent_pressed': '#38a9dd',
        'accent_disabled_bg': '#24333f',
        'accent_disabled_fg': '#6f8294',
        'btn_active': '#1b2735',
        'btn_pressed': '#0e141b',
        'select_bg': '#1c3446',
        'scroll_bg': '#283b4d',
        'scroll_active': '#3b5368',
        'scroll_trough': '#0e161e',
        'log_bg': '#0a1016',
        'log_fg': '#c3d2e1',
        'log_hdr': '#9fb4c8',
        'log_ok': '#7fe3b6',
        'log_no': '#ff9aa8',
        'good': '#46d39a',
        'bad': '#ff6b81',
        'warn': '#ffc857',
        'banner_idle_bg': '#0e161e',
        'banner_idle_border': '#1a2632',
        'banner_idle_badge_bg': '#1c2835',
        'banner_idle_badge_fg': '#8b9aab',
        'banner_good_bg': '#0c1f19',
        'banner_good_border': '#1d4638',
        'banner_good_badge_bg': '#46d39a',
        'banner_good_badge_fg': '#071b14',
        'banner_bad_bg': '#231117',
        'banner_bad_border': '#4a2029',
        'banner_bad_badge_bg': '#ff6b81',
        'banner_bad_badge_fg': '#24080d',
        'banner_wait_bg': '#211b0f',
        'banner_wait_border': '#4a3b1c',
        'banner_wait_badge_bg': '#ffc857',
        'banner_wait_badge_fg': '#211600',
    },
    'light': {
        'bg': '#f4f6f9',
        'panel': '#ffffff',
        'panel_alt': '#f1f5f9',
        'field': '#ffffff',
        'field_total': '#eaf4fc',
        'field_total_fg': '#0b4f78',
        'field_bad': '#fdecee',
        'field_bad_fg': '#a61b2b',
        'line': '#cfd8e3',
        'line_soft': '#e2e8f0',
        'line_total': '#8cc4e8',
        'text': '#16202a',
        'text_head': '#2b3c4d',
        'muted': '#4f6275',
        'dim': '#6e8092',
        'accent': '#0078d4',
        'accent_fg': '#ffffff',
        'accent_active': '#1084dd',
        'accent_pressed': '#005fa3',
        'accent_disabled_bg': '#cbd6e2',
        'accent_disabled_fg': '#7a8c9e',
        'btn_active': '#eaf0f6',
        'btn_pressed': '#dce5ef',
        'select_bg': '#cfe5fa',
        'scroll_bg': '#b9c6d4',
        'scroll_active': '#93a5b8',
        'scroll_trough': '#edf2f7',
        'log_bg': '#fafbfd',
        'log_fg': '#243240',
        'log_hdr': '#4a5f73',
        'log_ok': '#127a48',
        'log_no': '#c0263b',
        'good': '#14804a',
        'bad': '#c62839',
        'warn': '#b86e00',
        'banner_idle_bg': '#f1f5f9',
        'banner_idle_border': '#d8e1ea',
        'banner_idle_badge_bg': '#dde6ef',
        'banner_idle_badge_fg': '#47596b',
        'banner_good_bg': '#eaf8f1',
        'banner_good_border': '#a6dfc1',
        'banner_good_badge_bg': '#14804a',
        'banner_good_badge_fg': '#ffffff',
        'banner_bad_bg': '#fdecee',
        'banner_bad_border': '#f3b7bf',
        'banner_bad_badge_bg': '#c62839',
        'banner_bad_badge_fg': '#ffffff',
        'banner_wait_bg': '#fff6e5',
        'banner_wait_border': '#f0cf8b',
        'banner_wait_badge_bg': '#c47600',
        'banner_wait_badge_fg': '#ffffff',
    },
}

FONT_UI = ('Segoe UI', 9)
FONT_TINY = ('Segoe UI', 7, 'bold')
FONT_TITLE = ('Segoe UI', 15, 'bold')
FONT_MONO = ('Consolas', 10)
FONT_MONO_SMALL = ('Consolas', 9)


class BankersApp:
    MAX_PROCESSES = 12
    MAX_RESOURCES = 10
    MATRIX_MAX_HEIGHT = 270
    LOG_MAX_LINES = 1000

    def __init__(self, root: tk.Tk, theme: str = 'light') -> None:
        self.root = root
        self.theme_name = theme if theme in THEMES else 'light'
        self.n = 5
        self.m = 3
        self._suspend_edits = False
        self._fit_job: str | None = None
        self._banner_state: tuple[str, str] = ('idle', 'Ready')

        # Static widget registries for live theme switching
        self._bg_frames: list[tk.Frame] = []
        self._panel_frames: list[tk.Frame] = []
        self._cards: list[tk.Frame] = []
        self._rules: list[tk.Frame] = []
        self._bg_labels_title: list[tk.Label] = []
        self._bg_labels_dim: list[tk.Label] = []
        self._panel_labels_head: list[tk.Label] = []
        self._panel_labels_muted: list[tk.Label] = []
        self._panel_labels_dim: list[tk.Label] = []

        # Dynamic widget registries cleared on rebuild
        self._total_boxes: list[tk.Frame] = []
        self._total_labels_dim: list[tk.Label] = []
        self._matrix_labels_muted: list[tk.Label] = []
        self._matrix_labels_dim: list[tk.Label] = []
        self._req_boxes: list[tk.Frame] = []
        self._req_labels_dim: list[tk.Label] = []

        self.total_vars: list[tk.StringVar] = []
        self.total_entries: list[tk.Entry] = []
        self.alloc_vars: list[list[tk.StringVar]] = []
        self.alloc_entries: list[list[tk.Entry]] = []
        self.max_vars: list[list[tk.StringVar]] = []
        self.max_entries: list[list[tk.Entry]] = []
        self.need_labels: list[list[tk.Label]] = []
        self.req_vars: list[tk.StringVar] = []
        self.req_entries: list[tk.Entry] = []

        root.title("Banker's Algorithm")
        root.configure(bg=self.t['bg'])
        root.minsize(1060, 690)
        self._center(1220, 710)
        root.grid_columnconfigure(0, weight=1)
        root.grid_rowconfigure(2, weight=1)

        self._digits_cmd = root.register(self._digits_only)
        self._configure_style()
        self._build_header()
        self._build_body()
        root.bind('<Control-Return>', lambda _event: self.check_safety())
        root.bind('<F5>', lambda _event: self.check_safety())
        root.bind('<Configure>', self._on_root_configure)

        self.load_example()

    @property
    def t(self) -> dict[str, str]:
        return THEMES[self.theme_name]

    # ---------------------------------------------------------------- styling

    def _center(self, width: int, height: int) -> None:
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        width = min(width, max(640, screen_w - 40))
        height = min(height, max(480, screen_h - 60))
        x = max(0, (screen_w - width) // 2)
        y = max(0, (screen_h - height) // 2 - 10)
        self.root.geometry(f'{width}x{height}+{x}+{y}')

    def _configure_style(self) -> None:
        t = self.t
        style = ttk.Style(self.root)
        style.theme_use('clam')
        style.configure('.', background=t['bg'], foreground=t['text'], font=FONT_UI)
        style.configure('TFrame', background=t['bg'])
        style.configure(
            'TButton',
            background=t['panel'],
            foreground=t['text'],
            bordercolor=t['line'],
            lightcolor=t['line'],
            darkcolor=t['line'],
            borderwidth=1,
            focusthickness=0,
            padding=(12, 6),
            font=FONT_UI,
            relief='flat',
        )
        style.map(
            'TButton',
            background=[('active', t['btn_active']), ('pressed', t['btn_pressed'])],
            foreground=[('disabled', t['dim'])],
        )
        style.configure(
            'Primary.TButton',
            background=t['accent'],
            foreground=t['accent_fg'],
            borderwidth=0,
            padding=(14, 7),
            font=('Segoe UI', 9, 'bold'),
        )
        style.map(
            'Primary.TButton',
            background=[
                ('active', t['accent_active']),
                ('pressed', t['accent_pressed']),
                ('disabled', t['accent_disabled_bg']),
            ],
            foreground=[('disabled', t['accent_disabled_fg'])],
        )
        style.configure(
            'Ghost.TButton',
            background=t['panel'],
            foreground=t['muted'],
            padding=(10, 6),
        )
        style.map(
            'Ghost.TButton',
            background=[('active', t['panel_alt']), ('pressed', t['btn_pressed'])],
            foreground=[('active', t['text']), ('disabled', t['dim'])],
        )
        style.configure(
            'TSpinbox',
            fieldbackground=t['field'],
            background=t['field'],
            foreground=t['text'],
            arrowcolor=t['muted'],
            bordercolor=t['line'],
            lightcolor=t['line'],
            darkcolor=t['line'],
            insertcolor=t['text'],
            padding=(6, 4),
        )
        style.map(
            'TSpinbox',
            bordercolor=[('focus', t['accent'])],
            arrowcolor=[('active', t['text'])],
        )
        style.configure(
            'TCombobox',
            fieldbackground=t['field'],
            background=t['field'],
            foreground=t['text'],
            arrowcolor=t['muted'],
            bordercolor=t['line'],
            lightcolor=t['line'],
            darkcolor=t['line'],
            padding=(6, 4),
        )
        style.map(
            'TCombobox',
            fieldbackground=[('readonly', t['field'])],
            foreground=[('readonly', t['text'])],
            selectbackground=[('readonly', t['field'])],
            selectforeground=[('readonly', t['text'])],
            bordercolor=[('focus', t['accent'])],
        )
        self.root.option_add('*TCombobox*Listbox.background', t['field'])
        self.root.option_add('*TCombobox*Listbox.foreground', t['text'])
        self.root.option_add('*TCombobox*Listbox.selectBackground', t['select_bg'])
        self.root.option_add('*TCombobox*Listbox.selectForeground', t['text'])
        self.root.option_add('*TCombobox*Listbox.font', FONT_UI)

        for orient in ('Vertical', 'Horizontal'):
            style.configure(
                f'{orient}.TScrollbar',
                background=t['scroll_bg'],
                troughcolor=t['scroll_trough'],
                bordercolor=t['scroll_trough'],
                arrowcolor=t['muted'],
                lightcolor=t['scroll_bg'],
                darkcolor=t['scroll_bg'],
                width=10,
                arrowsize=10,
            )
            style.map(f'{orient}.TScrollbar', background=[('active', t['scroll_active'])])

    def _configure_log_tags(self) -> None:
        t = self.t
        self.log.tag_configure('hdr', foreground=t['log_hdr'])
        self.log.tag_configure('dim', foreground=t['dim'])
        self.log.tag_configure('ok', foreground=t['log_ok'])
        self.log.tag_configure('no', foreground=t['log_no'])
        self.log.tag_configure('safe', foreground=t['good'], font=('Consolas', 9, 'bold'))
        self.log.tag_configure('bad', foreground=t['bad'], font=('Consolas', 9, 'bold'))
        self.log.tag_configure('grant', foreground=t['good'], font=('Consolas', 9, 'bold'))
        self.log.tag_configure('wait', foreground=t['warn'], font=('Consolas', 9, 'bold'))
        self.log.tag_configure('rule', foreground=t['accent'], font=('Segoe UI', 8, 'bold'))

    def toggle_theme(self) -> None:
        self.set_theme('light' if self.theme_name == 'dark' else 'dark')

    def set_theme(self, name: str) -> None:
        if name not in THEMES:
            return
        self.theme_name = name
        t = self.t
        self._configure_style()
        self.root.configure(bg=t['bg'])

        for frame in self._bg_frames:
            frame.configure(bg=t['bg'])
        for frame in self._panel_frames:
            frame.configure(bg=t['panel'])
        for card in self._cards:
            card.configure(bg=t['panel'], highlightbackground=t['line'])
        for rule in self._rules:
            rule.configure(bg=t['line_soft'])

        for label in self._bg_labels_title:
            label.configure(bg=t['bg'], fg=t['text'])
        for label in self._bg_labels_dim:
            label.configure(bg=t['bg'], fg=t['dim'])
        for label in self._panel_labels_head:
            label.configure(bg=t['panel'], fg=t['text_head'])
        for label in self._panel_labels_muted:
            label.configure(bg=t['panel'], fg=t['muted'])
        for label in self._panel_labels_dim:
            label.configure(bg=t['panel'], fg=t['dim'])

        for box in self._total_boxes + self._req_boxes:
            box.configure(bg=t['panel'])
        for label in self._total_labels_dim + self._matrix_labels_dim + self._req_labels_dim:
            label.configure(bg=t['panel'], fg=t['dim'])
        for label in self._matrix_labels_muted:
            label.configure(bg=t['panel'], fg=t['muted'])

        self.canvas.configure(bg=t['panel'])
        self.matrix_frame.configure(bg=t['panel'])
        self._log_content.configure(bg=t['log_bg'])
        self.log.configure(
            bg=t['log_bg'],
            fg=t['log_fg'],
            insertbackground=t['log_fg'],
            selectbackground=t['select_bg'],
        )
        self._configure_log_tags()

        for entry in self.req_entries:
            self._paint_entry(entry, 'req', True)

        try:
            popdown = self.root.tk.call('ttk::combobox::PopdownWindow', self.pid_box)
            self.root.tk.call(
                f'{popdown}.f.l',
                'configure',
                '-background', t['field'],
                '-foreground', t['text'],
                '-selectbackground', t['select_bg'],
                '-selectforeground', t['text'],
            )
        except Exception:
            pass

        self.theme_btn.configure(text=self._theme_button_label())
        self._refresh_derived()
        self._set_banner(*self._banner_state)
        _set_titlebar_theme(self.root, dark=(self.theme_name == 'dark'))

    def _theme_button_label(self) -> str:
        return 'Light theme' if self.theme_name == 'dark' else 'Dark theme'

    def _bg_frame(self, parent: tk.Misc) -> tk.Frame:
        frame = tk.Frame(parent, bg=self.t['bg'])
        self._bg_frames.append(frame)
        return frame

    def _panel_frame(self, parent: tk.Misc) -> tk.Frame:
        frame = tk.Frame(parent, bg=self.t['panel'])
        self._panel_frames.append(frame)
        return frame

    def _card(self, parent: tk.Misc) -> tk.Frame:
        card = tk.Frame(
            parent,
            bg=self.t['panel'],
            highlightthickness=1,
            highlightbackground=self.t['line'],
        )
        self._cards.append(card)
        return card

    def _rule(self, parent: tk.Misc) -> tk.Frame:
        rule = tk.Frame(parent, bg=self.t['line_soft'], height=1)
        self._rules.append(rule)
        return rule

    # ----------------------------------------------------------------- header

    def _build_header(self) -> None:
        header = self._bg_frame(self.root)
        header.grid(row=0, column=0, sticky='ew', padx=22, pady=(15, 13))
        header.grid_columnconfigure(0, weight=1)

        title = tk.Label(
            header,
            text="Banker's Algorithm",
            bg=self.t['bg'],
            fg=self.t['text'],
            font=FONT_TITLE,
        )
        title.grid(row=0, column=0, sticky='w')
        self._bg_labels_title.append(title)

        controls = self._bg_frame(header)
        controls.grid(row=0, column=1, sticky='e')

        self.n_var = tk.StringVar(value=str(self.n))
        self.m_var = tk.StringVar(value=str(self.m))
        self._dim_control(
            controls, 'PROCESSES', self.n_var, self.MAX_PROCESSES
        ).pack(side='left', padx=(0, 10))
        self._dim_control(
            controls, 'RESOURCES', self.m_var, self.MAX_RESOURCES
        ).pack(side='left', padx=(0, 12))

        examples = self._bg_frame(controls)
        examples.pack(side='left', padx=(0, 10))
        ex_lbl = tk.Label(
            examples, text='LOAD EXAMPLE', bg=self.t['bg'], fg=self.t['dim'], font=FONT_TINY
        )
        ex_lbl.pack(anchor='w', pady=(0, 3))
        self._bg_labels_dim.append(ex_lbl)
        ex_row = self._bg_frame(examples)
        ex_row.pack(anchor='w')
        for idx in (1, 2, 3):
            ttk.Button(
                ex_row,
                text=str(idx),
                width=3,
                style='Ghost.TButton',
                command=lambda i=idx: self.load_example(i),
            ).pack(side='left', padx=(0, 4 if idx < 3 else 0))

        buttons = self._bg_frame(controls)
        buttons.pack(side='left', pady=(13, 0))
        ttk.Button(
            buttons, text='Rebuild', style='Ghost.TButton', command=self.rebuild
        ).pack(side='left', padx=(0, 6))
        ttk.Button(
            buttons, text='Clear', style='Ghost.TButton', command=self.clear_inputs
        ).pack(side='left', padx=(0, 6))
        self.theme_btn = ttk.Button(
            buttons,
            text=self._theme_button_label(),
            style='Ghost.TButton',
            command=self.toggle_theme,
        )
        self.theme_btn.pack(side='left')

        self._rule(self.root).grid(row=1, column=0, sticky='ew', padx=22)

    def _dim_control(
        self,
        parent: tk.Misc,
        label: str,
        var: tk.StringVar,
        maximum: int,
    ) -> tk.Frame:
        frame = self._bg_frame(parent)
        lbl = tk.Label(frame, text=label, bg=self.t['bg'], fg=self.t['dim'], font=FONT_TINY)
        lbl.pack(anchor='w', pady=(0, 3))
        self._bg_labels_dim.append(lbl)
        ttk.Spinbox(
            frame,
            from_=1,
            to=maximum,
            textvariable=var,
            width=5,
            justify='center',
            style='TSpinbox',
        ).pack(anchor='w')
        return frame

    # ------------------------------------------------------------------- body

    def _build_body(self) -> None:
        body = self._bg_frame(self.root)
        body.grid(row=2, column=0, sticky='nsew', padx=22, pady=(14, 16))
        body.grid_columnconfigure(0, weight=1, uniform='col')
        body.grid_columnconfigure(1, weight=1, uniform='col')
        body.grid_rowconfigure(0, weight=1)

        left = self._bg_frame(body)
        left.grid(row=0, column=0, sticky='new')
        left.grid_columnconfigure(0, weight=1)

        self._build_matrix_card(left)
        self._build_action_card(left)
        self._build_log_card(body)

    # ------------------------------------------------------------ matrix card

    def _build_matrix_card(self, parent: tk.Misc) -> None:
        card = self._card(parent)
        card.grid(row=0, column=0, sticky='ew')
        card.grid_columnconfigure(0, weight=1)

        head = self._panel_frame(card)
        head.grid(row=0, column=0, sticky='ew')
        head.grid_columnconfigure(0, weight=1)
        head_lbl = tk.Label(
            head,
            text='SYSTEM STATE',
            bg=self.t['panel'],
            fg=self.t['text_head'],
            font=('Segoe UI', 8, 'bold'),
        )
        head_lbl.grid(row=0, column=0, sticky='w', padx=16, pady=(12, 8))
        self._panel_labels_head.append(head_lbl)

        head_right = self._panel_frame(head)
        head_right.grid(row=0, column=1, sticky='e', padx=16, pady=(8, 6))
        ttk.Button(
            head_right,
            text='Check safety',
            style='Primary.TButton',
            command=self.check_safety,
            cursor='hand2',
        ).pack(side='left')

        self._rule(card).grid(row=1, column=0, sticky='ew')

        summary = self._panel_frame(card)
        summary.grid(row=2, column=0, sticky='ew')
        self._build_summary(summary)

        holder = self._panel_frame(card)
        holder.grid(row=3, column=0, sticky='ew')
        holder.grid_columnconfigure(0, weight=1)

        self.canvas = tk.Canvas(
            holder, bg=self.t['panel'], highlightthickness=0, bd=0, height=240
        )
        self.canvas.grid(row=0, column=0, sticky='ew', padx=(10, 0), pady=(2, 0))
        self.vbar = ttk.Scrollbar(
            holder,
            orient='vertical',
            command=self.canvas.yview,
            style='Vertical.TScrollbar',
        )
        self.vbar.grid(row=0, column=1, sticky='ns', padx=(0, 6), pady=(2, 0))
        self.hbar = ttk.Scrollbar(
            holder,
            orient='horizontal',
            command=self.canvas.xview,
            style='Horizontal.TScrollbar',
        )
        self.hbar.grid(row=1, column=0, sticky='ew', padx=(10, 0), pady=(2, 4))
        self.canvas.configure(
            yscrollcommand=self.vbar.set,
            xscrollcommand=self.hbar.set,
        )

        self.matrix_frame = tk.Frame(self.canvas, bg=self.t['panel'])
        self.matrix_window = self.canvas.create_window(
            (0, 0), window=self.matrix_frame, anchor='nw'
        )
        self._bind_wheel(self.canvas)
        self._bind_wheel(self.matrix_frame)
        self.canvas.bind('<Configure>', self._sync_matrix_width)
        self.matrix_frame.bind('<Configure>', self._sync_scrollregion)

        self._rule(card).grid(row=4, column=0, sticky='ew')
        self._build_banner(card)

    def _build_summary(self, parent: tk.Misc) -> None:
        totals = self._panel_frame(parent)
        totals.pack(fill='x', padx=16, pady=(9, 2))
        tot_lbl = tk.Label(
            totals, text='TOTAL', bg=self.t['panel'], fg=self.t['muted'], font=FONT_TINY
        )
        tot_lbl.pack(side='left', padx=(0, 12))
        self._panel_labels_muted.append(tot_lbl)

        self.total_fields = self._panel_frame(totals)
        self.total_fields.pack(side='left')

        avail_row = self._panel_frame(parent)
        avail_row.pack(fill='x', padx=16, pady=(2, 2))
        av_lbl = tk.Label(
            avail_row,
            text='AVAILABLE',
            bg=self.t['panel'],
            fg=self.t['muted'],
            font=FONT_TINY,
        )
        av_lbl.pack(side='left', padx=(0, 12))
        self._panel_labels_muted.append(av_lbl)

        self.available_label = tk.Label(
            avail_row,
            text=self._placeholder_vec(),
            bg=self.t['panel'],
            fg=self.t['accent'],
            font=FONT_MONO,
        )
        self.available_label.pack(side='left')

        avail_formula = tk.Label(
            avail_row,
            text='= Total \u2212 \u03a3Allocation',
            bg=self.t['panel'],
            fg=self.t['dim'],
            font=('Consolas', 8),
        )
        avail_formula.pack(side='left', padx=(10, 0))
        self._panel_labels_dim.append(avail_formula)

        formula_row = self._panel_frame(parent)
        formula_row.pack(fill='x', padx=16, pady=(0, 8))
        formula_lbl = tk.Label(
            formula_row,
            text='Work = Available   \u00b7   Need = Max \u2212 Allocation   \u00b7   Need \u2264 Work \u2192 Work += Allocation',
            bg=self.t['panel'],
            fg=self.t['dim'],
            font=('Consolas', 8),
            anchor='w',
        )
        formula_lbl.pack(side='left')
        self._panel_labels_dim.append(formula_lbl)

    def _build_banner(self, parent: tk.Misc) -> None:
        self.banner = tk.Frame(
            parent,
            bg=self.t['banner_idle_bg'],
            highlightthickness=1,
            highlightbackground=self.t['banner_idle_border'],
        )
        self.banner.grid(row=5, column=0, sticky='ew')
        self.banner.grid_columnconfigure(1, weight=1)
        self.banner_badge = tk.Label(
            self.banner,
            text='IDLE',
            bg=self.t['banner_idle_badge_bg'],
            fg=self.t['banner_idle_badge_fg'],
            font=('Segoe UI', 8, 'bold'),
            padx=9,
            pady=4,
        )
        self.banner_badge.grid(row=0, column=0, sticky='w', padx=(14, 12), pady=11)
        self.banner_title = tk.Label(
            self.banner,
            text='Ready',
            bg=self.t['banner_idle_bg'],
            fg=self.t['muted'],
            font=FONT_UI,
            anchor='w',
            justify='left',
            wraplength=520,
        )
        self.banner_title.grid(row=0, column=1, sticky='ew', padx=(0, 14), pady=11)

    # ------------------------------------------------------------ action card

    def _build_action_card(self, parent: tk.Misc) -> None:
        card = self._card(parent)
        card.grid(row=1, column=0, sticky='ew', pady=(14, 0))
        card.grid_columnconfigure(0, weight=1)

        top = self._panel_frame(card)
        top.grid(row=0, column=0, sticky='ew', padx=16, pady=(12, 8))
        top.grid_columnconfigure(2, weight=1)

        process = self._panel_frame(top)
        process.grid(row=0, column=0, sticky='nw')
        proc_lbl = tk.Label(
            process, text='PROCESS', bg=self.t['panel'], fg=self.t['dim'], font=FONT_TINY
        )
        proc_lbl.pack(anchor='w', pady=(0, 3))
        self._panel_labels_dim.append(proc_lbl)

        self.pid_var = tk.StringVar(value='P0')
        self.pid_box = ttk.Combobox(
            process,
            textvariable=self.pid_var,
            width=5,
            state='readonly',
            justify='center',
            font=FONT_MONO_SMALL,
            style='TCombobox',
        )
        self.pid_box.pack(anchor='w')

        vec_lbl = tk.Label(
            top, text='VECTOR', bg=self.t['panel'], fg=self.t['dim'], font=FONT_TINY
        )
        vec_lbl.grid(row=0, column=1, sticky='nw', padx=(18, 8), pady=(0, 3))
        self._panel_labels_dim.append(vec_lbl)

        self.req_container = self._panel_frame(top)
        self.req_container.grid(row=0, column=2, sticky='w')

        actions = self._panel_frame(card)
        actions.grid(row=1, column=0, sticky='ew', padx=16, pady=(2, 12))
        ttk.Button(
            actions,
            text='Request',
            style='Primary.TButton',
            command=self.send_request,
            cursor='hand2',
        ).pack(side='left', padx=(0, 8))
        ttk.Button(
            actions,
            text='Release',
            style='TButton',
            command=self.send_release,
            cursor='hand2',
        ).pack(side='left')

    # --------------------------------------------------------------- log card

    def _build_log_card(self, parent: tk.Misc) -> None:
        card = self._card(parent)
        card.grid(row=0, column=1, sticky='nsew', padx=(16, 0))
        card.grid_columnconfigure(0, weight=1)
        card.grid_rowconfigure(2, weight=1)

        head = self._panel_frame(card)
        head.grid(row=0, column=0, sticky='ew')
        head.grid_columnconfigure(0, weight=1)
        trace_lbl = tk.Label(
            head,
            text='TRACE',
            bg=self.t['panel'],
            fg=self.t['text_head'],
            font=('Segoe UI', 8, 'bold'),
        )
        trace_lbl.grid(row=0, column=0, sticky='w', padx=16, pady=(12, 8))
        self._panel_labels_head.append(trace_lbl)

        ttk.Button(
            head,
            text='Clear log',
            style='Ghost.TButton',
            command=self.clear_log,
            cursor='hand2',
        ).grid(row=0, column=1, sticky='e', padx=12, pady=(6, 4))
        self._rule(card).grid(row=1, column=0, sticky='ew')

        self._log_content = tk.Frame(card, bg=self.t['log_bg'])
        self._log_content.grid(row=2, column=0, sticky='nsew')
        self._log_content.grid_columnconfigure(0, weight=1)
        self._log_content.grid_rowconfigure(0, weight=1)
        self.log = tk.Text(
            self._log_content,
            bg=self.t['log_bg'],
            fg=self.t['log_fg'],
            insertbackground=self.t['log_fg'],
            selectbackground=self.t['select_bg'],
            relief='flat',
            bd=0,
            highlightthickness=0,
            wrap='word',
            font=('Consolas', 9),
            padx=14,
            pady=12,
            width=1,
            height=1,
            spacing1=1,
            spacing3=1,
            state='disabled',
        )
        self.log.grid(row=0, column=0, sticky='nsew')
        log_bar = ttk.Scrollbar(
            self._log_content,
            orient='vertical',
            command=self.log.yview,
            style='Vertical.TScrollbar',
        )
        log_bar.grid(row=0, column=1, sticky='ns', padx=(0, 6), pady=6)
        self.log.configure(yscrollcommand=log_bar.set)
        self._configure_log_tags()

    # ------------------------------------------------------------- grid build

    def _build_matrix(self, seed: dict[str, object]) -> None:
        for child in self.matrix_frame.winfo_children():
            child.destroy()
        for c in range(3 * self.m + 1):
            self.matrix_frame.grid_columnconfigure(c, weight=0)
        self.matrix_frame.grid_columnconfigure(0, minsize=56)
        for c in range(1, 3 * self.m + 1):
            self.matrix_frame.grid_columnconfigure(c, weight=1, uniform='cell', minsize=34)

        self._total_boxes = []
        self._total_labels_dim = []
        self._matrix_labels_muted = []
        self._matrix_labels_dim = []

        self.total_vars = []
        self.total_entries = []
        self.alloc_vars = []
        self.alloc_entries = []
        self.max_vars = []
        self.max_entries = []
        self.need_labels = []

        self._build_total_fields(seed)
        self._grid_header()
        for p in range(self.n):
            self._grid_process_row(p, seed)
        self._sync_need_labels()
        self.root.after_idle(self._fit_matrix)

    @staticmethod
    def _seed_value(seed: dict[str, object], kind: str, p: int, r: int) -> int:
        if kind == 'total':
            rows = seed.get('total') or []
            value = rows[r] if isinstance(rows, list) and r < len(rows) else 0
        else:
            rows = seed.get(kind) or []
            row = rows[p] if isinstance(rows, list) and p < len(rows) else []
            value = row[r] if isinstance(row, list) and r < len(row) else 0
        return 0 if value is None else int(value)

    def _build_total_fields(self, seed: dict[str, object]) -> None:
        for child in self.total_fields.winfo_children():
            child.destroy()
        for r in range(self.m):
            box = tk.Frame(self.total_fields, bg=self.t['panel'])
            box.pack(side='left', padx=(0, 8))
            self._total_boxes.append(box)
            lbl = tk.Label(
                box, text=f'R{r}', bg=self.t['panel'], fg=self.t['dim'], font=('Consolas', 8)
            )
            lbl.pack(anchor='center')
            self._total_labels_dim.append(lbl)
            var = tk.StringVar(value=str(self._seed_value(seed, 'total', 0, r)))
            entry = self._entry(box, var, width=4)
            entry.pack(anchor='center')
            var.trace_add('write', self._on_edit)
            self.total_vars.append(var)
            self.total_entries.append(entry)

    def _grid_header(self) -> None:
        proc_hdr = tk.Label(
            self.matrix_frame,
            text='PROCESS',
            bg=self.t['panel'],
            fg=self.t['dim'],
            font=FONT_TINY,
            anchor='w',
        )
        proc_hdr.grid(row=0, column=0, sticky='w', padx=(8, 0), pady=(4, 0))
        self._matrix_labels_dim.append(proc_hdr)

        for index, title in enumerate(('ALLOCATION', 'MAX', 'NEED')):
            start = 1 + index * self.m
            sec_lbl = tk.Label(
                self.matrix_frame,
                text=title,
                bg=self.t['panel'],
                fg=self.t['muted'],
                font=FONT_TINY,
            )
            sec_lbl.grid(
                row=0, column=start, columnspan=self.m, sticky='ew', padx=4, pady=(4, 0)
            )
            self._matrix_labels_muted.append(sec_lbl)

        for index in range(3):
            for r in range(self.m):
                col = 1 + index * self.m + r
                col_lbl = tk.Label(
                    self.matrix_frame,
                    text=f'R{r}',
                    bg=self.t['panel'],
                    fg=self.t['dim'],
                    font=('Consolas', 8),
                )
                col_lbl.grid(row=1, column=col, sticky='ew', pady=(1, 3))
                self._matrix_labels_dim.append(col_lbl)

    def _grid_process_row(self, p: int, seed: dict[str, object]) -> None:
        row = 2 + p
        p_lbl = tk.Label(
            self.matrix_frame,
            text=f'P{p}',
            bg=self.t['panel'],
            fg=self.t['muted'],
            font=FONT_MONO_SMALL,
            anchor='w',
        )
        p_lbl.grid(row=row, column=0, sticky='w', padx=(8, 2), pady=2)
        self._matrix_labels_muted.append(p_lbl)

        alloc_vars: list[tk.StringVar] = []
        alloc_entries: list[tk.Entry] = []
        max_vars: list[tk.StringVar] = []
        max_entries: list[tk.Entry] = []
        need_labels: list[tk.Label] = []

        for r in range(self.m):
            col = 1 + r
            var = tk.StringVar(value=str(self._seed_value(seed, 'alloc', p, r)))
            entry = self._entry(self.matrix_frame, var, width=3)
            entry.grid(
                row=row,
                column=col,
                sticky='ew',
                padx=(1, 6 if r == self.m - 1 else 1),
                pady=2,
                ipady=3,
            )
            var.trace_add('write', self._on_edit)
            self._bind_wheel(entry)
            alloc_vars.append(var)
            alloc_entries.append(entry)

        for r in range(self.m):
            col = 1 + self.m + r
            var = tk.StringVar(value=str(self._seed_value(seed, 'maxim', p, r)))
            entry = self._entry(self.matrix_frame, var, width=3)
            entry.grid(
                row=row,
                column=col,
                sticky='ew',
                padx=(6 if r == 0 else 1, 6 if r == self.m - 1 else 1),
                pady=2,
                ipady=3,
            )
            var.trace_add('write', self._on_edit)
            self._bind_wheel(entry)
            max_vars.append(var)
            max_entries.append(entry)

        for r in range(self.m):
            col = 1 + 2 * self.m + r
            label = tk.Label(
                self.matrix_frame,
                text='\u00b7',
                bg=self.t['panel_alt'],
                fg=self.t['text'],
                font=FONT_MONO,
                anchor='center',
                padx=2,
                pady=5,
                highlightthickness=1,
                highlightbackground=self.t['line_soft'],
            )
            label.grid(
                row=row,
                column=col,
                sticky='ew',
                padx=(6 if r == 0 else 1, 1),
                pady=2,
            )
            self._bind_wheel(label)
            need_labels.append(label)

        self.alloc_vars.append(alloc_vars)
        self.alloc_entries.append(alloc_entries)
        self.max_vars.append(max_vars)
        self.max_entries.append(max_entries)
        self.need_labels.append(need_labels)

    def _entry(
        self,
        parent: tk.Misc,
        var: tk.StringVar,
        width: int,
        on_submit: Callable[[], None] | None = None,
    ) -> tk.Entry:
        t = self.t
        handler = on_submit or self.check_safety
        entry = tk.Entry(
            parent,
            textvariable=var,
            width=width,
            justify='center',
            font=FONT_MONO,
            bg=t['field'],
            fg=t['text'],
            insertbackground=t['text'],
            relief='flat',
            bd=0,
            highlightthickness=1,
            highlightbackground=t['line'],
            highlightcolor=t['accent'],
            validate='key',
            validatecommand=(self._digits_cmd, '%P'),
        )
        entry.bind('<Return>', lambda _event: handler())
        entry.bind('<KP_Enter>', lambda _event: handler())
        return entry

    def _bind_wheel(self, widget: tk.Misc) -> None:
        for seq in ('<MouseWheel>', '<Button-4>', '<Button-5>'):
            widget.bind(seq, self._on_wheel)

    def _on_wheel(self, event: tk.Event) -> str:
        if getattr(event, 'num', None) == 4 or getattr(event, 'delta', 0) > 0:
            step = -1
        else:
            step = 1
        if event.state & 0x0001:
            self.canvas.xview_scroll(step * 2, 'units')
        else:
            self.canvas.yview_scroll(step * 2, 'units')
        return 'break'

    def _sync_matrix_width(self, _event: tk.Event | None = None) -> None:
        if not hasattr(self, 'matrix_frame'):
            return
        width = max(self.canvas.winfo_width(), self.matrix_frame.winfo_reqwidth())
        self.canvas.itemconfigure(self.matrix_window, width=width)

    def _sync_scrollregion(self, _event: tk.Event | None = None) -> None:
        if not hasattr(self, 'matrix_frame'):
            return
        bbox = self.canvas.bbox('all')
        if bbox is not None:
            self.canvas.configure(scrollregion=bbox)

    def _fit_matrix(self) -> None:
        self._fit_job = None
        if not self.matrix_frame.winfo_exists():
            return
        self.root.update_idletasks()
        req_w = self.matrix_frame.winfo_reqwidth()
        req_h = self.matrix_frame.winfo_reqheight()
        if req_w > self.canvas.winfo_width() + 2:
            self.hbar.grid()
        else:
            self.hbar.grid_remove()
        if req_h > self.MATRIX_MAX_HEIGHT:
            self.vbar.grid()
        else:
            self.vbar.grid_remove()
        self.root.update_idletasks()
        width = max(self.canvas.winfo_width(), req_w)
        self.canvas.itemconfigure(self.matrix_window, width=width)
        target = min(max(req_h, 80), self.MATRIX_MAX_HEIGHT)
        self.canvas.configure(height=target, scrollregion=(0, 0, width, req_h + 2))

    def _on_root_configure(self, event: tk.Event) -> None:
        if event.widget is not self.root:
            return
        if self._fit_job is not None:
            self.root.after_cancel(self._fit_job)
        self._fit_job = self.root.after(120, self._fit_matrix)

    # ---------------------------------------------------------- refresh logic

    @staticmethod
    def _digits_only(proposed: str) -> bool:
        return proposed == '' or (
            proposed.isascii() and proposed.isdigit() and len(proposed) <= 5
        )

    @staticmethod
    def _cell_int(var: tk.StringVar) -> int | None:
        text = var.get().strip()
        return int(text) if text.isascii() and text.isdigit() else None

    def _placeholder_vec(self) -> str:
        return '(' + ' '.join('\u00b7' for _ in range(self.m)) + ')'

    def _read_grid(
        self,
    ) -> tuple[list[int | None], list[list[int | None]], list[list[int | None]]]:
        total = [self._cell_int(v) for v in self.total_vars]
        alloc = [[self._cell_int(v) for v in row] for row in self.alloc_vars]
        maxim = [[self._cell_int(v) for v in row] for row in self.max_vars]
        return total, alloc, maxim

    def _snapshot(self) -> dict[str, object]:
        total, alloc, maxim = self._read_grid()
        return {'total': total, 'alloc': alloc, 'maxim': maxim}

    def _paint_entries(self) -> None:
        for entry in self.total_entries:
            self._paint_entry(entry, 'total', True)
        for row in self.alloc_entries:
            for entry in row:
                self._paint_entry(entry, 'alloc', True)
        for row in self.max_entries:
            for entry in row:
                self._paint_entry(entry, 'max', True)

    def _paint_entry(self, entry: tk.Entry, kind: str, valid: bool) -> None:
        t = self.t
        if not valid:
            entry.configure(
                bg=t['field_bad'],
                highlightbackground=t['bad'],
                highlightcolor=t['bad'],
                fg=t['field_bad_fg'],
                insertbackground=t['field_bad_fg'],
            )
        elif kind == 'total':
            entry.configure(
                bg=t['field_total'],
                highlightbackground=t['line_total'],
                highlightcolor=t['accent'],
                fg=t['field_total_fg'],
                insertbackground=t['field_total_fg'],
            )
        else:
            entry.configure(
                bg=t['field'],
                highlightbackground=t['line'],
                highlightcolor=t['accent'],
                fg=t['text'],
                insertbackground=t['text'],
            )

    def _refresh_derived(self) -> None:
        total, alloc, maxim = self._read_grid()
        self._paint_entries()

        for p in range(self.n):
            for r in range(self.m):
                a_val = alloc[p][r]
                m_val = maxim[p][r]
                t_val = total[r]
                if a_val is not None and m_val is not None and a_val > m_val:
                    self._paint_entry(self.alloc_entries[p][r], 'alloc', False)
                    self._paint_entry(self.max_entries[p][r], 'max', False)
                if m_val is not None and t_val is not None and m_val > t_val:
                    self._paint_entry(self.max_entries[p][r], 'max', False)
                    self._paint_entry(self.total_entries[r], 'total', False)

        for r in range(self.m):
            column = [alloc[p][r] for p in range(self.n)]
            t_val = total[r]
            if t_val is not None and all(v is not None for v in column):
                if sum(v for v in column if v is not None) > t_val:
                    self._paint_entry(self.total_entries[r], 'total', False)
                    for p in range(self.n):
                        self._paint_entry(self.alloc_entries[p][r], 'alloc', False)

        need: list[list[int]] | None = None
        avail: list[int] | None = None
        flat = total + [v for row in alloc + maxim for v in row]
        if all(v is not None for v in flat):
            try:
                need, avail = derive(
                    [v for v in total if v is not None],
                    [[v for v in row if v is not None] for row in alloc],
                    [[v for v in row if v is not None] for row in maxim],
                )
            except ValueError:
                need = avail = None
        self._sync_need_labels(need, avail)

    def _sync_need_labels(
        self,
        need: Sequence[Sequence[int]] | None = None,
        avail: Sequence[int] | None = None,
    ) -> None:
        t = self.t
        for p in range(self.n):
            for r in range(self.m):
                value = need[p][r] if need is not None else None
                self.need_labels[p][r].config(
                    text=str(value) if value is not None else '\u00b7',
                    bg=t['panel_alt'],
                    highlightbackground=t['line_soft'],
                    fg=t['text'] if value is not None else t['dim'],
                )
        if avail is None:
            self.available_label.config(
                text=self._placeholder_vec(), bg=t['panel'], fg=t['dim']
            )
        else:
            self.available_label.config(
                text=fmt(avail), bg=t['panel'], fg=t['accent']
            )

    def _set_alloc_grid(self, alloc: Sequence[Sequence[int]]) -> None:
        self._suspend_edits = True
        try:
            for p in range(self.n):
                for r in range(self.m):
                    self.alloc_vars[p][r].set(str(alloc[p][r]))
        finally:
            self._suspend_edits = False
        self._refresh_derived()

    def _on_edit(self, *_args: object) -> None:
        if self._suspend_edits:
            return
        self._refresh_derived()
        self._set_banner('idle', 'Edited — press Check safety to evaluate')

    def _set_banner(self, kind: str, text: str) -> None:
        self._banner_state = (kind, text)
        t = self.t
        group_map = {
            'idle': 'idle',
            'safe': 'good',
            'grant': 'good',
            'unsafe': 'bad',
            'error': 'bad',
            'wait': 'wait',
        }
        badges = {
            'idle': 'IDLE',
            'safe': 'SAFE',
            'grant': 'GRANT',
            'unsafe': 'UNSAFE',
            'error': 'ERROR',
            'wait': 'WAIT',
        }
        group = group_map.get(kind, 'idle')
        bg = t[f'banner_{group}_bg']
        border = t[f'banner_{group}_border']
        badge_bg = t[f'banner_{group}_badge_bg']
        badge_fg = t[f'banner_{group}_badge_fg']
        self.banner.configure(bg=bg, highlightbackground=border)
        self.banner_badge.configure(
            text=badges.get(kind, 'IDLE'), bg=badge_bg, fg=badge_fg
        )
        self.banner_title.configure(
            bg=bg,
            text=text,
            fg=t['muted'] if kind == 'idle' else t['text'],
        )

    # ------------------------------------------------------------ operations

    def _collect_state(
        self,
    ) -> tuple[
        tuple[list[int], list[list[int]], list[list[int]], list[list[int]], list[int]] | None,
        str | None,
    ]:
        total_opt, alloc_opt, maxim_opt = self._read_grid()
        flat = total_opt + [v for row in alloc_opt + maxim_opt for v in row]
        if any(v is None for v in flat):
            return None, 'Every cell must contain a non-negative integer.'
        total = [v for v in total_opt if v is not None]
        alloc = [[v for v in row if v is not None] for row in alloc_opt]
        maxim = [[v for v in row if v is not None] for row in maxim_opt]
        try:
            need, avail = derive(total, alloc, maxim)
        except ValueError as exc:
            return None, str(exc)
        return (total, alloc, maxim, need, avail), None

    def _read_action_vector(self) -> tuple[int, list[int]] | None:
        pid = self.pid_box.current()
        if pid < 0 or pid >= self.n:
            self._fail('Select a process.')
            return None
        vec: list[int] = []
        for var in self.req_vars:
            value = self._cell_int(var)
            if value is None:
                self._fail('Every vector field must contain a non-negative integer.')
                return None
            vec.append(value)
        return pid, vec

    def _fail(self, message: str) -> None:
        self._log(f'ERROR  {message}', 'bad')
        self._set_banner('error', message)

    def check_safety(self) -> None:
        state, error = self._collect_state()
        if error or state is None:
            self._fail(error or 'Invalid state')
            return
        _total, alloc, _maxim, need, avail = state
        trace = safety(need, alloc, avail)
        self._sync_need_labels(need, avail)
        self._log_rule('SAFETY CHECK')
        self._log_trace(trace, need)
        if trace.safe:
            sequence = ' \u2192 '.join(f'P{p}' for p in trace.sequence)
            self._set_banner('safe', f'Safe sequence   {sequence}')
        else:
            blocked = ', '.join(f'P{p}' for p in trace.blocked)
            self._set_banner('unsafe', f'Unsafe   blocked: {blocked}')

    def send_request(self) -> None:
        state, error = self._collect_state()
        if error or state is None:
            self._fail(error or 'Invalid state')
            return
        parsed = self._read_action_vector()
        if parsed is None:
            return
        pid, req = parsed
        total, alloc, maxim, need, avail = state

        res = check_request(pid, req, total, alloc, maxim)
        self._log_rule(f'REQUEST  P{pid}  {fmt(req)}')

        if res.status == ERROR and res.reason != 'request exceeds the maximum claim':
            self._fail(res.reason)
            return

        self._log(
            f'Request <= Need       {fmt(req)} <= {fmt(need[pid])}   '
            f'{"yes" if res.need_ok else "no"}',
            'ok' if res.need_ok else 'no',
        )
        if not res.need_ok:
            self._log(f'ERROR \u2014 {res.reason}', 'bad')
            self._set_banner('error', f'P{pid} error: {res.reason}')
            return

        self._log(
            f'Request <= Available  {fmt(req)} <= {fmt(avail)}   '
            f'{"yes" if res.avail_ok else "no"}',
            'ok' if res.avail_ok else 'no',
        )
        if not res.avail_ok:
            self._log(f'WAIT \u2014 {res.reason}', 'wait')
            self._set_banner('wait', f'P{pid} waits: {res.reason}')
            return

        assert res.tentative_need is not None
        assert res.tentative_avail is not None
        assert res.safety is not None
        self._log(f'Tentative Available   {fmt(res.tentative_avail)}', 'dim')
        self._log_trace(res.safety, res.tentative_need)

        if res.status == GRANT:
            self._set_alloc_grid(res.alloc)
            self._log(f'GRANT \u2014 P{pid} allocation updated', 'grant')
            if res.completed:
                self._log(
                    f'NOTE  P{pid} Need is now all zeros (ready to release)', 'hdr'
                )
            sequence = ' \u2192 '.join(f'P{p}' for p in res.safety.sequence)
            self._set_banner('grant', f'P{pid} granted   {sequence}')
            for var in self.req_vars:
                var.set('0')
        else:
            blocked = ', '.join(f'P{p}' for p in res.safety.blocked)
            self._log(f'WAIT \u2014 {res.reason}', 'wait')
            self._set_banner('wait', f'P{pid} waits: unsafe (blocked: {blocked})')

    def send_release(self) -> None:
        state, error = self._collect_state()
        if error or state is None:
            self._fail(error or 'Invalid state')
            return
        _total, alloc, _maxim, _need, _avail = state
        parsed = self._read_action_vector()
        if parsed is None:
            return
        pid, rel = parsed

        res = release(pid, rel, alloc)
        self._log_rule(f'RELEASE  P{pid}  {fmt(rel)}')
        if not res.ok:
            held_info = f' {fmt(alloc[pid])}' if 'cannot release more' in res.reason else ''
            self._fail(f'{res.reason}{held_info}')
            return

        self._set_alloc_grid(res.alloc)
        self._log(f'P{pid} released {fmt(res.released)}', 'grant')
        self._set_banner('grant', f'P{pid} released {fmt(res.released)}')
        for var in self.req_vars:
            var.set('0')

    def clear_inputs(self) -> None:
        self._suspend_edits = True
        try:
            for var in self.total_vars:
                var.set('')
            for row in self.alloc_vars:
                for var in row:
                    var.set('')
            for row in self.max_vars:
                for var in row:
                    var.set('')
            for var in self.req_vars:
                var.set('')
        finally:
            self._suspend_edits = False
        self._refresh_derived()
        self._set_banner('idle', 'Inputs cleared')

    # --------------------------------------------------------------- rebuild

    def _apply_dimensions(
        self, n: int, m: int, seed: dict[str, object] | None = None
    ) -> None:
        if seed is None:
            seed = self._snapshot()
        self.n = max(1, min(self.MAX_PROCESSES, n))
        self.m = max(1, min(self.MAX_RESOURCES, m))
        self.n_var.set(str(self.n))
        self.m_var.set(str(self.m))

        self._build_matrix(seed)
        self._build_action_fields()
        self._refresh_derived()

    def rebuild(self) -> None:
        n = self._spin_int(self.n_var, self.n)
        m = self._spin_int(self.m_var, self.m)
        self._apply_dimensions(n, m)
        self.clear_log()
        self._set_banner('idle', f'Grid rebuilt to {self.n} \u00d7 {self.m}')
        self._log_rule(f'GRID  {self.n} x {self.m}')

    @staticmethod
    def _spin_int(var: tk.StringVar, fallback: int) -> int:
        try:
            return int(var.get())
        except (TypeError, ValueError):
            return fallback

    def load_example(self, index: int = 1) -> None:
        state = EXAMPLE_STATES.get(index, EXAMPLE_STATES[1])
        total = state['total']
        alloc = state['alloc']
        self._apply_dimensions(len(alloc), len(total), state)
        self.clear_log()
        self._log_rule(f'EXAMPLE {index}')
        self.check_safety()

    def _build_action_fields(self) -> None:
        for child in self.req_container.winfo_children():
            child.destroy()
        self._req_boxes = []
        self._req_labels_dim = []
        self.req_vars = []
        self.req_entries = []
        for r in range(self.m):
            row, col = divmod(r, 5)
            box = tk.Frame(self.req_container, bg=self.t['panel'])
            box.grid(row=row, column=col, sticky='w', padx=(0, 8), pady=(0, 2))
            self._req_boxes.append(box)
            lbl = tk.Label(
                box, text=f'R{r}', bg=self.t['panel'], fg=self.t['dim'], font=('Consolas', 8)
            )
            lbl.pack(anchor='w')
            self._req_labels_dim.append(lbl)
            var = tk.StringVar(value='0')
            entry = self._entry(box, var, width=4, on_submit=self.send_request)
            entry.pack(anchor='w')
            self.req_vars.append(var)
            self.req_entries.append(entry)

        self.pid_box.configure(values=[f'P{p}' for p in range(self.n)])
        if self.pid_box.current() < 0 or self.pid_box.current() >= self.n:
            self.pid_box.current(0)

    # ---------------------------------------------------------------- logging

    def clear_log(self) -> None:
        self.log.configure(state='normal')
        self.log.delete('1.0', 'end')
        self.log.configure(state='disabled')

    def _log_rule(self, label: str) -> None:
        if self.log.index('end-1c') != '1.0':
            self._log('')
        self._log(label.upper(), 'rule')

    def _log_trace(
        self, trace: SafetyResult, need: Sequence[Sequence[int]]
    ) -> None:
        self._log(
            f'Work = Available = {fmt(trace.work_start)}   Finish = {self._finish(trace.finish_start)}',
            'hdr',
        )
        for step in trace.steps:
            for p, ok in step.checks:
                self._log(
                    f'  P{p}  Need {fmt(need[p])} <= Work {fmt(step.work_before)}  '
                    f'{"yes" if ok else "no"}',
                    'ok' if ok else 'no',
                )
            if step.picked is not None and step.released is not None:
                self._log(
                    f'  Work {fmt(step.work_before)} + {fmt(step.released)} = '
                    f'{fmt(step.work_after)}   F[{step.picked}]',
                    'ok',
                )
        self._log(
            f'Finish = {self._finish(trace.finish_end)}   Work = {fmt(trace.work_end)}',
            'hdr',
        )
        if trace.safe:
            seq = ' \u2192 '.join(f'P{p}' for p in trace.sequence)
            self._log(f'SAFE  {seq}', 'safe')
        else:
            blocked = ', '.join(f'P{p}' for p in trace.blocked)
            self._log(f'UNSAFE  blocked {blocked}', 'bad')

    @staticmethod
    def _finish(flags: Sequence[bool]) -> str:
        return '[' + ' '.join('T' if flag else 'F' for flag in flags) + ']'

    def _log(self, text: str, tag: str | None = None) -> None:
        self.log.configure(state='normal')
        self.log.insert('end', text + '\n', (tag,) if tag else ())
        lines = int(self.log.index('end-1c').split('.')[0])
        if lines > self.LOG_MAX_LINES:
            trim = lines - self.LOG_MAX_LINES + 150
            self.log.delete('1.0', f'{trim}.0')
        self.log.configure(state='disabled')
        self.log.see('end')


def _set_titlebar_theme(root: tk.Tk, dark: bool) -> None:
    if sys.platform != 'win32':
        return
    try:
        root.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
        value = ctypes.c_int(1 if dark else 0)
        for attribute in (20, 19):
            result = ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, attribute, ctypes.byref(value), ctypes.sizeof(value)
            )
            if result == 0:
                break
    except Exception:
        pass


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Banker's Algorithm desktop GUI")
    parser.add_argument(
        '--theme',
        choices=('dark', 'light'),
        default='light',
        help='initial color theme (default: light)',
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> None:
    args = parse_args(argv)
    if sys.platform == 'win32':
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass

    root = tk.Tk()
    try:
        root.tk.call('tk', 'scaling', root.winfo_fpixels('1i') / 72.0)
    except Exception:
        pass
    BankersApp(root, theme=args.theme)
    _set_titlebar_theme(root, dark=(args.theme == 'dark'))
    root.after(200, lambda: (root.lift(), root.focus_force()))
    root.mainloop()


if __name__ == '__main__':
    main()
