"""Dashboard scan read-only (M1): menu di kiri, isi di kanan. Dari sini wizard hapus Linux, Pulihkan, dan journal dibuka."""

from __future__ import annotations

from datetime import datetime

from rich.text import Text
from textual import on, work
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import Screen
from textual.widgets import ContentSwitcher, DataTable, Footer, Header, OptionList, Static, Tree
from textual.widgets.option_list import Option

from .. import render
from ..paths import reports_dir
from ..windows.scanner import ScanReport, report_to_json
from .widgets import Body

# (tombol, id panel, label, widget yang difokuskan)
VIEWS = (
    ("1", "view-summary", "Ringkasan", "#summary"),
    ("2", "view-partitions", "Partisi", "#partitions"),
    ("3", "view-entries", "Entri boot", "#entries"),
    ("4", "view-esp", "Isi ESP", "#esp"),
    ("5", "view-info", "Info", "#info-pane"),
)
# (tombol, id menu, label, action)
ACTIONS = (
    ("u", "do-uninstall", "Hapus Linux", "app.uninstall"),
    ("p", "do-recovery", "Pulihkan", "app.recovery"),
    ("j", "do-sessions", "Journal", "app.sessions"),
    ("r", "do-rescan", "Scan ulang", "rescan"),
    ("s", "do-save", "Simpan laporan", "save"),
    ("q", "do-quit", "Keluar", "app.quit"),
)


def _menu_label(key: str, label: str) -> Text:
    return Text.assemble((f"{key}  ", "bold"), label)


class Menu(OptionList):
    """Menu utama. Panah = pindah (isi di kanan langsung ikut), Enter / panah kanan = buka."""

    BINDINGS = [Binding("enter", "select", "Buka"), Binding("right", "select", "Buka", show=False)]


