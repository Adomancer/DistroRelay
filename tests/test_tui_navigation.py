"""Navigasi TUI: semua layar bisa dijalankan dengan panah, Spasi, Enter, dan Esc, tanpa mouse."""

import asyncio

import pytest
from textual.widgets import Button, Checkbox, ContentSwitcher, DataTable, Input, OptionList, Static

from distrorelay import render
from distrorelay.tui.app import DistroRelayApp
from distrorelay.tui.recovery import RecoveryScreen
from distrorelay.tui.sessions import SessionsScreen
from distrorelay.tui.uninstall import (
    BackupScreen,
    CheckTree,
    ConfirmScreen,
    ExecuteScreen,
    ModeScreen,
    PreflightScreen,
    SelectScreen,
)
from distrorelay.tui.widgets import HelpScreen
from distrorelay.windows.journal import sessions
from test_execute import ARCH, FEDORA
from test_restore_flow import uninstalled
from test_tui_wizard import settle, status, wait_for
from test_tui_wizard import _blocking_flow
from test_workflow import HP, make_flow


def run(app, scenario, size=(100, 30)):
    async def main():
        async with app.run_test(size=size) as pilot:
            await settle(pilot)
            await scenario(pilot)

    asyncio.run(main())


async def press(pilot, *keys):
    for key in keys:
        await pilot.press(key)
        await settle(pilot)


def why(app) -> str:
    return str(app.screen.query_one("#why", Static).render())


async def down_to(pilot, selector: str, limit: int = 40) -> None:
    """Tekan panah bawah sampai widget ini fokus: tidak boleh ada daftar yang menjebak fokus."""
    for _ in range(limit):
        if pilot.app.focused is pilot.app.screen.query_one(selector):
            return
        await press(pilot, "down")
    raise AssertionError(f"{selector} tidak tercapai dengan panah, fokus di {pilot.app.focused}")


def test_menu_switches_views_and_opens_screens(tmp_path):
    flow, _, _ = make_flow(tmp_path)
    app = DistroRelayApp(deps=flow.deps)

    async def scenario(pilot):
        views = app.screen.query_one("#views", ContentSwitcher)
        assert app.focused.id == "menu"
        await press(pilot, "down")
        assert views.current == "view-partitions" and app.focused.id == "menu"
        await press(pilot, "enter")
        assert isinstance(app.focused, DataTable)
        await press(pilot, "escape")
        assert app.focused.id == "menu"
        for key, view in zip("12345", ("summary", "partitions", "entries", "esp", "info")):
            await press(pilot, key)
            assert views.current == f"view-{view}" and app.focused.id != "menu"
        await press(pilot, "escape", "down", "enter")  # baris sesudah Info = Hapus Linux
        assert isinstance(app.screen, ModeScreen)
        await press(pilot, "escape", "down", "enter")
        assert isinstance(app.screen, RecoveryScreen)
        await press(pilot, "escape", "down", "enter")
        assert isinstance(app.screen, SessionsScreen)

    run(app, scenario)


def test_summary_detail_follows_the_cursor(tmp_path):
    flow, _, _ = make_flow(tmp_path)
    app = DistroRelayApp(deps=flow.deps)

    async def scenario(pilot):
        assert "'Fedora' muncul lebih dulu" in str(app.screen.query_one("#boot", Static).render())
        await press(pilot, "enter")
        summary = app.screen.query_one("#summary", OptionList)
        while "Fedora" not in str(summary.get_option_at_index(summary.highlighted).prompt):
            await press(pilot, "down")
        assert "Merujuk partisi disk0-p5" in str(app.screen.query_one("#detail", Static).render())

    run(app, scenario)


@pytest.mark.parametrize("width", [50, 80, 120])
def test_boot_chain_keeps_entry_names_whole(tmp_path, width):
    flow, _, _ = make_flow(tmp_path)
    report = flow.deps.scan()
    lines = render.boot_chain_text(report, width).plain.splitlines()
    assert all(len(line) <= width for line in lines)
    for entry in report.analysis.boot_order:
        assert any(f"{entry.order + 1} {entry.description}" in line for line in lines)


