from __future__ import annotations

import os
import sys
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtGui import QFontDatabase, QIcon
from PySide6.QtWidgets import QApplication

from .model import ProjectType, create_project
from .project_io import dumps, loads
from .ui import MainWindow, configure_application
from .validation import validate_project


def resource_path(relative: str) -> Path:
    bundle = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return bundle / relative


def self_test() -> int:
    for project_type in ProjectType:
        project = create_project(project_type)
        restored = loads(dumps(project))
        if restored.project_type != project_type or len(restored.sheets) != len(project.sheets):
            return 2
        validate_project(restored)
    return 0


def main() -> int:
    if "--self-test" in sys.argv:
        return self_test()
    application = QApplication(sys.argv)
    configure_application(application)
    lucide = resource_path("third_party/lucide/lucide.ttf")
    if lucide.exists():
        QFontDatabase.addApplicationFont(str(lucide))
    icon = resource_path("icon.ico")
    if icon.exists():
        application.setWindowIcon(QIcon(str(icon)))
    window = MainWindow()
    window.show()
    external = next((argument for argument in sys.argv[1:] if not argument.startswith("-") and Path(argument).exists()), None)
    if external:
        QTimer.singleShot(0, lambda: window.open_external_path(external))
    return application.exec()


if __name__ == "__main__":
    raise SystemExit(main())
