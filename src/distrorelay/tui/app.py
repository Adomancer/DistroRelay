"""Aplikasi TUI: dashboard scan read-only (M1) + wizard uninstall, menu Pulihkan, dan journal (M2c fase B).

Semua yang mengubah sistem lewat `windows.workflow` (UninstallFlow / RestoreFlow). TUI tidak pernah memanggil
executor, Runner, flush, atau modul restore secara langsung (dijaga test arsitektur).
"""

from __future__ import annotations

from typing import Callable

from rich.text import Text
from textual.app import App
from textual.screen import Screen

from ..windows.journal import SessionSummary, incomplete_sessions, sessions
from ..windows.scanner import ScanReport
from ..windows.stopping import StopSignal
from ..windows.workflow import FlowDeps, RestoreFlow, UninstallFlow, default_deps
from .dashboard import DashboardScreen
from .recovery import RecoveryScreen
from .sessions import SessionsScreen
from .theme import ANSI_THEME, CSS, THEME
from .uninstall import first_screen
from .widgets import HelpScreen


class DistroRelayApp(App):
    TITLE = "DistroRelay"
    CSS = CSS
    ENABLE_COMMAND_PALETTE = False

    def __init__(
        self,
        log_path: str | None = None,
        scan: Callable[..., ScanReport] | None = None,
        deps: FlowDeps | None = None,
    ) -> None:
        super().__init__()
        self.register_theme(THEME)
        self.theme = THEME.name
        self.ansi_theme_dark = ANSI_THEME
        self.report: ScanReport | None = None
        self.log_path = log_path
        self._scan = scan
        self._deps = deps
        self.stop_signal: StopSignal | None = None  # diisi selama uninstall/pemulihan berjalan
        self.quit_blocker: str | None = None  # alasan aplikasi tidak boleh ditutup sekarang

    def get_default_screen(self) -> Screen:
        return DashboardScreen()

    # --- ketergantungan --------------------------------------------------------
    def deps(self) -> FlowDeps:
        if self._deps is None:
            self._deps = default_deps()
        return self._deps

    def run_scan(self, progress=None) -> ScanReport:
        return (self._scan or self.deps().scan)(progress=progress)

    def unfinished_sessions(self) -> list[SessionSummary]:
        return incomplete_sessions(self.deps().journal_dir)

    def sessions(self) -> list[SessionSummary]:
        return sessions(self.deps().journal_dir)

    # --- navigasi -------------------------------------------------------------
    def _dashboard_busy(self) -> bool:
        if self.screen_stack[0].scanning:
            self.notify("Tunggu scan dashboard selesai dulu.", severity="warning")
            return True
        return False

    def action_uninstall(self) -> None:
        if not self._dashboard_busy():
            self.push_screen(first_screen(UninstallFlow(self.deps())))

    def action_recovery(self) -> None:
        if not self._dashboard_busy():
            self.push_screen(RecoveryScreen(RestoreFlow(self.deps())))

    def action_sessions(self) -> None:
        self.push_screen(SessionsScreen())

    def action_help(self) -> None:
        if isinstance(self.screen, HelpScreen):
            return
        if self.stop_signal is not None or self.quit_blocker:
            # Layar bantuan akan menutupi Ctrl+C = berhenti rapi milik layar yang sedang berjalan.
            self.notify("Bantuan bisa dibuka setelah proses ini selesai.")
            return
        text = getattr(self.screen, "HELP_TEXT", "")
        if text:
            self.push_screen(HelpScreen(Text.assemble(("Bantuan\n\n", "bold"), text, ("\n\nEsc untuk menutup", "dim"))))

    def back_to_dashboard(self, rescan: bool = False) -> None:
        while len(self.screen_stack) > 1:
            self.pop_screen()
        if rescan:
            self.screen_stack[0].action_rescan()

    async def action_quit(self) -> None:
        if self.stop_signal is not None:
            # Uninstall/pemulihan sedang berjalan: keluar = berhenti dengan rapi dulu, bukan memotong langkah.
            stopper = getattr(self.screen, "action_request_stop", None)
            if stopper is not None:
                stopper("Ctrl+Q")
            else:
                self.stop_signal.request("Dihentikan pengguna (Ctrl+Q)")
            self.notify("Proses berhenti setelah langkah ini selesai. Tekan Ctrl+Q lagi setelah itu untuk keluar.")
            return
        if self.quit_blocker:
            self.notify(self.quit_blocker, severity="warning")
            return
        self.exit()

    def action_help_quit(self) -> None:
        """Ctrl+C di luar eksekusi: Textual tidak keluar dengan Ctrl+C, jadi beri tahu caranya."""
        self.notify("Tekan Ctrl+Q (atau q di dashboard) untuk keluar.")


def run_tui(log_path: str | None = None) -> int:
    DistroRelayApp(log_path).run()
    return 0