@pytest.mark.parametrize("size", [(80, 25), (100, 30), (140, 40)])
def test_whole_wizard_with_the_keyboard_only(tmp_path, size):
    flow, bcd, _ = make_flow(tmp_path)
    app = DistroRelayApp(deps=flow.deps)

    async def scenario(pilot):
        await press(pilot, "u")
        assert "Pilih salah satu" in why(app)
        await press(pilot, "enter", "enter")  # VM, lalu Lanjut yang otomatis terfokus
        assert isinstance(app.screen, SelectScreen) and "Centang" in why(app)
        tree = app.screen.query_one(CheckTree)
        for _ in range(60):
            data = tree.cursor_node.data
            if data and data["kind"] == "installation" and data["inst"].key in ("efi:fedora", "efi:arch"):
                await press(pilot, "space")
            if tree.cursor_line >= tree.last_line:
                break
            await press(pilot, "down")
        assert why(app) == ""
        await down_to(pilot, "#next")
        await press(pilot, "enter")
        assert isinstance(app.screen, PreflightScreen) and isinstance(app.focused, Checkbox)
        await press(pilot, "space")
        await down_to(pilot, "#next")
        await press(pilot, "enter")
        assert isinstance(app.screen, BackupScreen) and app.focused.id == "make"
        await press(pilot, "enter", "enter")  # buat backup, lalu Lanjut
        assert isinstance(app.screen, ConfirmScreen) and app.focused.id == "typed-0"
        # Tombol hapus tidak pernah difokuskan otomatis, dan tidak aktif sebelum semua kata diketik.
        assert app.screen.query_one("#next", Button).disabled
        assert {FEDORA, ARCH} <= set(bcd.entries)
        await press(pilot, *app.screen.required[0].word, "enter")
        assert app.focused.id == "word"
        await press(pilot, *"HAPUS", "enter")
        assert isinstance(app.screen, ExecuteScreen) and "post-check hijau" in status(app), status(app)
        assert FEDORA not in bcd.entries and ARCH not in bcd.entries
        await press(pilot, "enter")
        assert len(app.screen_stack) == 1

    run(app, scenario, size)
    [summary] = sessions(tmp_path / "journal")
    assert summary.ok


def test_page_keys_scroll_the_plan_while_typing(tmp_path):
    from test_tui_wizard import through_backup

    flow, _, _ = make_flow(tmp_path)
    app = DistroRelayApp(deps=flow.deps)

    async def scenario(pilot):
        await press(pilot, "u")
        app.screen.query_one("#mode-vm").value = True
        await settle(pilot)
        await press(pilot, "ctrl+n")
        await through_backup(pilot, app)
        await settle(pilot)
        body = app.screen.query_one(".body")
        assert isinstance(app.focused, Input) and body.max_scroll_y > 0
        await press(pilot, "pagedown")
        assert body.scroll_offset.y > 0 and isinstance(app.focused, Input)
        await press(pilot, "pageup")
        assert body.scroll_offset.y == 0

    run(app, scenario)


def test_physical_machine_statements_are_fully_visible_at_80_columns(tmp_path):
    flow, _, _ = make_flow(tmp_path, machine=HP)
    app = DistroRelayApp(deps=flow.deps)

    async def scenario(pilot):
        await press(pilot, "u", "down", "enter")
        boxes = list(app.screen.query(Checkbox))
        assert boxes and app.focused is boxes[0] and not any(box.value for box in boxes)
        for box in boxes:
            assert box.region.height * (box.region.width - 6) >= len(str(box.label))
        await press(pilot, "space", "down", "space")
        assert all(box.value for box in boxes)

    run(app, scenario, (80, 25))


def test_recovery_with_the_keyboard_only(tmp_path):
    flow, _, _ = uninstalled(tmp_path)
    app = DistroRelayApp(deps=flow.deps)

    async def scenario(pilot):
        await press(pilot, "p")
        assert "Pilih backup" in why(app)
        await press(pilot, "enter")
        assert "Centang" in why(app)
        await press(pilot, "space")
        assert "Ketik PULIHKAN" in why(app)
        await down_to(pilot, "#word")
        await press(pilot, *"PULIHKAN", "enter")
        assert "Pemulihan selesai" in status(app), status(app)

    run(app, scenario)


def test_help_opens_everywhere_but_never_covers_a_running_change(tmp_path):
    flow, bcd, reached, release = _blocking_flow(tmp_path)
    app = DistroRelayApp(deps=flow.deps)

    async def scenario(pilot):
        from test_tui_wizard import through_backup, type_word

        for key in (None, "p", "j", "u"):
            if key:
                await press(pilot, key)
            await press(pilot, "f1")
            assert isinstance(app.screen, HelpScreen)
            await press(pilot, "escape")
            assert not isinstance(app.screen, HelpScreen)
            if key in ("p", "j"):
                await press(pilot, "escape")
        app.screen.query_one("#mode-vm").value = True
        await settle(pilot)
        await press(pilot, "ctrl+n")
        await through_backup(pilot, app)
        await settle(pilot)
        await type_word(pilot, app, "HAPUS")
        await wait_for(reached)
        await pilot.press("f1")
        await pilot.pause()
        assert isinstance(app.screen, ExecuteScreen)  # Ctrl+C = berhenti rapi harus tetap terjangkau
        await pilot.press("ctrl+c")
        release.set()
        await settle(pilot)
        assert "Dihentikan dengan rapi" in status(app)
        assert FEDORA in bcd.entries

    run(app, scenario, (150, 60))
