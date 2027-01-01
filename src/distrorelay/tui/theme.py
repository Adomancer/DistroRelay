"""Warna dan tata letak TUI. Nuansanya layar setup firmware: biru tua, kuning untuk Linux/perhatian, biru muda untuk
Windows/fokus. Merah hanya untuk penghapusan dan kegagalan."""

from rich.terminal_theme import TerminalTheme
from textual.theme import Theme

THEME = Theme(
    name="distrorelay",
    primary="#7cc7e8",
    secondary="#9db4cc",
    accent="#7cc7e8",
    warning="#f2c14e",
    error="#f07167",
    success="#8fd694",
    foreground="#e8eef5",
    background="#12263f",
    surface="#18304e",
    panel="#284669",
    boost="#1d3858",
    dark=True,
    variables={
        "block-cursor-background": "#7cc7e8",
        "block-cursor-foreground": "#0c1a2c",
        "block-cursor-text-style": "bold",
        "block-cursor-blurred-background": "#284669",
        "block-cursor-blurred-foreground": "#e8eef5",
        "footer-key-foreground": "#f2c14e",
        "scrollbar": "#3b5f88",
        "scrollbar-background": "#18304e",
        "scrollbar-corner-color": "#18304e",
    },
)


def _rgb(color: str) -> tuple[int, int, int]:
    return int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16)


# render.py (dipakai bersama CLI) memakai nama warna ANSI; di TUI nama itu dipetakan ke palet di atas.
_ANSI = ["#0c1a2c", "#f07167", "#8fd694", "#f2c14e", "#7cc7e8", "#cba6e8", "#7cc7e8", "#e8eef5"]
ANSI_THEME = TerminalTheme(_rgb("#12263f"), _rgb("#e8eef5"), [_rgb(c) for c in _ANSI], [_rgb(c) for c in _ANSI])

CSS = """
Header { background: $panel; }
HeaderIcon { display: none; }
Footer { background: $panel; }
Tree, DataTable, OptionList, SelectionList, RichLog { background: $surface; }

/* Kotak centang & radio: kosong = blok kosong, terisi = blok kuning bertanda. Bawaan Textual menampilkan X samar
   juga saat belum dicentang, yang mudah salah dibaca di layar penghapusan. */
Checkbox, RadioSet, OptionList, SelectionList { border: none; padding: 0 1; }
Checkbox:focus, RadioSet:focus, OptionList:focus, SelectionList:focus { border: none; }
Checkbox, RadioButton { background: transparent; width: 1fr; height: auto; text-wrap: wrap; }
RadioSet { background: $surface; width: 1fr; }
ToggleButton > .toggle--button { color: $panel-lighten-2; background: $panel-lighten-2; }
ToggleButton.-on > .toggle--button { color: $background; background: $warning; text-style: bold; }
SelectionList > .selection-list--button { color: $panel-lighten-2; background: $panel-lighten-2; }
SelectionList > .selection-list--button-highlighted { color: $panel-lighten-2; background: $panel-lighten-2; }
SelectionList > .selection-list--button-selected { color: $background; background: $warning; }
SelectionList > .selection-list--button-selected-highlighted { color: $background; background: $warning; }

Input { border: none; height: 1; padding: 0 1; margin: 0 1; background: $panel; }
Input:focus { border: none; background: $panel-lighten-2; }
Input:disabled { opacity: 50%; }

Button { border: none; height: 1; min-width: 12; padding: 0 2; background: $panel; color: $foreground; }
Button:hover { border: none; background: $panel-lighten-2; }
Button:focus { border: none; background: $primary; color: $background; text-style: bold; }
Button.-primary { border: none; background: $success; color: $background; }
Button.-error { border: none; background: $error; color: $background; }
Button.-primary:focus, Button.-error:focus { border: none; background: $foreground; color: $background; }
Button:disabled { background: $surface; color: $secondary; opacity: 60%; }

#status { height: auto; padding: 0 1; background: $boost; }
.frame, .main { height: 1fr; }
.main { width: 1fr; }
.body { height: 1fr; padding: 0 1; }
.section { margin-top: 1; text-style: bold; }

/* Dashboard */
#menu { width: 25; height: 1fr; padding: 1 1; background: #0e1e33; }
#views { width: 1fr; height: 1fr; }
#views > * { height: 1fr; }
#boot { height: auto; padding: 1 2; }
#summary { height: auto; max-height: 45%; text-wrap: nowrap; text-overflow: ellipsis; }
#detail-pane { height: 1fr; padding: 1 2; }
#info-pane { padding: 1 2; }

/* Wizard */
#rail { width: 25; height: 1fr; padding: 1 1; background: #0e1e33; }
.-narrow #rail { display: none; }
.step-title { padding: 1 1 0 1; text-style: bold; color: $primary; }
.help { padding: 0 1 1 1; color: $secondary; }
#nav { height: auto; padding: 0 1; margin: 1 0 0 0; }
#nav Button { margin-right: 1; }
#why { width: 1fr; color: $warning; }
#select-body { layout: vertical; }
#select-pane { height: 3fr; }
#candidates { height: 1fr; }
#plan-pane { height: 2fr; padding: 0 1; margin-top: 1; }
.-wide #select-body { layout: horizontal; }
.-wide #select-pane { width: 3fr; height: 1fr; margin: 0 1 0 0; }
.-wide #plan-pane { width: 2fr; height: 1fr; margin: 0; }
.typed-prompt { padding: 0 1; }
#statements, #confirmations { height: auto; margin-top: 1; }
#make, #recheck { margin: 1 0 0 1; }
#existing { height: auto; max-height: 8; }
#log { height: auto; max-height: 16; }

/* Pulihkan */
#backup-pane { width: 34; padding: 0 1; }
#backups { height: 1fr; }
#items-pane { width: 1fr; padding: 0 1; }
#choices { height: auto; }
#choices SelectionList { height: auto; max-height: 12; }

/* Journal */
#attention { height: auto; max-height: 8; }

HelpScreen { align: center middle; background: $background 60%; }
#help-box { width: 76; max-width: 95%; height: auto; max-height: 90%; padding: 1 2; background: $panel; }
"""
