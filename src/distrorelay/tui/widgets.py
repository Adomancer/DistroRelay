"""Widget bersama supaya semua layar bisa dijelajahi dengan panah: di ujung daftar, panah pindah ke widget berikutnya
(bawaan Textual: berputar ke awal daftar, jadi satu-satunya jalan keluar adalah Tab)."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Checkbox, OptionList, RadioSet, SelectionList, Static


class Body(VerticalScroll):
    """Area isi. Fokus di area ini = panah menggulung; di ujungnya, atau kalau fokus ada di dalamnya, pindah fokus."""

    def action_scroll_down(self) -> None:
        if self.has_focus and self.scroll_offset.y < self.max_scroll_y:
            self.scroll_down(animate=False)
        else:
            self.screen.focus_next()

    def action_scroll_up(self) -> None:
        if self.has_focus and self.scroll_offset.y > 0:
            self.scroll_up(animate=False)
        else:
            self.screen.focus_previous()


class _EdgeList:
    def _enabled(self) -> list[int]:
        return [i for i in range(self.option_count) if not self.get_option_at_index(i).disabled]

    def action_cursor_down(self) -> None:
        enabled = self._enabled()
        if not enabled or self.highlighted == enabled[-1]:
            self.screen.focus_next()
        else:
            super().action_cursor_down()

    def action_cursor_up(self) -> None:
        enabled = self._enabled()
        if not enabled or self.highlighted in (None, enabled[0]):
            self.screen.focus_previous()
        else:
            super().action_cursor_up()


class EdgeOptionList(_EdgeList, OptionList):
    pass


class EdgeSelectionList(_EdgeList, SelectionList[str]):
    pass


class WrapCheckbox(Checkbox):
    """Checkbox yang labelnya dilipat. Bawaan Textual selalu satu baris, jadi pernyataan panjang terpotong."""

    def get_content_height(self, container, viewport, width: int) -> int:
        return self.render().get_height(self.styles, width)


class EdgeRadioSet(RadioSet):
    def action_next_button(self) -> None:
        if self._selected is not None and self._selected >= len(self._nodes) - 1:
            self.screen.focus_next()
        else:
            super().action_next_button()

    def action_previous_button(self) -> None:
        if not self._selected:
            self.screen.focus_previous()
        else:
            super().action_previous_button()


class HelpScreen(ModalScreen[None]):
    BINDINGS = [Binding("escape,f1,enter,q", "dismiss", "Tutup")]

    def __init__(self, text) -> None:
        super().__init__()
        self.text = text

    def compose(self) -> ComposeResult:
        with VerticalScroll(id="help-box"):
            yield Static(self.text, id="help-text")
