"""Bagian bersama layar wizard (M2c fase B): judul langkah, status, tombol navigasi, kerja di thread.

Layar hanya bertanya dan menampilkan. Semua yang mengubah keadaan lewat `UninstallFlow` / `RestoreFlow`;
urutan dan syaratnya dipaksa di sana, bukan di sini.
"""

from __future__ import annotations

import inspect
import logging
from typing import Any, Callable

from rich.text import Text
from textual import on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import Screen
from textual.widgets import Button, Footer, Header, Static

from .widgets import Body

log = logging.getLogger("distrorelay")


def safe_call_from_thread(app, callback: Callable, *args: Any) -> None:
    """Kirim ke thread UI; diam saja kalau aplikasi sudah ditutup."""
    try:
        app.call_from_thread(callback, *args)
    except RuntimeError:
        pass


def styled(message: str, style: str = "") -> Text:
    """Teks berwarna yang ikut palet TUI: warna di span dipetakan lewat ANSI_THEME, warna dasar Text tidak."""
    return Text.assemble((message, style))


class StepScreen(Screen):
    """Satu langkah wizard. Esc / Kembali = langkah sebelumnya, Batal = kembali ke dashboard.

    Selama `busy` (ada kerja di thread), navigasi dikunci supaya layar tidak ditinggal di tengah langkah.
    """

    STEP = ""
    HELP = ""
    RAIL: tuple[str, ...] = ()  # nama semua langkah, ditampilkan di kiri (kosong = tanpa daftar langkah)
    RAIL_INDEX = 0  # langkah layar ini, mulai dari 1
    RAIL_NOTE = ("Sistem belum diubah", "green")
    HORIZONTAL_BREAKPOINTS = [(0, "-narrow"), (90, "-normal"), (130, "-wide")]
    HELP_TEXT = (
        "Panah              pindah di daftar dan antar isian\n"
        "Spasi              centang atau lepas\n"
        "Enter              pilih, atau tekan tombol yang disorot\n"
        "Page Up / Down     gulung isi layar\n"
        "Ctrl+N             lanjut ke langkah berikutnya (kalau sudah bisa)\n"
        "Esc                kembali satu langkah\n\n"
        "Kalau Lanjut belum aktif, alasannya tertulis di sebelah tombolnya. Sistem baru diubah setelah kata "
        "konfirmasi diketik persis dengan huruf besar."
    )
    NEXT_LABEL = "Lanjut"
    SUB_TITLE = "Hapus Linux"
    BINDINGS = [
        Binding("escape", "back", "Kembali"),
        Binding("ctrl+n", "next_step", "Lanjut"),
        Binding("f1", "app.help", "Bantuan"),
        Binding("down", "app.focus_next", show=False),
        Binding("up", "app.focus_previous", show=False),
        Binding("pagedown", "page(1)", show=False),
        Binding("pageup", "page(-1)", show=False),
    ]

    def __init__(self, flow) -> None:
        super().__init__()
        self.flow = flow
        self.busy = False
        if self.RAIL_INDEX:
            self.sub_title = f"{self.SUB_TITLE}, langkah {self.RAIL_INDEX} dari {len(self.RAIL)}"

    def on_mount(self) -> None:  # Textual memanggil ini selain on_mount milik layar turunannya
        if not self.busy:
            self.refresh_next()

    def compose(self) -> ComposeResult:
        yield Header()
        with Horizontal(classes="frame"):
            if self.RAIL:
                yield Static(self._rail_text(*self.RAIL_NOTE), id="rail")
            with Vertical(classes="main"):
                yield Static(Text(self.STEP), classes="step-title")
                if self.HELP:
                    yield Static(Text(self.HELP), classes="help")
                yield from self.compose_body()
                yield Static("", id="status")
                with Horizontal(id="nav"):
                    yield Button("Kembali", id="back")
                    yield Button("Batal", id="cancel")
                    yield Button(self.NEXT_LABEL, id="next", variant="primary", disabled=True)
                    yield Static("", id="why")
        yield Footer()

    def _rail_text(self, note: str, style: str) -> Text:
        text = Text()
        for number, name in enumerate(self.RAIL, 1):
            if number < self.RAIL_INDEX:
                text.append(f"√ {number} {name}\n", style="green")
            elif number == self.RAIL_INDEX:
                text.append(f"► {number} {name}\n", style="bold yellow")
            else:
                text.append(f"  {number} {name}\n", style="dim")
        text.append(f"\n{note}", style=style)
        return text

    def set_rail_note(self, note: str, style: str) -> None:
        for rail in self.query("#rail").results(Static):
            rail.update(self._rail_text(note, style))

    def compose_body(self) -> ComposeResult:
        yield from ()

    # --- status & navigasi --------------------------------------------------
    def set_status(self, message: str | Text, style: str = "") -> None:
        self.query_one("#status", Static).update(message if isinstance(message, Text) else styled(message, style))

    def set_next(self, enabled: bool, why: str = "") -> None:
        """Aktifkan Lanjut. `why` = yang masih kurang, tampil di sebelah tombol selama belum bisa lanjut."""
        self.query_one("#next", Button).disabled = not enabled or self.busy
        self.query_one("#why", Static).update(Text("" if enabled or self.busy else why))

    def focus_next_button(self) -> None:
        """Langkah ini beres: Enter berikutnya = Lanjut. Jangan dipakai untuk tombol yang mengubah sistem."""
        button = self.query_one("#next", Button)
        if not button.disabled:
            button.focus()

    def action_page(self, direction: int) -> None:
        for body in self.query(Body):
            if body.max_scroll_y:
                body.scroll_relative(y=direction * max(1, body.size.height - 1), animate=False)
                return

    def set_busy(self, busy: bool) -> None:
        self.busy = busy
        for button in self.query("#nav Button").results(Button):
            if busy:
                button.disabled = True
                self.query_one("#why", Static).update("")
            elif button.id != "next":
                button.disabled = False
        if not busy:
            self.refresh_next()

    def refresh_next(self) -> None:
        """Hitung ulang apakah tombol Lanjut boleh ditekan. Diganti per layar."""

    @on(Button.Pressed, "#back")
    def _back_pressed(self) -> None:
        self.action_back()

    @on(Button.Pressed, "#cancel")
    def _cancel_pressed(self) -> None:
        if not self.busy:
            self.app.back_to_dashboard()

    @on(Button.Pressed, "#next")
    def _next_pressed(self) -> None:
        if not self.busy:
            self.next()

    def action_next_step(self) -> None:
        """Ctrl+N: sama dengan menekan tombol Lanjut, hanya kalau tombolnya aktif."""
        if not self.busy and not self.query_one("#next", Button).disabled:
            self.next()

    def action_back(self) -> None:
        if not self.busy:
            self.app.pop_screen()

    def next(self) -> None:
        """Lanjut ke langkah berikutnya. Diganti per layar."""

    # --- kerja di thread ------------------------------------------------------
    def progress(self, message: str) -> None:
        """Callback progress yang aman dipanggil dari thread kerja."""
        safe_call_from_thread(self.app, self.set_status, message)

    def background(self, job: Callable[[], Any], done: Callable[[Any], None], status: str) -> None:
        """Jalankan `job` di thread (scan, preflight, backup, gerbang), lalu `done(hasil)` di thread UI."""
        self.set_busy(True)
        self.set_status(status)

        def run() -> None:
            try:
                value = job()
            except Exception as exc:  # error apa pun ditampilkan, aplikasi tetap hidup
                log.exception("Langkah wizard gagal: %s", self.STEP)
                safe_call_from_thread(self.app, self._job_failed, exc)
                return
            safe_call_from_thread(self.app, self._job_done, done, value)

        self.run_worker(run, thread=True, exclusive=True, group="step", exit_on_error=False)

    async def _job_done(self, done: Callable[[Any], Any], value: Any) -> None:
        self.set_busy(False)
        result = done(value)
        if inspect.isawaitable(result):  # layar yang memasang ulang widget (await remove/mount)
            await result

    def _job_failed(self, exc: Exception) -> None:
        self.set_busy(False)
        self.set_status(f"Gagal: {type(exc).__name__}: {exc}", "bold red")