class DashboardScreen(Screen):
    SUB_TITLE = "Hanya membaca, tidak ada yang diubah"
    AUTO_FOCUS = "#menu"
    HORIZONTAL_BREAKPOINTS = [(0, "-narrow"), (90, "-normal"), (130, "-wide")]
    HELP_TEXT = (
        "Panah atas/bawah   pindah di menu; isi di kanan langsung ikut\n"
        "Enter atau kanan   masuk ke isi, atau menjalankan pilihan menu\n"
        "Esc                kembali ke menu\n"
        "1 sampai 5         langsung ke Ringkasan, Partisi, Entri boot, Isi ESP, Info\n"
        "u p j r s q        hapus Linux, pulihkan, journal, scan ulang, simpan, keluar\n\n"
        "Dashboard hanya membaca. Hapus Linux dan Pulihkan membuka langkah-langkah terpisah; sistem baru diubah "
        "setelah kamu mengetik kata konfirmasinya."
    )
    BINDINGS = [
        *(Binding(key, f"show_view('{view}')", label, show=False) for key, view, label, _ in VIEWS),
        *(Binding(key, action, label, show=False) for key, _, label, action in ACTIONS),
        Binding("escape", "menu", "Ke menu"),
        Binding("f1", "app.help", "Bantuan"),
        Binding("q", "app.quit", "Keluar"),
    ]

    def compose(self) -> ComposeResult:
        yield Header()
        yield Static("Menyiapkan scan…", id="status")
        with Horizontal(classes="frame"):
            yield Menu(
                *(Option(_menu_label(key, label), id=view) for key, view, label, _ in VIEWS),
                None,
                *(Option(_menu_label(key, label), id=option_id) for key, option_id, label, _ in ACTIONS),
                id="menu",
            )
            with ContentSwitcher(initial="view-summary", id="views"):
                with Vertical(id="view-summary"):
                    yield Static(Text("Membaca urutan boot…", style="dim"), id="boot")
                    yield OptionList(id="summary")
                    with Body(id="detail-pane"):
                        yield Static(id="detail")
                with Vertical(id="view-partitions"):
                    yield DataTable(id="partitions", zebra_stripes=True, cursor_type="row")
                with Vertical(id="view-entries"):
                    yield DataTable(id="entries", zebra_stripes=True, cursor_type="row")
                with Vertical(id="view-esp"):
                    yield Tree(Text("ESP"), id="esp")
                with Vertical(id="view-info"):
                    with Body(id="info-pane"):
                        yield Static(id="info")
        yield Footer()

    scanning = False  # wizard/Pulihkan menunggu sampai False: dua scan bersamaan sama-sama me-mount ESP

    def on_mount(self) -> None:
        self._details: dict[str, Text] = {}
        self.action_rescan()

    # --- menu -------------------------------------------------------------------
    @on(OptionList.OptionHighlighted, "#menu")
    def _menu_moved(self, event: OptionList.OptionHighlighted) -> None:
        if event.option.id and event.option.id.startswith("view-"):
            self.query_one("#views", ContentSwitcher).current = event.option.id

    @on(OptionList.OptionSelected, "#menu")
    async def _menu_chosen(self, event: OptionList.OptionSelected) -> None:
        for _, option_id, _, action in ACTIONS:
            if option_id == event.option.id:
                await self.run_action(action)
                return
        self.action_show_view(event.option.id)

    def action_show_view(self, view: str) -> None:
        menu = self.query_one("#menu", Menu)
        menu.highlighted = menu.get_option_index(view)
        self.query_one("#views", ContentSwitcher).current = view
        self.query_one(next(target for _, name, _, target in VIEWS if name == view)).focus()

    def action_menu(self) -> None:
        self.query_one("#menu", Menu).focus()

    @on(OptionList.OptionHighlighted, "#summary")
    def _summary_moved(self, event: OptionList.OptionHighlighted) -> None:
        self.query_one("#detail", Static).update(self._details.get(event.option.id or "", Text()))
        self.query_one("#detail-pane", Body).scroll_home(animate=False)

    @on(OptionList.OptionSelected, "#summary")
    def _summary_chosen(self) -> None:
        self.query_one("#detail-pane", Body).focus()

    # --- scan -------------------------------------------------------------------
    def action_rescan(self) -> None:
        if self.scanning:
            return
        self.scanning = True
        self._set_status("Memulai scan…")
        self._scan()

    @work(thread=True, exclusive=True, group="scan", exit_on_error=False)
    def _scan(self) -> None:
        try:
            report = self.app.run_scan(progress=lambda message: self.app.call_from_thread(self._set_status, message))
        except Exception as exc:  # jaga-jaga: run_scan sendiri sudah menangkap error per langkah
            self.app.call_from_thread(self._scan_failed, exc)
            return
        self.app.call_from_thread(self._show, report)

    def _scan_failed(self, exc: Exception) -> None:
        self.scanning = False
        self._set_status(f"Scan gagal: {type(exc).__name__}: {exc}. Tekan r untuk mencoba lagi.")

    def _set_status(self, message: str | Text) -> None:
        self.query_one("#status", Static).update(message if isinstance(message, Text) else Text(message))

    def _show(self, report: ScanReport) -> None:
        self.scanning = False
        self.app.report = report
        problems = [i for i in report.issues if i.severity != "info"]
        status = Text(f"Scan selesai {render.short_time(report.created_at)}. ")
        if not report.is_admin:
            status.append("Bukan Administrator: sebagian data tidak terbaca. ", style="bold yellow")
        if problems:
            status.append(f"{len(problems)} langkah bermasalah, lihat Info (5). ", style="yellow")
        unfinished = self.app.unfinished_sessions()
        if unfinished:
            status.append(
                f"\nAda {len(unfinished)} sesi (hapus/pulihkan/shrink) yang belum tuntas. Tekan j untuk melihat dan "
                "menandainya tuntas, atau u untuk melanjutkan.",
                style="bold yellow",
            )
        self._set_status(status)
        info = _menu_label("5", "Info" + (f" ({len(problems)} masalah)" if problems else ""))
        self.query_one("#menu", Menu).replace_option_prompt("view-info", info)

        self._show_boot()
        summary = self.query_one("#summary", OptionList)
        summary.clear_options()
        self._details = {}
        for number, (label, detail) in enumerate(render.summary_items(report)):
            self._details[f"item-{number}"] = detail
            summary.add_option(Option(label, id=f"item-{number}"))
        if summary.option_count:
            summary.highlighted = 0
        _fill_table(self.query_one("#partitions", DataTable), render.PARTITION_COLUMNS, render.partition_rows(report))
        _fill_table(self.query_one("#entries", DataTable), render.ENTRY_COLUMNS, render.entry_rows(report))
        _fill_tree(self.query_one("#esp", Tree), render.esp_nodes(report))
        self.query_one("#info", Static).update(render.info_text(report, self.app.log_path))

    def _show_boot(self) -> None:
        if self.app.report is not None:
            # 25 kolom menu + 4 kolom tepi
            self.query_one("#boot", Static).update(render.boot_chain_text(self.app.report, self.size.width - 29))

    def on_resize(self) -> None:
        self._show_boot()

    def action_save(self) -> None:
        if self.app.report is None:
            self.notify("Belum ada hasil scan. Tunggu scan selesai dulu.", severity="warning")
            return
        directory = reports_dir()
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / f"scan-{datetime.now():%Y%m%d-%H%M%S}.json"
        path.write_text(report_to_json(self.app.report), encoding="utf-8")
        self.notify(str(path), title="Laporan disimpan", markup=False)


def _fill_tree(tree: Tree, nodes: list[render.Node]) -> None:
    tree.clear()
    tree.root.expand()

    def add(parent, node: render.Node) -> None:
        if node.children:
            branch = parent.add(node.label, expand=node.expanded)
            for child in node.children:
                add(branch, child)
        else:
            parent.add_leaf(node.label)

    for node in nodes:
        add(tree.root, node)


def _fill_table(table: DataTable, columns: tuple[str, ...], rows: list[tuple[Text, ...]]) -> None:
    table.clear(columns=True)
    table.add_columns(*columns)
    for row in rows:
        table.add_row(*row)
