"""Coba TUI dengan laptop simulasi, di OS apa pun. Tidak menyentuh disk, ESP, atau NVRAM asli.

    uv run --no-project --with textual --with pytest python tests/demo_tui.py

Semua data palsu (FakeBcd dari test) dan disimpan di folder sementara yang dihapus saat keluar, jadi wizard boleh
dijalankan sampai HAPUS dan Pulihkan.
"""

import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "src"), str(HERE)]

from distrorelay.tui import dashboard  # noqa: E402
from distrorelay.tui.app import DistroRelayApp  # noqa: E402
from test_workflow import make_flow  # noqa: E402

if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="distrorelay-demo-") as folder:
        flow, _, _ = make_flow(Path(folder))
        dashboard.reports_dir = lambda: Path(folder) / "reports"  # "Simpan laporan" juga ke folder sementara
        app = DistroRelayApp(deps=flow.deps)
        app.title = "DistroRelay (DEMO, data palsu)"
        app.run()
