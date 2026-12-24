"PyInstaller runtime hook: add the WMS board tab to ConsoTarget."""
from __future__ import annotations
import sys
import traceback
from pathlib import Path

try:
    bundle = Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
    if str(bundle) not in sys.path:
        sys.path.insert(0, str(bundle))
    from ui.main_window import MainWindow

    _old_build_ui = MainWindow._build_ui
    def _build_ui_with_wms(self, *args, **kwargs):
        result = _old_build_ui(self, *args, **kwargs)
        try:
            from wms_board_plugin import WmsBoardWidget
            profile = getattr(self, "_profile_dir", None) or getattr(self, "profile_dir", None)
            page = WmsBoardWidget(profile)
            self._wms_board_widget = page
            tabs = getattr(self, "_tabs", None)
            if tabs is not None:
                tabs.addTab(page, "WMS · Outbound")
        except Exception as exc:
            from PySide6.QtWidgets import QLabel
            tabs = getattr(self, "_tabs", None)
            if tabs is not None:
                message = QLabel("Не удалось загрузить вкладку WMS: " + str(exc))
                message.setWordWrap(True)
                tabs.addTab(message, "WMS")
        return result
    MainWindow._build_ui = _build_ui_with_wms

    _old_init = MainWindow.__init__
    def _compact_init(self, *args, **kwargs):
        result = _old_init(self, *args, **kwargs)
        try:
            self.setMinimumSize(820, 560)
            self.resize(1060, 700)
        except Exception:
            pass
        return result
    MainWindow.__init__ = _compact_init
except Exception:
    try:
        p = Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent)) / "wms-board-hook-error.txt"
        p.write_text(traceback.format_exc(), encoding="utf-8")
    except Exception:
        pass
