"""Menu Pulihkan (M2c fase B): kembalikan folder ESP dan entri boot dari backup, lewat `RestoreFlow`."""

from __future__ import annotations

from rich.text import Text
from textual import on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.widgets import Button, Input, OptionList, SelectionList, Static
from textual.widgets.option_list import Option
from textual.widgets.selection_list import Selection

from .. import render
from ..windows.stopping import StopSignal, console_stop_guard
from ..windows.workflow import RESTORE_WORD, RestoreFlow
from .common import StepScreen, styled
from .widgets import Body, EdgeOptionList, EdgeSelectionList


class RecoveryScreen(StepScreen):
    STEP = "Pulihkan dari backup"
    BINDINGS = [Binding("ctrl+c", "request_stop", "Berhenti setelah langkah ini", priority=True)]
    HELP = (
        "Partisi hanya bisa dibuat ulang selama ruangnya belum dipakai. File yang isinya berbeda tidak ditimpa, dan "
        "milik Windows tidak disentuh (untuk Windows pakai docs/RECOVERY.md)."
    )
    SUB_TITLE = "Pulihkan"
    NEXT_LABEL = "Pulihkan"

    def __init__(self, flow: RestoreFlow) -> None:
        super().__init__(flow)
        self.changed = False

    def compose_body(self) -> ComposeResult:
        with Horizontal(classes="body"):
            with Vertical(id="backup-pane"):
                yield Static("1. Pilih backup", classes="section")
                yield EdgeOptionList(id="backups")
            with Body(id="items-pane"):
                yield Static("2. Centang yang mau dipulihkan", classes="section")
                yield Static(Text("Pilih backup di kiri dengan Enter.", style="dim"), id="verify")
                with Vertical(id="choices"):
                    yield Static("Partisi Linux (dibuat ulang di tempat yang sama)", classes="section")
                    yield EdgeSelectionList(id="partitions")
                    yield Static("Folder dan file ESP", classes="section")
                    yield EdgeSelectionList(id="esp-items")
                    yield Static("Entri boot (dibuat ulang di urutan terakhir)", classes="section")
                    yield EdgeSelectionList(id="boot-entries")
                yield Static(id="result")
        yield Input(placeholder=f"Ketik {RESTORE_WORD} untuk menjalankan", id="word", disabled=True)

    def on_mount(self) -> None:
        self.query_one("#cancel", Button).display = False
        self.query_one("#choices").display = False  # baru berisi setelah backup dipilih
        self.query_one("#next", Button).variant = "error"
        backups = self.query_one("#backups", OptionList)
        found = self.flow.backups()
        for backup in found:
            backups.add_option(Option(backup.describe(), id=backup.backup_id))
        if not found:
            backups.add_option(Option("Belum ada backup", disabled=True))
        else:
            backups.highlighted = 0
        backups.focus()

    @on(OptionList.OptionSelected, "#backups")
    def _chosen(self, event: OptionList.OptionSelected) -> None:
        if self.busy or event.option.id is None:
            return
        backup_id = event.option.id
        self.background(lambda: self.flow.load(backup_id), self._loaded, f"Memverifikasi backup {backup_id}…")

    def _loaded(self, checks) -> None:
        partitions = self.query_one("#partitions", SelectionList)
        esp_items = self.query_one("#esp-items", SelectionList)
        entries = self.query_one("#boot-entries", SelectionList)
        partitions.clear_options()
        esp_items.clear_options()
        entries.clear_options()
        self.query_one("#choices").display = False
        word = self.query_one("#word", Input)
        failed = [c for c in checks if not c.ok]
        if failed:
            self.query_one("#verify", Static).update(render.verifications_text("Backup tidak valid", failed))
            word.disabled = True
            self.set_status("Backup ini tidak bisa dipakai.", "bold red")
            self.refresh_next()
            return
        self.query_one("#verify", Static).update(styled(f"Backup {self.flow.backup_id} lolos verifikasi.", "green"))
        for choice in self.flow.partition_choices():
            partitions.add_option(_selection(choice))
        for choice in self.flow.esp_choices():
            esp_items.add_option(_selection(choice))
        for choice in self.flow.entry_choices():
            entries.add_option(_selection(choice))
        self.query_one("#choices").display = True
        first = None
        for items in (partitions, esp_items, entries):
            selectable = [i for i in range(items.option_count) if not items.get_option_at_index(i).disabled]
            items.can_focus = bool(selectable)  # daftar yang semua isinya terkunci dilewati panah/Tab
            if not items.option_count:
                items.add_option(Selection("Tidak ada di backup ini", "-", False, disabled=True))
            if selectable:
                items.highlighted = selectable[0]
                first = first or items
        if first is not None:
            first.focus()
        word.disabled = False
        self.set_status("Centang yang mau dipulihkan, lalu ketik PULIHKAN.")
        self.refresh_next()

    @on(SelectionList.SelectedChanged)
    @on(Input.Changed, "#word")
    def _changed(self) -> None:
        self.refresh_next()

    @on(Input.Submitted, "#word")
    def _submitted(self) -> None:
        if not self.busy and not self.query_one("#next", Button).disabled:
            self.next()

    def _selected(self) -> tuple[list[str], list[str], list[str]]:
        return (
            list(self.query_one("#esp-items", SelectionList).selected),
            list(self.query_one("#boot-entries", SelectionList).selected),
            list(self.query_one("#partitions", SelectionList).selected),
        )

    def refresh_next(self) -> None:
        esp_items, entries, partitions = self._selected()
        self.set_next(
            self.flow.backup_id is not None
            and bool(esp_items or entries or partitions)
            and bool(self.query_one("#word", Input).value),
            "Pilih backup dulu" if self.flow.backup_id is None
            else "Centang yang mau dipulihkan (Spasi)" if not (esp_items or entries or partitions)
            else f"Ketik {RESTORE_WORD} dulu",
        )

    def next(self) -> None:
        esp_items, entries, partitions = self._selected()
        problem = self.flow.select(esp_items, entries, partitions)
        if problem:
            self.set_status(problem, "bold red")
            return
        ticket = self.flow.authorize(self.query_one("#word", Input).value)
        if ticket is None:
            self.set_status(f"Ketik {RESTORE_WORD} persis (huruf besar). Tidak ada yang diubah.", "bold red")
            return
        self.changed = True
        stop = StopSignal()
        # Ctrl+C / Ctrl+Q = berhenti setelah langkah yang sedang jalan; tutup jendela ditangani console_stop_guard.
        self.app.stop_signal = stop

        def restore():
            with console_stop_guard(stop):
                return self.flow.run(ticket, progress=self.progress, stop=stop)

        self.background(restore, self._done, "Memulihkan… (Ctrl+C = berhenti setelah langkah yang sedang jalan)")

    def _done(self, results) -> None:
        self.app.stop_signal = None
        self.query_one("#result", Static).update(render.verifications_text("Pemulihan", results))
        self.query_one("#word", Input).value = ""
        if all(r.ok for r in results):
            self.set_status("Pemulihan selesai.", "bold green")
        else:
            self.set_status("Ada yang gagal dipulihkan: lihat hasil di bawah.", "bold red")

    def _job_failed(self, exc: Exception) -> None:
        self.app.stop_signal = None
        super()._job_failed(exc)

    def action_request_stop(self, key: str = "Ctrl+C") -> None:
        stop = self.app.stop_signal
        if stop is None:  # tidak ada pemulihan yang berjalan: Ctrl+C seperti di layar lain
            self.app.action_help_quit()
            return
        if not stop.requested():
            stop.request(f"Dihentikan pengguna ({key})")
            self.set_status("Berhenti setelah langkah yang sedang jalan selesai…", "bold yellow")

    def action_back(self) -> None:
        if not self.busy:
            self.app.back_to_dashboard(rescan=self.changed)


def _selection(choice) -> Selection:
    label = choice.label if not choice.blocked else f"{choice.label}  — {choice.blocked}"
    return Selection(label, choice.key, False, disabled=bool(choice.blocked))
